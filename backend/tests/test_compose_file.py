"""Session 30: docker-compose.yml says what ADR 0044 says. If someone edits the network or the keys, these fail.

Nothing here starts docker. It reads the file and checks the claims the README and the ADR make about the builder's fence.
"""

import re

import pytest
import yaml

from app.demo.replay import REPO

compose = yaml.safe_load((REPO / "docker-compose.yml").read_text(encoding="utf-8"))
services = compose["services"]


def env_of(name: str) -> dict:
    env = services[name].get("environment", {})
    return env if isinstance(env, dict) else dict(item.split("=", 1) for item in env)


def test_the_four_things_the_brief_asks_for_are_there():
    assert {"api", "web", "mcp", "builder"} <= set(services)


def test_the_builder_has_no_route_out_except_the_proxy():
    assert services["builder"]["networks"] == ["sandbox"]  # on the internal network and no other
    assert compose["networks"]["sandbox"]["internal"] is True  # a network with no route to the internet
    assert "ports" not in services["builder"]  # nothing outside docker can reach it either
    both = [name for name, s in services.items() if {"sandbox", "outside"} <= set(s.get("networks", []))]
    assert both == ["egress"]  # the proxy is the only container in both worlds
    assert "outside" in compose["networks"]


def test_the_builder_is_told_to_use_the_proxy_and_the_proxy_allows_two_hosts_only():
    env = env_of("builder")
    assert env["HTTPS_PROXY"] == "http://egress:3128" and "localhost" in env["NO_PROXY"]
    assert env_of("egress")["EGRESS_ALLOW"] == "registry.npmjs.org,api.anthropic.com"


def test_the_builder_holds_only_the_model_key():
    env = env_of("builder")
    assert "SPECWRIGHT_API_KEY" in env and "VOYAGE_API_KEY" not in env
    assert env_of("web") == {} and env_of("egress").keys() == {"EGRESS_ALLOW"}  # the web app and the proxy hold no key


def test_the_api_and_mcp_only_read_the_prototypes_the_builder_writes():
    for name in ("api", "mcp"):
        assert "prototypes:/prototypes:ro" in services[name]["volumes"]
        assert env_of(name)["SPECWRIGHT_BUILDER_URL"] == "http://builder:9000"
    assert "prototypes:/prototypes" in services["builder"]["volumes"]  # read-write, by the one that writes


def test_every_published_port_is_on_this_computer_only():
    """The API has no login and spends the keys in .env, so it must not be reachable from the network."""
    published = [p for s in services.values() for p in s.get("ports", [])]
    assert published and all(p.startswith("127.0.0.1:") for p in published)


def test_no_key_is_written_into_the_file_and_none_is_baked_into_an_image():
    text = (REPO / "docker-compose.yml").read_text(encoding="utf-8")
    assert not re.search(r"sk-ant-|pa-[A-Za-z0-9]{8,}", text)
    assert re.search(r"^\.env$", (REPO / ".dockerignore").read_text(encoding="utf-8"), re.M)
    assert "env_file" not in text  # keys are handed over one service at a time, by name
    for dockerfile in (REPO / "docker").glob("*.Dockerfile"):
        assert not re.search(r"COPY\s+\.env|ARG\s+\w*KEY|ENV\s+\w*KEY", dockerfile.read_text(encoding="utf-8"), re.I), dockerfile.name


@pytest.mark.parametrize("name", ["api", "web", "mcp", "builder", "egress"])
def test_every_container_drops_its_privileges(name):
    assert services[name]["cap_drop"] == ["ALL"] and "no-new-privileges:true" in services[name]["security_opt"]


def test_the_dockerfiles_the_compose_file_names_exist():
    for service in services.values():
        build = service.get("build")
        assert build is None or (REPO / build["dockerfile"]).is_file()


def test_the_mcp_server_listens_over_http_inside_the_container():
    env = env_of("mcp")
    assert env["SPECWRIGHT_MCP_TRANSPORT"] == "streamable-http" and env["SPECWRIGHT_MCP_HOST"] == "0.0.0.0"
