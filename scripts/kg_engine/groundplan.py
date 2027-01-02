"""The /kg-ground plan's deterministic halves (0.7.0): which items wait for a verdict, in what order and in
which batches, and the excerpt of the source a grounder judges an edge against.

Through 0.6.1 `/kg-ground` had its orchestrator list the queue with `query_graph`. A real canon of 168
unverified edges and 399 nodes came back as 300 000 characters, which Claude Code saved to a file, and the
orchestrator wrote Python scripts to read it, run through the Bash tool. In auto mode Claude Code ignores a
command's Bash permission, so those scripts went to the classifier and stopped on permission prompts (field
report on 0.6.1, the same failure `/kg-build` had before 0.5.0). `kg_ground_plan` hands the orchestrator the
queue as compact ids in batches, and `kg_ground_item` hands each grounder what it needs to judge one item, so
neither ever reads a file.

0.8.0, after the first full pass on that canon (field report on 0.7.0): an adversarial pass marks each
counter-edge with the hub it attacks, so the plan stops offering a hub it has already attacked and nothing
new has come since; and an excerpt cut out of a long table keeps the table's header rows.

0.9.0: a rejected claim can carry a lead, the edge its span does state, which `/kg-build --leads` writes.

0.10.0: an attack that writes no counter-edge is recorded too, so the plan stops offering that hub as well.

0.18.0: an edge with no span, a proposal, is judged against the source sections where both its ends are
discussed, found by the spans of their other edges (`nearest_pair`, `pair_excerpts`).

0.35.0: an attacked hub is offered again once a build has read text that bears on it since its attack was
settled (`attack_settled_at`; the text itself is `KGEngine._hub_new_text`'s).

Pure stdlib + `model`/`buildplan`; no I/O. `KGEngine.kg_ground_plan` / `kg_ground_item` assemble around these.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import re
from typing import Iterable

from .buildplan import _STOPWORDS, _WORD, _fold, _forms, _symbol_words, _words, names_found
from .model import Confidence, EpistemicState, normalize_text, slug, span_present_in

# Items per grounder. The grounder contract caps a run at 20 items, so a batch never exceeds that; 12 keeps
# one grounder's context to about a dozen excerpts.
DEFAULT_BATCH_SIZE = 12
MAX_BATCH_SIZE = 20
# The lineage marker kg_diverge_materialize leaves on a pinned idea (FUSION Stage 4): pins go first.
DIVERGE_MARK = "[diverge] pinned"
# An extractor marks a claim weak with `confidence: AMBIGUOUS`, or with a `confidence_score` under one half (it
# rated the claim less likely than not). Weak text edges are grounded before the other text edges, so a pass
# cut short has judged the claims most likely to be rejected.
WEAK_SCORE = 0.5
# The mark an adversarial pass leaves on each counter-edge it writes (0.8.0): the edge's `notes` open with
# `counter-edge (adversarial pass, hub <hub-id>)`. Through 0.7.0 nothing recorded an attack, and hub degree
# counted every edge, refuted ones and the attack's own counter-edges included, so the plan offered the same
# five hubs on every pass and each pass ended with ten new unverified counter-edges against them: the queue
# never emptied (field report on 0.7.0, a canon of 406 nodes). The form is the one the adversarial grounder
# already wrote on all ten of that pass's counter-edges, so they count.
ATTACK_MARK = "counter-edge (adversarial pass, hub "
_ATTACK_HUB = re.compile(r"counter-edge \(adversarial pass, hub ([a-z0-9][a-z0-9-]*)")
# An attack that writes no counter-edge (0.10.0). When no span in the source sets itself against a hub or one
# of its claims, the adversarial grounder ends with a falsifying question instead (its contract's Output B),
# and through 0.9.0 that left nothing behind: no counter-edge, so no mark. A hub that had gained a grounded
# claim since its last mark was then offered on every later pass, and each attack searched the source for
# nothing again (field report on 0.9.0: a lead written from one of the hub's own rejected counter-edges was
# grounded on it, which reopened the hub, and the re-attack found nothing in eight documents). The grounder
# now records such an attack with `kg_record_attack`: one line in the ledger beside the canon
# (`canon.HUB_ATTACKS`), which the plan counts like a counter-edge judged at the time of the record. The
# ledger is engine state, not canon: a lost or unreadable one only offers those hubs again, as before 0.10.0.
ATTACK_REASONS = ("no-span", "vague")     # the decline tags of the adversarial contract's Output B
ATTACK_RECORDED = "recorded"              # what a ledger record stands for among `already_attacked`'s marks
MAX_QUESTION_CHARS = 2000
# A lead (0.9.0): the edge a rejected claim's span does state instead, when a grounder rejects it as
# `wrong-relation` or `wrong-node`. `kg_ground(..., lead=...)` appends it to the rejected edge's notes as the
# segment `lead: <head> <relation> <tail>`, `/kg-build --leads` has an extractor write it, and the written
# edge opens its notes with `lead (from <rejected-edge-id>)`, which marks the lead taken. Through 0.8.1 a lead
# was only named in a report: `/kg-build` skips every section that already has edges, so nothing could write
# it (field report on 0.8.1: thirteen leads, two of them `enables` edges the 0.8.0 pack added).
# A lead belongs to the rejection that recorded it (0.11.1). A verdict that changes the edge's state and
# records no lead of its own appends `lead: none`, which withdraws the lead the notes held. Through 0.11.0 a
# lead outlived the rejection it came from: an edge rejected with a lead, grounded again by the user's
# decision and later rejected once more without a lead offered the overturned lead again as pending (field
# report on 0.11.0: the three edges the user grounded again each carry a lead the user had ruled out).
LEAD_MARK = "lead: "
LEAD_NONE = LEAD_MARK + "none"
LEAD_FROM_MARK = "lead (from "
_LEAD = re.compile(r"(?:^|\s\|\s)lead: (?:([\w-]+) ([a-z_]+) ([\w-]+)|(none))(?=\s\|\s|\s*$)")
_LEAD_FROM = re.compile(r"lead \(from (e_[\w-]+)\)")
# The most source text one excerpt carries. A grounder judges whether a span states a relation, which needs
# the sentence and its neighbours, not the whole section (one section of the field corpus is 44 000 chars).
EXCERPT_CHARS = 3000
_PARAGRAPH_BREAK = re.compile(r"\n[ \t]*\n")
# A markdown table's rule row, the `| --- | :---: |` line under its header.
_TABLE_RULE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
# The line an excerpt puts between a table's header and the rows it kept, when it skipped rows in between.
TABLE_GAP = "…"
# What kg_ground_item shows for an edge with no span (0.18.0): the sections that hold a span of each end, the
# nearest pair of those spans first. Each section's excerpts fit in EXCERPT_CHARS together, so one proposal
# brings at most three excerpts' worth of text, and each end's own list names at most END_SECTIONS sections.
SHARED_SECTIONS = 3
END_SECTIONS = 12
# The paragraphs a node's promotion on a support span writes into its body (0.16.1): the span, then its file.
GROUNDING_SPAN_MARK = "grounding span: "
GROUNDING_SOURCE_MARK = "grounding source: "
# A second reading's passage (0.19.0). `/kg-perturb` crosses a second construction of a source against the
# graph, and an `ensemble` candidate keeps the edge that construction wrote, with the span it wrote it from.
# `kg_propose` checks that span against the configured sources and, when it holds there, opens the proposal's
# notes with the segment `passage: {"span": …, "source_file": …}` (JSON, so a span holding ` | ` or quotes
# cannot cut it short). Only the engine writes it: `kg_propose` drops an opening passage segment it was handed.
# `kg_ground_item` reads it back and shows the grounder the excerpt around it. Through 0.18.1 the candidate was
# always `bridges` and carried no text: the field test of 2026-11-16 re-read a source the graph was built from,
# and the one relation the re-reading found that the graph lacked (`tcp-ip-frente-a-osi grounds
# regla-de-centralizacion`) reached the grounder as a bridge with no passage, and was rejected `no-support`.
PASSAGE_MARK = "passage: "


def clamp_batch_size(value) -> int:
    """The batch size to use: a whole number from 1 to MAX_BATCH_SIZE, else DEFAULT_BATCH_SIZE."""
    try:
        n = int(value)
    except (TypeError, ValueError):
        return DEFAULT_BATCH_SIZE
    return DEFAULT_BATCH_SIZE if n < 1 else min(n, MAX_BATCH_SIZE)


def is_weak(confidence, confidence_score) -> bool:
    """True for an edge its extractor marked weak: `AMBIGUOUS`, or a `confidence_score` under WEAK_SCORE."""
    return confidence == Confidence.AMBIGUOUS or (confidence_score is not None and confidence_score < WEAK_SCORE)


def attacked_hub(notes: "str | None") -> "str | None":
    """The hub a counter-edge attacks, read from the mark its `notes` open with
    (`counter-edge (adversarial pass, hub <hub-id>)`); None for any other edge."""
    m = _ATTACK_HUB.match((notes or "").lstrip())
    return m.group(1) if m else None


def already_attacked(marks: "list[tuple[str, str | None]]", newest_claim: "str | None") -> bool:
    """True when an adversarial pass has attacked a hub and nothing has come since that a new attack could
    test: one of its counter-edges still waits for a verdict, or the newest counter-edge verdict is no older
    than the hub's newest grounded claim.

    `marks` are the `(epistemic_state, verdict_at)` of the counter-edges that name the hub, plus one
    `(ATTACK_RECORDED, at)` for each attack the ledger records against it (0.10.0); `newest_claim` is the
    latest `verdict_at` among its grounded claims (ISO-8601 UTC, so they compare as strings). A hub with no
    mark has never been attacked. `verdict_at` is when an edge entered its state: a re-verdict that keeps
    the state keeps it (0.10.2), so neither a re-confirmed claim nor a re-sealed counter-edge moves a time."""
    if not marks:
        return False
    if any(state == EpistemicState.UNVERIFIED.value for state, _ in marks):
        return True
    return (newest_claim or "") <= max(at or "" for _, at in marks)


def attack_settled_at(marks: "list[tuple[str, str | None]]") -> "str | None":
    """When a hub's last attack was settled (0.35.0): the newest time among `already_attacked`'s marks, a
    counter-edge's `verdict_at` or a ledger record's `at`. None when the hub has no mark, when one of its
    counter-edges still waits for a verdict (that attack is not over, and its own grounders judge it), or when no
    mark carries a time. Text a build read after this time is text the attack could not search, so a hub that
    gains such text is offered again (`KGEngine._hub_new_text`).

    A counter-edge's mark is its verdict, which comes after the attack that wrote it, so text read between the
    attack and that verdict is not counted as new: the stricter reading, which never re-attacks a hub for text its
    attack may already have searched. Through 0.34.1 only a newer grounded claim reopened a hub, and in the field
    of 2026-12-04 a hub attacked the day before stayed closed after a new note brought text against it: a second
    attack, asked for by naming it, wrote two counter-edges from that note."""
    if not marks or any(state == EpistemicState.UNVERIFIED.value for state, _ in marks):
        return None
    times = [at for _, at in marks if at]
    return max(times) if times else None


def attack_record(hub: str, at: str, reason: str, question: str, sources: "list[str] | None" = None) -> str:
    """One ledger line (0.10.0): the hub, when the attack was recorded, why it wrote no counter-edge
    (`ATTACK_REASONS`), and the falsifying question it ended with. For a `[diverge]` pin (0.25.0) also the sources
    found against it that the attack answered, so a source registered later is one it did not answer."""
    rec = {"hub": hub, "at": at, "reason": reason, "question": question}
    if sources:
        rec["sources"] = sorted(sources)
    return json.dumps(rec, ensure_ascii=False)


def attack_sources(lines) -> "dict[str, set[str]]":
    """hub id -> every source an attack record says it answered (0.25.0), from the ledger's lines."""
    out: "dict[str, set[str]]" = {}
    for line in lines:
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict) and isinstance(rec.get("hub"), str) and isinstance(rec.get("sources"), list):
            out.setdefault(rec["hub"], set()).update(str(x) for x in rec["sources"])
    return out


