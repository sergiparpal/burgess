# Burgess — Command Manual

The complete reference for Burgess's ten slash commands: what each one does, every argument it
accepts, what each argument option means, and a worked example per case.

This is the *user-facing* manual. For the machinery underneath it — the canon/derived split, the
write boundary, the divergence engine's internals — read [`ARCHITECTURE.md`](ARCHITECTURE.md).
For a narrative first session in plain language, read [`../TUTORIAL.md`](../TUTORIAL.md).

---

## Contents

| Command | One line | Needs a graph? |
| --- | --- | --- |
| [`/burgess:kg-diverge`](#burgesskg-diverge) | Diverge from a creative brief into a non-cliché idea slate | No — stands alone |
| [`/burgess:kg-build`](#burgesskg-build) | Extract a span-anchored graph from your source document(s) | No — it creates one |
| [`/burgess:kg-ground`](#burgesskg-ground) | Verdict the graph against the source — the **only** verdict path | Yes |
| [`/burgess:kg-sources`](#burgesskg-sources) | Give every source an epistemic level, register outside texts, find candidate sources for the ideas waiting for one, set the level a project requires | No — but it serves grounding |
| [`/burgess:kg-generate`](#burgesskg-generate) | Propose new hypotheses from the graph's own structure | Yes |
| [`/burgess:kg-perturb`](#burgesskg-perturb) | Build a second construction and cross-generate against it | Yes |
| [`/burgess:kg-query`](#burgesskg-query) | Answer a question with provenance and falsification attached | Yes |
| [`/burgess:kg-view`](#burgesskg-view) | Render an offline `graph.html` + `GRAPH_REPORT.md` | Yes |
| [`/burgess:kg-eval`](#burgesskg-eval) | Measure extractor precision and grounding reliability | Yes |
| [`/burgess:kg-experiment`](#burgesskg-experiment) | Blind multi-arm test of whether the graph helps ideation | Yes |

The everyday flow is **diverge → build → ground → generate → query → view**. `/burgess:kg-sources` (outside
evidence for grounding), `/burgess:kg-perturb`, `/burgess:kg-eval` and `/burgess:kg-experiment` are the optional
"going further" commands.

---

## How arguments work

**Notation.** `<angle brackets>` mark a **required** argument. `[square brackets]` mark an
**optional** one, which falls back to a documented default.

**How a command reads what you type.** Every command receives everything you type after its name as
one line of text, and reads its arguments from that line. None of them relies on Claude Code's
numbered argument slots, whose numbering differs between Claude Code versions.

*Two arguments, in order.* `/burgess:kg-build` and `/burgess:kg-generate`. Quote an argument that contains spaces,
or let the command's own rule sort it out: `/burgess:kg-build` reads a trailing whole number as the wave size
and everything before it as the path (the engine applies that rule, in `kg_build_plan`), and
`/burgess:kg-generate` reads a whole number as `k` and the other word as the mechanism set.

*One path.* `/burgess:kg-perturb`, `/burgess:kg-eval` and `/burgess:kg-experiment` take a single path, and the whole line is
that path, so a path with spaces works with or without quotes. `/burgess:kg-view` takes one word.

*Whole-string.* `/burgess:kg-query`, `/burgess:kg-ground` and `/burgess:kg-diverge` consume everything you type as one
string. For `/burgess:kg-query` that string is your question; for `/burgess:kg-ground` it is a focus
filter, unless it starts with `--rejudge` and names the claims to judge again; for `/burgess:kg-diverge` it is your brief, and the optional `domain-template` and `reach` are
*recognized within* that string rather than parsed out of fixed slots — so `wild` at the end of the
brief and "go wild with this" both work.

**Only two commands require an argument:** `/burgess:kg-query` needs a question, and `/burgess:kg-diverge` needs a
brief. The other seven run bare. (`/burgess:kg-build` run bare falls back to your configured `source_path`,
and stops with a clear message if you never configured one — it will never silently build something
you didn't ask for.)

## Two rules that govern every command

Everything below is an application of two invariants. They are worth internalizing before the
reference, because they explain why the arguments are shaped the way they are.

1. **Only `/burgess:kg-ground` produces a verdict.** `/burgess:kg-build`, `/burgess:kg-generate`, `/burgess:kg-perturb` and
   `/burgess:kg-diverge` all write into the graph, and everything they write arrives `unverified`. No
   command other than `/burgess:kg-ground` can mark anything trusted, and a payload that tries to assert a
   verdict is stripped at the write boundary. `/burgess:kg-query`, `/burgess:kg-view` and `/burgess:kg-eval` never write to
   the graph at all.
2. **Generation is never gatekept by a quality metric.** Candidates enter the graph offensively —
   the filter is applied afterwards, by `/burgess:kg-ground`. This is why no generative command takes a
   quality threshold argument: there is nowhere to put one.

Every claim in the graph carries three orthogonal axes, never collapsed into one score:

- **`provenance`** — `span-present` (a verbatim quote in your source backs it) · `inferred` (asserted
  without a quotable span) · `hypothesized` (a machine proposal, no span at all).
- **`authored_by`** — `deterministic` · `agent` · `human`.
- **`epistemic_state`** — `unverified` · `grounded` · `rejected` · `failed` · `obsolete`.

`rejected` and `failed` claims are **permanent negative memory**: never pruned, surfaced as
falsification counters, and used to block re-proposal of things the graph already refuted.

---

<a id="kg-diverge"></a>
## `/burgess:kg-diverge`

```
/burgess:kg-diverge <brief> [domain-template] [reach]
```

**What it does.** Turns a creative brief into a diverse, deliberately non-cliché slate of ideas.
Claude maps the obvious answers first and generates *away* from them, mechanism before surface;
the local divergence engine then measures dispersion — MAP-Elites niches, k-NN novelty, a DPP slate,
an anti-collapse monitor — and returns the spread. You pin and discard in chat; pinned ideas can
later be materialized into the graph as hypotheses.

This half of the plugin **stands alone**: no source document, no graph, no verdicts. Nothing enters
the knowledge graph unless you explicitly ask to materialize your pins.

**Where the state lives.** Project-local under `.kg/diverge/<project>/`. The geometry archive is
session-ephemeral (a new session id wipes it); **pins, discards and comparisons persist across
sessions** — they are the durable signal.

**Each round.** Claude shows the engine's slate, its most dispersed ideas, then explains every other
idea of the round, and asks two A-vs-B questions. The slate is picked from all of the session's ideas,
so it can stay the same for several rounds; when it holds none of this round's ideas, one question
still brings one in. The next round breeds from your pins plus at least two ideas the engine picks for
diversity, drawn again each round, so pinning many ideas never crowds the exploration out. Each round
ends with a one-line reminder: nothing goes into the graph unless you ask, and when you ask, your
pinned ideas go in, plus any other idea you name, which is pinned first.

**Saving the ideas.** Say you are done, or ask to save the ideas. The engine writes every idea of the
session to `.kg/diverge/<project>/ideas-<project>-<session>.md`: its text, the explanation you were
shown, its descriptor, and what you did with it (on which slates it appeared, pinned, discarded,
compared). It never writes into your project folder, which may be the source folder
`/burgess:kg-build` reads. If you want the file somewhere else, Claude copies it there, and that copy
asks for your permission once.

**The clichés.** Before generating, Claude writes down the obvious answers to your brief. It steers
away from some of them and sets the others aside to check the ideas against. Round 1 opens with the ones
it is avoiding, each with an id (`o1`, `o2`, …). The ones set aside are shown when you end the
session, each with the three ideas closest to it, so your choices cannot steer the ideas away from them
before the check. The saved file lists them all. If you ask, the clichés go into the graph too, as
hypotheses like the pins. They are judged like any proposal: verified when your sources state them,
rejected when they do not.

### Arguments

| Argument | Required | Accepted values | Default |
| --- | --- | --- | --- |
| `brief` | **Yes** | Free text — the creative problem | — |
| `domain-template` | No | `generic` · `marketing` · `product_features` · `research_hypotheses` | inferred from the brief |
| `reach` | No | `conservative` · `balanced` · `wild` | `balanced` |

### `domain-template` — what each option does

The template supplies the **descriptor axes** diversity is measured against. Diversity is only
meaningful relative to axes, so this choice shapes what "different" means for your slate.

| Value | Purpose |
| --- | --- |
| `generic` | The neutral, domain-agnostic axis set. Use when nothing else fits. |
| `marketing` | Axes tuned for campaigns, positioning, messaging. |
| `product_features` | Axes tuned for feature and product-direction ideation. |
| `research_hypotheses` | Axes tuned for research questions and hypotheses. |
| *(omitted)* | Claude infers 4–6 axes from your brief and **confirms them with one short question** before generating. Accept or tweak them. |

Templates live in `pack/domains/` and `pack/domains/examples/`; you can add your own `.yaml` there
and name it here.

### `reach` — what each option does

Maximum divergence is not always what you want: pushed all the way out it produces extravagant,
sometimes absurd or cryptic ideas. **Reach** is the tempered band between greatest divergence and
collapse-to-the-mean. It caps divergence in *degree* (how bold), and biases which operators and
feasibility levels get used. It **never** caps divergence in *kind* — the mechanism axis always
spreads maximally, so every slate is still made of genuinely different approaches.

| Value | `boldness` band | `feasibility` lean | Operators | Feel |
| --- | --- | --- | --- | --- |
| `conservative` | `[0, 0.5]` | high (`0.6`–`1.0`) | recombinative | spirited but buildable |
| **`balanced`** *(default)* | `[0, 0.75]` | spread `[0.2, 1.0]` | mixed | novel, still coherent |
| `wild` | `[0, 1]` | full `[0, 1]` | far-reaching welcome | maximal divergence |

The coherence gate runs at **every** reach: `wild` means further-out, never incoherent. You can
change reach at any round — just say so.

### Examples

Brief only — axes inferred, `balanced` reach:

```text
/burgess:kg-diverge Ways to get commuters to try our cold-brew without discounting it
```

Brief with a domain template:

```text
/burgess:kg-diverge Ways to get commuters to try our cold-brew without discounting it marketing
```

Brief with a reach dial — safer ideas you could ship this quarter:

```text
/burgess:kg-diverge Onboarding flow for a first-time budgeting app conservative
```

Brief with both, pushed all the way out:

```text
/burgess:kg-diverge Reduce single-use packaging in a grocery chain product_features wild
```

Because `/burgess:kg-diverge` reads the whole string, plain phrasing works too:

```text
/burgess:kg-diverge Name a research programme around forgetting in language models — go wild
```

Carrying results into the graph (after you have pinned ideas in chat) is a **separate, explicit
step** — just ask:

```text
Materialize my pins into the graph
```

Each pin becomes a node in the hypothesized lane (`provenance=hypothesized`,
`epistemic_state=unverified`) with its `[diverge]` lineage recorded in the body. Nothing enters
implicitly: only on your word, only pins. To carry an idea you have not pinned, name it: Claude pins
it first, which also makes it a parent of every later round of the brief and lifts its discard if it
had one. If your project has no source document, they simply wait in the lane until you add one.
The next `/burgess:kg-ground` judges each one once. An idea that no source supports stays unverified and waits, out of
later passes, until a source that bears on it is registered or changes, or until you name it:
`/burgess:kg-ground <idea>`.

### Notes and honest limits

- `novelty` is k-NN distance to **this session's own ideas**; `originality` is distance to **Claude's
  own guess** at the clichés. Neither is novelty against prior art or the world.
- The cliché map hedges cliché; it does not guarantee freshness. "Obvious" is the model's notion of obvious.
- The judge can nudge ranking within a niche but cannot veto diversity. Bad ideas can still reach you
  — that is the point. **You are the selector.**
- A discard is durable negative memory: never re-slated, never bred from. Re-pinning un-discards it.
- If a materialized pin is later **falsified** by `/burgess:kg-ground`, it folds back into this brief's
  permanent discards. A merely *unsupported* pin stays recoverable in the lane.

---

<a id="kg-build"></a>
## `/burgess:kg-build`

```
/burgess:kg-build [subset] [wave_size]
/burgess:kg-build --leads [subset] [wave_size]
```

**What it does.** Reads your source document section by section, launching one extractor subagent
per section (in bounded parallel waves), and writes typed nodes and typed edges into the canon.
Every non-deterministic edge must carry a **verbatim span** copied from your source, or the write
boundary rejects it as fabrication.

**Everything it writes lands `unverified`.** `/burgess:kg-build` never asserts a verdict. It is **additive**:
run it again on another document of your source and the same graph grows.

**A section with nothing to extract is extracted once.** A list of sources, a glossary or a checklist states
no relation the pack's types can carry, so its extractor writes no claim from it. Since 0.14.0 the extractor
records that, and later builds skip the section until its text or the pack's types change; the plan counts
these sections apart (`sections_edgeless`). Through 0.13.6 every build launched an extractor for each of them
again, to read the same text and find nothing. Since 0.14.1 the extractor also records a section whose only
relations are edges the graph has already judged, from another section's span: the engine quarantines a claim
it already holds with a verdict, so a new read has nothing to add. Only the extractor that read a section
records it, and the engine refuses a record no read of the section stands behind. (Since 0.38.32 a rejected claim
your notes state in a new sentence is not lost this way: see below.) To have one file's recorded
sections extracted once more, after an update that changed what the extractor writes, say, run
`/burgess:kg-build --again <file>` (0.34.0); to have every recorded section extracted once more, delete
`.kg-edgeless-sections.jsonl` from the project folder.

**A section you edit after its build is read again.** Since 0.26.0 the engine keeps a record of the text each
extraction read, paragraph by paragraph, in `.kg-read-sections.jsonl` in the project folder. When you add or
rewrite a paragraph, a list item or a table row in a section that is already built, the next
`/burgess:kg-build` offers that section again (`sections_changed`), and its extractor writes only the claims
the new text states; claims already in the graph keep their state. A new heading, reordered paragraphs or a
deleted one bring nothing new to extract. Through 0.25.2 such a section was never read again, so a claim you
added to it never reached the graph. A project built before 0.26.0 has no record of the text its sections were
read at: the first build after the update takes their text at that moment as the starting point, so an edit
made before it goes unseen. `/burgess:kg-build --again <file>` reads a file you edited since its build again,
whole. Since 0.34.0 it also reads again the sections of that file an extractor found nothing to write in, which
no other build reads while their text and the pack's types stay the same. The plan also counts the claims whose sentence is no longer in your notes (`spans_gone`), and the next
`/burgess:kg-ground` judges each one again.

**A sentence you wrote in other words keeps its claim.** When the sentence a claim quotes is gone from its file, the
extractor of any section of that file it reads sees the claim (0.38.32). If its section states the claim in other
words, it writes that same claim with the new sentence, not a second one under new names. Through 0.38.31 it was not
shown the old claim, so the graph could hold one claim twice.

**A rejected claim your notes now state is judged again.** A build never changes a verdict. But when an extractor
reads a rejected claim stated in a passage no grounder judged it on, the build keeps that passage and its report
names the claim, and the next `/burgess:kg-ground` judges it there, with nothing for you to ask (0.38.32). The same
holds for an obsolete claim. Each passage brings the claim back once. Through 0.38.31 the build only counted the edge
as quarantined, and the claim stayed rejected unless you named it with `--rejudge`.

**A section a claim cites, but no build drew a claim from, is read whole.** A section counts as built once any claim
quotes it, and a claim written elsewhere can do that, such as a counter-edge from `/burgess:kg-ground`'s attack. The
section may be one an extractor found nothing to write in, or a list of sources a build leaves out. The next
`/burgess:kg-build` reads it whole, and its line says «cited by a claim but never built» (0.38.7). Through 0.38.6 it
called such a section changed since it was built, though no one had touched it.

**It asks before joining one concept written under two names.** Each extractor names a concept as its own section
writes it, so one concept can land in the graph twice: in two languages, as an acronym, under a synonym, or under two
ids that look alike, as `span-present` and `span-present-provenance` did in both end-to-end runs. Since 0.41.0, when
the last wave ends, one more subagent compares the concepts this build wrote with all the others and reads the passages
of each pair it suspects. The report lists the pairs it keeps, numbered, with both names, which one would stay, the
type it proposes when they differ, and why. Then it asks which to merge, with the reply to type («Fusiona 1 y 3»,
«Ninguna»). It merges only the pairs you name, and a pair you leave out is not offered again. Through 0.40.0 it
compared names only, and only between the sections of one wave. [More about these pairs](#one-concept-under-two-names),
with how often the reader is right.

**The extractors start without your notes.** Since 0.14.2 an extractor starts without your CLAUDE.md files
and without Claude Code's memory index, which a subagent gets by default, as the grounders have since
0.13.4. What it writes rests on the section's text and on what `kg_write` answers. On 0.14.1 an extractor
read in a memory note that the graph had already rejected its section's one relation, so it skipped the write
and recorded the section. The note was right, but a recorded section is skipped by every later build, so a
wrong note would have kept a relation out of the graph for good.

**It runs no shell commands.** The engine plans the build (`kg_build_plan`) and hands each extractor
its own section, already cut and scrubbed (`kg_section`). So the only thing `/burgess:kg-build` asks Claude Code
for is to launch its subagents, and in auto mode it no longer stops to ask your permission for shell
scripts. (Through 0.4.6 it ran a Bash step, and in auto mode Claude Code ignores a command's Bash
permission, so those commands could stop the build on a prompt.)

### Arguments

| Argument | Required | Accepted values | Default |
| --- | --- | --- | --- |
| `--leads` | No | The literal word, first on the line | build the sections no claim covers yet, except the ones an extraction found nothing in |
| `subset` | No | A file, a directory, or a glob of `.md` / `.txt` files **inside your configured `source_path`** | the whole configured source |
| `wave_size` | No | Integer `1`–`10` | the `extract_wave_size` option, else `6` |

### `--leads` — writing what `/burgess:kg-ground` found

When `/burgess:kg-ground` rejects a claim because its quoted text states another relation (a precondition filed
as evidence is an `enables` claim), or relates a broader or narrower concept than one of its nodes, the
grounder records the claim the text does state: a **lead**. A build skips every section that already has
claims, so it never writes them. `/burgess:kg-build --leads` does: one extractor per section that holds leads,
which writes those claims with the same quoted text and nothing else. They land `unverified`, and the
next `/burgess:kg-ground` judges them like any other. Each lead is written once. `/burgess:kg-ground`'s plan counts the
ones still waiting (`leads_pending`), and its report says when to run this.

### `subset` — what each form does

| Form | Purpose |
| --- | --- |
| *(omitted)* | Builds the whole `source_path` you configured when installing the plugin, resolved through the engine. If none is configured, the command **stops and tells you** — it will never silently build the bundled demo instead. |
| A single file | Build only that document. The common case once the source is a folder. |
| A directory | Build **every** `.md`/`.txt` file directly inside it (not recursive). |
| A glob | Build every matching file. |
| A bare file name | Build the configured file of that name, whichever folder the session was opened in. |

The subset only narrows the build. Every span is verified against the configured `source_path`, so a
file outside it would have every relationship rejected; the engine checks each file against the
configured source, and the command stops before launching anything for one it does not know. To build from
somewhere else, change `source_path` (see the README's configuration reference) and restart Claude
Code.

A name with spaces can go in quotes or not: a trailing whole number is read as the wave size and the
rest as the path, so `/burgess:kg-build research/Notas de campo.md 4` works. Quote a name that itself ends in
a number (`"research/capítulo 3"`), or that number is read as the wave size.

Spans are verified per file: an edge attributed to the wrong source file is rejected. Sections are
split at each file's **dominant heading level** — usually `##`, but a file whose only `##` is its
title and which carries several `###` subsections is split at `###` instead, so it never collapses
into one blob. Headings inside code blocks never count, and a file with no heading is built as one
section. The text before a file's first heading is a section too when it says something (0.42.0); a
title, a date and a byline are not. Through 0.41.2 that text was never read: neither a build nor a
verification saw it, and nothing told you. If your graph is older, the next `/burgess:kg-build` reads
it in each file that has some. An idea that was rejected before then stays rejected:
`/burgess:kg-ground --reexamine <id>` judges it again.

### `wave_size` — what the number does

How many section-extractor subagents run **concurrently** per wave. One section is always one
subagent (that isolation is what makes spans checkable rather than remembered); `wave_size` only
controls how many of those run at once.

- Precedence: explicit `wave_size` > the `extract_wave_size` plugin option > `6`.
- The value is clamped to **1–10**. Unset, non-numeric or `< 1` falls back to `6`; `> 10` clamps to `10`.
- Lower it (`1`–`2`) if you are rate-limited or want to watch the build step by step. Raise it
  (`8`–`10`) for a long document you want built quickly.

A lone number is the wave size for the whole source (`/burgess:kg-build 4`); before 0.5.0 it was read as a
subset that named no file. To change it for every build, set the `extract_wave_size` option instead.

### Examples

They assume your configured `source_path` is the folder `research/`.

Build all of it:

```text
/burgess:kg-build
```

Build one document:

```text
/burgess:kg-build research/theory-of-change.md
```

Build a matching set of its documents:

```text
/burgess:kg-build "research/chapter-*.md"
```

Build one document with a small wave, to watch it land section by section:

```text
/burgess:kg-build research/theory-of-change.md 2
```

Build one document whose name holds spaces:

```text
/burgess:kg-build research/Notas de campo.md
```

Build all of it at maximum parallelism:

```text
/burgess:kg-build 10
```

Write the leads the last `/burgess:kg-ground` recorded, then judge them:

```text
/burgess:kg-build --leads
/burgess:kg-ground
```

### Reading the report

The build starts by telling you what it is about to build: the files, the number of sections, and the
wave size and where it came from (your argument, the option, or the default). A section that already
holds extracted relationships, from an earlier or interrupted build, is skipped, so running the same
command again resumes it.

The build reports **dispositions** summed across every section:

| Disposition | Meaning |
| --- | --- |
| `ACCEPTED` | Written to the canon as `unverified`. |
| `DEMOTED` | The payload tried to assert a verdict or claim human authorship; the claim was stripped and the item written anyway. |
| `QUARANTINED` | A node or edge type your pack doesn't declare: not an error, but a pack-coverage gap (extend `pack/pack.yaml`). Or a claim the graph already holds with a verdict, which a build never changes. |
| `REJECTED` | No supporting span, or a span not found in the named source (fabrication), or a truncated/invalid payload. |

A `REJECTED` reason of `no-supporting-span` or `span-not-in-source` is a *semantic* error and is not
retryable; `truncated-payload` or `schema-invalid` is a *transport* error and is.

---

<a id="kg-ground"></a>
## `/burgess:kg-ground`

```
/burgess:kg-ground [--reexamine] [query-or-node-filter]
/burgess:kg-ground --rejudge <edge-ids>
/burgess:kg-ground --rejudge before=<YYYY-MM-DD> [all]
```

**What it does.** Drains the grounding queue — and this is the **only command in Burgess that can
mark anything trusted.** It re-reads each unverified claim's cited span against your real source,
rejects claims that are "true" only because they are vague (the generality confound), then turns an
adversarial grounder loose on the graph's hubs to construct the strongest counter-arguments it can.

What survives becomes `grounded`. What fails becomes **permanent negative memory** — never pruned,
never re-proposed, surfaced forever in the falsification counters.

**It runs no shell commands.** The engine plans the pass (`kg_ground_plan`): the queue, split into
batches, one grounder per batch, several at once (the `extract_wave_size` option). After any pins and
proposals, the claims the extractor marked weak go first, so a pass you stop early has judged them. Each grounder
fetches the evidence for its items itself (`kg_ground_item`): the claim, whether its quoted text is
still in your source, and the paragraph around it. A proposal has no quoted text, so its grounder gets the
passages where both of its ends are discussed instead, and, when no section discusses the two together,
that fact itself. A proposed or pinned node has no quoted text either, so since 0.20.2 its grounder gets the
sections of your sources that share the most of its words, rare words counting more. Before that it got no
source text at all, and could only search the passages other claims already cited. It judges the node on its whole
text; through 0.38.11 it was shown the first 600 characters, with nothing to say there were more. Through 0.6.1
the orchestrator pulled the whole queue at once, and on a large graph read it back with scripts, which in auto
mode stopped on permission prompts.

**A claim whose sentence you edited is judged again** (0.27.0). When you rewrite or delete the sentence a claim
quotes, the next pass gives that claim to a grounder with the paragraphs of the file as they read now. If the
new text still states the claim, the grounder grounds it on the new passage, and the claim cites that passage
from then on; the old one stays in its notes. If nothing states it any more, the claim becomes `obsolete`: it
leaves the graph's structure without counting as a refutation, and comes back to be judged if you restore the
sentence or a build reads new text of that file about it. A claim whose file is no longer among your sources
(moved, renamed, or a different notes folder) is not judged at all: the pass names the file instead, because
that looks the same as every sentence of the file deleted. A claim that names no file at all is told apart
(0.38.32), with its id and what to add to its note; since 0.38.32 the engine records the file itself. Through 0.26.0 a grounded claim kept resting on the
deleted sentence, and an unverified one was rejected, which barred it for good.

**A pinned idea that no source supports waits.** The grounder leaves it unverified rather than rejecting it,
and records that, so later passes leave it out until you add or edit a source (0.20.1). Naming it as the focus
asks for a fresh look.

**`--reexamine` judges rejected proposed nodes again.** With `--reexamine`, the pass also queues the
rejected proposed nodes the focus names, all of them with no focus, and judges them against the sections of
your sources (0.20.2). A node rejected before 0.20.2 was judged without them. For example,
`/burgess:kg-ground --reexamine cliche` judges the rejected clichés again. To judge one alone, ask for it by its id,
such as `/burgess:kg-ground --reexamine cliche-plate-tectonics-o2`: through 0.42.2 that brought its siblings too. When a node's support turns up only in
a search its grounder ran, a second grounder confirms it or rejects the node again, in the same pass.

**`--rejudge` judges grounded claims again** (0.31.0). Every verdict is given under the rules of its day, and
the rules change: since 0.29.5 a passage that only reports another work's finding supports nothing, and since
0.29.6 what a cited result shows waits for that work. Through 0.30.0 a grounded claim was judged again only when its
sentence left its file. `/burgess:kg-ground --rejudge` followed by edge ids has those claims judged again;
`--rejudge before=2026-11-29` has the claims grounded before that day judged again, 20 of them (the same 20 for the
same day) unless you add `all`. A claim a person grounded, or whose sentence left its file, is skipped, and the
command says why. Its grounder sees it without the reasons given for its earlier verdict, and grounds it again,
rejects it, or, when today's rules leave it waiting for a source, takes its grounding back, so that it waits like a
new claim instead of being rejected for good. A rejection or a taken-back grounding waits for a second grounder in
the same pass, which confirms it or grounds the claim again.

**`--rejudge` judges a rejected claim again too, when you name it** (0.32.0). A rejection is given under the rules of
its day as well: since 0.29.7 the reason a text gives for its own hypothesis grounds it, and since 0.31.1 an attack
does not have to refute. Name a rejected claim by its edge id and the pass judges it again; a date never takes one,
since a rejection is the graph's memory of what does not hold. Its grounder sees it without the reasons of the
rejection and without the lead it gave, and grounds it or rejects it again. A grounding waits for a second grounder,
which confirms it (the claim is live again) or rejects it (the rejection stands). A rejection is never turned back
into a claim waiting for a source. A refuted claim is not judged again this way, nor a rejected one into a node
that was itself rejected, nor one whose sentence lies only in sources your project does not accept.

**A rejected claim can be grounded on a sentence you wrote after the rejection** (0.33.0). A rejection judges the
sentence the claim was extracted from. If you then write, elsewhere in the same file, the sentence that does state
it (a caveat next to the figure it is about, say), the grounder judging the claim again sees the paragraphs your file
gained since the rejection, whether the claim comes back because the file changed or because you named it with
`--rejudge`. When one of them states the claim, its grounding waits for a second grounder, and once confirmed the
claim cites that sentence instead of the old one, which stays in its notes. A sentence added right after the claim's
own, or one in another file, is judged as before. Since 0.38.32 a claim also comes back when a build reads it stated
in such a sentence, however few words the two share, and its grounder is shown that passage first.

A proposed node comes in one batch with the proposals that touch it, such as a compression with its star,
so one grounder judges them together. Once a proposed node is rejected, no proposal into it is grounded.
On 2026-11-15 two grounders running in parallel rejected a compression and grounded an edge into it in the
same second.

**Each hub is attacked once.** The adversarial grounder marks every counter-argument it writes with
the hub it attacks, and the next pass moves on to the next hubs down the list. When it finds nothing to
write against a hub, it records the attack and the question that would settle the hub, and that record
counts as the mark. A hub comes back once it gains a newly grounded claim, or when you name it as the
focus. Through 0.7.0 every pass attacked the same hubs again and left new unverified counter-arguments
behind, so the queue never emptied. Through 0.9.0 an attack that found nothing left no mark, so the plan
offered that hub to every later pass.

**The report lists leads.** When a claim is rejected because its quoted text states another relation (a
precondition filed as evidence is an `enables` claim), or relates a broader or narrower concept than one
of its nodes, the grounder records the claim the text does state on the rejected one. `/burgess:kg-build --leads`
writes those claims, and the next `/burgess:kg-ground` judges them. Through 0.8.1 nothing could write them:
`/burgess:kg-build` skips every section that already has claims.

**The grounders start without your notes.** Since 0.13.4 both grounders start without your CLAUDE.md files
and without Claude Code's memory index, which a subagent gets by default. A verdict rests on the claim's
source text and the grounder's contract, which carries the rules you have settled. A session that saves
its findings in memory would otherwise hand the next verdict what earlier passes or an eval thought of
the same claim.

Run it after every `/burgess:kg-build`, `/burgess:kg-generate` and `/burgess:kg-perturb`.

### Arguments

| Argument | Required | Accepted values | Default |
| --- | --- | --- | --- |
| `query-or-node-filter` | No | Free text — a topic or node name | the whole backlog |
| `--rejudge` | No | Edge ids (grounded, or rejected since 0.32.0), or `before=<YYYY-MM-DD>` with an optional `all` (0.31.0) | nothing is judged again |

### `query-or-node-filter` — what it does

| Form | Purpose |
| --- | --- |
| *(omitted)* | Drain the entire queue: every `unverified` relationship, and every `unverified` *proposed* node (a `/burgess:kg-diverge` pin or a generated idea), then attack the hubs. The nodes `/burgess:kg-build` extracts are not queued: the claims about them are their relationships. |
| A topic or node name | Focus the pass on that area of the graph, and use it to pick which hubs to attack. Useful when the backlog is large and you care about one region, or when you want a second adversarial pass over a concept you don't trust. |
| One or more full ids, as the reports write them | Judge those items alone: an idea, a relationship, or the claims of a concept (0.42.3). An id of one word, such as `compression`, is read as a topic. |

The filter is an **ordering and scoping** device only. It never changes the evidence bar: verdict
logic is identical for filtered and unfiltered items.

### Examples

Drain the whole queue:

```text
/burgess:kg-ground
```

Ground only the claims and hubs around one concept:

```text
/burgess:kg-ground betweenness
```

Re-attack a concept you suspect is a vague hub earning spurious centrality:

```text
/burgess:kg-ground compression
```

Ground the fresh output of a generation pass:

```text
/burgess:kg-generate
/burgess:kg-ground
```

Judge two grounded claims again under today's rules:

```text
/burgess:kg-ground --rejudge e_cold-water__decreases__resting-heart-rate e_quiet-room__grounds__careful-verdicts
```

Judge a rejected claim again (0.32.0), on its sentence or, since 0.33.0, on one your file gained after the
rejection:

```text
/burgess:kg-ground --rejudge e_night-shift__grounds__slower-reactions
```

Judge again a sample of the claims grounded before a release, then all of them if several changed:

```text
/burgess:kg-ground --rejudge before=2026-11-29
/burgess:kg-ground --rejudge before=2026-11-29 all
```

### What the verdicts mean

| Verdict | Meaning |
| --- | --- |
| `grounded` | The span verifies verbatim against the source **and** the relation is specific and falsifiable. |
| `rejected` | No supporting span, the span is not in the source, the span states another relation or relates a broader or narrower concept than one of the nodes, or the claim is "true" only because it is vague. Recoverable — add sources and it can be reconsidered. |
| `failed` | Actively **falsified** by a counter-argument. Permanent. |

Two advisories may surface, both strictly read-only — neither ever changes a verdict on its own:

- **Stale verdicts.** A grounded claim whose stored span no longer appears in the source, because you
  edited the source after it was judged. The claim is re-verified against the current text.
- **Re-examinable verdicts.** A `failed`/`rejected` claim that was judged against a source set which
  has since **changed**. Evidence is non-monotonic; these come back up for a second look, but only a
  deliberate re-grounding can change them. A claim that quotes a span comes back only when the document
  its span comes from changes (0.14.4): adding a document, or editing another one, cannot change what that
  span states. Through 0.14.3 adding one document to the field corpus brought back all 62 negative verdicts.
  Since 0.22.4 a claim comes back only when a paragraph of the new or edited document shares some of its
  words (three since 0.24.5, two before; words, not spellings), and the pass sends the rejected ones to the
  grounders, with those passages; the next verdict settles
  each one, even when it keeps the rejection. Until then a
  re-check that kept a rejection left the claim on the list for every later pass.
  Since 0.38.11 a rejected proposed edge waits while a node it joins is rejected, refuted or obsolete: it could
  only be rejected again. The pass says how many wait, and they come back once that node stands.

Materialized `/burgess:kg-diverge` pins are grounded **first** — a purely ordering preference, since you
selected them by hand. A pin is a *node*, and routinely has no incident edge; it is still fully
groundable as a node. And because a pin is a genuinely novel idea, finding no span for it in your
current source is the **expected** outcome, not a failure: it is left `unverified`, waiting in the
lane, rather than spending a rejection on it.

If a grounder finds that two nodes may be the same concept, the report ends with exactly one question,
in the language of the report: whether to merge them, with the reply to type. Nothing waits for it, and
the two stay separate unless you say to merge them. When they have different types, it also asks which one stays.

**A verdict you change by hand does not stay** (told since 0.38.34). You can edit a node's label or text in
`canon/`, but only `/burgess:kg-ground` sets a verdict (`epistemic_state`). When a session opens, Burgess undoes
what no pass recorded: a verdict you wrote becomes `unverified`, and a `rejected` or `failed` claim gets its state
back. The next Burgess command you run shows one line, in English, with the claims, what their files said and what
they say now. To question a verdict, have the claim judged again: `/burgess:kg-ground --rejudge <its id>` takes a
grounded or a rejected claim. A grounded claim you set back to `unverified` does stay so, and the next pass judges it.

The record of the verdicts is `.kg-ground-audit.jsonl`, in the project's folder, which git ignores. **If you
copy a graph to another folder or computer, copy that file too.** Without it Burgess knows none of the verdicts and sets
them all back to `unverified` when a session opens there. If that happened, copy the file and `canon/` again from the
original, and open a new session.

---

<a id="kg-generate"></a>
## `/burgess:kg-sources`

```
/burgess:kg-sources [add <url-or-path> | find [focus] [n] | list | set <name> key=value ... | policy [key=value ...]]
```

**What it does.** Brings **outside evidence** into grounding (0.21.0). Every verdict is otherwise judged against
your configured sources, your own notes, so `grounded` means "my notes say it". `add` registers a web page or a
local file as an external source: the engine copies it into the project's `evidence/` folder with an
**epistemic level** you confirm. From then on a grounder can support an unverified item, and the adversarial
grounder can refute a claim, with a verbatim passage from that copy. The ideas waiting for new sources come back
to the next `/burgess:kg-ground` on their own when the copy's level is one the project accepts and the copy was
found for them or shares their words (0.24.0).

`find` (0.24.0) suggests the sources: for the ideas a grounder found no support for, scout subagents search the
scholarly catalogue OpenAlex and the web, the engine reads each candidate page itself, and you get up to three
candidates per idea, each with a proposed level, whether its passage supports or contradicts the idea, and the
passage verbatim. You pick the ones to register, and each goes through `add` as usual. Only the search words leave
your machine; OpenAlex without a key allows about 100 searches a day per network.

**The level measures the filter a text passed before it was published, never whether a claim is true.** The
grounder still judges only whether a passage says what a claim says; the level only bounds what may be used.

| Level | Filter | Examples |
| --- | --- | --- |
| 1 reviewed | peer review | systematic reviews and meta-analyses, journal or conference papers with review |
| 2 institutional | a body answers for it, with a published method | official statistics, reports of public bodies, standards (RFC, ISO, W3C), official documentation, university textbooks |
| 3 editorial | an editor checks and corrects | press with corrections, news agencies, edited popular science, fact-checkers, technical books |
| 4 author or community | the author's reputation, or moderation after publication | preprints, code, changelogs, postmortems, specialist and engineering blogs, talks, Wikipedia, forums |
| 5 unfiltered | none, or made to sell, persuade or rank | social posts without sources, promotional content, SEO or generated-text farms, texts with no author or date |

Each source also has a **role** (`primary`: the origin of the fact; `secondary`: analyses and cites primaries;
`tertiary`: summarizes without the origin) and optional **marks** (`interest`, `corrected`, `retracted`,
`superseded`). The rules:

- A source accredits what it was in a position to know. Level 5 is an object of study only: it supports and
  refutes nothing. A retracted or superseded source supports and refutes nothing either.
- **Your notes have a level too** (0.22.0): 4 by default, a text by an author nobody reviewed, unless you set
  another per file. The same rules hold for every source: a lower level cannot fail a claim a higher one
  supports, so a reviewed paper can fail a claim only your notes make, and a clash the level does not settle
  stays a visible dispute. The level vetoes; it never decides.
- **The project decides the level it requires** (`policy`): the worst level that may still support or refute. 4,
  the default, accepts everything but unfiltered sources. 1 accepts only peer-reviewed ones: your notes then
  propose claims, and each claim is verified only on a passage from a level-1 source, or waits for one. A claim
  is never rejected because its only support is below the required level.
- A registered source is **evidence, not content**: it is not extracted into the graph unless you add it with
  `build`. With `build_from_notes=no`, the graph is built from such sources alone.
- **Each project can have its own notes** (0.23.0, `policy notes_path=`). The plugin's `source_path` is one value
  for every project, because Claude Code keeps a plugin's options per user and ignores a project's settings for
  them. `notes_path` names a folder, file or glob inside the project, `none` gives it no notes, and `default`
  goes back to `source_path`. A path outside the project is refused, so a repository you clone cannot point
  Burgess at your other files.
- **If you move or rename the project's folder**, and its notes were the ones `source_path` names, name them again
  from the new place: `policy notes_path=.` when they lie in the project's own folder. A build then reads only what the
  graph was not built from yet, which may be nothing, and no verdict changes. A path that leaves out one of those notes
  leaves its claims without their file: nothing judges them until the path covers it again.

### Arguments

| Argument | Required | Accepted values | Default |
| --- | --- | --- | --- |
| action | No | `add` · `find` · `list` · `set` · `policy` | `list` |
| `add` target | With `add` | one `http(s)://` URL, or one path to a `.md`, `.txt` or `.html` file | — |
| `find` focus and number | No | words naming the ideas to look for, or their full ids, then how many this run (1–20) | every waiting idea, 6 per run |
| `set` fields | With `set` | a source's name (`ext-….md`) or one of your notes' file names, then `level=`, `role=`, `marks=`, `note=`, and for a registered source `published=`, `derives_from=`, `title=`, `build=` | — |
| `policy` fields | No | `required=` (1–4), `notes=` (1–5), `build_from_notes=` (yes/no), `notes_path=` (a path inside the project, `none` or `default`); nothing shows the policy | — |

### Examples

Register a paper's page. Claude shows a preview, proposes a level and a role with a reason, and waits for you
to confirm before anything is written:

```text
/burgess:kg-sources add https://example.org/papers/agent-scaffolding
```

Register a PDF you converted to Markdown (PDF itself is refused, because a lossy transcript would make a
"verbatim" passage a guess):

```text
/burgess:kg-sources add C:/Users/me/Downloads/survey.md
```

Look for sources for six of the ideas waiting for one, or only for those about a topic. Claude shows the
candidates and asks which numbers to register:

```text
/burgess:kg-sources find
/burgess:kg-sources find compresión 3
```

See every source, and what your grounded claims rest on (your notes, external sources by level, or citations
the engine cannot check):

```text
/burgess:kg-sources list
```

A source turned out to be retracted:

```text
/burgess:kg-sources set ext-agent-scaffolding-1a2b3c4d.md marks=retracted
```

Your synthesis cites reviewed papers, but nobody reviewed the synthesis itself. Keep it at level 4, or say what
it is:

```text
/burgess:kg-sources set "Síntesis - Fábricas de software.md" level=4 note="my synthesis of the papers"
```

Rely only on peer-reviewed sources in this project. Your notes keep proposing claims; `/burgess:kg-ground` then
verifies each one on a level-1 passage, or leaves it waiting for one:

```text
/burgess:kg-sources policy required=1
```

Build a graph from level-1 sources alone: switch the notes off, add each paper with `build`, then build:

```text
/burgess:kg-sources policy required=1 build_from_notes=no
/burgess:kg-sources add https://example.org/papers/agent-scaffolding
/burgess:kg-build
```

Give this project its own notes, in its `notas/` folder, instead of the plugin's `source_path`:

```text
/burgess:kg-sources policy notes_path=notas
```

### Notes and honest limits

- **The engine makes the copy.** It fetches the page itself, with a generic User-Agent that says nothing about
  you. Claude never copies a page through WebFetch, which returns a model's answer about the page rather than
  the page. Some sites refuse automated requests, and some pages need JavaScript: save the page's text as a
  `.md` file and add that file.
- **A page saved from IEEE Xplore gives the abstract.** That site writes the article into the page after it loads, so
  the saved file does not hold it. Burgess registers the title and the abstract it does hold, and says so: such a
  source can verify only what the abstract states.
- **The copy is checked.** Each copy's record keeps its sha256. A copy you edit by hand is left out and
  reported by `list`: register the source again instead.
- **This version does not search.** You name the sources. A search for sources that could support or refute
  your unverified items is planned next.
- **Verdicts already given keep their state** when you change a source's record or the policy; `list` names the
  claims whose support is no longer usable, so you can have them judged again.

---

## `/burgess:kg-generate`

```
/burgess:kg-generate [mechanism-set] [k]
```

**What it does.** Turns the graph from a verification machine into an idea-generation machine. Seven
deterministic structural mechanisms read the graph's own shape and propose new claims: pairs that
should be connected, concepts that should exist, patterns that should transplant. The language layer
then phrases each proposal as one falsifiable sentence.

Everything lands in the **hypothesized lane** (`provenance=hypothesized`, `epistemic_state=unverified`,
**no span**) — visibly separate from grounded content, never presented as fact. Generation never
filters. `/burgess:kg-ground` is the filter, applied afterwards.

### Arguments

| Argument | Required | Accepted values | Default |
| --- | --- | --- | --- |
| `mechanism-set` | No | `default` · `all` · a single mechanism name | `default` |
| `k` | No | Integer — candidates to return | `10` |

### `mechanism-set` — what each option does

| Value | Runs | Purpose |
| --- | --- | --- |
| `default` | `bridge`, `seed`, `compression` | The three highest-yield mechanisms. What you want most of the time. |
| `all` | All seven | Widest sweep. Use on a mature graph, or when `default` returns nothing. |
| *a single name* | Just that one | When you know the shape of idea you are hunting for. |

The seven mechanisms, and what each one hunts:

| Mechanism | In `default`? | What it proposes |
| --- | --- | --- |
| `bridge` | Yes | Connections between two strong-but-separate hubs in different communities — the shortcut the graph lacked. |
| `seed` | Yes | Pairs that are **abnormally connectable for their distance** — the positive residual, not the raw product. |
| `compression` | Yes | New **nodes**, not edges: a concept that a dense cluster collapses into, but only when it genuinely saves description length and the cluster isn't vague. |
| `regroup` | `all` only | Re-partitions the graph at a different resolution and surfaces pairs that were invisible as bridges under the old partition. |
| `transplant` | `all` only | Imports a hub's reorganizing pattern into the community with the most capacity to absorb it, and names the hidden commitments that transfer with it. |
| `ensemble` | `all` only | Cross-construction bridges. Needs a second construction — that is what [`/burgess:kg-perturb`](#burgesskg-perturb) is for. Without one it degrades to `regroup` and says so. |
| `periphery` | `all` only | Sources candidates from the graph's **low-degree** nodes — the periphery every hub-seeking mechanism ignores. |

### `k` — what the number does

How many ranked candidates to return. Raise it when a mechanism surfaces nothing, or when you want a
wider slate to pin from. A whole number is read as `k` on its own, so `/burgess:kg-generate 20` asks the
default set for twenty candidates.

### Examples

The default three mechanisms, ten candidates:

```text
/burgess:kg-generate
```

All seven mechanisms:

```text
/burgess:kg-generate all
```

All seven, twenty-five candidates — a wide sweep of a mature graph:

```text
/burgess:kg-generate all 25
```

Only look for new concepts that a dense cluster should collapse into:

```text
/burgess:kg-generate compression
```

Hunt specifically in the neglected periphery, fifteen candidates:

```text
/burgess:kg-generate periphery 15
```

Then filter — always:

```text
/burgess:kg-ground
```

### The advisory DPP ordering

When your pack sets `divergence: {dpp: true}`, the **same** candidate set comes back reordered by
determinantal-point-process diversity, labelled with niche bins, semantic novelty and distance from
the graph's grounded "center". It is presentation only: same candidates, same scores, and grounding
downstream is **bit-identical** with the flag on or off. It is shipped **off** by default because
whether it actually lifts ideation was measured blind — see [`fusion/EXPERIMENT.md`](fusion/EXPERIMENT.md).

If `/burgess:kg-generate` reports `count == 0`, the structure surfaced nothing for those mechanisms. Try
`all`, a larger `k`, or `/burgess:kg-perturb`. A small graph is the usual cause.

### Ground before you generate again

Proposals nobody has judged yet count as graph structure. So a second `/burgess:kg-generate` before
`/burgess:kg-ground` ranks its candidates partly on the first one's proposals. The command says so, with the
count, before it writes anything. It still generates.

On the field graph of 2026-11-14, one generation's 33 proposals made their hub a bridge of ten communities.
The next run, replayed, would have bridged that hub to ten more nodes and seeded pairs whose only link was an
unjudged compression.

### One node, two slots

A `bridge` or `regroup` slate gives no node more than two of its places. Both rank a pair by the sum of its
two ends' strengths, which lets the strongest node pair with every other strong node first. On the field
graph of 2026-11-14, all ten bridges hung off one node. With the gate off, a node's strength is also weighted
by its specificity, so a generic hub no longer wins on its number of links alone.

### A compression is proposed once

Compression offers nothing an earlier generation proposed. It skips a cluster that a live compression was
already proposed over, most of the cluster's members having been asked about already, and a cluster whose
compression already exists under its id, grounded, rejected or not yet judged. A cluster that grew well
beyond an old compression can still be compressed. The command says what it left out. On the field graph of 2026-11-15, all four compression candidates
were of these kinds: two would have compressed a compression grounded the day before, and two came back under
the ids of the two rejected that day.

### No shell

The command records each run in the absorption ledger through the engine, so it runs no shell command and
never asks you to approve one. Through 0.16.1 that step was a script the session ran itself. It wrote outside
the project, so it asked every time, and on 2026-11-15 the run waited nine hours for the answer.

---

<a id="kg-perturb"></a>
## `/burgess:kg-perturb`

```
/burgess:kg-perturb [second_source_or_graph_json]
```

**What it does.** Every other generator is *endo*: it elaborates the graph using the graph's own
structure, so it can only ever surface what the current construction already implies. `/burgess:kg-perturb`
is the *exo* move. It builds a **second, independent construction** of the same territory, then
cross-generates against it — surfacing bridges that exist in one construction's structure but not the
other's. Precisely the connections your graph's own dynamics would resist.

This is the only mechanism in Burgess that **attacks coverage** rather than elaborating within it.

Like `/burgess:kg-generate`, everything it emits is `hypothesized`/`unverified`, and `/burgess:kg-ground` is the filter.
The second construction is built **in-session**, through the same span-verified write boundary — no
API key and no extra dependencies required.

### Arguments

| Argument | Required | Accepted values | Default |
| --- | --- | --- | --- |
| `second_source_or_graph_json` | No | A path to a second source document, **or** a path to a pre-built `.json` graph | perturb in place |

### The argument's three modes

The engine classifies the argument by its extension (`kg_perturb_plan`, 0.28.0; through 0.27.0 a shell command
did, which `permissions.blockReadsOutsideWorkingDirectories` stops on a question to you). A relative path is your
project's, and a path that names no file stops the command before anything is built. There are exactly three
behaviours:

| You pass | Mode | What happens |
| --- | --- | --- |
| A path ending in `.json` | `graph` | Cross-generates directly against that pre-built `graph.json`. The escape hatch when you already have a second construction on disk. |
| Any other path | `source` | An extractor builds that document into a **separately named alternate canon** under `.kg/constructions/<slug>/`, spans verified against *that* source. Your primary graph is untouched. Then cross-generation runs against it. |
| *(omitted)* | `degrade` | No second construction. The `ensemble` mechanism degrades to `regroup` — a re-partition of your existing graph. Still useful, but internal: it does not attack coverage. |

If your session is interrupted once the second construction is built, the step that crosses it still finds it in the
next one, and says when it was written (0.38.32). Through 0.38.31 that step deleted it.

The `source` mode is the real one. Reach for a document that covers the same territory from a
different angle — a rival paper, a critic's essay, your own earlier draft.

### Examples

Perturb in place (degrades to a re-partition, and says so):

```text
/burgess:kg-perturb
```

Build a second construction from a rival account of the same territory:

```text
/burgess:kg-perturb papers/opposing-view.md
```

Cross against a graph you built earlier:

```text
/burgess:kg-perturb .kg-data/derived/graph.json
```

Then filter the imported bridges:

```text
/burgess:kg-ground
```

### The honest caveat

A second construction does **not** eliminate your blind spot. It **relocates** it. You trade your
construction's blind spots for a different set — and the bridges that survive *both* are the ones
worth grounding. The command states this every time it runs, and so should you when you report its
results.

`/burgess:kg-perturb` verifies that nothing leaked into your primary graph. Before the build and after it, it
reads the node and edge counts and a hash of every note in the canon (`kg_metrics(digest=true)`, its
`canon_digest`). Counts alone could miss a leak: the second reading writes your graph's own ids, so a write
that lost its routing would rewrite your nodes rather than add to them. If either moved, the command stops
and tells you rather than going on.

The report also says how the second reading's edges fared: how many your graph already has, how many join
a pair your graph joins another way, which ones repeat a known failure, how many could not be compared, and
how many are new. When nothing is new, it says why.

---

<a id="kg-query"></a>
## `/burgess:kg-query`

```
/burgess:kg-query <question>
```

**What it does.** Answers your question **from the graph**, not from Claude's prior knowledge — and
surfaces the grounding state of every claim the answer leans on. Read-only: it cannot change the
graph, set a verdict, or invent an edge.

### Arguments

| Argument | Required | Accepted values | Default |
| --- | --- | --- | --- |
| `question` | **Yes** | Free text — the whole string is your question | — |

There are no options. The question can be factual ("what attacks the generality confound?"),
structural ("what connects compression and memory of failures?"), or open-ended ("what does this
graph actually know?").

### Examples

A factual question:

```text
/burgess:kg-query What grounds a compression?
```

A structural question — the answer will walk the graph:

```text
/burgess:kg-query What connects betweenness to the memory of failures?
```

A question about trust, not content:

```text
/burgess:kg-query Which claims about bridges are still unverified?
```

An open-ended orientation question:

```text
/burgess:kg-query What is this graph confident about, and where is it weakest?
```

> **Bound on structural chains.** When a question makes the command trace an associative chain between
> concepts, it walks **grounded edges only** and relates **at most 32 concepts per call**. The search costs
> one traversal per pair, so it is quadratic in that count; beyond the cap the engine refuses outright
> (`too many nodes: N (max 32)`) rather than stalling. A question that needs more concepts than that is
> really several narrower questions.

### Reading the answer

Every cited claim carries its axes inline:

```text
compression --grounds--> claim  [span-present / grounded]
  "A compression that survives specific attack is said to..."
```

The bracket is always `[<provenance> / <epistemic_state>]`, and a quoted span is a **literal
substring** of your source, never a paraphrase.

Three things the answer will always do:

1. **Lead with `grounded` claims.** Anything `unverified` is flagged as a *candidate, not a fact*.
   Hypothesized proposals appear only under an explicit "Hypotheses (unverified proposals)" heading,
   never mixed into the grounded answer.
2. **Report the falsification counters**, even when they are zero. A non-zero count means the graph
   remembers claims it refuted.
3. **Label the structural-bridge advisory as a heuristic.** Degree is the honest proxy for
   importance; specificity-weighted betweenness stays gated until validated. A vague node sits on
   many paths for empty reasons — the advisory is confounded by exactly the failure mode the graph
   exists to catch.

If the graph doesn't contain the answer, the command says so and points at what *is* there. It will
not fill the gap from memory.

---

<a id="kg-view"></a>
## `/burgess:kg-view`

```
/burgess:kg-view [html|report|all]
```

**What it does.** Renders two disposable, human-facing artifacts so you can *eyeball* the graph and
its grounding state. Read-only — it never writes the canon, never sets a verdict, never copies a span.
Both files are regenerable: treat them as a view, not a source of truth.

### Arguments

| Argument | Required | Accepted values | Default |
| --- | --- | --- | --- |
| `kind` | No | `html` · `report` · `all` | `all` |

### `kind` — what each option renders

| Value | Renders | Use it when |
| --- | --- | --- |
| `html` | `graph.html` only | You want to explore the graph visually. |
| `report` | `GRAPH_REPORT.md` only | You want numbers you can paste, diff, or commit. |
| `all` *(default)* | Both | Normal use. |

### Examples

Render both artifacts:

```text
/burgess:kg-view
```

Just the interactive visualization:

```text
/burgess:kg-view html
```

Just the Markdown report — handy after a grounding pass, to diff the counts:

```text
/burgess:kg-view report
```

### What the artifacts show

**`graph.html`** is a self-contained, fully offline force-directed visualization. Open it in any
browser; it needs no network and no dependencies. The three orthogonal axes are on
**independent visual channels** — never collapsed into one "confidence" color:

| Axis | Channel | Encoding |
| --- | --- | --- |
| `epistemic_state` | Edge line | solid green = grounded · dashed grey = unverified · dotted blue = an unverified proposal (provenance hypothesized) · **red = failed/rejected** · brown double line = obsolete (its passage left its file) |
| `epistemic_state` | Node badge | a dot at the node's upper right: green = grounded · red = rejected/failed · brown = obsolete · none = unverified |
| `authored_by` | Node border | deterministic · agent · human |
| `provenance` | Node fill opacity | span-present (opaque) · inferred (mid) · hypothesized (faint) |

Node **size is degree** — the honest advisory. The gold **bridge highlight** is gate-aware: it uses
specificity-weighted betweenness only when that metric has earned promotion, otherwise the
structural-bridge advisory. Size is never the bridge metric, so the generality confound is never
smuggled into it.

Failed and rejected edges are **drawn but exert no force** in the layout, and a legend checkbox
hides them. A refuted relation must never spring its endpoints together and fake a connection the
graph already rejected. An obsolete edge exerts none either, and has a checkbox of its own. Hovering
a node shows its state, provenance, authorship and degree.

**`GRAPH_REPORT.md`** carries the headline counts (straight from the engine, so they cannot drift),
the nodes by state (the unverified ones by provenance, since unverified is not pending: a concept a build wrote is never queued, a proposal is), the legend of the HTML's channels, per-community breakdowns across the three axes, the never-pruned falsification memory, the stale
verdicts (spans your source no longer contains), and per-source-file edge counts.

---

<a id="kg-eval"></a>
## `/burgess:kg-eval`

```
/burgess:kg-eval [graph.json]
```

**What it does.** Measures how good the extraction actually was, and how reliable the grounding
signal actually is. It runs two stages and appends the numbers to `.kg/PROGRESS.md` in your project.

**It measures; it never gates.** No metric here blocks the flow. In a development checkout, a stage
that falls short of its target auto-iterates — refine the pack and the extractor prompt, re-extract,
re-measure, up to three passes — then records the **best** result and proceeds. An installed plugin
never edits itself or rebuilds your graph: it records the refinements the numbers point to, each
checked against the current plugin first, because your graph keeps edges from every earlier build.

| Stage | Measures | Target |
| --- | --- | --- |
| **4** — extraction precision | An annotator labels a deterministic sample of edges against your source. Reports precision, astrology rate (fabricated + vague), span-support rate, and per-relation precision, then splits the sample by who wrote each edge (an extraction, a lead pass, an adversarial pass) and by the verdict grounding gave it. | precision `>= 0.70` |
| **7** — agreement + specificity | Two **independent** annotator passes over the same sample → Krippendorff's α. Then the specificity bridge-metric gate verdict. | α `>= 0.67` |

### Arguments

| Argument | Required | Accepted values | Default |
| --- | --- | --- | --- |
| `graph.json` | No | A path to a derived `graph.json` | the current derived graph |

### `graph.json` — what it does

| Form | Purpose |
| --- | --- |
| *(omitted)* | Grades the graph you have now: the engine's derived `graph.json`, re-projected for this project first. If the graph is empty, run `/burgess:kg-build` first. |
| A path | Grades a specific projection. Use it to compare a graph before and after a pack change, or to grade an archived build. |

### Examples

Grade the current graph:

```text
/burgess:kg-eval
```

Grade a specific projection — for instance, an archived build you want to compare against:

```text
/burgess:kg-eval snapshots/graph-before-pack-v2.json
```

### Reading the numbers

- **precision** = correct / labeled. The headline.
- **astrology rate** = (fabricated + vague) / labeled. Your grounding risk, measured rather than assumed.
- **span-support rate** = the fraction of claims with a real verbatim span. Reported alongside
  precision so that a high precision built on unverifiable spans is **visible**.
- **per-relation precision** shows which relations the extractor confuses — that is a pack problem,
  fixable in `pack/pack.yaml`.
- **Krippendorff's α ≥ 0.67** means the grounding signal is treated as reliable. Below that, it stays
  advisory.
- **specificity gate `on`** means specificity-weighted betweenness separates real bridges from vague
  high-traffic nodes, and may be promoted out of advisory. Otherwise degree remains the honest proxy.

Annotators can label a CSV but hold no graph-write tools: they **cannot** forge a verdict into the
canon. Precision is measured *about* the graph, never written *into* it.

**It runs no shell commands** (0.28.0). The engine runs every step (`kg_eval`): it draws the sample, fills the
sheets from the annotators' labels, scores them and writes the log entry. Each run gets a folder under
`.kg/eval/` holding the sheets, the labels, the results, a copy of the documents the annotators read and a copy of
the plugin's contract, which the session reads before it recommends a refinement. Through 0.27.0 these steps were
shell commands that started the plugin's Python from the plugin's folder. If your settings turn on
`permissions.blockReadsOutsideWorkingDirectories`, Claude Code asks you before every such command, and in auto
mode it cannot answer for you; the same setting blocks reading files outside your project, where the source can
live. An end-to-end run on 2026-11-25 measured nothing for that reason.

Since 0.13.2 the annotators also start without your CLAUDE.md files and without Claude Code's memory index,
which a subagent gets by default. A note about an earlier eval could tell them how its coders labelled an edge.

---

<a id="kg-experiment"></a>
## `/burgess:kg-experiment`

```
/burgess:kg-experiment [--judge] [prompts_path]
```

**What it does.** Runs the one experiment that justifies the whole pipeline: a **blind** multi-arm
test over a fixed set of ideation prompts, in conditions that differ *only* in what context the
idea-generator is given. The generator never knows which arm it is in. Scoring is deterministic.

The headline question (0.12.0):

> Given the same source and the same budget, do the `graph` arm's ideas score higher **grounded novelty**
> than flat retrieval's (`rag`), prompt by prompt? Grounded novelty is how far an idea leaves the source's
> wording, times how much of its key-term weight the source still holds, so inventing things does not pay.

`control` is compared the same way in a second verdict. The method is pre-declared in
[`docs/fusion/EXPERIMENT.md`](fusion/EXPERIMENT.md).

The verdicts are appended to `.kg/PROGRESS.md` in your project and the command returns — **win or lose**. A
"did NOT clearly beat" or a "not measured" result is a legitimate, logged outcome: negative information about
the pipeline itself, not an error.

### Arguments

| Argument | Required | Accepted values | Default |
| --- | --- | --- | --- |
| `--judge` | No | The word `--judge`, anywhere in the line | Off: no judge runs |
| `prompts_path` | No | A path to a JSON array or newline-delimited file of prompts | 12 prompts drafted from your graph |

### `prompts_path` — what it does

| Form | Purpose |
| --- | --- |
| *(omitted)* | On the demo corpus, uses the 12 built-in ideation prompts. On any other source, drafts 12 from your graph's own concepts, in the corpus's language, and shows them before it goes on. |
| A path | Uses your own prompts — one per line, or a JSON array. |

Either way the prompts are saved as `.kg/experiment/prompts-<run>.json`; pass that file to repeat a run on
the same prompts.

### Examples

Run with the 12 default prompts:

```text
/burgess:kg-experiment
```

Run against your own prompt set:

```text
/burgess:kg-experiment experiments/my-prompts.txt
```

Same, from a JSON array:

```text
/burgess:kg-experiment experiments/prompts.json
```

Repeat a run on its saved prompts, with blind judges (about 0.8 million tokens more for 12 prompts):

```text
/burgess:kg-experiment --judge .kg/experiment/prompts-<run>.json
```

### The arms

| Arm | Context given to the generator |
| --- | --- |
| `control` | The prompt alone. No source, no graph. |
| `graph` | The prompt + a context pack drawn from the **grounded** graph. |
| `graph+generate` | The graph pack **plus** the hypothesized slate (one `kg_generate` call), clearly marked unverified. Tests whether *generating* lifts ideation beyond grounded context alone. |
| `graph+generate+dpp` | The same slate as `graph+generate`, in advisory-DPP order with its geometry labels. The candidate set is **identical** — this arm measures whether the *presentation* lifts ideation. |
| `rag` | The prompt + the source passages a naive flat retrieval finds (BM25 over the source's paragraphs, picked by the engine), the same on every run of the same prompts. The honest strawman. |
| `lightrag` *(opt-in)* | The prompt answered by a real, published **GraphRAG** baseline (LightRAG) over the same corpus. A stronger strawman than flat `rag`. |

### The optional `lightrag` arm

Off by default, and entirely add-only: when it is not enabled, the experiment runs its other arms
unchanged and emits no error. To enable it, **all three** must hold:

1. Install the optional dependency: `pip install lightrag-hku` (or `pip install -e ".[lightrag]"`).
2. Opt in: `KG_LIGHTRAG=1`. (Optional tuning: `KG_LIGHTRAG_QUERY_MODE`, default `mix`.)
3. Provide `OPENAI_API_KEY` — LightRAG's default backend is OpenAI, so **this arm makes network and
   paid API calls.** That cost is the price of the stronger baseline, and it is why the arm is opt-in.

This arm is the one step of the command that runs a shell command, and Claude Code may ask you to approve it: it
sends your whole source to OpenAI with your key, so that approval is kept on purpose (0.28.0).

### Reading the scores

| Column | Meaning |
| --- | --- |
| `novelty` | `1 − trigram overlap with the source` — how far the ideas travel from the source's wording. |
| `support` | The share of a sentence's key-term weight (IDF over the source's paragraphs) held by terms the source contains, averaged. Terms are compared by stem, so a verb form the source does not use is not an invention; a term the source lacks weighs the most. |
| `grounded_novelty` | `novelty × support`, per idea. **The verdicts compare this one**, prompt by prompt. |
| `diversity` | Distinct trigrams / total trigrams pooled across the arm's outputs. Reported, not in a verdict. |
| `utility` | Density of English reasoning markers (`because`, `if`, `therefore`, `bridge`, `connect`). Reported, not in a verdict. |
| `unsupported_rate` | The share of judged sentences with support below 0.5. Reported, not in a verdict. |

An arm beats another when its grounded novelty is higher in enough prompts for a one-sided sign test at
5 %: 10 of 12. Ties within 0.005 count against it. Below five prompts, nothing can be decided.

The pairs:
- **graph vs rag:** the headline;
- **graph vs control;**
- **graph+generate vs graph:** does the hypothesized slate add to grounded context;
- **graph+generate+dpp vs graph+generate:** does the DPP presentation help;
- **graph vs lightrag:** when that arm ran.

The command surfaces these caveats when they apply:
- **No recorded failures.** If your graph has **zero** of them, the `graph` arm looks artificially clean.
  Run `/burgess:kg-ground` with the adversarial grounder before trusting a `graph`-wins verdict.
- **Support could not be checked, or failed its check.** `rag` writes from source passages and `control`
  from nothing, so `rag`'s support must exceed `control`'s by 0.10. When it does not, support measures
  nothing on your source, and every verdict reads "not measured".
- **Utility measures nothing.** Its markers are English words, so on a corpus in another language it is 0
  for every arm.

Through 0.11.x the headline asked whether `graph` beat `control` on novelty. Novelty is distance from a
source the control arm never sees, so on three field runs the graph arm could not have won it.

The subagent that writes the ideas has no shell (since 0.11.8), and since 0.28.0 neither has the command, but for
the optional LightRAG arm: the engine runs its steps (`kg_experiment`), from the run's start and the rag passages
to the scoring and the log entry, which it writes from the saved scores.

It answers every arm in one context, so its blindness is procedural. Since 0.13.1 it writes two drafts on the
way: the control answers before its first graph call, and the graph-based arms before it reads any rag
passage. The engine's score step checks two things: that the drafts came in that order, and that the final
file carries them unchanged. The log records the result as **Evaluator order**.

Since 0.13.2 the evaluator and the judges start without your CLAUDE.md files and without Claude Code's memory
index, which a subagent gets by default. A session that saves each run's results in its memory would otherwise
tell the next run's blind agents what the last one found.

Since 0.29.9 two more things keep runs apart. A run's start clears the paths the evaluator writes: the evaluator
can overwrite a file only after reading it, so the answers an earlier run left there would have reached it. A copy
of each stays under its run's name. And each graph answer draws only on what its own prompt's call returned, the
rule the rag arm always had: in a field run (2026-11-30) the evaluator reused another prompt's items in a few
answers, which gave the graph arm more context than the 2000 tokens each arm gets per prompt.

### The blind judge (`--judge`, 0.13.0)

The lexical score cannot tell a good idea from a bad one, only how it uses the source's words. With `--judge`,
one fresh `kg-judge` subagent per prompt reads that prompt's ideas the way a careful reader would.

**What a judge sees.**
- Every arm's idea, plus two controls the command writes: a **decoy**, whose central support is invented, and
  a **positive control**, whose facts are real and come from at least two documents. The engine checks both
  before any judge runs.
- Each item labelled A, B, …, in a seeded order that rotates per prompt, with its own passages from the source.
  The labels' meaning stays out of the judges' reach.
- Nothing about the study. A judge's prompt does not say how the ideas were written or that controls exist
  (0.13.2; 0.13.0's said both).

**What a judge scores.**
- **grounded:** its claims hold in its evidence;
- **useful:** it is specific enough to test or apply.

It ranks the items, and never scores novelty. Evidence retrieved for an idea's own words cannot show that the
idea restates the source in other words, so a novelty score could reward an idea for its phrasing alone
([`EXPERIMENT.md`](fusion/EXPERIMENT.md), "novelty and paraphrase").

**Checks and verdicts.** Every run checks the judge itself:
- **V1:** the decoy must be the least grounded item;
- **V3:** the positive control must score 4 or more;
- V1 and V3 must each hold in 10 of 12 prompts;
- **V2:** the arms must out-score the decoys on grounded by 1.0.

If any check fails, the judge's verdicts read "not measured". Otherwise its graph vs rag verdict, decided on
the rankings by the same sign test, becomes the headline, and the lexical verdicts follow as a second reading.
The judge's score is saved as `.kg/experiment/judge_score-<run>.json`, and its packets and verdicts stay in
`.kg/experiment/judge-<run>/`.

**Cost.** Each judge reads a packet of about 35,000–40,000 tokens and ends with 60,000–80,000 tokens of context.
For 12 prompts that is about 0.8 million new tokens, plus about 1.3 million read back from the prompt cache,
measured on two field runs. That cost is why the judge is opt-in.

---

## One concept under two names

**Notes in two languages do not join by themselves.** Burgess names each concept as its note writes it, in that note's
language. So a graph built from a Spanish note and an English one holds «Evals diseñadas para provocar engaño» and
«Tasks deliberately selected to elicit dishonest behavior» as two concepts, each with its own claims. The same happens
with an acronym («RL» and «aprendizaje por refuerzo») and with a synonym. A question about one of them misses what the graph
holds under the other.

**`/burgess:kg-build` looks for these pairs and asks you** (since 0.41.0). When it has written new concepts, a subagent
compares them with the whole graph. The report ends with the pairs it found, numbered, and a question. A build that
writes no new concept has nothing to compare, and its report gives you the sentence below (since 0.41.1). A pair you
leave apart is not offered again, because a later build looks only at its own new concepts.

**To review concepts that were already in the graph, ask in plain words** (no slash; in a session opened in the
project), for example once after updating from an earlier version:

```text
Busca conceptos repetidos en el grafo de Burgess de este proyecto.
```

In English:

```text
Find repeated concepts in this project's Burgess graph.
```

It takes one or two minutes and costs about half a dollar or less. This review offers again the pairs you left apart
before, since it looks at every concept.

**Read each pair before you answer: the reader can be wrong, and it does not find them all.** In seven test graphs
with 2,179 concepts, two blind judges found 70 pairs that are one concept. Of them, 67 are two names in one language, 2
are translations and 1 is an acronym. On builds of those same notes, the reader offered 75 pairs: both judges agreed
with 66, and at least one with 74. It found about six of every ten pairs, and fewer in a review of a whole large graph.
A general concept and a particular case of it look alike, and must stay apart.

**Then say which ones to merge.** For each pair, one concept is left, with the claims of both:

- «Fusiona 1, 4 y 7» merges those three and leaves the rest as they are.
- «Fusiona 1, pero quédate con falsa-complecion» says which of the two names stays.
- **When the two have different types**, the question shows the one it proposes, and «Fusiona 7» accepts it. To choose the
  other, say so: «Fusiona 7 y deja el tipo operation». Through 0.39.0 two concepts of different types could not be merged
  at all, and 24 of those 70 pairs are like that.

**A merge can lose a verified claim, and Burgess tells you first** (since 0.42.2). It happens in two cases:

- **Both concepts have the same claim, verified for one and rejected for the other.** The rejection stays.
- **A verified claim relates the two concepts to each other.** It is deleted, because they are now one.

The report shows those claims under the pair, and naming the pair accepts the loss. If one appears only when merging,
because of another merge you asked for at the same time, Burgess stops at that pair and asks you. When a verifier had
corrected one concept with the other, the report says so: that pair is best left apart.

A claim that stayed rejected gets another look: the next `/burgess:kg-ground` judges it again with the passage of the
verified one. Through 0.42.1 a merge did not say what it lost.

**A rejected idea does not merge with a concept** (since 0.42.4). Burgess keeps every rejection, so that it does not
propose the same idea again, and that merge would delete it. It tells you why the idea was rejected and how to have it
judged again: `/burgess:kg-ground --reexamine <id>`. If it is verified this time, you can merge the two. Two rejected
ideas do merge, and the one that stays keeps both reasons. Through 0.42.3 the rejection disappeared without a word.

**The concept that stays remembers the other name** (since 0.40.0). Its note in `canon/` lists it under `also_called`.
From then on, a build whose section writes the other name uses that concept instead of creating it again, and a
question asked with either name finds it. You can add a name to that list by hand, or take one out: it is a list in the
note's header, one name per line.

**There is no command to undo a merge, so copy the project's whole folder first if you are unsure.** To go back, close
the sessions you have open in that project and put the copy in its place. Whatever you did after making the copy is lost.

**Do not bring back `canon/` alone.** When a session next opens, Burgess takes the verdicts that came back with the two
concepts for verdicts written by hand, and their claims become `unverified` until `/burgess:kg-ground` judges them again.
The file that tells it otherwise is `.kg-reconcile-state.json`, in the project's folder, which git ignores.

**A project under git needs the copy too.** Each merge is a commit of its own, which git can revert, but git has neither
that file nor the verdicts given since the last commit. If you made no copy, revert the merge: the two concepts come back,
and `/burgess:kg-ground` judges their claims again.

---

## Behind the commands

The ten slash commands are a thin language layer over **50 MCP tools** exposed by the `burgess`
server — the trust boundary where LLM work stops and the deterministic engine begins. Those tools
have **no slash**. Just ask for them in plain words:

```text
Is the Burgess engine running?          → kg_ping
What's in the graph right now?          → kg_status / kg_metrics
Show me the node called "compression"   → get_node
What should I work on next?             → kg_agenda
Rename this node                        → kg_rename
Merge these two nodes                   → kg_merge
```

The full tool surface, the write-boundary contract, and the divergence engine's internals are
documented in [`ARCHITECTURE.md`](ARCHITECTURE.md).

## What none of these commands guarantee

In the spirit of the project, honestly:

- **Grounding guarantees fidelity to your source, never truth about the world.** A grounded claim
  means a verbatim span in *your* document supports it — not that the document is right.
- **Novelty numbers are variety proxies**, not novelty against prior art.
- **The cliché map hedges cliché; it does not guarantee freshness.**
- **The judge is bounded, not infallible.** Bad ideas can still reach you. That is by design: you are
  the selector.
- **The DPP presentation is advisory.** Whether it lifts downstream ideation was measured blind, and
  the shipped default follows that measurement rather than our enthusiasm.
