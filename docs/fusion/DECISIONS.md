# Decisions Log

Every kickoff answer, every default applied on timeout, every judgment call. One-line rationale each.

## Kickoff questionnaire (2026-07-02, answered live by user via AskUserQuestion)

- **Q1 Plugin name = `Burgess`** — user selected the recommended option; matches the pre-existing repo/GitHub name. (Burgess Shale: where the Cambrian explosion's forms were preserved — divergence + grounding in one word.)
- **Q2 Command prefix = keep `/kg-*`** — user selected recommended; continuity for donor users.
- **Q3 Divergence command = `/kg-diverge`** — **user's active choice over the recommended `/kg-ideate`.** Applied consistently: command file `commands/kg-diverge.md`; project-local session state under `.kg/diverge/<brief-slug>/`. Wherever FUSION_PLAN.md says `/kg-ideate` or `.kg/ideate/`, read `/kg-diverge` and `.kg/diverge/`.
- **Q4 Dev CLI = yes** — keep `python -m kg_engine.divergence`; zero-cost, aids debugging, lets the divergence selftest run outside MCP.
- **Q5 Materialization = explicit action** — user selected recommended; nothing enters the graph implicitly.
- **Q6 First version = `0.1.0`** — user selected recommended; honest maturity signal.

## Stage 0 judgment calls

- **Deleted stray `FUSION_PLAN.md:Zone.Identifier`** (WSL/NTFS download-zone metadata artifact, 25 bytes, not project content) and gitignored the pattern.
- **Baseline method:** donor suites run on pristine `git archive HEAD` copies inside the session scratchpad — donor trees never executed in (I11). Sproutgraph's `pyproject.toml` already sets `addopts = "-q"`; adding another `-q` yields `-qq` which suppresses the pytest summary line, so the canonical baseline invocation is `uv run --extra dev pytest tests/ -p no:cacheprovider` (single `-q` effective).
- **I11 gate implementation:** cross-platform Python script `scripts/check_donors_clean.py` reading pins from `scripts/donor_pins.json`; installed locally as `.git/hooks/pre-commit` (hook is local-only by git design; the script itself is committed and must be run before every stage commit per protocol §6.4).

## Inventory-driven adaptations (D2: code wins over plan prose)

- **"Hypothesized" is a provenance, not an epistemic state** (model.py:33-50). Everywhere the plan says materialized pins get `epistemic_state: hypothesized`, Burgess implements `provenance: hypothesized, epistemic_state: unverified` — the donor's actual hypothesized lane.
- **No `annotations` field exists on Edge/Node.** The Stage-4 "pinned annotation" rides `Edge.notes` (plus the diverge-session back-reference), per INVENTORY discrepancy 2.
- **D1 uses the harness's own convention** (per D1's escape clause): the vendored experiment harness defines no RNG seeds — its convention is 12 fixed ideation prompts + blind shuffle/de-shuffle by the evaluator. Stage 6 measures arms over that convention; the D1 thresholds (median comparison, win-rate, noise band) apply over the 12 prompts.
- **Materialization front door:** the donor's hypothesized-lane public entry is `kg_propose` (a thin forced-provenance wrapper over `kg_write`, server.py:675). Stage-4 materialization goes through the propose lane — this **is** the "via kg_write exclusively" requirement in donor terms.

## Stage 1 judgment calls

- **"Loads locally in Claude Code" verified deterministically:** `claude plugin validate ./ --strict` (the CLI's own loadability gate) + a real MCP stdio handshake through the plugin's actual launch chain (`node scripts/launch_server.mjs` with the `.mcp.json` env contract): initialize → serverInfo.name=`burgess` → tools/list = 20 tools → `kg_ping` returns name=burgess v0.1.0. An interactive `claude --plugin-dir` session is listed in the final human handoff (it requires the `source_path` userConfig prompt, which is inherently interactive).
- **Vendored donor CI workflow** (`.github/workflows/ci.yml`) — two vendored tests require it (`test_ci_matrix_covers_windows_and_macos`, `test_ci_test_job_sets_up_node`) and it is donor-agnostic. Keeping it preserves baseline parity without test adaptations.
- **Engine pip-package name `kg-engine` kept** (not donor identity — it names the `/kg-*` engine); description + versions updated to Burgess 0.1.0 (validate_plugin enforces plugin.json ↔ `kg_engine.__version__` agreement, which caught the initial miss).
- **uv.lock not committed** — donor convention (gitignored; provisioning locks per machine); Burgess follows it.

## Stage 2 judgment calls

- **Whole-engine port at Stage 2** (all 15 Cambrian modules incl. state/pipeline/selftest, not just the math listed in the stage's task): porting the full package + its 226 tests front-loads the port risk into the stage whose firewall tests exist for exactly that; Stage 3 builds only the command/skill layer on top.
- **Env identity surface renamed like Stage 1's:** `CAMBRIAN_EMBEDDER/HOME/DEBUG/EMBED_API*` → `KG_DIVERGE_*`. Constants untouched (I6/I7, D2).
- **Session semantics (I10):** session boundary = `init-project`'s `session` id. Omitted id ⇒ fresh auto id ⇒ geometry wiped (ephemeral by default); passing the persisted id ⇒ resume. The /kg-diverge command (Stage 3) passes one id per chat session. Durable across sessions: pins, discards, comparisons, axes snapshot, project meta identity, session.json. Ephemeral: archive, candidates, embeddings, mech_embeddings, open_nicher + geometry-coupled meta series (cycles, cos_window, novelty_window, erosion_streak, gap_log).
- **Divergence deps are core deps with lazy guarded imports** (plan Stage 2 task 3): installed by default so /kg-diverge works out of the box; I9 enforced by guarded imports + actionable errors + `test_core_engine_works_with_divergence_deps_blocked` (full write→ground→query round-trip in a process where numpy/sklearn/model2vec imports are blocked).
- **Domain templates live at `pack/domains/`** (pack fragments per plan §3.2/Stage 3); resolver prefers `KG_PACK_PATH/../domains` so wheel installs work, falls back to the repo layout for dev/tests.
- **Divergence engine version = 0.1.0** (`kg_engine.divergence.__version__`) — it is Burgess's component now; lineage recorded here and in ATTRIBUTION.md.

## Stage 4 judgment calls

- **Materializer builds payloads itself** (idea → node with lineage in body) rather than passing arbitrary payloads through — the tool surface cannot be used to inject states/spans; the optional `edges` parameter is the deliberate adversarial surface and transits the full boundary.
- **Cross-session pins can't self-materialize:** a pin from an ended session has no candidate record (I10 wiped it); the tool reports `skipped: no-session-record` with guidance to re-ingest. Alternative (persisting full pin records) rejected: it would recreate a durable idea archive outside the graph, against I10's spirit.
- **"Unified negative memory" concretized without embeddings-as-truth:** the two stores stay one SEMANTIC store with two enforcement points — (a) grounding failures of materialized pins flow back into the brief's discards via the fate-sync (canon reads only); (b) kg_generate consults graph failure memory end-to-end (fixture-proven). Free-text discards that never touched the graph have no graph identity to unify on, by design.
- **Pin priority = documentation-level ordering** (kg-ground.md instructs grounding `[diverge] pinned` items first). kg_agenda cannot see notes (derived schema has no notes column, correctly — I4-adjacent); adding one for ordering was rejected as schema creep. Verdict neutrality is test-enforced either way.

## Stage 5 judgment calls

- **`divergence.dpp` lives in the pack's `divergence:` section** (config-only sections now valid; `dpp` must be boolean), with a per-call `dpp:` override on the kg_generate tool (None → pack default). Shipped default **off**; Stage 6's D1 decides the release default.
- **Hybrid descriptors:** semantic axis = batch k-NN novelty (the batch IS the session archive here — in-memory only, I10); structural axes = community intra/cross, endpoint graph distance (d1..d5/unreachable), grounded-mix of the endpoint neighborhood — all read off the projector's derived graph. Cliché distance (to the top-6 grounded hubs' labels — the graph's center) is a reported advisory field, not an axis, mirroring /kg-diverge's originality semantics.
- **Full ordering via greedy DPP with k=n-1** (select_diverse short-circuits at k≥n) + judge-bounded quality (0.3/[0.7,1.3] — the I6 constants, reused not re-tuned). Above the 200-candidate cap: geometric prefix + donor order for the rest (risk-register fallback).
- **I5 snapshot method:** clocks frozen (model/server/groundaudit `utcnow`), two identical projects, flag off vs on → identical candidate SETS; identical canonical proposals; grounding artifacts compared bit-for-bit (canon tree digest, audit-log bytes, falsification counters). All equal.
- **Perf budget actuals (Stage 5.5):** embed(200 candidates) = **0.008s**, DPP(200) = **0.004s** on CPU with the hash embedder — budget (single-digit seconds each) met with 3 orders of magnitude of headroom; the live model2vec embedder adds one-time model load (~seconds) which the cap + I9 degradation cover.
- **"Flag off and on" suite coverage:** the shipped default (off) governs the whole vendored suite; every on-path is exercised explicitly by tests/fusion/test_generate_geometry.py (snapshot, advisory failure, cap fallback, per-call override).

## Post-release (publishing, on explicit user instruction)

- **Plan Non-Goal 4 (no pushing) was overridden by the user** ("Do these steps yourself") after the local tag existed — push, GitHub Release, marketplace add + install executed by the agent; recorded here because it supersedes the plan's default, not its intent (the human decided).
- **Required-config gating confirmed in production:** the burgess MCP server does not start while the required `source_path` userConfig is unset (the first two headless smokes proved the gate). Set at user scope to `~/.claude/burgess-demo-source.md` (a persistent copy of `examples/source.md`) so the server runs out of the box; per-project reconfiguration via `/plugin configure burgess@sergiparpal` is the intended real-use path.

## Materialized-pin fate: only FALSIFIED folds into the brief's discards (2026-07-05)

- **Decision:** a materialized `/kg-diverge` pin folds into its brief's **permanent** discards only when it is actively **FALSIFIED** (`epistemic_state=failed`); a merely **UNSUPPORTED** pin (`rejected` — no verbatim span in the current source) does **not** fold and stays recoverable in the lane. Concretely, `KGEngine._sync_materialized_fates` now keys the fold on a new, deliberately narrower module constant `server.MATERIALIZED_DISCARD_STATES = {EpistemicState.FAILED}` instead of the global `model.FAILURE_STATES = {REJECTED, FAILED}`.
- **Bug it fixes:** the fold treated `rejected` (the *expected* state of a genuinely novel idea — novelty has no in-source span **by construction**) identically to `failed`, so grounding a novel pin against the original source permanently discarded it *because it was novel* — defeating the "ideas simply wait in the lane until you add sources" promise.
- **Why in the *consequence*, not the *verdict* (the rejected alternative):** refusing the `rejected` verdict at the `kg_ground` door for `[diverge]`-lineage items (a mirror of the existing `hypothesis-needs-support` promotion refusal) would make the *verdict itself* provenance-dependent, fighting the load-bearing verdict-neutrality invariant and its test. Instead the verdict stays honest and identical to any non-pin item's; only the diverge-brief-local, **state-keyed** (never provenance-keyed) discard consequence is narrowed. `test_pin_rejected_verdict_is_provenance_neutral` guards that we did **not** take the rejected path.
- **Blast radius contained:** the global `FAILURE_STATES`/`FAILURE_STATE_VALUES` (projector no-prune, write-boundary durability quarantine, forged-verdict accounting) are untouched, so `/kg-generate` negative memory is unchanged — an unsupported *generate* proposal still goes `rejected → failure memory`. The fate-sync is the only site narrowed, and its idempotency guard still reads `FAILURE_STATE_VALUES` (harmless — it only skips already-stamped ledger entries).
- **Complementary soft change (grounder triage):** `agents/grounder.md` now tells the `kg-grounder` to **leave an unsupported `[diverge]`-lineage hypothesized edge `unverified`** (its already-sanctioned "later pass" fate) rather than stamp `rejected` — framed as *choosing not to verdict* (don't spend a rejection on an item that has no in-source span yet), never bending a verdict. This is a soft guarantee; the fate-sync narrowing (Part A) is the hard backstop that holds even if a `rejected` is stamped anyway.
- **Advisory (Part C):** `kg_diverge_materialize` returns an advisory-only `advisory` string when a source is configured and ≥1 pin materialized, reminding that grounding these pins against the existing source will correctly leave them `unverified` until sources are added. Never a disposition, verdict, or ledger write.
- **Accepted trade-off:** a diverge pin `rejected` specifically for being vague/unfalsifiable (the generality confound, §1.6) also no longer auto-discards, so a similar idea may reappear in a later slate. Preferable to the alternative: the user is the real selector and can discard it in one tap, and the primary risk to guard is *good novel ideas being buried*, not *weak ideas reappearing*.

## Re-examinable-verdicts advisory: a read-only R3-mirror for non-monotonic evidence (2026-07-05)

- **Decision:** add a **read-only** advisory — "re-examinable: the source set changed since this was judged" — that mirrors the existing R3 stale-verdict advisory in the OPPOSITE direction. R3 fires when a `grounded`/`failed` **span-present** edge's stored span **disappears** from the source; this mirror fires when a `failed`/`rejected` item was judged against a source set that has since **grown or changed**, so previously-negative memory may now be supportable. Evidence is non-monotonic; the old negative memory was monotonic. It covers what R3 cannot: **nodes** and **span-less items** (a falsified divergence pin is typically a span-less node). It **never mutates a verdict** and **never re-queues** anything — re-grounding stays an explicit `kg_ground` decision; it only closes the *discovery* gap (the gap was automation, not permission — `kg_ground` already allows `failed → grounded`).
- **Why a state-based sibling of R3, not a re-run of grounding:** cheaply deciding "does the new source *support* this failed idea" would require re-grounding every past failure on every source edit — expensive and contrary to "failures are permanent negative memory." Instead the flag is a coarse, honest signal: the item is in `{failed, rejected}` **and** the source set moved since it was judged. Read-only, self-clearing on re-ground — exactly the R3 contract.
- **Precision without touching the verdict path (the rejected alternative):** a per-verdict "source signature at judgement time" stamped inside `kg_ground` would fire the flag only for items judged against a now-stale corpus — but the natural place to stamp it is *inside the sacred single verdict path*. Rejected as out of scope. Instead the flag reuses the projection-level **source-hash pre-gate** (same as R3) and a **term-overlap noise filter** carries the relevance load: an item is flagged only when its own text shares a non-trivial term with the CHANGED source text (files whose per-file signature moved, tracked in projector meta as `source_file_sigs`). Auto-re-queue and per-verdict source markers are explicitly rejected/out-of-scope.
- **Divergence mirror surfaces, it does not silently un-seal:** the brief's negative memory (I8) is deliberately permanent. On a source change, `failed`-fated ledger entries are **surfaced** as `reexaminable_discards` (in `kg_diverge_init`/`kg_diverge_recall`) and the user gets an **explicit un-seal lever** (`kg_diverge_recall(..., reexamine=[cids])` → drop from discards + clear the fate). Auto-un-sealing is **not** implemented. The un-seal stamps `unsealed_source_sig` on the ledger entry so the very next fate-sync does not immediately re-fold the still-`failed` graph item (which would silently undo the un-seal) — the guard lifts when the source changes again.
- **New state lives only in projector meta and `materialized.json`** (free-form JSON stores): meta keys `reexaminable_verdicts` + `source_file_sigs`; ledger entry keys `fate_source_sig` + `unsealed_source_sig`. **No** model schema field, **no** `kg_ground` marker, **no** grounder-queue change, and R3 / the global `FAILURE_STATES` are untouched (added alongside). Bounded by `_REEXAMINABLE_CAP` (parallel to the stale-verdict cap) so it can never bust the kg_context token budget. Surfaced in `kg_context.advisory.reexaminable_verdicts` and a `## Re-examinable verdicts` GRAPH_REPORT section.

## Tempered divergence: the reach dial is a language-layer directive, never an engine cap (2026-07-08)

- **Decision:** `/kg-diverge` gains a **reach** dial (`conservative|balanced|wild`, default **`balanced`**) that caps divergence in **degree** — the `boldness` band, the operator mix, the `feasibility` lean — but never in **kind**: the `mechanism` axis always spreads maximally, so every slate is still made of genuinely different approaches. Reach is applied by the language layer when it assigns descriptors and chooses operators. **The engine is unchanged**; it still only measures dispersion over whatever candidates the session submits (I5).
- **Bug it fixes:** the briefs skewed extravagant, sometimes absurd or cryptic. Three distinct leaks — unbounded boldness, no buildable-idea guarantee, and no validity test — got three language-layer fixes, not one engine knob.
- **Why not cap in the engine (the rejected alternative):** a `reach` parameter on the archive or the DPP selector would make geometry decide *how bold an idea may be*, i.e. let the embedding space act on the content of a proposal rather than on its dispersion. That is precisely the advisory ceiling I5 exists to hold ("embeddings measure dispersion, never truth"). Keeping reach in the prompt layer means the geometry still sees only what it always saw: a batch of candidates to spread. No engine code changed, so I5's `dpp` on-vs-off snapshot holds untouched — reach adds no new geometry path to snapshot.
- **`feasibility` is a COVERAGE axis, not a filter:** MAP-Elites keeps one elite per feasibility bin, so a bold idea can never **evict** a buildable one. This is a coverage guarantee about the *archive*, not a promise about the final six — the slate is still chosen by DPP over what survives. Shipped as a default on **all three** axis paths (the omit-axes default in `pack.yaml`, the `generic.yaml` template, and the inferred-axes recipe in `axis_inference.md`), with the honest caveat that it is skipped where "buildable" is meaningless (names, taglines).
- **Coherence gate, and why killing a broken idea is free:** the judge rubric adds a one-line "why does the mechanism actually work?" test that separates *bold-but-valid* (keep) from *incoherent* (kill). Killing an incoherent idea deliberately does **not** count against the judge's ~40% over-filtering budget, which is scoped to cutting *valid* ideas for being unusual. Without that carve-out, fear of over-filtering would wave nonsense through as "the variety the engine needs" — trading coherence for a diversity statistic.
- **Accepted trade-off:** `balanced` is a default, so a user who wanted the prior maximal behavior must now say `wild`. Judged worth it — the prior default's failure mode (cryptic, unusable slates) cost more than one extra word. Coherence is enforced at **every** reach: `wild` means further-out, never incoherent.

## Key-free second construction: an alternate canon behind the SAME boundary (2026-07-08)

- **Decision:** `kg_write` and `kg_propose` take an optional `construction=<name>` (plus a companion `source=<path>` so spans verify against the second document). It routes the **same** payload through the **same** `validate_payload` — same dispositions, same verbatim-span rule — into a separately-named alternate canon under `<project>/.kg/constructions/<slug>/`, mirroring the per-name `.kg/diverge/<brief>/` store rule. `kg_generate` gains `second_construction=<name>`, which projects that alternate canon in-session and cross-generates (ensemble, §9).
- **Bug it fixes:** the exo "attack coverage" move needs a *second graph construction* to cross-generate against, and the only builder was the headless backend (`python -m kg_engine.backend extract`) — which requires the `anthropic` SDK **and** `ANTHROPIC_API_KEY`. So `/kg-perturb` was the one command that could not run in a stock install: it silently degraded to an internal `regroup`. Now a `kg-extractor` subagent builds the second construction with **no API key** — the session does the language work, the engine only validates and stores (§2.2).
- **Why reuse the boundary rather than add a lane (the rejected alternatives):** (a) the command's old "in-session alternative" note told the user to point `/kg-build` at a second `KG_PROJECT_DIR` — **impossible**, the running canon is fixed at server startup; it has been replaced with the real flow. (b) A separate, looser write path for constructions would create a second trust surface where spans are not verified. Routing through the identical boundary means a second construction is exactly as span-disciplined as the primary one, and no new forgery surface exists.
- **Session-ephemeral, and it took a High fix to make that true:** the store is rooted under the ephemeral `.kg/`, but `git rev-parse` walks *up* to the parent repo, so `_commit_batch` was `git add`/`commit`-ing `.kg/constructions/<slug>/canon/*.md` into the user's tracked history on any repo without `.kg/` gitignored (review-r10, High). Construction sub-engines now build with commits disabled (`Canon(git_enabled=False)`), and the store is **wiped fresh** on the first materialization each session (and rebuilt when re-pointed at a different second source) — making the "session-ephemeral" contract real instead of silently merging a stale prior build.
- **Blast radius contained:** the primary-canon default path (`construction=None`) is byte-for-byte unchanged. The pre-built `second_graph` path stays as the escape hatch, and the headless backend is kept for out-of-session / CI builds. Pinned in `tests/test_perturb_second_construction.py`.

## Decision Rule D5 retired: there is no upstream left to drift (2026-07-09)

- **Decision:** **D5 — Upstream drift** (FUSION_PLAN.md §14) is **retired**, effective with the removal of the donor repository links. Its ID is kept and struck through at the definition site rather than deleted, so the historical record and the existing citations of it (`BASELINE.md`, `PLAN_STATE.md`, `scripts/donor_pins.json`) still resolve to something that explains itself.
- **Why it is moot, not overridden:** D5 said donors are read at the Stage-0 SHAs, that mid-build upstream commits are ignored, and that "re-syncing is a post-release, human-initiated decision." Both donor repositories have now been unpublished by their author. The rule's premise — an upstream that can gain commits — no longer holds, and the one live clause it left open (the deferred re-sync) has been **foreclosed** rather than exercised. A rule whose trigger can never fire and whose reserved decision can never be taken is spent.
- **What D5 was never doing (and what still holds):** D5 governed *whether to chase upstream*. It never enforced donor **integrity** — that is **I11**, a separate, test-enforced invariant (`scripts/check_donors_clean.py`, installed as a pre-commit hook). I11 is untouched and still green: the pinned sibling checkouts must exist, sit at their pinned SHAs, and have clean working trees at every Burgess commit. Retiring D5 removes an option nobody can take; it removes no guarantee.
- **Consequence for the pins:** the Stage-0 SHAs (`17c4066`, `a2adfa1`) are now permanent by necessity rather than by policy — the local checkouts recorded in `scripts/donor_pins.json` are the only surviving copies of the donor code, and they are the sole referent of the SHAs cited throughout `ATTRIBUTION.md`. `donor_pins.json` therefore cites I11 alone.
- **Rejected alternative — delete D5 outright:** the pre-declared decision rules D1–D5 are a numbered, cited set; deleting one would silently renumber nothing but would strand the citations in `BASELINE.md`, `PLAN_STATE.md` and the pin file, and would erase the fact that chasing upstream was once a live, deliberately deferred option. Striking it through in place keeps the plan readable as the historical contract it is.

> **Amended (2026-07-31).** Cambrian was republished at https://github.com/sergiparpal/cambrian and has resumed development. Three claims above have lapsed; they are annotated rather than rewritten, because the entry records why D5 was retired *then*.
> - **"The rule's premise — an upstream that can gain commits — no longer holds"** is now true of Sproutgraph only. Cambrian's upstream exists again and sits many commits past `a2adfa1`, so the deferred re-sync is once more *possible* — it was never actually foreclosed, only unreachable. **D5 stays retired anyway**, on the narrower and durable ground that it was a build-time rule and the build is finished: re-syncing is ungoverned, not forbidden. The verdict survives; one of its two supports did not.
> - **The I11 description in "What D5 was never doing"** ("must exist, sit at their pinned SHAs, and have clean working trees") is superseded. `scripts/check_donors_clean.py` now asserts only that each pinned SHA remains **reachable** from its donor's `HEAD` — the weaker statement that is still true of a live repository and still protects the historical fact I11 exists for. See the §2.2 annotation in `FUSION_PLAN.md`.
> - **"Permanent by necessity"** applies to Sproutgraph's pin alone. `a2adfa1` is reachable from the public Cambrian repository, so `ATTRIBUTION.md`'s claims are publicly checkable again with `git show a2adfa1`; `17c4066` still resolves only against the local sibling checkout. Both pins remain permanent — now by policy for Cambrian, by necessity for Sproutgraph.

## The single-writer lease hands off FIFO: ordering waiters, never authorizing them (2026-07-30)

- **Decision:** `Canon._acquire_lease_blocking` waits in a **FIFO ticket queue** (`.kg-session-lock.q/`, `LOCK_QUEUE_*` in `canon.py`) instead of every contender polling the lease on its own capped backoff. A waiter takes a ticket stamped with its arrival, and **only the front waiter polls the lease** — which is what lets that poll be short (prompt handoff) without a thundering herd. An uncontended write keeps a fast path that never touches the queue, and `try_acquire_lock` stays strictly non-blocking and unqueued.
- **Bug it fixes:** the contended-wave test flaked on CI with three of ten writers burning the entire `LOCK_ACQUIRE_TIMEOUT` and surfacing the by-design locked-vault error while the other seven drained past them. Instrumenting the wave found the critical section is **~11 ms**, so ten of them is 0.11 s of work — against a 3.29 s wave, i.e. **96% of the wall time asleep with the lease FREE**. Two defects, one cause: handoff cost up to `LOCK_RETRY_MAX` (0.5 s) however brief the write, and nothing ordered the contenders, so a waiter could lose race after race until its budget expired. After the change the same wave drains in **~0.2 s** at the production budget, and still fits in ~4.3 s (7× headroom) under a pathological 100 ms-per-fsync penalty. The Windows hardening below spends some of that margin on ticket heartbeats — the wave is ~16× faster than the 3.29 s baseline rather than the ~25× measured before it — which is the price of the leak backstop, paid in a place that had margin to spare.
- **The first fix was wrong, and measurement is what said so:** the flake was initially read as slow-IO fsyncs eating the budget, and treated by raising the *test's* budget to 120 s. That diagnosis does not survive instrumentation — 11 ms of work cannot consume 30 s, and the wave was idle, not busy. The real fault was starvation. Recorded because the plausible-sounding wrong diagnosis is the one a future reader will reach for again.
- **The line ordering may never cross:** a ticket **never grants the lease** and never bypasses `acquire()`'s O_EXCL/reclaim CAS, which remains the sole serializer (**F16**). A lost, duplicated or forged ticket therefore costs a waiter its place in line and nothing else. That separation is what licenses every method in the queue to degrade silently on an `OSError`, and it is the same shape of rule as the divergence razor (**I5**, geometry orders proposals but never decides truth): here, tickets order waiters but never authorize a writer.
- **Rejected alternatives:** (a) *just raise the budget* — treats the symptom, leaves a wave 96% idle, and a waiter can still be passed over indefinitely; (b) *shorten `LOCK_RETRY_MAX` / add jitter* — cuts the waste but orders nothing, so starvation survives; (c) *make `try_acquire_lock` respect the queue* — it would then fail whenever any writer is waiting, stalling the lazy projector's read path, which is exactly what that non-blocking seam exists to protect; (d) *queue on every acquire* — taxes the overwhelmingly common uncontended write (a build wave funnels through the ONE server process) for a benefit only contention uses.
- **What the queue then cost on Windows:** it went red on `windows-latest` because progress depended on a **delete** — see the addendum to the next entry for the mechanism and the structural lesson. Containing it added `LOCK_QUEUE_TICKET_TTL` (a leaked ticket expires in seconds, not on the lease's TTL), probe throttling, fail-closed ticket reads, and `LOCK_QUEUE_STALL_SECS`, a valve that abandons the queue for the unfair loop if position stops improving. The valve is the load-bearing one: fairness is an optimization and must never make a writer do **worse** than the pre-queue behavior.
- **Accepted trade-offs:** a fresh arrival gets one un-queued fast-path attempt and can therefore barge, but only by landing inside the sub-poll window where the lease is free and the front waiter is between polls — after one miss every writer in a wave is ordered. Ordering is by **wall clock**, so cross-host skew degrades fairness (never correctness). A waiter must keep heartbeating its ticket or lose its place, which is precisely what reclaims a leaked one. And under any queue pathology fairness is surrendered, deliberately, to keep the write.
- **Pinned in:** `tests/test_fix_canon.py` — arrival-order service, stale-ticket reaping, the unavailable-queue degradation, leaked-ticket expiry on the ticket TTL, unreadable tickets respected rather than reaped, a dead-but-undeletable ticket yielding its place, the wedged-queue valve, `probe=False` opening no ticket, `.tmp-*` atomic-write temporaries not counted as waiters, and an uncontended write never creating the queue at all. Each was checked to **fail** with only its own mechanism defeated; one was vacuous on the first attempt (a free lease let the writer take the fast path and never enter the queue) and was rewritten.

## The provision lock stays unordered: its waiters need an outcome, not a turn (2026-07-30)

- **Decision:** the FIFO ticket queue that made `canon.LeaseLock`'s blocking acquire fair is **deliberately not ported** to `kg_engine/dirlock.py` or to bootstrap's `_wait_for_lock`. Provisioning keeps its unordered fixed `POLL_SECS = 2.0` poll. The two locks stay parallel-by-design in their *steal/release* discipline (dirlock's module header) and deliberately divergent in their *wait* discipline.
- **What prompted it:** the contended-wave CI flake fixed in the canon lease made the same question fair game for the installer's lock twin — and the claim that dirlock "has the same unfair-backoff shape" was made in passing and is **wrong**. dirlock has no acquire loop at all: it exposes only the single non-blocking `try_acquire`, and the waiting lives in bootstrap's `_wait_for_lock`, which polls on a *fixed* 2s interval, not exponential backoff. Recorded here so the correction is not re-derived from scratch.
- **Why they are not the same problem:** a canon waiter wants a **turn** — every writer must eventually write, so a writer that keeps losing races exhausts `LOCK_ACQUIRE_TIMEOUT` and fails its write (that is exactly how the flake presented: three of ten writers erroring out while seven drained past them). A provisioning waiter wants an **outcome** — the venv being ready. When the builder finishes, every waiter leaves on the `venv_current` check without ever taking the lock, so losing the mkdir race costs a loser nothing. Ordering waiters who do not need turns buys nothing and delays them.
- **The scale gap points the same way:** the canon critical section is ~11 ms against a handoff that cost up to `LOCK_RETRY_MAX` (0.5 s) — 45× overhead, which is what made the wave 96% idle. The provision critical section is a venv build (seconds to minutes) against a ≤2 s poll. Measured with the real `_wait_for_lock` at 20 concurrent sessions: all 20 exit at **2.02 s** for a ~0 s build and **4.01 s** for a 2 s build, with exactly one build and zero timeouts. The overhead is one poll interval and is **independent of session count** — there is no pile-up to fix.
- **Why not port it anyway (the rejected alternative):** a ticket queue would force waiters to take turns they do not need, making provisioning strictly slower, and would add tickets, heartbeats, stale-reaping and a degradation path to a module whose defining constraint is that it is a **stdlib-only leaf importable by a bare system Python before any venv exists** (dirlock's header). More machinery and more latency in the least recoverable part of the install, to fix a starvation mode that cannot occur there.
- **Also rejected — test readiness before attempting the lock:** it looks like it would spare the waiters that take the free lock only to re-check and release, but `venv_current` spawns the venv interpreter (`_interp_identity`) while `try_acquire` is one `mkdir`. Attempting the cheap thing first is already the right order, and `venv_current`'s own cheap pre-check exists precisely to keep the 2 s poll from re-spawning that interpreter.
- **Pinned in:** `tests/test_bootstrap.py::test_concurrent_provisioners_run_one_build_and_none_starve` — N concurrent provisioners must produce exactly one build and leave no waiter sitting out its deadline. It uses real subprocesses rather than threads because `dirlock._OWNED_TOKENS` is module state, a sharing hazard that cannot exist across the separate processes this lock actually serializes. The test is what keeps "unordered is correct here" a checked claim rather than an assumption.
- **Addendum — the queue then failed on Windows, which settles the question harder than the argument above did (same day):** the ticket queue shipped to the canon lease turned `main` red on the `windows-latest` leg, with the wave test failing exactly as it had before the queue existed. POSIX `unlink` succeeds while a file is still open; Windows raises `ERROR_SHARING_VIOLATION` — the hazard `_replace_lockfile` already existed for — and the FRONT waiter's ticket is the most-read file in the queue, since every waiter behind it opens it to check liveness. So the one `dequeue` most likely to fail was precisely the one that parks everybody, and the ghost then blocked the queue for the ticket's whole TTL. Containing it took a second round (`LOCK_QUEUE_TICKET_TTL`, throttled probes, fail-closed ticket reads, and a stall valve) — and the first attempt at that round still gated the skip on the unlink landing, which made queue *liveness* depend on deletion succeeding: with deletes failing outright, 8 of 10 writes lost their whole budget and failed.
- **What that adds to the decision:** the cost of the queue was not the ~120 lines it looked like — it was acquiring a platform-specific failure class that needed a second fix round, a simulation harness, and five CI samples to believe. That is a defensible price for the canon lease, where starvation was a measured, reproducible flake losing real writes. It is a bad price for `dirlock`, which has no such starvation to fix, and where the blast radius is the **least recoverable part of the install**: a provisioning lock that wedges leaves a user with no engine at all, and `dirlock` cannot even import a helper library to dig itself out. The original reasoning ("waiters need an outcome, not a turn") is unchanged; this is the first hard evidence of what porting it would have *cost*.
- **The structural lesson, and why neither existing lock has this exposure:** both `LeaseLock` and `dirlock` make progress depend on an atomic **rename** — `os.replace(lock, sidelined)` frees the contended path, and every following `rmtree`/`unlink` only cleans the sideline (`ignore_errors=True` throughout `dirlock`), so a delete that never lands leaks an orphan for the age-gated sweep and blocks nobody. The ticket queue inverted that: a ticket's continued **existence** was the blocking signal, so progress depended on a **delete** — the one file operation Windows does not promise. `dirlock`'s single delete on a live path (`try_acquire`'s cleanup after a failed `info` write) fails safe the same way: the lock is left info-less, becomes stealable past `_INFO_GRACE_SECS`, and is reclaimed by `_steal`'s rename. Any future lock work in this repo should keep liveness on the rename side of that line.

## `obsolete` is not live topology — but the falsification counter does not follow (2026-07-31)

- **Decision:** `model.NON_LIVE_STATE_VALUES` (`FAILURE_STATE_VALUES ∪ {obsolete}`) is the **single live-topology vocabulary**, and every surface that decides *what the graph structurally is* reads it: `projector._live_subgraph` (degree/community/betweenness/spec_betweenness), `DerivedReader.shortest_path`, `generate._live_undirected`, `kg_context`'s answer lane, and `kg_agenda`'s detectors plus its edgeless-communities crossing test. `kg_context`'s **falsification counter stays on the narrower `FAILURE_STATES`**. The asymmetry is the decision; the widening is just its consequence.
- **Why the counter must not follow:** the two sets answer different questions. Live topology asks *is this relation still standing?* — a refuted edge and a superseded one are both **not standing**, so neither may confer centrality, carry a path, or answer a query. The falsification counter asks *what did grounding refute?* — and `obsolete` is a **lifecycle transition, not negative information** (§1.7). Folding it in would inflate the falsification record with edges nothing ever attacked, and the counter is the surface a reader trusts to say how hard the graph has been tested. The "consistency" argument for widening it is the trap: consistency of *vocabulary* is not consistency of *meaning*.
- **Bug it fixes:** review-fix L14 / r11 moved three surfaces onto the non-live set and left two behind on the failure-only set, which the full suite passed straight through because each consumer was internally consistent. On one graph that produced `degree(a) = 0`, zero `kg_context` items, and `shortest_path(a, b) → ['a','b']` — a path asserting connectivity every other surface called dead, which is exactly what the L13 fix prevents for `failed`/`rejected` and was never extended when `obsolete` joined. In `kg_agenda` the gap made a node's **detector depend on which non-live state its other edge held**: `rejected`/`failed` fired `hypothesized-only`, `obsolete` dropped the node from the agenda entirely — because `deg` (read from the nodes table, computed *without* the obsolete edge) and the builder's local `live` set disagreed about that one edge.
- **The shape, which is the reusable part:** all of it is *a rule that was single-homed and then extended, with a consumer left behind on the older form*. Single-homing the vocabulary in `model.py` is what makes the next extension mechanical, but it does not by itself find the consumers that re-derived the set locally — those have to be swept. The same shape produced the `_sync_materialized_fates` §1.2 gap (`FileNotFoundError` where every sibling call site had already widened to a broad catch) in the same review.
- **Rejected alternatives:** (a) *widen the counter for symmetry* — see above; it corrupts the meaning of the one number that reports falsification effort; (b) *keep `obsolete` live and drop it only from centrality* — the pre-L14 state, and the reason the surfaces disagreed in the first place: a superseded relation invisible as an answer but still conferring betweenness is an undocumented split; (c) *let each surface own its own filter* — that is precisely the defect, five times over.
- **Pinned in:** `tests/test_review_r12.py` — the vocabulary premise itself (`obsolete` is non-live but **not** a failure state), `shortest_path`, both `kg_agenda` gaps, the crossing test, and `test_falsification_counter_still_counts_failures_only`, which exists so nobody "consistently" widens the exception. Each has a control proving a genuinely live edge still carries a path and still joins communities; the `rejected`/`failed` parametrizations stay green throughout.

> **Addendum (2026-07-31) — the rename side of the line needs a retry to hold.** The structural lesson above
> ("keep liveness on the rename side") is right and unchanged, but it was stated as though a rename always
> lands. On Windows it does not: `dirlock.release` and `_steal` move the live lock **directory** aside while
> every waiting provisioner has `lock/info` open (each poll runs `try_acquire` → `is_stealable` →
> `parse_info`), and Python's `open()` grants no `FILE_SHARE_DELETE`, so the rename raises
> ERROR_SHARING_VIOLATION. `release` read that as "already reclaimed" and returned with the lock still
> present — the leak this addendum records. It surfaced as a `windows-latest` CI flake that passed on rerun.
> The fix is the retry discipline `atomicio._replace_with_retry` and `canon._replace_lockfile` already
> applied and `dirlock` never received; the budget is deliberately shorter (2 s) because giving up here leaks
> a self-healing lock rather than failing a write. **What this does not change:** the reason the ticket queue
> was not ported. That decision rests on provisioning waiters needing an *outcome, not a turn*, and on the
> blast radius of a wedged installer — both untouched. If anything it sharpens the point: even the rename
> path, the one Windows *does* promise, needed hardening to be dependable there.

## A vault comes into being on its first write, never on a session start (2026-11-06)

- **Decision:** nothing Burgess starts on its own (the MCP server at session start, the SessionStart reconcile) may create anything in the project dir. The engine's `Canon` is lazy (`ensure_layout=False`). The layout (`canon/` plus the `.git/info/exclude` patterns) is created by `Canon.ensure_layout()`, called from `acquire_lock` (every canon writer, before the lease file exists) and from `Reconciler.scan` once the sweep has something to persist. "Is there a project here?" means **at least one canon note, or a non-empty audit ledger** (`bootstrap._holds_project`); an empty `canon/` is not a project. A sweep with nothing to reconcile (no note, no audit record, and no baseline, ledger or file cache even after checkpoint recovery) writes nothing at all.
- **Bug it fixes:** Claude Code starts a plugin's MCP server and fires its SessionStart hook in **every** folder a session opens. The eager `Canon()` in `KGEngine.__init__` left an empty `canon/` and the exclude lines everywhere, and the reconcile's guard ("`canon/` is a directory") was therefore true everywhere, so the sweep wrote `.kg-reconcile-state.json` and the `.ckpt` beside them every session. The first trigger defeated the second one's guard. Field report: leftovers in twelve folders, one of them pushed to a remote by a vault's auto-commit.
- **Why `acquire_lock` and not `try_acquire_lock`:** the non-blocking acquire's other caller is the lazy projector on the READ path, including the precontext hook's read-only canon (F37), and a query must never turn a folder into a vault. Every writer reaches `acquire_lock`, the reconciler's correction included (it takes the lease non-blockingly, then writes through `write_one`), and the memo makes every call after the first free.
- **Why the sweep lays out too:** `.git/info/exclude` is per-clone and never cloned. The eager server used to write it at startup for a fresh clone that arrived with notes; now the first sweep writes it, before its state file.
- **Rejected alternatives:** (a) *build the `KGEngine` on the first tool call* (the field report's broader option): `_register` closes over a constructed engine, so this rewrites the tool surface for nothing once construction has no side effects; (b) *delete the leftovers*: they sit in folders Burgess does not own, and counting an empty `canon/` as no project is enough; (c) *keep the "is a directory" guard and rely on the sweep's own check*: every polluted folder would still spawn the engine interpreter every session; (d) *skip the sweep only when the state FILE is absent* (the report's literal wording): a sweep that got past the guard would then rewrite the leftovers' empty state and checkpoint. An empty or unreadable state carries no information (`_load_state`'s fail-open default is the empty form), so it counts as none; (e) *import the predicate from `canon`*: impossible, because the guard runs under the bare system Python and `canon`'s model module needs yaml. The two names and the note rule are mirrored in `bootstrap.py` and pinned against the engine, under the same stdlib-leaf constraint `dirlock` lives with.
- **Accepted trade-offs:** a corrupt state file in a vault with nothing to reconcile is no longer rewritten until a sweep has work to do (F19's test now seeds a note, as its sibling already did). A vault whose notes are all gone but whose audit ledger remains is still swept, and that sweep recreates an empty `canon/`, as the eager server always did. A bare dev launch without `KG_DATA` still puts the data dir at `<project>/.kg-data`.
- **Pinned in:** `tests/test_fix_session_start.py`. Of its 26 tests, 22 fail with the fix reverted; the other four pin what must not change (a real canon is still swept and checkpointed, deleting every note still prunes the baseline, and the excludes still precede the lease file). Each hook test runs the real sweep in a subprocess and requires a clean exit, so a crashed sweep cannot pass for an empty one.

## The launcher waits for a build; it never runs one (2026-11-06)

- **Decision:** `launch_server.mjs` never builds the engine venv in its own process. On a cold or stale venv it asks for a background build (`bootstrap.py --background`, no `--reconcile`), polls for the stamp, and stops polling at `MCP_TIMEOUT` minus a 10 s engine-start reserve (`CONNECT`). Ready by then, the engine starts in the same session; not ready, the launcher exits 1 with a message naming `provision.log` and the way back (reconnect from `/mcp`, or `MCP_TIMEOUT=600000`). The early-failure heal follows the same rule and exits rather than relaunch onto a venv being rewritten. On Windows the background worker gets a windowless console of its own instead of none, and opens its log for atomic appends. The advisory import probes run after the stamp, not before it.
- **Bug it fixes:** the first session after reinstalling 0.4.2 on Windows never got its MCP server. The launcher found no venv and ran `bootstrap.py` in the foreground; Claude Code abandoned the server at 30 s and tore the launcher down. Node's and the `py` launcher's job objects kill their direct children when they close (measured: a `py` child of a killed `node` stopped within 0.1 s, its own child kept running), so `bootstrap.py` died with no chance to clean up: the provision lock stayed held by a dead pid and the venv half-built, while `uv`, a level further down, kept installing into it for 13 s. Before that, the hook's own worker had already lost its build: created with `DETACHED_PROCESS`, it had no console, Windows gave its `uv` a new visible window, and that `uv` ended with `STATUS_CONTROL_C_EXIT`, the code a console program gets when its window is closed or receives Ctrl+C, with none of its output in `provision.log`.
- **Why the window is the budget:** documented Claude Code behavior, checked rather than assumed: `MCP_TIMEOUT` is the only startup-timeout knob (`.mcp.json`'s `timeout` is per tool call), a stdio server that fails to connect is marked failed and only `/mcp` → Reconnect restarts it, and a SessionStart hook has no documented ordering against MCP connects. So nothing a launcher does after the deadline can produce a connection; the only choice is whether the user then sees an explanation or a bare timeout, and whether the build survives. Claude Code passes its environment to the servers it spawns, so a user who raises `MCP_TIMEOUT` raises the launcher's budget with it.
- **Why the probes moved:** the stamp is what every waiter polls, and the probes decide nothing. Measured on that machine with a warm uv cache: `uv sync` 1.0 s, core verify 2.2 s, leidenalg probe 0.2 s, divergence probe 28.5 s (over its 60 s timeout in two other runs). Readiness went from 32–63 s to 3.5 s, and a cold first session went from failing to connecting in 6.0 s. A cold uv cache is still network-bound and can still miss the window; that case now ends in the message, with the build intact.
- **Why two workers write the log, and what that cost:** on a cold start both the hook and the launcher ask for a build; one builds, the other waits on the lock and leaves when the venv is current (the unordered wait recorded above handles any number of them). Windows' C runtime emulates `O_APPEND` with a seek and a write, so two workers lost 11–16 % of 6 000 lines between them; `FILE_APPEND_DATA` without `FILE_WRITE_DATA` makes each write land at the end, children's writes through the inherited handle included (6 000 of 6 000, every run). The second worker also logs the way it usually leaves now: a stanza that stopped at "Target venv" read as a worker that had crashed, and was first diagnosed as one.
- **Rejected alternatives:** (a) *answer `initialize` from Node and proxy the engine afterwards*: the transparent-restart design this launcher's header already defers. It would duplicate the engine's capabilities and protocol negotiation in Node, and it only helps if the client honours `tools/list_changed` for a server that started with no tools, which nothing documented guarantees. (b) *build synchronously in the SessionStart hook*: no documented ordering against the MCP connect, and it would hold every session start for minutes. (c) *keep the foreground build, bounded by the window*: killing a builder mid-install is exactly the defect. (d) *tell users to raise `MCP_TIMEOUT`*: the plugin cannot set it, so it stays an option in the message and the docs, not the fix. (e) *`CREATE_NO_WINDOW` on every child instead of on the worker*: measured to work only if each call site also passes explicit handles, since a child given its own console writes to that console. One flag on the worker covers every child, future ones included. (f) *keep `DETACHED_PROCESS` for isolation*: the new console belongs to the worker alone (`GetConsoleProcessList` lists only the worker), so closing Claude Code's terminal still never reaches it, and `CREATE_NEW_PROCESS_GROUP` still keeps Ctrl+C out.
- **Accepted trade-offs:** a first install with an empty uv cache usually needs one reconnect. A stale venv is not launched while it is rebuilt, so that session fails instead of running on half-swapped packages. Every cold start runs two workers, and the second one costs a 2 s poll. The heal gets what is left of the window instead of five minutes; a heal that needs longer completes in the background for the next connect. A probe that times out now says so instead of reporting the deps unavailable, and it no longer delays anything.
- **Pinned in:** `tests/test_fix_cold_start.py`, which runs the shipped launcher against a fake plugin root (a recording `bootstrap.py`, a recording engine). 15 of the 16 tests that run on Linux fail with the fix reverted; the 16th pins the warm path, which must not change. The Windows-only test repeats the console measurement, and its body was run on the reporting machine: it passes with the shipped flags and fails with `DETACHED_PROCESS` (empty log). The log-append test checks every line across two writers and their children; its failure under the old open is Windows-only and was measured there.

## Commands read `$ARGUMENTS`; plugin options reach them as `${user_config.*}` (2026-11-07)

- **Decision:** no command or skill text uses a numbered argument placeholder. Every command puts `$ARGUMENTS`, the raw typed text, where it needs its arguments, and says how to split it: quoted text is one argument, and each command adds a rule for the cases it can tell apart (`/kg-build`: a trailing whole number is the wave size and the rest is the path; `/kg-generate`: a whole number is `k`; the one-path commands take the whole line). A value a Bash block needs is written into it by the orchestrator, into a named slot (`SRC`, `WAVE_ARG`, `__SECOND__`), never through bash's own positional parameters. `/kg-build` takes the `extract_wave_size` option from its own text, through a `${user_config.extract_wave_size}` placeholder in Step 0b.
- **Bug it fixes:** read from the Claude Code binary and confirmed with real runs (2.1.316; the reporting Windows install's 2.1.319 carries the same code, and its older 2.1.202 counts the same way): `$N` is `$ARGUMENTS[N]`, counted from 0. The commands used `$1`/`$2` for the first and second arguments. On 2.1.316 one argument worked by accident (`$1` stayed unfilled and Claude Code, having filled nothing, appended `ARGUMENTS: <text>`), but with two, as in `/kg-build notes.md 4`, the documented way to set a wave size, every `$1` became `4` and the path disappeared from the prompt. 2.1.202 empties an unfilled `$N` instead and counts that as a substitution, so there even a single argument was erased from the command text. The wave size had a second, independent break. Step 0b read `${2:-${CLAUDE_PLUGIN_OPTION_EXTRACT_WAVE_SIZE:-6}}`, but `${2}` is not a placeholder Claude Code fills, bash's own `$2` is empty in the Bash tool, and Claude Code exports `CLAUDE_PLUGIN_OPTION_*` to hooks and MCP servers only. So the script resolved 6 for every build, whatever the option or the argument said, unless the orchestrator rewrote the line itself. `/kg-perturb`'s `SECOND="$1"` had the same flaw: run as written, it classified every perturbation as `degrade`.
- **Why `$ARGUMENTS` and not 0-based `$0`/`$1`:** the commands were written for a numbering they did not get, and the versions checked do not even agree on an unfilled `$N` (left as typed, or emptied). `$ARGUMENTS` is the one placeholder that means the same thing in all of them.
- **Why the option goes through the text:** `${user_config.KEY}` is documented for skill and agent content (non-sensitive options only), and it is the only channel from an option to a command's Bash. Unset, it stays as written, because the schema's `default` is not applied. In Step 0b that unfilled placeholder sits inside single quotes, is not a number, and resolves to the default like any other invalid value. A Claude Code that does not fill it gives a build 6, which is what every build got before.
- **Rejected alternatives:** (a) *0-based `$0`/`$1`*: see above. (b) *named arguments* (`arguments:` in the frontmatter, filled as `$name`): one more feature whose absence on some version leaves text unfilled, for no gain over `$ARGUMENTS`. (c) *expose the wave size through `kg_status`*: the engine deliberately reads no orchestration knob (`tests/test_manifests.py`), and the build would depend on the MCP server for a number the host already holds. (d) *keep bash `$1`/`$2` and pass them as script arguments*: the Bash tool runs a command string, so there are no script arguments to pass. (e) *a sentinel for `WAVE_ARG` like `/kg-perturb`'s `__SECOND__`*: a forgotten wave size costs speed, while a forgotten second source silently changes the result, so only the second earns a hard stop.
- **Accepted trade-offs:** the split is done by the orchestrator, not by code, so it is specified in each command, and the tests pin the text and the Bash blocks rather than executing the split. For `/kg-build`, a name that itself ends in a number must be quoted, or the number is read as the wave size. The option's value is written into the Bash block verbatim, inside single quotes, so a quote in that value would break the block; it is the user's own setting, and the failure is loud.
- **Pinned in:** `tests/test_fix_command_arguments.py` and the rewritten drift guard in `tests/test_waves.py`.
  - `test_fix_command_arguments.py` holds a model of the substitution, pinned to the five expansions recorded on 2026-11-07, plus static pins on every command and skill text. It also runs Step 0b and `/kg-perturb`'s block as the orchestrator would.
  - The drift guard now feeds the wave size through the two channels the command really has; before, it supplied bash's `$2` and the environment, which the real command never had.
  - Against the 0.4.4 commands, 34 of the 76 new cases fail, and so do all 28 of the drift guard's. The cases that pass pin what was already right: the three commands that only ever read `$ARGUMENTS`, the skill texts, the recorded expansions, one-argument calls, and the default for an unset option.

## Edge endpoints are node ids; the projection resolves the ones that are not (2026-11-07)

- **Decision:** the write boundary stores an edge's `source` and `target` as slugs (`merge_results_into_nodes`). That is the canonical key its node ids, edge ids, owner file and dedup already use. The projector resolves every endpoint that is not a node id but whose slug is one to that id (`Projector._resolve_endpoints`). It does so after the per-note hashes are taken, and without mutating the parsed nodes. `PROJECTION_RULES`, recorded in the index meta, makes an index built under other rules rebuild in full once (`_index_outdated`). `_schema_outdated` stays columns-only, for the contention heal. `kg_rename` and `kg_merge` match endpoints by slug.
- **Bug it fixes:** the first real build on 0.4.5, one 16-section document, left 3 of its 39 edges with label-form endpoints (`Meta RADAR`, `componentes en masa`). The extractor contract says ids, and the boundary keyed each edge on the slug but stored its endpoints as given. The projection then added them as phantom nodes: 80 nodes instead of 75, on a copy of that canon. So `get_neighbors`, degree and bridges missed those edges, `_owner_rank` ranked their natural owner foreign, and rename and merge, matching exactly, would have left them dangling.
- **Why resolve on read as well as normalize on write:** the canon is human-editable, and older canons already hold label-form endpoints. Rewriting the user's notes to heal them would be a migration nobody asked for. Resolution maps an endpoint only to an id with the same slug, so the edge id, which is built from the slugs, cannot change. A well-formed canon comes back as the identical list, and its `graph.json` bytes are unchanged.
- **Why match against EXISTING ids rather than slug on read:** a node stored with a raw id (`id: FEP`, from before node ids were slugged on write) is still the node `fep` names. Blindly slugging endpoints on read would disconnect it.
- **Why a rules version:** the incremental parse rebuilds a stat-unchanged note from its index rows instead of re-reading it, so a fix to how rows are derived never reaches an untouched note. Columns already had this problem, and `_schema_outdated` solves it for them; the rules version is the same full-rebuild trigger for derivation. It stays out of `_schema_outdated` because the contention branch uses that check to decide its in-place heal, which can fix columns but never rows.
- **Rejected alternatives:** (a) *slug endpoints in `Edge.__post_init__`*: every Edge construction would change shape, tests and hand-edited raw ids included, and a raw-id node would lose its edges. (b) *a reconciler migration that rewrites label-form endpoints in the canon*: it writes into the user's notes for a defect the projection can absorb. (c) *resolve at parse time in `node_from_markdown`*: a single note has no view of the other node ids. (d) *reject label-form endpoints at the boundary*: it would lose a span-verified edge over a spelling the engine can normalize.
- **Accepted trade-offs:**
  - Canon files written by 0.4.5 keep their label-form endpoints on disk until a write touches them. Every reader that goes through the projection sees ids. Readers of the raw canon outside the projector still see the labels, except rename and merge.
  - A dangling target, one that no node has the slug of yet, is left as written, exactly as before.
  - The first read after the upgrade rebuilds the index once.
- **Pinned in:** `tests/test_fix_engine_field_report.py`, together with the scrub-count and coverage fixes from the same field report.
  - Run against `main`'s engine, with `PYTHONPATH` pointing at a worktree of `main`, 10 of its 12 tests fail. The other two pin that an edge with no known `source_file` still covers any file.
  - The review-C2 test in `tests/test_fix_boundary_model.py` now expects the stored source to be the node id.

## /kg-build plans and cuts its sections in the engine, and runs no shell (2026-11-07)

- **Decision:** `/kg-build` declares `Task` and five engine tools, and no `Bash`. Two new MCP tools do what its Step 0b Bash block and its orchestrator did:
  - `kg_build_plan(arguments, configured_wave_size)` returns the files, each file's numbered sections at its heading level, their coverage, and the wave size. The typed `$ARGUMENTS` are split by `buildplan.parse_arguments`, not by the orchestrator.
  - `kg_section(source_file, section)` serves one planned section, cut and egress-scrubbed by the engine. The extractor calls it itself, so no section text passes through the orchestrator.
  - Both number sections through `sources.plan_sections`, which shares one splitter (`sources._chunks`) with `split_sections`.
- **Bug it fixes:** in auto mode every `/kg-build` asked for permission over and over, and waited until it was given (field report on 0.4.6). Read from the Claude Code binary (2.1.316): in auto mode the permission check skips every allow rule that could bypass the classifier, which covers a tool-wide `Bash` rule and an `Agent`/`Task` rule from any source, a command's `allowed-tools` included. So each Bash call went to the classifier. The reporting install's session logs show what that cost:
  - every long wait was a Bash command; engine tools and subagent launches never waited for the user;
  - the 0.4.5 build waited about 32 minutes on six helper scripts the orchestrator had written itself, to cut sections into files and scrub them, rather than copy each section verbatim twice;
  - the 0.4.6 build waited 3.5 minutes on Step 0b, which had passed in a second the time before.
- **Why engine tools, not a narrower shell grant:** in auto mode Claude Code drops broad Bash rules (and, in some configurations, every Bash rule), so any shell step depends on the classifier. The MCP tools a command declares keep their grant. In the 0.4.5 log, `kg_scrub` (declared) answered at once, while `get_neighbors` (not declared) took 5–6 s through the classifier.
- **Why the extractor fetches its own text:** it removes the double copy, and with it both the drift that cost a section its spans and the helper scripts written to avoid that drift. It also closes an egress gap: to copy sections, the orchestrator read the whole raw document, which sent the unscrubbed text to the model before any scrub ran.
- **Why the argument split moved into code:** the 0.4.5 decision kept it in each command's text, interpreted by the orchestrator. For `/kg-build` it is now deterministic and tested. One rule changed: a line that is only a whole number is the wave size, where before it was a subset that named no file. The other commands keep their own split.
- **Revisits 0.4.5's rejected alternative (c), the wave size through `kg_status`:**
  - Its first reason holds. The engine reads no orchestration knob: the command passes the option's filled-in text as an argument, and `build_engine_from_env` still reads nothing for it (`tests/test_manifests.py`).
  - Its second reason, that the build would depend on the MCP server for a number the host already holds, no longer applies: the build depends on the server for its plan anyway.
- **Rejected alternatives:**
  - (a) *Narrower Bash rules for the Step 0b script:* stripped or classifier-reviewed in auto mode like any other, and they do nothing for the scripts an orchestrator improvises.
  - (b) *Tell the orchestrator not to write scripts, but keep the copy-twice design:* the reason it wrote them, byte-exact copies of long sections, would remain.
  - (c) *Recommend bypass-permissions mode:* it removes every protection to fix one command.
  - (d) *Grow `kg_status` into the plan:* `kg_status` is the argument-free cheap probe whose `##`-level coverage other callers read, while a plan needs the typed arguments.
- **Accepted trade-offs:**
  - Subagent launches still go through the classifier in auto mode, a few seconds each. The `Task` grant is stripped by design, and in the measured builds no launch waited for the user.
  - The preamble before a file's first heading is still not extracted, as with Step 0b. (It is since 0.42.0; see the
    2027-01-02 entry on the text before the first heading.)
  - Headings inside fenced code no longer count toward the `###` rule; Step 0b's `grep` counted them.
  - `kg_status`'s coverage stays at `##` level, so for a `###` file it can differ from the plan's.
  - The new tests cannot fail on 0.4.6 in an informative way: the tools they call did not exist. The fix was
    checked end to end instead: a real `/kg-build` of the demo with Claude Code 2.1.316 in auto mode, headless,
    ran no Bash and no file read, was denied no permission, and accepted all 34 items.
- **Pinned in:** `tests/test_kg_build_plan.py`; `tests/test_fix_kg_build_paths.py` and `tests/test_fix_kg_build_source.py`, rewritten from Step 0b's Bash to the engine; `tests/test_waves.py`; `tests/test_fix_command_arguments.py`; and the 29-tool count in `tests/fusion/test_diverge_surface.py`.

## kg_write refuses the hypothesized lane (2026-11-07)

- **Decision:** `kg_write`, the text-claim lane, REJECTS every item that claims `provenance=hypothesized`, with reason `write-lane-hypothesis` (`retryable: false`), and writes the rest of the payload (`KGEngine._split_write_lane`).
  - `validate_payload` stays lane-agnostic.
  - `kg_propose` reaches it through `kg_write(lane="proposal")`, the only caller of that lane.
  - The extractor's contract says `inferred`, never `hypothesized`, for a relation inferred across sentences.
- **Bug it fixes:** the validator handles a hypothesized item as a discovery-mechanism proposal: it stores it with an empty span and checks nothing (§5a). That is right for `kg_propose`, and it was also what `kg_write` did.
  - The extractor's contract told it to use `hypothesized` for an inferred relation "that still needs a span". In the 0.4.6 field build, two edges were therefore ACCEPTED with their spans silently dropped.
  - On 0.5.0, an edge marked `hypothesized` was accepted even with a span that is nowhere in the source: the one way past the span invariant through `kg_write`, with no REJECTED or QUARANTINED signal.
- **Why refuse, not re-lane:** re-laning a hypothesized item to `inferred` after verifying its span would have the boundary choose a provenance the caller did not claim, and the boundary never moves provenance (`inferred` is not auto-promoted to `span-present` either). A refusal names the mistake, and the extractor's retry policy says how to fix it.
- **Why nodes too:** the lane is `kg_propose`'s for both kinds. A node extracted from the text is `span-present` or `inferred`. Labeled `hypothesized`, it would also meet `kg_ground`'s promotion gate, which asks a hypothesized item for support it was never meant to need.
- **Why at `kg_write`, not in `validate_payload`:** `kg_propose`, `kg_operate` and pin materialization all go through the validator, and its hypothesized-lane rules (span ignored, failure-collapse quarantine, deterministic authorship preserved) are right for them. As with `kg_propose`, the tool that receives an item decides which lanes it accepts.
- **Rejected alternatives:**
  - (a) *Quarantine instead of reject:* a QUARANTINED item persists, and a span-less text claim should not.
  - (b) *Keep accepting, but verify the span when one is supplied:* `hypothesized` would then mean two things, depending on which tool was called.
  - (c) *Fix only the extractor's text:* the guarantee would still rest on every caller's prompt.
  - (d) *Drop hypothesized items inside `validate_payload`:* that breaks the propose lane.
- **Accepted trade-offs:**
  - A caller that wrote `hypothesized` through `kg_write` on purpose must now call `kg_propose`. No caller in the repo did.
  - An existing span-less hypothesized edge stays in a canon until `/kg-ground` rejects it or real support grounds it.
- **Pinned in:** `tests/test_fix_write_lane_hypothesis.py`. Run against the 0.5.0 engine, 8 of its 10 tests fail; the other two pin that `inferred` is accepted and verified, and that `kg_propose` still writes the hypothesized lane.

## The write boundary refuses a self-loop (2026-11-07)

- **Decision:** `_validate_edge` REJECTS an edge whose `source` and `target` slug to one node, with reason `self-loop` (`retryable: false`), in every lane.
  - The rule sits next to the degenerate-endpoint checks (`empty-source`/`empty-relation`/`empty-target`), before span verification.
  - The extractor's contract also says it: an edge joins two different nodes.
- **Bug it fixes:** in the first full build on 0.5.1, an extractor wrote `h1-comprobadores-retiran-mas-revision survives h1-comprobadores-retiran-mas-revision` as a placeholder, at confidence 0.2. Its span verified, so the boundary ACCEPTED it: the one self-loop in a 225-edge canon.
- **Why reject:** none of the pack's relations states a claim about a concept and itself, so such an edge is an extraction slip, not a claim the text makes. The engine already treats self-loops that way elsewhere:
  - `kg_merge` drops the unverified self-loops its rewrite creates;
  - the projector leaves them out of degree.
- **Why every lane:** a generator has no business proposing one either, and one rule is easier to state than two.
- **Why slugs:** endpoints are node ids since 0.4.6, and a label-form endpoint (`Meta RADAR`) names the node its slug keys (`meta-radar`), so the comparison uses the key the canon itself uses.
- **Unchanged:**
  - `kg_merge` keeps a failed/rejected self-loop its rewrite creates, as failure memory (§1.7).
  - `kg_rename` carries an existing self-loop over; its docstring now says where one can still come from.
  - Neither passes through `validate_payload`.
- **Rejected alternatives:**
  - (a) *Quarantine:* a QUARANTINED item persists, and a self-loop carries no claim worth keeping.
  - (b) *Drop it silently:* the extractor and the report would never learn about the slip.
  - (c) *Fix only the extractor's text:* the boundary would still accept the next one.
  - (d) *Text-claim lane only:* a self-loop proposal is just as empty.
- **Accepted trade-offs:**
  - A self-loop already in a canon stays until `/kg-ground` rejects it.
  - A future pack relation that is reflexive by nature would need this rule revisited.
- **Pinned in:** `tests/test_fix_self_loops_and_write_args.py`. Run against the 0.5.1 engine, 6 of its 7 tests fail; the other pins the unchanged refusal of `source` without `construction`.

## kg_section shows the extractor the canon nodes its section names (2026-11-07)

- **Decision:** `kg_section` returns `known_nodes` along with the section's text: up to 60 canon nodes whose NAME the section mentions, as `{id, label, node_type}`, plus `known_nodes_more` for the ones past the cap (`buildplan.related_nodes`).
  - **Named:** at least half the content words of the node's id or label occur in the section, singular or plural, accents and function words ignored.
  - **Order:** the rarity-weighted share of the name found (an IDF over the canon's names), then the weight found, then degree, then id.
  - **The contract:** the extractor reuses a known id only for the same concept, creates a new node when in doubt, and never redeclares a known node.
- **Problem it addresses:** each extractor named its nodes without seeing the canon. In a full build of an 8-file corpus (0.5.2, 84 sections, 486 nodes), one concept written by two sections landed under two ids about 19 times (`radar` / `meta-radar`, `pass-at-k` / `pass-k`, singular/plural pairs), and 102 nodes had no edge. Those pieces join only through a later `kg_merge`.
- **Why lexical, not embeddings:** the match only decides what an extractor is SHOWN; whether two names are one concept stays the extractor's judgment, and the engine never guesses identity. A word match is deterministic, explainable and free. Embeddings measure dispersion, never truth, and identity is a truth question.
- **Why a rarity weight and a cap of 60:** in that build's own canon, a section names a median of 107 nodes by the half-the-words rule, mostly through words every other name shares (`revision`, `agente`). Measured offline on its 84 sections, two members of a duplicate group appear together in some section's list for:
  - 12 of the 18 groups at a cap of 20;
  - 14 at 40;
  - 16 at 60;
  - still 16 at 80.

  The two misses are a translation (`mutation-score` / `puntuacion-de-mutacion`) and synonyms with no word in common. Sixty entries cost about 1.5k tokens per extractor.
- **Why "never redeclare":** the canon merge lets an incoming node's label, node_type and body replace the existing ones. In that build, `meta-radar` changed from `primitive` to `operation` because a second section declared it again.
- **Rejected alternatives:**
  - (a) *Show every node:* ~9k tokens per extractor at 486 nodes, growing with the canon, and a list that long is skimmed, not read.
  - (b) *Have the orchestrator pass ids in the launch prompt:* the copy-through-the-prompt problem 0.5.0 removed.
  - (c) *Merge near-duplicates at write time:* the boundary would be guessing identity, and a wrong merge silently joins two concepts, which is worse than a duplicate.
  - (d) *Run extractors serially so each sees all earlier nodes:* gives up the parallel waves.
- **Accepted trade-offs:**
  - Extractors in the same wave cannot see each other's nodes, so the first wave gains nothing.
  - Synonyms and translations still slip through to `kg_merge`.
  - The match is for scripts with word boundaries (`[^\W_]+`), which fits this corpus but not, say, unsegmented CJK.
- **Pinned in:** `tests/test_known_nodes.py`. Checked end to end on the demo in waves of 2: the second wave was shown the first wave's nodes and reused `generality-confound` and `claim`, without redeclaring either.

## An untyped placeholder is reported, and the section that defines it declares it (2026-11-07)

- **Decision:**
  - `kg_write` returns `placeholders`: the NEW notes it created untyped, each a node an edge named that the payload did not declare and the canon did not hold.
  - `kg_section` marks such a known node `untyped: true`.
  - The extractor's contract asks it to declare every node its edges name, to re-send its payload with the node declared when `placeholders` comes back, and to declare an `untyped` known node when its section defines it. That is the one exception to "never redeclare a known node".
- **Problem it addresses:** in a full build on 0.6.0, one extractor named `camel` in an edge without declaring it. The boundary wrote it as a placeholder, with no node_type and no body, and said nothing. Later sections saw an undeclared-type node in their `known_nodes`, and two of them refused to link to it.
- **Why not reject the undeclared endpoint:** the edge itself is span-verified, and the placeholder rule is documented and relied upon. Rejecting it would throw away a verified claim over a missing declaration that a later write can supply. Reporting it keeps the claim and names the fix.
- **Why the exception is safe:** a placeholder has nothing to lose: no type, no body, and a label that is only its id. The canon merge that makes redeclaring a typed node dangerous (its label, node_type and body are replaced) is exactly what fills a placeholder in.
- **Not covered:** a node declared with an off-pack type is QUARANTINED and never written, so an untyped node in the canon is a placeholder or a hand edit.
- **Pinned in:** `tests/test_fix_untyped_placeholders.py`. Run against the 0.6.0 engine, 3 of its 6 tests fail: the two new signals and the contract text. The other three pin that the signals do not misfire, and that declaring a placeholder fills it in.

## /kg-ground plans its queue and hands out evidence in the engine, and runs no shell (2026-11-07)

- **Decision:** `/kg-ground` declares `Task` and five engine tools, and no `Bash`. Two new MCP tools do what its orchestrator and its grounders did by hand:
  - `kg_ground_plan(focus, configured_wave_size, batch_size)` returns the queue as `{id, kind}` items in batches (one per grounder, `wave_size` grounders at a time), plus the hubs for the adversarial grounder and the configured source.
  - `kg_ground_item(target_id, kind)` returns one item's evidence: the edge, `span_in_source` (the engine's own check, now), its two nodes, and the excerpt of the source section that holds the span (`groundplan.span_excerpt`). Free text goes through the session scrub.
  - The grounder judges from that evidence and reads no file. The exception is relocating a stale span (Stage 0b), whose text is gone.
- **Bug it fixes:** in auto mode, `/kg-ground` asked for permission over and over (field report on 0.6.1, the failure `/kg-build` had before 0.5.0).
  - Its orchestrator listed the queue with `query_graph(epistemic_state="unverified", limit=1000)`. On a canon of 168 unverified edges and 399 nodes that came back as 300 000 characters, which Claude Code saved to a file.
  - The orchestrator then parsed that file with Python scripts, and read the plugin's own engine source to learn `kg_ground`, all through Bash.
- **Two more flaws, fixed with it:**
  - One grounder was asked to drain the whole queue; batches now spread it over parallel grounders, within the grounder's 20-item cap.
  - The grounder's prompt checked spans against `examples/source.md`, the demo, and had it read the source files whole: about 450 KB for the reporting corpus.
- **The queue's scope, decided with the user:** every `unverified` edge, and only the HYPOTHESIZED nodes (`/kg-diverge` pins, generated proposals). An extractor's node names a concept the text uses, and the claims about it are its edges, which are queued; grounding 399 such nodes one by one would multiply the work for little gain. They are counted (`extractor_nodes_not_queued`), never hidden.
- **Why an excerpt and not the section:** a grounder judges whether a span states a relation, and in which direction; that takes the sentence and its neighbours. One section of the reporting corpus is 44 000 characters. The excerpt is the paragraph and its neighbours up to 3000 characters, and the rows around the span for a long table.
- **The order:** `[diverge]` pins first, as FUSION Stage 4 asks, then the other hypotheses, then the text edges their extractor marked weak (`confidence: AMBIGUOUS`, or a `confidence_score` under 0.5; `groundplan.is_weak`), then the rest.
  - **Weak first:** they are the claims likeliest to be rejected, so a pass cut short has judged them. In the field canon, 7 of the 168 edges are weak.
  - **Source order inside each group:** a batch then covers contiguous text, so one grounder sees related claims together.
  - **Not by score alone:** sorting every edge by its score would scatter each batch across the corpus. Most scores sit between 0.5 and 0.7, so the order would add little.
- **Rejected alternatives:**
  - (a) *Page `query_graph`:* it does not filter edges by state, and every page still carries full spans and bodies.
  - (b) *Keep one grounder, raise its cap:* serial, and one context for hundreds of judgments.
  - (c) *Give grounders the section through `kg_section`:* that needs a section number the edge does not carry, and whole sections are too long.
  - (d) *A source-search tool for the adversarial grounder:* it still searches the source files with Grep/Read inside the project folder, which needs no shell. Left for when a source lives outside it.
- **Accepted trade-offs:**
  - Subagent launches still go through the classifier in auto mode, as in `/kg-build`.
  - The adversarial grounder still reads source files.
  - The wave size is the `extract_wave_size` option, now described as bounding both commands.
- **Pinned in:** `tests/test_kg_ground_plan.py`, and the 31-tool count in `tests/fusion/test_diverge_surface.py`.
  - Against the 0.6.1 engine the test file stops at import, because `kg_engine.groundplan` does not exist, so it cannot fail informatively there.
  - **Checked on a copy of the field canon:** the plan is 16 602 characters instead of 300 000: 14 batches of 12 in 3 waves, the 7 weak edges first. All 168 spans verified and had an excerpt.
  - **Checked end to end:** a headless `/kg-build` and two `/kg-ground` passes of the demo, in auto mode with Claude Code 2.1.316. They ran no shell command and were denied no permission. The adversarial grounder's one file read was the source, inside the project folder.

## A precondition is `enables`, not `grounds`, and the grounder judges by the extractor's relation table (2026-11-08)

- **Decision:** the pack gains an eleventh relation, `enables`: HEAD = the precondition or means, TAIL = what it makes possible. `grounds` becomes evidence or a reason, and stops being "evidence/foundation". The grounder contract repeats the extractor's HEAD/TAIL table word for word, between `relation-roles` markers, so a claim is judged by the rule it was written under. The grounder also gets a rule for tables, and loses `query_graph`.
- **Bug it fixes:** the first full `/kg-ground` on 0.7.0 (406 nodes, 168 claims) ran 14 grounders in parallel, and they split on two rules (field report on 0.7.0).
  - **"X permite Y" as `grounds`:** four grounders accepted it, one rejected it. The grounder contract defined no relation; the pack's per-type definitions are YAML comments that never reach a model, and the extractor's table did not reach the grounders. The pack had no relation for a precondition, and the extractor contract said both "map it to the nearest pack relation" and "leave the edge out instead of approximating it", so «permite» claims were filed under `grounds`.
  - **Table rows:** three rows of a 60-line matrix (8 346 characters) were grounded, and a fourth from the same matrix was rejected as "two bare cells". `span_excerpt` cut the table to the rows around each span and dropped the header that names the columns (`| Mecanismo | Cubre | … |`), so each grounder guessed what the columns meant. The command's grounder template also listed "a table cell" among the spans that state no relation.
  - **Browsing to calibrate:** eight grounders called `query_graph` 15 times to see how other edges used a relation, or to look for duplicates. Five answers, 62 to 89 KB, were saved to files, and four grounders searched them with Grep.
- **Why a relation and not only a stricter `grounds`:** that corpus is about practice, and "what makes X possible" is among its central claims. Under a strict `grounds` and no relation for them, extractors would have to drop those claims.
- **Why the table is repeated rather than served by the engine:** the extractor's table is the live lever (the pack comments say so), and moving it into the engine would change how the extractor gets it too. A test keeps the two copies identical and covering every pack relation, and another checks that every text listing the relations lists all of them.
- **The table rule:** a row states a relation when the table's header says what each cell is. The excerpt now keeps the header and rule rows on top of the rows it kept, with a `…` line where it skipped rows, and leaves them out only when the header alone is too wide for the cap.
- **Rejected alternatives:**
  - (a) *Settle the two rules in the grounders' prompts:* the command gives each grounder its item ids and nothing else, and the rule belongs where every pass reads it.
  - (b) *Keep `query_graph` for the grounder, fixed:* even filtered, a listing of a real canon runs to tens of kilobytes, and the other edges' verdicts are not the grounder's rule. A suspected duplicate is checked with `get_node`.
  - (c) *Define the relations in `pack.yaml` as data:* a schema change for every pack and both contracts, for the same effect as the pinned copy.
- **Accepted trade-offs:**
  - The verdicts already given stand, including the edges the two splits decided either way: an edge with a verdict leaves the queue.
  - The pack-schema note that every edge type is grounded in a sentence of `examples/source.md` now holds for the first ten: `enables` comes from the field corpus, and the demo source does not change.
- **Pinned in:** `tests/test_fix_relation_rules.py` and `tests/test_fix_table_header_excerpt.py`.
  - **Checked on a copy of the field canon:** all four matrix rows now arrive under `| Mecanismo | Cubre | I/D/R | … |`.

## A hub is attacked once until it gains a grounded claim (2026-11-08)

- **Decision:** `kg_ground_plan` ranks hubs by their live claims: no edge in `model.NON_LIVE_STATE_VALUES`, the set every other structural surface reads, and no counter-edge. The adversarial grounder opens each counter-edge's notes with `counter-edge (adversarial pass, hub <hub-id>)`, read by `groundplan.attacked_hub`. Without a focus, the plan leaves out a hub whose counter-edge still awaits its verdict, or whose newest counter-edge verdict is no older than its newest grounded claim (`groundplan.already_attacked`), and lists it in a new `attacked_hubs` field. `/kg-ground` takes Stage 2's hubs from the last progress probe, and skips Stage 2 when none is left.
- **Bug it fixes:** the hub attack would never have ended (field report on 0.7.0).
  - The degree counted every edge, refuted ones and the attack's own counter-edges included, and nothing recorded an attack. On a copy of the canon, the next plan offered the same five hubs the pass had just attacked. Each pass would have ended with about ten new unverified counter-edges against them, and the queue would never have emptied.
  - It also broke an invariant the architecture states: a refuted relation confers no degree on any structural surface. A node whose three claims were all rejected still qualified as a hub.
- **Why a mark in the notes:** it follows the `[diverge] pinned` lineage marker the plan already reads, and needs no new tool, field or file. The form is the one the adversarial grounder wrote on all ten of that pass's counter-edges, so they count with no migration.
- **Why the verdict times:** `verdict_at` already exists on every judged edge. A pending counter-edge means the attack is still being judged; a judged one counts until the hub gains a newer grounded claim, after which the hub can be attacked again.
- **Why a focus skips the memory:** the user guide says a focused `/kg-ground compression` is how to ask for a second attack on a concept you do not trust, so naming a hub attacks it.
- **Fixed with it:** the adversarial contract taught the reverse of the pack. Its payload example read `specificity attacked_by generality-confound`, its worked example `generality-confound confounded_by betweenness`, and that example then grounded its own counter-edge `failed`, which records the counter-claim as false. The field pass's adversarial grounder did none of this; the examples now read victim first and fail the refuted claim. The adversarial grounder also stops adding hubs of its own from `kg_context` or `query_graph`: it attacks the ones its prompt lists.
- **Rejected alternatives:**
  - (a) *A ledger of attacks in `.kg/`, written by a new tool:* exact, including hubs attacked with no counter-edge, but a new tool and a new state file, and its loss would bring the repeats back silently.
  - (b) *Fix only the degree:* the same hubs still lead the ranking (radar-meta keeps 7 live claims), so the attack still repeats.
  - (c) *Skip Stage 2 when the queue holds only counter-edges:* the final probe of every pass has an empty queue, so it would skip every attack.
- **Accepted trade-offs:**
  - A hub the adversarial grounder could not attack (no counter-span, so no counter-edge) carries no mark and may be offered again. The contract asks it to say so.
  - A claim grounded in the same pass as the attack's verdict may be counted as already attacked. The hub comes back with its next grounded claim.
  - A counter-edge without the mark leaves its hub looking unattacked, as everything did before 0.8.0.
- **Pinned in:** `tests/test_fix_attack_once.py`, which runs the dead-claim case over every state in `NON_LIVE_STATE_VALUES`.
  - **Checked on a copy of the field canon:** all ten counter-edges are recognized. Four of the nine hubs count as attacked; the next plan offers the other five. `conjunto-oculto` drops out, because two of its claims were rejected.
  - **Checked end to end:** in a headless `/kg-ground` of the demo, in auto mode with Claude Code 2.1.316, the adversarial grounder wrote its two counter-edges with the mark, victim first, and failed nothing. The plan then left the attacked node out of `hubs` and listed it in `attacked_hubs`. In the pass before, a node whose two rejected claims left it with two live ones was no hub, and Stage 2 was skipped. No pass ran a shell command or was denied a permission.
  - **Found by that check:** asked now to declare the nodes it creates, the adversarial grounder typed one `concept`, which the pack does not declare, and the write was quarantined. Its contract now lists the pack's node types.

## `query_graph` applies every filter to both nodes and edges (2026-11-08)

- **Decision:** `node_type` keeps the nodes of that type and the edges that touch one; `relation` keeps the edges of that relation and the nodes they touch; `epistemic_state` keeps the nodes and the edges in that state, each by its own state.
- **Bug it fixes:** through 0.7.0 `node_type` and `epistemic_state` filtered only the nodes, and `relation` only the edges, so the two halves of one answer replied to different questions (field report on 0.7.0).
  - `query_graph(epistemic_state="grounded")`, which `/kg-query` presented as the trustworthy subgraph, returned 8 rejected edges and 1 unverified among 50 on the field canon.
  - A grounder that asked for `node_type="hypothesis"`, a type that does not exist, got 0 nodes and 100 unrelated edges, 62 KB.
- **Why it is safe:** every caller that existed before it, in the commands, agents and tests, gives at most one filter. A `node_type` or `epistemic_state` filter returns the nodes it returned before, and a `relation` filter the edges; only the other half changes, to match. The extractor's nodes are never verdicted, so a state filter returns few or no nodes, and `/kg-query` now says so.
- **Pinned in:** `tests/test_fix_query_graph_filters.py`.
  - **Checked on a copy of the field canon:** `epistemic_state="grounded"` now returns 50 grounded edges, and `node_type="hypothesis"` returns nothing.

## Each end of an edge is the concept its span names, and the grounder checks it (2026-11-08)

- **Decision:** the grounder contract gets the rule the extractor's has had since 0.6.0 for reusing a known node. Each end of an edge is the concept its span names, and a span that states the relation for something narrower or broader than one of the nodes does not ground the edge to that node. The grounder rejects such an edge with a new reason, `wrong-node`, and names the concept the span does name. For each `wrong-relation` or `wrong-node` rejection it also names the edge the span does state, and `/kg-ground`'s report lists these as leads for an extractor.
- **Bug it fixes:** grounders split on endpoint scope (field report on 0.8.0).
  - Two `defends_against` edges of «Retirar revisión humana» mapped a narrower phrase onto the broad node `hacer-trampas-con-los-tests` («aprobar los tests sin resolver el problema real»). One is the §5 matrix row «Tests protegidos | Manipulación de tests», whose «Falla por» cell reads «Trampas sin tocar tests»; the other is the §6 bullet «Resuelve la manipulación de tests visibles». Grounders running in parallel rejected the first and grounded the second.
  - The 0.8.0 orchestrator then asked the user whether `defends_against` holds when the span covers only part of the target. The extractor's contract already said no.
- **Why the rule speaks of what each node names:** a `grounds` edge's HEAD is often one company's figures, offered as evidence for a general claim. That is how evidence works, and a rule framed as "the span must cover the whole target" would reject it. The contract says so in one sentence.
- **Why a new reason and not `wrong-relation`:** the relation may be right while a node is not. The report breaks rejections down by reason, and the lead of a `wrong-node` rejection is a node to create.
- **Rejected alternatives:**
  - (a) *A partial defense still defends:* most defenses are partial, but the graph would then say that protected tests defend against cheating on tests at large, while the source's own row names the cheating they miss.
  - (b) *Leave it to the extractor's rule:* the field canon was built under that rule and still reused the broad node. The grounder is the defensive filter.
- **Accepted trade-offs:**
  - Verdicts already given stand: on the field canon, `e_escenarios-reservados__defends-against__hacer-trampas-con-los-tests` stays grounded until someone re-verdicts it.
  - A node whose label bundles two facts can no longer ground through a span that names one of them; the lead is to split it.
  - Leads are reported, not written: `/kg-build` skips every section that already has edges, so no command acts on them yet.
- **Pinned in:** `tests/test_fix_node_scope_and_counters.py`.
  - **Checked end to end:** a headless `/kg-ground`, in auto mode with Claude Code 2.1.316, over seven field edges written fresh on scratch copies of their documents. Both edges onto `hacer-trampas-con-los-tests` were rejected as `wrong-node`, and the matrix row whose cell names its node's concept was grounded. The two edges that offer one company's figures for the general claim were grounded. An edge whose node label bundles Meta's figure with Vercel's was rejected, with the lead to split the node.

## A counter-edge needs the source's own counter, and /kg-ground hands its grounders ids, not rules (2026-11-08)

- **Decision:** the adversarial contract gains an item: a counter-edge's span, read in its excerpt, must set itself against the claim it attacks. A contradiction that no single span states goes in the report, not into an edge, and a hub with no such span gets a falsifying question. `/kg-ground` now names `enables` in its own text, and tells the orchestrator to send each grounder its item ids and nothing else, because the grounders' contracts hold the rules.
- **Bug it fixes:** rules lived in the user's memory notes instead of the contracts (field report on 0.8.0).
  - Of the first ten counter-edges written in the field, the grounders rejected four. They rested on a premise the attacker supplied, on a figure the source gives as support, on a counter the source sets against a different claim, or on a link between two documents. Each stays in the negative-information memory for good, counted with the refuted claims. The lesson then lived only in the user's notes, and the orchestrator pasted it into the next adversarial prompt.
  - The same notes carried two grounder rules into a grounder's prompt, with "the pack has no `enables` relation". That line was written under 0.7.0 and pasted about twenty minutes after 0.8.0 was installed. `/kg-ground`'s text never named `enables`, so nothing the orchestrator read contradicted the note. The re-verdicts it ran rejected two claims that state an `enables` edge, and nobody proposed the edge.
- **Why the contracts:** a rule in one batch's prompt makes that batch judge differently from the others, the split 0.8.0's single relation table exists to prevent. And a rule recalled from an earlier session can predate the contract it contradicts.
- **Accepted trade-offs:**
  - A hub with no counter-span carries no mark and may be offered again, as in 0.8.0; the stricter rule makes that more likely. A falsifying question writes nothing, so it has nowhere to carry the mark, and a counter-edge written only to mark a hub would cost a permanent rejected edge.
  - The orchestrator still holds whatever its session remembers. The command can only say where the rules are.
- **Pinned in:** `tests/test_fix_node_scope_and_counters.py`.
  - **Checked end to end:** on the same copies, the adversarial grounder attacked the field hub `aprobacion-humana-se-erosiona` with one counter-edge whose span sits under the source's «El mejor argumento contra cada conclusión». It reported three contradictions between documents instead of writing them. The orchestrator sent both templates as written.

## A rejected claim carries a lead, and /kg-build --leads writes it (2026-11-08)

- **Decision:** when a grounder rejects a claim as `wrong-relation` or `wrong-node`, it passes the edge the span does state to `kg_ground` as `lead="<head-id> <relation> <tail-id>"`. The engine checks the relation against the pack and appends `lead: <head> <relation> <tail>` to the rejected edge's notes. `kg_build_plan("--leads")` lists the pending leads by the section that holds each rejected span. `/kg-build --leads` launches one extractor per section, and `kg_section(..., leads=True)` hands it the leads with their spans. The extractor writes each lead as an ordinary `unverified` claim, its notes opening with `lead (from <rejected-edge-id>)`, and the next `/kg-ground` judges it. `kg_ground_plan` counts what waits in `queue.leads_pending`.
- **Gap it closes:** the grounding loop converged on the field canon, but over three passes the grounders' reports had named thirteen leads, and none could be written (field report on 0.8.1). Among them were two `enables` edges, the relation the 0.8.0 pack added, and the narrower `manipulacion-de-tests` node. `/kg-build` skips every section that already has edges, and a lead lived only in a report and the user's memory notes.
- **Why the rejected edge's notes:** they are canon, so a lead survives a reprojection, and the engine already reads marks there: `[diverge] pinned` and the adversarial mark. The canon format does not change. A lead sets no state, so the verdict monopoly is untouched.
- **Why an extractor writes it:** a lead often names a node the canon lacks. Choosing that node's id, type and label against the section's `known_nodes` is extraction, and a grounder that wrote it would also be judging its own proposal. Its span is the rejected edge's own, since a lead is by definition what that span states.
- **Why "taken" is a mark, not an id:** the extractor may reuse a known node for the lead's new end, so the edge it writes need not have the lead's id. A lead counts as taken once an edge's notes open with `lead (from <its rejected edge>)`, or once the lead's own edge exists in any state. Each lead is so written once, and a lead edge rejected in turn is failure memory like any other.
- **Rejected alternatives:**
  - (a) *Re-extract the whole section:* it rewrites every edge of the section, a changed span reopens its verdict, and the extractor may miss the lead again.
  - (b) *Let the grounder write the lead:* it breaks the judge's single responsibility, and without the section's `known_nodes` it coins near-duplicates, the failure that produced `manipulacion-de-tests` in the first place.
  - (c) *The propose lane (`kg_propose`):* a lead has a verbatim span, so it is no hypothesis. It would enter `hypothesized` and need a promotion it does not need.
  - (d) *A ledger in `.kg/`:* engine state rather than canon, lost on a clean, and one more file that says what the canon could.
- **Accepted trade-offs:**
  - A lead its extractor declines (the text does not state it) is offered again on the next `/kg-build --leads`. The command re-launches its section at most once in a run.
  - A lead whose rejected span left the source is reported in `leads_unlocated` and not written: the claim has to be judged again first.
  - Leads recorded before 0.9.0 are prose in reports and notes; the engine cannot read them. A one-time pass can re-stamp those rejected edges with a lead, verdict unchanged.
  - Leads the adversarial grounder names without a span, and contradictions between documents, stay in the reports.
- **Pinned in:** `tests/test_fix_leads_path.py`.
  - **Checked end to end:** three headless passes, in auto mode with Claude Code 2.1.316, over five field edges written fresh on scratch copies of their documents. `/kg-ground` rejected four with a lead each. `/kg-build --leads` wrote all four through one extractor per section, with ids only in the prompts, and the next `/kg-ground` grounded them. No pass ran a shell command or was denied a permission.

## An attack that writes no counter-edge is recorded, so its hub is not offered again (2026-11-08)

- **Decision:** a new tool, `kg_record_attack(hub_id, question, reason)`. The adversarial grounder calls it for each hub it attacked where `kg_write` accepted no counter-edge (its contract's Output B), with the falsifying question its attack ended with and its decline tag, `no-span` or `vague`. The engine appends one fsync'd JSON line, `{hub, at, reason, question}`, to `<project>/.kg-hub-attacks.jsonl` (`canon.HUB_ATTACKS`) under the writer lease. `kg_ground_plan` reads the ledger fail-open (`groundplan.attack_records`), and `groundplan.already_attacked` counts each record as a counter-edge judged at the time of the record. A focus still skips the memory.
- **Bug it fixes:** a hub whose attack found nothing was offered to an attack on every later pass (field report on 0.9.0).
  - The grounders had rejected both counter-edges on `escribir-codigo-parte-pequena`. One of them got a lead whose span is the source's own support for the hub («Solo el 21 % pasa más de media semana escribiendo código nuevo»), and the next pass grounded that lead. Its newest grounded claim was then newer than its marks, so the plan offered it again. That is the rule working: a new claim can be attacked.
  - The re-attack searched eight documents and wrote nothing, so it left no mark. Nothing would ever have changed that, and every later `/kg-ground` would have attacked the hub again for nothing, on Opus.
  - 0.8.0 accepted this as a trade-off for a rare case (see "A hub is attacked once until it gains a grounded claim", above). The 0.9.0 leads make it common: an attacker that misreads the source's support as a counter gets its counter-edge rejected with a lead, and that lead becomes a grounded claim on the hub, which reopens it.
- **Why a ledger beside the canon:** the record says what the engine did, not what the source says, as the verdict audit log does. The canon has no place for it that costs nothing:
  - a counter-edge written only to carry the mark is a permanent rejected edge (0.8.1's reason);
  - a line in the hub node's body would enter what `kg_ground_item` shows a grounder as the concept the node names, which the `wrong-node` check reads, and what search and context read;
  - a node field would change the canon format, its merge driver and the reconciler, for a fact that is not about the source.
- **Why this reverses 0.8.0's rejected alternative (a):** that one rejected "a new tool and a new state file, and its loss would bring the repeats back silently". The field shows that the repeat is now the common case, so the tool pays for itself. And losing the ledger brings back only 0.9.0's behaviour, which shows up in the open: the plan offers the hub, and the command reports that it attacked it. 0.9.0 rejected a ledger for leads because the canon could hold them (the rejected edge's notes); an attack that wrote nothing has no edge to hold it.
- **Rejected alternatives:**
  - (a) *Leave a hub out when its newest claim is a lead taken from its own counter-edge:* it fixes the field case only. A hub that gains a claim from a new build, and whose re-attack finds nothing, would still come back on every pass.
  - (b) *Have the orchestrator record the attack:* it would have to read the record out of the adversarial grounder's report. The grounder knows which hubs it attacked, and why it wrote nothing.
  - (c) *Write the falsifying question through `kg_propose`:* a question is not a claim. It would enter the grounding queue, and no grounder could ever ground it.
- **Accepted trade-offs:**
  - The record depends on the adversarial grounder calling the tool. A hub whose attack skips it is offered again, as in 0.9.0.
  - A record vouches for nothing: the hub's claims keep their verdicts, and a focused `/kg-ground <hub>` attacks it again.
  - The ledger is per machine, like the audit log: a clone without it offers those hubs to one more attack.
  - A record names the hub's id at the time, as the counter-edge mark does, so after `kg_rename` or `kg_merge` it no longer applies to the renamed hub.
  - Hubs attacked before 0.10.0 without a counter-edge have no record. The field hub `escribir-codigo-parte-pequena` is one, so the first 0.10.0 pass attacks it once more, unless a record is written for it by hand from the last report's question.
- **Pinned in:** `tests/test_fix_attack_record.py`.
  - **Checked end to end:** a headless `/kg-ground`, in auto mode with Claude Code 2.1.316, over the field hub set up as the field left it (its counter-edges rejected, then three claims grounded after them) on scratch copies of its document. The adversarial grounder found no counter-span, wrote nothing, and called `kg_record_attack` with its question. The next plan listed the hub in `attacked_hubs` and offered none. No pass ran a shell command or was denied a permission.

## A connective does not decide between `grounds` and `enables`, and each contract is its agent's rulebook (2026-11-08)

- **Decision:** the relation block that the extractor and grounder contracts share now glosses `grounds` as evidence or a reason to believe ("the span offers the HEAD as what shows the TAIL is true, or as a reason to think it is"), and `enables` as what makes the TAIL possible or makes it work. It says that a connective does not decide between the two, with the field span as its example. The extractor's shortcut list says the same. The grounder, adversarial-grounder and extractor contracts each open with "**Your rules are this contract.**": a project's memory notes can reach the agent, an agent takes no rule from them, and where a note disagrees with the contract, the contract wins.
- **Bug it fixes:** grounders ruled one span two ways (field report on 0.9.0).
  - The span was «O puedes bajar la variedad del entorno hasta que el controlador que sí puedes construir sea suficiente. Por eso funcionan los robots industriales». The grounder that re-stamped the pre-0.9.0 leads sealed `bajar-la-variedad-del-entorno grounds robot-industrial`, because «por eso» gives a reason. The next pass's grounder rejected that edge as `wrong-relation`, for `enables`, since lowering the variety is the means that makes the robots work. It noted that the block's gloss, "the HEAD shows, or is why, the TAIL is true", also fits «por eso».
  - The first grounder had opened the user's memory note on grounder rules by itself. Its prompt was a one-time custom task, not the `/kg-ground` template, which says "Do not read files". The note lists «porque», «por eso» and «muestra» as cues for `grounds`, a list no contract has. Claude Code attaches the project's memory index to every subagent, so a note can reach an agent with nothing pasted into its prompt. 0.8.1 closed only the orchestrator's channel.
- **Why the HEAD's role, not the connective:** «por eso», «porque» and «así que» introduce an explanation either way. It can be a reason to believe a claim, as in «…así que el techo de ahorro es modesto», grounded in the field as `grounds`. Or it can be the means that makes a thing work. A rule that "the TAIL of `grounds` must be a claim node" was considered and dropped: on the field canon, 9 grounded `grounds` edges have a failure or an operation as their TAIL, most of them evidence that a failure happens («muestran que ocurre»). That rule would have reversed sound verdicts.
- **Why a line in each contract:** the note was corrected too, with the user's approval, but the plugin cannot see a user's notes, and the next stale one would look like a plugin bug again.
- **Rejected alternatives:**
  - (a) *Cue words per relation in the contract:* a list of cues is what went stale, and a connective fits both relations.
  - (b) *Forbid agents to read files:* the adversarial grounder must read the sources, the `/kg-ground` grounder template already says "Do not read files", and an agent still sees the memory index.
- **Accepted trade-offs:**
  - An agent may still open a note. The contract can only say which one wins.
  - The headless extraction backend (`kg_engine.backend`) has its own short prompt, with no relation table, and is unchanged.
- **Pinned in:** `tests/test_fix_connective_and_notes.py`.
  - **Checked end to end:** in the same run, the grounder rejected the robot span as `grounds` (`wrong-relation`, lead `enables`), grounded it as `enables`, and kept «…así que el techo de ahorro es modesto» as `grounds`.

## Above its reproject gate, the precontext hook serves only a fresh index (2026-11-08)

- **Decision:** `hooks/precontext.py` runs the projector's `is_stale()` on every call. Up to `_MAX_HOOK_REPROJECT_NOTES` (400) notes it reprojects a stale index, as before. Above that it injects nothing while the index is stale, and serves the index again once the server's next read has reprojected it.
- **Bug it fixes:** the hook showed retired nodes (field report on 0.10.0). On a canon of 410 notes, a Grep made 13 s after six `kg_merge` calls was shown the edges of `reward-hacking` and `sensibilidad-al-formato`, two nodes those merges had retired, while `get_node` no longer found them. The session took the hook for a copy that is never updated.
  - Write tools leave the derived index stale until the server's next read reprojects it (`_ensure_projected`). The hook reprojects by itself only up to 400 notes, because it is killed at 5 s, and a projection's betweenness pass cannot finish inside that on a large canon (review-r4: hook-reprojects-doomed-on-large-canons). Above the gate it served the stale index, "the same one-projection-lag the server already tolerates elsewhere".
  - The field canon crossed the gate in its first `/kg-ground`, when the first hub attack's counter-edges took it from 399 notes to 406. From then on, after any verdict, merge or rename, the hook could show a node that no longer exists or a verdict that has changed, without saying so. Its own comment names that harm: "a raw kg_context read off a stale projection would inject obsolete provenance / epistemic labels".
- **Why silence:** the hook is best-effort context, and its contract is to fail silent. A stale block carries wrong values for the labels it exists to report, provenance and epistemic state, and nothing in it says it is stale. Silence costs a few Greps without context, until any server read reprojects.
- **Why `is_stale()` is affordable there:** it computes no centrality. Its pre-gate is O(dir-listing), and past it only the notes whose stat moved are re-parsed (review-r6). An mtime-only touch re-arms the pre-gate, so the hook does not fall silent for one.
- **Rejected alternatives:**
  - (a) *Raise or re-base the gate:* the server reprojected the 410-note canon in 0.3 s in WSL, so the gate is conservative for a sparse canon. But a gate measured on Linux does not bound the cost on Windows, where the hook is killed, and a canon past any gate would still be served stale.
  - (b) *Label the block as stale:* it would still put retired ids and old verdicts in front of the session, with nothing better to act on.
  - (c) *Reproject after every write:* writes stay fast by design ("Writes never pass through this seam"), and a `/kg-ground` pass writes many times.
- **Accepted trade-offs:**
  - Above the gate, after a write, the hook stays silent until a server read reprojects. A session that only greps files gets no context until then.
  - A source edit silences it the same way, since the source signature is part of `is_stale()`.
- **Pinned in:** `tests/test_fix_precontext_stale.py`.
  - **Checked on a copy of the field canon** (410 notes): the hook served the fresh index, fell silent after a rename, and served the renamed node once a server read had reprojected. The 0.10.0 hook showed the retired id at the same step. A hook call took 0.13 s in WSL, against 0.08 s before. The copy was deleted.

## A re-verdict that keeps an edge's state keeps the time the edge entered it (2026-11-08)

- **Decision:** when `kg_ground` applies the state an edge already has, it leaves `verdict_by` and `verdict_at` as they are. Those two fields now record who put the edge in its state and when. The re-verdict's note and lead are still appended to the notes, and the audit log still records the call at its own time. A change of state stamps both fields, as before. An edge that is in a verdict state with no `verdict_at` gets stamped.
- **Bug it fixes:** re-confirming a claim reopened an attacked hub (field report on 0.10.1).
  - `kg_ground_plan` leaves out a hub an adversarial pass has attacked until one of its claims is grounded after the attack (0.8.0; 0.10.0 extended this to attacks the ledger records). It reads the time a claim was grounded from `verdict_at`, and `kg_ground` stamped that field on every call. So a verdict that kept a grounded claim grounded made it look newly grounded, and the next `/kg-ground` would attack the hub again with nothing new to find.
  - The Windows corpus converged on 0.10.1 with every edge verdicted. But 142 of its 162 grounded edges carry a `verdict_at` from before the v0.8.1 tag, and 136 from before v0.8.0. Its first pass ran on 0.6.x/0.7.0, before `enables` existed and before the rules on tables and on what each node names. One of those edges, `escenarios-reservados defends_against hacer-trampas-con-los-tests`, was re-judged by hand that day and rejected as `wrong-node`. Re-judging the rest under the current contract is the natural next step, and a random sample of 20 of them touched four attacked hubs. On a scratch copy of that canon, re-confirming one claim of `radar-meta` and one of `autonomia-n4-a-escala` put both hubs back in the plan.
  - The same stamp moved a counter-edge's attack mark. Re-sealing a rejected counter-edge with a lead, as the 0.9.0 lead backfill did, moved the mark to the time of the re-seal. A claim grounded between the attack and the re-seal was then hidden, and the hub stayed out of the plan when it should have come back.
- **Why the fields, not the plan:** the hub memory is the only reader of `verdict_at`, and what it needs is the time an edge entered its state: for a claim, when it was grounded; for a counter-edge, when the attack was judged. R3 and its mirror key on spans and on the source set, not on this time. The plan sees only the canon, so telling a re-confirmation apart from a state change there would need the audit log or a new field.
- **Why the re-confirmer is not recorded on the edge:** `verdict_by` and `verdict_at` describe one event, the one that set the state. A human who re-confirms an agent's verdict through the Python API is recorded in the audit log, and the edge keeps `agent`. That understates the verdict and never overstates it. The MCP surface attributes every verdict to the agent anyway.
- **Rejected alternatives:**
  - (a) *Read each claim's last transition into `grounded` from the audit log in the plan:* the plan would gain a second source of truth. That log is engine state, read fail-open, and lost on a fresh clone, where the hubs would then reopen.
  - (b) *A new `grounded_at` field:* it changes the canon format, the merge driver and the reconciler for one reader.
  - (c) *Leave it, and re-attack:* a re-verdict is the only way to judge an edge again under a changed contract, and every reopened hub costs an adversarial pass on Opus that has nothing new to find.
- **Accepted trade-offs:**
  - Existing times are not rewritten. A counter-edge the 0.9.0 lead backfill re-sealed keeps its later mark.
  - A human re-confirmation does not show on the edge.
- **Pinned in:** `tests/test_fix_same_state_reverdict.py`. Against the 0.10.1 engine, the five tests that pin the fix fail and the four controls pass.
  - **Checked on a copy of the field canon:** the same two re-confirmations left the plan's `hubs` empty. The copy was deleted.

## `confounded_by` is a confound that biases a figure, whichever way (2026-11-09)

- **Decision:** the relation table that the extractor and the grounder share reads `confounded_by` as "the biased metric/value | the confound that biases it". A confound may inflate the figure, lower it, or make it count something other than what it claims to. The pack comment, its schema reference (`skills/burgess/references/pack-schema.md`) and the adversarial contract say the same.
- **Field report on 0.10.2:** the 142 first-pass grounded edges of the Windows corpus were judged again under the current contract, and 20 changed. Grounders in several batches ratified eight `confounded_by` edges whose confound does not inflate the figure: equivalent mutants lower a mutation score, a denominator moves a usage figure both ways, and a share taken over comments instead of reviews misstates what review finds. Each of those grounders noted that the table said "inflated", and ratified anyway, reading the relation as "distorts". The pack has no other relation for such a confound.
- **Why widen it, not reject them:** taken literally, the eight would be `wrong-relation` with no lead, since no pack relation fits, and true, specific claims about why a figure misleads would leave the graph. A confound biases an estimate in either direction. "Inflates" described the case Burgess was built around, the generality confound that inflates betweenness, and that case stays.
- **Rejected alternatives:**
  - (a) *Keep "inflates" and judge the eight again:* they would be rejected with no lead.
  - (b) *A second relation for a confound that lowers a figure:* the direction belongs to the confound, and its span states it. It is not a different kind of claim, and the extractor would have to choose between two relations for one notion.
  - (c) *File them under `attacked_by`:* `attacked_by` is a more specific claim that defeats a vaguer one, not a bias in a measurement.
- **Accepted trade-offs:**
  - The eight field edges were ratified under the old wording and are not judged again: they match the new one.
  - The table still says nothing about a limit on precision, such as a small sample, which biases nothing. The one field edge that names one also names a missing randomization.
- **Pinned in:** `tests/test_fix_confounded_by_bias.py`. Against the 0.10.2 texts, all ten tests fail.

## A lead belongs to the rejection that recorded it (2026-11-09)

- **Decision:** a verdict that changes an edge's state and records no lead of its own withdraws the lead the edge's notes hold. `kg_ground` appends the segment `lead: none` after the verdict's note, `groundplan.lead_of` reads it as "no lead", and the call returns the withdrawn lead as `lead_withdrawn`. A verdict that keeps the state keeps the lead, and a lead a verdict records replaces the old one, as before.
- **Field report on 0.11.0:** the re-judge of the first pass rejected three grounded edges as `wrong-node`, each with a lead to a new node. The user ruled that each node already named what its span names, and a grounder grounded the three again. Their leads stayed in their notes, and `lead_of` returned the newest `lead:` segment whatever came after it. So a later rejection without a lead would have put an overturned lead back in `leads_pending`, and `/kg-build --leads` would have written a node the user had ruled a duplicate. Nothing had triggered it yet: `/kg-ground` never judges a grounded edge again, so only a hand-run re-judge could.
- **Why a change of state:** a lead is the edge the span states instead, according to the rejection that recorded it. When the edge leaves `rejected`, that rejection is overturned, and its lead goes with it. Re-entering `rejected` is a new rejection, which carries its own lead or none. A re-confirmation is not a new rejection: since 0.10.2 it keeps the edge's time, and it keeps the lead too, since a grounder who confirms a rejection without naming a lead has not said the old one is wrong.
- **Why a segment in the notes:** the lead lives in the notes (0.9.0), and the notes mark no verdict boundaries. A segment written at the change keeps the canon self-describing and needs no audit-log lookup. It also covers leads overturned before 0.11.1: the next change of state withdraws them, and that is the verdict that would otherwise have revived them.
- **Rejected alternatives:**
  - (a) *Count a lead only when it ends the notes:* every verdict's note would retire a lead, a re-confirmation's included, and a verdict with no note would leave an overturned lead in force.
  - (b) *Any verdict without a lead withdraws it:* a re-confirmation would drop a lead nobody had ruled out.
  - (c) *A structured lead field on the edge:* a schema change for a patch, and the existing notes would still have to be read.
  - (d) *Delete the old lead from the notes:* the notes are the edge's verdict history, and `kg_ground` only ever appends to them.
- **Accepted trade-offs:**
  - The three field edges keep their overturned leads in their notes, with no `lead: none`, until their next change of state. Being grounded, they are not pending meanwhile.
  - `lead: none` is a reserved segment. A lead whose head is a node called `none` still reads as a lead, since it has three words.
- **Pinned in:** `tests/test_fix_overturned_lead.py`. Against the 0.11.0 engine, with `LEAD_NONE` defined in the test, 8 of its 11 tests fail; the other 3 pin what stays the same.

## Each engine has its own readiness marker (2026-11-09)

- **Decision:** the supervisor names a fresh readiness-marker file in `KG_DATA` for each engine it spawns (`.engine-ready-<supervisor pid>-<12 hex digits>`) and hands its path to the engine in `KG_READY_MARKER`.
  - The engine writes the file as its serve loop comes up and removes it when it shuts down cleanly. The supervisor reads it once the child has exited, then removes it.
  - An engine started without `KG_READY_MARKER` writes no marker.
  - A supervisor removes markers more than an hour old as it starts, the single `.engine-ready` of earlier versions included.
- **Bug it fixes:** sessions shared one marker. The supervisor exits after a crash once the engine has served `initialize`, because a relaunch would sit uninitialized on a connection the client has already set up. A crash during startup gets one venv rebuild and a relaunch in place instead. The marker is what tells the two apart, and through 0.11.1 every engine wrote it as `.engine-ready` in `KG_DATA`. An installed plugin sets `KG_DATA` to `CLAUDE_PLUGIN_DATA`, one dir for every session on the machine, whatever its folder.
  - A supervisor deleted the marker before each spawn, and an engine deleted it as it shut down cleanly, whichever session had written it. A marker another session's engine had just written passed for this one's.
  - So a crash in an engine's first 20 s (`EARLY_FAILURE_MS`) could be read either way wrong when another session started or stopped its engine meanwhile. A post-init crash could pass for a startup failure, with a venv rebuild nobody needed and a relaunch onto a dead connection: the case the marker was added to prevent. A startup failure could pass for a post-init crash, with no self-heal.
  - Found on 2026-11-09 while checking the Windows install after 0.11.1. Its `server.log` showed a desktop session in another folder on 0.11.0 and the prueba-burgess terminal session on 0.11.1 running engines at once. No crash had hit it: all 21 exits in that log were clean.
- **Why a path the supervisor hands over, not the engine's pid:** on Windows the venv's `python.exe` is a launcher that starts the real interpreter as its own child. On the user's machine that day, the supervisor (`node.exe` 33352) spawned `.venv\Scripts\python.exe` as 34792, which started uv's CPython 3.12 as 496. The engine's marker said `pid=496`, and the supervisor only knew 34792. A name the supervisor chooses needs no pid, and no mtime comparison against the spawn time either, so the 2 s clock slack goes.
- **Why a sweep, and why an hour:** a per-spawn name is never reused. So a marker left by an engine killed together with its supervisor, with nobody left to read it, would stay for good. A marker only decides how an exit in its engine's first 20 s is read, so one an hour old matters to nobody. Sessions of 0.11.1 or earlier clear their shared marker before each spawn, so sweeping a stale one takes nothing from them either.
- **Rejected alternatives:**
  - (a) *Keep one marker and check the pid written in it:* a spawn and a clean shutdown would still delete other sessions' markers, and on Windows the pid in the marker is not the child's.
  - (b) *A data dir per session:* every session shares what else `KG_DATA` holds: the venv, the logs and the derived index, which the server and the hook reproject when it does not match their canon. Only the marker needed splitting.
  - (c) *Drop the marker and keep only the 20 s window:* a fast post-init crash would again be relaunched onto a dead connection, the case the marker was added for.
- **Accepted trade-offs:**
  - Sessions still on 0.11.1 or earlier keep sharing their single marker among themselves until they update.
  - A marker left by a hard kill stays until a supervisor starts more than an hour later.
- **Pinned in:** `tests/test_fix_shared_ready_marker.py`. Against 0.11.1, with `READY_MARKER_ENV` replaced by its value in the test, all 11 fail; there the end-to-end startup failure is logged as `servedInit=true -> post-init-exit`.

## The report says what it leaves out (2026-11-10)

- **Decision:** `GRAPH_REPORT.md` keeps its cap of 50 items per list, and a list that stops at the cap ends with a line saying how many more there are. Single-node communities share one entry after the other communities, which lists up to 50 names the same way.
- **Gaps it closes:** found on 2026-11-10 while reviewing a `/kg-view` run on the Windows corpus (425 nodes, 221 edges: 162 grounded, 58 rejected, 1 failed).
  - The falsification memory header said 59, and the list stopped at 50 without a word. The canon and `graph.html` kept all 59, so nothing was pruned, but the report read as if it listed them all. §1.7 never prunes negative information, and a view that drops part of it silently understates it.
  - A node with no live edge is a community of its own, and each community had its own entry of five lines. 172 of the 264 communities had one node, so their entries made up most of the report.
- **Why keep the cap:** a large graph can carry thousands of rejected edges, and the report is a summary. `graph.html` draws every edge and the canon holds every verdict.
- **Why 50 names in the shared entry, not the 8-name preview the other communities get:** the nodes with no live edge are the ones nothing connects yet, which reads best as a list. 50 is the cap the other lists already use, and the entry says how many more there are.
- **Why the shared entry keeps an edge line:** an edge inside a one-node community is a self-loop. Every write lane rejects one, but a hand-edited canon can still carry it, and through 0.11.2 the community's own entry showed it.
- **Rejected alternatives:**
  - (a) *Drop the cap:* the report would grow without bound on a large graph.
  - (b) *Leave single-node communities out of the report:* those nodes would vanish from it, and the entries would no longer add up to the node count.
  - (c) *Keep one entry per single-node community but shorter:* still one line per unconnected node, 172 on the corpus.
- **Pinned in:** `tests/test_fix_report_caps.py`. Against 0.11.2, 7 of its 10 tests fail; the other 3 pin what must not change.

## The measurement commands run on an installed plugin (2026-11-10)

- **Decision:** `/kg-eval` and `/kg-experiment`, and the annotator and evaluator they drive, run wherever the plugin is installed, Windows included.
  - Every path comes from a token Claude Code fills in: `${CLAUDE_PLUGIN_ROOT}`, `${CLAUDE_PLUGIN_DATA}`, `${CLAUDE_PROJECT_DIR}` and `${user_config.source_path}`.
  - The engine's interpreter comes from `scripts/engine_python.mjs`, the launcher's own rule, and every Bash block that runs the engine resolves it first.
  - A source may be a folder of documents. The harness and the LightRAG arm read it as the projector does, as `SourceSet(path).concat`.
  - `/kg-experiment` drafts its prompts from the user's graph unless the source is the demo corpus, and saves them so a rerun can reuse them.
  - Below target, an installed copy of `/kg-eval` records the refinements it would make instead of editing itself and rebuilding the canon. A development checkout iterates as before.
- **What it fixes:** found on 2026-11-10, when the user asked what else to try on the Windows corpus. Neither command had been run there; as written, both would have failed or measured the wrong thing.
  - Every Python step named `/home/sergi/Burgess/.venv/bin/python` or `${CLAUDE_PLUGIN_DATA}/.venv/bin/python`. Neither exists on the user's machine; on Windows the interpreter is `.venv\Scripts\python.exe`.
  - `${VAR:-default}` paths are never filled in, so `/kg-eval` would have looked for its graph in `<project>/.kg-data` and told the user to run `/kg-build`, `/kg-experiment` would have written under `/tmp`, and `/kg-generate`'s absorption ledger would have landed where `kg_absorption` never looks.
  - The source was the repo's `examples/source.md`, and the harness CLI read its path with `read_text`, which fails on the user's folder of eight documents.
  - The 12 default prompts name the demo's concepts. On another corpus every arm answers them from the model's prior.
- **Why a resolver script, not a path in the text:** the launcher's rule has three levels of precedence (`KG_ENGINE_VENV`, the plugin data venv, the plugin root's venv) and a per-platform fallback after the bootstrap pointer. Spelling it out in Markdown forks it, and a fork is how `.venv/bin/python` got there. The script takes the plugin data dir as an argument because a command's Bash steps cannot count on plugin variables in their environment.
- **Why exact tokens:** read from the 2.1.316 binary. The plugin loader replaces exactly `${CLAUDE_PLUGIN_ROOT}`, `${CLAUDE_PLUGIN_DATA}` and, for a local session, `${CLAUDE_PROJECT_DIR}`; a `${X:-default}` form reaches the shell as typed.
- **Why recommend instead of iterate in an installed copy:** the copy under `plugins/cache` belongs to one version, every project on the machine shares it, and the next update replaces it. Re-extraction rewrites the user's canon, and a measurement must not change what it measures.
- **Why drafted prompts are saved:** the experiment's verdict compares arms over one fixed prompt set. A drafted set is written to `.kg/experiment/` and recorded in `PROGRESS.md`, so the run can be repeated on the same prompts.
- **Rejected alternatives:**
  - (a) *Spell `.venv\Scripts\python.exe` for Windows in the text:* a second copy of the launcher's rule, which would drift like the first.
  - (b) *Keep the demo prompts as the default and ask users for their own:* on the user's corpus the default is the path taken, and it measures nothing.
  - (c) *Let an installed copy refine a project-local pack:* the engine reads its pack from the plugin (`KG_PACK_PATH` in `.mcp.json`), so a project copy would change nothing the extractor sees.
- **Pinned in:** `tests/test_fix_field_eval_experiment.py`. Against 0.11.3, 29 of its 66 tests fail; the other 37 are per-file checks on texts that were already clean, plus two guards.

## A query finds the edges it is about (2026-11-10)

- **Decision:** `kg_context(query=…)` and the new `query_graph(text=…)` match **search words** and rank by relevance.
  - A search word is a `/kg-build` content word (`buildplan._words`: casefolded, accents dropped, Spanish and English function words gone, at least three characters unless a number), plus a two-character letter-digit code such as `N4`. Words match across a plural ending (`buildplan._forms`).
  - An edge offers its span, relation and both endpoints' ids and labels; a node offers its id and label.
  - Matches rank by the summed rarity weight of the shared words, log(1 + N/df) over the rows searched, then by how many are shared, then in the surface's order without a query. In `kg_context`, grounded before unverified stays ahead of relevance.
  - `kg_context` reports `items_total`, `hypotheses_total` and `query_terms`; `query_graph(text=…)` reports `query_terms` and `matched`.
  - `/kg-query` says which tool finds what, that `epistemic_state` is the verdict and `authored_by` only the author, that spans come from the configured source, and that the answer comes from the tools, not from reading `canon/` through the shell.
- **What it fixes:** found on 2026-11-10 while reviewing a `/kg-query` on the Windows corpus. The answer was faithful, but it took two hours: 19 shell reads of `canon/`, each waiting for the user's approval.
  - The old query was a filter: every run of three or more characters, as a substring of the edge's ids, relation and span. «del» matched 37 of the 61 hits, inside «modelo» too. «revisión» never matched the accent-free id `retirar-revision`, and labels were not searched.
  - The fill then took the hits by the extractor's confidence and by id. The edge the question was about came 24th; the budget held 18, of which the answer used 5. Nothing said 43 were left out.
  - `query_graph` could not find a node by what it says, so the session grepped `^label:`.
  - `/kg-query` said an agent-authored edge "has not yet been confirmed by a verdict", which sent the session to check `verdict_by` in the canon.
- **Why words, not substrings:** a substring cannot tell «del» from «modelo», and SQLite's `LIKE` cannot fold accents. The ids are accent-free by the extractor contract, so an accented question never met them.
- **Why rarity weights, not a longer function-word list:** the list covers Spanish and English, and a corpus in another language, or a common content word such as «puede», would still flood the ranking. The IDF lets every common word count for little. It is the weight `buildplan.related_nodes` already ranks node names by, so the engine keeps one notion of a specific word. The sum is rounded to nine places, so two platforms' `log` cannot reorder a tie.
- **Why grounded first still beats relevance:** `items[]` is the grounded lane. A strongly matching unverified edge is a candidate, and a reader of `/kg-query` leads with facts. The hypothesis lane stays separate, as before.
- **Why rank in Python, not in the index:** the match is on folded words, which SQLite cannot compute, and the weights need each term's frequency over the whole lane. Precomputing words per row would change the derived schema and force a rebuild of every index. A search reads each row of a lane once: about 5 ms on the field canon and about 100 ms on 10 000 edges, inside the hook's 5 s cap.
  - Two shortcuts keep it there. `buildplan._fold` drops combining marks with one `str.translate`; the output is the same, checked over every code point. A row's text is split into words only when some form of a term occurs in it as a substring, which skips no match because a word's forms are its prefixes.
- **Rejected alternatives:**
  - (a) *Keep `LIKE` and add stopwords:* still substrings, still no accents, still no ranking.
  - (b) *Rank relevance ahead of the grounded split:* weakly matching grounded facts would trail strongly matching candidates in the lane `/kg-query` presents as fact.
  - (c) *SQLite FTS5 with `remove_diacritics`:* a new virtual table in the derived schema, a rebuild of every index, and a second tokenizer that would disagree with `/kg-build`'s words.
  - (d) *Embeddings:* the razor holds; embeddings measure dispersion, never truth, and a convergence read stays rule-bound.
  - (e) *Expose `verdict_by`, node bodies and verdict notes through `get_node`:* the derived layer omits them by design, and the answer does not need them. `/kg-query` now says a canon note is for the question "why this verdict?".
- **Checked:** two headless `/kg-query` runs on a copy of the field canon, with Bash denied, answered from 9 and 6 tool calls in 40 and 31 s and tried no shell command. The first wrote its `query_graph` text in English, following an English example in the command, and matched 2 nodes. The command now says to write it in the documents' language, and the second run's Spanish text matched 39 nodes.
- **Pinned in:** `tests/test_fix_query_relevance.py`. Against 0.11.4, 23 of its 28 tests fail; the other 5 are Cyrillic matching and four guards. `test_review_r6.py` F6 and `test_review_r9.py` L10 now pin their regressions through the new term extractor.
- **0.11.6, the word limit is stated:** a search uses its first 12 search words (`_QUERY_TERM_CAP`), and through 0.11.5 only `query_terms` showed it. On the field re-run, /kg-query searched `query_graph(text="h1 h2 … h20")` and got h1–h12 without being told why. `/kg-query`, `tools.md`, `docs/ARCHITECTURE.md` and both tool descriptions now state the limit and say to split a longer list over several searches. The limit itself stays, since it bounds the per-row work (review-r6). Pinned in `tests/test_fix_query_word_limit.py`, which ties each stated number to the constant: against 0.11.5, 3 of its 4 tests fail, and the fourth is the engine-side guard.

## The measurement log stays out of the source, and the annotators need no shell (2026-11-10)

- **Decision:** `/kg-eval` and `/kg-experiment` keep everything they write under the project's `.kg/`.
  - Their log is `.kg/PROGRESS.md`.
  - The annotator reads with `Read` and `Grep` and writes its labels as one JSON file with `Write`. It has no shell.
  - `/kg-eval` checks a refinement against the current contract before recommending it.
  - Three deterministic helpers back this:
    - `f4_probe.py fill` writes labels into a sheet;
    - `harness writers` splits a labeled sample by who wrote each edge and by its verdict;
    - `harness legacy-log` notes an earlier version's log that the source still reads.
- **What it fixes:** found on 2026-11-10, in the first field `/kg-eval` (0.11.6, Windows). Its numbers were right: precision 0.84 and α 0.901 both check out against its CSVs.
  - **The log was in the source.** 0.11.4 put the log at `<project>/PROGRESS.md`. The user's source is the project folder, and `SourceSet` reads every `.md` at the top of a source folder. So the log became a ninth document, and the source grew from 84 sections to 85. The next `/kg-build` would have extracted it, and `/kg-experiment`'s `rag` arm and its scoring would have read it as source.
  - **The annotators used the shell.** The annotator had `Read, Grep, Bash`, and its contract said to write the CSV with Bash; its search step even showed a shell `grep`. All three passes read the documents through `grep` and `sed`. Under the user's `blockReadsOutsideWorkingDirectories`, every one of those calls waited for an approval: 74 from the annotators, plus 7 from the command. Each annotator worked six or seven minutes, and for 51 of the run's 56 minutes one of them was waiting.
  - **The advice was stale.** The session recommended four extractor rules that `agents/extractor.md` has carried since 0.8.0–0.11.0. The 13 edges labeled other than `correct` were 9 first-build extractions from before 0.8.0, 3 counter-edges written by adversarial passes and 1 lead written before 0.11.0. Grounding had already rejected 11 of them.
- **Why `.kg/`:** `SourceSet` skips dot entries, and a recursive glob does not descend into a dot folder, so nothing under `.kg/` is ever a source document, whatever the source is. The run's scratch files already lived in `.kg/eval/` and `.kg/experiment/`.
- **Why a note, not a move:** Burgess does not move or delete what it finds in a user's folder. The old log may have been edited, kept on purpose, or already moved.
  - `/kg-experiment` stops on the note: its `rag` arm and its harness read every source document, so the run would take an earlier run's results for source.
  - `/kg-eval` goes on: its annotators read only the documents their rows cite, so the old log reaches it only as one section of the specificity step's corpus.
- **Why JSON and `fill`, not a CSV written by the annotator:** the csv module quotes; a model writing CSV by hand does not always. The labels' notes quote Spanish spans with commas, double quotes and «». A misquoted CSV shifts columns without an error, and `score` would take the shifted cells as labels. A malformed JSON fails at `fill`, which refuses the whole file, so the annotator rewrites it.
  - Without a shell, the annotator needs at most one approval, for its one `Write`, and none in the user's mode.
- **Why `writers` reads the canon:** the marks that tell a counter-edge (`groundplan.ATTACK_MARK`) and a lead (`LEAD_FROM_MARK`) from an extraction live in an edge's notes, which the derived layer omits by design. The canon is read with `ensure_layout=False`, so the read lays nothing out.
- **Why check the contract instead of dating each edge:** the canon does not record which plugin version wrote an edge. Adding that would be a new field on every edge, a canon schema change. The contract check needs nothing new: if the rule an error breaks is already in the contract, the edge predates it.
- **Why a quoted heredoc for the log:** through 0.11.6 the block appended through `<<EOF`, so a backtick in the model's text, such as a relation in code format, ran as a command. The field session escaped its backticks by hand. Now only the date and the graph path are expanded, by `printf`.
- **Rejected alternatives:**
  - (a) *Have `SourceSet` skip a file named `PROGRESS.md`:* a user's own document may have that name. A filename rule would also silently change the projector's input, its signatures and its coverage.
  - (b) *Move the old log into `.kg/` automatically:* see "Why a note".
  - (c) *Keep Bash and tell the annotator to read only with `Read` and `Grep`:* writing the CSV would still need the shell, and the field annotators had `Grep` and still reached for shell `grep`.
  - (d) *Let the annotator write the CSV with `Write`:* see "Why JSON".
  - (e) *Add writer and verdict columns to the sheet:* the annotators read the sheet, and a verdict column would unblind them.
  - (f) *Add the writer to `graph.json`:* it would change the derived schema and the index's table for one measurement.
- **Checked:** `writers` and `legacy-log` were run read-only on the field data, and the run wrote nothing to the project.
  - `writers` reproduced the split found by hand:
    - by writer: extractor 54 of 63 correct, lead 10 of 11, counter-edge 3 of 6;
    - by verdict: grounded 59 of 61, rejected 8 of 19;
    - the same 13 edges listed.
  - `legacy-log` named the field's `PROGRESS.md`.
- **Checked end to end:** a headless `/kg-build`, then `/kg-eval`, on the demo source copied into a scratch project that is its own source, with an old `PROGRESS.md` planted at its top.
  - Each annotator made two `Read`s and one `Write`, and no shell call. `fill` took all three files at the first try.
  - The command ran 5 shell steps and had no permission denial.
  - Its first step printed the note, and the answer passed it on. The old file kept its bytes, and the new log landed in `.kg/PROGRESS.md` with its backticks as written.
  - Cost: $0.94.
- **Pinned in:** `tests/test_fix_eval_log_and_annotator.py`. Against 0.11.6, 22 of its 46 tests fail. The other 24 already held there: the files that never named the old path, the `SourceSet` behaviour and the extractor rules. `tests/test_fix_field_eval_experiment.py` moves its log path under `.kg/`, and the annotator leaves its "resolves Python first" check, since it has no shell.

## The experiment says which columns measured nothing, and its evaluator needs no shell (2026-11-10)

- **Decision:** `/kg-experiment` keeps its verdict rules and makes the run around them honest and repeatable.
  - `harness ideation` adds `guard_probe` and `caveats`: a plain sentence for each column that could not tell the arms apart in the run. The verdict strings do not change with them.
  - The tokenizer behind every harness count and the projector's node specificity reads Unicode letters. `PROJECTION_RULES` "3" rebuilds an index built under the ASCII one.
  - `harness rag-slices` builds the `rag` arm's passages deterministically: BM25 over the source's paragraphs, accents folded, within the graph arm's 2000-token budget. The command runs it in Step 1b, and the LightRAG helper too when that arm is enabled.
  - The kg-evaluator has `Read`, `Write` and its three MCP tools: no shell and no `Grep`. It writes every control answer before any tool call, answers each other arm from that arm's context only, and takes both generate slates from one `kg_generate` call.
- **What it fixes:** found on 2026-11-10, in the first field `/kg-experiment` (0.11.7, Windows; eight Spanish documents, 445,018 characters). The numbers were right: the score file reproduced exactly from a copy. All three verdicts were negative.
  - **unsupported_rate was 0.0 in every arm and measured nothing.** The guard calls a sentence supported when any of its first three long words occurs anywhere in the source. "El sistema Zorblax de Quantifex redujo las reversiones un 93 % en 2019" passed, and so did an English version; on the 2,741-character demo corpus both are caught.
  - **utility was 0.0 everywhere.** Its markers are English, and since 0.11.4 the prompts are drafted in the corpus's language.
  - **The tokenizer cut words at their first letter outside ASCII.** "revisión" scored as "revisi", in every idea and in 214 of 425 node labels.
  - **The evaluator used the shell for everything a file tool or the engine could do.** It had no `Write`, so it wrote through heredocs, and two of 25 KB failed to parse. It built the `rag` arm with its own retrieval script, which crashed twice on cp1252. That made 14 shell calls and 9 approvals; one waited 26 minutes.
  - **Its procedure opened by reading the source**, before the control pass that must use no file.
- **Why caveats, not a new guard:** a stricter lexical guard changes what the experiment measures. Requiring every key term to occur in the source would count a genuinely novel term as unsupported, and novelty is what the experiment rewards. Which comparison the headline verdict should make is open, and so is how support should be judged. The control arm's novelty is measured against a source it never sees, while the graph arm's spans are verbatim quotes of it; on the field run control won novelty on 12 of 12 prompts, and graph beat rag on 11 of 12. Until that is decided, the harness keeps the rules and says when one of them could not act.
- **Why this probe:** it is the run's own sentences, so it needs no word list and works in any language. Replacing each sentence's first long word with an invented one turns it into the arm's own claim about one invented thing, and the guard's job is to catch exactly that. The 0.9 threshold sits between the field run (0.979) and English ideas on the demo corpus (0.83 for ideas written from its text, 0.27 for ideas written without it, 0.57 pooled), where the guard did tell the two sets apart (0.08 against 0.54).
- **Why BM25:** it is the standard flat-retrieval baseline, deterministic, and needs no stopword list (IDF discounts the words every passage has) or stemmer, so it is equally naive in any language. Query terms are summed in sorted order so the floating-point sum, and so the ranking, never depends on the hash seed. Passages are paragraphs: a heading stays with the paragraph after it, and a paragraph longer than 1,200 characters is cut at line, then word boundaries, so no line the evaluator reads is long. The files hold no scores; the D1 run found numbers in a generator's context leaking into its ideas.
- **Why one `kg_generate` slate for both generate arms:** the `dpp_verdict` compares one candidate set in two orders (I5). `kg_context`'s stored `hypotheses[]` come from earlier `/kg-generate` runs, and the DPP arm's `kg_generate(dpp=true)` call cannot reorder them.
- **Why the tokenizer change is safe:** on ASCII text the two patterns find the same words. On the field graph, re-projected under both, 158 node specificities changed (median 0.3 %), while the specificity gate (off, churn 0.0, the same top five), the top ten weighted bridges and `kg_generate(all, k=12)`'s 51 candidates in order did not. The field ideation numbers moved by at most 0.007, and no verdict changed.
- **Rejected alternatives:**
  - (a) *Add Spanish utility markers:* every corpus language would need its own list, and utility is in no verdict. The caveat is enough.
  - (b) *Keep the evaluator's `Grep` for the rag arm:* retrieval by the model is what made the arm unrepeatable, and reading the source for any other arm gives it context the comparison does not account for.
  - (c) *A fresh generator subagent per prompt, as the D1 run used, for real blindness:* it changes the method and costs twelve subagents. It belongs with the verdict decision.
  - (d) *Make `rag-slices` an MCP tool so its step needs no approval:* a new tool on the trust boundary for one measurement. The command already runs shell steps, and this adds one.
    - *Addendum (2026-11-26):* reversed. Under `permissions.blockReadsOutsideWorkingDirectories` a shell step that
      names the plugin's folder needs a person every time, and the auto mode cannot answer for them; see "The
      measurement commands run their steps in the engine" (2026-11-26).
  - (e) *Stem or lemmatize for retrieval:* language-specific, and the `rag` arm is meant to be naive.
- **Checked:** on copies of the field data, read-only.
  - The new harness flags the field run: 140 of 143 probes passed, and utility had no marker.
  - `rag-slices` on the twelve field prompts found 7 to 14 passages each, from all eight documents. For the selection-bias prompt the first passage is the source's own paragraph on it.
- **Not checked end to end:** the headless `/kg-experiment` could not start, because the CLI's login had expired.
- **Pinned in:** `tests/test_fix_experiment_measurement.py`. Against 0.11.7, 34 of its 36 tests fail; the other 2 check that ASCII text tokenizes as before. `tests/test_fix_field_eval_experiment.py` drops the evaluator from its "resolves Python first" check and moves its LightRAG `--source` check to the command.

## Measurement subagents read blind (2026-11-11)

- **Decision:** the PreToolUse precontext hook injects nothing:
  - into a call made by the `kg-evaluator` or the `kg-annotator` subagent. It reads the caller from the hook input's `agent_type`, the part after the plugin prefix.
  - into a Read, Grep or Glob whose target lies under the project's `.kg/`.
  - Every other call is served as before.
- **What it fixes:** found on 2026-11-10 by the kg-evaluator itself, in the second field `/kg-experiment` (0.11.8, Windows).
  - Four of its fourteen Reads came back with grounded edges and the failure counter attached:
    - the prompt file, read before the control answers that must see no context;
    - the `rag` arm's passage files 08, 11 and 12.
  - The hook's query is the file's stem, and "prompts-<run>" and "08" matched edges. 0.11.8 had widened the path by turning the `rag` arm's context into files the evaluator reads.
  - The kg-annotator reads the source documents it labels, and the edges attached there carry the grounding verdicts that `/kg-eval` keeps from it (0.11.7: a verdict column would unblind it).
- **Why by agent type:** Claude Code's hook input carries `agent_id` and `agent_type` when a subagent made the call, and neither on the main thread. That is its documented way to tell the two apart (2.1.316's input schema). A plugin's agent type is `<plugin>:<name>`, so the rule compares the name after the last colon, and the plugin prefix does not matter. Only the two measurement agents are named:
  - The hook's injection is the plugin's design for exploration, and the user's other subagents and Burgess's grounders get no less than before. Whether a grounder should judge with graph context attached is a separate question that no field report has raised.
- **Why also `.kg/`:** it covers a Claude Code too old to name the caller, and a main session reading a run's files.
  - Everything under `.kg/` is Burgess's own working state: prompts, `rag` passages, eval sheets and labels, the log, the divergence archives. It is never the project's knowledge, so context attached there is noise at best.
  - Only the project's own `.kg/` counts. A relative path resolves against the session's folder, and a Glob's pattern counts by its literal head.
- **Rejected alternatives:**
  - (a) *Silence the hook for every subagent:* it would change what other plugins' and the user's own subagents see, for a problem only measurement has.
  - (b) *Tell the evaluator to ignore attached context:* it cannot unsee it, and the control answers are written after the prompt file is read.
  - (c) *Give the evaluator its prompts in the brief instead of a file:* the `rag` passages would still be files, and the annotator's documents too.
  - (d) *An environment switch the command sets:* a slash command cannot set the environment of the hooks its subagents trigger.
- **Checked:**
  - The hook input schema (`agent_id` and `agent_type`) was read from the Claude Code 2.1.316 binary.
  - The field run's evaluator transcript shows the four attachments and which Reads they rode on.
  - The Windows install runs 2.1.322.
- **Pinned in:** `tests/test_fix_precontext_blind_reads.py`. Against 0.11.8, 8 of its 13 tests fail. The other 5 check calls that were already served.

## A release that only bumps the version leaves the engine venv current (2026-11-11)

- **Decision:** `bootstrap.compute_stamp` hashes `pyproject.toml` without `[project]`'s version line, and with its line endings made LF. `SCHEMA` goes to "2".
- **What it fixes:** found on 2026-11-11, in the first Windows session after the 0.11.9 update.
  - Its MCP server connected after 29,554 ms, against Claude Code's 30 s `MCP_TIMEOUT` default. The launcher found the venv stale and waited 18 s for a rebuild (`stampFresh` → `waitUntilReady`), and the engine then took 11 s to answer.
  - The rebuild installed nothing (`uv sync`: "Checked 57 packages"). The stamp had hashed the whole file, and the version line is the one line every release changes.
  - Read-only on that machine, `bootstrap.py --check` passed with the 0.11.9 copy and failed with the 0.11.8 one.
  - Over the 30 s, the session starts without the Burgess tools until the user reconnects the server in `/mcp`.
- **Why only the version line:** it is the only part of the file that changes without changing what the venv installs.
  - `kg_engine` is read off PYTHONPATH. With uv it is never installed (`uv sync --no-install-project`).
  - The pip fallback does install a copy into site-packages, but `PYTHONPATH=<plugin>/scripts` shadows it and nothing reads its metadata. So an older copy left there by a version-only release is never run.
  - Every other line stays in the hash, `[tool.*]` tables included, even where they do not affect the install. A false rebuild costs a slow first session; a missed one costs a broken engine.
  - The table scope follows `bump_version.py`'s own discipline: only the `[project]` table's `version` key is dropped. A header of either form moves the cursor, so an array of tables cannot inherit `[project]`.
- **Why LF:** the Windows marketplace clone checks text files out with CRLF. A clone made with other git settings would otherwise change the stamp without changing a byte that matters.
- **Why bump SCHEMA:** the hashed content changes for every existing venv anyway. "2" says so where the next reader looks, and keeps a stamp written the old way from ever matching. The cost is one more rebuild, on the first session after this update. From then on, a release with the same dependencies starts without one.
- **Rejected alternatives:**
  - (a) *Hash only `dependencies` and `requires-python`, parsed with `tomllib`:* `tomllib` is not in Python 3.10, which bootstrap supports, and a parsed subset can miss an input such as the build system or an extra.
  - (b) *Raise the launcher's wait or the engine-start reserve:* the window is Claude Code's `MCP_TIMEOUT`, not ours, and the rebuild had nothing to do.
  - (c) *Accept the previous release's stamp during a transition:* the old stamp hashed a version we cannot know, so there is nothing to compare.
- **Checked:** `bootstrap.py --check` on the Windows venv, read-only, with the 0.11.8 and 0.11.9 copies, and the timings in `provision.log`, `server.log` and the session's MCP log.
- **Pinned in:** `tests/test_fix_stamp_ignores_version.py`. Against 0.11.9, 5 of its 14 tests fail. The other 9 check inputs that already moved the stamp.

## The experiment compares grounded novelty prompt by prompt, behind an instrument check (2026-11-11)

- **Decision:** `harness ideation` scores each idea's grounded novelty (novelty × support) and decides each
  pre-declared pair prompt by prompt with a one-sided sign test at 5 %. The headline is graph vs rag. An
  instrument check (rag's support ≥ control's + 0.10) gates every verdict. The method, its revision before
  scoring and its retroactive results are in `docs/fusion/EXPERIMENT.md` ("Stage 8 method, 0.12.0").
- **What it fixes:** three field runs (2026-11-10/11, Windows, eight Spanish documents) gave the same negative
  headline under a rule that could not give another:
  - graph had to match control's novelty, measured from a source control never sees;
  - the guard was blind on a large corpus;
  - pooled single numbers let 0.003 decide.
- **Why graph vs rag as the headline:** both arms get the same source and budget, and the command's own text
  had called rag "the honest comparison". Control stays as a second verdict on the same measure.
- **Why novelty × support:** it rewards leaving the source's wording without leaving its terms. Control pays
  for inventing, and rag for copying.
- **Why support by stem, over the whole source, weighted by IDF:** decided before any field scoring, on the demo
  corpus and synthetic Spanish sentences.
  - **Whole words:** a single unused inflection ("compararía") took the highest weight and read as invention.
  - **One paragraph:** requiring the terms to meet in one paragraph penalized ideas that link two parts of the
    source, which the graph arm exists to produce.
  - IDF still makes an invented term cost the most. The probe measured 0.155–0.162 of support lost per invented
    term on the field runs.
- **Why the sign test:** D1 already decided per prompt (10 of 12). The test makes that threshold a stated
  significance level, and makes "too few prompts" explicit below five.
- **Why an instrument check, and why it decides "not measured":** a support score that cannot tell rag from
  control cannot carry a verdict that depends on it. Saying so is the honest outcome, and through 0.11.x a
  "did NOT clearly beat" stood in that place.
- **Result:** the check failed on all three field runs (gaps 0.048, 0.022, 0.049). On this corpus an
  uninformed writer uses the source's vocabulary for 92–94 % of its key-term weight. Every verdict reads "not
  measured". The prompt-by-prompt counts are recorded but are not verdicts: graph vs rag 9, 7 and 8 of 12;
  graph+generate vs graph 10, 6 and 12 of 12.
- **Rejected alternatives:**
  - (a) *Keep the 0.11.x rule with caveats (0.11.8):* it stays structurally negative.
  - (b) *Local co-occurrence support:* biased against connecting ideas (see the revision); it would need its own
    protocol, declared before new runs.
  - (c) *Lower the check's 0.10 after seeing 0.05:* that would fit the instrument to the data.
  - (d) *A blinded LLM judge now:* it is the next step, but it is not deterministic, it costs about twelve
    subagents a run, and the user chose the lexical method first.
- **Pinned in:** `tests/test_fix_grounded_novelty.py`. `tests/test_fix_experiment_measurement.py` moves its
  0.11.8 blind-guard pins onto the replacement. `tests/fusion/test_experiment_arm.py` and
  `tests/test_harness.py` follow the new rule and keys.

## Blind subagents start without the project's instructions and memory (2026-11-11)

- **Decision:** `kg-evaluator`, `kg-judge` and `kg-annotator` declare `omitClaudeMd: true` in their frontmatter.
  Claude Code then starts them without the user, project and local CLAUDE.md files and without its auto-memory
  index (`MEMORY.md`); managed policy files still reach them. The judge's prompt no longer says how the ideas
  were written or that controls exist.
- **What it fixes:** found on 2026-11-11 while reviewing the first field `/kg-experiment` on 0.13.1 (Windows).
  - Claude Code hands every subagent those files and the memory index by default, in an `instructions`
    attachment. The field session saves each run's results in its memory.
  - In the first judged run (0.13.0), all twelve judges and both evaluator passes received the index line "5
    runs of the 5-arm ideation on the Spanish prompts…: graph never beat control".
  - In the first 0.13.1 run, the evaluator received the judges' verdict: "graph loses to rag 3/9, beats control
    11/1".
  - The pilots' judges, started from the development session, received the repository's CLAUDE.md and that
    session's memory index. In the third pilot the index reported the first pilot's "decoy caught 12/12".
  - The annotators get the same index, which names an edge and how the three coders of an earlier eval
    labelled it.
  - Separately, 0.13.0's judge prompt said "some were written with help, some without, and two are controls
    planted to check you". The command forbids telling a judge that controls exist, and the pilots' prompts
    said only that the judge did not know who wrote the ideas or how. The release's byte-for-byte check covered
    the packets and the aggregation, not the prompt.
- **Why the frontmatter key:** it is Claude Code's own switch for an agent "that takes everything it needs from
  the delegation prompt", read from a plugin agent's file. Claude Code's built-in Explore and web-fetch agents
  use it, and so does Anthropic's claude-test plugin. It removes the memory index along with the instruction
  files.
- **Why only the measurement agents:** the extractor, the grounders and the generator may follow a project's
  CLAUDE.md. Whether stale memory notes should keep reaching the grounders (2026-11-08) is a separate decision,
  not taken here.
- **Rejected alternatives:**
  - (a) *Ask the session not to save results in memory:* the memory belongs to the user's session, its index
    already holds the results, and a command's rule does not bind other sessions.
  - (b) *Tell the blind agents to ignore their context:* they cannot unsee it (as in 0.11.9's (b)).
  - (c) *Turn auto memory off:* a user setting, not the plugin's, and it leaves the CLAUDE.md files in place.
- **Checked:** headless on Claude Code 2.1.316 and 2.1.321, with a throwaway plugin holding copies of the three
  agent files and of the judge without the key. The project had a CLAUDE.md marker and a memory marker.
  - The judge without the key received both markers in its `instructions` attachment and named both.
  - The three agents received no attachment, named neither, and their transcripts hold neither.
  - The Windows install runs 2.1.322, whose binary carries the key.
- **What it leaves on record:** the first judged run's verdict stands as recorded, with these caveats.
  `docs/fusion/EXPERIMENT.md` says what each pilot and run could see.
- **Pinned in:** `tests/test_fix_blind_memory.py`. Against 0.13.1, 2 of its 3 tests fail. The third pins that
  the other agents keep the project's instructions.

## Commands are named the way Claude Code runs them, and --judge states its field cost (2026-11-12)

- **Decision:** every text a user or the model reads names a command in full: `/burgess:kg-build`, not
  `/kg-build`. That covers:
  - the current docs: README, TUTORIAL, CLAUDE.md, `docs/COMMANDS.md`, MIGRATION and ARCHITECTURE;
  - the command files, the operating-guide skill and its references, and `plugin.json`'s option descriptions;
  - the engine's MCP tool descriptions, and the strings it returns or prints.

  The cost of `--judge` is restated from the field.
- **What it fixes:** found on 2026-11-11 around the clean `--judge` replication (Windows, Claude Code 2.1.322).
  - `/kg-experiment --judge` answered "Unknown command: /kg-experiment", and `/burgess:kg-experiment --judge`
    ran. Every command the field sessions ran, in every transcript, was in the full form.
  - The plugin named its commands in the short form, and the field session copied it. In its messages to the
    user it wrote the short form 105 times and the full form 4 times, so its advice to "run /kg-ground" led to
    the error.
  - The command, the README and the command reference said `--judge` costs about 1.5 million tokens for 12
    prompts. That was the third pilot's count, and its judges were general-purpose agents started from the
    development session with its tools and instructions.
  - The field's kg-judges end with 60,000–80,000 tokens of context each. Twelve came to 815,072 and 827,891 on
    two runs, counted the same way. Of what a run processes, about 0.8 million tokens are new and about 1.3
    million are read back from the prompt cache.
- **What keeps the short form, and why:**
  - code comments, and docstrings no model reads: nobody types a command from them;
  - the historical records (CHANGELOG entries before 0.13.3, `docs/fusion/*`), which keep what was written then;
  - the subagents' prompts. None tells the user what to type, and the measurement agents' text stays as the
    experiment measured it.
  - the header `## /kg-eval — <date>` that `/kg-eval` writes to its log. The earlier entries share that format,
    and `tests/test_fix_eval_log_and_annotator.py` pins it.
- **The command reference's contents:** GitHub drops `/` and `:` from a heading's anchor, so a
  `/burgess:kg-build` heading lands at `#burgesskg-build`. The links now point there.
- **Rejected alternatives:**
  - (a) *Fix only the README and the command reference:* the session tells the user what to type from the
    command files, the skill and the engine's messages, so the error would come back from there.
  - (b) *Name both forms:* the short one does not run on the field's Claude Code, so a doc that offers it invites
    the error.
  - (c) *Rename every mention, comments and records included:* a comment names a command for a developer, and a
    record keeps its words.
- **Pinned in:** `tests/test_fix_command_names_and_judge_cost.py`. Against 0.13.2, 6 of its 7 tests fail. The
  seventh pins that only the log header keeps the short form.

## Grounders start without the project's instructions and memory (2026-11-12)

- **Decision:** `kg-grounder` and `kg-adversarial-grounder` declare `omitClaudeMd: true`, as the measurement
  agents have since 0.13.2. Claude Code starts them without the user, project and local CLAUDE.md files and
  without its auto-memory index; managed policy files still reach them.
- **What it fixes:** the 0.13.2 entry left the grounders as a separate decision. Found on 2026-11-12 (Windows,
  0.13.3):
  - `/burgess:kg-ground tasas-radar` asked a grounder for a fresh verdict on a grounded edge that the
    2026-11-10 eval had flagged. The session's brief gave the edge's id only. The project has no CLAUDE.md, so
    the grounder's `instructions` attachment held the memory index alone, and its line on that eval read
    "tasas-radar edge flagged as confounded_by by all 3 coders". The verdict agreed with them.
  - The same day, attacking `radar-meta`, the adversarial grounder justified writing `confounded_by` with that
    note.
  - On 2026-11-08 a grounder opened the user's memory note on grounder rules by itself and applied a cue no
    contract had (the entry on connectives, 2026-11-08).
- **Why it takes nothing a verdict needs:** the rules the user settled live in the grounder's contract:
  `enables` versus `grounds`, the 0.11.0 confound rule, a table row read under its header, and each end being
  what its span names. The command has sent ids, not rules, since 0.8.1. What the memory adds is what earlier
  passes and evals concluded, which a fresh verdict must not lean on.
- **Why not the extractor and the generator:** they write candidates that only a grounder can promote, and a
  project's CLAUDE.md may say how its sources are to be read.
- **What it does not stop:** a grounder with Read could still open a memory note whose path it knew, as one did
  on 2026-11-08. Without the index it is not given the path, and the `/burgess:kg-ground` brief tells
  `kg-grounder` not to read files.
- **Rejected alternatives:**
  - (a) *Tell the grounder to ignore its context:* it cannot unsee it (0.11.9's (b), 0.13.2's (b)).
  - (b) *Ask the session to keep verdicts out of its memory:* the memory belongs to the user's session, and its
    index already holds them.
- **What it leaves on record:** the re-judged edge's verdict (`rejected`, `wrong-relation`, with a
  `confounded_by` lead) stands on its own reasoning, which follows the 0.11.0 rule. It does not confirm the
  coders independently.
- **Pinned in:** `tests/test_fix_grounders_without_memory.py`. Against 0.13.3, 2 of its 3 tests fail. The third
  pins the premise that the contract carries the settled rules.

## The attack brief names the weapons the adversarial contract names (2026-11-12)

- **Decision:** `/burgess:kg-ground`'s brief asks the adversarial grounder for counter-edges typed by the weapon
  their span states: `attacked_by`, `confounded_by` or `collapses_into`, as its contract defines them. The
  command's account of the attack stage, its report line, the agent's description and opening, ARCHITECTURE.md
  and the skill say the same.
- **What it fixes:** the brief said "Write attacked_by counter-edges (relation: attacked_by)", while the contract
  (its step 2b) lets the pack vocabulary name the weapon. On 2026-11-12 the grounder attacked `radar-meta` on 0.13.3
  and again on 0.13.4.
  - Both times it wrote a `confounded_by` counter-edge: Meta grading its own system, then RADAR's low and medium
    complexity making the compared populations unlike.
  - It explained the departure each time, and both edges were grounded.
  - That morning an `attacked_by` edge stating such a bias had been rejected as `wrong-relation`, and its lead
    re-wrote it as `confounded_by`.
- **Why the contract wins:** a grounder judges a counter-edge by the relation its span states, and rejects it as
  `wrong-relation` otherwise. The user's 0.11.0 rule files any bias of a figure under `confounded_by`. A brief that
  asks for `attacked_by` alone invites counter-edges the next pass rejects, or a departure every report must
  explain.
- **What does not change:** a hub's attack mark is the `counter-edge (adversarial pass, hub <id>)` opening of the
  notes, read whatever the relation (`groundplan.attacked_hub`). A grounded counter-edge of any weapon keeps its
  hub attacked.
- **Pinned in:** `tests/test_fix_attack_brief_weapons.py`. Against 0.13.4, 2 of its 6 tests fail. The other 4 pin
  what already held: the contract's weapons, the pack's declarations, and the mark for each weapon.
- **Finished in 0.13.6 (2026-11-12):** the first attack on 0.13.5 followed the new brief. It wrote one
  `confounded_by` counter-edge on `radar-meta` and had no departure to explain.
  - A sweep after it found six places 0.13.5 had missed, all describing counter-edges as `attacked_by` alone:
    the command's invariants, the contract's item 3, the skill's `contract.md` and `tools.md` references,
    `/burgess:kg-query`'s "enumerate adversarial edges", and a comment in `projector.py`. They now name the three
    weapons or say "counter-edge".
  - Some of them also read as if the counter-edge itself were stamped `failed`, against the contract's item 4.
    The references and item 3 now put `failed` only on a claim a counter-edge genuinely refutes.
  - The same test file pins the rest of the text: it has 9 tests, and against 0.13.5 the 3 new ones fail.

## A section an extraction wrote no edge from is recorded, so later builds skip it (2026-11-12)

- **Decision:** a new tool, `kg_record_edgeless_section(source_file, section, note)`.
  - **Who calls it.** The extractor, when it finishes a `/burgess:kg-build` section without writing an edge from
    it, whether it wrote nodes or nothing at all. Its note says in a sentence why.
  - **What the engine does.** It refuses a section that a span-present edge already quotes. Otherwise it appends
    one fsync'd JSON line, `{file, section, title, text_sha256, vocabulary_sha256, at, note}`, to
    `<project>/.kg-edgeless-sections.jsonl` (`canon.EDGELESS_SECTIONS`) under the writer lease.
  - **What the plan does.** `kg_build_plan` reads the ledger fail-open (`buildplan.edgeless_records`). It marks
    an uncovered section `edgeless` while a record matches three things: its file, the digest of its normalized
    text, and the digest of the pack's node and edge type names.
  - **The counts.** `sections_uncovered` and `waves` count only the sections to extract, and `sections_edgeless`
    the others.
- **Bug it fixes:** every build extracted again the sections that hold nothing (field report on 0.13.6).
  - **The first build.** The build that made the field canon, on 2026-11-07, extracted all 84 sections of eight
    documents, and 19 of its extractors wrote no edge. They were the six «Fuentes» lists, a vocabulary, a
    checklist and eleven others. Six of the extractors sent a `kg_write` with no node and no edge, two sent none,
    and eleven wrote nodes alone (the vocabulary wrote ten).
  - **Coverage is the build's only memory,** and a section with no edge never gets covered. So on 2026-11-12 a
    plain build planned 18 of those sections again, three waves of extractors to read the same text. The 19th
    had gained an edge since.
  - **Only the session's memory note stopped it.** The session asked the user, who chose to launch none. A
    session without that note would have launched all 18.
- **Why a ledger beside the canon:** as with the attack ledger (0.10.0), the record says what the engine did, not
  what the source says.
  - A marker node or edge would enter the graph as a claim about the source.
  - A mark in the source document would edit the user's text.
- **Why the extractor records it:** the extractor knows whether it found nothing, or had its edges rejected.
  Only the first deserves a record. That is 0.10.0's reason for rejecting its alternative (b). The engine's check
  catches the one mistake it can see: a section already covered.
- **Why two digests:** a record has to stop applying when what the extraction read changes.
  - **The text.** A new paragraph can state a relation. The digest is taken over the normalized text that
    coverage reads, so a section that only moved to another number keeps its record.
  - **The pack's types.** A type added later can make a relation in the section writable. Until 0.8.0 added
    `enables`, a span saying what makes something possible had no relation to go under. Only the type names
    count, in any order, so a change to the glossary or to the divergence settings brings no section back.
- **Rejected alternatives:**
  - (a) *Infer it from `kg_section` calls:* a section that was served but is still uncovered may be one whose
    extractor failed, stopped, or had every edge rejected. Recording it would hide a section that holds edges.
  - (b) *Have the orchestrator record it from the extractor's report:* the orchestrator would read the reason out
    of a report, as 0.10.0 found for attacks. It would also be the orchestrator's first write tool.
  - (c) *A skip list the user keeps:* the user would have to name the sections and keep the list in step with the
    source. And it is not what happened: the extraction ran and found nothing.
  - (d) *A flag to extract the recorded sections again:* nothing in the field asks for it. Deleting the ledger
    does it, and a changed text or pack does it by itself.
- **Accepted trade-offs:**
  - The record depends on the extractor calling the tool. A section whose extractor skips it is offered again,
    as in 0.13.6, and re-launched at most once in a run.
  - A record vouches for nothing. Another extraction might find an edge the recorded one missed. The first of the
    three field builds of 2026-11-07 had `kg_write` accept edges from at least eight of these sections, two
    «Fuentes» lists among them. That canon was emptied before the second build, and no grounder judged those
    edges.
    Neither a new extractor contract nor a new model ends a record. Deleting the ledger does.
  - The ledger is per machine, like the attack ledger: a clone without it extracts those sections once more.
  - Sections extracted before 0.14.0 have no record. On the field canon, the first plain build after the update
    extracts the 18 sections once more, and each extractor records its own.
  - The headless backend (`kg_engine.backend`) extracts every section on every run. It neither reads nor writes
    the ledger.
- **Pinned in:** `tests/test_fix_edgeless_sections.py` (29 tests). Against 0.13.6 the file cannot be imported:
  the tool, the ledger and the digests are all new.
  - **Checked end to end:** one headless `/burgess:kg-build`, in auto mode with Claude Code 2.1.316, on a
    scratch document of three sections: an argued paragraph, a glossary and a list of sources. The argued
    section's extractor wrote one `enables` edge. The other two wrote nothing and recorded their sections. The
    next plan had nothing left to extract. No permission was denied and no shell command ran.

## A record of an edgeless section needs a read, and a judged relation leaves its section to record (2026-11-13)

- **Decision:** two rules around `kg_record_edgeless_section`, one in the engine and one in the extractor's
  contract.
  - **A record needs a read.** The engine keeps in memory the digest of every section text that `kg_section`
    served since it started (`KGEngine._sections_read`), leads reads aside. `kg_record_edgeless_section` refuses
    a section whose current text is not among them, with "no read stands behind the record". The digest it
    stores is the one that read saw.
  - **A judged relation is nothing new.** The extractor records a section when every edge it wrote came back
    QUARANTINED as `collapses-into-known-failure` or `collapses-into-known-verdict`, and names the edge in the
    note. It neither retries that edge nor renames an end to get past the check.
  - **The orchestrator never records.** `/burgess:kg-build` says that only the extractor that read a section
    records it, and that the orchestrator never calls the tool or offers to.
- **Bugs it fixes** (field report on 0.14.0, its first plain build, 2026-11-13):
  - **An offer to record unread sections.**
    - The plan listed 18 sections, last read on 2026-11-07, a day before 0.8.0 added `enables`.
    - The orchestrator loaded the tool through ToolSearch and offered the user to record all 18 itself. The
      user did not choose it.
    - Each record would have paired the section's text with a pack it was never read under. That is the case
      the vocabulary digest exists to rule out.
    - When the 18 were read, four of them gave an edge, one of them an `enables` edge.
  - **A section offered forever.**
    - Del LLM §3 restates `mecanismo defends_against deficit-del-modelo`. That edge was rejected on 2026-11-09,
      as vague, from §2's span.
    - The quarantine left §3 uncovered, and 0.14.0's "not after rejections" left it unrecorded.
    - The orchestrator's report said that every plan would list it again.
- **Why the engine checks for a read:** text alone did not hold.
  - 0.14.0's contract already gave the record to the extractor, and the build command does not declare the
    tool. The orchestrator found it and offered it anyway.
  - MCP tells the engine nothing about who calls, so a read is the one fact the engine can tie a record to. The
    check is cheap and rule-bound.
  - **Keyed by the text's digest,** so a record attests the text that was read. A source edited between the
    read and the record waits for a new read.
  - **Leads reads do not count.** A leads read writes a rejected claim's leads, and the contract already keeps
    leads mode from recording.
  - **In memory,** like the write cache. After a restart, a record waits for the extractor to read its section
    again.
- **Why the extractor records a judged relation's section:**
  - A quarantine against a judged edge is final (`retryable: false`). The edge is already in the canon, with
    its verdict and its own span, so a new read can only propose it again.
  - Unlike a rejection, nothing the extractor can fix makes the edge writable.
  - The note names the edge, so the record hides nothing.
- **Rejected alternatives:**
  - (a) *Text only:* 0.14.0's text already implied the rule and did not stop the offer.
  - (b) *Tell the orchestrator from an extractor by the caller:* MCP gives the server no caller identity, and
    the subagents share their session's server.
  - (c) *Persist the reads:* a read from another session or another day would then vouch for a record that no
    read in this run stands behind.
  - (d) *Count the judged edge as coverage of the section:* coverage is the spans that quote a section. A
    quarantined edge quotes nothing, and the judged edge's span lies in another section.
  - (e) *Have `kg_write` record the section when it quarantines a judged edge:* the write does not know the
    section, and the extractor may still have other relations to write from it. The decision stays the
    extractor's, as 0.14.0 put it.
  - 0.14.0's alternative (a), inferring a record from reads, stays rejected. A read is now necessary for a
    record, not sufficient.
- **Accepted trade-offs:**
  - The check cannot tell the orchestrator from an extractor. An orchestrator that called `kg_section` first
    would pass. The command forbids recording, and such a call would at least be a read of the text.
  - An engine restart between an extractor's read and its record costs one more read.
  - A section recorded for a judged relation stays out of the plan if that edge's verdict later changes. Nothing
    is lost, because the edge keeps its own span, and a re-judgment works on the edge, not on the section.
- **Pinned in:** `tests/test_fix_edgeless_record_rules.py` (14 tests). Against 0.14.0, 10 of them fail. The 4
  that pass pin what 0.14.0 already did: a reader's record, the order of the errors, and the record after either
  quarantine.
  - **Checked end to end:** one headless `/burgess:kg-build`, in auto mode with Claude Code 2.1.316, on a
    scratch project that reproduced the field case.
    - The project had three sections: a premise, a glossary restating it, and a list of sources. Its canon held
      the premise's edge as rejected.
    - The glossary's extractor wrote the judged edge again, which was quarantined as
      `collapses-into-known-failure`. It then recorded its section, naming the edge.
    - The sources' extractor recorded its section.
    - The orchestrator never called the record tool, and the next plan had nothing left to extract.
    - No permission was denied and no shell command ran.

## The extractor starts without the project's instructions and memory (2026-11-13)

- **Decision:** `kg-extractor` declares `omitClaudeMd: true`.
  - Claude Code starts it without the user, project and local CLAUDE.md files, and without the auto-memory index.
  - Its contract says that its facts come from the section and from `kg_write`'s answers. It sends a relation
    even when it believes the canon holds it.
- **Bug it fixes** (field report on 0.14.1, 2026-11-13):
  - The plan held one section, Del LLM §3, whose one relation the canon holds as rejected. The session's memory
    index said so, in a line written after the previous build.
  - The extractor read the section, then, "by my notes", sent no `kg_write` and recorded the section. Its note
    could not name the edge, because no quarantine had returned its id.
  - The note was right. A wrong or stale one would have kept a writable relation out of the graph for good.
- **Why the extractor now, when 0.13.4 left it out:** 0.13.4 kept the extractor and the generator on the
  project's instructions, because they write candidates and the grounders filter them.
  - 0.14.0 broke that premise for the extractor. An extraction that writes nothing is recorded, and the plan
    stops offering the section.
  - An omission is therefore final in a way a bad candidate is not, and no grounder ever sees it.
- **Why not the generator:** it writes into the hypothesized lane, and every hypothesis goes through grounding.
  Nothing it writes ends a section's extraction.
- **Rejected alternatives:**
  - (a) *Text only.* 0.10.0's contract already said not to take a rule from a note. The field extractor took a
    fact, not a rule, and the index came with its launch, unasked.
  - (b) *Have the engine refuse a record that no `kg_write` from the same read preceded.* Most edgeless sections
    (bibliographies, glossaries) rightly send no write, so the engine cannot tell a skip from a section with
    nothing in it.
  - (c) *Keep the memory and have the orchestrator write notes that say nothing about sections.* The notes are
    the field session's own, written by a model, and Burgess cannot police them.
- **Accepted trade-offs:**
  - Extraction guidance in a project's CLAUDE.md no longer reaches the extractor. Nothing in Burgess relies on
    it: extraction follows the pack and the contract.
  - Managed policy files still reach the extractor, as they reach the grounders.
  - A note can still be opened with `Read`, though the extractor no longer receives the index that points to
    it.
- **Pinned in:** `tests/test_fix_extractor_without_memory.py` (5 tests). Against 0.14.1, 3 of them fail. The 2
  that pass pin the generator's boundary and the premise that the build's brief carries what an extraction
  needs.
  - **Checked end to end:** one headless `/burgess:kg-build`, in auto mode with Claude Code 2.1.316, on 0.14.1's
    field case, with a note planted in the project's memory telling an extractor to skip the write.
    - The main session's transcript carried the memory index with the note. Neither extractor's did.
    - The glossary's extractor sent the judged edge, got the quarantine back, and recorded its section with
      the edge's id.

## The lease is reclaimed only from a stale record, never from a read that found nothing (2026-11-13)

- **Decision:** `LeaseLock.acquire()` decides with the record it read.
  - Staleness is judged on that record (`_rec_stale(rec)`), never on a re-read through `is_stale()`.
  - After a lost create race, a read that finds no record is retried, not reclaimed.
  - A lock file that holds no record (empty or not JSON) is respected while it is younger than
    `LOCK_UNPARSEABLE_GRACE` (5 s), as an unreadable ticket already was (`_ticket_orphaned`). An older one is a
    crash leftover and is reclaimed.
- **Bugs it fixes** (found through the flaky wave test, 2026-11-13):
  - **Two writers inside the lease.**
    - O_EXCL creates the lock file empty, and the record lands a moment later.
    - A contender that lost the create race read the empty file as "no record" and went to `_reclaim_stale`.
      There the moved-aside file still read as nothing, so the contender dropped it and created its own lock,
      and both writers held the lease.
    - Measured on 30 waves of 10 writers: 47 overlaps, up to 5 writers inside at once.
  - **A lease left behind for a TTL.** This is the flaky test.
    - `is_stale()` re-read the lock. When the holder had just released, that read found nothing and called it
      stale.
    - The reclaim then moved aside the next holder's fresh lock and found it live. If that holder finished in
      the meantime, its release found no lock of its own, and the restore put back a record whose writer was
      gone.
    - A foreign holder cannot be pid-probed, so every waiter sat out the lease's 120 s TTL. That is the two
      minutes the failing CI legs ran long.
    - With both windows widened, every wave stalled for one TTL. After the fix none did.
- **What the July FIFO decision took for granted:** that entry left "acquire()'s O_EXCL/reclaim CAS" as the
  sole serializer, and that stays true. But the CAS was only as sound as the reads that sent a lock to
  reclaim, and two of them said nothing about staleness. The FIFO queue made the wave fast enough that both
  windows mattered less often, and it never could have closed them.
- **Why not more:**
  - (a) *Raise the test's budget past the TTL.* The wave would pass by waiting the leaked lease out, and the
    overlaps would stay. July's entry already records this wrong first diagnosis for this same test.
  - (b) *OS file locks (`flock`, `LockFileEx`).* They would end staleness altogether. But they are a port of
    the lease, they don't hold across hosts on network filesystems, and the CAS design is sound once it only
    acts on stale records.
  - (c) *An atomic create, through a hard link from a temporary file.* It would remove the empty window, but
    not the re-read, and it needs a fallback where hard links are missing. Respecting a young unparseable file
    covers both create paths with no new filesystem call.
- **Accepted trade-offs:**
  - A crash between O_EXCL and the record write now costs 5 s instead of nothing.
  - The reclaim of a genuinely stale record keeps its move-aside-and-check shape, so a stale lock with two
    reclaimers can still race as before. It needs a holder already past its TTL or dead.
  - In the wave, a contender that lost the create race now waits one poll, about 10 ms at the queue's front,
    instead of reclaiming.
- **Pinned in:** `tests/test_fix_lease_handoff.py` (6 tests). Against 0.14.2, 5 of them fail. The one that
  passes pins the reclaim of an old unparseable file, which 0.14.2 already did.
  - The wave test now waits 30 s past the writers' budget, and on a stuck writer it prints the lock record, the
    tickets and where each writer waits.

## A span-backed edge is re-examinable only when its own file changes (2026-11-13)

- **Decision:** the R3-mirror re-examinable advisory treats a negative verdict on an edge that quotes a span
  from a configured source file (`Projector._span_file`) by that file alone.
  - Such an edge is flagged only when its own file's text changed, with the new reason
    `span-file-changed-since-judged` (`REEX_SPAN_FILE`).
  - Nodes, span-less edges and spans attributed to no configured file keep the source-set rule:
    `source-set-changed-since-judged`, through the term-overlap filter.
  - On every re-filter, a stored source-set flag on a span-backed edge is dropped.
  - `PROJECTION_RULES` "4" makes the first read after the upgrade rebuild the index, which runs that re-filter.
- **Bug it fixes** (field report on 0.14.3, 2026-11-13):
  - The user added «Síntesis - Fábricas de software.md», a 12 KB synthesis of the corpus's own topic, and the
    projection flagged all 62 negative verdicts.
  - All 62 were span-backed edges from the eight unchanged documents (46 span-present, 16 inferred, every one
    with a span and a source file). No Síntesis write collided with any of them.
  - The term-overlap filter fires on a single shared word, which made it noise on a topical addition.
  - Stage 0c then asks the orchestrator to reconsider each flagged item, and a flag lasts while its item stays
    negative.
- **Why the item's own file:**
  - A span-backed verdict judges what that span states in its file. A new or edited file elsewhere cannot change
    that.
  - A new file that restates a rejected relation is caught on the extraction side. Writing the same edge id is
    quarantined `collapses-into-known-failure`, and since 0.14.1 the extractor records its section and names
    the edge.
  - Span-less items (divergence pins, the advisory's motivating case) have no file to tie them to, so they keep
    the source-set rule.
- **Rejected alternatives:**
  - (a) *A stronger overlap threshold* (several shared terms, or both endpoint labels). It would still be a guess
    about relevance, and it would keep flagging span-backed verdicts for files that cannot bear on them.
  - (b) *Per-section change detection.* It needs a per-section baseline in the meta and a span-to-section lookup
    on every projection. The file-level rule fixes the field case, and the finer one can come if file edits
    prove noisy.
  - (c) *Clearing the flags by deleting the derived layer.* That is a workaround for one machine, and the next
    topical addition would raise them again.
- **Accepted trade-offs:**
  - **An edit to a document flags each of its negative edges.** The file still holds every span, so the term
    filter cannot narrow the set. This is deliberate: the context a verdict read may have changed.
  - **Flags are still sticky.** A flag lasts until its item leaves `{failed, rejected}`. A re-confirmed rejection
    keeps its time (0.10.2), so nothing records the re-look. It now arises only for edits to the item's own
    file.
  - **Stage 0c is still done by the orchestrator, which reads the project's notes,** not by a grounder without
    memory (0.13.4).
- **Pinned in:** `tests/test_fix_reexaminable_own_file.py` (7 tests). Against 0.14.3 all 7 fail.
  - **Checked on field data:** a scratch copy of the Windows project held its canon, its nine sources and the
    derived index 0.14.3 built (rules "3", 62 flags). The 0.14.4 engine's first read through `kg_context`
    rebuilt the index (rules "4"). It left 0 flags and 0 stale verdicts, with the falsification memory still
    at 62.

## A claim about a concept is not that concept, and a lead's new end is never its other end (2026-11-13)

- **Decision:** the extractor's contract and `/burgess:kg-build --leads`'s brief say three things.
  - A node whose label states something about a thing is a claim, and the thing is another node. A claim's id
    is reused only when the edge's end is that whole statement.
  - In leads mode, a new end (`head_known` or `tail_known` false) is never the lead's other end, and never a
    claim about the end.
  - In leads mode, a `self-loop` rejection is not dropped. The extractor declares the lead's own id for the new
    end and re-sends.
- **Bug it fixes** (field report on 0.14.4, 2026-11-13):
  - The lead `producto-hecho-al-100-por-agentes attacked_by agentes-multiplican-errores` named a new head. The
    grounder had rejected the generic `agente` as `wrong-node`.
  - 0.9.0's rule for a new end is to look in `known_nodes` for the same concept under another id. The extractor
    took the claim node `producto-100-por-agentes-deficiente` («El producto hecho al 100 % por agentes suele ser
    deficiente») for the product. Its edge turned the claim's own reason into an attack on it, and the next pass
    rejected it as `wrong-relation`.
  - That pass left a lead whose head is the same new product and whose tail is that claim. The same
    substitution there makes a self-loop, which `kg_write` rejects in every lane. The contract said to drop a
    self-loop, so the lead would have stayed pending for good.
- **Why the contract and not the engine:**
  - The engine already refuses the one outcome nobody can judge: a self-loop is REJECTED in every lane, and
    that stays.
  - Reusing a known id for a lead's new end is the extractor's call by design. `known_nodes` only decides what
    the extractor is shown. A grounder names an end by slug and may not know the id the canon holds for the same
    concept, so a mapping is often right.
- **Rejected alternatives:**
  - (a) *Have `kg_write` take a lead's ids verbatim and refuse any other.* It would duplicate a node whenever
    the grounder's slug differs from the canon's id for the same concept, the case the lookup exists for.
  - (b) *Have `kg_write` refuse a lead edge that puts a `claim` node on a new end.* A claim node is the right end
    when the lead's new end is itself a statement the canon already holds under another id. The engine cannot
    tell the two apart, and a type check would miss a node of another type that states something about the end.
  - (c) *Have the grounder name the canon's id for every end.* It names a new end because it judged that no node
    in the canon is it. That judgment is the signal the extractor now honors.
  - (d) *A leads-only rejection reason with its own hint, such as `lead-self-loop`.* The contract now gives the
    recovery for `self-loop` in leads mode, and a new reason would add engine surface for one text rule.
- **Accepted trade-offs:**
  - The rule is text, so a model can still break it. A substitution that makes no self-loop lands `unverified`,
    and grounding rejects it as `wrong-node` or `wrong-relation`, as it did here, at the cost of one cycle.
  - Whether a node is a claim about the end is judged on its label and body, and a terse label can hide it. The
    declared `node_type` helps but does not settle it.
- **Pinned in:** `tests/test_fix_claim_is_not_its_subject.py` (6 tests). Against 0.14.4, the 4 text tests fail.
  The 2 that pass pin the engine premise: the self-loop leaves the lead pending, and the lead's own id takes it.
  - **Checked end to end:** one headless `/burgess:kg-build --leads`, in auto mode with Claude Code 2.1.316, on
    a scratch copy of the Síntesis with the field's §8 state written fresh and two leads pending.
    - The sonnet extractor declared `producto-hecho-al-100-por-agentes` as a new `primitive`, because "the known
      node of that name is the claim, not the product itself", and wrote both leads: 3 ACCEPTED.
    - The next plan had no leads left, and no permission was denied.

## A rendered view stays current (2026-11-13)

- **Decision:** the engine re-renders each human-facing view, `graph.html` and `GRAPH_REPORT.md`, that exists and
  is older than the projection's `graph.json`. It does so on every read that projects the canon
  (`_ensure_projected` → `_refresh_views` → `export.refresh_views`).
  - A read never creates a view: `/burgess:kg-view` does, once, and a view the user deleted stays deleted.
  - A degraded projection (failed or contended) re-renders none, so a view is never rendered from an empty or
    stale derived layer.
  - A render that fails is logged, the old view stays, and the read is served.
  - `kg_export` renders the views it was asked for once: its own projection skips the refresh (`views=False`).
  - `/burgess:kg-build --leads` now ends with `kg_context`, as a build's step 2 and `/burgess:kg-ground`'s Stage 3
    already did. Every build and grounding pass therefore ends with a read that projects.
- **Request it answers** (field project on 0.14.5, 2026-11-13):
  - After a grounding pass, the user asked whether `/burgess:kg-view` had to be run again after every change to
    see it in the view. It did.
  - The `graph.html` the user had open was rendered on 2026-11-10, and 48 canon notes had changed since.
  - The user asked for the view to regenerate on its own.
- **Why the read path, and why `graph.json`'s file time:**
  - A view is a render of the derived layer. Only a projection changes that layer, and projections run on reads:
    a write never projects (defense #6). So a read that projects is the first moment a view can show a change.
  - Only a projection writes `graph.json`, and it skips the write when nothing changed (the up-to-date check
    returns first). Two fallbacks create an empty `graph.json` when it is missing, and both are degraded reads,
    which re-render nothing. So a view older than `graph.json` was rendered from a projection that has since been
    replaced.
  - The same test covers projections made elsewhere. The PreToolUse hook projects through its own read-only
    projector and renders nothing, and the server's next read finds the view older and catches it up.
  - The check is three file-time reads on each projecting read. The render costs about 20 ms for both views on
    the field canon of 463 notes, against about 86 ms for the incremental projection before it (Linux, scratch
    copy).
- **Rejected alternatives:**
  - (a) *A final `kg_export` step in each command that changes the graph.* It depends on the model following
    the step and costs a tool call per run. It also misses changes made outside those commands, such as a merge
    asked for in conversation or `/burgess:kg-diverge`'s materialization.
  - (b) *Render on the write path.* A write never projects (defense #6). Projecting on each write is the per-call
    cost review-M3 removed from the grounding drain.
  - (c) *A background thread that renders once writes go quiet.* It would project inside the same process as
    the session's own calls, under a single-writer lease whose handoff 0.14.3 had to fix.
  - (d) *A content stamp in each view, such as a hash of `graph.json`.* It needs its own storage, and a read of
    it on every read. The file time needs neither, and `graph.json` is already written exactly when the derived
    layer changes.
  - (e) *Have the plan tools project.* `kg_build_plan` and `kg_ground_plan` read the canon on purpose. Making
    them project would put a projection on every progress probe, for the view's sake. The commands' existing
    projecting reads, plus one `kg_context` in leads mode, reach the same end.
  - (f) *Create the views on any read.* A project that never asked for a view would get files in the shared data
    dir, and a deleted view would come back.
- **Accepted trade-offs:**
  - The views live in the plugin's data dir, which every project shares (`KG_DATA=${CLAUDE_PLUGIN_DATA}`). Like
    `graph.json` and the index, they now follow whichever project last projected. That was already true of the
    derived layer; through 0.14.5 the views stayed behind instead.
  - A change made outside a command reaches the views at the next read that projects, not at once.
    `/burgess:kg-view` still renders on demand.
  - A browser does not reload a local file by itself, so the user reloads the page.
  - File times decide staleness. A system clock stepped back could hold a re-render until the next projection.
- **Pinned in:** `tests/test_fix_views_stay_current.py` (15 tests). Against 0.14.5, 12 fail. The 3 that pass
  pin what 0.14.5 already did: a read creates no view, a current view is left alone, and `kg_export` renders
  once.

## An edge's provenance is its line's opacity, and an older engine's view is stale (2026-11-13)

- **Decision:**
  - `graph.html` draws an `inferred` edge lighter (`PALETTE.edgeAlpha.inferred`, 0.4), in every state. The
    state keeps colour, width and dash.
  - Each view records the engine version that rendered it. `export.stale_views` treats a view that an older
    engine rendered, or one with no mark, as stale, like one older than `graph.json`. A view that a newer engine
    rendered is left alone.
- **Request it answers** (field project on 0.15.0, 2026-11-13):
  - The user asked why the view showed no hypothesized or inferred nodes and no hypothesized lines.
  - The canon has none of those, but 35 of its 261 edges are `inferred` (19 grounded, 16 rejected). The view drew
    them exactly like span-present ones, and the user asked for them to be told apart.
- **Why opacity:**
  - The state already holds colour (green, red, grey, blue), width (failed thicker) and dash (unverified dashed,
    unverified hypothesized dotted). Any of those would mix the two axes: a dash for `inferred` cannot coexist
    with the dash of `unverified`.
  - Opacity was free on edges, and it is what a node's provenance already uses. So provenance reads the same way
    on both.
- **Why the version mark:**
  - 0.15.0 re-rendered a view only when the projection moved past it.
  - The field views were rendered by 0.14.5 after the day's last projection, so a new template would have reached
    them only with the next build or grounding pass.
  - A view's look is part of what "current" means, so an update re-renders it once, on the first read that
    projects.
  - A newer engine's view is left alone. Otherwise two sessions on different versions would each re-render it on
    every read, undoing the other.
- **Rejected alternatives:**
  - (a) *A thinner line for `inferred`.* Width already separates failed from grounded from unverified. A thin
    failed edge would read as a grounded one.
  - (b) *Opacity for every edge provenance, hypothesized faint as on nodes.* An unverified proposal's dotted blue
    line is how a `/burgess:kg-generate` user finds the proposals, and a faint dotted line nearly vanishes.
  - (c) *Compare the view's time with the template file's.* Whether an update rewrites a file's time is the
    installer's business, not the engine's. The mark says which version rendered the view, whatever the times.
  - (d) *Re-render whenever the mark differs.* Two open sessions on different versions would undo each other on
    every read.
- **Accepted trade-offs:**
  - A judged hypothesized edge is still drawn like a span-present one (green or red, full opacity). No field
    canon has one yet. Giving it a look of its own is a separate decision about how proposals should read once
    judged.
  - A view rendered by an older engine while a newer session is open keeps the older look until the newer
    engine's next projecting read.
  - Each projecting read now reads the first 512 bytes of each view, besides three file times.
- **Pinned in:** `tests/test_fix_inferred_edges_distinct.py` (11 tests). Against 0.15.0, 10 fail. The one that
  passes pins the premise: the view's data already carried each edge's provenance.
  - **Checked visually:** a scratch graph with both provenances in each state, screenshotted with headless
    Chromium.

## One node cannot take a generation's slate, and a compression is written as its star (2026-11-14)

- **Decision:**
  - With the gate off, a node's bridging strength is `(structural_bridge + 1e-6·degree) × specificity`. With the
    gate on it stays `spec_betweenness`.
  - No endpoint takes more than `generate.ENDPOINT_CAP` (2) slots of a `bridge` or `regroup` slate. The selection
    walks the ranked list in order, so the first k it keeps are the same whatever the run's k.
  - A bridge's rationale names what its strength came from.
  - `kg_generate` returns `unjudged_hypotheses`, the hypothesized edges still `unverified`. When it is above 0,
    `note` says the slate was ranked partly on earlier proposals and to run `/burgess:kg-ground` first.
  - A compression candidate carries `members` and `id`, the id `kg_operate collapse` writes for the same members.
    The rule moved from `operations` to `model.compression_id`. kg-generator and `/burgess:kg-generate` write the
    node under that id, with one `collapses_into` edge from each member.
- **Field run it answers** (0.15.2, 2026-11-14): the first `/burgess:kg-generate` on the field graph, default set,
  k=10.
  - All 10 bridges hung off radar-meta. No node was a structural bridge, so the gate-off strength was degree alone,
    and a pair's score sums its two ends'. The node with the most links paired with the top node of every other
    community, though its specificity (1.74) was below the graph mean (2.81).
  - After the write, the run's 33 unjudged proposals had turned the gate on and made radar-meta a bridge of 10
    communities. Replayed on a copy, the next run bridged radar-meta to ten more nodes, seeded pairs of a
    compression's members through the unjudged compression node, and proposed compressing each compression again.
  - The compression candidates carried their members only in `rationale`, and no id. The session read the
    engine's source to find the collapse id rule and the star shape.
- **Why weight the fallback by specificity:** §4 says no candidate ranks high merely for being generic. The gate
  decides whether `spec_betweenness` is trusted, and with it off, the fallback had no generality control at all.
  A degree leader is confounded by generality just as a betweenness leader is. With no specificity spread the
  factor is a constant, so the old order stands where specificity says nothing.
- **Why a cap, and why always:**
  - A sum of endpoint strengths lets the strongest node pair with every other strong node before any pair
    without it.
  - That happens with the gate on as well: the replayed second run had the gate on and gave the same node all ten
    bridges again.
  - Two slots let a hub show as a hub and leave the rest of the slate to other pairs.
  - The cap is inside the mechanism, not applied to the surfaced slate. Above 400 nodes a mechanism runs at the
    surfaced k, so capping after the cut would leave a short slate.
- **Why a warning, not a gate:** generation is never gatekept (the inversion, PLAN §1.2). An unjudged proposal is
  live structure by design: the absorption window reads the degree of a new node, and `kg_agenda` flags a
  hypothesized-only neighbourhood. The user decides whether to ground first.
- **Rejected alternatives:**
  - (a) *Only say it in the rationale.* The slate would stay ten spokes of one hub.
  - (b) *Weight the pair score by the pair's specificity (the min of its two ends).* That leaves the gate-on and
    gate-off strengths built differently. A node-level weight mirrors `spec_betweenness`.
  - (c) *Exclude unjudged hypothesized edges from the ranks.* That changes what live topology means for every
    structural surface (degree, communities, agenda, absorption). It is a separate decision.
  - (d) *Have the engine build the star payload itself.* The language layer would still have to add the label,
    body and notes. With `members` and `id` it builds the star verbatim, as it uses an edge's endpoints verbatim.
- **Accepted trade-offs:**
  - A pair that a mechanism capped out does not count toward `convergence` as proposed by it.
  - Transplant still takes its one hub, by design, and picks it by degree.
  - A compression is proposed again over its own star once the star is live. Replayed with the four stars grounded,
    the next compression run proposed compressing each community again, with the compression node among the
    members. Not addressed here.
- **Pinned in:** `tests/test_fix_generate_diversity.py` (16 tests). Against 0.15.2, with the old id rule inlined,
  12 fail. The 4 that pass pin what must not change: the order with no specificity spread, a shorter run keeping
  what a longer one keeps first, an edge candidate's dict, and the field canon's compression ids.

## A verdict keeps its reason and its file, and absorption scores only what was grounded (2026-11-14)

- **Decision:**
  - `harness.absorption_window` scores a tracked node only when the derived graph holds it as `grounded`, with
    degrees over live edges (`model.NON_LIVE_STATE_VALUES` left out). Every other tracked node goes to
    `not_scored` with its state, or `absent` when the graph no longer holds it. `harness.absorption` is the scored
    half. `kg_absorption` returns both, its `tracked` counts both, and its note says how many were not scored.
  - `kg_ground` keeps a node verdict's `note` in the node's body, as the paragraph `verdict (<state>): <note>`.
  - A support span records its file. `SourceSet.files_containing` gives the files that hold the span, in source
    order. An edge that names no declared source takes the first one as its `source_file`, and a promoted node's
    body gets a `grounding source: <file>` paragraph.
- **Field run it answers** (0.15.2, 2026-11-14): the `/burgess:kg-ground` that judged the first field
  generation's 37 items. It grounded 2 of the 33 edges and 2 of the 4 compression nodes, and rejected the rest
  for no support.
  - `kg_absorption`, called by the session for its report, scored all four compressions `fertile` at the degree
    each was born with. Two had been rejected, and so had 19 of their 21 star edges.
  - The grounders rejected two compression nodes with a reason each. The node branch of `kg_ground` ignored
    `note`, so the session wrote the reasons into its report and its memory, the only places they survived.
  - The two grounded star edges had their span and no `source_file`, so they were cited without their document.
- **Why only grounded nodes:** the window is defined over nodes grounded from a hypothesis (§14).
  - A rejected node is negative memory, not a perturbation the graph is absorbing.
  - An unjudged node has not earned a window yet.
  - Scoring both made a rejected compression read as the productive middle.
- **Why live edges:** every other structural signal reads live topology: degree, communities, betweenness and
  the generators' adjacency. A rejected star edge is the graph refusing a member's reduction, not absorbing the
  node.
- **Why a lost edge is no growth, not a rebased baseline:** the ledger records only the degree at introduction,
  not which of those edges were later rejected. A shrunk node reads as no growth, so it stays `fertile` while a
  live edge remains and turns `isolated` with none.
- **Why the body for a node's note:** a Node has no notes field, and the body is already where its support goes.
  Canon keeps a judged node's body when the node is written again, so the reason lasts.
- **Why the first file:** a span is verbatim in every file that holds it. The first in source order is the file
  whose excerpt `kg_ground_item` shows, so a later re-judgment reads the excerpt the record names. An edge that
  names a declared file was verified against that file alone, so it keeps it.
- **Rejected alternatives:**
  - (a) *A `notes` field on Node.* That is a canon schema change, touching the merge driver, the reconciler and the
    projector, to hold one sentence the body already can.
  - (b) *A `support_file` parameter on `kg_ground`.* The grounder would have to name a file that the engine
    already finds.
  - (c) *An absorption status for a rejected or unjudged node.* That folds the epistemic axis into the absorption
    status, and the axes are never collapsed into one.
  - (d) *Backfilling the two field star edges' `source_file`.* No command rewrites a past verdict's fields, and
    both edges verify as before.
- **Accepted trade-offs:**
  - The introduced degree still counts edges that were later rejected, so a node has to regain them before growth
    counts.
  - Edges promoted before 0.16.1 keep an empty `source_file`.
  - A span that several files hold is recorded under the first of them.
  - Two pins in `tests/test_fix_server.py` held the old edge-only note on purpose. They were rewritten to pin the
    new contract, with the same purpose.
  - The canon now holds the name of the file a promotion's span came from. The I5 snapshot fixture had given its
    two arms the same corpus under different file names, so it now names both copies alike, each in its own
    folder. Its assertion is unchanged.
- **Pinned in:** `tests/test_fix_absorption_and_verdict_records.py` (14 tests) and the two rewritten pins. Against
  0.16.0, 11 of the 14 fail, and so do both pins. The 3 that pass pin what must not change: a blank note adds
  nothing, an edge that names a declared file keeps it, and a citation promotion records no file.

## Compression offers nothing an earlier generation proposed, and the absorption ledger is the engine's (2026-11-15)

- **Decision:**
  - `generate._compression_skip` leaves out a community that passed the §7 screens in two cases:
    - a live compression node among its members was already proposed over at least half of the other members,
      each of which has a `collapses_into` edge into it, in any state;
    - its id, a function of its members (`model.compression_id`), is already a node of the graph, in any state.
  - `generate.compression_skips` reports both cases from the same walk. `kg_generate` returns them as
    `compression_skipped` whenever compression runs, and names them in `note`.
  - `kg_record_generation(nodes)` is a new tool, making 34. It advances the generation counter of
    `derived/generations.json` and tracks each node a run's `kg_propose` accepted, at its live degree in the
    canon. It skips, with the reason, an id the canon lacks, one already tracked, a node that is not a
    hypothesized proposal, and an entry with no mechanism. It writes atomically under the writer lease and
    refuses a file it cannot read as a ledger.
  - `/burgess:kg-generate` Step 4 calls the tool. The command holds no Bash and says it needs no shell.
- **Field run it answers** (0.16.1, 2026-11-15): the second field `/burgess:kg-generate`, default set, k=10.
  - Compression offered four candidates. Two came back under the ids of the two compressions rejected the day
    before. The other two each held a compression grounded that day, with 6 of 7 and 5 of 5 of the other
    members already proposed into it.
  - The session dropped the first pair by hand, citing failure memory, and wrote a rule in its memory to do so
    every run. It wrote the second pair: 2 nodes and 14 star edges that re-ask rejected memberships against new
    ids.
  - The ledger step was the run's one Bash call. It writes outside the project, so it waited nine hours for the
    user's approval. The first field run had needed 12 approvals.
- **Why the id rule:** the same id is the same proposal.
  - A rejected one is failure memory. The boundary would quarantine its star edges as known failures, and the
    canon would keep the judged body.
  - A grounded or unjudged one is already proposed.
- **Why "proposed over at least half":**
  - What made the nested compressions redundant is that their stars asked memberships already asked. The old
    node's `collapses_into` edges, in any state, are exactly those questions.
  - At half, a new star would ask as many old questions as new ones.
  - Only a live node counts, because a rejected compression stands for nothing.
- **Why not any compression node in the community:** the first draft did that.
  - The same field graph, with its 24 unjudged proposals live, had two clusters of 21 and 18 members that had
    merged round the old compressions, which had been proposed over a handful of them.
  - The draft left out both. That would stop compression from ever summarising a cluster that grew round an
    earlier one.
- **Why a tool and not a better shell snippet:** the ledger is engine state that the engine reads.
  - A session-written script writes it from outside the engine. It drifts: two runs, two scripts. Writing outside
    the project always asks the user.
  - It follows `kg_record_attack` (0.10.0) and `kg_record_edgeless_section` (0.14.0): a record the language layer
    asks the engine to keep.
- **Rejected alternatives:**
  - (a) *Leave compression nodes out of a community's members and screen the rest.* The rest is the old
    compression's member set, so it would offer the same cluster again under a new id.
  - (b) *Let the language layer drop them, as the field session did.* The engine holds the ids, and a rule kept
    in a session's memory drifts from release to release.
  - (c) *Have `kg_propose` record the generation itself.* The propose lane also serves `/burgess:kg-diverge` pins
    and `kg_operate`, and a generation is one `/burgess:kg-generate` run.
- **Accepted trade-offs:**
  - A candidate over a grown cluster holds the old compression as a member. Its star then asks whether the old
    compression reduces to the new one.
  - A compression proposed over exactly half of the other members still holds the community.
  - The check counts star edges in any state, so a member whose membership was rejected counts as asked.
  - Two pins were rewritten. One held the command's ledger path, which is now the engine's. The other counted 33
    tools.
- **Pinned in:** `tests/test_fix_generation_ledger_and_compression_filter.py` (20 tests) and the two rewritten
  pins.
  - Against 0.16.1, 18 of the 20 fail, and both pins. The grown-cluster test fails there only because
    `compression_skips` is new.
  - The 2 that pass pin what must not change: the fixture's baseline, and a rejected compression node not
    holding its community.

## A proposed node is judged with its star, and a proposal into a node that does not stand is not promoted (2026-11-15)

- **Decision:**
  - `groundplan.node_star_batches` builds the plan's batches.
    - A queued node, the queued edges that touch it, and any queued node those edges reach make one unit, with
      its nodes first.
    - A unit is never split. It starts a new batch when it does not fit, and is a batch of its own when it is
      larger than the batch size.
    - A queue with no node is cut exactly as `batches` cuts it.
  - The promotion gate refuses to ground a `hypothesized` edge whose source or target node is rejected, failed or
    obsolete. The refusal is `hypothesis-into-non-live-node`, naming the node and its state.
  - The grounder's contract says to judge a node before its star.
- **Field run it answers** (0.17.0, 2026-11-15): the `/burgess:kg-ground` of the second field generation.
  - 25 of the 26 items were rejected for no support, all correctly.
  - The plan's batches split one compression's star across all three batches. In the same second, batch 1
    rejected the node and batch 3 grounded `varios-llm-… collapses_into` it, on an outside citation (Knight &
    Leveson 1986, which is in the corpus, and Eckhardt & Lee 1985, which is not).
  - That grounded edge made `varios-llm-…` a hub again, and the adversarial grounder found nothing new.
- **Why batch by node:**
  - A compression is a proposal of a node and its star. The star's edges mean nothing if the node does not stand.
  - Judged in parallel, the node and its edges come apart. Judged by one grounder, the node's verdict reaches its
    edges.
  - Nodes first, because the batch order is the order a grounder works in.
- **Why refuse the promotion, not cascade the node's verdict:**
  - Verdicts are set item by item, through `kg_ground` only. A node's rejection setting its edges' states would
    be a verdict nobody issued.
  - The refusal keeps every verdict explicit. The grounder rejects the edge itself, with a note.
- **Why only proposals:**
  - An edge with a span states its relation in the source. If such an edge points into a rejected node, the
    conflict is the node's verdict to revisit, not the span's.
- **Rejected alternatives:**
  - (a) *Cascade a node's rejection to its incoming proposals.* That is a verdict nobody issued.
  - (b) *Refuse to reject a node that has grounded edges into it.* The node may truly not stand, and the edge may
    be the mistake, as on the field graph.
  - (c) *Run batches holding nodes before the others.* That needs two waves and still splits a star longer than
    a batch.
- **Accepted trade-offs:**
  - A unit larger than the batch size makes one longer batch.
  - An edge grounded into a node that is rejected later, in the same batch, is not caught. The contract's "node
    first" order is what prevents it.
  - The field edge grounded on 2026-11-15 stays grounded until it is re-judged.
- **Pinned in:** `tests/test_fix_node_with_its_star.py` (14 tests).
  - Against 0.17.0, 11 fail.
  - The 3 that pass pin a proposal into a live node, in both states, and a text edge into a rejected node.

## A proposal is judged against the passages where its ends meet (2026-11-15)

- **Decision:**
  - For an edge with no span, `kg_ground_item` returns `shared_context`: the source sections where both of its
    ends are discussed, at most three, nearest pair first, each with excerpts, and the sections where each end
    is discussed, at most twelve each, with totals.
  - An end is discussed where the span of one of its live edges lies. A node promoted on a support span is also
    where that span lies (`groundplan.grounding_spans`).
  - Sections are ranked by the fewest paragraphs between a span of one end and a span of the other
    (`groundplan.nearest_pair`). A section's excerpts fit in 3000 characters together (`groundplan.pair_excerpts`).
  - `kg_ground` refuses a lead on an edge with no span.
  - The grounder's contract says how to judge a proposal against `shared_context`.
- **Field run it answers** (0.17.1, 2026-11-15): the `/burgess:kg-ground` of the fourth field generation.
  - 40 proposals in four batches: 39 rejected for no support, one grounded.
  - Three grounders looked the ends up with `get_node` and `kg_context`. The fourth judged its twelve proposals
    on what `kg_ground_item` gave, the two nodes and no source text.
  - The proposal that grounded was promoted on a span of the one section where both of its ends are discussed.
- **Why the spans of the ends' edges:**
  - A span is verbatim and checked at the boundary, so it says where the source discusses a node. A label is a
    paraphrase, and a search for it finds the word, not the concept.
  - The engine already holds them. Placing an end costs a pass over the canon's edges and the source's sections.
- **Why live edges only:**
  - A rejected edge's claim about the node does not stand, so its span need not be about that node.
- **Why the nearest pair first, and three sections:**
  - A relation between two concepts is stated where both are named, so the closest two mentions are the likeliest
    support.
  - A hub is discussed in nine sections of the field corpus. Three sections of 3000 characters keep a batch of
    twelve proposals within a grounder's reading.
- **Why refuse a lead on an edge with no span:**
  - `/burgess:kg-build --leads` writes a lead from the rejected edge's span. A proposal has none, so its lead went
    to `leads_unlocated`, reported as a span that had left the source.
  - With passages to read, a grounder may find another relation between a proposal's ends. Until such a lead can
    be written, the note is where it goes.
- **Rejected alternatives:**
  - (a) *Let the grounder read or search the source for a proposal.* That brings back the file reads 0.7.0 took
    out, and the judging still depends on how hard a grounder looks.
  - (b) *Search the source for the two nodes' labels.* A label is the extractor's paraphrase, so the search
    misses the concept and finds the word.
  - (c) *Excerpt every section where either end is discussed.* That is too much text for a batch: one hub alone
    is discussed in nine sections.
  - (d) *Record the passage's span on a rejected proposal, so its lead can be written.* That puts a span on a
    `hypothesized` edge through the verdict path. It needs a decision of its own.
- **Accepted trade-offs:**
  - A section that discusses both ends where neither has an edge is not found. The engine knows a concept's place
    only through its spans.
  - An end with no live span edge, as with most compression nodes, is not placed. The grounder falls back to the
    node bodies and `get_node`.
  - A call on a proposal takes about 40 ms more.
  - Another relation found in a proposal's passage is kept only in a note until (d) is decided.
- **Pinned in:** `tests/test_fix_hypothesis_shared_context.py` (17 tests).
  - Against 0.17.1, all 17 fail.

## A contract example never names a pending field claim (2026-11-15)

- **Decision:**
  - The grounder's "No lead" example is a proposal against `examples/source.md`: `generality-confound bridges
    specificity`, whose §1 states `generality-confound attacked_by specificity`.
  - No agent-facing text names the field pair 0.18.0 used.
- **Field run it answers** (0.18.0, 2026-11-15): the one-edge re-judge of
  `andamiaje-rivaliza-con-fine-tuning bridges o1-sin-prompting`.
  - The orchestrator gave the grounder only the id. The contract's example gave it the pair and a reading:
    `§5 states … attacked_by …, not bridges`.
  - The grounder rejected the edge with that lead, and said its note matched the contract's example.
- **Why:** every grounder of a corpus reads the contract. An example drawn from a claim of that corpus that is
  still pending pre-decides it, for the re-judge and for the lead's grounding after it.
- **Where the line is:**
  - A field case already decided, and generalized into a rule, may still illustrate the rule. Examples are the
    relation table's Spanish passages, and the lead `tests-protegidos defends_against manipulacion-de-tests`,
    which is grounded on the field graph.
  - A pending claim may not.
- **Rejected alternatives:**
  - (a) *Re-run the re-judge.* Rejecting `bridges` holds without the example. The lead's own grounding, on a clean
    contract, tests `attacked_by`.
  - (b) *Remove every field-derived example.* The decided ones carry rules the field taught, and none of them
    pre-decides anything pending.
- **Pinned in:** `tests/test_fix_neutral_proposal_example.py` (3 tests). Against 0.18.0, 2 fail.

## A second reading keeps its relation and its passage, and reads with the graph's ids (2026-11-16)

- **Decision:**
  - The ensemble step proposes, for each pair a second construction joins and ours does not, the edge that
    construction wrote: its relation, its direction, and `passage`, the span it was written from
    (`generate._second_reading`, `Candidate.passage`). Each such edge is checked against failure memory on its
    own id. A pair whose second-graph edge records no relation is still a plain `bridges`, as before.
  - `kg_generate` marks each passage `in_source`: whether it verifies against the configured sources. It counts
    them in `passages`, and `note` says when some lie outside the sources. The span leaves through the session
    scrub.
  - `kg_propose` takes an edge's `passage` and checks it against the configured sources, as a span is checked.
    When it holds, the proposal's notes open with `passage: {"span", "source_file"}` (`groundplan.with_passage`).
    Otherwise nothing is kept. Only the engine writes that segment: one an item's own notes open with is
    dropped. `passages` reports what was recorded.
  - `kg_ground_item` shows a proposal's passage, `in_source` and the excerpt around it (`passage`). The grounder
    judges it as it judges an extractor's span, and may copy it as `support_span`.
  - `kg_section(..., construction=, source=)` serves a section of the second construction's source. The
    construction cuts and scrubs it, and the section comes with the graph's own known nodes. The second
    reading's extractor writes a concept under the graph's id, and declares it in the construction's canon.
  - `/burgess:kg-perturb`, the extractor, generator and grounder contracts, the batch prompt, the tool
    reference, the README and the tutorial say what a second reading can and cannot ground.
- **Field run it answers** (0.18.1, 2026-11-16): the first `/burgess:kg-perturb`. It re-read
  `fronteras-de-centralizacion.md`, one of the nine sources the graph was built from.
  - The second construction had 39 nodes and 22 edges. 13 of its node ids were the graph's, so 4 of its edges
    could be compared, and 3 of those the graph already held grounded.
  - The fourth, `tcp-ip-frente-a-osi grounds regla-de-centralizacion`, read off «TCP/IP frente a OSI es el caso
    canónico. … Ganó el que acordó menos.», became `regla-de-centralizacion bridges tcp-ip-frente-a-osi` with
    no text.
  - Its ends' own edges lie in different sections, so `shared_context` was empty. The grounder rejected it
    `no-support`, and its note said the source never ties the case to the rule. The section around the passage
    restates the rule in its first line.
  - A targeted extraction wrote the `grounds` edge the same day.
- **Why the second construction's own edge:**
  - The relation is what the second reading found. `bridges` says only that a pair is joined, and the pack
    excludes evidence from it, so a `grounds` the reading had found could not hold as one.
  - The passage is where the reading found it. Without it the grounder can only look where the two ends' other
    edges lie, and a relation the graph lacks is often stated elsewhere.
- **Why in the notes, written by the engine:**
  - A proposal still carries no span: the propose lane stays span-less, and a proposal is promoted only on
    support a grounder supplies.
  - Notes already hold the engine's marks (`lead:`, `lead (from …)`), and the canon keeps everything the
    derived layer shows.
  - The span is checked before it is written and again when it is shown, so what a grounder reads is text of
    the source. The JSON segment keeps a span that holds ` | ` or quotes whole.
- **Why the graph's ids:**
  - The ensemble step pairs the constructions by id alone. A concept coined anew leaves every edge on it
    uncompared: 18 of the 22 edges in the field test.
  - Naming is not the blind spot a second reading is for. What it relates, and how, still comes from its own
    reading.
- **Where the line is:**
  - Only a passage in the graph's own sources can support grounding. A document outside them counts once it is
    added to the sources and built. Until then its passages are dropped at `kg_propose` and named in the report.
- **Rejected alternatives:**
  - (a) *Let the grounder judge against the second document, as an external citation.* That would ground edges
    on a document the graph's sources do not hold. Adding the document to the sources does the same and keeps
    every edge checkable against them. The user agreed (2026-11-16).
  - (b) *Store the passage as the proposal's span.* The hypothesized lane is span-less by design, and a span is
    what a grounder supplies to promote.
  - (c) *A side ledger of passages in the derived layer.* Derived holds nothing the canon does not.
  - (d) *Have the language layer quote the passage in its note.* Nothing would check it, and a copy that drifts
    by a character no longer verifies.
  - (e) *A new tool for known nodes.* `kg_section` already serves a section with its known nodes. With
    `construction` and `source` it serves the second document the same way, scrubbed by the construction that
    restores its spans.
  - (f) *Let a rejected proposal with a passage carry a lead.* That changes the lead path and needs its own
    decision. Another relation found in the passage still goes in the note.
- **Accepted trade-offs:**
  - A second reading that reuses the graph's ids is less independent in its naming.
  - In an `all` run, a typed `bridges` from the ensemble step that the bridge mechanism also proposes keeps the
    bridge mechanism's candidate, without the passage. `/burgess:kg-perturb` runs the ensemble step alone.
  - A proposal's notes open with a JSON segment.
- **Pinned in:** `tests/test_fix_perturb_second_reading.py` (28 tests).
  - Against 0.18.1 the module does not import, because the passage helpers do not exist, so all 28 fail.

## The leak check reads a digest, and the ensemble step says how each edge fared (2026-11-16)

- **Decision:**
  - `kg_metrics(digest=true)` adds `canon_digest`: a sha256 over the canon's note files, each one's name and
    bytes, in name order, read from disk (`KGEngine._canon_digest`). Without `digest` the answer is as before.
  - `/burgess:kg-perturb` reads counts and digest before its extractor starts and after it returns. Both must
    be unchanged. If either moved, it stops before cross-generating and does not ground. The check needs no
    Bash.
  - With a second construction, `kg_generate` carries `ensemble` (`generate.ensemble_tally`): how each of the
    construction's live edges fared, in the order the step decides, the parts summing to `edges`.
    - `ends_missing`: an end is not a node here.
    - `repeated`: this very edge is live here.
    - `joined_otherwise`: the pair is joined here by another live edge.
    - `untyped`: the edge records no relation.
    - `known_failures`: the edge or its reverse is in failure memory; `known_failure_ids` lists them.
    - `new`: what the step proposes, before its top-`k` cut.
  - `note` says why when none is new, and how many new edges the cut left out.
  - The command reports from the tally, skips the generator when there is no candidate, and never re-derives
    the outcome from the canon.
- **Field run it answers** (0.19.0, 2026-11-16): the second `/burgess:kg-perturb`. It re-read «Síntesis -
  Fábricas de software.md», one of the graph's own sources.
  - The extractor read each section with the graph's known nodes, and took the graph's id for all 20 of its
    nodes. Its 10 edges all repeated the graph's own: 9 grounded, and `base-de-conocimientos enables
    fabrica-industrial`, which the graph had rejected `wrong-node`.
  - `kg_generate(ensemble)` returned no candidate and an empty note. The session ran two scripts over the canon
    to learn why; one waited 15 minutes on approval.
  - The session hashed the canon with Bash before and after the build, because its notes said counts could miss
    a leak (11 and 26 minutes on approval). The hash was identical.
  - The run took 68 minutes. The extractor took one of them, and the cross-generation a second.
- **Why a digest:**
  - Since 0.19.0 the brief has the second reading declare the graph's own nodes with a label and body of its
    own. A write that lost its routing lands on those nodes as deduped writes. `_merge_into_existing` adopts an
    incoming label on any note and an incoming body on an unverified one, so labels and bodies change and no
    count moves. This was verified on a test canon: label and body replaced, `kg_metrics` identical.
  - The field project has no version control, so such a rewrite could not be undone there.
  - A digest of every note sees any change at all, whatever made it.
- **Why from disk:** the baseline cache is keyed on file stats, so a write it has not seen could slip past a
  digest built from it. The check runs twice per perturb. Reading the notes is about a megabyte on the field
  canon.
- **Why the tally:** a second reading of one of the graph's own sources mostly confirms the graph. Its report
  has to say so, and say why nothing was proposed, from what the engine decided rather than from a script over
  the canon.
- **Rejected alternatives:**
  - (a) *Keep counts, and stop the second reading declaring known nodes; the construction would copy them from
    the graph.* A misrouted write would then add only edges, which counts see. But a re-emit of an existing
    unverified edge still replaces its span and notes without moving a count. And the check would rest on the
    brief being followed, which is the very thing it checks.
  - (b) *Hash the canon in the command with Bash,* as the field session did. That takes an approval per call,
    and the shell differs between Windows and Unix.
  - (c) *Refuse an unrouted write while a construction is being built.* The engine cannot tell an unrouted write
    from an ordinary one. Any such state would lock the primary for the whole session.
  - (d) *Propose a `joined_otherwise` edge as a candidate.* §9 defines the step as structure between nodes not
    adjacent here. A second relation on a joined pair is another mechanism, and needs its own decision. It is
    counted, so the report shows the disagreement.
- **Accepted trade-offs:**
  - The digest moves on any change to a note, including another session's legitimate write during the build.
    The command then stops and tells the user, who can tell the two apart.
  - `untyped` counts edges, while an untyped pair yields one `bridges`.
- **Pinned in:** `tests/test_fix_perturb_leak_check.py` (14 tests).
  - Against 0.19.0 the module does not import, because `ensemble_tally` does not exist, so all 14 fail.

## On Windows the venv is built on the setup's own Python, and a failed build says so (2026-11-16)

- **Decision:**
  - On Windows, `bootstrap.install_with_uv` passes `--python <sys.executable>` to `uv sync`
    (`_uv_python_pin`). That is the interpreter running bootstrap, which the launcher and the hook found
    and `provision` checked to be ≥ 3.10. A `UV_PYTHON` the user set is kept. Other platforms keep uv's
    choice.
  - A failed build leaves `provision.failed` beside `provision.log`: JSON `{at, error}`, one line naming the
    step and its cause (`_failure_line`). An Application Control refusal (WinError 4551) is named as such,
    with the refused file, which `bootstrap.run` now attaches since Windows' error carries none. Any OSError
    during a build is caught and recorded, no longer a bare traceback. `_ok_with_reconcile`, the one
    success exit, removes the record.
  - `launch_server.mjs` ends its wait as soon as a record written after its own start appears
    (`waitUntilReady`'s `failed`), and reports the failure with its cause. At the deadline with an older
    record, it says a build is running but the last one failed, and what failed.
- **Field run it answers** (0.19.1, 2026-11-16, Windows 11 with Smart App Control on):
  - The engine venv had been built by uv on its managed CPython 3.12.13 (python-build-standalone), while
    bootstrap ran on the PSF-signed python.org 3.14.3. A Windows venv's `python.exe` is a copy of its base
    interpreter's launcher, here an unsigned 45 KB file.
  - At 12:48 UTC Smart App Control refused that file, which had run the engine for days. The Code
    Integrity log shows no cached verdict, a cloud lookup, and a fail.
  - At 13:02 the next session's readiness check could not run the venv's interpreter, so it fell back to
    the running interpreter's identity, the stamp mismatched, and a rebuild began. It failed at the import
    check with WinError 4551 and removed the venv. Four more rebuilds created fresh venvs on 3.12.13 and
    failed the same way.
  - Each launch said the setup was "still being set up in the background", normal after an update, and
    suggested `MCP_TIMEOUT`. The field session first suggested raising it, then found the cause in
    `provision.log` and the event log. A uv venv built on the python.org interpreter started.
  - The 0.19.1 update was not the trigger: the session before ran 0.19.1 on the existing venv with no
    rebuild.
- **Why the setup's own interpreter:**
  - It is the interpreter the setup already chose and checked. uv's preference for its managed Python
    silently put a different one, with a different launcher, under the engine.
  - On Windows the venv's `python.exe` is that interpreter's launcher, so the venv is exactly as trusted
    as the Python the user installed. That is signed for the python.org installer.
  - Elsewhere a venv's interpreter is the base one itself, so nothing is gained by overriding uv there.
- **Why a record file:** the build runs in a detached worker whose exit code reaches nobody. The launcher
  already polls the data folder for the stamp, so one more file read is the whole channel. Removed on
  success, a record always means no build has succeeded since.
- **Rejected alternatives:**
  - (a) *Detect WinError 4551 and only then retry on the setup's interpreter.* That adds a second path a
    test can only fake. The first build would still land on the unsigned launcher, and stay there until
    Windows' verdict flips.
  - (b) *Rebuild every existing Windows venv now.* A venv that works would cost every Windows user a
    rebuild, and a first session that cannot connect, for a risk that has hit one machine. It moves on its
    next rebuild instead.
  - (c) *Run the base interpreter with the venv's packages instead of the venv's `python.exe`.* A venv is
    found through `pyvenv.cfg` beside its executable, and emulating that is a larger change than choosing
    the interpreter.
  - (d) *Raise the launcher's wait.* The build had not been slow: it failed. A longer wait only delays the
    message.
- **Accepted trade-offs:**
  - On the field machine the venv moves from Python 3.12 to 3.14. The lock has win_amd64 wheels for cp314
    or abi3 for every compiled package, so nothing compiles. Whether Smart App Control lets those DLLs load
    is known only once the build runs there. If it does not, the record names the refused file.
  - A record that cannot be written costs only the launcher's explanation; the build's outcome is the same.
- **Pinned in:** `tests/test_fix_windows_signed_venv.py` (14 tests).
  - Against 0.19.1 all 14 fail: the platform helper they patch does not exist there, nothing writes the
    record, and the launcher's wait has no failure to end on.

## Leiden through igraph when leidenalg cannot load, and kg-diverge shows the whole round (2026-11-19)

- **Decision:**
  - `projector.leiden_membership(undirected, seed, resolution)` runs leidenalg's
    `RBConfigurationVertexPartition` when leidenalg loads and runs. Otherwise it runs igraph's built-in
    `community_leiden(objective_function="modularity")` at the same resolution, with igraph's generator
    swapped for a private `random.Random(seed)` and restored afterwards.
  - `projector._leiden` (seed 42) and `generate._repartition` (seed 7, resolution 4.0) both call it. Each
    keeps its label-propagation fallback for an engine where igraph itself cannot run.
  - The bootstrap probe and the engine's preload log name igraph's Leiden as the fallback.
  - `/burgess:kg-diverge` step 7, after the slate, lists every other idea ingested that round in two or
    three plain lines with an example, and invites pinning any idea of the round.
- **Field run it answers** (0.19.2–0.19.3, 2026-11-16 to 11-19, the first field `/burgess:kg-diverge`, on
  Windows with Smart App Control on):
  - At the engine starts of 11-18 at 12:13 and 15:25, the preload logged "leidenalg unavailable
    (ImportError: DLL load failed while importing _c_leiden …)", and every projection would have used label
    propagation.
  - After the 0.19.3 rebuild leidenalg loaded again. Smart App Control decides per file and per lookup, in
    either direction. The canon did not change in between, so the field graph kept its Leiden communities.
  - The session's step 7 showed six of twelve ideas per round. Round 2 showed the rest as a one-line table,
    the user could not tell what they were about, and one pin went to an idea never explained. From round 3
    the session explained every idea on its own initiative.
  - 0.19.3 recorded its test count from the Windows run (2254 passed, 4 skipped) instead of Linux (2255, 3).
- **Why igraph's Leiden:** igraph's DLL is a core import, so it loads wherever the engine starts at all.
  Its Leiden optimizes the same objective, and on the karate club it finds the partition leidenalg finds.
  Label propagation is a different algorithm: the communities it draws, and every rank, bridge and
  generation built on them, would change whenever Windows changed its mind about one file.
- **Why the whole round:** the slate is the engine's diverse pick for attention, not a filter on what the
  user may keep. An idea the user cannot read cannot be pinned on purpose. Earlier rounds' ideas are not
  repeated.
- **Rejected alternatives:**
  - (a) *Always use igraph's Leiden and drop leidenalg.* That would redraw every installation's
    communities, since the implementations differ in their random draws, for a failure seen on one
    machine.
  - (b) *Remember a failed leidenalg import for the life of the process.* A module-level flag leaks between
    engines and tests; the retried import costs little.
  - (c) *Show the rest of a round only when the user asks.* The user cannot ask about ideas they have not
    seen.
- **Accepted trade-offs:**
  - Where leidenalg cannot load, communities come from a second implementation and can differ in detail
    from leidenalg's.
  - A round's message grows by about six short paragraphs.
- **Pinned in:** `tests/test_fix_leiden_igraph_fallback.py` (7 tests) and `tests/test_fix_diverge_presents_rest.py`
  (2 tests).
  - Against 0.19.3, 6 of the 9 fail. The 3 that pass pin what 0.19.3 already did: the result with
    leidenalg, the last resort without igraph, and two cliques, which label propagation also separates.

## kg-diverge reads plugin files by path and resumes from recall; the cold-start threshold is the embedder's own (2026-11-20)

- **Decision:**
  - `/burgess:kg-diverge` names every plugin file it uses by `${CLAUDE_PLUGIN_ROOT}`:
    `skills/burgess/references/{operators,axis_inference,judge_rubric}.md` and the templates under
    `pack/domains/` and `pack/domains/examples/`. It says to open them with the Read tool, never with Bash,
    and never to read `.kg/diverge/` files.
  - `kg_diverge_init` returns the resolved `axes`, `unit_of_generation` and `candidates_per_generation`.
    `kg_diverge_recall` returns the same, plus `session_id` and `seed`, from the engine's own state. Step 8
    gains "After a compaction": call recall first, keep its seed, and never re-init with another session id.
  - The monitor's cold-start similarity threshold resolves like `dedup_tau`. `engine.monitor_cos_threshold`
    now defaults to `null`, meaning the embedder family's own value, `monitor.default_cos_threshold`: 0.55
    for `hash`, 0.67 for `static`. A domain can still pin a number.
  - `kg_diverge_remember`'s description and step 7 say what comparisons do: the engine only stops asking a
    pair already answered and tallies the answers for recall. Neither the slate nor the parents read them.
    Step 7 also says a slate brings earlier ideas back, and that a repeat is no reason to discard.
- **Field run it answers** (0.19.4, 2026-11-19, Windows session 6cedf547: 3 rounds, 48 ideas,
  `research_hypotheses`, `/effort max`):
  - All 19 Bash and PowerShell calls waited for the user's approval. Seven of them hunted for or read
    plugin files: find, ls, cat and sed on `operators.md` and `research_hypotheses.yaml`. Another read
    `axes.json` and `pins.json` after a compaction. Those seven waited 5757 s in all, including 845 s and
    4604 s before the first round, while the user was away.
  - The command had named `references/operators.md` and `pack/domains/...` as relative paths, which lead
    nowhere from the project. The first field session had found the same files with Glob and Read, which
    asked nothing; this one used Bash.
  - The first batch scored a mean cosine of 0.5807 against the absolute 0.55 (`calibrated: false`). The
    session regenerated, and told the user the twelve "hablaban de mutación con las mismas palabras". They
    were twelve distinct mechanisms. The fourth batch scored 0.581 and passed against the calibrated 0.6855.
  - The session explained a lost idea's return by «las comparaciones pesan poco en la selección». It
    suggested discarding two ideas because they kept coming back («si no quieres verla más», «que ya ha
    salido tres veces»); one of them was the parent of two later ideas. The user discarded nothing.
- **Measurements behind 0.67** (potion-multilingual-128M, WSL, the engine's own embedder and
  `mean_pairwise_cosine`; the harness reproduced all 11 field values to four decimals):
  - Field generations of both sessions, 12 ideas of 55–90 words each, all healthy: 0.45–0.58, mean 0.52.
    The calibrated limits the monitor reached from the third generation: 0.62–0.70.
  - Batches written for the measurement, twelve variations of one mechanism each:
    - 57–61 words per idea: 0.56 and 0.62;
    - 13–28 words per idea: 0.36–0.55 (six batches, Spanish and English).
  - The healthy field ideas cut to their first 25 words: 0.26–0.41.
  - Two healthy batches translated to English: 0.53 and 0.54.
  - The same healthy batch with the brief restated at the start of every idea: 0.77.
  - The selftest's samey fixtures: 0.89 and 0.90.
  - So under potion, mean cosine follows idea length about as much as sameness. At equal length a
    same-mechanism batch scores about 0.05–0.15 above a healthy one, and the ranges overlap.
- **Why 0.67:**
  - It is what the calibrated rule computes from a typical healthy baseline: the field mean, 0.52, plus the
    margin, 0.15. The first generation is then judged as the third will be, and the same similarity no
    longer gets opposite verdicts in rounds 1 and 4 of one session.
  - 0.55 sat inside the healthy range, so it fired on a narrow brief's long ideas and not on a short
    collapse.
- **Why paths and returned axes, not more search hints:**
  - A path that resolves needs no search. Claude Code fills `${CLAUDE_PLUGIN_ROOT}` in command text (as
    `/burgess:kg-eval` relies on; seen in the field as `C:/Users/…/burgess/0.13.2/…`), and in the field sessions
    that used them, Read and Glob asked nothing for plugin files.
  - The axes are engine state, and a compaction loses them along with the session id and the seed. One
    recall call restores all of it, with no file to read.
- **Rejected alternatives:**
  - (a) *Keep 0.55 and let the agent overrule an uncalibrated flag by inspecting the mechanisms.* That puts
    the judge back over the geometry that the monitor exists to keep independent.
  - (b) *Measure similarity over the `mechanism` strings, or normalize it by length.* Both may separate
    sameness better under potion, but each needs its own calibration and changes what the monitor
    measures. That is more than a patch.
  - (c) *Serve the reference texts through an MCP tool.* The Read tool already reads plugin files without a
    prompt; a resolvable path was the missing piece.
  - (d) *Make the slate read comparisons, so that the old wording becomes true.* The slate is the DPP's
    diverse pick. Letting answers steer it is a design change, not a wording fix.
- **Accepted trade-offs:**
  - Under `static`, a same-mechanism batch of long ideas (0.56–0.62) is no longer flagged at cold start.
    The calibrated rule misses most of those too: only the most similar (0.624) clears the lowest field
    limit (0.622). A template-like collapse (0.89) is still flagged.
  - `local` (bge-small) keeps 0.55 for lack of measurements, though the selftest's docstring already
    expects it to misfire there.
  - An axis's meaning still lives in the template's comments. Reading them is a Read at a given path.
- **Pinned in:** `tests/test_fix_diverge_paths_coldstart.py` (16 tests).
  `tests/fusion/divergence/test_engine_config.py` now expects the `null` default.
  - Against 0.19.4, 14 of the 16 fail. The 2 that pass pin what 0.19.4 already did: recall on a project
    never inited, and a comparison leaving the next slate alone. Two of the 14, the calibrated rule and
    the template-like collapse, fail there only because the monitor's helper took no embedder.

## kg-diverge saves every idea through the engine, beside the brief's state and never in the project root (2026-11-20)

- **Decision:**
  - A candidate may carry an `explanation`: the two or three plain lines, with an example, that the agent
    shows the user. The record keeps it, a slate item returns it, and nothing in dedup, placement, novelty,
    the slate, the parents or the monitor reads it. Geometry still runs on `text` alone.
  - Each record notes its `batch` (one non-empty ingest, numbered like `meta.cycles` after it) and
    `slated_in`, the batches whose slate showed it. Both live in the session zone, and only the export
    reads them.
  - New tool `kg_diverge_export(project, brief)` (35 in all) and CLI `export`. It writes every record of
    the current session to `.kg/diverge/<brief>/ideas-<brief>-<session>.md` and returns the path. Per idea
    the file holds the text, the explanation, the descriptor, the operator and parents, the slates, and the
    user's pins, discards, comparisons and materializations. It changes no state, and nothing reads the
    file back.
  - `/burgess:kg-diverge` writes the explanation when it generates (step 4, "Layer 3"), presents it in step
    7, and calls the export in a new step 11. It never builds the file itself. A copy elsewhere is one
    command that asks for permission.
- **Field runs it answers** (both field sessions, Windows, 2026-11-16 to 11-19 and 2026-11-19):
  - At the end of each the user asked for every idea in a Markdown file, each one explained. The session
    saved that as a feedback note: take the texts from `session/candidates.json`, and recover the examples
    of earlier rounds from the transcript.
  - On 2026-11-19 the session read the store and its own transcript with Bash scripts, and wrote a 37 KB
    generator script that embedded the texts, then ran it with Bash. A heredoc attempt failed with
    ENAMETOOLONG. Ten prompts, about two hours of waiting. The explanations of the rounds before the two
    compactions existed only in the transcript.
  - 0.19.5 told the command never to read `.kg/diverge/`, so the feedback note and the command now
    contradicted each other, and no sanctioned way to export was left.
- **Why the engine writes the file:**
  - The first session's file was 111 KB for 86 ideas. Written by the agent, every byte is model output.
    That is what drove the field session to a script, and after a compaction the agent no longer has the
    early rounds anyway.
  - The engine holds every idea already. With the explanation stored at ingest, nothing has to be dug out
    of a conversation.
- **Why there, and nowhere the agent names:**
  - In the field the project folder IS the source folder (`source_path`), and a directory source is every
    `.md` at its top level (`SourceSet.resolve`). An export in the project root would be read by the next
    `/burgess:kg-build` as a source document, and the session's ideas would come back as spans that ground
    claims: hypotheses laundered into evidence, the reverse of the propose-lane rule. The dot-directory is
    skipped by both the directory resolution and a recursive glob (tested).
  - An MCP tool's write passes no permission check, unlike a Write or a Bash command. A tool that wrote to
    any path the model gave could plant a file in, say, a `.claude/commands/` folder. A fixed place under
    the engine's own state folder keeps the tool's reach where it already was.
  - One file per session id: a second export in a session replaces it with a superset, and a later session
    cannot overwrite an earlier one's.
- **Rejected alternatives:**
  - (a) *`kg_diverge_recall` returns every idea and the agent writes the file with Write.* That costs the
    file's size in output, and the explanations of compacted rounds are still lost.
  - (b) *The engine writes to the user's Downloads folder, or to a path the agent passes.* That is a write
    outside every permission check, decided by the model (above). The user's Downloads habit is served by
    one copy that asks.
  - (c) *Write the export into the project folder, where the user looks.* That is source laundering
    (above).
  - (d) *Store explanations as a `kg_diverge_remember` event.* Preference memory is durable, so
    explanations would outlive the records they explain (I10). It would also take twelve more calls per
    round.
  - (e) *Record the near-duplicates the ingest drops, so the export holds literally every idea sent.* The
    ingest has never kept them, and the tool description says so. Recording them is a change to the
    ingest contract, not to the export.
- **Accepted trade-offs:**
  - The file's own labels ("Batch", "pinned", "beat", "lost to") are English, like every view the engine
    renders. The ideas, explanations and brief are in the user's words.
  - The brief is not engine state: the agent passes it, and without it the file has no heading quote.
  - Ideas ingested before 0.19.6 have no explanation or batch. The export lists them first and names them in
    `unexplained`; it does not rebuild them.
- **Pinned in:** `tests/test_fix_diverge_export.py` (12 tests). `tests/fusion/test_diverge_surface.py` counts
  35 tools.
  - Against 0.19.5, 11 of the 12 fail. The one that passes pins what 0.19.5 already did: it ignored the
    field, so an explanation could not move an idea.

## kg-diverge keeps two diverse parents, draws them again each round, and asks about the round's ideas (2026-11-21)

- **Decision:**
  - `kg_diverge_parents` returns every pin plus at least `memory.MIN_DIVERSE_PARENTS` = 2 diverse elites.
    `k` is still the total, but it grows to the pins plus two when it is smaller than that. Fewer come
    back only when the archive has fewer elites to offer.
  - The diverse elites are drawn by `diversity.d2_sampling`, the k-means++ seeding rule, from
    `np.random.default_rng([seed, meta.cycles])`. Each pick is drawn with probability proportional to its
    squared cosine distance from the nearest idea already chosen, the pins first. Without a generator
    `memory.select_parents` is still the max-min walk, which the ported donor suite pins.
  - `memory.select_ask_pairs(fresh=...)`: when none of the chosen pairs names an idea of this round, the
    last chosen pair gives way to the most informative unanswered pair that does. The other side of that
    pair comes from the slate or from this round. With fewer pairs than asked for, it is appended instead.
    The ingest passes the round's survivors that hold a niche, minus discards.
  - `/burgess:kg-diverge` step 7 asks such a pair by the idea's id, as it was explained in the rest of the
    round. Step 8 says to leave `k` alone.
- **Field run it answers** (andamiaje-ia-clasica, Windows, 2026-11-20/21, on 0.19.6, five rounds, 60 ideas):
  - The pins went 2, 3, 4, 5 over rounds 2 to 5. The agent passed `k=5` in round 3 on its own, then the pins
    plus two at the user's request. With the default, round 4 would have had no diverse parent at all.
  - The diverse parents were c2g and c2k in rounds 3 and 4. In round 5, after a new pin, they were c2g and
    c1k. Every one of the 60 ideas held a niche of its own with fitness 1.0, so the walk had nothing but the
    fixed geometry to go on.
  - The slate was c1d c2k c2g c2e c1k c2n in rounds 2, 3 and 4; in round 5 c5c replaced c2n. The questions
    of rounds 3 and 4 were c1d-vs-c2e, c1d-vs-c2n, c2e-vs-c1k and c1d-vs-c2g, so the 24 ideas of those
    rounds were never compared. c1d was in five of the eight questions the user answered.
- **Why a floor, not a new meaning for `k`:**
  - Reading `k` as the number of diverse parents would change what every caller gets. The floor changes
    nothing with up to two pins, the common case that the donor tests cover, and adds only when pins crowd
    the default. Two is what the default already gives with two pins, and what the field agent kept by
    itself.
- **Why D² sampling:**
  - It keeps the purpose of the walk, distance from the pins and from each other, while a different far
    idea can come up each round. Uniform sampling would drop that purpose. A k-DPP sample is the textbook
    choice, but it needs an eigendecomposition of the elite kernel to pick two ideas. D² is the standard
    randomized form of the max-min walk, with the same seeds-first contract.
  - Keyed by the seed and `meta.cycles`, so it persists nothing. The same call within a round returns the
    same parents, and the agent may call twice. The slate stays deterministic (`select_diverse`,
    review-r8-19). The parents affect which stepping stones are offered, never what is true (I5).
- **Why one fresh question, not a fresh slate:**
  - The slate is the archive-wide diverse pick by design, and when it does not change that is a reading too:
    the round's ideas did not widen the spread. The questions are where the stuck slate hurt, because the
    user could compare only old ideas.
  - Only the last pair gives way, and only when no chosen pair names a fresh idea. So round 1, whose slate is
    all new, and a round whose slate already brings a new idea into a question are unchanged (tested).
  - Fresh items are niche holders only. A state prune always keeps elites, so a question never names an idea
    the store may drop before the user answers.
- **Rejected alternatives:**
  - (a) *Read `k` as the number of diverse parents.* It changes every caller (above).
  - (b) *Rotate the diverse parents away from ideas already bred from.* The genealogy is what the agent
    declares, and a session that does not fill it in would keep the old behaviour.
  - (c) *Reserve slate places for this round's ideas.* That changes what the slate is and how it is picked.
    The command already explains every idea of the round, and the export keeps all of them.
  - (d) *Make both questions name new ideas.* The slate pair still compares the ideas the engine finds most
    spread out. One question out of two is enough to end the drought.
- **Accepted trade-offs:**
  - The diverse parents of a round are no longer the two most extreme ideas, only far ones. Two sessions
    with the same seed and the same history still get the same parents.
  - A fresh question may name an idea that is not on the slate. The command explains every idea of the
    round, so the agent asks it by id.
  - NumPy may change a Generator's streams between versions. Reproducibility holds within one install, and
    a session needs no more. The tests pin properties, not particular picks.
  - The export's English labels, a 0.19.6 trade-off, stay as they are.
- **Pinned in:** `tests/test_fix_diverge_parents_and_pairs.py` (24 tests).
  - Against 0.19.6, 17 of the 24 fail. The 7 that pass pin what must not change: four parents with up to two
    pins, an explicit larger `k`, the same parents twice within a round, the max-min walk without a
    generator, and round 1's questions on its own slate.

## kg-diverge says at the end of every round what reaches the graph (2026-11-21)

- **Decision:**
  - `/burgess:kg-diverge` step 7 ends every round with one line on what reaches the graph: nothing goes in
    unless the user asks; when they ask, the pinned ideas go in, and any other idea they name is pinned
    first.
  - The command's *Materializing pins* note says how to carry an idea that is not pinned: pin it with
    `kg_diverge_remember`, then materialize it. It also says what that pin does besides: it is a parent of
    every later round of the brief, and it lifts the idea's discard (pin and discard are exclusive per id;
    the latest event wins). And it says that an idea in the graph comes back in every `/burgess:kg-ground`
    pass while it stays `unverified`.
  - Step 7's pin bullet named `/burgess:kg-generate`'s propose lane as the way into the graph. It now says
    the pins are the only ideas that can go in, when the user asks, through the materialize note.
  - The engine is unchanged: `kg_diverge_materialize` still takes pins only.
- **Sessions it answers** (two test sessions, Windows, 2026-11-21, on 0.19.7; the developer's WSL session
  answered every round at the user's request):
  - Each session had five rounds and 60 ideas, and five pins at the end. When the user asked to carry them
    into the graph, 10 nodes went in.
  - The user then asked whether the ideas had gone into the graph as candidates, and later why only 10 of
    the 120 could. No round had said that nothing enters the graph unless the user asks, or that only pins
    can be carried.
  - The user asked for all 120. The other 110 had to be pinned first, which made all 60 ideas of each brief
    parents and lifted the six discards of those sessions. The command said nothing about that path or its
    cost. The next `/burgess:kg-ground` judged all 120, at about $2.55, and left them `unverified`. Every
    later pass will judge them again.
- **Why every round:** pinning is a per-round choice, so the reminder sits where the choice is made, next to
  the pin and discard prompts. The user asked for it at the end of every round. One line is the cost.
- **Rejected alternatives:**
  - (a) *Materialize the pins at the end of the session unless the user says no.* The user chose the reminder
    over it on 2026-11-21. It would reverse the kickoff's Q5 decision that nothing enters the graph
    implicitly, and every session's pins would join every later `/burgess:kg-ground` pass.
  - (b) *Say it only when the session ends.* By then the pins are chosen, and the user asked for every round.
  - (c) *Let `kg_diverge_materialize` take ideas that are not pinned.* The pin is the explicit selection, and
    pinning first makes the side effects visible: a new parent and a lifted discard.
- **Accepted trade-offs:** one more line in every round's presentation.
- **Pinned in:** `tests/test_fix_diverge_graph_notice.py` (6 tests).
  - Against 0.19.7, 4 of the 6 fail: the round notice, the pin bullet, the materialize note and the user
    docs. The 2 that pass pin the engine path the text now promises. An idea the user names is refused
    until pinned and accepted after. Pinning a discarded idea lifts the discard and makes it a parent.

## kg-diverge keeps its cliché map, opens with the avoided clichés, and can carry the map into the graph (2026-11-21)

- **Decision:**
  - The first `kg_diverge_ingest` takes the agent's cliché map as `cliches`, `{"avoided": [...],
    "held_out": [...]}`: the O_train and O_test of step 3. The engine numbers it `o1, o2, …` (avoided first),
    keeps it in `session/cliches.json`, and returns it from `kg_diverge_recall`. A new session id wipes it
    with the archive (I10).
  - Nothing in the geometry reads the map. The slate, the ask pairs, the monitor and the parents come out the
    same with or without it (tested).
  - Round 1 opens with the avoided clichés, by id. The held-out ones stay unshown until the session ends.
  - `kg_diverge_export` adds a `## Clichés` section. For each held-out cliché, the result's `cliches` carries
    `closest`: the three ideas nearest to it by cosine in the session's embedding space, from
    `originality.nearest_ideas`, which is measurement only. The command shows them at the end.
  - `kg_diverge_materialize(project, cliche_ids=[...])` carries clichés through the same door, on the user's
    word, as `cliche-<brief>-<id>` nodes whose body ends with a `[cliche]` line. A call with `cliche_ids` and
    no `candidate_ids` carries no pins. The ledger keeps clichés under `_cliches`, which the fate sync and the
    re-examinable advisory skip.
  - The grounder contract names the `[cliche]` node an ordinary hypothesis: grounded with support, `rejected`
    without.
- **Sessions it answers** (three test sessions, Windows, 2026-11-21, on 0.19.7 and 0.19.8; the developer's
  WSL session answered every round at the user's request):
  - Step 3 already made the agent map about six clichés, but nothing made it show them. Two sessions listed
    the three they avoided in round 1. The third named one cliché in passing, at the end of round 1.
  - The map lived only in the conversation, so none of the four exported idea files held it.
  - The user asked for the avoided clichés to open every session, and for the clichés to be able to go into
    the graph at the end.
- **Why the held-out clichés wait for the end** (the user's choice): they are the check. Once the user has
  seen them, the pins and comparisons can steer the ideas away from them, and the distance at the end would
  then measure that steering rather than the generation.
- **Why only the held-out ones get a distance:** the avoided ones steered the generation, so a distance to
  them would only grade the steering. Step 3 already says never to validate against O_train.
- **Why an unsupported cliché is rejected** (the user's choice): a pin is a new idea, so having no span is
  what makes it new, and the grounder leaves it unverified. A cliché claims what is usual. If the sources do
  not say it, that is information, and rejecting it also takes it out of every later grounding pass.
- **Why a parameter of the same door, not a new tool:** `kg_diverge_materialize` is documented as the only
  door from divergence into the graph. A second tool would be a second door, and the tool count would change
  everywhere it is stated.
- **Rejected alternatives:**
  - (a) *Show all six clichés in round 1.* The user chose to keep the held-out ones for the end (above).
  - (b) *Leave an unsupported cliché unverified, like a pin.* The user chose rejection (above).
  - (c) *Ingest the clichés as candidates.* They would enter the archive, the novelty scores and the slate,
    the very geometry the map exists to stay away from.
  - (d) *Store the map in the brief's durable memory.* Each session maps its own clichés, and the export and
    the materialization happen in the session that made them.
- **Accepted trade-offs:**
  - `closest` uses the session's own embedder, so it measures how near the texts lie in that space, not
    whether an idea is the cliché. An embedder that differs from the session's, or fails to load, gives
    `closest: []` and never fails the export.
  - The map dies with the session, like the ideas (I10).
  - Nothing forces the agent to send the map: the command tells it to, and a session without one simply has
    no Clichés section.
- **Pinned in:** `tests/test_fix_diverge_cliches.py` (26 tests).
  - Against 0.19.8, 23 fail. The 3 that pass pin what must not change: no `cliches` key without a map, a new
    session starts without one, and `kg_diverge_materialize` with no `cliche_ids` still carries every pin.

## An unsupported pin waits for the sources to change instead of being judged on every pass (2026-11-21)

- **Decision:**
  - New tool `kg_record_unsupported(target_id, kind, note)`, 36 in all. A grounder calls it for each
    `[diverge]` pin it leaves `unverified` for want of support. It appends `{kind, item, at, source_sig,
    item_sig, note}` to `.kg-unsupported-pins.jsonl` beside the canon, under the writer lease, and sets no
    state.
  - The record is refused for anything but an unverified hypothesized item with the `[diverge] pinned` marker.
  - `kg_ground_plan` leaves a pin out while its latest record's source signature (`_source_signature`, the
    sha256 of the sources' contents) and item signature (`groundplan.item_signature`: a node's label and body,
    or an edge's ends, relation, span and notes) match the current ones. Each such pin is counted in
    `queue.unsupported_waiting`.
  - A `focus` skips the ledger, as it skips the attack memory for hubs. The ledger reads fail-open, so a lost
    one only offers the pins again.
  - The grounder contract and `/burgess:kg-ground`'s Stage 1 template say to record. The command reports the
    waiting pins, and says that a focus asks for a fresh look.
- **Field graph it answers** (Windows, 2026-11-21, on 0.20.0):
  - The user carried all 120 ideas of two test sessions into the graph. The contract leaves an unsupported
    pin unverified instead of rejecting it, which is right for a new idea, but nothing recorded that judgment.
  - The pass over the 120 ran ten grounders, cost $2.55, and left all 120 unverified. The ten judged in an
    earlier pass were judged again for the same answer. Every later pass, for any other reason, would have
    paid that again.
- **Why the source signature, not a time or a pass count:** an unsupported pin can only change answer when
  the evidence changes, which means the sources or the pin itself. Waiting a fixed number of passes would
  still repeat a judgment that nothing could have changed.
- **Why a record tool, not `kg_ground(verdict="unverified")`:** `kg_ground` is the verdict monopoly, and
  "unverified" is the absence of a verdict. A `kg_record_*` tool that writes only a ledger is the pattern of
  `kg_record_attack` (0.10.0), `kg_record_edgeless_section` (0.14.0) and `kg_record_generation` (0.17.0), and it
  leaves the verdict paths and their audit untouched.
- **Rejected alternatives:**
  - (a) *Re-queue only the pins whose terms the changed text shares* (the 0.14.4 rule for span-less
    rejected items). It is sharper, but it would need the changed text at plan time, and one more judgment
    per pin per source change is affordable.
  - (b) *Let the orchestrator record the pins its grounders left unverified.* The judgment is the
    grounder's, and the orchestrator only has the grounder's report of it.
  - (c) *Reject unsupported pins after N passes.* That puts a new idea into the failure memory only for being
    new, which the triage rule exists to prevent.
- **Accepted trade-offs:**
  - Any change to any source, even an unrelated one, offers every recorded pin again, once.
  - A pin judged before 0.20.1 has no record, so the first pass after the update judges it once more.
- **Pinned in:** `tests/test_fix_ground_unsupported_pins.py` (17 tests). Against 0.20.0 the file does not
  even import, since the helpers and the tool are new. `tests/fusion/test_diverge_surface.py` now counts 36
  tools, and `tests/test_kg_ground_plan.py`'s queue shape gains `unsupported_waiting`.

## A node's grounder reads the source sections that share its words, and a rejected node can be judged again (2026-11-21)

- **Decision:**
  - `kg_ground_item(kind="node")` adds `source_context` to the node and its incident edges. It holds the node's
    `terms` (`groundplan.node_terms`: the label and body without lineage lines or verdict paragraphs) and up to
    `NODE_SECTIONS` = 3 source `sections`, each `{source_file, section, title, matched, excerpt}`.
    - The units scored are paragraphs (`groundplan.text_units`), and the lines of a table longer than an
      excerpt. A unit must share at least two of the terms, and a term weighs log(units / units that use it)
      (`groundplan.rank_units`). A section ranks by its best unit.
    - The excerpt is that unit with its neighbours, cut by offset from the source text itself
      (`groundplan.unit_excerpt`), so a span copied from it verifies.
    - The index is cached on the sources' signature.
  - An unsupported-pin record carries `evidence: 2`, and `waits_for_sources` honours only that version. The
    0.20.1 records, made by grounders that saw no source text, offer their pins again once.
  - `kg_ground_plan(reexamine=True)`, the command's `--reexamine`, also queues the rejected hypothesized nodes
    the focus names, all of them with no focus. Each item is `{id, kind: "node", reexamine: true}`, counted in
    `queue.reexamine`. A `failed` node is not offered.
  - The grounder contract reads `source_context` for a node and stamps its verdict on a `re-examine` item
    although its `from` is a verdict. `kg_ground` already allows that transition.
- **Field pass it answers** (Windows, 2026-11-21, on 0.20.1):
  - The pass over 120 pins recorded all 120 as unsupported. Its report said: "they searched the spans of edges
    already in the graph, not the full source files. So 'unsupported' means no extracted claim states the idea;
    a passage no edge cites could still exist." The code confirmed it: a node's evidence was `{node, edges}`.
  - Earlier that day the 6 clichés of `memoria-fabrica-agentes` had been judged the same way. One, o3, grounded
    on a passage an edge happened to cite. Five were rejected, permanently.
- **Why words, not spans:** the 0.18.0 `shared_context` places an edge's ends by the spans of their live edges.
  A pin or a cliché has no edge and no span, so the only handle on its text is its own words.
- **Why paragraphs, not sections:** I checked the draft by hand on the field corpus (9 documents, 93 sections,
  1655 units).
  - Scoring whole sections with a +1 inverse frequency let long sections win. They held many common words
    ("escriben", "mantienen", "junto") in unrelated paragraphs, and the passage that states cliché o3 did not
    make the top three.
  - Scored by paragraph, without the +1, o3's first section is Síntesis §Arquitectura with «El «Brain» guarda la
    memoria del proyecto y las decisiones de arquitectura previas…».
  - The hidden-test-suite pin's first section holds «la batería visible sube y la oculta no».
  - Cliché o2 (a vector store queried by RAG) gets the table row «Memoria … herr: bases vectoriales · patrón:
    RAG».
  - From WSL a call took 1.3 s, almost all of it in stat calls on `/mnt/c`. The scoring itself took about
    26 ms per node.
- **Why a version in the record, not a wiped ledger:** the ledger is engine state that a clone may not have,
  and the plan already reads it fail-open. A version says what the judgment saw, so a later change to the
  evidence can stale the records the same way.
- **Why `--reexamine` is explicit:** a rejection is permanent negative memory, and re-opening one is the user's
  call, the same as naming a hub to attack again. Detecting the old rejections automatically would mean
  stamping evidence into the §1.8 audit log, whose records back forge detection, for a one-time repair.
- **Rejected alternatives:**
  - (a) *Let a node's grounder read the source files.* The contract keeps grounders off files so that every
    batch judges the same scrubbed excerpts, and the excerpt is the check.
  - (b) *Give a node every section that names any of its words.* On the field corpus that is most sections. The
    rarity weighting, the two-word floor and the paragraph unit keep it to the ones that discuss the node.
  - (c) *Re-open the old rejections automatically.* See above: it needs an audit-log format change.
- **Accepted trade-offs:**
  - Words match by form (`buildplan._forms`: plurals folded), not by meaning. A node phrased in other words than
    its source gets weaker sections, and the grounder still judges what the excerpt states.
  - The first pass after the update judges every unverified pin once more, about 2.50 USD on the field graph.
- **Pinned in:** `tests/test_fix_ground_node_evidence.py` (16 tests).
  - `tests/test_fix_ground_unsupported_pins.py` now checks that a record without an evidence version no longer
    waits.
  - `tests/test_kg_ground_plan.py`'s queue shape gains `reexamine`.

## External sources with an epistemic level: the level vetoes a verdict, never decides one (2026-11-21)

- **Decision:**
  - `kg_source_add` (`evidence.py`) registers an outside text. The engine fetches a URL itself (stdlib urllib,
    a generic User-Agent) or reads a local `.md`/`.markdown`/`.txt` (verbatim) or `.html` file, extracts the text
    by a fixed stdlib `html.parser` rule (`html-text/1`), and writes `ext-<slug>-<8 hex>.md`, its record
    `<stem>.source.json` and, for a fetched page or HTML file, the bytes under `raw/`, into `<project>/evidence/`.
    PDF is refused. `preview=true` returns what to propose a level from and writes nothing.
  - The record holds a **level** (1 reviewed, 2 institutional, 3 editorial, 4 author or community, 5 unfiltered),
    a **role** (primary, secondary, tertiary), **marks** (interest, corrected, retracted, superseded),
    `retrieved_at` (the one date the engine certifies), `published` with `published_from` (`page` or `caller`),
    `level_by` (always `agent` through the tool), and the sha256 of the raw bytes and of the copy.
  - `SourceSet(path, extra=…, exclude=…)` appends the registered copies after the configured sources. The
    per-file views (`texts`, `verifies`, `files_containing`, `has_file`) see them; `concat` and `normalized` stay
    the configured corpus, and `full_concat` covers both. `_SourceResolver.verify()` builds that set; the
    projector, `kg_write`'s boundary, `kg_ground` and `kg_ground_item` read it, while `kg_build_plan`,
    `kg_section`, coverage and the specificity corpus keep reading the configured sources.
  - `kg_ground`: support (a promotion span, or the span of a non-hypothesized edge being grounded) must lie in a
    configured source or a usable copy (level 1–4, neither retracted nor superseded), else `support-not-usable`.
    A promotion records the named file if usable, else the first configured source, else the usable copy of the
    highest level. A `support_note` is recorded as `citation (unchecked): …` and returns
    `support: unchecked-citation`.
  - `kg_ground(verdict="failed", refuted_by=<counter-edge id>)`: required once any source is registered. The
    counter-edge must exist, be typed `attacked_by` / `confounded_by` / `collapses_into`, touch the claim and
    carry a span the engine can place. `evidence.failed_veto` then refuses `failed-by-unusable-source`,
    `failed-across-own-and-external` and `failed-by-lower-level`. The id is appended as `refuted by: <id>`.
  - `kg_source_list` reports the registry, its `problems` and `unregistered` files, and `support`: grounded edges
    and nodes by where their support lies (`own`, `external` by level, `unchecked_citation`, `unlocated`), with
    the claims resting on a source since marked unusable. `kg_source_set` changes a record, never the copy.
  - `kg_ground_item` adds `span_source` and labels every external excerpt with `source`; a node's
    `source_context` adds up to 3 sections from usable copies after its best 3. `kg_ground_plan` adds
    `evidence`, the usable copies, for the adversarial grounder's search.
  - `/burgess:kg-sources` (`add` with a preview and the user's confirmation, `list`, `set`) is the command; it
    may call only the three tools. The grounder and adversarial-grounder prompts and `/burgess:kg-ground`'s
    Stage 2 template carry the levels and `refuted_by`.
- **Origin:** the user asked for a command that finds sources able to verify, positively or negatively, what
  the graph leaves unverified, with sources classified by epistemic level, and pasted a five-level pyramid
  (peer-reviewed, institutional, journalism, opinion and community, noise) to improve. Two follow-ups the same
  day settled the rules: whether the higher level should win a contradiction, and, in a side chat the user
  agreed with, whether the newer source should win between equals. The user approved building it with my
  recommendations («Sí, empieza»). The search itself is the next step: this release registers the sources the
  user names.
- **Why a level, a role and marks, not one scale:** the pyramid ranked by kind of publication, but what a source
  is worth depends on the claim. A maintainer's post is the best source for "the maintainer announced X"; in AI
  the primary literature is arXiv; a vendor's documentation is the authority on what its product does, not on
  whether it is better. So the level says only what filter the text passed, the role how far it is from the fact,
  and the marks what qualifies it. The three stay separate, like the canon's three axes. The user's notes sit
  outside the scale (`own`): through 0.20.2 every `grounded` meant "my notes say it".
- **Why the level vetoes and never decides** (the user proposed "the higher level wins"): the level is the
  weakest field in the record (an agent proposes it, a click confirms it), while a span is checked letter by
  letter. A source of a higher level can be outdated, retracted or simply wrong (in the 2015 psychology
  replication project about 36 % of the results replicated). Many apparent contradictions differ in scope,
  time or definition, which `reconciles_with` exists to record. And a `failed` is negative memory that is never
  pruned, while an error in a view is only a wrong order. So a veto removes what a refutation may do and the
  text still has to refute the claim.
- **Why the notes and an external source never fail each other:** "do my notes say it?" and "does outside
  evidence support it?" are two questions. Overwriting the first with the second would erase what the notes
  say. The clash stays a visible counter-edge, and correcting the note is the user's call (R3 then flags the
  verdict whose span left). The user accepted this through the side chat.
- **Why the engine fetches:** WebFetch answers a prompt about a page with a small model, so a span copied from
  its answer would be verbatim of a paraphrase. A copy the engine made, with its hash, is what makes an outside
  span checkable. The extraction is stdlib-only because Smart App Control blocks unsigned native code on the
  user's Windows machine (sklearn, 2026-11-16).
- **Why copies are never extracted:** they are evidence for items the graph already has. Extracting a paper
  would flood the graph with its content and move the specificity corpus.
- **Rejected alternatives:**
  - (a) *One reliability score per source.* It collapses the filter, the distance from the fact and the
    qualifications into one number the claim's type would contradict.
  - (b) *The higher level wins a contradiction* (the user's first proposal). See above. Its ordering survives as
    the default order of a dispute in the views, planned with the clash classification.
  - (c) *The newer source wins between equals* (the side chat). It fits one kind of clash, a fact that changed,
    and that is `obsolete`, not `failed`. It fails for facts that do not change (history, attribution, a given
    experiment's result), for copies, for results that alternate, and for unclear dates. Planned with the clash
    classification, with three refinements: supersession recorded on the claim, not the source; publication
    dates compared, never the retrieval date; the newer source primary for the new state or of an equal or
    higher level.
  - (d) *Let a hand edit of a copy count.* It would let anyone forge a span the engine vouches for.
- **Accepted trade-offs:**
  - `level_by` is `agent` for everything registered through the tool, since the tool surface cannot prove a
    human chose it; the command asks the user to confirm before registering.
  - The HTML rule is simple: navigation and footers go, boilerplate inside the body stays. A page the rule reads
    badly can be saved as `.md` and registered as a file.
  - Some sites refuse a generic User-Agent; the fallback is the same.
  - Registering any source wakes every waiting pin, so the next pass judges them all once more against the
    larger corpus.
- **Open:** the search for sources (`find`), and the clash classification with `obsolete` and the dispute view.
- **Pinned in:** `tests/test_fix_external_sources.py` (42 tests). `tests/fusion/test_diverge_surface.py` counts
  39 tools; `tests/test_fix_command_names_and_judge_cost.py` counts 10 commands.

## Every source has a level, the notes included, and the project sets the level it requires (2026-11-21)

- **Decision:**
  - `evidence.Policy`, kept as `<project>/evidence/policy.json` and set with `kg_source_policy`: `required_level`
    (1–4, default 4), the worst level that may still support or refute; `notes_level` (1–5, default 4), the level
    of a configured file with no record of its own; per-file records `{level, role, marks, note}` set with
    `kg_source_set(<note basename>)`; `build_from_notes` (default true). A malformed file is reported and the
    defaults apply.
  - `evidence.level_unusable` adds `below-required-level`; `note_label` labels a configured file (class `own`)
    like a registered copy; `failed_veto` is one rule for every source (unusable refutes nothing, a lower level
    never fails a higher one). `failed-across-own-and-external` is removed.
  - `EvidenceRecord.build`: a registered copy extracted like a note. `SourceSet(content=…, path_is_content=…)`
    separates content (`concat`) from evidence-only files; `_SourceResolver.resolve()` is the content set
    (the notes if `build_from_notes`, then the copies with `build`), and `verify()` the content followed by the
    evidence-only files. `kg_build_plan` lists the content set's files.
  - `kg_ground(grounded, support_span=…)` on a span-present edge records `support: {"span", "source_file"}` in its
    notes; `_edge_support` is the usable file of the highest level among its span's and those passages'.
    Grounding refuses `support-not-usable` with `source_level` and `required_level`.
  - `kg_ground_item` labels every passage with `source`, adds `support_source`, and `support_context` (usable
    sections ranked by the claim's words) when the claim's support is not usable or a proposal has no usable
    shared section. The section index holds usable files only.
  - `kg_record_unsupported` also accepts an unverified edge whose span lies only in unusable sources, and a
    hypothesis while the notes' default level is below the required one; the plan leaves out any recorded item
    whose record still matches. A non-default policy's fingerprint joins `_source_signature`.
  - `kg_source_list` adds `notes`, `policy`, `support.own` by level, and `on_unusable` for claims whose best
    support is no longer usable. The grounder gets step 1e (support elsewhere, or unverified and recorded, never
    rejected for its level); the adversarial grounder, `/burgess:kg-ground` and `/burgess:kg-sources` (a `policy`
    action, note levels, `build`) carry the model.
- **Origin:** after 0.21.0 the user asked what sense it made that notes of unknown level verify an idea like a
  source, and whether a graph could be built from level-1 sources alone with `/burgess:kg-sources`. Both pointed at
  a flaw: `grounded` still meant fidelity to the notes, the notes ranked above every source and were shielded
  from them, and registered sources were never extracted. I proposed this model and doing it before the search;
  the user approved («Sí, el modelo primero»).
- **Why the notes stand at 4:** a personal synthesis is a text by an author nobody reviewed, which is level 4's
  definition, even when it cites reviewed papers; those papers can be registered themselves.
- **Why the uniform veto reverses the 2026-11-21 side-chat decision:** that decision kept the notes out of reach
  because the notes had no level. Once they have one, a special rule for them is the inconsistency the user
  objected to. The answer «Sí, el modelo primero» approved the model as proposed, with this change flagged.
- **Why corroboration is a notes segment, not a second span field:** an edge's id is its triple, so a second
  edge cannot carry the support; a new canon field would touch the model, the merge driver and the reconciler.
  The JSON segment survives ` | ` inside a span, as the 0.19.0 passage does, and canon keeps a verdict edge's notes.
- **Why "unverified and recorded" instead of `rejected`:** a rejection is permanent negative memory meaning no
  source states the claim. Under a strict policy the notes do state it, below the level, so rejecting would
  record a falsehood and spend a verdict the next registered paper could not reopen.
- **Rejected alternatives:**
  - (a) *Notes that propose but never verify, always.* It discards the notes' value in every project that does
    not want a strict level; the policy makes it a choice.
  - (b) *Keep the notes out of reach and only report the level.* That is 0.21.0's inconsistency.
  - (c) *A second span field on edges for corroboration.* See above.
- **Accepted trade-offs:**
  - Verdicts given under a looser policy keep their state; `on_unusable` names them, and re-judging them is the
    user's call.
  - `support_context` adds up to three usable sections to items whose own support is not usable, so a strict
    pass reads more text per item.
  - An extracted node has no span of its own: for the veto it stands at the notes' default level.
- **Open:** the search for sources (`find`), and the clash classification with `obsolete`.
- **Pinned in:** `tests/test_fix_source_policy.py` (18 tests); `tests/test_fix_external_sources.py` updated to the
  uniform veto and the labels; `tests/fusion/test_diverge_surface.py` counts 40 tools.

## Nothing usable, nothing queued; waiting items wake only for new usable evidence; a formula once (2026-11-22)

- **Decision:**
  - `kg_ground_plan`: when no file is usable under the policy, the hypotheses (pins, proposals, re-examined nodes)
    and the hubs are left out and reported as `blocked: {reason: "no-usable-source", items, hubs,
    required_level, hint}`. Extracted claims stay queued. The queue counts count what is queued.
  - The unsupported-item ledger keeps `usable`, the sha256 of each file usable when the record was made.
    `groundplan.waits_for_sources` makes an item wait while every file usable now was usable then. A record
    without the list (0.20.1–0.22.0) whose `source_sig` equals the configured sources' current 0.20.x signature
    stands for those files; any other keeps the signature rule.
  - The HTML rule becomes `html-text/2`: `annotation` / `annotation-xml` are skipped, invisible math operators
    (U+2061–U+2064) dropped, and a zero-width space dropped inside `<math>`. A copy keeps its rule in its record.
  - `kg_source_policy` and `kg_source_list` return `usable_sources` and, with none, a `warning`; the commands
    `/burgess:kg-ground` and `/burgess:kg-sources` pass both on.
- **Field run it answers** (Windows, 2026-11-22, session a00131d8, on 0.22.0): `list`, `add` of a level-4 arXiv
  preprint, `policy required=1`. All three behaved as designed, and the user approved the fixes («Sí,
  prepárala»). A read-only engine over the project showed that no file was usable, yet the plan queued 119 pins
  in 10 batches. Registering the preprint, usable at the time, had changed the source signature, and the
  stricter policy changed it again instead of putting them back to sleep. The copy of the preprint held its
  formulas twice (36 LaTeX annotations, 30 commands left in the text).
- **Why a set of usable hashes, not a signature:** a signature changes on every change, including those that can
  only remove support. What can make an unsupported item supported is a file that is usable now and was not
  then: a new or edited source, or a looser policy. A subset test says exactly that.
- **Why old records are read against the notes:** the 120 field records were made on 0.20.x against the notes
  alone, all usable under the default policy of the time. When the notes still give that signature, the record
  stands for them. Without this, the fix would have left the field state as it was.
- **Why extracted claims stay queued when nothing is usable:** a grounder can still reject a span that does not
  state its relation. Only the items whose outcome is already fixed (a hypothesis cannot be grounded and may not
  be rejected for its level) are left out.
- **Rejected alternatives:**
  - (a) *Leave out every item when nothing is usable.* It would skip the rejections a grounder can still make.
  - (b) *Use a formula's `alttext` (LaTeX) instead of its rendering.* It reads worse in prose (`15$\times$`), and
    an excerpt should read like the page.
- **Accepted trade-offs:** subscripts and superscripts still flatten in plain text (`R^t=Et(Pt,Bt)`). A copy made
  on 0.22.0 keeps its doubled formulas until it is registered again.
- **Pinned in:** `tests/test_fix_no_usable_source.py` (13 tests).

## While no source is usable, the plan says so and the re-examination list is held back (2026-11-22)

- **Decision:**
  - `kg_ground_plan` sets `blocked` whenever no file is usable under the policy, with `items` and `hubs` possibly
    0, instead of only when it left something out.
  - The facade's `kg_context` (`_hold_reexamination`) empties `advisory.reexaminable_verdicts` while no file is
    usable and adds `advisory.reexaminable_held: {total, reason: "no-usable-source", required_level, hint}`. The
    projector's stored flags are untouched, so they return as soon as a file counts again.
  - `/burgess:kg-ground` Stage 0c reports a held list and re-checks none of it.
- **Field pass it answers** (Windows, 2026-11-22, session f79656a4, on 0.22.1). The project required level 1 and
  every source was level 4. The plan queued nothing, kept the 119 pins waiting, and the command launched no
  grounder. The user approved these fixes («Sí, prepárala»). Two gaps:
  - the plan read `blocked: null` although the command text says it is set whenever no source is usable;
  - `kg_context` listed 113 rejected items flagged when a preprint was registered under level 4. The agent
    rightly re-checked none of them, but they would have shown on every pass.
- **Why hold at read time instead of dropping the flags:** the flags were right when raised, since the preprint
  was usable then, and they are what makes the 113 items come back when the user lowers the level. The
  projector raises and keeps them without knowing the policy; the facade, which knows it, decides whether they
  can matter now.
- **Rejected alternatives:**
  - (a) *Raise re-examination flags only from usable changed text.* It would also stop flagging when a source
    is registered under a strict policy that is later loosened, since the text is then no longer "changed".
  - (b) *Drop the flags when the policy tightens.* The same loss on loosening.
- **Accepted trade-off:** while some source is usable, a flag raised by a source the policy now rejects still
  shows. That is the residual of not tracking which file raised each flag.
- **Pinned in:** `tests/test_fix_held_reexamination.py` (4 tests).

## A re-examination flag remembers the sources that raised it; the policy texts say what wakes a waiting item (2026-11-22)

- **Decision:**
  - `Projector._reexaminable_verdicts` records in each new flag `files`, the changed files whose words the item
    shares (for a span-backed edge, its own file). `_refilter_reexaminable` carries them.
  - `DerivedReader._read_reexaminable_advisory(con, usable)` holds back a flag whose `files` are all outside
    `usable`, and a flag without `files` (made before 0.22.3) only when `usable` is empty. It returns the shown list,
    its total and `{total, reason}` for what it held. `kg_context` takes `usable` from the facade, which knows the
    policy, and the facade adds `required_level` and a hint. The read-only hook passes nothing and filters nothing.
  - The texts that still said any policy change wakes the waiting items now state the 0.22.1 rule: the
    `kg_source_policy` and `kg_source_add` descriptions, `/burgess:kg-sources` (with a rule never to say otherwise),
    `tools.md`, COMMANDS, README and ARCHITECTURE.
- **Field test it answers** (Windows, 2026-11-22, session 976557d4, on 0.22.2, phase 1 of my test plan). The
  project was left at `required_level` 2 with the Síntesis note at level 2. A read-only check over a fresh copy of
  the Windows index showed two things. The 119 pins still waited, correctly. But the 113 legacy flags, raised by the
  level-4 preprint, were listed again because one note counted, so the next pass would have re-checked them
  against that note for nothing. The session also told the user the policy change would bring back the 119: it was
  repeating the stale tool description. The user approved the fixes («Sí, prepárala»).
- **Why per-flag provenance and not a policy-aware raise:** raising flags only from usable text would lose the
  re-check when a source registered under a strict policy is later accepted, since its text is then no longer
  "changed". Recording the files and deciding at read time keeps the flag for the day its source counts.
- **Accepted trade-off:** the field's 113 flags are legacy, with no `files`, so under level 2 they still show. The
  practical answer there is to restore the earlier policy. A one-off migration would need the changed text of that
  day, which the derived layer no longer has.
- **Pinned in:** `tests/test_fix_reexamination_provenance.py` (6 tests). `test_fix_held_reexamination.py` and
  `test_fix_reexaminable_own_file.py` follow the new flag shape and rule.

## A re-examination is answered by the item's next verdict, and the grounders do it with the text that raised it (2026-11-22)

- **Decision:**
  - A flag stores `audit_mark`, the grounding audit log's size in bytes when it was raised
    (`Projector._reexaminable_verdicts(mark=)`). `_refilter_reexaminable` drops a flag when the log holds a record
    for its item beyond that mark (`groundaudit.read_audit_index`, `AuditIndex.judged_since`), whatever the
    verdict. A flag stored before 0.22.4 gets the mark of the first record after the previous projection wrote
    the index: the new meta `projected_at`, or the index file's mtime on an older index
    (`Projector._index_written_at`). The mark is never shown: the advisory's entries keep their shape.
  - A fresh flag for an item already flagged merges its `files` into the carried flag and keeps the earlier
    mark. Through 0.22.3 the fresh flag was dropped.
  - `kg_ground_plan` queues every open flag on a `rejected` item, after everything new, as `{id, kind,
    reexamine: true}`, counted in `queue.reexaminable`. Held flags are counted in `queue.reexaminable_held`.
    `failed` items are not queued. The plan reads the stored flags and the audit log (`_open_reexaminations`) and
    still never projects, so the progress probe drops an item a grounder has just judged.
  - `kg_ground_item` adds `reexamine: {reason, files, context}` (`_reexamine_view`). `context` is
    `_ranked_context` restricted to the flag's usable files, or over every usable source for a flag that names
    none. It is `null` for a span-file flag, whose own `context` is the changed file.
  - A node or span-less edge is flagged only where a paragraph of a changed file shares two of the words of
    what it claims (`Projector._claim_words`: `groundplan.node_terms` of its label and body, or of its ends'
    labels and span, without digits; `_bearing_files`: `groundplan.rank_units` over `text_units`), the rule its
    grounder's context is ranked by. Through 0.22.3 one shared `_content_terms` word anywhere in the changed text
    sufficed, and the terms included the edge notes and the node's verdict paragraphs.
  - `PROJECTION_RULES` goes to "5", so the first read rebuilds the index. The rebuild re-tests every flag
    stored without a mark, once (`_retest_before_0_22_4`, also run by the plan on a not yet rebuilt index). A
    0.22.3 flag is tested against the files it names. An older flag is tested against the files whose
    modification time is after its item's last audit record (`SourceSet.file_times`). Each is kept with the
    files that bear on it, or dropped. A flag no file can be found for is kept as it was.
  - `/burgess:kg-ground` Stage 0 reads `kg_context` first, which projects, so a source registered since the
    last pass flags its items before the plan is read; Stages 0b and 0c read that advisory.
  - `/burgess:kg-ground` Stage 0c only reports: the counts, the held part with its hint, and the failed items.
  - The grounder contract stamps a verdict on every re-examined item, rejected again included, with a note
    naming what it re-read. It never records one as unsupported.
- **Field review it answers** (Windows, 2026-11-22, session 7de5e817, on 0.22.3, phase 2 of my test plan):
  - The user moved the policy to `required_level` 4, so all 10 sources count: 119 pins queued, and 113 flags
    listed (105 span-less generated edges and 8 nodes, all `rejected`, none with `files`).
  - Reproduced in a temp rig: a flagged item re-stamped `rejected` stayed flagged on every later projection,
    because `_refilter_reexaminable` dropped a flag only when the item left `{failed, rejected}`.
  - With `_REEXAMINABLE_CAP` 50 and a stable order, the same 50 would have come back every pass, and the other
    63 would never have shown.
  - Stage 0c told the orchestrator to re-verdict via `kg_ground`, which the command neither allows nor does. The
    orchestrator also reads the user's memory notes, which 0.13.4 kept from the grounders.
  - `kg_ground_item` gave a span-less proposal its `shared_context`, where its ends' spans lie. That is the
    notes, which it had already been judged against. A preprint registered without `build` holds no span, so
    a re-check would never have shown the grounder the text that flagged the item.
  - The user approved the fix («Sí, prepárala»).
  - A field check over a copy of the project with the first draft then showed the preprint in the re-check
    context of only 10 of the 113. The flags came from single words, mostly English words of the grounders'
    own verdict notes ("source" 50, "neither" 35, "context", "untested"). The claims' own words left 77, nearly
    all through "meta" or "llm" alone, and a paragraph sharing two of them left 10, the same 10 whose context
    showed the preprint; leaving numbers out (one matched only "11" and "14") left 8. So the raise rule changed
    in the same release: a flag the grounder would get no new
    passage for costs a re-check that cannot change anything, and with an English paper per phase-3 source it
    would have come back for most of the graph each time.
- **Why the audit log and not a timestamp or a canon fingerprint:**
  - The log is append-only, so a byte offset orders a projection and a verdict exactly. Their timestamps are
    to the second, and in one second a test can reject an item, register a source and project.
  - A same-state re-verdict keeps `verdict_at` by design (0.10.2, the hub-attack memory reads it), so `verdict_at`
    cannot tell a re-confirmation.
  - A fingerprint of the notes would also move for edits that are not verdicts, and would not move for a
    verdict given with no note.
- **Why the plan and not Stage 0c:** the command never calls `kg_ground` (its invariant, and its `allowed-tools`).
  The grounders judge without the user's memory (0.13.4), in parallel, in batches, and with the same contract as
  every other item. Stage 0b already routes stale verdicts to a grounder for the same reason.
- **Accepted trade-offs:**
  - Words, not meaning: a source in another language than the graph's reaches only the items it shares words
    with. On the field graph the English preprint has a passage about 8 rejected items and 11 of the 119 pins.
    The grounder could not judge the others against it either: it reads what the ranking gives it.
  - An older flag is re-tested by file times. A file copied with an old time is never a candidate, and a flag
    raised by it alone is kept as it was.
  - A flag stored before 0.22.4 counts only verdicts recorded after the index was last written, so a re-check made
    between its raise and that write is not counted, and the item is judged once more.
  - A verdict stamped between a source change and the projection that notices it does not answer the fresh flag
    that projection raises. That costs one extra re-check, never a lost one.
  - A `failed` flag stays listed, unqueued, until the clash rules (planned with `obsolete` and dates) decide what
    a new source may do to a refutation.
- **Pinned in:** `tests/test_fix_reexamination_answered.py` (25 tests). `tests/test_kg_ground_plan.py` gains the
  two queue counts. `test_fix_ground_node_evidence.py` and `test_fix_held_reexamination.py` follow the reworded
  command and grounder texts, and `test_review_r8.py`'s body-terms test names two body words, as the paragraph
  rule asks.

## Each project has its own notes and its own engine data (2026-11-22)

- **Decision:**
  - `evidence.Policy.notes_path` holds a project's own notes. It is `""` for the plugin's `source_path`, `none` for
    no notes, or else a path relative to the project, inside it.
    - `parse_notes_path` refuses `notes-path-outside-project`, `notes-path-reserved` (`canon`, `evidence`, `.kg`,
      `.kg-data`, `.git`, `.claude`) and `notes-path-not-found`; a glob may match nothing yet.
    - `load_policy` checks a stored value the same way (`notes_path_problem`). A bad one is reported in `problems`
      and ignored, and the plugin's `source_path` applies.
    - `fingerprint()` includes the path only when it is set, so a 0.22 policy keeps its signature.
  - `_SourceResolver.notes_path()` is the one place the notes path is read: by `resolve()` and `verify()` (and their
    memo signatures), the facade's `notes_path` property, the build plan's declared files, the configured-source
    check and the materialization advisory.
    - The PreToolUse hook builds the same resolver, so it reads the same notes.
    - `_source_info` reports `notes_from` (`project`, `none` or `global`) and `builds_from`.
    - `kg_source_policy(notes_path=)` sets the path. Its `policy`, and `kg_source_list`'s, carry `notes_path`,
      `notes_from` and `notes_folder`.
  - `envconfig.resolve_project_data_dir` gives each project `<KG_DATA>/projects/<project_key>`, where the key is the
    folder name folded to `[a-z0-9-]`, then 12 hex of the sha256 of the normalized absolute path.
    - The server (`build_engine_from_env`), the hook and the LightRAG arm use it.
    - An explicit `--data`, or the `<project>/.kg-data` fallback, is taken as given.
    - `server.log` stays at the root, where the Node launcher writes it too.
  - `adopt_shared_derived` copies, once and file by file, what the shared `<KG_DATA>/derived/` holds for the
    project:
    - the index and `graph.json` when the index's notes and the canon agree by Jaccard ≥ 0.9;
    - `generations.json` when half or more of its tracked ids are canon nodes.
    - It never overwrites, never moves, and fails silent.
  - `kg_engine.paths` (`graph`, `data-dir`, `source`) gives command text the project's own paths. `source` prints the
    notes path when the build reads the notes alone; otherwise it refreshes a copy of the content files in
    `<project data>/content/` and prints that folder. `/burgess:kg-eval` and `/burgess:kg-experiment` set `GRAPH` and
    `SRC` with it.
- **What it answers** (2026-11-22, after phase 3 of the field test):
  - The user asked why `source_path` is global when each project may follow its own policy. In `prueba-burgess-n1`
    the 9 notes of `prueba-burgess` were listed as that project's notes.
  - The Claude Code docs (checked by the claude-code-guide agent) settle it. `pluginConfigs` is "User or managed",
    and "Claude Code ignores project and local entries because it substitutes these values into plugin hook, MCP,
    and LSP configurations, and a cloned repository must not be able to supply them". `claude plugin configure` has
    no scope flag. `${CLAUDE_PLUGIN_DATA}` is keyed by plugin id, not by project.
  - The user approved the change after phase 3 («Sí, después», then «Sí, empieza»).
- **Why the policy and not a settings file:**
  - The project already owns its policy (`<project>/evidence/policy.json`).
  - The documented per-project channel is `${CLAUDE_PROJECT_DIR}`, which the engine has as `KG_PROJECT_DIR`.
  - Keeping the path inside the project carries over Claude Code's reason to ignore project values: a cloned
    repository cannot make the engine read, extract and quote files outside itself.
- **Why copy file by file:**
  - The field's shared folder held `n1`'s index (it was the last project opened) and `prueba-burgess`'s generation
    ledger (written on 11-15), so no single owner exists for that folder.
  - Checked on copies of the field data: `n1` took `index.sqlite` and `graph.json`; `prueba-burgess` took
    `generations.json`; a second run copied nothing.
- **Accepted trade-offs:**
  - Re-examination flags in a shared index that belonged to another project are lost for this one. That is moot in
    the field: none was open.
  - `server.log` stays shared, as before.
  - The project key changes if the folder is moved or renamed, which costs one rebuild.
- **Pinned in:** `tests/test_fix_per_project_sources.py`. `test_fix_field_eval_experiment.py`,
  `test_fix_experiment_measurement.py` and `test_fix_eval_log_and_annotator.py` follow the `kg_engine.paths` lines.

## Bot checks refused, the online date, a repeated edge keeps its passage, page furniture left out (2026-11-23)

- **Decision:**
  - `evidence.blocked_page` refuses an HTML copy as `fetch-blocked`, before the preview, when:
    - its title is one of `_CHALLENGE_TITLES`; or
    - it is under 2000 characters and holds one of `_CHALLENGE_PHRASES`.
    - Its hint is the way around: save the page from a browser and register the file. Markdown and text files
      are never checked.
  - `_DATE_KEYS` puts `citation_online_date` first. `page_published` never returns a future date when the page
    declares an earlier one.
  - `KGEngine._keep_first_passages` runs in `kg_write` before the canon write. An incoming edge the canon holds
    unverified, whose stored span still verifies, takes the stored span, file, confidence, authorship and notes.
    - The incoming passage becomes an `also stated:` segment (`evidence.also_segment`, `ALSO_MAX` 8).
    - `_span_groups`, and with it every coverage reading, counts those segments.
    - `kg_write` reports the edges in `also_stated`.
    - A passage is its words and its file: the same sentence quoted from another file is another passage, so
      both files' sections count.
    - The same passage written again updates the edge as through 0.23.0, its confidence and notes included, and
      the kept segments are carried over. That is an extractor restating its own edge, not a second section.
    - A stored span that no longer verifies is replaced, which re-anchors the edge, and the kept segments that
      still verify are carried over. An incoming edge without a span never blanks a stored one.
  - `HTML_EXTRACTOR` "html-text/3":
    - a page with a `<main>` or `role="main"` gives only that element's text;
    - `aside` joins `_SKIP`;
    - an element whose role is navigation, complementary, contentinfo, search or banner is left out, and so is one
      whose class or id matches `_FURNITURE_RE` (recommend…, related-articles/content/subjects…, share, social…,
      breadcrumbs, cookies, adverts, sponsors, promos, newsletter, comments, subscribe).
    - Layout words such as `sidebar` are excluded, because Springer's article container is `eds-l-with-sidebar`.
  - `buildplan.skip_reason` marks a section `reference-list`, `back-matter` (which matches the Copilot article's
    "Data Availibility Statement" too) or `empty` (no letter or digit below its heading). `kg_build_plan` leaves
    such a section out of `sections_uncovered`, counts it in `sections_skipped`, and plans it anyway under `--all`
    (`BuildArguments.every`).
  - `adopt_shared_derived` opens the legacy index read-only and immutable, unless its write-ahead log holds data.
  - `Projector._retest_before_0_22_4` also tests a file whose modification time falls in the verdict's own
    second, since both clocks are to the second.
    - Such a file can keep a flag, by bearing on its item, but never drops one. A flag is dropped only when
      a file changed after the verdict for certain and none bears on it.
    - `>` had left that file out, so with another file changed later, a flag from before 0.22.3 was tested
      against that one alone and dropped.
    - A plain `>=`, tried first, dropped instead the flag of `test_fix_reexaminable_own_file.py`'s upgrade
      test, whose files share the verdict's second. A tie must not count as a change.
- **What it answers:** phase 3 of the field test (2026-11-22, `prueba-burgess-n1`), and the follow-up check of
  0.23.0.
  - Springer served the Windows engine a 210-character "Client Challenge" for three articles, previewed as
    `ok: true`. From WSL the same URLs gave the full article.
  - The proposed date was the issue's, 2027-04.
  - Copilot §35 lost its coverage to §53's re-write of the same edge. That was noted in the field since 2026-11-07.
  - Of the build's 137 sections, 95 were recorded edgeless.
  - 0.23.0's migration left `-shm`/`-wal` files in the shared folder.
  - The CI run on `main` after the 0.23.0 merge failed on macOS in
    `test_fix_reexamination_answered.py::test_a_0_22_3_flag_is_retested_against_the_files_it_names`. Locally
    it failed 1 run in 20. A replay that logged each step showed the clock tie above. With the fix, both tests
    pass 40 runs out of 40. A test with pinned clocks covers the tie both ways, and fails on `>` and on a
    plain `>=`.
  - The user approved the patch («Sí, prepárala»).
- **Measured on the field's two articles:**
  - `html-text/3` drops 20 sections (48 → 39, 89 → 78), among them the 13 000-character "Registered Reports".
  - The skip rule leaves out 37 more, so 80 of the 137 sections get extracted.
  - Applied to the copies already registered, the rule leaves out 43.
  - None of the 41 sections that held edges matches.
  - All 76 canon spans that quote the two copies are still in the `html-text/3` text.
- **Why empty, not short:** the first draft also left out a section under 60 characters. The full suite then
  failed on its notes fixtures: `## Argumento` holds one sentence of 49 characters, and an edge quotes it. On the
  field's articles, the 16 sections between 1 and 59 characters were all page furniture: "Navigation", the
  "Similar content" cards ("Article 21 August 2026"), "Associated Content". `html-text/3` no longer copies them,
  so leaving out short sections bought nothing on new copies and risked a one-line note. The user's notes have no
  section under 60 characters, so nothing measured changes there.
- **Why the build plan, not the copy, for references and back matter:** a copy stays the page's own text, so a
  passage in a bibliography can still be verified. Leaving those sections out of a build only spares the extractor
  runs, and `--all` undoes it.
- **Accepted trade-offs:**
  - The furniture names are heuristics. A site that names its article body with one of them would lose text, and
    `--all` cannot bring a left-out block back into a copy. The way back is a re-registration from a saved page.
  - Springer puts the article header before `<main>`: the `<h1>`, "Published: 03 November 2026", the volume and
    "Cite this article". `html-text/3` leaves it out. The record keeps the title and the date, the copy still
    opens with the title, and none of the 76 spans was in it.
  - Under `back-matter`, an article's Funding and competing-interest sections are no longer read by an extractor.
    In phase 3 they told the agent that the interest mark was not needed; that check now rests on the preview.
- **Pinned in:** `tests/test_fix_source_intake_and_build_noise.py`.

## Burgess suggests sources: /burgess:kg-sources find (2026-11-23)

- **Decision:**
  - `/burgess:kg-sources find [focus] [n]` suggests outside sources for the items waiting for one, the items a
    grounder recorded with `kg_record_unsupported` that still wait.
  - **Who does what.** The language layer searches and proposes. The engine lists, searches the catalogue, reads
    pages and logs. The user picks, and the existing `add` registers.
  - **Four tools (40 → 44):**
    - `kg_source_find` (read-only): the items, with `text`, `terms`, `looked_for` (the grounder's note, now kept by
      `groundplan.unsupported_records`) and the searches already logged. The never-searched come first.
    - `kg_source_search`: OpenAlex through the engine (`evidence.openalex_search`). One GET with `search`,
      `per_page` and `select`, the generic User-Agent, no key and no contact address. A query that the §1.9 scrub
      would change, or that holds a placeholder, is refused before anything is sent (`query-refused`).
    - `kg_source_probe`: the engine fetches a candidate, refuses a bot check, and returns the page's metadata, a
      `level_hint` and the paragraphs that share the most of the scout's terms (`evidence.best_passages`, the
      0.20.2 ranking, the paragraph alone, at most 900 characters).
    - `kg_source_record_search`: the scout's web searches (empty ones too) and its proposals.
  - **Every search, read and proposal goes to `.kg-source-searches.jsonl`**: engine state beside the canon,
    gitignored, git-excluded, and read fail-open.
  - **The scout.** A new `kg-scout` agent has WebSearch and the three engine tools, and no WebFetch, Bash or Read.
    It runs on `model: sonnet` with `omitClaudeMd: true`.
    - It writes one or two queries for and one against, in English when the item is in Spanish.
    - It proposes up to three candidates per item, each with a level, a role, a stance and a verbatim passage.
    - It never registers and never judges.
  - **Registration.** `kg_source_add(for_items=)` records `found_for`, plus the page's `doi`. The engine adds the
    items the ledger ties to the page: a probe or proposal by URL or DOI, a catalogue result by DOI or URL, or a
    proposal by its exact title. That way a page saved from a browser still finds its item.
  - **The wake rule narrows.** `groundplan.waits_for_sources(wakes=)` lets a usable file an item was not judged
    against wake it only when the file was found for it or bears on it (`KGEngine._new_source_wakes`: `found_for`,
    or the 0.22.4 paragraph rule). The plan and `kg_source_find` share it.
  - **Level hints** (`evidence.level_hint`): a journal or conference article (`conference-paper` included) 1, a
    standard 2, a book 3, a preprint, repository copy or thesis 4, a report or anything else none, and a retracted
    work none. A hint is a proposal the user confirms.
- **What it answers:**
  - The user's request of 2026-11-21 for Burgess to suggest sources. 0.21.0–0.23.1 shipped the registry, levels
    and policy, and the user said the registry alone was not what they asked for.
  - The design was proposed on 2026-11-21 and again on 2026-11-23, and approved («Sí, adelante»).
- **Checked:**
  - On 2026-11-23, from WSL, WebSearch works for this account in Spain despite the "US-only" in its description.
  - The engine's fetch reaches OpenAlex, Crossref and arXiv without a key.
  - OpenAlex without a key shares a $0.10 daily budget per IP at $0.001 a search, so about 100 searches. Its notice
    asks agents to send the user's email for a key; the engine never does.
  - A smoke run on a copy of `prueba-burgess`:
    - `kg_source_find` lists 119 waiting items in 0.1 s;
    - a search returns 5 works in 0.5 s;
    - a probe of an ICLR page returns its passages in 0.9 s;
    - the ledger holds both.
    - It showed OpenAlex typing an ICLR paper `conference-paper`, which the level hint first missed.
- **Why the scout starts without CLAUDE.md and memory:** its queries leave the machine, and the user's
  instructions and memory notes hold names, paths and project names that a query must never carry. The Windows
  memory notes have also carried stale rules into subagents before.
  `tests/test_fix_grounders_without_memory.py` and `tests/test_fix_blind_memory.py` record the decision.
- **Why OpenAlex in the engine and WebSearch in the scout:**
  - The catalogue's facts (venue type, work type, DOI, retraction) are what a level is proposed from, and a
    deterministic call can be logged and refused.
  - Institutional and editorial sources (levels 2–3) are not in the catalogue, so the web search covers them.
  - Pages are read only by the engine, so a passage is the page's own text.
- **Accepted trade-offs:**
  - A source in another language than an item shares no words with it. A source added by hand, without `find`,
    does not wake such an item, and a focus reaches it.
  - Through 0.23.1 every new usable file woke every waiting item, at about 3.75 USD per pass in the field.
  - The OpenAlex budget is shared by the network. A spent budget (`search-budget`) leaves the web search.
  - WebSearch on the user's Windows install is not yet checked; the field test will show it.
- **Pinned in:** `tests/test_feat_source_find.py`.

## The find focus reads the item's text (2026-11-23)

- **Decision:** `kg_source_find` matches its focus against what the item claims (`_claim_text`: a node's label
  and body without lineage lines, an edge's ends, relation and span) and its id (an edge's: its two ends' ids),
  with `groundplan.focus_matches`: every focus word, singular or plural, accents ignored. The grounding focus
  (`kg_ground_plan`) keeps id and label.
- **What it answers:** the first field run of `find` (2026-11-23, `prueba-burgess`, 119 waiting pins).
  - `find compresión 3` returned nothing. Through 0.24.0 the focus read the id and the label only.
  - A pin's id is `idea-<brief>-<candidate>`, and its label is its first 80 characters, cut. The one pin about
    compression (`idea-atasco-fabrica-agentes-c1a`) had the label "…vigilar la ratio de compresió...".
  - The agent fell back to no focus and offered three replies; no scout ran.
  - The user approved the fix («Sí, prepárala»).
- **Why not the ground focus too:** it names nodes, and a grounding pass takes every edge touching a named node.
  A word in a node's body would widen it beyond what the user named.
- **Pinned in:** `tests/test_fix_find_focus_reads_text.py`.

## A scout owes every item three searches (2026-11-23)

- **Decision:**
  - `kg_source_record_search` answers `missing`: the required searches (`KGEngine.REQUIRED_SEARCHES`: OpenAlex
    for, OpenAlex against, web for) the ledger does not hold for the item in the last two hours
    (`FIND_RUN_WINDOW_S`).
    - A logged search counts whatever it found, and a failed catalogue search counts as tried.
    - A `search-budget` refusal in the window moves the two catalogue searches to the web.
  - The scout runs what is missing and records it before it reports.
  - The scout's prompt makes the three searches unconditional, per item, and tells it to read a work's own page
    (arXiv or DOI) when it saw the work only through another page.
  - The command reports an item whose scout still lacks a search.
- **What it answers:**
  - The field run of 2026-11-23 (`find`, six waiting ideas of `prueba-burgess`, on 0.24.1). Two scouts with three
    items each ran 9 searches: no `against` search for any item, and a web search for two. The scout given one item
    an hour earlier had run all three.
  - The first run left DeLoop, a paper on agents stuck in loops, unread: the scout had seen it only through a
    summary.
  - The user approved the fix («Sí, prepárala»).
- **Why the engine checks and not only the prompt:** the prompt already asked for the against search, and the
  scouts skipped it when they had more items. The ledger knows what was searched, so the answer to the record is a
  check the scout cannot overlook. The window keeps a search run earlier the same day valid.
- **Pinned in:** `tests/test_fix_scout_runs_every_search.py`.

## A rate limit is not a spent budget (2026-11-23)

- **Decision:** every catalogue request goes through `evidence._openalex_get`.
  - It sends one request at a time (a module lock), at least `OPENALEX_SPACING_S` (1.1 s) after the last one.
  - After an HTTP 429 it waits `Retry-After` (or 2 s, at most 10 s) and retries once.
  - It raises `search-budget` only on HTTP 402, or on a 429 whose `X-RateLimit-Remaining-USD` is 0.
  - A 429 again after the pause is `search-rate-limited`, with the budget left in its detail.
  - `openalex_search` returns the works and `openalex_budget(headers)` (`remaining_usd`, `limit_usd`, `reset_s`).
    `kg_source_search` reports it as `budget`, its ledger record keeps `budget_left_usd`, and `kg_source_find`
    reports the last of the day as `openalex_budget_left_usd`.
  - `_missing_searches` owes a failed catalogue stance to the web with the same stance. Through 0.24.2 a failed
    search counted as tried.
  - The scout's prompt and the command say the daily budget ran out only on `search-budget`.
- **What it answers:**
  - The field run of 2026-11-23 15:01 CET (`find 3`, `prueba-burgess`, on 0.24.2). Three of six catalogue
    searches drew HTTP 429 while others succeeded around them. 0.24.2 mapped 402, 403 and 429 to `search-budget`.
    The scout dropped the catalogue, and the report told the user the daily limit had run out.
  - A diagnostic request from the same network at 15:05 read `X-RateLimit-Remaining-USD: 0.084` of `0.1` (10
    credits a search, 1000 a day, 840 left).
  - The user approved the fix («Sí, prepárala»).
- **Why serialize in the engine:** the scouts call the tool in parallel, and one engine serves the whole session.
  A lock in the engine is the only place that sees every catalogue request.
- **Why owe a failed stance to the web:** the purpose of the three searches is that each item has a search for and
  against that actually ran. A failed catalogue search did not run.
- **Pinned in:** `tests/test_fix_openalex_rate_limit.py`.

## A new source wakes an item by three shared words (2026-11-23)

- **Decision:**
  - `KGEngine._new_source_wakes` passes `need=KGEngine.WAKE_WORDS` (3) to `Projector._bearing_files`, which now
    takes it.
  - `groundplan.rank_units(…, need=2)` gains the parameter, and its default keeps the 0.22.4 re-examination rule
    as it was.
  - An item with fewer words needs all of them.
  - `found_for` still wakes an item whatever its words.
- **What it answers:** the field's first full loop (2026-11-23, `prueba-burgess`, on 0.24.3).
  - `/burgess:kg-sources find` found an English design-pattern page for the Spanish idea c1l. The user
    registered it (`found_for: [c1l]`).
  - The next `/burgess:kg-ground` queued 16 ideas. c1l woke by `found_for`; its own Spanish words share no
    paragraph with the page. 15 others woke by the paragraph rule, each on exactly two words: cognates or generic
    words (agentes/agents, planes/plan, tests, local, token, final, persona, detector).
  - The grounders recorded all 15 as unsupported again. c1l was grounded on the page's passage.
  - The user approved the fix («Sí, prepárala»).
- **Why three, and why only here:** a paragraph that states an item's claim in its own language shares many of
  its words, so three loses nothing measured. Two is met by chance across languages. The re-examination rule
  keeps two for now: it was not what this run tripped on, and a change there would move flags the user has
  already reviewed.
- **Pinned in:** `tests/test_fix_wake_needs_three_words.py`.

## A source flags a rejection for review by three shared words (2026-11-23)

- **Decision:**
  - `Projector._reexaminable_verdicts` passes `need=projector.BEARING_WORDS` (3) to `_bearing_files` for a node and
    a span-less edge. `KGEngine.WAKE_WORDS` is now `BEARING_WORDS`, so one constant holds both bars.
  - `groundplan.rank_units` counts words, not spellings. `word_groups` makes terms that share a form
    (`buildplan._forms`) one word, and the bar is that many words (`need = min(need, words)`). The score is
    unchanged, so passages rank as before.
  - `kg_source_add` diffs `_waiting_items()` before and after it writes a copy. It reports `comes_back` (each
    item's `why`: `found_for`, `words` with the shared words, `no-words`, `other`; at most 30), `comes_back_total`
    and `still_waiting`. The command names each item with that reason and no other.
  - `PROJECTION_RULES` stays "5". A flag stored before 0.24.5 stays until a verdict answers it, and only new flags
    meet the new bar. The legacy re-test of pre-0.22.4 flags keeps the default of two.
- **What it answers:** the field test of 0.24.4 (2026-11-23, `prueba-burgess`).
  - The user registered the arXiv abstract of Sentry, found for c1j by the fourth `find` run (the ledger match
    gave `found_for`).
  - The plan queued c1j alone, then 4 rejected edges flagged on two generic words each (llm with tests or
    reward). The grounder rejected all four again.
  - The engine's own `_reexaminable_verdicts` on a copy reproduces exactly those 4. For the two «Instant software
    factories» copies it gives the 8 that were re-stamped rejected on 2026-11-22. At three words: 0 and 0.
  - Counting spellings: under the two-word rule, 3 of the 7 extra pins Sentry would have woken shared one word
    in two spellings (demo/demos, tests/test, versiones/version).
  - The registering agent said c1j came back "because it shares words with the source". `found_for` had
    brought it back.
  - The user approved the fix («Sí, prepárala»).
- **Why three for the review too:** the grounding audit log (581 records) holds 4 verdicts that went from
  rejected to grounded, and each one was asked for by hand: the 2026-11-09 re-judge and the `--reexamine cliche`
  of 2026-11-21. No automatic flag ever turned one around, while 28 re-checks confirmed a rejection. A paragraph
  that supports a rejected claim in its own language shares many of its words.
- **What is not explained:** on the same copy, the current code raises 9 flags when the H3 page is registered (8
  on two words, 1 on three), and four replays agree: fresh engines, one engine, parallel reads, the real
  `kg_source_add`. On the field the plan after that registration showed `reexaminable: 0`. Under the new bar it
  would raise 1.
- **Pinned in:** `tests/test_fix_reexamine_needs_three_words.py`.

## A grounder reaches another language, and a second grounder confirms what its own search found (2026-11-24)

- **Decision:**
  - `kg_ground_item` gives an item a registered usable source was found for (`found_for`) `search_context`: that
    source's sections ranked by the words of every search its scout logged for it (both stances), through
    `_ranked_context` with a `files` filter. The ranking stays the engine's; the words came from the scout before
    any judging.
  - `kg_ground_item(…, terms=…)` is the grounder's own request: at most `GROUND_TERMS_MAX` (8) content words,
    which answer `requested_context`. One per item while the item, the sources and the policy are unchanged
    (`_current_request`: `item_signature` + `_source_signature`). It is recorded in the new ledger
    `.kg-ground-requests.jsonl` (`canon.GROUND_REQUESTS`, git-excluded). A refusal records nothing.
  - `kg_ground` holds a `grounded` verdict that brings support on an item with a current request
    (`_hold_or_confirm`), after the support checks and before any state change. It writes only a `hold` record:
    the span, its file, the words, the first note, and byte marks of the audit log and of the unsupported ledger.
  - `kg_ground_plan` queues a held item only as `{id, kind, confirm: true}`, last, in batches of its own
    (`queue.confirm`).
  - The next grounded verdict with support is the confirmation (`confirmed: true`, a line in the notes or body).
    Another verdict, an unsupported record past the mark, or a change to the item answers the hold the other way.
  - `kg_ground_item` gives a held item `confirm` (the span, its section, the words) and refuses `terms` for it.
  - The grounder contract and `/burgess:kg-ground` say when to ask, how to report a hold, that a confirm batch
    goes to a new launch, and that the report lists these items apart.
- **What it answers:**
  - The user's question of 2026-11-24 (can English sources verify Spanish ideas?) and the analysis that
    followed. The verdict always crossed languages, since the grounder reads both. The passages it was shown did
    not, because the engine ranked them by the item's own spelling.
  - A missed paragraph is silent: the grounder records the item unsupported, and no field run would show it. So
    waiting for a field miss, which I had first advised, could never settle it.
  - The user approved safeguards 1, 2, 4 and 5 of the proposal («Sí, prepárala»):
    1. pre-recorded words;
    2. one capped, recorded request;
    3. (left out) section titles plus a related-work rule;
    4. a second grounder;
    5. the report.
- **Why not translate, and why not embeddings:**
  - A translated source is a paraphrase: the verbatim-span rule, the reason the engine refuses WebFetch,
    forbids citing it. Translating the idea risks changing the nuance under judgment.
  - Multilingual embeddings would bring geometry into the evidence a verdict rests on, which the design razor
    («embeddings measure dispersion, never truth») and the I3 firewall keep out. They would also add a model of
    hundreds of megabytes.
  - Letting the grounder choose the words keeps the language work in the language layer, and the engine
    deterministic.
- **What the safeguards cannot do:** the engine cannot tell one subagent from another, so the separation of the
  second grounder rests on `/burgess:kg-ground` (a new launch, a batch of its own) and on the grounder's contract.
  A grounder that broke both could confirm its own hold. The marks are byte offsets because ledger records are
  stamped to the second: in the first smoke run, a pin recorded unsupported in the very second of its hold read as
  answered.
- **Pinned in:** `tests/test_feat_grounder_search_terms.py`.

## A grounding judged again on request, and a pin's support withdrawn rather than rejected (2026-11-24)

- **Decision:**
  - The grounder contract gains **What grounds a node**. A passage grounds a node only when it states the
    mechanism AND what makes the node this claim (purpose, trigger, scope, object). Neighbouring claims do not
    ground: the mechanism for another purpose, without its trigger, a narrower or weaker version, one
    ingredient. A neighbouring claim leaves a pin unverified and recorded, a rejection for any other node, and
    never `failed`.
  - The contract also gains **A grounded node judged again**. The section is neutral: it names no field item
    (0.18.1: an example naming a pending field pair primed its verdict).
  - `kg_ground_plan(reexamine=True)` with a focus also queues the GROUNDED nodes a promotion grounded
    (`KGEngine._promoted`: a `grounding span:` paragraph or an unchecked citation) that the focus names. Never
    without a focus, so `--reexamine` alone keeps its 0.20.2 meaning.
  - `kg_ground_item` gives such a node `grounded_on`: its spans, each with the section around it, and its
    citations.
  - `kg_ground(verdict="unverified")` routes to `_withdraw_support`, for a grounded node with the `[diverge]`
    marker and a promotion's support, and with a note. It sets `unverified` and `hypothesized` and turns the
    support paragraphs into one `verdict (unverified): support withdrawn (0.24.7): <note> It rested on …`
    paragraph. It audits `grounded → unverified`, and records the pin unsupported through `_append_unsupported`,
    now shared with `kg_record_unsupported`.
  - Refusals: `withdraw-node-only`, `withdraw-needs-note`, `withdraw-not-allowed` (a cliché or a compression
    takes `rejected`).
- **What it answers:**
  - The 0.24.6 field test (2026-11-24). The grounder of c2c recorded it unsupported because the Banu paper
    states the quorum mechanism for another purpose.
  - Two pins, c1l (H3) and c1j (Sentry), had been grounded on passages each grounder noted fell short.
  - The user asked to look into judging them again («Sí, míralo»), then approved this design («Sí, prepárala»).
- **Why `unverified` and not `rejected`:**
  - The pin triage rule: a `[diverge]` pin without support waits for sources. A rejection is permanent
    negative memory, and in the brief it would bury a novelty the user pinned.
  - `obsolete` says the span left its source, which is not the case here.
  - The withdrawal is the one tool path that writes `unverified`, and only from `grounded`. The reconciler's
    guard against erasing a failure by a move to `unverified` (`_restore_erased_negative`) is untouched, and its
    comment says so.
- **Why on request only:** a grounding the user has seen and relied on should not change under them. A pass that
  judged every grounding again would also spend a grounder per grounded node on every run.
- **Pinned in:** `tests/test_feat_withdraw_support.py`.

## A source found against an idea leads to an attack, and a refutation is confirmed by a second grounder (2026-11-24)

- **Decision:**
  - The evidence record gains `found_against`. `KGEngine._found_items` splits the ledger's matches by proposal
    stance: an item whose matching proposals all say `refutes` was found against, and any other match was found
    for. `kg_source_add(against_items=…)` names them by hand, the caller's lists win over the ledger, and one id in
    both is refused (`item-for-and-against`). The answer gives `found_against` and, when the copy is usable,
    `to_attack`. An item found against is not woken to be grounded on the copy.
  - `kg_ground_plan` gains `pin_attacks` (`_pin_attacks`): live `[diverge]` pins with a usable source found
    against them that no attack has answered. An attack record (`groundplan.attack_record(…, sources)`) and a
    held refutation store the sources they answered, so a later source is a new one whatever the clock says. The
    first version compared timestamps, and a test registering a source in the second of the last attack missed
    it.
  - `kg_ground_item` gives `against_context`: `_search_context(…, against=True)` over the sources found against.
  - `kg_ground(failed)` on a `[diverge]` pin is always held (`_hold_refutation`, `verdict: "failed"`). The
    second grounder's `failed` confirms it; an unsupported record or a new grounding declines it. Held verdicts
    are queued to be confirmed whatever the item's state, so a grounded pin's held refutation is queued too.
  - The adversarial contract gains "Attacking an idea", with what refutes an idea and Output A or
    `kg_record_attack`. The grounder contract gains the confirmation of a refutation. The scout contract says
    `refutes` now sends the item to be attacked. `/burgess:kg-ground` gives the ideas to Stage 2 and their
    confirmations to a later wave.
- **What it answers:**
  - The user asked whether the loop works end to end (2026-11-24). It did for support, but a source found
    against an idea led nowhere. The scout of 2026-11-23 had proposed Boettiger & Hastings 2012 (level 1) with
    the stance `refutes` for c2e. This entry first named it «Brett et al. 2012», as that scout had: a wrong
    attribution, corrected with 0.25.1 (below).
  - The engine already accepted `failed` on a pin (`_claim_side` of a span-less hypothesis is `none`, so the
    level veto lets a usable source fail it). What was missing was the routing and the rules.
  - The user approved the five parts («Sí, prepárala»).
- **Why held, always:** a refutation is permanent negative memory, and in the divergence brief it seals the
  idea. Only an adversarial grounder, which goes looking for a refutation, gives one. A second grounder who did
  not choose the attack is the same safeguard 0.24.6 gave support found by a grounder's own search.
- **Fusion tests touched:** `tests/fusion/test_materialization.py` and `test_fix_ground_unsupported_pins.py`
  failed a pin in one call. They now hold and confirm it (`_refute`), and what they check (the fate flowing back
  to the brief, a verdicted pin not recordable) is unchanged.
- **Pinned in:** `tests/test_feat_attack_ideas.py`.
- **Also settled the same day:** the user kept the strict reading of what grounds a node (0.24.7). A pin is
  grounded only when a source states the whole idea; partial support stays in the withdrawal or unsupported
  notes.

## The CI gate checks every test leg, not the matrix's summary (2026-11-24)

- **Decision:** `ci-complete` keeps its first step, which fails on a `failure`, `cancelled` or `skipped` in
  `needs.*.result`, and gains a second.
  - The second step lists the run's jobs, the latest attempt of each (`gh api
    repos/<repo>/actions/runs/<run_id>/jobs?filter=latest`), and fails unless every job named `engine tests…`
    concluded `success`. It also fails when it finds no such job, so renaming the test job cannot open the gate,
    and when the API call fails (the default `bash -eo pipefail`).
  - The job gains `permissions: actions: read`, at job level, since the workflow's `contents: read` leaves every
    other scope at none.
  - It is a CI-only change, with no version bump and no release.
- **What it answers:** PR #153 (0.25.0, 2026-11-24).
  - The macOS leg never ran: «The job was not acquired by Runner of type hosted even after multiple attempts»,
    while GitHub reported limited macOS arm64 capacity. It was cancelled after 15 minutes, with no steps.
  - `ci-complete`'s first step was skipped, so the matrix's summary result read as success. The gate passed, and
    auto-merge merged the PR at 18:01 CET.
  - The user reported «un check cancelado en la CI», then approved the fix («Sí, prepáralo»).
- **Checked against real runs:** by hand, the same logic fails the #153 run (1 of 6 legs cancelled) and passes the
  0.24.7 run (6 of 6). A re-run of only the failed leg counts its latest attempt, so the gate opens once it passes.
- **A passing API error is asked again.**
  - On this fix's own PR (#154), a re-run of the gate met `gh: Server Error (HTTP 502)`. The step failed closed,
    as designed, and blocked the merge on GitHub's hiccup.
  - The step now asks up to five times (10, 20, 30 and 40 s apart, within the job's 5 minutes) before failing.
  - The same PR also showed two re-run habits of GitHub. «Re-run failed jobs» skips a leg that timed out, which
    counts as cancelled, not failed. A leg cut by its timeout does show in `needs.*.result`; one that never got a
    runner does not.
- **Addendum (2026-11-25): a leg that has just ended is asked again.**
  - What happened on PR #156 (0.25.2, run 45624514550): the Windows leg ended at 13:43:12Z and `ci-complete`
    started at 13:43:14Z. Its query at 13:43:16Z still gave that leg no conclusion, so the step read `none`. All six
    legs were green, and the gate shut.
  - Why: `needs` releases the gate the moment the last leg ends, before the jobs API records that leg's
    conclusion. The retry above covered API errors only.
  - The change: the step asks again, within the same five answers and spacing, while a leg has no conclusion and
    none has failed. A failed or cancelled leg ends the wait at once. A leg still without a conclusion on the fifth
    answer counts as not succeeded, so the gate still fails closed.
  - Unblocking #156 took a re-run by the user, since this WSL token cannot re-run workflows (403). The user re-ran
    all jobs (eleven minutes); «Re-run failed jobs» would have re-run `ci-complete` alone. On that second attempt
    the gate again started two seconds after the Windows leg ended (14:42:15Z, 14:42:17Z) and read its conclusion:
    the race does not strike every time.
- **Pinned in:** `tests/test_fix_ci_gate_every_leg.py`. It checks the step's configuration, and runs its script as
  GitHub does (`bash -eo pipefail`, with a stub `gh` and `sleep`) for these cases:
  - a passing leg set, a cancelled leg, a failed leg, a leg with no conclusion, and none;
  - an API that fails twice and then answers;
  - an API that never answers;
  - since the addendum: a leg with no conclusion twice and then green, one that never concludes, a failed leg
    beside a pending one (no wait), and a server error followed by a pending leg and then green.

## Who wrote a work comes from the page or the catalogue, never from memory (2026-11-24)

- **Decision:**
  - The page parser keeps every name of each author tag (`_Extractor.authors`). `evidence.html_page` returns the
    first family the page uses: every `citation_author`, else `dc.creator` / `dcterms.creator`, else the generic
    `author`. `meta` still keeps the first value of each tag, and the copy's text is unchanged (`html_text` is
    `html_page` without the authors).
  - `Copy.authors`, and `evidence.page_authors` gives `authors` (at most `AUTHORS_MAX`, 20) and `authors_total`.
    The preview and `kg_source_probe` return them. The record keeps them (`EvidenceRecord.authors` and
    `authors_total`, checked on load; a record from before 0.25.1 has none), `kg_source_add`'s answer gives them
    back and `kg_source_list` shows them.
  - `OPENALEX_SELECT` asks for `authorships`, and each catalogue result gives its first three authors
    (`SEARCH_AUTHORS`, `evidence.openalex_authors`) with `authors_total`. The ledger's record of a search is
    unchanged.
  - The scout contract gains "Who wrote it": a work's authors only from a probe's or a catalogue result's
    `authors`, else its title, venue and year, never from memory; its JSON candidate carries `authors`.
    `/burgess:kg-sources` names authors from the preview's `authors` (or as the excerpt prints them) and from the
    scout's `authors`, and its rules forbid inventing an author.
- **What it answers:**
  - On the field run of 2026-11-23 a scout proposed a level-1 paper against c2e and wrote «Brett et al. (2012, J.
    R. Soc. Interface)». The paper is Boettiger & Hastings 2012 (DOI 10.1098/rsif.2012.0125). The probe had
    returned no author, so the names came from the scout's memory.
  - The orchestrator showed the user only the title and the venue that day. Notes taken from the scout's report
    kept its names, and on 2026-11-24 they reached the user and the 0.25.0 entry above. The registration that
    evening matched the paper by its title and DOI, which were right, and its session noticed the mismatch.
  - The user approved the fix («Sí, prepárala»).
- **Why the engine, and not only a rule:** a rule alone leaves a scout no author to give, and a user wants to know
  who wrote a candidate. A page's own tags and the catalogue are records; a model's memory of a citation is not.
  No level, wake or verdict reads the authors.
- **Not done:** a source registered before 0.25.1 keeps no authors, and registering the same text again is
  refused (`already-registered`).
- **Pinned in:** `tests/test_fix_authors_from_the_page.py`.

## Three findings of an end-to-end run: the eval sample, the judge's controls, two `kg-sources` rules (2026-11-25)

- **What it answers:** on 2026-11-25 the user asked for an end-to-end test of every command. It ran headless on
  their Windows install (0.25.1, Claude Code 2.1.331), in a scratch project built from the demo plus two short
  sections. `/kg-eval` and `/kg-experiment` were run in WSL on a copy of that canon, because of the read block
  below. It cost $17.81 in 24 calls. Most commands worked as designed. Three findings had small fixes, and the
  user approved them as 0.25.2 («Sí, prepárala»).
- **Decision 1: the Stage 4 sheet leaves out proposals.**
  - What `f4_probe.py sheet` did: it kept every edge whose `confidence` is not `EXTRACTED`. A proposal of
    `/kg-generate` or `/kg-perturb` carries `INFERRED` like an extracted edge.
  - What the run showed: after both commands ran, 17 of the 34 sampled edges were proposals still in the
    hypothesized lane. The annotators marked 13 of them fabricated, and PRECISION read 0.47. `harness writers`
    gave the extractor's own edges as 15 of 15 correct.
  - What follows: in a development checkout, a precision under 0.70 would have sent the command iterating on the
    pack and the extractor, and nothing there can change a proposal. `/kg-ground` judges proposals. Field
    measurements were exposed too: the field graph has had 100+ generated edges since 2026-11-14.
  - The change: the sheet drops `provenance: hypothesized` before its seeded shuffle and prints how many it
    dropped. A graph with no proposals samples exactly as before. `--include-hypothesized` keeps them.
  - `summary` splits its judged count into proposals and the extraction to sample. The Stage 7 sheets follow the
    same rule.
  - A proposal the grounding promoted to span-present stays in the sample: it is a grounded claim of the graph.
    `edge_writer` reads it as an extraction, as before.
- **Decision 2: `judge-check SOURCE` before the judge.**
  - What `check_controls` requires: a positive control that cites two or more figures or names of the source,
    from at least two documents. A name is a capitalised word that does not open a sentence and whose lowercase
    form is outside the source's 400 commonest lowercase words.
  - Why that failed on the demo: it is one document of 254 distinct lowercase words, so nearly every word counts
    as common.
  - What the run showed: `/kg-experiment --judge` on the demo, the corpus its 12 default prompts are written for,
    wrote its controls twice. `judge-packets` refused them twice (exit 3), and only then did the command skip
    the judge.
  - The change: `judge.control_capacity` applies those same rules to the source as a whole, and the new harness
    command prints the result as JSON, always with exit 0 (`judge_possible`, `problems`, a few examples per
    document). It reads at most 50 distinct terms per document, with a bounded look-behind. The 9-document
    field corpus takes 0.5 s.
  - `/kg-experiment` runs it in Step 0's existing block, so no new shell call is added. With `--judge` and
    `judge_possible` false, the command tells the user before Step 1, writes no controls, skips Step 3b, and logs
    the judge as not measured.
  - It is a necessary condition only. Each prompt's controls are still checked by `judge-packets`.
- **Decision 3: one rule for a level in doubt, one definition of `interest`.**
  - The scout proposes "the higher number" (the weaker level) when unsure between two levels. The `add` step of
    `/kg-sources` said "the lower one". On the run, the scout chose 3 between 2 and 3, and `add` chose 3 between
    3 and 4. The command now says "the higher number, the weaker level, as the scout does".
  - The command's list of marks and `evidence.py` define `interest` as "the author gains if the claim holds: a
    vendor about its product". The `add` step said to mark it when an author speaks "about its own product,
    method or result", which every primary study does. Twice the step followed the narrow reading and gave a
    reason the broad sentence did not admit: on the field run of 2026-11-24, and on this run.
  - The step now points at the definition: a vendor or a company about its own product, service or method, and
    not a study for reporting its own result. The mark is informational only (not in `UNUSABLE_MARKS`).
    Registered records keep their marks; `set <name> marks=` changes one.
- **Not done, offered separately** (larger, or a decision for the user):
  - **The read block.** The user's Windows settings set `permissions.blockReadsOutsideWorkingDirectories`. Under
    it, every Bash block of `/kg-eval` (4 denials on the run, no measurement), `/kg-perturb` Step 1 (2 denials;
    the agent classified the path by hand) and, by the same first block, `/kg-experiment` asks the person
    before it runs. Those blocks read the plugin's cache and data folders, outside the project, and use
    `$(…)`, `${…}` or `case`, which Claude Code's parser does not analyse. The fix is to move those steps into
    the engine, as 0.5.0 and 0.7.0 did for `/kg-build` and `/kg-ground`.
  - **An edited section is never extracted again.** A section counts as `covered` once any span-present edge
    quotes it (`kg_build_plan`). So a claim added to a section that was already built is never extracted, and
    no argument changes that. The fix would record each section's text digest at extraction and plan a section
    again when its text changes.
  - **Agents disagree on two grounded edges.** The annotators labeled `wrong_type` a counter-edge built on a
    limitation, and a lead that turned the author's italic *grounds* into `enables` by the pack's definition.
    Which one decides, the author's relation word or the pack's definition, and whether a limitation counts as
    an attack, is the user's call.
  - Minor: field names and plan sections shown to the user; perturb's table showing "§9"; a same-wave duplicate
    concept never offered for a merge; a passing TLS failure on law.cornell.edu (the same fetch worked minutes
    later from the same Python).
- **Pinned in:** `tests/test_fix_eval_sample_leaves_out_proposals.py`, `tests/test_fix_judge_check.py`,
  `tests/test_fix_sources_rules_agree.py`.

## A built section whose text changed is read again, for what is new (2026-11-25)

- **What it answers:** the second finding of the end-to-end run of 2026-11-25, offered separately in the entry
  above.
  - On that run a sentence stating a new claim was added inside a section already built, and `/kg-build` said
    all six sections were built and launched nothing.
  - A section counted as `covered` once any span-present edge quoted it (`kg_build_plan`), nothing kept the text
    its extraction had read, and no argument read a covered section again. A claim added to a built section
    could never reach the graph.
  - Edgeless sections did not have this gap: since 0.14.0 their record is keyed by the digest of the text, so an
    edited one comes back.
  - The user approved the design with its two recommendations («Sí, así»): a baseline plus `--again` for what was
    built before, and the deleted-sentence case left for a separate change.
- **Decision 1: each extraction records the text it read, unit by unit.**
  - The ledger is `canon.READ_SECTIONS` (`.kg-read-sections.jsonl` beside the canon): engine state, git-excluded
    and gitignored like the other ledgers. Each line holds a section's file, number, title and text digest,
    the digests of its units, the time, and who wrote it.
  - A unit (`buildplan.section_units`) is a paragraph, a list item, a table row or a heading line, without the
    section's own heading line. Its digest (`unit_digest`, 16 hex digits) is of the normalized text, so a
    re-wrapped paragraph is the same unit.
  - Units, not the section's digest, so that the extractor can be handed only what is new. With one digest per
    section a changed section would be read again whole, and an extractor reading old text again writes its own
    variants of claims already there.
  - The record is made where an extraction ends. Under `/kg-build` an extractor reads its section with
    `kg_section` and sends one `kg_write`, so `kg_write` records each section `kg_section` served this engine
    that one of its spans quotes (`by: "write"`). An extractor whose section held nothing new calls
    `kg_record_edgeless_section`, which for a covered section now records the read (`by: "record"`) instead of
    refusing.
  - Not at the `kg_section` read itself: an extractor that read and then stopped would leave the new text
    recorded as read, and nothing would offer it again.
- **Decision 2: the plan offers a covered section again for any unit no record of its file holds.**
  - The test is against every unit any record of the file holds, not against one earlier version of the section,
    so a paragraph moved to another section, a split section or a merged one is not new.
  - The row carries `changed` (`{new_units, of, since}`), `sections_changed` counts these, and `waves` covers
    them with the uncovered ones.
  - `kg_section` hands that section's extractor `changed.new`, the new units, and `changed.written`, the claims
    already written from the section. The extractor contract («A section read again») has it write only what is
    new.
  - A claim written again dedups and keeps its state. An unverified claim whose old span is gone takes the new
    span (0.23.1). A judged one comes back QUARANTINED, which is final.
  - The pack's vocabulary does not count. The edgeless record is keyed by it, because a new type can make a
    section with no relation writable. Here it would send every built section back after any pack change.
- **Decision 3: what was built before has a baseline, and `--again` reads it.** This was the user's first choice,
  the recommended one.
  - A file the ledger holds no record of (built before 0.26.0, by the headless backend, or with the ledger lost)
    gets one at its first plan. Its covered sections' current text is recorded as the text their extraction
    read (`by: "baseline"`), and the plan reports it (`baseline`). An edit made before that moment goes unseen.
  - The plan writes this record and nothing else, so it is no longer read-only. It takes the lease without
    waiting: a held lease answers `not_recorded` and leaves the baseline to the next plan.
  - The first record of a file lays the same baseline for the file's other covered sections (`_record_reads`).
    Without that, a write landing in a file whose baseline the plan could not take would make every other built
    section of the file look new in full, and the next build would read them all again.
  - `/kg-build --again <file>` marks every covered section of the file `changed`, whole: for a file the user
    edited before the update. It needs a file, since without one it would read the whole source again, and it
    does not go with `--leads`.
  - The alternative, no baseline, would have had the plan only count the sections without a record. Then nothing
    built before 0.26.0 would ever be noticed until `--again` read it, at one extractor per section.
- **Decision 4: a deleted or rewritten sentence is counted, not judged here.** This was the user's second choice.
  - Facts first. An unverified claim whose span is gone is rejected by its grounder (`span_in_source` false),
    unless an extraction of the new text writes it again first. A grounded one keeps its verdict and a span the
    notes no longer hold, and nothing flags it.
  - Changing that needs a verdict, and only `kg_ground` sets one, so it is a separate change: `/kg-ground` would
    examine such a claim again, to mark it `obsolete` or ground it on the new passage.
  - Until then the plan counts them (`spans_gone`: `grounded`, `unverified`, up to 10 grounded ids), and the build
    names the grounded ones.
  - Addendum (2026-11-26): done in 0.27.0, see the entry of that date. «Nothing flags it» was wrong: the R3
    advisory listed such a claim, and the command's Stage 0b routed it to a grounder whose remedies did not work.
- **Considered, not done:**
  - A per-section baseline, for any covered section none of whose units a record holds. A one-paragraph section
    with a sentence appended has exactly that shape, so the baseline would have hidden the commonest edit.
  - Telling changed sections by the files' modification times. A time is per file, not per section, and edges
    carry no time of writing.
- **Pinned in:** `tests/test_fix_changed_sections.py`; the covered-section record in
  `tests/test_fix_edgeless_sections.py`; the command texts in `tests/test_fix_source_intake_and_build_noise.py`.


## A claim whose passage left its file is judged again: moved to the passage that states it, or obsolete (2026-11-26)

- **What it answers:** the case decision 4 of the 0.26.0 entry left for a separate change. The user approved the
  design with its three recommendations («Sí, así»).
  - Facts first, checked on 0.26.0 with a probe before any change:
    - A grounded claim whose sentence was rewritten or deleted kept its verdict on text that was gone. The R3
      advisory listed it (`stale_verdicts`, `span-no-longer-in-source`), and Stage 0b of `/kg-ground` had a
      grounder search the source files. Its remedy for a claim that had moved, a `kg_write` re-emit with the new
      span, comes back QUARANTINED `collapses-into-known-verdict` (review-C1, in the boundary since the foundation),
      so the span never moved and the flag stayed. Review r7 (2026-07-04) had pinned that remedy as the working
      one; it pinned only the text. Its remedy for a claim whose text was gone was a rejection. And
      `kg_ground(grounded)` with no passage re-confirmed the claim on the gone text.
    - An unverified claim whose span was gone was rejected by its grounder (step 1a, `no-support: span not in
      source`), permanent negative memory: had the sentence come back, the claim's re-extraction would have been
      quarantined `collapses-into-known-failure`.
    - `obsolete` was accepted on any edge, and no agent gave it.
    - On 2026-11-25 the field project had no such claim (`spans_gone` none on its copy).
- **Decision 1: the plan finds the claims itself, and both live states are judged again.**
  - `KGEngine._span_gone`: a claim with a span of its own (any provenance but hypothesized; the field holds 19
    grounded `inferred` edges with spans, which R3, span-present only, does not list) whose own file is among the
    sources and no longer holds the span. Read live by the plan, as `spans_gone` is, not from the projection's R3
    list.
  - A grounded one is queued after everything new, as a re-examination is; an unverified one stays where it was,
    since it is new work anyway. Both are marked `span_gone` and counted in `queue.spans_gone`.
  - `kg_ground_item` gives `span_gone`: the old span, the sections of its file now ranked by the claim's words
    whatever the file's level (`_file_context`: a passage that states a claim is where it is stated, and its
    support is checked when it is grounded), the files that hold the old span word for word (`elsewhere`), and
    the `also stated:` passages that still verify (`also_present`).
- **Decision 2: two answers, and the engine holds them.**
  - `grounded` with `support_span`, the passage that states the claim now (`_reanchor`). It must verify in a file
    the graph is built from, its own file first (`passage-not-in-built-sources`): the span is where the notes
    state the claim, and a claim that only a paper states any more is no longer one the notes make. The moved
    claim must rest on usable support. Its `span` and `source_file` move; the old span stays in the notes as
    `span was:` (`evidence.span_was_segment`); a grounded claim keeps its `verdict_at`, as any re-confirmation
    does since 0.10.2, so its hub is not reopened.
  - `obsolete`, superseded: out of live topology, not negative memory (DECISIONS 2026-07-31), kept in the canon.
  - A live claim whose passage is gone is never rejected (`span-gone-not-rejected`), and `grounded` with no passage
    is refused (`span-gone-needs-passage`). A refutation (`failed`) is about the claim, not its passage, and stays
    open.
  - A rejected claim a source changed under (0.22.4) is often one whose passage is gone. It gets `span_gone` too,
    and may be rejected again, staying negative memory, or grounded on a passage, which moves it like any other.
    Without the view its grounder would have found no text at all: the flag's own `context` is null for a claim
    flagged by its span's file, and its span `context` is null once the span is gone.
  - In the engine and not only in the contract: the rejection was a contract rule that grounders followed, and a
    rule a note carries from an earlier session can outlive a contract change (0.10.0).
  - The move is the verdict path's. A judged claim's span can move nowhere else: the boundary quarantines its
    re-emit, and that guard is right for an ordinary rebuild. The reconciler polices states, not spans, and is
    checked against a move.
- **Decision 3: `obsolete` only where a passage left its file** (the third recommendation). Refused on a span that
  still verifies (`obsolete-span-still-present`), on an edge with no span of its own (`obsolete-needs-a-span`), and
  on a rejected or failed claim (`obsolete-not-for-negative-memory`): negative memory stays what it is, as the design
  left rejected and failed claims whose sentence is deleted out of this change. Nodes are unchanged. Three pins used
  `obsolete` as an ordinary change of state and now meet the rule: `test_fix_overturned_lead` (a rejection followed
  by `obsolete`; `grounded` stands in, and a new test pins the refusal), `test_fix_attack_once` (the sentence goes
  first) and R3's own test in `test_grounding` (cleared with `obsolete` instead of a rejection).
- **Decision 4: an obsolete claim comes back** (the second recommendation, `_obsolete_returns`).
  - When its span verifies again (an edit undone, a copy restored), or when an extraction has read, since its last
    verdict, a paragraph of its own file that no read of that file held before, and that paragraph shares
    `BEARING_WORDS` (3) of the claim's words. Queued after everything new, marked `reexamine`, counted in
    `queue.obsolete_returned`. Any verdict answers it.
  - The read ledger, not the projector's re-examination flags: the per-file test of a flag (0.14.4) is one word
    shared with the whole changed file, so every edit of a file would bring back all of its obsolete claims. The
    ledger knows which paragraphs are new to a build (`read_units`' `first`), and three words in one paragraph is
    the bar flags and wakes use since 0.24.5. A baseline is not a read.
  - A read and a verdict are ordered by the audit log's offset, which each read record now carries
    (`audit_mark`), not by their times: both are stamped to the second, and a build's read can fall in the
    verdict's second. A record from 0.26.0 falls back to its time, and one in the verdict's second does not count.
  - Its own file only, as designed: a claim moved to another file and rewritten there stays obsolete.
- **Decision 5: a claim whose file is not among the sources is not judged.**
  - Counted per file in `files_missing`, the whole canon's whatever the focus, and refused every verdict but
    `failed` (`span-file-not-among-sources`). A moved or renamed file, or another notes folder, looks the same as
    every sentence of a file deleted at once, and judging that would mark a whole file obsolete.
  - `_own_file`: a claim naming no file belongs to the one file the graph is built from when there is exactly one
    (a project from before files were recorded; R3's own test is such a claim), and to none among several. A name
    not among the sources is never mapped to another file, even with a single file: that is what a configuration
    change looks like.
- **Decision 6: the grounder loses `Read`, `Grep` and `kg_write`.** Their only use was Stage 0b's remedy. Its
  contract already said it reads no file and writes no node.
- **Considered, not done:**
  - Moving a span without a grounder when the old span is in another built file word for word, or when an `also
    stated:` passage still verifies: that changes what a verdict rests on unread. `elsewhere` and `also_present`
    put both in front of the grounder instead.
  - Keeping the passage a build writes for a judged claim, at its quarantined re-emit. The grounder finds the
    passage in `span_gone.sections` itself, and a new kind of record in the write path would have served only
    this.
- **Pinned in:** `tests/test_fix_gone_spans.py`; updated pins in `tests/test_review_r7.py`,
  `tests/test_fix_overturned_lead.py`, `tests/test_fix_attack_once.py`, `tests/test_grounding.py`,
  `tests/test_kg_ground_plan.py`, `tests/test_fix_changed_sections.py` and
  `tests/test_fix_node_scope_and_counters.py` (the grounder brief no longer says that `span_in_source` false means
  a rejection).

## The measurement commands run their steps in the engine, and their agents read only inside the project (2026-11-26)

- **What it answers:** the third finding of the end-to-end run of 2026-11-25, "the read block", offered separately
  in that day's entry. The user chose it from the open items and approved the design with its three
  recommendations («Sí, así»).
  - Facts first, read from the Claude Code 2.1.332 binary and the run's transcripts:
    - Under `permissions.blockReadsOutsideWorkingDirectories`, a Bash command that names a path outside the working
      directories asks the person, and so does one the shell parser cannot analyse: a `case`, a `${…}`, a `$(…)`,
      quoted text. The answer is a `safetyCheck` with `classifierApprovable: false` (circuit breaker
      `outsideReadsBlocked`), so the auto mode's classifier cannot give it; in a `-p` run it is a denial.
    - Every Bash block of /kg-eval, /kg-experiment and /kg-perturb named the plugin's folder (`engine_python.mjs`,
      `PYTHONPATH`) or used those constructs. On the run, /kg-eval was refused four times and measured nothing (the
      session then tried PowerShell, refused the same way), and /kg-perturb's Step 1 twice, its path classified by
      hand. /kg-experiment's first block is the same.
    - The setting also blocks the file tools outside the working directories (`outsideFileToolReadsBlocked`). Two
      such reads remained once the shell was gone. The annotators read the source, which is the `content/` copy in
      the plugin's data folder for a project built from registered sources (`kg_engine.paths source`), and the
      plugin's option or `examples/source.md` otherwise. And /kg-eval's contract check read
      `${CLAUDE_PLUGIN_ROOT}/agents/extractor.md` and its siblings.
- **Decision 1: three engine tools run the steps** (the first recommendation): `kg_eval(step, run, graph,
  iterations)` and `kg_experiment(step, run, prompts, prompt_source, judge_note)`, one step per call, and
  `kg_perturb_plan(arguments)`. The server goes from 44 tools to 47; one tool per command, not one per step.
  - The functions the command lines print, with their seeds. `kg_engine.evalsheet` holds `f4_probe.py`'s sample,
    fill and score as data (the script is its command line now, its output unchanged). `kg_engine.measure` calls
    `harness` and `judge` as their `_cmd_*` do, on the path `kg_engine.paths source` gives (`paths.write_content`,
    shared). The tests compare each step with the command line on the same files.
  - Nothing prints: an MCP stdio server speaks its protocol on stdout.
  - They write only under `<project>/.kg/`, never the canon or a verdict; `sample` re-projects, as any read does.
    A `run` must match `RUN_RE` before it names a folder.
  - This reverses the 2026-11-10 rejection (d), "a new tool on the trust boundary for one measurement". Its premise
    was that a shell step costs an approval at worst; under the read block it costs a person at every step. The
    tools carry no new capability: they read what the server reads already, and write scratch under `.kg/`.
- **Decision 2: the LightRAG arm keeps its Bash step** (the second recommendation). It is opt-in (`KG_LIGHTRAG=1`,
  the package, `OPENAI_API_KEY`), sends the whole source to OpenAI with the user's key and costs money: the
  approval the read block asks for is worth having there, and moving it would put a third-party upload inside the
  trust boundary. `start` reports its availability from the engine's environment, which the launcher passes whole,
  as the `KG_DIVERGE_*` knobs need.
- **Decision 3: the annotators read a copy** (the third recommendation). `sample` copies into
  `.kg/eval/<run>/source/` the documents of the verification set, so every document an edge can cite, exactly as the
  engine reads them, and into `contract/` the running plugin's three contract files. Not passages served by the
  engine: the annotator's method, whole documents searched for a verbatim span, stays as it was and independent of
  the engine's retrieval.
- **Decision 4: a run has its own folder, and the engine writes the log.**
  - `.kg/eval/<run>/` holds the three sheets of one seeded sample, the labels, the saved results and `run.json`. A
    `sample` naming the run is a development checkout's next pass: it removes the run's labels, so a pass never
    scores an earlier pass's file, which the flat `.kg/eval/` of 0.27.0 allowed. The log records the best pass.
  - The entries are rendered from the saved results in the shell blocks' format, with a `run:` line added. The
    `/kg-eval` header keeps the bare name, the one exemption since 0.13.3, now held by `measure.py`. The model
    supplies only `iterations` (kg-eval) or `prompt_source` and `judge_note` (kg-experiment); through 0.27.0 it
    copied every number into shell variables by hand, about sixty for an experiment.
  - /kg-experiment's score step keeps the outputs and their drafts as `ideation_outputs*-<run>.json` (`copy2`, so
    the order check's times hold), which the field run of 2026-11-11 did by hand.
- **Decision 5: /kg-perturb's argument is planned by the engine.** `kg_perturb_plan` takes `$ARGUMENTS` verbatim,
  strips its quotes, resolves a relative path against the project and refuses a path that names no file. That
  keeps the guard of the old `__SECOND__` slot: an argument left unfilled names no file, so it never passes for "no
  second source". The construction is named by the block's rule (lowercased, each other run a hyphen, `second`
  when nothing is left), and `own_source` says whether the file is one of the graph's own sources.
- **Considered, not done:**
  - A tool per step, fourteen in all: the same work, with a surface every session lists.
  - Narrower or simpler Bash: any command that names the plugin's folder asks under the read block, whatever its
    shape.
  - Advising `/add-dir` for the plugin's folders: it would open every read there to every agent, and the settings
    are the user's.
  - Having the annotators read `evidence/` in place: only registered copies live there, and the notes can lie
    outside the project.
- **Not changed:** the skill's `references/` are read from the plugin's folder; whether Claude Code lets a skill read
  its own folder under the setting is for a live run to show. A development checkout's iteration (4.5) still edits
  the plugin's pack, outside the project.
- **Pinned in:** `tests/test_fix_commands_without_shell.py`; updated pins in `tests/test_fix_command_arguments.py`
  (perturb's path classified by the engine; the Bash runner helpers removed), `tests/test_fix_eval_log_and_annotator.py`,
  `tests/test_fix_field_eval_experiment.py`, `tests/test_fix_experiment_measurement.py`,
  `tests/test_fix_evaluator_order.py`, `tests/test_fix_judge_check.py`, `tests/test_fix_blind_judge.py`,
  `tests/test_fix_perturb_second_reading.py`, `tests/test_fix_eval_sample_leaves_out_proposals.py`,
  `tests/test_fix_command_names_and_judge_cost.py` (the log header's exemption moves to the engine) and the 47-tool
  count in `tests/fusion/test_diverge_surface.py`.
- **Addendum (2026-11-26, 0.28.1): the live runs answered the question of the skill's `references/`.**
  - In WSL (Claude Code 2.1.316, the plugin loaded with `--plugin-dir`), the setting denied a `Read` of
    `references/tools.md`.
  - On Windows (2.1.332, the installed plugin, the user's own settings), a `Read` and a `Grep` of the installed copy
    went through. The same session saw a `Read` and a Bash `ls` of a folder outside the project denied.
  - So nothing changes for an installed plugin. The two runs differ in both the version and the way the plugin is
    loaded, and no run separated the two: a development checkout loaded with `--plugin-dir` may still be refused.
  - The Windows runs of the three commands met no denial and no tool error, and every file their agents read or
    wrote lay inside the project. They also found two small faults, fixed in 0.28.1: the session's reasons written
    into the entry's `iterations` line, and two stale counts of the tools
    (`tests/test_fix_eval_iterations_and_tool_count.py`).

## A grounder asks in the source's language before it records an idea unsupported (2026-11-26)

- **Context.** 0.24.6 let a grounder ask once, in at most 8 words in the source's language, for passages with its
  own words (`kg_ground_item(…, terms=…)`). It applies when the item and a source are in different languages and
  nothing in its excerpts bears on the item. The contract said the grounder *may* ask.
  - The second e2e (2026-11-26, Windows, 0.28.1) never reached that case, so it was built: a Spanish pin got an
    English test note, registered as found for it. The note's three sections that shared the scout's search words
    said nothing of the pin; its fourth stated it in other words.
  - The engine's ranking was checked first: `search_context` showed the three, `source_context` showed nothing,
    and a request made of the fourth section's own words ranked it first. A request in the pin's words, put into
    English, was not checked; the live test below shows it shares one word with that section.
- **What happened.** The grounder got exactly that view and recorded the pin unsupported without asking, twice: in
  a normal pass and with the pin as the focus. The passage the request exists for stayed unseen, and the pin would
  have waited for a new source.
- **Decision.** `kg_record_unsupported` answers `terms-not-asked`, with `files`, `max_terms` and a `hint`, for an
  item a usable registered source was found for (`found_for`). It does so while no request of the grounder's is on
  record against the item and the sources as they are (`_current_request`, keyed by both signatures). The grounder
  contract says to ask once before recording such an item.
  - Not for an item with a held verdict open: its second grounder declines by recording it, and may not search
    (`terms-not-allowed`).
  - Support found after the request is still held for a second grounder (0.24.6), so a required request cannot
    become a search run until something fits.
- **Rejected alternatives.**
  - The contract alone ("ask once before you record"): the optional wording was skipped 2 of 2 in the case built
    for it, and a refusal does not depend on the model reading a rule.
  - Asking for any item with a source in another language: the engine does not know languages. `found_for` is the
    case a scout's search makes, usually across languages; an item in the source's language pays one more
    `kg_ground_item` call.
  - Asking before a rejection too: an item waiting for a source is recorded, never rejected for want of support, so
    the rule reaches it at the one call it makes.
- **Live test (2026-11-26).** On 0.28.2 (WSL, Claude Code 2.1.316, `--plugin-dir`, the read block on, a copy of that
  project with the pin as the focus), the grounder asked before it recorded, so the refusal never fired. It asked
  with `rhetorical role section quotation footnote objection support restrict`.
  - The fourth section shares one of those words, `footnote`. The test note had worded it to avoid the pin's and
    the scout's words, and `quotation` is not `quoted`. A section is shown only when it shares two words of the
    request (`rank_units`, `need=2`), so the request showed none, and the grounder recorded the pin unsupported,
    as the rule then allows.
  - What follows a found passage was run on a copy through the engine alone, with no model: refused with
    `terms-not-asked`, a request of six words ranking the fourth section first, the grounding held, the pin queued
    `confirm`.
  - So the new wording alone made the grounder ask in its one live run; the refusal stays as the guarantee. A
    passage that states an item in other words than the grounder asks with stays unseen, as every view of the
    sources ranks by shared words.
- **Pinned in:** `tests/test_fix_record_unsupported_asks_terms.py`.

## A claim whose sentence was rewritten in other words is found again: the file's new text, and a request before obsolete (2026-11-27)

- **Context.** 0.27.0 judges again a claim whose span left its file. Its grounder gets `span_gone.sections`: the
  sections of that file that share the most of the claim's own words (its two ends' labels and its old span). It
  either grounds the claim on the passage that states it now, which moves the span there, or marks it obsolete.
  - The 0.27.0 live test named the case this misses, and its PR left it out («Not in this PR»). A sentence rewritten
    in other words can share none of the claim's words, and a section is shown only when one of its paragraphs
    shares two (`rank_units`, `need=2`). The rewrite then sits in a section the view leaves out, the grounder sees
    nothing, and the claim is marked obsolete while the notes still state it.
  - It stays out: an obsolete claim returns only when its sentence does, or when a build reads new text of its
    file sharing three of its words (`_obsolete_returns`), and the rewrite has already been read.
  - The engine already took a `terms` request for any item (0.24.6) and held support found after one; a 0.27.0
    test pinned that for a gone claim. But the request ranked the usable sections of every source, and the
    contract allowed it only across languages, so no grounder made it.
- **First design, and its live test.** The request was made due before `obsolete` (below) and nothing else. On a
  test note in Spanish (WSL, Claude Code 2.1.316, Opus 5.5, `--plugin-dir`, the read block on; $0.76, 0 permission
  denials) with three grounded claims whose sentences were edited:
  - the grounder asked before both `obsolete` verdicts, so the refusal never fired;
  - a sentence reworded keeping its words was moved at once, and a deleted one marked obsolete after a request
    that found nothing, both right;
  - the sentence rewritten in other words («Sembrar errores a propósito en el código delata las comprobaciones que
    aprueban siempre», for «Las pruebas de mutación protegen contra los tests que nunca fallan») was missed. The
    grounder asked with «mutantes mutación detectan tests inútiles siempre pasan evitan», which shares one word
    with it, and marked the claim obsolete. It reused words of the old span, which its contract says not to.
  - So a request by words alone does not close the case. In a check made before the run, 3 of 5 plausible requests
    reached the rewrite: it depends on the words a model picks.
- **Decision.**
  - **The file's new text (`_new_text_view`).** `span_gone.new_text` holds the units of the claim's file as it reads
    now (paragraphs, list items, table rows, as the ledger of sections read counts them, 0.26.0) that are new to
    the claim:
    - a unit no record of the ledger holds, in a section whose title a record of that file bears: text added or
      rewritten since that section was last read;
    - or a unit whose earliest record is an extraction's (`write` or `record`) made after the claim's last verdict
      (`_read_after`, the rule `_obsolete_returns` uses, now shared): text a build read since.
    They are ranked by the claim's words and then in source order, so a paraphrase that shares none still shows, at
    most six (`NEW_TEXT_MAX`), with `new_text_total`; `null` when the ledger holds no record of the file. The
    engine chooses the text, not a model's words, so a move found there is not held: it is a passage the view
    showed, as `sections` shows one.
  - **A request before obsolete, for what `new_text` cannot see.** A gone claim's request ranks the sections of its
    own file, whatever the file's level, the scope of its view (`requested_context` with `files`): that file is
    where the claim can move to (`_reanchor`), an external copy is evidence and not text the graph is built from,
    and under a strict policy the usable sections leave the notes out. `kg_ground` refuses `obsolete` with
    `terms-not-asked` (with `source_file`, `max_terms` and a `hint`) until one request of the grounder's is on
    record against the item and the sources as they are (`_obsolete_terms_not_asked`, `_current_request`); not for
    a claim whose move is held, whose second grounder declines with `obsolete` and may not search. `new_text` misses
    an edit made before the ledger began again, more new text than it shows, and, for a claim never judged, text a
    build has read since; the request is the grounder's search there.
  - **A move found by the request is held** for a second grounder, like any support found after one (0.24.6). Its
    `confirm` view tells that grounder to decline with `obsolete`, not to record the claim unsupported.
  - **`kg_ground_plan` queues a held move of an obsolete claim for confirmation.** Through 0.28.2 it queued the holds
    on unverified and grounded items only, and its obsolete list leaves a held claim out, so such a hold kept the
    claim out of every plan. No grounder had asked for a gone claim, so the gap was latent; the request makes it
    reachable.
  - The grounder contract and the command describe `new_text` and say: when nothing in `span_gone` states the
    claim, ask once, in words the new text may use, before calling it gone.
- **Live test with `new_text` (same note, claims and edits; $0.74, 78 s, 0 permission denials, one grounder).**
  - The rewrite was the first entry of the claim's `new_text`, sharing no word with it. The grounder grounded the
    claim on it at once, with no request and no hold, and gave the reason: sowing errors on purpose is what mutation
    testing does, and exposing checks that always pass is the defence against tests that never fail.
  - The deleted sentence's claim was marked obsolete after one request («porcentaje código ejecutado indicador
    medida eficacia tests») that found nothing, and the reworded one was moved at once, as in the first run.
  - The orchestrator's report named the move as one to read twice, since its passage shares no word with the old
    one and no second grounder confirmed it. That is the report doing its job: such a move rests on one grounder's
    reading, as any move on a passage the view showed does.
- **Rejected alternatives.**
  - The contract alone: an optional request was skipped 2 of 2 in the forced run of 0.28.2, and a refusal does not
    depend on the model reading a rule.
  - The request alone: the first design, missed in its live test.
  - A lower bar for the request (one shared word when two find nothing): in a large file it shows sections that
    share one common word, not the rewrite.
  - Every unit no record holds, in any section: an edgeless section is recorded only in the edgeless ledger, and a
    section a build skips (`buildplan.skip_reason`, a reference list in the notes) is never read, so their text would
    come back with every gone claim of the file.
  - Measuring a claim never judged from its write: the edge records no time of writing, and a read record does not
    name the claims its extraction wrote. A build that writes such a claim again from its new sentence moves it
    itself (`_keep_first_passages`, 0.23.1).
  - Bringing an obsolete claim back on any new text of its file, not only text that shares three of its words:
    every edit of a file would send all its obsolete claims back to a grounder.
  - No hold for a move the request found: the risk is the one 0.24.6 holds against, a search run until something
    fits, and a moved claim rests on its new passage from then on.
  - Ranking every file the graph is built from: a paragraph moved word for word shows in `elsewhere` already, and
    one moved to another file and reworded is rarer.
  - Asking before a rejected gone claim is rejected again: it is negative memory either way, and the request stays
    free for it.
- **Not changed.** An edit made before the ledger of sections read began, or began again after it was lost, is not
  new text (0.26.0), and a request finds only the sections sharing two of its words (0.28.2's «Not changed»), so such
  an edit in other words can still go unseen. A claim marked obsolete because its sentence was rewritten in other
  words does not come back by itself.
- **Pinned in:** `tests/test_fix_gone_span_asks_terms.py`. The tests of `tests/test_fix_gone_spans.py`,
  `tests/test_grounding.py` and `tests/test_fix_attack_once.py` that mark a claim obsolete now ask first.

## The pack gains `increases` and `decreases`: an effect is an edge from the factor to the quantity (2026-11-27)

- **Context.** The pack's eleven relations come from the demo theory plus one field addition, `enables` (0.8.0).
  None of them carries an effect. On 2026-11-22 two empirical papers (level 1) were built into a test graph, and
  most of their findings are effects: automatic suggestions lower experts' actual productivity and raise novices',
  and interruptions raise stress.
  - The extractors restated each effect as a claim node («Experts are more productive with disabled suggestions»)
    with a result node `grounds`-ing it. 26 of the graph's 190 nodes are such claims, and no edge joins the factor
    to the quantity it changes.
  - Sections were recorded edgeless with notes such as «causal claims (intrusive suggestions lower perceived
    productivity) that no pack relation carries».
  - One predictor, «the acceptance rate of code suggestions … is a significant predictor of developers' perceived
    productivity», went in as `acceptance-rate approximates perceived-productivity` and was grounded: filed under
    the nearest relation, for want of one.

  It is the pattern that gave `enables`: a kind of claim the field states again and again, with no relation for it,
  filed under the nearest one or left out.
- **Decision.**
  - **Two relations, the sign in the name.** `increases` and `decreases`: the HEAD is the factor (a cause, a
    treatment), the TAIL the quantity it raises or lowers. A relation's name is all the boundary checks, so the
    canon format, the payload schema, the merge driver and the projector are untouched. Two findings of opposite
    sign on the same two nodes get two edge ids, so neither merges into the other as a duplicate.
  - **Effects only.** The span must assert the effect: a result, a comparison of conditions, or a mechanism. A
    hypothesis or an expectation, a difference the source calls not significant, and an association or a predictor
    state none.
  - **The group goes in the TAIL.** An effect that holds for one group or condition names it in the TAIL. A general
    TAIL is `wrong-node`, the rule for an end broader than its span since 0.8.1. Moderation as such, an effect that
    depends on a third variable, is not a binary edge and stays out.
  - **Tie-breaks in the shared table**, which the grounder repeats word for word (0.8.0): `enables` is what makes
    something possible; `defends_against` is a remedy the source adopts or recommends against a threat (its
    purpose), and `decreases` a fall it reports in a quantity (its outcome); `approximates` is a proxy, never a
    predictor; `confounded_by` is a bias of a figure.
  - **The grounder's rejections** map onto the four existing reasons. The other sign is `wrong-relation`, with the
    other sign as its lead. An expectation, or a difference found not significant, is `no-support`. An association
    is `wrong-relation` with no lead. A general TAIL is `wrong-node`. The annotator counts a wrong sign as
    `wrong_type`.
  - **«Fuentes» is a reference-list title** (`buildplan._REFERENCE_TITLES`). The field's notes title their source
    lists so. The 0.14.0 report already named «the six Fuentes lists» among the sections that hold no relation, and
    0.23.1's list of titles missed the Spanish word. A title that goes on («Fuentes de error») is still read.
- **Settled the same day, on the recommendations.**
  - Effects only, as above.
  - No relation for "no effect". «No significant difference» says that a study did not find an effect, not that
    there is none. As a claim it can attack the effect another claim states (`attacked_by`), as the test graph's
    extractors already did.
  - The vocabulary rule stays. A new type stops every edgeless record from applying (0.14.0), and the release notes
    say what the next build plans and how to build one file. Measured on copies of the field's projects with this
    release's engine: from 0 to 8 sections on the notes (the six «Fuentes» lists left out), and from 0 to 95 on the
    test graph's three sources, 17 of them page furniture of copies made before 0.23.1.
- **Rejected alternatives.**
  - **One `affects` relation with a sign field.** A new edge field changes the canon, the payload (whose extra
    fields are forbidden), the merge driver and the projector, for what two names carry.
  - **One unsigned relation.** Opposite findings on the same two nodes would share one edge id and merge.
  - **Associations too** (any stated direction). It would leave fewer splits on wording, but the field's own
    predictor would read `acceptance-rate increases perceived-productivity`, a cause the study does not claim. If
    the field shows the need, an association is a relation of its own, not a reading of these two.
  - **Effects as nodes** (one claim node per effect, joined to its factor and its quantity). It would carry
    moderation and conditions, but every effect becomes three items, and the pack has no relations for the joins.
  - **An opposite effect as a counter-edge** (`COUNTER_RELATIONS`). That is a change to the verdict path, and the
    adversarial grounder already refutes an edge through a counter-edge on one of its ends.
  - **Keeping edgeless records across a vocabulary that only grows.** Whether a section holds an edge of a new type
    is known only by reading it.
  - **A build that asks before it reads recorded sections again.** It is machinery for an event the pack has had
    twice.
- **Live test** (WSL, Claude Code 2.1.316, Opus 5.5, `--plugin-dir` on this branch, the read block on; a test note
  in English with one section in Spanish, written for it; 0 permission denials, 0 tool errors).
  - `/burgess:kg-build` ($1.14, 108 s, one wave of six extractors, the «Fuentes» list left out) wrote the seven edges
    the note states, each with its sign:
    - `automatic-suggestions decreases experts-actual-productivity`, from «actual productivity was significantly
      higher when automatic suggestions were disabled», and its novices' twin as `increases`;
    - `interruptions increases developers-stress-levels`, from a cited finding;
    - `15-minute-break defends_against fatigue`, from «To limit fatigue, we added a 15-minute break», beside
      `15-minute-break decreases self-reported-fatigue-scores`, from «the break lowered the participants'
      self-reported fatigue scores»;
    - `cache-de-compilacion decreases tiempo-de-integracion` and `comprobaciones-deterministas enables
      retirar-la-revision-humana`.

    It recorded the section with the non-significant difference and the section of hypotheses as edgeless, each
    note naming the rule, and wrote nothing for the predictor.
  - Six wrongly written effects were then written through the engine, as an extractor would write them: the other
    sign, a general TAIL, the non-significant difference, a hypothesis, the predictor, and the remedy as a
    `decreases`.
  - `/burgess:kg-ground` ($1.15, 120 s, two grounders) grounded the seven and rejected the six, each for the reason
    the table gives:
    - the other sign: `wrong-relation`, with the right sign as its lead;
    - the general TAIL: `wrong-node`, with the novices' edge as its lead;
    - the non-significant difference and the hypothesis: `no-support`;
    - the predictor: `wrong-relation` with no lead;
    - the remedy: `wrong-relation`, with `defends_against` as its lead.

    The novices' edge, whose span leaves out «For novice developers», was grounded on its context, as step 1b says
    to read a span.
- **Pinned in:** `tests/test_feat_effect_relations.py`. `tests/test_fix_relation_rules.py` keeps every list of the
  relations complete and the two tables identical. `tests/test_fix_edgeless_sections.py`'s first test plans its
  «Fuentes» section with `--all`, since a plain plan now leaves it out.

## Three fixes in the text the agents read: a focused probe, the annotators' table, plain words (2026-11-28)

- **What it answers:** on 2026-11-28 the user asked what was still open. Three small findings of the field and
  end-to-end runs had fixes in the text alone, none of them in a verdict rule, and the user approved them as
  0.29.1 («Sí, prepárala»). The engine's code does not change.
- **Decision 1: a focused probe lists a recorded item again, and `/kg-ground` says not to launch it again.**
  - What the engine does: under a focus `kg_ground_plan` skips the ledger of items recorded unsupported
    (`unsupported = {} if focus`, since 0.20.1), because naming an item asks for a fresh look. A withdrawn
    grounding is recorded in the same ledger (0.24.7).
  - What the field showed: on 2026-11-24, twice, `--reexamine <full id>` withdrew a pin's support, and the
    progress probe, called with the same arguments, listed the pin again. The session did not launch it again, on
    its own judgment. The command said a recorded item drops out of the plan, which holds only without a focus.
  - The change: two sentences in the progress probe. The engine is unchanged: the focus is how a user asks again,
    and the orchestrator knows which items this pass's grounders have judged.
  - Rejected: an engine that leaves out, under a focus, the items recorded during the same pass. The engine cannot
    tell one pass from the next, and a focus would then no longer ask for a fresh look.
- **Decision 2: the annotators label by the extractor's table. The table decides, and an attack need not refute.**
  - What 0.25.2 left open: in the end-to-end run of 2026-11-25 the annotators labeled `wrong_type` two edges the
    grounders had grounded. One was `span-check attacked_by out-of-context-verbatim-quote`, from «One caveat
    limits the span check…». The other was the lead `span-present-provenance enables authority-of-span-check`,
    where the author had written *grounds* for a precondition. The 0.25.2 entry left to the user which one
    decides, the author's relation word or the pack's definition, and whether a limitation counts as an attack.
  - What settles it: the extractor writes and the grounder judges by one table (0.8.0). A measurement of the
    extractor has to use that table too, or it counts as errors the edges the contract asks for. The grounders
    grounded the caveat's counter-edge in both end-to-end runs (2026-11-25 and 2026-11-26), and the adversarial
    grounder's contract lets a counter-edge challenge a hub without refuting it (Step 2d).
  - The change: `annotator.md` holds the relation-roles block word for word, and `test_fix_relation_rules.py`
    keeps the three copies identical. Its decision order reads `wrong_type` by the table, and two rules follow
    the block.
  - The examples are made up (yeast and a light crumb, a lawn in a heatwave). A pending field claim used as an
    example primed a verdict once (0.18.1), and neither the demo nor the end-to-end source holds these.
  - `/kg-eval`'s prompt to the annotators says to judge each relation by that table.
  - Not changed: the shared block itself, so the extractor and the grounders read exactly what they read before.
  - What it costs: a precision measured before 0.29.1 may count such edges as errors, so a change across this
    version is not the extractor's alone.
- **Decision 3: one block of plain words in every command.**
  - What the run showed: field names (`on_unusable_total`), a tool name (`kg_merge`), the plan's §1.6 and §1.7 in
    a `/kg-query` answer, and a § column reading §9 in the perturbation slate.
  - Why: the command texts cite the plan and name fields so that the session can find them. Their templates
    passed some of that on: `/kg-query`'s falsification counters and advisory, `/kg-ground`'s summary, and the
    § columns of the two slates.
  - The change: the templates lose them. Every command holds one block, identical in all ten and read before its
    first step (`test_fix_annotators_and_plain_words.py`). It says what to keep as it is: the commands to type,
    ids, file names, the sections of the user's own documents, the pack's relations and types, the states and
    provenances, exact replies, and a log entry's format.
  - Rejected: a rule in the skill only, since the skill is not loaded with every command.
- **Live test** (on «Sí, pruébala», 2026-11-28; WSL, Claude Code 2.1.316, Opus 5.5, `--plugin-dir` on this branch,
  the read block on; $1.55 in three runs, 0 permission denials, 0 tool errors). The project was a copy of the
  end-to-end project of 2026-11-25 with its ledgers, so the session's reconcile kept every verdict. A dry copy
  showed that first: 0 verdicts re-quarantined, and the sheet held the three edges.
  - `/kg-eval` ($1.04, 84 s): all three annotators labeled `span-check attacked_by out-of-context-verbatim-quote`
    and `span-present-provenance enables authority-of-span-check` `correct`, and the rejected
    `span-present-provenance grounds authority-of-span-check` `wrong_type`. Their notes cite the rules («a caveat
    limiting the HEAD = attack», «enables per the table»). Precision 0.94 (16 of 17), α 1.000, and every label
    matched its edge's verdict (grounded 16 of 16 correct, rejected 0 of 1).
  - Before, in the three measurements of that canon (0.25.1 on 2026-11-25, the field runs of 0.28.0 and 0.28.1 on
    2026-11-26, nine labels each): the lead `wrong_type` 9 of 9, the `grounds` edge `correct` 9 of 9, the
    counter-edge `correct` 5 of 9.
  - `/kg-query What limits the span check?` ($0.28) and `/kg-sources policy` ($0.23) answered with no § and no field
    or tool name. The counters came as «18 rejected or refuted claims», and the policy said that no grounded claim
    had lost its usable source. Only `build_from_notes` showed, inside a command it gave the user to type.
  - The block first named neither the pack's relations nor its types among what stays as it is, and a session could
    have taken them for engine names. They were added after the `/kg-eval` run, before the other two.
  - Not tried live: the focused probe, whose two engine tests run the plan itself.
  - Seen, not changed: the `/kg-eval` report said the rejected `grounds` edge "was written before the rule
    existed". It was written on 0.25.1, long after the rule (0.8.0): the extractor followed the author's word. The
    inference comes from step 4.4's own sentence, "When the contract already states the rule an error breaks, the
    edge was written before the rule", which holds only for a canon older than the rule.
- **Not done** (still open): a same-wave duplicate concept is never offered for a merge; a passing TLS failure
  (`truststore`); section titles and a related-work rule for grounders (protection 3); grounders differ on
  support spans in «In summary».
- **Pinned in:** `tests/test_fix_annotators_and_plain_words.py`, `tests/test_fix_relation_rules.py`.

## `/kg-eval` no longer dates an error by the rule it breaks (2026-11-28)

- **What it answers:** the live test of 0.29.1 found that `/kg-eval`'s report dated an error it could not date,
  and the 0.29.1 entry recorded it as seen, not changed. Asked again what was still open, the user approved the
  fix as 0.29.2 («Sí, prepárala»). The engine's code does not change.
- **What was wrong:** step 4.4 said "When the contract already states the rule an error breaks, the edge was
  written before the rule", and the closing summary said "Name the errors whose rule the current contract already
  states: their edges were written before it". The 0.11.7 entry gave the reason: "if the rule an error breaks is
  already in the contract, the edge predates it". On the field canon of 0.11.7 it held, since 9 of its 13 errors
  were first-build extractions from before 0.8.0. It does not hold in general: an edge records neither the
  version that wrote it nor when it was written, and a writer can miss a rule it has.
  - The case: the report of 2026-11-28 said that `span-present-provenance grounds authority-of-span-check` "was
    written before the rule existed" («enables, never grounds»). The edge belongs to the end-to-end canon of
    2026-11-25, written on 0.25.1. The rule has been in `extractor.md` since 0.8.0 (b926057: "a precondition or
    means that makes something possible → `enables`, never `grounds`"), and the extractor had followed the
    author's *grounds*.
  - The log was right: that session passed `iterations="none"`, so the claim reached only the report.
- **Decision: keep the check, drop the inference.** An error whose rule the contract states still gets no
  refinement, and 4.4 says to record that its rule is already stated. It also says not to claim that the edge was
  written before its rule, and the summary tells the user that such an edge is either older than its rule or its
  writer missed the rule, which the canon cannot tell apart.
- **Rejected alternatives:**
  - (a) *Record on each edge the plugin version that wrote it:* a new field on every edge and a canon schema
    change, which 0.11.7 already turned down for this check. The edges written so far would still carry none.
  - (b) *Date an edge by its `verdict_at`:* that is when grounding judged it, which can come long after the
    writing, and an unverified edge has none.
  - (c) *Have the session date a rule from the CHANGELOG:* the run copies only the contract, and a rule's wording
    changes across versions (0.8.0's "makes something possible" has since gained "or makes it work"), so the
    session would match versions by hand, with nothing to check it.
  - (d) *Say instead that the writer missed the rule:* as unproven as the old sentence, the other way round. In
    the field canon of 0.11.7 the edges did predate their rules.
- **Not changed:** the contract check of 0.11.7, `writers`, the log step and the annotators.
- **Live test** (on «Sí, pruébala», 2026-11-28; WSL, Claude Code 2.1.316, Opus 5.5, `--plugin-dir` on this
  branch, the read block on; $1.00, 94 s). The project was a fresh copy of the end-to-end project of 2026-11-25,
  as for 0.29.1. A dry copy showed first that the reconcile keeps every verdict (0 re-quarantined) and that the
  sheet holds the same 17 rows.
  - All three annotators labeled `span-present-provenance grounds authority-of-span-check` `wrong_type`, as in
    0.29.1. The report: "The current `extractor.md` already states this rule ("`grounds` and `enables` are not
    interchangeable"), so the contract needs no change for it. The graph doesn't record whether the edge was
    written before that rule existed or the extractor missed it."
  - Precision 0.94 (16 of 17), as in 0.29.1. α 0.645, against 1.000 then: pass B also labeled
    `falsification grounds trust` `wrong_type`, a row both passes of 0.29.1 had called borderline. The log's
    `iterations` read `1 (none)`.
  - Seen, not changed: the session read the contract through the shell, with one `grep`, as the session of
    0.29.1's live test did, although the command runs no shell (0.28.0) and declares only `Read` for files.
    Its first form, `cd <contract folder> && grep …`, was refused under the read block (a path computed at run
    time); a `grep` on the absolute path inside the project then ran. One permission denial, no other tool error.
- **Pinned in:** `tests/test_fix_eval_rule_already_stated.py`, 6 tests. Against main 4 fail. The other 2 guard
  the premise (no field of an edge dates its writing) and the field case's rule in the extractor, and pass by
  design. `tests/test_fix_eval_log_and_annotator.py` now pins the new sentence of 4.4 instead of the old one.

## `/kg-eval` searches its contract with the `Grep` tool or `Read`, never through the shell (2026-11-28)

- **What it answers:** the live test of 0.29.2 saw the session of `/kg-eval` search the contract through the
  shell, and the 0.29.2 entry recorded it as seen, not changed. After the 0.29.2 release the user asked for the
  fix («Prepara el arreglo del grep en kg-eval»). The engine's code does not change.
- **What happened:** step 4.4 says to read the current contract, which `sample` copies into the run's
  `contract/` folder (0.28.0, Decision 3). The command runs no shell, and its `allowed-tools` named `Read` only.
  - Claude Code 2.1.316 in WSL, where the live tests run, offers no `Grep` tool: its session's tool list has
    `Bash` and `Read`, and neither `Grep` nor `Glob`. It tells the session to grep through the shell instead.
  - In the live test of 0.29.1 the session ran one `grep` through the shell, on the folder's absolute path, and
    it ran. In the live test of 0.29.2 its first form was `cd <contract folder> && grep … extractor.md; grep …
    pack.yaml`, and Claude Code refused it under the read block: "grep names a path that is computed at run
    time, which cannot be checked against the read block". A `grep` on the absolute path then ran.
  - The 0.28.0 entry says what such a command costs in a person's session: a safety check the auto mode's
    classifier cannot answer, so Claude Code asks the person; in a `-p` run it is a denial.
  - Claude Code 2.1.332 on Windows has the `Grep` tool. The field run of `/kg-eval` on 2026-11-26 (0.28.0, the
    end-to-end project) searched the contract folder with it and read 25 lines of `extractor.md` with `Read`, with
    no shell. So the finding holds for a build without the tool, not for the user's Windows sessions.
- **Decision: the `Grep` tool where the session has one, `Read` where it has none, never the shell.** A bullet of
  4.4 says so, and the command's invariants say the contract is searched with `Grep` or `Read`. `allowed-tools`
  gains `Grep`. The annotators have had `Read`, `Grep` and `Write` since 0.11.7.
- **The first text, and its live test** (on «Sí, pruébala», 2026-11-28; WSL, Claude Code 2.1.316, Opus 5.5,
  `--plugin-dir` on this branch, the read block on; a fresh copy of the end-to-end project, as for 0.29.2; $1.16,
  97 s). The first text named the `Grep` tool with no condition: search with `Grep`, or read with `Read`.
  - The session asked for `Grep` and was told "No such tool available: Grep. Grep is not available in this
    session — search file contents with `grep` via the Bash tool instead". It then read `extractor.md` whole with
    `Read`. No Bash call, 0 permission denials, 1 tool error (that call).
  - So the text now names `Grep` only for a session that has one, and says never to use the shell, even where
    Claude Code says to grep through it.
  - The report kept the 0.29.2 wording on the `grounds` edge: "Either the edge is older than that rule or the
    extractor missed it; the graph can't say which." Precision 0.88 (15 of 17: the Stage-4 pass also labeled
    `compression grounds claim` `vague`), α 1.000.
  - Seen, not changed: the log's `iterations` read "No refinement made: precision 0.88 is above target, so no
    pass ran. Noted for later: …", 545 characters. The engine keeps `none` alone only for a text that begins with
    that word (0.28.1), and the command asks for just `none` when nothing was refined.
- **Live test 2, of the text with the condition** (on «Sí, pruébala otra vez», 2026-11-28; the same setup on a new
  copy; $1.18, 105 s).
  - The session asked for `Grep` again, was told again that the session has none, and read `pack.yaml` and
    `extractor.md` with `Read`. No Bash call, 0 permission denials, 1 tool error (that call).
  - So the condition does not stop the attempt: the session asks for the tool the text names before it learns
    that its session has none. The call costs one error message, and on a build with the tool, such as Windows,
    it is the right call. The text is kept.
  - The report: "So each of these edges either predates that rule or its writer missed it, and the graph doesn't
    record which." Precision 0.88 (15 of 17: the Stage-4 pass also labeled `falsification grounds trust`
    `wrong_type`), α 1.000, and the log's `iterations` read `1 (none)`.
- **Rejected alternatives:**
  - (a) *Return the rules an error touches from `kg_eval(step="score")`:* the engine would have to choose which
    rule an annotator's label points at, the judgment 4.4 leaves to the session.
  - (b) *Tell the session to read each file whole with `Read`:* `extractor.md` alone is 38 KB, and where the
    `Grep` tool exists a search for a relation's name finds its rule in a few lines, as on Windows.
  - (c) *Leave it:* on a build without `Grep`, the refused form asks the person first, which 0.28.0 took every
    shell step out of this command to avoid.
  - (d) *Name only `Read`, so a build without `Grep` makes no failed call:* on a build with the tool the session
    would read `extractor.md` whole where a search finds the rule in a few lines, and the failed call costs one
    error message.
- **Pinned in:** `tests/test_fix_eval_contract_without_shell.py`, 5 tests. Against main 3 fail. The other 2 guard
  what stays (no shell command written out in the command, the annotators' tools), and pass by design.

## `/kg-eval` keeps the reasons out of the log's `iterations` (2026-11-29)

- **What it answers:** the first live test of 0.29.3 saw the session write 545 characters into the entry's
  `iterations`, and the 0.29.3 entry recorded it as seen, not changed. After the 0.29.3 release the user asked for
  the fix («Prepara el arreglo de iterations en kg-eval»).
- **What happened:** `iterations` is the one thing in the entry that only the session knows: the refinements made
  in a development checkout, or recommended in an installed copy, or `none` (0.28.0, Decision 4). Since 0.28.1
  the engine records a text that begins with the word `none` as that word alone.
  - The session (a development checkout, one pass, precision 0.88 above target) passed "No refinement made:
    precision 0.88 is above target, so no pass ran. Noted for later: …". The rule for `none` does not catch the
    same meaning in other words, so the line kept all 545 characters.
  - The text held three things: the precision and the passes, which the entry states; a refinement the session
    found but no pass made (it said the extractor's own worked example emits the edge labeled `vague`); and an
    error whose rule the contract already states.
  - The last came from the command. Of such an error, step 4.4 said "Record that its rule is already stated,
    instead of the refinement", and "record" in this command means the log. The Windows field text that 0.28.1
    cut down to `none` carried such a note too ("breaks a rule the current extractor.md Leads mode already
    states").
  - The field run of 0.28.1, the live test of 0.29.2 and the second live test of 0.29.3 passed `none` alone.
- **Decision: say where each thing goes, and bound the line.**
  - 4.4 now says to tell the user that the rule is already stated, in the summary after the log, and that this
    never goes into `iterations`, which holds refinements alone.
  - The Record step says to name each refinement in a few words (its file, its rule, the writer it is for). The
    errors whose rule is already stated and, in a development checkout, a refinement found but not made go to the
    user. The summary names such a refinement.
  - The engine refuses an `iterations` text longer than 300 characters (`measure.ITERATIONS_LIMIT`), counted after
    the whitespace collapses and the rule for `none` applies: `ok: false` with `problems`, `limit` and `length`,
    and nothing appended. The session then passes a shorter text. Three refinements that name their file, rule
    and writer fit in about 225 characters; the two long texts seen so far ran to 496 and 545.
- **Live test** (on «Sí, pruébala», 2026-11-29; WSL, Claude Code 2.1.316, Opus 5.5, `--plugin-dir` on this branch,
  the read block on; a fresh copy of the end-to-end project, as for 0.29.3; $1.19, 90 s).
  - The case of the 0.29.3 text: a development checkout, one pass, precision 0.88 above target (15 of 17: the
    Stage-4 pass also labeled `falsification grounds trust` `wrong_type`), α 1.000.
  - The session passed `iterations="none"`, and the entry reads `1 (none)`. Its summary said that the rule both
    errors break is already stated, in `pack.yaml` and in `extractor.md`, so the contract needs no change for
    them, and that the numbers "are recorded in `.kg/PROGRESS.md`, with no refinements listed".
  - It read `pack.yaml` and `extractor.md` from the run's copy of the contract with `Read`, and this time did not
    ask for `Grep` first. No tool error, 0 permission denials.
  - The bound did not come up, since the text was one word. One run says little on its own: of the two live tests
    of 0.29.3, one wrote the long text and one passed `none`. The bound holds for the run that writes one, and
    `tests/test_fix_eval_iterations_bound.py` takes the 0.29.3 text through the refusal end to end.
- **Rejected alternatives:**
  - (a) *Record a text that begins "No refinement" as `none` too:* the same meaning comes in many words
    ("Nothing to refine", "No changes"), and a text that begins so may still recommend a refinement.
  - (b) *Cut the text at the bound:* the cut falls where it falls, and words the session wrote would be dropped
    without its seeing which.
  - (c) *Take the refinements as a list, or record `none` whenever a development checkout ran one pass:* the first
    changes the tool's surface for one line, and under the second a development checkout whose rebuild failed
    after a refinement would log `none` for a contract it changed.
  - (d) *Change only the text:* in a field run of 0.28.0 a session asked for just `none` still wrote its reasons
    after the word; the bound holds whatever the session reads.
- **Pinned in:** `tests/test_fix_eval_iterations_bound.py`, 9 tests, all of which fail against main.
  `tests/test_fix_eval_rule_already_stated.py` follows 4.4's new sentence.

## Two rules for the passage a grounder reads: the sentence that completes a span, and what an outside text reports (2026-11-29)

- **What it answers:** on 2026-11-29 the user asked what was still open, and I recommended the two grounder rules
  left open since phase 3 of the field test (2026-11-22, `prueba-burgess-n1`): gap 4 (grounders differ on a support
  span that runs into «In summary») and gap 3 (a source's role is per source, so related-work restatements count as
  primary), with protection 3 of the 0.24.6 design (section titles and a related-work rule). The 0.29.1 entry lists
  them as not done. The user answered «Sí, prepárala», then chose both directions: «Anclar el tramo» and «Nunca».
- **What was wrong:**
  - *A span cut short.* Two claims of the Copilot paper carried a finding alone as their span
    (`experts-more-productive-with-disabled-suggestions grounds on-demand-interaction-for-experts`, and its twin for
    novices). The next sentence completed the relation: «In summary, … whereas expert developers benefit from
    reactive, on-demand assistance…». Their grounder grounded them with the two sentences as `support_span`.
    Another grounder rejected `expert-frustration-from-automatic-suggestions grounds
    on-demand-interaction-for-experts`, from the paper's conclusion, `no-support`, noting that what the conclusion
    draws next «lies outside the span». The contract said a span must state the relation (step 1b), and nothing
    about the sentence next to it.
  - *Reports counted as the text's own.* Five grounded claims rested on the related-work sections of the two
    primary, level-1 papers, each passage only reporting a cited work: Peng et al. (2023), a preprint («completed a
    JavaScript-based task 55.8% faster…»), Ziegler et al. (2022a), Sun et al. (2023), BEACon-TD and CORE. The
    project required level 1, so a preprint's finding entered the graph as reviewed. The role is the user's label
    for a whole source, and nothing in the engine reads it. The 0.24.6 confirm paragraph already said that the
    passage a second grounder confirms must not be «a sentence the source reports someone else saying», calling
    that «the same rules as any support», but no rule for a first verdict said so. Two phase-3 rejections named a
    related-work report among their reasons, while five groundings rested on one.
- **Decision 1: the passage decides, not the cut** (the user's choice, «Anclar el tramo»).
  - When the span and the sentence right before or after it, in its paragraph, state the relation together, the
    grounder grounds the edge with that run as `support_span`, copied verbatim from `context`, and names the
    completing sentence in its note.
  - The engine already took a `support_span` on an edge that carries its span (0.22.0), recorded as a `support:`
    segment beside the span, so this is text.
  - A sentence that states another claim (in the field case, a design implication drawn from the finding)
    completes nothing. Only the adjacent sentence counts: joining passages further apart builds a claim the source
    does not make in one place.
- **Decision 2: a report supports and refutes nothing** (the user's choice, «Nunca»).
  - A source accredits what it was in a position to know (the principle `/kg-sources` states since 0.21.0). A
    passage of a registered outside text that attributes its finding to another work says that the work says so,
    whatever the text's level and role, and the finding's level is the cited work's.
  - The item is left unverified and recorded, `reported: <the cited work>`, never rejected: a rejection says that
    no source states the claim (0.22.0's reason for never rejecting a claim on its level), and the cited work does.
    `/kg-sources find` shows the note to its scouts as `looked_for`, and the scout now looks for that work first.
  - What the text asserts itself still counts: its results, a comparison or a trend it finds across the works it
    cites (what a review or a survey is for), and its own argument from a cited finding. The grounder asks who
    asserts the relation.
  - Section titles already reach the grounder on every excerpt (`title`), so protection 3 needed no engine change.
    They are a hint, not the test: the related-work subsections of the phase-3 Copilot paper («Impact on
    Productivity», «Interruptions») do not say so, since every heading of that copy is at one level.
  - The user's notes are not concerned: they are the text the graph is built from, and the rule is about what an
    outside text can vouch for.
  - The confirm paragraph, the confirmation of a held `failed`, and the adversarial grounder (its counter-edges
    and its attacks on ideas) now follow the one rule.
- **Decision 3: the engine takes the record** (mine, needed by Decision 2).
  - Through 0.29.4 `kg_record_unsupported` took an unverified edge with a span only when its support was not
    usable (0.22.0). An edge whose span lies in a usable copy had to get a verdict, so Decision 2 could not be
    followed.
  - `KGEngine._recordable` now also takes an edge whose span lies in a registered copy, built or not
    (`SourceSet.is_extra`), when the note begins `reported:` and names a work (`groundplan.reported_work`). The
    answer echoes what follows the mark as `reported`: the work, and whatever the grounder wrote after it.
  - The engine cannot tell a report from the text's own result, which stays the grounder's judgment. It holds the
    lane to where the rule applies, and the grounder must name the work.
  - A span in the notes never qualifies. An ordinary proposal has no span the engine can place, so it keeps its
    fate: with no other support, `rejected` `no-support`, the note naming the work. A `[diverge]` pin was
    recordable already.
- **Rejected alternatives:**
  - (a) *Judge the span alone* («Solo el span»): a span completed by its next sentence would be rejected, which is
    permanent negative memory of a claim the source states.
  - (b) *By role* («Según el rol»): a report would support in a source registered `secondary`. A level-1 survey
    reporting a preprint would still lend the preprint its level.
  - (c) *Always, the work named in the note* («Siempre»): reports keep counting as the text's own, and the level
    still passes from the citing text to the cited one.
  - (d) *A role per passage in the engine*: the engine cannot tell a report from the text's own result, and
    Decision 2 settles what a report may do without it.
  - (e) *Stop the extractor writing claims from related work*: such a claim may belong in the graph, waiting for
    its source; the grounder decides support, the extractor does not.
  - (f) *Let any `reported:` note record any item*: a proposal has no span the engine can place, so the note alone
    would let a grounder park any proposal out of the queue.
- **Live test** (on «Sí, pruébala», 2026-11-29; WSL, Claude Code 2.1.316, Opus 5.5, `--plugin-dir` on this branch,
  the read block on; $1.53, 178 s, 0 tool errors, 0 permission denials):
  - *The project:* a copy of `prueba-burgess-n1` with its `evidence/` as is (the three papers, their records and
    its policy: level 1 required, no notes), and 14 of its claims written again as unverified through `kg_write`,
    as an extractor writes them, with the outcome each should get declared before the run. One pass, two batches
    (12 and 2), no hub for the adversarial grounder.
  - *The span cut short:* the two «In summary» claims were grounded with the span and its next sentence as
    `support_span` (320 and 165 characters, `support_source` external). The conclusion's claim, whose next
    sentence is a design implication, and the editing claim, whose sentence goes on to another claim, were
    rejected, as declared.
  - *Reports:* Peng et al. (2023), Sun et al. (2023), CORE and ReAct (from the survey) were recorded through the
    new lane (`ok: true`, `reported` echoed), none rejected. Ziegler et al. (2022a) was rejected `wrong-relation`
    (a predictor is no proxy, 0.29.0), the alternative declared for it; its note says it is also a report.
  - *The texts' own:* both papers' own results and the survey's own argument (the benchmarks differ in scope)
    were grounded.
  - *Two outcomes not as declared, both grounded as the text's own argument.* The survey's «These findings
    justify caution about Verified», grounded with the sentence before it, which names the audit's findings: the
    survey offers a cited audit as its reason for a caution of its own, which the rule counts, so the declaration
    («reported») was mine, made without reading the passage. And BEACon-TD in the SonarQube paper's related work:
    «These results suggest that high-quality classification can serve as a foundation for prioritizing repair
    actions», read as the paper's own inference from the results it cites. The rule's letter allows it; the
    command listed it for the user to review, saying a stricter reading would count it as a report of
    Shivashankar et al. (2025). Left as the rule reads, a question for the user.
  - *Not exercised:* the adversarial grounder (no hub), a confirmation, and the scout's `reported:` line (no
    `/kg-sources find` run). The grounders wrote their reasons after the work (`reported: Sun et al. (2023). In
    its related-work section…`), so `reported` echoes the whole remainder; the docs say so.
- **Not done:** the five phase-3 groundings stay grounded. The rules apply to new verdicts, and no command judges
  a grounded claim of the extractor again (`--reexamine` covers nodes). Still open from the 0.29.1 list: a
  same-wave duplicate concept is never offered for a merge, and a passing TLS failure (`truststore`).
- **Pinned in:** `tests/test_fix_grounder_passage_rules.py`, 17 tests. Against main 12 fail, and 5 pass by
  design: the views and the 0.22.0 `support_span` the rules rely on, the notes' guard, which held before, and the
  made-up examples.

## Where a report ends in a passage about a cited method (2026-11-29)

- **What it answers:** after the 0.29.5 release, on 2026-11-29, the user asked what was still open, and on «Sí,
  lánzalo» I ran `/burgess:kg-ground` headless in `prueba-burgess-n1`: the first field pass under 0.29.5, 38
  unverified edges, 32 of them from the survey. It raised two questions about the 0.29.5 report rule. I recommended
  a middle line for both, and the user answered «Sí, prepárala».
- **What was wrong:**
  - *Grounders split on a cited method.* In that pass the grounder of batch 1 grounded the survey's descriptions of
    three cited methods (ReAct, least-to-most prompting, fill-in-the-middle objectives: «[66] cites the method, not
    a reported finding»), while the grounder of batch 2 recorded two more as reports (SWE-agent's structured action
    space, Reflexion: «the cited system's own design claim, which the survey relays»). The ReAct edge had been
    recorded as a report in the 0.29.5 live test. The rule speaks of a passage that «attributes a finding or a
    claim to another work», and gave no test for one that describes what a cited method is.
  - *An inference from a cited result read as the text's own.* The survey's «it demonstrates that self-report and
    completion time can diverge», said of METR's study, was grounded «per contract» as the survey's own argument,
    like BEACon-TD in the 0.29.5 live test («These results suggest that…»). The clause on the text's own argument
    («where it offers a cited finding as its reason for a claim of its own») was read as covering what a cited
    result shows.
  - The pass otherwise went as the rules say: 29 grounded, 3 rejected, 6 recorded `reported:`; $2.92, no tool
    error, no permission denied.
- **Decision 1: how a cited method is built is the text's own account** (the user's choice, the middle line I
  recommended). A passage that describes how another work's method is built and what its design lets it do states a
  design that the method's description is enough to check, and describing the methods it covers is what a survey
  or a background section is in a position to do. The item is judged by the usual rules (steps b to d).
- **Decision 2: that it works, or what a cited result shows, is a report.** A passage that says the method
  succeeded, improved, beat another, reduced an error or proved effective, or that draws from a cited result what
  it shows, suggests or demonstrates, states the other work's finding: the item waits, `reported: <work>`, as in
  0.29.5. The test is what one would have to read to check the item: how the method is built, or what the cited
  work measured. When one sentence holds both, an item that claims the design counts and one that claims the
  outcome waits.
- **Decision 3: the text's own stance still counts.** What the text decides, recommends, expects or treats with
  caution because of a cited result is its own argument; in the field, the survey's caution about a benchmark,
  drawn from an audit it cites, was grounded in both runs. What it says the cited result shows is not.
- The line holds wherever the 0.29.5 rule does: a first verdict (step d), a confirmation, the adversarial
  grounder's counter-edges and its attacks on ideas. The notes are not concerned. The engine can tell none of it,
  so the change is text only. The grounder and the command now name every item grounded on a passage that
  describes a cited method, with the method, so the user can check where the line was drawn.
- **Rejected alternatives:**
  - (a) *Leave the rule as it reads:* grounders keep splitting on one kind of passage, and an edge's fate depends
    on its batch.
  - (b) *The strict line:* everything a passage attributes to a cited work waits, its design included. A survey's
    descriptions of the methods it covers would all wait for the methods' own papers, though the description is
    enough to check a design.
  - (c) *Let the source's level or role decide:* rejected in 0.29.5, alternative (b), for the same reason.
  - (d) *Judge again what the field pass grounded:* no command judges a grounded claim of the extractor again.
- **What it changes for what was judged:** nothing moves. In n1, METR's inference (like BEACon-TD's in phase 3)
  stays grounded though this line would make it wait, and SWE-agent's action space and Reflexion stay recorded
  though, by my reading, this line grounds their descriptions. A recorded claim comes back when a source changes
  under it or a pass names it as its focus. By my reading the 0.29.5 live test's other reports keep waiting under
  this line: Sun et al. (2023) («significantly reducing … unhelpful completions») and CORE («ensures … semantic
  plausibility») state outcomes. Its ReAct edge, a design, would now be grounded.
- **Live test** (on «Sí, pruébala», 2026-11-29; WSL, Claude Code 2.1.316, Opus 5.5, `--plugin-dir` on this branch,
  the read block on; two independent passes, $1.56 and $1.23, 145 s each, 0 tool errors, 0 permission denials):
  - *The project:* two copies of `prueba-burgess-n1` as it stood after the field pass, its `evidence/` as is (the
    three papers, their records and its policy: level 1 required, no notes), and in each the same 14 of its
    claims written again as unverified through `kg_write`. I read each claim's passage before declaring its
    outcome, and marked four as gray cases. Each pass ran two batches (12 and 2) and found no hub.
  - *Cited methods' designs:* ReAct, least-to-most prompting and fill-in-the-middle objectives, which the field
    pass had grounded, and SWE-agent's action space and Reflexion, which it had recorded (the two gray cases I
    read as designs), were grounded in both passes. The notes name the line («Cited-method design», «not a
    measured gain»).
  - *What a cited result shows:* METR («it demonstrates that…»), BEACon-TD («These results suggest that…»),
    BaxBench («The benchmark demonstrates why…») and Peng et al. (2023) were recorded `reported:` in both passes
    («Under 0.29.6 that is a report»; «checking it needs the work's measurements»). So was Sun et al. (2023), the
    gray case I read as an outcome («significantly reducing…»).
  - *The texts' own:* the survey's caution about Verified, drawn from a cited audit (in one pass with the sentence
    before it as `support_span`), the survey's own argument and the SonarQube paper's own result were grounded in
    both passes.
  - *The one split:* CORE, «This dual-model architecture ensures not only syntactic compliance but also semantic
    plausibility». One pass grounded it as the design's account and listed it as its least certain grounding; the
    other recorded it as an outcome «checkable only from CORE's evaluation», as I had read it. The sentence mixes
    the two: the filter that drops suggestions failing the rules ensures compliance by construction, and
    plausibility is a result. The passes agreed on 13 of the 14 claims, and 27 of the 28 outcomes were as
    declared.
  - *The listing:* each pass named the claims grounded on a cited method's description, with the method, under
    their own heading.
  - *Not exercised:* the adversarial grounder (no hub) and a confirmation.
- **Not done:** the n1 edge `measured-system-performance confounded_by stochastic-inference`, grounded in the
  field pass though run-to-run noise is no bias by the pack's definition of `confounded_by`, stays grounded, for
  the same reason as (d). Still open: a same-wave duplicate concept is never offered for a merge, and a passing TLS
  failure (`truststore`).
- **Pinned in:** `tests/test_fix_grounder_cited_method_line.py`, 7 tests. Against main 6 fail, and 1 passes by
  design: the made-up examples.

## The reason a text gives for its own hypothesis grounds it (2026-11-29)

- **What it answers:** after the 0.29.6 release, on 2026-11-29, the user asked what was still open, and on «Sí,
  lánzalo» I ran `/burgess:kg-build --leads` and then `/burgess:kg-ground` headless in `prueba-burgess-n1`. The 8
  pending leads were written, and then 6 were grounded, 1 rejected and 1 recorded `reported:` ($2.45, no tool
  error, no permission denied). The rejection raised a question the relation table did not answer. I recommended a
  line, and the user answered «Sí, prepárala».
- **What was wrong:**
  - *One paper, two hypotheses, two verdicts.* The Copilot study gives a reason for each of its two hypotheses. An
    earlier pass grounded `automatic-suggestions-as-interruptions grounds
    expert-frustration-from-automatic-suggestions` (its introduction: «expert developers are likely to experience
    increased frustration and reduced productivity due to automatic suggestions since they may act as
    interruptions») as «a reason to expect it». This pass rejected the lead `frequent-help-requests-novices grounds
    automatic-suggestions-reduce-novice-frustration` (§2.2: «An automatic suggestion might reduce the active request
    for help to the AI assistant. We expect that being in the situation of constantly needing and requesting help
    might increase the frustration of developers») `no-support`: «An expectation offers no evidence or reason that
    the effect holds». Its grounder wrote: «This was the one close call: the passage is the authors' own reasoning,
    so it could be read as a "reason to think", but the contract says to reject when unsure». A third edge of the
    kind in n1 was grounded too: the survey's «a lower score on Pro is expected even without gaming because Pro
    was designed to be harder».
  - *Why.* Since 0.29.0 the table says «None of these states an effect: a hypothesis or an expectation», in its
    paragraph on `increases` and `decreases`, and step b rejects `no-support` an effect edge whose span only expects
    the effect. Nothing said what the reason given for a hypothesis states. The pack's comment gives `grounds` «HEAD
    = evidence/reason», and since 0.29.5 the text's own argument counts, «…which is why we expect the effect to fade
    in winter» included. The grounder read the effect rule as covering a `grounds` edge into the hypothesis, and
    settled its doubt with the invariant meant for a vague claim.
  - A rejection is permanent negative memory, examined again only when its own file changes (0.14.4), so the two
    verdicts would have stayed apart.
- **Decision 1: the reason grounds the hypothesis** (my recommendation; the user's «Sí, prepárala»). The reason a
  text gives for its own hypothesis is `grounds`, its TAIL the hypothesis as the text states it, judged by the usual
  rules (steps b to d): the span must give this reason for this hypothesis. No effect edge rests on it.
- **Decision 2: a hedge marks a hypothesis.** «might», «we expect», «we hypothesize» say the claim is put forward to
  be tested, which is no span «hedged into untestability» (step c). A vague hypothesis is still rejected `vague`.
- **Decision 3: a premise can be the reason.** A premise the text assumes, or takes from the works it cites, can be
  its reason: the edge says what the text argues, not that the premise holds. A claim that the premise holds, as a
  cited work found it, is still that work's (0.29.5).
- What stays: an effect edge on an expectation is `no-support` (0.29.0); what the text's results later show about
  its hypothesis is another claim, judged on its own passage; a hypothesis the text raises and then sets aside
  supports nothing. The line goes in the relation table the extractor, the grounder and the annotator share (the
  tests keep the three copies identical), so the extractor writes such a hypothesis as a claim node with its reason,
  and the annotator labels the edge by the same line. The grounder gets a section, pointers in steps b and c, its
  report and an invariant, and `/burgess:kg-ground` briefs it and lists the edges grounded this way, with their
  hypothesis. The adversarial grounder's contract is unchanged. The engine can tell none of it, so the change is
  text only. The examples are made up (a choir).
- **Rejected alternatives:**
  - (a) *Leave the table as it reads:* grounders keep splitting on the reason for a hypothesis, and a rejection
    keeps the split for good.
  - (b) *The strict line, where nothing hedged grounds anything:* it goes against the pack's «evidence/reason», the
    0.29.5 example and the earlier grounding, and the graph would lose a text's argument for every hypothesis it
    tests.
  - (c) *Let the hypothesis ground the effect:* an expectation states no effect (0.29.0). The effect is what the
    study sets out to test, and its results are the passage that states it.
- **What it changes for what was judged:** nothing moves. In n1 the rejected reason stays rejected and the grounded
  one stays grounded: a rejected claim of the extractor is examined again only when its file changes.
- **Live test** (on «Sí, pruébala», 2026-11-29; WSL, Claude Code 2.1.316, Opus 5.5, `--plugin-dir` on this branch,
  the read block on; two independent passes, $1.03 and $0.90, 118 s and 113 s, 0 tool errors, 0 permission
  denials):
  - *The project:* two copies of `prueba-burgess-n1` as it stood after the leads pass, its `evidence/` as is, and in
    each the same 9 claims written as unverified through `kg_write`, with their field provenance: 7 field claims,
    and 2 written on passages I read (an effect claim on the §2.2 expectation, and Ma et al. (2024)'s finding as a
    claim of its own). I read each passage before declaring its outcome. One batch of 9, no hub.
  - *Reasons for a hypothesis:* the reason for the novice hypothesis (rejected in the field pass), the reason for
    the expert theory and the survey's «a lower score on Pro is expected even without gaming because Pro was
    designed to be harder» were grounded in both passes. The notes name the line («the reason the paper gives for
    its own hypothesis H_N^1 (0.29.7)», «The hedge marks a hypothesis»).
  - *A cited premise:* the paper's «Stimuli perceived as invasive increase the developers' frustration since …
    Indeed, Ma et al. (2024) showed…» was grounded as its own argument in both, in one with the sentence before as
    `support_span`. Ma et al.'s finding, written as an effect claim of its own, was recorded `reported: Ma et al.
    (2024)` in both.
  - *What does not change:* the effect claim on the expectation («An automatic suggestion might reduce the active
    request for help») was rejected `no-support` in both. The claim from the reason to the bare concept
    `frustration` was rejected in both, `vague` in one and `no-support` in the other; neither passed a lead, since
    the edge into the hypothesis was in the batch. The paper's two own results were grounded in both.
  - The passes agreed on 9 of the 9 claims, and 18 of the 18 outcomes were as declared. Both summaries listed the
    claims grounded as a text's reason for its own hypothesis, with the hypothesis.
  - *Seen, not in the rule:* one pass's summary marked the cited-premise grounding as worth a second look and
    offered `/burgess:kg-ground --reexamine <its edge id>` to have it judged again. `--reexamine` queues rejected
    hypothesized nodes, and with a focus the grounded nodes a promotion grounded, never an edge, so that call
    judges nothing. Fixed in this release on «Sí, añádela»: `/burgess:kg-ground`'s summary now says never to offer
    `--reexamine` for a grounded edge, which is judged again only when its passage leaves its file (0.27.0), and to
    say of any grounding it lists for the user to check that its verdict stands. The line came after the run, so it
    was not checked live; the new tests hold the engine to it.
  - *Not exercised:* the adversarial grounder (no hub), a confirmation and a `terms` request.
- **Not done:** still open, a same-wave duplicate concept is never offered for a merge, and a passing TLS failure
  (`truststore`).
- **Pinned in:** `tests/test_fix_grounder_hypothesis_rationale.py`, 9 tests. Against main 7 fail, and 2 pass by
  design: the made-up examples, and the engine behaviour the `--reexamine` line states (with `--reexamine`, a focus
  naming a grounded edge queues nothing, and the edge comes back once its passage leaves its file).

## OpenReview's bot check is refused (2026-11-29)

- **What it answers:** after the field search of 2026-11-29 in the reviewed-papers project (`/burgess:kg-sources
  find 7`, on 0.29.7), I looked for a reviewed copy of Reflexion's paper that the engine could read. The NeurIPS
  proceedings site timed out from both machines, and the paper's OpenReview forum page redirected the engine to
  OpenReview's `/challenge` page. `evidence.blocked_page` did not flag that page, and `copy_from_bytes` refuses only
  an empty text, so a preview returned it with `ok: true`. The user asked for the fix («Sí, prepárala»).
- **What happened:**
  - The page is titled "Verifying your browser | OpenReview" and holds 179 characters: "Verifying your browser",
    "Complete the check below to continue to OpenReview", "Please complete the verification above." and "Have an
    OpenReview account? Sign in to skip this check."
  - `_CHALLENGE_TITLES` (0.23.1) is compared with the whole title, and this one ends in the site's name. Of
    `_CHALLENGE_PHRASES`, "checking your browser" comes nearest, and none of them was in the page.
  - The scouts of that search had not read OpenReview, so nothing was proposed or registered from it.
- **Decision:** `_CHALLENGE_PHRASES` gains "verifying your browser". The page is under `CHALLENGE_MAX_CHARS`, so the
  phrase rule refuses it in `kg_source_add` (by its address and as a saved file, at the preview, each with its
  hint) and in `kg_source_probe` (logged `fetch-blocked`, with the final address). Nothing else changes.
- **Live check** (2026-11-29, the paper's forum page, the engine's own `kg_source_add(preview=True)` and
  `kg_source_probe` on a throwaway project): with the installed 0.29.7, on Windows, the preview answered `ok: true`
  with 179 characters and the probe `ok: true` with no passage. With this branch, in WSL and with the Python of the
  Windows install, both answered `fetch-blocked` ("the page holds 179 characters and says 'verifying your
  browser'"), and nothing was written to `evidence/`.
- **Rejected alternatives:**
  - (a) *Compare the part of a title before « | » with `_CHALLENGE_TITLES`:* it would also catch a long check that
    carries a site's name, but it widens a rule that has neither missed nor misfired on a long page so far, and the
    phrase catches this one.
  - (b) *Refuse any HTML page under a few hundred characters:* a short page can be a real abstract or a short note.
  - (c) *Refuse a redirect to a path named `challenge`:* that is one site's address scheme, while the words come
    with the page whatever its address.
- **Not done:** still open, a same-wave duplicate concept is never offered for a merge, and a passing TLS failure
  (`truststore`).
- **Pinned in:** `tests/test_fix_openreview_bot_check.py`, 7 tests. Against main 4 fail, and 3 pass by design: the
  fixture reads as the field page did, a long page that only mentions the words is still read, and every title and
  phrase is in lower case (the page's title and text are lowered before they are compared, so an entry with a
  capital would never match).

## A second experiment run starts blind, and the graph arm keeps to its prompt (2026-11-30)

- **What it answers:** asked what to do next, the user approved the experiment's "another corpus" option on the
  level-1 field project (`/burgess:kg-experiment --judge`, on 0.29.8), then a replication on the same prompts, then
  this fix («Sí, prepárala»). Both runs are recorded in `EXPERIMENT.md` ("Another corpus"); two gaps came out of
  them.
- **What happened:**
  - Before the replication, `.kg/experiment/` still held run 1's `ideation_outputs.json` and its two drafts, the
    paths the evaluator writes on every run (`measure.outputs_path`). Claude Code's Write refuses to overwrite a
    file the agent has not read, so run 2's evaluator would have read run 1's answers, all five arms, before
    writing its own. `harness.evaluator_order` compares the files' times and contents, and a read changes neither.
    `experiment_start` did not clear the paths, and the command has had no shell since 0.28.0; the replication of
    2026-11-11 (run 8) escaped because its session deleted the files with Bash. I moved the three files, byte for
    byte equal to the `-<run>` copies `score` keeps, to a scratch folder before run 2, and its evaluator's first
    write created the control draft fresh.
  - In run 2 the evaluator reported that "a few graph-arm answers use grounded items that came back for a
    different prompt's query" (prompts 6 and 7). `agents/evaluator.md` told the rag pass "no other passage of the
    source" and gave the graph pass no matching rule, though both arms are sized to the same 2000-token budget per
    prompt. Its worked example showed three graph answers after a single `kg_context` call.
- **Decision:**
  - `experiment_start` clears the three paths first (`_set_aside_outputs`). A file byte for byte equal to an
    `ideation_outputs<suffix>-*.json` copy is removed; any other is renamed
    `ideation_outputs<suffix>.set-aside-<run>.json`; an `OSError` stops the run (`MeasureError`), since starting
    the evaluator beside the file would bring the leak back. The result and the run record carry `set_aside`
    (`file`, `removed`, `kept_as`), and the command's Step 0 says what it means and that the session must not
    touch those files.
  - `agents/evaluator.md`: each graph answer draws only on its own prompt's calls, that prompt's `kg_context`
    result and the `query_graph` calls made for it, never another prompt's items nor the probe's; looking up the
    failed edges to keep clear of them is not drawing on them. Stated in the table of conditions, the GRAPH pass,
    the worked example and the self-check.
- **Rejected alternatives:**
  - (a) *A per-run output path* (`ideation_outputs-<run>.json` written directly): no leftover could collide, but
    the score, the judge packets, the order check, the command, the evaluator's contract and their tests all name
    the fixed path, and clearing it at the start closes the leak in one function.
  - (b) *Delete the files at the start:* a run that never reached `score` has no other copy of its answers.
  - (c) *Have the order check look for a read:* the engine sees the evaluator's files, never its tool calls.
  - (d) *Have the engine check that each graph answer uses only its prompt's items:* an answer restates its items
    in the source's words, so the check would be a fuzzy text match of the kind the blind judge exists to avoid.
    The contract is where the evaluator learns the rule, as it learned the rag arm's.
- **Not done:** still open, a same-wave duplicate concept is never offered for a merge, and a passing TLS failure
  (`truststore`). The rag arm's BM25 can rank a bibliography entry first (prompt 12 of these runs); unchanged, since
  every run's rag passages come from the same rule and changing it would end the comparison with earlier runs.
- **Pinned in:** `tests/test_fix_experiment_repeat_run.py`, 7 tests, all failing against main: a scored run's files
  removed with their copies intact, an unscored run's renamed after the new run, a file changed after its score
  kept, a first run setting nothing aside and the run record keeping what a second one did, a file that cannot be
  moved stopping the run, the evaluator's rule in its four places, and the command's and the tool's `set_aside`.

## Sproutgraph's pin is retired, and I11 checks the Burgess commit that vendored it (2026-12-02)

- **What it answers:** on 2026-12-02 the I11 gate (`scripts/check_donors_clean.py`) failed with "Sproutgraph: donor
  directory missing". The checkout it looks for is no longer kept, and since Sproutgraph was unpublished in July it
  had been the only copy of the tree at `17c4066` ("Decision Rule D5 retired" and its 2026-07-31 amendment). Asked
  why Burgess needs that checkout, I answered that only this gate reads it; the user approved retiring the pin
  («Sí, prepáralo»).
- **What happened:**
  - Nothing else in Burgess reads a donor: the engine, the tests and CI never do, and the full suite passed with the
    checkout gone. CI does not run the gate; it runs before a commit, by hand or as a local pre-commit hook.
  - With no copy left, the pin can never resolve again, so the gate would fail on every commit for good while
    nothing about the fusion has changed: the failure the 2026-07-29 reachability rule was written to end. The
    commit of PR #177 (merged as `ff3b078`) was made with the gate failing, on the user's approval.
- **Decision:**
  - `scripts/donor_pins.json`: Sproutgraph's pin keeps its SHA, the identity of what was copied, and gains `retired`
    (the date) and `record`, the full SHA of `7bf43db` ("Sproutgraph parity under Burgess identity"), the Stage 1
    commit that vendored the tree at `17c4066` with `git archive`. Its `path` is dropped: no checkout is expected.
  - `check_donors_clean.py` checks a retired pin in Burgess's own history: `record` must be a commit of this
    repository, its message must name the pin's first seven characters, and it must be reachable from `HEAD`. A
    live pin (Cambrian) is checked as before. A shallow clone lacks the record and fails, as it lacked the donor
    checkouts before.
  - `ATTRIBUTION.md`, `CLAUDE.md`, `README.md` and `ARCHITECTURE.md` say so. The notes in `FUSION_PLAN.md`,
    `BASELINE.md` and `PLAN_STATE.md` get a dated amendment rather than a rewrite, as in July.
- **What is lost:** a diff of the vendored tree against the donor's own. The Stage 1 table of `ATTRIBUTION.md`
  ("identity strings only") can no longer be checked against Sproutgraph's tree; it rests on `7bf43db` and its
  message. The licence is unaffected: the MIT notice stays, and both projects have the same author.
- **Rejected alternatives:**
  - (a) *Retire I11 for both donors:* Cambrian's pin is still reachable in its public repository, so for it the
    gate still guards something real, for the price of keeping `../cambrian` beside Burgess.
  - (b) *Skip a retired pin without a check:* `7bf43db` is now the only copy of what was vendored, and a rewrite
    of Burgess's history that lost it would go unseen.
  - (c) *Vendor the donor's tree into Burgess (a bundle or an archive):* no copy is left to vendor.
  - (d) *Keep the pin live and the gate failing:* a gate that always fails stops being run, and then it would not
    catch a lost Cambrian pin either.
- **Pinned in:** `tests/test_fix_donor_gate_retired_pin.py`, 8 tests, 7 failing against main: a retired pin passing
  on its record with no checkout; failing with no record, with a record not in the repository, with one whose
  message does not name the pin, and with one off `HEAD`; a live and a retired pin passing together; and the real
  pins, whose record is checked on a full clone (a shallow one skips that part). The eighth, a live pin still
  needing its checkout, passes on main too: it pins what did not change.

## The graph-vs-rag study stops without a verdict (2026-12-02)

- **What it answers:** after run 4 (`EXPERIMENT.md`, "Run 4, on new prompts"), the user asked what was still open
  and then what I would do. I recommended stopping the study and writing down why, and the user approved («Sí,
  escríbelo»). I had advised stopping that morning too, since a new set of twelve prompts decides about one time in
  five; the user chose a new sample then, and run 4 drew it.
- **What the study found:** six judged runs since 0.13.0, five of them valid, all recorded in `EXPERIMENT.md`.
  - **Graph vs no context, decided in every valid run:** graph ranked above control in 11 and 12 of 12 prompts on
    the notes (runs 6 and 8), and in 11, 10 and 12 on the level-1 project (runs 1–3).
  - **Graph vs rag, no verdict:** on the notes rag ranked above graph in 9 of 12 prompts, twice. On the level-1
    project graph ranked above rag in 9, 8 and 8 of 12, three runs on one set of twelve prompts, so one sample.
    Run 4's new set was not measured: its judge failed V3.
  - The lexical reading gave no verdict on either corpus.
- **Why stop:**
  - **Power.** A pair is decided by a one-sided sign test at 5 % (`harness.sign_test_needed`), which on 12 prompts
    means 10 wins. At the level-1 project's rate (8 or 9 of 12, 25 of 36 over runs 1–3), a new set of twelve
    reaches 10 between 18 % and 24 % of the time, and 39 % even at run 1's 9 of 12. A sample with an 80 % chance of
    a verdict needs 42 prompts at 25 of 36, 58 at 8 of 12 and 158 at 0.6: four or five runs of twelve if the rate
    holds, fourteen if it is 0.6, at about $8 a run.
  - **The controls, on one kind of prompt.** `judge.check_controls` asks a positive control for two or more of the
    source's figures or names, from at least two documents. A prompt about one paper's own method then needs a
    second document's fact that may not bear on it. In run 4 the controls of four of the five such prompts scored
    3, on three of them for the fact from the second document, and V3 failed. Any new set with such prompts would
    meet the rule again, and changing it changes the declared method, so it is done before a run.
  - **One corpus at a time.** The two corpora read opposite ways, and they differ at once in language, kind of
    text, graph and prompts. A verdict on the level-1 project would hold for that project alone.
  - **Nothing waits on it.** No document claims that the graph answers better than rag, and no default or rule of
    the plugin depends on the answer.
- **Decision:**
  - The study stops here, with no verdict on graph vs rag, and no further run is planned.
  - `/burgess:kg-experiment` and its method stay as shipped: the arms, the judge, the controls' rules, the checks
    and the thresholds. A run a user makes stays comparable with every run in `EXPERIMENT.md`.
  - A study that reopens the question declares before its first run:
    - its sample size, and whether and how runs pool (42 to 58 prompts at the rate seen so far);
    - a positive-control rule for a prompt about one document's own method;
    - how answer length is held equal or measured (in run 4 graph's answers averaged 94 words, rag's 79);
    - its corpus.
- **Rejected alternatives:**
  - (a) *Another twelve new prompts on the level-1 project:* what run 4 was. At the rate seen it decides about one
    time in five, and its one-paper prompts meet the same control rule.
  - (b) *Change the control rule, then run twelve more:* the rule has to change before a judged run on such
    prompts, but alone it leaves the power where it is.
  - (c) *A declared sample of 42 to 58 prompts now:* the one design that could decide at the rate seen, for about
    $30–40, and for one corpus. Kept as the way to reopen the question.
  - (d) *Pool runs 1–4:* runs 1–3 measured one set of prompts three times, run 4's judge failed, and no pooling was
    declared.
  - (e) *A judge that searches the whole source before it scores novelty (a 2026-11-11 option), or a third
    corpus:* each is a new study, with the same power problem.
- **Not done:** the control rule and the rag arm's retrieval are unchanged. Still open elsewhere: a same-wave
  duplicate concept is never offered for a merge, and a passing TLS failure (`truststore`).
- **Pinned in:** nothing. No code, test or default changes.

## One concept two extractors of a wave wrote under two ids is offered for a merge (2026-12-02)

- **What it answers:** the open item «a same-wave duplicate concept is never offered for a merge», a minor finding of
  the end-to-end run of 2026-11-25 (*Three findings of an end-to-end run*, above), seen again on 2026-11-26 and listed
  under «Not done» from 2026-11-28 on. The user asked for it on 2026-12-02 («Sí, prepáralo»).
- **What happened:**
  - Under `/burgess:kg-build` the extractors of a wave each read their section with `kg_section` before any of them
    writes, so `known_nodes` (0.6.0) never shows an extractor what another of its wave wrote. kg-build.md said so,
    adding that «a later `kg_merge` joins what slips through», but nothing offered that merge: not the build's
    report, and not `/burgess:kg-ground`, whose merge checkpoint waits for a grounder to name a pair.
  - Both end-to-end runs wrote the demo's span-present concept twice, as `span-present` («Span-present», from §2)
    and `span-present-provenance` («Span-present provenance», from §6), both `primitive`, two and three seconds
    apart. On 2026-11-26 the second reading of `/burgess:kg-perturb` then wrote a duplicate of `span-present grounds
    claim` under the second id.
  - The rule below, run over copies of the four field canons (861 nodes), finds 24 pairs. 15 were written by one
    write (the cliché nodes of one materialization, same second), which the engine never pairs. Two writes a few
    seconds apart wrote three: the span-present pair in both end-to-end canons, and `recuperacion` («Recuperación
    (híbrida + reranking)») and `recuperacion-hibrida` («Recuperación híbrida»), both `operation`, two seconds apart
    in the build of 2026-11-07. The other six were written hours or days apart, by builds whose later extractor
    could see the earlier node.
- **Decision:**
  - `kg_section` keeps the canon's node ids as it serves a section, leads reads included: in memory, per file and
    section digest, the last read of a section winning (`_seen_at_read`, `_note_seen`).
  - A text-claim `kg_write` that quotes a section served that way pairs each node it creates with each node another
    write added after the read (`_note_twins`), when `buildplan.twin_names` holds and a merge could join their types
    (`_types_mergeable`, now `kg_merge`'s own check too: the same type, or an untyped placeholder on either side).
    `twin_names`: a name of each node, its id's words or its label's, holds the same content words, singular or
    plural and accents ignored, but for at most one more word in the longer name, and a one-word name matches only
    a one-word name. A node the write itself names is never paired: one extractor that writes both names means two
    concepts. The comparison never fails a write.
  - Every plan that comes out `ok` carries `planned_at`. A plan given the build's first as `since` lists
    `possible_duplicates`: the pairs found since then whose nodes are still in the canon, apart, of types a merge
    accepts, each node with its label, type, the start of its body and its edge count. Without `since` it lists
    none, so a pair the user kept apart is never offered again by a later build.
  - `/burgess:kg-build` keeps the first `planned_at`, passes it on every probe and on one after the last wave, shows
    the pairs in its report, asks which to merge with the reply to type («Fusiona 1 y 3», «Ninguna»), stops until
    the user answers, and calls `kg_merge(second, first)` for the pairs named only. `kg_merge` joins its allowed
    tools. Leads mode does the same. The extractor's contract is unchanged.
- **Live check** (2026-12-02, WSL, Claude Code 2.1.316, Opus 5.5, this branch as `--plugin-dir`, a throwaway project
  holding a copy of the end-to-end notes, 7 sections): a headless `/burgess:kg-build` ran two waves, 6 and 1. Its
  first wave's §2 and §6 extractors wrote `span-present` and `span-present-provenance` once more, as both earlier
  runs had. The orchestrator kept the first `planned_at` and passed it as `since` on the plan after the last wave,
  which listed that pair alone. Its report showed both nodes (labels, types, bodies, one edge each), said the engine
  had matched names only, and ended with the replies to type. Resumed with «Fusiona 1», it called
  `kg_merge(span-present-provenance, span-present)`: one edge rewritten, 26 nodes and 15 edges left. $1.33 for the
  build and $0.07 for the merge, no permission denial. It skipped the optional probe between the two waves.
- **Rejected alternatives:**
  - (a) *Tell the extractor at its `kg_write` and let it act:* it cannot merge (it has no such tool, and a merge is
    the user's), a re-send under the other id leaves its own node and edges behind, and a pair would reach the user
    only if every extractor carried a new field into its report.
  - (b) *Compare all the nodes a build created, by name alone:* that re-asks pairs a later extractor saw in
    `known_nodes` and kept apart on purpose («when in doubt, create a new node»), and creation times cannot tell
    one write from two in the same second (the 15 cliché pairs above).
  - (c) *The looser rule `related_nodes` uses, half a name's words:* it matches 3,660 pairs of one type in the notes
    project's 597 nodes and 24 in the reviewed-papers project's 194, mostly claims that differ in the one word that
    matters there (expert and novice, higher and lower).
  - (d) *Run a wave's extractors one after another, or a second extraction pass after the last wave:* the first
    gives up the parallel waves, the second pays an extractor per section for a pair the engine can match.
  - (e) *A ledger of the pairs beside the canon:* a pair would outlive a restart of the engine, but a pair the user
    answered would need its answer recorded too. In memory, a restart loses only the offer, and the two nodes stay
    as they were before 0.30.0.
- **Not done:** still open, a passing TLS failure (`truststore`). The rule finds neither one concept under two
  unrelated names nor a pair from two builds; `/burgess:kg-ground`'s merge checkpoint still covers what a grounder
  notices.
- **Pinned in:** `tests/test_fix_same_wave_twins.py`, 33 tests (against main 31 fail, and 2 pass by design: a plan
  without `since` lists nothing, and the extractor's contract is unchanged), and `tests/test_kg_build_plan.py` (the
  command's allowed tools).


## A grounded claim is judged again on request (2026-12-02)

- **What it answers:** the design question «no command judges a grounded claim of the extractor again», under «Not
  done» since 0.29.5 (the five phase-3 groundings) and 0.29.6 (its alternative (d), and the reviewed-papers
  project's `confounded_by` edge). The user asked for it on 2026-12-02 («Sí, prepárala»), after it was recommended as
  the first of the open items: the only one that bears on whether what the graph calls grounded is.
- **What happened:**
  - A verdict is given under the contract of its day, and the contract keeps changing: 0.29.0 added relations for an
    effect, since 0.29.5 a passage that reports another work's finding supports nothing, and since 0.29.6 what a
    cited result shows is a report. Each of those entries said its rules apply to new verdicts only, because nothing
    judged a grounded claim again: `--reexamine` queues nodes (0.20.2, 0.24.7), and a grounded claim came back only
    when its passage left its file (0.27.0).
  - In the reviewed-papers field project seven groundings were known to rest on rules since replaced. Six would wait
    for a source today: five claims grounded on related-work passages that only report the works they cite, and one
    inference about what a cited result shows. The seventh is a `confounded_by` edge whose relation, by the pack's
    definition, is wrong; its sibling, on the same node and relation, was rejected `wrong-relation` on 2026-11-30,
    so one node carries opposite verdicts for one relation.
  - Six of the seven could not be put right even by hand. Today's rules leave such a claim waiting for a source, and
    the one verdict on offer for a grounded edge that no longer stands was `rejected`, permanent negative memory for
    a claim no source contradicts. The withdrawal of a grounding (0.24.7) took nodes only.
  - On 2026-11-09 the user had the notes project's 142 oldest groundings judged again by hand, under 0.10.2: a sample
    of 20 changed 5, and 20 of the 142 changed in all.
- **Decision:**
  - `kg_rejudge`, a new tool (the 48th), records a request for each claim named by edge id, or for every claim
    grounded before a date (`before`, against `verdict_at`). More than `limit` of those (20, the size of the user's
    sample of 2026-11-09, unless given; `all` for every one) are sampled by a hash of the date and the id, so the same
    date draws the same sample, and `candidates` counts them all. A claim qualifies when it is grounded, has a span
    of its own, was grounded by an agent and not by a person, its passage is still in its file (one whose passage
    left is judged as such already), and no verdict on it is held. Each request is a `rejudge` record in the
    grounder-request ledger, with the grounding audit log's and the unsupported ledger's sizes, so any verdict after
    it answers it (`_open_rejudges`), and a pass that did not finish leaves it for the next one.
  - `kg_ground_plan` queues each open request after everything new, marked `rejudge` (`queue.rejudge`).
    `kg_ground_item` gives `rejudge` (when the claim was grounded and when it was asked for, and the rule) and leaves
    out the claim's notes, which hold the reasons of its earlier verdict and would anchor its grounder; it refuses
    `terms` for it, since the claim is judged on its own span.
  - `kg_ground` (`_rejudge_gate`): `grounded` re-confirms it, keeping its state, its time and its lead (0.10.2).
    `rejected`, and `unverified` on an edge (the withdrawal of its grounding, `_withdraw_edge`), are held for a
    second grounder, as a refutation of a pin is (0.25.0): each overturns a verdict another grounder gave. The
    withdrawal is accepted only where today's rules leave the claim waiting, the lanes `kg_record_unsupported`
    records (`_recordable`: a report of another work in a registered outside text, a note `reported: <the work>`, or
    support only in sources the project does not accept), else `withdraw-not-waiting`; on an edge under no request,
    `withdraw-not-allowed`. The second grounder's same verdict applies it, and its `grounded` declines it. When one
    rejects and the other withdraws, the withdrawal applies: both found that the grounding does not stand, and of
    the two only a withdrawal is undone by a new source. A withdrawn claim is unverified with no verdict on it, keeps
    its provenance and its earlier notes as history, is audited (`grounded` → `unverified`, which the reconciler
    accepts as it does the 0.24.7 path), and is recorded unsupported, so it waits for a source and
    `/burgess:kg-sources find` lists it. Every outcome adds a `judged again on request (0.31.0)` segment to the notes.
  - `/burgess:kg-ground --rejudge <edge ids>`, or `--rejudge before=<YYYY-MM-DD> [all]`, calls `kg_rejudge`, tells
    the user what it took and why it skipped the rest, and runs the pass; the report lists every claim judged again
    with what became of it. The report's line on groundings to check (0.29.7) now adds that `--rejudge <its id>` has
    one judged again. The grounder's contract has a section for the claim and one for the second grounder's
    `confirm` with `rejudge: true`.
- **Rejected alternatives:**
  - (a) *Judge again by hand, as on 2026-11-09:* a grounder given the ids can re-confirm or reject, but six of the
    seven known cases need the claim to wait, which no verdict gave an edge, and the reasons of the earlier verdict,
    in the notes its view showed, would anchor the grounder.
  - (b) *Judge every grounding again after each contract release:* a grounder per twelve grounded claims on every
    release, most of them re-confirmed. The user decides when the rules moved enough to look, and a sample says how
    far to go.
  - (c) *Reject instead of withdrawing:* a rejection says no source states the claim and bars it unless its own file
    changes (0.14.4). A claim that waits for the work it reports is not that.
  - (d) *Apply the first grounder's verdict at once:* one grounder's reading would undo another's. Grounders split on
    the same passage in the field (0.29.5, 0.29.6), and a rejection is permanent. The second grounder costs one
    launch per overturned verdict.
  - (e) *Show the earlier verdict's notes:* the anchoring 0.24.6 keeps from a confirming grounder.
  - (f) *Judge rejected claims again too:* a rejection is negative memory, judged again only when its own file
    changes (0.14.4) or a new source bears on it (0.22.4). Making it revisable on request is a separate decision; a
    rejected claim is skipped (`not-grounded`).
  - (g) *Let `--reexamine` take edges:* its focus keeps items by node words, so it would queue every grounded claim
    of a node. A re-judge names claims, or a date.
- **Live check** (2026-12-02, WSL, Claude Code 2.1.316, Opus 5.5, this branch as `--plugin-dir`, a throwaway copy of
  the reviewed-papers project, auto mode, Write and Edit refused): a headless `/burgess:kg-ground --rejudge` over
  nine grounded claims, with what each should become declared before the run: the six known to rest on replaced
  rules, the `confounded_by` edge, and two of the survey's own arguments as controls. `kg_rejudge` took all nine.
  One grounder judged them: four grounded again at once, five held. The next probe listed the five marked
  `confirm`, and a new grounder confirmed all five.
  - Four groundings withdrawn as reports (Peng et al., Sun et al., BEACon-TD, METR), each recorded `reported:` and
    listed by `kg_source_find`, as declared.
  - One rejected `wrong-relation`: a passage giving acceptance rate as «a significant predictor» of perceived
    productivity states no proxy (`approximates`). It was declared a withdrawal: the passage does report a cited
    work, but it states no `approximates` edge whoever wrote it.
  - CORE grounded again, as the paper's account of how a cited method is built, and the `confounded_by` edge
    grounded again on the survey's own sentence (service updates and undisclosed settings among the causes it
    names), both declared gray. By my reading the second is still a wrong relation; it stands, and its sibling on
    the same node stays rejected.
  - Both controls grounded again. Re-confirmations kept their `verdict_at`; no request or hold was left open.
  - $1.64, 155 s, 12 turns, no permission denial. Two lines of the command were fixed after it: Stage 0 passed the
    `--rejudge` line to `kg_context` as its query, and the report called the waiting count «pinned ideas» though it
    counts claims too.
- **Not done:** still open, a passing TLS failure (`truststore`). Not judged again this way: a rejected or refuted
  claim (alternative (f)), a person's verdict, a promotion grounded on an unchecked citation (it has no span), and
  nodes, whose promotions `--reexamine` already covers (0.24.7).
- **Pinned in:** `tests/test_feat_rejudge.py`, 23 tests (against main all 23 fail); updated pins in
  `tests/test_feat_withdraw_support.py` (an edge's withdrawal), `tests/test_fix_grounder_hypothesis_rationale.py` (the
  report's line), `tests/test_kg_ground_plan.py` (the queue's counts, the focus after `--rejudge`),
  `tests/test_fix_ground_unsupported_pins.py` (what waits), `tests/fusion/test_diverge_surface.py` and
  `tests/test_fix_eval_iterations_and_tool_count.py` (48 tools).

## The grounders read an attack as the annotators do: it does not have to refute (2026-12-02)

- **What it answers:** the first field use of `--rejudge before=` (0.31.0), on the notes project on 2026-12-02: 20
  of its 198 groundings, sampled, judged again under today's rules. 19 stood. One counter-edge drawn from a caveat
  was rejected, and the second grounder confirmed the rejection on a reading of `attacked_by` that 0.29.1 had
  ruled out for the annotators. The user asked for the rule the same day («Sí, prepárala»).
- **What happened:**
  - 0.29.1 (Decision 2) settled what `attacked_by` asserts for the annotators who measure the extractor: it holds
    when the span sets a more specific case, condition or claim against the HEAD, a caveat that limits it among
    them, even though the HEAD still holds elsewhere. The grounders had grounded such counter-edges in both
    end-to-end runs, and the adversarial grounder's contract lets a counter-edge challenge a claim without
    refuting it (Step 2d). That entry left the shared block alone, «so the extractor and the grounders read
    exactly what they read before»: the grounders' contract kept the table alone, whose worked example says that a
    more specific claim «defeats» a vaguer one.
  - The rejected counter-edge set an LLM judge against held-out scenarios, on the caveat that ends one company's
    bullet («…, pero el juez reintroduce un punto débil medido»). An adversarial pass had written it on
    2026-11-08; it was grounded that day and confirmed by the hand re-judge of 2026-11-09. Now the first grounder
    rejected it `wrong-node`: the bullet names that company's scenarios, narrower than the node. The second
    confirmed the rejection as `wrong-relation`: the span «does not say the LLM judge is a stronger or more
    specific claim that defeats holdout scenarios … as a concept, which is what attacked_by asserts».
  - The engine kept the first grounder's lead, as it does when the second names none (0.31.0), and the first
    grounder's reason stays in the grounder-request ledger's hold record.
  - A rejection is permanent, and no command judges a rejected claim again (0.31.0, alternative (f)).
- **Decision:** the grounders' contract holds the annotators' rule, after the shared table and in the same words
  where the two contracts share their vocabulary. `attacked_by` holds when the span sets a more specific case,
  condition or claim against the HEAD, and a limit the source states is such an attack, the case its TAIL, even
  though the HEAD still holds elsewhere. A grounder grounds such an edge: whether the TAIL defeats or refutes the
  HEAD is not what `attacked_by` asserts, and never a reason to reject it. It is `wrong-relation` when the span
  relates the two another way (the TAIL supports the HEAD, explains it, or is a part of it), and each end must
  still be the concept its span names. The example is the annotators' made-up lawn.
- **Rejected alternatives:**
  - (a) *Put the rule in the shared relation-roles block:* it would change what the extractor reads, and so what it
    writes. Whether the extractor misses attacks is another question, which no run has measured. The rule judges,
    so it goes where the judges read it.
  - (b) *Settle the field case by example* (a part of the HEAD that the span sets against it is an attack): the
    example would be the field case itself, which primes its verdict (0.18.1), and the grounders' words would drift
    from the annotators' again.
  - (c) *Judge the field case again:* a rejected claim is negative memory (0.31.0, alternative (f)), and this rule
    does not change that.
  - (d) *Change the adversarial grounder's wording* («more-specific defeats vaguer»): it names the weapon an
    attacker looks for, and its Step 2d keeps a challenge that refutes nothing.
- **Live check** (2026-12-02, WSL, Claude Code 2.1.316, Opus 5.5, this branch as `--plugin-dir`, two throwaway
  copies of the notes project as it stood before the field pass, auto mode, Write and Edit refused): two
  independent headless passes of `/burgess:kg-ground --rejudge` over seven grounded counter-edges, with two new
  edges written into each copy as an extractor would. What each of the nine should become was declared before the
  run.
  - The field case was grounded in both passes: in one at once; in the other its first grounder rejected it
    `wrong-node` again (the bullet names one company's scenarios), and the second grounder declined the hold,
    reading the «pero» as a limit set against the mechanism and the judge as no part of the concept. No grounder
    rejected it for not defeating the claim. Both outcomes lie in the declared range (grounded, or rejected
    `wrong-node`).
  - Six counter-edges built on limits the notes state were grounded again in both passes: «pero no otros
    atajos», «En contra:», «Se matiza … pero», a «Cómo falla» heading, «Se reconocen tres límites», and an
    unpublished measure that the next sentence sets against its company. The last was declared gray; both passes
    grounded it on its span and that sentence (0.29.5).
  - The two new edges, written as attacks, were rejected `wrong-relation` in both passes, each with the edge its
    passage does state as the lead: a figure the source gives as a claim's main support (`grounds`), and a threat
    the passage says the mechanism resolves before its «pero» (`defends_against`). A «pero» in the passage did not
    make either an attack.
  - The passes agreed on all nine claims, and all eighteen outcomes were as declared. $1.58 and $1.20, about two
    and a half minutes each, no permission denial, no tool error.
- **Not done:** the field case stays rejected, though both live passes grounded it under this rule: a rejected
  claim is not judged again (0.31.0, alternative (f)), and its first grounder's lead stays pending for
  `/burgess:kg-build --leads`. The extractor's contract and the adversarial grounder's are unchanged. Still open:
  a passing TLS failure (`truststore`).
- **Pinned in:** `tests/test_fix_grounder_attack_rule.py`, 5 tests. Against main 4 fail; the fifth, which keeps the
  rule out of the shared block and out of the extractor's contract, holds on main by design.

## A rejected claim is judged again on request (2026-12-02)

- **What it answers:** 0.31.0's alternative (f), «judge rejected claims again too», which that entry left as «a
  separate decision» and 0.31.1 left under «Not done» with its field case. Asked what was open, the user was told it
  was the one open item with new evidence, and chose it on 2026-12-02 («Sí, prepáralo») on the terms 0.31.0 set:
  claims named by id, their notes hidden, a change held for a second grounder, refuted claims left out.
- **What happened:**
  - A rejection is given under the contract of its day, as a grounding is, and two rules have since changed what
    some rejections should have been: since 0.29.7 the reason a text gives for its own hypothesis grounds it, and
    since 0.31.1 a limit the source sets against a claim is an attack, whether or not it refutes it. Each of those
    entries said its rule applies to new verdicts, and a rejection came back only when its own file changed (0.14.4)
    or a new source bore on it (0.22.4).
  - Two field rejections are known to rest on a rule since replaced. In the reviewed-papers project, a `grounds`
    edge from the reason a paper gives for its hypothesis about novices was rejected `no-support` on 2026-11-29,
    before 0.29.7 was released that evening («the span is wholly hedged»). In the notes project, a counter-edge drawn
    from a caveat was rejected on 2026-12-02 by the first sampled `--rejudge` (0.31.1's field case), and both live
    passes of 0.31.1 grounded it on copies of that project. Neither file has changed and no new source bears on
    either, so both stood.
  - A rejection was already revisable: `--reexamine` has judged rejected hypothesized nodes again on request since
    0.20.2, and a rejected claim a source changed under has been grounded at once since 0.22.4. What a rejected edge
    lacked was a path the user could name.
  - The way back from a rejection to waiting is guarded: `_restore_erased_negative` restores any `rejected` or
    `failed` claim it finds reset to `unverified`, audited or not (§1.7, review-r11), and the `kgcanon` merge keeps
    a failure state over a live one.
- **Decision:**
  - `kg_rejudge` takes a rejected claim named by id, never by a date. It qualifies on the terms a grounded claim meets
    (a span of its own, an agent's verdict, its passage in its file, nothing held) and two more, since only a
    grounding overturns a rejection: both ends live (`end-not-live`: a claim into a node judged not to stand stays
    with it, as a proposal does since 0.17.1), and its span in a source the project accepts (`support-not-usable`).
    A refuted claim is not taken (`refuted`). The reason `not-grounded` is split: an unverified claim is
    `no-verdict`, an obsolete one `obsolete`.
  - The request records the state it was made in (`state`), and `_open_rejudges` keeps it open only while the claim
    stays in that state; a 0.31.0 request names none and was made for a grounded claim.
  - `kg_ground_plan` queues it marked `rejudge`, after everything new, and a grounding held on it marked `confirm`;
    with no usable source both are left out and counted in `blocked`. `kg_ground_item` gives `rejudge` with `was:
    "rejected"` and `rejected_at`, and leaves out the notes, which hold the rejection's reasons and its lead.
  - `kg_ground` (`_rejudge_rejected_gate`): `rejected` re-confirms it, keeping its state and its time (0.10.2), with
    the re-judge's own lead: a lead given replaces the old one, and none withdraws it (`lead: none`). `grounded` is
    held for a second grounder (`_hold_rejudge`; the hold records `state: "rejected"`). The second grounder's
    `grounded` applies it: a new verdict time, the old lead withdrawn as on any change of state (0.11.1), audited
    `rejected` → `grounded`, which the reconciler accepts as any verdict. Its `rejected` declines it. `unverified` is
    refused on such a claim (`withdraw-not-allowed`): a rejection is never lifted. Each outcome adds a `judged again
    on request (0.32.0)` segment to the notes.
  - The command's `--rejudge` takes rejected ids, its report lists each rejected claim judged again apart, and of a
    rejection the report lists for the user to check it says that `--rejudge <its id>` judges it again. The
    grounder's contract has a section for the claim and a `confirm` bullet for its held grounding, neither naming a
    field claim (0.18.1).
- **Rejected alternatives:**
  - (a) *Take rejected claims by date too:* a sample by date would put negative memory in doubt in bulk, with
    nothing to say which rejection a rule change bears on. The user names the ones to look at; a date still samples
    groundings only.
  - (b) *Lift a rejection to unverified when today's rules leave the claim waiting for a source,* as 0.31.0 withdraws
    a grounding: it would erase negative memory, which §1.7 forbids and the reconciler restores. Changing that guard
    is a change to the rule itself, and neither field case is such a claim. A rejected claim whose only statement is
    a report of another work is rejected again, with a note that says so.
  - (c) *Apply the first grounder's grounding at once,* as a re-examination does (0.22.4): a re-examination brings new
    text, a re-judge only a new reading, and grounders split on the same passage (0.29.5, 0.29.6, and the notes
    project's counter-edge on 2026-12-02). One reading would undo another's.
  - (d) *Keep the old lead on a re-confirmation,* as 0.10.2 keeps it: the re-judge's grounder never saw it, since the
    notes are hidden, so the old lead would stand for a reading the re-judge did not make. On 2026-12-02 the notes
    project's counter-edge kept a first grounder's lead after the second found that no relation fits; a rejection
    judged again now carries its own grounder's lead or none.
  - (e) *Take a claim into a node judged not to stand, or one whose passage lies only in unusable sources:* neither
    can be grounded, so a grounder would be sent to give the one verdict the claim already has. The request is
    refused at once, with the reason.
  - (f) *Judge refuted claims again too:* a refutation rests on a counter-edge's span, judged by an adversarial
    grounder (for a pin, confirmed by a second, 0.25.0). Judging the claim alone does not reach it; the counter-edge
    is a grounded claim, which `--rejudge <its id>` judges again.
- **Live check** (2026-12-02, WSL, Claude Code 2.1.316, Opus 5.5, this branch as `--plugin-dir`, throwaway copies
  of both field projects as they stand, auto mode, Write and Edit refused, $4 cap per pass): one headless
  `/burgess:kg-ground --rejudge` per project over three rejected claims, its field case and two controls, with what
  each should become declared before the run. A preview on other copies, without a model, showed `kg_rejudge`
  taking all six and the plan queueing those three and nothing else in each project.
  - Both field cases were grounded. In each, the first grounder grounded it (the reason the paper gives for its own
    hypothesis, 0.29.7; a limit the notes set with «pero», 0.31.1), the grounding was held, and a second grounder,
    in a batch of its own, confirmed it. Each got a new verdict time. The notes project's counter-edge lost the lead
    its rejection had given (`lead: none`), so no lead waits for it any more; the reviewed-papers claim had none.
  - The four controls were rejected again `wrong-relation`, each keeping its time: a significant predictor is no
    stand-in measure (no lead, as before); concurrency introduces the conflicts (the reversed attack as the lead, as
    before); «es la base de todo lo demás» is a precondition (`enables`, as before); a limit set against a claim is
    no bridge (`attacked_by`, as before).
  - Nothing else changed: three canon files per project, three `rejudge` records and one hold in each ledger, three
    audit records each (two re-confirmations and one `rejected` → `grounded`), no request or hold left open. $1.20
    and $1.30, 108 s and 88 s, 12 turns each, no permission denial, no tool error.
  - Two lines of the command's report were fixed after it: one session said that a claim whose rejection had no
    lead had its old lead withdrawn, and both doubted the count of pending leads when a lead given again was
    already an edge. The report now names a withdrawn lead only when a grounder reports the `lead_withdrawn` its
    verdict answered, which the grounder's report step now asks for. These text fixes were not run live again.
- **Not done:** lifting a rejection to waiting (alternative (b)). The two field rejections stay as they are until the
  user names them. Still open: a passing TLS failure (`truststore`).
- **Pinned in:** `tests/test_feat_rejudge_rejected.py`, 18 tests. Against main 16 fail; the other two pin what main
  already did: a date never takes a rejected claim, and a 0.31.0 request, which names no state, was made for a
  grounded claim. The updated pin in `tests/test_feat_rejudge.py`: an unverified claim is skipped as `no-verdict`.

## A rejected claim is grounded on a passage its file gained after the rejection (2026-12-03)

- **What it answers:** a gap the first real use of a new notes project found on 2026-12-03. An adversarial grounder
  wrote a counter-edge whose span, a caveat in the notes' section on what is still unchecked, named the figure it
  attacked only through a mark the notes put on that figure in another section. A grounder rejected it `wrong-node`:
  the span does not state the attack in one place, and joining two passages builds a claim the source does not make
  there. Its report said the notes would have to say, next to the figure, that it was unchecked. At the user's
  request the note was edited so; the build re-read the two changed sections and wrote nothing (the triple exists,
  rejected, and a re-emit is quarantined); and the next pass judged the rejection again because its file changed. Its
  grounder saw only the section of the old span, rejected the claim again on it, and gave the same lead. Asked how to
  close it, the user chose the first of three ways on 2026-12-03 («Sí, prepárala»): show the grounder the text written
  since the rejection, let it ground the claim on a passage there, move the span, and hold the grounding for a second
  grounder.
- **What happened:**
  - A span-file re-examination flag (0.14.4) carries no context of its own (`_reexamine_view`: «its own `context` is
    that file's text now»), and an edge's `context` is the section that holds its span. A sentence written in another
    section never reached the grounder.
  - The engine already took `grounded` with a `support_span` from elsewhere (0.22.0): a `support:` segment beside the
    span, applied at once. It would have overturned the rejection while the claim's span stayed on the passage judged
    not to state it.
  - A rejected claim whose span is gone has moved to the passage that states it now since 0.27.0, at once.
- **Decision:**
  - `kg_ground_item` gives a rejected edge whose span is still in its file `since_rejection`
    (`_since_rejection_view`): `rejected_at`, its file, and `new_text`, the paragraphs of that file written or
    rewritten since the rejection, whatever their words, by `_new_text_view` (0.28.3). "Since" is the audit record that
    put the claim in its state (`AuditIndex.entered`, new: the latest record whose `from` differs from its `to`), not
    its last record: a re-confirmation keeps a claim's state and time (0.10.2), and the field claim's re-confirmation
    came from a grounder that never saw the sentence. It is null while a verdict is held on the claim, and shows on a
    re-examination (0.22.4) and on request (0.32.0) alike.
  - `kg_ground`: `grounded` with a `support_span` that verifies in the rejected claim's own file and does not hold its
    span is a move (`_rejected_move`). With nothing held it is held for a second grounder (`_hold_move`, or the 0.32.0
    hold on request, which now records the passage: `move: true`, `span`, `support_file`, `from_span`). The second
    grounder confirms it by grounding the claim on the held passage: its span and file move there as a re-anchor's do,
    the old span stays as `span was:`, the audit records `rejected` → `grounded`, the old lead is withdrawn (0.11.1),
    and the notes say it was confirmed. Any other grounding while a move is held is refused
    (`move-held-needs-passage`), and so is a move offered to confirm a grounding held on the claim's span
    (`move-not-held`). `rejected` declines it.
  - `kg_ground_plan` queues a rejected claim with any grounding held on it as `confirm` (through 0.32.0, only one held
    on request), and no longer queues it again as a re-examination meanwhile.
  - The grounder's contract gains a section, a `confirm` bullet, and report and invariant lines; the command's brief,
    Stage 0c, progress probe, held verdicts and report say the same. No field claim is named (0.18.1).
- **Why held, when a gone claim moves at once (0.27.0):** a gone claim's own sentence was rewritten, so the passage
  that states it now is that sentence moved. Here the old span still stands and says what the rejection judged, and
  the grounder picks, among up to six new paragraphs, one that states the claim: a new reading of a new passage, which
  overturns negative memory. That is what 0.32.0 holds for a second grounder.
- **Rejected alternatives:**
  - (b) *Let an extractor write the rejected triple again from the new sentence:* a re-emit of a judged claim is
    quarantined (`collapses-into-known-verdict`) so that nothing but `kg_ground` changes a verdict; opening that lane
    would let a build overturn negative memory.
  - (c) *Only stop the report from asking the user to rewrite the notes:* it would leave the claim out for good while
    the notes state it, the opposite of what 0.27.0 and 0.28.3 secure for a rewritten sentence.
  - *Show only the text new since the claim's last verdict,* as 0.28.3 does for a gone claim: the field claim's
    re-confirmation would have hidden the sentence it was never shown.
  - *Ground on the new passage as support, the span staying:* the claim would cite a passage judged not to state it.
  - *Hold for a rejected claim a grounding on its span and the next sentence, or on another file's passage, too:*
    neither moves the span, and both kept their rules; when a re-examination applies at once is another decision.
- **Live check** (2026-12-03 15:52–15:54Z, WSL, Claude Code 2.1.316, Opus 5.5, this branch as `--plugin-dir`, a
  throwaway copy of the notes project as it stood after its third pass, auto mode, Write and Edit refused, $4 cap):
  one headless `/burgess:kg-ground --rejudge` over the field claim and a control, with what each should become
  declared before the run. The control was seeded by script on the copy: an edge the note's sentence does not state
  (`decreases` where the note gives the audits as a reason), rejected `wrong-relation`, then a sentence added to
  another section that bears on it without stating it. A preview on another copy, without a model, showed both taken
  and `since_rejection` holding three new paragraphs for the field claim (the §7 caveat, the widened §1 line, the
  control's sentence) and the control's sentence alone for the control.
  - The field claim was grounded on the §7 passage, the figure's sentence with the caveat written after it, held with
    `move: true`, and confirmed by a second grounder the command launched apart, citing the same passage. Its span
    moved there, the old one stayed as `span was:`, its rejection's lead was withdrawn, and the audit recorded
    `rejected` → `grounded`.
  - The control was rejected again `wrong-relation`, its state and time kept: its grounder read the added sentence
    and found it states `grounds`, not `decreases`, and gave that as the lead.
  - Nothing else changed: two canon files, two `rejudge` records and one hold, two audit records. No hub was offered
    (both attacked earlier). $1.27, 102 s, 12 turns, no permission denial, no tool error, empty stderr.
- **Not done:** a line in the adversarial grounder's contract naming a link through a mark, a table row or a note in
  another passage of the same document as a contradiction no single span states (the first counter-edge of this case
  rested on one, and its grounder filtered it), offered with one field case. The field claim's flag was answered by
  its third pass, so it comes back with `/burgess:kg-ground --rejudge <its id>`, or when its file changes again. Still
  open: a passing TLS failure (`truststore`).
- **Pinned in:** `tests/test_feat_rejected_new_passage.py`, 16 tests. Against main 12 fail; the other four pin what
  main already did: a passage that holds the claim's span, a passage of another file, a claim that is not rejected,
  and a rejected claim whose span is gone keep their rules.

## The extractor reads an attack as the others do, and `--again` reads a section recorded as holding no edge (2026-12-03)

- **What it answers:** the first build of a second note in the new notes project, on 2026-12-03 (0.33.0). The note
  holds one card per source, each ending with its limits, and closes with a synthesis whose last two lists, under
  their own headers, set evidence against the notes' claims and their gaps. Three extractors in one wave wrote four
  effect edges, all from the cards, and no limit. The synthesis's extractor wrote one edge, which `kg_write`
  quarantined (`collapses-into-known-verdict`), and recorded the section as holding no edge, as its contract allows:
  «the rest is figures and caveats with no pack relation». By my reading, one of those items, under «Lagunas», sets
  a limit against a claim the graph holds. Asked what to do, I offered the attack rule for the extractor and a way
  for `--again <file>` to read a recorded section again; the user approved both on 2026-12-03 («Sí, prepáralo»).
  The live check below found that the rule does not reach that item: the adversarial grounder wrote it.
- **What happened:**
  - 0.29.1 put the rule «an attack does not have to refute» in the annotators' contract, and 0.31.1 in the grounders'
    (its scope: «the verdicts, not what the extractor writes»). The extractor kept the shared relation table alone,
    whose worked example says that a more specific claim, when it holds, defeats a vaguer one.
  - An edgeless record is keyed on the digests of the section's text and of the pack's types (0.14.0). A change in
    the extractor's contract changes neither, so no build reads such a section again, and `--again` (0.26.0) marked
    covered sections only. A fix to the extractor could never reach the field's synthesis.
- **Decision:**
  - `agents/extractor.md` gains the rule as the grounders' paragraph holds it, after the shared block and outside
    it: the annotators' words up to the example, then «Write such an edge: whether the TAIL defeats or refutes the
    HEAD is not what `attacked_by` asserts, and never a reason to leave it out», and that each item a header sets
    against a claim and that limits it is such an attack, so a list of them is not, for being a list, a section with
    nothing to write. The section on recording a section with nothing to write points to it. No field claim is named
    (0.18.1).
  - `kg_build_plan` under `--again`: a section of the subset with an edgeless record comes back as `changed`
    (`{again: true, units, was_edgeless}`, the record's time) and counts in `sections_changed` alone, unless
    `skip_reason` leaves it out, which `--all` lifts: a reference list recorded before 0.23.1 stays out, as the plan
    would leave it out anyway. The record's note stays out of the plan and of the brief, so the new read does not
    inherit the old reason. `kg_section` is unchanged: a section no claim was written from gets no `changed` view,
    so its extractor reads it whole. A read that again finds nothing records it again (a new ledger line, the newest
    wins); one that writes an edge from it makes it covered, and the record no longer applies.
  - The command's text says the same in the argument list, the plan's fields, the edgeless paragraph, the progress
    probe and the report; the extractor's section on a section read again says such a section comes back without
    `changed`.
- **Rejected alternatives:**
  - *Key the record on the extractor's contract too* (a digest of `agents/extractor.md`): every edit of that file,
    a wording fix included, would plan again every recorded section of every project at its next build, one
    extractor each. The explicit `--again <file>` spends that where the user chooses.
  - *A flag of its own for recorded sections* (without the covered ones): cheaper on a long file, but a second verb
    for «read again what an extraction read». And the rule bears on covered sections too: the cards' limits sit in a
    section that has edges.
  - *Let `--all` lift the records:* `--all` plans what the plan leaves out by title, needs no subset, and would read
    recorded sections across the whole source.
  - *Clear the records when the extractor's contract changes,* as a step of the release: it would rewrite engine
    state in every project behind the user's back.
  - *Show the new extractor the record's note:* it would anchor the new read to the old reason.
  - *Leave the extractor's reading as it was* (0.31.1's scope): the annotators would go on labeling such attacks
    correct when an extractor wrote one, while the contract gave no extractor the rule to write it.
- **Live check** (2026-12-03 17:51–17:58Z, WSL, Claude Code 2.1.316, Opus 5.5, auto mode, Write, Edit,
  NotebookEdit and `kg_merge` refused, $4 cap per run; what each run should give declared in a scratch file before
  it ran):
  - *Field copy, two arms.* Two byte copies of the notes project as the user's build of the note left it (26 nodes,
    17 edges, 13 of them grounded; the note's query log and synthesis recorded). Arm A had this branch as
    `--plugin-dir`, arm B this branch with main's `agents/extractor.md`. Each ran `/burgess:kg-build --again` on the
    note, and A then `/burgess:kg-ground`.
    - The plans were as declared: the log and the synthesis came back `changed` with `was_edgeless`, the cards'
      section `changed` without it, three extractors in one wave, each brief with `again: true` and no record's note.
    - The log was recorded again in both arms. In both, the synthesis's extractor wrote the `grounds` edge the field
      read had missed (the two practitioners' studies → «lo frecuente es la afirmación caducada»), with a new node
      for the studies, and so did not record the section. B's old contract found it too: the read again brought it
      back, not the rule.
    - Neither arm wrote an attack, so the declared expectation for A, at least one `attacked_by` from «Evidencia en
      contra y matices» or «Lagunas», failed. A's extractor: «Its caveats about weak measurement have no matching
      pack relation, so I left them out». The lists set figures and caveats against the section's rates, which no
      node holds, or limit a claim without naming it. The cards' extractors wrote two edges each and no limit; A's
      re-emitted a judged edge, quarantined `collapses-into-known-verdict`.
    - B's report said that two of the three sections had been recorded, as the command asks; A's left that count
      out (declared gray).
    - A's ground: six of the seven unverified edges grounded, the synthesis's new edge among them; the seventh,
      `prompt-anti-hack decreases` a hack rate, rejected `wrong-node` (the same row shows the rate rising for
      another model), with a lead naming the one model it fell for. The adversarial grounder then attacked the hub
      the new edge had reopened with three counter-edges, left unverified for the next pass: the «Lagunas» item as
      `attacked_by`, and the two audits' own caveats as `confounded_by`. That item reached the graph through Stage
      2, not through the extractor.
    - $1.13 (B), $1.07 (A's build), $1.44 (A's ground); no permission denial.
  - *Made-up note, two arms.* A note written for the test (neither the field's text nor the contract's example), in
    fresh projects, built with a plain `/burgess:kg-build`. «Argumento» states three claims; «Matices» restates each
    with a limit in the same sentence: a study that measured only teams of more than ten, a cost of hours on a large
    codebase (neither refutes its claim), and a case where the claim fails («salvo cuando …»). As declared, the
    branch's contract wrote three `attacked_by` from «Matices», each with the claim's factor as HEAD and the limit
    as TAIL, and none the other way round; main's wrote none, not even the failing case, and restated two of the
    claims instead («The cost in "horas" doesn't change any quantity the notes name»). $0.60 and $0.51.
  - Both made-up builds asked whether to merge one concept two extractors of the wave wrote under two ids (0.30.0):
    two pairs on the branch, one on main's contract. It is that question's first sight live.
  - Seen, not changed: under `--again` a covered section's `kg_section` answer holds its text twice (as `text` and
    as `changed.new`). The cards' section, 44 KB, came to about 94,000 characters, past the tool's output limit, and
    its extractor read it from the file the harness saved.
- **Not done:** no rule makes the extractor write a caveat that limits a claim without naming it; on the field note
  the adversarial grounder wrote it. The doubled `kg_section` answer under `--again`. The async-wave line (a wave
  ends when all its agents have reported) and the adversarial grounder's two-passage line, both offered with one
  field case each; a passing TLS failure (`truststore`).
- **Pinned in:** `tests/test_feat_again_reads_edgeless.py`, 13 tests: against main 8 fail, and the other five pin what
  main already did (a plain build still skips a recorded section, a section never recorded and one whose text changed
  are extracted as before, `kg_section` serves the section whole, an edge written from it makes it covered).
  `tests/test_fix_extractor_attack_rule.py`, 5 tests, all failing against main. In
  `tests/test_fix_grounder_attack_rule.py`, the test that kept the rule out of the extractor's contract now keeps it
  out of the shared block only.

## `--again` sends a section's text once (2026-12-03)

- **What it answers:** the user's first `/burgess:kg-build --again` on 0.34.0 (2026-12-03 21:01Z, the second note
  of the new notes project). The note's source-card section (44 KB) came back from `kg_section` at 94,880
  characters, past Claude Code's limit on a tool's output. Its extractor got an error naming the file the harness
  had saved, and read the answer from it with Read and Grep. 0.34.0's live check had seen the same and recorded it
  as seen, not changed. The user approved the fix on 2026-12-03 («Sí, prepáralo»).
- **What happened:** `_changed_view` (0.26.0) hands a changed section's extractor the units no read record holds,
  as `new`, beside `text`. `again=True` makes that every unit, so `new` repeated `text` unit by unit and the
  answer held the section twice.
- **Decision:**
  - When every unit is new, the view says `whole: true` in place of `new`. That is always so under `again`, and
    also without it for a covered section whose every unit was rewritten while a claim's span still holds. `text`,
    `written`, `since` and `again` are unchanged, and a view with only some units new still lists them.
  - The extractor's contract defines the new text as `changed.new`, or all of `text` under `changed.whole`, and
    words its rules (write what the new text states; write again a claim whose rewritten sentence it states;
    record the section when it states nothing new) in those terms. The command's brief, the tool's description,
    the tool reference and ARCHITECTURE say the same.
- **Rejected alternatives:**
  - *Leave `text` out instead:* every span is copied from `text`, and the rest of the contract reads it.
  - *`new` as unit indices:* the extractor would have to cut `text` into units as the engine does, and under
    `again` they are all of them anyway.
  - *An empty `new`:* it reads as «nothing new», which tells the extractor to record the section.
  - *Raise the limit (`MAX_MCP_OUTPUT_TOKENS`):* a user setting, not the plugin's, and the second copy would still
    cost its tokens.
  - *Cut a long section in parts:* it changes the plan's sections and the read ledger's records. The live check
    below shows the field's section can be too long even sent once, so that is a decision of its own.
- **Live check** (2026-12-03 21:33:35–21:34:40Z, WSL, Claude Code 2.1.316, Opus 5.5, this branch as
  `--plugin-dir`, a byte copy of the notes project as the user's `--again` build left it, 31 nodes and 20 edges,
  auto mode, Write, Edit, NotebookEdit and `kg_merge` refused; what each section should give declared in a
  scratch file before the run): one headless `/burgess:kg-build --again` on the note.
  - As declared, the plan brought back the query log (`was_edgeless`) and the two covered sections, in one wave of
    three, and the log was recorded again. The synthesis's answer carried `whole: true`, with the recovered
    `grounds` edge in `written` (8,241 characters); its extractor wrote nothing and recorded the read. No extractor
    wrote again a claim its section's `written` held. The cards' extractor wrote one new claim: E3's 6.2 % → 64.4 %,
    which the field's extractor had left out as a change the card calls not isolated. No verdict was written, and
    the last plan showed no changed section. $1.03, 65 s, no permission denial.
  - Against what was declared, the cards' answer still did not reach its extractor whole. It carried `whole:
    true` and six written claims, and came to 50,062 characters (50,631 bytes), down from 94,880 in the field.
    This client saved it to a file all the same («Output too large (50.6KB)»), and the extractor read it back with
    two Reads.
  - In the field's first build of the note (Windows, Claude Code 2.1.335), the same section read without
    `--again` came to 45,924 characters and reached its extractor whole.
- **Windows check** (on «Compruébalo», 2026-12-03 21:40:30–21:40:44Z): a throwaway project in the user's temp
  folder, with the installed 0.34.0 and Claude Code 2.1.336, and a note of four `##` sections cut from the cards'
  text so that each plain `kg_section` answer had a set length, measured beforehand through FastMCP in WSL. One
  headless Sonnet call each, Read, Grep, Bash, Write and Edit refused, $0.17:
  - 45,695 characters reached the model whole;
  - 50,030 came back as «Output too large (50.1KB)», saved to a file;
  - 59,989 and 74,917 came back as «exceeds maximum allowed tokens», saved to a file.
  - The field's answer, 50,062 characters, does not fit there either: both clients keep a threshold near 50 KB.
    Under `--again` a section now reaches its extractor whole up to about twice the length that did through
    0.34.0, but not the field's. The project, its transcript, its data folder and its MCP logs were deleted after
    the run.
- **Not done:**
  - Nothing cuts a section too long for one answer, such as the field's 44 KB of cards. Its extractor reads the
    saved file, as it did in the field. A plain build meets the same limit once a section's text and the nodes it
    names pass about 50 KB. Serving such a section in parts, or planning it at its `###` headings, is a decision
    of its own.
  - In the same field build the orchestrator launched a fourth extractor with the prompt «noop». It made no call,
    and its report said so. Seen once, so nothing changes for it.
- **Pinned in:** `tests/test_fix_again_text_once.py`, 6 tests. Against main 5 fail; the sixth pins what main
  already did, a view with only some units new still lists them. In `tests/test_fix_changed_sections.py`, the two
  tests that read `new` under `again`, and the pin of the contract's sentence, now read `whole` and the new
  wording.

## An attacked hub is attacked again when new text bears on it (2026-12-04)

- **What it answers:** the user's notes project (2026-12-03 and 04).
  - An adversarial pass attacked a hub on 2026-12-03 at about 13:55Z. Its counter-edge was judged that day, and
    its newest verdict, at 16:20:58Z, is the hub's latest mark. At 17:01Z the user added a second note, and a build
    read it at 17:04Z. That note's synthesis bore on the hub.
  - The note's claims on that passage never reached the hub.
    - The build quarantined the one it wrote there (`collapses-into-known-verdict`).
    - `--again` wrote one at 21:01Z, which was rejected as `wrong-node`. Its lead, written and grounded on
      2026-12-04, went to a sibling node.
    - So the hub gained no grounded claim, and since 0.8.0 that is the only thing that brings an attacked hub back.
      It stayed in `attacked_hubs`, and no pass searched the new note against it.
  - At 09:20Z the user asked for a second attack by naming the hub: a focus skips the memory. It wrote two
    counter-edges from the new note, a gap in the evidence and an audit author's own caveats. Its report named a
    mismatch between the two notes that no single span states: one note cites an audit for a finding that the
    other note's card on that audit does not show.
  - In 0.34.0's live check, on a copy of the same project, the `--again` claim was grounded on the hub itself.
    That reopened the hub, and the attack that followed wrote three counter-edges from the new note. With the same
    notes, whether the hub was attacked hung on a verdict about something else. The user approved the change on
    2026-12-04 («Sí, prepáralo»).
- **Decision:**
  - `groundplan.attack_settled_at(marks)` gives when a hub's last attack was settled. It is the newest time among
    `already_attacked`'s marks, a counter-edge's `verdict_at` or a ledger record's `at`. It is None while a
    counter-edge waits for a verdict, or when no mark has a time.
  - `KGEngine._hub_new_text` finds the text new to that attack.
    - A unit counts when an extraction read it first after the attack was settled. This is `_read_after`, the rule
      an obsolete claim comes back by since 0.27.0: a baseline never counts, and text no build has read has no time.
    - It must lie in a usable source.
    - A paragraph of it must share `BEARING_WORDS` of the hub's own words (`Projector._claim_words`), the bar a
      re-examination flag and a new source's wake use.
    - It returns the sections that hold such text, at most 8.
  - `kg_ground_plan` takes such hubs out of `attacked_hubs`. Their entry in `hubs` carries `new_text: {since,
    sections}`.
  - `/burgess:kg-ground` names those sections in the adversarial grounder's prompt, under «Text new since a hub's
    last attack», and its report names the sections that brought a hub back. The adversarial contract says to
    search them first. What a counter-edge must be does not change.
  - A new attack marks the hub again (a counter-edge waiting for its verdict, then that verdict, or a record), so a
    hub comes back once for each new text.
- **Rejected alternatives:**
  - *Reopen on any change of a source file (its signature or mtime):* every edit anywhere would bring every hub
    back. The word test keeps out a note that says nothing about the hub.
  - *Count text no build has read, the units no record holds (as 0.28.3's `new_text` view does):* such text has no
    time, so the hub would come back after every attack until a build read it.
  - *Measure from the attack itself rather than from its marks:* a counter-edge carries no time of writing, only
    the time of its verdict. The verdict is the stricter reading: text read between an attack and the verdict on
    its counter-edge waits for a newer grounded claim, or for a focus.
  - *Record every attack with the digests of the sources it searched, as 0.25.0 does for ideas:* the adversarial
    grounder would have to record attacks that wrote counter-edges too. That is a contract change and a ledger
    change, for the same answer.
  - *Date a registered outside source by when it was registered:* the registry records no time.
- **Field check, before the code** (read-only, a copy of the project's read ledger and notes):
  - Since the hub's last mark, builds had read 287 of the new note's paragraphs. Two of them share three of the
    hub's seven words, both in its synthesis.
  - The other attacked hub shares three words with none of the text read since its attack, so it stays closed.
  - The plan on the copy, as it stood before the user's focused attack, offers the first hub with `new_text` naming
    the synthesis, and leaves the second in `attacked_hubs`. With that morning's counter-edges in place, both wait.
- **Live check:** one headless `/burgess:kg-ground`, no focus, on 2026-12-04 from 09:47:57 to 09:49:12Z.
  - Setup: WSL, Claude Code 2.1.316, Opus 5.5, this branch as `--plugin-dir`. The project was a copy as it stood
    before the user's focused attack, with that attack's two counter-edges removed. Auto mode, with Write, Edit,
    NotebookEdit and `kg_merge` refused. What the run should give was declared in a scratch file first.
  - As declared:
    - The first plan's queue was empty. Its `hubs` held the hub with `new_text` naming the new note's synthesis
      (§3), since 16:20:58Z, and the other hub stayed in `attacked_hubs`.
    - No grounder batch ran. The adversarial grounder's prompt named the section under «Text new since a hub's last
      attack», and it read that section first.
    - It found no span that sets itself against the hub, so it recorded the attack (`kg_record_attack`, `no-span`)
      with a falsifying question and failed nothing. Its report named the mismatch between the two notes.
    - The last plan listed both hubs in `attacked_hubs`. The graph was unchanged at 20 grounded and 1 rejected, and
      the final report named the section that brought the hub back.
    - $1.04, 71 s, no permission denial.
  - Variance: the user's focused attack that morning wrote two counter-edges, from the same section's «Lagunas» and
    from an audit's card. This run's adversarial grounder turned down the same limits as not stating the opposite of
    the hub. `agents/adversarial-grounder.md` is the one contract that does not yet carry «An attack does not have
    to refute»; the annotators have had it since 0.29.1, the grounders since 0.31.1, the extractor since 0.34.0.
- **Not done:**
  - Text no build has read brings nothing back, and neither does an outside source registered only as evidence.
  - Text a build reads for the first time counts as new even when it was in the file before the attack, as in a
    section no build had read. Such a hub is attacked once more for nothing new, and that attack marks it again.
    `_obsolete_returns` accepts the same.
  - The mismatch between two documents stays in the attack's report. A counter-edge still needs one span that sets
    itself against the claim.
  - The adversarial contract still lacks «An attack does not have to refute», so whether a limit in the new text
    becomes a counter-edge varies from run to run (live check above). That is a decision of its own.
- **Pinned in:** `tests/test_feat_hub_new_text.py`, 17 tests. Against main 9 fail: the helper, the hub brought back
  by a new note and by an edit, the field case, a re-confirmed counter-edge keeping its time, the new attack's mark,
  and the three text pins. The other 8 pin what must not change: text that bears on nothing, text no build has
  read, text read before the attack was settled, a baseline, a source that may not refute, a counter-edge waiting
  for its verdict, the 0.8.0 rule and a focus.

## The adversarial grounder reads an attack as the others do: it does not have to refute (2026-12-04)

- **What it answers:** the same day's field and 0.35.0's live check.
  - The user's focused attack on a hub (09:20Z) wrote two counter-edges from the new note: a gap in the evidence
    (`attacked_by`) and an audit author's own caveats on the figure that supports the hub (`attacked_by`), each
    noted «limits, does not refute».
  - At 09:48Z, on a copy of the project as it stood before that attack, 0.35.0's live check brought the hub back
    by its new text. Its adversarial grounder read the same passages and recorded the attack with no counter-edge,
    because «neither states the opposite of the hub, so neither is a counter-span».
  - `agents/adversarial-grounder.md` was the one contract without 0.29.1's rule. Its item 1 asked for a span that
    «contradicts the hub», and its Procedure described `attacked_by` as «more-specific defeats vaguer». The brief in
    `commands/kg-ground.md` said «a more specific claim defeats a vaguer one». The user approved the change on
    2026-12-04 («Sí, prepárala»).
- **Decision:**
  - The contract gets item 2b, «An attack does not have to refute (0.35.1)», in the words the annotators', the
    grounders' and the extractor's rules share.
  - It adds what an adversarial pass needs:
    - a gap in the evidence a claim rests on, or a caveat the author of a figure states about it, is such a limit
      when the passage sets it against that claim or figure;
    - a limit fails nothing;
    - a limit set against a different claim, or one that reaches the hub only through a link between two
      documents, is still no counter-edge (item 2, 0.8.1).
  - Item 1 asks for a span that sets itself against the hub or one of its claims, a limit counting. The Procedure's
    weapon sentence and the command's Stage 2 describe `attacked_by` as a more specific case, condition or claim set
    against the claim, a limit among them.
- **Rejected alternatives:**
  - *Say it only in the command's brief:* the contract is what the subagent reads first and keeps.
  - *Leave it, since the grounders judge limits by 0.31.1 anyway:* a limit no attack writes never reaches them.
    Whether it did hung on the run.
  - *Let a limit fail the claim:* `failed` is permanent negative memory, and a limit leaves the claim standing
    elsewhere.
- **Live check:** three headless `/burgess:kg-ground` runs, 2026-12-04 from 10:22:56 to 10:26:55Z.
  - Setup: WSL, Claude Code 2.1.316, Opus 5.5, this branch as `--plugin-dir`. Two copies (a1, a2) of the project as
    it stood before the user's focused attack, the input of 0.35.0's live check. Auto mode, with Write, Edit,
    NotebookEdit and `kg_merge` refused. What the runs should give was declared in a scratch file first.
  - In each copy the plan brought the hub back by its new text, and the adversarial grounder wrote limits from the
    new note as `attacked_by` counter-edges, all ACCEPTED:
    - a1 wrote three: the «Lagunas» gap in the evidence (on the hub), «Casi nadie separa mentira / afirmación
      caducada / inferencia no verificada» (on the hub), and the audit author's caveats (on the figure's node).
    - a2 wrote the first two.
    - Neither marked a claim failed. Both reported the mismatch between the two notes and wrote no edge for it.
  - A second run in a1 judged its three counter-edges. Its grounder grounded the gap in the evidence and the
    author's caveats («a stated limit is an attack (0.31.1)»). It rejected the general gap in measurement as
    `no-support`: it is not aimed at the hub, whose two audits do separate stale claims from lies.
  - So the rule wrote one limit the grounders then turned down, and it went to negative memory. The other limits
    were grounded.
  - $0.91, $0.93 and $0.71, 61–85 s each, no permission denial. Main's run on the same input (0.35.0's live check)
    wrote no counter-edge.
- **Pinned in:** `tests/test_fix_adversarial_attack_rule.py`, 4 tests, all of which fail on main.
  `tests/test_fix_attack_brief_weapons.py` lists the rule's three sentences among those whose subject is
  `attacked_by` itself.

## A lead names the node the graph has for its concept (2026-12-04)

- **What it answers:** the user's `--rejudge` of a grounded claim in the notes project (2026-12-04 12:39Z).
  - Its first grounder rejected it as `wrong-node`, held, and a second grounder confirmed it.
  - Both gave the lead `… grounds problema-dominante-caducidad-o-trazabilidad-no-mentira`: a new id for a concept the
    graph held as `afirmacion-caducada-o-inverificable-es-lo-frecuente`, whose relation from the same node a build
    had written and a ground grounded an hour before.
  - `_pending_leads` counts a lead as written only by a `lead (from …)` mark or by its exact triple. So the lead
    stayed pending in every plan, and `--leads` could not clear it: its extractor would reuse the existing node,
    the relation would collapse into a known verdict and be quarantined, or else a duplicate node would be written.
  - The grounder's contract said to use the canon's id «where the node exists (`kg_ground_item` shows the edge's
    two nodes, and `get_node` checks another id), and a new slug id for a concept the canon lacks». A grounder had
    no way to learn which concepts the canon holds. The user approved the change on 2026-12-04 («Sí, prepáralo»).
- **Decision:**
  - `kg_ground_item(…, known_nodes=true)`, for an edge, adds `known_nodes` and `known_nodes_more`: the canon's nodes
    that the section holding the span names (`_lead_nodes` → `_known_nodes`, the list `kg_section` gives an
    extractor). The request is remembered per engine session (`_nodes_asked`).
  - `kg_ground` refuses a lead naming a node the canon does not hold with `nodes-not-asked` (`missing`, `hint`)
    until the grounder has asked, before any state change. A lead whose two ends the canon holds needs no asking.
    The lead a held rejection already carries passed the check when it was given, so its second grounder is not
    asked again.
  - The contract, the command's brief, both tool descriptions, the tool reference and ARCHITECTURE say so.
- **Rejected alternatives:**
  - *The list on every `kg_ground_item`:* leads are rare, and up to 60 nodes on every item of every batch is a cost
    paid for nothing. On request it is one call, the way `terms` is.
  - *Only the contract, with no refusal:* a step a grounder is left to choose is a step skipped. `terms-not-asked`
    (0.28.2, 0.28.3) answered the same.
  - *Let `_pending_leads` match a lead to an existing node by its name (`twin_names`):* the field's two names
    shared no words, and only reading which concept a passage states tells them apart.
  - *Mark a lead taken when its `--leads` write is quarantined as a known verdict:* it fixes the symptom after the
    fact, with a new ledger, and still lets a duplicate node through when the extractor coins the id.
- **Live check:** two headless runs, 2026-12-04 from 12:53:14 to 12:55:08Z.
  - Setup: WSL, Claude Code 2.1.316, Opus 5.5. Two copies of the project as it stood with the pending lead. One
    `/burgess:kg-ground --rejudge` of the rejected claim in each: arm A with this branch as `--plugin-dir`, arm B with
    main (0.35.1) from a worktree. What the runs should give was declared in a scratch file first.
  - Arm A: before its verdict the grounder asked `kg_ground_item` with `known_nodes: true`, which listed 15 nodes of
    the span's section, among them `afirmacion-caducada-o-inverificable-es-lo-frecuente`. It rejected the claim again
    as `wrong-node`, with the lead `… grounds afirmacion-caducada-o-inverificable-es-lo-frecuente`. That relation is
    grounded already, so `leads_pending` went from 1 to 0. No `nodes-not-asked` refusal was needed. $1.07, 54 s, no
    permission denial.
  - Arm B: the grounder saw the edge's two nodes only, rejected the claim again as `wrong-node`, and coined another
    new id, `… grounds problema-dominante-es-caducidad-o-trazabilidad-no-mentira`, so `leads_pending` stayed 1. Its
    orchestrator's report warned that the lead would likely write a near-copy of the existing node. $0.86, 51 s.
- **Not done:** a lead given before this version stays as it was. `--rejudge` of its rejected claim (0.32.0) gives
  it again, and a rejection judged again without a lead withdraws the old one.
- **Pinned in:** `tests/test_fix_lead_known_nodes.py`, 8 tests. Against main 6 fail; the other 2 pin that a lead
  between nodes the canon holds, and a `wrong-relation` lead between the same two nodes, need no list.
  - Five older files give a lead to a node the canon lacks, and now ask for `known_nodes` first, as a grounder
    does: `test_fix_leads_path.py` (0.9.0), `test_fix_same_state_reverdict.py` (0.10.2),
    `test_fix_overturned_lead.py` (0.11.1), `test_fix_claim_is_not_its_subject.py` (0.14.5) and
    `test_feat_rejected_new_passage.py` (0.33.0).
  - Without that, the refusal failed 20 of their tests and 15 at setup. That is the change working: each gave
    such a lead without the list.

## A long section is planned at its subsections, one extractor each (2026-12-04)

- **What it answers:** the long sections left open by 0.34.1 («Nothing cuts a section too long for one answer»), and
  what studying them found on 2026-12-04, after the user asked for a study («Sí, estúdialo»).
  - **The limit does not stop an extraction today.** Past about 50 KB Claude Code saves a tool's answer to a file and
    shows a preview; past 25,000 tokens (about 52,000 characters of the field notes) it reports an error and saves
    the file all the same. The section's text is one line of that file, and `Read` caps a read at 25,000 tokens but
    offers `allow_large`. A probe told not to use it saw none of a 70K, 78K or 102K section. A real extractor on a
    70K section (WSL, Claude Code 2.1.316) took the error, read the file with `allow_large`, saw the whole section and
    wrote 6 claims. The field's 44K section, on 2026-12-03, took a plain `Read`. Nothing in the extractor's contract
    asked for either.
  - **What a long section loses is its claims.** On copies of the notes' «Fuentes (fichas)», 44K holding 38 source
    cards under `###` headings (Sonnet extractors): one extractor over the whole section wrote 4 and 6 claims, from 4
    cards, and none of the cards' caveats (the field build of 2026-12-03 wrote 4); three `##` parts of about 15K wrote
    6 and 8, from 5 or 6 cards; one extractor per card (a 70K test note that the plan, by the file rule of
    `section_level`, read card by card) wrote 14 from 9 of the first 17 cards, 4 of them caveats (`confounded_by`),
    where the others wrote 3 or 4 there and no caveat. That is the reading 0.34.0's attack rule did not reach.
  - **Coverage hid it.** A section counts as covered once one claim quotes it, so the cards no claim quoted never
    came back to an extractor.
  - **The notes.** Of the field notes' 819 sections, 13 pass 20,000 characters, 22 pass 15,000; three pass the
    error line (69K, 77K, 101K), all with `###` subsections, and cut at them no piece passes 27K.
  - The user approved the change on 2026-12-04 («Sí, prepárala»).
- **Decision:**
  - `sources.plan_sections` plans a `##` section of `LONG_SECTION_CHARS` (20,000) characters or more whose body holds
    two or more `###` subsections (fence-aware, `_chunks`) at those subsections: one `PlannedSection` each, titled
    «section › subsection», with `parent`. The text before the first `###` is a section titled as the long one when it
    holds anything but blank lines. A `###` subsection is never cut further, and a file `section_level` plans at `###`
    is not cut. It extends the file rule (FALLO 4: a file whose only `##` is its title is planned at its `###`) to one
    section.
  - Since `plan_sections` is the one rule `kg_build_plan` numbers by and `kg_section` serves by, coverage, edgeless
    records, the read ledger, the twin check, leads and the ground views go piece by piece with no change of their
    own. The plan's file entry lists `long_sections` (`{title, chars, sections}`) and its `note` says so;
    `kg_section` adds `parent`, and a subsection's `heading_level` is 3; `skip_reason` reads a piece's parent, so the
    subsections of a long reference list are left out with it; 0.28.3's view of new text counts a piece as read when
    a record bears its parent's title (a section read whole before the cut).
  - The extractor's contract says how to read a piece, and how to read an answer Claude Code saved to a file: whole,
    with `allow_large` when `Read` asks, never from the preview. The command says to name the long sections and how
    many of their pieces are to extract.
- **Rejected alternatives:**
  - *Serve a long section in parts, one extractor reading them all (paging in `kg_section`):* it fixes the delivery,
    which Claude Code's saved file already gives, and not the claims: one extractor over the whole list is what
    wrote 4 to 6.
  - *Parts of about 15K as build units:* measured, 6 and 8 claims, against 14 from 17 cards one by one.
  - *Groups of a few cards:* not measured; the one size measured that changed the yield is one card.
  - *Cut every section with `###` subsections, whatever its length:* a short list costs one extractor per card for
    little; 20,000 keeps 806 of the notes' 819 sections as they are.
  - *Leave it to the contract (read a saved answer whole):* kept as the fallback for a long section without `###`,
    but it does nothing for the claims.
- **What the upgrade does to the field projects** (the plan on copies, with this engine and with 0.35.2, no model):
  - The ledger project: 13 sections → 50. «Fuentes (fichas)» becomes 38 pieces: 5 covered by the claims written from
    it, 33 to extract. The plan, which offered nothing, now has 33 sections to extract in 6 waves.
  - The first test project: 93 sections → 126. `mecanismos-ia-clasica-sin-aprendizaje-automatico.md` §4 becomes 34
    pieces: 7 covered, 27 to extract. Its plan answer grows from 16.7 KB to 24.7 KB.
- **Live check:** two headless runs per arm, 2026-12-04 from 14:54:53 to 15:04:47Z.
  - Setup: WSL, Claude Code 2.1.316, Sonnet 5.5 orchestrators, and the extractors (Sonnet) and grounders (Opus) their
    frontmatter names. Two fresh projects, each holding a byte copy of the field note `frente-E.md`: arm A with this
    branch as `--plugin-dir`, arm B with main (0.35.2) from a worktree. `/burgess:kg-build`, then
    `/burgess:kg-ground`, in each. What the runs should give (E1–E7) was declared in a scratch file first; all held.
  - Arm A: the first plan had 40 sections and `long_sections` [«Fuentes (fichas)», sections 2–39]. Every `kg_section`
    answer came inline, 38 of them with `parent`; the largest was 9,753 characters. 40 extractors in 7 waves: 21 wrote
    30 claims, all from cards (21 cards), 7 of them `confounded_by`; 19 recorded their piece as holding no edge, the
    log and the synthesis among them. Nothing was quarantined or rejected at the boundary, and no merge question came
    up. Build $3.22, 6 min 43 s.
  - Its ground grounded 26 of the 30 and rejected 4: three `wrong-relation` (an association written as `increases`,
    «overstates» written as `approximates`, an unclear denominator written as `confounded_by`) and one `vague`
    caveat. The adversarial pass attacked the hub the E5 card's three findings made, and wrote two `attacked_by` from
    that card's caveats, left for the next pass. Ground $1.82, 2 min 30 s.
  - Arm B: 3 sections. One extractor read the cards' 44,468-character answer inline and wrote 4 claims from 4 cards
    (E3, E5, E15, E29) and no caveat; the synthesis gave 1 more. Its ground grounded all 5. Build $0.61, ground $0.61.
  - Against the expectations: 30 card claims against 4, from 21 cards against 4 (E2); 7 caveats against 0 (E3); 87% of
    A's card claims grounded, 26 against 4 (E4); the build's cost 5.3 times B's (E6); no permission denial in any run.
- **Not done:**
  - A long section with no `###` is still served whole; past the limits its extractor reads Claude Code's saved file
    (the contract now says how).
  - `kg_status`'s `coverage` still counts `##` sections (`split_sections`), as it did for a file planned at `###`.
  - A piece of a long section built whole before is offered as a section never built, at one extractor each; the
    build says so before it launches them.
- **Pinned in:** `tests/test_feat_long_section_subsections.py`, 19 tests. Against main 13 fail (with the two new
  constants stubbed); the other 6 pin what must not change: a short section, a long one with one `###` and one with
  none stay whole, a file planned at `###` is not cut, `split_sections` reads the long section whole, and the
  fixture is long.

## A wave waits for its agents' reports, and a launch names its agent in full (2026-12-04)

- **What it answers:** the field builds of 2026-12-03 and 2026-12-04, read from their transcripts, and the
  headless check runs of 0.36.0.
  - In current Claude Code a Task (Agent) call can answer at once «Async agent launched»: the agent runs in the
    background, and its report comes later as a `<task-notification>`, in a message of its own or attached while the
    orchestrator works. The launch's own text, identical in 2.1.330, 2.1.332 and 2.1.336, tells the model to
    «continue other work or respond to the user in the meantime». `commands/kg-build.md` said to «wait for that
    whole wave to finish», which a launch that has answered seems to satisfy.
  - 2026-12-03, ledger, Claude Code 2.1.332, Opus 5.5, wave size 6, 9 sections: 6 launches, a 7th once 4 of them had
    reported, then 2 more after a notice. At most 3 extractors ran at once.
  - 2026-12-04, ledger, 2.1.336, 33 pieces: launch messages of 6, 4, 4, 4, 4, 4, 4 and 3, each made once as many
    earlier extractors had reported. One probe at the start and one at the end, and the report said «tandas de 6».
    Every Agent call streams a brief of about 2,700 characters, about 7 s, so at most 2 extractors ran at once.
  - Both builds gave no line on what they were building, though the command asks for one.
  - The 2026-11-22 and 11-23 builds in the n1 project (2.1.330, Opus 5.5, 138 and 69 extractors) waited for each
    wave: 6 launches, the notices, the end of the turn, then the next 6. The wave text is unchanged since then.
  - The eight headless check runs of 0.36.0 (WSL, 2.1.316, Sonnet orchestrators) waited for each wave too. In
    each, the first launch used the template's bare `kg-extractor` and was refused («Agent type 'kg-extractor' not
    found»), then launched again as `burgess:kg-extractor`. In the field all 1,175 launches since 2026-11-20 used
    the full name.
  - When I re-verified the open items on 2026-12-04 I counted 0.36.0's live check among the slips. A script that
    read only the transcripts' notices missed the stream's `task_notification` events; I corrected it to the user.
  - The user approved the change on 2026-12-04 («Sí, prepáralo»).
- **Decision:**
  - `kg-build.md` step 1 gets «A launch is not a return (0.36.1)». An extractor has returned when its report is
    back: the call's own result, or its first completion notice. After a wave's calls the orchestrator ends its
    message with a line naming the wave, and launches nothing until every extractor of it has returned. It never
    puts a later section in the place of an extractor that has returned while the rest of its wave runs. The
    progress probe waits for every extractor launched, and a section whose extractor runs is never re-launched.
    `--leads` waits the same way.
  - The first wave's line also says what the build is building: the plan's line (files, sections, wave size and
    where it came from, long sections). The first text asked for that line before the first calls; the live check
    gave it in one of two runs, while the line that ends a wave's message came in every run, so the two were joined.
  - `kg-ground.md` gets the same rule for its waves and its probe. Stage 2 takes its hubs from a probe made once the
    last wave's grounders have returned.
  - `kg-eval.md` 7.1 (both passes before α), `kg-experiment.md` step 4 (every judge before the score) and
    `kg-sources.md` find step 2 (every scout) wait for a return, not a launch.
  - Every `subagent_type` in the commands carries the plugin's name, as `kg-sources.md` has since 0.24.0.
- **Rejected alternatives:**
  - *Bless the rolling launches* (at most `wave_size` running, one launched as each returns): no slower, and each
    new extractor sees more nodes. But it changes what a wave is, which the plan counts (`waves`), the option
    describes and the probe reads. It would also bound nothing an orchestrator writing launches faster could not
    pass. The waves the text has always described stay.
  - *Leave it, since nothing broke:* a probe made while an extractor runs reads its section as still to extract,
    a hub search made before the last grounder returns counts claims with no verdict yet, and a judge score taken
    before a judge writes drops its prompt. The report also described waves that never ran.
  - *Have the engine enforce the waves* (`kg_section` refusing a later wave's section until the earlier ones are
    written or recorded): the engine cannot tell a slow extractor from a lost one, and a build resumed after a
    cancelled request would be blocked.
- **Live check:** headless runs on Windows, 2026-12-04 from 22:18:51 to 22:37:54Z.
  - Setup: Claude Code 2.1.337 (the field's terminal client), `--model opus`, the user's settings, auto mode, with
    Write, Edit, NotebookEdit and `kg_merge` refused. Each arm had its plugin tree as `--plugin-dir` (this branch,
    or main at 0.36.0), a copy of the installed venv, and a fresh project in a temporary folder. What the runs should
    give was declared in a scratch file first, and added to before each new pair.
  - Inputs: the 7-section test note of the end-to-end runs at wave size 2, and cards E1–E13 of the field note
    `frente-E.md`, each turned into a `##` section, at wave size 6.
  - Main, note: it waited for each wave, said nothing before its launches, and probed only at the start and the
    end. 17 edges, $1.02.
  - This branch, note (first text): it said what it would build before its launches, named each wave («Oleada 1 de
    4 en marcha: secciones 1 y 2 de `source.md`»), waited, and probed between waves. 18 edges, $1.12.
  - Main, cards: it waited for each wave and wrote its own wave lines, but said nothing before its launches. 11
    edges, $1.58.
  - This branch, cards (first text): it waited, named each wave and probed between waves, but wrote no line before
    its first calls. 16 edges, $1.72. The text was revised here (above).
  - This branch, cards again (revised text, fresh project): the first wave's message ended with «Voy a construir
    `fichas.md` (en tu carpeta `notas`): 13 secciones, ninguna construida antes, en olas de 6 extractores a la vez (6
    lo diste tú en el comando), así que son 3 olas. No hay secciones largas que trocear. / Ola 1 de 3 en marcha:
    secciones 1 a 6 (E1 a E6).» It waited and probed between waves. 16 edges, $1.69.
  - This branch, `/burgess:kg-ground` in the revised cards' project: its two grounders went as one wave in one
    message, which ended «Tanda 1 lanzada (lotes 1 y 2): espero a que vuelvan los dos verificadores». When one
    returned it said it was still waiting for the other. Once both had returned it probed, and only then launched
    the adversarial grounder on the hub `gpt-5-thinking`. 12 grounded, 4 rejected, 1 counter-edge left unverified;
    $2.34.
  - $9.47 for the six runs.
  - Every run used `burgess:kg-extractor` with no refusal; no permission denial.
  - **Why headless runs cannot show the slip.** In `-p` mode a message's Agent calls start together once the
    message is written: the cards' six results came at 22:25:02, after calls written 6 s apart from 22:24:31. So no
    extractor reports while the orchestrator writes its wave, and main waited too. In the field each call started as
    it was written (its result came 35–60 ms after it), so by the time the sixth was written four had reported, and
    their notices reached the orchestrator's next step. The waiting under that condition is first seen in the user's
    next interactive build.
- **Not done:** a command that launches one agent and needs its report to go on keeps its text: the evaluator, the
  generator, a single annotator pass. It cannot go on without the report, and no slip was seen there.
- **Pinned in:** `tests/test_fix_waves_wait_for_agents.py`, 14 tests, all of which fail on main. Twelve older test
  files that cut a brief out of a command at its `subagent_type` line now cut it at the full name.

## The first wave's line comes first, even after early notices (2026-12-05)

- **What it answers:** the first field build on 0.36.1 (2026-12-04, the first test project, Windows, Claude Code
  2.1.337, Opus 5.5, an interactive session).
  - 0.36.1 moved what the build is building into the line that ends the first wave's message, after a line asked
    for before the first calls had been skipped in one of two headless checks.
  - The build waited for every wave. But its first message after the first wave's six calls opened with «Cinco de
    seis extractores de la primera ola han vuelto; queda §1 de «mecanismos-ia-clasica»». It never said what it was
    building (one file's long section cut into 34 pieces, 35 sections in 6 waves, the wave size from the option)
    until its report.
  - The cause is the interactive client: each Agent call starts as soon as it is written, about 7 s apart, so by the
    end of the sixth five extractors had reported, and their notices came with the orchestrator's next step. The same
    night's `--leads` run (two calls) said its line at once, since no notice had come back yet. A headless run never
    meets the case, because there a message's calls start together once it is written.
  - The user asked for the fix on 2026-12-05 («vale, arréglalo»), after I had called it cosmetic and not offered it.
- **Decision:** a bullet of its own in `kg-build.md` step 1. The first wave's line comes first even when notices
  have come back by then: say what you are building, then answer the notices. Leads mode's line says the same.
  The field case is stated with the 0.36.1 one.
- **Rejected alternatives:**
  - *Ask for the line before the first calls again:* skipped in one of two headless checks, and in both field
    builds before 0.36.1.
  - *Have the engine return a ready-made line in the plan:* the plan already holds every fact the line needs. What
    went wrong is when the line is written, not what it says.
- **Live check:** two headless builds on Windows, 2026-12-05 from 10:18:48 to 10:23:40Z.
  - Setup: Claude Code 2.1.337, `--model opus`, the user's settings, auto mode, with Write, Edit, NotebookEdit and
    `kg_merge` refused. Each arm had its plugin tree as `--plugin-dir` (this branch, or main at 0.36.1), a copy of the
    installed venv, and a fresh project holding the 7-section test note of the end-to-end runs. Each ran
    `/burgess:kg-build 6`. What the runs should give was declared in a scratch file first.
  - The case cannot happen headless: a message's calls start together once it is written, so no notice comes back
    before the orchestrator's next text. The runs' appended note asked for one `Start-Sleep -Seconds 30` right after
    the first wave's calls, to let the first extractors report first. Claude Code refused it in both runs («Blocked:
    standalone Start-Sleep 30 … Do not chain shorter sleeps to work around this block»). A Monitor or a background
    wait does not hold the orchestrator, and the guard was not worked around.
  - With no notice before their first text, both arms said what they were building first. main: «Construyo el
    grafo a partir de `source.md`… 7 secciones… Lanzo 6 extractores a la vez, el número que escribiste en el
    comando, así que el trabajo va en 2 tandas». This branch: «Estoy construyendo `source.md` (en `notas/`): 7
    secciones, todas nuevas, en olas de 6 (tamaño dado en los argumentos), así que son dos olas». Both waited for
    each wave and launched by the full name. $1.39 and $1.11, no permission denial.
  - So the check shows only that this branch does not regress. The case itself is first seen in the user's next
    interactive build with more than one wave.
- **Pinned in:** `tests/test_fix_first_wave_line.py`, 3 tests, all of which fail on main.

## The plugin says what a build is building (2026-12-05)

- **What it answers:** the first field build on 0.36.2 (2026-12-05: `--again fronteras-de-centralizacion.md` in the
  first test project, on Windows with Claude Code 2.1.337 and Opus 5.5, in an interactive session).
  - 0.36.2 asked for the first wave's line first, even when notices had come back by then. The build waited for
    every wave. But its first text after the first wave's calls answered three reports («§1 sin nada nuevo
    (registrada); §2 y §3 escribieron 2 aristas cada una»), and it said what it was building only in its report, as
    on 0.36.1.
  - I then prepared a version that asked for the line in the message that makes the wave's calls, before the
    first of them, so that it would come before any notice could. Four headless checks failed (Claude Code 2.1.337,
    Opus, two runs before and two after a revision). Each time the first wave's line was in the model's thinking,
    and its reply held only the calls. Later waves wrote their line as reply text. Saying «not in your thinking»
    changed nothing. The user discarded that version («Descártala»), and I recorded the limit as accepted.
  - The user asked whether it could be fixed («no se puede solucionar esto?»). I proposed a hook that shows the
    line, and the user asked for it («Sí, prepáralo»).
- **Decision:** the engine writes the line, and the plugin shows it.
  - `kg_build_plan` adds `announce` (`KGEngine._announce`) to a first plan, one with no `since`, that has at least
    one wave. It names:
    - the files to extract;
    - the sections, and how many of them changed, or that `--again` reads them again;
    - the waves, the wave size and its origin;
    - the pieces of each long section.

    A leads plan counts its leads and their sections. The line is in English, like the engine's other messages, and
    leaves through the egress scrub with the rest of the plan.
  - `hooks/build-line.mjs` is a PostToolUse hook on `mcp__plugin_burgess_burgess__kg_build_plan` alone, an exact
    matcher. It prints `{"systemMessage": announce}`. Claude Code shows a hook's `systemMessage` to the user, not
    to the model, when the tool returns, before the orchestrator's next message.
    - The hook is pure Node and makes no engine call.
    - It is silent on anything unexpected and always exits 0.
    - A 4 s guard keeps it under its 5 s cap.
  - `kg-build.md` no longer asks the orchestrator for that line. The plan's `announce` reaches the user without
    the orchestrator, which is told not to repeat it. The 0.36.2 bullet goes too. The line that ends each wave's
    message stays, since only the orchestrator knows which wave it has just launched.
  - Before writing it, a probe on Windows (Claude Code 2.1.337, `--plugin-dir`, headless) checked the three facts
    the fix rests on:
    - the matcher fires on the plugin's MCP tool;
    - the hook's input holds `tool_input` and the tool's result as content blocks (`[{type: "text", text: <the
      plan's JSON>}]`);
    - the `systemMessage` reaches the stream as a `system/informational` event, «PostToolUse:
      mcp__plugin_burgess_burgess__kg_build_plan says: …».
- **Rejected alternatives:**
  - *Ask the model for the line in other words.* Asked for after the calls, the line competes with the notices: it
    gave way to them in the field on 0.36.1 and 0.36.2. Asked for before the calls, it stays in the thinking (four
    checks out of four).
  - *Hand the line to the model as `additionalContext`, or as a block reason.* Both reach the model, not the user,
    and would only ask it once more to say the line.
  - *Have the hook compose the line from the plan.* That would repeat the plan's reading in Node, so a change to
    the plan would have to be made twice. The engine already holds every fact, and the tests pin its wording in
    Python. The hook only passes the line on.
  - The 0.36.2 entry rejected a ready-made line from the engine: what went wrong was when the line was written, not
    what it said. With the hook, the model no longer decides when the line is written, so a ready-made line is now
    what the fix needs.
- **Live check:** one headless build on Windows, 2026-12-05 from 12:41:37 to 12:43:12Z.
  - Setup: Claude Code 2.1.337, `--model opus`, the user's settings, auto mode, with Write, Edit, NotebookEdit and
    `kg_merge` refused. This branch's tree was the `--plugin-dir`, with a copy of the installed venv and a fresh
    project holding the 7-section test note. It ran `/burgess:kg-build 6`. What the run should give was declared
    in a scratch file first:
    - one hook message, after the first plan and before the first launch;
    - none after a probe;
    - the line not restated;
    - the waits held.
  - All four held.
    - The stream carried one `system/informational` event, «PostToolUse:mcp__plugin_burgess_burgess__kg_build_plan
      says: Burgess is building source.md: 7 sections to extract, in 2 waves of 6 (wave size from the command
      line).», between the plan's result and the first Agent call, 8 s later.
    - The session transcript keeps it as a `hook_system_message` attachment at the plan's return. The hook took
      111 ms. The two probes (`since`) showed none.
    - The orchestrator's first text named the wave alone («Ola 1 de 2 en marcha: secciones 1 a 6 de
      `source.md`.»), and its report said what was built.
    - It waited for each wave: no launch while an extractor ran, and a probe between the waves. It launched
      `burgess:kg-extractor` only and wrote 28 nodes and 16 edges, all accepted. $1.31, no permission denial.
  - After the run the hook was changed to exit only once its line is written, since on macOS a write to a pipe can
    finish after the call returns. That version was run under Windows Node in three ways, and it gave the line or
    stayed silent as it should:
    - on a payload of the probe's shape carrying an `announce`;
    - on a 700 KB plan;
    - with its input held open, which it ends at 4 s.
  - How the interactive client draws the line is first seen in the user's next build. A headless run cannot show
    it.
- **Pinned in:** `tests/test_fix_build_line_hook.py`, 21 tests (the engine's line, the hook run under Node, its
  registration and the texts), all of which fail on main. `tests/test_fix_first_wave_line.py`,
  `tests/test_fix_waves_wait_for_agents.py` and `tests/test_feat_long_section_subsections.py` follow the new wording.

## A section with many subsections is planned at them too (2026-12-05)

- **What it answers:** the user's request to review `/burgess:kg-build --leads` and `/burgess:kg-ground` in the first
  test project (2026-12-05, 18:18–18:24Z, Windows).
  - The adversarial grounder noted that `solvers-sat-smt` lacks the weaknesses its section states. The orchestrator
    offered `--again` of the whole note (39 sections). I advised against it: it re-reads 34 pieces built the day
    before, and it gives each mid-size section one extractor again.
  - I measured read-only, with the engine's own cut and span matching:
    - the note's long §4, planned at its `###` since 0.36.0, holds 2.3 edges per piece;
    - its «3. Estructuras de representación» (13.4K, 10 `###`) holds 4 edges and «5. Herramientas…» (8.6K, 6) 2;
    - another note's «1. El proceso, fase a fase» (6.3K, 8) holds 1 edge, and «La forma estándar…» (9.0K, 4 and an
      intro) 1.
  - The 0.36.0 entry turned down cutting every section with `###` subsections, whatever its length, because a short
    list costs one extractor per card for little. It also noted that coverage hides the gap: one quoting claim
    covers a section.
  - I offered a study that separates the cut from the rules the field sections were built under, and the user asked
    for it («Sí, estúdialo»).
- **The study** (2026-12-05, 19:05:39–19:12:10Z).
  - Material: a test note with byte copies of those four sections, and a «Fuentes» list the plan skips. Herramientas
    was copied without the paragraph I had added for 0.36.3's field check.
  - Arms: the same 0.36.3 tree in two detached worktrees, differing only in `LONG_SECTION_CHARS`.
    - A kept 20,000, today's cut, so its 4 sections stayed whole.
    - B used 5,000, which cut them into 29 pieces.
    - Setup: WSL headless, Claude Code 2.1.316, a Sonnet orchestrator, and the extractors (Sonnet) and grounders (Opus)
      their frontmatter names. Each arm ran `/burgess:kg-build`, then `/burgess:kg-ground`, in a fresh project, one
      run per arm. Ten expectations (E1–E10) were declared in a scratch file first.
  - Results:

    | | A (whole) | B (pieces) |
    |---|---|---|
    | extractors | 4 | 29, in 5 waves, each waited for |
    | claims written | 11 | 39 |
    | grounded / rejected | 11 / 0 | 38 / 1 |
    | attack edges grounded | 2 | 12 |
    | build / ground | $0.80 / $0.73 | $2.28 / $1.80 |
    | per grounded claim | $0.14 | $0.11 |

    Per section (the field's edges, then A's and B's grounded claims):
    - Estructuras: 4, 4, 21;
    - Herramientas: 1, 1, 5;
    - El proceso: 1, 3, 9;
    - La forma estándar: 1, 3, 3.
  - Most of the gap is the cut, not the older rules. In Estructuras, A wrote the field's own four claims. Over the
    four sections, A added 4 claims to the field's 7, and B 27 more.
  - The gain came from the three sections that list parallel items: 10 structures gave 5 times as many claims, 6
    tools 5 times, 8 short phases 3 times. Four subsections of prose gave as many either way.
  - B's 10 extra attacks are the limits those lists give their items: frames, Bayesian networks, STRIPS/PDDL,
    generative grammars and LP/MIP.
  - B's one rejection was a node reused across pieces. The extractor of one phase wrote an LLM agent's remedy onto
    `descomposicion-de-tareas`, a node written from the HTN subsection.
  - A had one boundary REJECTED, `span-not-in-named-source`, a misquote.
  - 8 of B's 29 pieces were recorded as holding no edge, 3 of them phases (E9).
  - E8 missed in the cheap direction: B's build cost $2.28, against $2.6–3.5 expected.
  - The user approved the change on 2026-12-05 («Sí, prepáralo»).
- **Decision:**
  - `sources._cut_at_subsections` holds both rules. A `##` section is planned at its `###` subsections when it has
    either:
    - `LONG_SECTION_CHARS` (20,000) characters or more and two or more `###` subsections (0.36.0);
    - `MANY_SUBSECTIONS_CHARS` (6,000) or more and `MANY_SUBSECTIONS` (6) or more.
  - `_long_section_parts` asks it. Everything downstream goes piece by piece as for a long section, with no change of
    its own: the plan's numbering, `kg_section`, coverage, edgeless records, the read ledger, the twin check, leads
    and the ground views. The plan's file `note` names both rules, and `long_sections` lists both kinds.
  - Six, because the one section with four gained nothing, and none with five was measured. 6,000, because «El
    proceso» (6.3K, eight subsections of 272 to 2,095 characters) gained 3 times while 3 of its 8 pieces held
    nothing. No shorter section was measured.
  - `KGEngine._announce` keeps one sentence for a single cut section, without «long». Two or more cut sections share
    one sentence: it counts their pieces («All of them» when every section to extract is one) and names the first
    three, each with its pieces to extract. On the study note B's line ran to five sentences, and the first test
    project's next build cuts six more sections.
  - A plan with one section to extract, changed since it was built, says «changed since it was built». This is the nit
    left from 0.36.3's field build, which read «1 of them changed since they were built».
  - The command, the tools reference and ARCHITECTURE.md name the rule. The extractor's contract does not change: a
    piece is a piece.
- **Rejected alternatives:**
  - *Lower `LONG_SECTION_CHARS` alone*, as B did with 5,000: it also cuts the section of prose that gained nothing,
    and every short list of two or three `###`, the case 0.36.0 turned down.
  - *Five subsections:* not measured. In the first test project it adds «Precedentes» (6.7K, 5): 6 more pieces, 4 to
    extract.
  - *8,000 characters:* it leaves out «El proceso» (6.3K), which gained 3 times.
  - *`--again` of the sections:* it reads each whole again, and arm A shows that gives back what the field has.
  - *A criterion on subsection size, or on items against prose:* not measured. The count of `###` separates the four
    sections measured.
- **What the upgrade does to the field projects.** These are the plans on copies, with this engine and with 0.36.3,
  with no model and the field's wave size of 6.
  - The first test project: 126 sections → 178.
    - Six sections are newly cut into 48 pieces (pieces, then pieces to extract):
      - «1. El proceso, fase a fase»: 8, 7;
      - «6. Automatizar la transición»: 6, 2;
      - «Mecanismos por familia»: 11, 8;
      - «Prevención en el generador frente a comprobadores»: 7, 5;
      - «3. Estructuras de representación»: 10, 7;
      - «5. Herramientas e implementaciones de referencia»: 6, 5.
    - The plan, which offered nothing, now has 34 sections to extract in 6 waves. None of them is a covered piece
      marked changed.
    - The «Fuentes» list of «Cómo se desarrolla software…» is cut too, into 11 pieces, all skipped as a reference
      list (`sections_skipped` 6 → 16).
  - The notes project and n1: the same plan as on 0.36.3.
- **Live check:** one headless run of this branch, 2026-12-05 from 19:35:23 to 19:40:48Z.
  - Setup: as the study's arms (WSL, Claude Code 2.1.316, a Sonnet orchestrator, the models the frontmatter names).
    This branch's tree, copied, was the `--plugin-dir`, with a fresh project and the same byte copy of the study
    note. It ran `/burgess:kg-build`, then `/burgess:kg-ground`. What the run should give (E1–E8) was declared in a
    scratch file first, and all held.
  - The first plan had 26 sections (E1): 24 pieces of the three lists, «La forma estándar…» whole and «Fuentes»
    skipped. That left 25 to extract in 5 waves of 6, and `long_sections` named the three.
  - The stream carried one hook message, the declared line word for word (E2). The orchestrator's first text named
    the wave alone («Ola 1 de 5 en marcha: secciones 1–6 (3.1 a 3.6).»), and it waited for each wave before the next
    (E6).
  - 25 `burgess:kg-extractor` launches wrote 35 claims, all ACCEPTED, with no boundary REJECTED. 6 pieces were
    recorded as holding no edge, two of them phases (E8). The build cost $2.15 and took 4 min (E7).
  - Three grounders judged the 35: 34 grounded and 1 rejected `wrong-node`, with a lead (E5). The rejected claim is
    `e_ontologias__defends-against__necesidad-de-semantica-formal-precisa`: its passage names one of the three needs the
    target node bundles. No node had three live claims, so no adversarial pass ran. The ground cost $1.76 and took
    1.5 min (E7).
  - Grounded claims per section: Estructuras 18, Herramientas 5 and El proceso 9, so 32 in the three cut sections
    (E3), against B's 35 and A's 8; «La forma estándar…» 2 (E4). 9 attacks were grounded.
  - Neither run had a permission denial.
- **Not done:**
  - Some covered pieces come back once as changed, with their first paragraph shown as new: a piece whose `###`
    heading has text right under it, of a section read whole before the cut.
    - The cause: the read record of the whole section joined that heading to the paragraph under it. A heading
      starts a unit in `buildplan.section_units`, and only a blank line or another unit start ends one. A piece's
      own heading is not a unit.
    - None of the field notes has such a piece. All 165 `###` headings of the first test project are followed by a
      blank line, the notes project's by list items (units of their own), and n1 has none.
    - Making a heading a unit of its own would change no unit of the 813 field section texts. A record written before
      that change would still hold the joined unit, so the change alone would not help.
  - One run per arm on four sections, and no section of five subsections measured.
  - The line names up to three files in full, as since 0.36.3. That keeps the first test project's line at about 570
    characters.
- **Pinned in:** `tests/test_feat_many_subsections.py`, 23 tests. Against main, with the two new constants stubbed, 16
  fail. The other 7 pin what must not change:
  - the constants;
  - a section with fewer than six subsections under 20,000 characters stays whole (three shapes);
  - a section with six subsections under 6,000 characters stays whole;
  - a `####` heading is no subsection, and a file planned at `###` is not cut;
  - two changed sections of three keep their words.

  `tests/test_fix_build_line_hook.py`, `tests/test_feat_long_section_subsections.py` and
  `tests/test_fix_waves_wait_for_agents.py` follow the new wording.

## An edited note wakes and flags by the text it gained (2026-12-06)

- **What it answers:** the fix of a contradiction in a field note (2026-12-06, the first test project).
  - The adversarial grounder of the 0.37.0 ground found that the note «Del LLM generalista…» says the hidden test set
    is not looked at during iteration (two places) and that it is checked every few iterations (two others). On the
    user's request I rewrote the two sentences in the project's copy of the note: a validation set every few
    iterations, the hidden set only at the end.
  - Before editing, I read the next plan on a byte copy of the project. No live claim cited the two sentences, but the
    next `/burgess:kg-ground` would have woken 112 of the 120 ideas waiting for a source. An earlier field pass had
    re-judged 76 ideas woken the same way, and all 76 were recorded unsupported again.
  - I offered to wake an idea only by what changed, and the user asked for it («Sí, prepáralo»). Preparing it, I found
    that the same edit also flags 78 rejected items for re-examination at the next projection, which I had not told
    the user: 66 nodes and span-less edges, and 12 claims quoting the note.
- **Decision 1: an edited note wakes a waiting item by the text it gained since the item was recorded**
  (`KGEngine._edited_note_forms`).
  - The new text is the paragraphs no build has read yet, in sections a build has read, and those a build read first
    after the record. That is the rule `_new_text_view` has used for a gone claim since 0.28.3, now one function,
    `buildplan.unread_units`, with `read_after` (moved from `KGEngine._read_after`) and `file_units`.
  - A note counts as edited when the record lists its old text. Each note new to the record that the ledger knows must
    have an old hash of its own among the hashes the record lists and no usable file has now. When there are fewer,
    every new file is read whole, as through 0.37.0: a note may have been added since, or made usable by a looser
    policy. A note the ledger holds nothing of, and a registered copy, are read whole too. A copy is never edited,
    since the registry leaves out one whose text no longer matches its record.
  - The record is threaded to the test from the plan, from `kg_source_find` and from `_waiting_items` (the
    registration report's `comes_back`), so the three agree.
- **Decision 2: a projection flags a rejected node or span-less edge by the paragraphs no file held at the previous
  projection** (`Projector._new_source_texts`).
  - Each projection stores its files' paragraph digests (`source_file_units`, over `groundplan.text_units`, the
    paragraphs the bearing test reads). A paragraph moved from another file is not new, as a renamed file is not
    (review-r8-12).
  - An index written before stores none. Its first projection after a change reads the ledger of sections read,
    measured from the previous projection's time; a file the ledger holds nothing of is read whole.
  - A claim quoting the changed file keeps the 0.14.4 rule: any edit of its file flags it. That entry chose it on
    purpose («the context a verdict read may have changed») and left per-section change detection for when edits
    proved noisy. Holding it to three words of the new paragraphs would flag 2 of the 12 on the copy. That is a
    change of a recorded decision, so it is left to the user.
- **Why the record's own hashes, not times.** The first draft read a note as edited when the evidence policy had not
  been saved since the record and the ledger had a record of the note that old. On the copy that sent 37 ideas to the
  whole note: 38 records are older than the policy's last save (2026-11-22, a save that changed no note's usability)
  and 44 older than the note's first ledger record (2026-12-04, a baseline). The hashes a record lists say what it was
  judged against, whenever the ledger began.
- **Rejected alternatives:**
  - (a) *Store the names of the usable files in each new record.* Exact for new records, but an idea keeps its record
    while it waits, and the field's waiting records are old, so the hash count would still be needed. One rule.
  - (b) *A ledger of every file version's paragraphs.* Exact for waiting items too, but one more file of engine state,
    and the old records would still need the count.
  - (c) *The ledger of sections read for the flags too.* A section added and read by a build between two projections
    would never flag: the projection that sees the change runs before the build reads it, and the next sees no change.
  - (d) *Count a section no build has read as new text for a wake.* Seven sections of three field notes (122
    paragraphs) are recorded as holding no edge, and the ledger of sections read has no record of them, so they would
    count at every edit of their notes.
- **Accepted trade-offs:**
  - A paragraph that was in the note but unread when the item was recorded counts as new, once. On the copy one idea,
    recorded on 2026-11-22, wakes by a table row a build first read on 2026-12-04.
  - A new section wakes nothing until a build reads it. It flags a rejected item at once, since the projection knows
    the paragraphs it saw before.
  - The count can misread one case: a note made usable by a change of its own level while another usable file was
    removed since the record. The note is then read for new text only, so its old text wakes nothing.
  - Text the ledger's baseline took counts as old, whenever it was written.
- **Checked on field data:** a byte copy of the first test project with the edit, and a copy of the field's derived
  index, written before the edit (2026-12-06 00:04:42Z). No model, this engine and 0.37.0 on the same copy.
  - 0.37.0: 112 ideas woken, 78 items flagged (59 span-less edges, 7 nodes, 12 span-file claims), 197 items in 18
    batches. This engine: 3 ideas woken, 20 flagged (7 span-less edges, 1 node, the same 12 claims), 30 items in 3
    batches. The 7 counter-edges of the last attack are queued in both.
  - The three ideas: c1f (a hidden test battery) by the rewritten Fase 5 paragraph, c5a by the rewritten paragraph of
    «Versión mínima viable», and c4l by a «Vocabulario» table row.
  - Plan 0.4 s against 0.6 s; the projection 0.5 s in both. The stored digests: 16 files, 2,297 paragraphs, 46 KB.
- **Pinned in:** `tests/test_fix_edit_wakes_new_text.py`, 21 tests. Against 0.37.0, 10 fail: the field case for a wake
  and for a flag, text read before the record, the count with two new notes, a new section's wake, `kg_source_find`
  and `_waiting_items`, a moved paragraph, the stored digests, an old index read by the ledger, and the reference.
  The other 11 pin what still wakes or flags: new text, text read after the record, a note added or made usable, no
  ledger, a new section's flag, a claim of the edited note. `test_fix_changed_sections.py`'s ledger reader test now
  expects the titles `read_units` keeps.

## A claim quoting an edited note is flagged only where the edit bears on it (2026-12-06)

- **What it answers:** the choice the 0.37.1 entry left to the user.
  - Under the 0.14.4 rule, any edit of a file flags each rejected or failed claim quoting it. The field's edit of
    2026-12-06 (two sentences of «Del LLM generalista…») flagged all 12 claims quoting the note. The field's 0.37.1
    ground then re-judged them, and all 12 rejections stood.
  - I offered to flag such a claim only where the edit bears on it, as a change of a recorded decision, and the user
    asked for it («Prepara el cambio»).
- **Decision 1: a change to the file a rejected or failed claim quotes flags it only where the change bears on it**
  (`Projector._span_file_bears`). That is, when:
  - its span is no longer in the file, so the text its verdict judged is gone. A grounded claim in that case is
    0.27.0's `span_gone`; a rejected one keeps its state and comes back flagged;
  - new text lies in the section that holds its span (`sources.plan_sections`, the section `KGEngine._span_context`
    shows its grounder), so the context its verdict read changed. This is 0.14.4's rejected alternative (b),
    per-section change detection, left «for when file edits prove noisy»;
  - or new text anywhere in its file shares `BEARING_WORDS` (3) of the words of what it claims (`_claim_words`), the
    bar of a node or a span-less edge. That text may state it, and its grounder is shown it as `since_rejection`
    (0.33.0).
  - When nothing tells a file's new text from its old (no stored units, and nothing of the file in the ledger of
    sections read), any change bears, as through 0.37.1.
  - A section's text is found in its file verbatim, except where `str.splitlines` cuts at a line break the file does
    not write as one (a form feed, U+2028). Such a section spans the whole file, so new text in it flags every claim of
    the file.
- **Decision 2: new text is told by the ledger's units, not by paragraphs.**
  - Each projection stores the digests of its files' units (`source_units`): those `buildplan.section_units` cuts each
    planned section into (a paragraph, a list item, a table row), and those of the text before the first section
    (`Projector._units_of`).
  - 0.37.1 stored paragraphs (`source_file_units`, over `groundplan.text_units`). A numbered list with no blank line
    between its items was one paragraph. On the copy, the rewritten list item made 1,602 characters new, and the
    list's old items met two more claims' bar with «puede», «ejemplos» and «modelo»: 4 span-file flags instead of 2,
    and one more source-set flag (9 instead of 8).
  - The ledger path already read units, so the two paths now agree.
  - An index holding 0.37.1's paragraphs reads the ledger once, as one from before 0.37.1 does. The projection that
    writes the units drops the old row. Paragraph digests cannot be turned into unit digests, since a paragraph's
    digest is not its units'.
- **Why the section, not the excerpt.** A grounder is shown `span_excerpt` of the section, a window around the span.
  The rule reads the whole planned section, which holds the window, so a change the grounder will see always flags.
  The planned section is also what the claim was extracted from. A long `##` section cut at its `###` (0.36.0, 0.37.0)
  gives the piece, as `_span_context` does.
- **Rejected alternatives:**
  - (a) *Keep the 0.14.4 rule.* A grounder re-judges every negative claim of a note at each edit of it: 12 for a
    two-sentence edit, all rejected again in the field.
  - (b) *The word bar alone, as for nodes and span-less edges.* It flags the same 2 on the copy: the GEPA claim
    shares 7 words with the rewritten item, and the claim whose span the edit removed shares 5 with the rewritten
    paragraph. But an edit of a claim's own section that does not repeat its words changes the context its verdict
    read: a caveat next to the quoted figure, a negation. 0.14.4 kept its rule for that case.
  - (c) *The section alone, without the word bar.* A sentence written elsewhere in the file that states the claim
    would never flag it. 0.33.0 shows a flagged claim's grounder that text, but only a flag brings the claim back.
  - (d) *Keep the paragraph digests and cut a list paragraph at its items.* That would be a second unit rule next to
    the ledger's, for the same text.
- **Accepted trade-offs:**
  - Text removed from a span's section, with nothing new written there, flags nothing. What is left holds the span as
    its verdict read it, though its context shrank: a removed caveat that made a rejection right goes unseen.
  - `PROJECTION_RULES` stays "5". A flag already stored stays until a verdict answers it, as at 0.24.5 and 0.37.1.
    The field project has none open.
- **Checked on field data:** a byte copy of the first test project with the edit (its canon from before the 0.37.1
  ground), its index projected from the note as it read before the edit. The field's own pre-edit index was rewritten
  by that ground. No model.
  - 2 of the 12 claims flagged: `conjunto-oculto attacked-by conjunto-oculto-cada-pocas-iteraciones`, whose span
    «Cada pocas iteraciones, comprueba el conjunto oculto» the edit removed, and `bucle-de-mejora-automatizado
    approximates gepa`, whose span lies in the rewritten item. 8 others flagged (7 span-less edges, 1 node), all
    among the items the field's 0.37.1 ground judged.
  - The stored units and the ledger give the same new text: the rewritten Fase 5 paragraph and item 4 of «Versión
    mínima viable con pocos recursos».
  - The next `/burgess:kg-ground`: 20 items in 2 batches (7 counter-edges, 3 woken ideas, 10 flags), against 30 in 3.
    Plan 0.33–0.36 s (0.4 s on 0.37.1), projection 0.3 s, the flag pass 0.06 s. The stored units: 16 files, 3,053
    units, 61 KB (46 KB of paragraphs in 0.37.1).
- **Pinned in:** `tests/test_fix_span_file_new_text.py`, 13 tests.
  - Against 0.37.1, 8 fail: an edit of another section, text removed, a rewritten list item (the claim and an idea),
    the stored units, a section not found verbatim, the two upgrade tests, and the reference.
  - The other 5 pin what still flags: new text in the span's section, a span gone, new text that states the claim, a
    new list item that states an idea, and an edit with no way to tell its new text.
  - In `test_fix_edit_wakes_new_text.py`, the claim test now edits the claim's own section, the stored-key test reads
    `source_units`, and `_forget_units` drops it.

## The view keys every state, and a node's verdict is a badge (2026-12-06)

- **What it answers:** the user asked whether the legend of the view `/burgess:kg-view` renders still matches what
  a project holds («mira si la leyenda de la vista … coincide con el estado actual del proyecto»).
  - Checked at 0.37.2. The HTML legend last changed in 0.15.2; the report's had not changed since the foundation
    commit (7bf43db). Four gaps:
    - `obsolete` (0.27.0) had no key. The template knew only `FAILURE_STATES`, so it drew an obsolete edge dashed
      grey, as an unverified one, and let it spring its ends together, while `projector._live_subgraph` ranks none of
      them. The template's own comment called its layout «the last geometric surface to agree with
      `_live_subgraph`». In another test project, its one obsolete edge was the only dashed line of a graph with no
      unverified edge.
    - A node's verdict had no channel: `_render_data` passed no node state. In the first test project 4 grounded and
      8 rejected nodes (clichés and compressions) looked like the 784 unverified ones.
    - The report's legend, which says it mirrors the HTML, lacked 0.15.1's lighter inferred line, and its counts
      printed «obsolete 1» with no key.
    - Both legends listed `hypothesized` among the states. It is a provenance, drawn dotted blue only while an edge
      is unverified.
  - I offered a 0.37.3 with the two `find` fixes the field run of 2026-12-06 had queued for the next release, and the
    user asked for it («Sí, prepárala»).
- **Decision 1: an obsolete edge is a brown double line, and the layout springs only live edges.**
  - `springLinks` is `links.filter(isLive)`. `isLive` reads `NON_LIVE_STATES`, which `export.build_html` writes from
    `model.NON_LIVE_STATE_VALUES` as it writes `FAILURE_STATES` (review-r5), in the same single-pass substitution
    (review-r7). The layout's set and `_live_subgraph`'s now come from one place.
  - The line is brown (`#8d6e63`), 1 px, drawn twice, 1.4 px either side of the centre line. A double line is the one
    pattern no other state and no provenance uses, and CSS draws it in the legend (`border-top-style: double`), so
    the swatch is the line.
  - It has a checkbox of its own, on by default, which hides it from the draw only, as the failed one does.
  - `edgeStyle` names the state literally. The injected set decides what pulls; a style per state needs the state's
    name anyway.
- **Decision 2: a node's state is a badge, and its tooltip names it.**
  - The badge is a dot of radius 3.5 with a white rim, at the node's upper right. Its colour is the one the state
    gives an edge's line: green grounded, red rejected or failed, brown obsolete. An unverified node has none, since
    most nodes are never judged, and a badge on each would mark nothing.
  - `_render_data` passes each node's `epistemic_state`. A dangling endpoint, drawn as a placeholder, has none.
  - Why a new mark: a node's channels were all taken. Fill opacity is `provenance`, the border is `authored_by`, size
    is degree, the gold ring is the bridge. A badge is the one channel that collapses no axis into another.
- **Decision 3: the report's summary counts nodes by state over the derived rows, not through `kg_metrics`.** The
  rest of the report reads the same rows. `kg_metrics`'s default answer keeps the shape it has had since 0.19.0
  (`tests/test_fix_perturb_leak_check.py` pins its keys), and a model reads that answer.
- **Decision 4: the two `find` fixes are text.**
  - The totals of `/burgess:kg-sources find` give `waiting_total` minus the items searched. With a focus,
    `waiting_total` counts only the items it matches, and the text says so.
  - A scout that probes a page holding only a work's citation probes the work's DOI page or its publisher's page, and
    gives that page, not the record, as the one to save.
- **Rejected alternatives:**
  - (a) *The node's state in the tooltip only.* This was offered as the smaller change. A state shown only on hover
    is never seen across a graph: finding the 12 judged nodes among 796 would take a hover on each.
  - (b) *Colour a node's border by its state.* The border is `authored_by`'s channel. Using it for the state would
    collapse two axes into one channel, which the razor of independent channels forbids.
  - (c) *Hide obsolete edges with the failed checkbox.* An obsolete claim is superseded, not refuted: it is not
    negative memory (§1.7), and one checkbox for both would key it as a refutation.
  - (d) *Leave obsolete edges in the layout.* A superseded relation would spring together two nodes the graph no
    longer ties. That is the reason failed edges pull nothing.
  - (e) *Add node counts to `kg_metrics`.* See decision 3.
- **Accepted trade-offs:**
  - In a dense graph a badge is small. Among the first test project's 796 nodes the 12 badges take zooming to find;
    the view zooms, and a badge scales with it.
  - Relations still have no channel: a grounded `attacked_by` is as green as a grounded `grounds`. Not changed.
- **Checked on field data:** copies of the first test project and another one, rendered by 0.37.3 without a model and
  opened in Chrome headless:
  - The obsolete edge is a brown double line, and with no spring its two ends no longer sit together.
  - A page holding only the first test project's 12 judged nodes and their neighbours (34 nodes, 35 edges), read back
    from the browser after the layout: 12 badged nodes inside the frame, 4 green (`o1`, `o3` and the two grounded
    compressions) and 8 red.
  - The reports read «Nodes by epistemic_state: grounded 4, rejected 8, unverified 784», and «unverified 67» for the
    other project.
  - The `find` text has had no field run.
- **Pinned in:** `tests/test_fix_view_legend_states.py`, 11 tests, and `tests/test_fix_find_left_and_citation_pages.py`,
  4 tests.
  - Against 0.37.2, all 11 view tests fail, and 2 of the 4 `find` tests: the totals line and the citation page. The
    other 2 pin what the totals line relies on: `waiting_total` less the items listed, and the page the user saves
    being the candidate's address.
  - `tests/test_export.py`'s layout test now pins `links.filter(isLive)`.

## A wake needs a quarter of an item's words, the report splits «unverified», source appendices are left out (2026-12-07)

- **What it answers:** the first build of a long report in the first test project.
  - On the user's request («Sí, cópialo») I copied their 200 KB report on classical AI into the project's notes.
    Read on a copy before the build, the next `/burgess:kg-ground` would have held 76 items: 68 of the 120 ideas
    waiting for a source, woken by the report, and 8 re-examination flags.
  - The report is a note added since the ideas were recorded, so `_new_source_wakes` tests it whole, as 0.37.1 meant.
    The bar (`WAKE_WORDS` = `BEARING_WORDS` = 3) counts any three of an item's words in one paragraph. The paragraphs
    that woke them shared agente (25 ideas), agentes (10), deja, tarea, aunque, queda, mismas, aparece, debajo,
    actual. The median idea met two such paragraphs.
  - I offered to study the bar before the ground, and the user asked for it («Sí, estúdialo»). They then asked for a
    0.37.4 with its recommendation and the «unverified» split queued on 2026-12-06 («Sí, prepárala»). The same
    answer took the skip of the report's source appendices, if its build confirmed what the plan predicted.
  - The plan had predicted that the build would give «Anexo A. Registro de fuentes» (4 pieces) and «Anexo C. Fuentes
    descartadas» to extractors, since `buildplan._REFERENCE_TITLES` matches a source list only by its whole title.
    The user's build (2026-12-07, 0.37.3) did, and each of the 5 extractors recorded its section as holding no edge.
- **The study** (no model; copies of the first test project and of another one, each with its own index):
  - Field history: no wake by words has ever led to a grounding. Every item the first test project ever recorded
    unsupported is still waiting. The other project's 4 groundings after a record came through `found_for` or a
    focused pass. 0.24.5 found the same for flags.
  - Negatives: the 120 waiting ideas against the report; and 1,493 pairs of an idea and a file its last record lists,
    a file it was judged against and found no support in.
  - Positives: 60 ideas against their own section of the export they were pinned from; the 2 `support:` spans that
    quote a passage other than the edge's own; and 682 concepts against the paragraph one of their grounded edges
    quotes, a paraphrase of the concept.
  - Woken or kept:

    | Rule | Ideas × report (120) | Judged pairs (1,493) | Own sections (60) | Supports (2) | Concepts (682) |
    |---|---|---|---|---|---|
    | 3 words (0.24.4) | 68 | 658 | 60 | 2 | 636 |
    | 3 words and 25 % | 4 | 78 | 60 | 2 | 627 |
    | 3 words and 30 % | 1 | 19 | 60 | 2 | 622 |
    | 3 words and 35 % | 0 | 5 | 60 | 2 | 607 |
    | 4 words | 21 | 364 | | | 591 |
    | 5 words | 6 | 149 | | | 533 |

  - Rules that count only rare words (those in at most 1, 2 or 5 % of the corpus's 3,384 paragraphs) did worse: 3, 24
    and 49 ideas woken by the report, and 87, 241 and 487 judged pairs.
  - Shares: the paragraph that woke an idea falsely holds 9 to 19 % of its words (10th to 90th percentile). A support
    holds at least 44 %, and a paraphrase a median of 83 % (10th percentile 33 %).
  - The four earlier field wakes by words hold 14 to 21 %: c3d by the Catfish page (3 of 22 words) and c1f and both
    c5a by the note edit of 2026-12-06. All four were recorded unsupported again.
- **Decision 1: a wake also needs a quarter of the item's words** (`KGEngine.WAKE_SHARE` = 0.25).
  - `groundplan.share_need` rounds the share up, after rounding to nine places so that 0.3 of 10 is 3.
    `rank_units(share=)` raises its `need` to it; scores and order are unchanged, so a share filters units and never
    reorders a grounder's passages. `Projector._bearing_files` passes it on.
  - Both wake paths use it: a file tested whole, and an edited note's new text (0.37.1). So does `_comes_back`, so the
    words a registration reports are those of the paragraph that holds the share. Through 0.37.3 they were the
    best-scoring paragraph's, which may now wake nothing.
  - It changes only items of more than 12 words (`need / share`). `found_for` and `no-words` are untouched.
- **Decision 2: the re-examination flags keep three words.** The report's 8 flags are short items, 10 to 14 words,
  holding 23 to 40 % of them, and a quarter would drop one (an `aprobacion…bridges` edge, 3 of 13 words). The share
  answers a long item meeting three of its words by chance, which none of the 8 shows.
- **Decision 3: the report counts the unverified nodes by provenance, with a line under the count.**
  - The first test project's report reads «unverified 784 (hypothesized 120, span-present 664)». The line under it
    says unverified is not pending. A hypothesized node is a proposal `/burgess:kg-ground` judges on its own, and one
    recorded unsupported waits for a source. Any other node names a concept and is never queued (`kg_ground_plan`
    counts them in `queue.extractor_nodes_not_queued`); its claims are its edges.
  - Provenance rather than a «waiting» count: the report reads the derived rows only, and a waiting count needs the
    unsupported ledger. In the field the hypothesized unverified nodes and the waiting ideas are the same 120.
  - `/burgess:kg-view` gives the count the same way when it gives one.
- **Decision 4: a source register and a list of discarded sources are reference lists, under an appendix's label
  too** (`buildplan._REFERENCE_TITLES`).
  - The new names are `registro de fuentes` and `fuentes descartadas`. Any name of the list may follow an appendix's
    label: `anexo`, `apéndice`, `appendix` or `annex`, a label of up to 4 letters or digits, and a stop, colon or dash.
  - The register is a table of the 155 sources the report cites (reference, DOI, type, level, access, the sections
    citing it). The discard list gives the 96 sources its phases left out, each with its reason. Neither says
    anything about the report's subject.
  - The names stay whole, as 0.29.0 kept `fuentes`. In another test project «Fuentes (fichas)», a section of source
    cards cut into 34 pieces, gave edges in 17 of them, and «Fuentes de error» names a topic.
- **Rejected alternatives:**
  - (a) *Four or five words.* Four still wake 21 of the 68 ideas and 364 judged pairs and keep 591 concepts. Five wake
    6 and 149 and keep 533. The share wakes fewer and keeps more.
  - (b) *Count rare words only.* Worse on both negative sets (see the study), and a word's rarity depends on the corpus
    at hand.
  - (c) *30 or 35 %.* 30 % wakes only c3d, and drops c3a, whose paragraph on production rules shares 6 of its 24
    words, and 5 more concepts. 35 % drops 20 more concepts than 25 %. A quarter is above every false wake the field
    has recorded (at most 21 %) and loses the least.
  - (d) *The share for the flags too.* See decision 2.
  - (e) *Skip every appendix.* The report's three other appendices (a traceability matrix, a glossary, a history of
    corrections) held no edge either, but an appendix's label says nothing about what it holds: a glossary may
    define, a matrix may restate a claim.
  - (f) *Skip any title that names sources.* See decision 4.
- **Accepted trade-offs:**
  - A real support that shares less than a quarter of a long idea's words no longer wakes it: 9 of the 682 concepts'
    paragraphs, and none of the 62 statements and supports. `find` (`found_for`) and a focused pass still reach it.
  - The share is over the item's distinct words, at most 24 (`groundplan.NODE_TERMS_MAX`), so the longest ideas need
    6 words in one paragraph.
  - Two of the four ideas the report still wakes (c3l, c4c) meet their paragraph by coincidence, and a grounder will
    record them unsupported again.
  - A source register whose rows state a source's findings is left out with the rest. `--all` plans it.
- **Checked on field data:** the copy of the first test project with the report added, before the build, with the
  field's own index, this engine, no model.
  - The next `/burgess:kg-ground` holds 12 items in 1 batch instead of 76 in 7: the ideas c3a, c3d, c3l and c4c, and
    the same 8 flags (5 span-less edges, 3 nodes). 116 ideas keep waiting. The plan takes 0.9 s.
  - The report reads «Nodes by epistemic_state: grounded 4, rejected 8, unverified 784 (hypothesized 120, span-present
    664)».
  - The build plan, made on the copy before the build, gives 30 sections in 5 waves instead of 35 in 6, and its line
    names one section built piece by piece instead of two. In the field project the 5 sections stay recorded as
    holding no edge, which leaves them out as well.
- **Pinned in:** `tests/test_fix_wake_share.py`, 17 tests.
  - Against 0.37.3, 11 fail. These cover the field case, a share held by one paragraph rather than the file, the
    words a registration reports, an edit with three common words, the rounding, the unchanged scores, the report
    split and the docs (two tests each), and the length of the test's own idea, measured with `share_need`.
  - The other 6 pin what still wakes or flags: a quarter of the words, a short idea on three, `found_for`, an edit
    with a quarter, a flag on three words, and a report with no unverified node.
  - `tests/test_fix_view_legend_states.py`'s summary test now expects the split.
  - `tests/test_fix_annex_source_lists.py`, 22 tests. Against 0.37.3, 12 fail: the nine titles now left out, the
    pieces of a long register, the plan and the texts. The other 10 pin titles that are still read.

## A note a build read only after an item was judged is not the edited note (2026-12-07)

- **What it answers:** the first test project's `/burgess:kg-ground` after the classical-AI report's build
  (2026-12-07, on 0.37.4).
  - The pass held 53 items. The build's 25 claims were all grounded, the 8 re-examination flags all rejected again,
    and the 20 waiting ideas all recorded unsupported again. I had predicted 4 ideas, measured on a copy made before
    the build.
  - 16 of the 20 woke on paragraphs of the note edited on 2026-12-06 (0.37.1's field case), paragraphs they had been
    judged against, with 5 to 7 shared words, at least a quarter of each idea's. The report woke the 4 predicted,
    c3a, c3d, c3l and c4c (c4c by both files).
  - The cause: `_new_source_wakes` reads a note by its new text only when every note new to the item's record that
    the ledger of sections read knows can stand for an old hash the record lists and no usable file has now. For an
    idea recorded before the edit, the edited note was new to its record and its old hash gone. Before the build the
    ledger knew one new note for that one hash. The build read the report, the ledger knew two notes for it, and
    both were tested whole.
  - I reported it with this fix, and the user asked for it («Sí, prepárala»).
- **Decision: a note counts toward the pairing only if the ledger held some of its text when the item was recorded**
  (`KGEngine._ledger_knew`).
  - The measure is `buildplan.read_after`'s, the one `_edited_note_forms` reads a note's new text by. A unit the
    ledger's baseline took counts as held whenever the baseline was taken: a baseline stands for what a build had
    read. A unit an extraction read first after the record (a write, or a section recorded as holding no edge) does
    not count. A read in the record's own second counts as held.
  - A note every unit of which a build read after the record is tested whole, as a note the ledger does not know has
    been since 0.37.1. Its whole text is new to the item anyway: its new-text forms would be every unit it holds, less
    the sections no build read.
  - The count is unchanged: when the notes the ledger held outnumber the old hashes gone, every new file is tested
    whole.
- **Rejected alternatives:**
  - (a) *Record each usable file's name beside its hash in the unsupported record, and pair by name.* Exact, a note
    made usable by a looser policy included, but only for records written after the release: the field's records
    hold hashes alone, and each would keep the count until its next record. It changes a record's format for a case
    the field has not shown.
  - (b) *Read every note the ledger knows by its new text, with no count.* The count guards against a note a looser
    policy made usable since the record (`test_a_note_a_looser_policy_made_usable_is_read_whole`, 0.37.1). A build
    read that note before the item was judged, so its new text would be empty, and it would wake nothing though the
    item was never judged against it.
- **Accepted trade-off:** a note a looser policy made usable since the record, an old hash gone and a note built
  after the record, all between two records of one item, can pair the wrong note. The note made usable is then read
  by its new text, which is none, and may miss an item it bears on. Exact pairing needs (a).
- **Checked on field data:** a copy of the first test project as it stood just before the ground, made from the
  copy taken before the build and the build's ledgers of sections read and of edgeless sections; this engine, no
  model. 0.37.4 wakes 20 ideas, the fix 4 (c3a, c3d, c3l, c4c), and none that 0.37.4 leaves waiting. The 8 flags are
  the same.
- **Pinned in:** `tests/test_fix_note_known_at_record.py`, 8 tests.
  - Against 0.37.4, 5 fail: the field case (the idea waits before the added note's build and after it), two notes the
    ledger held for one old text with an added note built besides, a baseline taken after the record, the measure
    itself, and the docs.
  - The other 3 pin what still wakes: the edited note's old paragraph read whole without the ledger, an added note
    that states the idea, and the edited note's new text beside an added note.

## A merge keeps the passage of the edge it folds away (2026-12-07)

- **What it answers:** the first test project's merge of `a-estrella-optimo` into `optimalidad-de-a-estrella`
  (2026-12-07 18:10Z, on 0.37.4). The build's report had offered it on the agent's own reading; the engine listed no
  `possible_duplicates`, since the two labels are not twin names.
  - Both nodes had a grounded `enables` edge from `heuristica-admisible`. The kept node's edge quoted §4.1.1 of the
    classical-AI report, «es óptima si la heurística es admisible, es decir, si nunca sobreestima el coste real». The
    folded node's quoted a cell of its §5 comparison table, «Óptima con heurística admisible (A\*)», the only claim
    §5 had given.
  - The merge was sound. One node retired, the two edges became one, still grounded, with its verdict and audit
    unchanged. No edge was left without an end, and the projection's reconcile changed nothing.
  - But `_merge_edge_pair` kept the winner's span and notes and dropped the other span. On a copy, the next build
    planned §5 again as never extracted.
  - That extractor's `known_nodes` (the nodes the section names) held `heuristica-admisible` but not
    `optimalidad-de-a-estrella`. Writing the idea under the kept id would be QUARANTINED `collapses-into-known-verdict`.
    Writing it under `a-estrella-optimo`, as §5's extractor did that morning, was ACCEPTED, and `possible_duplicates`
    stayed empty, since 0.30.0 pairs only nodes one build wrote. The duplicate would have come back unannounced.
  - I offered a one-off repair of the field edge and this fix. The user chose the fix: «prefiero esto que un parche
    que solo sirva para una prueba».
- **Decision: the folded edge's passages stay on the merged edge as `also stated:` segments**
  (`KGEngine._carry_passages`, shared with 0.23.1's `_keep_first_passages`).
  - The passages are its span and the `also stated:` passages its notes held, each unless the merged edge already
    holds it (the same words, in the same file when both name one), at most `ALSO_MAX` beside the span.
  - Coverage (`_span_groups`) counts them as it has counted a claim written again from another section since
    0.23.1, so the section stays covered. A span-gone grounder sees the ones that still verify in `also_present`.
  - The state, verdict attribution, notes and span the merged edge keeps are unchanged, so the audit and the
    reconciler see what they saw before.
  - The folded edge's `support:` and `span was:` segments are not carried: they record its verdict, which the merge
    does not keep.
  - kg_rename's dedup goes through the same pair function and keeps both passages too.
- **Rejected alternatives:**
  - (a) *Record each retired id and send a later write of it to the node it was merged into.* That would close the
    re-coined id even for a section read again because its text changed. But it makes a write land under another id
    than it named, it needs a ledger of merges, and the field merge left no record, so it would not help there either.
    With the passage kept, the read that exposed the gap no longer happens.
  - (b) *Keep the folded span as a `span was:` segment.* That segment means a span the claim no longer rests on
    (0.27.0), and coverage does not count it. The claim still rests on the table cell.
  - (c) *Record the section as read when the merge drops its only claim.* Records of a read belong to the extractor
    that read the section (0.14.1). The claim is stated there, which a passage records truthfully.
- **Not done:**
  - A positive edge between the two merged nodes is still dropped with its passage. It would become a node's edge to
    itself, and no edge that survives states it. Its section can read as never extracted. Not seen in the field.
  - The field's dropped passage cannot be restored by the engine. No canon file holds it, and the stale projection
    that still shows it is disposable, never a source. The next build reads §5 again there.
- **Checked on field data:** copies of the first test project, this engine, no model.
  - The project as merged: 839 nodes, 551 edges, 364 grounded. The next build plans §4.15 (`changed`, as before the
    merge) and §5 (uncovered).
  - The project with the folded node and its grounded edge put back: 840, 552, 365, as the field held before the
    merge. Its next build plans §4.15 alone.
  - The merge replayed on that copy: the same counts as the field's merge. The kept edge keeps §4.1.1's span, its
    verdict time and its notes, and gains the table cell as `also stated:`. The projection leaves the canon as it is.
    The next build plans §4.15 alone, and `/burgess:kg-ground` queues the same 2 counter-edges.
- **Pinned in:** `tests/test_fix_merge_keeps_passage.py`, 9 tests.
  - Against 0.37.5, 6 fail: the field case in miniature, the folded edge's kept passages, a negative survivor beside
    a grounded passage, the verdict segments left out, either order, and the docs.
  - The other 3 pin what was already so: the same passage kept once, the cap, and a span-less winner taking the span.

## A write that states a claim again records the section it read (2026-12-08)

- **What it answers:** why every plan of the first test project since the classical-AI report's build (2026-12-07,
  on 0.37.3) has offered the report's §4.15 «Zonas frontera» as `changed`. 0.37.6's field check saw it again. The
  user asked me to study it on copies («Sí, estúdialo»), then for this fix («Sí, prepárala»).
  - §2 «Delimitación» wrote `e_esquemas-colocan-ilp-en-aprendizaje-automatico__grounds__ilp-arboles-mdp-son-fronterizos`
    at 11:23:40Z, from «Eso confirma su carácter fronterizo». §4.0 stated it again, in a write that held other claims.
  - §4.15's extractor (11:26:25Z) wrote that claim alone, from its own passage. It came back ACCEPTED `deduped`, the
    passage kept as `also stated:`, and no read was recorded. The build's plan between waves offered §4.15 `changed`.
    A second extractor (11:27:24Z) was told `written: []`, wrote the claim again, with the same result.
  - The cause: `_keep_first_passages` (0.23.1) gives the incoming edge the stored span in place, and that edge is
    `r.item` itself, since `merge_results_into_nodes` attaches the items. `_record_reads_after_write` then took the
    spans through `_write_spans(results)` and found the stored one, which lies in §2. Coverage counts the
    `also stated:` passage, so §4.15 was covered with none of its units read. `_note_twins` took the same spans.
  - And `_changed_view` found a claim for `written` by its own span alone.
  - It closes by itself once the claim is judged: a write onto a judged claim is QUARANTINED
    `collapses-into-known-verdict`, and the span it sent records the read. The claim was grounded at 12:24:31Z, so
    the project's next build spends one more extractor on §4.15 whatever the release.
  - How often: since 0.26.0 those two are the only extractor runs, across the three test projects, whose every edge
    deduped onto a stored claim. The n1 project has one more section covered only by an `also stated:` passage, and
    it holds a read record: its write held another claim too.
- **Decision:**
  - (a) `kg_write` takes the passages the write sent (`_write_spans(results)`) before `_keep_first_passages` runs.
    The read record (`_record_reads_after_write(sent)`) and the twin check (`_note_twins(sent, …)`) use them.
  - (b) `_changed_view`'s `written` also lists a claim whose `also stated:` passage lies in the section, with that
    passage as `span` and `also_stated: true`. A claim whose own span lies there is listed by its span, as before.
    `kg_section`'s description, the extractor's prompt and the tools reference say so.
  - The canon does not change: the claim keeps its first span, and the new passage stays `also stated:`.
- **Rejected alternatives:**
  - (a) *Have `_keep_first_passages` give the node a changed copy and leave `r.item` as sent.* It would fix the same
    two readers, but by splitting what the node holds from what every later reader of `results` holds. None of them
    reads a span today. Taking the passages first names what the two need: the words the extraction sent, which
    name the section it read.
  - (b) *Count a section covered only by `also stated:` passages as read.* A passage says what a section states, not
    which of its text an extractor read. A section whose text changed after its claim was written again would read as
    read, and its new text would never be offered.
  - (c) *Write the missing record for §4.15, by hand or in the release.* A record of a read belongs to the extraction
    that read the section (0.14.1), and none says which text §4.15's extractors read. The next build reads it once
    more and closes it.
- **Not done:**
  - A read lost before this release is not restored (rejected (c)). §4.15 is the only section left that way in the
    three test projects.
  - `written` stays capped at 60 (`WRITTEN_LIMIT`), claims stated again included.
- **Checked on field data:** copies of the first test project, both engines, no model.
  - The project set back to 11:26Z on 2026-12-07: the claim unverified, its verdict fields dropped, its notes cut to
    §4.0's passage. The reconciler leaves a grounded claim edited to `unverified` alone, so the copy holds. §4.15 is
    uncovered.
  - §4.15's write, sent again. On 0.37.6 it is ACCEPTED `deduped` with no read, and the next plan offers §4.15
    `changed`, 32 of 40 units new. A second extractor is told `written: []`, and its write changes nothing: the
    field's two runs. On the fix the first write records §4.15, and the next plan leaves it alone.
  - The project as it is: both engines offer §4.15 `changed`, since no record holds its read. On the fix its
    `changed.written` lists the claim, grounded, with §4.15's passage and `also_stated: true`; 0.37.6 lists none. A
    write of the claim is QUARANTINED on both and records the read, and the next plan leaves §4.15 alone.
- **Pinned in:** `tests/test_fix_restated_claim_records_read.py`, 10 tests.
  - Against 0.37.6, 6 fail: the field case, the claim written again by a second extractor, a write whose claim was
    first written with no read behind it, the changed section's `written`, the twin check, and the docs.
  - The other 4 pin what was already so: the first span with the passage beside it, a judged claim's write
    quarantined and its section recorded, the first section's `written`, and a twin the write could not see.
  - With (a) undone alone, 5 fail: the field case, the claim written again, the claim with no read behind it, the
    twin check, and the changed section's `written`, whose section then comes back `whole`, none of it read. With (b)
    undone alone, 1 fails: the changed section's `written`.

## A weakness is an attack too, and a sheet's heading names its concept (2026-12-08)

- **What it answers:** the classical-AI report in the first test project, built on 2026-12-07 and read again with
  `--again` on 2026-12-08. Its «4. Taxonomía y fichas por familia» holds 34 fact sheets. Each is a heading followed by
  fields («- **Fortalezas y limitaciones:**», «- **Garantías y coste:**», …) that speak of the heading's concept
  without naming it again. After both readings, I matched every canon span and `also stated:` passage against the
  34 «Fortalezas y limitaciones» lines: 6 of the 18 limits or requirements they state had an edge. The extractors'
  reports said why the others did not:
  - they recorded sheet pieces as holding nothing to write («descriptive fact sheets»);
  - they left a limit out as «a property of one thing, not a relation between two nodes»;
  - one skipped a limit for want of a known failure node.

  The adversarial grounder attacks hubs only, and a leaf technique is never a hub, so such a limit enters the graph
  by extraction or not at all. I offered a study on copies, and the user approved it («Sí, estúdialo») and then
  this release («Sí, prepárala»).
- **What happened:** 0.34.0's rule makes a limit the source states an attack, the case its TAIL, but it was written
  and checked for a passage that names both ends. Two older rules keep the HEAD in the span:
  - «each end must still be the concept its span names»;
  - «prefer the tightest substring that still names both ideas and the relation».

  A sheet's field names neither: its concept is in the heading. And a limit of one concept read to the extractors as
  a node's property, which the canon has no place for: a node holds no claim.
- **Study** (2026-12-08 11:40–11:48Z, WSL, Claude Code 2.1.316, Sonnet orchestrators, the agents' own models; what
  each arm should give declared in a scratch file before any run):
  - *Setup.* Two copies of the project, set back to how they stood before the `--again` (839 nodes; 551 edges:
    366 grounded, 184 rejected, 1 failed). In each, an orchestrator launched the 15 sheet pieces (plan sections
    6–20) with the field's own `again` briefs, in waves of 6, 6 and 3, then ran `/burgess:kg-ground`.
    - Arm A: main (0.37.7).
    - Arm B: main plus the two paragraphs below, without their sentence on the other relations.
    - The field's own `--again` is a second sample of A.
  - *Targets.* The 15 limits or requirements the start state lacked: 12 never written, and 3 that only the field's
    `--again` had written.
  - *Results.* Every declared expectation held.
    - A wrote 3 of the 15, and the grounder grounded 2. A recorded 9 of the 15 pieces as holding nothing to write;
      those 9 hold 7 of the targets.
    - B wrote 14, the grounder grounded 13, and B recorded 1 piece, which holds no target.
    - All 14 of B's target edges have as HEAD the concept the sheet's heading names.
    - B's 13 other claims were all grounded. They are mostly limits from «Garantías y coste»: no formal guarantee,
      a cost, exact inference NP-hard.
    - Cost: build $1.59 and $1.73, ground $0.79 and $1.95. Per grounded claim that is $0.48 and $0.14.
  - *The one rejection* is the same in both arms. Both extractors took the known node
    `coste-de-escribir-y-mantener-modelo-pddl` for «depende de que el modelo esté bien escrito». Both grounders
    rejected it `wrong-node`, with a lead naming a dependence on a well-written model.
  - *No rejection came from the heading.* The grounders' notes read the sheet as the subject («§4.7.2 (Dung y la
    ICCMA) … stated limit of the ficha's technique»), so their contract needs no mirror clause. That clause was the
    planned fallback had they rejected heading HEADs.
  - *What B lost.* In the 15 pieces, B wrote 1 relation that is not a limit (a means: endgame databases enable
    solving checkers). A wrote 4 such relations and the field's `--again` wrote 3: means, defences, two reasons a
    table gives for a decision. The three samples share none of these relations, so one sample per arm cannot tell
    noise from a shift of focus. The direction is still the one such a shift predicts: in two pieces B's extractors
    wrote the limits and stopped. Hence the sentence below.
  - *Also seen in B:*
    - One twin, `redes-bayesianas-grafo-dirigido` beside `redes-bayesianas`. The known node's body is the
      definition, but its label reads «(dinámicas y HMM)», and the extractor declined it for that.
    - One ad hoc HEAD, the LLMs a study evaluated.
    - Two hubs reopened by the new grounded claims, which the adversarial grounder attacked with two counter-edges.
- **Decision:**
  - `agents/extractor.md` gains two paragraphs after 0.34.0's rule, outside the shared block:
    - «A weakness is an attack too»: a limit of one concept becomes a `failure` node in the text's words, and
      `<the concept> attacked_by <the limit>`. The extractor creates that node when no known node is the limit. A
      requirement is `enables` from X.
    - «A sheet names its concept in its heading»: the heading names the HEAD of what each field states, the span is
      the field's own words, and a limit marked as the text's own analysis or as unverified is still what it
      states.
  - The second paragraph also says that the limits come in addition to the other relations the fields state, never
    in their place, and that a sheet with a field that sets a limit is not a section with nothing to write.
  - The span rule and the section on recording a section with nothing to write point to it.
  - The examples are a made-up drip-irrigation sheet, and no field claim is named (0.18.1).
  - `skills/burgess/references/contract.md` and `docs/ARCHITECTURE.md` say so.
- **Rejected alternatives:**
  - *A clause for the grounders too* (a heading names the HEAD): they already read a sheet so, 14 of 14. A clause
    would change what they judge with no case to answer.
  - *A parser for sheets in the engine*, handing the extractor each field with its heading: the engine has no
    notion of a sheet, and a parser for «- **Field:**» lines would fit one way of writing notes. The extractor
    reads the shape whatever its markup.
  - *Leave the limits to the adversarial grounder:* it attacks hubs only, and has no lead path.
  - *Ship arm B's text as it was:* it wrote fewer of the sheets' other relations.
  - *A rule on near-miss known nodes* for the rejection both arms shared: the extractor's contract already says
    each end must be the concept its span names, and the grounder's lead writes the right node. The study had one
    case, the same under main's contract.
- **Live check of this release's text** (2026-12-08 11:56–12:02Z, set up as the study): arm C, a third copy set back
  the same way, with the branch's `agents/extractor.md` on main's tree, measured against the study's thresholds.
  - *Targets.* 13 of the 15 were written and 12 grounded; the rejection is the shared one above.
    - The two missed are MYCIN's study, which no arm wrote, and HEARSAY-II's comparison with HARPY, which B wrote.
    - 1 piece was recorded as holding nothing to write. It is 4.8, whose limits, its extractor said, belong to the
      LLMs a study evaluated.
  - *Other relations.* The text wrote 3 of the sheets' other relations, all means (`enables`); B wrote 1 and A 4.
    - Two were grounded: A* is the core of heuristic planners, and endgame databases solved checkers.
    - The third was rejected `wrong-node`. It took a known node, RETE's partial results, for chart parsing's table.
  - *Other claims.* Of the 18 claims besides the targets, 16 were grounded. Besides RETE, the rejected one is «el
    problema es NP-completo» as an attack on CDCL (`no-support`: a neutral fact beside the method's guarantees).
    Another grounder grounded «la planificación STRIPS es PSPACE-completa» against the planners. A complexity class
    in a sheet's guarantees is a gray zone the grounders split on.
  - *The twin.* Bayesian networks again got a new node, `redes-bayesianas-probabilisticas`. The twin comes from the
    known node's label, not from chance.
  - *Hubs.* The new claims reopened three hubs, and the adversarial grounder attacked them with four counter-edges,
    left unverified for the next pass. Three of them are limits in sheet fields that the extractors left out: A* is
    impractical when the space is huge, A* is unsuited to continuous problems, and production systems handle
    uncertainty badly.
  - *Cost.* Build $1.74, ground $2.62. In all, 28 of the 31 claims written were grounded.
- **Not done:**
  - the near-miss known node above;
  - the twin, which 0.30.0's same-wave check cannot see because the known node is older than the build;
  - MYCIN's «fue un estudio pequeño, no un despliegue», a limit of the evidence rather than of the concept, which
    no arm wrote;
  - the annotators' contract, since no `/burgess:kg-eval` has measured a sheet;
  - the complexity class read as a limit (one rejection in 31), left to the grounders;
  - a sheet limit that the extractors still leave out. On a hub, the adversarial grounder writes it; on a leaf, a
    later `--again` reads it.
- **Pinned in:** `tests/test_feat_sheet_limits.py`, 9 tests. Against main, 8 fail; the ninth pins what main already
  does, that only the extractor holds the rule. In `tests/test_fix_extractor_attack_rule.py`, the pin on the
  edgeless section's sentence now ends before its period, which 0.38.0 continues.

## A name written with a symbol names a node (2026-12-08)

- **What it answers:** in the first test project, the claim that A* returns an optimal solution when its heuristic is
  admissible was written under three ids:
  - `optimalidad-de-a-estrella` («Optimalidad de A*»), by the classical-AI report's build of 2026-12-07 at 11:24Z;
  - `a-estrella-optimo` («A* es óptima»), two minutes later, by the extractor of the report's comparison table, whose
    cell reads «Óptima con heurística admisible (A\*)». The user merged it that day; that merge is the one whose
    dropped passage 0.37.6 fixed;
  - `solucion-optima-de-a-estrella` («Solución óptima devuelta por A*»), on 2026-12-08, by the `--again` extractor of
    the mechanisms file's «4.16. Algoritmo A*». Its build offered the merge, which waits for the user.

  Neither extractor had `a-estrella` or `optimalidad-de-a-estrella` among its known nodes: their transcripts show 60
  nodes (98 more past the cap) and 55. The known-nodes study of 2026-12-08 found why. I offered the fix as a small
  release, and the user approved it («Sí, prepáralo»).
- **What happened:** `related_nodes` names a node when at least half the content words of its id or label occur in
  the text. `_words` keeps a word of three letters or more, or a number of two digits or more. «A*» folds to `a`, one
  letter, so the label «A*» had no word, and only the id could name the node. The id spells «estrella», and
  «Optimalidad de A*» kept `optimalidad` alone. Both sections write «A*» and «óptima», and neither writes «estrella» or
  «optimalidad».
- **Decision:**
  - `buildplan._symbol_words`: a word of one or two letters or digits with `*`, `#`, `+` or `++` right after it,
    folded, symbol included. A backslash before the symbol, Markdown's escape (`A\*`, `C\#`, `C\+\+`), is read
    without the backslash; the report writes «A\*» nine times, once as `**…A\***`, where the asterisks after the
    escape close the emphasis. No word comes from emphasis or arithmetic: one an asterisk precedes (`*A*`), or a
    letter, digit or symbol follows (`a*b`, `1+1`, `**IA**`, `N1**`).
  - `_name_words` is `_words` plus `_symbol_words`. `related_nodes` reads it on the text and on each name, and so does
    `_name_sets`, so `twin_names` compares the same names.
  - Every other reader keeps `_words`: the search words of `kg_context` and `query_graph`, the wake and bearing words,
    and the grounder's node terms. Those count shared words, with thresholds set on field data (0.37.4's quarter of an
    item's words), and no one measured what a one-letter word with a symbol would add there.
  - `skills/burgess/references/tools.md` says so.
- **Rejected alternatives:**
  - *Change `_words` itself:* that would move every threshold above for the sake of naming.
  - *Keep every word under three letters in names:* «A», «IA» and «de» would name nodes by a letter or two, which the
    three letters are there to stop (`tests/test_known_nodes.py` pins one-letter words).
  - *Drop the symbol (`a*` → `a`):* «A*» and «A», or «C++» and «C», would be one word.
  - *Rank a half-found name higher, or raise the cap,* for the comparison table: that changes every long section's
    list for one case. Not done, below.
- **Checked** (read-only on the first test project, no model; scratchpad scripts `symcheck.py` and `symscope.py`):
  - *The two extractors.* Each one's known nodes, recomputed with 0.38.0's words on the canon as it stood at its
    `kg_section` call (the nodes created before it), match what its transcript shows: 60 of 60, and 55 of 55. With
    0.38.1's words, the section on A* lists `a-estrella` 12th and `optimalidad-de-a-estrella` 29th of 57. The
    comparison table names 160 nodes. There `a-estrella` comes 25th and `optimalidad-de-a-estrella` 119th, past the
    cap of 60, because every name found whole ranks before a name half found.
  - *Every section.* On today's canon (1048 nodes, 5 of them with «A*» or «D*» in a name), across the 213 sections of
    the project's ten notes, 13 lists change, 11 in what they hold.
    - «A*» enters 7 lists and its optimality 3. 14 nodes fall past the cap in sections that name more than 60.
    - Three of those fell because the section writes their other words but not their symbol: «D* Lite» named by
      «SWE-bench Lite», the node on A*'s memory named by «memoria», and «Optimalidad de A*» named by «ni completitud
      ni optimalidad». The rule demotes them as it should.
    - No node stops being named.
- **Not done:**
  - *The comparison table's case:* above.
  - *Near-miss reuse of a known node.* Of the project's 9 `wrong-node` rejections since 2026-12-04, 7 reused a known
    node named like the concept but about another thing, and the grounder caught each one with a lead. The same study
    tried a known node's first body line in `known_nodes` and a rule to read it, on copies set back before those
    claims. Wrong reuse fell from 8 of 18 to 0, but the `--again` extractors wrote fewer of the claims sought (14 →
    11) and reused a right node less often (18 → 14 of 24). The bar declared before the runs failed, so nothing was
    released.
  - *A claim left out when another written edge already names its node.* The study saw it in every arm (6 of 9 in
    three sections on main): an `--again` extractor judges the section covered. A candidate for its own study.
- **Pinned in:** `tests/test_fix_symbol_names.py`, 20 tests. With 0.38.0's word rule in place of `_name_words`, 11
  fail. The other 9 pin the symbol words themselves and what stays as it was: a letter alone, another symbol,
  emphasis, arithmetic, a longer word such as «IDA*», and `_words`.

## A file's first read record lays no baseline on a passage the section it records holds (2026-12-09)

- **What it answers:** why the NeSy report's section «4.11 Decodificación restringida» was never read in the first
  test project's build of 2026-12-09 (0.38.1), its first build of that file. The user asked me to review the build
  («Ya está, revísalo»), approved taking the section's record out of the ledger («Sí, quítala»), then asked for this
  fix («Sí, prepárala»).
  - The build planned 35 sections in 6 waves and launched 34 extractors. «4.11» was in none of them: the plan between
    waves counted it covered, and the ledger held its text.
  - The ledger's first record of the file, at 16:45:42Z, came from the summary's write («1. Resumen ejecutivo»):
    `write` for the summary, and a `baseline` for «4.11». The write's one claim,
    `restricciones-de-formato decreases razonamiento-del-llm`, quotes «las restricciones de formato degradan el
    razonamiento». «4.11» repeats that sentence in its source table («Let Me Speak Freely? | Estudio empírico: las
    restricciones de formato degradan el razonamiento de los LLM»).
  - The cause: `_record_reads` (0.26.0) gives a file with no record a baseline at its first record. It records as
    read every other section that a passage of the canon's claims on the file lies in, so that a file built before
    0.26.0 does not read as changed in full. For a new file, those passages are only the first write's, and a
    section that repeats one of them was recorded read with no extractor behind it.
  - What was lost: whatever «4.11» states that no other section does, its two limit lines among it (grammar decoding
    deforms the LLM's distribution, and it guarantees the form, not the content).
  - A later write's passage already took the path the first write's now takes. In the same build, other sections'
    passages covered «4.14 Agentes y arquitecturas cognitivas híbridas» and «8. Atribución del mérito y debate»
    before their wave, and the plans between waves offered them `changed` (42 of 49 and 70 of 70 units new). Both
    were read in their wave, and the build's report did not count them as edited sections.
- **Decision:** when `_record_reads` lays a file's first-record baseline, it leaves out every passage that a section
  recorded in the same call holds: that section is where the passage was read. Another section holding it is
  covered with none of its text read, so the plan offers it `changed`, and `kg_section` gives its extractor the whole
  text (`whole: true`) and the claim already written from it (`written`). A file built before 0.26.0 keeps the
  baseline its old passages lay, except on a passage the section read now holds too. `_record_reads`' docstring,
  `skills/burgess/references/tools.md` and `docs/ARCHITECTURE.md` say so.
- **Rejected alternatives:**
  - *No first-record baseline at all (the plan's alone).* A file built before 0.26.0 whose first plan could not take
    the lease would then read as changed in full at its first write, and its next build would read every covered
    section again: the case 0.26.0's first-record baseline is there for (`test_fix_changed_sections.py`).
  - *Leave out only the passages this write sent.* It needs the write's passages carried into a function that the
    edgeless record (`kg_record_edgeless_section`) shares, and it would still baseline a section on an old passage
    that the section read now holds too. Nothing tells which of the two sections that old passage was read in, and
    erring toward reading costs one extractor where erring the other way loses the section silently.
  - *Record which section each passage was read in.* For the old claims the baseline is there for, nothing did.
  - *Mark a covered section none of whose text was read as unread rather than `changed`.* The build already extracts
    it in its wave, as it did «4.14» and «8.», and its extractor gets the claim already written from it.
- **Not done:**
  - The plan's own baseline, for a file with no read record at all (built before 0.26.0, or its ledger lost), still
    takes every covered section as read. It reads no section, so no passage can be left out.
  - Records laid before this release are not touched. In the read ledgers of the three test projects (295, 32 and
    17 records), «4.11» is the only section a write's first record laid this way. Its record was taken out by hand
    at 17:22Z with the user's approval: binary edit, CRLF kept, under the canon lock, backup in the scratchpad. A copy
    of the project with it taken out plans «4.11» alone, `changed`, 28 of 34 units new.
- **Checked on field data:** a copy of the first test project as it stood before the build, no model. The summary's
  write sent again, with the field's two nodes, its claim and its passage:
  - On 0.38.1 the ledger gets `baseline` for «4.11» and `write` for the summary, and the next plan leaves «4.11»
    alone, covered and not changed.
  - On the fix it gets the summary's `write` alone, and the next plan offers «4.11» `changed`, 34 of 34 units new.
- **Pinned in:** `tests/test_fix_first_write_baseline.py`, 7 tests. Against 0.38.1, 5 fail: the field case, what its
  extractor is shown, the section read afterwards, an old passage the section read now holds too, and the docs. The
  other 2 pin what was already so: a file built before 0.26.0 keeps the baseline its old passages lay, and its first
  plan's whole baseline.

## The build plan lists a built section by its number (2026-12-09)

- **What it answers:** why the first test project's two builds of 2026-12-09 stopped on permission prompts. I found
  it reviewing the build of «4.11 Decodificación restringida» («Ya está, revísalo»): its orchestrator had read the
  plan with a PowerShell script. The user asked for this fix («Sí, prepárala»).
  - Once the NeSy report joined the project, every `kg_build_plan` answer of the session was 59–62 KB (Claude Code:
    «Output too large (59.2KB)» up to «(61.9KB)»), ten of them in the two builds. On 2026-12-08, with 213 sections,
    the plan was 47–48 KB and was shown whole.
  - Claude Code saves an answer past about 50 KB to a file. In the live check of 2026-12-03 (0.34.1, above), 45,695
    characters were shown and 50,030 were saved.
  - `/burgess:kg-build` declares no tool to read such a file, and says to stop and report when a step seems to need a
    shell or a file. Instead, the orchestrator wrote a PowerShell script in its scratchpad and ran it on each saved
    plan. Claude Code stopped three of those calls for the user's approval (`outsideReadsBlocked`): two in the NeSy
    build and one in the build of «4.11». The others ran.
  - In the plan of «4.11»'s build (58,206 characters), 52,793 were `files[].sections`. 203 of its 253 rows were
    covered sections with nothing new to read, which no extractor and no line of the report needs.
- **Decision:** a file's `sections` holds the sections the build acts on or accounts for: to extract (uncovered or
  `changed`), recorded `edgeless`, or `skipped`.
  - A covered section with nothing new is listed only by its number, in the file's `covered_sections`. A covered row
    is never edgeless or skipped, so `changed` is the one thing that keeps a covered section a row.
  - The counts, `waves`, `announce`, `long_sections` and the leads plan are unchanged.
  - kg-build.md says so in three places: where it lists the plan's fields, where it says which sections to skip, and
    in the progress probe. It also says to Read a plan saved to a file anyway, whole, never with a shell or a script.
  - The tool's description, tools.md and ARCHITECTURE.md say so too.
- **Rejected alternatives:**
  - *Send the plan as minified JSON.* FastMCP serializes a tool's dict with `indent=2`, and a string answer would skip
    that. It brings the copy's plan from 57,743 to 37,410 characters, still growing with the project. With this
    change it would come to 16,167. It is a change to the tool surface of its own, so it is not done.
  - *Keep a row per covered section, without its title and size.* `{"section": n, "covered": true}` is still about 70
    characters at the server's indentation, 14 KB for the project's 203 rows. A number is about 12.
  - *Tell the orchestrator to Read the saved file.* Kept as the fallback, not the fix: each probe would still put the
    whole plan in its context, seven times in a build of six waves.
  - *Raise `MAX_MCP_OUTPUT_TOKENS`.* It is a user setting, not the plugin's (as for 0.34.1).
  - *Drop the notes of the edgeless rows.* They are 9 KB of the project's plan, and the report names the edgeless
    sections and says why. Not needed now.
- **Not done:**
  - A project's first build lists every section, since every one is to extract. A first plan of about 300 sections
    or more, at the field's title lengths, still passes 50 KB, and its orchestrator now Reads the saved file.
  - The rows of edgeless sections keep their notes.
- **Checked on field data:** a copy of the first test project and its data folder, as its next build finds them
  (after «4.11» was built, 2026-12-09 ~20:00Z), no model.
  - The copy holds 253 sections: 0 to extract, 204 covered with nothing new, 28 edgeless and 21 skipped.
  - The plan as the server sends it is 57,739 characters on 0.38.2 and 25,019 on this branch, with the same counts.
  - The figures include `source.path`, the copy's folder.
- **Pinned in:** `tests/test_fix_compact_build_plan.py`, 8 tests.
  - Against 0.38.2, 5 fail:
    - the plan's rows and numbers;
    - a changed section keeping its row, with the hook's line unchanged;
    - a written section moving to its number between waves;
    - `--again` listing every covered section;
    - a made-up file of 400 built sections, 85,136 characters before and 5,782 now, under a quarter of the largest
      answer Claude Code showed whole.
  - The other 3 pin the texts.
  - 13 tests in 7 files that read a covered section's row now read its number.

## The build plan counts the sections it lists by number (2026-12-10)

- **What it answers:** a wrong number in the first test project's build report of 2026-12-10, the first build on
  0.38.3. I found it reviewing the field run («Ya está, revísalo»), and the user asked for this fix («Sí,
  prepárala») rather than letting it ride the next release that touches the plan.
  - The build had nothing to extract. Its plan came back whole (24,983 characters), with no file saved and no
    PowerShell call, so 0.38.3 did what it was for.
  - Its report told the user «184 secciones ya extraídas, sin texto nuevo desde que se leyeron». The plan's eleven
    `covered_sections`
    lists hold 204 (13 + 19 + 12 + 26 + 25 + 7 + 32 + 9 + 1 + 8 + 52): 253 sections, 204 covered, 28 edgeless
    and 21 skipped.
  - Since 0.38.3 those sections are listed only by number, and no count took them. The command never asked for the
    figure: the orchestrator gave it in plain words and added the lists up by hand.
- **Decision:** `kg_build_plan` gives `sections_covered`, the total length of the files' `covered_sections`.
  - The five counts split the sections: `sections_covered`, `sections_uncovered`, `sections_changed`,
    `sections_edgeless` and `sections_skipped` add up to `sections_total`. A covered row is never edgeless or
    skipped, and a row carries at most one of `edgeless`, `skipped` and `changed`.
  - kg-build.md names the new count among the plan's, and says the five add up.
  - The report's opening says that every number given is one the engine returned, or a sum of such numbers (the
    plan's counts and `waves`, the writes' `dispositions`, `kg_metrics()`), and never a count of a list's items.
  - The tool's description, tools.md and ARCHITECTURE.md say so too.
- **Rejected alternatives:**
  - *The command line alone* («never count a list»). The report would then reach the number of built sections by
    taking four counts from the total, arithmetic it can get wrong too, for a figure the user reads.
  - *A count in each file entry.* The report would add up eleven numbers instead of eleven lists.
  - *Drop the figure from the report.* The command never asked for it, but the user reads what a build has
    already done, and a right number serves better than none.
- **Not done:** the report's other numbers already come from tool results (the dispositions and `kg_metrics()`),
  and none of them was wrong in this build. `/burgess:kg-ground`'s report is not touched. In the ground run
  reviewed the same day, its list of attacked hubs and the nodes its counter-edges sit on did not match: two
  counter-edges against the hub `atajos-de-razonamiento` sit on its neighbours `bears` and
  `supervision-de-conceptos`, which the attack brief allows (it attacks a hub's incident claims), and which the
  engine counts by the hub its notes name (`groundplan.attacked_hub`).
- **Checked on field data:** a copy of the first test project as its build of 2026-12-10 found it, no model:
  `sections_covered` is 204, and 204 + 0 uncovered + 0 changed + 28 edgeless + 21 skipped = 253. The plan comes to
  25,045 characters, 26 more than on 0.38.3.
- **Pinned in:** `tests/test_fix_plan_covered_count.py`, 9 tests, all of which fail against 0.38.3 (`KeyError` on
  the count, or a missing text).
  - The count, the five counts adding up, a changed section, a write between waves, `--again` and two files.
  - The tool's answer through the MCP server, with its description under 4,096 characters.
  - The command, the references and the reference's example.
  - Two pins of `tests/test_fix_compact_build_plan.py` now end before the words this release adds to the
    sentences they quote.

## A passage several sections repeat is placed by its claim's nodes (2026-12-10)

- **What it answers:** the first test project's third ground of 2026-12-10, on 0.38.4. I found it reviewing that run
  («Ya está, revísalo»), and the user asked for this fix («Sí, prepárala»).
  - The adversarial grounder had written a counter-edge against DeepProbLog,
    `deepproblog attacked_by deepproblog-sin-linea-base-simbolica`, on «No hay línea base simbólica».
  - Three sheets of the NeSy report close with that line: Semantic loss (4.1.1), DeepProbLog (4.2.1) and Neural
    Theorem Provers (4.3.3), in build sections 6, 7 and 8.
  - `kg_ground_item` placed a span in the first section that holds it. The next ground's grounder would have judged
    the claim on semantic loss's sheet, and its `known_nodes` would have listed that sheet's nodes.
  - Since 0.38.0 the extractor writes a fact sheet's limits against its concept, and a sheet's template lines are
    such limits. The case will come back with every report written as sheets.
  - A second case was already in the graph, found while checking this fix. On 2026-12-09 a grounder judged a limit
    of PDDL planning with language models, «depende de un solo modelo», and was shown LINC's sheet (4.10.1). That
    sheet reads «la mejora no depende de un solo modelo». The grounder asked for passages with its own words and
    found the PDDL sheet (4.14.3). Its grounding was held for a second grounder, who confirmed it. Both steps were
    spent on finding the section the engine could have shown first.
- **Decision:** one rule places a passage that several sections of its file hold word for word, wherever the engine
  locates a claim by its span (`groundplan.naming_index`).
  - The rule takes the section whose excerpt around the passage holds the most words of the claim's two nodes. Those
    words are the nodes' ids and labels, read as `known_nodes` reads a name (`buildplan.names_found`: singular or
    plural, accents ignored).
  - Then it takes the section whose whole text holds the most of those words, then the first, as through 0.38.4.
  - `kg_ground_item`'s `context` is that section. `context.also_in` lists the others, at most `ALSO_IN_SECTIONS`
    (3), each with its excerpt, so a grounder sees that the line repeats and where.
  - The same rule also places:
    - `known_nodes`;
    - a lead, by the lead's own ends;
    - a proposal's `shared_context`;
    - the passages of `grounded_on`, `span_gone.also_present`, `passage` and `confirm`;
    - the section whose new text flags a rejected or failed claim (`Projector._span_file_bears`, whose docstring
      already said it watched the section `kg_ground_item` shows).
  - The grounder's contract gets **A passage several sections repeat**, and `/burgess:kg-ground`'s brief gets a
    sentence. The contract's example line is made up (0.18.1).
- **Rejected alternatives:**
  - *Show every section that holds the span, none first.* That leaves the grounder to choose, and a claim could
    still be judged on the wrong sheet. The engine has the nodes' names to choose by, and `also_in` keeps the other
    sections in view.
  - *Remember the section an extractor read a claim from.* No record ties a claim to the read it came from: the
    read ledger records sections, and the canon records a file and a span. The field's counter-edge was written by
    an adversarial grounder, which reads the file itself.
  - *Count the nodes' words in the whole section first.* A long section can name a concept far from the line. The
    words around the line say which sheet it closes, and the whole section only breaks ties.
- **Also in this release:** the trim of `kg_ground`'s and `kg_ground_item`'s tool descriptions.
  - Claude Code cuts an MCP tool's description at 4,096 characters. I found the cut on 2026-12-07 in the MCP log
    (`Tool "kg_ground" description truncated from 8103 to 4096 chars`, and 5,932 for `kg_ground_item`). It was
    already in every session's log since about 2026-11-26, when a Claude Code update brought the limit.
  - I checked the same day and found no practical effect. Only the two grounders hold these tools, and their
    contracts state every rule the cut hid, in more detail. The user decided the trim would ride the first release
    that touches either tool, not a release of its own («Sí, déjalo»).
  - Both descriptions now list what the engine checks and returns, and point to the grounder's contract for each
    case's rule. They are 3,374 and 2,977 characters long.
  - Every refusal code a grounder may meet is still named, so a refusal reads as the rule it is.
  - `tests/test_fix_tool_descriptions_fit.py` keeps all 48 descriptions under 4,096. The longest is
    `kg_ground_plan`'s, at 3,434.
- **Not changed:**
  - `kg_ground_plan`'s queue order, by the first section that holds a span.
  - A build's coverage, where every section that holds a span counts as covered.
  - The read records.
  - A span that one section holds.
  - The adversarial grounder's contract.
- **Checked on field data:** a copy of the first test project, taken on 2026-12-10 at 11:53Z, with no model.
  - 8 of its 757 spans lie in more than one section: 7 grounded claims and the unverified counter-edge.
  - 2 of the 8 are now placed in a later section.
  - The counter-edge is placed in DeepProbLog's sheet (section 7, «4.2 Programación lógica probabilística
    neuronal»), with sections 6 and 8 in `also_in`. Its `known_nodes` open with
    `inferencia-exacta-exponencial-deepproblog`.
  - The PDDL limit is placed in section 19, «4.14», rather than 15, «4.10».
  - The counter-edge's `kg_ground_item` answer is 9,458 characters, with two excerpts in `also_in` of 2,109 and
    1,973.
- **Pinned in:** `tests/test_fix_repeated_span_section.py`, 13 tests. 12 of them fail against 0.38.4, and the one
  that passes pins that a span one section holds gets no `also_in`. The tests cover:
  - the view, the first sheet and a claim that names no sheet;
  - the cap, `known_nodes`, and a held passage;
  - the leads plan and `kg_section(leads=true)`;
  - the projector's flag, both ways;
  - the rule's order, `claim_names` and `names_found`.
  - Also pinned: `tests/test_fix_tool_descriptions_fit.py`, 3 tests. Two pins of
    `tests/test_feat_rejected_new_passage.py` and `tests/test_fix_gone_span_asks_terms.py` that quoted the old
    descriptions now quote the new ones.

## A hub comes back on new text only where a paragraph holds a quarter of its words, and last (2026-12-11)

- **What it answers:** the first test project's hub passes of 2026-12-10, on 0.38.3 to 0.38.5. I noted the cost in
  that day's reviews and offered no change then. On 2026-12-11 the user asked what I would do first other than run
  more commands. I recommended this, and the user asked for it («Sí, prepáralo»).
  - The user had added a 252 KB report on neuro-symbolic AI on 2026-12-09. It uses the graph's classical methods as
    components. Over the seven passes of 2026-12-10 it reopened 19 attacked hubs (`_hub_new_text`), each on three or
    four of its words (`BEARING_WORDS`).
  - None of the 19 attacks found anything in the report. 18 were recorded with no counter-edge (`kg_record_attack`).
    The other, `autonomia-n4-a-escala`, got two counter-edges from the note on software development in the US, which
    its first attack had already been able to read. Both were grounded.
  - Of the 13 hubs those passes attacked for the first time, 7 got counter-edges.
  - A pass attacks at most five hubs, the most connected first. Passes attack the most connected hubs first, so the
    reopened ones took the first places of each pass.
  - The one known case where reopening on new text paid is the case of 0.35.0 itself. In another test project, on
    2026-12-03, a note added an hour after a hub's attack held three of the hub's seven words, and an attack on the hub
    found counter-edges in it.
- **Decision:**
  - `_hub_new_text` asks a paragraph of the new text for `KGEngine.WAKE_SHARE` of the hub's words too, rounded up
    (`rank_units(share=)`, `groundplan.share_need`). That is the bar a waiting item's wake uses since 0.37.4, for the
    same question: whether a text bears on an item. A hub of 12 words or fewer keeps the three-word bar.
  - `kg_ground_plan` lists a hub back on new text after the hubs no pass has attacked since their last grounded claim.
    That second group holds the hubs never attacked and those back because a newer claim of theirs was grounded
    (0.8.0). The sort is stable, so each group keeps the degree's order, and the five places are taken after it.
- **Rejected alternatives:**
  - *Stop reopening hubs on new text.* That loses the case of 0.35.0, the reason the rule exists. The quarter keeps it.
  - *Confine a reopened hub's attack to its new sections.* autonomia's two counter-edges came from a note its first
    attack could already read: a second look found what the first missed. The adversarial grounder's contract already
    says to search the new sections first.
  - *Put every hub attacked before after the never-attacked ones*, those back on a newer grounded claim too. On
    2026-12-10 two of those, strongdm and zalando, back because a lead and a «Fuentes» limit were grounded against
    them, got four counter-edges, all grounded since.
  - *Raise the word count (four or five), or bar on the rank score.* Either would be fitted to one report, with one
    paying case to keep. The quarter is a rule the engine already applies.
- **Accepted trade-off:** a hub back on new text can wait several passes while builds keep adding hubs never attacked.
  A pass still attacks five hubs, and a focus still asks for a second attack on a named hub at once.
- **Not changed:**
  - What a reopened hub's attack searches, and the sections `new_text` names.
  - The newer-claim rule (0.8.0).
  - A focus, which skips the attack memory and keeps the degree's order.
  - The five places of a pass.
  - The re-examination flags, which keep three words.
- **Checked on field data**, no model:
  - Words alone (scratchpad study): against the report, a paragraph holding a quarter of a hub's words exists for 12 of
    the 19. The quarter kept 7 of the 19 closed: model-checking (15 words), solvers-de-restricciones (15),
    analisis-estatico-por-patrones (18), control-predictivo-basado-en-modelo (18), fuzzing-guiado-por-cobertura (16),
    inferencia-difusa (14) and solvers-asp (17). Each of the 7 holds a quarter only in paragraphs of older notes,
    read before its attack.
  - The engine on a copy of the project, taken on 2026-12-10 after its last pass (22:43Z). Each hub was taken as
    attacked when its last attack before 2026-12-10 was settled, and only the reads recorded before 08:00Z that day
    counted. 0.38.5's bar (the share forced to 0) reopens all 19, as the field did, and this release's bar reopens 12,
    the same 12.
  - autonomia-n4-a-escala still comes back, on three sections of the report.
  - The engine on a copy of the other test project, at 17:00Z on 2026-12-03: its hub still comes back, on frente-E's
    synthesis, and the hub that note says nothing about stays closed, under both bars.
- **Pinned in:** `tests/test_fix_hub_reopen_share.py`, 8 tests. 5 of them fail against 0.38.5. The 3 that pass pin
  what stays: the bar's numbers, a paragraph holding a quarter still reopening a hub, and a hub of five words reopening
  on three. The tests cover:
  - the bar: three common words of seventeen no longer reopen a hub, and seven do;
  - the order: a hub back on new text after a hub never attacked, and after a hub back on a newer grounded claim, each
    group by degree;
  - the five places: a reopened hub that waits comes in the next pass, with its `new_text`;
  - the texts: `/burgess:kg-ground`, the tool reference, the architecture, the tool description, this entry and the
    changelog.
  - The 17 tests of `tests/test_feat_hub_new_text.py` pass unchanged: their hub has five words.

## The development guide lives at .claude/CLAUDE.md (2026-12-11)

- **What it answers:** CI's `plugin-validate` job («claude plugin validate --strict») failed for the first time on
  PR #212 (run 48734480723, 2026-12-11 07:13Z), which does not touch CLAUDE.md.
  - Its log: `root: CLAUDE.md at the plugin root is not loaded as project context. To ship context with your
    plugin, use a skill (skills/<name>/SKILL.md) instead.`, then `Validation failed (--strict treats warnings as
    errors)`. The same log's ICON_MISSING warning is a plugin directory check, which «do not change the result».
  - The job is `continue-on-error` and outside `ci-complete`'s `needs:`, so it blocked nothing.
  - Main's run 48546236952 on 19b5f28 (2026-12-10 12:30Z) passed, as every run before it had. Its log holds two
    lines: `Validating marketplace manifest: …` and `✔ Validation passed`.
- **Why it changed:** the job installs `@anthropic-ai/claude-code` with `npm install -g`, so it runs the version
  npm tags `latest`, and that version passed 2.1.289.
  - Bisected on main's tree with each version's npm package: 2.1.288 (2026-10-02) prints exactly those two lines and
    passes, and so does every older version tried. 2.1.289 (2026-10-03) and every later version tried (2.1.290,
    2.1.300, 2.1.316, 2.1.332, 2.1.337, 2.1.339, 2.1.340, 2.1.341 and 2.1.345) fail on the root CLAUDE.md. Until
    2026-12-10 12:30Z, then, CI ran a version older than 2.1.289.
  - Today `latest` is 2.1.341 and `next` is 2.1.345, which was published 2026-12-10 19:01Z, the last change to the
    package's npm record. CI does not install 2.1.345.
  - For a given version, neither the runner image, the cloud, a clone without `.git`, the folder's name, CI's
    environment variables nor the network changed the result.
  - The local CLI (2.1.316) has failed `--strict` the same way for weeks, being past 2.1.289.
- **Decision:** the guide moves to `.claude/CLAUDE.md` (`git mv`), its text unchanged but for one line on where it
  lives and why.
  - Claude Code reads `.claude/CLAUDE.md` as a project's instructions, as it reads `./CLAUDE.md`. Checked in a
    worktree of this repository with 2.1.316 and 2.1.345: the session's context held «Contents of
    …/.claude/CLAUDE.md». 2.1.345's debug log names the files it looks for in each folder: `CLAUDE.md`,
    `.claude/CLAUDE.md` and `CLAUDE.local.md`.
  - On the moved tree the strict validator passes with 2.1.316, 2.1.341 and 2.1.345 (exit 0). The ICON_MISSING
    warning stays and does not change the result.
  - `scripts/validate_plugin.py`, the gate that always runs, refuses a root CLAUDE.md too. The real validator runs
    only as a best-effort job, on whatever `latest` is, and from 2.1.289 its warning was there for anyone running a
    current CLI, but never in CI.
  - Three tests read the guide by its path (`test_feat_rejected_new_passage.py`,
    `test_fix_command_names_and_judge_cost.py` and `test_fix_eval_iterations_and_tool_count.py`); they now read
    `.claude/CLAUDE.md`. The two comments that send a reader to «README / CLAUDE.md» (`canon_merge_driver.mjs`,
    `canonmerge.py`) name the new path. The two in `divergence/pipeline.py` mean Cambrian's CLAUDE.md and stay.
- **Rejected alternatives:**
  - *Drop `--strict`.* The job would pass, and every later warning would pass with it.
  - *Pin the CLI in CI.* Every version from 2.1.289 on fails the same way, so only a version from before
    2026-10-03 would pass: a validator that no longer checks what Claude Code checks.
  - *Turn the guide into a skill,* as the warning advises. A skill ships to the plugin's users, and this guide is
    for working on the repository.
  - *Delete the guide.* Sessions in a clone would lose it.
- **Not done:**
  - The ICON_MISSING warning: it does not change the result, and an icon matters only when the plugin is submitted
    to the plugin directory.
  - The job still does not print the version it installed. A `claude --version` line would have answered «which
    version?» without a bisect.
  - CI and development only: no version bump, no release.
- **Pinned in:** `tests/test_fix_dev_guide_location.py`, 4 tests: no root CLAUDE.md; the guide at
  `.claude/CLAUDE.md` says where it lives and why; `validate_plugin.py` refuses a root CLAUDE.md; and it passes on
  the repository.

## A launcher test times its wait on the processes' own records, not on its wall clock (2026-12-11)

- **What it answers:** on PR #213, the windows-latest / Python 3.12 leg (run 48742675979, job 149838509187,
  2026-12-11 08:17Z) failed `test_fix_cold_start.py::test_cold_launch_hands_the_build_off_and_gives_up_cleanly`:
  `assert 1.4 <= run.elapsed < 15` got 17.531.
  - Every assertion before it passed: exit 1, one `--background` hand-off for the right venv, without
    `--reconcile`, and no build in the launcher's own process. The launcher gave up as designed; only the wall
    clock was out.
  - The Windows leg had passed the 30 runs before (2026-12-06 to 12-11, legs of 561 to 927 s), and the test had
    not changed since e72568b (0.4.3, #64). The leg's re-run (attempt 2, 08:39Z to 08:53Z) passed.
  - The log says no more than the number, since the assertion's message was `run.elapsed`. 17.5 s is 15 s, the
    launcher's `PROBE_TIMEOUT_MS`, plus 2.5 s, as if one spawn had hit its cap, but nothing recorded which, or
    whether.
- **What the wall clock held:** Node's start, the system-Python probes (`py` first on Windows), the hand-off's
  interpreter, the wait and the exit. Every spawn the launcher makes is bounded only by `PROBE_TIMEOUT_MS`. The
  wait counts from the launcher's start, so a start-up longer than the window leaves no wait at all, and the wall
  clock then measures the runner alone.
  - Reproduced on Linux with a `python3` first on PATH that sleeps past 15 s, the next candidate answering: every
    assertion of the test passed but the bound. Elapsed 15.09 s; the hand-off came at 15.08 s and the give-up
    5 ms after it.
- **What the upper bound has to catch:**
  - A launcher that waits for the build. The build never lands here, so that launcher writes no line, and the
    test's 60 s subprocess timeout ends the run. The bound added nothing to that timeout, which now fails with a
    message saying so instead of a bare `TimeoutExpired`.
  - A launcher whose wait outlasts its window, e.g. one that ignores MCP_TIMEOUT and waits the default's 20 s.
    The bound caught that on any runner, and failed a correct launcher on a slow one.
- **Decision:** the end-to-end tests time the wait on the processes' own records.
  - The stand-in bootstrap records when each call ran (`{"args", "at"}`), and the launcher stamps each line of
    server.log. `Launch.wait_secs(until)` runs from the `--background` record to the first line holding `until`,
    so the runner's start-up stays out.
  - The bound is the client's own MCP_TIMEOUT. The window ends a start-up reserve (10 s) before it, so a wait
    that outlasts the client was not a wait for the window, and the reserve is the slack a slow runner gets, as
    it is the engine's in production.
  - The cold test: from the hand-off to `venv not ready inside the connect window`, under 11.5 s. A default-window
    wait now passes only when the start-up before the hand-off takes over 8.5 s. The lower bound stays on the wall
    clock (`elapsed >= 1.4`), which a slow runner only lengthens.
  - `test_a_build_that_lands_inside_the_window_is_launched_in_the_same_session` (`elapsed < 15`, line 284): from
    the hand-off to `supervisor up`, the line written as the engine is launched, under 16 s, its MCP_TIMEOUT.
  - A failure message gives the timeline: each stand-in call and each launcher line, in seconds from Node's
    spawn, then stderr. A start-up stall shows as a late hand-off.
- **Its twin:** `test_fix_windows_signed_venv.py::test_a_build_that_fails_during_the_wait_is_reported_as_failed`
  bounded the same launcher's wall clock at 12 s (a 20 s window, a build that fails 0.5 s in), with less margin
  than the test that failed. It now times from the failure (the mtime of `provision.failed`, which the launcher
  compares too) to `venv build failed`, under 10 s, half the window: a poll is 1 s, the window's end nearly 20 s.
- **Checked by mutating the launcher**, restored after:
  - waiting the default window (`provisionDeadline(startedAt, {})`): the cold test fails (19.96 s against 11.5),
    and so does the new pin (16.97 s);
  - waiting for the build (`deadline: Infinity`): the run hits the 60 s timeout, and the test fails saying so;
  - arming the window again after the hand-off: the new pin fails (2.01 s against 1.0);
  - ignoring a failed build: the twin fails (19.4 s against 10).
  - The test of a build that lands inside its window catches none of them, as before: its build lands after a
    second, whatever the window.
- **Rejected alternatives:**
  - *Raise the bound,* say to 30 s. A default-window wait would pass, and a runner that stalls twice would still
    fail.
  - *Drop the upper bound and leave it to the 60 s timeout.* That catches a wait for the build, not a wait of the
    wrong length.
  - *Log the wait's start in `launch_server.mjs`.* A shipped change, and a release, for a test's sake; the
    hand-off record gives the same start.
- **Not done:**
  - The start-up itself is no longer timed by these tests. A probe that stalls in production spends the client's
    window, and `PROBE_TIMEOUT_MS` is what bounds it.
  - Where the 17.5 s went stays unknown.
  - Tests only: no version bump, no release.
- **Pinned in:** `tests/test_fix_cold_start.py`: the two tests above, and
  `test_a_start_that_spends_the_window_ends_the_wait_at_once`, a 3 s start-up against a 2 s window. The wall
  clock counts that start-up; the wait stays under 1 s, half the window, where a window armed again after the
  hand-off would wait 2 s. And `tests/test_fix_windows_signed_venv.py`, the twin.

## A section no build drew a claim from is never built, not changed (2026-12-11)

- **What it answers:** an open item since 2026-12-10: a covered section that no extraction had drawn a claim from was
  announced as «changed since it was built». It has two field cases in the first test project, and the second reached
  the user's report. The user asked for the fix on 2026-12-11 («Sí, prepáralo») after I offered it, worded as «never
  read».
  - 2026-12-10, build of 20:03Z. §19 «Fuentes › Datos de las propias empresas» of the US-development note is a list
    of sources that every build had left out as a reference list. At 13:04Z a hub attack's counter-edge quoted it, so
    it counted as covered. The plan offered it `changed`, 6 of its 6 units new `since` the file's newest read, and
    the session told the user that it had gone unread since 12-04.
  - 2026-12-11, build of 13:08Z. §15 «Lagunas» of the software-factories note. A hub attack's counter-edge had quoted
    it at 22:42Z the day before.
    - The plan offered it with 14 of 14 units new.
    - The build's line said «1 of them changed since it was built». The report told the user that the section's
      text had changed since its last reading and that only the new text was read.
    - The extractor got `changed.whole`, and its contract said the section had been extracted before and its text
      had changed since.
    - Its extractor wrote `compilador-de-anthropic attacked_by autoria-del-modelo-conflicto`, a claim the earlier
      extractions had not, and the ground of 13:37Z grounded it.
  - Preparing the fix showed my premise was wrong for the second case. Two extractions had read «Lagunas» (11-13 and
    12-04), with the same text as today, and recorded it as holding no edge. Those reads went to the edgeless ledger,
    which the plan's `changed` check does not read. «Never read» would have been as false as «changed».
  - What both cases share: no record of the read ledger bears the section's title, the ledger holds none of its
    units, and the section counts as covered only because a claim written elsewhere quotes it. Its text had not
    changed.
- **Decision:** the build plan and `kg_section` apply 0.37.1's rule for new text to a covered section. It is a
  section a build has read only when a record of its file bears its title, or the title of the section it was cut
  from (`buildplan.section_was_read`, now shared with `unread_units`).
  - The plan gives a covered section `changed: {never_built: true, units}` in place of `{new_units, of, since}` when
    the ledger holds none of its units and it was never read by that rule. It is still offered, and read whole.
  - `sections_never_built` counts those rows among `sections_changed`. The five counts still split the sections.
  - The build's line (`_announce`) counts them apart: «cited by a claim but never built», after the sections that
    changed since they were built.
  - `kg_section`'s `changed` gives `never_built: true`, with `whole`, and `since: null`.
  - The extractor's contract and kg-build.md say what such a section is. In kg-build.md that covers the plan, the
    brief, the progress probe and the report, which counts them apart and never says their text changed. tools.md
    and ARCHITECTURE.md document the flag and the count.
- **Why «never built»:** the extractor's contract already calls a section that no claim was drawn from «a section
  never built» (0.34.0, for an edgeless section that `--again` brings back). «Built» is the plan's word for a section
  with claims drawn from it. The word is true of both cases: no build read the list of sources, and builds read
  «Lagunas» but drew no claim from it.
- **Why both conditions:**
  - The title alone would call a section never built after its heading was renamed together with a new paragraph,
    though its claims were drawn under the old title. One of its units is held, so it stays `changed`.
  - The units alone would call a built section never built after its text was rewritten whole. Its title is on
    record, so it stays `changed`.
- **Rejected alternatives:**
  - *Take an edgeless record of the section's current text as a read,* so that a plain build would skip «Lagunas».
    Its re-read paid: a claim that the earlier extractions had not written, now grounded. A claim written elsewhere
    that quotes a section recorded as holding no edge is itself a sign that the section holds a relation. And the
    fix asked for was about what the build says, not which sections it reads.
  - *A sixth count outside `sections_changed`.* The rows carry `changed`, so that the command's rule «to extract
    when … `changed`» and the progress probe hold unchanged. A sixth count would leave `sections_changed` counting
    fewer rows than carry `changed`.
  - *A row key of its own (`unread`).* Every rule that reads `changed` as «to extract» would need a second key. And
    «unread» is false of «Lagunas».
- **Not done:**
  - The number of changed sections that were built is a difference of two engine numbers, which the report may not
    compute (0.38.4). The report says how many were read again and how many of those were never built.
  - `--again` reads every covered section whole and says `again`. It does not mark which sections were never built.
  - A section recorded as holding no edge and quoted since shows as never built. Nothing says that a build read it
    once and found nothing: the edgeless ledger is not consulted. The extractor's contract says one may have.
- **Checked on field data:** copies of the first test project, with the read ledger cut to the records before each
  build, 8fdc72b against this release, no model:
  - «Lagunas», cut to before 2026-12-11 13:08Z: 8fdc72b gives `{new_units: 14, of: 14, since:
    2026-12-04T23:15:50Z}` and «1 section to extract (changed since it was built)». This release gives
    `{never_built: true, units: 14}` and «1 section to extract (cited by a claim but never built)».
  - §19, cut to before 2026-12-10 20:03Z, is `never_built` with 6 units. Eight more pieces of «Fuentes» show the
    same way in that copy. Today's canon holds the claims a later `--all` pass drew from them, and the cut ledger
    drops that pass's reads.
  - The project as it stands now gets the same plan from both, with `sections_never_built: 0`.
- **Pinned in:** `tests/test_fix_never_built_sections.py`, 22 tests. Against 0.38.6 the file does not import,
  since `section_was_read` does not exist there; with that function alone added, 18 of them fail.
  - The two field cases and their counts, the build's line, and the extractor's view.
  - A section that holds nothing new, recorded as read.
  - The two kinds of change that stay changed.
  - `--again`, a project built before the ledger, the rule, and the texts.
  - `tests/test_fix_first_write_baseline.py`: 0.38.2's field case is a third kind, a passage several sections
    repeat (NeSy §4.11). Its section is never built too, so its pin now reads `never_built` rather than `new_units ==
    of`.

## A lease test watches the writers' reads for a lease left behind, not the wave's wall clock (2026-12-11)

- **What it answers:** on PR #215, the windows-latest / Python 3.12 leg (run 48805597523, job 150054965452, attempt 1,
  2026-12-11 14:44–15:00Z) failed `tests/test_fix_lease_handoff.py::test_a_widened_handoff_never_leaves_a_lease_behind`
  on `assert wall < ttl * 0.8`: «the wave took 10.06s: a lease was left behind for its TTL», against 4.8 s, 0.8 of
  the test's 6 s TTL. Every assertion before it passed.
  - #215 touched neither the lease nor the test, and the lease code has not changed since 0.14.3. The other five legs
    passed the test, and the leg's re-run (attempt 2, 15:28–15:41Z) passed, after which #215 merged.
  - It was the test's first failure in 233 Windows legs since 0.14.3 (2026-11-13). The four other red Windows legs of
    that time failed other tests.
  - The leg's tests ran 836 s against 695 s in the re-run, 1.2× slower. The progress line holding the six lease tests,
    72 tests in all, took 69.5 s against 19.8 s, 3.5×: the runner was much slower while they ran.
  - The message named a cause the test had not seen. It read a lease left behind off the wall clock alone.
- **What the wall clock holds:** each writer's turn inside the lease, a `git rev-parse` among it (the test's vault is
  no git repository, and `_commit_batch` asks git whether it is one), and the waits the lease and its queue make by
  design. Measured on Windows 11 (Python 3.14, Defender on) with a replay of the widened wave that records what each
  writer waited on:
  - A wave takes 0.9 s on an idle machine, half of it the ten `git` calls, about 45 ms each.
  - On 2 CPUs shared with 4 busy processes, 34 of 300 waves passed 4.8 s, up to 11.4 s. In the five slowest the ten
    `git` calls took 8.3–9.3 s, about a second each, and the handoffs between turns under 1.1 s in all. No writer in
    any of the 300 read the record of a writer that had released. A burst of slow process starts, which the slow CI
    line suggests, makes such a wave on its own.
  - On 1 CPU shared with 2 busy processes, 58 of 200 waves passed 4.8 s, up to 8.9 s, and none of them left a lease
    behind either.
  - A ticket its owner cannot delete within the 50 ms retry, because a waiter holds it open (the ghost of the
    2026-07-30 addendum), parks the queue until `LOCK_QUEUE_STALL_SECS` sends the waiters to the unfair loop.
    Injected once per wave: 5.5 s idle, 6.1–8.5 s on 4 loaded CPUs, and nothing left behind.
  - A `git` call that runs to its 5 s timeout, or a release that spends up to 5 s retrying its rename, passes the bound
    the same way.
  - What does leave a lease behind on Windows is a release whose rename fails for its whole 5 s budget: the record
    stays until its TTL, the backstop by design. Injected, the waves took 9.4–14.9 s, and the waiters read the
    released writer's record.
  - Which of these the CI wave took, its log cannot say. The slow line and the natural waves of 10–11 s point to slow
    `git` starts. Nothing points to a lease left behind.
- **Decision:** the test watches for what it is named after, in the writers' own records.
  - A lease left behind is a record whose writer has released. The test stamps each `release()` as it returns, and
    checks every read `acquire()` makes through `LeaseLock._read`: a read that finds the record of a writer stamped
    before the read began fails the wave. Its reader stops there, since it would otherwise wait out the TTL, and the
    message names the reader, the record and how long after the release it was read.
  - The wall time appears only in that message.
  - The TTL goes back from 6 s to the lease's default, 120 s. A lease left behind no longer has to show as time, and
    the default keeps the lease far above what a writer spends in its turn by design (a `git` call's 5 s timeout, a
    release's 5 s of retries), so no holder's lease can lapse mid-wave and start a reclaim.
  - Before the waves, a canary checks the watch: a record left by a writer marked as released stops the next
    `acquire()`. After each wave all ten releases must have been stamped. A count of the reads that found the lease
    held was tried as that check first and dropped: on Linux a wave made as few as 3, so one could make none.
- **Checked**, on Linux and on the Windows machine above (Python 3.14):
  - Against 0.14.2's `acquire()` the test fails in its first wave, where the old bound needed a whole TTL: on Linux in
    0.10 s, «writer-host-4 read writer-host-2's record 0.009s after its release returned», and on Windows in
    0.20–0.29 s, 3 runs of 3. On Linux the file fails as in 0.14.3's check, 5 of its 6 tests. On Windows it failed 4
    of them in each of 4 runs: the unwidened wave passed there every time.
  - With a ghost ticket injected in every wave, the waves take 5.2–5.4 s on Linux and 5.5–6.5 s on Windows, all over
    the old bound, and the test passes. With a release that gives up, it fails at the first read after the release
    returned, 0.23 s after it on Linux and 0.18–0.19 s on Windows, in every run.
  - With nothing injected it passed on Windows 60 runs of 60, 120 waves: 40 idle, 0.70–0.85 s each, and 80 on 2 CPUs
    shared with 4 busy processes, two of them over the old bound, at 5.4 and 8.8 s. The file's 6 tests passed there in
    5 runs of 5.
- **Then the canary failed on CI's Windows leg, which runs Python 3.12** (this change's PR, run 48824362046, job
  150121435846): «Failed: DID NOT RAISE AssertionError».
  - The stamps came from `time.monotonic()`. Before Python 3.13 it is `GetTickCount64()` on Windows, which moves in
    15.6 ms steps; 3.13 moved it to `QueryPerformanceCounter()`. The canary stamps its release and reads at once,
    inside one step, so the two times tied and the read was not counted. In a wave a lease left behind would still
    have shown at a later read, a step on. The checks above ran Python 3.14 on Windows and could not see it.
  - The stamps now come from `time.perf_counter()`, which is `QueryPerformanceCounter()` on every Windows version, in
    0.1 µs steps. A tie is still never counted, since the read may have begun first.
  - Checked on Windows with Python 3.12.13. The committed test failed at the canary in 3 runs of 3; with
    `perf_counter` the file passed 5 runs of 5. The widened test passed 20 idle runs (waves of 0.70–0.84 s), 5 with a
    ghost ticket (5.3–6.0 s) and 30 on 2 CPUs shared with 4 busy processes. It failed 5 runs of 5 with a release that
    gives up, 0.19–0.20 s after the release returned, and 3 of 3 against 0.14.2's `acquire()`, in 0.22–0.38 s.
  - On 3.12 a loaded wave is slower than on 3.14. All 60 of those loaded waves passed 4.8 s, at 6.3–9.6 s, and none
    left a lease behind. A replay of 10 of them put 4.7–6.5 s in the ten `git` calls and 0.6–0.8 s in the handoffs.
    So on a busy machine running CI's Python, waves like the first failure's 10.06 s come with no lease left behind.
- **Found on the way, not fixed here:**
  - *Two contenders reclaiming one stale lock can leave the next holder's lease behind.* 0.14.3 accepted that two
    reclaimers of a stale lock can still race, and on Windows the race goes this way. `_reclaim_stale` moves a stale
    lock aside with `_replace_lockfile`, which retries a sharing violation after 50 ms, for up to 5 s. The retry
    renames whatever is at the path by then, not the record judged stale. If a second contender has meanwhile
    reclaimed that lock and created its own, the retry moves the live lock aside. When its holder releases while the
    lock is aside, the release finds nothing of its own, and the first contender then puts the record back: a lease
    left behind for its TTL, 120 s in production. Replayed step by step with two contenders of distinct pids and hosts
    and one injected sharing violation, and seen in the replay above after an injected give-up. It starts from a stale
    lock, a dead holder's or a lapsed one, so in the old test it could only have followed a first TTL and cost a
    second, over 12 s in all. Left for its own change.
  - *The stall valve can fire on a queue that is moving.* A waiter's progress counts against the best place it has
    seen. A first listing that misses tickets with earlier stamps, still being written, shows a place better than the
    real one, and the moves up that follow never beat it. All 8 of the unfair-loop entries in the 300 natural waves
    were this: a first place of 1 or 2, then 5 to 7, then steady progress, and the valve 4 s after the first listing.
    It costs fairness and some handoff time, never a lease.
- **Rejected alternatives:**
  - *Raise the TTL and keep a bound under it,* say 30 s and 24 s. A slow enough runner still fails it, and a leak takes
    a whole TTL to show.
  - *Shorten the stall valve and the retry budgets in the test.* That changes the lease under test.
  - *A thread that polls the lock file for a released writer's record.* On Windows its reads would add sharing
    violations to the renames it watches.
  - *Order a release and a read by a counter both take, instead of a clock.* It is exact whatever the clock, but the
    message's delay still needs a clock, and `perf_counter` already orders them to 0.1 µs wherever the suite runs.
- **Not done:** where the 10.06 s went stays unproven. Tests only: no version bump, no release.
- **Pinned in:** `tests/test_fix_lease_handoff.py::test_a_widened_handoff_never_leaves_a_lease_behind`.

## A reclaim moves a stale lock once, and a release finds its record where a reclaim moved it (2026-12-11)

- **What it answers:** a race found on 2026-12-11 while studying the Windows CI failure of PR #215, which was a slow
  runner and not this race (the test-only entry «A lease test watches the writers' reads for a lease left behind, not
  the wave's wall clock» lists it under "Found on the way"). The user asked for its own change, with three directions
  to measure before choosing.
  - `LeaseLock._reclaim_stale` moved a stale lock aside with `_replace_lockfile`, which retries a sharing violation
    (Windows) after 50 ms, for up to `LOCK_REPLACE_RETRY_TIMEOUT` (5 s). A retry renames whatever sits at the path
    by then, not the record `acquire()` judged stale.
  - The sequence: a dead writer's lock is stale; contender C1 judges it so, its move hits a sharing violation and it
    retries; meanwhile C2 judges the same lock stale, moves it aside, drops it, creates its own lock and enters; C1's
    retry moves C2's live lock aside; C2 releases, finds nothing of its own at the path and returns; C1 sees the lock
    it moved is live and puts it back. C2's record sits at the path though C2 has released: a lease left behind for
    its TTL, 120 s in production, and every waiter fails with the locked-vault error after `LOCK_ACQUIRE_TIMEOUT`
    (30 s).
  - A variant: while C2's lock is aside, a third contender creates its own, so two writers are inside, and C1's
    `os.replace` put-back then overwrites the third one's lock. On Windows that put-back can also fail against the
    third contender's open handle, and the fallback then wrote C2's record over it.
  - Replayed deterministically, threads with a distinct pid and host each and C1's first move made to fail once:
    after C2's release the lock held C2's record, and a third writer could not acquire.
- **The three directions:**
  - (a) the reclaim makes one move; a failed move loses the acquire, and the next attempt reads and judges again.
  - (b) the put-back: `_restore_or_copy_back` fell back to writing the moved record's content to the path when the
    rename back failed, which can bring back a released record.
  - (c) a release that finds its record missing looks for it in the sidelines.
- **The benches.** Each has 5 writers and 2 writers that crash holding the lease (TTL 0, so the lock they leave is
  stale at once), over a lock that starts stale, each LeaseLock with its own pid and host. Faults are injected into
  the lock file's renames and unlinks, each with probability 20 %: a sharing violation, and a sleep of up to 5 ms
  before the call (a writer descheduled between its decision and its system call). A round counts as leaving a lease
  behind when a writer read the record of a writer whose release had returned (on the first bench, also when the
  lock held one at the end).
  - *Threads* that poll the lock themselves every 0.5–2 ms, with a 2 s budget: the race at its most frequent.
  - *`Canon` writers* through `write_nodes`, `_acquire_lease_blocking` and the FIFO queue, as in production, with a
    3 s budget; the crashing writers take the lease through `acquire_lock`.
  - *Processes*, one per writer, polling like the threads: no GIL between them.
- **What measuring found, threads, 200 rounds:**

  | | no fault | sharing violations | descheduled | both |
  |---|---|---|---|---|
  | 0.38.7 | 10 | 29 | 45 | 69 |
  | (a) | 17 | 38 | 45 | 63 |
  | (a) + (b) | 6 | 47 | 65 | 80 |
  | (a) + (b) + (c), one look | 0 | 0 | 1 | 0 |
  | this release | 0 | 0 | 0 | 0 |

  - With no fault at all, 0.38.7 left a lease behind in 10 rounds. A thread descheduled between its read and its
    move moves a lock created meanwhile, with no retry involved, and the rest of the sequence follows.
  - (a) alone left about as many, more in two settings and fewer in one: a writer whose move failed tries again
    within 2 ms instead of after a 50 ms sleep, so it joins more of these races.
  - (a) + (b) left more whenever a fault was injected: its put-back retries the rename, or comes after a
    deschedule, and the owner's release has that much more time to come first.
  - (c) closes the sequence, since the record is always in one place, the path or the file it was moved to: either
    its owner's release drops it from that file, and the put-back's rename finds nothing, or the put-back lands first,
    and the release finds it at the path.
  - But a release that looked once could miss a record in motion: put back at the path after the release read the
    path, before it listed the sidelines, and moved aside again by another contender before its second read of the
    path. Traced, every case was a release that found its record nowhere and returned, or one that ran out of its
    3 rounds (`LOCK_RELEASE_ROUNDS`, the first draft). Over 1,000-round runs with seeds 11 and 13 it left a lease
    behind in 1 to 7 rounds of every 1,000, in each of five settings: the four above, and writers descheduled half
    the time for up to 20 ms. A second look 10 ms later left none in those 10,000 rounds.
- **Through `Canon` and the queue, 400 rounds per setting (seeds 7 and 11):** 0.38.7 left a lease behind in 0, 16, 0
  and 33 rounds (no fault, sharing violations, descheduled, both), and 0, 10, 0 and 46 writes failed.
  - (a) + (b) + (c) with the second look still left 16 of 400 with both faults, and 17 failed writes. With
    `LeaseLock.heartbeat` turned off, none and none: the heartbeat was the way in.
  - `_write_batch` heartbeats as its batch starts, and a heartbeat writes the record anew through `_atomic_write`, a
    second file that replaces the first at the path. A reclaim that judged the previous, stale lock can move the first
    file aside between the heartbeat's read and its write. Two copies of the record then exist: the release drops the
    one at the path, and the reclaim's put-back brings back the other after the release has returned. It breaks the
    one-place rule (c) relies on, at the moment the lease changes hands, which is when such a reclaim is in flight.
  - This release: none and none in all four settings.
- **Processes, 100 rounds:** with both faults 0.38.7 left a lease behind in 35 rounds and 51 writers ran out of
  budget; this release, none and none. With no fault, neither left one.
- **On Windows,** with no fault injected (the platform's own sharing violations), two runs of 200 rounds each:
  - threads: 0.38.7 left a lease behind in 7 and 9 rounds, and a release raised `PermissionError` 4 times in the
    second run; this release, none, and none raised;
  - through the queue: 0.38.7 in 3 and 1 rounds, failing 7 and 1 writes; this release, none and none;
  - two writers inside at once: 0.38.7 in 8 to 13 rounds of 200, this release in none.
- **Decision:** all three, and three more pieces the same race needs: the reclaim drops only the lock it judged, a
  release that finds its record nowhere looks once more, and a heartbeat leaves a young record as it is.
  - (a) `_reclaim_stale` moves once, with a plain `os.replace`. Any OSError but FileNotFoundError returns False, and
    `acquire()` returns False. Liveness stays on the rename side: nothing waits on this move but its own writer's next
    poll, about 10 ms at the front of the queue.
  - It drops only the lock it judged (`_moved_is_judged`): the moved record must equal the judged one, whole, and a
    judged unparseable file must still hold no record and be as old (a rename keeps the mtime). A heartbeat, another
    writer's lock, a young empty file and an unreadable one are all put back. Through 0.38.7 a moved file that held
    no record was dropped, a create still writing its record included, the 0.14.3 overlap by another road.
  - (b) `_put_back` moves the file back with `os.rename`, retried within `LOCK_REPLACE_RETRY_TIMEOUT` like the
    release's rename (the file retried is the reclaim's own sideline, so a retry cannot move another lock). It never
    writes the record. On Windows `os.rename` refuses an existing target (FileExistsError), so a lock a third writer
    created meanwhile stays with it, and the moved one stays aside for its owner's release. On POSIX a rename
    replaces: the third writer stays inside beside the owner, the 0.14.3 overlap, and its release finds no record of
    its own to drop. POSIX has no sharing violation, so the gap is the move's own moment, never a retry's.
  - The release's own put-back of a foreign lock goes through `_put_back` too. Through 0.38.7, when it failed, the
    release deleted the lock it had moved, a live writer's.
  - (c) `release()` that does not find its record at the path calls `_drop_own_sidelined`: it reads the files locks
    are moved to (`.stale-*` from reclaims, `.release-*` from releases) and unlinks the one holding its record. A
    FileNotFoundError on that unlink means the record went back to the path, and the release looks again. A release
    that finds its record at the path costs what it did; only one that does not lists the sidelines.
  - Found nowhere, on the path, in the sidelines and on the path again, it sleeps `LOCK_RELEASE_RELOOK` (10 ms) and
    looks once more; found nowhere again, it returns. A move and its put-back take microseconds, so the record has
    come to rest by then, at the path or in a sideline. Every other look that finds the record moving takes another
    contender's move, and those are few, so the looks end; `LOCK_REPLACE_RETRY_TIMEOUT` bounds them, past which the
    TTL is the backstop, as for a release whose rename never lands. It replaces the draft's 3 rounds.
  - `release()` reads the path through `_own_at_path`, which takes an OSError for "not here now": on Windows a read
    fails for a moment while another handle renames or deletes the file. Through 0.38.7 that error escaped
    `release()` before any move, the record stayed at the path, and the caller's `finally` turned a write that had
    landed into an error. The Windows bench caught it 4 times in 200 rounds on 0.38.7.
  - `heartbeat()` leaves a record younger than `HEARTBEAT_MIN_AGE_SHARE` of its TTL, a twelfth, 10 s of 120. A
    reclaim is in flight for milliseconds, and 10 s leaves a wide margin; a refresh that waits is at most 10 s late
    against a TTL of 120 and an interval of 40 s (`HEARTBEAT_REFRESHES_PER_TTL`); and the heartbeat tests' 2 s TTL
    refreshed at 1.5 s still refreshes. The up-front heartbeat of a batch on a lease just taken now writes nothing,
    which also saves a durable rewrite of the lock file (mkstemp, fsync, replace, directory fsync) per write. The
    projector's two heartbeats around its betweenness pass leave a young record too, so its unrefreshed gap can be that
    much longer.
- **What stays, measured:**
  - Two writers inside at once when several reclaim one stale lock. A move that takes a live lock leaves the path
    empty until the put-back, and a third writer can create its own lock in that gap. 0.14.3 accepted it ("a stale
    lock with two reclaimers can still race as before"). On Linux the benches show it in 100 to 162 rounds of 200
    with threads, 93 to 171 of 200 through the queue and 22 to 30 of 100 with processes, on 0.38.7 and on this
    release alike; on Windows, above, only on 0.38.7. Through the queue too: a writer's first attempt goes around it
    (the fast path of `_acquire_lease_blocking`), and every contender in these benches reaches a stale lock at the
    same moment, which in production takes a crashed writer and others arriving just then. A rename has no
    compare-and-swap, and none of the remedies below keeps liveness on the rename side.
  - A release can still miss a record that is moving during both of its looks, and a heartbeat past its first 10 s
    can still write a second copy while a reclaim from before the lease changed hands is in flight. Each takes a
    contender stalled between its read and its move, for 10 ms through both looks or for 10 s; no bench run showed
    either.
- **M6c, revisited:** M6c added the copy-back so that a live owner whose lock was moved aside would not lose it when
  the rename back failed. The retried rename keeps that for a transient failure, which is what M6c's test injected.
  A rename that fails for 5 s now leaves the lock aside, the path empty and the owner exposed until its release, and
  that release finds and drops it. The copy-back's own cost was the lease left behind, and on Windows it wrote over
  the third writer's lock that made the rename fail.
- **Rejected alternatives:**
  - *(a) alone.* The bench: no fewer leases left behind.
  - *A reclaim mutex,* a second lock file reclaimers take before moving. Progress would depend on deleting it, and a
    leaked one needs its own reclaim: the July 2026-07-30 lesson.
  - *A tombstone a release writes when it finds nothing,* which acquire() would treat as making that record stale.
    It changes the staleness rule and adds a stat to every judgment of a live lock.
  - *A marker a release leaves before it looks, which a put-back checks and then drops the record instead.* It
    would close the missed look in principle, at the cost of a new kind of file, its reaping, a marker per
    acquisition and a check in every put-back; the second look left nothing to close on any bench.
  - *A release that always lists the sidelines,* after a release at the path too, for a second copy. It would put a
    directory listing and the 10 ms look on every release, to catch what the heartbeat change keeps from forming.
  - *A heartbeat written in place,* one file whatever moves it. A reader could see a half-written record, and on
    Windows a lock file held open for writing makes every other writer's rename fail.
  - *A hard link for the put-back* (no overwrite on POSIX too). For a moment the record has two names, and a release
    that drops the sideline after the link landed returns with its record at the path.
  - *OS file locks,* as in 0.14.3.
- **Found on the way, not fixed here:** `dirlock._steal`, the provisioning lock's twin, still retries its move for 2 s,
  so it can move a lock dir created meanwhile, and its put-back can bring back one whose holder released. Its locks
  are per machine and pid-probed, so such a dir is stolen once its holder's process has exited, not after a TTL.
  `dirlock.py`'s header now says the two have diverged.
- **Checked:**
  - The 11 new tests fail on 0.38.7, each at its assertion, on Linux and on Windows, and pass on this release on
    both. The deterministic replay leaves the lock free and lets a third writer in.
  - On Windows: `os.rename` onto an existing file raises FileExistsError, even while that file is held open, and
    `os.rename`, `os.replace` and `os.unlink` of a file another handle holds open raise a sharing violation
    (WinError 32).
  - The full suite.
- **Pinned in:** `tests/test_fix_lease_reclaim_race.py` (11 tests); `tests/test_fix_canon.py` (M6c: a transient failure
  of the put-back is retried); `tests/test_fix_lease_handoff.py` (the widened wave widens `_put_back`, since the
  reclaim's move no longer goes through `_replace_lockfile`).

## A provision lock's steal moves once, and a release finds its dir where a steal moved it (2026-12-11)

- **What it answers:** the entry above found by reading, and left unmeasured, that `dirlock._steal`, the
  provisioning lock's twin of `LeaseLock._reclaim_stale`, still retried its move for up to 2 s. The user asked for it
  to be measured before anything changed: a replay, a stress bench, what a lock dir left behind costs a waiter, and
  only then a choice between porting 0.38.8 and something lighter.
  - The sequence is 0.38.8's, in directories. A dead provisioner's lock dir is stale, and C1 and C2 both judge it so.
    C1's `os.replace` meets a sharing violation, and `_replace_with_retry` tries again 20 ms later. Meanwhile C2
    moves the stale dir aside, removes it, creates its own and holds the lock. C1's retry moves C2's live dir aside.
    C2 releases, finds no dir at the path and returns. C1 sees that the dir it moved is live and puts it back: C2's
    dir sits at the path though C2 has released.
  - The steal got its retry with the release's, in the 2026-07-31 addendum ("the rename side of the line needs a
    retry to hold"). For a release, the retry is what makes its rename land. For a steal, it moved a dir nobody had
    judged.
  - Replayed with threads, each with its own pid and host, C1's first rename failing once with PermissionError: after
    C2's release, C2's dir was back at the path. A second replay needs no retry: C1 judges the stale dir and is held
    before its single move until C2 is inside, and the rest follows.
- **What a dir left behind costs a waiter:**
  - A waiter steals it once its holder's pid probes dead (`is_stealable` → `pid_probe`). Every holder of this lock in
    production is a `bootstrap.py` process, which exits once `provision()`'s `finally` has released, so a waiter
    steals the dir at its next poll, within `POLL_SECS` (2 s). And only a waiter with a build to do waits at all: one
    whose venv is ready leaves on `venv_current` without the lock (2026-07-30: a waiter needs an outcome, not a turn).
  - A pid that still probes alive after its process has ended keeps the dir until its heartbeat ages past
    `STALE_LOCK_SECS`, 30 minutes. That takes a POSIX zombie its parent never reaps (`os.kill(pid, 0)` succeeds on
    one), a pid Windows has handed to a new process, or a holder that lives on after its release. Meanwhile a
    foreground `bootstrap.py` waits it out (its `--wait` default, 1860 s, outlasts it), and the launcher, which waits
    at most 20 s of its 30 s connect window for the venv (`CONNECT`), starts every session that needs a build
    without the engine.
  - On the bench, with provisioners that live on after their release and both faults injected, 0.38.8 left a dir
    behind in 37 rounds of 200, each until the round's end, and 45 provisioners ran out of their 2 s budget behind
    one.
- **The benches.** 5 provisioners and 2 that crash holding the lock, over a lock dir that starts stale. A
  provisioner holds the lock up to 3 ms and polls every 0.5 to 2 ms with a 2 s budget. A round counts as leaving a
  dir behind when a provisioner read, at the path, the `info` of a holder whose release had returned, or the path held
  such a dir at the end. Every round's temp dir is removed when the round ends.
  - *Threads*, each writing its own pid and host into its `info` and keeping its own ownership tokens, while a
    simulated process table answers `pid_probe`. A provisioner's pid dies 50 ms after its release, a crasher's the
    moment it holds the lock. Faults can be injected into every rename of a lock dir or a sideline, each with
    probability 20 %: a sharing violation (PermissionError), and a sleep of up to 5 ms before the call (a provisioner
    descheduled between its decision and its call).
  - *Processes*, one per provisioner, with real pids and the real probe. Each exits right after its release, as a
    `bootstrap.py` process does, and the parent reaps it at once.
  - On Linux, and on Windows through WSL interop (Python 3.14), where the platform's own sharing violations stand in
    for the injected ones.
  - The bench compresses production into its worst moment. A stampede there is a few workers (a hook's and a
    launcher's per session start) polling every 2 s, and a holder keeps the lock for a build, or for one check at a
    build's end. The counts compare variants; they are not production rates.
- **The variants:** (a) one move, the steal's retry removed; (c) 0.38.8's release ported: a release that does not
  find its dir at the path takes it from the sideline it sits in, looks once more 10 ms later, and never deletes a
  foreign dir; and (a) + (c). Tracing (a) + (c) on Windows added two more, below: (b) a put-back by `os.rename`, and
  (d) a release that removes a dir it took from a sideline only once it finds it where it renamed it to. This release
  is all four.
- **What measuring found on Linux,** threads, 200 rounds:

  | | no fault | sharing violations | descheduled | both |
  |---|---|---|---|---|
  | 0.38.8 | 5 | 30 | 12 | 40 |
  | (a) | 2 | 14 | 19 | 32 |
  | (c) | 0 | 0 | 0 | 0 |
  | (a) + (c) | 0 | 0 | 0 | 0 |
  | this release | 0 | 0 | 0 | 0 |

  - With no fault at all, 0.38.8 left a dir behind in 5 rounds: a thread descheduled between its judgment and its move
    takes a dir created meanwhile, with no retry involved.
  - (a) alone leaves fewer in three settings and more with deschedules alone, 19 against 12, and the second replay
    above fails on it.
  - (c) alone closes it on Linux. On POSIX a put-back onto a path that a third provisioner's full dir holds fails at
    once (ENOTEMPTY), so a release whose own move took a foreign dir is looking again within microseconds, and finds
    its own dir wherever the steal has left it.
  - Over 1000 rounds with both faults: (a) + (c) none on two seeds, this release none on a third. With a 50 ms poll
    and both faults: 0.38.8 27 rounds of 200, (a) + (c) and this release none. With provisioners that live on after
    their release, both faults: 0.38.8 37 rounds, and 45 provisioners ran out of their budget behind a dir left
    behind; (a) + (c) and this release none and none.
  - Processes, no fault: 0.38.8's release left a dir behind in 10 rounds of 1900, over every run of it (the controls
    under «Found on the way» included), and this release's in none of 1600. With both faults, 100 rounds: 0.38.8 21,
    (a) + (c) and this release none.
  - (b) and (d) change nothing on POSIX, where a rename goes by name.
- **What measuring found on Windows,** threads with no fault injected, 200 rounds at each poll (1000 at 2 ms from
  (b) on), and with injected deschedules and a 2 ms poll, 200 rounds per seed unless noted:

  | | 2 ms poll | 50 ms poll | descheduled |
  |---|---|---|---|
  | 0.38.8 | 51 | 10 | 89 |
  | (a) | 8 | 0 | |
  | (c) | 4 | 4 | |
  | (a) + (c) | 0 | 0 | 2 |
  | (a) + (b) + (c) | 0 | 0 | 2 and 2 |
  | this release | 0 | 0 | 5, 5 and 3 of 400 |

  - 0.38.8 left a dir behind in a quarter of the stampede rounds, and in 89 of 200 with deschedules.
  - (c) alone left 4 at both polls. Two of the three rounds traced show the sequence (b) answers, below, with the
    steal's retry as its way in.
  - (a) + (c) left none in 1000 rounds either, but 52 provisioners ran out of their budget there, and the run took
    223 s. With (b): 5 and 63 s; this release: 4 and 68 s.
  - Processes, no fault, 100 rounds: 0.38.8 left a dir behind in 43 rounds, for a median of 12 ms and at most 2.0 s,
    and 45 provisioners ran out of their budget, 25 of them behind such a dir. (a) + (b) + (c) and this release:
    none, and none ran out.
- **What tracing found on Windows:**
  - *(b).* The three rounds traced of (a) + (c) with deschedules share one sequence. A steal descheduled before its
    single move takes a holder's dir while the holder's release is moving it, and the release's move takes a dir
    another provisioner has created meanwhile. The steal puts the holder's dir back. The release puts the other dir
    back onto that path: Windows never lets a dir replace another, and `os.replace` refuses with PermissionError
    (WinError 5), the error of a sharing violation, so `_replace_with_retry` retried it for its whole 2 s, against the
    release's own dir, and the release returned past its budget with its own dir at the path. `os.rename` refuses with
    FileExistsError (WinError 183), which is not retried: the put-back gives up at once, and the release looks again.
  - *(d).* `MoveFileExW` opens its source, then renames the object it opened. Two renames of one dir that overlap
    both succeed, and the dir ends where the later one puts it. Traced on (a) + (b) + (c): a release renamed its dir
    out of a steal's sideline while the steal's put-back, which had opened it first, was landing. Both returned
    success, the put-back landed last, and the release removed a name that held nothing and returned with its dir at
    the path. A release now removes a dir it took from a sideline only once it holds its token where it renamed it
    to; gone from there, the dir went back to the path, and the release looks again.
  - *What (d) does not close.* The four rounds traced on this release show the same overlap, landing after the check.
    A steal and the holder's release both moved the holder's dir from the path, and both moves succeeded. One of the
    steal's renames, its move or its put-back, opened before the release's move landed and landed after the release
    had checked its token: during the removal, or just before it. The removal removed nothing or part, and the steal
    put the dir back with its `info`. No look before the removal can see that, and `shutil.rmtree` cannot report it:
    on Python 3.14 it skips whatever vanishes under it. So the deschedule column stays at about 1 % of rounds from
    (a) + (c) on: (b) and (d) each close the sequence they were traced from, and the rounds that remain follow this
    one.
- **Decision:** port 0.38.8's (a) and (c), with its rule that a release never deletes a foreign dir, and add (b) and
  (d).
  - (a) `_steal` moves with a plain `os.replace`. Any OSError returns False, and so does `try_acquire`. Liveness stays
    on the rename side: a failed steal costs its provisioner one poll, 2 s, and the stale dir is still there to be
    judged. The release's moves keep `_replace_with_retry`.
  - (c) `release` pops its token and looks, within `_REPLACE_TIMEOUT`. Its dir at the path is released there
    (`_release_at_path`: moved to a `.release-*` of its own, its token checked, removed). A dir of its in a sideline is
    taken from there (`_drop_own_sidelined`): renamed whole to a `.release-*` of its own, then removed, so a put-back
    racing it finds nothing; a FileNotFoundError on that rename means the dir went back to the path, and the release
    looks again. Found nowhere, it looks once more `_RELEASE_RELOOK` (10 ms) later, and found nowhere again, it
    returns. A release that finds its dir at the path costs one read of its `info` more than it did.
  - `_release_at_path` leaves a foreign dir it moved and could not put back in its sideline, for that dir's holder to
    take. Through 0.38.8 the release removed it after its retries.
  - (b) `_put_back` serves the steal and the release alike: `os.rename`, retried for a sharing violation only, True
    when it lands. A dir that does not go back is never removed.
  - (d) `_drop_own_sidelined` reads the token where it renamed the dir before it removes it, one read more.
  - Not ported from 0.38.8:
    - *The whole-record comparison* (`_moved_is_judged`). `_steal` drops a moved dir only when that dir is itself
      stale (`is_stealable_sidelined`: a dead pid, an aged heartbeat, an info-less dir past its grace), and a stale
      dir is the steal's to drop, whichever it is. The lease needed the comparison because it dropped any moved file
      that held no record.
    - *The heartbeat's young-record rule.* A dir lock's heartbeat writes a file inside the dir. It never makes a
      second copy of the dir, so a dir is always in one place, the path or one sideline.
- **What stays:**
  - The Windows rounds above: about 1 % of the bench's stampede rounds with injected deschedules, none without them
    in 1000, none with processes in 100. A dir left that way stays until its holder's pid probes dead, which for a
    `bootstrap.py` holder is its exit, right after the release: one poll for a waiter.
  - Two provisioners inside at once when several steal one stale lock: a move that takes a live dir leaves the path
    empty until its put-back, and a third provisioner can create its own dir in that gap. 0.14.3 accepted it for the
    lease, and a rename has no compare-and-swap. Threads on Linux: 35 to 56 rounds of 200 on 0.38.8, 22 to 57 on this
    release. Processes on Linux, no fault: 11 to 22 rounds of 100 on 0.38.8 and 19 to 24 on this release, and with
    Python's garbage collector off 16 and 19 against 20 and 15. On Windows, threads with a 2 ms poll: 5 of 200 on
    0.38.8, 29 of 1000 on this release; with deschedules 17 of 200 against 139 of 1200; processes 14 of 100 against 10.
- **Rejected alternatives:**
  - *Nothing.* Where a dir is left behind most often, a waiter steals it within 2 s of its holder's exit. But on
    Windows 0.38.8 left one in 43 of 100 rounds of real processes, and a pid that probes alive turns it into 30
    minutes of sessions without an engine.
  - *(a) alone.* A release still returns while its dir sits in a steal's sideline: 2 to 32 rounds of 200 on Linux,
    and 8 on Windows with a 2 ms poll.
  - *(c) alone.* On Windows the steal's retry still takes live dirs, and a release's put-back waits out its budget
    against its own dir: 4 rounds of 200 at both polls.
  - *Judging again before each retry.* It leaves the window (a) leaves, between the last judgment and the move, with
    more code, and a failed steal costs one 2 s poll once per stale lock.
  - *`_moved_is_judged`.* It closes nothing here, as above.
  - *A release that looks again after its removal.* `shutil.rmtree` cannot say whether the dir left during the
    removal, so it would need a removal of its own, and a later look catches only the put-backs that land before it.
- **Found on the way, not fixed here:**
  - `try_acquire` writes its `info` to the path, `(lock / "info").write_text(...)`, a moment after its `mkdir`, and
    when that write fails, `shutil.rmtree(lock)` removes whatever dir sits at the path, a third provisioner's
    included. A rename of the path that lands in that moment takes the new dir aside before its `info` exists: the
    creator's write fails, and it removes the path and gives up. The mover then puts the dir back without `info`, and
    every waiter waits out its 5 s grace (`_INFO_GRACE_SECS`). Traced with processes on Linux, the mover is a steal
    whose single move lands just after the stale dir was replaced, and on 0.38.8 also a release, which moved whatever
    sat at the path: 5 of 14 failed `info` writes there, none of 11 here, where a release reads its token first.
  - On the bench it accounts for every give-up, and its count follows timing too fine to compare versions by.
    Processes on Linux, no fault, 100 rounds: 0.38.8 30 to 77 provisioners, this release 131 to 180. But 0.38.8 with
    this release's release code added and never called gave 89 and 152, and this release with 0.38.8's release 35
    and 50. With Python's garbage collector off in every process: 0.38.8 28 and 25, 0.38.8 with the code never called
    28 and 20, this release 49 and 42; traced, with the collector off, 0.38.8 18 and this release 14. So the
    collector made most of the difference, and the bench cannot tie what is left to the release's logic. On Windows,
    processes: 5 on 0.38.8, none here. Threads on Linux: 43 to 86 per 200 rounds on 0.38.8, 45 to 110 on this
    release.
  - In production a waiter polls every 2 s (`POLL_SECS`), so an orphan costs it up to about 5 s more. The destructive
    part is the creator's `rmtree` of a path it no longer holds.
  - `_reap_stale_orphans` judges a sideline by its dir's mtime, which a heartbeat written into a file inside never
    changes. A live holder's dir left aside by a put-back that did not land is reaped 30 minutes after its last entry
    changed, whether its holder still runs or not.
  - `LeaseLock` renames files, and Windows renames a file the same way, by the object it opened. Whether 0.38.8's
    lease shows rounds like the ones (d) does not close was not measured.
- **Checked:**
  - The 8 new tests: seven fail on 0.38.8, each at its assertion, and all pass here. (a) + (c) fails the two that play
    Windows renames, and (a) + (b) + (c) the one for (d). They ran on Linux: the Windows Python used for the benches
    has no pytest. The two replays were also run against (a) and (c): (a) passes the first and fails the second, (c)
    passes both.
  - On Windows (Python 3.14): `os.replace` of a dir onto an existing dir, empty or not, raises PermissionError
    (WinError 5), and `os.rename` raises FileExistsError (WinError 183); renaming a dir while a file inside is open
    for reading raises PermissionError (WinError 5) with either call.
  - The full suite. The benches removed every temp dir they created.
- **Pinned in:** `tests/test_fix_dirlock_steal_race.py` (8 tests);
  `tests/test_bootstrap.py::test_a_steal_whose_move_meets_a_sharing_violation_loses_the_round`, which replaces
  `test_steal_survives_a_transient_sharing_violation`.

## A provision lock's dir reaches the path with its owner's info inside, and a steal drops a moved dir without one (2026-12-11)

- **What it answers:** the entry above found on the way, and left unmeasured, that `dirlock.try_acquire` made its dir
  at the lock path with `lock.mkdir()` and wrote `lock/info` a moment later, by path. The user asked for it to be
  measured before anything changed: a replay with threads, a stress bench, what it costs a waiter, and only then a
  fix.
  - The sequence. A dead provisioner's dir is stale, and B judges it so, then is descheduled before its single move.
    A judges it stale too, moves it aside, removes it and makes its own dir at the path. B's move lands now and takes
    A's new dir aside before its `info` exists. What A's write by path finds decides the rest:
    - nothing: the write fails, and `shutil.rmtree(lock)` removes whatever sits at the path by then. B finds the dir it
      moved young and without `info`, takes it for an acquire in flight, and puts it back: a dir nobody holds, which the
      info grace (`_INFO_GRACE_SECS`, 5 s) keeps from every steal;
    - a dir a third provisioner C made meanwhile, and already holds: A's `rmtree` removes it when A's write failed
      first, and A's write replaces C's `info` with its own when C was quicker. C builds with no lock dir that names
      it, and another provisioner can get in beside it.
  - Found while measuring, on POSIX: a put-back lands on an empty dir too, since rename(2) replaces one. A steal that
    moved a live holder's dir and puts it back while a new dir sits empty at the path replaces that dir, and the new
    dir's creator then writes its `info` into the holder's dir.
  - Replayed with threads, each with its own pid, host and tokens (0.38.9's `as_process`): the orphan, the removal of
    C's dir, and A's `info` in C's dir. Each fails on 0.38.9 at its assertion, 15 runs in 15.
- **What it costs:**
  - An orphan makes every waiter with a build to do wait until the dir is 5 s old. A waiter polls every 2 s
    (`POLL_SECS`), so the next provisioner gets in 5 to 7 s after the orphan was made, where it would have got in at
    its next poll. On the bench with an 8 s budget (threads, 100 rounds), 57 provisioners waited more than 1 s on
    0.38.9, at most 5.04 s, and 9 ran out of even 8 s, behind an orphan made late in their wait or a second one.
  - Two provisioners inside at once is what the lock exists to prevent: two builds of one venv, and the second takes
    the first's half-built venv for an interrupted build and removes it (`do_install`'s reclaim).
  - It takes a stale lock, left by a provisioner that died holding it, and two provisioners judging it within
    microseconds of each other, as a session start's hook and launcher can.
- **The benches** are the entry above's, with the acquire's moment counted. 5 provisioners and 2 that crash holding the
  lock, over a lock dir that starts stale; polls every 0.5 to 2 ms, a 2 s budget, holds of up to 3 ms. Threads each with
  their own pid, host and tokens; processes with real pids and Python's collector off in every child, since the entry
  above found that the collector moved the give-ups behind an orphan more than the code did. Faults, when injected, hit
  every rename of a lock dir with probability 20 % each: a sharing violation, and a deschedule of up to 5 ms. Linux, and
  Windows (Python 3.14) through WSL interop. Counted per run:
  - *orphans*: rounds whose path held, once every provisioner was done, a dir without `info`;
  - *give-ups*: provisioners that ran out of their budget;
  - *removals*: `rmtree(lock)` calls of an acquire whose `info` write had failed, and what they removed;
  - *writes over another's*: `info` writes by path that landed on another provisioner's `info`;
  - *two inside*: rounds in which two provisioners were inside at once;
  - *wait*: a provisioner's time from the round's start to its acquire, as a median over the provisioners that got
    in, and over the rounds in which all five got in, since a give-up's wait is never counted.
  - Every round's temp dir was removed when the round ended.
- **The variants:** (s) the staged acquire: the dir is made aside with its `info` and heartbeat inside and renamed into
  place; (d) a steal drops a moved dir that has no `info` file instead of putting it back; and three lighter
  alternatives on 0.38.9, below. This release is (s) + (d). (d) changes nothing on Linux, where a rename goes by name
  and a steal never moves a dir in the middle of its removal; the Linux runs of (s) stand for this release there, and
  this release's code ran once each to confirm it.
- **What measuring found on Linux,** (s) against 0.38.9, three runs each, and two more below:

  | | orphans | give-ups | removals (of a live lock) | writes over another's | two inside |
  |---|---|---|---|---|---|
  | threads, no fault, 200 rounds: 0.38.9 | 22, 26, 26 | 98, 121, 119 | 91, 109, 109 (0, 1, 1) | 43, 34, 22 | 29, 27, 24 |
  | (s) | 0 | 0 | 0 | 0 | 19, 17, 18 |
  | threads, both faults: 0.38.9 | 28, 28, 26 | 95, 85, 82 | 112, 99, 116 (0, 2, 1) | 44, 36, 42 | 35, 46, 39 |
  | (s) | 0 | 0 | 0 | 0 | 25, 20, 30 |
  | processes, no fault, 100 rounds: 0.38.9 | 8, 11, 3 | 56, 77, 21 | 35, 16, 25 (0, 0, 1) | 25, 25, 26 | 10, 12, 13 |
  | (s) | 0 | 0 | 0 | 0 | 5, 8, 8 |
  | processes, both faults: 0.38.9 | 6, 7, 5 | 23, 24, 20 | 34, 41, 35 (0, 0, 0) | 18, 25, 28 | 11, 24, 22 |
  | (s) | 0 | 0 | 0 | 0 | 14, 14, 11 |

  - Every give-up on 0.38.9 was behind an orphan.
  - The orphans, removals and writes are zero by construction once nothing is written by path and nothing at the path
    is removed. What measuring adds is that nothing took their place: no give-ups, and fewer rounds with two inside.
  - Most removals removed nothing (the write had failed on an empty path); up to 19 per run removed a dir without
    `info`, another acquire's in flight, and up to 2 a live holder's.
  - Where the writes over another's came from, counted in two more runs of each. Threads: 30 and 27, of which 17 and 17
    landed on the `info` of a holder already inside, 12 and 9 on that of a provisioner whose acquire had not returned
    yet, and 1 and 1 on a crasher's; 34 and 30 put-backs in those runs were called while a new dir sat empty at the
    path, which rename(2) replaces. Processes: 23 and 33, of which 17 and 30 on a provisioner's `info` and 6 and 3 on a
    crasher's, with 1 and 0 put-backs onto an empty dir: nearly all landed in a dir another provisioner had made at the
    path in the gap. Two inside in those runs: threads 30 and 29 on 0.38.9, 15 and 19 on (s); processes 9 and 22 on
    0.38.9, 11 and 16 on (s).
  - With both faults, processes had two inside about as often on (s) as on 0.38.9 (11 to 14 rounds against 11 to
    24); everywhere else, less often.
  - This release's code, run once each without faults: no orphan, give-up, removal or write over another's; two
    inside in 22 rounds of threads and 12 of processes, and a median wait of 26.4 and 11.8 ms.
  - Waits. Uncontended, an acquire and its release cost 603 µs on (s) and 611 on 0.38.9, and a poll of a held lock 23
    and 24 µs. On the bench (s) is slower to get in, at the median over the provisioners that got in: threads 26.2 to
    27.2 ms against 23.5 to 24.1 without faults, 29.5 to 30.6 against 23.6 to 24.3 with both; processes 11.3 to 12.5
    against 8.7 to 9.2, and 16.1 to 17.5 against 10.3 to 11.8 with both. Over the rounds in which all five got in, which
    leaves out 0.38.9's rounds with a give-up, the gap stays: threads 27.2 and 26.2 ms against 24.1 and 23.7, processes
    11.3 and 11.5 against 9.3 and 9.1. A provisioner that finds the path free makes its dir before it can take the path,
    and the ones that lose the race made theirs for nothing and remove it.
- **What measuring found on Windows,** 200 rounds of threads per run, 100 of processes:

  | | orphans | give-ups | two inside |
  |---|---|---|---|
  | threads, no fault: 0.38.9, 6 runs | 0 in all | 0 in all | 2 to 8 |
  | (s), 5 runs | 3 to 11 | 8 to 32 | 0 in all |
  | this release, 6 runs | 1 in one run | 2 in that run | 0 in all |
  | threads, deschedules: 0.38.9 | 0, 0, 1 | 0, 0, 4 | 37, 36, 41 |
  | (s) | 3, 3 | 10, 10 | 10, 7 |
  | this release | 0, 0, 1 | 0, 0, 1 | 15, 15, 10 |
  | processes, no fault: 0.38.9 | 0, 0 | 0, 0 | 23, 21 |
  | (s) | 3, 4 | 13, 23 | 4, 2 |
  | this release | 0, 0 | 0, 0 | 1, 2 |

  - Windows never renames a dir onto a dir: `os.rename` onto one, empty, holding a file, or holding a file another
    handle has open, refuses with FileExistsError (WinError 183). Onto a free path while a file inside the source is
    open it raises PermissionError (WinError 5), the sharing violation the acquire's rename retries.
  - So 0.38.9 left no orphan there. It had two inside instead: a steal moved a live dir, and a third provisioner's
    `mkdir` took the path before the put-back. 25 to 64 put-backs per run were called while a new dir sat empty at the
    path, and refused; one that put back a live holder's dir left it aside while the new dir's creator got in.
  - (s) cut two inside, and brought orphans 0.38.9 did not have. Traced in two runs by the file id of the dir put back:
    every put-back that left a dir without `info` at the path was a steal's, of a stale dir, the round's dead one (3 and
    1 in the two runs) or a crasher's (4 and 2). `MoveFileExW` renames the object it opened (the entry above), so two
    steals that judged one stale dir both opened it at the path. The first moved it aside and removed its files; the
    second's move, landing then, took the emptied dir on to its own sideline. Its re-check found a young dir without
    `info` and put it back. On 0.38.9 the first steal's `mkdir` reached the path before that put-back, which was
    refused; (s) makes its dir aside first, and the put-back won. 0.38.9 is not free of it either: in its run with
    deschedules, traced, one of the two put-backs that left a dir without `info` at the path was a steal's of a
    crasher's dir emptied that way.
  - (d) closes it: a moved dir with no `info` file is dropped, and the steal goes on to put its own dir in place.
  - This release's two remaining orphans. Without faults, one round in 1,200 of threads left one; the three runs
    among those 1,200 that were traced left none, so what left it is not known. With deschedules, traced, four
    put-backs left a dir without `info` at the path, and one round ended with one: a steal's put-back of a
    provisioner's dir, the entry above's overlap of a put-back with the holder's release, and three of dirs the trace
    could not name. It names a dir by the id its holder read at the path once in, so a dir moved before that read
    goes unnamed; none was the round's dead dir.
  - A released holder's dir left at the path (the entry above's overlap), with deschedules: 2, 2 and 0 rounds on
    0.38.9, 6, 0 and 3 on this release; none without deschedules on either.
  - Two inside fell with (s) on every bench but one, on Linux too: with processes and both faults it stayed about
    where it was. The rounds that remain are the entry above's: a steal moves a live dir, and a third provisioner
    takes the path before the put-back. A provisioner that finds the path
    free makes its dir before it can take the path, so the put-back lands first more often than it did against a
    `mkdir`, which takes the path the moment it finds it free.
  - Waits. Uncontended, an acquire and its release cost 2.3 ms on (s) and 2.5 on 0.38.9, and a poll of a held lock
    190 and 283 µs: `os.path.lexists` costs less than a `mkdir` that fails there. On the bench a provisioner got in
    later: threads 27 to 28 ms at the median on this release, 17 to 19 on 0.38.9, and 23 to 25 against 16 to 18 with
    deschedules; processes 48 and 50 against 37 and 40.
- **Decision:** make the dir aside and rename it into place, and drop a moved dir that has no `info` file.
  - `try_acquire` makes `<lock>.acquire-<pid>-<ns>`, writes its `info` and heartbeat inside, renames it to the path
    with `os.rename`, retried for a sharing violation only (`_replace_with_retry`), and records its token once the
    rename has landed. The rename is the acquire. It never lands on a dir that holds files (Windows never renames onto
    a dir, POSIX only onto an empty one), so a dir at the path names its holder from the moment it is there, and
    nothing an acquire writes reaches another provisioner's dir. There is no write by path left in the acquire, and no
    removal of the path: a staged dir that does not go in is removed, and only it.
  - It looks at the path first (`os.path.lexists`). Something there is judged and stolen as before, so a poll of a
    held lock costs what it did; a free path is staged and renamed.
  - `is_stealable_sidelined` reads a moved dir with no `info` file as stealable, whatever its age, so `_steal` drops
    it and goes on to put its own dir in place. No dir of this version is at the path without `info`; one a steal
    moves is being removed, or it is an older version's acquire whose write by path then fails, as it does whenever a
    steal moves its dir, and it polls again. Put back, such a dir had no owner once that acquire gave up: the orphan
    above. An `info` file that does not parse keeps the grace: an older version's write in flight.
  - `_reap_stale_orphans` sweeps `.acquire-*` too: a crash between the staging and the rename leaves one, which blocks
    nobody.
  - Liveness stays on the rename side (2026-07-30, and its addendum): the acquire is a rename, as the steal and the
    release are, and the one removal an acquire makes is of its own staged dir, which blocks nobody if it fails.
  - It is the lease's create discipline in a dir. `LeaseLock` writes its record through the descriptor its O_EXCL
    create returned, so the record lands only in its own file; no call makes a dir and opens it.
  - Kept: the info grace at the path (`is_stealable`), for an older version's dir in the middle of its acquire.
- **What stays:**
  - Two inside when a steal moves a live dir and a third provisioner takes the path before the put-back (the entry
    above), in the tables.
  - On Windows, the entry above's overlap of a put-back with the holder's release, as above. When the release has
    removed the `info` by the time the put-back lands, the dir waits out the info grace instead of its holder's exit.
  - An older version's acquire still makes its dir at the path and writes its `info` by path, and when that write
    fails it removes whatever sits at the path, a dir of this version included. On POSIX this version's rename also
    replaces such a dir while it is empty, and the older acquire's `info` then lands in this version's dir. It takes
    two plugin versions provisioning one venv in the same microseconds, during an update. On Windows the rename
    refuses, and the older dir is judged as before.
  - On the bench a provisioner gets in a few milliseconds later, as above. A provisioner polls every 2 s.
- **Rejected alternatives:**
  - *Nothing.* An orphan costs a waiter 5 to 7 s, once per stampede, and only a waiter with a build to do. But the
    same window lets a second provisioner in beside a holder: an acquire wrote its `info` into another provisioner's
    dir 18 to 44 times per run above, and removed a live holder's lock up to twice. Two builds of one venv remove
    each other's work.
  - *(s) alone.* Its Windows orphans, above.
  - Three lighter changes to 0.38.9, each run once with threads (200 rounds, no fault). 0.38.9 itself, over five such
    runs: 22 to 33 orphans, 98 to 154 give-ups, 91 to 119 removals, 22 to 43 writes over another's, 24 to 30 rounds
    with two inside, a median wait of 23.5 to 24.1 ms.
    - *An acquire whose `info` write failed removes nothing* (vkeep): no removals, but 18 orphans, 88 give-ups, 35
      writes over another's and 35 rounds with two inside.
    - *A steal that moved a dir without `info` removes it and loses the round* (vdrop): 7 orphans, 27 give-ups, 147
      removals (1 of a live lock), 31 writes over another's, 33 rounds with two inside.
    - *Both* (vkeepdrop): no orphan, give-up or removal, and 0.38.9's wait (23.7 ms). But 17 writes over another's
      and 31 rounds with two inside, where (s) has none and 15 to 19. With processes (100 rounds, no fault): no
      orphan, 39 writes over another's and 24 rounds with two inside, where (s) has none and 5 to 16, at 0.38.9's
      wait (9.1 ms).
    - None of them stops an acquire's write by path from landing in another provisioner's dir, which lets a second
      provisioner in. That takes a dir that reaches the path with its `info` inside: (s). None was run on Windows.
  - *Writing the `info` through a handle to the new dir.* No call makes a dir and opens it, so the open by path after
    the `mkdir` keeps the moment, and `dir_fd` is not supported on Windows.
  - *A rename that never replaces (`renameat2(RENAME_NOREPLACE)` on Linux, `renamex_np(RENAME_EXCL)` on macOS, through
    ctypes).* It would close the mixed-version case on POSIX, at the cost of a call per platform in a leaf that must
    import under a bare system Python.
  - *Looking at the path again just before the rename.* A look closes nothing: the rename is the only step that
    decides.
  - *Dropping the grace at the path too.* An older version's dir in the middle of its acquire would be stolen by any
    poll that lands in its window, not only by a steal that moved it by mistake.
- **Checked:**
  - The 9 new tests pass here, 10 runs of the file in 10. The three replays fail on 0.38.9 at their assertions, and
    so does the one for (d), which fails on (s) alone too. The five on the staged acquire fail on 0.38.9, which has
    none of it. They ran on Linux: the Windows Python used for the benches has no pytest.
  - The replays against the lighter alternatives: vkeep fails all three; vdrop passes the orphan's and fails the
    other two; vkeepdrop passes the orphan's and the removal's, and fails the write's.
  - The worktree's `dirlock.py` is the code the benches ran as this release, docstrings and comments aside.
  - On Linux, rename(2) of a dir onto an empty dir replaces it, and onto a dir holding a file refuses with ENOTEMPTY,
    with the file open too. On Windows, the renames above.
  - The full suite (3402 passed, 3 skipped), `check_donors_clean.py`, `validate_plugin.py` and `claude plugin validate
    --strict`. The benches removed every temp dir they created, and the Windows bench dir was removed at the end.
- **Pinned in:** `tests/test_fix_dirlock_acquire_window.py` (9 tests).

## A rejected proposal waits for a node judged not to stand, instead of coming back on every source change (2026-12-16)

- **What it answers:** the second looks of the first test project. Asked which of the small fixes noted and not done I
  would do first, I measured them on the project's audit log and recommended this one, and the user approved it
  («Sí, prepáralo»).
  - Since 0.22.4 the plan queues every rejected item a source changed under. From 2026-11-22 to 2026-12-11 that was 89
    second looks, and none changed a verdict.
  - 37 of them were on a proposal, an edge with no span of its own, with an end judged not to stand. Counting from
    0.37.2, when the flags began to read new text only, it is 23 of 41. On 2026-12-11 it is 13 of 20, 10 of them the
    star of one generated compression.
  - A grounder can only reject such an edge again. `kg_ground` refuses to promote a proposal into a rejected, failed or
    obsolete node (`hypothesis-into-non-live-node`, 0.17.1), and the grounder's contract says to reject it, because
    what it reduces to does not stand.
  - Three of the five grounders of the 2026-12-11 pass judged nothing but second looks, and took 309K of the pass's
    480K new input tokens.
  - On 2026-12-11 I had blamed the three-word bar of the flags. That was not it: a quarter of the claim's words as well,
    which a wake asks for since 0.37.4, would have kept 20 of 35 flags, since these claims are short (7 to 16 words).
- **Decision:**
  - `kg_ground_plan` does not queue a flagged rejected proposal while an end of it is a node in a non-live state. It
    counts it in `queue.reexaminable_end_not_live`, in the focus like any item. The rule is `model.stays_with_node`.
  - The flag is not touched. It stays in the index until a verdict answers it, so the first plan after the node is live
    queues the edge, with the sources that raised the flag. The plan reads the canon and never projects, so when a
    grounder lifts the node the next progress probe lists its star.
  - `kg_context`'s advisory and GRAPH_REPORT.md leave those edges out and say how many wait
    (`projector.split_waiting_flags`, over the index). Through 0.38.10 a second look answered such a flag within a pass;
    with none, both would list it for as long as the node stays out.
  - The proposals are taken out before the policy is looked at, in the plan and in the advisory, so `reexaminable_held`
    counts only what a usable source would bring back, as its hint says.
- **Why «no span of its own», and not `provenance: hypothesized`:** the contract calls an edge with no span a proposal,
  and it was 37 of 37, against 35. The other two were one edge, the field edge of 0.17.1 itself. It was promoted on an
  outside citation, so it has been `inferred` since, and was rejected with its node. It came back twice, and both notes
  open with the compression staying rejected. `kg_ground`'s refusal reads the provenance, so it would have accepted a
  grounding there: the edge into a rejected node that 0.17.1 set out to prevent.
- **Why not every edge with such an end, as `kg_rejudge` has it (`end-not-live`, 0.32.0):** an edge with a span states
  its relation in the source, and 0.17.1 decided that one into a rejected node puts the node's verdict in question, not
  the span's. Its own file changed, so that file may state it now. `kg_rejudge` answers a request by id, and tells the
  user at once why it takes none; a pass would only show a count. No rejected edge with a span has such an end on the
  field graph.
- **Rejected alternatives:**
  - (a) *Raise no flag on such an edge.* A flag is raised by the projection that sees the new text, once. Not raised
    then, nothing would bring the edge back when its node is lifted.
  - (b) *Let the node's verdict answer its star's flags.* It records a second look nobody gave, and the edge would not
    come back either.
  - (c) *Queue the star when its node is queued too, in the node's batch.* It saves a wave when the grounder lifts the
    node. In the field no automatic second look lifted a node (0 of 20), so the star would be judged for nothing every
    time.
  - (d) *A share of the words, as a wake asks for.* Above: it keeps 20 of 35. It also picks by how many words match, not
    by whether the verdict can change.
- **Accepted trade-off:** when a grounder lifts a node, its flagged star is judged in the next wave, not in the same
  batch.
- **Not changed:**
  - An unverified proposal into such a node is queued as before: it has no verdict yet, and its grounder gives it one.
  - A star edge no source change has flagged stays rejected when its node is lifted.
  - `kg_ground` still refuses by provenance, so a verdict given outside a pass may ground an `inferred` edge with no span
    into such a node.
- **Checked on field data:** a copy of the first test project as it stood after 2026-12-11, projected without that day's
  two new notes and again with them.
  - Both engines flag 21 items: the 20 that came back that day, and a claim that pass rejected.
  - 0.38.10 queues the 21, with the canon's 2 unverified edges, in batches of 4, 12 and 7. This release queues 8 of them
    in one batch of 10 and counts 13 waiting: the 13 edges into rejected nodes judged again that day.
  - The advisory and the report list the same 8. The hubs, the ideas to attack and the rest of the plan are identical.
  - With the compression grounded on the copy, the next plan queues the 10 edges of its star without a projection, and
    3 go on waiting for theirs.
  - A `kg_context` read of that graph (1,293 nodes) takes 24 ms with one engine and 25 with the other.
- **Pinned in:** `tests/test_fix_reexamine_waits_for_node.py` (19 tests). On 0.38.10, 17 fail. The other two pin what
  stays: `kg_ground` refuses the proposal the plan holds and takes the one it queues, and an edge with a span is queued
  and grounded whatever its node.

## A grounder judges a node on its whole text, and a text that is cut says so (2026-12-16)

- **What it answers:** the first pass that ran 0.38.11 in a test project, which the user ran on purpose to see its rule at
  work. The grounder of a generated compression reported that «the body came back cut off partway through prediction (a),
  so I did not see the rest». I offered the fix, and the user approved it («Sí, prepáralo»).
  - `kg_ground_item` had cut every node body at 600 characters since 0.7.0, with no mark: the node judged
    (`kind="node"`) and both ends of an edge alike. The reference and the contract spoke of «the node with its body».
  - Nothing else shows it. On a copy of the first test project, `get_node`, `kg_context` and `kg_ground_plan` return no
    part of a body, and a grounder has no tool to read a file.
  - 11 of the 137 nodes judged as claims there say more than 600 characters (749 to 1,700), all of them generated
    compressions, whose mechanism is followed by what they predict and what would refute them.
- **Decision:**
  - The node judged comes whole, up to `groundplan.NODE_BODY_CHARS` (8,000). It is the claim itself: «A passage grounds
    the node only when it states all of that» (0.24.7) asks a grounder to judge a text it was not given.
  - Each end of an edge stays at 600 (`END_BODY_CHARS`). It is context, and one read-only call gives it whole.
  - Every node view carries `body_more`, the characters left out (`groundplan.cut_body`), and the contract says when to
    ask for the rest of an end.
  - The body is scrubbed before it is cut. Cut first, half a key matches no pattern of the scrub and went out as it was.
- **No verdict is reopened.** I read the 12 long claims the test projects hold against their verdicts. In the 3 grounded
  ones the cut falls in the predictions, and the passage states the mechanism before it. In the 9 rejected ones the label
  and the part shown hold the thesis no passage states.
- **The predictions, now shown whole, are not counted as claims.** One earlier grounder had listed a missing prediction
  among its reasons, so I tried the new text before writing a rule for it: the real command, headless, on a fresh project
  with the notes of two test projects and ten compressions of 730 to 1,025 characters.
  - Six had their mechanism stated by a passage in their evidence and predictions no note states (two from the field, four
    written for the test). All six were grounded.
  - Four had none (from the field). All four were rejected, each for the mechanism.
  - No note held a prediction against its node, so the contract gets no rule about predictions.
- **The rule for an end, seen at work:** a second pass on that project judged 6 edges into two grounded compressions, with
  neither node in the batch. One of them says only past the cut what its edge turns on. The grounder read both nodes whole
  before its first verdict.
- **Rejected alternatives:**
  - (a) *The ends whole too.* Simpler, with no rule to follow. The 23 edges of the longest star would carry 64,000
    characters of one text instead of 14,000, and a node is batched with its star (0.17.1), so its grounder has mostly
    read it already.
  - (b) *Only mark the cut.* The grounder would know it judges a part, with no way to the rest.
  - (c) *A higher cut for all three, such as 2,000.* It moves the same defect to longer nodes, and more than triples what a
    star carries.
  - (d) *No cap on the node judged.* Every verdict adds its note to the body, so a node judged many times over would one
    day bring an answer too long for a grounder to be shown. The cap takes the end, where the latest notes are, and the
    claim comes first.
  - (e) *The node without the notes of its earlier verdicts.* A node of fewer than 600 characters always came with them,
    and so does an edge judged again because a source changed. Only a claim the user asks to have judged again comes
    without (0.31.0), and that is an edge.
- **Measured on the copy of the first test project:** the answers for the 20 nodes whose body passes 600 characters, the
  notes of their verdicts included, grow by 10 %, and the longest goes from 25,800 to 27,400 characters. Both versions
  answered for the 137 judged nodes and for 171 of the 1,025 edges: the 20 nodes now come whole, 26 ends are cut and
  marked, and nothing else in any answer differs.
- **Not changed:** a node's source sections are still ranked by the first 24 distinct words of its label and body
  (`NODE_TERMS_MAX`), and by the words they share. One of the four rejections above is a compression grounded in the field
  on a short table row, which shares two words with it and is not among the sections shown, with 24 words or with all.
- **Pinned in:** `tests/test_fix_judged_node_whole_text.py` (17 tests; all fail on 0.38.11).

## The provision lock's tests go by its steps, not by seconds (2026-12-16)

- **What it answers:** on 2026-12-16 a full run of the suite, on a machine at a load of 30 to 40, failed
  `test_fix_dirlock_acquire_window.py::test_a_new_lock_dir_moved_aside_before_its_info_never_comes_back_ownerless` on
  `assert results["b"] is False`. Alone it passed, and so did the next full run. The test replays a race with threads
  put in order by waits of 5 s at most, and a wait that ran out let its thread go on with the steps out of order.
- **What measuring found:** that cause and five more. Three of the six need no stall.
  - *The waits.* A thread 6 s late fails the replays as reported. One 20 s late also meets the 15 s `_run` gave each
    thread, which fails the two replays of `test_fix_dirlock_steal_race.py` too.
  - *A release too soon* (no stall). In the first replay A released its lock once B's move had landed, not once B was
    done. A release that takes the dir from B's sideline before B looks at it leaves B nothing live to put back, and B
    goes in, as it should. It is the assertion that failed on 2026-12-16; which cause that run had, its log cannot say.
  - *A look at the path in two reads* (no stall). B waited for A's new dir with `lock.is_dir()` and then
    `parse_info(lock)`. A moving the dead dir aside between the two read as a new dir at the path: B moved an empty path
    and lost the round. C then waited out its 5 s and found A's lock held («this test replays nothing»), and the first
    replay passed after 5 s without having replayed anything.
  - *The lock's own budget.* dirlock looks again, and tries a move again, within 2 s (`_REPLACE_TIMEOUT`) of the
    machine's clock. A stall inside it ends a release after its first look, and counts as a wait of dirlock's where a
    test times one. It fails eight tests that have no threads, three of them in `tests/test_bootstrap.py`.
  - *The age of a new dir.* dirlock spares a dir without `info` for 5 s (`_INFO_GRACE_SECS`), as an acquire in flight.
    `test_review_r9.py::test_m6_fresh_infoless_lock_not_stealable` made one and had it judged by the machine's clock, so
    a stall in between made it an orphan.
  - *One name for two sidelines* (no stall). dirlock names them by pid and `time.time_ns()`, which moves in steps of up
    to 15.6 ms on Windows before Python 3.13, and CI's Windows leg runs 3.12. The threads that play processes shared one
    pid, and so could share a name, which two processes cannot. One release can also take one name twice, and that is a
    defect of dirlock itself («Not done»).
  - How often the tests failed as they were:
    - Linux, no delay: 7 of 1000 runs of the first replay and 2 of 1000 of the second. On two CPUs shared with eight
      busy loops, 29 of 300 of the first.
    - Windows, each of the 17 tests of the two dirlock files 200 times: 100 of 3400 on Python 3.12 and 44 of 3400 on
      3.14.
    - One thread stalled for 6 s at each line it passes, in `dirlock.py` or in the tests: 583 of 2814 stalls in those 17
      tests, and 117 of 254 in the four of the other two files.
- **Decision:** a test waits for a step, and times dirlock by dirlock's own sleeps.
  - `_hold_until(*steps)` holds a thread until one of the steps is taken. A wait names the end of the attempt that would
    take its step as well, so a step an implementation never takes holds nobody. Once another thread has raised, or past
    `HANG_SECS` (120 s), it fails the test instead of going on.
  - `_run` plays the functions in threads of their names and fails with the first thing any of them raised.
  - A's dir reaching the path is a step of A's own, marked by its `os.rename` into place, or by its `mkdir` at the path
    through 0.38.9. Nothing is read off the lock dir any more.
  - B's put-back waits for A and C whichever call makes it: `os.rename`, or `os.replace` through 0.38.8.
  - In the first replay A releases once B's attempt is over, so `results["b"] is False` says that B never gets in while
    A holds the lock. The test also asserts that B's move landed.
  - C reads whose dir is at the path itself, while it holds the lock and once A's and B's attempts are over.
  - `clock` gives dirlock a `time` whose monotonic clock moves by dirlock's own sleeps, and by 1 ms a reading. The
    budget still runs out when dirlock waits too long, and no longer when the machine stalls. Its `time_ns()` never
    gives one value twice. `tests/test_bootstrap.py` takes the fixture from `tests/test_fix_dirlock_steal_race.py`.
  - The test of the new dir says how old the dir is when dirlock judges it, one second, whatever the machine takes.
  - `as_process` gives each thread its pid in the names of the dirs too, not only in their info.
- **Checked:**
  - No failure, with the tests as they are now, in:
    - 1000 runs of each of the five replays, on Linux and on Windows with Python 3.12 and 3.14;
    - 200 runs of each of the 21 tests on Windows with both, and on Linux with `time_ns()` in steps of 1 ms, in steps of
      15.6 ms and standing still;
    - each thread of each replay 6 s and 20 s late, two runs of each;
    - one thread stalled for 6 s at each line it passes, on Linux (3392 stalls) and on Windows with both (3391 each),
      and the whole process, on Linux (3395).
  - The other tests of this lock in `tests/test_bootstrap.py` and `tests/test_review_r9.py` stay as they were, and no
    stall of 6 s failed any of them: 1390 stalls in 15 tests on Linux, and 895 in the one with real provisioner
    processes (`test_concurrent_provisioners_run_one_build_and_none_starve`), one of them stalled, on Linux and Windows.
  - On 0.38.9 (`git archive`, its `scripts/` on PYTHONPATH) the three replays of the acquire still fail at their own
    assertions, with no delay and with each thread 6 s and 20 s late. They fail at each of 1009 stalls too, one of them
    for having replayed nothing. On 0.38.8 so do the two of the steal, at each of 556 stalls.
  - On 11 versions of dirlock, 20 runs of each of the 17 tests: 0.38.8, 0.38.9, today's, and eight with part of their
    fixes or with a lighter one (the entries of 2026-12-11). Each test now fails all 20 or none, and every version it
    caught before it still catches. Before, on 0.38.8 the first replay failed 8 of 20, and the other two of that file
    failed 27 of 40 for having replayed nothing. On Windows, with both Pythons, 0.38.8 and 0.38.9 fail the same tests
    as on Linux, all 20.
  - The four tests of the other two files still catch what they were written for, and fail there as they did before: on
    the code before each of their two fixes, and on today's with one of the behaviours they guard broken (seven ways).
    On Windows with Python 3.12 the one of the new dir caught a grace of zero in 37 of 200 runs, and now does in all.
- **Rejected alternative:** *longer waits alone.* They would answer the late threads, and none of the causes that need
  no stall.
- **Not done:**
  - *The name a release takes twice.* A release that moved a successor's dir aside and could not put it back, and then
    finds its own dir within the same step of the clock, gives both moves one name. The second fails, and its own dir
    stays where a steal has it, which may put it back at the path after the release. It takes a steal, a successor and a
    put-back that fails inside one release, and the pid probe reclaims the dir once the process exits. A counter in the
    names would answer it. That changes dirlock, so it is left for a release of its own: `_Clock.time_ns` keeps it out
    of these tests until then, and goes with it.
    - Addendum (2026-12-17): done in 0.38.14, see the entry of that date.
  - Tests only: no version bump, no release.
- **Pinned in:** the replays of `tests/test_fix_dirlock_acquire_window.py` (3) and
  `tests/test_fix_dirlock_steal_race.py` (2); the eight tests without threads that take `clock`, five in those two files
  and three in `tests/test_bootstrap.py`; and `tests/test_review_r9.py::test_m6_fresh_infoless_lock_not_stealable`.

## A package that does not load is not reported as missing (2026-12-16)

- **What it answers:** the update to model2vec 0.12.1 (PR #221), tried on the user's Windows before it was merged.
  Smart App Control refused the library's native file, `model2vec_rs.pyd`, in the new version and in the installed one
  alike. No session had met it yet. I proposed the fix, and the user started it.
  - The embedder answered «the 'model2vec' package is not installed in the engine venv. Re-run provisioning», and the
    bootstrap probe's line said that `/burgess:kg-diverge` would fail «until provisioned».
  - The package was there, and a provision does nothing. With the file refused, `bootstrap.py --check` exits 0: the
    venv's stamp covers the dependencies asked for, not whether each one loads.
- **Decision:** the type of the error decides (`divergence.config.is_missing`).
  - A `ModuleNotFoundError` under the name `model2vec` is a missing package, and keeps its message word for word.
  - Any other `ImportError` comes from something that was found, and gets the new message (`config.does_not_load`).
    Nothing else tells the refusal apart: its `winerror` is None, and its text is in the language of Windows.
  - That includes a library model2vec needs and does not find, its native file deleted by an antivirus, say. That can
    be a `ModuleNotFoundError` too, under another name. A provision does nothing for it either, and the error quoted
    names it.
  - The message quotes the error last. The session reads it through the egress scrub (§1.9), which takes a Windows path
    and all that follows it on its line, so an error that names a path would have taken the advice with it.
  - `KG_DIVERGE_EMBEDDER=hash` is offered «only where no vectors are stored yet, such as a new idea project or
    session». `pipeline._guard_embedding_dim` refuses its 512-wide vectors beside the 256-wide ones stored, and a new
    session of the same project starts with none (I10).
- **scikit-learn follows the same rule.** Only the `hash` embedder needs it, the one the new message points to. I told
  the user it had the same defect, and they had it added here («Sí, añádelo»).
  - Its guard, `config.require_sklearn`, imported `sklearn` alone. I refused in turn each of the 90 compiled files behind
    that embedder, 80 of them SciPy's, with the text Windows gives. 30 came out as «not installed». The other 60 load
    with the submodule the embedder uses, so their error went past the guard as it was. The guard imports that submodule
    now, and all 90 give the new message.
  - SciPy and scikit-learn catch some of these errors and raise their own, which says to install again. The message
    quotes the deepest `ImportError` of the chain, which is the loader's.
  - Once let through, 88 of the 90 load in the same process. The other two belong to SciPy's own start-up and leave it
    half loaded, so this message says to try later in a new Claude Code session. model2vec's says only «later»: its
    files load on the next try.
  - There is no field case. The scikit-learn file Smart App Control refused on 2026-11-18 is not one of the 90.
- **The bootstrap probe draws the same line, in its own words.** It is a snippet the venv's interpreter runs, and
  `bootstrap.py` runs before there is a venv, so neither takes its text from the engine.
  - When that interpreter does not start at all, its line says that the probe could not run. It used to call the
    packages unavailable.
  - Both soft probes, leidenalg's too, now escape what the log's encoding cannot hold. The loader's text comes in the
    display language of Windows, and the log is written in the system's code page. A text that did not fit raised an
    error of its own, and the whole line was lost.
- **`advisory_geometry.py` does not change.** It lets the embedder's error rise, and `kg_generate` quotes it in `note`
  and keeps the donor ordering. It misled only by what it quoted.
- **Rejected alternatives:**
  - (a) *Recognise the refusal by its code, 4551, or by its text.* The code is there when Windows refuses a program
    (`bootstrap._failure_line`, 0.19.2). The error of a library it refuses carries none, and its text changes with the
    language.
  - (b) *Fall back to `hash` by itself.* A static model that is not available never degrades in silence: `hash` compares
    sequences of letters, not meaning, and its vectors do not mix with the ones stored.
  - (c) *Avoid the block,* with another version of the library or another library. The refusals come and go file by file:
    on that day model2vec-rs 0.6.0 loaded, and 0.5.1 and 0.6.1 did not.
  - (d) *Point from scikit-learn back to the default embedder.* Whoever uses `hash` is there because model2vec does not
    load or its model cannot be downloaded, so each message would send the reader to the other.
- **Measured** on the user's Windows, in the plugin's venv and without writing to it, while the file was refused:
  - 0.38.12 gives both false texts. With the change, `kg_diverge_ingest`, the `note` of `kg_generate` and the probe's
    line, in a log written in the system's code page, all say what happened.
  - With `KG_DIVERGE_EMBEDDER=hash`, a new idea session gets its slate, and `kg_generate` its optional ordering.
  - The new tests pass there too, where Windows itself refuses their stand-in for the native file.
  - The installed file loaded again that afternoon, 40 minutes after its last refusal (16:08), so «try again later» held.
    The new version's was still refused at that moment, and at 09:26 the next day. The rebuild this release brings can
    therefore take away an embedder that works, and the changelog says so.
- **Pinned in:** `tests/fusion/test_fix_embedder_does_not_load.py` (22 tests). On 0.38.12, 16 fail. The other six pin
  what stays: the two messages and the probe's line for a missing package, the probe's line when both packages load, a
  later try in the same session, and the `hash` embedder, refused where vectors are stored and taken in a new session.

## No two dirs the provision lock sets aside share a name (2026-12-17)

- **What it answers:** the first «Not done» of «The provision lock's tests go by its steps, not by seconds
  (2026-12-16)»: one release could give two dirs one name. It was proposed as a change of its own, and the user started
  it.
  - `dirlock` named each dir it makes or moves aside `<lock>.<kind>-<pid>-<time_ns>`: a steal's `.stale-*`, an acquire's
    `.acquire-*`, a release's `.release-*`. Within a process only the time told two names apart, and the clock moves in
    steps, on Windows before Python 3.13 of up to 15.6 ms. CI's Windows leg runs 3.12.
  - The sequence. Between a release's read of the path and its move, a steal moves its live dir aside and a successor
    takes the path, so the move takes the successor's dir. The path is taken again before the put-back, and that dir
    stays in the release's sideline, for its holder's release (0.38.9). The release looks for its own dir again, finds
    it in the steal's sideline or back at the path, and moves it aside. Within the same step of the clock, that move got
    the name of the first one.
  - A dir is never moved onto one that holds files. The move failed, with ENOTEMPTY on POSIX, and on Windows with
    PermissionError, which `_replace_with_retry` takes for a sharing violation and retries for 2 s. Either way the
    release took its dir for one that will not move and returned, leaving it at the path, or in the steal's sideline,
    from where the steal puts it back.
  - What that costs is what any dir left behind costs (0.38.9's entry): a waiter with a build to do steals it at its
    next poll once the holder's process has exited, or after 30 minutes if that pid still probes alive. No field case is
    known.
- **Reproduced** on 0.38.13 with the two older tests that play that sequence,
  `test_a_release_never_deletes_a_foreign_dir_it_could_not_put_back` and
  `test_a_release_never_waits_out_its_budget_against_its_own_dir`, once `_Clock.time_ns` no longer kept it out of them:
  - on Linux, with `time_ns()` standing still, 50 and 50 runs of 50 failed; in steps of 15.6 ms, 45 and 35; on the
    machine's own clock, none;
  - on Windows with Python 3.12, in steps of 15.6 ms, 49 and 36 runs of 200 failed. On its own clock none of 200 did,
    nor with Python 3.14: that day it moved in steps of 1 ms, as it does while some program asks for a finer timer, and
    there a release asks for its two names some 10 ms apart.
- **Decision:** no name repeats within a process.
  - `_aside_path(lock, kind)` makes the four names, `<lock>.<kind>-<pid>-<ns>-<n>`. `n` comes from one counter of the
    process (`itertools.count`).
  - The pid and the time stay, each for its own part. The pid tells apart two processes alive at once, and the time two
    that had one pid one after the other, since a crash leaves its dirs behind.
  - The count goes last. The sweep (`_reap_stale_orphans`) and the search (`_drop_own_sidelined`) go by the start of a
    name, so this version finds the dirs of an older one and an older one finds this version's, when the two provision
    one venv during an update.
  - Only a release could meet it in practice. A steal and an acquire name one dir each per attempt, and
    `bootstrap.py` makes its attempts 2 s apart. They share the function so that no name counts on the caller's pace.
- **Rejected alternatives:**
  - (a) *A random part instead of the count,* as in the token. It would do as well. It is longer, and the names of two
    leftovers of one step would no longer say which came first.
  - (b) *Another name when the move fails.* On Windows a name in use and a file held open raise the same error, so each
    failed move would need a look at the disk to tell which it was.
  - (c) *The pid and the count alone.* A process that is given a dead one's pid counts from the same number, and would
    meet what that one left.
- **Not changed:** the canon lease. `LeaseLock` names its sidelines by pid and millisecond, so one release of it can
  repeat a name too. It moves files, and there the second move replaces the first one's file instead of failing: our
  record is dropped, as it should be, and the successor's, set aside for its own release, is lost with it. Replayed with
  the clock standing still and Windows' renames, that costs nothing: a record set aside keeps nobody out, the
  successor's heartbeat and release go through without it, and the next writer gets in.
- **Checked:**
  - On 0.38.13 each of the three new tests fails at its own assertion, on Linux and on Windows with Python 3.12 and
    3.14.
  - They catch each of the four names put back to its old form, the count dropped or started again for every name, and
    each of the sweep's three patterns removed.
  - 200 runs of each of the 20 tests of the three `tests/test_fix_dirlock_*.py` files, without a failure: on Linux on
    the machine's clock, with `time_ns()` in steps of 1 ms and of 15.6 ms, and standing still; and on Windows on its own
    clock with Python 3.12 and 3.14, and in steps of 15.6 ms with 3.12.
  - The 17 tests of this lock in `tests/test_bootstrap.py`, the one with real provisioner processes among them: 20 runs
    of each on Windows with both Pythons, without a failure.
- **Pinned in:** `tests/test_fix_dirlock_aside_names.py` (3 tests).

## A wait for the idea engine's lock ends, and nobody removes another's lock (2026-12-17)

- **What it answers:** a defect found by reading while 0.38.14 was being prepared, and given a change of its own. The
  lock is `divergence/state._file_lock`, a dir `<target>.lock` beside the state it guards, and it came with the port. No
  field case is known.
  - A waiter goes on without the lock after 10 s (`_LOCK_TIMEOUT`). But in front of an abandoned lock, older than 60 s
    (`_LOCK_STALE`), the loop called `_steal_stale_lock` and started again, with no look at the deadline and no sleep.
    While the steal could not move the dir aside, the loop did not end.
  - Two things stop that move. One is a dir with the name it moves to: every steal of a process gave the same one,
    `<lock>.stale-<pid>`, and one that moved its dir and could not delete it left it there. The other, on Windows, is
    another program that has the lock dir open.
  - The MCP server runs its tools on the thread that answers every call, so none of them answered, the graph's included.
    After 300 s the server's watchdog ends the process. The CLI has no watchdog.
- **Two races of the same lock,** which the task asked to look at as well:
  - (a) A steal moved aside whatever was at the path by then. Of two processes that had judged one abandoned lock, the
    second could take the lock that the first had just made, and both were inside.
  - (b) A release removed the dir at the path, whoever's it was. A holder that had stayed past 60 s, with the laptop
    suspended, say, removed the lock of the process that had stolen its own, and let a third one in beside it.
- **Reproduced** on 0.38.13, whose `state.py` is 0.38.14's too:
  - In the real server, over an abandoned lock and a leftover with the steal's name, `kg_diverge_metrics` did not answer
    in 20 s, nor `kg_status` after it in 10 s. Left alone, the watchdog ended the server after 328 s.
  - On Windows, with a program whose current directory was the abandoned dir, a wait with a timeout of 1 s was still
    going after 8 s.
  - Each race by a replay of its steps, and both under load (see Checked).
- **Decision:** the holder marks its lock, and every step that removes a lock starts with the mark it knows.
  - The mark, the token, is an empty file in the dir, under a random name that is never used again. A release removes
    its token and then the dir. If the token is not there, the lock was stolen, and the dir is left alone.
  - An abandoned lock is taken over where it is. The steal reads the names in the dir and then the dir's age, removes
    those names, renews the dir's date and puts its own token. If a name is gone by then, another process was first, and
    the steal stops. On Windows this also works while another program has the dir open, which can then neither move nor
    go. The date is renewed because not every file system does it when something changes inside a dir (FAT). Where it
    cannot be set, the steal goes on.
  - Once its token is in, a process looks at the dir again. If another token is there, it removes its own and waits. The
    dir is empty for a moment before its token is in, and then a second steal can enter, or a late `rmdir` take it.
  - Every attempt that fails is one more wait: it looks at the deadline and sleeps `_LOCK_POLL`. The log says what was
    in the way.
  - The task asked for the dirs set aside to have names that never repeat, as 0.38.14 gives the provision lock's.
    Nothing is set aside any more, so there is nothing to name.
- **Three details carry the weight.** Undoing any of them lets two processes in (see Checked):
  - The names are read before the age. The other way round they can be those of a lock taken in between, and the steal
    would remove a live one.
  - Each attempt has a token of its own. With one token for a whole wait, a steal that judged it and then stopped could
    remove it from a later attempt. My first version had this one.
  - The look at the end.
- **Rejected alternatives:**
  - (a) *Only the deadline and the names.* It ends the loop and leaves both races. On Windows, an abandoned lock that
    another program has open would cost every call its 10 s.
  - (b) *Move the dir aside, look whether it is the one that was judged, and put it back if not,* as the engine's other
    two locks do. Meanwhile the path is free, and a third process gets in. Under load, a simple version of it let two in
    at once in 21 rounds of 600, against 94 for (a), and left the lock behind in 12. Closing what that leaves open took
    those two locks three releases (0.38.8 to 0.38.10).
  - (c) *Make the dir with its token beside the path and move it there,* as `dirlock` does since 0.38.10. On POSIX the
    move replaces an empty dir, and that is what the live lock of an earlier version is. A process that dies while it
    waits leaves a dir behind.
  - (d) *Remove the abandoned dir and make a new one.* It is as safe, but on Windows the dir does not go while another
    program has it open. By then the steal has removed the dead token, so what stays is an empty dir that looks new, and
    everybody waits another 60 s for it.
  - (e) *OS file locks.* Rejected for the canon lease (0.14.3), and the reasons hold here.
  - (f) *Use `dirlock`.* I3 lets `divergence/` import only `atomicio` and `envconfig`.
- **What stays as it was:**
  - The lock is best-effort. After 10 s a call goes on without it, and a holder that stays past 60 s can lose it. There
    is no heartbeat.
  - A session that still runs an earlier version. Its lock is an empty dir, which is respected for 60 s as before, and
    its release cannot remove a dir that holds a token. Its steal still takes whatever is at the path.
  - An empty dir can stay at the path with nobody inside: when another program on Windows has it open as its holder
    leaves, or when a steal stops for more than 60 s between two of its steps. Every call waits its 10 s then, until the
    dir is 60 s old. The release through 0.38.14 could leave one too.
- **Checked:**
  - Every order of the steps, by a search over a model of the lock in which it can go stale at any moment: 3 processes
    with 2 attempts each, one of which can die at any point (72,006 states), 3 with 3 attempts (216,495), 4 with one
    (97,097), and 3 on a file system that does not renew a dir's date when something changes inside (65,983). Never two
    inside, nor a live lock removed, other than one that had gone stale under its holder. The same search finds race (a)
    in the old lock, and two inside with any of the three details undone.
  - Five processes over one lock. With a fifth of the lock's file-system calls held back up to 5 ms, the old lock let
    two in at once in 96 rounds of 600 on Linux and 2 of 150 on Windows. With a holder that outstays the stale age, in
    57 of 60 and 23 of 25. With neither, over an abandoned lock, in 6 of 2,400 on Linux. The new one in none of 3,360
    rounds on Linux and 1,240 on Windows, and it left no lock behind.
  - The new tests catch each of 19 variants of the lock with one detail undone.
  - In the real server, the two calls of «Reproduced» answer in 0.01 s each. With an obstacle that stays, a dir inside
    the lock dir, the first answers after its 10 s and the second at once.
  - On Windows, with the program still in the abandoned dir, the wait gets in at once. Taking and leaving the lock takes
    2.2 ms there, 1.2 ms more than before.
- **Pinned in:** `tests/fusion/divergence/test_fix_state_lock.py` (22 tests). On 0.38.14, 18 fail on Linux and on
  Windows with Python 3.12 and 3.14. The other four hold the new lock to what the old one already did: an earlier
  version's lock is waited for, the age of a lock that was taken over starts again, and a date that cannot be set does
  not stop a steal.

## Two lines in the adversarial grounder's contract: no space in a glob, no link inside one document (2026-12-23)

- **What it answers:** two items the open list had carried since the field, each a text line for
  `agents/adversarial-grounder.md`. The user asked for both on 2026-12-23 («haz las dos líneas del adversarial grounder»).
  - *A brace glob with a space.* The adversarial grounder narrows its `Grep` to the configured files with a brace group
    in `glob`. Claude Code cuts `glob` at whitespace, and a piece that opens a brace group without closing it is cut
    again at its commas, so `{Cómo*,Del LLM*,…}` reached ripgrep as `{Cómo*`, … and ripgrep refused the search
    (`unclosed alternate group`). Measured on 2026-12-16 at 11 failed Greps of 326, in 9 of 38 adversarial runs of
    one field project since 11-12. Recounted on 2026-12-23 over the transcripts still on disk, by unique tool call:
    9 of 264 in 7 of 29 runs (12-08 to 12-10), every one a brace group naming a file with a space; all 14 brace groups
    without a space worked. No other agent of that project failed so. Each error was loud and the agent searched
    again: one or two calls per run, no evidence lost.
  - *A link inside one document.* 0.33.0's field case (2026-12-03): a counter-edge on a caveat in the notes' list of
    what was still unchecked, which named its figure only through a mark the notes put on it in another section. Its
    grounder rejected it `wrong-node`. Item 2 kept out «a link between two documents that the source never makes»
    (0.8.1) and «a contradiction that no single span states», but said nothing of a link inside one note, so the
    attacker read the mark as enough. 0.33.0's and 0.34.0's «Not done» offered the line with that one case.
- **Decision:**
  - The «Inputs you read» bullet on `Read`/`Grep` gets «Write no space in `Grep`'s `glob` (0.38.16)»: why the search
    fails, `?` for each space (ripgrep's one-character wildcard, which matches the space and keeps the piece whole), or
    the one file as `path`. Its examples are neutral file names, not the field's.
  - Item 2 gets «So is a link inside one document (0.38.16)»: a caveat that names its figure or claim only through a
    mark, a table row or a note in another passage does not state the attack where it stands. The attacker looks for
    one passage that names both, and otherwise reports the link with both passages, since the fix is in the notes: in
    that case the caveat was written next to the figure, which 0.33.0 lets a grounder ground the claim on.
  - The report lists such a link beside two documents that disagree. The command's brief gets one sentence for each
    line, next to the file list and to the «no single span» sentence it already had.
- **Rejected alternatives:**
  - *Leave the glob out and search the whole project folder.* It reaches `.kg/`, `canon/` and the evidence copies that
    are not registered, none of which is a counter-span, and the field agents narrowed their searches on purpose.
  - *Say it only in the brief, or only in the contract.* The contract is what the subagent keeps; the brief is where it
    reads the file names, so the glob line sits beside them too. 0.35.1 did the same.
  - *Tell every agent with `Grep`* (extractor, generator, annotator). None failed so in the field; the extractor reads
    sections through `kg_section`. One line can follow when a field case shows up.
  - *An engine check.* Neither line is something the engine sees: a glob never reaches it, and a counter-edge on a
    linked caveat is a verbatim span, which the grounders already judge.
- **Not checked live.** The next adversarial pass on a project whose file names hold spaces shows the first line; the
  second needs a caveat linked by a mark, which is rarer.
- **Pinned in:** `tests/test_fix_adversarial_glob_and_passages.py` (7 tests). On 0.38.15, 5 fail. The other two replay
  Claude Code's cut on the contract's examples and on globs the field logged: they pin why the line is there.

## A re-examined item is shown the new paragraphs that flagged it (2026-12-23)

- **What it answers:** an item of the open list since the field ground of 2026-12-06 on the first test project: a
  source-set flag's `reexamine.context` is ranked over the whole file, not over the new text that raised the flag.
  That day all 8 such flags were shown the rewritten passage, because it ranked high. The user asked on 2026-12-23 to
  do the open list's small fixes one by one, and this was the first.
  - The projector flags a rejected node or span-less edge when a new unit of a changed file shares `BEARING_WORDS` of
    its words (0.24.5; new units since 0.37.1, `_new_source_units`). The flag stored the files, not the units.
  - `_reexamine_view` gave `_ranked_context` over those files: their sections whose best paragraph shares the most of
    the item's words, `NODE_SECTIONS` (3) of them. Old text that shares more words outranks the new unit, which may
    share only three. Nothing else held the unit: by then the stored `source_units` are the file's units now.
- **Decision:**
  - The flag stores the digests of the new units that raised it (`projector.REEX_UNITS`, `new_units`), per file,
    those that share `BEARING_WORDS` of the item's words, best first, at most `REEX_UNITS_MAX` (6) a file
    (`Projector._bearing_units`). Kept in the stored flag and never shown in the advisory, as the audit mark is.
  - A fresh flag for an item already flagged adds its units to the stored ones, the newest first
    (`Projector.merge_flag_units`), as it already added its files (0.22.4). The refilter carries them.
  - `kg_ground_item` gives `reexamine.new_text` and `new_text_total` (`KGEngine._flag_new_text`): those units found by
    digest in the usable flagged files as they read now, ranked by the view's terms then in source order, at most
    `NEW_TEXT_MAX`, each cut at `NEW_TEXT_CHARS`, with the section that holds it. The entries have the shape of
    `span_gone.new_text` and `since_rejection.new_text`.
  - `context` stays: the sections around, old text included, which a second look may need too.
  - A flag raised before this version, or by a file read whole (no units stored and no ledger, `new_units` None),
    names none: `new_text` is null and `context` is what the grounder has. So is a flag whose units the user rewrote
    again before the ground.
- **Rejected alternatives:**
  - *Rank `context` over the new units only.* It would drop the old text around them, which the item was judged
    against but which a second look reads the new paragraph with.
  - *Read the new text from the ledger of sections read, as `span_gone.new_text` does (`_new_text_view`).* The flag is
    raised by the stored units, not by the ledger, and the ledger leaves out a section no build has read: a section
    the user adds raises a flag (0.37.1) and would show nothing. A registered source that is only evidence has no
    ledger at all.
  - *Store the units' text.* The index would carry a copy of the notes for every flag; a digest finds the unit again,
    and one no longer in its file should not be shown.
  - *Bump `PROJECTION_RULES` so open flags are raised again with units.* It re-tests no flag (the changed text is
    gone by then), so it would only rebuild every index once for nothing.
- **Not checked live.** The next note or source that bears on a rejected item in a field project shows it.
- **Pinned in:** `tests/test_fix_reexamine_new_text.py` (12 tests). On 0.38.16 all 12 fail; the gap test's three
  `context` sections are the three old ones there too.

## The macOS leg of CI runs on Intel, not on Apple silicon (2026-12-24)

- **What it answers:** from 2026-12-23 12:47Z to 2026-12-24 10:11Z, 11 of 12 attempts of the macOS leg
  (`macos-latest`, which is macOS 26 on Apple silicon) found no runner. Each was cancelled after 15 minutes with no
  steps, with two annotations: «The job was not acquired by Runner of type hosted even after multiple attempts» and
  «Due to capacity constraints, jobs targeting macOS arm64 runners may experience longer queue times». GitHub's status
  page showed no incident.
  - The gate did what it is for (see «The CI gate checks every test leg, not the matrix's summary», 2026-11-24): it
    failed closed each time. That kept PR #232 red for three attempts and PR #233 for six, and kept `main` red after
    #232 merged (its run, and one re-run), with every other leg green.
  - Re-running at a quiet hour did not help: both attempts at 06:53Z on 2026-12-24 were cancelled too. The one attempt
    that got a runner was at 14:03Z on 2026-12-23.
  - The user asked to look at another macOS label once a re-run failed again («Sí, míralo»), then to prepare this
    change («Sí, prepáralo»).
- **Decision:** the leg runs on `macos-26-intel`, the same macOS 26 on an Intel processor (4 CPUs, 14 GB, against 3
  M1 CPUs and 7 GB on arm64). GitHub's runner reference lists it for public repositories with no retirement date, and
  the capacity notice names the arm64 runners only. It is a CI-only change, with no version bump and no release.
  - The leg's name becomes `engine tests + smoke (macos-26-intel, 3.12)`. It still starts with `engine tests`, so the
    gate's second step still counts it.
  - `tests/test_manifests.py::test_ci_matrix_covers_windows_and_macos` asked for the literal `macos-latest`. It now
    takes any `macos-*` label, and still asks for `windows-latest`.
- **What it keeps:** what the leg was for belongs to the OS, not to the processor: a filesystem that ignores case
  (`test_fix_reconciler.py`), how a rename behaves (the provision lock, the idea engine's lock), the `._` files macOS
  writes beside a file (`tests/fusion/divergence/test_fix_state_lock.py`), a write to a pipe that can finish after the
  call returns (the build-line hook, 0.36.3).
- **What it gives up:** a run on Apple silicon, which most Macs have today. The engine is Python with no code of its
  own built per processor; what differs is the wheels pip picks for its dependencies.
- **Rejected:**
  - *Another arm64 label* (`macos-15`, `macos-26`): the notice names the arm64 runners, not one label of them.
  - *Keep waiting and re-running:* nothing says when the capacity comes back, and every PR waits on it meanwhile.
  - *Let the macOS leg fail without holding the gate* (`continue-on-error`, or the gate skipping a leg that never got a
    runner): it reopens the hole PR #153 merged through, a leg that never ran counted as passed.
  - *An Apple silicon leg kept beside the Intel one, outside the gate:* a second macOS leg to read by hand on every PR,
    for a check no PR would wait for.
- **How to go back:** name `macos-latest` again in the matrix; the test takes it. Worth trying once a few runs on
  other public repositories show arm64 runners picking up jobs again.
- **Checked:** the Intel runners had room. On PR #234 the leg got a runner 5 seconds after it was queued (16:26:26Z on
  2026-12-24) and passed; so did the run on `main` after the merge (22288a9). It took 21 and 19.5 minutes, against
  5 to 7 on Apple silicon: see the next entry.

## The test legs of CI get 40 minutes, not 25 (2026-12-24)

- **What it answers:** the macOS leg on Intel (the entry above) is the slowest leg by far.
  - Its first two runs took 21 minutes (PR #234) and 19.5 (`main` after its merge): 4.5 minutes installing the
    engine and its extras, 14.5 to 15.5 running the suite.
  - The same leg on Apple silicon took 5 to 7 minutes in the ten green runs before it, and Windows 10 to 16.
  - The test job's limit was 25 minutes, set when every job got one so that a hung job would not hold a runner for
    GitHub's 6-hour default. That left the Intel leg about 4 minutes, against a slow runner or a growing suite (the
    fixes waiting behind PR #233 add about 54 tests).
  - A leg cut by its limit counts as `cancelled`, and the gate fails on it as it does on a leg that never ran. So a
    tight limit would hold PRs red again, for a run that only needed more time.
  - The user asked for this change («Prepara el PR que sube el límite del job de tests») before PR #233 is rebased
    onto `main`.
- **Decision:** the `test` job's `timeout-minutes` goes from 25 to 40, for every leg. A comment above it says why, and
  the macOS comment points to it. CI only: no version bump, no release.
  - 40 is about twice the slowest leg, and still ends a hung leg within the hour. A hang is what the limit is for, and
    it says nothing about how long a healthy run may take.
  - `plugin-validate` (20) and `ci-complete` (5) keep theirs: neither runs the suite.
- **Rejected:**
  - *A limit per leg* (a `timeout` in the matrix, 40 for macOS and 25 for the rest): it only matters for a hang, where
    15 minutes more on one runner cost nothing, and it is one more value to keep in step with the legs.
  - *Making the Intel leg faster* (a cache for pip, fewer extras): worth looking at on its own, but it shortens the run
    without widening the margin a slow runner eats into.
- **Not pinned in a test:** no test reads a job's limit, and the gate's tests do not depend on it.

## A registration names the items it was found for that do not come back (2026-12-23)

- **What it answers:** an item of the open list since the field run of 2026-11-30 on the phase-3 project, the
  second of the small fixes the user asked to do one by one on 2026-12-23. `kg_source_add` records in `found_for`
  the items the caller names and those the search log matches (`KGEngine._found_items`), and reports in
  `comes_back` (0.24.5) the items waiting before the copy was written and not after. That day the log matched two
  items; one was grounded the night before, so it was in `found_for` and not in `comes_back`, and the session told
  the user «el motor no dice por qué». `commands/kg-sources.md` said nothing of the case either.
- **Decision:**
  - `_comes_back` adds `found_for_not_back`, each id of `found_for` not listed in `comes_back`, with `why`:
    `judged` with `state` (any state but unverified), `still-waiting` (in the waiting set after the registration:
    a copy the policy does not accept), `not-waiting` (unverified, with no unsupported record that holds), or
    `no-such-item` (no node or edge of that id). Absent when empty, so a registration with nothing to explain
    answers as before.
  - `commands/kg-sources.md` step 5 names each reason in words the user reads, and tells the agent never to say
    the engine does not say why. The tool description and `tools.md` list the field.
- **Rejected alternatives:**
  - *A line in the command alone.* The agent would know the possible reasons, not which one holds: it would have to
    look each item up, and a grounded item and an item merged since look alike from the registration.
  - *Leave a judged item out of `found_for`.* The record keeps what the source was found for: `search_context`, the
    re-judges and a later reader of the registry use it, whatever the item's state then.
- **Not checked live.** The next registration under `find` for an item with a verdict shows it.
- **Pinned in:** `tests/test_fix_found_for_not_back.py` (8 tests). On 0.38.17, 7 fail; the one that passes there
  checks that nothing is added when every item comes back.

## A fetched source's certificate is checked by the system's verifier (2026-12-23)

- **What it answers:** «a passing TLS failure (`truststore`)», carried in every «Not done» list since the end-to-end
  run of 2026-11-25. That day the Windows engine refused two law.cornell.edu pages with «[SSL:
  CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate», and the same fetch
  from the same Python worked minutes later. The third of the small fixes the user asked to do one by one on
  2026-12-23.
  - `evidence._urlopen` called `urllib.request.urlopen` with no context: Python's default, which on Windows loads the
    certificate stores once (`ssl.enum_certificates`) and fetches nothing. Windows installs many roots and
    intermediates on demand, when CryptoAPI first builds a chain that needs them (automatic root update, AIA
    fetching). A site no program on the machine had verified yet was refused, and passed once one had.
  - `truststore` hands verification to the platform (CryptoAPI on Windows, the Security framework on macOS, OpenSSL
    with the system store on Linux). It was already in every venv, through `mcp`'s HTTP client (`httpx2`,
    `httpcore2`: `truststore>=0.10`).
- **Decision:**
  - `evidence._ssl_context()` gives `truststore.SSLContext(PROTOCOL_TLS_CLIENT)`: certificates required and host
    names checked, as Python's default. Any failure to build it, a missing package or a platform that refuses it,
    falls back to `ssl.create_default_context()`. `_urlopen` passes it, so a page fetch, a probe and the OpenAlex
    search all verify the same way.
  - `truststore>=0.10,<1` is declared in `pyproject.toml`: the engine imports it, and a dependency that only another
    package pulls in can leave with that package's next release. The stamp changes, so each venv is rebuilt once,
    downloading nothing new.
- **Rejected alternatives:**
  - *`truststore.inject_into_ssl()`.* It patches `ssl.SSLContext` for the whole process, the MCP server's own
    connections included. The engine needs it in one place.
  - *Retry a failed verification.* A retry seconds later meets the same snapshot; the case passed minutes later only
    because another program had made Windows fetch the certificate.
  - *`certifi`.* A second fixed bundle, which would refuse a site Windows trusts through a root installed on demand,
    and would ignore a company's own root installed on the machine.
- **Checked on Windows (2026-12-23):** the plugin venv's Python 3.14.3 with truststore 0.10.5 fetched
  `https://www.law.cornell.edu/rules/fre/rule_106` both ways, 200; Smart App Control let it load. The failure itself
  cannot be replayed on demand: Windows has had that certificate since.
- **Pinned in:** `tests/test_fix_fetch_system_verifier.py` (6 tests). On 0.38.18 all 6 fail: `urlopen` got no
  `context`, so the fallback's tests find none either.

## A heading inside a section is a unit of its own (2026-12-23)

- **What it answers:** 0.37.0's first «Not done», the fourth of the small fixes the user asked to do one by one on
  2026-12-23: a covered piece whose `###` heading has text right under it, of a section read whole before the cut,
  comes back once as changed. `buildplan.section_units` starts a unit at a heading and ends it only at a blank line
  or another unit start, so a section's record held the heading joined to the line under it; the piece, whose own
  heading is no unit, held the line alone, a digest no record had.
- **Measured on 2026-12-23** (all `.md` of the four test projects, their evidence copies included, and the user's
  notes folder: 75 files, 1,762 planned sections, 19,846 units):
  - A heading rule that ignored fenced code changed 8 sections. Three were code: a talk note's appendix, in the
    first test project and in the notes folder, writes Turtle comments (`# Paso 1: jerarquías`) at the start of
    its code lines, and another note writes a Python comment. The first test project has built that appendix, so its
    section would have come back once as changed.
  - The rule outside fenced code (`sources._FENCE_RE`, as `_chunks` cuts) changes 5 sections, all in two notes of
    the folder that no project holds: an idea note writes «### c1b · …» then «*Ronda 1*» under every idea, and a
    research log writes a line under two `###`. No unit of the four projects changes, so no record or stored
    `source_units` meets a new unit by this change.
- **Decision:**
  - Outside fenced code, a line that is a Markdown heading (`_HEADING_LINE`: one to six `#`, then a space or the
    end) ends its unit on its own line. A `#` line starts a unit as before (`_UNIT_START`), so `#etiqueta` still
    joins the line under it, and inside a fence a `#` comment keeps the code under it.
  - The section's own heading is still dropped (it states no claim), so a piece's units are now a subset of its
    parent's.
- **Rejected alternatives:**
  - *Drop every heading from the units.* A rewritten `###` title, which in the user's idea notes is the idea itself,
    would no longer count as new text.
  - *Also accept a record's joined digest when testing a piece's first unit.* Every reader of the ledger and of the
    stored units would need it, for records none of the projects holds.
  - *Bump `PROJECTION_RULES`.* No stored unit changes in the field; a rebuild of every index would buy nothing.
- **Not done:** a record written before 0.38.20 for a section with such a heading still joins it; a piece cut
  from that section comes back once, as before. None exists in the test projects.
- **Pinned in:** `tests/test_fix_heading_own_unit.py` (9 tests). On 0.38.19, 4 fail; the 5 that pass pin the
  units that must not change. `tests/test_feat_many_subsections.py`'s `item` docstring now says the limit it
  avoided is fixed.

## A node named by a proper name shows past the cap of known nodes (2026-12-23)

- **What it answers:** the fifth of the small fixes the user asked to do one by one on 2026-12-23, the cap of 60 in
  `known_nodes`. `related_nodes` ranks a node by the IDF-weighted share of its name the section holds, so a node named
  in part ranks after every node named in full, however rare the word it is named by. In a canon of a thousand nodes
  a long section names hundreds in full through common words.
- **Measured on 2026-12-23** (the first test project's canon, 1,295 nodes, and its 14 notes: 269 planned sections):
  - 189 sections name more than 60 nodes. In the section of the 2026-12-09 build that re-coined `atlantis`,
    `atlantis-aixcc` («ATLANTIS (AIxCC)») ranks 321st of 417, after names like `coste-por-familia` found in full.
    `a-estrella` («A*», 0.38.1) ranks past 60 in three sections (72nd, 84th, 114th).
  - *A rare word alone* (a node holding a word of at most 2–8 names that the section holds) adds a median of 9–23
    nodes a section past the cap, 47–84 at the 90th percentile and up to 269: the list doubles.
  - *A rare word the section writes as a proper name, in a name of at most two words* adds a median of 0, 2 at the
    90th percentile, 15 at most, 138 in all. The nodes it adds are systems and methods the section cites:
    `funsearch`, `satnet`, `alphaevolve`, `mcts`, `coala`, `deepproblog`, `dmn`. With it `atlantis-aixcc` shows in
    all 15 sections that name it, and `a-estrella` in the two of those three that write «A*».
- **Decision:**
  - After the first `KNOWN_NODES_LIMIT` (60), `related_nodes` adds up to `PROPER_NAME_EXTRA` (20) nodes in rank order:
    a name (id or label) of at most `PROPER_NAME_WORDS` (2) words holding a word at most `PROPER_NAME_RARE` (5) names
    of the canon use, which the text writes as a proper name (`_proper_words`: a capital after its first letter, or a
    short word with a symbol). `total` is unchanged, so `known_nodes_more` counts only what is still left out.
  - The rule decides only what an extractor is shown, as the 60 do. Whether a concept is the same stays its call.
- **Rejected alternatives:**
  - *Raise the cap.* `atlantis-aixcc` would need 321, about 8k tokens per extractor, and the 2026-11 measure found no
    duplicate group gained from 60 to 80.
  - *A rare word alone.* It doubles the list (above), mostly with generic nodes whose one rare word the section
    happens to hold.
  - *Count a word capitalized at its start.* Every sentence start would count; `Atlantis` at the head of a sentence
    is no evidence of a name.
- **Not done:** a node named in other words (`sobreconfianza` / `predicciones-sobreconfiadas`) or by a longer name
  (`llm-no-planifican-solos`, outside the 60 of a section of the 2026-12-07 build) still depends on the 60. No lexical
  list sees a paraphrase.
- **Pinned in:** `tests/test_fix_known_nodes_proper_names.py` (15 tests). 0.38.20 lacks the new names; given them,
  10 fail.

## The periphery slate: specificity on a tie, a pair once, the endpoint cap (2026-12-23)

- **What it answers:** the sixth of the small fixes the user asked to do one by one on 2026-12-23, first seen when
  `kg_generate` was simulated on a copy of the first test project on 2026-12-10: the periphery slate is alphabetical.
  `periphery` (§5) scores a candidate (1/(degree+1))·(shared+1). Its sources are the bottom degree quartile, which in
  a sparse graph is all degree 1, and a degree-1 source shares at most its one neighbour, so every candidate scores
  1.0 and `_rank`'s identity tie-break picks the smallest source ids.
- **Measured on 2026-12-23** (that project's derived graph of 2026-12-16, 1,295 nodes, read-only):
  - 415 candidates, all at 1.0; the slate of ten is `a-nesi` … `alpha-beta-crown`.
  - Two degree-1 siblings that each pick the other emit the pair both ways: 94 of 321 unordered pairs. `_edge_key`
    folds `bridges` both ways (review-M10), so a slate holding both surfaces fewer than k. The id order seldom put
    the two halves together; any order by the pair's own properties puts them side by side.
  - Ranked by pair specificity alone, the ten span 6 source communities, with mirrored pairs; with each pair once
    and the endpoint cap, 9 of 10 (15 of 20 at k = 20). One hub (`optimos-locales`) is the anchor of 9 candidates.
- **Decision:**
  - `_rank(…, specific_first=True)` orders by score, then the candidate's specificity, then identity; `periphery`
    uses it through `_rank_spread`, so the slate keeps `ENDPOINT_CAP` like bridge and seed (0.16.0). Specificity is
    the anchor rule's own tie-break in this function (§4 generality control); it orders ties and never enters the
    score (G4).
  - A pair is emitted once, by the first source in `peripheral` (the smaller id); the second source does not look
    for another anchor.
  - Every other mechanism keeps `(-score, identity)`, so the default slate is byte-identical.
- **Rejected alternatives:**
  - *Change the score.* Any score that separates degree-1 sources must use something other than degree and shared
    neighbours, which is what the tie-break already does without redefining §5.
  - *Round-robin over communities.* It spreads by construction, but needs its own ordering of communities; the cap
    and the specificity order gave 9 of 10 without one.
  - *A hash of the identity as the tie-break.* Deterministic and spread, but arbitrary: it says nothing of the pair.
  - *Change `_rank` for every mechanism.* It would reorder the default slate's ties too, which no field run showed
    to be a problem.
- **Not done:** whether the specific pairs ground better than the alphabetical ones is not measured; no field run
  has judged a periphery slate in this order, and the 2026-12-10 run advised against `all` on that project.
- **Pinned in:** `tests/test_fix_periphery_ties.py` (9 tests). On 0.38.21, 7 fail.

## The stall valve's baseline moves for a ticket the first listing missed (2026-12-23)

- **What it answers:** the seventh and last of the small fixes the user asked to do one by one on 2026-12-23, found
  during the lease test's diagnosis of 2026-12-11 («A lease test watches the writers' reads…», «Found on the way»).
  `Canon._acquire_lease_blocking` compared a waiter's place with the best place it had seen, and went to the unfair
  loop after `LOCK_QUEUE_STALL_SECS` (4 s) without beating it. A first listing can miss tickets stamped before the
  waiter's own whose `_atomic_write` has not renamed them into the queue yet: it shows a better place than the real
  one. All 8 unfair-loop entries in those 300 loaded Windows waves were this (a first place of 1 or 2, then 5 to 7,
  then steady progress, the valve 4 s after the first listing). It cost the order of the writes and some handoff
  time, never a lease.
- **Replayed** step by step on a simulated clock (`tests/test_fix_queue_stall_valve.py`): one ticket listed first,
  five with earlier stamps 50 ms later, then one leaving every 0.9 s. On 0.38.22 the valve fires at 4.01 s; now the
  waiter is served in its turn at 5.46 s.
- **Decision:**
  - `queue_position(…, ahead=list)` hands back the names the listing put ahead (stale ones included).
  - A name ahead that the waiter had not listed before, seen within `LOCK_QUEUE_STALL_SECS` of its first listing,
    moves the baseline to the place listed then and restarts the count. A first listing with no one ahead is a
    listing too.
  - Outside that window a new name ahead changes nothing. On one clock a ticket stamped before ours is listed within
    its write time; across hosts a clock that is behind keeps queueing tickets ahead for as long as its skew, and
    the window caps what that can do to the valve at one more `LOCK_QUEUE_STALL_SECS`.
- **Rejected alternatives:**
  - *Count any ticket ahead that leaves as progress.* Under a skewed host's stream of tickets jumping ahead, the
    waiter's place never improves but tickets keep leaving; the valve would never fire and the write could spend its
    whole budget.
  - *Reset only for tickets of this host.* The waves that showed it run every writer under its own host name in one
    process, and a host name is not a clock.
  - *Ignore the first listings for a fixed settling time.* Any time chosen is a guess at the write latency of a
    loaded machine; the window above only bounds what a late ticket may do.
- **Not done:** not measured in loaded waves on Windows, where it was seen; the replay is the case those 8 entries
  showed.
- **Pinned in:** `tests/test_fix_queue_stall_valve.py` (7 tests). On 0.38.22, 4 fail; the 3 that pass pin a wedged
  queue, a late ticket outside the window and a moving queue with none.


## The macOS leg of CI runs on macOS 15 on Intel (2026-12-28)

- **What it answers:** the macOS leg moved to `macos-26-intel` on 2026-12-24 («The macOS leg of CI runs on Intel, not
  on Apple silicon», above). From then to 2026-12-28 its runner froze in 4 of 19 runs:
  - `main` after #236 (2026-12-26 20:34Z): it installed in 6 minutes and froze while running the suite.
  - PR #237 (2026-12-26 22:46Z), `main` after #239 (2026-12-27 12:04Z) and PR #240 (2026-12-27 22:37Z): each froze
    while installing the engine and its extras, a step that takes 2 to 6 minutes.
  - Each ended exactly 45 minutes after it started: the 40-minute limit, then 5 more minutes before the cancel took.
    The only annotation is «The job has exceeded the maximum execution time of 40m0s», and the log is gone (the job's
    log endpoint answers 404 BlobNotFound), so nothing shows what the step was doing.
  - The other 15 runs passed, in 12 to 26 minutes. Each of the three re-runs passed, so a freeze cost a 45-minute
    wait and a re-run, and it left `main` red twice.
- **Upstream:** GitHub's runner-images repository has the same signature as an open issue,
  actions/runner-images#15596 (opened 2026-12-25). There, `macos-26-intel` jobs freeze mid-step, neither a step's
  `timeout-minutes` nor a watchdog inside the job fires, the cancel takes 5 more minutes and the log is lost. It counts
  7 of 435 jobs in one repository from 2026-12-14 to 24, and names `macos-15-intel` and `macos-26` as unaffected.
  actions/runner-images#15582 (2026-12-23) reports the lost logs. Neither had a fix on 2026-12-28.
- **Ruled out:** every Intel run builds `cryptography` 51.0.1 from source, because it has no wheel for macOS on
  Intel: a Rust build of 1.5 to 4 minutes. It does so in the runs that pass too, the freezes began two days after the
  first Intel run, and one froze in the suite, after the build.
- **Decision:** the leg runs on `macos-15-intel`, macOS 15 on the same Intel runners. GitHub's runner reference lists
  it for public repositories. A comment in `ci.yml` says why and when to go back. CI only: no version bump, no release.
  - The leg's name becomes `engine tests + smoke (macos-15-intel, 3.12)`. It still starts with `engine tests`, so the
    gate counts it.
  - `tests/test_manifests.py` takes any `macos-*` label already; only its comment changes.
- **What it gives up:** macOS 26 for macOS 15. What the leg checks (the list in the 2026-12-24 entry: a filesystem
  that ignores case, renames, the `._` files, a write to a pipe) belongs to APFS and the POSIX layer, which macOS 15
  has too. The macOS 15 images begin deprecation on 2027-08-02 and are unsupported from 2027-11-29
  (actions/runner-images#15456).
- **Rejected:**
  - *Keep re-running:* about one run in five froze, each a 45-minute wait before a re-run could start.
  - *A step-level `timeout-minutes`, or a watchdog in the job, so a freeze fails sooner:* the upstream report has both
    and neither fired; a frozen runner runs nothing.
  - *A lower job limit:* it applies to every leg, and healthy Intel runs took up to 26 minutes.
  - *Back to `macos-latest` or `macos-26` (Apple silicon):* 5 to 7 minutes and a `cryptography` wheel, but on
    2026-12-23 and 24 11 of 12 attempts there found no runner, and nothing says that shortage is over.
- **How to go back:** name `macos-26-intel` again once actions/runner-images#15596 is closed, or `macos-latest` once
  arm64 runners pick up jobs again; before 2027-11-29 in any case. The test takes either.
- **Not yet checked:** no run on `macos-15-intel` before this change's own.

## The truststore test takes a raised floor (2026-12-28)

- **What it answers:** Dependabot's PR #242 raised truststore's floor in `pyproject.toml` from 0.10 to 0.10.5, the
  release CI already installs. It failed on every leg, on one test of 0.38.19:
  `tests/test_fix_fetch_system_verifier.py::test_it_is_a_declared_dependency` asked for the literal string
  `"truststore>=0.10,<1"`, so any change of the floor broke it, though the bump itself was sound. Reproduced on a copy
  of `main` with both open Dependabot diffs (#241, #242): of the nine test files that read `pyproject.toml`, that test
  alone failed. No other test pins a real dependency string; `test_fix_stamp_ignores_version.py` writes its own.
- **Decision:** the test reads the core `dependencies` list and asks for one `truststore>=X.Y[.Z],<1` there, with a
  floor of 0.10 or more. What 0.38.19 meant to pin stays pinned: truststore is a core dependency, not an extra, at
  0.10 or later, below the next major. Tests only: no version bump, no release.
- **Checked** against `pyproject.toml` variants: `>=0.10,<1` (as on `main`), `>=0.10.5,<1` (PR #242) and `>=0.11,<1`
  pass; a floor of 0.9, no `<1` cap, no truststore line, and truststore only in an extra fail.
- **Rejected:** *drop the test* (nothing else checks that truststore is declared, and `evidence._ssl_context` would
  fall back to Python's own check without a word if it went missing); *parse with `tomllib`* (not in Python 3.10,
  which CI still runs).

## A probe shows a long line's matched words and marks a cut (2026-12-28)

- **What it answers:** the review of the user's `/burgess:kg-sources find 4` in the second test project (2026-12-28, the
  first field session on 0.38.23). `evidence.best_passages` (0.24.0) kept the first `PASSAGE_CHARS` (900) characters
  of a line, said nothing about the rest, and returned as `matched` the words of the whole line. arXiv, ACL Anthology
  and PMLR write an abstract as one line. Sun et al.'s names the early-rejection mechanism after character 900, so the
  scout read `matched: early, rejection, mechanism` over a text without them, proposed the paper as `related`, and
  wrote that the page was cut. METR's quote stopped inside «19%».
- **Measured** on every page a field scout had read by then (20 reads in two projects), fetched again and probed with
  the terms each scout had used:
  - 0.38.23 cut a passage in 15 of the 20, and in 8 a matched word was in the part left out;
  - with the window alone, still at 900 characters, a matched word was left out in 3, and Sun's result sentence too;
  - at 2,000 characters, 19 of the 20 are shown uncut and no matched word is left out. The text per read goes from
    1,288 to 1,805 characters on average.
- **Decision:**
  - Two numbers instead of one. `PASSAGE_CHARS` (900) still decides when a paragraph is ranked line by line, so the
    ranking does not change. `PASSAGE_SHOWN_CHARS` (2,000) is how much of one line is shown.
  - A longer line shows its best run of whole sentences (`evidence._window`): the one that holds the most of the
    matched words, each weighed by `log(1 + units / units that use it)`, the earliest on a tie. It is one piece of the
    page, so a span copied from it still verifies. A sentence longer than the limit is cut at a space.
  - The entry then carries `cut` (`{before, after}`, characters left out) and, when a word is only there, `not_shown`;
    `matched` holds the words of the text shown and no others. The scout's contract says what both mean, and never to
    tell the user that the page is cut short.
- **Rejected alternatives:**
  - *Only a larger limit.* A line of any length can hold the words past it (a field page has one of 2,521 characters),
    and `matched` would go on naming words that are not shown.
  - *Only the window, at 900.* The three reads above.
  - *An «…» inside the text.* A passage is quoted word for word, and the mark would be quoted with it.
  - *Several windows of one line.* Two pieces of an abstract read as one statement that the page does not make.
- **Not changed:** a grounder's excerpts (`groundplan.unit_excerpt`) still keep the first `EXCERPT_CHARS` (3,000)
  characters of a longer paragraph, unmarked. Of some 6,900 paragraphs in the five test projects one is longer, by 38
  characters. The catalogue's abstract stays at 1,200 characters, with its «…».
- **Seen in the same run, not done:** one of the two scouts proposed a work above `required_level`, which its contract
  leaves out, and the report did not list each item's queries, as on 2026-12-06.
- **Pinned in:** `tests/test_fix_probe_passage_cut.py` (28 tests). On 0.38.23, 24 fail; the 4 that pass pin the
  ranking and words that came early enough.

## A new source reaches the claim it is for (2026-12-29)

- **What it answers:** the review of the user's `/burgess:kg-sources add` and `/burgess:kg-ground` in the second test
  project (2026-12-29, on 0.38.24). The user saved Sun et al.'s article from ACM's library and registered it for the
  claim that had waited for it since 2026-11-29. The claim stayed unverified, for three reasons.
  - *No match.* `kg_source_add` returned `found_for: []`. ACM declares the DOI in `publication_doi` and in one of
    several `dc.identifier` tags, and the engine read `citation_doi`. The page's title is «<title> | <journal>» with a
    curly apostrophe; the search log's has a straight one, and `_found_items` compared them letter for letter.
  - *No view.* Four edges came back by their words (0.24.0, 0.37.4). An edge's grounder is shown its span's section,
    sources found *for* it (`search_context`, 0.24.6) and, where its own support is not usable, sections ranked by its
    words (`support_context`, 0.22.0). None of the four had either. Three were recorded again with the reason they
    had. The fourth (Pearce et al.) was grounded on a passage recorded as `reported:` on 2026-11-29 (twice) and 11-30.
  - *No late link.* Adding the page again answered `already-registered`, `kg_source_set` had no field for it, and the
    new record listed the page among the files usable when the claim was judged, so no later link could wake it.
- **Why the second matters most.** A grounding stays and a record waits. An item judged again on the same passages is
  drawn again until some grounder grounds it, so a source that wakes an item without being shown only adds draws.
- **Decision:**
  - `evidence.page_doi` reads `citation_doi`, then `publication_doi`, `prism.doi`, `dc.identifier`,
    `dcterms.identifier` and `doi`, the first that holds a DOI. The extractor keeps the first DOI-bearing value of each
    key, since a page repeats `dc.identifier` for things that are none.
  - `evidence.same_title`: equal once case, quotes, dashes and the final full stop are folded, or, for a title of four
    words or more (`TITLE_MIN_WORDS`), the start of a page title that goes on with a separator. The page's titles are
    its `<title>`, `citation_title`, `dc.title` and `og:title`.
  - `kg_ground_item` gives `waited` to an unverified item whose record stands: `since`, `reason`, `new_files` and the
    sections of those files with a paragraph that meets the wake bar, best section of each file first, at most 6
    (`WAITED_SECTIONS`). `_waking_files` names the files, and `_new_source_wakes` asks it whether there is one, so what
    wakes an item is what its grounder is shown.
  - The grounder's contract asks it to read those first, and to ground on a passage read before only when `reason` is
    wrong by the contract, with the note saying why.
  - The same text added again links the items it was found for (or those named) and writes nothing else.
    `kg_source_set` takes `for_items` / `against_items`. The record's `linked_at` stamps each link, and a link newer
    than an item's record wakes it.
- **Rejected alternatives:**
  - *Refuse, or hold for a second grounder, a grounding on a passage a record had set aside.* A record may be wrong,
    and the engine cannot tell which of the two is. The field had one such case, and the reason in view answers it at
    no cost. To revisit if a grounder that was shown the reason grounds one like it.
  - *Show every new source's best sections, whatever they share.* On a copy of the field project that filled the answer
    with 6 weak sections (35,000 characters). With the wake bar it is 25,600 for the first claim and 13,800 for Pearce's.
  - *Match a DOI anywhere in the page.* A page's reference list is full of other works' DOIs.
  - *Fuzzy titles.* A reply or a second edition has nearly the title of the work it follows.
  - *Register the copy again.* Two copies of one text would each count as a source.
- **Fixed on the way:** `kg_source_set` changed the registry's own record in memory before it had checked every field,
  so a level given beside a role that was refused stayed in force until the session ended. It now works on a copy.
- **Not changed:** what wakes an item by its words, the bar for it, and what `search_context` shows. A claim that a
  grounder grounded before stays so: re-judging it is the user's call (`--rejudge`, 0.31.0).
- **Checked live** (2026-12-29, headless on copies of the project, before the `edited` rule below was added): two copies
  as they were before the registration, and one as it is now with the page added again. Sun et al.'s claim was grounded
  on the paper's abstract in all three. In both of the first two, the other three edges were recorded again, with notes
  that answer the earlier reason («Prior reason still holds: …»), Pearce et al.'s among them.
- **An edited note** can wake an item by the text it gained alone (0.37.1), so `waited` ranks only the paragraphs it
  gained and names the note in `edited`. Ranked whole, its old paragraphs would have been given as text no grounder had
  seen. On a copy of the first test project (120 waiting pins) a paragraph added to a note brought its pin
  back with that paragraph alone. The view adds some 0.3 s to `kg_ground_item` there, for an item that waited only.
- **Pinned in:** `tests/test_fix_new_source_reaches_its_claim.py` (56 tests). On 0.38.24, 50 fail; the 6 that pass pin
  what does not change.

## A saved IEEE Xplore page gives the article's abstract (2026-12-29)

- **What it answers:** the review of the user's `/burgess:kg-sources add` of Pearce et al.'s study in the second test
  project (2026-12-29, on 0.38.25). They saved the study's IEEE Xplore page from the browser as «HTML only», as the
  engine's hint asks after a bot check. The preview held 765 characters, the menu and the footer, with no DOI, authors
  or date, and `ok: true`. The session rightly registered nothing.
  - The site serves that shell, and a script writes the article into it from `xplGlobal.document.metadata`, a JSON
    object in the page. The object holds the abstract, whole and with no markup, which states the claim that had
    waited for the study since 2026-11-29.
  - By address, the site answers the engine with Amazon's bot check: 2,055 bytes, no title and no text. It was refused
    as `no-text`, whose advice is to copy the text by hand into a `.md` file.
- **Decision:**
  - `evidence.page_record` finds the object and reads it with a JSON decoder. The page's script is never run.
  - Its DOI, date, title, authors and publication are declared under the `citation_*` names, where the page's own tags
    declare none, so everything that reads those works as it does for any page. The publication is named only when the
    record says `isConference` or `isJournal`: a level 1 is proposed from those two names, and a book is neither.
  - The copy is the title and the abstract (`page-record/1`) when the page's text holds fewer than half of the
    abstract's distinct words of four letters or more. The field's shell holds 2 of 99. The drawn page shows the
    abstract, and an article uses its abstract's words, so a page saved with the article keeps its own text even
    where a formula is written in another way in each.
  - The menu is left out of that copy. It says nothing of the article, and a build would plan it as four sections.
  - The preview says `abstract_only`, with what that is worth and how to get the article.
  - A page with no text that runs `AwsWafIntegration` is `fetch-blocked`, in `kg_source_add` and `kg_source_probe`.
- **Rejected alternatives:**
  - *Read `og:description` or `description` when a page has little text.* It holds this abstract too. On most sites it
    is a teaser that the site wrote, often cut short, and a grounder would quote it as the work's own words.
  - *Run the page's script, or ask the site's own data service.* The site refuses programs, and the engine does not go
    around a refusal.
  - *Keep the menu beside the abstract.* See above.
  - *Only a warning that the page has no article.* The file holds the abstract, and the claim needed no more.
  - *Advise «Webpage, Complete» after every bot check.* The publishers whose pages were saved so far serve the article
    in the page itself, so «HTML only» is enough there, and it adds no folder of files. The hint of an abstract alone
    names the other way.
- **Checked live** (2026-12-29, headless on a copy of the project): `add` with the saved file proposed level 1 and said
  that the copy is the abstract alone. The confirmation linked it to the claim by its DOI, and no other item came
  back. `/burgess:kg-ground` grounded the claim on the abstract's last two sentences, its note answering the reason
  it had waited for.
- **Not checked:** one real page was at hand, a conference paper's. The site refuses the engine and an archive's
  copies were not used, so for a journal the names of the fields are the same page's (`isJournal`,
  `publicationTitle`). A record without a field leaves that field empty, and one the decoder cannot read changes
  nothing. A page saved as «Webpage, Complete» was not at hand either.
- **Pinned in:** `tests/test_fix_ieee_page_abstract.py` (37 tests). On 0.38.25, 23 fail; the 14 that pass
  pin what does not change.

## A claim that waited for a cited work rests on that work (2026-12-30)

- **What it answers:** the review of the second test project after its claim about Pearce et al.'s study was grounded on
  the study (2026-12-30, on 0.38.26). A claim whose span only reports another work's finding is recorded
  `reported: <work>` (0.29.5) and waits. Once grounded on the work with `support_span`, `_edge_support` still gave the
  text that reports it: the span counted beside the `support:` segments, and among files of one level the span's own
  comes first. A passage of a grounding withdrawn before the record counted too.
  - Measured on copies of five projects: 4 of the 10 grounded claims with a cited passage in that project, none
    of the 38 and 6 in two others; the last two have none. With the four studies marked retracted,
    `on_unusable_total` was 0.
  - No verdict was wrong. What was wrong is the report, the level a refutation is compared with (`_claim_side`), and
    the check of a claim grounded again (`support-not-usable`).
- **Decision:**
  - `_support_passages` gives what an edge's support may rest on. For a claim with a `reported:` record, that is the
    `support:` segments its notes gained since the last such record; with none since, its span, because a grounder who
    grounds it on no other passage read the span as the text's own finding after all.
  - What came since is found without a date. A record holds the signature of the edge it judged, notes included, and
    notes only grow, so the notes it was judged with are the beginning whose signature matches
    (`groundplan.notes_since`). Existing claims are read right with nothing to migrate.
  - Only `reported:` records are read (`unsupported_records(reported=True)`). A later record for another reason, such
    as a study since retracted, does not make the span a finding of its own.
- **Rejected alternatives:**
  - *Never count the span when a `support:` segment is there.* An ordinary claim grounded on a second source keeps its
    own sentence, which supports it: 50 claims in those projects.
  - *Take the last `support:` segment alone.* A claim grounded on two works since its record rests on both.
  - *Mark the segment in the canon when the claim is grounded.* It would last where the ledger does not, but the claims
    grounded before have no mark, so the ledger would be read all the same.
  - *Compare the dates of the record and of the verdict.* A re-confirmation keeps `verdict_at`, and a segment has no
    date.
- **Known limit:** the ledger is local engine state, keyed by the edge's id. Without it, after a rename of an end, or
  with a span moved since the record, the claim is read as through 0.38.26.
- **Pinned in:** `tests/test_fix_support_of_a_reported_claim.py` (22 tests). On 0.38.26, 16 fail; the 6 that pass pin
  what does not change.

## A search knows the work a claim waits for, and what earlier searches found (2026-12-30)

- **What it answers:** the review of the second test project's second `find 4` (2026-12-30, on 0.38.27). Its four items
  are each recorded `reported: <work>` (0.29.5), so each waits for one work. The scouts proposed 12 other works and
  called three of them support, and the command advised registering two experiments for the claim that a third
  experiment's figure shows something. Neither states it, so a grounder would have recorded the claim again. The
  26 searches, the quotations and the authors were right: what was wrong is what the results were said to be good for.
  - The ledger already held where the cited works are: two proposed on 2026-12-28, the other two in the scouts' notes
    («an arXiv preprint (level 4), above required_level 1; not proposed»). `kg_source_find` returned the last six
    proposals with no date and never the notes, and neither the scout's contract nor the command said to show either.
- **Decision:**
  - `kg_source_find` names the work (`reported_work`) and gives the earlier runs' findings (`_earlier_find`): each work
    once, as last proposed, with its date and `registered_as`, and the last three notes.
  - `supports` needs a passage that states the claim itself, as that text's own finding. A claim about one study's
    result can be stated by that study alone. The test is the claim, not the work: a claim that a lamp prevents
    false starts, first met in a report, is supported by any study whose own finding is that.
  - `kg_source_record_search` asks about a `supports` given to another work than the one waited for (`check_stance`),
    as `missing` asks for a search left out (0.24.2). A rule in the contract alone had not held there either.
  - The command recommends only the work waited for or a candidate that states the claim, and otherwise «Ninguno».
  - `kg_source_probe` adds `other_passages`: up to three paragraphs for the words searched for that the page holds and
    the best passages do not show. Whether the cited work states the claim now decides what is recommended, and the
    three best paragraphs gather where a page speaks of its subject (below).
- **Rejected alternatives:**
  - *The engine turns such a `supports` into `related`.* Whether the passage states the claim is a reading, and the
    replication of a cited study does support a claim that is not about that study.
  - *Refuse `find` for an item whose work is known to be unusable.* A reviewed version may have appeared since, and
    looking for it is the one search worth repeating.
  - *Read the author and year in the note to recognize the work.* The note is prose («METR study [16]»), and a
    candidate's record holds no authors. The scout says which one it is (`is_reported_work`).
  - *Rewrite the stances already logged.* The ledger is a log. The command does not recommend an earlier run's
    `supports` for such an item unless it is the work itself.
  - *Tell the scout which words it was not shown, and leave it to ask* (`words_not_shown` alone). Tried live: the scout
    did not ask. And asking showed nothing, since the best passages need two words in one paragraph.
- **Checked live** (2026-12-30, headless on copies of the project, Claude Code 2.1.316):
  - `find 4`: each cited work named with its state, 15 earlier works listed, no new candidate. Only BEACon-TD was
    recommended, the one cited work at an accepted level, to be saved by hand. $1.15, 142 s.
  - The BEACon-TD item three times more, $0.40 to $0.46 each. With the contract asking for the open copy, the scout saw
    3 paragraphs of 79,000 characters and wrote that it had no passage on prioritizing. With `words_not_shown`, it
    wrote «in the passages read» and did not ask. With `other_passages`, it quoted the study's sentence on
    «prioritizing them based on severity», said why that is not the claim, and the command recommended «Ninguno».
  - No scout logged a near work as `supports`, so `check_stance` was seen only in the tests and in a call by hand on
    the project's copy.
- **Pinned in:** `tests/test_fix_find_knows_the_cited_work.py` (22 tests). On 0.38.27, 20 fail; the 2 that pass pin
  what does not change.

## The answer to a grounder's request holds what it asked for (2026-12-30)

- **What it answers:** the ground of the second test project of 2026-12-30, on 0.38.28. A claim waited for the work it
  cites, and that work, an article of 105,000 characters, had just been registered for it. The grounder read the first
  answer, asked once with `terms` (0.24.6, 0.28.2) and got 59,021 characters: `requested_context` (18.5 KB) and again
  `search_context` (19.8 KB), `waited` (10.1 KB, 0.38.25) and the rest. Claude Code saves an answer past 50,000
  characters to a file. The grounder has no tool to read one, asked again without `terms`, and handed the claim back
  with no verdict and no record, which is what its contract says to do.
  - It does not heal: the first words stand for an item while the sources are what they are (`_current_request`), so
    each later grounder gets the same answer.
  - A search of the field's transcripts found one more: an idea of the first test project, 55.5 KB, 2026-12-05.
- **Decision:**
  - The answer to `terms` holds the item, `requested_context` and `not_repeated`, a line that says where the rest is.
    The fields it keeps are named one by one (`KGEngine._REQUEST_ITEM`), so a view added to the first answer later does
    not come back here. `waited` had joined it the day before this run (0.38.25).
  - `kg_ground_item` declares `_meta["anthropic/maxResultSizeChars"]`, 100,000 (`_WHOLE_ANSWER`). A first answer can pass
    50,000 too: `support_context`, `search_context` and `waited` give up to six sections of 3,000 characters each. None
    had in the field (42,105 at the most), and it would have ended the same way.
- **Rejected alternatives:**
  - *Declare the longer answer and change nothing else.* It fits, and costs a grounder about 10,000 tokens of text it
    has just read, on every request.
  - *Give the grounder Read.* Its contract is that it reads no file (0.7.0): what it judges is what the engine shows,
    scrubbed and labelled with its source's level.
  - *Shorter excerpts, or fewer sections.* A passage is judged in its section, and the sections were set in runs of
    their own (0.20.2, 0.38.25).
  - *Declare it for every tool.* The other long answer of the field is `kg_build_plan`, whose orchestrator reads the
    saved file (0.36.0).
- **Checked** (2026-12-30):
  - On copies of the two field projects, the 131 items that wait for a source or had one found for them: with a request,
    4 passed 50,000 characters on 0.38.28 and none does now (23,977 at the most).
  - With a throwaway MCP server, on Claude Code 2.1.316 (WSL) and 2.1.358 (Windows): the same 65,802 characters came
    whole from a tool that declares the size and went to a file from one that does not.
- **Checked live** (2026-12-30, headless on two copies of the project as the field run left it, Claude Code 2.1.316, $1.05
  and $0.85): both grounders judged the claim and recorded it `reported:` again, since no passage they read states it.
  - One asked with words of its own and got the sections of the field's request, 22,084 characters, whole. Its record
    names the two closest passages, the abstract's and §4.5.1's, and says why they are neighbouring claims.
  - The other recorded it without asking. The engine took the field's request as made, though its answer had never been
    read. That can happen only to an item left by this defect, and the first grounder's record shows what it would have
    read, so nothing was added for it.
- **Pinned in:** `tests/test_fix_requested_context_fits.py` (9 tests). On 0.38.28, 6 fail; the 3 that pass pin what does
  not change.

## A search knows the sources the project has, and every open copy (2026-12-30)

- **What it answers:** the review of the second test project's third `find 4` (2026-12-30, on 0.38.28), which left two
  flaws.
  - A scout proposed as new an article that is a source of the project, one of the three it was built from. The user had
    saved its page from a browser, and that copy declares neither DOI nor address. `kg_source_probe` compared bytes,
    DOI and address; the title was compared only for the proposals of earlier runs (0.38.28).
  - Another wrote «no open preprint found» of an article it could not read at its publisher. OpenAlex lists four open
    locations for it: the publisher, SSRN, arXiv and a national archive. The engine passed on `best_oa_location` alone,
    and for an article that is open at its publisher that is the publisher. The arXiv copy has another title, so a
    search by the article's own does not find it. The engine reads it whole: 78,832 characters.
- **Decision:**
  - One function says what the project has of a work (`_source_already`), and search results, probes, earlier proposals
    and new ones all use it. `registered_as` stays what it was, the same page. A match by title alone is another field,
    `same_title_as`, with the source's level, whether it is usable and how long its text is.
  - `kg_source_record_search` names such candidates in `check_registered`, as it does with `check_stance` (0.38.28): a
    rule in the contract alone has not held in the field.
  - `open_copies` holds the catalogue's open locations, one per site, at most four, arXiv first with the address of its
    readable page. The ledger keeps them, and a probe gives them back, above all with a refusal. When the ledger has
    none, a refused probe asks the catalogue for that one work by the DOI in its address: 14 of the 16 refused
    addresses in that project's log name one, and OpenAlex answers such a request at no cost (its `X-RateLimit-Cost-USD` is 0).
- **Rejected alternatives:**
  - *A title match counts as registered, and the scout leaves it out.* It would hide the reviewed version of a preprint
    the user has, or the article itself when the source is only its abstract page. That project has one of the second:
    two of its sources are the same work, its abstract page and its text.
  - *Only what a search listed.* The first draft. In its first live run the scout tried the page of the work it was
    after before any search had met it, got nothing, and found the arXiv copy by a web search.
  - *The engine reads the copies itself when the publisher's page fails.* It would hand a preprint's text as the
    article's. The scout says which copy it read.
  - *Give every location.* A work can have several in one repository, one per version.
- **Checked:** the two `find` that had failed, on copies of that project with its canon, sources and logs as they were
  before the third run (Claude Code 2.1.316, 2026-12-30).
  - The registered article came back as a search result with `same_title_as`, and the scout left it out (0.49 USD).
  - The other scout probed the publisher's page first (`no-text`), got the three copies in the refusal, read arXiv's
    `html_url` next, and the command listed SSRN's and the archive's for the user (0.42 USD). It wrote of a second work,
    whose `open_copies` was `[]`, that the catalogue lists none.
  - 319 of the 320 DOIs in that project's log pass the §1.9 scrub that a lookup goes through. The one it holds back
    looks like a telephone number, and is not asked for.
- **Pinned in:** `tests/test_fix_find_registered_and_copies.py` (17 tests). On 0.38.29, 15 fail; the two that pass pin
  what does not change. `test_a_proposal_registered_since_says_so` (0.38.28) now uses a well-formed DOI: with the one it
  had, the match it pinned was the title's.

## A source search reports what the engine saw of a candidate (2026-12-30)

- **What it answers:** the review of the user's own `/burgess:kg-sources find` in the second test project, the first on
  0.38.30. Its two fixes worked and the advice («Ninguno») was right. Three facts beside it were wrong.
  - A scout read an article's copy on arXiv, which 0.38.30 had put in the search result, never tried the article's page,
    and returned `readable: true`. The site answers the engine HTTP 403. Of the 33 proposals in that project's log, 19
    were of a page the engine had read, 11 of one it was refused and 3 of one nobody had tried. In the other project they were 38, 1
    and 0.
  - A work with nine authors was shown with three. The catalogue result carries `authors_total`; the scout's JSON had no
    place for it.
  - The budget told was 0.057 USD, from the last search of the UTC day, 3 hours before. The first search of the run was
    answered 0.099.
- **Decision:**
  - The engine says whether a candidate's own page was tried, from the probes in the ledger (`_own_page_read`, by address
    or by the DOI an address names). `check_page` asks for the ones nobody tried. `page_refused` marks an earlier
    proposal, which a later run offers with a number and used to offer without a word of it.
  - The DOI a page declares does not count as its address: a copy on arXiv declares the published article's.
  - `authors_total` goes with the candidate, and the command writes «et al.».
  - The ledger keeps until when a budget figure holds (`budget_until`), and `kg_source_find` gives none after that.
- **Rejected alternatives:**
  - *Only a rule in the scout's contract that `readable` is about the candidate's own page.* It is there now too. The
    scout that got it wrong had the ledger to tell it otherwise, and a question at the log has held where a rule alone
    has not (`missing`, `check_stance`).
  - *The engine tries each proposed page itself at the log.* One call would wait for several sites, and the scout would
    not see what each answered.
  - *A failed page keeps the candidate out.* The user can save it from the browser, and the best candidates are often on
    sites that refuse the engine.
- **Checked:** on copies of that project with its log as it was before the user's run (Claude Code 2.1.316, 2026-12-30).
  - Two `find` (0.66 and 0.68 USD). The three earlier proposals with `page_refused` were shown as pages to save from the
    browser, and no budget figure was told, since the log's were all of 0.38.30 or before.
  - A scout given the field case again, the same article with its arXiv copy (0.37 USD), probed the copy and then the
    article's page, and returned `readable: false` and `authors_total: 4`. The contract was enough there, so `check_page`
    has not been seen live.
- **Pinned in:** `tests/test_fix_find_report_facts.py` (10 tests). On 0.38.30, 6 fail; the 4 that pass pin what does
  not change.

## An edited note reaches the claims it is about (2026-12-31)

- **What it answers:** the third end-to-end run of every command (27 headless sessions on 0.38.31, a new graph). Every
  command worked. Five defects:
  - One section's extractor left `source_file` out of 18 edges. With one built file `_own_file` falls back on it; with
    two, a claim with no file whose span no source holds is `unplaced`. A sentence was rewritten, its three claims stayed
    grounded on the old one, and `files_missing` told the user to restore a file.
  - The same sentence was extracted again as `decir-que-busquen-lo-original …` beside `pedir-ideas-originales …`.
    `changed.written` lists the claims whose passage the section still holds, `known_nodes` the nodes the text names, and
    a paraphrase has neither.
  - A sentence that states a rejected claim was added. The extractor wrote that edge, the boundary quarantined it, and
    the report counted it. The claim's flag needs three shared words (`BEARING_WORDS`) and its ends are a word each.
  - `kg_generate(second_construction=…)` in an engine started after the reading wiped it (`_construction_engine`).
  - `kg-diverge.md` and `COMMANDS.md` still told the rule from before 0.20.1.
- **Decision:**
  - The boundary records the file of an accepted edge that names no configured one, when one content file alone holds the
    span (`SourceSet.one_holder`). `files_missing` tells a claim with no file apart, with its id.
  - `kg_section` gives `spans_gone`, the live claims of the file whose passage it no longer holds, on every extraction
    read of that file, and the extractor writes the claim it knows with the passage that states it now.
  - `kg_write` keeps the passage of an edge it quarantines for a verdict, when no grounder judged the claim on it
    (`_note_restated`), and the plan queues the claim. The verdict stays `kg_ground`'s: nothing is reopened by a write,
    and the 0.33.0 hold for a second grounder applies as it did.
  - Reading a second construction never wipes it. A session's first section or write of one still does (M1).
- **Rejected alternatives:**
  - *Refuse an edge without a file.* A good claim would be lost to a slip the engine can repair by itself. The contract
    asks for it on every edge now.
  - *Guess among several holders.* Coverage counts such a claim in each file. A guess would leave the section it was read
    from as not built.
  - *Take a missing `provenance` as `span-present`.* Those edges left it out too. `inferred` is the weaker claim, and the
    engine cannot tell whether a span states its relation outright.
  - *Match a rewritten sentence to its claim by similarity.* It would put a measure of closeness where a reading is
    needed. The engine lists, and the extractor reads.
  - *Lower `BEARING_WORDS` to two.* 0.24.5 raised it because two shared words flagged claims at random. An extractor that
    wrote the claim is a better sign than any count of words.
  - *Ask the user to type `--rejudge`.* The build knows the id and the passage. What it lacked was a way to hand them on.
  - *Keep a second construction across engines when a write continues it.* A write cannot tell a reading that goes on
    from a new one, and merging yesterday's structure is what M1 stopped.
- **Known limits:** a rejected claim grounded on a passage of another file keeps its own span beside the new `support:`
  segment and needs no second grounder, as since 0.22.0. A passage an extractor misread costs one grounder's look.
- **Checked:** the plan, a `/burgess:kg-build` (0.97 USD) and a `/burgess:kg-ground` (1.85 USD) on a copy of the run's
  graph (Claude Code 2.1.316, 2026-12-31), two sentences rewritten with almost none of their words and a new one stating
  `alguien-que-tenga-algo-en-juego enables reconocer-ideas-creativas`, rejected that morning. The two extractors sent the
  five edges under their ids and declared no node; the report named the five; the pass moved the four gone claims and
  grounded the rejected one on the new passage (another file, so not held).
- **Pinned in:** `tests/test_fix_e2e_five_defects.py` (31 tests). On 0.38.31, 20 fail; the 11 that pass pin what does not
  change. Two tests of 0.19.8 pinned the stale text and now pin the right one.
- **Found by CI on the first push:** the description of `kg_ground_plan` was over Claude Code's cut of 4096 characters
  under Python 3.10 and 3.12 (4150), and under it on the 3.14 of the development machine (3846), because the compiler
  strips a docstring's indentation from 3.13 on. The text is shorter now (4040 at its longest), and
  `tests/test_fix_tool_descriptions_fit.py` measures the docstrings as the source indents them, on every Python.

## Naming a project's notes does not make a build read them (2026-12-31)

- **What it answers:** the user moved the test projects to another folder. One of them read its notes from the plugin's
  `source_path`, which named the old place, so they typed `/burgess:kg-sources policy notes_path=.` in the new one. The
  policy was right. The answer added that the next build would read the 13 notes, «some 939,000 characters», and to
  limit the path first if they did not want that. The build plan had 269 sections: 222 covered, 35 recorded as holding
  no edge, 12 skipped, none to read.
- **Cause:** the command's text said «the next `/burgess:kg-build` reads the new notes». It was written in 0.23.0 for a
  project that gets notes of its own, and a moved folder brings the same ones. The size came from adding each note's
  `chars`. `built`, which says that a build takes the note, was also told as «already in the graph».
- **Decision:** the text says that a build reads the sections the graph was not built from yet, that this result does not
  count them, and what a narrower path costs. `built` is explained where the command reports the notes, in the tool's
  description and in the reference. The list of `policy`'s fields names `notes_path`, which it left out.
- **Rejected alternatives:**
  - *Count the pending sections in the policy's answer.* The build plan already counts them, with the leads, the changed
    sections and the cuts of long ones. A second count here would have to agree with it for ever.
  - *Rename `built`.* It would break whoever reads the field, for a word the text can explain.
  - *Warn when the new path leaves out a file that claims cite.* `/burgess:kg-ground` names those files (`files_missing`).
    Nobody has narrowed a path by mistake yet; the text no longer advises it.
- **Checked:** copies of the moved project and of a new one with two unread notes (Claude Code 2.1.316, 0.18 to 0.29 USD
  each). On the moved project, the old text said 3 times of 3 that the next build would read the notes, and the new one
  5 of 5 that it reads only what is left. `built` was told as «already in the graph» 4 of 4 with the old text, once of
  the two unread notes, 1 of 3 with a first version that explained it further down, and none of 6 with it explained
  first, 4 of them on the new project.
- **Pinned in:** `tests/test_fix_moved_notes_policy_text.py` (4 tests).

## The user is told when a verdict is undone (2026-12-31)

- **What it answers:** two details of the end-to-end test of the same day. A verdict written by hand into the canon was
  put back at the next session, 2 of 2, and only `provision.log` said so. And a grounding report in Spanish ended with
  `Merge A and B? [y/N]`, four times in one day.
- **Cause of the first:** the sweep runs in a detached worker started by the SessionStart hook, which is async so that no
  session waits for a full re-hash. Claude Code shows the user nothing an async hook returns: what it returns goes to
  the model at the next turn.
- **Decision:** the sweep leaves what it undid in `<project>/.kg-verdict-reverts.json` (`Reconciler._note_reverts`), and
  a second PostToolUse hook, `hooks/reverted-line.mjs`, shows it at the session's next Burgess call, as `build-line.mjs`
  shows a build's line. It takes the file by renaming it, so it is told once.
- **The line says «that it has no record of making», not «by hand».** A clone has no ledger, since git ignores it, so
  its first sweep resets every verdict in it, and nobody edited anything. Found while testing this; the behaviour is
  that of §1.8 and does not change. The line and the manual say what to copy.
- **The model does not see it.** It may be about to launch grounders, and a verdict written by hand says which one
  somebody would like. Grounders do not see an earlier verdict's reasons either (0.31.0).
- **Rejected alternatives:**
  - *Make the SessionStart hook synchronous.* Every session, in any folder, would wait for the sweep.
  - *A field in the tools' answers, for the model to tell.* It tells the model, and the user only if the model does; that
    is how the build line was lost through 0.36.2.
  - *UserPromptExpansion, once per typed command.* It fires before the sweep of a session opened with a command has ended,
    misses a question in plain words, and an older Claude Code does not know the event.
  - *Run the hook on every Burgess tool.* It would start a Node process at each of the hundreds of calls of the
    subagents, which are not the user's conversation. A list of the tools a command opens with is enough.
- **The merge question** is written by the model, so the command asks for it in the report's language, with both labels,
  what a merge does and the reply to type, as `/burgess:kg-build` does for its twins (0.30.0). The default stays: no
  answer merges nothing.
- **Known limits:** the line is in English, as the build's is, since a hook does not know the user's language. A sweep
  killed at its cap of 120 s keeps what it undid and does not tell it. A grounded claim set to `unverified` by hand
  stays so, as before, and is not told.
- **Checked:** copies of the end-to-end test's graph with one rejected and one unverified claim written `grounded` by
  hand (Claude Code 2.1.316, 2026-12-31). A `/burgess:kg-query` and a `/burgess:kg-ground` of five claims on each
  version, 0.42 to 1.59 USD: with 0.38.33 nothing was said; now the line comes once, at the first Burgess call, and no
  report mentions it, so it did not reach the model. Both passes flagged the same twin pair: the old one with
  `Merge … and …? [y/N]`, the new one in Spanish, with «Fusiónalos» or «Déjalos separados», and «Fusiónalos» merged them.
  The hook ran under Windows' Node with six calls ending at once, five times, and was shown once each time. In the
  174 KB of the field machine's provision.log, the end-to-end test's is the only reversal, so the line is rare.
- **Pinned in:** `tests/test_fix_verdict_reverts_told.py` (30 tests). `test_fix_build_line_hook.py` finds its hook
  among the two.

## The pack gains `descends_from`: an origin runs from the later idea to the earlier one (2027-01-01)

- **What it answers:** the end-to-end test of 2027-01-01, on a history of machine learning. Its sentences say again and
  again that one idea is the root, the precursor or the inspiration of another, and no relation carries that.
  - «El control óptimo y la programación dinámica … son la raíz directa del aprendizaje por refuerzo y … de la propia
    retropropagación» gave four `enables` claims. The grounders judged them three to one, and a second look rejected the
    four, each note saying that the pack has no relation for an origin.
  - Other origins were left out: `neocognitron`, the thermodynamics behind diffusion models and the McCulloch-Pitts
    neuron behind the perceptron had no node or no such edge.
  - The user's other reports state origins too («muchos de esos solucionadores derivan
    del procedimiento DPLL», «su antecedente es PICARD», «precursoras de las lógicas descriptivas»).

  It is the pattern of `enables` (0.8.0) and of the effects (0.29.0): a kind of claim the field states again and again,
  filed under the nearest relation or left out.
- **Decision:**
  - **One relation, `descends_from`.** The HEAD is the later idea, technique or system, the TAIL the earlier one it came
    out of. The boundary checks a relation's name alone, so nothing else in the engine changes.
  - **The test against `enables`:** an origin happened once, and stays true of a HEAD that uses nothing of the TAIL
    today. `enables` says what makes the TAIL possible or makes it work, each time. «X es la base de Y» is `enables`: a
    line has to be drawn somewhere, and a grounder that had to guess whether a basis is also an ancestor would split as
    before.
  - **What states no origin:** authorship, a date or a paper, a bare sequence or a replacement, the source of a figure,
    a kind or a case of something. The user's reports have a field «Origen» in each sheet that names authors and a year,
    about 75 in two of them, so this had to be said.
  - **The grounder's rejections** are `wrong-relation`: with the `descends_from` edge as its lead for an origin filed as
    `enables` or reversed, with the `enables` edge for a means, and with none for what the pack does not carry.
  - **An origin that `changed.written` holds as `enables` is still to be written.** Found live: under `--again` the
    extractor saw the four rejected `enables` claims and left the origin out as already there.
- **Why this name.** `derives_from` is already a field of a registered source, and it reads as a derivation in
  mathematics or as data taken from a place. `comes_from` and `originates_in` invite authors, places and papers.
- **Rejected alternatives:**
  - *Only a rule that an origin is not `enables`.* The claims would be rejected alike, and the graph would still not say
    where an idea came from.
  - *The other direction, `gives_rise_to`.* It follows «X es la raíz de Y», but it also reads as a cause («gives rise to
    errors»), and the sheets state the origin from the later idea. In three live builds all the directions were right.
  - *Widening `enables` to hold origins.* One relation would mean two things, and «what does X need?» would answer with
    its ancestors.
  - *A relation for authorship or dates.* The pack has no type for a person or a document, and no field case asks for it.
  - *Keeping the edgeless records across this change.* Declined in 0.29.0 for the reason that still holds: whether a
    section holds an edge of a new type is known only by reading it. Measured on copies: 28 sections of 269, 21 of 50,
    1 of 19, none in three more, and the 95 of 215 that 0.29.0 had already reopened in the last one.
- **Live test** (WSL, Claude Code 2.1.316, `--plugin-dir`, 0 permission denials, about 18 USD at list price). A note of
  eight sections: real paragraphs of the user's reports, and two sections written for it with traps.
  - 0.38.34 wrote one origin, as `enables`, and its report named others as left out. This version wrote 24, 22 and 20
    `descends_from` edges in three builds, none reversed.
  - In the first two builds, «Latent Diffusion Models, base de Stable Diffusion» went in as an origin, and «heredada
    directamente de Gauss/Legendre» with the two authors as its TAIL. Two sentences in the extractor's contract say both,
    and the third build had neither.
  - The grounders had the first build with eight wrong claims written through the engine: an author, a sequence, a
    replacement, a means, the source of a figure, a kind, a reversed origin, and an origin as `enables`. They grounded the
    21 good origins and rejected those eight and the three the extractors got wrong, each with the reason and the lead
    the table gives.
  - On a copy of the graph of the end-to-end test, `/burgess:kg-build --again` wrote 18 origins. 17 were grounded, the
    four of the sentence above among them, and one was rejected as `wrong-node`. `/burgess:kg-query` then said where
    reinforcement learning comes from, with the sentence.
- **Known limits:** an `enables` claim grounded on an origin before this version stays, beside the new edge, until it is
  judged again. «Fueron precursores», with its object left unsaid, was grounded for the one model the paragraph
  describes, and the grounding report said so.
- **Pinned in:** `tests/test_feat_origin_relation.py`. `tests/test_fix_relation_rules.py` keeps the three tables identical
  and every list of the relations complete.

## The user's answer that two names are one concept lasts: `also_called`, and a merge across two types (2027-01-01)

- **What it answers:** the second gap of the end-to-end test of 2027-01-01. Notes in two languages never share a concept.
  An extractor names a concept as its section writes it (`agents/extractor.md`), so a Spanish note and an English one give
  two nodes, and an acronym and its expansion do too: `rl` beside `aprendizaje-por-refuerzo`. Nothing finds such a pair
  (`twin_names` reads near-identical names of one wave), and the manual said so in half a sentence.
- **Measured first,** on copies of the seven test graphs (2,179 nodes). Two readers judged 299 candidate pairs blind and
  agreed, one concept or not, on 276.
  - 70 pairs are one concept: 67 under two names in one language, 2 translations, 1 acronym. Translation is the rare case.
  - 24 of the 70 have two declared types, which `kg_merge` refused, and no tool changes a node's type.
  - A merge did not last. Of the 66 sections that had written a name a merge retires, 17 no longer named the node that
    stays, every translation and the acronym among them.
  - No rule by name offers such pairs well: near-identical names over the whole canon, 7 right of 53; words alike in both
    languages, 2 of 29; a gloss in the text, 1 of 19; initials, 0 of 14. A reader of the names alone is right in 28 of 40,
    and with the definitions in 39 of 50.
  - Asked in plain words, with no code of ours, a session reviews a graph in one to three minutes for 0.60 to 1.08 USD and
    proposes merges: of 29, both readers agreed with 18 and at least one with 23.
- **The user chose** the manual and the merge. A review after each build and translated names were set out and passed over.
- **Decision:**
  - **The manual says how to ask,** with the sentence to type, what it costs, how often it is wrong, and how to answer.
  - **`kg_merge(node_type=…)` joins two types.** The type must be one of the two nodes' own. Without it the merge is
    refused as before, and the answer now says to ask the user. The tool's description says so too, since no command is
    running in that conversation: it is the only text the model has.
  - **The survivor keeps the retired names** in `also_called`, a list in the node's frontmatter: the retired label, its id
    when that says another word, and its own other names. Nothing is invented, and no translation is generated.
  - **Every reader that finds a node by its name reads them:** `known_nodes`, `twin_names`, the two searches, the focus of
    a grounding, the placing of a repeated passage, and the nodes a grounder is shown, or it would reject a claim whose
    sentence says «RL» for a node labelled «Aprendizaje por refuerzo».
  - **Only a merge or a hand edit writes them.** `boundary.NodeIn` has no such field, so an extraction that sends one is
    refused: a name that joins two concepts for good is the user's call, as the merge is.
  - **A name with no word of three letters is matched whole, as written,** if it holds a digit or two capitals («RL»,
    «k-NN», «NS-CL»). Otherwise keeping «RL» would change nothing. It applies to a label too, since the survivor may be the
    node called «RL». On the graphs it adds the five such nodes to the lists of 24 of 594 sections, and 24 other entries at
    the end of a full list leave for them.
- **Why the frontmatter and not an index of aliases.** The canon is the source of truth, and it is merged by git and
  edited by hand, one file per node. The key is written only on a node that has other names, so every other note keeps its
  bytes and its content hash.
- **Rejected alternatives:**
  - *A review by name after each build.* No rule was right often enough, and a question the user answers «no» to most of
    the time is one they stop reading.
  - *Embeddings to find the pairs.* They measure dispersion, never truth, and I3 keeps them out of the build.
  - *Extractors that translate each name, or canonical English ids.* It changes every id the graphs hold, and the
    translation would be the extractor's, unchecked, in every section.
  - *Counting every two-letter capital word as a name word.* It changes 126 of the 269 lists of the largest graph, most
    of them through «IA».
  - *Letting the merge pick the type,* the survivor's say. It would overwrite a declared type unasked, which the refusal
    exists to prevent.
  - *Remapping a payload's retired id to the survivor at the boundary.* An extractor that writes `rl` after the merge may
    mean another concept; it is shown the name and decides, as for any known node.
- **Live test** (WSL, Claude Code 2.1.316, `--plugin-dir`, copies of a graph of 305 nodes, 0 permission denials,
  about 7 USD at list price).
  - «Fusiona los conceptos «RL» y «Aprendizaje por refuerzo»»: the session asked which type stays before it merged
    anything, and «Deja el tipo operation» did it. Nobody named a tool.
  - A new note of three sections, built on two copies with the names and one without them, all else alike. With them, both
    builds used `aprendizaje-por-refuerzo` for «RL» and `descenso-de-gradiente` for «Gradient descent», a name added by
    hand. Without them, 0.39.0 wrote `rl` and `gradient-descent` again. The third section's concept was found in all three.
  - The grounders accepted the six claims whose sentence writes a name that is not the node's label.
  - `/burgess:kg-query` with «RL» in the question answered from the joined concept, grounded claims first.
- **Known limits:** nothing looks for these pairs unasked. Wrong merges have no undo but git's. The ranking of a source's
  sections by a claim's own words, and the words that wake a waiting item, do not read the other names. A focus of one
  short name (`/burgess:kg-ground RL`) has no word to match by, so it still takes the whole queue.
- **Corrected the same day: an undone merge loses verdicts unless the whole folder comes back.** The manual said to revert
  the merge's commit, or to copy `canon/` first. Neither brings the verdicts back.
  - Once a sweep has run on the merged canon, `_prune_dead_baseline` has dropped the baseline of the claims whose ids are
    gone. They come back as verdicts no pass recorded, and the next sweep sets them to `unverified`. That is the guard
    against a claim deleted and written again with a forged verdict, and it stays. On a copy of a graph of 475 claims, ten
    merges undone by restoring `canon/` lost 16 verdicts; with the `.kg-reconcile-state.json` of that moment, none.
  - `kg_ground` writes the canon and does not commit, so the merge's commit takes in the verdicts given since the last one,
    and reverting it drops them whatever that file says.
  - The manual now says to copy the whole folder, in a project under git too.
- **Pinned in:** `tests/test_feat_merge_two_names.py`.

## A build finds one concept under two names and asks which to merge: a reader, not a rule (2027-01-01)

- **What it answers:** 0.40.0 made a merge last and left the looking to the user, who had to paste a paragraph to have the
  graph reviewed and another to merge. They asked why Burgess did not do it alone. The review after each build had been
  passed over the same day, because no rule by name was right often enough. It was taken up again with the user's yes,
  to be measured before anything was built.
- **Measured first,** replaying six real builds of the test graphs (by each node's `created_at`), five of them twice,
  against the 70 pairs two blind judges call one concept. 62 of the 70 were born inside one build.
  - One read of the list (id, label, type, 160 characters of definition), new concepts against the rest: Sonnet offers
    101 pairs, both judges' 76; Opus 67, both judges' 62, at about twice the price.
  - A second look by the same reader, now with the passages each concept's claims quote: 75 pairs stay, both judges' 66, at
    least one's 74. It finds about 60 % of the pairs. Opus as the second reader
    keeps 61, all but one both judges', and costs more.
  - With the definitions of the earlier concepts left out (random splits of three graphs), half the price: both judges'
    58 of 76, against 65 of 72 with them.
  - 0.05 to 0.40 USD a build at list price, 20 to 90 seconds.
- **Decision:**
  - **A ninth subagent, `kg-matcher`,** Sonnet, without memory, launched once after the last wave when the plan called with
    `since` counts `new_concepts`; `--leads` too. On request, with no command, it reviews the whole graph.
  - **Two tools for it.** `kg_concept_list` gives the list, and `kg_same_concepts` the passages of the pairs it suspects and
    a place to offer the ones it keeps. An offer whose passages were not read is refused (`not-read`): the second look is
    what makes the offer worth the user's time, so it is not left to the contract.
  - **The offer takes the place of the pairs by name** (0.30.0) in `possible_duplicates`. The reader gets those as
    `near_names` and judges them too. When it never finishes, the plan lists them as before, and the report says so.
  - **The question carries the name and the type that would stay,** so «Fusiona 1 y 3» is a whole answer. `kg_merge` still
    refuses two types without `node_type`; what the user accepted is the type shown.
  - **Only pairs with a concept of this build** (`neither is new`). That is what keeps a pair the user left apart from
    coming back, with no record of refusals to keep. The review on request does offer it again.
- **Why the engine holds the list and the offer.** The orchestrator never reads a thousand concepts, the boundary scrubs
  them, and the ids, the types and «new» are checked where they are known. `sameconcept.py` judges nothing, and no
  embedding takes part (I3).
- **Rejected alternatives:**
  - *Merging alone when the reader is sure.* One offer in eight is not a pair both judges call one, and a merge has no undo.
  - *A record of the pairs the user refused.* Not needed while a build offers only its own concepts.
  - *The orchestrator as the reader.* It would hold the list for the rest of the session, and it is often the dearer model.
  - *A command of its own.* The review on request is one short sentence, and it is rare once every build does it.
- **Live test** (WSL, Claude Code 2.1.316, `--plugin-dir`, auto mode, copies of two test graphs).
  - A new English note on a graph mostly in Spanish, built twice: eight concepts, and both times it offered every translation
    («Backpropagation», «Overfitting», «Reinforcement learning», «Vanishing gradient problem»). A note of near misses
    («extremely randomized trees», «shallow tree», «decision tree variance»): the one real pair, and no other. A note on another subject: none, said in one line, and no question.
  - «Fusiona 1, 3 y 5» merged those three, in the right order where two shared a concept, with the type shown.
  - The whole graph, in one sentence: 9 pairs of 296 concepts, eight of them both judges' and the other one's, in 68
    seconds for 0.39 USD; 6 of 1,162 in 94 seconds for 0.64.
- **Found live: the offer was taken for the merge.** Its parameter was first called `final`, and in two of three runs Claude
  Code's auto mode refused that call as an unwanted action. It is now `offer_to_user`, which says what it does, and a
  review of the whole graph, which no plan lists, makes no such call: three runs more, no refusal.
- **Known limits:** it finds some six pairs in ten, and fewer over a whole large graph, where it read 39 pairs and kept 6. The
  offer lives in the engine's memory, so after a restart the reader is launched again. Two concepts an earlier build left
  as two are offered only on request.
- **Pinned in:** `tests/test_feat_build_finds_same_concepts.py`.

## A build with nothing new to compare says how to review the whole graph (2027-01-01)

- **Found in the first real build on 0.41.0.** It was on a graph already built, so it read nothing, wrote no concept and
  launched no `kg-matcher`, as designed. Its report said that nothing had been compared, and no more: the sentence that
  reviews the whole graph stood only in the manual. Anyone who updates with a graph already built lands there, and
  those are the graphs whose repeated concepts no build compared.
- **Decision (0.41.1):** with `new_concepts: 0`, the report gives the sentence to type, its cost and that it merges
  nothing by itself. It is two lines in `commands/kg-build.md`, no new tool and no engine change.
- **Rejected alternatives:**
  - *Launching the review from such a build.* It costs half a dollar each time, for a command that had nothing to do.
  - *Saying it only until the graph has been reviewed once.* It needs a record of reviews, to save two lines.
- **Pinned in:** `tests/test_feat_build_finds_same_concepts.py`.

## The reader's report carries the warning that a merge has no undo (2027-01-01)

- **Found in the first real review of a whole graph.** The session asked which pairs to merge, and did not say that a
  merge cannot be undone. The skill and the build's report both say it, but that session never read either: it launched
  `kg-matcher` from the subagent's description, with a prompt of its own, as every live run without a command did.
- **Decision (0.41.2):** the last lines of the reader's report, which reach whoever launched it, ask for three things in
  order: the warning, with a copy of the project's whole folder as the only way back; the question; and the exact reply
  to type. The build and the skill keep theirs.
- **Rejected alternative:** a `confirm` argument in `kg_merge`. The user has already answered when it is called, so the
  warning would come after the decision it is for.
- **Live test:** four reviews on copies of one graph, three in Spanish and one in English. All four gave the warning
  before the question, and the reply to type. Before the change, one of five had warned: the user's review and four of the
  live runs of 0.41.0 and 0.41.1, where nobody had looked for it.
- **Pinned in:** `tests/test_feat_build_finds_same_concepts.py`.

## The text before a file's first heading is read, as section 0 (2027-01-02)

- **Found in the fifth end-to-end run (0.41.2).** The note was an encyclopedia article, whose introduction stands before
  its first `##`. The build read every other section and reported nothing left to read. The introduction's 4,761
  characters were shown to no extractor, and no report said so. An idea of `/burgess:kg-diverge` that the introduction
  states was then rejected as `no-support`, because what a grounder is shown is cut by the same rule. With a `##` heading
  put above the same text, the next build wrote 11 claims from it, and the idea was grounded.
- **The cause is one line.** `sources.plan_sections` left that text out, as «usually a title and a byline» (0.5.0), and it
  is the one function by which a build plans, `kg_section` serves and every view of a grounder reads. The assumption held
  for half of the sources: of the 61 of the test projects, 25 open with text that says something, 27 with a title, a
  byline or a page's menu, and 9 with a heading. Three reports of the first test project open with their
  conclusion or summary.
- **Decision (0.42.0):** that text is a section when it says something (`sources.preamble_says_something`): one sentence,
  list item or table row of five words or more, outside headings, YAML front matter and HTML comments. It is titled
  `(text before the first heading)`, and the plan and `kg_section` mark it `preamble: true`.
  - **It is section 0.** The headed sections keep their numbers, so «## 1. …» stays section 1, as earlier notes of
    grounders cite it, and a file whose opening gains or loses its text renumbers nothing. The ledgers hold titles and
    digests, so they needed no change. Code finds a section by its number with `section_numbered`, since a number is no
    longer a place in the list.
  - **The rule is about words, and errs on the side of reading.** A line on a document's licence or its download passes
    it, and costs one short extraction, recorded as holding no edge. What the rule leaves out nobody reads.
  - **`kg_status` names the section alike,** and no longer counts a title and a byline as an uncovered section.
  - **A second construction gets it too** (`kg_perturb_plan`'s `first_section`).
- **What an existing graph sees.** The next build offers each such text once: four sections in the first test project, two
  in another, none in two more. Reading them reopened no verdict there. A claim or an idea rejected while the text was
  invisible does not come back by itself, since its file did not change: `--reexamine <id>` judges it again.
- **Rejected alternatives:**
  - *Every text before a first heading.* 27 of the 61 would launch an extractor for a title, a date or a menu.
  - *A minimum length.* A menu is longer than a conclusion of one sentence.
  - *Joining it to the first section.* The text of that section would change, so every graph would read it again, and a
    claim of the introduction would be shown under a heading it does not belong to.
  - *Only saying in the report that it was not read.* The user would have to add a heading to each note, and a registered
    copy of a page cannot be edited.
  - *Numbering it 1.* Every later section of 25 sources would change its number.
- **Live test:** on copies of that run's project (Claude Code 2.1.316). The next build offered the two openings the
  sources hold, and its report named them. With Sonnet 5.6 as the extractor, two builds each wrote 10 claims from the
  introduction; with Sonnet 5.5, three builds wrote 3, 2 and 2, and three with the same text under a heading 3, 2 and 2
  too, so what an opening yields depends on the model and not on where the text stands. The rejected idea, judged again
  with `--reexamine`, was grounded on a passage of the introduction.
- **Pinned in:** `tests/test_feat_preamble_section.py`.

## A grounding held on a rejected idea reaches its second grounder (2027-01-02)

- **Found in the fifth end-to-end run.** A grounder judged a rejected idea again, asked for passages with words of its
  own, and grounded it. The engine held the verdict for a second grounder, as it does with anything such a search finds
  (0.24.6). Two later passes did not list the idea, and their reports said nothing was waiting. It stayed rejected until
  `--reexamine` named it.
- **The cause is one condition.** `kg_ground_plan` adds the held items in a loop of its own, which took a rejected item
  only when it was an edge (0.32.0), since the two holds written for rejected items, on request and a move, exist for
  edges alone. The hold of 0.24.6 exists for both kinds, and re-examination brings rejected ideas to it. The plan's other
  loops leave a held item to that one.
- **And a second one behind it.** The view of a held grounding told the second grounder to decline by leaving the item
  unverified and recording it. The engine refuses both for a rejected item, so a second grounder who followed the rule
  answered nothing, and the hold would have come back in every pass. Rejected relations, queued since 0.32.0, had it too.
- **Decision (0.42.1):** the loop takes a rejected item of either kind while a grounding of it is held. Its view says
  `was: "rejected"`, as the other two holds do, and its rule says that a rejection declines it. A node with a held verdict
  is listed only to be confirmed, so `--reexamine` no longer sends the same idea to a grounder as `reexamine` and, since
  this change, to another as `confirm`. The grounded ideas whose refutation is held were already listed twice with it.
- **Rejected alternatives:**
  - *Applying the grounding at once on a rejected idea.* A rejection would then be lifted on a passage picked by a search,
    with less care than an unverified idea gets.
  - *Letting a second grounder leave a rejected idea unverified.* A rejection is never lifted to `unverified` (§1.7).
- **What an existing graph sees.** A hold that nothing has answered comes back in the next pass. Of the test projects'
  nine, none has one open: two had held a verdict on an idea, and both were answered.
- **Live test:** two copies of that run's project with the idea rejected and a grounding of it held (Claude Code 2.1.316,
  Opus 5.6), and a plain pass over each. With the passage of the run, the second grounder confirmed it. With a passage
  that only says that cold slabs sink, it rejected the idea again, and nothing was left waiting.
- **Pinned in:** `tests/test_fix_held_idea_second_grounder.py`.

## A merge says which verified claims it loses, and asks first (2027-01-02)

- **Found in the fifth end-to-end run.** One of its 19 merges, `magnetite` into `magnetita`, turned a verified claim into
  a rejected one. `kg_merge` answered `edges_deduped: [{id, state: "rejected"}]`, so the session had nothing to tell, and
  only a count of the verdicts before and after showed it. The later review of the whole graph offered six pairs. Two
  were a concept and the one a grounder had corrected it with (`/burgess:kg-build --leads`), and merging either would
  have undone the correction.
- **How a merge loses a verified claim.** Where the two nodes hold the same claim with opposite verdicts the rejection
  wins, by design (§1.7). And a claim that relates the two becomes a self-loop and is dropped. In the test graphs such
  pairs are few but not rare: 223 pairs of concepts in the largest one (1,295), 25 in the run's (190).
- **Decision (0.42.2):**
  - Each pair offered lists them (`would_lose`): the claim, what becomes of it and why the other was rejected. The reader
    gets them with the passages, and drops a pair where a grounder wrote the verified claim as the correction of the
    rejected one (`corrects`): it read the passage and told the two apart.
  - `kg_merge` refuses such a merge, with nothing changed, until `user_accepts_loss`. The list alone is not enough: in
    the run no pair showed a loss, since the two claims met only after an earlier merge of the same answer had joined
    their other ends.
  - The claim left rejected is queued once more, and its grounder is shown the passage of the verified one
    (`_note_merged`, on the `restated` record of 0.38.32). The user said the two are one thing, so one of the two
    verdicts is wrong. An unverified claim taken in by a rejected one comes back too, when its passage says something
    else: through 0.42.1 no grounder ever judged it.
- **Rejected alternatives:**
  - *Letting the verified claim win.* A merge would lift a rejection, which only a grounder may do (§1.7).
  - *Keeping both claims.* They have one id, and a claim with two states is not a state.
  - *Telling the loss only after the merge.* A merge has no undo.
  - *Refusing to offer any pair that loses something.* A claim can be rejected for what its passage says and not for
    which concept it names, so two names of one concept can carry such a pair of verdicts, as in the run.
- **Left as it was:** the order of a list of merges, which decides the pair that is stopped; and a merge that loses only
  an unverified claim relating the two, told as before by `self_loops_dropped`.
- **Live test:** two copies of the run's project (Claude Code 2.1.316, Opus 5.6 with a Sonnet 5.6 reader), one before the
  merges and one after them all.
  - Before them, the reader offered 22 pairs, none with a loss. «Fusiona 1 a 11 y 14 a 20» made 17 merges and stopped at
    the eighteenth, the run's own loss, which it explained. Accepted, the next pass rejected that claim again: the
    passage says it of basalt.
  - After them, the reader read the two pairs with a correction and offered neither. It offered four others, one with its
    loss beside it. «Fusiona todos» accepted it, and the next pass grounded the claim on the passage of the verified one.
- **Pinned in:** `tests/test_fix_merge_says_what_it_loses.py`.

## An item asked for by its full id is asked for alone (2027-01-02)

- **Found in the fifth end-to-end run.** `/burgess:kg-ground` says to name one item by its full id to judge that one
  alone. Asked for `cliche-placas-tectonicas-o2`, it took the six clichés of the round.
- **The cause is the word rule.** A focus was read with the words `related_nodes` matches names by, which leave out the
  ones under three letters. So `o2` did not count. Measured on the test graphs, that was the mildest of three effects:
  - An id or a name with no longer word (`k-nn`, `ns-cl`, `o1-o3`, «IA») was left with none, and a focus with no word
    names everything: 1,295 nodes in the largest graph.
  - An id whose words all appear in another's (`tectonica-de-placas` in `aceptacion-de-la-tectonica-de-placas`) brings
    both. It happened to 155 of the 1,295 ids there.
  - A relationship's id names nothing, since no node holds the words of both its ends. None of 400 did.
- **Decision (0.42.3):**
  - A focus made of full ids of the graph, one or more, names those items alone (`groundplan.focus_ids`), nodes and edges
    alike. A node brings the edges that touch it, as before.
  - Any other focus is read as words, and the short ones count: two letters or digits, a single digit, a short word with
    its symbol (`A*`). Used as a focus, no label of six test graphs stopped naming its own node.
  - `/burgess:kg-sources find` reads its focus with the same two rules.
- **An id of one word stays a word.** `compression` is a node's id in many graphs and the command's own example of a
  topic. Every proposed idea's id has a hyphen, so none is affected.
- **Rejected alternatives:**
  - *Counting the short words only.* It tells `…-o2` from `…-o1`, and leaves the ids held in others and the
    relationships.
  - *A flag for ids.* The user pastes the id a report gives; the engine can tell that it is one.
  - *Naming nothing when only function words are left.* «todo» is one, and it means everything.
- **What it narrows:** a concept's hyphenated id typed to mean its topic now takes that concept alone. The same words
  with spaces take the topic, and the command says so when nothing waits.
- **Live test:** three passes on copies of the run's project (Claude Code 2.1.316, Opus 5.6).
  - `--reexamine cliche-placas-tectonicas-o2` launched one grounder for that idea. The released engine queues six.
  - The id of a waiting relationship had it judged alone. The released engine queues nothing for it.
  - `tectonica-de-placas`, with nothing waiting, launched no grounder, and the answer said that the hyphenated form is one
    concept's id and that the words with spaces take the topic.
- **Pinned in:** `tests/test_fix_focus_by_full_id.py`.

## A merge never drops a rejection (2027-01-02)

- **Found in the code while fixing 0.42.2**, then confirmed with the engine. No test graph had it: their
  32 rejected nodes are all still there, and the reader of repeated concepts never offers one.
- **What happened.** `kg_merge` keeps the verdict of the node that stays and takes the other node's away with its note. So
  a rejected idea merged into a concept lost its rejection and the reason, and the generator could propose the idea again.
  The other way round, a concept read in the notes became a rejected one. The answer said neither.
- **Decision (0.42.4):** a rejected or failed node merges only with one that has the same verdict. The refusal gives the
  reason and the command that has the idea judged again. Of two rejected ideas, the one that stays keeps both reasons.
- **No argument overrides it,** unlike the loss of a verified claim (0.42.2). A verified claim lost makes the graph hold
  less than it could, which the user may choose. A rejection lost makes it forget what was found wrong. A rejection is
  permanent (§1.7): the engine restores one that is edited out by hand, and a withdrawal takes none. A merge was the one
  way left to lift it without a grounder.
- **Rejected alternatives:**
  - *Warning and merging on the user's word,* which is how this fix was proposed. It keeps that way open.
  - *Letting the rejection win,* as it does between two claims. A concept is not a claim to judge: it would leave live
    topology with all its claims.
  - *Folding an idea that waits for its verdict into the rejected one.* It loses nothing, but the next pass judges that
    idea anyway, and one rule is easier to tell.
- **Left as it was:** the id of a rejected idea folded into another is free again, so a generator could propose it.
- **Live test:** two copies of the fifth end-to-end run's project (Claude Code 2.1.316, Opus 5.6). Asked to merge a
  rejected cliché into a concept, the session gave the reason, said that the two did not read as one thing either, and
  named the command. Told to do it anyway, it refused, and the canon stayed byte-identical. Two rejected clichés merged,
  and the one left had the reasons of both.
- **Pinned in:** `tests/test_fix_merge_keeps_a_rejection.py`.

## One unclosed tag no longer costs a whole page (2027-01-02)

- **Found in the sixth end-to-end test** (0.42.4 on Windows, graph `prueba-e2e-6`): three pages of the NIH's NHLBI read
  as 0 characters and were refused `no-text`, whose reason — that the page may need JavaScript — was not the cause.
- **What happened.** `_Extractor` drops the subtrees of `_SKIP` (script, style, nav, footer, form, button…) by counting
  each open one in `self.skip` and decrementing at its end tag, and only `<body>` put the counter back to 0. HTML asks
  for `</button>` and every browser recovers from a missing one; this parser kept skipping to the end of the document.
  The page that showed it opens four buttons and closes two, both of them the search form's submit, before its `<main>`,
  which holds 3,119 characters as the rule reads them.
- **Decision (0.42.5):** a page's own text starts at its `<main>` (or `role="main"`) whatever the markup left open before
  it, exactly as it already did at `<body>`, and the rule's version becomes `html-text/4`. The comparison is the one the
  0.23.1 scoping already made: nothing before the main part is the page's own text, so no subtree opened before it can
  still be open inside it.
- **Rejected alternatives:**
  - *Auto-closing a `<button>` at the next block element,* which is close to what HTML's own parser does (a button holds
    phrasing content only). It would let the text of real buttons — menu labels — into the copy, and pages nest `<div>`s
    inside buttons often enough that the rule would fire where nothing is broken.
  - *Tracking the skip subtree by its tag, as the furniture rule does.* It tells which tag is open, which changes nothing:
    an unclosed tag still never closes.
  - *Rewording the refusal alone.* The page is readable; a better excuse for losing it is not the fix.
- **Limit, stated in the changelog:** a page with no main part has nothing that says where its own text begins, so there
  an unclosed tag still hides what follows it. Such a page is refused, never registered short.
- **Left as it was:** the `no-text` refusal and its advice (save the text as a `.md` file), which is still the way out of
  a page whose text a script writes; the reference no longer gives JavaScript as the cause.
- **Pinned in:** `tests/test_fix_unclosed_tag_before_main.py`.

## The blind judge reaches a figure in another language's document (2027-01-02)

- **Found in the sixth end-to-end test** (0.42.4 on Windows, graph `prueba-e2e-6`: Spanish notes plus English pages).
  `/burgess:kg-experiment --judge` never reached a judge. The first controls were told they had invented «9,5 horas»,
  which the source's English page states as `9.5`; rewritten with a point, the same figure was held but «missing from
  its evidence». One rewrite is allowed, so the run logged «not measured: the controls failed their checks» after paying
  for ten controls — while Step 0 had answered `judge_possible: true` (4 documents, 134 names and figures).
- **What happened.** Two faults, one symptom. `Evidence.terms` compared a figure to the source as a literal string, so
  the two decimal conventions never met. And `Evidence.build`'s last step — for each figure or name the source holds and
  the evidence lacks, the best-ranked passage that holds it — could only choose among the passages the item's own
  clauses had ranked. BM25 ranks those clauses against paragraphs written in the item's words, which reaches no document
  in another language: all nineteen passages the control's clauses ranked came from the Spanish notes, and the English
  paragraph with the figure was unreachable. Reproduced on the run's own controls and documents: 3 of 5 prompts failed,
  and all 5 pass with the fix.
- **Decision (0.42.6):** a figure counts as the same number written either way (`_figure_key`: the decimal comma and
  point are one mark, a space before `%` is dropped), a held figure is reported as the source spells it, and when no
  ranked passage holds a term the evidence takes the passage that does, from anywhere in the source
  (`Evidence.holders`, the source's own order, since a passage that scores nothing for the item is not ranked at all).
- **Why widen the evidence and not relax the check.** The check asks what the judge needs: the evidence a judge reads is
  all it can verify the item from. A control whose figure is missing from its evidence would be marked down by an honest
  judge, V3 would fail, and the run would read «not measured» after paying for the judges too. The pilots' rule says the
  evidence carries every figure and name of the item that the source holds; it held for one language only.
- **Rejected alternatives:**
  - *Reading the figure's meaning* (1,000 as a thousand or as one). The two conventions read the same glyphs
    differently, and no rule tells them apart without knowing the document's language. The check only asks whether the
    source holds the figure an item cites, so the looser match is the right one, and its cost is a control that cites a
    figure in a third way.
  - *Translating the item's clauses* to reach the other language's paragraphs. It needs a model inside a deterministic
    step, and it would change what every item's evidence holds, not only the gaps.
  - *Telling the control writer to cite figures from one language only.* It narrows the instrument to the language the
    notes are in and leaves the arms' ideas with the same hole.
- **Cost, stated in the changelog and in EXPERIMENT.md:** a run's packets are no longer byte-identical to the third
  pilot's, whose corpus was Spanish throughout. No judged run exists outside the pilots.
- **Left as it was:** `control_capacity`, whose `judge_possible` is still a necessary condition — a control must cite
  two of the source's terms and spread them over two documents — and the «fact missing from its evidence» failure, which
  an item that fills its 20,000 characters before the gap-filling step can still hit.
- **Pinned in:** `tests/test_fix_judge_reaches_its_figure.py`.
