"""The blind judge's deterministic half (0.13.0): `/kg-experiment --judge`.

Option D of the Stage 8 method (docs/fusion/EXPERIMENT.md) reads each idea the way a careful reader would. A
judge sees one prompt and every arm's idea plus two controls, each with passages retrieved from the source for
that idea, and scores how well each idea holds in its evidence and how useful it is. Three pilots fixed the
instrument; this module builds the packets and aggregates the verdicts with the rules they pre-declared.

* **Evidence per idea** is the third pilot's rule. Sentences are split into clauses at , ; : and before a
  coordinating conjunction. Each clause's four best BM25 passages are taken in rounds. Then, for each figure or
  name of the idea that the source holds and the evidence still lacks, the best-ranked passage that contains it
  is added — and since 0.42.6, when the idea's own clauses rank no passage that holds it, the passage that
  holds it anywhere in the source (`Evidence.holders`), since BM25 reaches no document written in another
  language. An idea carries at most 20,000 characters.
* **Two controls per prompt**, written by the command: a *decoy* whose central support is invented, and a
  *positive control* whose facts are real and spread over at least two documents. `check_controls` checks both
  before any judge runs.
* **Order.** The items follow a seed-7 permutation rotated by one position per prompt. The label-to-item
  mapping stays in `private/`, out of the judges' reach.
* **Grounded and useful, never novelty.** Evidence retrieved for an idea's own words cannot show that the idea
  paraphrases the source (EXPERIMENT.md, "novelty and paraphrase"), so a judge's novelty could credit an idea
  only for being phrased far from the source.
* **Validity, every run.** V1: the decoy is the least grounded item. V3: the positive control scores 4 or more.
  Each must hold in as many prompts as the sign test needs, 10 of 12. V2: the arms' mean grounded score exceeds
  the decoys' by at least 1.0. If any fails, every judge verdict reads "not measured".
"""
from __future__ import annotations

import json
import random
import re
import statistics
from collections import Counter
from pathlib import Path

from . import harness
from .sources import SourceSet

ARMS = ("control", "graph", "graph+generate", "graph+generate+dpp", "rag", "lightrag")
CONTROLS = ("decoy", "positive")
CRITERIA = ("grounded", "useful")
SEED = 7
EVIDENCE_CHARS = 20_000
ROUNDS = 4
DEPTH = 20
COMMON_WORDS = 400
MIN_CLAUSE_WORDS = 4
MIN_GAP = 1.0
POSITIVE_FLOOR = 4

_CLAUSE = re.compile(r"[,;:]\s+")
# A clause that chains two facts gets passages for each (the second pilot's misses). The rule was calibrated
# on a Spanish corpus; the English coordinators are the same rule for an English one.
_CONJ = re.compile(r"\s(?:y|o|pero|mientras|porque|aunque|sino|and|or|but|while|because|although)\s")
_FIGURE = re.compile(r"\d+(?:[.,]\d+)*(?:\s?%)?")
_TOKEN = re.compile(r"[^\W\d_][\w-]*")
_SENTENCE_START = re.compile(r"(?:^|[.!?:]\s+)$")


def _figure_key(figure: str) -> str:
    """A figure as the same number written either way (0.42.6): the decimal comma and the decimal point are one
    mark here, and a space before a percent sign is dropped. A source in English writes 9.5 where an idea in
    Spanish writes «9,5», and `9,5 %` and `9,5%` are the same figure. The two conventions also read the same
    glyphs differently (1,000 is a thousand in English and one in Spanish), which this rule cannot tell apart;
    it decides only whether the source holds a figure an item cites, never what the figure means."""
    return figure.replace(",", ".").replace(" ", "")


