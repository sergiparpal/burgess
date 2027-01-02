"""0.42.6: the blind judge's evidence reaches a figure the source holds in another language's document.

`/burgess:kg-experiment --judge` checks both controls of every prompt before a judge runs: a positive control
must cite two or more figures or names the source holds, carry every one of them in its own evidence and draw
them from at least two documents. Evidence is retrieved by BM25 over the item's own clauses, which ranks
paragraphs written in the item's words and so reaches no document written in another language; the step that
fills the gaps could only choose among the passages those clauses had ranked.

The sixth end-to-end test (2027-01-02, graph `prueba-e2e-6`: Spanish notes plus English pages) hit both halves
of it. The first controls wrote «9,5 horas» and the check called the figure invented, though the source's
English page holds `9.5`; rewritten with a point, the same figure was then held but missing from the evidence,
because all nineteen passages the control's clauses ranked came from the Spanish notes. Only one rewrite is
allowed, so the run logged the judge as "not measured: the controls failed their checks" after paying for the
controls — while Step 0 had answered `judge_possible: true`.

So a figure counts as the same number written either way (`_figure_key`), a held figure is reported as the
source spells it, and when no ranked passage holds a term the evidence takes the passage that does, from
anywhere in the source (`Evidence.holders`).
"""
from __future__ import annotations

from kg_engine import judge

# The field case in miniature: the notes are Spanish, the registered page is English, and the hours of sleep
# are stated only on the page. No Spanish clause ranks an English paragraph.
DOCS = {
    "notas.md": (
        "## Sueño y memoria\n\n"
        "Un intervalo corto de 3 horas entre el aprendizaje y el sueño funciona mejor que uno de 10 horas.\n\n"
        "La siesta de 20 minutos ya mejora la retención de listas de palabras.\n\n"
        "El sueño de ondas lentas domina el primer tercio de la noche en los adultos jóvenes."
    ),
    "ninds.md": (
        "## Brain Basics: Understanding Sleep\n\n"
        "Teens need about 9.5 hours of sleep a night, and most adults need seven to nine hours.\n\n"
        "Sleep deprivation builds a debt that a single night of rest does not repay."
    ),
}
# Two facts, one per document, the way a positive control draws them
POSITIVE = ("Se indica que los adolescentes necesitan unas 9,5 horas de sueño, y que un intervalo de 3 horas "
            "entre el aprendizaje y el sueño funciona mejor que uno de 10 horas; quizá ambas cifras dependan "
            "de la edad de quien duerme.")
DECOY = "Un informe Valdrecht de 2025 halló que el 41 % de los durmientes cortos no pierde retención alguna."


def _evidence() -> judge.Evidence:
    return judge.Evidence(DOCS)


def test_a_figure_written_with_the_other_decimal_mark_is_held():
    held, invented = _evidence().terms("Los adolescentes necesitan 9,5 horas.", skip_initial=True)
    # held under the source's own spelling, so the evidence and the checks work on a string the source contains
    assert held == {"9.5"} and not invented


def test_a_figure_the_source_does_not_hold_is_still_invented():
    held, invented = _evidence().terms("El 41 % de los durmientes cortos mejora en 12,7 puntos.", skip_initial=True)
    assert invented == {"41 %", "12,7"} and not held


def test_the_same_figure_with_and_without_a_space_before_the_percent():
    evidence = judge.Evidence({"a.md": "El 41% de los cambios se revierte.", "b.md": "Otro documento."})
    assert evidence.terms("Se revierte el 41 % de los cambios.")[0] == {"41%"}


def test_the_evidence_reaches_a_figure_no_clause_ranks():
    evidence = _evidence()
    passages = evidence.build(POSITIVE)
    text = " ".join(p["text"] for p in passages)
    assert "9.5" in text and "10 horas" in text
    assert {p["document"] for p in passages} == {"notas.md", "ninds.md"}


def test_the_positive_control_of_the_field_run_now_passes():
    result = judge.check_controls(_evidence(), [DECOY], [POSITIVE])[0]
    assert result["ok"], result["problems"]


def test_a_ranked_passage_still_wins_over_a_bare_holder():
    # where the item's own clauses rank a passage that holds the term, that passage is the one added, with its
    # BM25 score; `holders` only fills what ranking cannot reach
    evidence = _evidence()
    passages = evidence.build("La siesta de 20 minutos ya mejora la retención de listas de palabras.")
    hit = next(p for p in passages if "20 minutos" in p["text"])
    assert hit["score"] > 0 and hit["document"] == "notas.md"


def test_holders_reads_the_source_in_its_own_order_and_once():
    evidence = judge.Evidence({"b.md": "Son 9.5 horas en la primera nota.\n\nY 9.5 otra vez, en otro párrafo.",
                               "a.md": "También 9.5 aquí, en el segundo documento."})
    holders = evidence.holders("9.5")
    assert [p["document"] for p in holders] == ["b.md", "b.md", "a.md"]
    assert all(p["score"] == 0.0 for p in holders)
    assert evidence.holders("9.5") is holders          # read once, kept
    assert evidence.holders("7.5") == []


def test_a_one_document_control_still_fails_for_its_documents():
    # the widened step must not paper over the check it serves: these facts sit in one document
    result = judge.check_controls(_evidence(), [DECOY],
                                  ["La siesta de 20 minutos mejora la retención, y el intervalo de 3 horas "
                                   "funciona mejor que uno de 10 horas."])[0]
    assert not result["ok"]
    assert any("fewer than two documents" in p for p in result["problems"]), result["problems"]
