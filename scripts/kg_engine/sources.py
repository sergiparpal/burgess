"""SourceSet (R4): resolve a file | dir | glob of ``.md``/``.txt`` into an ordered ``{basename → text}``
map and make span verification **source-aware**.

This turns the previously-dead ``Edge.source_file`` field load-bearing: a span must verify against
*some* declared source, and when an edge names a ``source_file``, against *that* file specifically (a
lenient any-source fallback when the named basename isn't among the declared sources — legacy
``source.md`` / an agent typo — per Stage-0 Q1). Single-file is the trivial one-entry case, byte-identical
to the old single-blob path, so every existing single-source canon keeps verifying unchanged.

**Markdown/text only — no PDF/media** (a lossy transcript becoming a "verbatim" span would break
span-present, §1.5, and the deterministic tier). Pure stdlib + ``model.normalize_text``; read-only.
"""
from __future__ import annotations

import glob as _glob
import re
from dataclasses import dataclass
from pathlib import Path

from .model import normalize_text, span_present_in

_EXTS = (".md", ".txt")
_GLOB_CHARS = "*?["

# What starts a section: a level-2 ATX heading — `##` followed by whitespace. `###` and deeper never
# match (the char after `##` is `#`, not whitespace) and stay inside their section's body.
_SECTION_HEAD_RE = re.compile(r"^##\s+(.*)$")
# The same rule one level down, for a file whose sections are `###` subsections (see section_level).
# `####` and deeper never match it, for the same reason.
_SUBSECTION_HEAD_RE = re.compile(r"^###\s+(.*)$")
_HEAD_RES = {2: _SECTION_HEAD_RE, 3: _SUBSECTION_HEAD_RE}
# A fenced-code-block delimiter (``` or ~~~, optionally indented, with an optional info string). Lines
# INSIDE a fence are literal content, so a `## ...` there (a shell comment, Markdown-about-Markdown) is
# NOT a section heading — toggling on this keeps split_sections from carving a code block at such a line
# (review-fix: the single section-splitting home, so backend/projector/harness all inherit the fix).
_FENCE_RE = re.compile(r"^\s*(```|~~~)")


def _chunks(text: str, level: int = 2) -> "list[tuple[str | None, str | None, list[str]]]":
    """The section rule itself: ``(heading_line, title, body_lines)`` per section, in order, split at
    ATX headings of exactly ``level`` (2 or 3) outside fenced code. The preamble, the text before the
    first heading, comes first with ``heading_line`` and ``title`` both None, and only when it has any
    lines (blank ones included). An empty heading (``## `` alone) has the title ``""``. A section left
    open at EOF is always emitted. split_sections and plan_sections are both views over this, so they
    can never disagree about where a section starts."""
    head_re = _HEAD_RES[level]
    # Strip a single leading UTF-8 BOM (U+FEFF): a Windows/Notepad-authored .md is read with
    # encoding="utf-8" (SourceSet/harness/backend), which PRESERVES a leading BOM, and it would then
    # keep the first line `﻿## Heading` from matching `_SECTION_HEAD_RE` — folding the first
    # section into the preamble and losing its title. Fixed here (the single section-splitting home) so
    # every reader is covered; span verification is already BOM-immune via normalize_text (review-r8-8).
    if text.startswith("﻿"):
        text = text[1:]
    chunks: "list[tuple[str | None, str | None, list[str]]]" = []
    heading, title, buf = None, None, []  # title=None -> still in the preamble
    in_fence = False  # inside a ``` / ~~~ fenced code block — headings there are literal content
    for line in text.splitlines():
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            buf.append(line)
            continue
        m = None if in_fence else head_re.match(line)
        if m:
            if title is not None or buf:
                chunks.append((heading, title, buf))
            heading, title, buf = line, m.group(1).strip(), []
        else:
            buf.append(line)
    if title is not None or buf:
        chunks.append((heading, title, buf))
    return chunks


