from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler
import socket
import threading
import time
from urllib.parse import urlparse

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.scans import scan_rate_limiter
from app.database.session import Base, get_db
from app.main import app
from app.models.scan import Scan, ScanJob
from app.security.ip_guard import (
    SSRFBlockedError,
    resolve_and_validate_outbound_ips,
    validate_outbound_ip,
)
from app.security.pinned_transport import PinnedAsyncHTTPTransport
from app.services.redirect_engine.inspector import ShortenerRegistry, investigate_redirects
from app.services.url_validation.validator import URLValidationError, validate_and_normalize_url
from app.workers.scan_worker import process_one_job


# ---------------------------------------------------------------------------
# Helpers: Controlled local HTTP test server (IPv4 & optional IPv6)
# ---------------------------------------------------------------------------

class _MockHTTPHandler(BaseHTTPRequestHandler):
    observed_hosts: list[str] = []

    def log_message(self, format, *args):  # noqa: A002
        return

    def do_GET(self):  # noqa: N802
        host_hdr = self.headers.get("Host", "")
        self.__class__.observed_hosts.append(host_hdr)
        path = urlparse(self.path).path

        if path == "/direct":
            body = b"<html><body>OK</body></html>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/hop1":
            self.send_response(301)
            self.send_header("Location", "/hop2?token=secret999")
            self.end_headers()
        elif path == "/hop2":
            self.send_response(302)
            self.send_header("Location", "/final?ref=ok")
            self.end_headers()
        elif path == "/final":
            body = b"final"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/loop-a":
            self.send_response(302)
            self.send_header("Location", "/loop-b")
            self.end_headers()
        elif path == "/loop-b":
            self.send_response(302)
            self.send_header("Location", "/loop-a")
            self.end_headers()
        elif path.startswith("/chain/"):
            num = int(path.split("/")[-1])
            if num < 15:
                self.send_response(302)
                self.send_header("Location", f"/chain/{num + 1}")
                self.end_headers()
            else:
                self.send_response(200)
                self.end_headers()
        elif path == "/bad-location":
            self.send_response(302)
            self.end_headers()
        elif path == "/slow":
            time.sleep(0.5)
            self.send_response(200)
            self.end_headers()
        elif path == "/oversized":
            body = b"A" * 4096
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/ssrf-redirect":
            self.send_response(302)
            self.send_header("Location", "http://169.254.169.254/latest/meta-data/")
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()


@pytest.fixture
def local_ipv4_server():
    from http.server import ThreadingHTTPServer

    _MockHTTPHandler.observed_hosts = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), _MockHTTPHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield port, _MockHTTPHandler
    finally:
        server.shutdown()
        server.server_close()


# ---------------------------------------------------------------------------
# 1. URL validation, normalization & privacy
# ---------------------------------------------------------------------------

def test_url_validation_rules():
    valid = validate_and_normalize_url("HTTPS://Example.COM:443/login?token=abc&next=home")
    assert valid.scheme == "https"
    assert valid.ascii_hostname == "example.com"
    assert valid.port is None
    assert "abc" not in valid.redacted_normalized_url
    assert "next=home" in valid.redacted_normalized_url
    assert valid.sensitive_params_redacted == ["token"]

    for bad in ("", "   ", "ftp://example.com", "file:///etc/passwd", "javascript:alert(1)", "data:text/html,hi"):
        with pytest.raises(URLValidationError):
            validate_and_normalize_url(bad)

    with pytest.raises(URLValidationError):
        validate_and_normalize_url("https://user:pass@example.com/")

    with pytest.raises(URLValidationError):
        validate_and_normalize_url("https://bad..host.example/")

    with pytest.raises(URLValidationError):
        validate_and_normalize_url("https://example.com/" + "a" * 2100)


# ---------------------------------------------------------------------------
# 2. SSRF IPv4 / IPv6 rejection & public IP allowance
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "blocked_ip",
    [
        "127.0.0.1",
        "10.0.0.5",
        "172.16.10.4",
        "192.168.1.50",
        "169.254.169.254",
        "100.64.0.1",
        "0.0.0.0",
        "224.0.0.1",
        "::1",
        "fc00::1",
        "fe80::1",
        "::ffff:127.0.0.1",
        "::ffff:169.254.169.254",
        "2001:db8::1",
    ],
)
def test_ssrf_blocks_non_public_ips(blocked_ip: str):
    with pytest.raises(SSRFBlockedError):
        validate_outbound_ip(blocked_ip)


