"""The /kg-build plan's deterministic halves: reading the typed arguments and resolving a subset (0.5.0),
the nodes already in the canon that a section names (0.6.0, `related_nodes`), the record of a section an
extraction wrote no edge from (0.14.0, `edgeless_records`), and the record of the text an extraction read
(0.26.0, `section_units` and `read_units`).

Through 0.4.6 `/kg-build` worked these out in its Step 0b Bash block and in the orchestrator's head. In
auto mode Claude Code ignores a command's `Bash` permission (a tool-wide shell grant would let the model
step around its classifier), so every one of those Bash calls went to the classifier, and the ones it
would not clear stopped the build on a permission prompt (field report on 0.4.6). Moving the work into
`kg_build_plan`, an MCP tool the command declares, takes the shell out of the build, and makes the rules
code that tests can run instead of prose an orchestrator interprets.

Pure stdlib + `envconfig`/`sources`/`model`; no I/O beyond resolving the subset's paths. `KGEngine.kg_build_plan`
assembles the plan around these.
"""
from __future__ import annotations

import fnmatch
import hashlib
import json
import math
import os
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Mapping

from . import envconfig
from .model import normalize_text
from .sources import _FENCE_RE, PlannedSection, SourceSet, plan_sections

_QUOTES = ("'", '"')
# A trailing run of ASCII digits after whitespace: the wave size. `[0-9]`, never `\d`, which also matches
# other scripts' digits that the wave-size rule (waves.explain_wave_size) would then reject.
_TRAILING_WAVE = re.compile(r"(.*\S)\s+([0-9]+)", re.DOTALL)


@dataclass(frozen=True)
class BuildArguments:
    """What the typed line asks for. ``subset`` is ``""`` for the whole configured source; ``wave_size``
    is the typed wave size, ``""`` when none was typed. A non-empty ``problem`` means the line cannot be
    read as one subset, and the plan stops on it. ``leads`` is true for ``--leads``: write the leads
    grounders recorded instead of extracting the uncovered sections (0.9.0). ``every`` is true for ``--all``:
    plan the sections `skip_reason` leaves out too (0.23.1). ``again`` is true for ``--again``: read the covered
    sections of the named files again, whole, as if each had changed (0.26.0), and the ones an extraction
    recorded as holding no edge (0.34.0)."""
    subset: str
    wave_size: str
    problem: str = ""
    leads: bool = False
    every: bool = False
    again: bool = False


# `--leads` first on the line: the /kg-build mode that writes the leads grounders recorded (0.9.0). Matched
# case-insensitively and only as a whole first word, so a file named `leads.md` is still a subset.
_LEADS_FLAG = re.compile(r"--leads(?:\s+|$)", re.IGNORECASE)


_ALL_FLAG = re.compile(r"--all(?:\s+|$)", re.I)
# `--again` first on the line (0.26.0): read the covered sections of the named files again, and since 0.34.0 the
# ones recorded as holding no edge. It needs a subset: with none it would launch one extractor per section read
# before, in the whole source.
_AGAIN_FLAG = re.compile(r"--again(?:\s+|$)", re.I)
AGAIN_NEEDS_A_FILE = ("--again reads again the sections of the files it names: give one, as in "
                      "/burgess:kg-build --again notes.md")

# Sections a build leaves out unless `--all` asks for them (0.23.1, `skip_reason`): a reference list, the back
# matter a publisher's page carries, and a section with no text below its heading. In the field's two Springer
# articles (2026-11-22) they made 42 of the 137 sections, every one read by an extractor and recorded as holding no
# edge (the reference lists among the longest: 9 000 to 25 000 characters); none of the 41 that held edges matches.
# A short section is not left out: the 16 between 1 and 59 characters there were all page furniture, which
# html-text/3 no longer copies, while a one-line note can state an edge ("La fábrica funciona cuando verifica cada
# cambio.", 49 characters, in the suite's notes).
# `fuentes` (0.29.0): the field's Spanish notes title their source lists «Fuentes» (450 to 12,500 characters each).
# When 0.29.0's new relations made the ledger's records stop applying, 6 of the 14 sections the plan offered again
# on that corpus were these (2026-11-27).
# An appendix's label, `registro de fuentes` and `fuentes descartadas` (0.37.4): the user's 200 KB report on classical
# AI (2026-12-07) keeps its sources in «Anexo A. Registro de fuentes» (a table of 155, planned in 4 pieces) and
# «Anexo C. Fuentes descartadas» (96 sources and why each was left out). Its first build recorded all 5 as holding no
# edge. The names stay whole: «Fuentes (fichas)», a section of source cards in another field note, held edges in 17
# of its 34 pieces, and «Fuentes de error» names a topic.
_REFERENCE_TITLES = re.compile(
    r"^(?:(?:anexo|ap[eé]ndice|appendix|annex)\s+[a-z0-9]{1,4}\s*[.:—–-]?\s+)?"
    r"(?:\d+(?:\.\d+)*\.?\s+)?(?:references?|bibliography|bibliograf[ií]a|referencias(?: bibliogr[aá]ficas)?|"
    r"refer[eê]ncias|fuentes(?: consultadas| descartadas)?|registro de fuentes|works cited|literature cited|"
    r"cited literature|literaturverzeichnis)\s*$", re.I)
