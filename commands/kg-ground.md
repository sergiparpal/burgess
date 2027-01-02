---
description: Drain the grounding queue — verdict unverified edges, attack hub candidates, then report verdict counts and falsification memory.
argument-hint: "[--reexamine] [query-or-node-filter] | --rejudge <edge-ids> | --rejudge before=<YYYY-MM-DD> [all]"
allowed-tools: Task, mcp__plugin_burgess_burgess__kg_ground_plan, mcp__plugin_burgess_burgess__kg_metrics, mcp__plugin_burgess_burgess__kg_context, mcp__plugin_burgess_burgess__kg_agenda, mcp__plugin_burgess_burgess__kg_merge, mcp__plugin_burgess_burgess__kg_rejudge
---

# /burgess:kg-ground — grounding loop + adversarial grounder + memory of failures (§1.6/§1.7/§1.8, plan Stage 6)

Candidate edges are written `unverified` by `/burgess:kg-build`. This command turns them into *grounded knowledge*:
weak edges are rejected, genuinely falsified ones are remembered as negative information, and vague hubs get
attacked. Verdicts are the canonical grounding state and the ONLY way to set one is `kg_ground` (§1.4/§1.8) —
this command never forges a verdict; it dispatches the two grounder subagents and then *reports*.

**This command needs no shell and no file access.** Do not run Bash, do not `Read` or `Grep` the canon, the
source, the plugin's files or saved tool output, and do not write helper scripts: `kg_ground_plan` gives you
the queue in batches, and each grounder fetches its own evidence. In auto mode Claude Code ignores a command's
permission to use Bash, so every shell command would wait on its classifier, or on the user. If a step seems
to need a shell or a file, stop and report it instead of working around it. (Never pull the queue through
`query_graph`: on a real canon it is hundreds of thousands of characters.)

**Arguments, as typed:** `$ARGUMENTS`

An optional focus: some words (e.g. `betweenness`, `compression`) or full ids. Pass the line verbatim as
`kg_ground_plan`'s `focus`, which keeps the items touching a node it names. Empty = the whole queue.

- **Words** name every node whose id or label holds all of them, short ones too (`o2`, `IA`; 0.42.3).
- **One or more full ids, of ideas, concepts or relationships, name those items alone** (0.42.3): an idea, a
  relationship, or the claims that touch a concept. An id of one word (`compression`) is read as a word.

Through 0.42.2 the short words were dropped. An idea's id brought its siblings (`…-o2` brought `…-o1` too), and `k-nn`
brought the whole graph. A relationship's id brought nothing. When full ids queue nothing, say that nothing waits for a
verdict there, and how to go on: `--rejudge <id>` for a relationship already judged, `--reexamine <id>` for an idea,
or the same words with spaces for the whole topic.

If the line starts with the word `--reexamine`, drop that word, pass the rest as the focus, and call the plan
with `reexamine: true` (0.20.2). The plan then also queues the rejected hypothesized nodes the focus names (all of
them with no focus), marked `"reexamine": true`, to be judged again. Through 0.20.1 a node's grounder got no source
text, so a node rejected then was judged only against the spans other edges cited. With a focus, it also queues
the **grounded** nodes a promotion grounded that the focus names (0.24.7), so a grounding can be judged again on
the user's request: its grounder gets `grounded_on`, the passage it rests on. A grounding is never judged again
without a focus. Name one item by its full id to judge that one alone.

If the line starts with the word `--rejudge` (0.31.0), the rest is not a focus: it names **grounded claims** (edges)
or, since 0.32.0, rejected claims named by their ids, that the user wants judged again under the grounders' rules as
they read now. A verdict is given under the rules of its day, and the rules change; through 0.30.0 a grounded claim
was judged again only when its passage left its file, and through 0.31.0 a rejected one only when its file changed
or a new source bore on it. Split the rest of the line on spaces, and before Stage 0 call:
- for edge ids (each begins `e_`): `mcp__plugin_burgess_burgess__kg_rejudge(edges: [<the ids>])`;
- for `before=<date>` (YYYY-MM-DD), every claim grounded before that day:
  `mcp__plugin_burgess_burgess__kg_rejudge(before: "<the date>", limit: "all")` when the word `all` follows it,
  else `mcp__plugin_burgess_burgess__kg_rejudge(before: "<the date>")`. Without `all`, more than 20 such claims
  are sampled: 20 of them, the same 20 for the same date. A date never takes a rejected claim: a rejection is
  negative memory, judged again only when the user names it.

Tell the user in a few lines what it answered: how many claims this pass judges again (`requested`, plus
`already_open`, asked for before and not judged yet), and each claim in `skipped` with what its reason means:
`no-verdict` (it is unverified: the pass judges it anyway), `refuted` (a `failed` claim: the counter-edge that refutes
it still stands), `obsolete` (it comes back when its sentence does), `human-verdict` (a person's verdict is not for a
grounder to overturn), `span-gone` (its passage left its file, and this pass judges it for that anyway),
`file-not-among-sources`, `no-span`, `end-not-live` (a rejected claim into a node judged not to stand stays with that
node), `support-not-usable` (a rejected claim whose passage lies only in sources the project does not accept: nothing
there could ground it), `held` (a verdict on it waits for a second grounder), `not-found`. For a date, say how many
claims it found (`candidates`), whether they were sampled, and how many did not qualify (`not_eligible`). If nothing
was requested and nothing is open, stop there. Otherwise run the pass with an empty focus: the plan queues each claim
marked `rejudge`, together with anything else that waits.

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

## Stage 0 — Plan the pass (read-only)

Find what is actually pending before spending any subagent budget.

1. `mcp__plugin_burgess_burgess__kg_context(query="$ARGUMENTS")` first, and keep its `advisory` block for step 3
   and Stages 0b and 0c. This read brings the derived layer up to date (0.22.4): a source registered or edited since
   the last pass raises its re-examination flags here, so the plan below queues them. Then
   `mcp__plugin_burgess_burgess__kg_metrics()` → record the baseline `edges_by_epistemic_state` map (keys are the
   `epistemic_state` values: `unverified | grounded | rejected | failed | obsolete`). After `--rejudge`, pass an
   empty `query`: the line names claims to judge again, not a focus.