def split_sections(text: str, *, include_heading: bool = False,
                   preamble_title: str = "") -> "list[tuple[str, str]]":
    """Split a source document into ``(title, body)`` pairs at level-2 ``##`` headings — THE single
    home for the section rule (review-r5: it previously existed as four implementations with three
    algorithms across server/backend/projector/harness, all claiming to be "the SAME unit
    /kg-build extracts per subagent").

    ``include_heading`` keeps the raw heading line at the top of each section body (the extraction
    payload unit — the model needs the heading for context); the default drops it (coverage matches
    spans against body prose). Text before the first heading is emitted as one leading section
    titled ``preamble_title`` whenever any preamble lines exist (blank ones included — the historic
    behavior of every prior copy); an empty heading (``## `` alone) also falls back to
    ``preamble_title``. A section left open at EOF is always emitted.
    """
    return [(title or preamble_title,
             "\n".join(([heading] if include_heading and heading is not None else []) + lines))
            for heading, title, lines in _chunks(text, 2)]


# A `##` section this long (heading line and body, in characters) whose body holds two or more `###` subsections is
# planned at those subsections, one extractor each (0.36.0, `_long_section_parts`). Measured on 2026-12-04, on copies
# of the field notes' 44K list of 38 source cards (Sonnet extractors):
# - one extractor over the whole section wrote 4 and 6 claims, from 4 cards, and none of the cards' caveats (the
#   field build of 2026-12-03 wrote 4);
# - the same text in three `##` parts of about 15K wrote 6 and 8, from 5 or 6 cards;
# - one extractor per card wrote 14 from 9 of the first 17 cards, 4 of them caveats, where the others wrote 3 or 4
#   there and no caveat.
# A section also counted as covered once one claim quoted it, so its other cards never came back. And past about
# 50 KB Claude Code saves a tool's answer to a file instead of showing it (past 25,000 tokens, about 52,000
# characters of those notes, with an error): three sections of the field notes were there (69K, 77K and 101K), and
# after the cut no piece of them passes 27K. 20,000 leaves the notes' shorter lists whole: 13 of their 819 sections
# pass it, 22 would pass 15,000. The cost is one extractor per subsection.
LONG_SECTION_CHARS = 20_000
# A shorter `##` section is planned at its `###` subsections too when it is `MANY_SUBSECTIONS_CHARS` long or more and
# holds `MANY_SUBSECTIONS` of them or more (0.37.0, `_cut_at_subsections`). Measured on 2026-12-05, on byte copies of
# four mid-size sections of the field notes (Sonnet extractors, then the ground, one run per arm): built whole they
# gave 11 grounded claims, where the field holds 7 edges from them; built one extractor per `###` they gave 38, with 1
# rejected of 39, and 12 attacks against 2. The gain came from the sections that list parallel items:
# - 10 structures (13.4K) gave 4 grounded claims whole and 21 cut;
# - 6 tools (8.0K) gave 1 and 5;
# - 8 short phases (6.3K) gave 3 and 9;
# - 4 subsections of prose (9.0K) gave 3 and 3.
# Hence a count of subsections, not a length alone. 0.36.0 turned down cutting every section with `###`, whatever its
# length, because a short list costs one extractor per card for little. Six because the one section with four gained
# nothing and none with five was measured. In the first test project the rule cuts 6 more sections to extract, 48
# pieces, 34 of them quoted by no claim, and a reference list whose 11 pieces are left out with it.
MANY_SUBSECTIONS = 6
MANY_SUBSECTIONS_CHARS = 6_000
# Between a cut subsection's parent title and its own (0.36.0): «Fuentes (fichas) › E12. OpenAI — …».
SUBSECTION_SEPARATOR = " › "