def attack_records(lines) -> "dict[str, list[str]]":
    """hub id -> the times of the attacks recorded against it, from the ledger's lines. A line that is not
    such a record (a torn last line, a hand edit, another shape) is skipped, never an error."""
    out: "dict[str, list[str]]" = {}
    for line in lines:
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        hub, at = (rec.get("hub"), rec.get("at")) if isinstance(rec, dict) else (None, None)
        if isinstance(hub, str) and hub and isinstance(at, str) and at:
            out.setdefault(hub, []).append(at)
    return out


# A [diverge] pin a grounder left `unverified` for want of support (0.20.1). The grounder records it with
# `kg_record_unsupported`, one line in the ledger beside the canon (`canon.UNSUPPORTED_PINS`), and the plan
# leaves the pin out while the sources and the pin are the ones it was judged against. Through 0.20.0 nothing
# recorded such a judgment, so every pass judged every pin again: the field pass of 2026-11-21 re-judged 120
# pins in ten batches and left all 120 unverified, at about $2.50, though nothing had changed.
MAX_UNSUPPORTED_NOTE_CHARS = 2000
# What a record's judgment saw (0.20.2). Version 2 is a node grounder that read the source sections sharing
# the node's words (`node_source_sections`). The 0.20.1 records carry no version and count as 1: their
# grounders saw only the node and the spans the graph had already extracted, so the plan offers those pins
# again, once.
UNSUPPORTED_EVIDENCE = 2

