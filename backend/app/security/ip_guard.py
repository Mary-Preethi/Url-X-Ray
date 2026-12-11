from __future__ import annotations

import asyncio
import ipaddress
import socket
from dataclasses import dataclass

import dns.asyncresolver
import dns.exception
import dns.rdatatype


class SSRFBlockedError(Exception):
    """Raised when an outbound target resolves to a blocked or non-public IP address."""


class HostResolutionError(Exception):
    """Raised when a hostname cannot be resolved to any usable A/AAAA record."""


# Explicit non-public / unsafe IPv4 networks for outbound scanner connections.
_BLOCKED_IPV4_NETWORKS = (
    ipaddress.IPv4Network("0.0.0.0/8"),         # Unspecified / "this network"
    ipaddress.IPv4Network("10.0.0.0/8"),        # RFC 1918 private
    ipaddress.IPv4Network("100.64.0.0/10"),     # CGNAT / shared address space
    ipaddress.IPv4Network("127.0.0.0/8"),       # Loopback
    ipaddress.IPv4Network("169.254.0.0/16"),    # Link-local & cloud metadata (169.254.169.254)
    ipaddress.IPv4Network("172.16.0.0/12"),     # RFC 1918 private
    ipaddress.IPv4Network("192.0.0.0/24"),      # IETF protocol assignments
    ipaddress.IPv4Network("192.0.2.0/24"),      # TEST-NET-1 documentation
    ipaddress.IPv4Network("192.88.99.0/24"),    # 6to4 relay anycast
    ipaddress.IPv4Network("192.168.0.0/16"),    # RFC 1918 private
    ipaddress.IPv4Network("198.18.0.0/15"),     # Benchmarking
    ipaddress.IPv4Network("198.51.100.0/24"),   # TEST-NET-2 documentation
    ipaddress.IPv4Network("203.0.113.0/24"),    # TEST-NET-3 documentation
    ipaddress.IPv4Network("224.0.0.0/4"),       # Multicast
    ipaddress.IPv4Network("240.0.0.0/4"),       # Reserved / future use + broadcast
)

# Explicit non-public / unsafe IPv6 networks for outbound scanner connections.
_BLOCKED_IPV6_NETWORKS = (
    ipaddress.IPv6Network("::/128"),            # Unspecified
    ipaddress.IPv6Network("::1/128"),           # Loopback
    ipaddress.IPv6Network("::ffff:0:0/96"),     # IPv4-mapped IPv6 (checked via mapped IPv4 too)
    ipaddress.IPv6Network("64:ff9b::/96"),      # NAT64
    ipaddress.IPv6Network("64:ff9b:1::/48"),    # Local-use NAT64
    ipaddress.IPv6Network("100::/64"),          # Discard-only
    ipaddress.IPv6Network("2001::/32"),         # Teredo tunneling
    ipaddress.IPv6Network("2001:db8::/32"),     # Documentation
    ipaddress.IPv6Network("2002::/16"),         # 6to4
    ipaddress.IPv6Network("fc00::/7"),          # Unique local addresses (ULA)
    ipaddress.IPv6Network("fe80::/10"),         # Link-local
    ipaddress.IPv6Network("ff00::/8"),          # Multicast
)


@dataclass(frozen=True)
class ValidatedCandidateIP:
    address: str
    version: int  # 4 or 6