# The title a file's preamble takes, the text before its first section heading (0.42.0, `plan_sections`). In
# parentheses, as `(untitled)` and `(whole file)` are: no heading of the file says it.
PREAMBLE_TITLE = "(text before the first heading)"
# A preamble unit says something (`preamble_says_something`) in this many words or more: «La fábrica funciona cuando
# verifica cada cambio.» has 7, «Nov 6, 2026 · @Ana» 2, and a line of a journal's page menu 1 to 4.
PREAMBLE_WORDS = 5
# Where a sentence ends: a full stop, a question or exclamation mark or an ellipsis after a word of two letters or more
# (an initial, «J. Yang», ends none), with any quotes, brackets or emphasis marks around it, before a space or the end
# of the unit; or a colon at the unit's end, which opens what follows.
_SENTENCE_END_RE = re.compile(r"""\w{2,}[)\]}"'»”’*_`]*[.!?…]+[)\]}"'»”’*_`]*(?:\s|$)|:[*_]*\s*$|[。！？]""")
_CJK_END = ("。", "！", "？")    # no spaces to count words by, so the mark alone is enough
_ANY_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}(?:\s|$)")
_ITEM_OR_ROW_RE = re.compile(r"^\s*(?:[-*+]\s|\d+[.)]\s|\|)")
_HAS_LETTER_RE = re.compile(r"[^\W\d_]")
_FRONT_MATTER_RE = re.compile(r"\A\s*---[ \t]*\n.*?\n(?:---|\.\.\.)[ \t]*(?:\n|\Z)", re.DOTALL)
_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)


def preamble_says_something(text: str) -> bool:
    """Whether a file's preamble holds text a claim could quote (0.42.0), rather than a title, a date and a byline:
    a paragraph with a sentence in it, or a list item or table row, of ``PREAMBLE_WORDS`` words or more. Heading
    lines, a YAML front matter block and HTML comments say nothing here.

    Measured on 2027-01-01 over the 61 sources of the test projects: 25 open with text that says something, 27 with a
    title, a byline or a page's menu, and 9 with a heading. In the first test project, whose notes are the user's own, 4
    of 13 pass: two open with their conclusion («Muy pocas cosas del andamiaje mejoran muchas tareas a la vez y
    siempre…»), one with a summary and one with what the document is for. A paper's page can pass on its licence or its
    citation: that costs one extractor, once, and only when the copy is built."""
    text = _COMMENT_RE.sub(" ", _FRONT_MATTER_RE.sub("", text or "", count=1))

    def long_enough(part: str) -> bool:
        return sum(1 for w in part.split() if _HAS_LETTER_RE.search(w)) >= PREAMBLE_WORDS

    def says(unit: str, item: bool) -> bool:
        if item and long_enough(unit):
            return True
        start = 0
        for end in _SENTENCE_END_RE.finditer(unit):
            # the sentence itself has to be long enough: a page menu's «Why HTML?» is not
            if end.group() in _CJK_END or long_enough(unit[start:end.end()]):
                return True
            start = end.end()
        return False

    paragraph: "list[str]" = []
    for line in text.splitlines() + [""]:
        item = _ITEM_OR_ROW_RE.match(line) is not None
        if line.strip() and not item and not _ANY_HEADING_RE.match(line):
            paragraph.append(line)
            continue
        if paragraph and says(" ".join(paragraph), False):
            return True
        paragraph = []
        if item and says(line, True):
            return True
    return False


def opens_with_a_byline(text: str) -> bool:
    """Whether the first of ``split_sections``' sections is a preamble that says nothing (0.42.0): lines before the
    file's first ``##`` heading, blank ones included, that hold no more than a title and a byline."""
    chunks = _chunks(text, 2)
    return len(chunks) > 1 and chunks[0][0] is None and not preamble_says_something("\n".join(chunks[0][2]))


@dataclass(frozen=True)
class PlannedSection:
    """One section of a /kg-build plan: the unit ONE extractor receives (0.5.0, kg_build_plan and
    kg_section). ``index`` is 1-based among the file's headed sections at its section_level; ``text``
    is the heading line plus the body, verbatim (before the egress scrub); ``body`` drops the heading.
    The title ``""`` marks a file with no heading at that level, which is one whole-file section.

    ``parent`` (0.36.0) is the title of the `##` section a `###` subsection was cut from
    (``_cut_at_subsections``: a long one, or since 0.37.0 one with many subsections); the subsection's
    ``title`` is then ``parent › its own heading``, and the text the section held before its first `###`,
    when it holds any, is a section of its own titled ``parent``. ``""`` for every other section.

    ``preamble`` (0.42.0) marks the text before the file's first section heading, titled ``PREAMBLE_TITLE``. Its
    ``index`` is 0, so the headed sections keep the numbers they have without it. It has no heading line of its own,
    so its ``text`` and its ``body`` are the same."""
    index: int
    title: str
    text: str
    body: str
    parent: str = ""
    preamble: bool = False

    @property
    def heading_title(self) -> str:
        """The section's own heading text: its ``title``, without the parent's for a cut subsection (0.36.0)."""
        prefix = self.parent + SUBSECTION_SEPARATOR
        return self.title[len(prefix):] if self.parent and self.title.startswith(prefix) else self.title


