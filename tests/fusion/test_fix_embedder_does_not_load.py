"""0.38.13: a package an embedder needs that is installed and does not load is not reported as missing (I9).

Found on 2026-12-16 on the Windows install, while reviewing the update to model2vec 0.12.1. Smart App Control refused
the library's native file, ``model2vec_rs.pyd``, in the installed version and in the new one alike. The divergence
layer answered «the 'model2vec' package is not installed in the engine venv. Re-run provisioning», and the bootstrap
probe's line in provision.log said `/burgess:kg-diverge` would fail «until provisioned». The package was there, and its
venv was current, so a provision would have done nothing.

Windows gives no code to tell the refusal by (the error's ``winerror`` is None), and its text comes in the system's
language. What tells the two cases apart is the error's type: a package that is not there raises
``ModuleNotFoundError`` under its own name, and any other ``ImportError`` comes from something that was found.

scikit-learn, which only the ``hash`` embedder needs, had the same message. Refusing in turn each of the 90 compiled
files behind it, SciPy's most of them, gave «not installed» for 30. The other 60 gave the bare loader's error: the guard
imported ``sklearn`` alone, and those load with the submodule the embedder uses.

The stand-ins below have the real packages' shape: ``model2vec`` imports its native library as it is imported itself.
"""
from __future__ import annotations

import importlib
import importlib.machinery
import importlib.util
import os
import sys
from pathlib import Path

import pytest

from kg_engine.divergence import embed, pipeline
from kg_engine.divergence.config import ConfigError
from kg_engine.divergence.embed import HashingEmbedder, StaticEmbedder
from kg_engine.server import _scrub_error_text

REPO = Path(__file__).resolve().parents[2]
COMMAND = (REPO / "commands" / "kg-diverge.md").read_text(encoding="utf-8")
PACKAGES = ("model2vec", "model2vec_rs")

# The refusal as Windows gave it on 2026-12-16, word for word.
REFUSED_BY_WINDOWS = ("DLL load failed while importing model2vec_rs: Una directiva de Control de aplicaciones bloqueó "
                      "este archivo.")

MODEL = '''\
import zlib

import model2vec_rs
import numpy as np


class StaticModel:
    dim = 256

    @classmethod
    def from_pretrained(cls, name):
        return cls()

    def encode(self, texts):
        rows = [np.random.default_rng(zlib.crc32(t.encode())).normal(size=self.dim) for t in texts]
        return np.asarray(rows, dtype=np.float32)
'''
NATIVE = "from .model2vec_rs import *\n"  # model2vec_rs/__init__.py: the native file sits beside it


