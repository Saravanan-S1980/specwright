"""A tiny proxy that lets the prototype builder reach two hosts and nothing else. Session 30, ADR 0044.

    EGRESS_ALLOW=registry.npmjs.org,api.anthropic.com python docker/egress_proxy.py      (listens on 3128)

The builder container sits on a docker network with no route to the internet. Its only way out is this proxy, which also
sits on a network that has one. A program in the builder (`npm`, the model harness) is told about it through HTTPS_PROXY.

It does one thing: it opens an HTTPS tunnel (CONNECT) to port 443 of a host on the allowlist. Any other host, any other
port and any other kind of request is answered with 403 or 405 and written to the log. It can't read what goes through a
tunnel, because that is encrypted end to end. Standard library only, so the image is just Python.
"""

import asyncio
import os

LISTEN_PORT = int(os.environ.get("EGRESS_PORT", "3128"))
ALLOWED_PORT = int(os.environ.get("EGRESS_ALLOW_PORT", "443"))  # only a test changes this


def allowed_hosts(raw: str) -> frozenset[str]:
    return frozenset(h.strip().lower() for h in raw.split(",") if h.strip())


def decide(method: str, target: str, allow: frozenset[str], port: int = ALLOWED_PORT) -> tuple[bool, str, int, str]:
    """(allowed, host, port, reason) for one request line. Pure, so the rule can be tested without a network."""
    if method != "CONNECT":
        return False, "", 0, f"{method} is not allowed: only HTTPS tunnels (CONNECT)"
    host, _, number = target.rpartition(":")
    host = host.strip("[]").lower()
    if not number.isdigit() or int(number) != port:
        return False, host, 0, f"port {number!r} is not allowed (only {port})"
    if host not in allow:  # an exact name: no wildcards, no subdomains, no IP addresses unless someone lists one
        return False, host, int(number), f"{host} is not on the allowlist"
    return True, host, int(number), "allowed"


async def _pipe(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()
    except (ConnectionError, asyncio.CancelledError):
        pass
    finally:
        writer.close()


async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter, allow: frozenset[str]) -> None:
    try:
        line = (await asyncio.wait_for(reader.readline(), 10)).decode("latin-1").strip()
        while (await asyncio.wait_for(reader.readline(), 10)) not in (b"\r\n", b"\n", b""):
            pass  # the request's headers: nothing in them matters to the decision
        parts = line.split(" ")
        method, target = (parts[0], parts[1]) if len(parts) >= 2 else ("", "")
        ok, host, port, reason = decide(method, target, allow)
        print(f"{'ALLOW' if ok else 'REFUSE'} {method} {target}: {reason}", flush=True)
        if not ok:
            writer.write(f"HTTP/1.1 {405 if method != 'CONNECT' else 403} Refused\r\nContent-Length: 0\r\n\r\n".encode())
            await writer.drain()
            return
        up_reader, up_writer = await asyncio.wait_for(asyncio.open_connection(host, port), 15)
        writer.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
        await writer.drain()
        await asyncio.gather(_pipe(reader, up_writer), _pipe(up_reader, writer))
    except (OSError, asyncio.TimeoutError) as exc:
        print(f"ERROR {exc!r}", flush=True)
        try:
            writer.write(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n")
            await writer.drain()
        except OSError:
            pass
    finally:
        writer.close()


async def serve(allow: frozenset[str], port: int = LISTEN_PORT, ready: asyncio.Future | None = None) -> None:
    server = await asyncio.start_server(lambda r, w: handle(r, w, allow), "0.0.0.0", port)
    if ready is not None:
        ready.set_result(server.sockets[0].getsockname()[1])
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    hosts = allowed_hosts(os.environ.get("EGRESS_ALLOW", ""))
    if not hosts:
        raise SystemExit("EGRESS_ALLOW is empty. Refusing to start a proxy that allows nothing, or, worse, something by mistake.")
    print(f"Egress proxy on :{LISTEN_PORT}, allowing HTTPS to {', '.join(sorted(hosts))}", flush=True)
    asyncio.run(serve(hosts))
