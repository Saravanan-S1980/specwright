"""Session 30: the proxy that is the builder container's only way out (docker/egress_proxy.py)."""

import asyncio
import importlib.util

import pytest

from app.demo.replay import REPO

spec = importlib.util.spec_from_file_location("egress_proxy", REPO / "docker" / "egress_proxy.py")
proxy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proxy)

ALLOW = proxy.allowed_hosts("registry.npmjs.org, API.anthropic.com")


@pytest.mark.parametrize("method,target,ok", [
    ("CONNECT", "registry.npmjs.org:443", True),
    ("CONNECT", "api.anthropic.com:443", True),  # case doesn't matter
    ("CONNECT", "REGISTRY.NPMJS.ORG:443", True),
    ("CONNECT", "evil.example.com:443", False),  # not listed
    ("CONNECT", "registry.npmjs.org:80", False),  # right host, wrong port
    ("CONNECT", "registry.npmjs.org:22", False),
    ("CONNECT", "sub.registry.npmjs.org:443", False),  # exact names only
    ("CONNECT", "npmjs.org:443", False),
    ("CONNECT", "registry.npmjs.org.evil.com:443", False),
    ("CONNECT", "93.184.216.34:443", False),  # an IP address that isn't listed
    ("CONNECT", "127.0.0.1:443", False),
    ("CONNECT", "registry.npmjs.org", False),  # no port
    ("GET", "http://registry.npmjs.org/left-pad", False),  # plain HTTP is never tunnelled
    ("POST", "http://api.anthropic.com/v1/messages", False),
])
def test_the_allowlist_rule(method, target, ok):
    assert proxy.decide(method, target, ALLOW)[0] is ok


def test_an_empty_allowlist_allows_nothing():
    assert proxy.decide("CONNECT", "registry.npmjs.org:443", proxy.allowed_hosts(""))[0] is False


def _run(coro):
    return asyncio.run(asyncio.wait_for(coro, 20))


async def _ask(port: int, request: bytes) -> bytes:
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    writer.write(request)
    await writer.drain()
    answer = await asyncio.wait_for(reader.readline(), 5)
    writer.close()
    return answer


def test_a_real_tunnel_opens_for_an_allowed_host_and_is_refused_for_the_rest(monkeypatch):
    """The proxy is run for real, in this process, in front of a small echo server standing in for the npm registry."""
    async def scenario():
        async def echo(reader, writer):
            writer.write(b"hello from upstream\n")
            await writer.drain()
            writer.close()

        upstream = await asyncio.start_server(echo, "127.0.0.1", 0)
        upstream_port = upstream.sockets[0].getsockname()[1]
        monkeypatch.setattr(proxy, "ALLOWED_PORT", upstream_port)  # the real port is 443; a test can't bind that
        monkeypatch.setattr(proxy, "decide", lambda m, t, a, port=upstream_port, _real=proxy.decide: _real(m, t, a, port))
        ready = asyncio.get_running_loop().create_future()
        task = asyncio.create_task(proxy.serve(proxy.allowed_hosts("127.0.0.1"), 0, ready))
        port = await ready

        reader, writer = await asyncio.open_connection("127.0.0.1", port)
        writer.write(f"CONNECT 127.0.0.1:{upstream_port} HTTP/1.1\r\nHost: x\r\n\r\n".encode())
        await writer.drain()
        assert b"200" in await asyncio.wait_for(reader.readline(), 5)
        await reader.readline()  # the blank line that ends the answer
        assert await asyncio.wait_for(reader.readline(), 5) == b"hello from upstream\n"  # the tunnel carried the upstream's bytes
        writer.close()

        assert b"403" in await _ask(port, f"CONNECT 127.0.0.1:{upstream_port + 1} HTTP/1.1\r\n\r\n".encode())  # wrong port
        assert b"403" in await _ask(port, f"CONNECT example.com:{upstream_port} HTTP/1.1\r\n\r\n".encode())  # wrong host
        assert b"405" in await _ask(port, b"GET http://127.0.0.1/ HTTP/1.1\r\n\r\n")  # not a tunnel
        task.cancel()
        upstream.close()

    _run(scenario())