_BACK_MATTER_TITLES = re.compile(
    r"^(?:rights and permissions|about this (?:article|chapter|paper)|cite this (?:article|chapter|paper)|"
    r"share this (?:article|chapter|paper)|publisher[’'`]*s? note|additional information|author information|"
    r"authors? and affiliations|corresponding authors?|profiles|ethics declarations|keywords|"
    r"acknowledge?ments?|funding|competing interests|conflicts? of interest(?:s?/competing interests)?|"
    r"ethical approval|informed consent|compliance with ethical standards|"
    # `avail[ai]bility`: the field's Copilot article titles it "Data Availibility Statement"
    r"data avail[ai]bility(?: statement)?|code avail[ai]bility)\s*$", re.I)
_ANY_WORD = re.compile(r"\w")


def skip_reason(title: "str | None", text: str, parent: str = "") -> str:
    """Why a build leaves a section out (0.23.1), or "": `reference-list` (titled References, Bibliography,
    Referencias, Fuentes…, since 0.37.4 Registro de fuentes or Fuentes descartadas, and any of them after an
    appendix's label, as «Anexo A. Registro de fuentes»), `back-matter` (a publisher's Rights and permissions, Cite this article, Author information,
    Funding, Competing interests…) or `empty` (no letter or digit below its heading, as a heading followed at once
    by its subheadings: nothing a verbatim span could quote). An extractor found no edge in any of them on the
    field's papers; each cost a run. `--all` plans them anyway.

    ``title`` is the section's own heading text. A `###` subsection cut from a long section (0.36.0) passes that
    section's title as ``parent`` too: every subsection of a long reference list is left out, as the list was."""
    for head in ((parent or "").strip(), (title or "").strip()):
        if head and _REFERENCE_TITLES.match(head):
            return "reference-list"
        if head and _BACK_MATTER_TITLES.match(head):
            return "back-matter"
    body = text or ""
    first, _, rest = body.partition("\n")
    if first.lstrip().startswith("#"):
        body = rest
    return "" if _ANY_WORD.search(body) else "empty"


def parse_arguments(raw: "str | None") -> BuildArguments:
    """Split `/kg-build`'s typed ``$ARGUMENTS`` into a subset and a wave size.

    The rules are the ones the command text gave the orchestrator in 0.4.5 and 0.4.6, with one change:

    - An empty line asks for the whole configured source at the configured wave size.
    - A trailing whole number after a space is the wave size, and the rest is the subset. So an unquoted
      name with spaces still works (``Fábricas de software.md 4``), and a name that itself ends in a
      number must be quoted (``"capítulo 3"``).
    - A line that is only a whole number is the wave size (new in 0.5.0: before, it was a subset that
      named no file).
    - Matched surrounding quotes are dropped, repeatedly, the way ``envconfig.clean`` drops them from a
      configured path. Two separately quoted parts (``"a.md" "b.md"``) are refused: one subset is one
      file, folder or glob.
    - ``--leads`` as the first word asks for the leads mode (0.9.0); the rest of the line reads as above.
    - ``--all`` as the first word (0.23.1) plans every section, the ones `skip_reason` leaves out included.
    - ``--again`` as the first word (0.26.0) plans the covered sections of the subset's files again, whole, and
      since 0.34.0 the ones recorded as holding no edge. It needs a subset, and it does not go with ``--leads``.
    """
    line = (raw or "").strip()
    m = _LEADS_FLAG.match(line)
    if m:
        rest = parse_arguments(line[m.end():])
        problem = rest.problem or ("--leads and --again do not go together: --leads writes the leads grounders "
                                   "recorded, --again reads sections again" if rest.again else "")
        return BuildArguments(rest.subset, rest.wave_size, problem, leads=True, every=rest.every,
                              again=rest.again)
    m = _ALL_FLAG.match(line)
    if m:
        rest = parse_arguments(line[m.end():])
        return BuildArguments(rest.subset, rest.wave_size, rest.problem, leads=rest.leads, every=True,
                              again=rest.again)
    m = _AGAIN_FLAG.match(line)
    if m:
        rest = parse_arguments(line[m.end():])
        problem = rest.problem or ("" if rest.subset else AGAIN_NEEDS_A_FILE)
        if not problem and rest.leads:
            problem = ("--leads and --again do not go together: --leads writes the leads grounders recorded, "
                       "--again reads sections again")
        return BuildArguments(rest.subset, rest.wave_size, problem, leads=rest.leads, every=rest.every,
                              again=True)
    if not line:
        return BuildArguments("", "")
    if line.isascii() and line.isdigit():
        return BuildArguments("", line)
    m = _TRAILING_WAVE.fullmatch(line)
    rest, wave = (m.group(1), m.group(2)) if m else (line, "")
    subset = envconfig._dequote(rest)
    if rest[:1] in _QUOTES and subset != rest and rest[0] in subset:
        # Peeling the outer pair left that same quote inside: `"a.md" "b.md"` → `a.md" "b.md`. (An
        # unbalanced quote peels nothing; it stays as typed and simply names no file.)
        return BuildArguments("", wave, "the arguments hold two or more quoted parts; give one file, "
                                        "folder or glob, optionally followed by a wave size")
    return BuildArguments(subset, wave)


def _same_file_key(p: Path) -> str:
    """A comparable identity for a path: resolved, NFC-normalized, and case-folded where the platform's
    filesystem ignores case (``os.path.normcase``). Two spellings of one file compare equal."""
    try:
        q = p.resolve()
    except OSError:
        q = p.absolute()
    return os.path.normcase(unicodedata.normalize("NFC", str(q)))


def _name_key(name: str) -> str:
    return os.path.normcase(unicodedata.normalize("NFC", name))