# The note a grounder records a claim with when the only passage that states it is an outside text's report of
# another work (0.29.5): `reported: <the cited work>`. Such a passage supports nothing, since the finding and its
# level are the cited work's, so the claim waits for that work instead of being rejected (a rejection says that
# no source states it). `/burgess:kg-sources find` shows the note to its scouts as `looked_for`.
REPORTED_MARK = "reported:"
# What joins the segments of an edge's notes (`KGEngine._append_note`), which only ever grow at their end.
NOTE_SEPARATOR = " | "


def reported_work(note: "str | None") -> str:
    """The work a `reported:` record names (whitespace collapsed), or "" when `note` is no such record or names
    nothing after the mark. The mark is read case-blind, so `Reported:` counts."""
    text = " ".join((note or "").split())
    if text[:len(REPORTED_MARK)].lower() != REPORTED_MARK:
        return ""
    return text[len(REPORTED_MARK):].strip()


# The source sections a node's grounder reads (0.20.2). Through 0.20.1 `kg_ground_item` gave a node only itself
# and its incident edges. A pin or a cliché has no edge, so its grounder had no source text at all: it could
# only search the spans other edges already cited (with `kg_context`), and the field pass of 2026-11-21 said
# so in its report. The sections are found by the node's own words, rare words weighing more, since a node
# has no span to locate them by (the 0.18.0 `shared_context` locates an edge's ends by their edges' spans).
NODE_SECTIONS = 3
NODE_TERMS_MAX = 24


# How much of a node's body `kg_ground_item` gives (0.38.12). A grounder reads no file and no other tool it has returns
# a body, so the node it judges comes whole: its label and body ARE the claim. Through 0.38.11 that node and the two ends
# of an edge were all cut at 600 characters, with no mark: 11 of the 137 nodes judged as claims in the first test project
# say more than that, and a long pin's `[diverge] pinned` line, which closes its own text, would have been left out too.
# The cap only keeps the answer readable for a node judged many times over, since each verdict adds its note at the end of
# the body; the longest so far has 4,133 characters, four verdicts included.
NODE_BODY_CHARS = 8000
# An end of the edge judged is context, and a star repeats its node once per edge: whole, the 23 edges of the longest
# star would carry 64,000 characters of one text. So it stays short, and says how much more there is.
END_BODY_CHARS = 600


def cut_body(body: "str | None", limit: int) -> "tuple[str, int]":
    """`(text, more)`: `body` whole with 0 when it has at most `limit` characters; otherwise its start, cut between two
    words and closed with `…`, and how many of its characters that leaves out."""
    text = body or ""
    if len(text) <= limit:
        return text, 0
    end = limit
    while end > 0 and not text[end].isspace():   # back to the last space, so no word or ⟦CAT:N⟧ placeholder is split
        end -= 1
    shown = text[:end].rstrip() or text[:limit]
    return shown + "…", len(text) - len(shown)


def node_terms(label: "str | None", body: "str | None") -> "list[str]":
    """The content words of a node's label and body, first occurrence order, at most `NODE_TERMS_MAX`.
    Lineage and marker lines (`[diverge] pinned …`, `[cliche] …`) and verdict paragraphs (`verdict (…): …`)
    are left out: they say where the node came from or what was said of it, not what it claims."""
    keep = [line for line in f"{label or ''}\n{body or ''}".splitlines()
            if not line.strip().startswith(("[", "verdict ("))]
    seen: "set[str]" = set()
    out: "list[str]" = []
    for w in _words("\n".join(keep)):
        if w not in seen:
            seen.add(w)
            out.append(w)
    return out[:NODE_TERMS_MAX]


def text_forms(text: str) -> "set[str]":
    """Every form (`buildplan._forms`: the word and the singulars it may be the plural of) of the content
    words of `text`: what a node term is matched against."""
    out: "set[str]" = set()
    for w in _words(text or ""):
        out |= _forms(w)
    return out


