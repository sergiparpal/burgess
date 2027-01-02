"""One concept under two names (0.41.0): what the engine hands the reader that looks for such pairs.

An extractor names a concept as its section writes it, so a graph comes to hold «RL» beside «Aprendizaje por
refuerzo», or one thing in two languages. No rule by name finds these pairs: on the seven test graphs of 2027-01-01
the best one was right in 7 of the 53 it offered. A reader does, when it sees each concept's definition and then the
passages of the pairs it has in mind. Replayed on six real builds, five of them twice, a Sonnet reader of the new concepts against
all the others offered 101 pairs, and the second look kept 75. Two blind judges had both called 66 of those one
concept, at least one of them 74, and the last one they had not been shown.

So the language work stays in the subagent (`agents/matcher.md`), and this module holds the deterministic half: which
concepts are new, one line of text for each, cut into answers a tool can give whole, and the passages a concept's
claims quote. It judges nothing and merges nothing. The user says which pairs to merge (`KGEngine.kg_merge`)."""
from __future__ import annotations

import re
from datetime import datetime

from .evidence import REFUTED_BY_MARK
from .groundplan import NOTE_SEPARATOR, lead_of
from .model import EpistemicState, FAILURE_STATES, Node, Provenance, UNDECLARED_TYPE, slug

# How much of a concept's definition its line shows. Without the definitions of the concepts already in the graph, a
# reader of random splits of three graphs was right in 58 of 76 pairs, instead of 65 of 72.
DEFINITION_CHARS = 160
# And how much of it is shown beside its passages, and how many of those, with how much of each.
VIEW_DEFINITION_CHARS = 300
MAX_PASSAGES = 3
PASSAGE_CHARS = 220
# One answer's share of the list: under the 100,000 characters Claude Code shows whole from a tool that declares them
# (`server._WHOLE_ANSWER`), with room for what JSON adds. The largest test graph (1,295 concepts) takes three.
PART_CHARS = 80_000
# The pairs one call reads the passages of: about 2,000 characters each.
MAX_PAIRS = 40
MAX_WHY_CHARS = 200
# What a merge would lose (0.42.2): how many of the verified claims are shown, and how much of a rejection's reason.
MAX_LOST = 10
REASON_CHARS = 300
# How a grounder opens the reason of a rejection (`agents/grounder.md`, the note of a verdict).
_REASON = re.compile(r"(?:vague|no-support|wrong-relation|wrong-node)\b")

_DEAD = frozenset({EpistemicState.REJECTED, EpistemicState.FAILED, EpistemicState.OBSOLETE})


def compared(node: Node) -> bool:
    """Whether a node is a concept of the sources: not a proposal (`hypothesized`: a compression, a pin, a cliché, all
    written by a generator in its own words), and not one a grounder judged not to stand."""
    return node.provenance != Provenance.HYPOTHESIZED and node.epistemic_state not in _DEAD


def _flat(text: "str | None", limit: int, clean=str) -> str:
    """``text`` on one line, cut at ``limit``. ``clean``, the egress scrub, reads it whole: once cut, half a secret no
    longer looks like one."""
    text = " ".join(clean(text or "").split())
    return text if len(text) <= limit else text[:limit].rstrip() + "…"


def type_name(node: Node) -> str:
    """The node's type, or `untyped` for a placeholder no extractor declared."""
    return "untyped" if node.node_type == UNDECLARED_TYPE else node.node_type


def concept_line(node: Node, clean=str) -> str:
    """One concept for the reader: `id | label | type | definition`, its other names beside the label."""
    label = node.label
    if node.also_called:
        label += f" (also called: {'; '.join(node.also_called)})"
    label = " ".join(clean(label).split())
    return f"{node.id} | {label} | {type_name(node)} | {_flat(node.body, DEFINITION_CHARS, clean) or '(none)'}"


def split_new(nodes, since: "datetime | None", parse) -> "tuple[list[Node], list[Node]]":
    """``(new, known)``, each by id: the compared nodes created at or after ``since`` and the others. Without a time
    every concept is new, so the reader compares the whole graph. ``parse`` reads a node's `created_at`; one it cannot
    read belongs to an earlier build."""
    new: "list[Node]" = []
    known: "list[Node]" = []
    for n in sorted((n for n in nodes if compared(n)), key=lambda n: n.id):
        at = parse(n.created_at) if since is not None else None
        (new if since is None or (at is not None and at >= since) else known).append(n)
    return new, known


def parts(new: "list[Node]", known: "list[Node]", clean=str, limit: int = PART_CHARS) -> "list[dict[str, list[str]]]":
    """The two lists as lines, the new ones first, cut into answers of at most ``limit`` characters. Always at least
    one part. A line is never cut, so a part holds at least one."""
    out: "list[dict[str, list[str]]]" = [{"new": [], "known": []}]
    size = 0
    for key, nodes in (("new", new), ("known", known)):
        for n in nodes:
            line = concept_line(n, clean)
            if size and size + len(line) + 1 > limit:
                out.append({"new": [], "known": []})
                size = 0
            out[-1][key].append(line)
            size += len(line) + 1
    return out


def passages(nodes) -> "dict[str, list[dict]]":
    """For each node id, the live claims that touch it and quote a passage, as ``{claim, span, other}``: the
    grounded ones first, then the unverified."""
    out: "dict[str, list[tuple[bool, dict]]]" = {}
    for n in nodes:
        for e in n.edges:
            if not e.span or e.epistemic_state in _DEAD:
                continue
            a, b = slug(e.source), slug(e.target)
            row = {"claim": f"{a} {e.relation} {b}", "span": e.span}
            waiting = e.epistemic_state != EpistemicState.GROUNDED
            for me, other in ((a, b), (b, a)):
                out.setdefault(me, []).append((waiting, {**row, "other": other}))
    return {k: [row for _w, row in sorted(v, key=lambda x: x[0])] for k, v in out.items()}