2. Call:

   ```
   mcp__plugin_burgess_burgess__kg_ground_plan(
     focus: "<the arguments line above, verbatim, less a leading --reexamine; empty if nothing was typed or the
             line starts with --rejudge>",
     configured_wave_size: "${user_config.extract_wave_size}",
     reexamine: <true only when the line started with --reexamine>
   )
   ```

   Copy `configured_wave_size` exactly as this text shows it, even if it still reads `${user_config.…}`.
   The plan holds:
   - `batches[]`: the queue, as `{id, kind}` items, one batch per grounder (`batch_size` items, 12 by default).
     It holds every `unverified` edge and every `unverified` HYPOTHESIZED node. A materialized `/burgess:kg-diverge`
     pin is such a node, often with **no incident edge at all**, and it is groundable *as a node*: "no edge →
     can't be grounded" is false. The order is already decided: pins, then the other hypotheses, then the
     edges their extractor marked weak, then the rest, each group in source order. Keep it. Since 0.17.1
     a queued node comes in one batch with the queued edges that touch it, node first, so one grounder judges
     a generated compression together with its star. A batch can then run past `batch_size`. Keep each
     batch whole. (On 0.17.0 two grounders running in parallel rejected a compression and grounded an edge
     into it in the same second.)
   - `queue`: the counts, including `weak_edges` and `extractor_nodes_not_queued`. The extractor's own nodes
     are not queued: each names a concept the text uses, and the claims about it are its edges, which are
     queued. `leads_pending` (0.9.0) counts the leads rejected claims carry that no edge has taken yet: they
     are not this command's work, but `/burgess:kg-build --leads`'s. `unsupported_waiting` (0.20.1) counts
     the `[diverge]` pins a grounder already judged unsupported against the current sources. They stay out of
     the batches until the sources or the pin change, or until a focus names them; in the field, 120 such
     pins were re-judged on every pass until 0.20.1. A record made before 0.20.2 does not count, because its
     grounder saw no source text, so those pins come back once. `reexamine` (0.20.2) counts the rejected nodes
     queued again with `--reexamine`. `reexaminable` (0.22.4) counts the rejected items queued again because a
     source changed after they were judged (Stage 0c), `reexaminable_held` those held back because no
     source that flagged them is usable, and `reexaminable_end_not_live` (0.38.11) the proposals that wait for a
     node judged not to stand. `restated` (0.38.32) counts the claims among those judged again that a build read
     stated in a passage no grounder judged. Each item queued again comes marked `"reexamine": true`: in a batch, list it as
     `<id> (node, re-examine)` or `<id> (edge, re-examine)`. `spans_gone` (0.27.0) counts the claims whose passage
     left their file (Stage 0b), each marked `"span_gone": true`: list it as `<id> (edge, span gone)`.
     `obsolete_returned` counts the obsolete claims that come back, marked `"reexamine": true` like the others.
     `rejudge` (0.31.0) counts the grounded claims the user asked to have judged again (`--rejudge`, in this pass or
     an earlier one that did not finish), and since 0.32.0 the rejected ones, each marked `"rejudge": true`: list it
     as `<id> (edge, rejudge)`.
   - `wave_size` and `wave_size_from`: how many grounders run at once (the `extract_wave_size` option, else 6),
     and `waves`.
   - `hubs[]`: the candidates for Stage 2, the nodes with the most live claims (refuted edges and counter-edges
     do not count). A node an earlier pass attacked, with no claim grounded since, is not among them: it is
     listed in `attacked_hubs` instead, so each pass attacks the next hubs down the list. Such a node comes back
     on its own (0.35.0), marked `new_text`, once a build has read text that bears on it since that attack: a note
     added or edited since, which the attack could not search. `new_text.sections` names where that text is
     (`source_file`, `section`, `title`), and `new_text.since` when the attack was settled. Since 0.38.6 such a
     node comes after the hubs no pass has attacked since their last grounded claim, and text bears on it only
     where one paragraph shares a quarter of its words too, not just three of them. With a focus, the
     hubs it names are offered even if attacked before: that is how a user asks for a second attack. A hub
     still needs 3 or more live claims, focus or not.
   - `source`: the configured source files, for the adversarial grounder.
   - `evidence` (0.21.0): the usable registered external sources (`/burgess:kg-sources`), `files` with their
     levels in `path`, which the adversarial grounder may also search, the notes with their levels (`notes`,
     0.22.0) and the project's `required_level`. A source the policy accepts, registered or edited since the
     last pass, or a looser policy, brings back the items that were waiting for new sources; a source it does
     not accept, or a stricter policy, does not (0.22.1).
   - `files_missing` (0.27.0): set when live claims cite a file that is not among the sources and no source holds
     their spans, with how many per file (Stage 0b). Nothing judges them. A row whose `file` is null (0.38.32) counts
     claims that name no file, by `ids`: no file is missing, and its `hint` says what they need.
   - `blocked` (0.22.1): set when no source is usable under the project's policy, even when nothing was left
     out (0.22.2). Its `items` (the hypotheses: no source can ground them, and none may be rejected for its
     level) and `hubs` (an attack could fail nothing) are left out of the batches, which then hold only
     extracted claims, still worth judging for what their spans say. Tell the user, with its `hint`, and launch
     no grounder for what it left out.
3. If `$ARGUMENTS` is non-empty and does not start with `--rejudge`, read step 1's `advisory` block: `advisory.signal == "structural-bridge"` marks
   `advisory.nodes[]` as bridges (the honest advisory is degree; specificity-weighted betweenness stays GATED until
   validated, §1.6). Add them to the hub candidates, except any the plan lists in `attacked_hubs`.

Stop and report "queue empty — nothing to ground" **only if** the plan has **no** `batches` **and** there are
no hub candidates; when `attacked_hubs` is not empty, add that every hub has been attacked and none has gained
a grounded claim, or new text that bears on it, since, and when `queue.leads_pending` is not 0, that that many leads wait for
`/burgess:kg-build --leads`. When `queue.unsupported_waiting` is not 0, say in either case that that many items
wait for sources that support them (pinned ideas, and claims whose only statement is a report of another work or
lies below the required level; a grounding withdrawn on `--rejudge` is one of these), and that naming one as the
focus asks for a fresh look. When
`files_missing` is set, say in either case how many claims cite files that are not among the sources, name the
files (for a row whose `file` is null, say how many claims name no file, with their `ids`), and give its `hint`.
Otherwise tell the user in a line what this pass covers: items, batches, waves and
hubs.