def resolve_subset(subset: str, *, project_dir: Path, declared: "list[Path]") -> "tuple[list[str], list[str]]":
    """``(basenames, problems)``: the declared source files a typed subset selects, in source order.

    ``declared`` is the configured source's file list (``SourceSet.resolve(source_path)``). The subset
    narrows it and never replaces it: spans verify against the configured files (the boundary's
    SourceSet, keyed by basename), so a file outside them could never verify a span.

    - ``""`` selects every declared file.
    - Otherwise the subset is a file, folder or glob, relative to the project folder unless absolute,
      resolved by the same rule as the configured source itself (``SourceSet.resolve``).
    - A bare name or name glob (no folder part) that names no path there is matched against the declared
      basenames instead, so ``notes.md`` works whichever folder the session was opened in. A subset with
      a folder part that names no path matches nothing.

    Each problem is one sentence naming a file the subset reached that is not a configured source
    file, or saying that the subset matched nothing. The caller stops on any problem rather than build
    part of what was asked.
    """
    if not subset:
        return [p.name for p in declared], []
    by_identity = {_same_file_key(p): p.name for p in declared}
    names_in_order = [p.name for p in declared]
    target = Path(subset)
    if not target.is_absolute():
        target = Path(project_dir) / target
    found = SourceSet.resolve(target)
    chosen: "set[str]" = set()
    problems: "list[str]" = []
    if found:
        for f in found:
            name = by_identity.get(_same_file_key(f))
            if name is not None:
                chosen.add(name)
            elif f.name in names_in_order:
                # Named by its folder and basename, never its absolute path (the §1.9 posture of every
                # engine message that leaves the server).
                problems.append(f"{f.parent.name}/{f.name} is not the configured {f.name}: spans verify "
                                "against the configured file, so build from that one")
            else:
                problems.append(f"{f.name} is not part of the configured source_path, so none of its spans "
                                "could verify; move it there or change source_path")
    elif len(Path(subset).parts) == 1:
        # Only a bare name or name glob falls back to the configured basenames. A subset that names a
        # folder (`otra/*.md`) meant that folder: matching its last part against every configured file
        # would quietly build files the user never pointed at.
        pattern = _name_key(subset)
        for name in names_in_order:
            if fnmatch.fnmatchcase(_name_key(name), pattern):
                chosen.add(name)
    if not found and not chosen:
        problems.append(f"the subset {subset!r} matched no file of the configured source")
    return [n for n in names_in_order if n in chosen], problems


# ---- the nodes a section names (0.6.0) ----------------------------------------------------------------
#
# A /kg-build extractor names its nodes without seeing the canon, so one concept written by two sections
# lands under two ids: `radar` / `meta-radar`, `pass-at-k` / `pass-k`, `experimento-con-oraculo` /
# `experimentos-con-oraculo`, about 19 groups in one 84-section build of a real corpus (field report on
# 0.5.2). kg_section now hands each extractor the canon nodes whose NAME its section mentions, so it can
# reuse an id. The match is lexical and deterministic, on purpose: it decides only what an extractor is
# SHOWN, never what is merged. Whether a section's concept is the same as a known node stays the
# extractor's judgment, and identity is never guessed by the engine (no embeddings: they measure
# dispersion, never truth).

# How many known nodes one section is shown at most, most specifically named first: about 1.5k tokens per
# extractor. Measured offline on the field report's own canon (486 nodes) and its 84 sections: of the 18
# duplicate groups that build produced, two members of a group appear together in some section's list for
# 12 groups at a cap of 20, 14 at 40 and 16 at 60, and still 16 at 80. The two left are a translation
# (`mutation-score` / `puntuacion-de-mutacion`) and synonyms with no word in common, which no lexical
# match can see.
KNOWN_NODES_LIMIT = 60
# Past the cap, a known node the section names by a proper name still shows (0.38.21, `related_nodes`): a node of
# at most `PROPER_NAME_WORDS` words whose name holds a word at most `PROPER_NAME_RARE` names of the canon use, which
# the section writes as a proper name (`_proper_words`). At most `PROPER_NAME_EXTRA` such nodes. Measured on the first
# test project (1,295 nodes, 189 of its 269 sections past the cap): median 0 more a section, 90th percentile 2, the
# most 15, 131 in all. They are systems and methods the section cites (FunSearch, SATNet, MCTS, CoALA), which a
# long section's generic two-word names (`coste-por-familia`, `analisis-de-errores`) had pushed out.
PROPER_NAME_WORDS = 2
PROPER_NAME_RARE = 5
PROPER_NAME_EXTRA = 20

# Function words that would otherwise "match" every section. Accent-folded, so `más`/`según` are listed bare.
_STOPWORDS = frozenset("""
a al algo algun alguna ante antes asi aun bajo bien cada casi como con contra cual cuando cuanto de del
desde donde dos durante e el ella ellas ellos en entre era eran es esa esas ese eso esos esta estan estas
este esto estos fue fueron ha han hasta hay la las le les lo los mas me menos mi mientras muy ni no nos
nuestra nuestro o os otra otras otro otros para pero poco por porque que quien se segun ser si sin sino
sobre solo son su sus tal tambien tan tanto te tiene tienen todo todos tras tu un una unas uno unos y ya
an and any are as at be been but by can for from has have how if in into is it its no not of on or our
over so such than that the their them then there these they this those through to under up was we were
what when where which while who why will with without you your
""".split())
_WORD = re.compile(r"[^\W_]+", re.UNICODE)