def section_level(text: str) -> int:
    """The heading level a file's sections sit at: 3 when its only ``##`` heading is the file's title
    and two or more ``###`` subsections carry the content, else 2. That is the rule /kg-build's Step 0b
    applied in Bash through 0.4.6 (FALLO 4: such a file had collapsed into one section, breaking
    span-isolation), now counted with the same fence-aware rule as the split itself."""
    h2 = sum(1 for heading, _t, _l in _chunks(text, 2) if heading is not None)
    if h2 > 1:
        return 2
    h3 = sum(1 for heading, _t, _l in _chunks(text, 3) if heading is not None)
    return 3 if h3 >= 2 else 2


def _cut_at_subsections(chars: int, subsections: int) -> bool:
    """Whether a `##` section of ``chars`` characters (heading line and body) whose body holds ``subsections`` `###`
    subsections is planned at them: one of ``LONG_SECTION_CHARS`` or more with two or more (0.36.0), or one of
    ``MANY_SUBSECTIONS_CHARS`` or more with ``MANY_SUBSECTIONS`` or more (0.37.0)."""
    if chars >= LONG_SECTION_CHARS:
        return subsections >= 2
    return chars >= MANY_SUBSECTIONS_CHARS and subsections >= MANY_SUBSECTIONS


def _long_section_parts(section: str) -> "list[tuple[str | None, str, str]] | None":
    """A `##` section cut at its `###` subsections (0.36.0, 0.37.0): ``(heading text or None, text, body)`` per piece,
    in order, or None when the section stays whole (``_cut_at_subsections``, the `###` counted outside fenced code).
    The first piece, whose heading is None, is the `##` heading line with the text before the first `###`; it is left
    out when nothing but blank lines follows that heading. Every other line of the section lands in exactly one
    piece, verbatim, by the fence-aware rule ``_chunks`` cuts files by."""
    if len(section) < min(LONG_SECTION_CHARS, MANY_SUBSECTIONS_CHARS):
        return None                                     # most sections: no need to look for their `###`
    chunks = _chunks(section, 3)
    if not _cut_at_subsections(len(section), sum(1 for heading, _t, _l in chunks if heading is not None)):
        return None
    parts: "list[tuple[str | None, str, str]]" = []
    for heading, title, lines in chunks:
        if heading is None:
            # the `##` heading line and any text before the first `###`: lines[0] is that heading line
            if any(ln.strip() for ln in lines[1:]):
                parts.append((None, "\n".join(lines), "\n".join(lines[1:])))
            continue
        parts.append((title or "(untitled)", "\n".join([heading] + lines), "\n".join(lines)))
    if section.endswith("\n"):
        # `splitlines` drops the final line break, which the section's own text keeps: give it back to the last piece
        title, piece, body = parts[-1]
        parts[-1] = (title, piece + "\n", body + "\n")
    return parts


