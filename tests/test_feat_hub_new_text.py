"""0.35.0: an attacked hub is offered again once a build has read text that bears on it since its attack was settled.

The case came from the field (2026-12-04). An adversarial pass attacked a hub on 2026-12-03, and its counter-edge was
judged that afternoon. An hour later the user added a second note whose synthesis bore on the hub, and built it. Since
0.8.0 the plan remembers an attack by the mark on each counter-edge and offers the hub again only when it gains a newer
grounded claim. The only new claim the build wrote went to a sibling node, so the hub stayed closed, and no pass ever
searched the new note against it. A second attack, which the user asked for by naming the hub (a focus skips the
memory), wrote two counter-edges from that note, and its report named a mismatch between the two notes that no edge
could hold.

Now:
- `groundplan.attack_settled_at` says when a hub's last attack was settled: the newest time among its marks, or none
  while one of its counter-edges waits for a verdict;
- `kg_ground_plan` brings back an attacked hub when an extraction read text first after that time (`_read_after`, the
  rule an obsolete claim comes back by), in a usable source, where a paragraph shares `BEARING_WORDS` of the hub's own
  words. Its entry in `hubs` carries `new_text: {since, sections}`, the sections that brought it back;
- a baseline is not a read, text that bears on nothing does not count, and text read before the attack was settled
  does not either. A new attack marks the hub again, so it comes back once per new text;
- a focus keeps its rule, and `/burgess:kg-ground` names the new sections to the adversarial grounder.

The examples are made up, from no graph a run judged (0.18.1).
"""
from __future__ import annotations

import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from kg_engine.groundplan import ATTACK_MARK, ATTACK_RECORDED, attack_settled_at
from kg_engine.model import EpistemicState, edge_id
from kg_engine.server import KGEngine
from kg_engine.sources import plan_sections

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"


def _flat(text: str) -> str:
    return " ".join(text.split())


def _read(rel: str) -> str:
    return _flat((REPO / rel).read_text(encoding="utf-8"))


FILE = "notas.md"
SURVEY = "La encuesta del ayuntamiento dice que el tranvía ha reducido los atascos del centro"
COUNTS = "Los aforos de 2025 muestran menos coches en el centro desde que circula el tranvía"
EXTEND = "Si el tranvía reduce los atascos, conviene ampliarlo hacia el norte"
AUGUST = "Los aforos se hicieron en agosto, con la ciudad medio vacía"
DOC = f"## Centro\n\n{SURVEY}.\n\n{COUNTS}.\n\n{EXTEND}.\n\n## Matices\n\n{AUGUST}.\n"
# a note added after the attack: one paragraph shares three of the hub's words (tranvía, atascos, centro)
NEIGHBOUR = "En la ciudad vecina el tranvía no redujo los atascos del centro: los llevó a las rondas"
NEW_NOTE = "nueva.md"
NEW_DOC = f"## Otra ciudad\n\n{NEIGHBOUR}.\n"
# a note added after the attack that says nothing about the hub
HARBOUR = "El puerto amplía su muelle norte para los cruceros"
HARBOUR_NOTE = "puerto.md"
HARBOUR_DOC = f"## Puerto\n\n{HARBOUR}.\n"

HUB = "tranvia-centro"
NODES = [{"id": HUB, "label": "El tranvía reduce los atascos del centro", "node_type": "claim",
          "body": "Desde que circula el tranvía, el centro tiene menos atascos."},
         {"id": "encuesta-ayuntamiento", "label": "Encuesta del ayuntamiento", "node_type": "claim",
          "body": "La encuesta municipal."},
         {"id": "aforos-2025", "label": "Aforos de 2025", "node_type": "claim", "body": "Los aforos de 2025."},
         {"id": "ampliar-tranvia", "label": "Ampliar el tranvía hacia el norte", "node_type": "claim",
          "body": "Llevar el tranvía al norte."},
         {"id": "aforos-en-agosto", "label": "Aforos hechos en agosto", "node_type": "claim",
          "body": "Los aforos se contaron en agosto."}]
CLAIMS = [{"source": "encuesta-ayuntamiento", "target": HUB, "relation": "grounds", "span": SURVEY,
           "source_file": FILE, "provenance": "span-present"},
          {"source": "aforos-2025", "target": HUB, "relation": "grounds", "span": COUNTS, "source_file": FILE,
           "provenance": "span-present"},
          {"source": HUB, "target": "ampliar-tranvia", "relation": "grounds", "span": EXTEND, "source_file": FILE,
           "provenance": "span-present"}]
COUNTER = {"source": "aforos-2025", "target": "aforos-en-agosto", "relation": "attacked_by", "span": AUGUST,
           "source_file": FILE, "provenance": "span-present",
           "notes": f"{ATTACK_MARK}{HUB}): the counts were made in August"}
