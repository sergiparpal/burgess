---
name: burgess
description: >-
  Turn a non-self-grounding conceptual document into a grounded, queryable knowledge graph,
  and diverge from any creative brief into a non-cliché slate of ideas. Use this when the
  user wants to build, ground, query, evaluate, or experiment over a knowledge graph
  extracted from prose — anything touching grounding, provenance, spans, falsification,
  bridges/betweenness, the canon-vs-derived split, or "is this claim actually supported by
  the source?" — or wants to brainstorm/ideate/explore an idea space with diversity
  guarantees (/burgess:kg-diverge). Triggers: knowledge graph, grounding, provenance, conceptual
  document, build the graph, ground the graph, query the graph, falsification, span-present,
  brainstorm, ideate, diverse ideas, cliché.
---

# Burgess — operating guide

A conceptual document does not verify itself the way code verifies against a parse tree
(`examples/source.md` §intro). A naive extractor turns such prose into convincing nonsense.
This plugin extracts a graph, then forces every non-trivial edge to earn its place against the
*original text* and against adversarial attack. A deterministic Python engine (`scripts/kg_engine`,
pinned by the ~1000-test suite — the README carries the generated count) does the rule-bound work;
this session and its subagents do the LANGUAGE work and
hand structured JSON back across the MCP boundary. Your job is to orchestrate, not to forge.

## The model: canon vs derived (§1.2)