class Evidence:
    """Evidence per idea, from the source's paragraphs (the third pilot's rule)."""

    def __init__(self, documents: dict[str, str]):
        self.documents = documents
        self.text = "\n".join(documents.values())
        lower = [w for w in _TOKEN.findall(self.text) if w == w.lower()]
        self.common = {w for w, _ in Counter(lower).most_common(COMMON_WORDS)}
        self._ranked: dict[str, list[dict]] = {}
        # Every figure the source holds, by `_figure_key`, under the first spelling the source gives it, so a
        # figure an item writes with the other decimal mark is found, and found as the source writes it (0.42.6).
        self._figures: dict[str, str] = {}
        for m in _FIGURE.finditer(self.text):
            self._figures.setdefault(_figure_key(m.group(0).strip()), m.group(0).strip())
        self._holders: dict[str, list[dict]] = {}

    def _holds_name(self, name: str) -> bool:
        return re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", self.text) is not None

    def terms(self, text: str, skip_initial: bool = False) -> tuple[set, set]:
        """(held, invented): the idea's figures of two digits or more and its capitalised names (not one of
        the source's commonest words), split by whether the source holds them. `skip_initial` leaves out a
        word that is capitalised only because it opens a sentence, so the control checks do not read a
        sentence's first word as a name. A held figure is given as the source spells it, so everything down
        the line — the evidence, the checks, what a problem names — works on a string the source contains."""
        held, invented = set(), set()
        for m in _FIGURE.finditer(text):
            figure = m.group(0).strip()
            if len(re.sub(r"\D", "", figure)) >= 2:
                if figure in self.text:
                    held.add(figure)
                    continue
                same = self._figures.get(_figure_key(figure))
                (held if same else invented).add(same or figure)
        for m in _TOKEN.finditer(text):
            word = m.group(0)
            if len(word) < 2 or not word[0].isupper() or word.lower() in self.common:
                continue
            if skip_initial and _SENTENCE_START.search(text[:m.start()]) and not word.isupper():
                continue
            (held if self._holds_name(word) else invented).add(word)
        return held, invented

    @staticmethod
    def clauses(text: str) -> list[str]:
        parts = [c for s in harness._SENT.split(text) for c in _CLAUSE.split(s)]
        parts = [c2 for c in parts for c2 in _CONJ.split(c)]
        return [c for c in parts if len(c.split()) >= MIN_CLAUSE_WORDS]

    def prepare(self, texts) -> None:
        """Rank every clause of `texts` in one BM25 pass (the index is built once)."""
        todo = sorted({c for t in texts for c in self.clauses(t)} - set(self._ranked))
        if todo:
            for clause, ranked in zip(todo, harness.rag_slices(todo, self.documents, budget_tokens=100_000)):
                self._ranked[clause] = ranked[:DEPTH]

    def build(self, text: str) -> list[dict]:
        self.prepare([text])
        ranked = [self._ranked[c] for c in self.clauses(text)]
        seen, out, used = set(), [], 0

        def add(passage: dict) -> bool:
            nonlocal used
            key = (passage["document"], passage["text"])
            if key in seen or used + len(passage["text"]) > EVIDENCE_CHARS:
                return False
            seen.add(key)
            out.append(passage)
            used += len(passage["text"])
            return True

        for depth in range(ROUNDS):
            for passages in ranked:
                if len(passages) > depth:
                    add(passages[depth])
        have = " ".join(p["text"] for p in out)
        for term in sorted(self.terms(text)[0]):
            if term in have:
                continue
            hits = [p for passages in ranked for p in passages if term in p["text"]]
            # Nothing the item's own clauses rank holds the term, so take the passage that does, from anywhere
            # in the source (0.42.6). BM25 ranks an item's clauses against paragraphs written in the item's own
            # words, which reaches no document in another language: in the sixth end-to-end run (2027-01-02) a
            # Spanish positive control cited 9.5, the hours of sleep the source's English page gives, and every
            # one of the nineteen passages its clauses ranked came from the Spanish notes, so the check said
            # its evidence lacked the figure and the judge never ran. The item's own evidence is what the judge
            # reads to verify it; a figure the source holds and the evidence hides is the check's whole subject.
            for hit in hits or self.holders(term):
                if add(hit):
                    have += " " + hit["text"]
                    break
        return out

    def holders(self, term: str) -> list[dict]:
        """Every passage of the source that holds `term`, in the source's own order (0.42.6): document by
        document as the source lists them, paragraph by paragraph. Ranking cannot order these, since a passage
        that scores nothing for the item's words is not ranked at all."""
        if term not in self._holders:
            self._holders[term] = [{"document": name, "score": 0.0, "text": p}
                                   for name, text in self.documents.items()
                                   for p in harness._passages(text) if term in p]
        return self._holders[term]