def concept_view(node: Node, quoted: "dict[str, list[dict]]", beside: str, clean=str) -> dict:
    """One concept of a pair with its definition and up to `MAX_PASSAGES` passages, those of a claim that joins it to
    ``beside``, the pair's other concept, first: two things the notes relate to each other are seldom one."""
    rows = sorted(quoted.get(node.id, []), key=lambda r: r["other"] != beside)[:MAX_PASSAGES]
    return {"id": node.id, "label": node.label, "node_type": type_name(node),
            "body": _flat(node.body, VIEW_DEFINITION_CHARS, clean),
            **({"also_called": list(node.also_called)} if node.also_called else {}),
            "claims": [{"claim": r["claim"], "span": _flat(r["span"], PASSAGE_CHARS, clean)} for r in rows]}


# ---- what a merge would lose (0.42.2) ----------------------------------------------------------------------

# A judged node's reasons, in its body: `KGEngine.kg_ground` writes each as a paragraph, `verdict (<state>): <note>`,
# after the counter-claim that refuted a failed one (`REFUTED_BY_MARK`).
_VERDICT = re.compile(r"verdict \((\w+)\): ")


def verdict_paragraphs(node: Node) -> "list[str]":
    """The paragraphs of a node's body that say how it was judged, oldest first."""
    return [p for p in (node.body or "").split("\n\n") if _VERDICT.match(p) or p.startswith(REFUTED_BY_MARK)]


def judged_apart(a: Node, b: Node) -> "tuple[Node, Node] | None":
    """``(the judged one, the other)`` when one of two nodes is rejected or failed and the other has not that same
    verdict, so no merge may join them (0.42.4); else None. Of a failed node and a rejected one, the failed."""
    if a.epistemic_state == b.epistemic_state or not {a.epistemic_state, b.epistemic_state} & FAILURE_STATES:
        return None
    rank = {EpistemicState.FAILED: 0, EpistemicState.REJECTED: 1}
    return tuple(sorted((a, b), key=lambda n: rank.get(n.epistemic_state, 2)))


def judged_view(node: Node, clean=str) -> dict:
    """A rejected or failed node for the user: its name, its verdict and the latest reason given for it. A reason opens
    with its kind (`_REASON`); a note that does not, such as a confirmation's, counts only when none does."""
    found = ((_VERDICT.match(p), p) for p in verdict_paragraphs(node))
    notes = [p[m.end():] for m, p in found if m and m.group(1) == node.epistemic_state.value]
    reason = _flat(next((n for n in reversed(notes) if _REASON.match(n)), notes[-1] if notes else ""), REASON_CHARS, clean)
    return {"id": node.id, "label": _flat(node.label, PASSAGE_CHARS, clean), "state": node.epistemic_state.value,
            **({"reason": reason} if reason else {})}


def claim_text(edge) -> str:
    return f"{slug(edge.source)} {edge.relation} {slug(edge.target)}"


def rejection_reason(notes: "str | None") -> str:
    """The reason of the latest rejection in an edge's notes, or "" when no segment opens with one."""
    found = [s for s in (notes or "").split(NOTE_SEPARATOR) if _REASON.match(s)]
    return found[-1] if found else ""


def lost_claim(was, stands, against, clean=str) -> dict:
    """One verified claim a merge would lose, for the user and for the reader. ``was`` is the edge (or the idea, a
    node) before the merge,
    ``stands`` the one left at its id after it (None when the merge drops the claim), and ``against`` the rejected or
    failed edge, as it was, that it folds into.

    ``corrects`` marks the claim a grounder wrote as the right form of that rejected one (its lead): it read the
    passage and told the two concepts apart, which is the best sign that they are not one."""
    if isinstance(was, Node):     # a verified idea, whose verdict goes with its node
        return {"id": was.id, "claim": _flat(was.label, PASSAGE_CHARS, clean), "becomes": "dropped",
                "why": "it is an idea verified by itself, and the concept it would join is not verified"}
    row = {"id": was.id, "claim": claim_text(was), "span": _flat(was.span, PASSAGE_CHARS, clean)}
    if stands is None:
        return {**row, "becomes": "dropped", "why": "it relates the two concepts, and one concept has no relation to itself"}
    row["becomes"] = stands.epistemic_state.value
    if against is not None:
        reason = _flat(rejection_reason(against.notes), REASON_CHARS, clean)
        row["against"] = {"id": against.id, "claim": claim_text(against), **({"reason": reason} if reason else {})}
        lead = lead_of(against.notes)
        if lead and (slug(lead[0]), lead[1], slug(lead[2])) == (slug(was.source), was.relation, slug(was.target)):
            row["corrects"] = True
    return row


def losses(lost, clean=str) -> "dict | None":
    """``{"verified": how many, "claims": the first MAX_LOST}`` of the ``(was, stands, against)`` a merge would lose,
    those a grounder wrote as corrections first; or None when it loses none."""
    rows = [lost_claim(*x, clean) for x in lost]
    if not rows:
        return None
    rows.sort(key=lambda r: not r.get("corrects"))
    return {"verified": len(rows), "claims": rows[:MAX_LOST]}