def _load_bootstrap():
    spec = importlib.util.spec_from_file_location("kg_bootstrap_embedder", REPO / "scripts" / "bootstrap.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bootstrap = _load_bootstrap()


def _raises(error: str, kind: str = "ImportError", name: str = "model2vec_rs") -> str:
    """The source of a module whose import fails with this error."""
    return f"raise {kind}({error!r}, name={name!r})\n"


def _install(site: Path, native: str = "", file: bytes | None = None) -> None:
    """Install the stand-ins in ``site``: ``native`` is model2vec_rs/__init__.py, ``file`` its native file, if any."""
    for package, sources in (("model2vec", {"__init__.py": "from model2vec.model import StaticModel\n",
                                            "model.py": MODEL}),
                             ("model2vec_rs", {"__init__.py": native})):
        (site / package).mkdir(parents=True, exist_ok=True)
        for name, text in sources.items():
            (site / package / name).write_text(text, encoding="utf-8")
    if file is not None:
        (site / "model2vec_rs" / f"model2vec_rs{importlib.machinery.EXTENSION_SUFFIXES[0]}").write_bytes(file)
    importlib.invalidate_caches()


def _forget(*packages: str) -> None:
    """Forget every loaded model2vec (or ``packages``), as a new server process would."""
    for name in [m for m in sys.modules if m.partition(".")[0] in (packages or PACKAGES)]:
        del sys.modules[name]


@pytest.fixture
def site(tmp_path, monkeypatch):
    """A folder ahead of site-packages, where a test installs its stand-ins; the real model2vec comes back after."""
    folder = tmp_path / "site-packages"
    folder.mkdir()
    for name in [m for m in sys.modules if m.partition(".")[0] in PACKAGES]:
        monkeypatch.delitem(sys.modules, name)
    monkeypatch.delenv("KG_DATA", raising=False)  # _load would point HF_HOME into it
    monkeypatch.setenv("KG_DIVERGE_EMBEDDER", "static")
    monkeypatch.syspath_prepend(str(folder))
    embed.reset_cache()
    yield folder
    embed.reset_cache()
    _forget()


def _refusal() -> tuple[str, BaseException]:
    """What the embedder tells the session, and the import error behind it."""
    with pytest.raises(ConfigError) as exc:
        StaticEmbedder().embed(["one idea"])
    assert exc.value.__cause__ is not None
    return str(exc.value), exc.value.__cause__


# --------------------------------------------------------------------------- the embedder's message


def test_a_native_file_the_loader_refuses_is_installed_not_missing(site):
    """The system's own loader refuses the file here, whatever the platform: it is no library."""
    _install(site, NATIVE, file=b"not a native library\n" * 64)
    message, cause = _refusal()
    assert type(cause) is ImportError, "the file was found, so this is no ModuleNotFoundError"
    assert "the 'model2vec' package is installed in the engine venv but does not load" in message
    assert "not installed" not in message
    assert f"ImportError: {cause}" in message


def test_windows_refusal_is_quoted_with_what_to_do(site):
    _install(site, _raises(REFUSED_BY_WINDOWS))
    message, _ = _refusal()
    assert "not installed" not in message
    assert f"ImportError: {REFUSED_BY_WINDOWS}" in message
    assert "Smart App Control, which refuses unsigned files on and off, so try again later" in message
    assert "Re-running provisioning does not fix it" in message
    assert "KG_DIVERGE_EMBEDDER=hash" in message
    assert "only where no vectors are stored yet, such as a new idea project or session" in message
    assert "Convergence (kg_*) tools are unaffected" in message


def test_a_library_model2vec_needs_is_not_a_missing_model2vec(site):
    """Its native file deleted, by an antivirus say. A ModuleNotFoundError too, under another name."""
    _install(site, NATIVE)
    message, cause = _refusal()
    assert isinstance(cause, ModuleNotFoundError) and cause.name == "model2vec_rs.model2vec_rs"
    assert "is installed in the engine venv but does not load" in message
    assert f"ModuleNotFoundError: {cause}" in message


def test_a_missing_model2vec_keeps_its_message(monkeypatch):
    monkeypatch.setitem(sys.modules, "model2vec", None)  # simulate not installed
    message, cause = _refusal()
    assert isinstance(cause, ModuleNotFoundError) and cause.name == "model2vec"
    assert message == (
        "divergence embedder unavailable: the 'model2vec' package is not installed in the engine venv. Re-run "
        "provisioning (the SessionStart hook, or `python scripts/bootstrap.py`), or set KG_DIVERGE_EMBEDDER=hash for "
        "the deterministic offline embedder. Convergence (kg_*) tools are unaffected.")


def test_a_path_in_the_error_takes_none_of_the_advice_with_it(site):
    """The session reads the message through the path redaction (§1.9), which drops what follows a Windows path on
    its line. The error is quoted last, so there is nothing after it to lose."""
    _install(site, _raises(r"cannot load C:\Users\Ana Ruiz\.venv\model2vec_rs.pyd"))
    message, _ = _refusal()
    advice, _, _ = message.partition("cannot load")
    shown = _scrub_error_text(message)
    assert shown == f"{advice}cannot load <path>"
    assert "try again later" in advice and "KG_DIVERGE_EMBEDDER=hash" in advice and "(kg_*)" in advice


# --------------------------------------------------------------------------- scikit-learn, for the hash embedder

NO_HASHING = "DLL load failed while importing _hashing_fast: refused"
# SciPy and scikit-learn catch the loader's error and raise one of their own, whose advice is to install again.
BY_SCIPY = f'''\
try:
    raise ImportError({NO_HASHING!r})
except ImportError as e:
    raise ImportError("The `scipy` install you are using seems to be broken, please try reinstalling.") from e
'''
BY_SKLEARN = f'''\
try:
    raise ImportError({NO_HASHING!r})
except ImportError:
    raise ImportError("It seems that scikit-learn has not been built correctly.")
'''


@pytest.fixture
def sklearn(tmp_path, monkeypatch):
    """Installs a stand-in scikit-learn ahead of the real one, which comes back after."""
    for name in [m for m in sys.modules if m.partition(".")[0] == "sklearn"]:
        monkeypatch.delitem(sys.modules, name)
    monkeypatch.syspath_prepend(str(tmp_path / "site-packages"))

    def install(at_import: str = "", at_submodule: str = "") -> None:
        folder = tmp_path / "site-packages" / "sklearn"
        (folder / "feature_extraction").mkdir(parents=True)
        (folder / "__init__.py").write_text(at_import, encoding="utf-8")
        (folder / "feature_extraction" / "__init__.py").write_text("", encoding="utf-8")
        (folder / "feature_extraction" / "text.py").write_text(at_submodule, encoding="utf-8")
        importlib.invalidate_caches()
    yield install
    _forget("sklearn")


def _hash_refusal() -> str:
    with pytest.raises(ConfigError) as exc:
        HashingEmbedder()
    return str(exc.value)


@pytest.mark.parametrize("sources", [
    pytest.param({"at_import": _raises(NO_HASHING, name="sklearn")}, id="with sklearn"),
    pytest.param({"at_submodule": _raises(NO_HASHING, name="sklearn")}, id="with the submodule"),
    pytest.param({"at_submodule": BY_SCIPY}, id="reported by SciPy"),
    pytest.param({"at_import": BY_SKLEARN}, id="reported by scikit-learn"),
])
def test_a_refused_scikit_learn_is_installed_not_missing(sklearn, sources):
    sklearn(**sources)
    assert _hash_refusal() == (
        "divergence hash embedder unavailable: the 'scikit-learn' package is installed in the engine venv but does not "
        "load. On Windows the usual cause is Smart App Control, which refuses unsigned files on and off, so try again "
        "later in a new Claude Code session. Re-running provisioning does not fix it. Convergence (kg_*) tools are "
        f"unaffected. The error was ImportError: {NO_HASHING}")


def test_a_library_scikit_learn_needs_is_not_a_missing_scikit_learn(sklearn):
    sklearn(at_import=_raises("No module named 'scipy'", "ModuleNotFoundError", "scipy"))
    message = _hash_refusal()
    assert "the 'scikit-learn' package is installed in the engine venv but does not load" in message
    assert message.endswith("The error was ModuleNotFoundError: No module named 'scipy'")


class _NoSklearn:
    """A finder that does not find scikit-learn, with the error Python gives for a package that is not there."""

    def find_spec(self, name, path=None, target=None):
        if name == "sklearn":
            raise ModuleNotFoundError("No module named 'sklearn'", name="sklearn")


def test_a_missing_scikit_learn_keeps_its_message(monkeypatch):
    for name in [m for m in sys.modules if m.partition(".")[0] == "sklearn"]:
        monkeypatch.delitem(sys.modules, name)
    monkeypatch.setattr(sys, "meta_path", [_NoSklearn(), *sys.meta_path])
    assert _hash_refusal() == (
        "divergence hash embedder unavailable: the 'scikit-learn' package is not installed in the engine venv. Re-run "
        "provisioning (the SessionStart hook, or `python scripts/bootstrap.py`). Convergence (kg_*) tools are "
        "unaffected.")


# --------------------------------------------------------------------------- what the message promises


def test_a_later_try_in_the_same_session_loads_it(site):
    """«Try again later» needs no restart: the refused import leaves nothing behind that a later one would meet."""
    _install(site, NATIVE, file=b"not a native library\n" * 64)
    emb = StaticEmbedder()
    with pytest.raises(ConfigError):
        emb.embed(["one idea"])
    _install(site)  # Windows lets the file through now
    assert emb.embed(["one idea"]).shape == (1, 256)


AXES = {"domain": "d", "unit_of_generation": "idea",
        "axes": [{"name": "form", "type": "categorical"},
                 {"name": "mechanism", "type": "open", "primary_novelty": True}]}


def _round(home: Path, tag: str) -> dict:
    ideas = [{"id": f"{tag}{i}", "text": f"{tag}, idea {i}: {word}",
              "descriptor": {"form": f"f{i}", "mechanism": f"{word} by {tag}"}}
             for i, word in enumerate(("a queue", "an auction", "a mirror"))]
    return pipeline.ingest("brief", ideas, AXES, home=home)


def test_the_hash_embedder_serves_a_new_session_and_not_one_begun(site, tmp_path, monkeypatch):
    home = tmp_path / "state"
    _install(site)
    pipeline.init_project("brief", AXES, home=home, session="s1")
    assert _round(home, "first")["slate"]

    _forget()  # Claude Code is started again, and Windows refuses the file
    embed.reset_cache()
    _install(site, _raises(REFUSED_BY_WINDOWS))
    monkeypatch.setenv("KG_DIVERGE_EMBEDDER", "hash")
    pipeline.init_project("brief", AXES, home=home, session="s1")
    with pytest.raises(ConfigError, match="has 256-dim embeddings"):
        _round(home, "second")
    pipeline.init_project("brief", AXES, home=home, session="s2")
    assert _round(home, "third")["slate"]


# --------------------------------------------------------------------------- /burgess:kg-generate's advisory ordering


def test_generates_note_says_it_too(engine, site, monkeypatch):
    """The advisory ordering embeds with the same embedder and keeps its error in `note`."""
    pairs = [("a1", "a2"), ("a2", "a3"), ("a1", "a3"), ("b1", "b2"), ("b2", "b3"), ("b1", "b3"), ("a1", "b1")]
    engine.kg_write({"edges": [{"source": u, "target": v, "relation": "bridges",
                                "span": "Heat flows from hot to cold."} for u, v in pairs]})
    plain = engine.kg_generate(mechanism="bridge", k=12, dpp=False)
    assert len(plain["candidates"]) > 1

    _install(site, _raises(REFUSED_BY_WINDOWS))
    out = engine.kg_generate(mechanism="bridge", k=12, dpp=True)
    assert out["candidates"] == plain["candidates"]
    assert "divergence_advisory" not in out
    assert "is installed in the engine venv but does not load" in out["note"]
    assert "not installed" not in out["note"]
    assert out["note"].endswith(f"ImportError: {REFUSED_BY_WINDOWS}); donor ordering kept")

    # nothing is stored there, so the hash embedder serves it meanwhile
    monkeypatch.setenv("KG_DIVERGE_EMBEDDER", "hash")
    assert engine.kg_generate(mechanism="bridge", k=12, dpp=True)["divergence_advisory"]["applied"]


# --------------------------------------------------------------------------- the bootstrap probe's line


@pytest.fixture
def probe(site, monkeypatch, capfd):
    """The probe's line in provision.log, from a real interpreter that finds the stand-ins first."""
    monkeypatch.setattr(bootstrap, "_engine_env", lambda: {**os.environ, "PYTHONPATH": str(site)})

    def run(py: Path = Path(sys.executable)) -> str:
        capfd.readouterr()
        bootstrap.probe_divergence(py)
        return capfd.readouterr().out.strip()
    return run


def test_the_probe_tells_a_refused_file_from_a_missing_package(site, probe):
    _install(site, NATIVE, file=b"not a native library\n" * 64)
    line = probe()
    assert line.startswith("[bootstrap] divergence deps: one is installed but does not load (ImportError: ")
    assert "until provisioned" not in line and "unavailable" not in line
    assert "Smart App Control, which refuses unsigned files on and off" in line and "may work later" in line
    assert "provisioning again does not fix it" in line
    assert "KG_DIVERGE_EMBEDDER=hash does without model2vec meanwhile, in a new idea project or session only" in line
    assert "convergence (kg_*) tools are unaffected (I9)" in line


def test_the_probe_quotes_the_error_of_a_refused_numpy(site, probe):
    _install(site)
    (site / "numpy").mkdir()
    (site / "numpy" / "__init__.py").write_text(
        _raises("DLL load failed while importing _multiarray_umath: refused", name="numpy"), encoding="utf-8")
    line = probe()
    assert line.startswith("[bootstrap] divergence deps: one is installed but does not load (ImportError: DLL load "
                           "failed while importing _multiarray_umath: refused)")


def test_the_probe_does_not_call_a_library_that_is_gone_a_missing_package(site, probe):
    _install(site, NATIVE)
    line = probe()
    assert "one is installed but does not load (ModuleNotFoundError: No module named 'model2vec_rs.model2vec_rs')" in line
    assert "until provisioned" not in line


def test_the_probe_keeps_its_line_for_a_missing_package(site, probe):
    _install(site)
    (site / "model2vec" / "__init__.py").write_text(
        _raises("No module named 'model2vec'", "ModuleNotFoundError", "model2vec"), encoding="utf-8")
    assert probe() == (
        "[bootstrap] divergence deps unavailable (ModuleNotFoundError: No module named 'model2vec'); "
        "/burgess:kg-diverge will raise a clear error until provisioned; convergence (kg_*) tools are unaffected (I9)")


def test_the_probe_keeps_its_line_when_both_load(site, probe):
    _install(site)
    assert probe() == "[bootstrap] divergence deps OK (numpy/model2vec)"


def test_a_probe_line_survives_a_text_its_log_cannot_hold(site, probe, monkeypatch, capfd):
    """The loader's text comes in Windows' display language, and the log is written in the system's code page, which
    need not hold it. What does not fit is escaped. It used to take the whole line with it, in both probes."""
    monkeypatch.setenv("PYTHONUTF8", "0")
    monkeypatch.setenv("PYTHONIOENCODING", "cp1252")
    refused = _raises("DLL load failed while importing {}: \u5236\u5fa1 refused")
    _install(site, refused.format("model2vec_rs"))
    assert probe().startswith("[bootstrap] divergence deps: one is installed but does not load (ImportError: DLL load "
                              r"failed while importing model2vec_rs: \u5236\u5fa1 refused); on Windows")
    (site / "leidenalg.py").write_text(refused.format("_c_leiden"), encoding="utf-8")
    bootstrap.probe_leidenalg(Path(sys.executable))
    assert r"importing _c_leiden: \u5236\u5fa1 refused" in capfd.readouterr().out


def test_a_probe_that_cannot_run_says_nothing_of_the_deps(tmp_path, probe):
    """Its interpreter would not start, which a file Windows refuses can be too: no reason to provision again."""
    line = probe(tmp_path / "no-such-python")
    assert "the import probe could not run (FileNotFoundError: " in line
    assert "unavailable" not in line and "until provisioned" not in line


# --------------------------------------------------------------------------- the command that relays the message


def test_the_command_does_not_take_every_embedder_error_for_a_running_install():
    told = " ".join(COMMAND.split())
    assert "(engine deps still installing)" not in told
    assert "installed but do not load" in told