> **Alternative prioritization (optional).** `mcp__plugin_burgess_burgess__kg_agenda()`'s
> `blocked_on_grounding[]` lane is a read-only structural shortlist of what grounding would unblock. You may
> show it beside the plan; it suggests, never grounds. **Convergence** (`/burgess:kg-generate` candidates' count of
> distinct mechanisms that proposed the same edge) may be displayed, and only once the harness gate is ON may
> it reorder which batch goes first; it **never** decides a verdict or lets an item skip grounding (G5).

## Stage 0b — Claims whose passage left the notes (0.27.0)

A claim's `span` is the sentence of the notes it was extracted from. When the user deletes or rewrites that
sentence, the claim rests on text that is gone: `kg_context`'s `advisory.stale_verdicts[]` lists the grounded and
`failed` ones (`span-no-longer-in-source`, read-only).

1. **Do not route them yourself.** The plan already holds every grounded or unverified claim whose span left its
   file, as items marked `"span_gone": true` (`queue.spans_gone`): the grounded ones after everything new, the
   unverified ones in their usual place. Their grounders get the sections of the file as it reads now
   (`kg_ground_item`'s `span_gone`) and give one of two verdicts: grounded on the passage that states the claim
   now, which moves its span there, or `obsolete`, superseded. The engine refuses to reject such a claim: that
   would be permanent negative memory for a sentence the user edited, and would bar the claim if the sentence
   came back. A grounder also sees the paragraphs of the file written or rewritten since the claim was last judged
   (`new_text`, 0.28.3), and before `obsolete` it asks the file once in its own words, since a sentence rewritten
   in other words may share none of the claim's; a move it finds that way waits for a second grounder (**Held
   verdicts**, below). Tell the user in a line how many come back for this, and why.
2. Obsolete claims come back too (`queue.obsolete_returned`, marked `"reexamine": true`): those whose sentence is in
   their file again, and those whose file a build has read new text of since their verdict that shares their
   words. Say how many.
3. `files_missing`, when set, counts the claims that cite a file no longer among the sources, per file: a file
   moved or renamed, or another notes folder. Nothing judges them, because a configuration change looks the same
   as every sentence of a file deleted at once. Tell the user, name the files, and give its `hint`. A row whose
   `file` is null is another case (0.38.32): claims written without a file, before the engine recorded it by itself.
   Never tell the user to restore a file for those.
4. A `failed` claim whose span left its file stays as it is: an adversarial grounder refuted it with a
   counter-edge, whose span still stands.

Through 0.26.0 this stage launched one grounder over the stale verdicts and had it search the source files. A
claim whose span had moved was to be written again with `kg_write`, which the engine quarantines as a claim already
judged (`collapses-into-known-verdict`), so its span never moved and its flag stayed. One whose text was gone was
rejected, and an unverified claim whose span was gone was rejected too.

## Stage 0c — Reconsider re-examinable verdicts (R3-mirror — source set changed since judged)

Evidence is non-monotonic: a verdict correct against the source set *at the time it was judged* can become
wrong when the source set later **grows or changes** (sources contradict each other). R3 above catches only
one direction (a span that vanished); this **mirror** catches the other — a `failed`/`rejected` item, **nodes
and span-less items included** (which R3 cannot see), that was judged against a source set that has since
changed, so it may now be supportable and deserves a second look. The grounder queue never re-surfaces
verdicted items on its own: these flags are how they come back up, and since 0.22.4 the plan queues them.

0. When the plan's `queue.restated` is above 0 (0.38.32), a build read that many judged claims stated in a passage no
   grounder has judged them on, or a merge joined them to a claim with another verdict (0.42.2). They are in the
   batches already, marked `re-examine` (or `span gone`), whatever the advisory below lists: say how many come back
   for this. Through 0.38.31 the build dropped what it had read, and such a claim stayed rejected while the notes
   stated it.
1. In Stage 0's `kg_context` advisory, read `advisory.reexaminable_verdicts[]` and its `_total`. Each entry is
   `{item_id, kind: "node"|"edge", state: "failed"|"rejected", reason, files}`. (Empty when the source set has not
   moved since these items were judged — the common case; if so, skip to Stage 1.) The `reason` says what changed
   (0.14.4):
   - `span-file-changed-since-judged` — an edge that quotes a span from a source file: the file its span
     comes from changed, and the change bears on it (0.37.2): its span left the file, new text lies in the
     section that holds its span, or new text shares three of the words of what it claims. Such an edge was
     judged on its own span, so another file changing never flags it.
   - `source-set-changed-since-judged` — a node, or an edge with no span in a configured file: the source
     set changed, and a paragraph of the changed text shares three of the words of what the item claims (0.24.5;
     two from 0.22.4 to 0.24.4; through 0.22.3 any word of it, its verdict notes included, anywhere in that
     text). `files` (0.22.3) names the sources with such a paragraph.
2. **Do not re-check them yourself.** The plan already holds the rejected ones, every one rather than the 50
   the list shows, as items marked `re-examine` (`queue.reexaminable`, 0.22.4), and the Stage 1 grounders judge
   them with the new paragraphs that flagged them and the sections of their source around them (`kg_ground_item`'s
   `reexamine`, 0.38.17). A rejected edge whose
   own file changed also comes with `since_rejection` (0.33.0), the paragraphs that file gained since the
   rejection: its grounder may ground it on one that states it, which moves the claim's span there once a second
   grounder confirms it. This command never calls `kg_ground`. Tell the user in a line how many come back for a
   second look, and why.
   - When `advisory.reexaminable_held` is present (0.22.2), part of the list is held back, and the plan's
     `queue.reexaminable_held` counts it too: no source is usable under the project's policy, or (0.22.3)
     every source that flagged an item is one the policy does not accept now. No re-check could change those
     verdicts: say how many and why, with its `hint`.
   - When `queue.reexaminable_end_not_live` is above 0 (0.38.11), that many flagged proposals wait: rejected edges
     with no span of their own, such as a compression's star, into a node judged not to stand. A grounder could only
     reject them again, so neither the plan's batches nor the advisory's list holds them. Say how many in that same
     line. They come back once the node is live: if a grounder of this pass lifts it, the next progress probe lists
     them.
   - A `failed` item is not queued: an adversarial grounder refuted it with a counter-edge, whose span a new
     source does not remove. Say how many there are, if any. They stay as they are.
