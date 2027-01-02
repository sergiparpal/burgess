---
description: Build the grounded knowledge graph from a source document — extract section-by-section into the canon (bounded parallel waves), then project.
argument-hint: "[--leads] [--again] [subset] [wave_size]"
allowed-tools: Task, mcp__plugin_burgess_burgess__kg_build_plan, mcp__plugin_burgess_burgess__kg_status, mcp__plugin_burgess_burgess__kg_metrics, mcp__plugin_burgess_burgess__kg_context, mcp__plugin_burgess_burgess__query_graph, mcp__plugin_burgess_burgess__kg_merge
---

# /burgess:kg-build — orchestrate the BUILD

You are the **build orchestrator**. You turn a non-self-grounding conceptual document into a grounded,
queryable graph by driving the `kg-extractor` subagent over the source **section by section**, then forcing the
derived projection and reporting what landed. You do the *coordination*; the extractor does the *language work*;
the engine does the *deterministic work*: it plans the build, cuts and scrubs each section, and verifies every
span behind the `kg_write` boundary.

You do **not** call `kg_write` yourself, and you **never** assert a verdict — verdicts come only from `kg_ground`
(out of scope for this command). See §1.4 / §1.8 (never-forge-a-verdict).

**This command needs no shell and no file access.** Do not run Bash, do not `Read` or `Grep` the source or the
plugin's files, and do not write helper scripts: the tools this command declares do all of it. In auto mode
Claude Code ignores a command's permission to use Bash, so every shell command would wait on its classifier,
or on the user. If a step seems to need a shell or a file, stop and report it instead of working around it.
Should Claude Code save a plan to a file all the same («Output too large»), `Read` that file whole (allow_large if
Read asks): it is the one file this command reads. Never read it with a shell or a script, and never act on its
preview alone. On 2026-12-09 an orchestrator read such a plan with a PowerShell script it wrote, and Claude Code
stopped three of those calls for the user's approval (0.38.3).

<!-- plain-words:begin (every command holds this block; tests/test_fix_annotators_and_plain_words.py keeps the ten identical) -->
**Talk to the user in plain words (0.29.1).** This text cites the plan's sections (§1.7) and names the engine's
fields and tools (`on_unusable_total`, `kg_merge`) so that you can find them; the user knows none of them. Say
what each one means: «2 grounded claims no longer rest on a usable source», not `on_unusable_total: 2`; «I can
merge the two nodes», not `kg_merge`. Show no plan section (§), in a table either. Keep as they are the commands
to type (`/burgess:kg-ground`), the ids of nodes and edges, file names, a section of the user's document by its
title or its number, the pack's relations and types (`grounds`, `claim`), the states and provenances
(`grounded`, `span-present`), and any reply this text asks the user to type exactly. A log entry keeps the format
its step gives.
<!-- plain-words:end -->

## Inputs

**Arguments, as typed:** `$ARGUMENTS`

Do not split that line yourself: pass it to `kg_build_plan` exactly as it appears, and the engine reads it.

- **Empty** → the project's whole source, at the configured wave size: its own notes when its policy names them
  (`/burgess:kg-sources policy notes_path=…`, 0.23.0), else the plugin's configured `source_path`, plus the
  registered sources marked `build`.
- **A trailing whole number after a space** is the **wave size**, and the rest is the **subset**. So an
  unquoted name with spaces works: `/burgess:kg-build Fábricas de software.md 4`.
- **A line that is only a whole number** is the wave size: `/burgess:kg-build 4`.
- **Quotes** around the subset are dropped. Quote a name that itself ends in a number (`"capítulo 3"`), or
  that number is read as the wave size. Two separately quoted paths are refused: one subset is one file,
  folder or glob.
- **`--all` as the first word** (0.23.1) plans every section, the ones the plan otherwise leaves out included
  (reference lists, publisher back matter, nearly empty sections): `/burgess:kg-build --all paper.md`.
- **`--leads` as the first word** (0.9.0) writes the leads `/burgess:kg-ground` recorded instead of building: see
  **Leads mode**, below. The rest of the line still reads as a subset and a wave size: `/burgess:kg-build --leads 4`.
- **`--again` as the first word** (0.26.0) reads again, whole, every section of the named files that is already
  built: `/burgess:kg-build --again notes.md`. It needs a file, since without one it would read the whole source
  again. A build already offers again a built section whose text changed after its extraction; `--again` is for
  a file edited before 0.26.0, whose earlier text the engine never recorded. Since 0.34.0 it also reads again
  the file's sections an extractor recorded as holding no edge, which no other build reads while their text and
  the pack's types stay the same: after an update that changed what the extractor writes, it is the way to have
  such a section read under the new rules.

The two arguments:

