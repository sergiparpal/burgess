"""2026-12-11 — the development guide lives at .claude/CLAUDE.md, never at the plugin root.

The repository's root is the plugin's root. Claude Code never loads a CLAUDE.md from a plugin, and
`claude plugin validate --strict` has warned on one at the plugin root since 2.1.289 (2026-10-03). --strict turns
that warning into a failure.
- CI's plugin-validate job installs the CLI version npm tags `latest`. Through 2026-12-10 12:30Z its log showed the
  two lines a version older than 2.1.289 prints, and it passed.
- PR #212's run (48734480723, 2026-12-11) installed a later one and failed on the root CLAUDE.md. Today npm's
  `latest` is 2.1.341. The job is continue-on-error, so no merge was blocked.
- Every version tried from 2.1.289 to 2.1.345 fails the same way on main's tree, and 2.1.288 passes.

Claude Code reads .claude/CLAUDE.md as the project instructions of a clone too (checked with 2.1.316 and 2.1.345, in
a worktree), so the guide moved there. scripts/validate_plugin.py, the gate that always runs, refuses a root
CLAUDE.md as well. See the 2026-12-11 entry in docs/fusion/DECISIONS.md.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _load_validate_plugin():
    spec = importlib.util.spec_from_file_location(
        "kg_validate_plugin_dev_guide", REPO / "scripts" / "validate_plugin.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_plugin_root_holds_no_claude_md():
    assert not (REPO / "CLAUDE.md").exists()


def test_the_guide_is_at_dot_claude_and_says_why():
    guide = (REPO / ".claude" / "CLAUDE.md").read_text(encoding="utf-8")
    assert guide.startswith("# CLAUDE.md\n")
    flat = " ".join(guide.split())
    assert "**This guide lives at `.claude/CLAUDE.md`, never at the repository root.**" in flat
    assert "`claude plugin validate --strict` fails on a CLAUDE.md at the plugin root" in flat


def test_validate_plugin_refuses_a_root_claude_md(tmp_path, monkeypatch):
    vp = _load_validate_plugin()
    monkeypatch.setattr(vp, "ROOT", tmp_path)
    errors: list[str] = []
    vp._check_root(errors)
    assert errors == []
    (tmp_path / "CLAUDE.md").write_text("# CLAUDE.md\n", encoding="utf-8")
    vp._check_root(errors)
    assert len(errors) == 1
    assert errors[0].startswith("CLAUDE.md at the plugin root:")
    assert ".claude/CLAUDE.md" in errors[0]


def test_validate_plugin_passes_on_the_repository(capsys):
    assert _load_validate_plugin().main() == 0
    assert capsys.readouterr().out.startswith("PLUGIN OK: burgess v")