3. A grounder's new verdict on a re-examined item answers its flag, whatever the verdict (0.22.4). A confirmed
   rejection drops the item from the plan and from this list, and a later change that bears on it flags it
   again. Through 0.22.3 a flag lasted until its item left the negative states, and this stage asked the
   orchestrator, which never calls `kg_ground`, to re-verdict the items itself: a re-check that kept a rejection
   left the flag on every later pass. The advisory itself stays **read-only**: it changes no `epistemic_state`.

## Stage 1 — Verdict the queue in waves (kg-grounder)

Launch one `kg-grounder` per batch of the plan, **`wave_size` launches in a single message** (so they run in
parallel); wait for that whole wave, then launch the next, until every batch is done. Each grounder fetches
the evidence for its own items with `kg_ground_item` and stamps verdicts with `kg_ground`; `kg_ground` calls
from parallel grounders serialize in the engine, so nothing is lost. **Never paste evidence or rules into a
prompt:** give each grounder its item ids and nothing else. Its contract holds the rules: the relation table
(a precondition is `enables`, never `grounds`), and its rules on tables and on what each node names. A rule
added to one batch's prompt makes that batch judge differently from the others. A rule recalled from an earlier
session may also predate the contract: in 0.8.0's field pass, one told a grounder the pack had no `enables`.

**A launch is not a return (0.36.1).** A `Task` (Agent) call may answer at once that the grounder was launched
and runs in the background («Async agent launched»). It has returned only when its report is back: the call's own
result, or its first completion notice (a `<task-notification>` with `<status>completed</status>`, in a message of
its own or attached while you work). Once a wave's calls are made, end your message with one line naming the wave,
and launch nothing more until every grounder of it has returned. Then probe and launch the next wave.