def _fold(text: str) -> str:
    """Casefolded, with accents and other combining marks dropped (`Revisión` → `revision`), the form the
    extractor contract asks ids to take.

    The marks are dropped with one `str.translate` over the distinct characters the text holds, not by a
    Python test of every character: since 0.11.5 a kg_context query folds the span of every edge it
    searches, and the per-character loop was about half its time. The result is the same string: exactly
    the characters with a nonzero combining class go."""
    decomposed = unicodedata.normalize("NFKD", text or "")
    if not decomposed.isascii():  # no ASCII character is a combining mark
        marks = {ord(ch): None for ch in set(decomposed) - _ASCII_CHARS if unicodedata.combining(ch)}
        if marks:
            decomposed = decomposed.translate(marks)
    return decomposed.casefold()


_ASCII_CHARS = frozenset(map(chr, range(128)))


def _words(text: str) -> "list[str]":
    """The content words of `text`: folded, function words dropped, and words under three characters
    dropped unless they are a number of two or more digits (`vercel-58-monorepo` keeps its `58`)."""
    return [w for w in _WORD.findall(_fold(text))
            if w not in _STOPWORDS and (len(w) >= 3 or (w.isdigit() and len(w) >= 2))]


# Short names written with a symbol (0.38.1). `_words` keeps words of three letters or more, so a name such as «A*»,
# «C++» or «C#» had nothing left to match. In the first test project, `a-estrella` («A*») and
# `optimalidad-de-a-estrella` («Optimalidad de A*») were never among the known nodes of a section that states A*'s
# optimality, and its extractors wrote that claim under a new id twice: from the report's comparison table
# (2026-12-07) and from the mechanisms file's section on A* (2026-12-08). A word of one or two letters or digits with
# `*`, `#`, `+` or `++` right after it is a name word too, symbol included, in a name and in a text alike. So is one
# whose symbol carries Markdown's backslash escape (`A\*`, the report's own spelling), read without the backslash.
# Markdown emphasis and arithmetic are not: such a word follows no asterisk (`*A*`), and no letter, digit or symbol
# follows its plain symbol (`**IA**`, `a*b`). The section on A* now lists both nodes; the comparison table names 160
# nodes, and there «Optimalidad de A*», half found, still ranks past the cap.
_SYMBOL_WORD = re.compile(
    r"(?<![^\W_])(?<!\*)([^\W_]{1,2})"
    r"(?:(\*|#|\+\+?)(?![\w*#+])"             # A*, C#, C++
    r"|(\\\*|\\#|\\\+(?:\\\+)?)(?![\w\\]))",  # A\*, C\#, C\+\+: emphasis may close right after (`**A\***`)
    re.UNICODE)


def _symbol_words(text: str) -> "list[str]":
    """The short words of `text` written with a symbol (`A*` → `a*`, `C++` → `c++`, `C#` → `c#`, `A\\*` → `a*`),
    folded (0.38.1)."""
    return [m.group(1) + (m.group(2) or m.group(3).replace("\\", "")) for m in _SYMBOL_WORD.finditer(_fold(text))]


_TOKEN = re.compile(r"[^\W_]+", re.UNICODE)


def _proper_words(text: str) -> "set[str]":
    """The forms of the words ``text`` writes as a proper name (0.38.21): a word with a capital letter after its
    first (`ATLANTIS`, `SATNet`, `AlphaEvolve`, `MCTS`), and a short word written with a symbol (`A*`, `C++`). A
    word capitalized only at its start (`Atlantis`, the start of a sentence) is not one."""
    out: "set[str]" = set()
    for m in _TOKEN.finditer(text or ""):
        tok = m.group(0)
        if len(tok) > 1 and tok[1:] != tok[1:].lower():
            for w in _name_words(tok):
                out |= _forms(w)
    for w in _symbol_words(text):
        out |= _forms(w)
    return out


def _name_words(text: str) -> "list[str]":
    """The words a node's name is matched by: its content words (`_words`) and its short words written with a
    symbol (`_symbol_words`, 0.38.1). `related_nodes` and `twin_names` read names this way, in names and in text;
    every other reader of words keeps `_words`."""
    return _words(text) + _symbol_words(text)


# A name with no word to match by (0.40.0): «RL», «o1», «k-NN», «NS-CL». Their parts are all under three characters, so
# `_name_words` gives none of them, and such a node was never among the known nodes of any section: five of the 2,179
# nodes of the seven test graphs, `rl` («RL») among them, which another section then wrote as `aprendizaje-por-refuerzo`.
# Such a name is matched whole and as written. Counting every two-letter capital word as a name word instead would also
# have found them, but it changed the list of 126 of the first test project's 269 sections, most of them through «IA».
# Only a name written as an acronym or a code counts, with a digit or two capitals: «Go» is a verb too.
@lru_cache(maxsize=8192)
def _short_name(name: str) -> str:
    """`name`, on one line, when it holds no name word and is written as an acronym or a code; else ``""``."""
    name = " ".join((name or "").split())
    if not name or _name_words(name):
        return ""
    chars = [c for c in name if c.isalnum()]
    if len(chars) < 2 or not (any(c.isdigit() for c in chars) or sum(c.isupper() for c in chars) >= 2):
        return ""
    return name if any(c.isalpha() for c in chars) else ""


def writes_short_name(text: str, name: str) -> bool:
    """True when `text` writes a `_short_name` as a word of its own, letter case included: «RL», never «rl» or the
    start of «RLHF»."""
    return bool(name) and re.search(r"(?<![^\W_])" + re.escape(name) + r"(?![^\W_])", text or "") is not None