def plan_sections(text: str) -> "tuple[int, list[PlannedSection]]":
    """``(level, sections)``: what /kg-build extracts from one file, one extractor per section.

    The sections are the file's headed sections at ``section_level(text)``, after its preamble when that
    says something (below). A file with no heading at that level is one section holding the
    whole file, so a headingless note still gets built. ``kg_build_plan`` numbers sections and
    ``kg_section`` serves them through this one function, so a plan's section N is always the text an
    extractor asking for N receives.

    **The text before the first heading is section 0 (0.42.0)**, titled ``PREAMBLE_TITLE``, when it says
    something (``preamble_says_something``): a title, a date and a byline are still no section. It is 0 and not 1 so
    that «## 1. …» stays section 1, as the user's headings and the notes of earlier verdicts number it, and a file
    whose opening gains or loses its text renumbers nothing. Through 0.41.2 it never was a section: Step 0b of 0.4.6
    enumerated headings only, and a preamble was taken for a title and a byline. But a downloaded page opens with its
    summary there, and three reports of the first test project with their conclusion or summary. Everything that reads a source by its sections goes through this function, so no extractor
    read that text, no grounder was shown it, and no report said so. In the end-to-end run of 2027-01-01 an
    encyclopedia article's 4,761-character introduction was left out of a build that said no section was left to
    read, and an idea it states was rejected as ``no-support``. Once a heading was put before that text, 11 of the new
    claims rested on it alone.

    **A long section is planned at its subsections (0.36.0).** In a file whose sections are `##` sections, one of
    ``LONG_SECTION_CHARS`` or more whose body holds two or more `###` subsections gives one section per subsection,
    titled ``parent › subsection`` with ``parent`` set, as a file whose only `##` is its title gives its `###`
    subsections (``section_level``); the text before its first `###`, when there is any, is a section titled
    ``parent``. A `###` subsection is never cut further, and a file planned at `###` is not cut at all.

    **So is a section with many subsections (0.37.0).** A `##` section of ``MANY_SUBSECTIONS_CHARS`` characters or
    more whose body holds ``MANY_SUBSECTIONS`` `###` subsections or more is cut the same way, though shorter than
    ``LONG_SECTION_CHARS`` (``_cut_at_subsections``): built whole, a list of parallel items of that size gave a few
    claims from a few of its items."""
    level = section_level(text)
    sections: "list[PlannedSection]" = []
    chunks = _chunks(text, level)
    count = 0                                       # the headed sections so far: the preamble takes no number of theirs
    for heading, title, lines in chunks:
        if heading is None:
            # the preamble; alone, it is a file with no heading at this level, the whole-file section below
            opening = "\n".join(lines)
            if len(chunks) > 1 and preamble_says_something(opening):
                sections.append(PlannedSection(0, PREAMBLE_TITLE, opening, opening, preamble=True))
            continue
        # An empty heading (`## ` alone) is still a section of its own; only the whole-file case is "".
        name = title or "(untitled)"
        whole = "\n".join([heading] + lines)
        parts = _long_section_parts(whole) if level == 2 else None
        if parts is None:
            count += 1
            sections.append(PlannedSection(count, name, whole, "\n".join(lines)))
            continue
        for sub, piece, body in parts:
            piece_title = name if sub is None else name + SUBSECTION_SEPARATOR + sub
            count += 1
            sections.append(PlannedSection(count, piece_title, piece, body, parent=name))
    if not sections and text.strip():
        whole = text[1:] if text.startswith("﻿") else text
        sections.append(PlannedSection(1, "", whole, whole))
    return level, sections


def section_numbered(sections: "list[PlannedSection]", number: int) -> "PlannedSection | None":
    """The section ``number`` of ``plan_sections``' list, or None. By its ``index``, never by its place in the list: the
    two differ in a file whose preamble is section 0 (0.42.0)."""
    return next((s for s in sections if s.index == number), None)


def section_corpus(text: str) -> "list[str]":
    """The source as a list of per-section documents for IDF — one ``"title\\nbody"`` string per
    section, whitespace-only sections dropped. The projector's specificity gate and the harness
    ``specificity`` CLI both consume exactly this, so the two stay bit-identical by construction
    (they previously each hand-rolled a ``split("\\n## ")`` that treated a heading at byte 0
    differently). Title terms deliberately stay in the document: a section's own heading words
    count toward its term statistics, as they always have."""
    docs = []
    for title, body in split_sections(text):
        doc = f"{title}\n{body}" if title else body
        if doc.strip():
            docs.append(doc)
    return docs