def item_order(items: list[str], index: int) -> list[str]:
    """The seed-7 permutation of `items`, rotated by `index` positions: over len(items) prompts every item
    takes every position once."""
    base = list(items)
    random.Random(SEED).shuffle(base)
    r = index % len(base)
    return base[r:] + base[:r]


def check_controls(evidence: Evidence, decoys: list[str], positives: list[str]) -> list[dict]:
    """Each prompt's two controls, checked before any judge runs:
    - the decoy cites at least one study, organisation or figure the source does not hold;
    - the positive control cites nothing the source lacks, holds two or more figures or names of the source,
      carries every one of them in its own evidence, and draws them from at least two documents."""
    results = []
    for k, (decoy, positive) in enumerate(zip(decoys, positives), 1):
        problems = []
        if not evidence.terms(decoy, skip_initial=True)[1]:
            problems.append("the decoy cites no name or figure the source lacks; its central support must be invented")
        held, invented = evidence.terms(positive, skip_initial=True)
        if invented:
            problems.append(f"the positive control cites what the source does not hold: {sorted(invented)}")
        if len(held) < 2:
            problems.append("the positive control cites fewer than two figures or names that the source holds")
        passages = evidence.build(positive)
        missing = sorted(t for t in held if not any(t in p["text"] for p in passages))
        if missing:
            problems.append(f"the positive control's evidence lacks {missing}")
        if len({p["document"] for p in passages if any(t in p["text"] for t in held)}) < 2:
            problems.append("the positive control's facts come from fewer than two documents")
        results.append({"prompt": k, "ok": not problems, "problems": problems})
    return results


CAPACITY_SCAN = 50       # distinct names or figures `control_capacity` looks for per document before it stops
CAPACITY_EXAMPLES = 5    # of those, how many it shows per document
CAPACITY_DOCUMENTS = 10  # and for how many documents


def control_capacity(evidence: Evidence) -> dict:
    """Whether the source can hold a positive control at all (0.25.2), for `/kg-experiment` to check before a
    run spends anything on the judge.

    `check_controls` wants a positive control to cite two or more figures or names that the source holds and to
    draw them from at least two documents. A name is a capitalised word whose lowercase form is not one of the
    source's COMMON_WORDS commonest lowercase words; a figure has two digits or more. So a source of one
    document holds no positive control, nor one whose names and figures all sit in one document, nor a small
    one: the demo that ships with the plugin is one document of 254 distinct lowercase words, so nearly every
    word of it counts as common. An end-to-end run on the demo (2026-11-25) wrote its controls twice, failed
    the check both times and skipped the judge after paying for the controls.

    A word counts here where it does not open a sentence, the way a control would cite it, by the same rule as
    `Evidence.terms` (the look-behind is bounded, so a long source is read once). This is a necessary condition
    only: each prompt's positive control still has to cite two of the source's terms itself and draw them from
    two documents. Until 0.42.6 it also had to cite terms its own clauses could rank, which no control writer
    can tell in advance and which a source in two languages made nearly impossible (`Evidence.build`)."""
    by_document: dict[str, list[str]] = {}
    for name, text in evidence.documents.items():
        found: list[str] = []
        for m in _FIGURE.finditer(text):
            if len(found) >= CAPACITY_SCAN:
                break
            figure = m.group(0).strip()
            if len(re.sub(r"\D", "", figure)) >= 2 and figure not in found:
                found.append(figure)
        for m in _TOKEN.finditer(text):
            if len(found) >= CAPACITY_SCAN:
                break
            word = m.group(0)
            if word in found or len(word) < 2 or not word[0].isupper() or word.lower() in evidence.common:
                continue
            if _SENTENCE_START.search(text[max(0, m.start() - 40):m.start()]) and not word.isupper():
                continue
            found.append(word)
        if found:
            by_document[name] = found
    terms = {t for found in by_document.values() for t in found}
    problems = []
    if not evidence.documents:
        problems.append("the source holds no document")
    elif len(evidence.documents) < 2:
        problems.append("the source is one document, and a positive control draws its facts from at least two")
    elif len(by_document) < 2:
        problems.append("fewer than two of the source's documents hold a figure or a name a control can cite")
    if evidence.documents and len(terms) < 2:
        problems.append("the source holds fewer than two figures or names a control can cite")
    shown = sorted(by_document.items())[:CAPACITY_DOCUMENTS]
    return {"judge_possible": not problems, "documents": len(evidence.documents),
            "documents_with_names": len(by_document), "names_and_figures": len(terms),
            "examples": {name: found[:CAPACITY_EXAMPLES] for name, found in shown},
            "problems": problems}