```
Task(
  subagent_type: "burgess:kg-grounder",
  description: "Ground batch 1 of 14",
  prompt: """
You are grounding ONE batch of the grounding queue (focus: <the focus, or none>).

items:
- e_generality-confound__attacked-by__specificity (edge)
- e_span-present__grounds__claim (edge)
- idea-cold-brew-launch-c3 (node)
- cliche-cold-brew-launch-o2 (node, re-examine)
- e_cold-brew-launch__bridges__summer-menu (edge, re-examine)
- e_summer-menu__grounds__cold-brew-launch (edge, span gone)
- e_betweenness__confounded-by__generality-confound (edge, rejudge)

For each item, call mcp__plugin_burgess_burgess__kg_ground_item(target_id: "<id>", kind: "<edge|node>") and
judge it from what it returns: the edge and its span, span_in_source, its two nodes, and the context excerpt
of the source (for an edge with no span, a proposal: shared_context, the source sections where both its ends
are discussed, and, for a proposal from /burgess:kg-perturb, passage, the span a second reading of the source
wrote it from, with its excerpt; for a node: source_context, the source sections that share the most of its
words, with excerpts; for an item a registered source was found for: search_context, that source's sections
ranked by the words the scout searched for it with; for an item judged before and left waiting for a source:
waited, the reason it waited, the new sources that bring it back and their sections. Judge such an item on those
sources first; to ground it on a passage it already had, its own span included, say in the note why that reason
does not hold). A context with also_in holds a span that several
sections repeat word for word, such as a line every sheet of a report closes with: it comes in the section
that names the edge's two nodes, also_in lists the others, and you judge the claim on the section about its
own nodes. Do not read files. When the item and a source are in
different languages and nothing in the excerpts bears on it, you may ask kg_ground_item once more with
terms, at most 8 words in the source's language naming what the item claims (your contract says how). That
answer brings the sections you asked for and none of the excerpts you already have: judge the item on both. Any
support you find after that is held for a second grounder, and kg_ground answers needs_confirmation: report
it as held and do not record it unsupported. An item marked confirm carries confirm, a passage another
grounder cited after its own search: judge only whether that passage states the item, with no search of your
own, and ground it with that span or record it unsupported (one that also comes with span_gone: mark it obsolete
instead; one whose confirm.was is rejected: reject it again instead). An item marked re-examine that is grounded was
grounded before and is judged again on request: its grounded_on holds the passage it rests on. Ground it again if
that passage states the node itself; if it states only a neighbouring claim, withdraw a [diverge] pin's support
with kg_ground(verdict "unverified", note saying what the passage lacks) and reject any other node no-support.
An item marked re-examine that is not grounded was rejected before and is judged again:
a node the user asked to have judged again, or an item a source changed under since its verdict, which then
comes with reexamine: new_text, the new paragraphs of that source that flagged it, and context, the sections of
that source that share its words. Judge it on those as well, new_text first, and stamp
your verdict even though its `from` is that rejection: a rejection again is a verdict too, and it answers the
re-examination. A rejected edge may also come with since_rejection, the paragraphs of its file written or rewritten
since it was rejected, whatever their words: if one of them states the claim, ground it with that passage as
support_span, verbatim; the engine holds that grounding for a second grounder and moves the claim's span there once
it is confirmed, so report it as held. If none does, judge it on its span as before. An item judged before may come
with restated: passages an extraction has since read as stating the claim, which no grounder judged it on, or the
passage of another claim that a merge of two concepts made one with it. Read them
first. If one states the claim, ground it with that passage as support_span, verbatim (held for a second grounder when
kg_ground says so); if none does, judge the item as its mark says, and say in your note what the passage says instead.
An item marked span gone has
lost its passage: the user deleted or rewrote the sentence its span
quotes, and kg_ground_item gives span_gone, the sections of its file as it reads now that share the claim's words,
and new_text, the paragraphs of its file written or rewritten since it was last judged, whatever their words. If a
passage there states the claim, ground it with that passage as support_span (the engine moves its span there). If
none does, ask kg_ground_item once more with terms, at most 8 words saying what the claim says the way the
rewritten text may say it, and judge the sections of its file that share them; a passage found that way is held
for a second grounder. If nothing states it any more, mark it obsolete with a note on what the text says
now: the engine refuses obsolete before you have asked. Never reject it for this, and stamp it even
though its `from` may be grounded. An item marked re-examine that is obsolete came back because its sentence
returned or new text of its file shares its words: judge it on its span when span_in_source is true, else on
span_gone, the same way. An item marked rejudge is a grounded claim the user asked to have judged again under your
contract as it reads now: kg_ground_item gives rejudge and leaves out its notes, the reasons of its earlier verdict.
Judge it as if it were new, by the rules below: grounded again if its span states it, rejected if it does not. If
its only statement is a report of another work, or lies only in sources the project does not accept, withdraw its
grounding with kg_ground(verdict "unverified", note "reported: <the cited work>" or the usable support it lacks),
never with kg_record_unsupported. A rejection or a withdrawal answers needs_confirmation: report it as held. An item
marked rejudge whose rejudge.was is rejected is a rejected claim the user named (0.32.0), its notes and its old lead
left out: ground it if its span states it, or a passage of its since_rejection does (with that passage as
support_span), which answers needs_confirmation (report it as held), or reject it again with the reason and, for
wrong-relation or wrong-node, the lead. Never unverified: a rejection is not lifted, so one whose only statement is a
report of another work is rejected again with a note that says so. An item marked confirm whose confirm.rejudge is
true is such a held verdict, and you are its second grounder: judge the claim on its span and context, give the same
verdict to confirm it, or ground it again to decline it; when confirm.was is rejected the held verdict is a
grounding, and you decline it by rejecting the claim. An item marked confirm whose confirm.move is true is a grounding
another grounder gave a rejected claim on another passage of its file (0.33.0): confirm it by grounding the claim
with that passage as support_span, verbatim (the claim's span moves there), or decline it by rejecting the claim,
with the reason and, for wrong-relation or wrong-node, the lead. Then apply ONE verdict with
mcp__plugin_burgess_burgess__kg_ground(target_id, verdict, kind, note, lead), per your contract:
  - grounded: span_in_source is true, the excerpt shows the span stating THIS relation in this direction,
    between what the two nodes name, as your contract's relation table defines it, and the relation is
    specific and falsifiable. A table row states a relation when the table's header says what its cells are.
    For an item whose passage is gone, the passage you cite as support_span is the one that does this. When
    the span states one end and the sentence right next to it in the excerpt states the rest, the two together
    do: ground it with that run, copied verbatim, as support_span, unless that sentence states another claim.
  - rejected: the span does not state the relation (a bare label, a cell its
    header relates to nothing, or its opposite); it states another relation, such as a precondition
    (`enables`) filed as `grounds` (note reason `wrong-relation`); it states the relation for a concept
    narrower or broader than one of the nodes (`wrong-node`); or the edge is true only by being vague
    (`vague`). For `wrong-relation` and `wrong-node`, pass the edge the span does state as kg_ground's
    `lead`: "<head-id> <relation> <tail-id>". Never for an item whose passage is gone. Before a lead to a
    node the canon does not hold, ask kg_ground_item again with known_nodes: true, and name the node it lists
    for that concept when there is one; kg_ground refuses such a lead until you have (nodes-not-asked).
  - obsolete: only for an item whose passage is gone (span_in_source false, with span_gone) that no passage
    states any more, after your one request with terms, with a note on what the text says now.
  - a hypothesized item is grounded only with support (a support_span copied from the context, from
    shared_context's excerpts or from its passage, placeholders included, or a support_note); a
    [diverge]-pinned item without support stays unverified, and you record it with
    mcp__plugin_burgess_burgess__kg_record_unsupported(target_id, kind, note), the note saying what you
    looked for and did not find. A proposal takes no lead: when a passage states
    another relation between its ends, reject it no-support and name that edge in the note.
  - every excerpt carries `source` with its level and `usable` under the project's policy. A passage from
    a source with usable: false supports nothing. An edge whose span asserts the claim but lies only in
    such a source is grounded on a usable passage from support_context (as support_span), or left
    unverified and recorded with kg_record_unsupported: never rejected for its level.
  - a passage of a registered outside text (source class external) that attributes its finding to another
    work («X et al. found…»), as related-work sections do, supports and refutes nothing, whatever its level:
    the finding is the cited work's. When it is the only passage that states an item, leave the item
    unverified and record it with kg_record_unsupported, the note "reported: <the cited work>", never
    rejected for that (an ordinary proposal, without the [diverge] mark, is rejected no-support instead,
    the note naming the work). What the text asserts itself (its results, a trend it finds across the works
    it cites, its own argument) still counts. So does its account of how a cited method is built and what
    its design lets it do (0.29.6); that the method works, or what a cited result shows («these results
    suggest…»), is a report.
  - the reason a text gives for its own hypothesis («…so we expect…») grounds that hypothesis (0.29.7). An
    expectation states no effect, so no increases or decreases edge rests on it, but the reason is the
    text's own argument, and a hedge such as «might» or «we expect» marks a hypothesis, not a missing reason.
Do NOT write verdicts into any kg_write payload (§1.4: forged verdicts are stripped/DEMOTED); kg_ground is the
only verdict channel. Report a per-item table: id, kind, verdict, reason.
"""
)
```

The kg-grounder owns `kg_ground`; this command does not call it. Verdicts persist in the canon and survive a
full reproject because the reconciler re-attaches them (§1.8).

**Progress probe.** Between waves, or after a hiccup, call `kg_ground_plan` again with the same two arguments:
an item drops out of it once it has a verdict, so its `batches` are exactly the work left. Re-launch only
those. Probe once every grounder launched so far has returned: an item whose grounder has not returned has no
verdict yet, so it is listed again, and is never re-launched while that grounder runs. A re-examined item drops
out once a grounder has given it a new verdict, whatever it is (0.22.4), and an item marked span gone once its
span has moved or it is obsolete (0.27.0). A claim judged again on request drops out
once its grounder has grounded it again, or comes back marked confirm when its verdict is held (0.31.0); a rejected
one drops out once it is rejected again, or comes back marked confirm when its grounding is held (0.32.0), and so
does a rejected claim grounded on another passage of its file, re-examined or named (0.33.0). A
`[diverge]` pin a grounder left `unverified` for want of support drops out of the plan once the
grounder records it with `kg_record_unsupported`, and is counted in `queue.unsupported_waiting`; since 0.22.0
so does a claim whose only support lies below the project's required level, and since 0.29.5 one whose only
statement is an outside text's report of another work. With a focus, the probe lists such an
item again: a focus offers recorded items again, as a fresh look, so the pin or claim a grounder of this pass has
just recorded, or whose grounding it has just withdrawn on `--reexamine`, is back in its `batches`. It has had its
look in this pass: do not re-launch it (0.29.1). One it did not record stays in the plan: do not re-launch it,
report it.