- **Canon** — the human-editable source of truth. One Markdown file per node at
  `${CLAUDE_PROJECT_DIR}/canon/<node-id>.md` (YAML frontmatter + body; directed edges live in the
  source node's `edges:` block). The canon carries the grounding state.
- **Derived** — a regenerable, *disposable* projection at
  `${CLAUDE_PLUGIN_DATA}/projects/<project>/derived/{graph.json,index.sqlite}`, one per project since
  0.23.0. The derived layer **contains nothing the canon does not**. Never edit it by hand; reproject from
  canon instead.

## The three axes (§1.3) — orthogonal, never collapsed to one scalar

| axis | values |
| --- | --- |
| `provenance` | `span-present` \| `inferred` \| `hypothesized` |
| `authored_by` | `deterministic` (parser, no LLM) \| `agent` (subagent) \| `human` (only via a verdict) |
| `epistemic_state` | `unverified` \| `grounded` \| `rejected` \| `failed` \| `obsolete` |

A high-provenance edge can still be `unverified`; a `grounded` edge can be `inferred`. Do not
collapse the three into one "quality" number.

## The workflow: build → ground → **generate → ground** → query → eval → experiment

Generation is **offensive**; grounding is the **defensive filter** (the inversion, PLAN §1.2): generation
always emits candidates into a separate `hypothesized` lane, and the *same* grounding loop filters them
afterward. The portico moved from the door of imagination to after generation.

1. **`/burgess:kg-build [subset] [wave_size]`** — extract candidate nodes/edges from prose and write them
   through the boundary. `kg_build_plan` plans it (files, sections, coverage, wave size); it orchestrates
   **kg-extractor** (one per section, Sonnet by default, launched in bounded parallel waves of
   `wave_size`), and each extractor fetches its own section with `kg_section` and emits one `kg_write`
   payload. No shell and no file reads, so auto mode never stops it on a prompt. Output edges land
   `unverified`. A built section whose text changed since is read again for what is new (0.26.0: `changed`;
   `--again <file>` reads a file's built sections again, whole, and since 0.34.0 the ones recorded as holding
   no edge). One that only claims written elsewhere quote is read whole as never built (0.38.7:
   `changed.never_built`).
2. **`/burgess:kg-ground [--reexamine] [node_or_query]`** (or **`--rejudge <edge-ids>`** / **`--rejudge before=<date>`**,
   0.31.0: grounded claims judged again under today's rules; a rejected one named by id too, 0.32.0, and grounded on a
   sentence its file gained after the rejection, held for a second grounder, 0.33.0) — adjudicate
   `unverified` **edges AND nodes** (a materialized
   `/burgess:kg-diverge` pin is a hypothesized node — often with no incident edge — groundable via
   `kg_ground(kind="node")`; "no edge → can't ground" is false). **kg-grounder** confirms or
   rejects on the merits and stamps verdicts via `kg_ground`; **kg-adversarial-grounder** tries to
   *falsify* surviving edges, recording counter-edges (`attacked_by`, `confounded_by`,
   `collapses_into`) + `kg_ground(verdict="failed")`. A claim
   rejected as `wrong-relation` or `wrong-node` carries a **lead**, the edge its span does state
   (`kg_ground(..., lead=...)`); **`/burgess:kg-build --leads`** has an extractor write the leads, and the next
   `/burgess:kg-ground` judges them (0.9.0). A claim whose sentence the notes no longer hold is judged again
   (0.27.0, `span_gone`, with the file's text written since it was judged, 0.28.3): grounded on the passage that
   states it now, which moves its span there, or, once its grounder has also searched the file in other words,
   `obsolete` (superseded, not a refutation; it comes back if its sentence does), never rejected.
3. **`/burgess:kg-generate [mechanism] [k]`** — turn the graph into an idea generator. `kg_generate` runs the
   deterministic discovery mechanisms (bridge §2/§4, seed §3, compression §7, regroup §8, transplant §5,
   ensemble §9, periphery §5 — low-degree sources) over the derived graph and emits ranked structural
   candidates, each with an advisory `convergence` count (distinct mechanisms agreeing — a grounding-queue
   ranking prior, never a verdict); **kg-generator** phrases &
   names them; they are written `hypothesized`/`unverified` via the propose lane (`kg_propose`/`kg_operate`).
   **`/burgess:kg-perturb [second]`** builds a second reading of a source and cross-generates against it
   (§9/§15): the edges it wrote that the graph lacks, each with the passage it was read from. Only a passage in
   the graph's own sources can ground one; to make an outside document count, add it to the sources.
   **Generation never gates on a metric** — the next `/burgess:kg-ground` is the filter.
4. **`/burgess:kg-query [question]`** — read the grounded graph: `query_graph`, `get_node`,
   `get_neighbors`, `shortest_path`, `kg_explain_path` (the grounded-only associative chain + advisory `leap`),
   and `kg_context` (budgeted, falsification-aware) for grounded answers with provenance. Hypothesized
   candidates appear in a SEPARATE `hypotheses[]` block, never in the grounded `items[]`.
5. **`/burgess:kg-eval`** — run the deterministic gates in the engine (`kg_eval`): extraction precision
   (gate ≥ 0.70), inter-coder agreement (Krippendorff α ≥ 0.67), and the bridge-metric gate.
   **kg-annotator** labels the sheets from a copy of the source in the run's folder under `.kg/eval/`.
6. **`/burgess:kg-experiment`** — control \| graph \| graph+generate \| graph+generate+dpp \| rag ideation
   comparison, scored in the engine (`kg_experiment`). With `--judge`, blind **kg-judge** subagents also score
   each idea for grounded and useful, never novelty; the engine builds their packets and aggregates the
   verdicts. Only the opt-in LightRAG arm runs a shell step.

## Who does what

| command | subagent(s) | engine surface |
| --- | --- | --- |
| `/burgess:kg-build` | `kg-extractor`; `kg-matcher`, once, after the last wave (0.41.0) | `kg_build_plan`, `kg_section`, `kg_write`, `kg_record_edgeless_section`, `kg_concept_list`, `kg_same_concepts`, `kg_merge` on the user's answer |
| `/burgess:kg-ground` | `kg-grounder`, `kg-adversarial-grounder` | `kg_ground_plan`, `kg_ground_item`, `kg_ground`, `kg_write`, `kg_record_attack`, `kg_rejudge` (`--rejudge`) |
| `/burgess:kg-generate` | `kg-generator` | `kg_generate`, `kg_propose`, `kg_operate`, `kg_absorption`, `kg_record_generation`, `kg_context` |
| `/burgess:kg-perturb` | `kg-extractor` (builds the second construction, key-free), `kg-generator` | `kg_perturb_plan` (the argument's mode and the construction's name), `kg_metrics` (`digest=true`, before and after the build), `kg_section` / `kg_write` (`construction=`), `kg_generate` (ensemble, `second_construction=`; its `ensemble` tally), `kg_propose` (each edge's `passage`) |
| `/burgess:kg-query` | (none; direct reads) | `query_graph`, `get_node`, `get_neighbors`, `shortest_path`, `kg_explain_path`, `kg_context` |
| `/burgess:kg-view` | (none; direct render) | `kg_export` |
| `/burgess:kg-sources` | `kg-scout` under `find` (searches and reads pages through the engine, proposes only) | `kg_source_add` (`preview=true` first), `kg_source_find`, `kg_source_list`, `kg_source_set`, `kg_source_policy`; the scouts use `kg_source_search`, `kg_source_probe`, `kg_source_record_search` and WebSearch |
| `/burgess:kg-eval` | `kg-annotator` | `kg_eval` (`sample`, `score`, `agreement`, `specificity`, `validate_pack`, `log`), `query_graph` |
| `/burgess:kg-experiment` | `kg-evaluator`; `kg-judge` with `--judge` | `kg_experiment` (`start`, `rag`, `score`, `judge_packets`, `judge_score`, `log`), `kg_context`, `kg_generate`, `kg_agenda` |
| `/burgess:kg-diverge` | (none; main agent generates/judges) | `kg_diverge_init`, `kg_diverge_ingest`, `kg_diverge_remember`, `kg_diverge_parents`, `kg_diverge_metrics`, `kg_diverge_recall`, `kg_diverge_materialize`, `kg_diverge_export` |

The MCP server is named `burgess`; tools are namespaced `mcp__plugin_burgess_burgess__<tool>`.
The thirty-four read/write/ground tools (`kg_ping`, `kg_scrub`, `kg_build_plan` — the /burgess:kg-build plan,
`kg_section` — one section, cut and egress-scrubbed for an extractor, `kg_record_edgeless_section` — the mark
an extraction leaves when it writes no edge from its section, `kg_ground_plan` — the /burgess:kg-ground
queue in batches, `kg_ground_item` — one queued item's evidence for a grounder, `kg_record_attack` — the mark an
adversarial attack leaves when it writes no counter-edge, `kg_record_unsupported` — the mark a grounder leaves
on a `[diverge]` pin it judged and found no support for, `kg_rejudge` — the request to have grounded claims
judged again under today's rules, 0.31.0, and rejected ones named by id, 0.32.0, `kg_write`, `kg_ground`, `kg_rename`,
`kg_merge`, `kg_concept_list` and `kg_same_concepts` — the concepts as the `kg-matcher` compares them, and the
pairs it offers as one concept under two names, 0.41.0,
`kg_metrics`, `kg_status`, `query_graph`, `get_node`, `get_neighbors`, `shortest_path`, `kg_explain_path` — the
read-only grounded-only associative chain, `kg_context`, `kg_agenda` — the read-only structural agenda,
`kg_export` — the read-only human-facing render, `kg_source_add` / `kg_source_list` / `kg_source_set` —
the external sources a grounder may cite, each with an epistemic level, 0.21.0, and `kg_source_policy` — the
level a project requires to verify, the notes' own level, whether the notes are built, 0.22.0, and
`kg_source_find` / `kg_source_search` / `kg_source_probe` / `kg_source_record_search` — /burgess:kg-sources find,
0.24.0: the items waiting for a source, the scholarly catalogue searched through the engine, a candidate page read
by the engine, and the scout's web searches and proposals) plus the five **generative-layer** tools (`kg_propose` — the
hypothesized write lane; `kg_generate` — the discovery mechanisms; `kg_operate` — the §8 endo operations;
`kg_absorption` — the §14 absorption window; `kg_record_generation` — the record a /burgess:kg-generate run
leaves in that window's ledger), and the three that run /burgess:kg-eval's, /burgess:kg-experiment's and
/burgess:kg-perturb's own steps (`kg_eval`, `kg_experiment`, `kg_perturb_plan`, 0.28.0: they write only under the
project's `.kg/`, never the canon) make **forty-two** graph tools, and the eight
**divergence-surface** tools (`kg_diverge_init`, `kg_diverge_ingest`, `kg_diverge_remember`,
`kg_diverge_parents`, `kg_diverge_metrics`, `kg_diverge_recall`, `kg_diverge_materialize`,
`kg_diverge_export` — the /burgess:kg-diverge flow: MAP-Elites + k-NN novelty + DPP slates + anti-collapse
monitor over project-local, session-ephemeral state under `.kg/diverge/`, plus the EXPLICIT
pin-materialization door into the hypothesized lane and the end-of-session file of every idea; advisory
ordering only, below the grounding boundary, never a verdict path) make **fifty** tools in total.
These are the ONLY tools — `kg-build`, `kg-generate`, `kg-diverge`, etc. are slash commands.

**When the user asks for repeated concepts** («busca conceptos repetidos en el grafo», "which concepts are the same one
under two names?"), no command runs: launch **one** `burgess:kg-matcher` subagent with the prompt `Compare the whole
graph: no since.`, and wait for it (0.41.0). Show its pairs numbered, with both names, their types, the one that stays,
the type it proposes when they differ, and why. Say that the reader can be wrong and that a merge has no undo, ask which
to merge with the exact reply to type («Fusiona 1 y 3», «Ninguna»), and stop. Then `kg_merge(from_id, into_id,
node_type)` only the pairs the answer names, with the name and the type you showed unless the user says others. A merge can
lose a verified claim, when the other concept holds the same one rejected or when the claim relates the two (0.42.2): show
it under its pair (`would_lose`), and pass `user_accepts_loss: true` only for a loss the user has read. Without it the tool
refuses such a merge and says what it would lose: tell the user and ask. A rejected idea merges only with another
rejected one (0.42.4): on `judged`, say why it was rejected and give the command in `judge_again`, if there is one. Do not
look for the pairs yourself: a reading without the engine's passages was right in 76 of 101.

## Core invariants — non-negotiable, enforced by the boundary

1. **span-present (§1.5).** Every non-deterministic edge MUST carry a `span` that is a *verbatim*
   substring of the source (whitespace/case-normalized). No span → `REJECTED/no-supporting-span`;
   span not in source → `REJECTED/span-not-in-source` (fabrication). **Copy spans exactly from the
   source; never paraphrase.** From `source.md`: an edge `generality → attacked_by → specificity`
   needs `span: "a more specific claim, when it holds, defeats a vaguer one"`. A relation inferred
   across sentences is `inferred`, still with a verbatim span. `kg_write` REJECTS an item claiming
   `hypothesized` (`write-lane-hypothesis`): that lane carries no span and belongs to `kg_propose`.
2. **never-forge-a-verdict (§1.4/§1.8).** A `kg_write` payload may NOT assert a non-`unverified`
   `epistemic_state` (`grounded/rejected/failed` *or* `obsolete`), nor claim `authored_by=human` or
   `deterministic` (the latter would otherwise skip span-present — only the in-process parser is
   deterministic). Such payloads are `DEMOTED` to `unverified`/`agent`. Verdicts come ONLY through
   `kg_ground`. The reconciler re-quarantines any out-of-band verdict edit.
3. **generality confound → degree, not betweenness (§1.6).** A vague node accumulates spurious
   edges and spuriously high betweenness because it touches everything loosely. Plain **degree** is
   the honest MVP advisory (`approximates` importance); **specificity-weighted betweenness** is a
   hypothesis, GATED behind `harness specificity` until validated. Grounders MUST reject edges that
   are "true" only because they are generic or unfalsifiable (verdict reason: `vague`).
4. **memory of failures (§1.7).** `rejected`/`failed` edges are NEGATIVE INFORMATION — never
   pruned, surfaced in `kg_context.falsification_counters.failed_or_rejected_edges`. The
   adversarial grounder *creates* this signal via its counter-edges plus
   `kg_ground(verdict="failed")`. A graph that forgets its mistakes drifts into nonsense.
5. **egress scrub (§1.9).** `mcp__plugin_burgess_burgess__kg_scrub(text)` redacts secrets (always) plus
   PII (per `sensitivity`) with CONSISTENT placeholders (`⟦SECRET:1⟧` etc.) *before* text is handed
   to a subagent; `kg_write` then RESTORES placeholder spans to the ORIGINAL text so the canon
   stores the restored original span. Under `/burgess:kg-build`, `kg_section` applies the same session scrub to
   the section it serves, so the extractor only sees the scrubbed form. On the no-PII demo source it is
   a no-op (0 redactions).

## Boundary dispositions (what `kg_write` returns)

`ACCEPTED` (written, `unverified`) · `DEMOTED` (written, one axis downgraded) ·
`QUARANTINED` (structurally valid but untrusted, e.g. undeclared type) · `REJECTED` (not written).
`retryable=false` for SEMANTIC rejections (no-span, span-not-in-source, vague); `retryable=true`
for TRANSPORT failures (truncation, schema). A `kg_write` payload may set `"complete": true` (it defaults to `true` for a single-shot write); only an explicit `"complete": false` is `REJECTED` as truncated (a streaming producer sets it on a non-final chunk).

## Domain pack

`pack/pack.yaml` declares the vocabulary. Types outside it → `QUARANTINED/undeclared-node-type` (nodes) or
`QUARANTINED/undeclared-edge-type` (edges).
- node types: `compression`, `primitive`, `claim`, `metric`, `operation`, `failure`
- edge types: `grounds`, `attacked_by`, `reconciles_with`, `bridges`, `collapses_into`,
  `confounded_by`, `approximates`, `defends_against`, `projects`, `survives`, `enables`, `increases`,
  `decreases`, `descends_from`

Use only these in extraction. Glossary and per-term specificity seeds live in `pack/pack.yaml` +
`pack/glossary.md`. Validate coverage with `python -m kg_engine.pack validate pack/pack.yaml examples/source.md`.

## References (load on demand)

Keep this guide tight; full detail lives in `references/` and is read only when needed:
- `contract.md` — the canon note frontmatter + `edges:` schema, the full `kg_write` payload
  contract, and the boundary disposition decision table with reason strings,
- `tools.md` — every MCP tool's signature and return shape, plus the deterministic CLI
  cheatsheet (`f4_probe.py`, `kg_engine.pack`, `kg_engine.harness`) and the F4-probe label
  vocabulary (`correct | fabricated | vague | wrong_type`, `span_found: y|n`) with the eval
  gate thresholds,
- `pack-schema.md` — the domain-pack schema (`pack/pack.yaml`), coverage check, and
  specificity seeds,
- `operators.md`, `judge_rubric.md`, `axis_inference.md` — the divergence-side language work:
  variation operators, the validity-only judge rubric, and how to infer descriptor axes from
  a brief (`/burgess:kg-diverge`). `/burgess:kg-diverge` also takes a **reach** dial
  (`conservative|balanced|wild`, default `balanced`) that tempers divergence in *degree* —
  `boldness` band, `feasibility` lean, operator mix — while leaving divergence in *kind* (the
  `mechanism` axis) maximal; coherence is enforced at every reach.

The authoritative data model is the engine source under `scripts/kg_engine` (start at `model.py`
and `boundary.py`). When in doubt about a field or symbol, grep the engine rather than guessing.