def other_names(into, retired) -> "list[str]":
    """What the surviving node `into` of a merge is also called from now on (0.40.0): the other names it had, then
    the retired node's label, its id when that says a word the label does not (`a-estrella` for «A*»), and the
    retired node's own other names. A name that reads the same as one already there is left out, accents, letter case
    and hyphens aside.

    A merge is where the user says that two names are one concept, in two languages or as an acronym, and through
    0.39.0 the engine forgot it at once: only the survivor's id and label were left to match by. Of the 66 sections of
    the test graphs that had written a retired name, 17 no longer named the node that stayed, every translation and the
    acronym among them, so a new sentence there would have brought the retired node back."""
    def key(name: str) -> tuple:   # the symbols too: «C++» and «C#» are two names
        return tuple(_WORD.findall(_fold(name))), tuple(_symbol_words(name))

    names = [*into.also_called, retired.label]
    if set(_name_words(retired.id.replace("-", " "))) - set(_name_words(retired.label)):
        names.append(retired.id)
    taken = {key(into.id), key(into.label)}
    out: "list[str]" = []
    for name in (" ".join(n.split()) for n in (*names, *retired.also_called)):
        if name and key(name) not in taken:
            taken.add(key(name))
            out.append(name)
    return out


def _forms(word: str) -> "set[str]":
    """`word` and the singulars it could be the plural of: `mecanismos` → `mecanismo`, `senales` → `senal`
    and `senale`. Applied to both sides, so a singular and a plural of one word always share a form."""
    forms = {word}
    if len(word) > 3 and word.endswith("s"):
        forms.add(word[:-1])
        if len(word) > 4 and word.endswith("es"):
            forms.add(word[:-2])
    return forms


def names_found(text: str, names: "Iterable[str]") -> int:
    """How many distinct words of `names` (node ids and labels, read as `related_nodes` reads a name: `_name_words`,
    an id's hyphens as spaces) `text` holds, singular or plural, accents ignored (0.38.5). The engine compares by it
    the sections that repeat one passage word for word, to place a claim in the one that names its nodes
    (`KGEngine._naming_section`)."""
    wanted = {w for name in names if name for w in _name_words(name.replace("-", " "))}
    if not wanted:
        return 0
    present: "set[str]" = set()
    for w in _name_words(text):
        present |= _forms(w)
    return sum(1 for w in wanted if _forms(w) & present)


def related_nodes(text: str, nodes: "Iterable", *, degree: "Mapping[str, int] | None" = None,
                  limit: int = KNOWN_NODES_LIMIT) -> "tuple[list, int]":
    """``(nodes, total)``: the nodes whose NAME `text` mentions, most specifically named first, at most
    `limit` of them, and how many qualified in all.

    A node is named when at least half the content words of its id, or of its label, occur in `text`,
    singular or plural, accents ignored: `meta-radar` is named by a section that says "RADAR", and
    `experimentos-con-oraculo` by one that says "experimento con oráculo". A short word written with a symbol
    counts as a word, symbol included (`_name_words`, 0.38.1): `a-estrella`, labelled «A*», is named by a section
    that says "A*", and «C++» or «C#» by one that says so.

    In a canon of a few hundred nodes a long section names a hundred of them that way, mostly through
    words every other name shares (`revision`, `agente`), so the order is what decides what an extractor
    sees. Each name word is weighted by its rarity among the canon's names (an IDF: `radar` or `camel`
    outweighs `codigo`). Nodes rank by the weighted share of their name found, then by the weight found,
    then by degree (an established hub first), then by id, so the list is the same on every run.

    Past `limit` come, in that order, at most `PROPER_NAME_EXTRA` nodes the section names by a proper name
    (0.38.21): a name of at most `PROPER_NAME_WORDS` words holding a word that at most `PROPER_NAME_RARE` names of
    the canon use, which `text` writes as a proper name (`_proper_words`). Through 0.38.20 a node named in part
    ranked after every node named in full, and in a canon of a thousand nodes a long section names hundreds in
    full: in the field build of 2026-12-09 a section that wrote «ATLANTIS» listed `atlantis-aixcc` («ATLANTIS
    (AIxCC)») 321st of 417, and its extractor coined `atlantis`, which the user then merged into it.
    `total` counts every named node, the extra ones included.

    A node is named by its other names too (`also_called`, 0.40.0), each weighed as its label is, so a section in
    English lists the node an English one was merged into. A name with no word to match by («RL») is found whole, as
    written (`_short_name`).
    """
    nodes = list(nodes)
    present: "set[str]" = set()
    for w in _name_words(text):
        present |= _forms(w)
    names = []
    df: "dict[str, int]" = {}
    for n in nodes:
        sets = _name_sets(n)
        names.append(sets)
        for w in set().union(*sets) if sets else ():
            df[w] = df.get(w, 0) + 1
    total_names = max(len(nodes), 1)
    written = {w for w in df if _short_name(w) and writes_short_name(text, w)}
    present |= written

    def weight(w: str) -> float:
        return math.log(1 + total_names / df.get(w, 1))

    scored = []
    for n, sets in zip(nodes, names):
        best = None
        for words in sets:
            found = [w for w in words if _forms(w) & present]
            if not found or len(found) * 2 < len(words):
                continue
            got = sum(weight(w) for w in found)
            key = (got / sum(weight(w) for w in words), got)
            best = key if best is None or key > best else best
        if best is not None:
            scored.append((-best[0], -best[1], -int((degree or {}).get(n.id, 0)), n.id, n, sets))
    scored.sort(key=lambda row: row[:4])
    shown = [row[4] for row in scored[:limit]]
    if len(scored) > limit:
        proper = _proper_words(text) | written
        if proper:
            for row in scored[limit:]:
                if len(shown) - limit >= PROPER_NAME_EXTRA:
                    break
                sets = row[5]
                if min(len(ws) for ws in sets) <= PROPER_NAME_WORDS and any(
                        df.get(w, 0) <= PROPER_NAME_RARE and _forms(w) & proper for ws in sets for w in ws):
                    shown.append(row[4])
    return shown, len(scored)