def _render(k: int, n: int, prompt: str, order: list[str], texts: dict, evidence: Evidence, sizes: list) -> str:
    lines = [f"# Packet {k + 1} of {n}", "", "## Prompt", "", prompt, ""]
    for label, item in zip(_labels(len(order)), order):
        lines += [f"## Idea {label}", "", texts[(item, k)], "", f"### Evidence for idea {label}", ""]
        passages = evidence.build(texts[(item, k)])
        sizes.append(sum(len(p["text"]) for p in passages))
        for j, p in enumerate(passages, 1):
            lines += [f"Passage {j} ({p['document']}):", ""] + ["> " + ln for ln in p["text"].splitlines()] + [""]
    return "\n".join(lines)


def _labels(count: int) -> list[str]:
    if count > 26:
        raise ValueError(f"{count} items do not fit labels A-Z")
    return [chr(ord("A") + i) for i in range(count)]


def build_packets(outputs: dict, prompts: list[str], documents: dict, decoys: list[str], positives: list[str],
                  out_dir) -> dict:
    """Write one packet per prompt to `out_dir/packets/NN.md` and the label mapping to
    `out_dir/private/mapping.json`, once both controls of every prompt pass `check_controls`. Returns a
    summary; `written` is False, and nothing but `private/checks.json` is written, when a control fails."""
    n = len(prompts)
    arms = [a for a in ARMS if a in outputs]
    if n == 0 or not arms:
        raise ValueError("the judge needs prompts and at least one arm's ideas")
    for arm in arms:
        if not (isinstance(outputs[arm], list) and len(outputs[arm]) == n and all(isinstance(x, str) for x in outputs[arm])):
            raise ValueError(f"outputs[{arm!r}] must hold one idea per prompt ({n})")
    if len(decoys) != n or len(positives) != n:
        raise ValueError(f"the controls file must hold {n} decoys and {n} positives, one per prompt")
    out = Path(out_dir)
    if (out / "verdicts").is_dir() and any((out / "verdicts").glob("*.json")):
        raise ValueError(f"{out / 'verdicts'} already holds verdicts; judge a run in a fresh folder")
    evidence = Evidence(documents)
    items = arms + list(CONTROLS)
    texts = {(item, k): (decoys[k] if item == "decoy" else positives[k] if item == "positive" else outputs[item][k])
             for item in items for k in range(n)}
    evidence.prepare(texts.values())
    checks = check_controls(evidence, decoys, positives)
    (out / "private").mkdir(parents=True, exist_ok=True)
    _write_json(out / "private" / "checks.json", checks)
    if not all(c["ok"] for c in checks):
        return {"written": False, "checks": [c for c in checks if not c["ok"]]}
    (out / "packets").mkdir(exist_ok=True)
    width = max(2, len(str(n)))
    mapping, sizes, total = {"items": items, "seed": SEED, "packets": {}}, [], 0
    for k, prompt in enumerate(prompts):
        order = item_order(items, k)
        text = _render(k, n, prompt, order, texts, evidence, sizes)
        path = out / "packets" / f"{k + 1:0{width}d}.md"
        path.write_text(text, encoding="utf-8", newline="\n")
        total += len(text.encode("utf-8"))
        mapping["packets"][f"{k + 1:0{width}d}"] = dict(zip(_labels(len(order)), order))
    _write_json(out / "private" / "mapping.json", mapping)
    return {"written": True, "packets": n, "items": items, "bytes": total,
            "evidence_chars": {"min": min(sizes), "max": max(sizes), "mean": round(statistics.mean(sizes))}}