**Held verdicts (0.24.6).** A grounder that asked for passages with its own words and then found support
gets its verdict held, not applied. The next probe lists that item marked `confirm` (`queue.confirm`), last, in
a batch of its own. Launch that batch like any other, as its own `kg-grounder` in the next wave, with the item
written `(node, confirm)` or `(edge, confirm)`. Never hand it back to the grounder that was held: a new launch
is a new grounder, and that is the point. The engine cannot tell grounders apart; this command does. Since 0.28.3
this includes a claim whose passage left its file, moved to a passage its grounder found with words of its own: the
second grounder confirms the move or marks the claim obsolete. Since 0.42.1 it includes an idea rejected before,
which its grounder would ground on a passage that search found: a second grounder confirms it or rejects the idea
again. Since 0.31.0 it includes the rejection or the
withdrawal of a claim judged again on request (`--rejudge`): a grounding overturned by one grounder's reading would
undo another's, so a second grounder confirms it or grounds the claim again. Since 0.32.0 it includes the grounding
of a rejected claim judged again on request: a second grounder confirms it or rejects the claim again. Since 0.33.0
it includes the grounding of a rejected claim on another passage of its file than its span (`confirm.move`), on
request or because its file changed: a second grounder confirms it, and the claim's span moves to that passage, or
rejects the claim again, and its span stays.

## Stage 2 — Attack the hubs (kg-adversarial-grounder)

After every grounder of the last wave has returned (its result or its completion notice: a launch is not a
return), take the hub candidates from the **last progress probe**, made after that (its `hubs[]`, computed
once the claims are verdicted, so a rejected claim no longer counts) plus any Stage 0 advisory nodes not in
its `attacked_hubs`, and the **ideas to attack**, its `pin_attacks` (0.25.0): `[diverge]` pins a registered
source was found against. If there are none of either, skip this stage and say why: no node has 3 live claims,
or every one that has was attacked with nothing grounded and no new text read that bears on it since (it is in
`attacked_hubs`), and no source was
found against an idea. Otherwise launch the
`kg-adversarial-grounder` over them. For each hub it
constructs the strongest counter-edges and falsifying questions, types each counter-edge by the weapon its
span states (`attacked_by`: a more specific case, condition or claim set against it, a limit the source states
among them, which need not refute it, 0.35.1; `confounded_by`: a confound biases a figure; `collapses_into`: the
claim reduces to a known failure; all declared in `pack/pack.yaml`), and marks any existing claim it genuinely
falsifies as `failed`.
This is bounded by a per-run cap so a vague hub cannot spawn unbounded attacks, and the mark on each
counter-edge keeps a later pass from attacking the same hub again before it gains a new grounded claim, or a
build reads text that bears on it (0.35.0). A hub
it attacks without writing a counter-edge gets the same mark from `kg_record_attack` (0.10.0); through 0.9.0
such a hub was offered again on every pass.

```
Task(
  subagent_type: "burgess:kg-adversarial-grounder",
  description: "Attack hub candidates",
  prompt: """
    Hub candidates: <the last probe's hubs[] ids, plus the advisory nodes; "none" when there are none>.
    Text new since a hub's last attack: <for each hub the probe marks new_text, its id and each of its
    new_text.sections as `<source_file> §<section> «<title>»`; "none" when no hub is marked>. An earlier pass
    attacked such a hub before a build read that text, so search those sections first; the attack before could
    not read them.
    Ideas to attack: <the last probe's pin_attacks ids; "none" when there are none>. For each idea, follow your
    contract's "Attacking an idea": judge it on kg_ground_item's against_context; refute it only when a passage
    shows its own mechanism failing for its purpose or states its contrary, then write the counter-edge and call
    kg_ground(failed, refuted_by) on the idea, which the engine holds for a second grounder; when the passage only
    limits it or refutes a neighbouring claim, record the attack with kg_record_attack instead.
    Source files to search for counter-spans: <the plan's source.files>, in <source.path>. In Grep's
    glob write ? for each space in a file name: Claude Code cuts a glob at its spaces.
    Registered external sources, also searchable: <the plan's evidence.files with their levels>, in
    <evidence.path> (write "none" when the list is empty). The notes' levels and whether each may refute:
    <the plan's evidence.notes>; required level <evidence.required_level>.
    For each hub, inspect its incident edges (get_neighbors, then kg_ground_item for one edge's span and
    excerpt) and generate the strongest falsifying counter-edges:
      1. Write counter-edges via the extraction/kg_write path, each typed by the weapon its span states
         (attacked_by, confounded_by or collapses_into, as your contract defines them) and carrying a
         VERBATIM span from those source files (§1.5 — no span => REJECTED), with its file's basename as
         source_file, and notes opening with `counter-edge (adversarial pass, hub <hub-id>)`.
      2. For any existing edge your counter genuinely refutes, call
         kg_ground(target_id=<edge_id>, verdict="failed", refuted_by=<your counter-edge's id>,
         note=<what refuted it>) on THAT edge, never on your own counter-edge, which stays unverified for
         the next pass's grounders. The engine may refuse the failed by the level rules
         (failed-by-lower-level, failed-by-unusable-source): then the
         counter-edge stands as a recorded dispute. Do not retry; report it.
      3. For each hub where kg_write accepted no counter-edge, record the attack with
         kg_record_attack(hub_id=<hub-id>, question=<your falsifying question>, reason=<no-span|vague>).
    Write a counter-edge only when its span, in its own context, sets itself against the claim it attacks.
    A contradiction that no single span states goes in your report, not into an edge: one inside a single
    note too, a caveat that reaches its claim only through a mark, a row or a note in another passage.
    Respect the per-run attack cap. A `failed` edge is negative information (§1.7): never pruned,
    surfaced later as a falsification counter. Report: counter-edges written, edges failed, the failed
    verdicts the engine refused (the disputes), each hub you attacked without a counter-edge and whether
    you recorded it, the contradictions no single span states, and each idea: held as refuted (its edge and
    span) or recorded as limited (what the passage does to it).
  """
)
```