# ---- two extractors of one wave, one concept (0.30.0) ---------------------------------------------------
#
# `related_nodes` is how an extractor reuses an id another section wrote: `kg_section` lists the canon nodes the
# section names. Extractors of one wave read their sections before any of them writes, so none sees the others'
# nodes, and two of them can write one concept under two ids. Both end-to-end runs did (2026-11-25 and -26):
# `span-present` and `span-present-provenance`, written two seconds apart from two sections of the demo; and the
# field build of 2026-11-07 wrote `recuperacion` («Recuperación (híbrida + reranking)») and
# `recuperacion-hibrida` («Recuperación híbrida») the same way. Nothing offered to merge them. `kg_write` now
# compares each node it creates with the nodes written since its section was read (`KGEngine._note_twins`), and
# this is the comparison: near-identical names, which a merge then puts to the user, never decides.

def _name_sets(node) -> "list[frozenset[str]]":
    """The names `related_nodes` and `twin_names` read, each as its words (`_name_words`): the node's id, its label
    and its other names (`also_called`, 0.40.0). A `_short_name` is one word, itself."""
    sets = [_name_words(node.id.replace("-", " "))]   # a slug keeps no capitals, so an id is never a short name
    for name in (node.label or "", *getattr(node, "also_called", ())):
        sets.append(_name_words(name) or [s for s in (_short_name(name),) if s])
    return [frozenset(ws) for ws in sets if ws]


def twin_names(a, b) -> bool:
    """True when two nodes' names are near-identical: a name of one (its id's words, or its label's) and a name of
    the other hold the same content words, singular or plural and accents ignored, but for at most one more word
    in the longer name. A one-word name matches only a one-word name, since one added word is most often what
    makes another concept of it: `bridge` and `bridge-intuition`, `trust` and `trust-boundary`. Two added words
    always do: `specificity` and `specificity-weighted-betweenness`.

    On the field canons this marks the two pairs above and nothing else two extractors of one wave wrote. It is a
    reason to ask, not a verdict: `span-present` and `span-present-provenance` are one concept, but a longer name
    can also be a narrower one, which is why only the user merges."""
    for x in _name_sets(a):
        for y in _name_sets(b):
            small, large = (x, y) if len(x) <= len(y) else (y, x)
            if len(large) - len(small) > 1 or (len(small) == 1 and len(large) > 1):
                continue
            forms = set().union(*(_forms(w) for w in large))
            if all(_forms(w) & forms for w in small):
                return True
    return False


# ---- the sections an extraction wrote no edge from (0.14.0) ---------------------------------------------
#
# A section is covered once a span-present edge quotes it, and /kg-build launches an extractor for every section
# that is not. Some sections state no relation at all: a list of sources, a glossary, a checklist, a timeline.
# Their extractor writes nothing, or nodes without an edge, and through 0.13.6 every later build launched one
# again, to read the same text and find nothing again (field report on 0.13.6: a plain build re-planned 18 of
# 84 sections whose extractors had written no edge when the canon was built, and only the session's memory kept
# it from launching 18 extractors). The extractor now records such a section with `kg_record_edgeless_section`: one line in the
# ledger beside the canon (`canon.EDGELESS_SECTIONS`). The plan leaves the section out while a record still
# describes it, that is, while the section's text and the pack's types are the ones the extraction read. The
# ledger is engine state, not canon: a lost or unreadable one only offers those sections again, as before.

# The longest note a record keeps: a sentence on why the section held nothing to write.
MAX_EDGELESS_NOTE_CHARS = 500


def section_digest(text: str) -> str:
    """What a record knows a section's text by: the SHA-256 of its normalized text (`model.normalize_text`, the
    form coverage reads), heading line included. A record keeps matching a section that moved to another
    number, and stops matching once the text says something else."""
    return hashlib.sha256(normalize_text(text).encode("utf-8")).hexdigest()


def vocabulary_digest(pack) -> str:
    """The SHA-256 of the pack's node and edge type names, in any order: what an extractor may write. A new type
    can give a section that held nothing writable an edge (until 0.8.0 added `enables`, a span saying what makes
    something possible had no relation to go under), so a record made under another vocabulary no longer
    applies. ``""`` when no pack is loaded."""
    if pack is None:
        return ""
    types = {"node_types": sorted(pack.node_types), "edge_types": sorted(pack.edge_types)}
    return hashlib.sha256(json.dumps(types, sort_keys=True).encode("utf-8")).hexdigest()