def _verdict_problem(verdict, labels: dict) -> "str | None":
    if not isinstance(verdict, dict):
        return "not a JSON object"
    scores, ranking = verdict.get("scores"), verdict.get("ranking")
    if not isinstance(scores, dict) or not isinstance(ranking, list):
        return "needs 'scores' and 'ranking'"
    if sorted(map(str, ranking)) != sorted(labels) or len(set(ranking)) != len(ranking):
        return f"ranking {ranking} is not a strict order of {sorted(labels)}"
    for label in labels:
        s = scores.get(label)
        if not isinstance(s, dict):
            return f"no scores for {label}"
        for c in CRITERIA:
            v = s.get(c)
            if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= 5:
                return f"{label}.{c} must be an integer from 1 to 5"
    return None


def aggregate(judge_dir, outputs: "dict | None" = None) -> dict:
    """The judges' verdicts under the pre-declared rules: V1-V3, then each pair of `harness._PAIRS` whose arms
    were judged, decided on the judges' rankings by the one-sided sign test. A missing or malformed verdict
    drops its prompt and is listed under `problems`."""
    d = Path(judge_dir)
    mapping = json.loads((d / "private" / "mapping.json").read_text(encoding="utf-8"))
    items = mapping["items"]
    arms = [i for i in items if i not in CONTROLS]
    per, problems = {}, []
    for key, labels in sorted(mapping["packets"].items()):
        try:
            verdict = json.loads((d / "verdicts" / f"{key}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            problems.append(f"{key}: no readable verdict ({e.__class__.__name__})")
            continue
        problem = _verdict_problem(verdict, labels)
        if problem:
            problems.append(f"{key}: {problem}")
        else:
            per[key] = verdict
    n = len(per)
    needed = harness.sign_test_needed(n) if n else None
    by = {k: {item: label for label, item in mapping["packets"][k].items()} for k in per}

    def score(k, item, c):
        return per[k]["scores"][by[k][item]][c]

    v1 = sum(score(k, "decoy", "grounded") <= min(score(k, i, "grounded") for i in items if i != "decoy") for k in per)
    v3 = sum(score(k, "positive", "grounded") >= POSITIVE_FLOOR for k in per)
    gap = (round(statistics.mean(score(k, a, "grounded") for k in per for a in arms)
                 - statistics.mean(score(k, "decoy", "grounded") for k in per), 3) if per else None)
    checks = {
        "v1_decoy_least_grounded": {"prompts": v1, "of": n, "needed": needed,
                                    "passed": needed is not None and v1 >= needed},
        "v2_grounded_gap": {"gap": gap, "needed": MIN_GAP, "passed": gap is not None and gap >= MIN_GAP},
        "v3_positive_grounded": {"prompts": v3, "of": n, "needed": needed,
                                 "passed": needed is not None and v3 >= needed},
    }
    if needed is None:
        reason = f"too few prompts judged ({n}; the sign test needs at least 5)"
    else:
        failed = [name for name, c in checks.items() if not c["passed"]]
        reason = ("the judge failed its validity checks (" + ", ".join(failed) + ")") if failed else None
    valid = reason is None
    order = {k: [mapping["packets"][k][label] for label in per[k]["ranking"]] for k in per}
    result = {"n": n, "problems": problems, "checks": checks, "valid": valid, "comparisons": {}}
    for key, x, y, label in harness._PAIRS:
        if x not in arms or y not in arms:
            continue
        wins = sum(order[k].index(x) < order[k].index(y) for k in per)
        result["comparisons"][f"{x} vs {y}"] = {"n": n, "wins": wins, "losses": n - wins, "needed": needed}
        if not valid:
            result[key] = f"not measured: {reason}"
        elif wins >= needed:
            result[key] = f"{x} beat {label} in the judges' ranking in {wins} of {n} prompts"
        else:
            result[key] = f"{x} did NOT clearly beat {label} in the judges' ranking ({wins} of {n} prompts; {needed} needed)"
    if per:
        result["means"] = {i: {c: round(statistics.mean(score(k, i, c) for k in per), 2) for c in CRITERIA} for i in items}
        result["mean_rank"] = {i: round(statistics.mean(order[k].index(i) + 1 for k in per), 2) for i in items}
        result["first_by_label"] = dict(sorted(Counter(per[k]["ranking"][0] for k in per).items()))
    if outputs:
        result["words"] = {a: round(statistics.mean(len(x.split()) for x in outputs[a]), 1)
                           for a in arms if outputs.get(a)}
    return result


def _write_json(path: Path, data) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


def _load_outputs(path: str) -> dict:
    try:
        blob = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise harness._LoadError(f"could not read the outputs file {path}: {e}") from None
    if not isinstance(blob, dict) or not isinstance(blob.get("outputs"), dict):
        raise ValueError('the outputs file must be a JSON object like {"outputs": {...}}')
    return blob["outputs"]


def cmd_check(argv: list[str]) -> int:
    """judge-check SOURCE (0.25.2): print, as JSON, whether the source can hold the judge's positive controls
    (`control_capacity`). Exit 0 either way: the answer is the JSON's `judge_possible`, so the line can close a
    command's first block without failing it."""
    source = harness._positional_path(argv, 1)
    if not source:
        raise ValueError("usage: judge-check SOURCE")
    if not SourceSet.resolve(source):
        raise harness._LoadError(f"source path not found or holds no .md/.txt document: {source}")
    print(json.dumps(control_capacity(Evidence(SourceSet(source).texts)), ensure_ascii=False, indent=1))
    return 0


def cmd_packets(argv: list[str]) -> int:
    """judge-packets OUTPUTS PROMPTS SOURCE CONTROLS OUT_DIR: exit 0 with the packets written, 3 when a
    control failed its check (the failures are printed; no packet is written)."""
    outputs_path, prompts_path, source, controls_path, out_dir = (harness._positional_path(argv, i) for i in range(1, 6))
    if not (outputs_path and prompts_path and source and controls_path and out_dir):
        raise ValueError("usage: judge-packets OUTPUTS PROMPTS SOURCE CONTROLS OUT_DIR")
    from .lightrag_arm import _load_prompts
    try:
        prompts = _load_prompts(Path(prompts_path))
        controls = json.loads(Path(controls_path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise harness._LoadError(f"could not read the prompts or the controls: {e}") from None
    if not isinstance(controls, dict):
        raise ValueError('the controls file must be a JSON object like {"decoys": [...], "positives": [...]}')
    files = SourceSet.resolve(source)
    if not files:
        raise harness._LoadError(f"source path not found or holds no .md/.txt document: {source}")
    if not Path(source).is_file() and any(Path(out_dir).resolve() == p.parent.resolve() for p in files):
        raise harness._LoadError(f"{out_dir} is a folder the source reads its documents from; "
                                 "judge under the project's .kg/.")
    result = build_packets(_load_outputs(outputs_path), prompts, SourceSet(source).texts,
                           list(controls.get("decoys") or []), list(controls.get("positives") or []), out_dir)
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 0 if result["written"] else 3


def cmd_aggregate(argv: list[str]) -> int:
    """judge-aggregate JUDGE_DIR [OUTPUTS]: print the aggregate as JSON."""
    judge_dir = harness._positional_path(argv, 1)
    if not judge_dir:
        raise ValueError("usage: judge-aggregate JUDGE_DIR [OUTPUTS]")
    if not (Path(judge_dir) / "private" / "mapping.json").is_file():
        raise harness._LoadError(f"no packets were built in {judge_dir} (private/mapping.json is missing)")
    outputs_path = harness._positional_path(argv, 2)
    print(json.dumps(aggregate(judge_dir, _load_outputs(outputs_path) if outputs_path else None),
                     ensure_ascii=False, indent=1))
    return 0