COUNTER_ID = edge_id("aforos-2025", "attacked_by", "aforos-en-agosto")
QUESTION = "¿Bajan los atascos del centro en un mes con la ciudad llena?"


def _section(eng: KGEngine, title: str, name: str = FILE) -> int:
    """Read a section as a /kg-build extractor does (kg_section), and return its number."""
    text = (Path(eng.source_path) / name).read_text(encoding="utf-8")
    index = next(s.index for s in plan_sections(text)[1] if s.title == title)
    assert eng.kg_section(name, index)["ok"]
    return index


@pytest.fixture
def rig(tmp_path: Path, monkeypatch):
    """A hub with three grounded claims, attacked once: its counter-edge judged, so the attack is settled."""
    start = datetime(2026, 11, 8, 10, 0, tzinfo=timezone.utc)
    ticks = iter((start + timedelta(minutes=i)).isoformat() for i in range(10_000))
    monkeypatch.setattr("kg_engine.server.utcnow", lambda: next(ticks))     # each stamp one minute after the last
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notas"
    notes.mkdir()
    (notes / FILE).write_text(DOC, encoding="utf-8")
    eng = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    _section(eng, "Centro")
    out = eng.kg_write({"nodes": NODES, "edges": CLAIMS})
    assert out["dispositions"]["ACCEPTED"] == 8, out
    for c in CLAIMS:
        assert eng.kg_ground(edge_id(c["source"], c["relation"], c["target"]), "grounded", note="t")["ok"]
    assert eng.kg_write({"edges": [COUNTER]})["dispositions"]["ACCEPTED"] >= 1   # the adversarial pass
    assert _hubs(eng) == ([], [HUB])                    # its counter-edge waits for a verdict
    assert eng.kg_ground(COUNTER_ID, "grounded", note="the August counts limit the figure")["ok"]
    assert _hubs(eng) == ([], [HUB])                    # settled, and nothing new since
    return eng, notes


def _plan(eng: KGEngine, focus: str = "") -> dict:
    return eng.kg_ground_plan(focus, "")


def _hubs(eng: KGEngine, focus: str = "") -> "tuple[list[str], list[str]]":
    plan = _plan(eng, focus)
    return [h["id"] for h in plan["hubs"]], plan["attacked_hubs"]


def _hub_entry(eng: KGEngine) -> dict:
    return next(h for h in _plan(eng)["hubs"] if h["id"] == HUB)


def _counter_time(eng: KGEngine) -> str:
    return next(e for e in eng.canon.all_edges() if e.id == COUNTER_ID).verdict_at


def _build_new_note(eng: KGEngine, notes: Path, name: str = NEW_NOTE, doc: str = NEW_DOC,
                    title: str = "Otra ciudad", span: str = NEIGHBOUR) -> None:
    """Add a note and build it as /kg-build does: its extractor reads the section and writes what it states."""
    (notes / name).write_text(doc, encoding="utf-8")
    _section(eng, title, name)
    edge = {"source": f"origen-{name[:-3]}", "target": f"efecto-{name[:-3]}", "relation": "grounds", "span": span,
            "source_file": name, "provenance": "span-present"}
    assert eng.kg_write({"edges": [edge]})["dispositions"]["ACCEPTED"] >= 1


# ---- when an attack is settled --------------------------------------------------------------------------------------

def test_an_attack_is_settled_at_its_newest_mark():
    assert attack_settled_at([]) is None                                          # never attacked
    judged = [(EpistemicState.REJECTED.value, "2026-11-08T10:01:00+00:00"),
              (ATTACK_RECORDED, "2026-11-08T10:05:00+00:00"),
              (EpistemicState.GROUNDED.value, "2026-11-08T10:03:00+00:00")]
    assert attack_settled_at(judged) == "2026-11-08T10:05:00+00:00"
    waiting = judged + [(EpistemicState.UNVERIFIED.value, None)]
    assert attack_settled_at(waiting) is None                                     # its grounders have yet to judge it
    assert attack_settled_at([(EpistemicState.REJECTED.value, None)]) is None      # no time to measure from


# ---- the plan brings the hub back --------------------------------------------------------------------------------------

def test_a_note_built_after_the_attack_brings_the_hub_back(rig):
    eng, notes = rig
    _build_new_note(eng, notes)
    hubs, attacked = _hubs(eng)
    assert hubs == [HUB] and attacked == []
    entry = _hub_entry(eng)
    assert entry["new_text"] == {"since": _counter_time(eng),
                                 "sections": [{"source_file": NEW_NOTE, "section": 1, "title": "Otra ciudad"}]}
    assert entry["degree"] == 3