def text_units(text: str, max_chars: int = EXCERPT_CHARS) -> "list[tuple[int, int]]":
    """`(start, end)` offsets of the units of `text` a node's words are matched in: its paragraphs (blank-line
    separated), and the lines of a paragraph longer than `max_chars`, such as a table. Offsets, not copies, so
    an excerpt is cut from the source text itself and a span copied from it verifies."""
    units: "list[tuple[int, int]]" = []
    pos = 0
    bounds = [(m.start(), m.end()) for m in _PARAGRAPH_BREAK.finditer(text or "")] + [(len(text or ""), len(text or ""))]
    for b_start, b_end in bounds:
        s, e = pos, b_start
        pos = b_end
        chunk = (text or "")[s:e]
        if not chunk.strip():
            continue
        if e - s <= max_chars:
            lead = len(chunk) - len(chunk.lstrip())
            units.append((s + lead, e))
            continue
        for m in re.finditer(r"[^\n]+", chunk):
            if m.group().strip():
                units.append((s + m.start(), s + m.end()))
    return units


def word_groups(terms: "list[str]") -> "dict[str, int]":
    """Which word each term spells (0.24.5): terms that share a form (`buildplan._forms`, the word and the
    singulars it may be the plural of) are one word, so `test` and `tests`, `demo` and `demos`, `version` and
    `versiones` count once. A number per term, the same for the spellings of one word."""
    parent = list(range(len(terms)))

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    owner: "dict[str, int]" = {}
    for i, t in enumerate(terms):
        for f in _forms(t):
            if f in owner:
                a, b = root(i), root(owner[f])
                if a != b:
                    parent[a] = b
            else:
                owner[f] = i
    return {t: root(i) for i, t in enumerate(terms)}


def distinct_words(terms: "list[str]") -> "list[str]":
    """`terms` with one spelling per word (`word_groups`), the first one kept: what a report lists."""
    group = word_groups(terms)
    seen: "set[int]" = set()
    out: "list[str]" = []
    for t in terms:
        if group[t] not in seen:
            seen.add(group[t])
            out.append(t)
    return out


def share_need(words: int, share: float) -> int:
    """How many of an item's `words` (its distinct words, `word_groups`) a unit must share to hold `share` of
    them (0.37.4): the fraction rounded up, 0 for no share. Rounded to nine places first, so 0.3 of 10 is 3, not
    the 4 that float arithmetic gives."""
    if share <= 0 or words <= 0:
        return 0
    return math.ceil(round(share * words, 9))


def rank_units(unit_forms: "list[set[str]]", terms: "list[str]",
               need: int = 2, share: float = 0.0) -> "list[tuple[float, int, list[str]]]":
    """`(score, index, matched terms)` for each unit that shares at least `need` of the words of `terms` (two by
    default; all of them when the node has fewer), best first, ties in source order. A term weighs log(units /
    units that use it), so a word that nearly every paragraph uses weighs almost nothing and the words that name
    the node's mechanism decide.

    Words, not spellings (0.24.5, `word_groups`): through 0.24.4 a claim that wrote both `test` and `tests` met a
    two-word bar with a paragraph that said only `test`. On the field graph three of the seven Spanish pins an
    English abstract would have woken under the two-word rule shared one word with it in two spellings
    (demo/demos, tests/test, versiones/version).

    ``share`` (0.37.4, the wake of an item waiting for a source alone) asks a unit to hold that share of the words
    too (`share_need`), so it decides only for an item with more words than ``need / share``. The score is
    unchanged, so passages rank as before."""
    n = len(unit_forms)
    if not n or not terms:
        return []
    tforms = {t: _forms(t) for t in terms}
    df = {t: sum(1 for fs in unit_forms if tforms[t] & fs) for t in terms}
    idf = {t: (math.log(n / df[t]) if df[t] else 0.0) for t in terms}
    group = word_groups(terms)
    words = len(set(group.values()))
    need = max(min(need, words), share_need(words, share))
    ranked = []
    for i, fs in enumerate(unit_forms):
        matched = [t for t in terms if tforms[t] & fs]
        if len({group[t] for t in matched}) >= need:
            ranked.append((round(sum(idf[t] for t in matched), 6), i, matched))
    ranked.sort(key=lambda row: (-row[0], row[1]))
    return ranked


def unit_excerpt(text: str, units: "list[tuple[int, int]]", best: int, max_chars: int = EXCERPT_CHARS) -> str:
    """The unit `best` of `text` with its neighbouring units on both sides while the run stays within
    `max_chars`, cut from `text` itself, so its sentences are the source's own."""
    if not units:
        return ""
    lo = hi = best
    while True:
        grew = False
        for nlo, nhi in ((lo - 1, hi), (lo, hi + 1)):
            if 0 <= nlo and nhi < len(units) and units[nhi][1] - units[nlo][0] <= max_chars:
                lo, hi, grew = nlo, nhi, True
        if not grew:
            break
    s, e = units[lo][0], units[hi][1]
    return text[s:e] if e - s <= max_chars else text[s:s + max_chars]