def _looks_like_glob(s: str) -> bool:
    return any(ch in s for ch in _GLOB_CHARS)


def _source_order(p: Path) -> tuple:
    """The platform-stable sort key: by basename, then full path. The full-path tiebreak is what makes
    a cross-dir basename collision pick the same winner on every machine (filesystem iteration order is
    not portable)."""
    return (p.name, str(p))


def _dedupe_stable(cands: list[Path]) -> list[Path]:
    """The dedup pipeline: sort by ``_source_order``, skip dotfiles / non-files / wrong-suffix
    (case-insensitive), and dedupe by basename keeping the lexicographically-first full path. The
    case-insensitive ``.lower()`` suffix filter matches the glob branch, so ``/dir`` and ``/dir/*``
    agree on an uppercase-extension file (``UP.MD``)."""
    out: dict[str, Path] = {}
    for q in sorted(cands, key=_source_order):
        if q.name.startswith(".") or not q.is_file() or q.suffix.lower() not in _EXTS:
            continue
        out.setdefault(q.name, q)
    return list(out.values())


class SourceSet:
    """An ordered, deterministic ``{basename → raw_text}`` view over the configured source(s).

    Every file of the set is either **content** (in ``concat``: what extraction plans, coverage counts and
    the specificity corpus reads) or **evidence only** (verified against, never extracted). The configured
    sources (``path``) are content unless ``path_is_content`` is false (0.22.0: a project that builds only
    from registered sources). ``content`` (0.22.0) appends registered external copies marked to be built
    into the graph, as content; ``extra`` (0.21.0) appends the other registered copies, evidence only. Every
    per-file view (``texts``, ``verifies``, ``files_containing``, ``has_file``) sees all of them, in that order;
    ``concat`` and ``normalized`` hold the content alone, and ``full_concat`` every file, for the digests that
    must move when evidence is added. ``exclude`` keeps a directory's files out of the configured set (the
    evidence directory, for a glob source that would otherwise reach into it). With none of these, the set
    is byte-identical to 0.20.2."""

    def __init__(self, path: "str | Path | None" = None, *, extra=None, content=None,
                 exclude: "str | Path | None" = None, path_is_content: bool = True):
        self.path = Path(path) if path is not None else None
        self._exclude = Path(exclude) if exclude is not None else None
        self._texts: dict[str, str] = {}
        self._paths: dict[str, Path] = {}   # basename -> the file it was read from (file_times, 0.22.4)
        self._content: set[str] = set()
        for p in self.resolve(self.path, exclude=self._exclude):
            try:
                self._texts[p.name] = p.read_text(encoding="utf-8")
                self._paths[p.name] = Path(p)
            except (OSError, ValueError):
                # OSError = unreadable; ValueError covers UnicodeDecodeError (its superclass, NOT an
                # OSError) so a non-UTF-8 / binary / UTF-16 file among the resolved set is SKIPPED instead
                # of propagating out of the constructor and disabling the whole tool surface (review-H3).
                # Skip — never decode with errors='replace', which could forge phantom span matches.
                continue  # mirrors canon.all_nodes()'s "one bad file must not crash every read" tolerance
            if path_is_content:
                self._content.add(p.name)
        self._content_paths: list[Path] = [Path(p) for p in (content or [])]
        self._extra_paths: list[Path] = [Path(p) for p in (extra or [])]
        self._extra: set[str] = set()   # the registered external copies, built or not
        for p, is_content in [(q, True) for q in self._content_paths] + [(q, False) for q in self._extra_paths]:
            if p.name in self._texts:
                continue  # a configured source keeps its basename (an external copy's name is ext-prefixed)
            try:
                self._texts[p.name] = p.read_text(encoding="utf-8")
                self._paths[p.name] = p
            except (OSError, ValueError):
                continue
            self._extra.add(p.name)
            if is_content:
                self._content.add(p.name)
        # normalized form per file, computed once for source-aware verification (off the hot path)
        self._norm: dict[str, str] = {name: normalize_text(t) for name, t in self._texts.items()}

    # ---- resolution
    @staticmethod
    def _inside(p: Path, directory: "Path | None") -> bool:
        if directory is None:
            return False
        try:
            return p.resolve().is_relative_to(directory.resolve())
        except (OSError, ValueError):
            return False

    @classmethod
    def resolve(cls, path: "str | Path | None", exclude: "str | Path | None" = None) -> list[Path]:
        """The ordered list of source files for ``path``.

        - an explicit **file** → just that file (ANY extension — single-file back-compat: the user
          pointed at it directly, so honor it even if it is not ``.md``/``.txt``);
        - a **directory** or **glob** → its ``.md``/``.txt`` members (case-insensitive extension),
          ordered by ``(basename, full path)``, dotfiles skipped (mirroring ``canon.note_paths``),
          deduped by basename — on a cross-dir collision the lexicographically-first full path wins
          (a stable, platform-independent order);
        - a nonexistent path → ``[]`` (so ``source_text()`` degrades to ``""`` exactly as before).

        ``exclude`` (0.21.0) drops a dir/glob member that lies inside that directory: the evidence
        directory, so a ``**`` glob over the project never takes an external copy for a configured source.
        An explicit single file is still always honored.
        """
        if path is None:
            return []
        p = Path(path)
        s = str(path)
        if p.is_file():
            return [p]  # explicit single file — always included, any extension
        if p.is_dir():
            cands = list(p.iterdir())  # the case-insensitive suffix filter below unifies dir + glob
        elif _looks_like_glob(s):
            # recursive=True so a `**` segment recurses into nested directories rather than being
            # treated as a single `*` (one level) — else `src/**/*.md` silently under-collects the
            # nested sources R4 is meant to gather (review-low: ** glob recursion).
            cands = [Path(x) for x in _glob.glob(s, recursive=True)]
        else:
            return []  # nonexistent literal path
        if exclude is not None:
            cands = [q for q in cands if not cls._inside(q, Path(exclude))]
        # The dir/glob candidates run through the platform-stable dedup pipeline (sort + dotfile/suffix
        # filter + first-path-wins by basename) so the resolved order is identical across machines.
        return _dedupe_stable(cands)

    @classmethod
    def signature(cls, path: "str | Path | None", extra=None, exclude: "str | Path | None" = None) -> tuple:
        """A cheap ``(basename, size, mtime_ns)`` tuple over the resolved files (no content reads).
        KGEngine keys its SourceSet cache on this so an added/removed/edited source is picked up, else the
        cache is served — keeping the resolve+read off the hot path. Uses ``st_mtime_ns`` + ``st_size``
        (not float ``st_mtime``) to match ``projector._cheap_sig``, so a same-second in-place edit
        reliably invalidates the cache rather than serving stale text past the one-projection-lag (R3).
        ``extra`` files follow the configured ones (0.21.0), so with none the tuple is unchanged."""
        sig = []
        for p in list(cls.resolve(path, exclude=exclude)) + [Path(q) for q in (extra or [])]:
            try:
                st = p.stat()
                sig.append((p.name, st.st_size, st.st_mtime_ns))
            except OSError:
                sig.append((p.name, None, None))
        return tuple(sig)

    def file_times(self) -> "dict[str, float]":
        """``{basename: modification time}`` of the files this set read, external copies included (0.22.4): when
        each last changed, to re-test a re-examination flag stored before 0.22.3, which names no file, against the
        files changed after its item's verdict. A file that can no longer be stat'ed is left out."""
        out: "dict[str, float]" = {}
        for name, path in self._paths.items():
            try:
                out[name] = path.stat().st_mtime
            except OSError:
                continue
        return out

    def stat_signature(self) -> tuple:
        """``signature`` over this set's own files, external copies included (what the projector's
        source-only staleness gate compares)."""
        return self.signature(self.path, self._content_paths + self._extra_paths, self._exclude)

    # ---- views
    @property
    def texts(self) -> dict[str, str]:
        """The ordered ``{basename → raw_text}`` map (a copy)."""
        return dict(self._texts)

    @property
    def basenames(self) -> list[str]:
        return list(self._texts.keys())

    @property
    def concat(self) -> str:
        """The content files concatenated in deterministic order (one ``\\n`` between files): the configured
        sources, then the registered copies built into the graph. For a single file this is byte-identical to
        the file's text. Feeds the IDF corpus + the flood-budget size. Evidence-only files are not part of it."""
        return "\n".join(text for name, text in self._texts.items() if name in self._content)

    @property
    def full_concat(self) -> str:
        """Every file of the set concatenated, external copies after the configured sources (0.21.0): the
        payload of the source digests (``projector._source_hash``, ``KGEngine._source_signature``), which
        must move when a source is registered. Equal to ``concat`` when there is no external copy."""
        return "\n".join(self._texts.values())

    @property
    def normalized(self) -> str:
        """The whitespace/case-normalized concat (whole-corpus form)."""
        return normalize_text(self.concat)

    @property
    def extra_names(self) -> list[str]:
        """The basenames of the external copies in this set, in order (0.21.0)."""
        return [name for name in self._texts if name in self._extra]

    @property
    def content_names(self) -> list[str]:
        """The basenames of the content files, in order: what extraction reads (0.22.0)."""
        return [name for name in self._texts if name in self._content]

    def is_extra(self, name: str) -> bool:
        """True iff ``name`` is an external copy of this set rather than a configured source."""
        return bool(name) and self._key(name) in self._extra

    @staticmethod
    def _key(name: str) -> str:
        """The basename lookup key — normalized identically to the storage key (``p.name``), so a
        lookup can never miss a stored source by forgetting to strip the directory part."""
        return Path(name).name

    def for_file(self, name: str) -> str:
        """The raw text of one declared source by basename, or ``""`` if not present."""
        return self._texts.get(self._key(name), "")

    def has_file(self, name: str) -> bool:
        """True iff ``name``'s basename is a declared source — lets the boundary distinguish
        ``span-not-in-named-source`` (named source known, span absent there) from ``span-not-in-source``."""
        return bool(name) and self._key(name) in self._texts

    def __len__(self) -> int:
        return len(self._texts)

    def __bool__(self) -> bool:
        return bool(self._texts)

    # ---- the source-aware span check
    def verifies(self, span: str, source_file: str = "") -> bool:
        """True iff ``span`` is a normalized verbatim substring of a DECLARED source.

        When ``source_file`` names a KNOWN basename, verify against THAT file only
        (named-source-exact); when it names an UNKNOWN basename (legacy ``source.md`` / an agent typo)
        or is empty, fall back to ANY declared source (lenient — Stage-0 Q1). The check is per-file
        (never against a cross-file concat), so a span can never "verify" by straddling a file
        boundary. Delegates the normalize + empty-guard + substring atom to ``model.span_present_in``
        (the single primitive ``span_verifies`` also calls), so the §1.5 fail-closed gate cannot drift;
        this method keeps ONLY the source SELECTION over the pre-normalized ``self._norm`` texts."""
        if source_file:
            name = self._key(source_file)
            if name in self._norm:
                return span_present_in(span, self._norm[name])
            # unknown named source → lenient any-source fallback
        return any(span_present_in(span, nt) for nt in self._norm.values())

    def files_containing(self, span: str) -> list[str]:
        """The basenames of the declared sources that hold ``span``, by the same per-file check
        ``verifies`` makes, in source order. A promotion's span is verified against any source when the
        item names none, and this says which file it was found in, so the promotion can record it
        (0.16.1)."""
        return [name for name, nt in self._norm.items() if span_present_in(span, nt)]

    def one_holder(self, span: str) -> str:
        """The one file that holds ``span``, or ``""`` when none does or several do (0.38.32): what a claim that
        names no file among the sources records as its own (``boundary._validate_edge``). A file extraction reads
        comes before one that is evidence only, since a claim written from a section lies in the former. Several
        holders name none on purpose: such a claim counts for every section that states it, and a guess would
        leave the section it was read from uncovered."""
        held = self.files_containing(span)
        held = [name for name in held if name in self._content] or held
        return held[0] if len(held) == 1 else ""