def test_a_note_that_says_nothing_about_the_hub_leaves_it_attacked(rig):
    eng, notes = rig
    _build_new_note(eng, notes, HARBOUR_NOTE, HARBOUR_DOC, "Puerto", HARBOUR)
    assert _hubs(eng) == ([], [HUB])


def test_text_added_to_a_built_note_brings_the_hub_back(rig):
    eng, notes = rig
    path = notes / FILE
    path.write_text(path.read_text(encoding="utf-8").replace(f"{EXTEND}.", f"{EXTEND}.\n\n{NEIGHBOUR}."),
                    encoding="utf-8")
    index = _section(eng, "Centro")                     # the build reads the changed section again
    assert eng.kg_record_edgeless_section(FILE, index, "nothing new to write")["recorded"] == "read"
    assert _hub_entry(eng)["new_text"]["sections"] == [{"source_file": FILE, "section": 1, "title": "Centro"}]


def test_text_no_build_has_read_does_not_count(rig):
    eng, notes = rig
    (notes / NEW_NOTE).write_text(NEW_DOC, encoding="utf-8")    # written, never built: it has no time
    assert _hubs(eng) == ([], [HUB])


def test_text_read_before_the_attack_was_settled_does_not_count(rig):
    eng, notes = rig
    attacked = {"source": HUB, "target": "rondas", "relation": "attacked_by", "span": AUGUST, "source_file": FILE,
                "provenance": "span-present", "notes": f"{ATTACK_MARK}{HUB}): a second attack"}
    assert eng.kg_write({"edges": [attacked]})["dispositions"]["ACCEPTED"] >= 1
    _build_new_note(eng, notes)                         # read while the second attack waits for its verdict
    assert _hubs(eng) == ([], [HUB])
    assert eng.kg_ground(edge_id(HUB, "attacked_by", "rondas"), "rejected", note="t")["ok"]
    assert _hubs(eng) == ([], [HUB])                    # settled after the read: nothing new since


def test_a_baseline_is_not_a_read(rig, tmp_path):
    eng, notes = rig
    # a note whose sections were built before any read was recorded: its first recorded read lays a baseline of
    # its other covered sections, here one that bears on the hub
    old = "vieja.md"
    (notes / old).write_text(f"## Antes\n\n{NEIGHBOUR}.\n\n## Puerto\n\n{HARBOUR}.\n", encoding="utf-8")
    eng.kg_write({"edges": [{"source": "origen-vieja", "target": "efecto-vieja", "relation": "grounds",
                             "span": NEIGHBOUR, "source_file": old, "provenance": "span-present"}]})
    _section(eng, "Puerto", old)
    eng.kg_write({"edges": [{"source": "puerto", "target": "cruceros", "relation": "grounds", "span": HARBOUR,
                             "source_file": old, "provenance": "span-present"}]})
    lines = (eng.canon.root / ".kg-read-sections.jsonl").read_text(encoding="utf-8")
    assert '"by": "baseline"' in lines and '"title": "Antes"' in lines
    assert _hubs(eng) == ([], [HUB])                    # the baseline took «Antes»; «Puerto» bears on nothing


def test_a_source_that_may_not_refute_does_not_count(rig, monkeypatch):
    eng, notes = rig
    _build_new_note(eng, notes)
    real = eng._usable_file
    monkeypatch.setattr(eng, "_usable_file", lambda name, vs=None: name != NEW_NOTE and real(name, vs))
    assert _hubs(eng) == ([], [HUB])


# ---- once per new text ------------------------------------------------------------------------------------------------

def test_the_new_attack_marks_the_hub_again(rig):
    eng, notes = rig
    _build_new_note(eng, notes)
    assert _hubs(eng)[0] == [HUB]
    assert eng.kg_record_attack(HUB, QUESTION, "no-span")["ok"]     # the attack found nothing to write
    assert _hubs(eng) == ([], [HUB])


def test_a_counter_edge_of_the_new_attack_closes_it_until_judged_and_after(rig):
    eng, notes = rig
    _build_new_note(eng, notes)
    again = {"source": HUB, "target": "rondas", "relation": "attacked_by", "span": NEIGHBOUR, "source_file": NEW_NOTE,
             "provenance": "span-present", "notes": f"{ATTACK_MARK}{HUB}): the neighbour city"}
    assert eng.kg_write({"edges": [again]})["dispositions"]["ACCEPTED"] >= 1
    assert _hubs(eng) == ([], [HUB])                    # waiting for its verdict
    assert eng.kg_ground(edge_id(HUB, "attacked_by", "rondas"), "grounded", note="t")["ok"]
    assert _hubs(eng) == ([], [HUB])                    # judged after the read


