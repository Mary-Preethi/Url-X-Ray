from __future__ import annotations

import ssl
import typing

import anyio
import httpcore
import httpx
from httpcore._backends.anyio import AnyIOBackend, AnyIOStream
from httpcore._backends.base import SOCKET_OPTION, AsyncNetworkBackend, AsyncNetworkStream
from httpcore._exceptions import ConnectError, ConnectTimeout, map_exceptions
from httpx._transports.default import AsyncResponseStream, map_httpcore_exceptions

from app.security.ip_guard import validate_outbound_ip


class PinnedAsyncNetworkBackend(AsyncNetworkBackend):
    """Custom httpcore network backend that connects TCP directly to a pre-validated IP.

    Eliminates TOCTOU DNS rebinding by bypassing OS DNS resolution at socket connect time
    while leaving the original hostname intact for TLS SNI and the HTTP Host header.
    """

    def __init__(
        self,
        pinned_ip: str,
        *,
        allow_test_loopback: bool = False,
        fallback_backend: AsyncNetworkBackend | None = None,
    ) -> None:
        self.pinned_ip = pinned_ip
        self.allow_test_loopback = allow_test_loopback
        self._inner = fallback_backend or AnyIOBackend()
        self.connected_peers: list[tuple[str, int]] = []

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options: typing.Iterable[SOCKET_OPTION] | None = None,
    ) -> AsyncNetworkStream:
        # Re-verify the pinned IP immediately prior to opening the TCP socket.
        validated = validate_outbound_ip(
            self.pinned_ip,
            allow_test_loopback=self.allow_test_loopback,
        )

        if socket_options is None:
            socket_options = []

        exc_map = {
            TimeoutError: ConnectTimeout,
            OSError: ConnectError,
            anyio.BrokenResourceError: ConnectError,
        }
        with map_exceptions(exc_map):
            with anyio.fail_after(timeout):
                stream: anyio.abc.ByteStream = await anyio.connect_tcp(
                    remote_host=validated.address,
                    remote_port=port,
                    local_host=local_address,
                )
                for option in socket_options:
                    stream._raw_socket.setsockopt(*option)  # type: ignore[attr-defined]

        wrapped = AnyIOStream(stream)
        peer = wrapped.get_extra_info("server_addr")
        if isinstance(peer, tuple) and len(peer) >= 2:
            self.connected_peers.append((str(peer[0]), int(peer[1])))
        return wrapped

    async def connect_unix_socket(
        self,
        path: str,
        timeout: float | None = None,
        socket_options: typing.Iterable[SOCKET_OPTION] | None = None,
    ) -> AsyncNetworkStream:
        raise ConnectError("Unix domain sockets are prohibited by scanner security policy.")

    async def sleep(self, seconds: float) -> None:
        await self._inner.sleep(seconds)


class PinnedAsyncHTTPTransport(httpx.AsyncBaseTransport):
    """httpx transport backed by PinnedAsyncNetworkBackend for a single validated hop IP."""

    def __init__(
        self,
        pinned_ip: str,
        *,
        verify: ssl.SSLContext | bool = True,
        allow_test_loopback: bool = False,
        http1: bool = True,
        http2: bool = False,
    ) -> None:
        self.backend = PinnedAsyncNetworkBackend(
            pinned_ip=pinned_ip,
            allow_test_loopback=allow_test_loopback,
        )
        ssl_context = httpx.create_ssl_context(verify=verify)
        self._pool = httpcore.AsyncConnectionPool(
            ssl_context=ssl_context,
            max_connections=2,
            max_keepalive_connections=0,
            http1=http1,
            http2=http2,
            retries=0,
            network_backend=self.backend,
        )

    async def __aenter__(self) -> PinnedAsyncHTTPTransport:
        await self._pool.__aenter__()
        return self

    async def __aexit__(self, exc_type=None, exc_value=None, traceback=None) -> None:
        with map_httpcore_exceptions():
            await self._pool.__aexit__(exc_type, exc_value, traceback)

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        assert isinstance(request.stream, httpx.AsyncByteStream)
        req = httpcore.Request(
            method=request.method,
            url=httpcore.URL(
                scheme=request.url.raw_scheme,
                host=request.url.raw_host,
                port=request.url.port,
                target=request.url.raw_path,
            ),
            headers=request.headers.raw,
            content=request.stream,
            extensions=request.extensions,
        )
        with map_httpcore_exceptions():
            resp = await self._pool.handle_async_request(req)

        assert isinstance(resp.stream, typing.AsyncIterable)
        return httpx.Response(
            status_code=resp.status,
            headers=resp.headers,
            stream=AsyncResponseStream(resp.stream),
            extensions=resp.extensions,
        )

    async def aclose(self) -> None:
        await self._pool.aclose()