def edgeless_record(file: str, section: int, title: str, text_digest: str, vocabulary: str, at: str,
                    note: str) -> str:
    """One ledger line (0.14.0): the file and section the plan named, the section's title, the digests of its
    text and of the pack's vocabulary, when it was recorded, and the extractor's note on why it wrote no edge.
    Only the file and the two digests decide whether a record applies; the rest is for whoever reads it."""
    return json.dumps({"file": file, "section": section, "title": title, "text_sha256": text_digest,
                       "vocabulary_sha256": vocabulary, "at": at, "note": note}, ensure_ascii=False)


def edgeless_records(lines) -> "dict[tuple[str, str, str], dict]":
    """``(file, text digest, vocabulary digest) -> {at, note}`` of the newest record for each, from the ledger's
    lines. A line that is not such a record (a torn last line, a hand edit, another shape) is skipped, never an
    error."""
    out: "dict[tuple[str, str, str], dict]" = {}
    for line in lines:
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if not isinstance(rec, dict):
            continue
        key = (rec.get("file"), rec.get("text_sha256"), rec.get("vocabulary_sha256"))
        at, note = rec.get("at"), rec.get("note")
        if not (all(isinstance(k, str) for k in key) and key[0] and key[1]
                and isinstance(at, str) and at and isinstance(note, str)):
            continue
        if key not in out or at >= out[key]["at"]:
            out[key] = {"at": at, "note": note}
    return out


# ---- the text an extraction read (0.26.0) ----------------------------------------------------------------
#
# Through 0.25.2 a section counted as built once a span-present edge quoted it, and nothing kept the text its
# extraction had read. A claim added to such a section later never reached the graph: the plan called the
# section covered, and no argument read it again (end-to-end run of 2026-11-25: a sentence added to a built
# section, `/kg-build` again, "nothing to build"). Now each extraction leaves a record of what it read, in a
# ledger beside the canon (`canon.READ_SECTIONS`): the digest of every unit of the section's text, a unit being
# a paragraph, a list item or a table row. The plan offers a covered section again when it holds a unit that no
# record of its file holds, and `kg_section` hands that section's extractor the new units and the claims already
# written from the section, so it writes what is new. The ledger is engine state, not canon: a lost or unreadable
# one is replaced by a new baseline at the next plan, and an edit made before that baseline goes unseen.

# A unit starts at a list item, a numbered item, a table row or a heading line, or after a blank line.
_UNIT_START = re.compile(r"\s*(?:[-*+]\s|\d+[.)]\s|\||#)")
# A Markdown heading line (`#` to `######`, then a space or the line's end), which ends its unit on its own line
# outside fenced code (0.38.20, `section_units`).
_HEADING_LINE = re.compile(r"\s{0,3}#{1,6}(?:\s|$)")

# How many claims already written from a section `kg_section` hands a re-reading extractor at most, the same
# cap as the known nodes: a section quoted by more than this is rare, and `written_more` counts the rest.
WRITTEN_LIMIT = KNOWN_NODES_LIMIT


def section_units(text: str) -> "list[str]":
    """The units of a section's text, in order: each paragraph, list item and table row, verbatim, without the
    section's heading line (its title, which states no claim of its own). A unit with no letter or digit (a
    table's separator row, a rule) is left out. A paragraph re-wrapped over other lines is the same unit, since
    `unit_digest` reads the normalized text.

    A heading inside the section is a unit of its own (0.38.20), outside fenced code, where a `#` line is a
    comment. Through 0.38.19 it was joined to a paragraph written right under it, with no blank line between: a
    section read whole recorded `### Title` and its first paragraph as one unit, and once the section was cut at
    its `###` (0.36.0, 0.37.0) the piece, whose own heading is not a unit, showed that paragraph as text no build
    had read. In the test projects no unit changes: every heading there is followed by a blank line, a list item or
    a table row, which ended its unit already."""
    lines = (text or "").splitlines()
    first = next((i for i, ln in enumerate(lines) if ln.strip()), None)
    if first is not None and lines[first].lstrip().startswith("#"):
        lines = lines[first + 1:]
    units: "list[str]" = []
    current: "list[str]" = []
    in_fence = False

    def flush() -> None:
        if current:
            unit = "\n".join(current)
            if _ANY_WORD.search(unit):
                units.append(unit)
            current.clear()

    for line in lines:
        if _FENCE_RE.match(line):
            in_fence = not in_fence
        if not line.strip():
            flush()
            continue
        if current and _UNIT_START.match(line):
            flush()
        current.append(line)
        if not in_fence and _HEADING_LINE.match(line):
            flush()
    flush()
    return units


def unit_digest(unit: str) -> str:
    """What a record knows a unit by: the first 16 hex digits of the SHA-256 of its normalized text, enough to
    tell apart the units of one file and small enough that a ledger line stays short."""
    return hashlib.sha256(normalize_text(unit).encode("utf-8")).hexdigest()[:16]


# Who wrote a read record: the extraction's own kg_write, its extractor's record that the section held nothing
# (new) to write, or the plan's baseline for a file whose sections were built before any record existed.
READ_BY = ("write", "record", "baseline")


def read_record(file: str, section: int, title: str, text_digest: str, units: "Iterable[str]", at: str,
                by: str, audit_mark: "int | None" = None) -> str:
    """One line of the read ledger (0.26.0): the file and section, the section's title, the digest of its whole
    text, the digests of its units (`unit_digest`), when, and who recorded it (`READ_BY`). Only the file and the
    unit digests decide whether a section is offered again; the rest is for whoever reads the ledger.
    ``audit_mark`` (0.27.0) is the grounding audit log's size when the read was recorded: a verdict whose record
    starts before it came first. A byte offset orders a read and a verdict exactly, as their times, stamped to the
    second, cannot (`KGEngine._obsolete_returns`)."""
    rec = {"file": file, "section": section, "title": title, "text_sha256": text_digest,
           "units": [unit_digest(u) for u in units], "at": at, "by": by}
    if isinstance(audit_mark, int) and audit_mark >= 0:
        rec["audit_mark"] = audit_mark
    return json.dumps(rec, ensure_ascii=False)