def parse_ip_literal(value: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    stripped = value.strip()
    if stripped.startswith("[") and stripped.endswith("]"):
        stripped = stripped[1:-1]
    # Reject zone identifiers in IPv6 literals (e.g. fe80::1%eth0)
    if "%" in stripped:
        return None
    try:
        return ipaddress.ip_address(stripped)
    except ValueError:
        return None


def validate_outbound_ip(ip_str: str, *, allow_test_loopback: bool = False) -> ValidatedCandidateIP:
    """Validate an A/AAAA address strictly before allowing an outbound socket connection."""
    stripped = ip_str.strip()
    if stripped.startswith("[") and stripped.endswith("]"):
        stripped = stripped[1:-1]
    if "%" in stripped:
        raise SSRFBlockedError("IPv6 zone identifiers are prohibited.")

    try:
        addr = ipaddress.ip_address(stripped)
    except ValueError as exc:
        raise SSRFBlockedError("Invalid IP address format.") from exc

    if allow_test_loopback and addr.is_loopback:
        return ValidatedCandidateIP(address=str(addr), version=addr.version)

    if isinstance(addr, ipaddress.IPv4Address):
        for net in _BLOCKED_IPV4_NETWORKS:
            if addr in net:
                raise SSRFBlockedError(f"Blocked non-public IPv4 destination: {addr}")
        if not addr.is_global:
            raise SSRFBlockedError(f"Blocked non-global IPv4 destination: {addr}")
        return ValidatedCandidateIP(address=str(addr), version=4)

    # IPv6 handling: unwrap IPv4-mapped addresses and reject tunneling/private ranges
    if addr.ipv4_mapped is not None:
        validate_outbound_ip(str(addr.ipv4_mapped), allow_test_loopback=allow_test_loopback)
        raise SSRFBlockedError(f"Blocked IPv4-mapped IPv6 destination: {addr}")

    for net in _BLOCKED_IPV6_NETWORKS:
        if addr in net:
            raise SSRFBlockedError(f"Blocked non-public IPv6 destination: {addr}")
    if not addr.is_global:
        raise SSRFBlockedError(f"Blocked non-global IPv6 destination: {addr}")

    return ValidatedCandidateIP(address=str(addr), version=6)


async def resolve_and_validate_outbound_ips(
    hostname: str,
    *,
    resolver: dns.asyncresolver.Resolver | None = None,
    allow_test_loopback: bool = False,
) -> list[ValidatedCandidateIP]:
    """Resolve A and AAAA records for an outbound host and validate every returned IP.

    Only A and AAAA records are validated here because only they are candidates for
    outbound TCP/TLS connections. Informational MX, NS, TXT, and CNAME records are
    handled independently by dns_intelligence.
    """
    clean_host = hostname.strip().rstrip(".")
    if not clean_host:
        raise HostResolutionError("Empty hostname.")

    lower_host = clean_host.lower()
    if not allow_test_loopback and (
        lower_host == "localhost"
        or lower_host.endswith(".localhost")
        or lower_host.endswith(".local")
        or lower_host.endswith(".internal")
    ):
        raise SSRFBlockedError(f"Blocked internal hostname: {clean_host}")

    # Direct IP literal
    literal = parse_ip_literal(clean_host)
    if literal is not None:
        return [validate_outbound_ip(str(literal), allow_test_loopback=allow_test_loopback)]

    if allow_test_loopback and lower_host == "localhost":
        return [ValidatedCandidateIP(address="127.0.0.1", version=4)]

    dns_client = resolver or dns.asyncresolver.Resolver()
    dns_client.lifetime = 4.0

    raw_ips: list[str] = []
    for rdtype in ("A", "AAAA"):
        try:
            answer = await dns_client.resolve(clean_host, rdtype)
            for rdata in answer:
                raw_ips.append(rdata.to_text())
        except (dns.asyncresolver.NoAnswer, dns.asyncresolver.NXDOMAIN, dns.exception.Timeout):
            continue
        except dns.exception.DNSException:
            continue

    if not raw_ips:
        # Fallback to system getaddrinfo only when dnspython found nothing (e.g. hosts in test env)
        if allow_test_loopback:
            try:
                loop = asyncio.get_running_loop()
                infos = await loop.getaddrinfo(clean_host, None, type=socket.SOCK_STREAM)
                for info in infos:
                    ip_val = info[4][0].split("%")[0]
                    if ip_val not in raw_ips:
                        raw_ips.append(ip_val)
            except OSError:
                pass

    if not raw_ips:
        raise HostResolutionError(f"Hostname resolved no A or AAAA records: {clean_host}")

    validated: list[ValidatedCandidateIP] = []
    # Validate EVERY returned address; if any record points to an internal range, reject the host.
    for ip_text in raw_ips:
        candidate = validate_outbound_ip(ip_text, allow_test_loopback=allow_test_loopback)
        if candidate not in validated:
            validated.append(candidate)

    return validated