@pytest.mark.parametrize(
    ("public_ip", "expected_ver"),
    [
        ("93.184.216.34", 4),
        ("1.1.1.1", 4),
        ("2606:4700:4700::1111", 6),
    ],
)
def test_ssrf_allows_public_ipv4_and_ipv6(public_ip: str, expected_ver: int):
    res = validate_outbound_ip(public_ip)
    assert res.version == expected_ver


# ---------------------------------------------------------------------------
# 3. Pinned-IP transport actual socket destination & Host preservation (IPv4 + IPv6)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_pinned_transport_connects_to_pinned_ipv4_and_preserves_host(local_ipv4_server):
    port, handler = local_ipv4_server
    transport = PinnedAsyncHTTPTransport(pinned_ip="127.0.0.1", allow_test_loopback=True)

    # Hostname intentionally does NOT resolve in DNS; pinned transport must connect to 127.0.0.1
    async with httpx.AsyncClient(transport=transport, follow_redirects=False) as client:
        resp = await client.get(f"http://rebind-check.invalid:{port}/direct")

    assert resp.status_code == 200
    assert transport.backend.connected_peers == [("127.0.0.1", port)]
    assert handler.observed_hosts[-1] == f"rebind-check.invalid:{port}"


@pytest.mark.asyncio
async def test_pinned_transport_connects_to_pinned_ipv6_independently():
    async def handle_client(_reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        await _reader.read(1024)
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok")
        await writer.drain()
        writer.close()

    try:
        server = await asyncio.start_server(handle_client, host="::1", port=0, family=socket.AF_INET6)
    except OSError:
        pytest.skip("IPv6 loopback ::1 unavailable in current host environment")

    port = server.sockets[0].getsockname()[1]
    transport = PinnedAsyncHTTPTransport(pinned_ip="::1", allow_test_loopback=True)
    try:
        async with httpx.AsyncClient(transport=transport, follow_redirects=False) as client:
            resp = await client.get(f"http://ipv6-pinned.invalid:{port}/")
        assert resp.status_code == 200
        assert transport.backend.connected_peers[0][0] == "::1"
        assert transport.backend.connected_peers[0][1] == port
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_dns_rebinding_rejected_when_second_record_is_private():
    class _FakeAnswer(list):
        pass

    class _FakeRdata:
        def __init__(self, text: str):
            self._text = text

        def to_text(self) -> str:
            return self._text

    class _RebindResolver:
        async def resolve(self, _host: str, rdtype: str):
            if rdtype == "A":
                return _FakeAnswer([_FakeRdata("93.184.216.34"), _FakeRdata("169.254.169.254")])
            return _FakeAnswer([])

    with pytest.raises(SSRFBlockedError):
        await resolve_and_validate_outbound_ips("rebinding.example", resolver=_RebindResolver())  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# 4. Redirect engine behaviors
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_redirect_engine_scenarios(local_ipv4_server):
    port, _ = local_ipv4_server

    # Direct URL
    direct = await investigate_redirects(
        f"http://127.0.0.1:{port}/direct", allow_test_loopback=True
    )
    assert direct.outcome == "RESOLVED"
    assert direct.redirect_count == 0
    assert direct.summary_message == "No HTTP redirect detected. The original URL resolved directly."

    # Multi-hop with query token redaction
    multi = await investigate_redirects(
        f"http://127.0.0.1:{port}/hop1", allow_test_loopback=True
    )
    assert multi.outcome == "RESOLVED"
    assert multi.redirect_count == 2
    assert len(multi.hops) == 3
    assert "secret999" not in (multi.hops[0].location_header_redacted or "")
    assert "secret999" not in multi.hops[1].url_redacted

    # Redirect loop
    loop_res = await investigate_redirects(
        f"http://127.0.0.1:{port}/loop-a", allow_test_loopback=True
    )
    assert loop_res.outcome == "PARTIAL"
    assert loop_res.hops[-1].resolution_status == "REDIRECT_LOOP"

    # Too many redirects (> 10)
    too_many = await investigate_redirects(
        f"http://127.0.0.1:{port}/chain/1", max_redirects=10, allow_test_loopback=True
    )
    assert too_many.outcome == "PARTIAL"
    assert "Redirect limit exceeded" in too_many.summary_message

    # Missing Location header
    bad_loc = await investigate_redirects(
        f"http://127.0.0.1:{port}/bad-location", allow_test_loopback=True
    )
    assert bad_loc.outcome == "PARTIAL"
    assert bad_loc.hops[-1].resolution_status == "MALFORMED_LOCATION"

    # Timeout
    timed_out = await investigate_redirects(
        f"http://127.0.0.1:{port}/slow",
        read_timeout=0.1,
        allow_test_loopback=True,
    )
    assert timed_out.outcome == "FAILED"
    assert timed_out.hops[-1].resolution_status == "TIMEOUT"

    # Oversized response
    oversized = await investigate_redirects(
        f"http://127.0.0.1:{port}/oversized",
        max_response_bytes=512,
        allow_test_loopback=True,
    )
    assert oversized.outcome == "PARTIAL"
    assert oversized.hops[-1].resolution_status == "OVERSIZED_RESPONSE"

    # Redirect to cloud metadata blocked even when initial host is allowed
    ssrf_redir = await investigate_redirects(
        f"http://127.0.0.1:{port}/ssrf-redirect",
        allow_test_loopback=True,
    )
    assert ssrf_redir.outcome == "BLOCKED"
    assert ssrf_redir.hops[-1].resolution_status == "BLOCKED_SSRF"


def test_shortener_registry_recognition():
    reg = ShortenerRegistry()
    assert reg.is_shortener("bit.ly") is True
    assert reg.is_shortener("tinyurl.com") is True
    assert reg.is_shortener("example.com") is False


# ---------------------------------------------------------------------------
# 5. API, Durable Worker Lease Recovery, Deletion & Rate Limiting
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_api_durable_worker_and_deletion(tmp_path, local_ipv4_server):
    port, _ = local_ipv4_server
    db_file = tmp_path / "test_phase2.db"
    test_engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}")
    test_session_maker = async_sessionmaker(bind=test_engine, class_=AsyncSession, expire_on_commit=False)

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async def override_get_db():
        async with test_session_maker() as s:
            yield s

    app.dependency_overrides[get_db] = override_get_db
    scan_rate_limiter.reset()

    try:
        client = TestClient(app)

        # Reject private/loopback submission at API edge
        blocked = client.post("/api/scans", json={"url": "http://169.254.169.254/latest"})
        assert blocked.status_code == 422

        # Submit a valid public domain format, then inject a controlled local target into job for worker test
        created = client.post(
            "/api/scans",
            json={"url": "https://example.com/path?token=my_secret_token&ok=1"},
        )
        assert created.status_code == 202
        scan_data = created.json()
        scan_id = scan_data["id"]
        assert "my_secret_token" not in scan_data["submitted_url"]
        assert scan_data["sensitive_params_redacted"] == ["token"]

        # Simulate expired worker lease to verify crash recovery
        async with test_session_maker() as s:
            job = (await s.execute(
                __import__("sqlalchemy").select(ScanJob).where(ScanJob.scan_id == scan_id)
            )).scalar_one()
            job.status = "CLAIMED"
            job.locked_by = "crashed-worker-1"
            job.lease_expires_at = datetime.now(timezone.utc) - timedelta(seconds=30)
            job.ephemeral_target_url = f"http://127.0.0.1:{port}/hop1"
            await s.commit()

        # Worker reclaims expired job and processes redirects durably
        async with test_session_maker() as s:
            processed = await process_one_job(s, "recovered-worker-2", allow_test_loopback=True)
            assert processed is True

        # Verify ephemeral target scrubbed and redirects persisted
        async with test_session_maker() as s:
            job_after = (await s.execute(
                __import__("sqlalchemy").select(ScanJob).where(ScanJob.scan_id == scan_id)
            )).scalar_one()
            assert job_after.ephemeral_target_url is None
            assert job_after.status == "COMPLETED"

        redir_resp = client.get(f"/api/scans/{scan_id}/redirects")
        assert redir_resp.status_code == 200
        redir_json = redir_resp.json()
        assert redir_json["redirect_count"] == 2
        assert "secret999" not in str(redir_json)

        # Delete scan and verify cascade removal
        del_resp = client.delete(f"/api/scans/{scan_id}")
        assert del_resp.status_code == 204
        assert client.get(f"/api/scans/{scan_id}").status_code == 404

        # Rate limiter enforcement check
        scan_rate_limiter.reset()
        original_max = scan_rate_limiter.max_requests
        scan_rate_limiter.max_requests = 2
        try:
            assert client.post("/api/scans", json={"url": "https://example.com/1"}).status_code == 202
            assert client.post("/api/scans", json={"url": "https://example.com/2"}).status_code == 202
            limited = client.post("/api/scans", json={"url": "https://example.com/3"})
            assert limited.status_code == 429
            assert "retry-after" in limited.headers
        finally:
            scan_rate_limiter.max_requests = original_max
    finally:
        app.dependency_overrides.clear()
        await test_engine.dispose()