def test_a_reconfirmed_counter_edge_keeps_its_time(rig):
    eng, notes = rig
    settled = _counter_time(eng)
    _build_new_note(eng, notes)
    assert eng.kg_ground(COUNTER_ID, "grounded", note="re-read: still the August counts")["ok"]
    assert _counter_time(eng) == settled                # a re-verdict that keeps the state keeps the time (0.10.2)
    assert _hub_entry(eng)["new_text"]["since"] == settled   # no attack searched the note since


def test_a_newer_grounded_claim_still_reopens_it_without_new_text(rig):
    eng, _notes = rig
    claim = {"source": "aforos-2025", "target": HUB, "relation": "grounds", "span": COUNTS, "source_file": FILE,
             "provenance": "span-present"}
    extra = dict(claim, source="encuesta-ayuntamiento", target="ampliar-tranvia", span=EXTEND)
    assert eng.kg_write({"edges": [extra]})["dispositions"]["ACCEPTED"] >= 1
    assert eng.kg_ground(edge_id("encuesta-ayuntamiento", "grounds", "ampliar-tranvia"), "grounded", note="t")["ok"]
    assert _hubs(eng) == ([], [HUB])                    # a claim of another node
    more = {"source": "nuevo-dato", "target": HUB, "relation": "grounds", "span": SURVEY, "source_file": FILE,
            "provenance": "span-present"}
    assert eng.kg_write({"edges": [more]})["dispositions"]["ACCEPTED"] >= 1
    assert eng.kg_ground(edge_id("nuevo-dato", "grounds", HUB), "grounded", note="t")["ok"]
    entry = _hub_entry(eng)
    assert "new_text" not in entry                      # the 0.8.0 rule, as before


def test_a_focus_keeps_its_rule(rig):
    eng, notes = rig
    assert _hubs(eng, "tranvía centro") == ([HUB], [])  # a focus asks for a second attack, new text or not
    _build_new_note(eng, notes)
    assert "new_text" not in next(h for h in _plan(eng, "tranvía centro")["hubs"] if h["id"] == HUB)


def test_the_field_case(rig):
    # the hub's attack settled; a second note built an hour later bore on it in its synthesis, and the build's only
    # new claim went to a sibling node: through 0.34.1 the hub stayed closed and no pass searched the note
    eng, notes = rig
    synthesis = ("## Síntesis\n\nLas dos encuestas sugieren que en la ciudad vecina el tranvía no redujo los atascos "
                 "del centro, sino que los desplazó.\n")
    (notes / "frente.md").write_text(synthesis, encoding="utf-8")
    _section(eng, "Síntesis", "frente.md")
    sibling = {"source": "encuestas", "target": "atascos-desplazados", "relation": "grounds",
               "span": "Las dos encuestas sugieren que en la ciudad vecina el tranvía no redujo los atascos del "
                       "centro, sino que los desplazó", "source_file": "frente.md", "provenance": "span-present"}
    assert eng.kg_write({"edges": [sibling]})["dispositions"]["ACCEPTED"] >= 1
    assert eng.kg_ground(edge_id("encuestas", "grounds", "atascos-desplazados"), "grounded", note="t")["ok"]
    assert _hub_entry(eng)["new_text"]["sections"] == [{"source_file": "frente.md", "section": 1,
                                                        "title": "Síntesis"}]


# ---- the texts ---------------------------------------------------------------------------------------------------------

def test_the_command_names_the_new_sections_to_the_adversarial_grounder():
    cmd = _read("commands/kg-ground.md")
    assert "Such a node comes back on its own (0.35.0), marked `new_text`" in cmd
    assert "Text new since a hub's last attack: <for each hub the probe marks new_text" in cmd
    assert "search those sections first; the attack before could not read them" in cmd
    assert "none has gained a grounded claim, or new text that bears on it, since" in cmd
    assert "name the sections that brought it back" in cmd


def test_the_adversarial_grounder_searches_the_new_sections_first():
    contract = _read("agents/adversarial-grounder.md")
    assert "A hub attacked before comes back when new text bears on it (0.35.0)." in contract
    assert "Search those sections first; the rest of the sources were searched then." in contract
    assert "a build reads text that bears on it (0.35.0)" in contract


def test_the_tool_descriptions_and_the_reference_say_it():
    server = _read("scripts/kg_engine/server.py")
    assert "one comes back marked `new_text`, `{since, sections}`, once a build has read text that bears on it" in server
    assert "until it gains a newer grounded claim, as a counter-edge's mark does, or a build reads text" in server
    ref = _read("skills/burgess/references/tools.md")
    assert "An attacked hub comes back into `hubs` (0.35.0)" in ref
    assert "`new_text: {since, sections: [{source_file, section, title}]}`" in ref