def item_signature(kind: str, item) -> str:
    """sha256 of what a grounder judged in a pin: a node's label and body, or an edge's ends, relation, span
    and notes. A change to any of them is a new pin to judge."""
    if kind == "node":
        payload = f"{item.label or ''}\n{item.body or ''}"
    else:
        payload = json.dumps([item.source, item.relation, item.target, item.span or "", item.notes or ""],
                             ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def unsupported_record(kind: str, item_id: str, at: str, source_sig: str, item_sig: str, note: str,
                       usable: "list[str] | None" = None) -> str:
    """One ledger line (0.20.1): the pin, when it was judged, the signatures of the sources and of the pin it
    was judged against, and the grounder's note on what it looked for and did not find. `usable` (0.22.1) is
    the sha256 of each file that could support anything when it was judged, so a later source the policy does
    not accept, or a stricter policy, does not offer the item again (`waits_for_sources`)."""
    rec = {"kind": kind, "item": item_id, "at": at, "source_sig": source_sig,
           "item_sig": item_sig, "evidence": UNSUPPORTED_EVIDENCE, "note": note}
    if usable is not None:
        rec["usable"] = sorted(set(usable))
    return json.dumps(rec, ensure_ascii=False)


def unsupported_records(lines, *, reported: bool = False) -> "dict[tuple[str, str], dict[str, str]]":
    """(kind, item id) -> its latest record's `{"at", "source_sig", "item_sig"}` (with its `evidence`, `usable`
    and, since 0.24.0, its `note`: what the grounder looked for, which `/burgess:kg-sources find` shows), from
    the ledger's lines. A line that is not such a record (a torn last line, a hand edit, another shape) is
    skipped, never an error. With `reported`, only the records that name a work an outside text reports the claim
    from (`reported_work`) are read, so a later record made for another reason does not hide the last of them
    (0.38.27)."""
    out: "dict[tuple[str, str], dict[str, str]]" = {}
    for line in lines:
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if not isinstance(rec, dict):
            continue
        kind, item, at = rec.get("kind"), rec.get("item"), rec.get("at")
        if kind not in ("node", "edge") or not isinstance(item, str) or not item or not isinstance(at, str):
            continue
        if reported and not reported_work(rec["note"] if isinstance(rec.get("note"), str) else ""):
            continue
        prev = out.get((kind, item))
        if prev is None or at >= prev["at"]:
            evidence = rec.get("evidence")
            entry = {"at": at, "source_sig": str(rec.get("source_sig") or ""),
                     "item_sig": str(rec.get("item_sig") or ""),
                     "evidence": evidence if isinstance(evidence, int) else 1}
            usable = rec.get("usable")
            if isinstance(usable, list) and all(isinstance(h, str) for h in usable):
                entry["usable"] = list(usable)
            if isinstance(rec.get("note"), str):
                entry["note"] = rec["note"]
            out[(kind, item)] = entry
    return out


def record_stands(record: "dict | None", item_sig: str) -> bool:
    """Whether an unsupported record is about the item as it reads now, judged with the evidence a grounder gets
    now (`UNSUPPORTED_EVIDENCE`)."""
    return bool(record) and record.get("evidence", 1) >= UNSUPPORTED_EVIDENCE and record["item_sig"] == item_sig


def notes_since(record: "dict | None", edge) -> "str | None":
    """The notes `edge` gained since an unsupported `record` was made (0.38.27), or None when the record was not made
    against its ends, relation and span as they are now.

    A record holds the signature of the edge it judged, its notes included (`item_signature`), and an edge's notes only
    grow, by segments joined with ` | `. So the notes it was judged with are the beginning of the ones it has whose
    signature is the record's, and the rest came later. A separator inside a quoted span is only one more beginning to
    try. A claim whose span has moved since matches none, and neither does one whose notes, as the record judged them,
    were edited by hand."""
    if not record or not record.get("item_sig"):
        return None
    notes, judged = edge.notes or "", copy.copy(edge)
    cuts = [m.start() for m in re.finditer(re.escape(NOTE_SEPARATOR), notes)]
    for end in (len(notes), *reversed(cuts), 0):
        judged.notes = notes[:end]
        if item_signature("edge", judged) == record["item_sig"]:
            return notes[end:]
    return None


def waits_for_sources(record: "dict | None", source_sig: str, item_sig: str, *,
                      usable: "list[str] | None" = None, configured_sig: "str | None" = None,
                      configured: "list[str] | None" = None, wakes=None, linked: bool = False) -> bool:
    """True when an item was judged unsupported against this very item, with the evidence a grounder gets now
    (`UNSUPPORTED_EVIDENCE`), and no usable source has appeared since, so judging it again would only repeat
    the verdict-less outcome.

    Since 0.22.1 "no usable source has appeared" is a set test when the caller passes `usable`, the sha256 of
    each file the policy accepts now: the item waits while every one of them was already usable when it was
    judged. So registering a source the policy does not accept, removing a source, or a stricter policy does
    not offer it again, while a new or edited usable file, or a looser policy, does. Through 0.22.0 any change
    to any file or to the policy woke it: on 2026-11-22 a level-4 preprint registered under a policy requiring
    level 1 woke 119 pins that nothing could ground.

    A record made before 0.22.1 carries no `usable` list. When its `source_sig` is the signature of the
    configured sources as they are now (`configured_sig`), it was judged against exactly these notes, all usable
    under the default policy of the time, so `configured` (their hashes) stands for its list. Otherwise the
    signatures must match, as through 0.22.0.

    `wakes` (0.24.0) narrows the set test: called with the hashes of the usable files the item was not judged
    against, it says whether one of them was found for the item or bears on it, and the item waits when none
    does. Through 0.23.1 any new usable file woke every waiting item: in the field, one registered source sent
    all 119 waiting pins back to a grounder. Without `wakes` the set test stands alone, as before.

    `linked` (0.38.25): a usable source was named for the item after it was recorded. The copy may have been
    usable then already, so the set test does not see it: nobody had said that it was about this item."""
    if linked or not record_stands(record, item_sig):
        return False
    recorded = record.get("usable")
    if recorded is None and configured_sig and record["source_sig"] == configured_sig:
        recorded = configured
    if recorded is not None and usable is not None:
        new = set(usable) - set(recorded)
        if not new:
            return True
        return wakes is not None and not wakes(new)
    return record["source_sig"] == source_sig


def parse_lead(text: "str | None", edge_types) -> "tuple[tuple[str, str, str] | None, str]":
    """A lead as a grounder types it, `<head-id> <relation> <tail-id>`: the ids slugged, the relation one of
    the pack's (`defends-against` names `defends_against`). Returns ``(triple, "")``, or ``(None, problem)``.
    The lead is the edge a rejected claim's span does state (0.9.0); its span is that claim's own."""
    parts = (text or "").split()
    if len(parts) != 3:
        return None, "write a lead as '<head-id> <relation> <tail-id>'"
    head, relation, tail = slug(parts[0]), parts[1].lower().replace("-", "_"), slug(parts[2])
    if relation not in edge_types:
        return None, f"the pack declares no relation {parts[1]!r}"
    if head == tail:
        return None, "a lead joins two different nodes"
    return (head, relation, tail), ""


def lead_of(notes: "str | None") -> "tuple[str, str, str] | None":
    """The latest lead recorded in an edge's notes (the ``lead: <head> <relation> <tail>`` segment
    `kg_ground` appends), or None. A later lead replaces an earlier one, and a later ``lead: none``
    (`LEAD_NONE`, 0.11.1) withdraws it."""
    found = _LEAD.findall(notes or "")
    if not found:
        return None
    head, relation, tail, withdrawn = found[-1]
    return None if withdrawn else (head, relation, tail)


def lead_from(notes: "str | None") -> "str | None":
    """The rejected edge an edge was written from as its lead: its notes open with
    ``lead (from <edge-id>)``. None for any other edge."""
    m = _LEAD_FROM.match((notes or "").lstrip())
    return m.group(1) if m else None


def _opening_passage(notes: "str | None") -> "tuple[dict, int] | None":
    """The JSON object of the passage segment ``notes`` open with, and where it ends in the stripped notes;
    None when they open with no such segment (`PASSAGE_MARK`, 0.19.0)."""
    text = (notes or "").lstrip()
    if not text.startswith(PASSAGE_MARK):
        return None
    try:
        value, end = json.JSONDecoder().raw_decode(text, len(PASSAGE_MARK))
    except ValueError:
        return None
    return (value, end) if isinstance(value, dict) else None


def passage_of(notes: "str | None") -> "tuple[str, str] | None":
    """``(span, source_file)`` of the passage a proposal's notes open with (0.19.0): the span a second
    construction wrote the proposed edge from, as `kg_propose` recorded it once it verified against a
    configured source. None for any other edge, and for a segment that is not one the engine writes."""
    found = _opening_passage(notes)
    if found is None:
        return None
    span, name = found[0].get("span"), found[0].get("source_file", "")
    if not (isinstance(span, str) and span.strip() and isinstance(name, str)):
        return None
    return span, name


def without_passage(notes: "str | None") -> str:
    """``notes`` without the passage segment they open with, and its ` | ` separator; unchanged when they
    open with none."""
    found = _opening_passage(notes)
    if found is None:
        return notes or ""
    rest = (notes or "").lstrip()[found[1]:]
    return rest[3:] if rest.startswith(" | ") else rest.lstrip()


def with_passage(notes: "str | None", span: str, source_file: str) -> str:
    """``notes`` opened by the passage segment for ``span`` in ``source_file``, replacing any it opened with."""
    segment = PASSAGE_MARK + json.dumps({"span": span, "source_file": source_file}, ensure_ascii=False)
    rest = without_passage(notes)
    return segment + (" | " + rest if rest else "")


def _focus_words(text: str) -> "list[str]":
    """The words a focus is matched by, in the focus and in what it may name (0.42.3): the content words (`_words`) and
    the short ones they leave out, a word of two letters or digits (`o2`, `IA`), a single digit, and a short word
    written with a symbol (`A*`). Through 0.42.2 the short ones were dropped from both sides. So
    `cliche-placas-tectonicas-o2` was read as `cliche-placas-tectonicas` and named its five siblings too, and a focus
    with nothing else left (`k-nn`, `o1-o3`, «IA») was read as none and named the whole graph. A single letter stays
    out, since most are what an apostrophe cuts off («Amdahl's»)."""
    return [w for w in _WORD.findall(_fold(text))
            if w not in _STOPWORDS and (len(w) > 1 or w.isdigit())] + _symbol_words(text)


def focus_ids(focus: str, nodes: "Iterable") -> "tuple[set[str], set[str]] | None":
    """``(node ids, edge ids)`` when `focus` is one or more full ids of this graph, separated by spaces or commas; else
    None, and it is read as words (`focus_matches`). An item asked for by its full id is asked for alone (0.42.3).
    `/burgess:kg-ground` said so through 0.42.2, but the id was read as words: a node's took every node whose name
    holds them too (88 ids of the first test project's 1,295), and an edge's named nothing at all, since no node
    holds the words of both its ends.

    A node's id of one word (`compression`) is not read as an id: it is how a user names a topic, and the other nodes
    with that word are part of it."""
    asked = [x for x in (w.strip("`'\"«»“”‘’.;:()[]").casefold() for w in (focus or "").replace(",", " ").split()) if x]
    if not asked:
        return None
    nodes = list(nodes)
    known = {n.id for n in nodes if "-" in n.id}
    claims = {e.id for n in nodes for e in n.edges}
    if not all(x in known or x in claims for x in asked):
        return None
    return {x for x in asked if x in known}, {x for x in asked if x in claims}


def focus_matches(focus: str, node_id: str, label: str, also_called: Iterable[str] = ()) -> bool:
    """True when every word of `focus` (`_focus_words`) names the node: occurs among the words of its id, of its
    label or of its other names (`also_called`, 0.40.0), singular or plural, accents ignored (the `buildplan` word
    rules). An empty focus, or one with function words alone, matches everything."""
    wanted = _focus_words(focus)
    if not wanted:
        return True
    have: "set[str]" = set()
    for w in _focus_words(" ".join([node_id.replace("-", " "), label or "", *also_called])):
        have |= _forms(w)
    return all(_forms(w) & have for w in wanted)


def batches(items: list, size: int) -> "list[list]":
    """`items` in consecutive chunks of `size` (the last one shorter)."""
    return [items[i:i + size] for i in range(0, len(items), size)]


def node_star_batches(items: list, ends: dict, size: int) -> "list[list]":
    """The queue in batches of `size` that keep each queued node with the queued edges that touch it
    (0.17.1).

    `items` is the plan's queue in its order, as `{"id", "kind"}` dicts, and `ends` maps each queued edge
    id to its two node ids. A queued node, the queued edges that touch it, and any other queued node those
    edges reach make one unit, its nodes first. A unit is never split: it joins the current batch when it
    fits, else it starts the next one, and a unit larger than `size` is a batch of its own. The rest is
    packed in queue order, as `batches` packs it, so a queue with no node comes out exactly as `batches`
    cuts it.

    Through 0.17.0 the queue was cut every `size` items. On the field graph of 2026-11-15 a generated
    compression sat in one batch and its star edges in all three. Two grounders judged it at the same time:
    one rejected the node while another grounded an edge into it."""
    parent = {it["id"]: it["id"] for it in items if it["kind"] == "node"}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    touched = {it["id"]: [n for n in ends.get(it["id"], ()) if n in parent]
               for it in items if it["kind"] == "edge"}
    for nodes in touched.values():
        for a, b in zip(nodes, nodes[1:]):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[rb] = ra

    def unit_of(it):
        if it["kind"] == "node":
            return find(it["id"])
        nodes = touched.get(it["id"])
        return find(nodes[0]) if nodes else None

    members: dict = {}
    for it in items:
        key = unit_of(it)
        if key is not None:
            members.setdefault(key, []).append(it)
    units, emitted = [], set()
    for it in items:
        key = unit_of(it)
        if key is None:
            units.append([it])
        elif key not in emitted:
            emitted.add(key)
            unit = members[key]
            units.append([m for m in unit if m["kind"] == "node"] + [m for m in unit if m["kind"] != "node"])
    out, cur = [], []
    for unit in units:
        if cur and len(cur) + len(unit) > size:
            out.append(cur)
            cur = []
        cur.extend(unit)
        if len(cur) >= size:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def _paragraphs(text: str) -> "list[str]":
    """The blank-line separated paragraphs of `text` that hold anything, the unit an excerpt is cut in."""
    return [p for p in _PARAGRAPH_BREAK.split(text) if p.strip()]


def _window(units: "list[str]", sep: str, widths, nspan: str) -> "tuple[int, int] | None":
    """`(lo, hi)` of the first run of `units` that holds the normalized span `nspan`, the narrowest width of
    `widths` first; None when no run does."""
    for width in widths:
        for i in range(len(units) - width + 1):
            if span_present_in(nspan, normalize_text(sep.join(units[i:i + width]))):
                return i, i + width
    return None


def _widen(units: "list[str]", sep: str, lo: int, hi: int, cap: int, floor: int = 0) -> "tuple[int, int]":
    """`(lo, hi)` grown one unit at a time on either side while the joined run stays within `cap`."""
    while True:
        grew = False
        for nlo, nhi in ((lo - 1, hi), (lo, hi + 1)):
            if floor <= nlo and nhi <= len(units) and len(sep.join(units[nlo:nhi])) <= cap:
                lo, hi, grew = nlo, nhi, True
        if not grew:
            return lo, hi


def span_excerpt(text: str, span: str, max_chars: int = EXCERPT_CHARS) -> "str | None":
    """The part of `text` (one source section) that holds `span`, with its neighbours as context, at most
    `max_chars` long; None when the span is not in the section.

    The unit is the paragraph (blank-line separated). The smallest run of one to three consecutive paragraphs
    that holds the span is the core, and neighbouring paragraphs are added on both sides while the whole stays
    under the cap. A core longer than the cap, such as a long table with no blank lines, is cut down the same
    way to the lines that hold the span and their neighbours. Matching is the span check's own
    (`normalize_text`), so whatever verified at the boundary is found here.

    A span in a body row of a table cut that way keeps the table's header and rule rows on top, with a
    `TABLE_GAP` line where rows were skipped (0.8.0). Through 0.7.0 the cut kept only the rows around the
    span: the field corpus's 60-line mechanism matrix reached its grounders without the row that names its
    columns (`| Mecanismo | Cubre | … |`), so one grounder guessed what the columns meant and grounded three
    rows, and another judged a fourth row two bare cells and rejected it."""
    if not span or not span.strip() or not text:
        return None
    nspan = normalize_text(span)
    paragraphs = _paragraphs(text)
    found = _window(paragraphs, "\n\n", (1, 2, 3), nspan)
    if found is None:
        return None
    lo, hi = found
    core = "\n\n".join(paragraphs[lo:hi])
    if len(core) <= max_chars:
        lo, hi = _widen(paragraphs, "\n\n", lo, hi, max_chars)
        return "\n\n".join(paragraphs[lo:hi])
    lines = core.split("\n")
    found = _window(lines, "\n", range(1, min(len(lines), 12) + 1), nspan)
    if found is None:  # the span runs across more lines than a window covers: hand back the head of the core
        return core[:max_chars]
    lo, hi = found
    head = _table_head(lines, lo)
    if head is not None:
        first, body = head
        top = lines[first:body]
        # room for the rows once the header, a gap line and their line breaks are counted
        room = max_chars - len("\n".join(top)) - len(TABLE_GAP) - 2
        if len("\n".join(lines[lo:hi])) <= room:
            lo, hi = _widen(lines, "\n", lo, hi, room, floor=body)
            return "\n".join(top + ([TABLE_GAP] if lo > body else []) + lines[lo:hi])
    lo, hi = _widen(lines, "\n", lo, hi, max_chars)
    excerpt = "\n".join(lines[lo:hi])
    return excerpt if len(excerpt) <= max_chars else excerpt[:max_chars]


def claim_names(ends, nodes: dict) -> "list[str]":
    """The ids and labels of a claim's ends (0.38.5), ``ends`` being its two node ids and ``nodes`` the canon's
    nodes by id: what `naming_index` places its passage by. An end the canon does not hold gives its id alone. An
    end's other names count too (`also_called`, 0.40.0): a claim a merge brought over is stated where its section
    writes the retired name."""
    out: "list[str]" = []
    for end in ends:
        n = nodes.get(slug(end))
        out += [end, n.label] if n is not None and getattr(n, "label", None) else [end]
        out += getattr(n, "also_called", ())
    return out


def naming_index(texts: "list[str]", span: str, names, excerpts: "list[str] | None" = None) -> int:
    """Which of ``texts``, the sections that all hold ``span`` word for word, in source order, a claim's passage is
    placed in, by index (0.38.5). ``names`` are the ids and labels of the claim's nodes (`claim_names`). The section
    whose excerpt around the passage (`span_excerpt`, or ``excerpts`` when the caller has them) holds the most of
    their words wins, then the one whose whole text does (`buildplan.names_found`), then the first. One section,
    or no names, is the first, as every passage was through 0.38.4.

    A fact sheet repeats its template lines in every sheet of a report, and such a line is a whole limit the
    extractor and the adversarial grounder write against the sheet's concept (0.38.0). Only the sheet around it says
    which concept, and the claim's own nodes pick it. The engine shows a claim's passage in that section
    (`KGEngine._span_context`), places it there wherever it locates a claim by its span (`KGEngine._span_section`),
    and the projector reads a file's new text against it (`Projector._span_file_bears`)."""
    if len(texts) < 2 or not names:
        return 0

    def score(i: int) -> "tuple[int, int]":
        near = excerpts[i] if excerpts is not None else (span_excerpt(texts[i], span) or "")
        return names_found(near, names), names_found(texts[i], names)

    best, top = 0, score(0)
    for i in range(1, len(texts)):
        got = score(i)
        if got > top:
            best, top = i, got
    return best


def _table_head(lines: "list[str]", i: int) -> "tuple[int, int] | None":
    """`(first, body)` for the markdown table whose body holds line `i`: `lines[first:body]` are its header and
    rule rows, and its body starts at `body`. None when line `i` is no table body row."""
    if not lines[i].lstrip().startswith("|"):
        return None
    first = i
    while first > 0 and lines[first - 1].lstrip().startswith("|"):
        first -= 1
    if first + 2 <= i and _TABLE_RULE.match(lines[first + 1]):
        return first, first + 2
    return None


def grounding_spans(body: "str | None") -> "list[tuple[str, str]]":
    """`(span, file)` for each support span a node was promoted on, read from the paragraphs the promotion
    writes into its body: `grounding span: <span>`, then `grounding source: <file>` (0.16.1). `file` is ""
    when no such paragraph follows, as on a node promoted through 0.16.0."""
    paragraphs = [p.strip() for p in _paragraphs(body or "")]
    out = []
    for i, p in enumerate(paragraphs):
        if not p.startswith(GROUNDING_SPAN_MARK):
            continue
        span = p[len(GROUNDING_SPAN_MARK):].strip()
        after = paragraphs[i + 1] if i + 1 < len(paragraphs) else ""
        name = after[len(GROUNDING_SOURCE_MARK):].strip() if after.startswith(GROUNDING_SOURCE_MARK) else ""
        if span:
            out.append((span, name))
    return out


def nearest_pair(text: str, spans_a: "list[str]", spans_b: "list[str]") -> "tuple[int, str, str] | None":
    """`(gap, span_a, span_b)`: the span of each list that lies nearest a span of the other in `text`, one
    source section, with `gap` the number of paragraphs between them (0 when they share a paragraph or touch).
    A span sits where `span_excerpt` finds it, in the narrowest run of one to three paragraphs that holds it.
    Between pairs as near, two spans that share a paragraph win over two that only touch, and then the earlier
    span of each list. None when a list has no span that sits in such a run."""
    paragraphs = _paragraphs(text)
    runs = [(i, i + width, normalize_text("\n\n".join(paragraphs[i:i + width])))
            for width in (1, 2, 3) for i in range(len(paragraphs) - width + 1)]

    def placed(spans: "list[str]") -> "list[tuple[str, int, int]]":
        out = []
        for span in spans:
            nspan = normalize_text(span)
            hit = next(((lo, hi) for lo, hi, norm in runs if span_present_in(nspan, norm)), None)
            if nspan and hit is not None:
                out.append((span, *hit))
        return out

    best, best_key = None, None
    in_b = placed(spans_b)
    for sa, la, ha in placed(spans_a):
        for sb, lb, hb in in_b:
            apart = max(la, lb) - min(ha, hb)    # below 0: the runs share a paragraph; 0: they touch
            key = (max(0, apart), apart >= 0)
            if best_key is None or key < best_key:
                best, best_key = (key[0], sa, sb), key
    return best


def pair_excerpts(text: str, span_a: str, span_b: str, max_chars: int = EXCERPT_CHARS) -> "list[str]":
    """The excerpts of `text`, one source section, that show both spans, within `max_chars` together. When
    the paragraphs from one span to the other fit, that passage is the one excerpt, widened with its
    neighbours as `span_excerpt` widens. Otherwise each span gets its own `span_excerpt` of half the room,
    `span_a`'s first, and one excerpt that already holds the other span is kept alone."""
    na, nb = normalize_text(span_a), normalize_text(span_b)
    if na == nb:
        one = span_excerpt(text, span_a, max_chars)
        return [one] if one is not None else []
    paragraphs = _paragraphs(text)
    wa = _window(paragraphs, "\n\n", (1, 2, 3), na) if na else None
    wb = _window(paragraphs, "\n\n", (1, 2, 3), nb) if nb else None
    if wa is not None and wb is not None:
        lo, hi = min(wa[0], wb[0]), max(wa[1], wb[1])
        if len("\n\n".join(paragraphs[lo:hi])) <= max_chars:
            lo, hi = _widen(paragraphs, "\n\n", lo, hi, max_chars)
            return ["\n\n".join(paragraphs[lo:hi])]
    half = max_chars // 2
    ea, eb = span_excerpt(text, span_a, half), span_excerpt(text, span_b, half)
    if ea is not None and span_present_in(nb, normalize_text(ea)):
        return [ea]
    if eb is not None and span_present_in(na, normalize_text(eb)):
        return [eb]
    return [x for x in (ea, eb) if x is not None]
