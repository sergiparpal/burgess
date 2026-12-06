"""0.37.3: `/burgess:kg-sources find` says how many waiting items it left, and a scout reads past a citation page.

Two gaps of the field run of 2026-12-06 (`find` with no focus in the first test project, on 0.37.2):

- `kg_source_find` answered `waiting_total` 120 and the run looked for 6, but the report never said so: step 1
  asked for that line and the orchestrator skipped it, and step 3's totals had no place for it. The user was shown
  9 candidates for 6 ideas with nothing saying 114 more were waiting, nor how to look for one of them.
- For a journal paper a scout probed an institutional repository's record of it (a Digital Commons page: the title,
  the citation and a link, 987 characters), found no sentence of the work, and gave that record as the page to
  save from a browser. The article's text is on its DOI page, and the record has none to save.

Now step 3's totals carry the count left and the command that looks for one of them, and the scout probes the DOI
or publisher page when a probe returns only a citation, and gives that page, not the record, to save.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from kg_engine.model import Node, Provenance
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
COMMAND = (REPO / "commands" / "kg-sources.md").read_text(encoding="utf-8")
SCOUT = (REPO / "agents" / "scout.md").read_text(encoding="utf-8")


def _flat(text: str) -> str:
    return " ".join(text.split())


def _between(text: str, start: str, end: str) -> str:
    i = text.index(start)
    return text[i:text.index(end, i)]


FIND = _between(COMMAND, "## find", "What leaves the machine")
TOTALS = _flat(_between(FIND, "Then the totals", "4. **Stop and ask"))
PROBE = _flat(_between(SCOUT, "5. **Read each candidate through the engine**", "6. **Say what the passage shows"))


@pytest.fixture
def eng(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notes.md"
    notes.write_text("## Notes\n\nEntropy grounds the arrow of time.\n", encoding="utf-8")
    e = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    pins = [("pin-stigmergy", "Builder agents coordinate through stigmergy"),
            ("pin-tides", "Tidal forces slow the rotation of the moon"),
            ("pin-quorum", "Builder agents vote before a merge")]
    e.canon.write_nodes([Node(id=i, label=label, node_type="claim", provenance=Provenance.HYPOTHESIZED,
                              body=f"{label}.\n\n[diverge] pinned candidate={i} brief=factory")
                         for i, label in pins], message="pins")
    for i, _ in pins:
        assert e.kg_record_unsupported(i, "node", "no passage states it")["ok"]
    return e


def test_the_totals_say_how_many_waiting_items_the_run_left():
    assert "how many waiting items this run did not look for" in TOTALS
    assert "`waiting_total` minus the items searched" in TOTALS
    assert "with a focus, among the items it matches" in TOTALS
    assert "`/burgess:kg-sources find <focus>`" in TOTALS
    # said in the report itself, whatever step 1 said: in the field step 1's line was skipped
    assert "Say it even when step 1 said it" in TOTALS
    assert "6 searched items were 6 of 120" in TOTALS


def test_waiting_total_less_the_items_is_the_count_left(eng):
    """The arithmetic the totals line asks for, on what `kg_source_find` returns: with no focus, every waiting
    item; with one, the items it matches."""
    out = eng.kg_source_find(limit=1)
    assert out["waiting_total"] == 3 and len(out["items"]) == 1          # 2 left
    focused = eng.kg_source_find(focus="builder agents", limit=1)
    assert focused["waiting_total"] == 2 and len(focused["items"]) == 1  # 1 left among the 2 it matches
    # the never-searched come first, so `find <focus>` again reaches the ones this run left
    assert {i["id"] for i in focused["items"]} <= {"pin-stigmergy", "pin-quorum"}


def test_a_citation_record_is_not_the_work():
    rule = PROBE[PROBE.index("A page that gives only the work's citation is not the work either."):]
    assert "A repository or library record (Digital Commons, an institutional repository, a catalogue entry)" in rule
    assert "When a probe's passages are only that, probe the work's DOI page (`https://doi.org/<its doi>`)" in rule
    assert "or its publisher's page" in rule
    assert "give it, not the record, as the page the user saves from a browser" in rule
    # it follows the rule for a work seen through a summary, and comes before what a passage shows
    assert PROBE.index("A work you saw only through another page") < PROBE.index(
        "A page that gives only the work's citation is not the work either.")


def test_the_page_to_save_is_still_given_by_the_candidate_s_address():
    """The command gives the user the candidate's address to save when the engine cannot read it; the scout now
    puts the DOI or publisher page there instead of the record. Nothing in the command names a record."""
    find = _flat(FIND)
    assert '"the engine cannot read this page: save it from your browser" when `readable` is false' in find
    assert "/burgess:kg-sources add <path of the saved .html>" in find
    assert "`readable: false`: the user can save the page from a browser and add the file." in PROBE
