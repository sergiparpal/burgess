"""0.38.6: an attacked hub comes back on new text only where one paragraph holds a quarter of its words, and after the
hubs no pass has attacked since their last grounded claim.

The case came from the field (2026-12-10). Since 0.35.0 an attacked hub comes back when a build has read text that
bears on it since its attack was settled, and text bore on it when one paragraph shared three of its words
(`BEARING_WORDS`). The first test project had added a 252 KB report on a neighbouring field, which uses the graph's
classical methods as components. Over that day's seven passes the report reopened 19 hubs, and none of their attacks
found anything in it: 18 were recorded with no counter-edge, and the one that got counter-edges drew them from
another file. Of the 13 hubs those passes attacked for the first time, 7 got counter-edges. Ranked by degree, the
reopened hubs took the first places of each pass.

Now:
- a paragraph of the new text must share three of the hub's words and a quarter of them, rounded up
  (`KGEngine.WAKE_SHARE`), the bar a waiting item's wake uses since 0.37.4, so nothing changes for a hub of 12 words
  or fewer. On the field's words the quarter keeps 7 of the 19 closed, hubs of 14 to 18 words, and still reopens the
  one hub whose reopening paid (2026-12-04, three of its seven words);
- `hubs` lists a hub back on new text after the hubs no pass has attacked since their last grounded claim, never
  attacked or back on a newer grounded claim. Within each group the order is the degree's, as before.

The examples are made up, from no graph a run judged (0.18.1).
"""
from __future__ import annotations

import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from kg_engine.groundplan import share_need, word_groups
from kg_engine.model import edge_id
from kg_engine.projector import BEARING_WORDS, Projector
from kg_engine.server import KGEngine
from kg_engine.sources import plan_sections

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
FILE = "notas.md"
NEW_NOTE = "nueva.md"
QUESTION = "¿Dice alguna nota algo que contradiga esta afirmación o la limite?"


def _flat(text: str) -> str:
    return " ".join(text.split())


def _read(rel: str) -> str:
    return _flat((REPO / rel).read_text(encoding="utf-8"))


LONG_BODY = ("Desde que circula el tranvía, el centro tiene menos atascos, menos ruido y mejor aire; los comercios venden "
             "más, los autobuses ganan velocidad y los vecinos caminan por calles tranquilas.")
TRAM = {"id": "tranvia-centro", "label": "El tranvía reduce los atascos del centro", "section": "Tranvía",
        "body": LONG_BODY,
        "spans": ["La encuesta del ayuntamiento dice que el tranvía ha reducido los atascos del centro",
                  "Los aforos de 2025 muestran menos coches en el centro desde que circula el tranvía",
                  "Los taxistas cruzan el centro en la mitad de tiempo desde que llegó el tranvía",
                  "Si el tranvía reduce los atascos, conviene ampliarlo hacia el norte"]}
SHORT_TRAM = dict(TRAM, body="Desde que circula el tranvía, el centro tiene menos atascos.")
PORT = {"id": "muelle-norte", "label": "El puerto amplía el muelle norte", "section": "Puerto",
        "body": "El puerto amplía su muelle norte para recibir cruceros.",
        "spans": ["La autoridad portuaria aprobó en marzo la ampliación del muelle norte",
                  "Las navieras piden un muelle más largo para los cruceros grandes",
                  "La obra del muelle norte costará doce millones según el proyecto"]}
MARKET = {"id": "mercado-central", "label": "El mercado central recupera clientes", "section": "Mercado",
          "body": "El mercado central recupera clientes tras la reforma.",
          "spans": ["Las ventas del mercado central subieron un tercio tras la reforma",
                    "Los puestos del mercado central abren ahora también por la tarde",
                    "La reforma del mercado central añadió un aparcamiento subterráneo",
                    "Las asociaciones vecinales celebran que el mercado central vuelva a llenarse",
                    "El censo de comerciantes del mercado central creció por primera vez en una década"]}

# a later note: three of the long hub's seventeen words (tranvía, atascos, centro), the shape of 2026-12-10
THREE = "En la ciudad vecina el tranvía no redujo los atascos del centro: los llevó a las rondas"
# seven of the seventeen: past a quarter
QUARTER = ("En la ciudad vecina el tranvía redujo los atascos del centro, el ruido y la espera de los autobuses, y los "
           "comercios venden más")


def _words(hub: dict) -> int:
    """How many words of the hub the bar counts: `Projector._claim_words`, grouped as `rank_units` groups them."""
    words = Projector._claim_words(SimpleNamespace(label=hub["label"], body=hub["body"]), "node", {})
    return len(set(word_groups(words).values()))


def _note(hubs) -> str:
    return "".join(f"## {h['section']}\n\n" + "".join(f"{s}.\n\n" for s in h["spans"]) for h in hubs)


