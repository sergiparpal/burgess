---
description: Render the human-facing knowledge-graph artifacts — a self-contained offline graph.html + GRAPH_REPORT.md.
argument-hint: "[html|report|all]"
allowed-tools: mcp__plugin_burgess_burgess__kg_export
---

# /burgess:kg-view — render the human-facing artifacts (R1)

The canon and the derived index are machine surfaces. This command renders two **disposable, human-facing**
artifacts so a person can *eyeball* the graph and its grounding state — without ever changing it.

`/burgess:kg-view` is **read-only**: it projects-if-stale, then consumes only the derived layer and writes only its
two artifacts under the project's own folder in `${CLAUDE_PLUGIN_DATA}` (`projects/<the folder's
name>-<a hash>/derived/`, since 0.23.0). It never writes the canon, never sets a verdict, never
copies a span — it cannot forge anything (§1.4/§1.5/§1.8). Both files are **regenerable**; treat them as a
view, not a source of truth (the canon is the source of truth).

**Once rendered, a view stays current (0.15.0).** The engine re-renders each view this command has rendered on
the first read that projects the canon after a change. Every `/burgess:kg-build` and `/burgess:kg-ground` ends
with such a read. After a plugin update, that read also re-renders a view an older version rendered, so a
new look reaches it without a change to the graph (0.15.1). The file keeps its path, so reloading the page shows the change. After a change made any
other way (a merge, `/burgess:kg-diverge`), the next read that projects does it, or this command. A read never
creates a view: run this command once to create one, and again after deleting one.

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

## Procedure

1. Read the kind from the arguments, `$ARGUMENTS`, trimmed and without quotes: `html`, `report` or `all`,
   and **`all`** when the line is empty. Call `mcp__plugin_burgess_burgess__kg_export(kind=<that kind>)`. It
   returns `{ok, kind, html_path, report_path}`.
2. Report the two artifact paths to the user:
   - **`graph.html`** — a self-contained, fully-offline force-directed viz (open it in any browser; no network,
     no dependencies). The **three orthogonal axes** are on **independent visual channels** — never one
     "confidence" colour:
     - `epistemic_state` → **edge line**: solid green = grounded · dashed grey = unverified · dotted blue = an
       unverified proposal (provenance hypothesized) · **red = failed/rejected** (drawn, never pruned — §1.7;
       but they exert **no force in the layout** and a legend checkbox can hide them, so a refuted relation
       never springs its endpoints together and fakes a connectivity grounding already rejected — matching
       `projector._live_subgraph`, which excludes them from every rank) · brown double line = obsolete (0.37.3:
       superseded, its passage left its file; no force in the layout either, and a checkbox of its own);
     - `epistemic_state` → **node badge** (0.37.3): a dot at the node's upper right in its state's edge colour,
       green = grounded · red = rejected/failed · brown = obsolete · none = unverified. Hovering a node shows its
       state, provenance, authored_by and degree;
     - `authored_by` → **node border**: deterministic · agent · human;
     - `provenance` → **node fill opacity**: span-present (opaque) · inferred (mid) · hypothesized (faint).
       On edges, an `inferred` edge's line is drawn lighter, whatever its state (0.15.1); its colour and dash
       stay the state's.
     - **Node size = degree** (the honest advisory). The **bridge highlight** (gold ring) is gate-aware —
       `spec_betweenness` only when the specificity gate earned promotion, else the structural-bridge advisory
       (§1.6); size is never the bridge metric, so the generality confound is never smuggled into it.
   - **`GRAPH_REPORT.md`** — headline counts (straight from `kg_metrics`, so they can't drift), the nodes by
     state (0.37.3), with the unverified ones by provenance (0.37.4), the legend of the HTML's channels,
     per-community breakdowns by the three axes (single-node communities share one entry), the never-pruned
     **falsification memory**, the R3 **stale verdicts** (spans the source no longer contains), and per-source-file
     edge counts (R4). A list longer than 50 shows the first 50 and says how many more there are.
     If you give the user the nodes' counts, give the unverified ones split as the report does, and say what the
     report's line under them says: unverified is not pending. A hypothesized node is a proposal
     `/burgess:kg-ground` judges, or one waiting for a source; any other unverified node names a concept, which is
     never queued, since what is judged about it are its edges. Through 0.37.3 the report gave one count, and on
     the field «unverified 784» read as 784 items still to judge: 664 were concepts, 120 ideas waiting for a
     source.
3. Do **not** present either artifact as authoritative. They are a regenerable *view* of the canon; if the user
   wants to change the graph, that flows through `/burgess:kg-build` → `/burgess:kg-ground` (verdicts) — never through this view.
4. Tell the user the views now follow the graph: after a later change, reloading the page shows it, with no
   need to run this command again.
