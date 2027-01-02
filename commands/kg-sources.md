---
description: Register external sources (a URL or a local file) with an epistemic level, so grounders can support or refute graph items with verbatim spans from them; find candidate sources for the items waiting for one; give your notes a level too; set the level a project requires to verify, or build a graph from registered sources alone; list what the grounded claims rest on.
argument-hint: "[add <url-or-path> | find [focus] [n] | list | set <name> key=value ... | policy [key=value ...]]"
allowed-tools: Task, mcp__plugin_burgess_burgess__kg_source_add, mcp__plugin_burgess_burgess__kg_source_find, mcp__plugin_burgess_burgess__kg_source_list, mcp__plugin_burgess_burgess__kg_source_set, mcp__plugin_burgess_burgess__kg_source_policy
---

# /burgess:kg-sources — sources with an epistemic level (0.21.0, 0.22.0, 0.24.0)

Every verdict so far was judged against the configured sources: the user's own notes. So `grounded` means
"my notes say it". This command brings in **outside evidence**: a page or a file the engine copies into the
project's `evidence/` directory, with a level. A grounder can then cite a verbatim span from that copy, to
support an unverified item (the pins waiting for new sources come back to the queue on their own when the copy
is usable under the project's policy) or, through the adversarial grounder, to refute one.

**The level measures the filter a text passed before it was published, never whether a claim is true.** The
grounder still judges only whether a passage says what a claim says. The level decides what may be used:

| Level | Filter | Examples |
|---|---|---|
| 1 reviewed | peer review | systematic reviews and meta-analyses, journal or conference papers with review |
| 2 institutional | a body answers for it, with a published method | official statistics, reports of public bodies, standards (RFC, ISO, W3C), official documentation of a language, protocol or product, university textbooks |
| 3 editorial | an editor checks and corrects | press with corrections, news agencies, edited popular science, fact-checkers, technical books |
| 4 author or community | the author's reputation, or moderation after publication | preprints, code, changelogs, postmortems, specialist and engineering blogs, talks, Wikipedia, Stack Overflow, forums |
| 5 unfiltered | none, or made to sell, persuade or rank | social posts without sources, promotional content, SEO or generated-text farms, pseudoscience, texts with no author or date |

- **Role**: `primary` (the origin of the fact: the data, the experiment, the spec, the code, the author's own
  statement), `secondary` (analyses primaries and cites them), `tertiary` (summarizes without pointing to the
  origin; good for finding the primary, not as final support).
- **Marks**: `interest` (the author gains if the claim holds: a vendor about its product), `corrected`,
  `retracted`, `superseded` (a newer version of this same document exists).
- **A source accredits what it was in a position to know.** A level-5 source is an object of study only: it
  supports and refutes nothing. A retracted or superseded source supports and refutes nothing either. A passage
  that reports what another work found («Lee et al. (2021) found…», as related work does) accredits only that the
  work says so (0.29.5): it supports and refutes nothing, whatever its level, and the claim waits for the work
  itself, which `find` can look for. How a cited method is built is the text's own account (0.29.6); that the
  method works, or what a cited result shows, is a report. The user's own notes are not concerned.
- **The user's notes have a level too** (0.22.0): 4 by default, a text by an author nobody reviewed, unless the
  user sets another per file. The same rules hold for every source: a lower level never fails a higher one, so
  a reviewed paper can fail a claim only the notes support, and a clash the level does not settle stays a
  visible dispute.
- **The project decides the level it requires** (`policy`): the worst level that may still support or refute.
  4 (the default) accepts everything but unfiltered sources. 1 accepts only peer-reviewed ones: the notes then
  propose claims, and a claim is verified only on a reviewed source's passage.

A registered source is **evidence, not content**: `/burgess:kg-build` does not extract it, unless the user
registers it with `build` (0.22.0), which is how a graph is built from level-1 sources alone (see `policy`).

**This command needs no shell, no file access and no web tool of its own.** Do not run Bash, do not `Read`
files, and **never use WebFetch or WebSearch yourself**: WebFetch returns a small model's answer about a page, not
the page, so a "verbatim" span from it would be verbatim of a paraphrase. The engine fetches and copies the page
itself (`kg_source_add`). The user names a source (`add`), or `find` (0.24.0) suggests candidates: its
`kg-scout` subagents search and read pages through the engine, and the user picks what to register.

**Arguments, as typed:** `$ARGUMENTS`

Split it at the first space. The first word is the action, and the rest of the line is its argument:
- `add` — the rest of the line is ONE URL or ONE path, taken whole (a path may contain spaces; drop surrounding
  quotes if the user typed them).
- `find` — the rest of the line is optional: focus words (only the waiting items whose text or id holds every one
  of these words: what the idea says, not only its title, accents ignored), or the full ids of some of them (those
  alone, 0.42.3), and, as its last word, a number (how many items to look for this run, 1-20; default 6).
- `list`, or nothing at all — list the registered sources.
- `set` — the next word is a registered source's name (`ext-….md`) or one of the user's notes (its file
  name), then `key=value` pairs: `level`, `role`, `marks` (comma-separated, or empty to clear them), `note`, and
  for a registered source also `published`, `derives_from`, `title`, `build` (yes/no), `for` and `against` (ids
  of the graph's nodes or edges, comma-separated, 0.38.25: the ideas it was found for, or against). A value with
  spaces is wrapped in double quotes.
- `policy` — the rest of the line is `key=value` pairs, or nothing to show the policy: `required` (1-4: the
  worst level that may still support or refute), `notes` (1-5: the level of a note with no level of its own),
  `build_from_notes` (yes/no: whether the notes are extracted into the graph), `notes_path` (where this project's
  notes are: a path inside it, `none` or `default`).
- Anything else: say which actions exist and stop.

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

## add

1. Call `mcp__plugin_burgess_burgess__kg_source_add` with `url=` (when it starts with http:// or https://) or
   `path=` (anything else; relative to the project), and `preview=true`. Nothing is written yet.
   - On an error, report it in one line and what to do. `fetch-failed` or `no-text`: the site refused the
     engine or the page needs JavaScript; the user can save the page's text as a `.md` file and run
     `/burgess:kg-sources add <that path>`. `fetch-blocked` (0.23.1): the site sent the engine a bot check
     instead of the page (`detail` says how the engine knows); tell the user to open the page in their browser,
     save it as an `.html` file (Ctrl+S, HTML only) and run `/burgess:kg-sources add <that path>`. Some sites
     answer the engine on one machine and challenge it on another. `pdf-not-supported`: convert the PDF to
     Markdown and add that file.
   - When the preview has `registered_as` (0.38.25), the same text is a source already, under that name: propose no
     level and ask nothing about one, since its record keeps the level it has (`source`). With items in `links_for`
     or `links_against`, the ones it was found for or against that its record lacks, call `kg_source_add` again with
     the same `url`/`path` and no `preview`: it links them and registers nothing twice. Report it as step 5 says, by
     what comes back. With both empty, tell the user the name it has and stop; when they say which idea it is for,
     pass `for_items=<its id>` in that second call.
   - When the preview has `abstract_only` (0.38.26), the page was saved without the article's text, and the copy holds
     its title and its abstract, from the record the site keeps in the page (IEEE Xplore writes the article into the
     page by script). Go on with step 2, and say so in the proposal in one line: a claim that the abstract states can
     be judged on it, and one that only the article's body states cannot. The level is the article's own. In the
     report of step 5, name it as the abstract, and never say that the article is registered.
2. From the preview (`title`, `authors`, `meta`: `citation_journal_title`, `og:site_name`, … , `doi`, `published`,
   the address and the `excerpt`), **propose** a level, a role and any marks, each with a
   one-line reason. Propose level 1 only when the preview shows peer review (a journal or conference in the
   metadata, a DOI of a reviewed venue); a preprint server is level 4. Mark `interest` when the author gains if
   the claim holds (the definition above): a vendor or a company about its own product, service or method. A
   study is not one for reporting its own result: every primary source does. When unsure between two levels,
   propose the higher number, the weaker level, as the scout does, and say so.
   Name the authors as the preview's `authors` gives them (0.25.1), or as the excerpt prints them; with neither,
   name none. Never from memory or from earlier notes: a name a session wrote down can be wrong.
3. Show the proposal and **stop: ask the user to confirm or correct it.** Do not register before the user
   answers.
4. On the user's answer, call `kg_source_add` again with the same `url`/`path` and the confirmed `level`,
   `role`, `marks`, plus `published` when the user gave a date (otherwise the engine keeps the date the page
   declares) and a `note` saying why this level. When the user registers it against an idea (a candidate with the stance
   `refutes`, or one they say goes against an idea), pass `against_items=<those ids>` (0.25.0). Pass `build=true` only when the user asked to build the graph
   from this source (when the project builds from registered sources, `build_from_notes` false, ask). Under
   `find`, or when the user says which idea it is for, pass `for_items=<the item ids it was found for>`.
   - `already-registered`: the same text is already a source (`name`), and there is no idea to link it to that its
     record lacks. Report it and stop.
   - `linked` (0.38.25): the same text was a source already, and it is now linked to the items in `found_for` or
     `found_against`.
   - `same_url_as` in the result: the URL had been registered before with other text. Tell the user, and ask
     whether the old copy should be marked `superseded` (`set <old name> marks=superseded`).
5. Report in a few lines: the registered `name`, its level, role and marks, and what happens next. When the
   result's `source.usable` is true, the waiting items in its `comes_back` (0.24.5) come back to the next
   `/burgess:kg-ground`, which judges them against it; the other waiting items (`still_waiting`) keep waiting.
   Name each item with the reason its `why` gives, never another:
   - `found_for`: the source was found for it;
   - `words`: a paragraph of the source shares three of its words, and a quarter of them for an item of more
     than 12, the ones in `words`. The source need not be about it. When the user registered the source for one
     idea and that idea comes back with `words`, or not at all, say that the engine did not link the two, and
     offer `/burgess:kg-sources set <name> for=<its id>` (0.38.25);
   - `no-words`: it has no words to test, so any new usable source brings it back.
   An item of `found_for` that is not in `comes_back` is in `found_for_not_back` (0.38.18), with the reason its
   `why` gives; name it apart, with that reason, and never say the engine does not say why:
   - `judged`: it already has a verdict (`state`), so it was not waiting: a grounded item stays grounded, and a
     rejected one is judged again only if the source's text flags it for a second look;
   - `not-waiting`: it was not waiting for a source; the next `/burgess:kg-ground` judges it as it would have;
   - `still-waiting`: it keeps waiting, because the policy does not accept this source's level;
   - `no-such-item`: the search log matched an id the graph no longer holds (merged or deleted).
   An empty `comes_back` means no waiting item comes back. When the result has `to_attack` (0.25.0), the source was
   found AGAINST those items (a scout proposed it with the stance `refutes`, or you named them in `against_items`):
   they do not come back to be grounded on it; the next `/burgess:kg-ground` has the adversarial grounder attack
   them, and a refutation it finds is confirmed by a second grounder before the idea is marked refuted. Name them
   apart. When `source.usable` is false, they all keep waiting
   and the source changes nothing until the policy accepts its level. Nothing was added to the graph. (Through
   0.24.4 the report had only `found_for`, and an item found for the source was reported as coming back for
   sharing words with it; through 0.23.1 every waiting item came back.)

## find

Suggests outside sources for the items waiting for one (0.24.0): the claims a `/burgess:kg-ground` grounder judged
and left unverified because no usable source supports them. It proposes; the user picks; each pick goes through
`add` like any source. Nothing is registered or judged here.

1. Call `mcp__plugin_burgess_burgess__kg_source_find` with `focus` (the focus words) and `limit` (the number, or
   nothing for the default). Report in a line `waiting_total`, `never_searched`, how many items this run looks
   for, and `openalex_searches_today`. With no `items`, say the result's `note` and stop.
2. Launch `burgess:kg-scout` subagents with the Task tool, **in one message** so they run in parallel, three items
   per scout. Give each scout its items as JSON exactly as `kg_source_find` returned them, and `required_level`.
   Tell it nothing else about the project: not its folder, not its name. Wait for every scout to return: its
   call's own result, or, when the call answered that the scout runs in the background («Async agent launched»),
   its completion notice. A launch is not a return (0.36.1).
3. Show the candidates, numbered across the whole run, item by item:
   - the item: its id and the first line of its `text`;
   - when it has a `reported_work`, the work it waits for and what is known of it (0.38.28): whether it is among the
     candidates, or else where it is published and at what level, from the scout's `reported_work` line, the item's
     `proposed` and its `run_notes`. Say it even when nothing changed since the last run;
   - what earlier runs proposed for it (`proposed`, 0.38.28) that is not among this run's candidates, a line each:
     title, date (`at`), level, stance and address. One whose level the project accepts and that is not a source yet
     gets a number like the new ones, so the user can pick it. One with `registered_as` has none: it is a source
     already, and the item still waits. One with `same_title_as` (0.38.30) is a source already under the `name` it
     gives, perhaps in another version: say so, and give it a number only when its level is accepted and that source is
     not `usable`. One above `required_level` has none either: say that it can support nothing
     in this project. When one with a number has `page_refused` (0.38.31), say in its line that the engine cannot read
     that page and the user has to save it from the browser;
   - each candidate: its number, title, its authors when the scout's candidate carries them (`authors`, which
     the scout copies from the engine; with none, name no author; when `authors_total` is more than the names given, add
     «et al.», since the catalogue names three at most), venue and year, the proposed level and role
     with the reason, the stance
     (supports, refutes, related), the verbatim passage (shortened only with "…"; say when it comes from another copy
     of the work, `passage_from: "copy"`), the address, and "the engine cannot read this page: save it from your browser"
     when `readable` is false, with the addresses of its `open_copies`, if any: one of them may open for the user where
     the publisher's page does not. When it has an `already_source` (0.38.30), say that the user has that work as a
     source already, under that name, and what this version adds;
   - the queries the scout ran, for and against, and its note when it found nothing. Each item is owed three
     searches: the catalogue for and against, and the web for (0.24.2). When a scout's queries lack one, say so
     for that item: nothing was looked for that could refute it, or the web was not searched.
   Then the totals: items searched, candidates, searches, and how many waiting items this run did not look for,
   `waiting_total` minus the items searched (with a focus, among the items it matches; 0.37.3), with the command
   that looks for one of them, `/burgess:kg-sources find <focus>`. Say it even when step 1 said it: in the field
   run of 2026-12-06 the report never told the user that 6 searched items were 6 of 120. Say once that a level is
   a proposal from the catalogue's facts and the page's metadata, and a stance is the scout's reading of one
   passage, never a verdict: `/burgess:kg-ground` judges after a source is registered.
4. **Stop and ask which numbers to register**, with the exact reply to type, for example «Registra 1 y 4», or
   «Ninguno». Several at once is fine. Register nothing before the user answers.
   **Recommend a candidate only for what it can do (0.38.28).** To verify an item, recommend the work it waits for,
   when its level is accepted and its text was not found to lack the claim, or a candidate whose stance is
   `supports`. For an item with a `reported_work`, one that an earlier run proposed as `supports` counts only when it
   is that work: runs before 0.38.28 gave that stance to works that were only close. Never recommend a `related`
   one to verify an item: say in a line that such a source leaves the item waiting.
   When no item has one to recommend, say so plainly and recommend «Ninguno»: the items go on waiting, and nothing is
   lost. (In the field run of 2026-12-30 the user was advised to register two other experiments for a claim about one
   experiment's figure.)
5. For the numbers the user picks, run `add` with each candidate's address: the previews, then the proposals
   together (start from the scout's level, role and reason, corrected by what each preview shows), then one
   confirmation for all of them, with the exact reply to type («Confirmo todas», or the corrections). Then call
   `kg_source_add` for each with `for_items=<its item id>`. For a candidate the engine cannot read, give the
   command to run once the user has saved the page: `/burgess:kg-sources add <path of the saved .html>`. The
   engine matches it to its item by DOI or title.
6. When something was registered, say which items wake for the next `/burgess:kg-ground` (each result's
   `found_for`, and any waiting item whose words the source contains) and that the other waiting items keep
   waiting.

What leaves the machine is the scouts' queries: topic words, sent to OpenAlex through the engine and to the web
search, never the user's name, paths or project. Without a key OpenAlex lets one network run about 100 searches a
day; a scout that meets `search-budget` keeps to the web for the rest of the run. The engine runs one catalogue
search at a time and retries once when OpenAlex asks it to slow down; a search still refused that way is
`search-rate-limited`, with budget left (0.24.3). Say the daily budget ran out only when a scout met
`search-budget`, and report `openalex_budget_left_usd`, as what was left before this run, when `kg_source_find` gives
it (null once OpenAlex has renewed the budget: then say nothing of it).

## list

Call `mcp__plugin_burgess_burgess__kg_source_list` and report:
- each source: name, title, level (and its name), role, marks, usable or not (and why), published date, and
  the address or "local file";
- `problems` (an edited copy is left out: the engine never vouches for a copy it did not write; the user
  registers the source again) and `unregistered` files, if any;
- `notes`: each of the user's notes with its level (and whether the user set it or it is the default), and
  whether it is usable and whether a build extracts it (`built`: not that the graph already holds it); and the
  `policy`, with `usable_sources` (how many files may support anything) and its `warning` when there is none.
- `support`: how many grounded edges and nodes rest on the user's notes (`own`) and on external sources, each by
  level, and on unchecked citations (support given as a citation the engine cannot check: registering that
  source and citing its span makes it checkable). Name the claims in `on_unusable` (whose support is no longer
  usable: a source since marked retracted, or below a required level raised since), if any: they keep their
  verdict, and the user may want them judged again.

## set

Call `mcp__plugin_burgess_burgess__kg_source_set` with the name and only the fields the user gave. Report the
`changed` fields and the source's new record. A change bears on verdicts given from now on; verdicts already
given keep their state (`list` names those now resting on an unusable source). For a note, propose a level from
what the user says the note is (a synthesis of reviewed papers they cite is still level 4: nobody reviewed the
synthesis; the papers themselves can be registered).

`for=<ids>` goes in `for_items` and `against=<ids>` in `against_items` (0.38.25): they link a registered source to
ideas it was not linked to when it was added, as when the engine did not recognise a page saved from the browser. An
idea that waits for a source comes back for it. Report `comes_back`, `found_for_not_back`, `still_waiting` and
`to_attack` as `add` does (its step 5).

## policy

Call `mcp__plugin_burgess_burgess__kg_source_policy` with only the fields the user gave (`required_level`,
`notes_level`, `build_from_notes`, `notes_path`), or with none to read it. Report the policy, the notes with
their levels, and how many grounded claims no longer rest on a usable source (`on_unusable_total`; they keep
their verdict). A note's `built` says that a build extracts it, never that the graph already holds it. **When
the result carries `warning`** (`usable_sources` is 0), say it first and plainly: under this policy no source
can support or refute anything, so nothing can be verified until a source at the required level is registered or
the level is lowered, and `/burgess:kg-ground` leaves the items that need support out until then. Two common
uses:
- **Rely only on reviewed sources:** `policy required=1`. The notes still propose claims, and
  `/burgess:kg-ground` verifies each one only on a passage from a level-1 source, or leaves it unverified
  until one is registered.
- **Build a graph from level-1 sources alone:** `policy required=1 build_from_notes=no`, register each paper
  with `build` (`add <url or path>`, then confirm `build`), and run `/burgess:kg-build`.
- **Give this project its own notes** (0.23.0): `policy notes_path=<a folder, file or glob inside the project>`,
  `notes_path=none` for no notes, or `notes_path=default` to go back to the plugin's `source_path`. The plugin's
  option is one value for every project (Claude Code keeps plugin options per user), so this is how two
  projects read different notes. A path outside the project is refused: a cloned repository must not choose
  files outside itself. Report `policy.notes_from` (`project`, `none` or `global`) and `policy.notes_folder`.
  The notes are what a build extracts and what claims are verified against, so a change takes effect at once, and
  verdicts already given keep their state. The next `/burgess:kg-build` reads only the sections the graph was not
  built from yet: when the project's folder was moved or renamed, these are the same notes and it may have nothing
  to read. This result does not say how much is left (`chars` is a note's whole size), so never tell the user that
  a build will read them all, nor how much it will read: the build says it before it starts. Never advise a
  narrower path to read less, either: the claims written from a note the path leaves out lose their file, and
  nothing judges them until the path covers it again.
A looser policy brings back the items waiting for new sources only when it makes usable a source they were not
judged against and that bears on them (their words, or a `find` for them); a stricter one leaves them waiting.
Never tell the user that a policy change brings them back otherwise.

## Rules

- Never invent a source, a title, an author, a date or a level the preview does not support. Never register a
  source the user did not name or pick from `find`.
- Never paraphrase a source into the evidence directory, and never write files: only `kg_source_add` writes a
  copy.
- The level is a property of the source, not of a claim, and never a verdict. Never say a claim "is true"
  because its source has a high level.
- Never change the policy or a note's level on your own initiative: the user decides what the project
  requires.