def read_units(lines) -> "dict[str, dict]":
    """``file -> {"units": set of unit digests, "at": the newest record's time, "first": {digest: (at, by, mark)},
    "titles": set of section titles}`` over every record of the ledger's lines. A unit any record of a file holds has
    been read; the plan offers a covered section again only for a unit no record holds. ``first`` (0.27.0) is the
    earliest record that holds each unit: when, by whom, and its ``audit_mark`` (None for a record from 0.26.0). A
    unit an extraction read first after a claim was marked obsolete is text new to that claim
    (`KGEngine._obsolete_returns`); one a baseline took is not. ``titles`` (0.37.1) are the titles the file's records
    bear, the sections a build has read (`unread_units`). A line that is not such a record (a torn last line, a hand
    edit) is skipped, never an error."""
    out: "dict[str, dict]" = {}
    for line in lines:
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if not isinstance(rec, dict):
            continue
        file, units, at = rec.get("file"), rec.get("units"), rec.get("at")
        if not (isinstance(file, str) and file and isinstance(units, list) and isinstance(at, str) and at):
            continue
        by = rec.get("by") if isinstance(rec.get("by"), str) else ""
        mark = rec.get("audit_mark")
        mark = mark if isinstance(mark, int) and not isinstance(mark, bool) and mark >= 0 else None
        entry = out.setdefault(file, {"units": set(), "at": at, "first": {}, "titles": set()})
        if isinstance(rec.get("title"), str):
            entry["titles"].add(rec["title"])
        for u in units:
            if not (isinstance(u, str) and u):
                continue
            entry["units"].add(u)
            seen = entry["first"].get(u)
            if seen is None or at < seen[0]:
                entry["first"][u] = (at, by, mark)
        if at > entry["at"]:
            entry["at"] = at
    return out


def read_after(first: dict, last: "int | None", since: str) -> "set[str]":
    """The unit digests a build read first after a verdict (0.27.0; shared since 0.28.3; here since 0.37.1, where the
    projector reaches it too): from `read_units`' ``first``, the units whose earliest record is an extraction's
    (`write` or `record`, never a baseline), recorded after the verdict. By the audit log's offset when the record has
    one (exact: past ``last``, the offset of the claim's latest record in the log), else by time (a record from
    0.26.0, or a verdict with no offset: later than ``since``, so a read in the verdict's own second does not
    count)."""
    return {d for d, (at, by, mark) in first.items() if by in ("write", "record")
            and (mark > last if last is not None and mark is not None else at > since)}


def file_units(text: str) -> "list[tuple[PlannedSection, str, str]]":
    """``(section, unit, digest)`` for each unit of a file's planned sections, in source order (0.37.1): what
    `unread_units` reads, which a caller that asks it many times keeps."""
    return [(s, u, unit_digest(u)) for s in plan_sections(text or "")[1] for u in section_units(s.text)]


def section_was_read(read: "dict | None", s) -> bool:
    """Whether a build has read section ``s`` of a file, by the ledger of sections read. It has when a record of the
    file bears the section's title, or the title of the section it was cut from (0.36.0: a piece of a long section
    counts as read when the section was read whole before it was cut). ``read`` is `read_units`' entry for the file.

    This is 0.37.1's rule for new text (`unread_units`). Since 0.38.7 the build plan and `kg_section` use it too. A
    covered section that the ledger records no read of, and none of whose units it holds, is
    ``changed.never_built``, not a section whose text changed since it was built. Such a section counts as covered
    only because a claim written elsewhere quotes it, such as a grounder's counter-edge. An extraction that read it
    and recorded it as holding no edge left its record in the other ledger, of edgeless sections."""
    titles = (read or {}).get("titles") or set()
    return (s.title or "(whole file)") in titles or bool(s.parent and s.parent in titles)


def unread_units(text: str, read: "dict | None", fresh: "Iterable[str]" = (),
                 units: "list[tuple[PlannedSection, str, str]] | None" = None
                 ) -> "list[tuple[PlannedSection, str]] | None":
    """The units of a file's text as it reads now that are new by the ledger of sections read, `(section, unit)` in
    source order (0.28.3, `KGEngine._new_text_view`; shared since 0.37.1). ``read`` is `read_units`' entry for the
    file. A unit is new when
    - no record of the file holds it, in a section a build has read (`section_was_read`: one whose title, or the
      title of the section it was cut from, a record of the file bears): text added or rewritten since that section
      was last read. A section no build ever read is left out, since a build leaves some out for good (`skip_reason`:
      a reference list);
    - or it is one of ``fresh`` (`read_after`): text a build read first after the point a caller measures from.
    None when the ledger holds no unit of the file: nothing tells its new text from its old. ``units`` is
    `file_units(text)` when the caller keeps it."""
    held = (read or {}).get("units") or set()
    if not held:
        return None
    fresh = set(fresh)
    rows: "list[tuple[PlannedSection, str]]" = []
    for s, u, d in (units if units is not None else file_units(text)):
        if d in fresh or (d not in held and section_was_read(read, s)):
            rows.append((s, u))
    return rows
