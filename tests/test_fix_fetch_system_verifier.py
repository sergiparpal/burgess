"""0.38.19: a fetched source's certificate is checked by the operating system's own verifier.

End-to-end run of 2026-11-25 on Windows: `/burgess:kg-sources` fetched two pages of law.cornell.edu and the engine
refused both with «[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer
certificate». The same fetch from the same Python worked minutes later. Python's default context reads a snapshot of
the Windows certificate store; Windows installs many roots and intermediates only when its own verifier first meets a
site that needs them, so a site is refused until something else on the machine has visited it.

`evidence._urlopen` now passes a `truststore` context (the system verifier: CryptoAPI on Windows, the Security
framework on macOS, the system store on Linux), and falls back to Python's default where truststore cannot be
imported. The suite never touches the network: these tests check which context the opener is given.
"""
from __future__ import annotations

import re
import ssl
import sys
import urllib.request
from pathlib import Path

import pytest

from kg_engine import evidence

REPO = Path(__file__).resolve().parents[1]
PYPROJECT = (REPO / "pyproject.toml").read_text(encoding="utf-8")
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")

truststore = pytest.importorskip("truststore")   # a dependency since 0.38.19; skips only in a venv without it


@pytest.fixture
def opened(monkeypatch):
    """What `urllib.request.urlopen` is called with, instead of the network."""
    calls = []

    class Resp:
        headers = type("H", (), {"get_content_type": lambda self: "text/plain",
                                 "get_content_charset": lambda self: "utf-8"})()

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self, n):
            return b"hola"

        def geturl(self):
            return "https://example.org/a"

    def urlopen(req, timeout=None, context=None):
        calls.append({"url": req.full_url, "timeout": timeout, "context": context})
        return Resp()

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    return calls


def test_a_fetch_asks_the_system_verifier(opened):
    got = evidence.fetch("https://example.org/a")
    assert got.data == b"hola"
    ctx = opened[0]["context"]
    assert isinstance(ctx, truststore.SSLContext)
    assert ctx.verify_mode == ssl.CERT_REQUIRED and ctx.check_hostname is True


def test_without_truststore_python_still_verifies(opened, monkeypatch):
    monkeypatch.setitem(sys.modules, "truststore", None)   # an import that fails, as in a venv without it
    evidence.fetch("https://example.org/a")
    ctx = opened[0]["context"]
    assert not isinstance(ctx, truststore.SSLContext)
    assert isinstance(ctx, ssl.SSLContext)
    assert ctx.verify_mode == ssl.CERT_REQUIRED and ctx.check_hostname is True


def test_a_truststore_the_platform_refuses_falls_back_too(opened, monkeypatch):
    def refused(*a, **k):
        raise OSError("blocked by the platform")
    monkeypatch.setattr(truststore, "SSLContext", refused)
    evidence.fetch("https://example.org/a")
    assert isinstance(opened[0]["context"], ssl.SSLContext)
    assert opened[0]["context"].verify_mode == ssl.CERT_REQUIRED


def test_the_catalogue_search_goes_through_the_same_opener():
    """`openalex_search` and `fetch` share `_urlopen`, so both verify the same way."""
    import inspect
    assert "_urlopen(" in inspect.getsource(evidence._openalex_get)
    assert "_urlopen(" in inspect.getsource(evidence.fetch)
    assert "context=_ssl_context()" in inspect.getsource(evidence._urlopen)


def test_it_is_a_declared_dependency():
    # A core dependency, not an extra, from 0.10 and below 1. The floor itself may move: Dependabot raises it to
    # the release CI already installs (truststore 0.10.5 on 2026-12-28), and when this test asked for the literal
    # "truststore>=0.10,<1" that bump failed on every leg.
    deps = re.search(r"^dependencies = \[\n(.*?)^\]", PYPROJECT, re.M | re.S)
    assert deps, "pyproject.toml has no dependencies list"
    floors = re.findall(r'^\s*"truststore>=(\d+)\.(\d+)(?:\.\d+)*,<1",', deps.group(1), re.M)
    assert len(floors) == 1, "truststore is not a core dependency of the form truststore>=X.Y,<1"
    assert tuple(int(part) for part in floors[0]) >= (0, 10), f"truststore's floor is below 0.10: {floors[0]}"


def test_the_reference_says_who_checks_a_certificate():
    flat = " ".join(TOOLS.split())
    assert "A page's certificate is checked by the operating system's own verifier (0.38.19, `truststore`)" in flat