- **subset** — optional. A file, or a folder / glob of `.md`/`.txt` files, **inside** the configured
  `source_path`, relative to the project folder or absolute. A bare file name also matches a configured file
  by name. It narrows what gets built and never replaces the configured source, because `kg_write` verifies
  every span against the files of the configured `source_path` (the engine's SourceSet, keyed by basename).
  A subset that reaches past those files makes the plan refuse, before any extractor runs. **When omitted,
  the source is the user's configured `source_path`**, which the engine resolved when it started; this
  command never reads it from a shell or an env var, so a configured `source_path` is never silently
  ignored (FALLO 3), and there is no fallback to `examples/source.md`.
- **wave size** — optional: how many extractor subagents run CONCURRENTLY per wave (bounded parallelism).
  - **Precedence:** the wave size in the arguments > the `extract_wave_size` option > 6.
  - **Validation:** parsed to a whole number and **clamped to 1–10**. Unset, not a number, or below 1 → 6;
    above 10 → 10.
  - **The option** reaches this command through its own text: Claude Code fills
    `${user_config.extract_wave_size}` when the command loads, and that is what you pass as
    `configured_wave_size`. When the option is unset the placeholder stays as written, and the engine reads
    it as unset.

  One section is still one subagent (the span-isolation property, below); the wave size only controls how
  many of those run at once.

## Procedure

### 0. Plan the build (`kg_build_plan`)

Call:

```
mcp__plugin_burgess_burgess__kg_build_plan(
  arguments: "<the arguments line above, verbatim; empty if nothing was typed>",
  configured_wave_size: "${user_config.extract_wave_size}"
)
```

Copy `configured_wave_size` exactly as this text shows it, even if it still reads `${user_config.…}`.

**`ok: false` → STOP.** Report `error`, and each of `problems` if there are any. Do not build anything, and
never fall back to the demo corpus:

- **No `source_path` is configured:** tell the user the two ways to give the project a source: its own notes
  folder, `/burgess:kg-sources policy notes_path=<a folder inside the project>` (0.23.0, this project only),
  or the plugin's `source_path` for every project (*Changing `source_path`*, below). Naming a subset cannot
  stand in for either: spans verify against the configured source only.
- **Nothing readable at the configured path:** report `source.path`. Do not work around it with a subset,
  for the same reason.
- **A subset problem:** the subset names files outside the configured source, or nothing at all. Report it,
  and tell the user to move the files into the configured source or to change `source_path`.

**`ok: true`** → the plan holds the following. (With `--leads` it is `mode: "leads"` instead: go to **Leads
mode**, below.)

- `files[]`, one per file to build, in source order. Each has its `sections[]` (`section` number, `title`,
  `chars`, `covered`, `edgeless` on a section recorded as holding no edge, `skipped` on one the plan leaves
  out, and `changed` on a covered section whose text changed since its extraction, or that no build drew a claim
  from (`changed.never_built`, 0.38.7), or, under `--again`, on a section recorded as holding no edge, which then
  carries `changed.was_edgeless` instead of `edgeless`), its
  `covered_sections`, its `heading_level` and any `note`.
  - `covered_sections` (0.38.3) lists by number the covered sections with nothing new to read. They have no row
    in `sections[]`, so a row with `covered: true` always has `changed`. Through 0.38.2 each had a row, and the
    plan of a project of 253 sections, 203 of them such, grew past what Claude Code shows in an answer: it was
    saved to a file, and the build stopped on permission prompts while a script read it. `sections_covered`
    counts them (0.38.4).
  - `heading_level` is 2 for `## ` sections. It is 3 when the file's only `## ` heading is its title and its
    `### ` subsections carry the content (FALLO 4).
  - A `## ` section of 20,000 characters or more whose body holds two or more `### ` subsections is planned at
    those subsections (0.36.0): each is a section of its own, with its own extractor, titled «section ›
    subsection», and the text before its first `### `, when it holds any, is a section titled as the long one. The
    file's `long_sections[]` lists each such section: its `title`, its `chars` and `sections`, the first and last
    section numbers its pieces took. One extractor over the field's list of 38 source cards wrote a few claims
    from it and none of the cards' caveats, and the list counted as built once one card was quoted.
  - So is a `## ` section of 6,000 characters or more whose body holds six or more `### ` subsections (0.37.0), and
    `long_sections[]` lists it with the long ones. Built whole, four such sections of the field notes gave 11
    grounded claims; one extractor per subsection gave 38, from lists of structures, tools and phases.
  - A file with no heading at that level is one section holding the whole file.
  - The text before a file's first heading is section 0, with `preamble: true`, when it says something (0.42.0): a
    sentence, a list item or a table row of five words or more. Launch an extractor for it like for any section, with
    `section: 0`. To the user, call it the text before the first heading of that file, never «section 0». A title, a
    date and a byline are no section. Through 0.41.2 that text was never one, so no build read it and no report said
    so: of the first test project's 13 notes, three open with their conclusion or summary
    there.
- `wave_size`, and `wave_size_from`: `argument`, `option` or `default`.
- `sections_total`; `sections_covered` (0.38.4), the covered sections with nothing new to read, the ones the
  files' `covered_sections` list; `sections_uncovered`, the uncovered sections to extract; `sections_changed`
  (0.26.0), the covered ones to extract again, and `sections_never_built` (0.38.7), how many of those are never
  built (below); `sections_edgeless`, the ones recorded as holding no edge; `sections_skipped` (0.23.1), the ones
  the plan leaves out; and `waves`, the number of waves the sections to extract need. Every section is in one of
  those five counts, so they add up to `sections_total`. `sections_never_built` is part of `sections_changed`, not
  a sixth.
- `again: true` when the line began with `--again`.
- `planned_at` (0.30.0), the time of this plan. Keep the first plan's as it came: every later `kg_build_plan` call
  of this build passes it as `since` (the progress probe, below), and only those calls list
  `possible_duplicates` (step 4).
- `announce` (0.36.3), on the first plan of a build with something to extract: one line on what the build builds
  (the files, how many sections, the waves, the wave size and where it came from, and the pieces of the sections
  planned at their subsections). The plugin's own hook shows it to the user as soon as the plan returns, before
  you write anything or launch an extractor, so do not repeat it.
- `baseline` (0.26.0), once per file: the plan took the current text of the file's built sections as the text
  their extraction read, because nothing recorded it then (a file built before 0.26.0). `sections` counts them.
- `spans_gone` (0.26.0), when claims quote text these files no longer hold: `grounded` and `unverified` counts,
  and `grounded_ids`.
- `skipped`, when a file of the folder could not be read as UTF-8 text.

What you are about to build reaches the user without you (`announce`, above): the files, the number of sections,
the wave size and where it came from, and the pieces to extract of the sections planned at their subsections. A
section built whole before it was planned at its subsections (0.36.0, 0.37.0) is covered piece by piece now, so
each piece no claim quotes is extracted as a section never built, one extractor each. A section listed only by
its number, in `covered_sections`, already has span-present edges, from an earlier or interrupted build, and no
text that no extraction read: skip it. A section with
`changed` (0.26.0) was extracted before, and its text changed since: `changed.new_units` of its `changed.of`
paragraphs, list items or table rows hold text no extraction read. Its extractor writes what is new, and nothing
it already wrote. A section with `changed.never_built` (0.38.7) instead was never built: no build drew a claim from
it, and it counts as covered only because a claim written elsewhere quotes it (a grounder's counter-edge, or a
passage another section states too). Its text did not change, and `changed.units` counts its paragraphs, list
items and table rows. Its extractor reads it whole and writes what the claims already written do not hold. Through
0.38.6 such a section read as changed. In the first test project's build of 2026-12-11 the user was told that the
text of a section had changed since its last reading and that only the new text was read. No one had touched that
section: two extractions had recorded it as holding no edge, and a hub attack's counter-edge had quoted it since.
Under `--again`, `changed.again` is true and the whole section is read again. A
section with `edgeless` (0.14.0) was extracted before, and its
extractor wrote no edge from it and recorded that (`edgeless.note` says why). Its text and the pack's types
are the ones that extraction read, so a new one would read the same text: skip it too, and say how many the
plan holds. Under `--again` (0.34.0) such a section of the named files comes back as `changed` with
`changed.was_edgeless`, the time of its record: launch it like any section to extract. `kg_section` gives it no
`changed`, since no claim was written from it, so its extractor reads it whole, as a section never built. Say how
many of the changed sections are these. A section with `skipped` (0.23.1) is one no extractor needs to read: a reference list
(`reference-list`; also a source register or a list of discarded sources (0.37.4), under an appendix's label too,
as «Anexo A. Registro de fuentes»), a publisher's back matter such as Rights and permissions, Cite this article, Author
information or Funding (`back-matter`), or a section with no text under its heading (`empty`), as a heading
followed at once by its subheadings. A short section is not one of them: a one-line note can state a claim. On
the field's two papers such sections were 37 of the 117 a new copy holds, every one read in an earlier build
and recorded as holding no edge.
Skip it, and say how many the plan leaves out; `--all` as the first word of the arguments plans them too. A
section is to extract when it is neither covered, edgeless nor skipped, or when it has `changed`. When no
section is, say so, launch nothing, and go on to step 2.

When the plan has `baseline`, say in a sentence that from now on the engine notices a built section whose text
changes, and that it could not see an edit made to these files before: `/burgess:kg-build --again <file>` reads
a file the user edited since its build. When it has `spans_gone`, say how many claims quote a sentence the notes
no longer hold. The next `/burgess:kg-ground` judges each one again (0.27.0): it moves a claim's span to the
passage that states it now, or marks the claim obsolete, which is not a refutation. An unverified one this build
writes again from the new text takes its new span at once. Name the grounded ones (`grounded_ids`).

**Changing `source_path`.** It is one value for every project: Claude Code keeps a plugin's options per user
and ignores a project's settings for them. When the user wants another folder for THIS project only, the fix is
`/burgess:kg-sources policy notes_path=<a folder inside the project>` (0.23.0), and `source.notes_from` says
which applies (`project`, `none` or `global`). To change the plugin's value, give the user the value the engine
reported, then the fix. From a terminal,
pipe a JSON object to `claude plugin configure burgess@<marketplace> --values-stdin` (Claude Code 2.1.285
or later; `burgess@sergiparpal` for this repo's own marketplace), for example in PowerShell:
`'{"source_path": "C:/docs/notes"}' | claude plugin configure burgess@sergiparpal --values-stdin`. Forward
slashes spare the JSON its backslash escapes. Windows PowerShell 5.1 pipes text as ASCII, so a path with
accents would be saved with `?` in their place, and no error: for such a path, have the user run
`$OutputEncoding = [System.Text.UTF8Encoding]::new($false)` first in the same window (PowerShell 7 already
sends UTF-8). `claude plugin configure burgess@<marketplace> --json` shows the saved values, under `inputs`.
Inside a session, the documented path is `/plugin` → *Installed* → **burgess** → *Configure options*. The
value is a bare path, without quotes: a file, a folder, or a glob of `.md`/`.txt` files. The MCP server
reads it only when it starts, so **Claude Code must be restarted** afterwards; a `/mcp` reconnect is not
documented to pick up a new value.

> In the plugin **dev repo**, an unconfigured run resolves to the bundled demo (`examples/source.md` exists
> under the project) and builds the theory-of-grounding corpus — that path is a legitimate
> engine default, surfaced as `source.path`, not a silent fallback.

### 1. Launch the `kg-extractor` subagent per section, in BOUNDED PARALLEL WAVES (Task)

For **each section to extract in each file of the plan** (`covered` false and no `edgeless`, or `changed`),
launch one extractor and tell it only where its section is: the file's basename as `source_file`, and the
plan's `section` number and `title`, and `again: true` when the plan has `again`. **Never paste section text
into a prompt.** The extractor fetches its own with
`kg_section`: the engine cuts it from the source by the same rule the plan numbered by, and scrubs it on the
way out. What the extractor reads is therefore the source's own text, which is what lets its spans verify. With
a multi-file build the boundary verifies each span against **that file specifically** (R4 — a span attributed
to the wrong file is REJECTED `span-not-in-named-source`). The extractor reads its section, emits a single
complete `kg_write` payload, and reports its dispositions back to you. When its section states no relation the
pack's types can carry, it writes no edge and records the section with `kg_record_edgeless_section` (0.14.0),
which takes it out of later plans. It records the section too when every relation the section states is an
edge the canon already holds with a verdict, which `kg_write` quarantines (0.14.1). A changed section's extractor
(0.26.0) gets from `kg_section` the text no extraction read (`changed.new`, or `changed.whole` when that is all
of it, as under `--again`: the section's text, not sent twice, 0.34.1; so does a section never built,
`changed.never_built`, 0.38.7) and the claims already written from the section (`changed.written`), and writes only
what is new. Its `kg_write` records the section's text as read,
or, when the new text holds nothing new, its `kg_record_edgeless_section` does.

**Only the extractor that read a section records it.** Never call `kg_record_edgeless_section` yourself, and
never offer the user to: you read no section, and a record says that a read of the section's current text,
under the current pack, found nothing new to write. The engine refuses a record for a section no `kg_section`
call served (0.14.1). A section still to extract after its launch is reported, not recorded (the resume probe,
below).

`kg_section` also lists the nodes already in the canon that the section names (`known_nodes`, 0.6.0), so an
extractor in a later wave reuses an id another section wrote instead of coining a near-duplicate. Extractors
in the same wave cannot see each other's nodes; that is the price of running them in parallel. Two of them can
write one concept under two ids: both end-to-end runs wrote `span-present` and `span-present-provenance`. So
since 0.30.0 the engine notes each node an extractor writes under a name near-identical to a node another
extractor wrote after the first one read its section, and the plan called with `since` lists those pairs as
`possible_duplicates`. Since 0.41.0 a `kg-matcher` subagent, launched once after the last wave (step 2b), also finds
the pairs whose names look nothing alike. Step 4 asks the user which to merge; nothing merges by itself.

**Launch the per-section subagents CONCURRENTLY in waves of `wave_size` (from the plan).** Collect the plan's
`(file, section)` pairs to extract in plan order, then process them in batches: issue `wave_size` `Task(...)`
calls **in a single message** (so they run in parallel), wait for that whole wave to finish, then launch the
next wave, until every section is done. With the default of 6, a 19-section document is four waves (6 + 6 + 6
+ 1) instead of 19 serial launches. The extractors' (slow) token generation overlaps across the wave, while the
(brief) `kg_section` and `kg_write` calls all funnel through the one MCP server process and **serialize
cleanly** there, so nothing is dropped or corrupted. Ordering does **not** matter for correctness: the boundary
auto-creates a placeholder node for an edge's `source`, and a `target` may reference a node a later section
creates, so edges across waves resolve regardless of which wave lands first. Keep **one section per subagent**
(never batch sections into one launch — see the span-isolation note below).

**A launch is not a return (0.36.1).** A `Task` (Agent) call may answer at once that the agent was launched and
runs in the background («Async agent launched»). That extractor has not finished. Its report comes later as a
completion notice: a `<task-notification>` with `<status>completed</status>` and the launch's description in its
summary, in a message of its own or attached while you work. An extractor has returned when its report is back:
the call's own result, or its first notice (a later notice of the same agent adds nothing). So:

- Once a wave's calls are made, end your message with one line naming the wave (which of how many, and its
  sections), and call nothing else. What the build is building the user has already seen, in the plan's
  `announce` (0.36.3): do not repeat it.
- Each notice wakes you. Answer it in a line at most, and launch nothing until every extractor of the wave has
  returned. Then probe (below) and launch the next wave.
- Never put a later section in the place of an extractor that has returned while the rest of its wave runs. The
  wave is the unit the plan counts and the probe reads, and a later wave's extractors see in `known_nodes` the ids
  every earlier wave wrote.

In the field builds of 2026-12-03 and 2026-12-04 (Claude Code 2.1.332 and 2.1.336) the orchestrator launched later
sections as extractors reported, never waiting for a wave, and gave no line on what it was building. Its report
then said the sections ran in waves of 6. On 2.1.330 the same text waited for each wave. A line asked for before
the first calls was skipped in one of two checks; in those checks the line that ends a wave's message never was.
In the first field build on 0.36.1 five of the first wave's six had reported before that line. The line then gave
way to «Cinco de seis extractores de la primera ola han vuelto», and the build said what it was building only in
its report. 0.36.2 asked for that line first even then, and in the first field build on 0.36.2 (an `--again` of
nine short sections) it gave way again, to «§1 sin nada nuevo (registrada); §2 y §3 escribieron 2 aristas cada
una». A line asked for before the wave's calls stayed in the thinking in four headless checks. So since 0.36.3 the
plugin says it itself: its hook shows the first plan's `announce` as soon as the plan returns, before any
extractor starts.

Exact Task invocation (one per section — repeat across the wave, with each section's file, number and title):

```
Task(
  subagent_type: "burgess:kg-extractor",
  description: "Extract §1 Compression and the cost of generality",
  prompt: """
You are extracting ONE section of the source document into the canon via mcp__plugin_burgess_burgess__kg_write.

source_file: source.md      # basename of THIS section's file, from the plan — used as edge.source_file
section: 1                  # the plan's section number
title: "1. Compression and the cost of generality"
again: false                # true only when the plan has `again` (/burgess:kg-build --again)

Get the section's text with mcp__plugin_burgess_burgess__kg_section(source_file: "source.md", section: 1)
(adding again: true when the line above says so) and extract from that text only. It is the engine's verbatim,
egress-scrubbed cut of the section: copy every span EXACTLY from it, ⟦CAT:N⟧ placeholders included. If the title
it returns is not the one above, say so in your report. Its known_nodes are nodes other sections already wrote
that your section names: reuse a known node's id only for the same concept, and never redeclare it in nodes[]
unless it is marked untyped and your section defines it. Declare in nodes[] every other node your edges name.

If kg_section returns `changed`, the section was extracted before and its text changed since, unless it says
`changed.never_built`: then no build drew a claim from it, and its text did not change (your contract, «A section
read again»). Either way, write only the claims `changed.new` states (all of `text` when it says `changed.whole`),
reading `text` for their context, and leave out every claim `changed.written` already holds. When that new text
states nothing new to write, record the section as below, with a note that says so.

If kg_section returns `spans_gone`, those are claims of this file whose sentence is gone. If your section states one of
them in other words, write that same source, relation and target with the words that state it now as its span, never
new nodes for it (your contract, «A section read again»).

Follow your system contract: declared node_types (compression, primitive, claim, metric, operation, failure)
and edge_types (grounds, attacked_by, reconciles_with, bridges, collapses_into, confounded_by, approximates,
defends_against, projects, survives, enables, increases, decreases, descends_from) only — anything else is QUARANTINED with a per-item
details[].reason of `undeclared-node-type` (nodes) or `undeclared-edge-type` (edges). Every
non-deterministic edge MUST carry a verbatim "span" that is a substring of the section text (§1.5), or it is
REJECTED. Do NOT set epistemic_state to a verdict and do NOT set authored_by=human (§1.4) — those are DEMOTED
("forged-verdict-stripped" / "human-claim-stripped"). Emit exactly one payload with "complete": true, call
kg_write with that payload only (never `source` or `construction`), and return the kg_write result
(dispositions, details[], written_nodes[], rolled_back, and restated when it has it). Every edge names its
source_file and its provenance.

If nothing in the section states a relation the pack's types can carry, write no edge, and record that with
mcp__plugin_burgess_burgess__kg_record_edgeless_section(source_file: "source.md", section: 1, note: "<why, in
one sentence>"), so later builds do not extract it again. If every edge you wrote comes back QUARANTINED as
collapses-into-known-failure or collapses-into-known-verdict, the canon already holds it with a verdict: do
not retry it, and record the section too, naming that edge's id in the note. Do not record a section whose
edges kg_write rejected. Say in your report whether you recorded it.
"""
)
```

> Why one section per launch (the **span-isolation** property — unchanged by the parallel waves): it keeps each
> extractor's span-verification scoped to text it can actually see, which is what makes `span-present` (§1.5)
> checkable rather than a paraphrase. A whole-document launch invites the extractor to "remember" spans and
> fabricate them. **Parallelism is across launches, never within one**: collapsing several sections into a single
> subagent would let an extractor mis-attribute a span across sections of the same file — undetectable by the
> boundary, which verifies the span against the whole `source_file`, not the one section. Waves change *how many*
> single-section extractors run at once; they never change *what one extractor sees*.

**The egress scrub (§1.9) happens inside `kg_section`.** Secrets (always) and PII (per the engine's
sensitivity) leave as **consistent placeholders** (`⟦SECRET:1⟧`, `⟦EMAIL:1⟧`, …), so the extractor only ever
sees the scrubbed form, and cites spans in that form when a redaction falls inside one. `kg_write` **restores**
each placeholder span to the original before verifying it, and stores the original in the canon: the scrub
protects the egress, not the local canon. You never see section text at all, so there is nothing for you to
scrub or to post-process: do not paraphrase, "clean up" or re-quote spans; the boundary validates them as the
extractor copied them.

**Resume / progress probe (projection-free).** Between waves — or to recover after a transport hiccup or a
cancelled request — call `kg_build_plan` again with the same two arguments, plus `since: "<the first plan's
planned_at>"`, and once more after the last wave: steps 3 and 4 read that last plan. Probe once every extractor
launched so far has returned: a section whose extractor has not returned still reads as to extract, and is never
re-launched while that extractor runs. It reads the **canon** and
the ledgers of edgeless and read sections (it never projects): a section that now carries a span-present edge
and holds nothing new has left `sections[]` for `covered_sections`, `edgeless` marks the ones an extractor
recorded as holding none, and `changed` the covered ones that still hold text no extraction read, or that no
build drew a claim from (`changed.never_built`). Re-launch only
the sections still to extract (re-writes are idempotent anyway). Under `--again` every covered section stays `changed`, and so does every section recorded
as holding no edge, so probe with the plan without `--again`, or count the extractors that reported back. A section stays to extract after its launch when its
extractor wrote no span-present edge and recorded nothing (every edge REJECTED, or the record left out):
re-launch such a section at most once, then report it instead of looping. `kg_status()` stays available for
node and edge counts and the grounding queue. The plan called with `since` also counts `new_concepts` (0.41.0), the
concepts written since this build began: step 2b reads it.

Collect each launch's returned `kg_write` result: the `dispositions` counts
(**ACCEPTED / DEMOTED / QUARANTINED / REJECTED**), `details[]`, `written_nodes[]`, and `rolled_back`.

### 2. Force / confirm the derived projection

The canon is the single source of truth; the derived layer is regenerable and **projects** the canon (§5). The
read tools project **lazily** — they only rebuild the derived layer when it is stale. Confirm the build landed:

1. `mcp__plugin_burgess_burgess__kg_metrics()` — reads the **canon** directly and returns
   `{nodes, edges, edges_by_epistemic_state}`. This is your authoritative count of what the extractors wrote.
   Freshly written edges are `unverified` (no verdicts asserted at build time), so expect
   `edges_by_epistemic_state` to be dominated by `unverified`.
2. `mcp__plugin_burgess_burgess__kg_context(budget=2000)` — this **lazily projects** (rebuilds the derived layer if
   stale) and returns `{items[], approx_tokens, budget, falsification_counters:{failed_or_rejected_edges},
   advisory:{signal:"structural-bridge", note, nodes[]}}`. Calling it both *forces* the projection and confirms
   the derived layer agrees with the canon. The projection also brings the graph views `/burgess:kg-view`
   rendered up to date (0.15.0). At build time `falsification_counters.failed_or_rejected_edges` will
   typically be 0 — failures are negative information created later by an adversarial grounder via `kg_ground`
   (§1.7).

Optionally spot-check structure with `mcp__plugin_burgess_burgess__query_graph(node_type="compression")` or
`mcp__plugin_burgess_burgess__query_graph(epistemic_state="unverified", limit=50)` to eyeball the written nodes/edges.

### 2b. Look for one concept under two names (0.41.0)

Each extractor names a concept as its own section writes it, so one concept can land under two names: in two
languages, as an acronym, or under a synonym. In seven test graphs that was 70 pairs in 2,179 concepts, and no rule by
name finds them. When the last probe's `new_concepts` is above 0, launch **one** reader of this build's concepts,
after every extractor has returned:

```
Task(
  subagent_type: "burgess:kg-matcher",
  description: "Find repeated concepts",
  prompt: "since: <the first plan's planned_at>"
)
```

Give it nothing else: its contract has the rest. A launch is not a return here either: wait for it. It offers the pairs
to the engine, so then call `kg_build_plan` once more with the same arguments and `since`. That plan says
`concepts_compared: true`, and its `possible_duplicates` are the pairs the reader keeps. Without `concepts_compared`,
the reader did not finish: launch it once more, and if it fails again, go on and say in the report that this build's
concepts were not compared. A build that wrote no new concept launches no reader, and it compares only this build's new
concepts with the rest, so a pair the user left apart is not offered again by the next build.

### 3. Report

Summarize the build back to the user. Every number you give is one the engine returned, or a sum of such
numbers: the plan's `sections_*` counts and `waves`, the writes' `dispositions`, `kg_metrics()`. Never count the
items of a list yourself. On 2026-12-10 an orchestrator added up the plan's eleven `covered_sections` lists by
hand and told the user that 184 sections were already built, for 204 (0.38.4).

- **What was built** — the files and sections from the plan, the wave size and where it came from, and any
  section still to extract at the end (with its extractor's reason).
- **Edgeless sections** — `sections_edgeless` from the last plan: the sections this build or an earlier one
  recorded as holding no edge, which no build extracts again until their text or the pack's types change, or
  `--again` names their file (0.34.0).
- **Changed sections** (0.26.0) — how many covered sections were read again (`sections_changed`), and what their
  extractors wrote from the new text. A built section is read again because its text changed. When
  `sections_never_built` (0.38.7) is above 0, that many of them were never built instead: claims written elsewhere
  quote them, and no build had drawn a claim from them. For such a section, say what its extractor wrote, never that its
  text changed. Under `--again`, how many of them were sections recorded as holding
  no edge (`changed.was_edgeless`), and what their extractors wrote, or that they recorded them again. Say so plainly when the plan laid a `baseline`, and name the claims
  of `spans_gone`, as in step 0.
- **Dispositions** — summed across all section launches: ACCEPTED / DEMOTED / QUARANTINED / REJECTED, and for any
  REJECTED, the reason from `details[]` (`no-supporting-span`, `span-not-in-source`, `write-lane-hypothesis`,
  `self-loop`, `truncated-payload`, `schema-invalid`). For any QUARANTINED, its reason: an undeclared type
  (`undeclared-node-type`, `undeclared-edge-type`), or an edge the canon already holds with a verdict
  (`collapses-into-known-failure`: rejected or failed; `collapses-into-known-verdict`: grounded or obsolete).
  The reason alone does not tell rejected from failed: to name the edge's state, look it up (`query_graph`).
  Note `retryable=false` for SEMANTIC rejections (no-span, span-not-in-source) — those are extractor errors, not
  transport; `retryable=true` for TRANSPORT (truncation, schema).
- **Judged claims the notes now state elsewhere** (0.38.32) — `restated` from the last plan, when it has it: `claims`
  the canon holds with a verdict, most of them rejected, that an extractor has read in a passage no grounder judged.
  Say how many, name up to 10 with their `ids`, and that the next `/burgess:kg-ground` judges each one again on that
  passage, with nothing to ask for. Never say that such a claim simply stays rejected. Through 0.38.31 the build
  only counted it as QUARANTINED, and nothing told the user that their new sentence had not changed its verdict.
- **Node / edge counts** — from `kg_metrics()`: `nodes`, `edges`, and the `edges_by_epistemic_state` breakdown.
- **Span-support** — every ACCEPTED non-deterministic edge carries a verifiable span by construction (the
  boundary rejects spanless edges). Call this out as the build's grounding guarantee, and surface any DEMOTED
  edges (a forged verdict or human claim was stripped back to `unverified` / `agent`).
- **Falsification counters** — from `kg_context`: `falsification_counters.failed_or_rejected_edges` (expected 0 at
  build; non-zero only after grounding).
- **One concept under two names?** (0.30.0, 0.41.0) — `possible_duplicates` from the last plan, the one called with
  `since`. Number the pairs, and show each with both labels and ids, their types, the start of each `body` (what the
  extractor said the concept is) and their `edges` counts. `first` is the one whose name stays. With
  `concepts_compared`, a reader judged each pair on its definitions and passages: give its `why` and, when the pair
  has a `node_type`, the type it proposes («quedaría como «Aprendizaje por refuerzo», de tipo primitive»), since the
  two types differ and the user's answer accepts that one. Say that the reader can be wrong, and that a merge has no
  undo. In the test graphs, two blind judges agreed on 66 of the 75 pairs it offered. When a pair has `would_lose`
  (0.42.2), say under it which verified claims the merge would lose, in words: the claim, and that it would become
  rejected because the other concept holds the same one rejected, with the reason (`against`), or that it would be
  deleted because it relates the two. With `corrects`, say that a verifier told the two concepts apart, so the best is
  to leave them. Without `concepts_compared`, a pair comes from the engine alone. Say that the engine matched the
  names only: a longer name is often the same concept («span-present provenance» for «span-present») but can be a
  narrower one, so the user decides. Without `possible_duplicates`, say in one line that no repeated concept was found
  when `concepts_compared` is there.
  - **When the build wrote no new concept** (`new_concepts: 0`) and the graph holds some, say in one or two lines that
    there was nothing new to compare, and how to have the whole graph reviewed: by typing «Busca conceptos repetidos en
    el grafo de Burgess de este proyecto» ("Find repeated concepts in this project's Burgess graph" when you answer in
    English), which takes a minute or two, costs around half a dollar at list price, and merges nothing by itself. Do
    not launch that review yourself. Through 0.41.0 the report said only that nothing was compared, and only the
    manual told a user whose graph was built before the reader existed how to ask for one (0.41.1).

### 4. Merge what the user calls one concept (`kg_merge`, 0.30.0)

Only when the last plan lists `possible_duplicates`. End the report by asking which pairs to merge, with the exact
reply to type, for example «Fusiona 1 y 3» or «Ninguna», and **stop until the user answers**. Merge nothing
without that answer, and only the pairs it names; a pair the user leaves out stays as two nodes, and no later
build offers it again.

For each pair to merge, call `mcp__plugin_burgess_burgess__kg_merge(from_id: "<second's id>", into_id: "<first's
id>")`: `first` keeps its id, label and type, and takes the other's edges. When the pair you showed has a `node_type`,
pass it as `node_type`: the user accepted the pair with the type you showed beside it, unless they name the other one
(«Fusiona 1, pero como operation»). When the user wants the
other one kept («Fusiona 1, pero quédate con span-present-provenance»), swap the two ids. Report each merge: the
edges it rewrote or joined, and the names the node keeps from the other (`also_called`), by which later builds and
searches find it. When it refuses (`node_type conflict`, a type you did not show), ask which of the two types
stays and call it again with that type as `node_type` (0.40.0).

**A merge that would lose verified claims waits for the user's word (0.42.2).** For a pair whose `would_lose` you
showed, the answer that names it accepts it: pass `user_accepts_loss: true`. For any other, leave it out. The tool then
refuses a merge that loses something (`would_lose`), since an earlier merge of the same answer can bring a loss the list
did not show. Do the other merges, then show the user what this one would lose, as above, and ask again. Never pass
`user_accepts_loss` for a loss the user has not read. Report what was lost (`verified_lost`), and say that the next
`/burgess:kg-ground` judges again the claims in `judged_again`, on the passage of the verified one. Through 0.42.1 a
merge turned a verified claim into a rejected one and nobody was told.

**A rejected idea merges only with another rejected one (0.42.4).** When the answer has `judged`, one of the two was
judged not to stand and the other was not, and nothing merges them, `user_accepts_loss` included: a rejection is kept
for good. Tell the user which one it is and the reason it was rejected for. If they think that the two are one thing,
give the command in `judge_again`, which has that idea judged again; when there is none, say that they stay apart.

A merge is no verdict: every other edge keeps its state, and `/burgess:kg-ground` judges the unverified ones as before.

## Leads mode (`/burgess:kg-build --leads`, 0.9.0)

A grounder that rejects a claim because its span states another relation (`wrong-relation`) or relates a
narrower or broader concept than one of its nodes (`wrong-node`) records the edge the span does state, the
**lead**, on the rejected edge. A build reads a section that already has edges again only when its text changed,
and then only for the new text (0.26.0), so this mode is the one path a lead takes into the canon. It writes each lead once, as an `unverified` claim with the same span, and
the next `/burgess:kg-ground` judges it like any other.

1. **The plan** (`kg_build_plan` with the arguments as typed) is `mode: "leads"`:
   - `leads[]`, one entry per section, in source order: `source_file`, `section`, `title`, and its `leads[]`,
     each `{from_edge, lead}`: the rejected edge's id and the lead as `<head> <relation> <tail>`;
   - `leads_total`, `wave_size`, `wave_size_from` and `waves`;
   - `leads_unlocated`, when a rejected edge's span is no longer in the source. Report those ids: `/burgess:kg-ground`
     has to judge the claim again against the changed source before its lead can be written;
   - `planned_at` (0.30.0): keep it, as for a build, and pass it as `since` on the progress probe.

   `leads_total` 0 → report "no pending leads" and stop. Otherwise the plan's `announce` tells the user how many
   leads, in how many sections, at what wave size, as in a build (0.36.3): do not repeat it.
2. **Launch one extractor per section,** `wave_size` launches in a single message, as for a build, and wait for
   each wave: launch nothing more until every extractor of it has returned, its result or its completion notice
   (step 1's «A launch is not a return»). Give each one its section and its leads' ids, and nothing else: it
   fetches the spans itself.

   ```
   Task(
     subagent_type: "burgess:kg-extractor",
     description: "Write the leads of §1 Mecanismos",
     prompt: """
   You are writing the LEADS of ONE section into the canon via mcp__plugin_burgess_burgess__kg_write (leads
   mode, in your contract).

   source_file: doc.md      # this section's file, from the plan
   section: 1               # the plan's section number
   title: "Mecanismos"
   leads (the rejected edge each came from, then the edge it names):
   - e_tests-protegidos__defends-against__hacer-trampas-con-los-tests: tests-protegidos defends_against manipulacion-de-tests

   Get the section with mcp__plugin_burgess_burgess__kg_section(source_file: "<file>", section: <n>, leads: true):
   its leads[] give each lead's span and say which ends the canon already holds. Write each lead as one edge
   with a verbatim span from the section's text, its notes opening with `lead (from <from_edge>)`, and declare
   a new end in nodes[] unless known_nodes holds the same concept: never the lead's other end, and never a
   claim about the end. Write nothing else: no other edge, and no known node redeclared. Return the kg_write
   result, and say why for any lead you did not write.
   """
   )
   ```
3. **Progress probe:** call `kg_build_plan` again with the same arguments and `since`. A written lead drops out of
   it. A lead its extractor declined stays in the plan: re-launch its section at most once, then report the lead
   with the extractor's reason instead of looping. Two extractors that each wrote a new end can write one concept
   under two ids, as in a build: the last probe lists such pairs in `possible_duplicates`. When its `new_concepts` is
   above 0, have them compared as a build's step 2b does, and probe once more.
4. **Confirm the projection:** call `mcp__plugin_burgess_burgess__kg_context(budget=300)`, as a build's step 2
   does. It projects the canon, which also brings the graph views `/burgess:kg-view` rendered up to date.
5. **Report:** the leads written (the new edge ids) and the ones declined, with why; the summed dispositions, as
   for a build; and `kg_metrics()`'s counts. End by telling the user to run `/burgess:kg-ground`: the new edges wait in
   its queue as `unverified`. When the last probe lists `possible_duplicates`, show them and ask as a build's
   step 3 and step 4 do, and merge only what the user names.

## Worked example (against `examples/source.md`)

The plan lists five `## ` sections in `source.md`, so five extractor launches run as one wave at the default
`wave_size` of 6. You should expect ACCEPTED nodes like `compression`,
`generality-confound`, `specificity`, `bridge`, `betweenness`, `specificity-weighted-betweenness`, `degree`,
`canon`, `derived`, and ACCEPTED edges such as:

- `generality-confound --attacked_by--> specificity`
  span: `a more specific claim, when it holds, defeats a vaguer one`
- `betweenness --confounded_by--> generality-confound`
  span: `because a vague node sits on many paths for empty reasons`
- `specificity-weighted-betweenness --reconciles_with--> bridge`
  span: `weighting each node by the rarity of its terms`
- `degree --approximates--> importance`
  span: `plain **degree** is the honest advisory that *approximates* importance`
- `derived --projects--> canon`  (span: `The derived layer *projects* the canon`)

> Note on spans: `examples/source.md` wraps relation words in markdown emphasis (`*attacked_by*`, `*projects*`,
> …) and `normalize_text` does **not** strip `*`, so a span must either be asterisk-free clean prose (as above) or
> include the asterisks verbatim — never an asterisk-stripped `attacked_by` clause.

All emitted with `provenance: span-present`, `authored_by: agent`, `epistemic_state: unverified`. Edge IDs are
derived deterministically as `e_{source}__{relation}__{target}`, where `slug()` collapses underscores **and**
spaces to hyphens — e.g. `e_generality-confound__attacked-by__specificity` (the `attacked_by` relation slugs to
`attacked-by` in the id). After the build, `/burgess:kg-ground` (adversarial grounding) and
`/burgess:kg-query` (read) take over; **nothing here sets a verdict.**

## Failure modes to watch (and how you, the orchestrator, respond)

- **A section returns all REJECTED with `span-not-in-source`** → the extractor altered the text `kg_section` gave
  it (markdown stripped, whitespace mangled), or quoted text from outside its section. Re-launch that section
  once. Do not hand-edit spans yourself.
- **An extractor reports that `kg_section` refused** (`ok: false`: an unknown file or a section number out of
  range) → the source changed since the plan. Call `kg_build_plan` again, and launch from its new numbering.
- **`since_unread` in a plan** → the `since` you passed is not a time. The rest of the plan holds, so go on, and
  pass the first plan's `planned_at` again, exactly as it came, on the next call. If the last plan still has it,
  say that this build could not check for one concept written under two ids.
- **`concepts_compared` missing after the reader returned** → it did not make its closing call. Launch it once more
  (step 2b), and if it is still missing, report that the concepts were not compared. Never pick pairs yourself.
- **REJECTED `self-loop`** → the extractor wrote an edge from a node to itself. Nothing to retry: there was no
  claim. Report it with the other rejections.
- **`placeholders` in a kg_write result** → the extractor named a node without declaring it, and the node landed
  untyped. Its contract has it re-send the payload with the node declared. If one is still untyped at the end,
  list it in the report: a later section that defines it can declare it, and `/burgess:kg-ground` can judge it.
- **A refused `kg_write` call** (`ok: false`, "`source` is only valid together with `construction`") → the
  extractor passed `source` to kg_write. Nothing was written; it should re-send the payload alone.
- **REJECTED `write-lane-hypothesis`** → the extractor marked an item `hypothesized`, the proposal lane that
  carries no span. Its contract tells it to re-emit the item as `inferred` with a verbatim span, or to drop
  it; if it reported the rejection instead, re-launch that section once.
- **`rolled_back: true`** on a launch → the whole payload was atomic-rejected (e.g. `truncated-payload`). This is
  `retryable=true`; re-launch the extractor for that section.
- **High QUARANTINED count** → the extractor used types outside the pack vocabulary (per-item
  `details[].reason` is `undeclared-node-type` / `undeclared-edge-type`; the offending node lands in the
  `undeclared-type` node_type bucket value). This is a pack-coverage gap, not a build error; report it so the pack
  (`pack/pack.yaml`) can be extended, then
  validated with `python -m kg_engine.pack validate pack/pack.yaml <source>` (a maintainer's step, not yours).