def _section(eng: KGEngine, title: str, name: str = FILE) -> int:
    """Read a section as a /kg-build extractor does (kg_section), and return its number."""
    text = (Path(eng.source_path) / name).read_text(encoding="utf-8")
    index = next(s.index for s in plan_sections(text)[1] if s.title == title)
    assert eng.kg_section(name, index)["ok"]
    return index


def _write_claims(eng: KGEngine, hub: dict, spans, *, with_hub: bool = False) -> None:
    """Write each span as a claim grounding the hub, and ground it."""
    nodes = [{"id": hub["id"], "label": hub["label"], "node_type": "claim", "body": hub["body"]}] if with_hub else []
    edges = []
    for span in spans:
        i = hub["spans"].index(span)
        src = f"{hub['id']}-dato-{i}"
        nodes.append({"id": src, "label": f"Dato {i} sobre {hub['label'].lower()}", "node_type": "claim",
                      "body": f"{span}."})
        edges.append({"source": src, "target": hub["id"], "relation": "grounds", "span": span, "source_file": FILE,
                      "provenance": "span-present"})
    out = eng.kg_write({"nodes": nodes, "edges": edges})
    assert out["dispositions"]["ACCEPTED"] == len(nodes) + len(edges), out
    for e in edges:
        assert eng.kg_ground(edge_id(e["source"], "grounds", e["target"]), "grounded", note="t")["ok"]


@pytest.fixture
def make(tmp_path: Path, monkeypatch):
    """A project whose notes hold one section per hub, each hub grounded by its section's claims (all of them, or
    the first ``claims[id]``)."""
    start = datetime(2026, 11, 8, 10, 0, tzinfo=timezone.utc)
    ticks = iter((start + timedelta(minutes=i)).isoformat() for i in range(10_000))
    monkeypatch.setattr("kg_engine.server.utcnow", lambda: next(ticks))     # each stamp one minute after the last

    def build(*hubs, claims: "dict[str, int] | None" = None):
        project = tmp_path / "project"
        project.mkdir()
        subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
        notes = tmp_path / "notas"
        notes.mkdir()
        (notes / FILE).write_text(_note(hubs), encoding="utf-8")
        eng = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
        for h in hubs:
            _section(eng, h["section"])
            _write_claims(eng, h, h["spans"][:(claims or {}).get(h["id"], len(h["spans"]))], with_hub=True)
        return eng, notes
    return build


def _plan(eng: KGEngine) -> dict:
    return eng.kg_ground_plan("", "")


def _hubs(eng: KGEngine) -> "tuple[list[str], list[str]]":
    plan = _plan(eng)
    return [h["id"] for h in plan["hubs"]], plan["attacked_hubs"]


def _attack(eng: KGEngine, hub: dict) -> None:
    """An adversarial pass that found nothing to write against the hub (`kg_record_attack`)."""
    assert eng.kg_record_attack(hub["id"], QUESTION, "no-span")["ok"]


def _build_new_note(eng: KGEngine, notes: Path, paragraph: str) -> None:
    """Add a note and build it as /kg-build does: its extractor reads the section and writes what it states."""
    (notes / NEW_NOTE).write_text(f"## Otra ciudad\n\n{paragraph}.\n", encoding="utf-8")
    _section(eng, "Otra ciudad", NEW_NOTE)
    edge = {"source": "origen-nueva", "target": "efecto-nueva", "relation": "grounds", "span": paragraph,
            "source_file": NEW_NOTE, "provenance": "span-present"}
    assert eng.kg_write({"edges": [edge]})["dispositions"]["ACCEPTED"] >= 1


# ---- the bar ----------------------------------------------------------------------------------------------------------

def test_the_bar_is_a_waiting_items_wake_bar():
    # three words and a quarter, rounded up: a quarter decides only for a hub of more than 12 words
    assert KGEngine.WAKE_SHARE == 0.25 and BEARING_WORDS == 3
    assert all(share_need(n, KGEngine.WAKE_SHARE) <= BEARING_WORDS for n in range(1, 13))
    assert share_need(13, KGEngine.WAKE_SHARE) == 4
    # the field's numbers: the hub whose reopening paid (2026-12-04) holds seven words, and the 7 of 2026-12-10
    # the quarter keeps closed hold 14 to 18
    assert share_need(7, KGEngine.WAKE_SHARE) <= BEARING_WORDS
    assert all(share_need(n, KGEngine.WAKE_SHARE) > BEARING_WORDS for n in range(14, 19))


def test_three_common_words_no_longer_bring_back_a_hub_of_many(make):
    eng, notes = make(TRAM)
    assert _words(TRAM) == 17                           # a quarter asks for five
    _attack(eng, TRAM)
    assert _hubs(eng) == ([], [TRAM["id"]])
    _build_new_note(eng, notes, THREE)
    assert _hubs(eng) == ([], [TRAM["id"]])             # through 0.38.5 it came back on tranvía, atascos, centro