**A refuted idea is confirmed in a later wave (0.25.0).** The engine holds every refutation of an idea, so after
Stage 2 call the plan again: each held idea appears marked `confirm`, in a batch of its own. Launch it to a new
`kg-grounder` exactly as Stage 1's held items, with the item written `(node, confirm)`. It confirms the refutation
or declines it. Never give it to the adversarial grounder that found it.

`failed` and `rejected` edges are NEGATIVE INFORMATION (§1.7) — never pruned, and surfaced in `kg_context` as
falsification counters. That is the whole point of the memory-of-failures layer: falsification grounds trust
as much as confirmation (source §4).

## Stage 3 — Report (read-only)

Both subagents have applied verdicts. Re-read the engine and present the delta — do NOT re-verdict anything.

1. `mcp__plugin_burgess_burgess__kg_metrics()` → show the new `edges_by_epistemic_state`. Print a before/after diff
   against the Stage 0 baseline for `unverified` (should drop, unless `--rejudge` withdrew groundings), `grounded`,
   `rejected` (it drops only when `--rejudge` overturned a rejection, 0.32.0), `failed` and `obsolete`.
2. `mcp__plugin_burgess_burgess__kg_context(query="$ARGUMENTS")` (an empty `query` after `--rejudge`) → read
   `falsification_counters` and report `falsification_counters.failed_or_rejected_edges` as the size of the
   negative-information memory. Also note
   `approx_tokens` vs `budget` if context was requested for downstream use. This read projects the pass's
   verdicts, which also brings the graph views `/burgess:kg-view` rendered up to date (0.15.0).

Render a summary like:

```
Grounding pass complete.
  queue drained : unverified  N → M
  verdicts      : grounded +g, rejected +r, failed +f, obsolete +o
  memory        : K claims rejected or refuted, kept as negative memory (never pruned)
  hubs attacked : <hub list> → C counter-edges, R recorded with none
```

For each hub attacked without a counter-edge, give its falsifying question: it is for a human, and its
record keeps the hub out of the next plan until the hub gains a newer grounded claim, or a build reads text that
bears on it. For each hub attacked again because of new text (`new_text`), name the sections that brought it
back.

List every idea attacked (0.25.0) apart: refuted (held, then confirmed by a second grounder, and now `failed` for
good), declined by the second grounder, or recorded as limited by the passage, each with what the passage does to
it. A held refutation still unanswered when the pass ends is waiting for its second grounder: say so.

List every claim whose passage had left its file (0.27.0) apart: each one whose span moved, with the passage it
now cites, and each one now obsolete, with what the grounder says the text says now. An obsolete claim is not a
refutation, and it comes back if its sentence does. Name the files `files_missing` listed, if any.

List apart every claim judged again because a build read it stated elsewhere, or because a merge joined it to one with
another verdict (0.38.32, 0.42.2, the items whose grounder names `restated`): grounded on that passage, held for or
confirmed by a second grounder when the engine asked for one, or rejected again, with what the passage says instead.
Quote the passage in each case.

List every grounding judged again with `--reexamine` (0.24.7), each re-confirmed or withdrawn, with the reason the
grounder gave: a withdrawn pin is back among the waiting pins, recorded unsupported, and its old support stays in
its body as withdrawn.

List every claim judged again on request (0.31.0) apart, each with what became of it and the reason its grounders
gave: grounded again (its verdict stands); rejected, confirmed by a second grounder (name its lead, if it has one);
its grounding withdrawn, confirmed by a second grounder (it waits for a source, and `/burgess:kg-sources find` can
look for the work a report names); declined (the second grounder grounded it again, so the grounding stands); or
still held, waiting for its second grounder when the pass ended (say so). Its earlier reasons stay in its notes, as
history.

List every rejected claim judged again on request (0.32.0) apart the same way: rejected again (its rejection stands);
grounded, confirmed by a second grounder (the rejection is overturned: the claim is live again); declined (the second
grounder rejected it again, so the rejection stands); or still held, waiting for its second grounder when the pass
ended (say so). The lead of a rejection judged again is the one its grounder gave, if any: name it. Say that an old
lead was withdrawn only when a grounder reports the `lead_withdrawn` its verdict answered, which names it; a claim
whose rejection had no lead has none to withdraw. `leads_pending` counts only the leads no edge has taken yet, so a lead given again that an edge
already takes does not raise it.

List apart every rejected claim a grounder grounded on a passage of its file other than its span (0.33.0, a passage
of `since_rejection`): confirmed by a second grounder (the rejection is overturned and the claim's span moved to that
passage: quote it, and the span it moved from); declined (the second grounder rejected it again, so the rejection and
its span stand); or still held, waiting for its second grounder when the pass ended (say so). This is how a sentence
the user wrote after a rejection, elsewhere in the same file, reaches the claim.

List apart every item a grounder recorded as a report (0.29.5), with the work its passage names: a passage of an
outside text that reports what another work found supports nothing, since the finding and its level are that
work's. Tell the user that `/burgess:kg-sources find` can look for those works, and that once one is registered at
a level the project accepts, the next `/burgess:kg-ground` judges the item on the work itself. Name too every edge
grounded on its span together with the sentence next to it, with that sentence. Name too every item grounded on a
passage that describes a cited method (0.29.6), with the method: where a method's design ends and its results
begin is the grounder's reading, and the user may read it otherwise. Name too every edge grounded as the reason a
text gives for its own hypothesis (0.29.7), with the hypothesis: it records the text's argument for a claim it
puts forward to be tested, not that the effect holds. Never offer `--reexamine` to have a grounded edge judged
again (0.29.7): it queues nodes only, the rejected hypothesized nodes and, with a focus, the grounded nodes a
promotion grounded. A grounded edge is judged again when its passage leaves its file (0.27.0), or when the user asks
for it (0.31.0): of any grounding you list for the user to check, say that its verdict stands, and that
`/burgess:kg-ground --rejudge <its id>` has it judged again. A rejected edge is judged again when a change to its own
file bears on it (0.37.2) or a new source does (0.22.4), or when the user names it (0.32.0): of any rejection you list
for the user to check, say that it stands, and that `/burgess:kg-ground --rejudge <its id>` has it judged again (never
`--reexamine`, which takes no edge).

