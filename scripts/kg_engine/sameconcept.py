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

from datetime import datetime

from .model import EpistemicState, Node, Provenance, UNDECLARED_TYPE, slug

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