def test_a_paragraph_holding_a_quarter_of_its_words_still_brings_it_back(make):
    eng, notes = make(TRAM)
    _attack(eng, TRAM)
    _build_new_note(eng, notes, QUARTER)
    plan = _plan(eng)
    assert [h["id"] for h in plan["hubs"]] == [TRAM["id"]] and plan["attacked_hubs"] == []
    entry = plan["hubs"][0]
    assert entry["new_text"]["sections"] == [{"source_file": NEW_NOTE, "section": 1, "title": "Otra ciudad"}]


def test_a_hub_of_twelve_words_or_fewer_keeps_the_three_word_bar(make):
    eng, notes = make(SHORT_TRAM)
    assert _words(SHORT_TRAM) == 5
    _attack(eng, SHORT_TRAM)
    _build_new_note(eng, notes, THREE)
    assert _hubs(eng) == ([SHORT_TRAM["id"]], [])       # three of five, as since 0.35.0


# ---- the order ----------------------------------------------------------------------------------------------------------

def test_a_hub_back_on_new_text_comes_after_a_hub_never_attacked(make):
    eng, notes = make(SHORT_TRAM, PORT)
    _attack(eng, SHORT_TRAM)
    _build_new_note(eng, notes, THREE)
    plan = _plan(eng)
    degrees = {h["id"]: h["degree"] for h in plan["hubs"]}
    assert degrees == {SHORT_TRAM["id"]: 4, PORT["id"]: 3}
    # through 0.38.5 the degree put the tram first
    assert [h["id"] for h in plan["hubs"]] == [PORT["id"], SHORT_TRAM["id"]]
    assert "new_text" in plan["hubs"][1] and "new_text" not in plan["hubs"][0]


def test_a_hub_back_on_a_newer_grounded_claim_keeps_its_place_by_degree(make):
    eng, notes = make(SHORT_TRAM, PORT, MARKET, claims={MARKET["id"]: 4})
    _attack(eng, SHORT_TRAM)
    _attack(eng, MARKET)
    assert _hubs(eng) == ([PORT["id"]], [MARKET["id"], SHORT_TRAM["id"]])
    _write_claims(eng, MARKET, MARKET["spans"][4:])     # a newer grounded claim brings the market back (0.8.0)
    _build_new_note(eng, notes, THREE)                  # new text brings the tram back (0.35.0)
    plan = _plan(eng)
    assert [(h["id"], h["degree"]) for h in plan["hubs"]] == [(MARKET["id"], 5), (PORT["id"], 3),
                                                              (SHORT_TRAM["id"], 4)]
    assert [h["id"] for h in plan["hubs"] if "new_text" in h] == [SHORT_TRAM["id"]]


def test_the_five_places_go_to_the_others_first_and_the_reopened_hub_waits(make):
    others = [{"id": f"barrio-{k}", "label": f"La plaza {k} mejora el barrio", "section": f"Plaza {k}",
               "body": f"La plaza {k} mejora el barrio.",
               "spans": [f"La plaza {k} tiene ahora bancos y sombra en verano",
                         f"Los vecinos usan la plaza {k} más que antes de la obra",
                         f"Las tiendas junto a la plaza {k} abren más horas"]} for k in range(1, 6)]
    eng, notes = make(SHORT_TRAM, *others)
    _attack(eng, SHORT_TRAM)
    _build_new_note(eng, notes, THREE)
    hubs, attacked = _hubs(eng)
    assert hubs == [o["id"] for o in others] and attacked == []     # through 0.38.5 the tram took the first place
    for o in others:
        _attack(eng, o)
    plan = _plan(eng)
    assert [h["id"] for h in plan["hubs"]] == [SHORT_TRAM["id"]]  # the next pass: the reopened hub has waited
    assert plan["hubs"][0]["new_text"]["sections"][0]["source_file"] == NEW_NOTE


# ---- the texts ---------------------------------------------------------------------------------------------------------

def test_the_texts_say_it():
    cmd = _read("commands/kg-ground.md")
    assert ("Since 0.38.6 such a node comes after the hubs no pass has attacked since their last grounded claim, "
            "and text bears on it only where one paragraph shares a quarter of its words too, not just three") in cmd
    ref = _read("skills/burgess/references/tools.md")
    assert "the most connected first, a hub back on new text after the others (0.38.6)" in ref
    assert "and, since 0.38.6, a quarter of them, rounded up (`WAKE_SHARE`, the bar a waiting item's wake uses)" in ref
    arch = _read("docs/ARCHITECTURE.md")
    assert "and, 0.38.6, `WAKE_SHARE` of them, listed after the hubs no pass has attacked since" in arch
    server = _read("scripts/kg_engine/server.py")
    assert "once a build has read text that bears on it since that attack, listed after the others)" in server
    decisions = _read("docs/fusion/DECISIONS.md")
    assert "## A hub comes back on new text only where a paragraph holds a quarter of its words, and last (2026-12-11)" \
        in (REPO / "docs/fusion/DECISIONS.md").read_text(encoding="utf-8")
    assert "kept 7 of the 19 closed" in decisions
    changelog = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## 0.38.6 — 2026-12-11" in changelog