List apart every item a grounder asked passages for with its own words (0.24.6), with those words: each
one held, then confirmed or declined by a second grounder, and why. A grounding that only such a search
found is the one to read twice, so name it even when it was confirmed. A held item still unanswered when the
pass ends (the last probe's `queue.confirm`) is waiting for its second grounder: say so.

Then list the leads the grounders named for an extractor: for each `wrong-relation` rejection, the relation its
span does state (a precondition filed as `grounds` is an `enables` edge from the same span), and for each
`wrong-node` rejection, the concept its span names. Each lead is recorded on its rejected edge (0.9.0), and the
last probe's `queue.leads_pending` counts the ones no edge has taken yet: tell the user that `/burgess:kg-build --leads`
writes them, as unverified edges with the same span, and that the next `/burgess:kg-ground` judges them. This command
writes no edge itself.

## §Stage 6 — Merge checkpoint (NON-BLOCKING)

If either grounder reports a genuinely ambiguous node merge (two nodes that may be the same concept), ask the user
about it in exactly ONE question, the last thing in the report, and do not hold the pass for the answer. Ask it in
the language of the report: through 0.38.33 this step gave a fixed English line, `Merge A and B? [y/N]`, and a user
writing in Spanish got it as it stood. Name both nodes by label and id, say in a few words what makes them look like
one concept, and that merging leaves one node with the claims of both. Give the exact replies to type, for example
«Fusiónalos» or «Déjalos separados»; with more than one pair, number them and take «Fusiona 1». When the two nodes
have different types, give both and ask which one stays, in the same question: «Fusiónalos y deja el tipo
operation» (0.40.0).

The default is to **keep the nodes separate**: merge nothing unless the user's reply says so, and a reply about
something else says nothing about the pair. If the user accepts, perform the merge with
**`kg_merge(from_id, into_id)`**, with `node_type` set to the type the user chose when the two differ — the
deliberate node-merge tool: it rewrites + dedups the colliding edges
(negative information stays sticky, `grounded` beats `unverified`, no verdict is forged) and re-keys any
surviving verdict so the reconciler (§1.8) does not re-quarantine it. (`kg_rename` will NOT do this — it refuses a
target-id collision.) When it refuses because the merge would lose verified claims (`would_lose`, 0.42.2), nothing was
merged: say in words which claims, and that each would become rejected because the other node holds it rejected, with
the reason, or be deleted because it relates the two. Ask again, and pass `user_accepts_loss: true` only if the user
still wants the merge. The next `/burgess:kg-ground` judges the claims in `judged_again`.

Ask about no pair where one of the two was rejected or refuted and the other was not: `kg_merge` refuses it (`judged`,
0.42.4), and no argument changes that, since a rejection is kept for good. If the user asks for one, say why it was
rejected, and give the command in `judge_again`, which has that idea judged again. Without one, the two stay apart.

## Invariants this command upholds

- It runs no shell command and reads no file: `kg_ground_plan` plans the pass, each grounder fetches its
  evidence with `kg_ground_item`, and the verdicts go through `kg_ground`.
- It NEVER calls `kg_ground` itself and NEVER forges a verdict in a write payload (§1.4/§1.8). Verdicts come
  only from the two grounder subagents via `kg_ground`.
- It gives each grounder its item ids and nothing else: the rules are in the grounders' contracts, which every
  batch reads alike (0.8.1).
- It uses only the declared vocabulary: the counter-edges' weapons `attacked_by`, `confounded_by` and
  `collapses_into`, `epistemic_state` values `unverified|grounded|rejected|failed|obsolete`, verdict reason `vague` for
  generality-confound rejections (§1.6).
- An unfocused pass attacks each hub once until the hub gains a grounded claim: the counter-edges carry the
  hub's mark, and the plan leaves an attacked hub out of `hubs[]` (0.8.0). So the passes end; through 0.7.0
  every pass attacked the same hubs again and left new unverified counter-edges behind. Text a build reads after
  the attack brings the hub back once, when a paragraph of it shares the hub's words (0.35.0): through 0.34.1 a
  note added after the attack was never searched against it.
- Rejected and failed edges are kept forever and reported as `falsification_counters.failed_or_rejected_edges`
  (§1.7); this command surfaces that count rather than pruning anything.

## Materialized pins go first (FUSION Stage 4 — ordering only)

`kg_ground_plan` puts the edges/nodes whose notes/body carry the `[diverge] pinned` lineage
marker at the front of the queue — the human explicitly selected these ideas, so they earn it. Note the shape: a materialized pin is a
hypothesized **node** (`kg_diverge_materialize` writes one node per pin; any `edges` are
optional extras), so a pin **routinely has no incident edge** — and is nonetheless
groundable *as a node* via `kg_ground(kind="node")`. **"No edge → can't be grounded" is false.**
This is PURELY an ordering preference: the verdict logic is identical for pinned and unpinned
items (verdict neutrality is test-enforced), a pin never lowers the evidence bar, and promotion
still requires support (span or citation, restated into the node body) like any hypothesis.

Because a materialized pin is a *novel* idea, grounding it against the current source will
usually find no in-source span — that is the expected outcome, **not** a failure. So the
grounder **leaves an unsupported `[diverge]`-lineage node (or edge) `unverified`** (triage: don't
spend a rejection on an item that by construction has no span yet) rather than rejecting it, and records it
with `kg_record_unsupported`, so later passes leave it out until the sources or the pin change. Only a pin
that is actively **FALSIFIED** (`failed`, the adversarial grounder's verdict) folds back into its
/burgess:kg-diverge brief's **permanent** discards; a merely-unsupported (`rejected`) pin stays recoverable
in the lane until sources are added. Ordinary `/burgess:kg-generate` proposals (no `[diverge]` marker) are
unchanged: unsupported → `rejected` → failure memory.
