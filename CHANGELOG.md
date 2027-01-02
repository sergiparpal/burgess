# Changelog

## 0.42.6 — 2027-01-02

The blind judge can run on a source written in more than one language.

### Fixed

- **A figure the source holds in another language's document now reaches the idea that cites it.** Each idea in a judge's
  packet carries passages retrieved for its own words, and that retrieval never reaches a document written in another
  language. So a control citing the hours of sleep an English page gives was told that its own evidence lacked the
  figure, and `/burgess:kg-experiment --judge` stopped before any judge ran, after paying for the controls. When nothing
  an idea's own words rank holds a figure or a name the source holds, the passage that holds it is added, from wherever
  in the source it sits.
- **«9,5» and `9.5` are the same figure.** A control written in Spanish was told it had invented the figure its English
  source states with a point. A figure now counts as the same number written either way, and is reported as the source
  spells it. `41 %` and `41%` likewise.

### What to do with a graph you already have

- Nothing. If a run logged the judge as «not measured: the controls failed their checks» for one of these reasons, you
  can judge that run again in a fresh judge folder with the controls you already wrote.

### Limit

- A run's packets are built as the judge's three pilots declared, with this one step widened, so they are no longer
  byte-identical to those pilots'. The rule it widens — the evidence must carry every figure and name of the idea that
  the source holds — is the one the pilots wrote, and this makes it true for a source in two languages.

### Checked

- On the end-to-end run of 2027-01-02 that showed it: the five prompts' controls failed three times between them and now
  pass, and the positive control's evidence holds the English passage with the figure.
- On eight new tests: both spellings of a figure, an invented figure still invented, a control whose facts sit in one
  document still refused, and a ranked passage still preferred to a bare one.

## 0.42.5 — 2027-01-02

A page with an unclosed tag in its menu is read instead of refused.

### Fixed

- **Registering a web page no longer loses it over one unclosed tag.** Burgess drops a page's menus, scripts, forms and
  buttons, and it counted each one until its closing tag. HTML asks for `</button>`, every browser recovers from a
  missing one, and Burgess did not: from the unclosed tag on it skipped the rest of the page, so `/burgess:kg-sources
  add <url>` answered that the page has no text the engine can read and that it may need JavaScript, which was not the
  cause. A page's own text now starts at its `<main>` part whatever the markup left open before it, as it already did at
  `<body>`. Three pages of the NIH's NHLBI read as nothing that way in the end-to-end test of 2027-01-02; the first one
  now reads as 3,119 characters.
- **The advice the refusal gives is still the way out** when a page truly has no text (one written by a script, for
  instance): save its text as a `.md` file and register that file.

### What to do with a graph you already have

- Nothing. If a page was refused for this reason, register it again: `/burgess:kg-sources add <url>`. A copy you already
  have is untouched, and each one records the rule that made it (now `html-text/4`).

### Limit

- A page with no `<main>` part and no `role="main"` has nothing that says where its own text starts, so there an
  unclosed tag still hides what follows it. The page is refused rather than registered short.

### Checked

- On the page that showed it (NHLBI, «Sleep Deprivation and Deficiency»: 4 buttons opened, 2 closed, both of them the
  search form's submit) and on six new tests, among them a page that is nothing but a menu, which is still refused.

## 0.42.4 — 2027-01-02

Merging no longer makes Burgess forget why it rejected an idea.

### Fixed

- **A rejected idea no longer merges with a concept.** The merge deleted the rejection and its reason without a word, and
  Burgess could propose the same idea again. The other way round, the concept became a rejected idea. Burgess now says
  why the idea was rejected, and gives the command that has it judged again.
- **Two rejected ideas still merge, and the one that stays keeps both reasons.** Until now it kept only its own.

### What to do with a graph you already have

- Nothing. If you think that a rejected idea and a concept are the same, have the idea judged again with
  `/burgess:kg-ground --reexamine <id>`. If it is verified, you can merge them.

### Checked

- On two copies of a test graph (Claude Code 2.1.316): a rejected idea and a concept stayed apart, also when told to merge
  them anyway, and two rejected ideas merged with both reasons. None of the test graphs had lost a rejection this way.
## 0.42.3 — 2027-01-02

Asking Burgess to judge one idea by its id now judges that one alone.

### Fixed

- **`/burgess:kg-ground <id>` takes the items whose ids you give, and nothing else.** An idea's id, such as
  `cliche-plate-tectonics-o2`, also took its siblings (`…-o1`, `…-o3` and so on), since the last part was too short to
  count. You can give several ids.
- **A short name no longer judges the whole graph.** `/burgess:kg-ground k-nn`, or `IA`, was read as if you had typed
  nothing.
- **You can ask for a relationship by its id.** Until now that found nothing.
- **`/burgess:kg-sources find` reads ids and short words the same way.**

### What changes in what you type

- The id of a concept, such as `plate-tectonics`, now brings only the claims about that concept. For the whole topic, type
  the words with spaces: `/burgess:kg-ground plate tectonics`. An id of one word, such as `compression`, still means the
  topic.

### Checked

- On copies of a test graph (Claude Code 2.1.316): one idea, then one relationship, judged alone by their ids. On six test
  graphs, the name of every concept still finds that concept.
## 0.42.2 — 2027-01-02

Merging two concepts can cost a verified claim. Burgess now tells you which one, and asks before doing it.

### Fixed

- **The question about repeated concepts shows what each merge would lose.** When one of the two concepts has a claim
  verified and the other has the same claim rejected, the merge leaves it rejected. And a verified claim that relates the
  two is deleted. Until now that happened without a word.
- **A merge that would lose a verified claim stops and asks.** It can happen even when the list showed no loss, because of
  another merge you asked for at the same time.
- **The claim left rejected gets another look.** The next `/burgess:kg-ground` judges it again with the passage of the
  verified one. The same goes for a claim nobody had judged yet, when the merge joins it to a rejected one.
- **The search for repeated concepts no longer offers a concept and its correction as one,** when the correction came from
  `/burgess:kg-ground` and merging them would undo it.

### What to do with a graph you already have

- Nothing. Burgess does not review the merges you have already made.

### Checked

- On two copies of a test graph (Claude Code 2.1.316). In one, 17 of 18 merges were made, and the one that lost a verified
  claim stopped and asked. In the other, the list showed the loss before asking. Of the two claims left rejected, the next
  `/burgess:kg-ground` verified one again and rejected the other.
## 0.42.1 — 2027-01-02

An idea rejected before and then found in a source is no longer left waiting for its second check.

### Fixed

- **`/burgess:kg-ground` gives such an idea its second grounder, in the same pass.** When a grounder finds the support of an
  idea only after searching with words of its own, a second one has to confirm it. For an idea that had been rejected, that
  second check was never launched: the idea stayed rejected, and the report did not say that anything was waiting.
  - You could only get it by naming the idea with `--reexamine`.
- **The second grounder is told how to say no.** For a rejected idea or relation it was told to leave it unverified, which
  Burgess refuses. Now it rejects it again, and that settles it.
- **`--reexamine` no longer lists twice a verified idea whose refutation waits for a second grounder.**

### What to do with a graph you already have

- Nothing. If an idea of yours was left waiting, the next `/burgess:kg-ground` picks it up.

### Checked

- On two copies of the graph where it was found (Claude Code 2.1.316): with a good passage, the second grounder confirmed
  the idea. With one that fell short, it rejected it again.

## 0.42.0 — 2027-01-02

Burgess now reads the text before a file's first heading. Until now it skipped it without telling you.

### Fixed

- **`/burgess:kg-build` reads that text when it says something:** the introduction of an article, or the conclusion a
  report opens with. A file that opens with only a title, a date and a byline gives nothing to read, as before.
  - In a test with an encyclopedia article, its whole introduction was skipped (4,761 characters), and the build said
    there was nothing left to read.
- **`/burgess:kg-ground` sees it too.** In the same test, an idea the introduction states was rejected, because whoever
  checked it was never shown that text.
- **`/burgess:kg-perturb` reads it in the second document,** and the coverage `kg_status` gives no longer counts a title and
  a byline as a section still to read.

### What to do with a graph you already have

- **Run `/burgess:kg-build`.** It offers each of those texts once, as «(text before the first heading)». The sections you
  already built are not read again.
- **An idea rejected before this version stays rejected.** If the text before the first heading states it, ask for it again
  with `/burgess:kg-ground --reexamine <id>`.

### Checked

- On copies of four real projects: the next build offers four such texts in one, two in another and none in the other two.
  Reading them changed no verdict.
- On a copy of the test project (Claude Code 2.1.316): each of two builds wrote 10 claims from the introduction, and the
  rejected idea was verified with a passage of it.

## 0.41.2 — 2027-01-01

When you ask for repeated concepts, the question now warns you that a merge cannot be undone.

### Fixed

- **The warning comes before the question,** with the only way back: a copy of the project's whole folder, made before you
  merge. You also get the exact reply to type.
  - In 0.41.0 and 0.41.1, most reviews of a whole graph asked which pairs to merge and did not say it: four of the five we
    looked at. The report of a `/burgess:kg-build` was already told to say it.

### Checked

- Four reviews on copies of a real graph, three in Spanish and one in English (Claude Code 2.1.316): all four gave the
  warning before the question, and merged nothing.

## 0.41.1 — 2027-01-01

A `/burgess:kg-build` with nothing new to read now tells you how to look for repeated concepts in the whole graph.

### Fixed

- **The report gives you the sentence to type:** «Busca conceptos repetidos en el grafo de Burgess de este proyecto».
  - A build compares only the concepts it has just written. If your graph was built before 0.41.0 and your notes have not
    changed, it compares none.
  - In 0.41.0 the report said that, but not how to ask for the whole graph. Only the manual did.

### Checked

- On copies of a real graph with nothing new to read (Claude Code 2.1.316): three builds, in Spanish and in English, gave
  the sentence and launched no review. Typed in the same session, it reviewed 359 concepts, offered two pairs, and
  merged nothing.

## 0.41.0 — 2027-01-01

`/burgess:kg-build` now looks for concepts that are in the graph twice, under two names, and asks you which to merge.

### Added

- **A build ends by showing the concepts that may be one.** «Overfitting» and «Sobreajuste», or «RL» and «Aprendizaje por
  refuerzo». The pairs are numbered, with the name that would stay and why, and you answer «Fusiona 1 y 3» or «Ninguna».
  - Until now you had to ask for this review yourself, with a long message. A build compared only names that are nearly the
    same words.
  - When the two have different types, the question shows the one it proposes, so the same answer accepts it.
  - A pair you leave apart is not offered again by a later build.
  - It happens only when the build wrote a new concept. `/burgess:kg-build --leads` does it too.
- **One short sentence reviews the whole graph:** «Busca conceptos repetidos en el grafo de Burgess de este proyecto». Use it
  once for the concepts you already had.

### Not changed

- **Nothing merges until you say so.** The reader can be wrong, and a merge has no undo: read each pair first.

### Good to know

- **It does not find every pair.** In a test against two blind judges it offered 75 pairs: both agreed with
  66, and at least one with 74. It found about six of every ten.
- **A build costs a little more:** between 0.05 and 0.40 dollars at list price, depending on the size of the graph, and up
  to a minute and a half.

### Checked

- On copies of a real graph, mostly in Spanish (Claude Code 2.1.316). Two builds of an English note offered the four
  concepts it repeats. A build of a note with look-alikes offered only the one real pair, and a build with nothing
  repeated said so and asked nothing.
- «Fusiona 1, 3 y 5» merged those three pairs and left the other two.

## 0.40.0 — 2027-01-01

When you say that two concepts are one, Burgess now remembers it. «RL» and «aprendizaje por refuerzo» become one
concept that answers to both names.

### Added

- **Two concepts of different types can be merged, if you say which type stays.** «Fusiona RL con aprendizaje por refuerzo
  y deja el tipo operation». If you do not say it, nothing is merged and you are asked.
  - Until now such a merge was refused, and nothing could change a concept's type. Of 70 pairs of concepts that two
    readers called one and the same in seven test graphs, 24 were like that.
- **The concept that stays remembers the other name.** Its note in `canon/` lists it under `also_called`.
  - A build whose section writes the other name uses that concept. Until now it could create it again under the old name.
  - A question asked with either name finds it, in `/burgess:kg-query` and in a plain question.
  - You can add a name to the list by hand, for example its name in another language, or take one out.
- **The manual says how to find these pairs.** [One concept under two names](docs/COMMANDS.md#one-concept-under-two-names)
  has the sentence to type, what it costs and how to answer.

### Fixed

- **A concept with a very short name can be found.** One called «RL», «o1» or «k-NN» was never shown to a build, nor found
  by a question that used only that name. Now it is, where the text writes the name in the same capitals.

### Not changed

- **Burgess still does not look for these pairs by itself.** Notes in two languages give two concepts until you ask for the
  review and say which to merge. The automatic rules we tried were wrong in most of the pairs they offered.
- **Merges you made before this version did not keep the other name.** Add it to `also_called` by hand where you want it.

### Upgrading

- The graph's index is rebuilt once, by itself, the first time you use the project. Your notes and your `canon/` files do
  not change.
- A session opened before the update keeps the old version, which drops the other names of a concept it writes to. So open
  a new one.

### Checked

- On copies of a real graph (Claude Code 2.1.316), two builds of a new note used the joined concept where it says «RL», and
  the one with its name in Spanish where the note says «Gradient descent». Version 0.39.0 created both again.
- The grounders accepted the six claims taken from those sentences, and a question about «RL» was answered from the joined
  concept.
- Asked to merge «RL» and «aprendizaje por refuerzo», Claude asked first which type stays.

## 0.39.0 — 2027-01-01

Burgess can now say where an idea came from. «El control óptimo es la raíz directa del aprendizaje por refuerzo»
becomes `aprendizaje-por-refuerzo descends_from control-optimo`.

### Added

- **`descends_from`, the pack's fourteenth relation.** It goes from the later idea, technique or system to the earlier
  one it came out of: its root, its precursor, its inspiration, or what it inherited.
  - Until now there was no relation for an origin. On a history of machine learning, a build filed some origins as
    `enables` («makes possible») and left the others out. One sentence gave four such claims, which the grounders judged
    three to one and then, looking again, rejected. So the graph could not say where reinforcement learning comes from,
    though the note says it.
- **The table that the extractor, the grounder and the annotator share says what states an origin.** None of these does:
  - what makes something possible, or is its basis («X es la base de Y»), which stays `enables`;
  - who proposed it, when or in which paper;
  - that one thing came after another, or replaced it;
  - the source a figure was taken from, and a kind or a case of something.
- **The grounder corrects an origin filed wrongly.** It rejects an origin filed as `enables`, or written backwards, and
  notes the right claim, which `/burgess:kg-build --leads` writes.

### Not changed

- **Claims already grounded stay as they are.** An origin that an earlier build filed as `enables` keeps its verdict
  until you ask for it to be judged again: `/burgess:kg-ground --rejudge <id>`.

### Upgrading

- **To get the origins of a note you already built, read it again:** `/burgess:kg-build --again <file>`, then
  `/burgess:kg-ground`. A plain build does not go back to sections that already have claims.
- **The next `/burgess:kg-build` reads again every section recorded with no claims,** as with any new relation, because
  it may hold an origin. On copies of the field's graphs that is 28 sections of 269 in the largest one, 21 of 50 in
  another, and 1 or none in four more. A build launches its whole plan without asking, so name a file to read only that
  one.
- A session opened before the update keeps the old version, so open a new one.

### Checked

- One note of real paragraphs on origins, with traps among them, read by both versions (Claude Code 2.1.316). 0.38.34
  wrote 1 origin, as `enables`. This version wrote 24, 22 and 20 in three builds, all in the right direction.
  - In the first two, two or three were wrong in another way: a basis, or the authors of an idea as its origin. With the
    rule made clearer, the third had none.
- The grounders judged the first build with eight wrong claims added. They accepted its 21 good origins and rejected the
  other 11, each for the right reason.
- On a copy of the graph where this was found, `--again` wrote 18 origins and 17 were grounded, the four of that sentence
  among them. Asked where reinforcement learning comes from, `/burgess:kg-query` now answers, quoting the note.

## 0.38.34 — 2026-12-31

Burgess tells you when it undoes a verdict that was changed outside `/burgess:kg-ground`, and asks about merging two
nodes in the language of its report.

### Fixed

- **A verdict you changed by hand is no longer put back in silence.**
  - Only `/burgess:kg-ground` sets a verdict, so Burgess undoes, when a session opens, one that was written in the files
    of `canon/`. Until now the only trace was a line in the plugin's log.
  - Now the next Burgess command you run shows one line, once: the claims, what their files said and what they say now,
    and how to have them judged again.
  - It also covers a graph copied without its record of verdicts, `.kg-ground-audit.jsonl`, which git ignores. Such a
    copy loses all its verdicts when a session opens, and the line says what to copy to get them back.
- **The question about merging two nodes is in the language of the report.** `/burgess:kg-ground` used to end a report
  written in Spanish with `Merge A and B? [y/N]`. Now it names the two nodes, says what merging does and gives the reply
  to type. The two still stay separate unless you say to merge them.

### Added

- The manual says what happens to a verdict changed by hand, and which file to copy with a graph.

### Upgrading

- Nothing to do. Open a new session after the update. The line is in English, like the one that says what a build is
  building.

### Checked

- Four sessions on copies of a real graph (Claude Code 2.1.316), with two verdicts changed by hand first. On 0.38.33 a
  query and a grounding pass said nothing of them; now both show the line, once, at their first Burgess call.
- The same two grounding passes found the same pair of twin nodes. The old one asked `Merge … and …? [y/N]`; the new one
  asked in Spanish, and answering «Fusiónalos» merged them with every claim and verdict kept.
- The hook on Windows too, in a folder with spaces and accents, and with six calls ending at once.

## 0.38.33 — 2026-12-31

When you tell a project where its notes are, `/burgess:kg-sources` no longer says that the next build will read them
all.

### Fixed

- **The answer to `policy notes_path=…` says what the next build reads.**
  - After a project's folder was moved, the command said that the next `/burgess:kg-build` would read its 13 notes,
    939,000 characters, and advised a narrower path to avoid it. The graph already held every section, so there was
    nothing to read.
  - Now it says that a build reads only what the graph was not built from yet, and that the build tells how much that is.
  - It no longer advises a narrower path. The claims written from a note you leave out would lose their file.
- **A note that a build will take is no longer told as one the graph already holds.** The command took one for the other,
  also for notes nobody had read yet.

### Added

- The manual says what to do when you move or rename a project's folder.

### Upgrading

- Nothing to do. A session opened before the update keeps the old text, so open a new one.

### Checked

- The same command on copies of the moved project (Claude Code 2.1.316). With the old text, three of three answers said
  that the next build would read these notes. With the new one, five of five said that it reads only what is left.
- On a new project with two notes nobody had read, none of four answers said that the graph held them.

### Tests

- `tests/test_fix_moved_notes_policy_text.py` (4 tests). On 0.38.32, the one on the texts fails; the other 3 pin what the
  engine does and does not change.

## 0.38.32 — 2026-12-31

Five fixes from an end-to-end test of every command. When you rewrite a sentence of your notes, its claim follows it,
and when your notes come to state a claim that was rejected, Burgess judges it again without being asked.

### Fixed

- **A sentence written in other words keeps its claim.**
  - The build read the new sentence without knowing the graph held its claim, so it could write the claim a second time
    under other names.
  - Now it sees the claims whose sentence is gone from the file, and writes the same claim with the new sentence.
- **A rejected claim your notes now state is judged again.**
  - A build does not change verdicts, so when it found a rejected claim stated in a new sentence it left it rejected
    and did not tell you. The claim stayed so unless you named it with `--rejudge`.
  - Now the build's report names the claim, and the next `/burgess:kg-ground` judges it on that sentence. Each new
    sentence brings a claim back once. The same holds for an obsolete claim.
- **Every claim says which note it came from.**
  - Some were written without it. Once their sentence changed they stayed verified on text that was gone, and the
    report asked you to restore a file that was not missing.
  - Now Burgess records the note itself. For a claim written before that, the report gives its id and what to add.
- **Crossing two readings no longer deletes the second one.** When the session was interrupted between the two halves of
  `/burgess:kg-perturb`, the second half deleted the reading it had come for. Now it uses it, and says when it was
  written.
- **The text on pinned ideas is right.** `/burgess:kg-diverge` and the manual said that an idea in the graph comes back
  in every `/burgess:kg-ground` pass. Since 0.20.1 it is judged once, and waits until a source that bears on it arrives.

### Limits

- A sentence that several of your notes repeat word for word does not say which one its claim came from. When the
  extractor does not say it either, the claim still names no note.
- If the session is interrupted while the second reading is being written, that reading starts again from the beginning.
- The build tells you of a rejected claim only when an extractor reads the new sentence as that claim.

### Upgrading

- Nothing to do. A session opened before the update keeps the old engine, so open a new one.
- A claim that an earlier version wrote twice stays twice: ask Claude to merge the two nodes.

### Checked

- A real `/burgess:kg-build` and `/burgess:kg-ground` on a copy of the test's graph (Claude Code 2.1.316), with two
  sentences rewritten in other words and a new one that states a rejected claim.
  - The build wrote no node and no second claim. It sent the four claims of the two sentences with the new words, and
    its report said that the five would be judged again.
  - The pass moved the four claims to the new sentences, and grounded the rejected one on the new passage.
- The deletion of the second reading was reproduced, and is checked, in the engine and not in a live session.

### Tests

- `tests/test_fix_e2e_five_defects.py` (31 tests). On 0.38.31, 20 fail; the 11 that pass pin what does not change.
- The length of a tool's description is now checked as it is before Python 3.13, which is its longest form, whatever
  Python runs the test.

## 0.38.31 — 2026-12-30

The report of `/burgess:kg-sources find` now tells you which candidates you have to save from your browser, when an
article has more authors than the ones it names, and nothing of a search budget that has been renewed.

### Fixed

- **A candidate whose page Burgess cannot read says so.**
  - In a search of 2026-12-30 a searcher read an article's copy on arXiv and called the article readable. The journal
    refuses Burgess its page, so registering that candidate would have failed.
  - Burgess now asks for a try of each candidate's own page before it is proposed. A candidate an earlier search
    proposed also says when its page could not be read: in that project it was the case of 11 of its 33 proposals.
- **An article with more authors than the three the catalogue names carries «et al.».** One with nine was shown with
  three, as if they were all.
- **The search budget shown is no longer an old one.** The report gave the last figure of the day, though OpenAlex had
  renewed the budget since. Now it gives it only while it holds.

### Limits

- A page that opened once can be refused later, and the other way round. The report says what happened the last time
  Burgess tried it.

### Upgrading

- Nothing to do. A session opened before the update keeps the old engine, so open a new one.

### Checked

- Two searches on copies of that project (Claude Code 2.1.316). The reports named the three candidates of earlier
  searches whose page cannot be read, and the other ones not.
- The case that had failed, given again to a searcher: it tried the journal's page after the copy, returned the article
  as one to save from the browser, and with its four authors counted.
- The question about a page nobody tried did not come up in these runs. Only the tests cover it.

### Tests

- `tests/test_fix_find_report_facts.py` (10 tests). On 0.38.30, 6 fail; the 4 that pass pin what does not change.

## 0.38.30 — 2026-12-30

`/burgess:kg-sources find` no longer offers you as new a source you already have, and it looks at every open copy of an
article before it says it cannot be read.

### Fixed

- **A source you already have is recognised by its title too.**
  - A page saved from the browser may keep neither its DOI nor its address, and Burgess compared only those. In the
    search of 2026-12-30 it proposed as new an article the project was built from.
  - Now each result says when you have that work as a source, under which name and at what level. A searcher proposes
    it again only when its version adds something: a level your project accepts, or the whole text where your copy has
    little more than the abstract. The report then says so.
- **Every open copy of an article is looked at, not only the first.**
  - The catalogue lists the copies of each article, and Burgess passed on one: often the publisher's own page, which it
    cannot always read. In that same search it said there was no open copy of an article that had three, one of them
    whole on arXiv under another title.
  - A searcher now gets up to four, and gets them again when a page cannot be read. If no search has met the article
    yet, Burgess asks the catalogue for it by its DOI, which takes nothing from the daily search limit. When none
    can be read, the report gives you their addresses, since one may open in your browser.

### Limits

- The title has to be the same, though a site's name after it does not matter. An article registered under a title you
  changed is not recognised by it.
- A preprint found this way tells what the article says. It does not take the article's level: to verify a claim you
  still register the published version.
- The copies are the ones OpenAlex lists. An article whose address does not show its DOI gets them only once a search
  finds it.

### Upgrading

- Nothing to do. A session opened before the update keeps the old engine, so open a new one.

### Checked

- The two searches that had failed, run again on copies of that project as it was before them (Claude Code 2.1.316).
  - One result was the article the project already has. The searcher was told, and did not propose it.
  - The other article's page could not be read. The engine answered with its three other open copies, the searcher read
    the one on arXiv, and the report gave the addresses of the other two.
- OpenAlex says what each request takes from the daily limit: asking for one article took 0.

### Tests

- `tests/test_fix_find_registered_and_copies.py` (17 tests). On 0.38.29, 15 fail; the two that pass pin what does not
  change.

## 0.38.29 — 2026-12-30

When the checker of a claim asks for more passages, it can now read the answer. With a long source registered, the
answer could be too long to be shown, and the claim stayed without a verdict.

### Fixed

- **A claim no longer stays unjudged because the engine's answer was too long.**
  - While it judges a claim, a grounder can ask once for more passages of your sources with its own words. The engine
    sent them together with everything it had already shown. With a long source, that passed the 50,000 characters
    Claude Code shows of an answer. It saved the rest to a file, which a grounder cannot open.
  - In the field, the claim that waited for a 100,000-character article got an answer of 59,021 characters, and
    `/burgess:kg-ground` gave it no verdict. Running it again would have ended the same way.
  - The answer now brings the claim and the passages asked for, and nothing the grounder has read already. For that
    claim it is 22,084 characters.
- **A claim with several long sources is shown whole too.** Its first answer could also pass that limit, though none had
  in the two field projects (42,105 characters at most). The engine now tells Claude Code to show up to 100,000.

### Upgrading

- Run `/burgess:kg-ground` again: a claim left without a verdict this way is still in the queue. A session opened before
  the update keeps the old engine, so open a new one.

### Checked

- On copies of the two field projects, for each of the 131 items that wait for a source or had one found for them: with
  a request, 4 answers passed 50,000 characters before, and now the longest is 23,977.
- Claude Code 2.1.316 and 2.1.358 showed an answer of 65,802 characters whole from a tool that asks for it, and saved
  the same answer to a file from one that does not.
- `/burgess:kg-ground` twice on copies of that project. Both judged the claim. One grounder asked, read the answer whole
  and quoted its two closest passages. Both found that the article does not state the claim, and it waits as before,
  now with the reason on record.

### Tests

- `tests/test_fix_requested_context_fits.py` (9 tests). On 0.38.28, 6 fail; the 3 that pass pin what does not change:
  the first answer, the refusals and the hold for a second grounder.

## 0.38.28 — 2026-12-30

`/burgess:kg-sources find` now tells the work your claim waits for from works that are only close to it, and tells you
what earlier searches already found.

### Fixed

- **A similar study is no longer offered as support for a claim about another study.**
  - Some claims wait for one particular work: your text only told what that work found. Another study, however similar,
    does not state it, so registering it leaves the claim waiting.
  - In the search of 2026-12-30, Burgess advised registering two other experiments for a claim about one experiment's
    figure. Now those works are shown as «related». When a searcher still calls one «support», the engine asks it to
    read the passage again.
  - Burgess recommends registering only what can verify a claim: the work it waits for, or a source that states the
    claim itself. When there is none, it says so and recommends «Ninguno».
- **A search remembers what the earlier ones found.**
  - For each claim, the report says which work it waits for and what is known of it, for instance that it is only a
    preprint. That was in the project's search log, and Burgess did not read it again.
  - Works proposed before are listed with their date, and you can still pick one. A work proposed twice comes once. One
    that is a source already says so.
  - The search starts from there: it looks for what may have changed, such as a reviewed version of a preprint.
- **A page is no longer said to lack what it was only not shown to have.**
  - A searcher reads a few paragraphs of each page, those that share the most words with your claim. The one word that
    matters can sit elsewhere, and the report could say that a study has nothing about it.
  - The engine now adds up to three short paragraphs for the words searched for that the first ones do not show.

### Limits

- Whether a passage states a claim is the searcher's reading. The engine asks about it and changes nothing;
  `/burgess:kg-ground` still judges every source you register.
- Searches made before the update keep the stance they were logged with. The report does not recommend them for that.

### Upgrading

- Nothing to do: the searches already logged are read the new way. A session opened before the update keeps the old
  engine, so open a new one.

### Checked

- On copies of the project with the four claims of that search. The report named the work each claim waits for and what
  is known of it, listed the 15 works proposed before, and offered only the one that is a cited work.
- On the claim that cites BEACon-TD, three times more, with a change after each of the first two. Their reports said
  that the study's open copy had nothing on the claim, or nothing in the passages read. It does have one sentence
  close to it: the last run quotes it, says why it is not enough and recommends «Ninguno».
- The engine's question to a searcher who calls a similar work «support» was tried in the tests alone: in these runs
  none did.

### Tests

- `tests/test_fix_find_knows_the_cited_work.py` (22 tests). On 0.38.27, 20 fail; the 2 that pass pin what does not
  change, such as a claim that waits for no particular work, which is asked nothing.

## 0.38.27 — 2026-12-30

Burgess now knows which source a claim rests on when that claim waited for the work it cites, so it warns you if you
mark that work retracted.

### Fixed

- **A claim that waited for a cited work rests on that work alone.**
  - Some claims come from a sentence that only tells what another work found. Such a sentence supports nothing, so the
    claim waits until you register that work, and is then grounded on the work's own words.
  - Burgess kept counting the first sentence as support too, and any passage of a grounding withdrawn before. So
    `/burgess:kg-sources list` counted the claim under the text that only reports the finding. If you marked the work
    itself retracted, no claim was named as left without usable support.
  - Now only what was cited after the claim began to wait counts. The first sentence stays in the graph, as the place
    the claim was extracted from.
- **The level that protects such a claim is that of the work.** A source of a lower level cannot refute a claim. The
  level compared was that of the text reporting the finding when it was the better one.

### Limits

- Burgess knows that a claim waited from its own record in the project (`.kg-unsupported-pins.jsonl`), which is not
  kept in git. In a copy of the project without that file, or once a node of the claim is renamed or the claim's
  sentence has moved, such a claim is read as before.

### Upgrading

- Nothing to do: claims grounded before the update are read the new way too, and no verdict changes. A session opened
  before the update keeps the old engine, so open a new one.

### Checked

- On copies of five projects. In the one with registered papers, 4 of the 95 grounded edges had been counted under the
  wrong text: those that rest on the studies of Pearce et al., Sun et al., BaxBench and «Lost in the Middle». With
  the four studies marked retracted, Burgess named none of them before, and names the four now. In the other projects
  nothing changes.

### Tests

- `tests/test_fix_support_of_a_reported_claim.py` (22 tests). On 0.38.26, 16 fail; the 6 that pass pin what does not
  change, such as a claim that never waited, which keeps both supports.

## 0.38.26 — 2026-12-29

A page you save from IEEE Xplore now gives Burgess the article's abstract.

### Fixed

- **A page saved from IEEE Xplore is read as its abstract, not as the site's menu.**
  - That site sends a page with a menu, and a script writes the article into it afterwards. So a page saved as «HTML
    only» does not hold the article. When you added the page of Pearce et al.'s study on 2026-12-29, the preview held
    765 characters of menu, and no DOI, authors or date.
  - The file does hold the site's own record of the article. Burgess now takes from it the title, the abstract, the
    DOI, the authors, the date and the conference or journal, and leaves the menu out.
  - The DOI also links the page to the claim that `/burgess:kg-sources find` found it for.
  - The preview says that it is the abstract alone: such a source can verify what the abstract states, and nothing
    that only the article's body says.
  - A page saved with the article in it keeps all of its text.
- **A bot check with no text is called what it is.**
  - IEEE Xplore answered Burgess with one for each of the seven articles tried. Burgess said that the page had no text
    and advised you to copy it by hand into a file.
  - Now it says that the site sent a bot check, and advises you to save the page from your browser.

### Limits

- The abstract is read from IEEE Xplore's pages only. Other sites have no such record, or keep it in another way, and
  the short description that most pages carry is often an advert, so Burgess does not take it for the page's text.
- It was tried on the one page that you saved, a conference paper. For journals and magazines the tests use made-up
  pages of the same shape. If a page has another shape, Burgess reads it as before.

### Upgrading

- A session opened before the update keeps the old engine, so open a new one.

### Checked live

- On a copy of your project, adding the page you had saved registered its abstract, linked it to the claim about Pearce
  et al.'s study and said that the article itself was not in it. The next `/burgess:kg-ground` verified that claim on
  the study's own sentence: «Of these, we found approximately 40% to be vulnerable.»

### Tests

- `tests/test_fix_ieee_page_abstract.py` (37 tests). On 0.38.25, 23 fail; the 14 that pass pin what does not change,
  such as a page whose own tags declare its DOI or a page with no such record.

## 0.38.25 — 2026-12-29

A source you register for a claim now reaches the grounder that judges that claim.

### Fixed

- **A page saved from your browser is matched to the claim it was found for.**
  - Burgess matches a registered page to the claims that `/burgess:kg-sources find` found it for, by its address, its
    DOI or its title. It read the DOI from one tag only, `citation_doi`, and compared titles letter for letter.
  - ACM's library declares the DOI in other tags, adds the journal's name to the title and uses a curly apostrophe.
    So the page of «Don't Complete It!» that you registered on 2026-12-29 was matched to nothing.
  - Now the DOI is read from the tags that publishers use, and a title matches in spite of its case, its quotes and
    dashes, or a site's name after it. The preview shows the DOI it read.
- **The grounder of a claim that comes back is shown the new source, and why the claim had been waiting.**
  - A source also brings a claim back when a paragraph shares enough words with it. Until now the grounder of such a
    claim was not shown that source, so it judged the claim again on what had been read before.
  - In your run four claims came back for that page, and no grounder saw a line of it. Three went back to waiting for
    the reason they already had. The fourth, about Pearce et al.'s security study, was verified on a passage that
    three earlier passes had left aside, because it only reports what another work found.
  - Now the grounder gets the new sources, the sections that bear on the claim, and the reason that the last grounder
    gave. To verify a claim on a passage read before, it has to say why that reason does not hold.
  - When the source is a note of yours that you have edited, what it gets are the paragraphs you added.
- **A source you already have can be linked to a claim.**
  - Adding the same page again was refused, and nothing else could make the link.
  - Now adding it again links it to the claims it was found for, and those come back. Nothing is registered twice, and
    its level stays as it was.
  - You can also name the claim: `/burgess:kg-sources set <source> for=<claim id>`, or `against=` for a source that
    contradicts it.
- **A change to a source that is refused changes nothing.** When `/burgess:kg-sources set` had two values and the
  second one was wrong, the first one stayed in force until the session ended, though it was never saved.

### Upgrading

- A session opened before the update keeps the old engine, so open a new one.
- In the project where you registered the page of «Don't Complete It!», add the same file again with
  `/burgess:kg-sources add`, and then run `/burgess:kg-ground`.
- The claim about Pearce et al.'s study stays verified there until you ask for it to be judged again, with
  `/burgess:kg-ground --rejudge` and its id.

### Checked live

- On two copies of your project as it was before you registered the page, adding it linked it to its claim. The next
  `/burgess:kg-ground` verified that claim on the paper's own abstract, and left the other three waiting for the works
  they cite, Pearce et al.'s among them. Both copies gave the same four results.
- On a copy of your project as it is now, adding the page again linked it, and the next run verified the claim.

### Tests

- `tests/test_fix_new_source_reaches_its_claim.py` (56 tests). On 0.38.24, 50 fail; the 6 that pass pin what does not
  change, such as a page that declares `citation_doi` or a page of another work.

## 0.38.24 — 2026-12-28

When `/burgess:kg-sources find` reads a candidate page, it no longer loses the sentence that matters in a long
paragraph.

### Fixed

- **A page read for `find` shows a long paragraph's matched words, and says when it leaves text out.**
  - The engine shows a searcher the paragraphs of a page that share the most words with your claim. Of a paragraph
    written as one line it showed the first 900 characters and nothing said that there was more, while the list of
    matched words covered the whole line. A paper's abstract is such a line, usually of 1,000 to 1,900 characters,
    and its results come last.
  - In your run of 2026-12-28 the abstract of «Don't Complete It!» names its early-rejection mechanism after that
    point. The searcher proposed the paper as merely related to the claim about that mechanism, and the report told
    you that the page was cut short. It was not. The quote from the METR study ended at «by 1», the first digit of
    its 19 %.
  - Of the 20 pages your searches had read, 15 were cut this way, and in 8 a matched word was in the part left out.
  - Now up to 2,000 characters of a line are shown. A longer one shows the whole sentences that hold the most of
    those words, says how much it leaves out on each side, and names the words that are only there, so the searcher
    can ask for that part. On those 20 pages no matched word is left out, and 19 are shown uncut. Each read is about
    500 characters longer.
  - No verdict was given on a cut paragraph: `/burgess:kg-ground` reads the registered copy with its own, larger
    limit. What this could do was make you pass over a good source.

### Upgrading

- Nothing to do. A session opened before the update keeps the old engine, so open a new one.
- The first session after the update rebuilds the engine's environment once: the minimum versions of two
  dependencies went up since 0.38.23 (`truststore`, and `anthropic`, which only the optional `backend` extra uses).

### Tests

- `tests/test_fix_probe_passage_cut.py` (28 tests). On 0.38.23, 24 fail; the 4 that pass pin the order of the
  passages, which does not change, and paragraphs whose words came early enough.

## 0.38.23 — 2026-12-23

A write that waits its turn behind other writes keeps its place in the queue while the queue is moving.

### Fixed

- **The lease queue's stall valve no longer fires on a queue that is moving.**
  - Burgess lets one write into a project at a time. A write that finds another one in progress takes a ticket and
    waits its turn. If its place in that queue does not improve for 4 seconds, it stops trusting the queue and keeps
    trying on its own, out of turn. That valve is what keeps a stuck queue from failing a write.
  - A writer's first look at the queue can miss tickets taken just before its own that are still being written, so it
    sees a better place than the real one. Until now the moves up that followed never beat that first place, and the
    valve fired on a queue that was moving. In 300 busy test waves on your Windows machine (2026-12-11) all 8 writes
    that left the queue did so for this reason.
  - Now a ticket ahead that appears within those 4 seconds of the first look resets the count from the place seen
    then. A stuck queue still sends a write out of turn as before, and no write was ever lost to this: it cost the
    order of the writes and some waiting.

### Upgrading

- Nothing to do. A session opened before the update keeps the old engine, so open a new one.

### Tests

- `tests/test_fix_queue_stall_valve.py` (7 tests), which replay the queue step by step on a simulated clock. On
  0.38.22, 4 fail; the 3 that pass pin a stuck queue, a ticket that lands after the 4 seconds, and a moving queue
  with no late ticket.

## 0.38.22 — 2026-12-23

`/burgess:kg-generate all` no longer fills its periphery ideas from the start of the alphabet.

### Fixed

- **The periphery mechanism ranks equal scores by specificity, proposes a pair once and spreads its slots.**
  - `periphery` proposes a link from each of the graph's least connected nodes to a node that shares a neighbour
    with it. In a graph like yours those nodes have one neighbour each, so every candidate gets the same score, and
    the tie went to the node's id. On your first test project's graph (1,295 nodes) all 415 candidates scored the
    same, and the ten shown were the first ten ids, from `a-nesi` to `alpha-beta-crown`.
  - Two such nodes that picked each other were proposed twice, once each way. The duplicate was then dropped, so
    fewer than the ten asked for could be shown: 94 of the 321 pairs there came both ways.
  - Now equal scores go to the more specific pair, the rule that already picks each node's partner. A pair is
    proposed once, and no node takes more than two of the slots, as in `bridge` and `seed`. There the ten shown
    come from 9 different communities of the graph.
- The other mechanisms and the default set are unchanged: `periphery` runs only with `all` or by name.

### Upgrading

- Nothing to do. A session opened before the update keeps the old engine, so open a new one.

### Tests

- `tests/test_fix_periphery_ties.py` (9 tests). On 0.38.21, 7 fail; the 2 that pass pin that every candidate ties
  and that one graph gives one slate.

## 0.38.21 — 2026-12-23

An extractor reading a long section of a large graph now sees the systems and methods the section names by a proper
name, even when the list of nodes it already knows is full.

### Fixed

- **A node the section names by a proper name shows past the cap of 60.**
  - Each extractor is shown up to 60 nodes of the graph that its section names, so that it reuses their ids. A node
    named in part, such as `atlantis-aixcc` («ATLANTIS (AIxCC)») in a section that writes only «ATLANTIS», came after
    every node named in full. In your first test project (1,295 nodes) 189 of 269 sections name more than 60, mostly
    through two common words (`coste-por-familia`, `analisis-de-errores`).
  - In the build of 2026-12-09 a section that wrote «ATLANTIS» listed `atlantis-aixcc` 321st of 417. Its extractor
    coined `atlantis`, and you merged it into `atlantis-aixcc`.
  - Now up to 20 more nodes follow the 60: a name of one or two words holding a word that at most five names of the
    graph use, which the section writes with a capital after its first letter (`ATLANTIS`, `SATNet`, `MCTS`) or
    with a symbol (`A*`). In the first test project that adds none to most sections, 2 at the 90th percentile and
    15 at most. `atlantis-aixcc` now shows in every section that names it, and `a-estrella` («A*») in two of the
    three where it was past the cap; the third does not write «A*».
- A word capitalized only at its start, as at the start of a sentence, is no proper name. A concept named in other
  words, or in a longer name, still depends on the 60.

### Upgrading

- Nothing to do. A session opened before the update keeps the old engine, so open a new one.

### Tests

- `tests/test_fix_known_nodes_proper_names.py` (15 tests). 0.38.20 has none of the new names; given them, 10 fail,
  the field case and `kg_section`'s list among them.

## 0.38.20 — 2026-12-23

A section that was built whole and is now planned at its `###` subsections no longer offers its pieces again as
changed because of a line written right under a heading.

### Fixed

- **A line right under a heading is its own unit of text.**
  - Burgess remembers the text each extraction read, paragraph by paragraph, list item by list item, and offers a
    section again only when it holds text no extraction read. A heading followed by a line with no blank line
    between, as in «### c1b · Una idea» then «*Ronda 1*», was remembered as one piece of text with that line.
  - Since 0.36.0 and 0.37.0 a long section, or one with many `###` subsections, is planned at those subsections. A
    section built whole before it grew past those limits keeps its record. Each subsection's own heading is its
    title, not its text, so the line under the heading looked new, and every such subsection was offered once as
    changed.
  - Now a heading is a unit of its own, outside code blocks, where a `#` line is a comment. In your test projects
    this changes nothing: every heading there is followed by a blank line, a list or a table (1,762 sections
    measured). Two of your notes outside them write a line right under each `###`, and would have met it.
- A record written before this version still joins such a heading to its line. None of the test projects holds one.

### Upgrading

- Nothing to do. A session opened before the update keeps the old engine, so open a new one.

### Tests

- `tests/test_fix_heading_own_unit.py` (9 tests). On 0.38.19, 4 fail, among them the plan's own case. The other 5
  pin what must not change: a heading followed by a blank line, a list or a table, a `#` comment in a code block,
  and a `#word` line.

## 0.38.19 — 2026-12-23

A page that a browser on the same machine opens without complaint is no longer refused for its certificate.

### Fixed

- **Fetched sources are checked by the operating system's own certificate verifier.**
  - `/burgess:kg-sources` and its scouts fetch pages through the engine. Until now Python checked each site's
    certificate against a snapshot of the system's certificates. Windows installs many root and intermediate
    certificates only when its own verifier first meets a site that needs them, so Python could refuse a site that
    nothing on the machine had visited yet.
  - In the end-to-end run of 2026-11-25 on Windows, two law.cornell.edu pages failed with «unable to get local issuer
    certificate», and the same fetch worked minutes later.
  - Now the engine asks the system's verifier through `truststore`: Windows' own on Windows, macOS' on macOS, the
    system store on Linux. The chain and the host name are checked as before; only who checks them changes. Where
    `truststore` cannot be loaded, the engine falls back to Python's own check, as before.
  - Checked on Windows with the plugin's own Python: `truststore` loads and verifies under Smart App Control. The
    2026-11-25 failure does not reproduce any more, because Windows has had that certificate since.

### Upgrading

- `truststore` is now a declared dependency. It was already in every Burgess venv through the MCP library, so
  nothing new is downloaded, but `pyproject.toml` changed: the engine's venv is rebuilt once, in the first session
  after the update, which takes a little longer to connect.
- A session opened before the update keeps the old instructions, so open a new one.

### Tests

- `tests/test_fix_fetch_system_verifier.py` (6 tests). On 0.38.18 all 6 fail: there the opener was given no
  context at all, so even the fallback's tests find none.

## 0.38.18 — 2026-12-23

When you register a source found for some items, the answer now says why any of those items does not come back to be
judged on it.

### Fixed

- **An item a source was found for that does not come back is named, with the reason.**
  - `/burgess:kg-sources` registers a source with the items it was found for: the ones you name and the ones the
    search log shows a scout found it for. Its report lists the waiting items that come back to the next
    `/burgess:kg-ground`. An item of the first list that was not waiting, or still waits, was missing from the
    second, and nothing said why.
  - In the field run of 2026-11-30 the search log matched a page to two items. One had been grounded the night
    before, so it did not come back, and the session told the user that the engine did not say why.
  - Now the answer lists such items in `found_for_not_back`, each with its reason: it already has a verdict (and
    which), it was not waiting for a source, it keeps waiting because the policy does not accept the source's level,
    or the graph no longer holds it. `/burgess:kg-sources` reports them apart, with that reason.

### Upgrading

- Nothing to do. A session opened before the update keeps the old instructions, so open a new one.

### Tests

- `tests/test_fix_found_for_not_back.py` (8 tests). On 0.38.17, 7 fail. The one that passes there checks that
  nothing is added when every item comes back.

## 0.38.17 — 2026-12-23

A rejected item that comes back for a second look because a source gained new text about it is now shown that text.

### Fixed

- **The grounder of a rejected item flagged by new text is shown the paragraphs that flagged it.**
  - When a note or a source gains a paragraph that shares three words with a rejected idea, a rejected node or a
    rejected proposal, `/burgess:kg-ground` sends it to a grounder again. Until now that grounder was shown the three
    sections of the whole file that share the most of the item's words. Old text that shares more of them, which the
    rejection had already judged, could fill those three places, and the new paragraph never reached the grounder.
  - In the field ground of 2026-12-06 the 8 items flagged this way happened to be shown the passage the user had
    rewritten, because it ranked high in its file. In a test note with three old sections that share all four of an
    idea's words, a new paragraph sharing three of them was left out.
  - Now each flag remembers the new paragraphs that raised it, at most six a file, and `kg_ground_item` shows them as
    `reexamine.new_text`, as the file reads now. The grounder judges the item on them first, and on the file's best
    sections around them, which are still shown.
  - A flag raised before this version names no paragraph, and neither does one raised by a file whose new text cannot
    be told from its old; those are shown the sections, as before. A paragraph rewritten again before the ground is
    no longer in its file, and is not shown.

### Upgrading

- Nothing to do. A flag already open keeps working as before until a verdict answers it.
- A session opened before the update keeps the old instructions, so open a new one.

### Tests

- `tests/test_fix_reexamine_new_text.py` (12 tests). On 0.38.16 all 12 fail. One of them reproduces the gap: on
  0.38.16 the item's three sections are the three old ones.

## 0.38.16 — 2026-12-23

Two lines in the adversarial grounder's instructions, the agent `/burgess:kg-ground` sends to attack the graph's hubs.
Each answers something seen in the field. Neither changes what a counter-edge needs or when a claim is marked failed.

### Fixed

- **A search narrowed to files with a space in their names no longer fails.**
  - The adversarial grounder searches your notes with Claude Code's Grep, and often narrows a search to several files
    at once with a brace group, such as `{Field notes*,summary.md}`. Claude Code cuts that pattern at its spaces before
    the search sees it. A brace group naming a file with a space arrives in pieces, and the search fails without
    searching.
  - In one field project, 9 of the adversarial grounder's 264 searches failed this way, in 7 of 29 runs. Every one named
    a file with a space in its name, and all 14 brace groups without a space worked. The agent saw the error and
    searched again each time, so no evidence was lost: one or two calls per run.
  - Now its instructions, and the brief `/burgess:kg-ground` gives it, say to write `?` for each space
    (`{Field?notes*,summary.md}`), which matches any one character.
- **A caveat that reaches its claim only through a mark elsewhere is reported, not written as a counter-edge.**
  - On 2026-12-03 the adversarial grounder wrote a counter-edge on a caveat in a list of what was still unchecked. The
    caveat named the figure it limited only through a mark the notes put on that figure in another section. Its
    grounder rejected it: the passage does not state the attack where it stands, and joining two passages builds a
    claim neither makes. The instructions already said so of a link between two documents, not of one inside a single
    note.
  - Now they say it of both. The adversarial grounder looks for one passage that names the claim and its limit
    together, and if there is none, it reports the link with both passages. The fix is then in the notes: in that
    case the caveat was written next to the figure, and since 0.33.0 a grounder can ground the rejected claim on that
    new passage.

### Upgrading

- The engine's venv is rebuilt once, in the first session after the update, so that session takes a little longer to
  connect. Since 0.38.15 `pyproject.toml` has raised three minimum versions: model2vec to 0.13.0, PyYAML to 6.0.5, and
  anthropic, used only by the backend extra, to 2.22.0. model2vec 0.13.0 gave the same vectors as 0.12.1, bit for bit,
  on 489 texts up to 20,000 characters long, with the same native file under it, so a saved idea project needs nothing.
- A session opened before the update keeps the old instructions, so open a new one.

### Tests

- `tests/test_fix_adversarial_glob_and_passages.py` (7 tests). On 0.38.15, 5 fail. The other two replay the field's
  failure on the examples the instructions give and on globs the field logged, as Claude Code cuts them: they pin the
  reason for the line, which 0.38.15 did not change.

## 0.38.15 — 2026-12-17

A lock that a dead process left behind can no longer stop the whole Burgess server. The idea engine, which serves
`/burgess:kg-diverge`, holds a small lock directory while it reads or writes its saved state. When a process dies
inside, the next one takes the lock over after a minute, and a call that cannot have the lock goes on without it after
10 seconds. But a takeover that something stopped was tried again at once, without end. The server answers one call at a
time, so no tool answered meanwhile, the graph's included. That lasted until the server's own watchdog ended it, after
328 seconds when measured.

Two things could stop a takeover: a directory that an earlier one had set aside and could not delete, and on Windows
another program with the lock directory open. Nobody is known to have met either. The defect was found by reading the
code.

The same lock had two more defects, rarer still. Each could let two sessions into one idea project at the same time,
where the one that saves last undoes what the other saved.

### Fixed

- **A wait for the idea engine's lock always ends.** A takeover that does not work is one more wait, so the call goes on
  without the lock after 10 seconds, as it already did when another process was using it. The line in the server's log
  now says what was in the way.
- **On Windows, an abandoned lock is taken over even while another program has its directory open.** The directory stays
  where it is, and only what is inside it changes hands.
- **A takeover removes only the lock it found abandoned.** When two processes had found the same one, the second could
  remove the lock that the first had just taken.
- **A process that leaves removes only its own lock.** One that stays inside for more than a minute, because the laptop
  was suspended, for example, loses its lock to the next one, as intended. On its way out it removed the next one's.

### Upgrading

- Nothing to do. A session opened before the update keeps the old engine, so open a new one. While both are open, each
  still waits for the other's lock.
- An update from 0.38.12 or earlier also brings what 0.38.13 says about the engine's venv, which is rebuilt once.

### Tests

- `tests/fusion/divergence/test_fix_state_lock.py` (22 tests). On 0.38.14, 18 fail, each at its own assertion, on Linux
  and on Windows. The other four hold the new lock to what the old one already did: an older version's lock is waited
  for, and the age of a lock that was taken over starts again. Their clock is their own, so the endless loop fails them
  instead of hanging the suite.

## 0.38.14 — 2026-12-17

A release of the provision lock no longer leaves its own directory behind when two names come out the same. The
provision lock is the directory `bootstrap.py` holds while it builds the engine's venv. One release can have to set two
directories aside: another provisioner's, moved by mistake and not put back, and then its own. Each name was made of the
process id and the time, and on Windows before Python 3.13 the time moves in steps of up to 15.6 ms, so the two could be
one. The second move then failed, and the release returned with its directory still at the lock path, or where a steal
could bring it back from.

The effect was small. It took a steal, another provisioner and a failed put-back inside one release. The directory then
stayed until the next provisioner with a build to do found that the released one's process had exited, which for
`bootstrap.py` is right after its release, or for 30 minutes if that process id still looked alive. Nobody is known to
have met it: the lock's own tests did on 2026-12-16, on Windows with Python 3.12.

### Fixed

- **Every directory a provisioner sets aside has a name of its own (`dirlock._aside_path`).**
  - Each name now ends in a number that the process never gives twice: `.kg-provision.lock.release-<pid>-<ns>-<n>`. The
    same goes for the directories a steal moves aside (`.stale-*`) and the ones an acquire makes (`.acquire-*`).
  - On Windows the failed move also took 2 s. A name in use gives the same error there as a file somebody has open, so
    the release tried again until its time ran out.
  - What an older version left aside is still found and swept, since both go by how a name starts.

### Upgrading

- Nothing to do. An update from 0.38.12 or earlier also brings what 0.38.13 says about the engine's venv, which is
  rebuilt once.

### Tests

- `tests/test_fix_dirlock_aside_names.py` (3 tests), each failing on 0.38.13 at its assertion with the clock standing
  still: a release that had to leave another provisioner's directory aside still removes its own, from where a steal
  had moved it and from the lock path; and no two names of one process are the same, and the sweep finds them all.
- The clock that `tests/test_fix_dirlock_steal_race.py` gives `dirlock` no longer makes up times that never repeat,
  which kept this defect out of the other tests.

## 0.38.13 — 2026-12-17

A package that is installed but does not load is no longer reported as missing. `/burgess:kg-diverge` compares ideas
with model2vec, whose Rust backend is a native file without a signature, a kind Smart App Control on Windows refuses on
and off. On 2026-12-16 it was refusing this one on the Windows install, and a `kg_diverge_*` call that needs the
embedder answered «the 'model2vec' package is not installed in the engine venv. Re-run provisioning». The package was
there, and provisioning again does nothing when the venv is up to date. scikit-learn, which only the offline `hash`
embedder needs, had the same message.

What is left: the block itself. While it lasts, `/burgess:kg-diverge` cannot use model2vec. On that day it went away
within 40 minutes of the last refusal.

### Fixed

- **The embedder's error tells the two cases apart.**
  - For a package that does not load, it says so and quotes the original error. It says that on Windows the usual cause
    is Smart App Control, so a later try may work, that provisioning again does not fix it, and that the `kg_*` tools
    are unaffected.
  - For model2vec it also says where `KG_DIVERGE_EMBEDDER=hash` serves meanwhile: in a new idea project or session,
    where no vectors are stored yet. The vectors of the two embedders have different sizes and cannot be mixed.
  - The type of the error decides, because Windows gives this refusal no code and words it in its own language. The
    messages for a missing package stay as they were.
- **scikit-learn, and the SciPy it stands on, follow the same rule.**
  - A check that refused each of the 90 compiled files behind the `hash` embedder in turn found 30 reported as a
    package that is not installed. The other 60 gave the loader's error alone, with nothing on what to do. Now all 90
    get the new message.
  - SciPy and scikit-learn answer some refusals with a text of their own that says to install again. The message quotes
    the loader's error instead.
  - It says to try later in a new Claude Code session, because two of those files leave SciPy half loaded in the
    current one.
- **`/burgess:kg-generate` and the provisioning log say it too.**
  - The optional ordering of `kg_generate` uses the same embedder and quotes its error in `note`. The candidates still
    come, in the usual order.
  - The log's line on these packages said that `/burgess:kg-diverge` would fail «until provisioned». Now it says so only
    of a package that is missing.
  - A text of the system that the log's encoding cannot hold no longer takes the whole line with it: what does not fit
    is escaped.
- **`/burgess:kg-diverge` relays the error and waits for the user.** Its instructions took every such error for an
  install still running.

### Upgrading

- The engine's venv is rebuilt once, in the first session after the update. Since 0.38.12 `pyproject.toml` has raised
  the minimum versions of two dependencies: model2vec to 0.12.1, and anthropic, used only by the backend extra, to
  2.20.0. That first session takes a little longer to connect. model2vec gives any text of up to 3,584 characters the
  same vector as 0.11, bit for bit. Ideas are far shorter, so a saved idea project needs nothing.
- On Windows with Smart App Control, the update can take `/burgess:kg-diverge` away for a while. The rebuild brings a new
  native file for model2vec, and each file is refused or let through on its own: on 2026-12-16 the new one was still
  refused when the old one loaded again, and so it was the next morning. The graph tools work without it.
- A session opened before the update keeps the old engine, so open a new one.

## 0.38.12 — 2026-12-16

A grounder now judges a node on its whole text. A pinned idea, a cliché or a generated compression is judged as its label
and its body, and a grounder reads no file, so what `kg_ground_item` gives it is all it has. Since 0.7.0 that body
stopped at 600 characters, with nothing to say so, and no other tool a grounder has returns a body. In the first test
project 11 of the 137 nodes judged as claims say more than that, all of them generated compressions, and their grounders
ruled on the part shown. One noticed on 2026-12-16, in another test project: «The body came back cut off partway through
prediction (a), so I did not see the rest».

No verdict was found wrong for it, so none is queued again. The three long compressions that are grounded, two in the
first test project and one in the other, were cut in their predictions, after the mechanism their passages state. The
nine rejected ones fail on a thesis that their label and the part shown already hold.

### Fixed

- **`kg_ground_item(kind="node")` gives the node whole.**
  - A pin's `[diverge] pinned` line closes its own text, and by it a grounder knows an idea the user chose and never
    rejects it. A pin whose own text passed 600 characters would have come without it. The test projects hold none that
    long.
  - A body of more than 8,000 characters is still cut, since each verdict adds its note at the end of it. The claim comes
    first, so what is left out is the latest notes. The longest body so far has 4,133, with four verdicts.
- **A cut says so.** Each end of an edge still comes with at most the first 600 characters of its body. A star repeats
  its node once per edge: with whole ends, the 23 edges of the longest star would carry 64,000 characters, not 14,000.
  - `body_more`, in every node `kg_ground_item` returns, is how many characters its `body` leaves out, 0 when it is whole.
    A cut falls between two words and ends in `…`.
  - The grounder's contract says to read a long end whole, with `kg_ground_item(<its id>, kind="node")`, when the edge
    turns on what it claims.
- **A cut no longer lets half a secret out.** The body was cut first and scrubbed after, so a key the cut fell in matched
  no pattern, and its first characters went to the grounder as they were. It is scrubbed first now. No long body in the
  test projects holds anything the scrub redacts.

## 0.38.11 — 2026-12-16

A rejected proposal is no longer sent back for a second look while a node it joins is judged not to stand. A proposal
is an edge with no span of its own, such as one edge of a generated compression's star, and while its node is rejected
a grounder can only reject it again: `kg_ground` refuses to promote a proposal into such a node (0.17.1). Through
0.38.10 each one still came back whenever a source changed under it. In the first test project they were 37 of the 89
automatic second looks from 2026-11-22 to 2026-12-11, none of which changed a verdict. With the last two notes added
there added again to a copy, 13 of the 21 second looks they raise now wait, and the queue takes one grounder instead of
three.

What is left: the other 52 of the 89 still come back as before. They are rejected nodes (20), proposals between nodes
that stand (14) and claims with a span of their own (18), and a changed source can still turn any of them.

### Fixed

- **The plan leaves such a proposal waiting for its node (`model.stays_with_node`).**
  - `kg_ground_plan` counts it in `queue.reexaminable_end_not_live` and puts it in no batch. Its flag stays stored, so
    the first plan after the node is live queues it. When a grounder lifts the node, that is the progress probe of the
    same pass.
  - An edge that quotes a span is still judged on its span, whatever its ends, as 0.17.1 decided. A refuted item was
    never queued.
- **The `kg_context` advisory and GRAPH_REPORT.md list only what a second look could change.** They leave the waiting
  proposals out and say how many there are: `advisory.reexaminable_end_not_live` (`{total, hint}`, absent when there
  are none) and a line under the report's list. Nothing answers their flags while they wait, so both would have listed
  them for as long as their node stays out.
- **`/burgess:kg-ground` says how many wait**, in the line that says how many items come back for a second look.

## 0.38.10 — 2026-12-11

A provisioner's lock directory now reaches the lock path with its owner's record already inside, and a steal no longer
puts back a directory without one. Provisioners stealing one stale provision lock at the same moment no longer leave a
lock nobody holds, except rarely on Windows, below, and none removes another's lock or writes its record into it. The
provision lock is the directory `bootstrap.py` holds while it builds the engine's venv. Through 0.38.9 a provisioner
made that directory at the lock path and wrote its `info` file there a moment later, and a steal whose move landed in
between took the new directory aside before it had an owner. The steal put it back without one, and every provisioner
with a build to do waited it out for 5 s; on Linux a stress bench of real processes found it in 3 to 11 stampedes of
100, and 21 to 77 provisioners ran out of their 2 s budget behind it. Now none.

What is left: two provisioners can still be inside at once when a steal moves a live lock directory aside and a third
provisioner takes the path before it goes back, as 0.38.9 says; the bench shows it less often than on 0.38.9 on all
benches but one, where it stayed about where it was. On Windows, 0.38.9's overlap of two renames still leaves, rarely, a
lock directory its holder has released, now and then without its record, and one stampede of 1,200 without injected
faults left a directory without its record for a cause the bench's trace did not find. And a provisioner of an older
plugin version still makes its directory at the lock path, so two versions provisioning one venv in the same
microseconds, during an update, keep that version's window.

### Fixed

- **A new lock directory could be moved aside before its `info` landed (`dirlock.try_acquire`).**
  - A steal moves whatever sits at the lock path when its single move lands, not the directory it judged stale
    (0.38.9). One that landed between a provisioner's `mkdir` and its `info` write took the new directory aside.
  - The provisioner's write then failed, and it removed whatever directory sat at the lock path by then: a third
    provisioner's lock, if one had got in meanwhile, and that provisioner went on building with no directory at the
    lock path. Or the write found that third provisioner's directory and replaced its `info` with its own. Either way
    two provisioners could be inside at once: two builds of one venv.
  - The steal found the directory it had moved young and without `info`, took it for a provisioner in the middle of
    its acquire, and put it back: a lock nobody held, which every provisioner waited out for 5 s
    (`_INFO_GRACE_SECS`).
  - On POSIX a put-back lands on an empty directory too (rename(2) replaces it), and the new directory's owner then
    wrote its `info` into the directory put back, another provisioner's.
  - Replayed step by step with threads: the lock nobody holds, the removal of a third provisioner's lock, and the
    `info` written into it.
- **A provisioner makes its directory aside and renames it into place.** It makes
  `.kg-provision.lock.acquire-<pid>-<ns>` with its `info` and heartbeat inside, and renames it to the lock path. The
  rename is the acquire, and it never lands on a directory that holds files (Windows never renames onto a directory,
  POSIX only onto an empty one), so a lock directory names its owner from the moment it is there. The acquire writes
  nothing by path and removes nothing at the lock path: a directory that does not go in is removed, and only it. A
  sharing violation on the rename is retried, since its source is the provisioner's own directory.
- **A steal drops a directory it moved that has no `info` file, instead of putting it back
  (`dirlock.is_stealable_sidelined`).**
  - No directory of this release is at the lock path without `info`. One a steal moves is being removed, or it is an
    older version's directory in the middle of its acquire, whose `info` write fails once its directory is gone, as it
    did through 0.38.9.
  - Found on Windows with the change above alone. `MoveFileExW` renames the object it opened (0.38.9), so two steals
    that judged one stale lock both opened it at the lock path. The first moved it aside and removed its files; the
    second's move landed then and took the emptied directory on to its own sideline, found it without `info`, and put
    it back while the first was still making its own directory aside. On the stress bench that left 3 to 11 locks
    nobody held per 200 stampedes of threads, where 0.38.9, whose `mkdir` reached the path first, left none.
  - An `info` file that does not parse keeps the 5 s grace: an older version's write in flight.
- **A directory a crash left aside is swept.** The next steal removes `.acquire-*` directories older than the
  staleness window, as it does the steals' and releases' sidelines.
- **Measured** on 0.38.9's stress bench: 5 provisioners and 2 that crash holding the lock, over a lock that starts
  stale. They poll every 0.5 to 2 ms with a 2 s budget and hold the lock up to 3 ms; threads have their own pid, host
  and tokens, processes run with Python's garbage collector off. Faults, where noted, are injected into every rename
  of a lock directory, each with probability 20 %: a sharing violation, and a provisioner descheduled before the call,
  for up to 5 ms. Per run, stampedes that ended with a lock nobody held, provisioners that ran out of their budget, and
  stampedes with two provisioners inside at once:

  | | nobody's lock | out of budget | two inside |
  |---|---|---|---|
  | Linux, threads, 200 rounds, 5 runs: 0.38.9 | 22 to 33 | 98 to 154 | 24 to 30 |
  | this release | 0 | 0 | 15 to 19 |
  | the same with both faults, 3 runs: 0.38.9 | 26 to 28 | 82 to 95 | 35 to 46 |
  | this release | 0 | 0 | 20 to 30 |
  | Linux, processes, 100 rounds, 5 runs: 0.38.9 | 3 to 11 | 21 to 77 | 9 to 22 |
  | this release | 0 | 0 | 5 to 16 |
  | the same with both faults, 3 runs: 0.38.9 | 5 to 7 | 20 to 24 | 11 to 24 |
  | this release | 0 | 0 | 11 to 14 |
  | Windows, threads, 200 rounds: 0.38.9, 6 runs | 0 | 0 | 2 to 8 |
  | this release, 6 runs | 0 to 1 | 0 to 2 | 0 |
  | the same with deschedules, 3 runs: 0.38.9 | 0 to 1 | 0 to 4 | 36 to 41 |
  | this release | 0 to 1 | 0 to 1 | 10 to 15 |
  | Windows, processes, 100 rounds, 2 runs: 0.38.9 | 0 | 0 | 21 and 23 |
  | this release | 0 | 0 | 1 and 2 |

  - The Linux rows of this release are the first change's alone. The second changes nothing there among provisioners
    of this release: a rename on Linux goes by name, so a steal never moves a directory in the middle of its removal.
    This release's code, run once with threads and once with processes, left no lock nobody held and no provisioner
    out of budget, with two inside in 22 and 12 stampedes.
  - Every provisioner that ran out of its budget on 0.38.9 on Linux was behind a lock nobody held. With an 8 s budget
    (threads, 100 rounds), 57 waited more than 1 s, up to 5.04 s, and 9 ran out of even 8 s; with the first change
    none waited more than 48 ms.
  - On Windows a put-back never lands on a directory, so 0.38.9's window showed there as two provisioners inside, not
    as a lock nobody held: a put-back refused by the new directory left a live one aside. On Windows this release
    left a lock nobody held in 2 stampedes of 2,000 and 0.38.9 in 1, below.
  - Uncontended, an acquire and its release cost what they did (Linux 603 µs, 0.38.9 611; Windows 2.3 ms, 0.38.9
    2.5), and a poll of a held lock no more (Linux 23 µs, 0.38.9 24; Windows 190 µs, 0.38.9 283). On the bench, where
    seven poll every millisecond or two, a provisioner waits longer to get in. The median rose by 2 to 4 ms on Linux
    (threads 24 to 26–27 ms, processes 9 to 11–12.5), by 5 to 7 with faults injected, and by about 10 on Windows
    (threads 17–19 to 27–28 ms, processes 37–40 to 48–50): one that finds the path free makes its directory before it
    can take the path, and the ones that lose the race made theirs for nothing. A provisioner polls every 2 s.

### Not changed

- Two provisioners can still be inside at once when a steal moves a live lock directory aside and a third provisioner
  takes the path before the put-back (0.38.9): in the table above.
- On Windows, a steal's put-back that overlaps the holder's release (0.38.9) can still bring the released directory
  back to the lock path. If the release had removed its `info` by then, the directory waits out the 5 s grace instead
  of its holder's exit. With deschedules injected the bench shows a released directory back at the lock path in 9
  stampedes of 600 (0.38.9: 4), and a directory without `info` left there in 1 (0.38.9: 1).
- On Windows, one stampede of 1,200 without injected faults left a directory without `info` at the lock path (0.38.9:
  none). Three of the runs, with a trace of the put-backs, left none, so what left it is not known.
- An older version's provisioner still makes its directory at the lock path and writes its `info` by path, and when
  that write fails it removes whatever directory sits at the lock path, this release's included. On POSIX this
  release's rename also replaces that directory while it is empty, and the older provisioner's `info` then lands in
  this release's directory. It takes two plugin versions provisioning one venv in the same microseconds, during an
  update. The 5 s grace for a directory without `info` at the lock path stays, for an older version's directory.
- The steal's single move, the release, their retries, the 2 s poll, the 30 min staleness window and the pid probe.

### Upgrading

- Nothing to do.

### Tests

- `tests/test_fix_dirlock_acquire_window.py` (9 tests), all failing on 0.38.9:
  - three replays with threads, each failing on 0.38.9 at its assertion: a new directory moved aside before its
    `info` never comes back without an owner; a failed acquire never removes a third provisioner's directory; an
    acquire never writes its `info` into another provisioner's directory;
  - a steal drops a directory it moved without `info` instead of putting it back (the Windows sequence, played on any
    platform), failing at its assertion on 0.38.9 and on the staged acquire alone;
  - five on the new acquire, which 0.38.9 does not have: its directory reaches the path with its `info` and heartbeat
    inside; one that finds the path taken removes only its own directory; one whose `info` cannot be written touches
    nothing at the path; a sharing violation on its own directory is retried; and a directory a crash left aside is
    swept once stale and spared while fresh.

## 0.38.9 — 2026-12-11

Provisioners stealing one stale provision lock at the same moment no longer leave the lock behind, except on Windows
in a rare overlap of two renames, below. The provision lock is the directory `bootstrap.py` holds while it builds the
engine's venv. A lock left behind is the directory of a provisioner that has released, still at the lock path: a
provisioner with a build to do waits until the released one's process has exited, one 2 s poll, and if that pid still
probes alive, until the directory is 30 minutes old. It took a stale lock and two provisioners stealing it at once;
on Windows a stress bench of real processes found it in 43 stampedes of 100. A steal now moves the stale lock aside
once. A release that does not find its directory at the lock path takes it from where a steal moved it, and looks
once more before it concludes that none is left. A directory moved aside by mistake goes back with a rename that
gives up at once when another directory holds the path. 0.38.8 made the first two changes to the canon lease.

What is left: on Windows a rename moves the directory it opened, wherever that directory has gone since, so a steal's
rename that overlaps a release can still bring the directory back after the release has checked it. The stress bench
shows it in about 1 % of stampedes when it deschedules provisioners in the middle of their renames, and in none
without that. Such a directory stays until its holder's process exits, which for `bootstrap.py` is right after its
release.

### Fixed

- **A provision lock could be left behind after two provisioners stole one stale lock (`dirlock._steal`).**
  - A steal moves the stale lock directory aside by renaming it, checks the directory it moved, and puts it back if
    that directory is live. The rename moves whatever sits at the path when it lands, not the directory the steal
    judged stale.
  - Through 0.38.8 a move that failed with a sharing violation (Windows: another provisioner reading the lock's
    `info` file) was retried for up to 2 s. Meanwhile a second provisioner could steal the same stale lock and take
    it, and the retry then moved that provisioner's live directory aside. If it released before the put-back, its
    release found nothing of its own at the path and returned, and the put-back left its directory there.
  - The retry was one way in. A provisioner descheduled between its judgment and its move does the same without any
    retry.
  - Replayed step by step, with one injected sharing violation: after the second provisioner's release, its
    directory was back at the lock path.
- **A steal moves the stale lock once.** A failed move loses that attempt, and the provisioner's next poll judges the
  lock again. A release keeps its retries, since a release that gives up leaves the lock behind.
- **A release finds its directory where a steal moved it (`dirlock.release`).**
  - A release that does not find its directory at the lock path looks for it among the directories locks are moved
    to (`.kg-provision.lock.stale-*` from steals, `.release-*` from releases). It renames the one holding its token
    to a name of its own, so a put-back finds nothing, and removes it there. If its directory went back to the path
    meanwhile, it releases it from there.
  - A release that finds its directory nowhere looks once more 10 ms later (`_RELEASE_RELOOK`), when a directory that
    was moving has come to rest. The looks end within the release's 2 s budget; past it the pid probe is the
    backstop.
- **A release never deletes another provisioner's lock.** Through 0.38.8 a release that moved another provisioner's
  directory aside and could not put it back deleted it. It now leaves it aside, for that provisioner's own release.
- **A directory goes back with `os.rename`, which never waits for a path another directory holds
  (`dirlock._put_back`).**
  - On Windows a directory never replaces another. `os.replace` refuses with `PermissionError` (WinError 5), the
    error of a sharing violation, so a put-back retried it for its whole 2 s. `os.rename` refuses with
    `FileExistsError` (WinError 183): the put-back now gives up at once and leaves the directory aside, for its
    owner's release. A sharing violation is still retried. On POSIX the two calls are the same.
  - Traced on Windows with the changes above alone: a steal descheduled before its single move took a holder's
    directory while the holder's release was moving it, and the release's move took a directory another provisioner
    had created meanwhile. The steal put the holder's directory back. The release then spent its 2 s trying to put
    the other one back onto the path its own directory held, and returned with it there.
- **A release removes a directory it took from a sideline only where it put it (`dirlock._drop_own_sidelined`).**
  - On Windows `MoveFileExW` opens its source and then renames the object it opened, so two renames of one directory
    that overlap both succeed, and the directory ends where the later one puts it.
  - Traced: a release renamed its directory out of a steal's sideline while the steal's put-back, which had opened it
    first, was landing. Both succeeded, the put-back landed last, and the release removed a name that held nothing
    and returned with its directory at the lock path. The release now reads its token where it renamed the
    directory, and looks again when it is not there.
- **Measured** on a stress bench: 5 provisioners and 2 that crash holding the lock, over a lock that starts stale.
  They poll every 0.5 to 2 ms with a 2 s budget and hold the lock up to 3 ms. Threads have their own pid and host
  each, and their process exits 50 ms after their release; processes are real and exit at once, as `bootstrap.py`
  does. Faults can be injected into every rename of a lock directory, each with probability 20 %: a sharing
  violation, and a provisioner descheduled before the call, for up to 5 ms. A round counts when the directory of a
  provisioner whose release had returned was at the lock path.
  - Threads on Linux, 200 rounds:

    | | no fault | sharing violations | descheduled | both |
    |---|---|---|---|---|
    | 0.38.8 | 5 | 30 | 12 | 40 |
    | one move | 2 | 14 | 19 | 32 |
    | the release's search, the steal's retry kept | 0 | 0 | 0 | 0 |
    | this release | 0 | 0 | 0 | 0 |

    One move alone leaves about as many: a steal whose move failed judges again 2 ms later, and a steal descheduled
    before its single move still takes a directory created meanwhile. Over 1,000 rounds with both faults, and with
    provisioners that live on after their release, this release left none (0.38.8: 37 of 200 in the latter).
  - Processes on Linux without faults: 10 rounds of 1,900 on 0.38.8's release, over every run of it, none of 1,600 on
    this release's. With both faults: 0.38.8 21 of 100, this release none.
  - Threads on Windows, the platform's own sharing violations, 200 rounds: 0.38.8 51, one move 8, the release's search
    with the steal's retry kept 4, this release none in 1,000. With a 50 ms poll: 10, 0, 4 and none. With deschedules
    injected: 0.38.8 89 of 200, this release 13 of 1,200, the overlap above.
  - Processes on Windows, 100 rounds: 0.38.8 43, and 45 provisioners ran out of their budget, 25 of them behind a lock
    left behind. This release: none, and none ran out.

### Not changed

- On Windows, a steal and a release that rename one directory at the same moment, as above: the directory goes back
  to the lock path after the release has removed nothing, or part. `shutil.rmtree` cannot tell the release that its
  directory left mid-way. The directory goes once its holder's process exits.
- Two provisioners can still be inside the lock at once when several steal one stale lock: a move that takes a live
  directory leaves the path empty until its put-back, and a third provisioner can create its own directory in that
  gap. 0.14.3 accepted this for the lease, and a rename has no compare-and-swap. The bench shows it about as often as
  on 0.38.8.
- A rename of the lock path that lands between a provisioner's `mkdir` and its `info` write takes the new directory
  aside before it has an owner. Its creator's write then fails, and it removes whatever directory sits at the lock
  path; the directory comes back without an owner, and the others wait out its 5 s grace (`_INFO_GRACE_SECS`).
  0.38.8 does the same, and its release, which moved whatever sat at the path, was one of the ways in; this release's
  reads its token first. On the stress bench it accounts for every provisioner that ran out of its budget, and its
  count follows timing too fine to compare versions by: with Python's garbage collector off in every process, 25 to
  28 per 100 rounds on 0.38.8 and 42 to 49 on this release, and the order flips when the bench traces them. A change
  of its own.
- The release's retries, the 2 s poll, the 30 min staleness window and the pid probe.

### Upgrading

- Nothing to do.

### Tests

- `tests/test_fix_dirlock_steal_race.py` (8 tests). All but one fail on 0.38.8, each at its assertion:
  - the replay above leaves no released provisioner's directory at the path;
  - a release finds its directory where a steal's single move took it, the steal descheduled before that move;
  - a release takes its directory from a steal's sideline, before the put-back;
  - a release that finds its directory nowhere looks once more;
  - a release never deletes another provisioner's directory it could not put back;
  - a release never waits out its budget against its own directory (Windows renames, played on any platform);
  - a release checks the directory it took is where it moved it (an overlapping Windows rename, played on any
    platform);
  - and a guard on the new search, the one that passes on 0.38.8: a release leaves other holders' sidelines alone.
- `tests/test_bootstrap.py`: a steal whose move meets a sharing violation loses that attempt and leaves the lock as it
  was, and the next attempt takes it. It replaces the test that pinned the retry.

## 0.38.8 — 2026-12-11

Writers reclaiming one stale lock at the same moment can no longer leave the lease behind. A lease left behind is the
record of a writer that has released, still at the lock path: every other writer waits out its TTL, 120 s, and fails
with the locked-vault error after 30. It took a stale lock, a crashed writer's or a lapsed one, and two writers
reclaiming it at once, so it was rare. A reclaim now moves the stale lock aside once and drops only the lock it judged.
A release that does not find its record at the lock path drops it from where a reclaim moved it, and looks once more
before it concludes that none is left. And a write batch no longer rewrites a lease it has just taken.

### Fixed

- **A lease could be left behind after two writers reclaimed one stale lock.**
  - A reclaim moves the stale lock aside by renaming it, checks the lock it moved, and puts it back if that lock is
    live. The rename moves whatever sits at the path when it lands, not the record the reclaim judged.
  - Through 0.38.7 a move that failed with a sharing violation (Windows) was retried for up to 5 s. Meanwhile a second
    writer could reclaim the same stale lock and take the lease, and the retry then moved that writer's live lock
    aside. If the writer released before the put-back, its release found nothing of its own and returned, and the
    put-back left its record at the path.
  - The retry was one way in. A writer descheduled between its read and its move does the same without any retry.
  - Replayed step by step, with one injected sharing violation: after the second writer's release the lock still held
    its record, and a third writer could not get in.
- **A reclaim moves the stale lock once (`LeaseLock._reclaim_stale`).** A failed move loses that attempt, and the
  writer's next one, about 10 ms later at the front of the queue, reads and judges the lock again. The release keeps
  its retries, since a release that gives up leaves the lease behind.
- **It drops only the lock it judged.** It compares the lock it moved with the record it judged stale, whole, and puts
  any other back. Through 0.38.7 it dropped any moved file that held no record, a create still writing its record
  included, which let a second writer in beside its creator.
- **A lock moved aside by mistake goes back as a file, never as a copy of its record (`LeaseLock._put_back`).**
  - Through 0.38.7 a put-back whose rename failed wrote the record's content to the path instead. Written after its
    owner had released, that record was a lease left behind.
  - Now the rename is retried within the same 5 s, and a put-back that does not land leaves the lock aside. So a
    record is always in one place, the path or the file it was moved to.
  - On Windows the put-back never overwrites a lock another writer created meanwhile, since a rename there refuses to.
    On POSIX a rename replaces: that writer stays inside beside the owner, as 0.14.3 accepted, and its release finds
    no record of its own to drop.
  - A release that moved another writer's lock aside and could not put it back used to delete it. It now leaves it
    aside, for that writer's own release.
- **A release finds its record where a reclaim moved it (`LeaseLock.release`).**
  - A release that does not find its record at the lock path looks for it among the files locks are moved to
    (`.kg-session-lock.stale-*`, `.release-*`) and drops it there, so the put-back finds nothing. If its record went
    back to the path meanwhile, it releases it from there.
  - A record can be moving while its owner looks for it: put back at the path after the owner's read of the path,
    and moved aside again by another writer before its second read. A release that finds its record nowhere now looks
    once more 10 ms later (`LOCK_RELEASE_RELOOK`), when the record has come to rest. The looks end within the
    release's 5 s budget; past it the TTL is the backstop.
  - A lock file the release cannot read for a moment (on Windows, while another handle renames it) is one more look,
    not an error. Through 0.38.7 that `PermissionError` escaped `release()` before any move: the record stayed at the
    path, and the write that had just landed was reported as failed.
- **A write batch no longer rewrites a lease it has just taken (`LeaseLock.heartbeat`).**
  - `write_nodes` heartbeats as its batch starts, and a heartbeat writes the record anew, as a second file that
    replaces the first at the path. A reclaim still in flight from before the lease changed hands could move the
    first file aside between the heartbeat's read and its write: the release dropped one copy, and the reclaim's
    put-back brought back the other.
  - A heartbeat now leaves a record younger than a twelfth of its TTL as it is, 10 s of 120
    (`HEARTBEAT_MIN_AGE_SHARE`). A longer batch still refreshes it every 40 s, and a batch on a lease just taken
    saves a durable rewrite of the lock file.
- **Measured** on stress benches: 5 writers and 2 writers that crash holding the lease (their lock is stale at once)
  over a lock that starts stale. Faults are injected into the lock file's renames and unlinks, each with probability
  20 %: a sharing violation, and a writer descheduled before the call, for up to 5 ms. A round counts when a writer
  read the record of a writer whose release had returned.
  - Threads that poll the lock themselves, 200 rounds:

    | | no fault | sharing violations | descheduled | both |
    |---|---|---|---|---|
    | 0.38.7 | 10 | 29 | 45 | 69 |
    | one move | 17 | 38 | 45 | 63 |
    | one move, the record compared, put back as a file | 6 | 47 | 65 | 80 |
    | and the release's search, one look | 0 | 0 | 1 | 0 |
    | this release | 0 | 0 | 0 | 0 |

    One move alone leaves about as many: a writer whose move failed tries again sooner than a retry would have.
    Without the release's search, a put-back that retries gives the release more time to come first. Over 1,000-round
    runs with two more seeds, and a fifth setting with writers descheduled half the time for up to 20 ms, the search
    with one look left a lease behind in 1 to 7 rounds of every 1,000, and this release in none of 10,000.
  - `Canon` writers through `write_nodes` and the queue, as in production, 400 rounds per setting: 0.38.7 left a
    lease behind in 0, 16, 0 and 33 rounds (no fault, sharing violations, descheduled, both) and failed 0, 10, 0 and
    46 writes; this release, none and none. Before
    the heartbeat change the release's search, with its second look, still left 16 of 400 with both faults, and none
    with the heartbeat turned off.
  - A process per writer, 100 rounds: with both faults 0.38.7 left a lease behind in 35 and this release in none;
    with no fault, neither.
  - On Windows, with no fault injected, two runs of 200 rounds each: with threads, 0.38.7 left a lease behind in 7
    and 9 rounds, and a release raised `PermissionError` 4 times in the second run; this release in none, and none
    raised. Through the queue, 0.38.7 in 3 and 1 rounds, failing 7 and 1 writes; this release in none and none.

### Not changed

- Two writers can still be inside the lease at once when several reclaim one stale lock: a move that takes a live
  lock leaves the path empty until its put-back, and a third writer can create its own lock in that gap. 0.14.3
  accepted this; a rename has no compare-and-swap. On Linux the benches show it in 100 to 162 rounds of 200 with
  threads, 93 to 171 of 200 through the queue and 22 to 30 of 100 with processes, on 0.38.7 and on this release
  alike. The queue does not prevent it: a writer's first attempt goes around the queue, and every contender there
  reaches a stale lock at the same moment. On Windows 0.38.7 showed it in 8 to 13 rounds of 200, and this release in
  none.
- A release can still miss a record that moves during both of its looks, and a heartbeat after the first 10 s can
  still write a second copy while a reclaim from before the lease changed hands is in flight. Each needs a writer
  stalled between its read and its move, for those 10 ms or those 10 s; no bench run showed either.
- The release's retries, the TTL, the queue, and the staleness rules. A reclaim of a stale lock that nobody else
  touches moves it, drops it and creates a new lock, as before.
- `dirlock`, the provisioning lock, keeps its retried steal.

### Upgrading

- Nothing to do.

### Tests

- `tests/test_fix_lease_reclaim_race.py` (11 tests), each failing on 0.38.7 at the assertion it is named for:
  - the replay above leaves no released writer's record at the path;
  - a failed move loses the acquire, and the next attempt judges the lock again;
  - a create still writing its record is put back, not dropped;
  - a release drops its record from a reclaim's sideline, before the put-back;
  - a release that finds its record nowhere looks once more;
  - a heartbeat on a lease just taken writes no second copy, and a heartbeat leaves a young record as it is and
    refreshes an older one;
  - a release that cannot read its lock for a moment still releases;
  - a put-back that fails leaves the record aside, never written to the path;
  - a put-back never overwrites a lock created meanwhile (Windows semantics, played on POSIX);
  - a release never deletes another writer's lock it could not put back.
- `tests/test_fix_canon.py` (M6c): a put-back that fails twice is retried, and the live record is back at the path.
- `tests/test_fix_lease_handoff.py`: the widened wave slows the put-back itself. It used to slow `_replace_lockfile`,
  which the reclaim's move no longer goes through.

## 0.38.7 — 2026-12-11

A section no build drew a claim from is no longer called changed. A section counts as built once any claim quotes it,
and a claim written elsewhere can do that: a grounder's counter-edge, or a passage another section states too. No read
of such a section was on record, so the build plan offered it as text that had changed since it was built. Twice in
the first test project the user was told that a section nobody had touched had changed. Now the plan, the build's
line and the extractor call it what it is: never built, though a claim cites it. It is still read whole, as before.

### Fixed

- **A covered section no build drew a claim from is `changed.never_built`.**
  - Since 0.26.0 the plan offers a built section again once it holds a paragraph, list item or table row that the
    ledger of read sections does not hold (`changed: {new_units, of, since}`). A section that counts as built only
    because a claim written elsewhere quotes it has no read on record. So all of its text looked new, and `since` gave
    the file's newest read.
  - In the first test project, on 2026-12-10, a list of sources that every build had left out as a reference list was
    quoted at 13:04Z by a hub attack's counter-edge. The next build offered it, and its report told the user that the
    section had gone unread since 12-04.
  - On 2026-12-11 it was the «Lagunas» section of another note. Two extractions had read it and recorded it as holding
    no edge, and a hub attack's counter-edge had quoted it the day before.
    - The build's line said «1 of them changed since it was built».
    - Its report said that the text had changed since its last reading and that only the new text was read, and the
      extractor's contract told the extractor the same.
    - Not a word had changed. Its extractor wrote a claim the earlier extractions had not, and the next ground
      grounded it.
  - Now a covered section is `changed: {never_built: true, units}` when the ledger holds none of its units and no
    record of its file bears its title, nor the title of the section it was cut from. This is the rule for new text
    since 0.37.1 (`buildplan.section_was_read`), which hub reopening, re-examination flags and pin wakes already use.
  - It is still offered, and its extractor reads it whole and leaves out what `changed.written` holds.
- **The plan counts them, and the build's line says what they are.** `sections_never_built` counts these sections
  among `sections_changed`, so the five counts still add up to `sections_total`. The line the build shows the user
  says «cited by a claim but never built» for them, apart from the sections that changed since they were built.
- **`kg_section` tells the extractor.** Its `changed` says `never_built: true`, with `whole` and no `since`. The
  extractor's contract and `/burgess:kg-build`'s brief say that such a section's text did not change. The build's
  report counts these sections apart and never says that their text changed.
- **Checked** with the engine on copies of the first test project, with no model and with the read ledger cut to the
  records before each build:
  - «Lagunas», cut to before 2026-12-11 13:08Z: 0.38.6 gives `{new_units: 14, of: 14, since: 2026-12-04T23:15:50Z}`
    and «1 section to extract (changed since it was built)». This release gives `{never_built: true, units: 14}` and
    «1 section to extract (cited by a claim but never built)».
  - The list of sources, cut to before 2026-12-10 20:03Z, is `never_built` with 6 units.
  - The project as it stands now gets the same plan from both, with `sections_never_built: 0`.

### Not changed

- Which sections a build reads, and how. A never-built section is offered and read whole, as before.
- A heading renamed together with a new paragraph is still changed, since one of its units is held. A built section
  whose text was rewritten whole is still changed too, since its title is on record.
- `--again`, which reads every covered section of its files whole.
- A section recorded as holding no edge that no claim quotes: a build still skips it until its text or the pack's
  types change.
- The graph and every verdict.

## 0.38.6 — 2026-12-11

An attacked hub no longer comes back because a long note shares three common words with it. A paragraph of the new
text must now share a quarter of the hub's words too, as a waiting item's must since 0.37.4. A hub that does come back
on new text now waits for the hubs no pass has attacked since their last grounded claim. In the first test project, a
report on neuro-symbolic AI reopened 19 attacked hubs over the passes of 2026-12-10, and none of their attacks found
anything in it. With this release 7 of them stay closed, and the first places of each pass go to the hubs never
attacked, 7 of 13 of which got counter-edges that day.

### Changed

- **An attacked hub comes back on new text only where one paragraph holds a quarter of its words.**
  - Since 0.35.0 a hub an adversarial pass attacked comes back once a build has read text that bears on it, so a note
    added after the attack is searched against it too. Text bore on a hub when one paragraph shared three of its words.
  - In the first test project the user added a 252 KB report on neuro-symbolic AI on 2026-12-09. It uses the graph's
    classical methods as components. Over the seven passes of 2026-12-10 it reopened 19 hubs, each on three or four of
    its words. None of their attacks found anything in it: 18 wrote nothing, and the one that wrote counter-edges drew
    them from another note.
  - Now a paragraph must share three of the hub's words and a quarter of them, rounded up (`WAKE_SHARE`, the bar a
    waiting item's wake uses since 0.37.4). Nothing changes for a hub of 12 words or fewer.
- **A hub back on new text comes after the others.**
  - A pass attacks at most five hubs, the most connected first. A hub attacked once already is often among the most
    connected, since passes attack those first, so on 2026-12-10 the reopened hubs took the first places of each pass.
    Of the 13 hubs those passes attacked for the first time, 7 got counter-edges.
  - Now `hubs` lists a hub back on new text after the hubs no pass has attacked since their last grounded claim: those
    never attacked, and those back because a newer claim of theirs was grounded. Each group keeps the degree's order,
    and a reopened hub the five places leave out comes in a later pass.
- **Checked** with the engine on copies of two test projects, no model:
  - in the first, each of the 19 hubs taken as attacked when its last attack before 2026-12-10 was settled, with the
    reads recorded before that day's passes: 0.38.5's bar reopens all 19, and this release's bar 12. The 7 that stay
    closed are hubs of 14 to 18 words: model-checking, solvers-de-restricciones, analisis-estatico-por-patrones,
    control-predictivo-basado-en-modelo, fuzzing-guiado-por-cobertura, inferencia-difusa and solvers-asp;
  - autonomia-n4-a-escala, the one reopened hub that got counter-edges that day, still comes back;
  - in another test project, the hub whose case led to 0.35.0 still comes back: on 2026-12-03 a note added an hour
    after its attack held three of its seven words, and an attack later found counter-edges there. The hub that note
    says nothing about stays closed.

### Not changed

- What a reopened hub's attack searches, and the sections `new_text` names for it.
- A hub back because a newer claim of its own was grounded (0.8.0).
- A focus: it names what to attack, new text or not, in degree order.
- The five places of a pass, and the re-examination flags, which keep their bar of three words.
- The graph and every verdict. The release changes which attacked hubs `/burgess:kg-ground` offers again, and in what
  order.

## 0.38.5 — 2026-12-10

A passage that several sections repeat word for word is judged in the section that names its claim's nodes. A
report of fact sheets can close every sheet with the same line, and since 0.38.0 such a line is a whole limit,
written against the concept of the sheet it closes. Only the sheet around it says which concept. Through 0.38.4 the
engine placed a span in the first section that holds it. In the first test project, a counter-edge written against
DeepProbLog on 2026-12-10 cites a line that three sheets of the NeSy report close with, and its grounder would have
been shown the first of them, semantic loss's sheet.

### Fixed

- **A claim's passage is placed in the section that names its nodes.**
  - Of the sections that hold a span word for word, the engine takes the one whose excerpt around the span holds the
    most words of the claim's two nodes (their ids and labels, read as `known_nodes` reads a name). Then it takes
    the one whose whole text does, then the first.
  - `kg_ground_item` shows that section as `context`. `context.also_in` lists the others, at most 3, each with its
    excerpt. A span that one section holds comes as before, with no `also_in`.
  - Several other features use that same section:
    - a lead's `known_nodes`;
    - `/burgess:kg-build --leads`, which writes a lead from the section its own ends name;
    - a proposal's `shared_context`;
    - the passages that `grounded_on`, `span_gone`, `passage` and `confirm` show;
    - the section whose new text flags a rejected or failed claim for re-examination.
  - The grounder's contract and `/burgess:kg-ground`'s brief say to judge such a claim on the section about its own
    nodes.
- **`kg_ground` and `kg_ground_item` fit in what Claude Code sends the model.**
  - Claude Code cuts an MCP tool's description at 4,096 characters. Since about 2026-11-26 the MCP log of every
    Burgess session showed both tools cut: `kg_ground` from 8,103 characters, `kg_ground_item` from 5,932.
  - The model never saw the later half of `kg_ground`'s rules, among them how to report a held verdict.
  - Both descriptions now list what the engine checks and returns, and leave each case's rule to the grounder's
    contract, which states them all. They are 3,374 and 2,977 characters long.
  - A test keeps every tool's description under the cut. The longest is now `kg_ground_plan`'s, at 3,434.
  - On 2026-12-07 this was checked and no grounder had acted on the cut: only the two grounders hold these tools, and
    their contracts state the rules it hid. It was decided then that the trim would ride the first release that
    touches either tool, and this is that release.
- **Checked** on a copy of the first test project, taken on 2026-12-10 at 11:53Z:
  - 8 of its 757 spans lie in more than one section, and 2 of them are now placed in a later one.
  - The counter-edge on DeepProbLog is now shown in DeepProbLog's sheet (4.2.1), with the sheets of 4.1 and 4.3 in
    `also_in`. Its `known_nodes` come from 4.2.
  - A grounded limit of PDDL planning with language models, «depende de un solo modelo», is now placed in its own
    sheet (4.14.3). Before, it was placed in LINC's sheet (4.10.1), which reads «la mejora no depende de un solo
    modelo». On 2026-12-09 its grounder saw that, asked for passages with its own words, and found the right sheet.
    That grounding was held for a second grounder, who confirmed it.

### Not changed

- A span that one section holds is shown, placed and read as in 0.38.4. So is a span whose claim's nodes no later
  section names better than the first.
- `kg_ground_plan` still orders its queue by the first section that holds a span. A build still counts every section
  that holds one as covered.
- The adversarial grounder's contract is unchanged. It reads the source itself, and in the field it wrote the
  counter-edge against the sheet its line closes.
- `kg_ground` and `kg_ground_item` take the same arguments, and check and refuse what they did before. Only their
  descriptions are shorter.

## 0.38.4 — 2026-12-10

The build plan counts the built sections it lists by number. Since 0.38.3 a covered section with nothing new to
read is listed only by its number, in its file's `covered_sections`, and no count took those sections. On
2026-12-10 the first test project's build had nothing to extract. Its plan came back whole, with no file and no
shell, but the build's report told the user that 184 sections were already built: its orchestrator had added up
the eleven files' lists by hand, and they hold 204.

### Fixed

- **The plan counts the sections it lists by number.**
  - `kg_build_plan` gives `sections_covered`: the covered sections with nothing new to read, the ones the files'
    `covered_sections` list.
  - Every section is in one of five counts (covered, uncovered, changed, edgeless and skipped), and they add up to
    `sections_total`.
  - `/burgess:kg-build`'s report gives only numbers the engine returned, or sums of them, and never counts the
    items of a list itself.
- **Checked** on the field and on a copy of it:
  - On 0.38.3, the first test project's build of 2026-12-10 got its plan whole (24,983 characters), with no file
    saved and no PowerShell call. The wrong number came from the report alone.
  - On a copy of that project, `sections_covered` is 204 of its 253 sections, with 28 edgeless and 21 skipped. The
    plan grows by 26 characters, to 25,045.

### Not changed

- The plan's rows and lists, its other counts, the waves and the line the hook shows are as in 0.38.3.
- The leads plan (`--leads`) has no section counts, and gets none.

## 0.38.3 — 2026-12-09

The build plan lists a built section by its number only. On 2026-12-09 the first test project's plan grew past what
Claude Code shows in an answer once the NeSy report joined it: 253 sections, a row each, 58,206 characters. Claude Code
saved every plan and progress probe of the build to a file. `/burgess:kg-build` declares no tool to read one, and its
orchestrator read them with a PowerShell script it wrote, which Claude Code stopped three times in two builds for the
user's approval. 203 of those rows were covered sections with nothing new to read, which the build needs nothing from.
Now a file's covered sections with nothing new are listed by number, and the same project's plan comes to 25,019
characters.

### Fixed

- **A covered section with nothing new to read is no row of the plan.**
  - `kg_build_plan` gave every section of every file a row: its number, title and size, and whether a claim covers
    it. Once a project is built, most rows are covered sections holding no new text, so the plan grew with the
    project rather than with the build's work. The first test project's plan was 47–48 KB on 2026-12-08 and 59–62
    KB on 2026-12-09, after a report of 35 sections joined it. Claude Code shows an answer of up to about 50 KB.
  - Now a file's `sections[]` holds the sections the build acts on or accounts for: the ones to extract, uncovered
    or `changed`, the ones recorded as holding no edge, and the ones the plan leaves out. The file's
    `covered_sections` lists the others by number. The counts, the waves and the line the hook shows are unchanged.
  - Between waves, a section an extractor wrote from moves from `sections[]` to `covered_sections`.
  - `/burgess:kg-build` says so. It also says that a plan saved to a file all the same is read whole with Read,
    never with a shell or a script.
- **Checked** on a copy of the first test project as its next build finds it (253 sections: 204 covered with nothing
  new, 28 recorded as holding no edge, 21 left out): the plan comes to 57,739 characters on 0.38.2 and 25,019 on
  0.38.3. A made-up file of 400 built sections gives 85,136 and 5,782.

### Not changed

- A project's first build still lists every section, since each one is to extract. A plan past about 50 KB is still
  saved to a file, which the command now says to Read whole.
- A section recorded as holding no edge keeps its row and its note: 9 KB of the first test project's plan.

## 0.38.2 — 2026-12-09

A section that repeats a sentence of a build's first write is read too. On 2026-12-09 the first test project built
the NeSy report, a file it had never read. Its summary, «1. Resumen ejecutivo», wrote a claim on «las restricciones de
formato degradan el razonamiento», and that sentence comes back in the source table of «4.11 Decodificación
restringida». That first write recorded the second section as read, with no extractor behind it, and the build ended
without it: its two limit lines never reached the graph. Now a file's first read record takes no section as read on a
passage the section it records holds too, so the build's next plan offers that section and it is read.

### Fixed

- **A file's first read record lays no baseline on the passages the section it records holds.**
  - Since 0.26.0 each extraction records the text it read in the read-section ledger. A file with no record yet gets
    a baseline at its first plan or its first record: each section a claim's passage lies in is taken as read, so a
    file built before 0.26.0 is not read again in full (`KGEngine._record_reads`).
  - For a new file, that first record is its first build's first write, and the only passages the canon holds of the
    file are that write's own. Through 0.38.1 any other section that repeated one of them was recorded `baseline`:
    covered, its text in the ledger, so no plan offered it again.
  - Now a passage that a section recorded at that moment holds lays no baseline, since that section is where it was
    read. Another section that holds it is covered with none of its text read, so the plan offers it `changed`,
    every unit new, and its extractor reads it whole and is told the claim already written from it.
  - A later write's passage already worked that way. In the same build, other sections' passages covered «4.14
    Agentes y arquitecturas cognitivas híbridas» and «8. Atribución del mérito y debate» before their wave, and both
    were read in it.
  - A file built before 0.26.0 keeps the baseline its old claims' passages lay, except on a passage the section read
    now holds too: the other section that holds it is read once.
- **Checked** on a copy of the first test project as it stood before the build, no model. The summary's write was
  sent again. On 0.38.1 it records «4.11» `baseline`, and the next plan leaves it alone. On 0.38.2 it records the
  summary alone, and the next plan offers «4.11» `changed`, 34 of 34 units new. In the read ledgers of the three test
  projects, «4.11» is the only section a write recorded this way.

### Not changed

- The plan's own baseline, for a file with no record at all (built before 0.26.0, or its ledger lost), still takes
  every covered section as read. Nothing tells which section an old passage was read in.
- In the first test project, the record of «4.11» was taken out of the ledger by hand on 2026-12-09, so the next build
  there reads it on either version.

## 0.38.1 — 2026-12-08

A node named with a symbol, such as «A*», «C++» or «C#», is among the known nodes of a section that writes that name.
In the first test project, the claim that A* returns an optimal solution when its heuristic is admissible is
`optimalidad-de-a-estrella` («Optimalidad de A*»), beside `a-estrella` («A*»). On 2026-12-08 the mechanisms file's
section on A* had neither among its known nodes, and its extractor wrote the claim under a new id, as the report's
comparison table had the day before. A word under three letters never counted towards a name, so «A*» had nothing to
match. Now it counts, symbol included, and that section lists both nodes. The comparison table names 160 nodes, and
«Optimalidad de A*» still falls past the cap of 60 there.

### Fixed

- **A short word written with a symbol is a name word.**
  - `kg_section` lists the canon nodes its section names: those with at least half the content words of their id or
    label in the text (`buildplan.related_nodes`). Through 0.38.0 those words left out everything under three
    letters. So the label «A*» had no word at all, and «Optimalidad de A*» only «optimalidad». Both sections write
    «A*» and «óptima», never «optimalidad» or the ids' «estrella».
  - Now a word of one or two letters or digits with `*`, `#`, `+` or `++` right after it counts, symbol included, in
    a name and in a text alike. So does one whose symbol carries Markdown's backslash escape, as the report writes
    «A\*». Markdown emphasis (`*A*`, `**IA**`) and arithmetic (`a*b`, `1+1`) do not count.
  - The same names give a grounder its `known_nodes` for a lead (0.35.2). They also decide when two extractors of one
    wave wrote one concept under two ids (`twin_names`, 0.30.0): two nodes both labelled «A*» are now such a pair.
- **Checked** on the first test project, reading only, no model.
  - Each extractor that wrote the claim under a new id was given known nodes, as its transcript shows. Computed again
    with 0.38.0's words on the canon as it stood at each call, the lists match what the extractors got: 60 of 60, and
    55 of 55.
  - With 0.38.1's words, the section on A* lists `a-estrella` 12th and `optimalidad-de-a-estrella` 29th of 57. The
    comparison table names 160 nodes. There `a-estrella` comes 25th, but «Optimalidad de A*», with half its label
    found, comes 119th, past the cap of 60. That table's case is not covered.
  - Across the project's 213 sections, on today's canon, 11 lists change what they hold. «A*» enters 7 of them and
    its optimality 3. In sections that name more than 60 nodes, 14 nodes fall past the cap. Three of them fell
    because the section writes only their other words: «D* Lite», for one, was named by «SWE-bench Lite». No node
    stops being named.

### Not changed

- What an extractor is shown of a known node: its id, label and type. Whether two names are one concept stays its
  call, and nothing merges by itself.
- Every other use of a text's words keeps words of three letters or more: search (`kg_context`, `query_graph`), and
  the words by which new text wakes a waiting item or bears on a claim.
- The canon, the plan's rules and every verdict.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine, so open a new one.
- A claim already written under a new id stays until it is merged. In the first test project,
  `solucion-optima-de-a-estrella` waits for the merge its build offered. Once it is merged, a new reading of the
  section on A* lists the node it was merged into.

## 0.38.0 — 2026-12-08

The extractor now writes the limits a fact sheet sets against its concept. The first test project holds a report of 34
sheets, each a heading followed by fields such as «Fortalezas y limitaciones». After two full readings, 6 of the 18
limits or requirements those fields state had reached the graph. The extractors called the sheets descriptive, or
left a limit out as a property of one thing rather than a relation between two. Now a weakness of one concept is
written as an attack on it, and a sheet's heading names the concept its fields speak of.

### Added

- **A weakness of one concept is written as an attack on it.**
  - Since 0.34.0 the extractor writes a limit the text sets against a claim as `attacked_by`. That reached a limit
    whose passage names what it limits. A limit stated of one concept («its performance is hard to predict»,
    «formalizing is costly») was left out as a property of one node. But a node holds no claim: the graph keeps a
    limit only as an edge.
  - Now the extractor names the limit as a `failure` node, in the text's words, and writes
    `<the concept> attacked_by <the limit>`. When no node in the graph is that limit, it creates one. A requirement
    («needs X») is `enables` from X, as the relation table already says.
- **A sheet's heading names the concept its fields speak of.**
  - A fact sheet describes one concept under its own heading, and each field below it speaks of that concept
    without naming it again: its origin, its guarantees and cost, its strengths and limitations, its tools, its
    status. The extractor now reads the heading as the subject of what each field states, and takes the field's own
    words as the passage. A limit the text marks as its own analysis, or as unverified, is still what it states.
  - The limits come in addition to the sheet's other relations, never in their place. A sheet with a field that sets
    a limit against its concept is not a section with nothing to write.
- **Checked** on copies of the first test project. The 15 sheet pieces of the report were extracted with the
  field's own briefs, then grounded, with what each run should give declared beforehand.
  - **0.37.7's instructions:** 3 of the 15 limits still missing were written, and 2 were grounded. 9 of the 15
    pieces were recorded as holding nothing to write.
  - **The rule without its sentence on the other relations:** 14 written, 13 grounded. Its 13 other claims, mostly
    the limits stated in «Garantías y coste», were all grounded. It wrote 1 of the sheets' other relations, where
    0.37.7's instructions wrote 4.
  - **This release's text:** 13 written, 12 grounded, and 1 piece recorded as holding nothing to write. It wrote 3
    of the sheets' other relations, and 2 were grounded. Of its 18 claims besides the limits sought, 16 were
    grounded. One of the two rejected read a complexity class the text states of a problem as a limit of the method
    that solves it. The other took a node already in the graph for a near one.
  - The one limit rejected in every run is the same. Each extractor took a node already in the graph, a cost of
    writing the model, for a sheet's «depends on the model being well written». Each grounder rejected it as the
    wrong node and left a lead naming the right one.
  - The grounders read a sheet's heading as the subject of its fields without being told. No claim was rejected
    for its subject.

### Not changed

- The grounders' and the annotators' instructions.
- The engine, the canon and every verdict.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old instructions, so open a new one.
- A sheet read under the old instructions keeps what it wrote. To read a file's sheets under the new ones, run
  `/burgess:kg-build --again <its file>`. It reads every section of the file again, one extractor each.

## 0.37.7 — 2026-12-08

A section that only states again a claim another section wrote is recorded as read. In the first test project's build
of 2026-12-07, §4.15 «Zonas frontera» of the classical-AI report stated again the one claim §2 «Delimitación» had
written. Its extractor's write was accepted and its passage kept beside the claim's, but no read was recorded. The build
sent a second extractor to §4.15 a minute later, with the same result, and every plan since has offered §4.15 as
changed. Now the write records the section it read.

### Fixed

- **A write records the sections it read by the passages it sent.**
  - Since 0.23.1 a claim the canon holds unverified, written again from another passage, keeps the span it was first
    written with and takes the new passage as `also stated:`. Coverage counts that passage, so its section is covered.
  - Since 0.26.0 an extraction's `kg_write` records the text of the sections it read, found by the passages it
    wrote. Through 0.37.6 it took them after the claim had kept its first span, so they named the section that wrote
    the claim first. A section whose claims were all written again that way was covered with none of its text read,
    and every plan offered it as `changed` until its claims were judged. A write onto a judged claim is quarantined,
    and its passage does record the read.
  - Now the record takes the passages as the write sent them. So does the same-wave twin check (0.30.0), which
    compares the nodes a write creates with those written since its section was read.
- **A changed section's extractor is told the claims the section states again.**
  - `kg_section`'s `changed.written` lists the claims already written from a changed section, so its extractor writes
    only what is new. Through 0.37.6 it found them by their span alone and left out a claim the section stated again:
    §4.15's second extractor was told of none, and wrote the claim once more.
  - Now such a claim is listed too, with `span` set to the words this section states it in and `also_stated: true`.
- **Checked** on copies of the first test project, no model. Set back to how it stood when §4.15's extractor wrote,
  the same write on 0.37.6 records no read, and the next plan offers §4.15 as changed, 32 of its 40 units new, as in
  the field. On 0.37.7 it records the read, and the next plan leaves §4.15 alone. On the project as it is now,
  §4.15's `changed.written` lists the claim with §4.15's words.

### Not changed

- The canon: the claim keeps its first span, and the new passage stays beside it as `also stated:`.
- A write onto a judged claim is still quarantined `collapses-into-known-verdict`, and still records the read.
- Coverage, the plan's rules and every verdict.

### Upgrading

- A session opened before the update keeps the old engine, so open a new one. The engine's venv is not rebuilt.
- A read lost before this release stays lost: the release does not write the record. In the first test project the
  next `/burgess:kg-build` offers §4.15 as changed once more, the only section left that way in the three test
  projects. Its extractor is now told the claim §4.15 states, already grounded, and its write or its record closes
  the section.

## 0.37.6 — 2026-12-07

A merge keeps the passage of the edge it folds away. On 2026-12-07 the user merged two nodes of the first test project
that named one idea, `a-estrella-optimo` into `optimalidad-de-a-estrella`. Each had a grounded `enables` edge from
`heuristica-admisible`: one quoted §4.1.1 of the classical-AI report, the other a cell of its §5 comparison table. The
merge made them one edge and kept only §4.1.1's passage. §5 had given no other claim, so it read as never extracted,
and on a copy of the project the next `/burgess:kg-build` planned it again. Now both passages stay.

### Fixed

- **The edge a merge folds away keeps its passages.**
  - `kg_merge` moves every edge of the node it retires onto the node it keeps. When two edges then share one id it
    makes them one, keeping the state that ranks higher (a rejection or a refutation always) with its span, notes and
    verdict.
  - Through 0.37.5 the other edge's span was dropped. A section no other claim quoted lost its coverage, and the next
    build planned it again as never extracted. That extractor is shown the kept node only if the section names it, so
    it could write the claim under the retired id once more, and the build would not offer the merge again: since
    0.30.0 it pairs only nodes the same build wrote.
  - Now the folded edge's span, and the `also stated:` passages its notes held, stay on the merged edge as
    `also stated:` segments, at most eight beside its span. Since 0.23.1 a claim written again from another section
    keeps its passages the same way, and coverage counts them, so the section stays covered.
  - A rename that makes two edges one keeps both passages the same way.
- **Checked** on a copy of the first test project as it stood before the merge, no model. Merging the two nodes again
  keeps the table cell beside §4.1.1's passage, the projection leaves the canon as it is, and the next build plans one
  section, §4.15, which it planned before the merge too, instead of two.

### Not changed

- The state, verdict, notes and span the merged edge keeps.
- A positive edge between the two merged nodes is still dropped with its passage: it would become a node's edge to
  itself.
- The folded edge's `support:` and `span was:` segments record its verdict and are not carried.
- The graph and every verdict: only a merge made with this release keeps both passages.

### Upgrading

- The engine's venv is rebuilt once, in the first session after the update. Since 0.37.5 `pyproject.toml` has raised
  the minimum versions of two dependencies. model2vec goes to 0.11, which adds its Rust backend (`model2vec-rs`), and
  anthropic, used only by the backend extra, goes to 2.17.0. That first session takes a little longer to connect.
  model2vec serves only the divergence engine. Its vectors equal 0.10's to float32 rounding, so a near tie in an
  advisory ranking can come out in the other order.
- A session opened before the update keeps the old engine, so open a new one.
- In the first test project the merge was made before this release, so the table cell is in no canon file and the
  next `/burgess:kg-build` reads §5 again. If its extractor writes the idea as `a-estrella-optimo` again, the build
  will not offer the merge; a merge of the two made with this release keeps both passages.

## 0.37.5 — 2026-12-07

Adding a note and building it no longer makes an edited note be read whole. On 2026-12-07, after the classical-AI
report's build, the first test project's `/burgess:kg-ground` sent 20 waiting ideas back to grounders where a plan made
before the build sent 4. 16 of them woke on paragraphs of a note edited the day before, paragraphs they had been judged
against, and all 20 were recorded unsupported again. Now the plan wakes the same 4 after the build as before it.

### Fixed

- **A note a build read only after an item was judged counts as added since, never as the edited note.**
  - Since 0.37.1 an edited note wakes a waiting item only by the text it gained since the item was recorded. To tell
    an edited note, the engine pairs the notes new to the item's record with the old texts the record lists and no
    usable file has now. It pairs only notes the ledger of sections read knows. When there are more of them than old
    texts gone, it cannot tell which note was edited and reads them all whole.
  - The ledger's knowledge was read as of the plan. In the first test project a note was edited on 2026-12-06, and
    on 2026-12-07 the user added the classical-AI report to the notes and built it. Before the build the ledger knew
    one new note, the edited one, for one old text gone. The build read the report, so the ledger knew two, and both
    were read whole: 16 ideas woke on old paragraphs of the edited note.
  - Now a note counts only if the ledger held some of its text when the item was recorded: a passage a build had
    read by then, or one the ledger's baseline took. A note whose every passage a build read later was added since:
    it is read whole and stands for no old text.
- **Checked** on a copy of the first test project as it stood just before that ground (the ideas as they were, the
  report built), no model: the next `/burgess:kg-ground` wakes 4 ideas instead of 20, c3a, c3d, c3l and c4c, the ones
  the report itself bears on, and no other. The 8 re-examination flags are the same.

### Not changed

- A note a build had read before the item was judged still counts, so a note made usable since by a looser policy
  still makes the engine read every new file whole when it outnumbers the old texts gone, as since 0.37.1.
- The re-examination flags, which never paired notes: they read the text no file held at the previous projection.
- The graph and every verdict. The release changes which waiting items `/burgess:kg-ground` queues, and the items
  `find` lists and a registration's report names, which read the same test.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine, so open a new one.
- In the first test project the 20 ideas were recorded again after that ground, so their records already list the
  report: the fix shows the next time a note is edited and another one is added and built.

## 0.37.4 — 2026-12-07

An idea waiting for a source no longer comes back to grounders because a long note shares three common words with it:
a paragraph must now share a quarter of its words too. In the first test project, the report on classical AI added on
2026-12-07 would have sent 68 of the 120 waiting ideas back to `/burgess:kg-ground`; now it sends 4. The graph report
also says what its «unverified» nodes are, and a build no longer reads an appendix that only lists sources. The
re-examination flags keep their bar of three words, and the report's other appendices are still read.

### Changed

- **A waiting item wakes by its words only where a paragraph shares a quarter of them too.**
  - Since 0.24.4 a usable file an item was not judged against wakes it when one of its paragraphs shares three of the
    item's words. The bar was set on short claims. An idea runs to 24 words, and a 200 KB note holds three of them in
    some paragraph by chance.
  - In the first test project, the user added a 200 KB report on classical AI to the notes on 2026-12-07. Read on a
    copy, the next `/burgess:kg-ground` would have woken 68 of the 120 waiting ideas, each by a paragraph that shared
    three or four common words with it (agente, deja, tarea, aunque…), 9 to 19 % of the idea's words. No wake by words
    had ever ended in a grounding on the field.
  - Now a paragraph must share three of the item's words and a quarter of them, rounded up, so nothing changes for an
    item of 12 words or fewer. The bar holds for a new file and for an edited note's new text (0.37.1) alike. A source
    found for an item still wakes it whatever its words, and an item with no words to test still wakes on any new
    usable file.
  - A registration's report (`comes_back`) lists, for an item that comes back by its words, the words of the paragraph
    that holds the share.
- **A build leaves out a source register and a list of discarded sources, under an appendix's label too.**
  - The same report keeps its sources in «Anexo A. Registro de fuentes», a table of the 155 it cites, long enough to be
    planned in 4 pieces, and in «Anexo C. Fuentes descartadas», the 96 its phases left out with the reason for each.
    A build skipped a source list only when its title was the list's name alone («Fuentes», «Referencias»…), so both
    were planned. The report's first build (2026-12-07, on 0.37.3) gave them five extractors, and each recorded its
    section as holding no claim.
  - Now «Registro de fuentes» and «Fuentes descartadas» name a source list, and any such name may follow an appendix's
    label («Anexo A.», «Appendix B:», «Apéndice 2 —»). The names stay whole: in another test project «Fuentes
    (fichas)», a section of source cards, gave claims in 17 of its 34 pieces. `--all` still plans these sections.
- **The report counts the unverified nodes by provenance.** `GRAPH_REPORT.md` printed «unverified 784» for the first
  test project's nodes, which reads as 784 items still to judge. 664 were concepts a build wrote, which
  `/burgess:kg-ground` never queues (it judges the claims about them, their edges), and 120 were ideas waiting for a
  source. The line now reads «unverified 784 (hypothesized 120, span-present 664)», with a line under it saying what
  each kind is, and `/burgess:kg-view` reports the count that way.
- **Checked** on a copy of the first test project with the report added, read with the field's own index, no model:
  - the next `/burgess:kg-ground` holds 12 items instead of 76: the 4 ideas with a paragraph that holds a quarter of
    their words (c3a, c3d, c3l, c4c) and the same 8 re-examination flags. 116 ideas keep waiting;
  - none of the four earlier field wakes by words would have happened. Catfish woke c3d on 14 % of its words
    (2026-12-06), and the note edit of 2026-12-06 woke c1f and both c5a on 19 to 21 %. All four were recorded
    unsupported again;
  - for 627 of the 682 concepts with a grounded edge, the paragraph one of those edges quotes holds a quarter of the
    concept's words, where three words alone find 636;
  - the report reads «unverified 784 (hypothesized 120, span-present 664)»;
  - the build plan, made before the build, gives 30 sections in 5 waves instead of 35 in 6.

### Not changed

- The re-examination flags keep three words. A flag sends a rejected item to one more look, and the flagged items
  are short: the report's 8 flags hold 23 to 40 % of their items' words, and a quarter would drop one of them.
- The report's other appendices are still read: a traceability matrix, a glossary and a history of corrections. Their
  first build found no claim in them either, but nothing in such a title says what an appendix holds.
- A section the field build already recorded as holding no claim stays recorded: the plan leaves it out as before.
- How a grounder's passages are ranked: the share filters paragraphs and never reorders them.
- The graph and every verdict. The release changes which waiting items `/burgess:kg-ground` queues, the words a
  registration reports for them, the report's count of unverified nodes, and which sections a build plans.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine, so open a new one.
- A report an older version rendered is rendered again by the first read that projects the graph (0.15.1), so an
  existing `GRAPH_REPORT.md` gets the split count by itself.

## 0.37.3 — 2026-12-06

The view `/burgess:kg-view` renders now shows every state the graph holds. An obsolete edge had no key: it was drawn
as an unverified one and pulled its two ends together. A node's verdict had no channel at all, so in the first test
project 8 rejected clichés and compressions looked like the 120 ideas still waiting for a source. Now an obsolete
edge is a brown double line that pulls nothing, a judged node carries a badge in its state's colour, and the report's
legend mirrors the HTML again.
`/burgess:kg-sources find` also says how many waiting items a run left, and its scouts read past a page that only
cites a work.

### Changed

- **An obsolete edge has a line of its own and pulls nothing in the layout.**
  - Since 0.27.0 a claim whose passage left its file can be marked `obsolete`. `projector._live_subgraph` leaves such
    an edge out of every rank, with the failed and rejected ones (`NON_LIVE_STATE_VALUES`). The view knew only the
    failure states, so it drew an obsolete edge dashed grey, as an unverified one, and let it pull its two ends
    together. In another test project, its one obsolete edge was the only dashed line of a graph with no unverified
    edge.
  - Now it is a brown double line, with a legend entry and a checkbox of its own. The layout springs only live edges:
    the engine writes the non-live set into the page, as it writes the failure states.
- **A node's verdict is a badge.**
  - A judged node (a `[diverge]` pin, a cliché, a compression) carries a dot at its upper right in the colour its
    state gives an edge's line: green grounded, red rejected or failed, brown obsolete. An unverified node has none.
    Hovering a node shows its state as well.
  - Through 0.37.2 the view never received a node's state. In the first test project, 4 grounded and 8 rejected
    nodes looked like the 784 unverified ones.
- **The report's legend mirrors the HTML again, and its summary counts the nodes by state.**
  - `GRAPH_REPORT.md` says its legend mirrors the HTML. It lacked 0.15.1's lighter line for an inferred edge, and its
    counts printed «obsolete 1» with no key for it. Both legends listed `hypothesized` among the states, though it is
    a provenance, drawn dotted blue only while an edge is unverified.
  - Now the report's legend has the obsolete line, the node badge and the inferred line, and its summary adds «Nodes
    by epistemic_state», counted over the derived rows the rest of the report reads.
- **`/burgess:kg-sources find` says how many waiting items a run did not look for.** In the field run of 2026-12-06
  the run looked for 6 of the 120 waiting items, and its report never said so. Its totals now give `waiting_total`
  minus the items searched (with a focus, among the items it matches), and the command that looks for one of them,
  `/burgess:kg-sources find <focus>`.
- **A scout reads past a page that only cites a work.** In the same run a scout probed a repository's record of a
  journal paper (its title, its citation and a link, 987 characters), found no sentence of the paper, and gave the
  record as the page to save from a browser. Now, when a probe returns only a citation, the scout probes the work's
  DOI page or its publisher's page, and gives that page, not the record, to save.
- **Checked** on copies of two field projects, rendered by 0.37.3 and opened in Chrome:
  - the obsolete edge is a brown double line, and its two ends no longer sit together;
  - the first test project's 12 judged nodes carry 4 green and 8 red badges;
  - its report reads «Nodes by epistemic_state: grounded 4, rejected 8, unverified 784».
  The two `find` changes are instructions to a model, checked by their text only: no field run has used them yet.

### Not changed

- The graph and every verdict: the view reads the derived layer and writes only its two files.
- The other channels: `authored_by` is the node border, `provenance` the fill and the lighter inferred line.
- `kg_metrics`, whose default shape stays 0.19.0's.
- Which items `find` lists, the three searches a scout owes each, and what leaves the machine.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine, so open a new one.
- A view an older version rendered is rendered again by the first read that projects the graph (0.15.1), so an
  existing `graph.html` gets the new legend by itself. A project with no view gets one from `/burgess:kg-view`.

## 0.37.2 — 2026-12-06

Editing a note no longer sends every rejected claim taken from it back to grounders. Such a claim is now flagged for
another look only when the edit bears on it: the sentence it quotes is gone, the edit wrote new text in the section it
quotes, or the new text shares three of its words. In the first test project, the two-sentence edit of 2026-12-06
flagged the 12 rejected claims quoting that note; now it flags 2, and the next `/burgess:kg-ground` would hold 20
items instead of 30.

### Changed

- **A rejected claim is flagged by an edit of its note only where the edit bears on it.**
  - Since 0.14.4 any change to the file a rejected or failed claim quotes flagged it for re-examination. The claim was
    judged on its sentence and the section around it, and an edit anywhere in the file might have changed that
    section. Telling sections apart was left for when edits proved noisy.
  - They did. The 2026-12-06 edit of «Del LLM generalista…» rewrote a paragraph of one phase and an item of a numbered
    list, and flagged all 12 rejected claims quoting the note. A grounder rejected all 12 again. Ten of them quote
    sections the edit did not touch, and its new text shares no three words of what any of them claims.
  - Now a change to that file flags such a claim when the sentence it quotes is gone, when new text lies in the
    section that holds that sentence (the one its grounder read, and is shown again), or when new text anywhere in
    the file shares three of the words of what it claims, the bar other rejected items are flagged at (0.24.5). On a
    copy of the project the edit flags 2: the claim whose sentence it removed, and the one whose sentence lies in the
    list item it rewrote.
  - A claim flagged this way is judged as before. Its grounder also sees the text its file gained since the rejection
    (0.33.0), and may ground it on a passage that states it.
  - Text deleted from a section, with nothing new written there, flags nothing: the sentence the claim was judged on
    is still there as it was.
- **New text is told by paragraph, list item and table row.**
  - 0.37.1 compared whole paragraphs, and a numbered list with no blank line between its items is one paragraph. In
    the edit above, rewriting one item made the whole 1,602-character list new, and its other items met the
    three-word bar of two more claims with «puede», «ejemplos» and «modelo».
  - Each projection now stores the digests of the units the ledger of sections read uses (0.26.0). On the copy, the
    stored digests and the ledger tell the same new text: the rewritten paragraph and the rewritten item. They flag
    the same 8 other rejected items that 0.37.1 flagged in the field.
- **Measured** on a copy of the first test project with the edit, its index projected from the note as it read before,
  without a model. The next `/burgess:kg-ground` holds 20 items in 2 batches: the last attack's 7 counter-edges, 3
  woken ideas and 10 flagged items (2 claims of the note and 8 others). On 0.37.1 it held 30 in 3, with all 12
  claims. The plan takes under half a second on both.

### Not changed

- A change to another file never flags a claim quoting its own file (0.14.4).
- What a flagged claim's grounder is shown, and the bar of three shared words.
- How an edited note wakes a waiting idea (0.37.1).

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine, so open a new one.
- The derived index stores the new digests from the next projection that writes it: 61 KB for the first test
  project, against 46 KB of paragraph digests. An index written by 0.37.1 holds paragraphs, which tell new text
  another way, so its first projection after a change reads the ledger of sections read instead, and drops them.
- Marks a projection already raised stay until a grounder answers them. In the first test project none is open: the
  ground of 2026-12-06 answered all 20.

## 0.37.1 — 2026-12-06

Editing a note no longer sends most of your waiting ideas and rejected items back to grounders. An edited note now
wakes an idea that waits for a source only by the text it gained since the idea was judged, and flags a rejected item
for another look only by its new paragraphs. In the first test project, rewriting two sentences of one note would have
put 197 items in the next `/burgess:kg-ground`; now it puts 30.

### Fixed

- **An edited note wakes a waiting idea by its new text.**
  - Since 0.24.0 a usable file an idea was not judged against wakes it when one of its paragraphs shares three of the
    idea's words. An edited note is such a file, and the whole note was read, so a paragraph that was already there
    when the idea was judged could wake it.
  - In the first test project, two sentences of the 59 KB note «Del LLM generalista…» were rewritten on 2026-12-06 to
    fix a contradiction about the hidden test set. That edit would have woken 112 of the 120 ideas waiting for a
    source. An earlier pass there re-judged 76 ideas woken this way, and all 76 were recorded unsupported again.
  - Now a note edited since an idea was recorded is read for what is new since then, from the ledger of sections read
    (0.26.0): the paragraphs no build has read yet, in sections a build has read, and those a build read first after
    the record. On a copy of the project the edit wakes 3 ideas: two by the rewritten paragraphs, and one by a table
    row that a build read for the first time after that idea was recorded.
  - A note counts as edited when the idea's record lists its old text. Each such note needs an old version of its own
    among the files the idea was judged against, one that no usable file matches now. Otherwise the note may have
    been added since, or made usable by a looser policy, and every new file is read whole, as before. So is a note the
    ledger holds nothing of, and a newly registered source.
  - A section no build has read yet, such as one you just added, wakes nothing until a build reads it:
    `/burgess:kg-build` comes before `/burgess:kg-ground`.
- **A changed note flags a rejected item by its new paragraphs.**
  - A projection flags a rejected node or span-less edge for re-examination when a paragraph of the changed text
    shares three of its words (0.24.5). That text was the whole changed file: on the copy, the same edit flagged 66
    such items.
  - Each projection now stores the digests of its files' paragraphs, and the next one reads only the paragraphs no file
    held then. A paragraph moved from another note is not new. The edit now flags 8 such items.
  - A claim that quotes the edited note is still flagged by any edit of it, as decided in 0.14.4: 12 on the copy.
- **Measured** on a copy of the first test project with the edit and its derived index, without a model. The next
  `/burgess:kg-ground` holds 30 items in 3 batches: the last attack's 7 counter-edges, 3 woken ideas and 20 flagged
  items. On 0.37.0 it held 197 in 18. The plan takes 0.4 s, against 0.6 s.

### Not changed

- The bar of three shared words, what a grounder is shown, and how a new registered source wakes ideas.
- An edit of a note flags each rejected claim that quotes it (0.14.4).

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine, so open a new one.
- The derived index stores the paragraph digests from its next projection on: 46 KB for the first test project. An
  index written before stores none, so its first projection after a change reads the ledger of sections read instead.
- Marks that a projection under 0.37.0 already raised stay until a grounder answers them. The new rule applies to the
  changes a projection reads from 0.37.1 on. Waking is decided anew at each plan, so it follows the new rule at once.
- In the first test project the index was last written before the 2026-12-06 edit of «Del LLM generalista…». Updated
  before a session projects that edit, the next `/burgess:kg-ground` judges 30 items instead of 197.

## 0.37.0 — 2026-12-05

A mid-size section of your notes that lists many items under `###` headings, such as a catalog of structures or of
tools, is now built item by item, one extractor each, as a long section has been since 0.36.0. Built whole, such a
section gave a few claims from a few of its items. Your next build extracts, once, the items of such sections that no
claim quotes yet, so it launches more extractors than before: 34 in the first test project.

### Changed

- **A section with many subsections is planned at them.**
  - Since 0.36.0 a `##` section of 20,000 characters or more with two or more `###` subsections is built one extractor
    per subsection. A shorter one still went whole to one extractor. In the field, the shorter ones that list many
    items held few claims: «3. Estructuras de representación» (13.4K characters, 10 structures) held 4, «5.
    Herramientas…» (8.6K, 6 tools) 2, and «1. El proceso, fase a fase» (6.3K, 8 phases) 1. The 34 pieces of the same
    note's long §4 hold 2.3 each.
  - Measured on byte copies of four such sections, each arm with a build and a `/burgess:kg-ground`, one run each.
    Built whole with today's extractor, they gave 11 grounded claims, where the field holds 7 edges from them. Built
    one extractor per subsection, they gave 38, with 1 rejected of 39, and 12 attacks against 2. So most of the gap
    is the cut: today's extractor on the whole sections added 4 claims to the field's 7, and the cut 27 more.
  - Per section, whole and cut:
    - the 10 structures gave 4 and 21 grounded claims;
    - the 6 tools gave 1 and 5;
    - the 8 phases gave 3 and 9;
    - a section of four subsections of prose gave 3 and 3.

    The cut pays where a section lists parallel items.
  - Now a `##` section of 6,000 characters or more whose body holds six or more `###` subsections is planned at them
    too, titled «section › subsection». The plan lists it in `long_sections` with the long ones. Under 20,000
    characters a section with fewer subsections stays whole: the one with four gained nothing, and none with five
    was measured.
  - For the four sections, the cut cost $4.08 against $1.53 (build and ground), and $0.11 per grounded claim against
    $0.14.
- **The build line counts the cut sections in one sentence.** The line the plugin shows when a build starts (0.36.3)
  gave each section built piece by piece a sentence of its own, with its file's name. Two or more now share one
  sentence, which counts their pieces and names the first three. For the first test project's next build: «… 34
  sections to extract, in 6 waves of 6 (wave size from the extract_wave_size option). All of them are pieces of 6
  sections built piece by piece, one extractor each: «1. El proceso, fase a fase» (7), «6. Automatizar la
  transición» (2), «Mecanismos por familia» (8) and 3 more.» A plan with one section to extract, changed since it was
  built, now reads «1 section to extract (changed since it was built)», no longer «(1 of them changed since they
  were built)».
- **Checked live**, headless (WSL, Claude Code 2.1.316, Sonnet orchestrator, as in the study), with what the run
  should give declared beforehand: this version's build and `/burgess:kg-ground` on the study's copy of the four
  sections.
  - The plan cut the three lists into 24 pieces and left the section of prose whole: 25 sections to extract in 5
    waves.
  - The plugin showed one line as soon as the plan returned: «Burgess is building estudio.md: 25 sections to
    extract, in 5 waves of 6 (the default wave size). 24 of them are pieces of 3 sections built piece by piece, one
    extractor each: «3. Estructuras de representación» (10), «5. Herramientas e implementaciones de referencia» (6)
    and «1. El proceso, fase a fase» (8).» The orchestrator did not repeat it, and it waited for each wave.
  - 25 extractors wrote 35 claims, all accepted, and 6 pieces were recorded as holding no edge. The ground grounded 34
    and rejected 1, a claim whose target node bundles three needs where its passage names one; the grounder gave a
    lead.
  - The three cut sections gave 32 grounded claims, against 35 in the study's cut arm and 8 built whole. The section
    of prose gave 2.
  - Build $2.15, ground $1.76, no permission denial.

### Not changed

- A section under 6,000 characters, or under 20,000 with fewer than six `###` subsections, is planned as before, and
  so is a long one.
- A `###` subsection is never cut further, and a `####` heading never counts as a subsection.
- What a claim, a span or a verdict is: a piece is a section like any other.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine and commands, so open a new one.
- In a project with such sections built before, the next `/burgess:kg-build` extracts, once, the subsections no claim
  quotes yet, one extractor each. On copies of the field projects (the plan alone, no model):
  - the first test project goes from nothing to extract to 34 pieces of 6 sections, in 6 waves;
  - the notes project and n1 plan as on 0.36.3.

  The «Fuentes» list of «Cómo se desarrolla software…» is now cut into 11 pieces as well, all left out as a reference
  list, as for a long one.

## 0.36.3 — 2026-12-05

A build now tells you what it is building as soon as its plan is ready, before any extractor starts. The plugin
shows that line itself, so it no longer depends on when the model writes it.

### Fixed

- **The plugin says what a build is building.**
  - Through 0.36.2 the build's orchestrator wrote that line in the message that launched the first wave. In an
    interactive session each extractor starts as soon as its launch is written, so by the end of that message the
    first extractors have often reported, and the model answered them first.
  - 0.36.2 asked for the line first even then. Its first field build, an `--again` of nine short sections, still
    answered three reports first («§1 sin nada nuevo (registrada); §2 y §3 escribieron 2 aristas cada una»). It
    said what it was building only in its report, as on 0.36.1.
  - A draft that asked for the line before the first launches was discarded. In four headless checks out of four,
    the line stayed in the model's thinking.
  - Now the engine writes the line into the build's first plan (`announce`). A new hook of the plugin
    (`hooks/build-line.mjs`, after `kg_build_plan` only) shows it to you as soon as the plan returns. It names:
    - the files;
    - the sections to extract, and how many of them changed (or, with `--again`, that the files are read again);
    - the waves, the wave size and where it came from;
    - the pieces of each long section.

    It is in English, like the engine's other messages, for instance «Burgess is building source.md: 7 sections to
    extract, in 2 waves of 6 (wave size from the command line).» `--leads` gets its own line, with its number of
    leads and sections. The progress checks the build makes later show nothing.
  - The instructions tell the orchestrator not to repeat that line. The line that ends each wave's message, naming
    the wave and its sections, stays.
- **Checked live**, headless on Windows (Claude Code 2.1.337, Opus, as in the field), with what the run should give
  declared beforehand: a build of a 7-section test note, `/burgess:kg-build 6`.
  - The line reached the stream once, as soon as the plan returned and 8 seconds before the first launch:
    «PostToolUse:mcp__plugin_burgess_burgess__kg_build_plan says: Burgess is building source.md: 7 sections to
    extract, in 2 waves of 6 (wave size from the command line).» The two progress checks showed nothing.
  - The orchestrator did not repeat it. Its first text named the wave alone («Ola 1 de 2 en marcha: secciones 1 a
    6 de `source.md`.»). It waited for each wave and wrote 16 edges from the 7 sections. $1.31, no permission
    denial.
  - The hook was then changed to exit only once its line is written, since on macOS a write to a pipe can finish
    after the call returns. That version ran under Windows Node on the same kind of input.
  - How the line looks in an interactive session is first seen in your next build. Claude Code keeps it in the
    session's transcript as a hook message, at the moment the plan returned.

### Not changed

- When a wave starts and ends, what the build writes, and what it reports.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- The hook runs on Node, which the plugin already needs to start its engine.
- A session opened before the update keeps the old engine, commands and hooks, so open a new one.

## 0.36.2 — 2026-12-05

A build now says what it is building before anything else, even when its first extractors have already reported by
then, as they often have in an interactive session.

### Fixed

- **The first wave's line comes first.**
  - 0.36.1 put what the build is building into the line that ends the first wave's message: the files, the sections,
    the wave size and where it came from, and any long sections.
  - In an interactive session each extractor starts as soon as its launch is written, and each launch takes about 7
    seconds to write. In the first field build on 0.36.1, five of the first wave's six extractors had reported by
    the time that line was due. The build answered them («Cinco de seis extractores de la primera ola han vuelto»)
    and said what it was building only in its report. The same night's `--leads` run said its line at once, since
    nothing had come back yet.
  - Now the instructions say the line comes first even when extractors have already reported, and that their
    notices are answered after it. `--leads` says its line the same way.
- **Checked live**, headless on Windows (Claude Code 2.1.337, Opus, as in the field), with what the runs should give
  declared beforehand: one build of a 7-section test note with this version and one with 0.36.1. Both said what
  they were building first, and waited for each wave.
  - What this version changes cannot be shown headless. There, a message's launches start together once it is
    written, so no extractor reports before the line. The runs asked for a 30-second pause right after the first
    launches, to let the first extractors report first, as in an interactive session. Claude Code refuses such a
    pause and says not to work around it.
  - So the change is first seen in your next interactive build with more than one wave. $1.39 and $1.11, no
    permission denial.

### Not changed

- When a wave starts and ends, what the build writes, and what it reports.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine and commands, so open a new one.

## 0.36.1 — 2026-12-04

A build now waits for each wave of extractors to report back before it launches the next one, as its instructions
always meant, also when Claude Code runs them in the background. The ground does the same for its grounders, and
looks for hubs to attack only once the last of them has reported. Every command now launches its agents by their
full name, and the build's first wave says what it is building.

### Fixed

- **A wave waits for its extractors' reports.**
  - Claude Code can run an agent in the background: the launch answers at once («Async agent launched»), and the
    agent's report comes later as a completion notice. `/burgess:kg-build` said to «wait for that whole wave to
    finish», and a launch that has already answered seems to satisfy that.
  - In the field builds of 2026-12-03 and 2026-12-04 (Claude Code 2.1.332 and 2.1.336), the build launched later
    sections as soon as earlier extractors reported, never waiting for a wave. It checked its progress only at the
    end, and its report said the sections ran in waves of 6. It also skipped the line on what it was about to build.
    On Claude Code 2.1.330 (2026-11-22 and 11-23) the same instructions waited for each wave.
  - Nothing broke: each launch takes about 7 seconds to write, so no more than two or three extractors ran at once.
    The risk lies in the steps that read the extractors' work. A progress check made while an extractor runs shows its
    section as still to extract.
  - Now the instructions say when an extractor has returned: its result, or its first completion notice. After a
    wave's launches the build ends its message with a line naming the wave, and launches nothing more until the
    whole wave has returned. It checks progress only once every extractor launched has returned. `--leads` waits
    the same way.
- **The first wave's line says what the build is building**: the files, the number of sections, the wave size and
  where it came from, and any long sections. A line asked for before the first launches was skipped in one of two
  checks, and the line that ends a wave's message never was.
- **The ground waits the same way.** Each wave of grounders returns before the next is launched. Hubs are taken
  from a progress check made once the last grounder has returned, so no claim still being judged is counted.
- **`/burgess:kg-eval`, `/burgess:kg-experiment` and `/burgess:kg-sources find`** compute agreement, score the
  judges and show the candidates only once every agent they launched has returned. A judge score taken too early
  drops the prompts whose verdict is not written yet.
- **Agents are launched by their full name** (`burgess:kg-extractor`), as `/burgess:kg-sources` already did for its
  scouts. In the eight headless check runs of 0.36.0 (Claude Code 2.1.316), the bare name in the instructions was
  refused once in each, and launched again with the prefix. In the field every launch already used the full name.
- **Checked live**, headless on Windows (Claude Code 2.1.337, Opus, as in the field), with what the runs should give
  declared beforehand.
  - A 7-section test note at wave size 2, and 13 source cards of the field note, one section each, at wave size 6.
    Each was built once with 0.36.0 and once with this version, and the cards a second time after the line on what
    is built moved into the first wave's line.
  - Every run waited for each wave and launched by the full name. 0.36.0 said nothing before its launches and
    checked progress only at the start and the end. This version named each wave as it launched it, checked
    progress between waves, and, with the revised text, opened with «Voy a construir `fichas.md` (en tu carpeta
    `notas`): 13 secciones, ninguna construida antes, en olas de 6 extractores a la vez (6 lo diste tú en el
    comando), así que son 3 olas».
  - Headless runs cannot show the field's slip. There, a message's launches start together once it is written, so
    no extractor reports while the orchestrator writes its wave. In an interactive session each starts as soon as
    its launch is written, and in the field 4 of 6 had reported by the time the sixth was written. Your next build
    is the first to show the waiting there.
  - A `/burgess:kg-ground` with this version on the cards' 16 claims launched its two grounders as one wave and
    ended its message with a line naming it. When one returned it said it was still waiting for the other. Only
    once both had returned did it check the queue and attack a hub. 12 claims grounded, 4 rejected, and 1
    counter-edge left for the next pass.
  - Builds $1.02 and $1.12 (the note), $1.58, $1.72 and $1.69 (the cards), ground $2.34; no permission denial.

### Not changed

- The wave size and what it bounds, and how many waves a plan counts.
- A command that launches a single agent and needs its report to go on.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine and commands, so open a new one.

## 0.36.0 — 2026-12-04

A long section of your notes, such as a list of source cards under `###` headings, is now built card by card, one
extractor each, instead of by one extractor for the whole list. One extractor over a long list wrote a few claims
from it and left the rest, the cards' caveats included. Your next build extracts, once, the cards of such a section
that no claim quotes yet, so it launches more extractors than before.

### Changed

- **A long section is planned at its subsections.**
  - Through 0.35.2 a `##` section went to one extractor however long it was. In the field, a note's «Fuentes
    (fichas)», 44K characters holding 38 source cards, gave 4 claims from 2 cards and none of the cards' caveats.
    The section then counted as built, because one claim quoted it, so the other cards never came back.
  - Measured on copies of that note: one extractor over the whole section wrote 4 and 6 claims, from 4 cards; the
    same text in three parts of about 15K wrote 6 and 8; one extractor per card wrote 14 claims from 9 of the first
    17 cards, 4 of them caveats, where the others wrote 3 or 4 there and no caveat.
  - Now a `##` section of 20,000 characters or more whose body holds two or more `###` subsections is planned at
    those subsections: each is a section of its own, with its own extractor, titled «section › subsection». Text
    before the first `###` is a section titled as the long one. A file whose only `##` is its title was already
    planned at its `###` subsections; this does the same for one long section.
  - The build names such sections and says how many of their pieces it will extract.
  - A section longer than what Claude Code shows of a tool's answer (about 50 KB) reached its extractor only through
    a file Claude Code saves. Three sections of the field notes were past that (69K, 77K and 101K); cut, no piece of
    them passes 27K.
- **The extractor reads a saved answer whole.** When a section is still too long to show, Claude Code saves the
  answer to a file. The extractor's instructions now say to read that file whole, with `allow_large` when `Read`
  asks for it, and never to extract from the preview. In a check, an extractor did so by itself on a 70K section;
  nothing asked it to.
- **Checked live** on copies of the field note, with what the runs should give declared beforehand: a build and a
  `/burgess:kg-ground` with this version, and the same with 0.35.2.
  - With this version the plan had 40 sections, the 38 cards among them, and every one reached its extractor
    inline (the largest answer was 9,753 characters). The build wrote 30 claims from 21 cards, 7 of them caveats.
    The ground grounded 26 of them. Of the 4 it rejected, 3 named a relation the card does not state and 1 was a
    vague caveat. The adversarial grounder wrote 2 more caveats against one card's findings, left for the next pass.
    Build $3.22, ground $1.82, no permission denial.
  - With 0.35.2 one extractor read the whole list and wrote 4 claims from 4 cards, and no caveat; the ground
    grounded all 4 (and 1 from the synthesis). Build $0.61, ground $0.61.
  - So 5.3 times the build's cost, for 6.5 times the grounded claims from the cards (26 against 4).

### Not changed

- A section under 20,000 characters, or a long one with fewer than two `###` subsections, is planned as before.
- A `###` subsection is never cut further, however long.
- What a claim, a span or a verdict is: a piece is a section like any other.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine and commands, so open a new one.
- In a project with such a section built before, the next `/burgess:kg-build` extracts the cards no claim quotes yet,
  one extractor each. In the field projects that is 33 cards in the notes project and 27 in the first test project.

## 0.35.2 — 2026-12-04

A grounder's lead, the relation a rejected claim's passage states instead, now names the node your graph already has
for its concept, rather than a new id that no build can write the relation to. A lead given before this version
stays as it was; to have one given again, judge its claim again with `--rejudge`.

### Fixed

- **A lead names a node the graph has.**
  - When a grounder rejects a claim because its passage states the relation for another concept (`wrong-node`),
    it gives a lead: the relation the passage does state, which `/burgess:kg-build --leads` writes. Through 0.35.1
    a grounder saw only the claim's two nodes, and its instructions told it to make up a new id for a concept «the
    graph lacks», with no way to see which concepts the graph has.
  - In the field, on 2026-12-04, two grounders gave such a lead for a concept the graph already held under another
    id, with that very relation already grounded. No build could write it as given: the extractor reuses the
    existing node, the relation then repeats one the graph has judged and is set aside, and the lead stayed pending
    in every report.
  - Now a grounder can ask for the nodes that the passage's section names, the same list an extractor gets, and
    names the one for the concept. The engine refuses a lead to a node the graph does not hold until the grounder
    has asked, and a lead naming nodes the graph holds needs no asking.
- **Checked live** on two copies of the field project as it stood with that pending lead, with what the runs should
  give declared beforehand. In each, `/burgess:kg-ground --rejudge` was run on the rejected claim.
  - With this version, the grounder asked for the passage's nodes before giving its lead, found the node the graph
    has for the concept among them, and named it. The claim stayed rejected, and the pending lead went from 1 to 0:
    the relation it names is already in the graph. $1.07, no permission denial.
  - With 0.35.1, the grounder coined yet another new id for the same concept, and the lead stayed pending. $0.86.

### Not changed

- When a lead is given: only with a `wrong-relation` or `wrong-node` rejection.
- A lead to a concept the graph really lacks still names a new id, which `--leads` writes as a new node.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine and commands, so open a new one.

## 0.35.1 — 2026-12-04

The adversarial grounder now writes a limit your notes set against a hub as a counter-edge. The grounders, the
extractor and the annotators already read it that way: an attack does not have to refute. A limit set against
another claim, and a mismatch between two notes, still go in the attack's report, not into an edge.

### Fixed

- **The adversarial grounder reads an attack as the others do.**
  - Since 0.29.1 the annotators, since 0.31.1 the grounders and since 0.34.0 the extractor read `attacked_by` the
    same way. It holds when the text sets a more specific case, condition or claim against a claim, including a
    caveat that limits it, even where the claim still holds elsewhere. The adversarial grounder's whole job is
    writing attacks, yet its instructions still asked for a passage that «contradicts» the hub, and described
    `attacked_by` as a more specific claim that «defeats» a vaguer one.
  - In the field, on 2026-12-04, two attacks on the same hub read the same passages apart. The user's attack wrote
    a gap in the evidence and an audit author's own caveats as two counter-edges. 0.35.0's live check, on a copy of
    the project as it stood before that attack, found the same passages and wrote none, because «neither states
    the opposite of the hub».
  - Now its instructions hold the same rule, in the same words. A limit fails nothing: the adversarial grounder
    marks a claim failed only on a passage that genuinely falsifies it. A limit set against a different claim, or
    one that reaches the hub only through a link between two documents, is still no counter-edge.
- **Checked live** on two copies of the field project as it stood before the user's attack, with what the runs
  should give declared beforehand. One `/burgess:kg-ground` in each.
  - In each copy the hub came back by its new text, as in 0.35.0. This time the adversarial grounder wrote limits
    from the new note as counter-edges: three in one copy and two in the other, where 0.35.0's run on the same input
    wrote none. It marked no claim failed, and both reports kept the mismatch between the two notes out of the
    graph.
  - A second `/burgess:kg-ground` in the first copy judged its three counter-edges. The grounders grounded the gap
    in the evidence and the audit author's caveats, and rejected the third, a general gap in how such claims are
    measured, as not aimed at the hub.
  - $2.55 for the three runs, no permission denial.

### Not changed

- What a counter-edge needs: a verbatim passage that, in its own context, sets itself against the claim it attacks.
- When a claim is marked failed: only on a passage that genuinely falsifies it.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine and commands, so open a new one.

## 0.35.0 — 2026-12-04

`/burgess:kg-ground` now attacks a hub again by itself once a build has read new text that bears on it, such as a
note added after its last attack. Text no build has read yet, and an outside source registered only as evidence,
still bring nothing back. For those, name the hub to ask for a second attack, as before.

### Added

- **A hub is attacked again when new text bears on it.**
  - Since 0.8.0 the adversarial grounder attacks a hub once. A later pass attacks it again only when it gains a
    newer grounded claim. In the field, a hub was attacked on the afternoon of 2026-12-03. Later that day the user
    added a second note whose synthesis bore on it, and built it. None of the note's claims on that passage reached
    the hub: one was set aside as already judged, the next was rejected, and its corrected version went to a
    neighbouring node. So the hub stayed closed, and no pass searched the new note against it.
  - The next day the user asked for a second attack by naming the hub. It wrote two counter-edges from that note.
    Its report named a mismatch between the two notes that no single passage states: one note cites an audit for a
    finding that the other note's card on that audit does not show.
  - Now the plan offers such a hub again once a build has read text that bears on it since its last attack was
    settled. That text is a paragraph a build read for the first time after the attack, in a source that may
    refute, sharing three of the hub's own words, the same bar a new source uses to wake an item. The plan names the
    sections that hold that text, and the adversarial grounder searches them first.
  - A new attack marks the hub again, so it comes back once for each new text.
- **Checked live** with one `/burgess:kg-ground` and no focus, on a copy of the field project as it stood before the
  user's second attack. What the run should give was declared beforehand.
  - The plan offered the hub again, naming the new note's synthesis as the text new since its attack. It left the
    other attacked hub closed.
  - The adversarial grounder was given that section and searched it first. It found no passage that sets itself
    against the hub, so it recorded the attack with its falsifying question and failed nothing. Its report named the
    mismatch between the two notes again.
  - The last plan left both hubs closed. $1.04, 71 s, no permission denial.
  - This run's adversarial grounder turned down the two limits that the user's attack wrote as counter-edges that
    morning: by its reading, a limit that does not state the opposite is no counter-span. Unlike the instructions of
    the grounders, the extractor and the annotators, its own do not yet say that an attack does not have to refute.
    That is left for a change of its own.

### Not changed

- A focus still asks for a second attack on the hubs it names, with new text or without it.
- What a counter-edge must be. Its span, in its own context, must set itself against the claim it attacks. A
  mismatch between two documents stays in the attack's report.
- While a hub's counter-edge waits for a verdict, the hub stays closed, new text or not.

### Known limits

- Text no build has read has no time on record, so it brings nothing back. Build first, then ground.
- An outside source registered only as evidence is never built, so it brings nothing back either.
- Text a build reads for the first time counts as new even when it was already in the file before the attack, as in
  a section no build had read. Such a hub is attacked once more for nothing new, and that attack marks it again.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine and commands, so open a new one.
- In a project whose builds have read text bearing on a hub since that hub was attacked, the next
  `/burgess:kg-ground` attacks that hub again.

## 0.34.1 — 2026-12-03

One fix from the first field use of `/burgess:kg-build --again` on 0.34.0: a long section is no longer sent twice
to its extractor. The field's section that prompted it is still too long for one answer, even sent once, so its
extractor still reads it from the file Claude Code saves.

### Fixed

- **`--again` sends a section's text once.**
  - Since 0.26.0 the extractor of a section read again gets the section's text and, beside it, the paragraphs no
    earlier extraction read. Under `--again` that is every paragraph, so the section went to the extractor twice.
    For the field note's source cards, 44 KB, the answer came to about 95,000 characters, more than a tool may
    return: the extractor got an error instead of its section and had to read the answer back from the file
    Claude Code had saved. It managed, in the field and in 0.34.0's live check, but with extra steps.
  - Now, when every paragraph of the section is new, as always under `--again`, the engine says so instead of
    repeating them, and the extractor reads the section's text as the new text. A section with only some
    paragraphs new still gets those listed, as before.
- **Checked live** on a copy of the field project, with what the run should give declared beforehand:
  - `--again` on the field note read its three sections in one round, and no extractor wrote again a claim it had
    already written.
  - The source cards' answer went from 94,880 characters to 50,062: the text once, plus the claims already written
    and the concepts it names. That is still past the limit of the Claude Code used for the check (2.1.316, on
    WSL), so its extractor again read the answer from the saved file, against what was declared.
  - A second check on Windows (Claude Code 2.1.336) sent answers of other sizes. One of 45,695 characters reached
    the model whole, and one of 50,030 was saved to a file, so the field's section does not fit there either.
  - So under `--again`, a section now reaches its extractor whole up to about twice the length that did through
    0.34.0, but not the field's section.

### Not changed

- What the extractor writes from a section read again: the claims its new text states, and none it already wrote.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine and commands, so open a new one.

## 0.34.0 — 2026-12-03

The extractor now writes a limit your notes set against a claim as an attack when the passage names both, as the
grounders already judge it, and `/burgess:kg-build --again <file>` reads again the sections of that file an extractor
found nothing to write in. A caveat that limits a claim without naming it is still left to the adversarial grounder.

### Added

- **A limit set against a claim is written as an attack.**
  - Since 0.29.1 the annotators who measure the extractor, and since 0.31.1 the grounders, read `attacked_by` this
    way: it holds when the text sets a more specific case, condition or claim against a claim, a caveat that limits
    it among them, even where the claim still holds elsewhere. The extractor's instructions never said so. They kept
    the relation table alone, whose example says that a more specific claim «defeats» a vaguer one.
  - In a field build, a new note closed with a list, under its own header, of the evidence against its claims and of
    their limits. Its extractor wrote nothing from that list and marked the section as holding nothing to write. The
    extractor of the same note's source cards wrote none of the limits each card ends with either.
  - Now the extractor's instructions hold the same rule, in the same words as the annotators' and the grounders'.
    They also say that a list of limits or evidence set against a claim is not, for being a list, a section with
    nothing to write.
- **`--again` reads again the sections an extractor found nothing to write in.**
  - A section an extractor found nothing to write in is marked, and no build reads it again while its text and the
    pack's types stay the same. So a change in what the extractor writes, like the one above, never reached such a
    section: `--again` read only the sections that already had claims.
  - Now `/burgess:kg-build --again <file>` reads them again too, whole, under the extractor's current instructions.
    A section the build leaves out anyway (a reference list, a publisher's back matter) stays out, unless `--all`
    comes first too. When the new read finds nothing again, the section is marked again. When it writes a claim,
    the section counts as built.
  - The build says how many of the sections it read again were such sections, and what their extractors did. The
    reason the earlier extractor gave for the mark is not shown to the new one.
- **Checked live** on copies of the field project and on a short note made up for the test, with what each run should
  give declared beforehand.
  - On the field note, `--again` read both marked sections again. The new read of the synthesis found a claim the
    first one had missed (the two practitioners' studies, given as evidence that an outdated claim, not a lie, is the
    common case), and the next `/burgess:kg-ground` grounded it. The extractor's old instructions found it too, so
    reading the section again is what brought it back.
  - The new rule wrote no attack from that note. The synthesis's lists set figures and caveats against rates the
    graph holds no node for, or limit a claim without naming it, and the extractor still left them out. During that
    ground the adversarial grounder wrote three of them as counter-edges, which wait for the next one.
  - On the short note, where each limit shares its sentence with the claim it limits, the new instructions wrote
    three attacks: a study's scope, a cost, and a case where the claim fails. The old ones wrote none of them.

### Not changed

- A plain `/burgess:kg-build` still skips a marked section until its text or the pack's types change.
- What the grounders and the annotators read is unchanged.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine and commands, so open a new one.
- To have a section marked under the old instructions read under the new ones, run
  `/burgess:kg-build --again <its file>`. It reads the file's built sections again too, so it costs one extractor per
  section of the file.

## 0.33.0 — 2026-12-03

A rejected claim can now be grounded on a sentence its file gained after the rejection. The rules for a new verdict
do not change.

### Added

- **A sentence you write after a rejection reaches the rejected claim.**
  - A rejection judges the sentence the claim was extracted from. When you then write, elsewhere in the same file,
    the sentence that does state the claim (a caveat next to the figure it is about, say), nothing could pick it up.
    The grounder that judged the claim again because its file changed saw only the claim's own section, so it never
    saw your sentence and rejected the claim again on the old one; and an extractor cannot write a judged claim a
    second time. In a field run, a grounder's report asked for exactly such a sentence, and the next pass rejected
    the claim again.
  - Now the grounder of a rejected claim sees the paragraphs its file gained since the rejection, whether the claim
    comes back because the file changed or because you named it with `/burgess:kg-ground --rejudge`. "Since the
    rejection" counts from the verdict that rejected it, so a later pass that kept the rejection without seeing your
    sentence does not hide it.
  - When one of those paragraphs states the claim, the grounder grounds it there. That overturns another grounder's
    rejection on a sentence nobody judged, so a second grounder, launched in the same pass, confirms it or rejects
    the claim again. Once confirmed, the claim cites your sentence, and the one it was rejected on stays in its notes.
  - The report lists each such claim and what became of it.
- **Checked live** on a copy of the field project, with the outcome of each claim declared before the run: the field
  claim was grounded on the sentence written next to the figure, confirmed by a second grounder in the same pass,
  and now cites it. A control, a sound rejection whose file gained a related sentence that does not state it, was
  rejected again. Nothing else in the graph changed.

### Not changed

- **A sentence right after the claim's own**, which completes it where it stands, and a sentence in another file of
  your notes, are judged as before. So is a claim that is not rejected, and a rejected claim whose own sentence you
  rewrote, which already moves to the new wording (0.27.0).
- **A rejection is still never turned into a claim waiting for a source.**

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine and commands, so open a new one.
- A rejected claim whose file already gained the sentence that states it, and that a pass has rejected again since,
  comes back with `/burgess:kg-ground --rejudge <its id>`, or the next time its file changes.

## 0.32.0 — 2026-12-02

`/burgess:kg-ground --rejudge` judges a rejected claim again too, when you name it. The rules for a new verdict do not
change.

### Added

- **A rejected claim can be judged again.**
  - A rejection is given under the rules of its day, as a grounding is, and the rules have moved under some: since
    0.29.7 the reason a text gives for its own hypothesis grounds it, and since 0.31.1 a limit the source sets
    against a claim is an attack. A rejected claim was judged again only when its own file changed or a new source
    bore on it, so a rejection given before such a rule stood for good. Each field project holds one.
  - Now `/burgess:kg-ground --rejudge <edge ids>` takes a rejected claim too, by its id only: `before=<date>` still
    takes grounded claims alone, because a rejection is the graph's memory of what does not hold, and you choose
    which to look at again. A refuted claim is not taken, nor a rejected claim into a node that was itself rejected,
    nor one whose sentence lies only in sources your project does not accept, and the command says why for each one
    it skips.
  - Its grounder judges it as if it were new, without the reasons of the rejection and without the edge it pointed
    to instead. It rejects it again, and the rejection stands, with the edge this grounder points to or none; or it
    grounds it, and a second grounder, launched in the same pass, either confirms that (the claim is live again) or
    rejects it (the rejection stands).
  - A rejection is never turned into a claim waiting for a source: that would erase the graph's memory of what does
    not hold, which the engine protects. A rejected claim whose only statement is a report of another work is
    rejected again, with a note that says so.
  - The report lists every rejected claim judged again and what became of it, and says of any rejection it asks you
    to check that `--rejudge <its id>` judges it again.
- **Checked live** on copies of both field projects, with the outcome of each claim declared before the run: both
  field rejections were grounded, each confirmed by a second grounder in the same pass, and the notes project's one
  stopped pointing to the edge its rejection had named. Four rejections kept as controls were rejected again, each
  pointing to the same edge as before. Nothing else in either graph changed.

### Changed

- **Why `--rejudge` skips a claim.** A claim that was not grounded was skipped for that reason alone. Now the
  command says what it is: unverified (the pass judges it anyway), refuted (the claim that refutes it still stands,
  and `--rejudge <its id>` judges that one), or obsolete (it comes back with its sentence).

### Not changed

- **What a new verdict needs**, and what `--rejudge` does with a grounded claim (0.31.0).
- **The two field rejections** stay rejected until you name them in `/burgess:kg-ground --rejudge`.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine and commands, so open a new one.

## 0.31.1 — 2026-12-02

One rule for the grounders, from the first field use of `/burgess:kg-ground --rejudge before=`: an attack does not
have to refute. The annotators have read an attack this way since 0.29.1.

### Fixed

- **A limit the source sets against a claim is an attack, for the grounders too.**
  - Since 0.29.1 the annotators who measure the extractor read `attacked_by` this way: it holds when the passage
    sets a more specific case, condition or claim against the claim, a caveat that limits it among them, even
    though the claim still holds elsewhere. The grounders had grounded such counter-edges, and the adversarial
    grounder's instructions let a counter-edge challenge a claim without refuting it. But the rule went into the
    annotators' instructions only. The grounders kept the relation table alone, whose worked example says that a
    more specific claim «defeats» a vaguer one.
  - In the first sampled `--rejudge` in the field (2026-12-02, on the notes project: 20 of its 198 grounded claims),
    19 stood and one counter-edge drawn from a caveat was rejected. The first grounder held that its passage names
    something narrower than the claim's node; the second confirmed the rejection because the passage «does not say»
    that the attacker defeats the claim. A rejection is kept for good, and no command judges a rejected claim
    again.
  - Now the grounders' instructions hold the annotators' rule in the same words: such an edge is grounded, since
    whether the attacker defeats or refutes the claim is not what `attacked_by` asserts. It is still rejected as
    the wrong relation when the passage relates the two another way (the attacker supports the claim, explains it,
    or is a part of it), and each end must still be the concept its passage names.
- **Checked live** in WSL, with two independent passes over two copies of the notes project as it stood before
  the field pass. Nine claims, with the outcome each should get declared before the run:
  - The field case was grounded in both passes. In one, its first grounder rejected it again as naming something
    narrower than the node, and a second grounder declined that, reading the caveat as a limit set against the
    mechanism. No grounder rejected it for not defeating the claim.
  - Six counter-edges built on limits the notes state were grounded again in both passes.
  - Two new edges written as attacks were rejected as the wrong relation in both passes, each with the edge its
    passage does state. One rests on a passage that supports the claim, the other on a threat the passage says
    the mechanism resolves.
  - The passes agreed on all nine claims, and all eighteen outcomes were as declared. No tool call failed and no
    permission was refused.

### Not changed

- **What the extractor writes.** The rule sits after the relation table that the extractor, the grounder and the
  annotator share, not in it, so the extractor reads what it read before.
- **Verdicts already given.** The rule applies to the verdicts given from now on, the claims judged again with
  `/burgess:kg-ground --rejudge` among them. A rejected claim, the field case included, is judged again only when
  its own file changes or a new source bears on it.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine and commands, so open a new one.

## 0.31.0 — 2026-12-02

`/burgess:kg-ground --rejudge` judges grounded claims again under the grounders' rules as they read now. The rules
for a new verdict do not change.

### Added

- **A grounded claim can be judged again.**
  - Each verdict is given under the rules of its day, and the rules keep changing: since 0.29.5 a passage that only
    reports another work's finding supports nothing, and since 0.29.6 what a cited result shows waits for that work.
    Those releases changed new verdicts only, because nothing judged a grounded claim again unless its sentence
    left its file. A claim grounded before them kept its verdict, and if today's rules would leave it waiting for a
    source, the only verdict left to give it was a rejection, which bars it for good.
  - Now `/burgess:kg-ground --rejudge <edge ids>` has the claims you name judged again, and
    `/burgess:kg-ground --rejudge before=<YYYY-MM-DD>` the claims grounded before that day: 20 of them, the same 20
    for the same day, unless you add `all`. A claim a person grounded, or whose sentence left its file, is not
    taken, and the command says why for each one it skips.
  - Its grounder judges it as if it were new, without the reasons given for its earlier verdict. It grounds it
    again, rejects it, or, when today's rules leave it waiting for a source, takes its grounding back: the claim is
    unverified again and waits for that source, as a new claim would, instead of being rejected.
  - A rejection or a taken-back grounding waits for a second grounder, launched in the same pass, which confirms it
    or grounds the claim again. When one grounder rejects it and the other takes its grounding back, the claim
    waits for a source.
  - The report lists every claim judged again and what became of it. A pass that stops early leaves the rest for
    the next `/burgess:kg-ground`.
- **`kg_rejudge`**, the engine's 48th tool, and `rejudge` in the grounding plan and in a grounder's view of an item.
- **Checked live** on a copy of the reviewed-papers project: of nine groundings judged again, four rested on
  passages that only report another work, and now wait for those works; one was rejected, since its passage gives
  a predictor, not a stand-in measure; four stood, the two controls among them. A second grounder confirmed each
  changed verdict in the same pass.

### Fixed

- **`/burgess:kg-ground` says what waits for a source.** When it counted the items waiting for a source, it called
  them pinned ideas; since 0.22.0 claims wait too.

### Not changed

- **What a new verdict needs.** The grounder's rules are the same; they now also say what to do with a claim judged
  again.
- **Rejected and refuted claims** stay negative memory: a rejected claim is judged again only when its own file
  changes or a new source bears on it.

### Upgrading

- No dependency changed, so the engine's venv is not rebuilt.
- A session opened before the update keeps the old engine and commands, so open a new one.

## 0.30.0 — 2026-12-02

`/burgess:kg-build` asks whether to merge one concept that two extractors of the same wave wrote under two ids. No
verdict rule changes.

### Added

- **The build asks whether two nodes are one concept.**
  - The extractors of one wave read their sections before any of them writes, so none of them sees what the others
    write, and two of them can write one concept under two ids. Both end-to-end runs did: the demo's sections 2 and
    6 gave `span-present` («Span-present») and `span-present-provenance` («Span-present provenance»), and nothing
    offered to merge them. A later reading even wrote a duplicate claim under the second id.
  - Now the engine notes, at each extractor's write, every node it creates under a name near-identical to a node
    another extractor wrote after the first one read its section. The build's report lists those pairs, each with
    both labels, types, what each node is and how many edges it has, and asks which to merge, with the reply to
    type («Fusiona 1 y 3», «Ninguna»). It waits for the answer and merges only the pairs named. A pair left out
    stays as two nodes, and no later build offers it again.
  - Near-identical means the same words, singular or plural, but for at most one more word in the longer name, and
    a one-word name matches only a one-word name. The two types must be ones a merge accepts. A node an extractor
    could see when it read its section is never paired with its own: keeping them apart was its choice. On the four
    field graphs the rule finds the pair of both end-to-end runs and one more, `recuperacion` and
    `recuperacion-hibrida`, written two seconds apart by a build of 2026-11-07, and nothing else two extractors of
    one wave wrote.
  - `--leads` does the same for the new ends its extractors write.
- **`kg_build_plan` carries `planned_at`**, and a later plan given it as `since` lists `possible_duplicates`.
  `/burgess:kg-build` may now call `kg_merge`, on the user's answer only.
- **Checked live** on a copy of the end-to-end notes: two extractors of the first wave wrote `span-present` and
  `span-present-provenance` once more, the report asked about that one pair, and «Fusiona 1» merged them.

### Not changed

- **The extractors' instructions.** An extractor still creates a new node when in doubt; the comparison is the
  engine's, after the write.
- **Pairs the rule does not see:** one concept under two unrelated names, and two nodes from different builds.
  `/burgess:kg-ground` still asks about a merge when a grounder names a pair.

### Upgrading

- No dependency changed, so the engine's venv is not rebuilt.
- A session opened before the update keeps the old engine and commands, so open a new one.

## 0.29.9 — 2026-11-30

Two fixes to `/burgess:kg-experiment`, found while running it twice on the reviewed-papers field project: a second
run in one project starts blind again, and the graph arm answers each prompt from that prompt's context only. No
verdict rule changes.

### Fixed

- **A second run no longer sees the first run's answers.**
  - The subagent that writes the ideas saves them, and two drafts on the way, at the same three paths on every run.
    Claude Code lets an agent overwrite a file only after reading it, so in a project where the experiment had run
    before, the next run's writer would first read the previous run's answers, every arm included. The check of its
    writing order compares when and what the files were written, so it could not see that read.
  - Found on 2026-11-30, before repeating a judged run on the reviewed-papers field project: the paths still held
    the first run's answers, and they were moved away by hand before the second run started. Through 0.29.8 nothing
    cleared them. A repeat on 2026-11-11 escaped only because that session deleted them with the shell, which the
    command has not used since 0.28.0. No result recorded so far was affected.
  - Now the run's start clears those paths. A file identical to the copy kept under its run's name is removed, since
    nothing is lost. Any other, from a run that never reached its score, is renamed after the new run. The start
    says what it did, and a file it cannot move stops the run.
- **The graph arm answers each prompt from that prompt's context only.**
  - The rag arm has always answered each prompt from that prompt's own passages, and the graph arm gets the same
    2000 tokens of context per prompt. The writer's instructions never said the same for the graph arm, and in the
    second run it reported a few graph answers built on what the graph had returned for another prompt: more
    context than the comparison means that arm to have.
  - Now its instructions say so in the graph pass, the table of conditions, the worked example and the final
    self-check. Looking up the rejected claims to keep clear of them is still allowed.

### Experiment record

- `docs/fusion/EXPERIMENT.md` records both judged runs on the reviewed-papers project. The blind judges ranked the
  graph arm above flat retrieval in 9 and then 8 of 12 prompts, where the notes project gave 3 and 3, and above no
  context in 11 and 10. Neither run reaches the declared 10 of 12 against retrieval, so there is still no verdict
  either way. The record lists the caveats, the graph arm's extra context among them.

### Upgrading

- The engine's venv is rebuilt once, in the first session after the update. Since 0.29.8 `pyproject.toml` has
  raised the minimum versions of two dependencies: PyYAML to 6.0.4, and anthropic, used only by the backend extra,
  to 2.14.0. That first session takes a little longer to connect.
- In a project where `/burgess:kg-experiment` already ran, the next run's start moves that run's answers off the
  writer's paths and says where they went. Nothing to do.
- A session opened before the update keeps the old engine and commands, so open a new one.

## 0.29.8 — 2026-11-29

One more bot check that the engine refuses, found in a field search on 0.29.7: OpenReview's. No verdict rule
changes.

### Fixed

- **OpenReview's bot check is refused like the others.**
  - Since 0.23.1 the engine refuses a page that is a site's bot check rather than the document (`fetch-blocked`),
    both when you add a source and when a scout reads a candidate. It knows one by its whole title or, on a page
    under 2000 characters, by its words.
  - On 2026-11-29, while looking for a reviewed copy of a paper that the reviewed-papers field project was waiting
    for, the paper's OpenReview page answered the engine with OpenReview's check, from WSL and from Windows alike:
    "Verifying your browser | OpenReview", in 179 characters. The title ends in the site's name, so it is not a
    whole title the engine knows, and none of its words were among the ones the engine looks for. A preview showed
    the check as the page, ready to be registered as a source.
  - Now "verifying your browser" is one of those words. The preview refuses the page and gives the way around:
    open it in your browser, save it as an `.html` file and add that file. A scout's read of the page fails the
    same way and is logged. A longer page that only mentions those words is still read.
- **Checked live** against OpenReview itself, on that paper's page, by calling the engine's preview and a scout's
  read on a throwaway project, in WSL and with the Python of the Windows install. With the installed 0.29.7, on
  Windows, the preview answered `ok: true` for the 179-character check, and the read returned the page with no
  passage. With 0.29.8, in both places, both refused it as a bot check, with the hint, and nothing was written to
  the evidence.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine and commands, so open a new one.

## 0.29.7 — 2026-11-29

One rule for the relation table, from a field pass on 0.29.6: the reason a text gives for its own hypothesis
grounds that hypothesis, and an expectation is still no effect. And one line for `/burgess:kg-ground`, from its live
test: it no longer offers `--reexamine` for a grounded claim.

### Fixed

- **The reason a text gives for its own hypothesis grounds it.**
  - Since 0.29.0 the relation table has said that a hypothesis or an expectation states no effect, so it gets no
    `increases` or `decreases` edge. It did not say what the reason a text gives for its hypothesis states.
  - In a field pass on 0.29.6 (2026-11-29, on the reviewed-papers project), a grounder rejected the reason a paper
    gives for one of its hypotheses, holding that an expectation is no evidence that the effect holds. It called
    this its one close call and rejected because unsure. An earlier pass had grounded the reason the same paper
    gives for its other hypothesis, as a reason to expect it. A rejection is kept for good, so the two verdicts
    would have stayed apart.
  - Now the relation table that the extractor, the grounder and the annotator share says it: the reason is
    `grounds`, to the hypothesis as the text states it, and it states no effect. A hedge such as «might» or «we
    expect» marks a hypothesis, not a missing reason, and a premise the text takes from the works it cites can be
    its reason. An effect edge on an expectation is still unsupported, and what the text's results later show is
    another claim.
  - `/burgess:kg-ground` lists the edges grounded this way, with their hypothesis, so you can tell a text's
    argument for what it sets out to test from what it found.
- **`/burgess:kg-ground` no longer offers `--reexamine` for a grounded claim.**
  - In the live test below, one pass's summary marked a grounded claim for a second look and offered
    `/burgess:kg-ground --reexamine` with the claim's id to have it judged again. `--reexamine` brings back nodes
    only, so that call would have judged nothing.
  - Now the command says so. A grounded claim is judged again only when its passage leaves its file, so for a
    grounding it lists for you to check, it says that the verdict stands.
- **Checked live** in WSL, with two independent passes over two copies of the reviewed-papers field project.
  Nine of its claims were written again as unverified, two of them new, and the outcome each should get was
  declared before the run.
  - Both passes grounded the reason the paper gives for its novice hypothesis, the claim the field pass had
    rejected. They grounded the reason for its expert theory and the survey's expectation about a harder benchmark
    too.
  - Both grounded the paper's argument that rests on a cited finding, and both left that finding, written as a
    claim of its own, waiting as a report of the cited work.
  - Both rejected an effect claim that rests only on the paper's expectation, and a claim that ties the reason to
    the bare concept of frustration instead of the hypothesis.
  - The paper's own two results were grounded in both passes.
  - The passes agreed on all 9 claims, and all 18 outcomes were as declared. Each pass listed the claims grounded
    as a text's reason for its own hypothesis, with the hypothesis.
  - No tool call failed and no permission was refused.
  - The line about `--reexamine` was added after the run, so it was not checked live.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- Claims already judged keep their verdicts: the rule applies to the verdicts given from now on. A rejected claim
  is judged again only when its file changes.
- A session opened before the update keeps the old engine and commands, so open a new one.

## 0.29.6 — 2026-11-29

One rule for the grounders, from the first field pass under 0.29.5: where a report ends in a passage about a cited
method. A description of how the method is built counts as the text's own; what its results show is a report.

### Fixed

- **A passage about a cited method: its design counts, its results are a report.**
  - 0.29.5 made a passage that reports what another work found support nothing. It did not say what to do with a
    passage that describes a cited method.
  - In the first field pass under 0.29.5 (2026-11-29, on the reviewed-papers project), one grounder grounded a
    survey's descriptions of three cited methods, while another grounder in the same pass recorded two more as
    reports. A claim the 0.29.5 live test had recorded as a report was grounded there. And an inference about what
    a cited study's result demonstrates was grounded as the survey's own argument.
  - Now the grounder tells the two apart. How a cited method is built, and what its design lets it do, is the
    text's own account, judged like any claim: the method's description is enough to check it. That the method
    works, or what a cited result shows or suggests, is the cited work's finding: the claim waits for that work,
    recorded with the note `reported: <the work>`. What the text decides, recommends or treats with caution
    because of a cited result is still its own argument.
  - The adversarial grounder draws the same line. `/burgess:kg-ground` lists the claims grounded on a passage that
    describes a cited method, with the method, so you can check where the line was drawn.
- **Checked live** in WSL, with two independent passes over two copies of the reviewed-papers field project.
  Fourteen of its claims were written again as unverified. The outcome each should get was declared before the
  run, and four of them were marked as gray cases.
  - Both passes grounded the survey's descriptions of five cited methods. In the field, one grounder had grounded
    three of them, and another had recorded two as reports in the same pass.
  - Both passes left the four claims that rest on what a cited result shows waiting as reports. Two of them are
    the inferences grounded before as the text's own («it demonstrates that…», «These results suggest that…»).
  - The survey's caution drawn from an audit it cites was grounded in both passes, and so were the texts' own
    result and argument.
  - The two passes agreed on 13 of the 14 claims, and 27 of the 28 outcomes were as declared. The one split was a
    gray case: «This dual-model architecture ensures … semantic plausibility». One pass grounded it as a design
    and listed it as its least certain grounding; the other recorded it as an outcome.
  - Each pass listed the claims grounded on a cited method's description, with the method.
  - No tool call failed and no permission was refused.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- Claims already judged keep their verdicts and records: the rule applies to the verdicts given from now on. A
  claim recorded as a report waits as before, and a pass with that claim as its focus offers it again.
- A session opened before the update keeps the old engine and commands, so open a new one.

## 0.29.5 — 2026-11-29

Two rules for the passage a grounder reads, from phase 3 of the field test, and one change in the engine so that
the second can be followed. A grounder now grounds a claim whose span stops one sentence short, and never grounds
or refutes one on an outside text's report of another work.

### Fixed

- **A relation the next sentence completes is grounded on the two sentences.**
  - An extractor's span can stop short: it states a finding, and the sentence next to it says what the finding
    supports («… In summary, …»).
  - In phase 3 (2026-11-22) one grounder grounded such a claim on the two sentences, and another rejected the same
    pattern because the relation lay outside the span. The grounder's contract did not say which was right.
  - Now the grounder judges the passage, not where the span was cut. When the span and the sentence right before
    or after it state the relation together, it grounds the claim with those two sentences, copied word for word,
    as its support, and the claim keeps its own span. A next sentence that states another claim, such as what the
    authors recommend, completes nothing.
- **A passage that reports what another work found supports nothing.**
  - A source vouches for what it was in a position to know: its own data, results, analysis and argument. A
    passage of a registered outside text that attributes a finding to another work («Lee et al. (2021) found…»)
    says only that the work says so. Related-work and background sections are made of such passages.
  - In phase 3, five claims were grounded on related-work passages of two reviewed papers that only reported the
    works they cite, one of them a preprint, whose finding thus counted as reviewed. Through 0.29.4 only the second
    grounder that confirms a held verdict was told that such a sentence is no support.
  - Now no grounder grounds or refutes a claim on such a passage, whatever the text's level and role. The claim
    stays unverified and is recorded as waiting for the work it was reported from, with the note `reported: <the
    work>`. It is never rejected: a rejection would say that no source states it, and the cited work does. What
    the text asserts itself still counts: its own results, a trend it finds across the works it cites, its own
    argument. Your own notes are not concerned. A generated proposal keeps its own rule: with no other support it
    is rejected, and the note names the work.
  - The engine took no such record through 0.29.4: a claim whose passage the project accepts had to get a verdict.
    It now takes one for an edge whose span lies in a registered outside text, with a note that names the work. A
    span in your notes never qualifies.
  - `/burgess:kg-sources find` shows that note to its scouts, who look for the reported work first. Once you
    register it at a level the project accepts, the next `/burgess:kg-ground` judges the claim on the work itself.
  - `/burgess:kg-ground` lists the claims recorded this way, with their works, and the claims grounded on a span
    and the sentence next to it.
- **Checked live** on a copy of the reviewed-papers field project of 2026-11-22, in WSL. Fourteen of its claims
  were written again as unverified, with the outcome each should get declared before the run.
  - The two claims of the «In summary» case were grounded on the span and its next sentence. The two whose next
    sentence says something else were rejected.
  - Four claims stated only in passages that report a cited work (three in related work, one in the survey),
    Peng et al. (2023) among them, were recorded as waiting for the work they report, and none was rejected for
    it. A fifth was rejected for its relation, as declared: the passage states a predictor, not a proxy.
  - The papers' own results and the survey's own argument were grounded.
  - Two outcomes differed from what was declared, both grounded as the text's own argument. The survey's caution
    drawn from an audit it cites, grounded with the sentence before it: reading the passage confirms it. And a
    hedged inference in a related-work paragraph («These results suggest that…»), which the command itself
    listed for you to review.
  - No tool call failed and no permission was refused.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- Claims already grounded keep their verdicts: the rules apply to the verdicts given from now on, and no command
  judges a grounded claim of the extractor again. In a project built from outside texts, such as one on reviewed
  papers, the next pass may leave more claims waiting for the works their passages cite.
- A session opened before the update keeps the old engine and commands, so open a new one.

## 0.29.4 — 2026-11-29

One line of the `/burgess:kg-eval` log that the live test of 0.29.3 found too long, fixed in the command's text and
in the engine. No verdict rule changes.

### Fixed

- **A `/burgess:kg-eval` entry's `iterations` holds the refinements alone.**
  - That line of the entry says what was refined in a development checkout, or recommended in an installed copy,
    or `none`. Since 0.28.1 the engine records a text that begins with `none` as that word alone.
  - In the first live test of 0.29.3 the session wrote 545 characters there instead, beginning "No refinement
    made: precision 0.88 is above target, so no pass ran. Noted for later: …". The rule for `none` does not catch
    that, so the entry kept them all: the precision and the passes, which the entry already states, and notes on
    two single errors.
  - One of those notes came from the command itself. For an error whose rule the contract already states, step
    4.4 said to "record" that, and in this command recording means the log. The Windows field text that 0.28.1
    cut down to `none` carried such a note too.
  - Now step 4.4 says to tell you that in the summary, never in the log. The Record step says to name each
    refinement in a few words, its file, its rule and the writer it is for, and that the rest goes to you: the
    reasons, the precision, the errors whose rule is already stated, and in a development checkout a refinement
    found but not made. The summary names such a refinement.
  - The engine refuses an `iterations` text longer than 300 characters, unless it begins with `none`. It says
    why and appends nothing, and the session passes a shorter text. It refuses rather than cuts, so which words
    to keep stays the session's call.
- **Checked live** on a copy of the end-to-end project of 2026-11-25, in WSL, in the case of the 0.29.3 text: a
  development checkout, one pass, precision 0.88 above target. The session passed `none`, and the entry reads
  `1 (none)`. The summary told you that the rule both errors break is already stated. No tool call failed and no
  permission was refused. The text was short, so the engine's refusal did not come up; the tests cover it.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine and commands, so open a new one.

## 0.29.3 — 2026-11-28

One step of `/burgess:kg-eval` that reached for the shell in the live test of 0.29.2, fixed in the command's text.
The engine's code does not change, and no verdict rule does.

### Fixed

- **`/burgess:kg-eval` searches its contract with the `Grep` tool or `Read`, never through the shell.**
  - Before it recommends a refinement, the command reads the plugin's current contract, which it copies into the
    run's folder inside your project. It has run no shell since 0.28.0, and it declared only `Read` for files.
  - Some builds of Claude Code have no `Grep` tool and tell the session to search through the shell instead, as
    the one in WSL that the live tests of 2026-11-28 ran on. There the session searched those files with `grep`
    through the shell, twice. The second time it changed into the folder first. With
    `permissions.blockReadsOutsideWorkingDirectories` in the settings, Claude Code cannot check the path of such a
    command: it refused it there, and in an interactive session it asks you first, a question auto mode cannot
    answer for you.
  - Your Windows sessions have the `Grep` tool: the field run of 2026-11-26 searched the contract with it.
  - The command now declares `Grep` beside `Read`. It says to search the contract with the `Grep` tool when the
    session has one, to read the file with `Read` when it has none, and never to use the shell.
- **Checked live**, twice, on a copy of the end-to-end project of 2026-11-25, in WSL, where Claude Code has no
  `Grep` tool. The session never used the shell, and no permission was refused. Each time it first asked for
  `Grep`, was told the session has none, and read the files with `Read`. The report on the `grounds` edge kept the
  wording of 0.29.2.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old commands, so open a new one.

## 0.29.2 — 2026-11-28

One sentence of `/burgess:kg-eval` that the live test of 0.29.1 found wrong, fixed in the command's text. The
engine's code does not change, and no verdict rule does.

### Fixed

- **`/burgess:kg-eval` no longer tells you that an error's edge was written before its rule.**
  - Before it recommends a refinement, the command checks it against the current contract (0.11.7). When the
    contract already states the rule an error breaks, it also said that the edge was written before the rule.
  - The canon does not record which plugin version wrote an edge, so the command could not know that. It held
    for the field graph measured in 0.11.7, whose errors came from builds older than the rules. In the live
    test of 0.29.1, though, the report said so of `span-present-provenance grounds authority-of-span-check`, an
    edge written on 0.25.1. The rule it broke, that a precondition is `enables`, never `grounds`, has been in
    the extractor since 0.8.0: the extractor had followed the author's word.
  - Now the command still makes no refinement for such an error, and tells you that its edge is either older
    than its rule or its writer missed the rule, since the canon cannot tell which.
- **Checked live**, on a copy of the end-to-end project of 2026-11-25, the one the live test of 0.29.1 measured.
  All three annotators again labeled that `grounds` edge `wrong_type`. The report said that the current
  extractor already states the rule, so the contract needs no change, and that the graph does not record
  whether the edge was written before the rule or the extractor missed it.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old commands, so open a new one.

## 0.29.1 — 2026-11-28

Three small things the field and end-to-end runs found, fixed in the text the agents read. The engine's code does
not change, and no verdict rule does.

### Fixed

- **`/burgess:kg-ground` says not to launch again what a focused progress probe lists again.**
  - A focus offers again the items a grounder recorded unsupported, as a fresh look, and a withdrawn grounding is
    recorded the same way. So the probe after a focused wave lists again the pin or claim its grounder has just
    recorded, or whose support it has just withdrawn on `--reexamine`.
  - The command said such an item drops out of the plan, which holds only without a focus. Twice on 2026-11-24
    the session saw a withdrawn pin back in the probe and, on its own judgment, did not launch it again.
  - Now the command says so: that item has had its look in this pass.
- **`/burgess:kg-eval`'s annotators label a relation by the table the extractor wrote it by.**
  - They had no table of what each relation asserts. In the end-to-end run of 2026-11-25 they labeled
    `wrong_type` two edges the grounders had grounded by that table: a counter-edge built on a limit the source
    states («One caveat limits the span check…»), and a lead typed `enables` where the author had written
    *grounds* for a precondition.
  - The annotator now holds the extractor's table of relations word for word, as the grounder does, with two
    rules. The table decides, not the word the source uses for a relation, even one of the pack's own names. And
    an attack does not have to refute: a limit the source sets against a claim is an attack.
  - So a precision measured before this version may count such edges as errors.
- **You no longer see the plan's sections or the engine's field and tool names.**
  - The same run showed you `on_unusable_total` (`/burgess:kg-sources policy`), a suggestion to use `kg_merge`
    (`/burgess:kg-build`), the plan's §1.6 and §1.7 (`/burgess:kg-query`), and a § column reading §9 in
    `/burgess:kg-perturb`'s slate.
  - Every command now holds one short block, the same in all ten, read before its first step: say what a field, a
    tool or a section of the plan means. The commands to type, ids, file names, the sections of your own
    documents, the pack's relations and types, and the states and provenances (`grounded`, `span-present`) stay
    as they are.
  - The templates you see carry none of them any more: `/burgess:kg-ground`'s summary, `/burgess:kg-query`'s
    falsification counters and advisory, and the slates of `/burgess:kg-generate` and `/burgess:kg-perturb`,
    which lose their § column.
- **Checked live**, on a copy of the end-to-end project of 2026-11-25.
  - All three annotators labeled the counter-edge and the `enables` lead `correct`, and the `grounds` edge the
    grounders had rejected `wrong_type`, so every label matched its edge's verdict. In the three earlier
    measurements of that graph, all nine annotators had labeled the lead `wrong_type`, and four the counter-edge.
  - `/burgess:kg-query` and `/burgess:kg-sources policy` answered with no § and no field or tool name.
  - The focused probe was not run live: its tests run the engine's plan.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old commands and agents, so open a new one.

## 0.29.0 — 2026-11-27

The pack gains two relations for an effect, `increases` and `decreases`, so a finding such as «automatic
suggestions lower experts' productivity» becomes an edge from the factor to the quantity it changes.

### Added

- **`increases` and `decreases`, the pack's twelfth and thirteenth relations.** The HEAD is the factor (a cause or a
  treatment), the TAIL the quantity it raises or lowers: a rate, a score, a time, a level, a risk.
  - Until now the pack had no relation for an effect. Two empirical papers built into a graph on 2026-11-22 state
    most of their findings as effects. The extractors restated each one as a claim node, «Experts are more
    productive with disabled suggestions», with a result node grounding it: 26 of the graph's 190 nodes were claims
    whose label states an effect, and no edge joined the factor to the quantity it changes. Other sections went
    without edges, their notes saying that no relation of the pack carries a causal claim.
  - The sign is in the name, so the canon format, the payload and the write boundary do not change.
- **The relation table that the extractor and the grounder share says what states an effect.**
  - The span says that the quantity rises or falls because of the factor, in a result, a comparison of conditions
    or a mechanism the source asserts. The HEAD is the factor present: «PRODa is significantly higher when
    suggestions are disabled» states `automatic-suggestions decreases experts-actual-productivity`.
  - An effect the source gives for one group or condition only names it in the TAIL (`experts-actual-productivity`),
    never in a general node.
  - None of these states an effect: a hypothesis or an expectation, a difference the source itself calls not
    significant, and an association or a predictor. The pack has no relation for an association, and a predictor
    is no proxy, so it is not `approximates` either. On the same papers, «acceptance rate is a significant predictor
    of perceived productivity» had gone in as `approximates` and been grounded.
  - What another relation covers stays there: what makes something possible is `enables`, a remedy the source
    adopts against a threat is `defends_against`, and a bias of a figure is `confounded_by`.
  - The extractor writes the effect itself, never a claim node that restates it with `grounds` hung on it.
- **The grounder names the rejection for each wrong effect.** The other sign is `wrong-relation`, with the right
  sign as its lead. An expectation, or a difference the source finds not significant, is `no-support`. An
  association is `wrong-relation` with no lead, since the pack has no relation for it. An effect on a TAIL that
  leaves out the group it holds for is `wrong-node`.
- **`/burgess:kg-eval`'s annotator counts a wrong sign as `wrong_type`.**
- **Checked live**, on a test note written for it.
  - The build wrote each effect with its sign and its group, and kept a remedy apart from a fall it reported. It
    wrote nothing for the hypotheses, the non-significant difference or the predictor.
  - The grounders rejected six wrongly written effects, each for the reason above, and grounded the seven right ones.

### Changed

- **A build leaves out a list of sources titled «Fuentes»**, as it leaves out References and Referencias since
  0.23.1. A section titled «Fuentes de error» is still read, and `--all` plans the lists anyway.

### Not changed

- **The claim nodes that already state an effect stay.** A build does not read a covered section again, so a
  paper's results gain effect edges only from `/burgess:kg-build --again <file>`, which reads its covered sections
  again, whole.
- **An opposite effect is no refutation.** Two findings of opposite sign on the same two nodes are two edges, and
  each is judged on its own passage. A `failed` verdict still names a counter-edge (`attacked_by`, `confounded_by`
  or `collapses_into`).
- **No relation says that something has no effect.** A result that finds no significant difference stays what it
  was: a claim, which can attack the effect another claim states (`attacked_by`).
- `/burgess:kg-generate` proposes `bridges` and `collapses_into` only, as before.

### Upgrading

- **The next `/burgess:kg-build` reads again every section recorded with no edge.** A record holds while the
  section's text and the pack's types are the ones its extraction read (0.14.0), and a section that held nothing
  writable may hold an edge of a new type.
  - On copies of the field's projects the plan went from 0 sections to 8 on the notes, once the six «Fuentes» lists
    were left out. On the two papers and a survey it went to 95: 17 of them page furniture of copies made before
    0.23.1, the rest sections in which an extractor found nothing to write.
  - A build launches its whole plan without asking. To read one file again, name it: `/burgess:kg-build paper.md`.
- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine, so open a new one.

## 0.28.3 — 2026-11-27

A claim whose sentence you rewrote in other words is found again, instead of being marked obsolete.

### Fixed

- **The grounder sees the text of the file written since a claim was judged.**
  - Since 0.27.0 a claim whose sentence left its file is judged again on the sections of its file that share the
    claim's words. A sentence rewritten in other words can share none of them. Its grounder then saw nothing and
    marked the claim obsolete, while your notes still stated it. The live test of 0.27.0 named this case, and that
    release left it out.
  - Now `kg_ground_item` also gives such a claim `new_text`: the paragraphs of its file written or rewritten since
    the claim was last judged, whatever their words. The engine reads them from its record of the sections each
    build read (0.26.0). The rewritten sentence is among them, and the grounder moves the claim to it.
- **Before it marks such a claim obsolete, the grounder asks its file once in its own words.**
  - `kg_ground` refuses `obsolete` until the grounder has asked (`kg_ground_item` with `terms`: at most 8 words, in
    the language of the file). For such a claim the request ranks the sections of its own file, whatever the file's
    level, where until now it ranked the usable sections of every source.
  - The request covers what `new_text` cannot see: an edit made before that record began again, and more new text
    than it shows.
  - A passage found by the request is held for a second grounder, as support found after any request is. That
    grounder moves the claim's span to the passage, or marks the claim obsolete.
  - The request alone was not enough. In a live test built for it, the grounder asked as it now must, but its words
    shared one with the rewritten sentence, and a section shows only when it shares two, so it marked the claim
    obsolete. That run is why `new_text` exists. On the same test with `new_text`, the grounder moved the claim to
    the rewritten sentence at once.
- **A held move of an obsolete claim reaches its second grounder.** An obsolete claim comes back when new text of
  its file bears on it. If its grounder then found the passage after asking, the move was held, and the plan left
  the claim out of every pass, because it queued only the holds on unverified and grounded items. No grounder made
  such a request before this release, so nobody hit the gap.

### Not changed

- **An edit made before the record of sections read began, or began again after it was lost, is not new text**, as
  since 0.26.0. The grounder's request is then its only search, and it finds only the sections that share two of
  its words.
- **For a claim never judged, text a build has read since is not new to it**: there is no verdict to measure from. A
  build that writes such a claim again from its new sentence moves it there itself, as since 0.23.1.
- **Only the claim's own file is searched.** A paragraph moved word for word to another file of the notes shows in
  `elsewhere`, as since 0.27.0. One moved to another file and reworded is not found.
- A rejected claim judged again because its file changed, whose sentence is gone, is rejected again without a
  request, as before. It stays negative memory unless a passage states it.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A claim already marked obsolete stays obsolete. It comes back to be judged again when its sentence returns, or
  when a build reads new text of its file that shares three of its words, as since 0.27.0. One marked obsolete
  because its sentence was rewritten in other words does not come back by itself.
- A session opened before the update keeps the old engine, so open a new one.

## 0.28.2 — 2026-11-26

A grounder asks in the source's language before it leaves an idea waiting for a source.

### Fixed

- **An idea a source was found for is no longer left waiting without a search in the source's language.**
  - `/burgess:kg-sources find` often pairs a Spanish idea with an English source. The grounder sees that source's
    sections that share the idea's words or the scout's search words. Since 0.24.6 it could also ask once, in the
    source's language, for passages with its own words, but asking was optional.
  - In a test built for it on 2026-11-26, the source's three sections the grounder saw said nothing of the idea,
    and a fourth stated it in other words. The grounder left the idea waiting without asking, twice.
  - Now `kg_record_unsupported` refuses to record such an idea until the grounder has asked once against the
    sources as they are. Support it finds after asking is held for a second grounder, as before.
  - A second grounder that declines a held verdict is not asked to search: it may not.

### Not changed

- **A request finds only the sections that share two of its words.** In the same test on 0.28.2 the grounder
  asked, as it now must, but its words shared only one with the fourth section, which the test had worded apart
  from the idea's. So the request showed nothing, and the idea still waits. A passage that states an idea in other
  words than the grounder asks with stays unseen.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- An idea already waiting stays waiting. The rule applies the next time a grounder judges it.
- A session opened before the update keeps the old engine, so open a new one.

## 0.28.1 — 2026-11-26

Two small things the field runs of 0.28.0 found on 2026-11-26.

### Fixed

- **A `/burgess:kg-eval` entry says `none` when nothing was refined.**
  - The command asks the session for just `none` in the entry's `iterations` line when it made or recommended
    no refinement. In both field runs of 0.28.0 the session wrote its reasons after the word, and on Windows
    the line ran to 496 characters: "1 (none (precision 0.94 >= 0.70, one pass). The only error, …)".
  - Now the engine records a text that begins with the word `none` as that word alone. The reasons stay in the
    session's reply to you. Any other text is kept on one line, so it cannot break the entry.
- **The docs state the right number of the engine's tools.**
  - The opening of the skill's `references/tools.md` said thirty-six graph tools, where its §1 says thirty-nine.
  - `docs/COMMANDS.md` said 40 MCP tools. There are 47.
  - A new test checks every count of the tools that the docs and the skill state against the tools the engine
    registers, and that the skill names each one.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- A session opened before the update keeps the old engine, so open a new one.

## 0.28.0 — 2026-11-26

`/burgess:kg-eval`, `/burgess:kg-experiment` and `/burgess:kg-perturb` run without shell commands.

### Fixed

- **The three commands no longer stop on a permission question.**
  - Their steps were shell commands that started the plugin's Python from the plugin's folder.
  - With `permissions.blockReadsOutsideWorkingDirectories` in your settings, Claude Code asks you before every
    such command, and in auto mode it cannot answer for you.
  - In an end-to-end run (2026-11-25), `/burgess:kg-eval` was refused four times and measured nothing, and the
    first step of `/burgess:kg-perturb` was refused twice.
  - Now the engine runs those steps.
- **What the measurement agents read stays inside your project.** The same setting blocks reading files outside
  the project, and your source can lie outside it: the plugin's notes folder, or the copies that a project built
  from registered sources keeps in the plugin's data folder. A `/burgess:kg-eval` run now copies into its folder
  under `.kg/eval/` the documents its annotators read, and the plugin's contract that the session checks a
  refinement against.
- **A prompt file you name is read by the engine.** `/burgess:kg-experiment` saves it as the run's prompt set, so
  no agent reads a file outside the project.

### Added

- **Three engine tools:** `kg_eval` (a step of `/burgess:kg-eval`), `kg_experiment` (a step of
  `/burgess:kg-experiment`) and `kg_perturb_plan` (the argument of `/burgess:kg-perturb`, classified, with its
  construction named).
  - They use the same functions and seeds as the command lines, so the numbers are the same on the same files.
  - They write only under `.kg/`: never the canon, never a verdict.
- **Each `/burgess:kg-eval` run has its own folder,** `.kg/eval/<run>/`: the sheets, the labels, the saved results
  and the two copies. Through 0.27.0 every run wrote the same files in `.kg/eval/`.
- **The engine writes the log entries,** from the saved results and in the same format as before. The session
  adds only what it alone knows: the refinements in `/burgess:kg-eval`, and where the prompts came from in
  `/burgess:kg-experiment`. Before, it copied every number into a shell command by hand, about sixty of them for
  an experiment.
- `/burgess:kg-experiment` keeps each run's outputs and drafts under the run's name
  (`ideation_outputs*-<run>.json`).
- `/burgess:kg-perturb` says whether the second source is one of the graph's own sources. It stops before
  building anything when its path names no file.

### Changed

- The optional LightRAG arm of `/burgess:kg-experiment` is the one step left that runs a shell command, on
  purpose: it sends your whole source to OpenAI with your key and costs money, so Claude Code may ask you to
  approve it.
- `scripts/f4_probe.py` is now the command line over the engine's `kg_engine.evalsheet`. Its output is unchanged.
- The annotator reads the run's copy of the source.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- The files of earlier runs in `.kg/eval/` stay where they are, and new runs write in their own folders.
- A session opened before the update keeps the old commands and engine, so open a new one.

## 0.27.0 — 2026-11-26

A claim whose sentence you rewrite or delete is judged again.

### Fixed

- **`/burgess:kg-ground` judges again a claim whose sentence left the notes.**
  - A grounded claim whose sentence you rewrote or deleted kept its verdict, resting on text that was gone. Its
    quote could not move either. The command's step for such claims had a grounder write the claim again with
    the new sentence, and the engine quarantines a claim it has already judged, so nothing changed.
  - An unverified one was rejected as not in the source. A rejection is permanent negative memory: had you
    restored the sentence, the claim could never have come back.
  - Now the plan queues every such claim, grounded or unverified, and its grounder gets the sections of the file
    as they read now.
  - If the text still states the claim, the grounder grounds it on the new passage. The claim quotes that passage
    from then on, and its old sentence stays in its notes. A grounded claim keeps the time it was first grounded.
  - If nothing states it any more, the claim becomes `obsolete`. It leaves the graph's structure, and it does not
    count as a refutation.
- **The engine enforces these rules.**
  - `kg_ground` refuses to reject such a claim, and refuses to ground it again without a passage.
  - `obsolete` is refused on a claim whose sentence is still in its file, on a claim with no quote of its own,
    and on a rejected or refuted one.

### Added

- **An obsolete claim comes back.** It is judged again when its sentence is back in its file, or when a build
  reads new text of its file that shares three of its words. Any verdict answers it.
- **A rejected claim can move too.** A rejected claim judged again because its file changed may have lost its
  sentence as well. Its grounder then gets the same sections. If a passage states the claim, it is grounded on
  that passage and quotes it from then on. Otherwise it is rejected again. It never becomes `obsolete`.
- **A claim whose file is missing is named, not judged.** A claim whose file is no longer among the sources
  (moved, renamed, or a different notes folder) gets no verdict, and the plan names the file. That looks the
  same as every sentence of the file deleted at once.

### Changed

- The grounder no longer has `Read`, `Grep` or `kg_write`. They were there only for the step this version
  replaces.
- `/burgess:kg-build`'s `spans_gone` counts only claims whose file is among the planned files. A claim that names
  no file counts when the notes are one file.

### Upgrading

- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.
- The next `/burgess:kg-ground` judges any claim whose sentence is gone. If you have not edited your notes since
  building, there is none.

## 0.26.0 — 2026-11-25

A section you edit after it was built is read again, for what is new.

### Fixed

- **`/burgess:kg-build` reads a built section again when its text changes.**
  - A section counted as built once any claim quoted it, and nothing kept the text its extraction had read. A
    claim you added to it later never reached the graph, and the build said there was nothing to build (the
    end-to-end run of 2026-11-25).
  - Now each extraction records the text it read, paragraph by paragraph, with list items and table rows on their
    own, in `.kg-read-sections.jsonl` beside the canon.
  - A built section holding a paragraph no extraction read is offered again (`changed`, counted in
    `sections_changed`). Its extractor gets the new text and the claims already written from the section, and
    writes only what is new. Claims already in the graph keep their state.
  - A new heading, reordered paragraphs or a re-wrapped paragraph bring nothing new, and the section is not read
    again.

### Added

- **`/burgess:kg-build --again <file>`** reads every built section of a file again, whole. It is for a file you
  edited before 0.26.0, whose earlier text was never recorded, and it needs a file.
- **The build counts the claims whose sentence is gone** (`spans_gone`): a sentence deleted or rewritten after the
  claim was written.
  - An unverified one is rejected at the next `/burgess:kg-ground` unless the build writes it again from the new
    text.
  - A grounded one keeps its verdict for now, and the build names it. Having `/burgess:kg-ground` examine those
    again is the next change.

### Upgrading

- The first `/burgess:kg-build` after the update takes the current text of every built section as the text its
  extraction read (`baseline` in its plan). From then on an edit is noticed; one made before that first build is
  not. For a file you edited after building it, run `/burgess:kg-build --again <file>`.
- `pyproject.toml` changes only its version line, so the venv is not rebuilt for this version.

## 0.25.2 — 2026-11-25

Three things an end-to-end run of every command found on 2026-11-25.

### Fixed

- **`/burgess:kg-eval` measures the extractor again, not the generator.**
  - Its extraction precision labels a sample of the graph's edges. A proposal from `/burgess:kg-generate` or
    `/burgess:kg-perturb` is marked like an extracted edge, so the sample took proposals for extraction.
  - On the end-to-end run, 17 of the 34 sampled edges were proposals, and the precision read 0.47. The
    extractor's own edges were 15 of 15 correct.
  - Now the sample leaves out the proposals still waiting in the hypothesized lane, and says how many.
    `/burgess:kg-ground` judges those, and nothing the pack or the extractor does can change them.
  - A measurement taken after a `/burgess:kg-generate` run read too low until now. On a graph that never had
    proposals, the sample is the same as before.
- **`/burgess:kg-experiment --judge` says at once when the judge cannot run.**
  - The blind judge needs control ideas built from names or figures found in at least two of the source's
    documents. On a source of one document, or a small one, no control can pass.
  - The demo that ships with the plugin is one document. On it the command wrote its controls twice, saw them
    refused twice, and only then skipped the judge.
  - Now it checks first. With `--judge` on such a source, it tells you before anything runs, and the rest of the
    experiment goes on as usual.
- **`/burgess:kg-sources add` follows the same rules as the scout.**
  - Unsure between two levels, it now proposes the weaker one, as the scout already did.
  - It marks `interest` only when the author gains if the claim holds, as with a vendor writing about its own
    product. A study is not marked just for reporting its own result.

### Upgrading

- The engine's venv is rebuilt once, in the first session after the update. Since 0.25.1 `pyproject.toml` has
  raised the minimum versions of two dependencies: pydantic to 2.14.4, and anthropic, used only by the backend
  extra, to 2.11.0. That first session takes a little longer to connect.
- A source registered before 0.25.2 keeps its marks. To change one, use `/burgess:kg-sources set <name> marks=…`.

## 0.25.1 — 2026-11-24

Who wrote a source now comes from the source itself.

### Fixed

- **A scout no longer names authors from memory.**
  - On 2026-11-23 a scout proposed a paper against an idea and gave it authors who did not write it: «Brett et
    al.» for Boettiger and Hastings (2012). Nothing the engine returned named any author, so the scout filled
    them in from memory.
  - The engine itself registered the paper correctly, by its title and DOI. But the wrong names went into notes,
    and from there into a message to the user.
- **The engine now reads who wrote a page.**
  - A page's metadata names its authors: a journal's, PMC's, arXiv's or Springer's page has one `citation_author`
    tag per author. Until now the engine kept only the first, and returned none.
  - Reading a candidate, previewing a source and registering it now give every author the page names, at most 20,
    with how many there are. `/burgess:kg-sources list` shows them.
  - A search of the scholarly catalogue gives each result's first three authors.
- **The scout and `/burgess:kg-sources` name authors only from those.** When neither the page nor the catalogue
  names any, a candidate is named by its title, journal and year.

### Upgrading

- Nothing to do. `pyproject.toml` changes only its version line, so the venv is not rebuilt.
- A source registered before 0.25.1 has no authors in its record.

## 0.25.0 — 2026-11-24

A source found against an idea now leads somewhere. The idea is attacked, and a refutation, confirmed by a
second grounder, marks it refuted for good.

### Added

- **A source found against an idea is recorded as such.**
  - `/burgess:kg-sources find` searches for and against every idea, and each scout records what a passage does:
    supports, refutes, or is only related. Until now, registering a source a scout had proposed against an idea
    simply woke the idea to look for support in it.
  - Now such a source is recorded as found against the idea, and so is one you register with `against_items`.
    The answer of `/burgess:kg-sources add` lists the ideas it will attack.
- **The ideas found against are attacked.**
  - The ordinary grounder may not refute an idea from `/burgess:kg-diverge`. The adversarial grounder attacked
    only the graph's hubs, and an idea never is one, so nothing ever attacked an idea.
  - Now the plan of `/burgess:kg-ground` lists these ideas beside the hubs. The adversarial grounder judges each
    on the passages of the source found against it, found with the scout's own "against" words.
- **What refutes an idea is written down.**
  - A passage refutes an idea only when it shows the idea's own mechanism failing for the idea's purpose, or
    states the contrary of the idea.
  - A passage that only limits the idea, or refutes a neighbouring one, does not refute it. That attack is
    recorded, and the idea keeps waiting for a source that supports it.
- **A refutation is confirmed before it counts.**
  - Refuted is permanent: the idea joins the memory of failures, which is never pruned, and leaves the waiting
    list for good.
  - So the engine holds every refutation of an idea, and a new grounder confirms or declines it in a batch of its
    own, as with the support a grounder finds by its own search (0.24.6).

### Upgrading

- Nothing to do. `pyproject.toml` changes only its version line, so the venv is not rebuilt.

## 0.24.7 — 2026-11-24

A grounding can now be judged again on request. An idea found to rest on a passage that falls short of it
goes back to waiting instead of staying grounded.

### Added

- **What grounds an idea is now written down.**
  - An idea claims more than its mechanism: what it is for, what sets it off, where it acts.
  - A passage that states the same mechanism for another purpose, a narrower version, or one ingredient of the
    idea is a neighbouring claim, and it does not ground the idea.
  - The field grounder that judged c2c read it this way on its own. The ones that grounded c1l and c1j did
    not, and each of them noted where its passage fell short of the idea.
- **`/burgess:kg-ground --reexamine <id>` can judge a grounding again.**
  - With a focus, it now also brings back the grounded ideas the focus names. Their grounder sees the
    passage each one rests on, with its section.
  - Without a focus it judges no grounding again, as before.
  - Name one idea by its full id to judge that one alone.
- **An idea's support can be withdrawn without rejecting it.**
  - An idea from `/burgess:kg-diverge` without support waits for a source; it is never rejected. Until now,
    no verdict could take a grounded idea back.
  - When the passage it rests on states only a neighbouring claim, its grounder now withdraws the support.
    The idea goes back to unverified and waits for a new source, like any idea recorded as unsupported.
  - The old passage stays in the idea, marked as withdrawn, with the reason.
  - A grounding confirmed on the second look stays as it is, with a note saying so.

### Upgrading

- Nothing to do. `pyproject.toml` changes only its version line, so the venv is not rebuilt.

## 0.24.6 — 2026-11-24

Grounders can now reach a source in another language than the idea, with safeguards against picking a
passage that only seems to fit.

### Added

- **The grounder sees a source found for an idea through the scout's own words.**
  - `/burgess:kg-sources find` pairs your Spanish ideas with English sources. Until now the engine chose the
    passages a grounder saw by the idea's own words, so an English text matched a Spanish idea only through words
    both languages spell alike («agentes»/agents, «test»).
  - In a long text, the paragraph that mattered could stay out of view even when the source had been found for
    that very idea. The grounder then recorded the idea as unsupported, and nothing showed that a passage had
    been missed.
  - Now the grounder also gets that source's sections ranked by the words the scout searched for the idea with.
    Those words were chosen before anyone judged a passage, by someone who does not judge.
- **A grounder may ask once for passages with its own words.**
  - When the idea and a source are in different languages and nothing shown bears on the idea, the grounder may
    ask for passages with at most 8 words in the source's language.
  - It may ask once per idea while the sources stay the same. A second request gives back the first one's words
    and passages, and every request is recorded.
- **What such a search finds is confirmed by a second grounder.**
  - The engine always checked that a cited passage is copied word for word from the source. Nothing checked that
    it was not picked out of a search run until something seemed to fit.
  - A grounding with support given after the grounder's own request is now held, and changes nothing.
    `/burgess:kg-ground` gives the idea to a new grounder in a batch of its own. That grounder sees only the
    passage and its section, and cannot search.
  - If it agrees, the grounding applies, with a line in the idea saying how it was found. If not, the idea goes
    back to waiting.
  - The report of `/burgess:kg-ground` lists these ideas apart, so you can read them yourself.

### Upgrading

- Nothing to do. `pyproject.toml` changes only its version line, so the venv is not rebuilt.
- A new engine-state file, `.kg-ground-requests.jsonl`, appears beside the canon the first time a grounder asks
  for passages. It is ignored by git like the other ledgers.

## 0.24.5 — 2026-11-23

A fix for the field test of 0.24.4, the registration of Sentry for the idea c1j.

### Fixed

- **A new source no longer sends rejected claims back for review over two generic words.**
  - Sentry brought back only c1j, as 0.24.4 meant. The same `/burgess:kg-ground` also judged again four
    rejected edges that the abstract had flagged for review. Each shared only two words with it: «llm» with
    «tests» or «reward». All four stayed rejected.
  - On 2026-11-22 the copies of «Instant software factories» had flagged eight edges the same way, and all
    eight stayed rejected too.
  - Now a source flags a rejected claim for review only when one paragraph shares at least three of its words,
    or all of them for a claim with fewer: the same bar a waiting idea is woken at. None of those 12 reviews
    would have happened.
  - The four verdicts that ever went from rejected to grounded in this project were each asked for by hand,
    so the higher bar loses none of them.
- **A word written two ways counts once.**
  - An idea that wrote both «test» and «tests» counted a paragraph's «test» as two shared words. Under the
    two-word rule, three of the seven ideas Sentry would have woken matched only that way: «demo/demos»,
    «tests/test» and «versiones/version».
  - Both bars now count words, not spellings.
- **Registering a source says why each idea comes back.**
  - When it registered Sentry, the agent told you c1j would come back because it shared words with the
    source. It came back because the source had been found for it.
  - The answer of `/burgess:kg-sources add` now lists the waiting ideas the source brings back, each with its
    reason: found for it, or the three words a paragraph shares with it. It also says how many keep waiting.

### Upgrading

- Nothing to do. `pyproject.toml` changes only its version line, so the venv is not rebuilt.
- A claim already flagged for review stays flagged until the next `/burgess:kg-ground` judges it. Only new
  flags meet the higher bar.

## 0.24.4 — 2026-11-23

A fix for the first full round of `/burgess:kg-sources find`, registration and `/burgess:kg-ground` in the field.

### Fixed

- **A new source wakes only the ideas it concerns, even across languages.**
  - You registered an English design-pattern page found for one idea (c1l). The next `/burgess:kg-ground` judged
    16 ideas: c1l, which was grounded on that page, and 15 others, which went back to waiting.
  - Each of those 15 shared exactly two words with some paragraph of the page. They were words that coincide
    between Spanish and English or are very generic: «agentes»/agents, «planes»/plan, tests, local, token,
    final, persona.
  - Now an idea wakes by its words only when one paragraph shares at least three of them, or all of them for an
    idea with fewer.
  - An idea a source was found for still wakes whatever its words, as c1l did.

### Upgrading

- Nothing to do. `pyproject.toml` changes only its version line, so the venv is not rebuilt.

## 0.24.3 — 2026-11-23

A fix for the latest run of `/burgess:kg-sources find` in the field.

### Fixed

- **A rate limit from the scholarly catalogue is no longer read as a spent budget.**
  - In the run, three of the scout's six catalogue searches were refused with an HTTP 429. The engine took every
    such refusal for a spent daily budget, so the scout stopped using the catalogue and the report told you the
    daily limit had run out.
  - A check minutes later showed 0.084 USD of the 0.10 USD still left, about 84 searches. The scout had simply sent
    its searches too close together.
  - Now the engine sends one catalogue search at a time, a second apart, and after such a refusal waits and tries
    once more.
  - It calls the budget spent only when the catalogue says so, and tells you how much is left.
  - A search still refused after the pause is reported as a rate limit, with budget left.
- **A catalogue search that fails is owed to the web.** When a search for or against an idea cannot run in the
  catalogue, the scout now runs that same search on the web. Before, a failed search counted as done, so an idea
  could end up with no search against at all.

### Upgrading

- Nothing to do. `pyproject.toml` changes only its version line, so the venv is not rebuilt.

## 0.24.2 — 2026-11-23

Fixes for the six-idea run of `/burgess:kg-sources find` in the field.

### Fixed

- **Each scout runs all three searches for every idea: the scholarly catalogue for and against, and the web
  for.**
  - In the run, two scouts with three ideas each ran no search against any of the six ideas, and searched the
    web for only two, so you were shown candidates nobody had tried to refute. The scout given one idea earlier
    had run all three.
  - Now, when a scout logs an idea, the engine answers which of the three searches are still missing, and the
    scout runs them before it reports.
  - When OpenAlex's free daily budget is spent, the web takes both of the catalogue's searches.
- **A scout reads a work's own page.** In the first run a promising paper (DeLoop, on agents stuck in loops) was
  seen only through a summary and left unread. Now the scout looks for the work's own page, its arXiv or DOI page,
  and reads that.
- When a scout still skips a search, the report says so for that idea.

### Upgrading

- Nothing to do. `pyproject.toml` changes only its version line, so the venv is not rebuilt.

## 0.24.1 — 2026-11-23

A fix for the first run of `/burgess:kg-sources find` in the field.

### Fixed

- **The focus of `find` reads what an idea says, not only its title.** `/burgess:kg-sources find compresión 3`
  found nothing, though one waiting idea is about compression. The focus was compared with the idea's id and its
  label only, and an idea fixed from `/burgess:kg-diverge` has an id that names its session
  (`idea-atasco-fabrica-agentes-c1a`) and a label cut at 80 characters, here «…vigilar la ratio de compresió...».
  Now every word of the focus is looked for in the idea's whole text and its id, accents ignored.
  `/burgess:kg-ground`'s focus is unchanged.

### Upgrading

- Nothing to do. `pyproject.toml` changes only its version line, so the venv is not rebuilt.

## 0.24.0 — 2026-11-23

Burgess now suggests sources. On 21 November you asked for a command that finds outside sources able to verify or
refute what your graph cannot settle. 0.21.0 to 0.23.1 built the registry, the levels and the policy; this release
adds the suggestions.

### Added

- **`/burgess:kg-sources find [focus] [n]` looks for sources for the items waiting for one:** the ideas a
  `/burgess:kg-ground` grounder judged and found no support for. `prueba-burgess` has 119.
  - A new subagent, the scout (`kg-scout`), writes queries for and against each idea, in English when the idea is
    in Spanish. It searches the scholarly catalogue OpenAlex through the engine, and the web.
  - The engine reads each candidate page itself, never through WebFetch.
  - For each idea you get up to three candidates. Each comes with a proposed level and role and why, whether its
    passage supports or contradicts the idea, the passage verbatim, and its address.
  - A page the engine cannot read, such as a publisher's bot check, comes with the catalogue's abstract and the
    advice to save it from your browser.
  - You pick what to register. Each pick goes through `add` as usual, and its record keeps the ideas it was found
    for.
  - Every search, read and proposal is logged (`.kg-source-searches.jsonl`), empty searches too, so the next run
    starts with the ideas never searched.
  - Only the search words leave your machine. A query the engine would redact, such as a secret or a personal
    detail, is refused.
  - Without a key, OpenAlex allows about 100 searches a day per network. The engine never sends your email to get
    a key.
- Four engine tools: `kg_source_find`, `kg_source_search`, `kg_source_probe` and `kg_source_record_search`, which
  bring the total to 44.

### Changed

- **A new source wakes only the ideas it concerns.**
  - Through 0.23.1, registering any usable source sent every waiting idea back to `/burgess:kg-ground`. In
    `prueba-burgess` that was all 119, about 3.75 USD each time.
  - Now only the ideas it was found for, or whose words it contains, come back.
  - A source in English that you add by hand for an idea in Spanish shares no words with it, so it does not wake
    the idea. `/burgess:kg-ground <focus>` still judges that idea.

### Upgrading

- Nothing to do. `pyproject.toml` changes only its version line, so the venv is not rebuilt.
- To try it in `prueba-burgess`: run `/burgess:kg-sources find` for 6 ideas, or `/burgess:kg-sources find <word> 3`
  for three ideas about one topic.

## 0.23.1 — 2026-11-23

Fixes for what phase 3 of the field test ran into when it built a graph from two peer-reviewed articles, and for
a clock tie behind a test that failed now and then.

### Fixed

- **A site's bot check is refused, not previewed as the page.** Springer sent the engine on Windows a
  210-character "Client Challenge" for each of three articles, and the preview reported it as `ok: true`. Now
  `/burgess:kg-sources add` stops at the preview with `fetch-blocked` and says what to do: save the page from your
  browser as an `.html` file and add that file.
- **The publication date is the online one.** A journal page's `citation_publication_date` is its issue's: the
  Copilot article went online on 2026-11-03 for an April 2027 issue, and the engine proposed 2027. Now it takes the
  online date first, and never a date still to come when an earlier one is declared.
- **An edge written again keeps its first passage.** When a later section wrote an edge the graph already held,
  its quoted passage replaced the first one, and the section that wrote it first showed as not extracted. That is
  how the Copilot article's §35 stayed pending, and re-extracting it only moved the problem. Now the edge keeps its
  first passage, the new one is kept beside it, and both sections count as extracted. An extractor that restates
  an edge from the same passage still updates it, as before.
- **Page furniture is no longer extracted.**
  - A web page is now copied from its main part only, without sidebars, recommendation lists ("Similar content
    being viewed by others"), related subjects or sharing blocks.
  - A build leaves out reference lists, a publisher's back matter (rights, citation, author information,
    funding, competing interests…) and sections with no text under their heading. A short section is still
    extracted, since a one-line note can state a claim.
  - On your two articles, a build of new copies would extract 80 sections instead of 137. Each of the 57 left out
    was read in phase 3 by an extractor that found nothing.
  - None of the 41 sections that held claims is left out, and the 76 quoted passages are all still in the text.
  - `/burgess:kg-build --all` plans them anyway.
- **Reading the old shared index leaves no files behind.** 0.23.0's migration left two small SQLite side files
  in the old shared folder. Now it reads the index without creating them.
- **A re-examination flag from before 0.22.3 is no longer dropped by a clock tie.** Such a flag names no file, so
  0.22.4 tests it against the files changed after its item's verdict, both times to the second. A file written in
  the verdict's own second was left out, and when another file had changed later the flag was tested against that
  one alone and dropped. Now a file from that second is tested too: it can keep the flag, never drop it. This made
  a 0.22.4 test fail 1 run in 20, and once on macOS CI after the 0.23.0 merge.

### Upgrading

- Nothing to do. `pyproject.toml` changes only its version line, so the venv is not rebuilt.
- The two articles already registered in `prueba-burgess-n1` keep their copies. The new web extraction applies
  to sources registered from now on. The build plan already leaves out their bibliography and back matter.
- The views carry the 0.23.0 mark, so the first read that projects re-renders them, with the same look.

## 0.23.0 — 2026-11-22

Each project now has its own notes and its own engine data. You asked why `source_path` is global when each
project may follow its own policy: Claude Code keeps a plugin's options per user and ignores a project's
settings for them, so the plugin's `source_path` is one value for every project. The policy already lived in
each project; now the notes and the derived data do too.

### Added

- **A project can name its own notes:** `/burgess:kg-sources policy notes_path=<a folder, file or glob inside the
  project>`. `notes_path=none` gives it no notes, as for a project built only from registered sources, and
  `notes_path=default` goes back to the plugin's `source_path`.
  - The path must lie inside the project and name none of the engine's folders (`canon`, `evidence`, `.kg`,
    `.git`, `.claude`), so a repository you clone cannot point Burgess at your other files.
  - Without it, nothing changes: the plugin's `source_path` applies, as before.
  - `/burgess:kg-sources list`, `kg_status` and the build plan say where the notes come from (`notes_from`:
    `project`, `none` or `global`).

### Changed

- **Each project keeps its own graph, index and views,** in the plugin's data folder under `projects/<the
  folder's name>-<a hash>/`. Through 0.22.4 every project shared one folder, so opening another project rebuilt
  the index, one project's `graph.html` replaced the other's, and the `/burgess:kg-generate` ledger kept the
  generations of whichever project ran last.
- **`kg_status` and the build plan report the source as the build reads it.** When a project builds from
  registered sources only, they no longer name the plugin's notes folder beside files that are not in it.
- **`/burgess:kg-eval` and `/burgess:kg-experiment` read the project's own graph and source** through a small
  helper (`python -m kg_engine.paths`). They had named the shared folder and the plugin's `source_path`
  directly, so since 0.22.0 a project built from registered sources was measured against the wrong documents.

### Upgrading

- Nothing to do. `pyproject.toml` changes only its version line, so the venv is not rebuilt.
- On its first start in each project, the engine copies over what the old shared folder held for that
  project. It takes the index and graph when they were built from that project's notes, and the
  `/burgess:kg-generate` ledger when it tracks that project's nodes. Anything else is rebuilt on the first read.
  - On your machine, `prueba-burgess-n1` gets the index (it was the last project opened), and `prueba-burgess`
    gets the generation ledger and rebuilds its index once.
  - The shared folder is left as it was.
- `/burgess:kg-view` now writes the views into the project's own folder. Its first run after the upgrade gives
  the new path.

## 0.22.4 — 2026-11-22

Fixes from the review of the second phase of the field test, before its `/burgess:kg-ground`. The project now
accepts level 4, so the preprint counts and the 113 rejected items it flagged are due for a second look. The
review found that this second look could not happen as designed.

### Fixed

- **A second look now settles a verdict to re-examine, even when it keeps the rejection.** Through 0.22.3 a flag
  lasted until its item stopped being rejected. So a re-check that confirmed a rejection left the item on the
  list for every later pass. The list shows 50 items, so the same 50 of the 113 would have come back each time
  and the other 63 would never have shown. Now the item's next verdict, whatever it is, answers its flag, and a
  later source that bears on the item flags it again.
- **The grounders do the second look, with the text that raised it.**
  - Through 0.22.3, `/burgess:kg-ground` asked its own orchestrating agent to re-check the flagged items. That
    agent never calls `kg_ground`, and it reads your memory notes, which the grounders do not.
  - Now the plan sends every flagged rejected item to the grounders, after the new work, marked for
    re-examination.
  - Each grounder gets the passages of the source that flagged the item. A generated idea re-checked this way
    used to get only the passages of your notes, which it had already been judged against, and nothing from
    the preprint.
  - A refuted (`failed`) item is not sent: its refutation stands on a counter-argument the new source does not
    remove.
- **A source flags only what it has a passage about.** Through 0.22.3 an item was flagged when it shared a single
  word with the new text, and its words included the grounders' notes on why it was rejected. Those notes are in
  English, so the English preprint flagged 113 of your Spanish items, mostly through words like "source",
  "neither" or "untested". Now a paragraph of the new text must share two of the words of what the item claims,
  numbers left out. That is the same rule that picks the passages its grounder reads, so every flag comes with a
  passage. On your graph, 8 of the 113 stand: the first read after the upgrade rebuilds the index once and drops
  the other 105.
- **Registering a new copy of a source keeps its flags.** When a source is registered again as a new copy and
  the old copy is marked `superseded`, the flags it raised now name the new copy too. Through 0.22.3 they kept
  naming only the old copy, so marking it superseded held them back.

### Upgrading

- Nothing to do. `pyproject.toml` changes only its version line, so the venv is not rebuilt.
- The views carry the 0.22.3 mark, so the first read that projects re-renders them, with the same look.
- The first read rebuilds the index once (new projection rules). That rebuild re-tests the flags made before this
  release, and on your graph it keeps 8 of the 113.
- Those 8 do not record when they were raised. They count the verdicts given since the engine last updated its
  index, so the next pass judges each of them once.

## 0.22.3 — 2026-11-22

Two fixes from the first field test of 0.22.2. One of its steps left the project requiring level 2, with one
note rated 2.

### Fixed

- **A verdict to re-examine now remembers which sources flagged it.** The 113 rejected items flagged when the
  preprint was registered showed again as soon as one note counted, so a `/burgess:kg-ground` would have
  re-checked them against that note, which they had already been judged against. Now each new flag names the
  sources that raised it, and stays held back while none of them is usable. So an unfiltered page, a retracted
  source, or a preprint under a stricter policy no longer sends verdicts to be re-checked for nothing. The 113
  flags made before this release keep the previous rule: they are held only while no source at all is usable.
- **The texts say what wakes a waiting idea.** The session told you a policy change would bring back the 119
  waiting ideas, because `kg_source_policy` and `/burgess:kg-sources` still described the 0.22.0 rule. Since 0.22.1
  only a usable source the idea was not judged against wakes it: registering a source the policy accepts, or a
  looser policy that makes one usable. A stricter policy never does.

### Upgrading

- Nothing to do. `pyproject.toml` changes only its version line, so the venv is not rebuilt.
- The views carry the 0.22.2 mark, so the first read that projects re-renders them, with the same look.

## 0.22.2 — 2026-11-22

Two fixes from the first `/burgess:kg-ground` on 0.22.1, under a policy no source met. The pass queued nothing and
launched no grounder, as intended.

### Fixed

- **The plan says when no source is usable, even when it leaves nothing out.** The pass read `blocked: null`,
  because every pinned idea was already waiting, although `/burgess:kg-ground` says the block is reported
  whenever no source is usable.
- **The list of verdicts to re-examine is held back while no source is usable.** It held 113 rejected items,
  flagged when the preprint was registered under level 4. Under level 1 no source could change one of those
  verdicts, yet the list would have shown on every pass. Now it comes back empty, with a count of what it holds
  and why, and `/burgess:kg-ground` re-checks none of them. The flags are kept, so they return as soon as a
  source counts again.

### Upgrading

- Nothing to do. `pyproject.toml` changes only its version line, so the venv is not rebuilt.
- The views carry the 0.22.1 mark, so the first read that projects re-renders them, with the same look.

## 0.22.1 — 2026-11-22

Fixes from the first field run of `/burgess:kg-sources` on 0.22.0: a level-4 arXiv preprint registered, then a
policy requiring level 1.

### Fixed

- **A policy that leaves no source usable no longer costs a grounding pass for nothing.**
  - With the required level at 1, the notes and the preprint (both level 4) could support nothing, yet the next
    `/burgess:kg-ground` would have sent the 119 pinned ideas to 10 grounders.
  - Now, when no source is usable, the queue leaves out what no source could settle: the proposed ideas, and
    the attack on the hubs. It keeps the extracted claims, which can still be rejected for what their passages
    say. `/burgess:kg-ground` says what it left out and how to change it.
- **Ideas waiting for sources wake only when a usable source appears.**
  - Registering a source the policy does not accept, or making the policy stricter, no longer wakes them. A
    usable source, an edited note, or a looser policy still does.
  - The ideas recorded before this release are read against the notes they were judged on, so the 119 pins of
    the field run go back to waiting under level 1.
- **Formulas are copied once.** The copy of a page held each formula twice, as rendered and as its LaTeX source:
  `15×\times`, `(κ=0.91\kappa=0.91)`. Pages registered from now on read `15×` and `κ=0.91`; a copy already
  registered keeps its text until you register the page again.
- **`/burgess:kg-sources policy` and `list` say when no source is usable**, and what that means.

### Upgrading

- Nothing to do. To get a clean copy of a page registered on 0.22.0, register it again and mark the old copy
  `superseded`.
- `pyproject.toml` changes only its version line, so the venv is not rebuilt.
- The views carry the 0.22.0 mark, so the first read that projects re-renders them, with the same look.

## 0.22.0 — 2026-11-21

Every source has a level now, your notes included. In 0.21.0 your notes sat outside the scale: notes of unknown
level verified an idea exactly as a peer-reviewed paper did, a reviewed paper could not fail what they said, and
a graph could not be built from level-1 sources.

### Added

- **Your notes have a level.** Each note stands at level 4 (a text by an author nobody reviewed) unless you set
  another: `/burgess:kg-sources set <note.md> level=…`.
- **A project decides the level it requires to verify.** `/burgess:kg-sources policy required=1` makes it accept
  support only from peer-reviewed sources. Your notes then propose claims, and `/burgess:kg-ground` verifies each
  one on a passage from a level-1 source, or leaves it waiting for one. The default, 4, accepts everything but
  unfiltered sources, as before.
- **A claim can be verified on another source's passage.** A grounder grounds a claim your notes state on the
  passage of a usable source; the claim keeps the passage it was extracted from, and the support is recorded
  beside it. When an item's own support is not usable, the grounder gets the usable sections that share its
  words.
- **A claim is never rejected because its support is below the required level.** It stays unverified and waits,
  like the pinned ideas, until a source is registered or the policy changes.
- **A graph can be built from registered sources.** `/burgess:kg-sources add <url or path>` with `build` extracts
  the source like a note. `/burgess:kg-sources policy build_from_notes=no` stops extracting your notes, so the
  graph is built from such sources alone.
- One MCP tool: `kg_source_policy` (40 in all).

### Changed

- **The same rules for every source.** A lower level never fails a higher one, whichever kind each is: a
  reviewed paper can now fail a claim only your notes make. In 0.21.0 your notes and an external source never
  failed each other.
- `kg_ground_item` labels every passage with its source and level, your notes included.
- `/burgess:kg-sources list` shows your notes with their levels, the policy, and the grounded claims whose support
  is no longer usable under it. Verdicts already given never change by themselves.

### Upgrading

- Nothing to do. Without a policy every default reproduces 0.21.0, except that a reviewed source can now fail a
  claim only your notes support.
- `pyproject.toml` changes only its version line, so the venv is not rebuilt.
- The views carry the 0.21.0 mark, so the first read that projects re-renders them, with the same look.

## 0.21.0 — 2026-11-21

Outside evidence for grounding. Until now every verdict was judged against your configured sources, your own
notes, so `grounded` meant "my notes say it", and the only outside support a grounder could give was a citation
the engine could not check.

### Added

- **`/burgess:kg-sources` registers external sources, each with an epistemic level.**
  - `add <url or path>` copies a web page or a local `.md`, `.txt` or `.html` file into the project's
    `evidence/` folder. Claude shows a preview and proposes a level, a role and any marks, with a reason, and
    waits for you to confirm before anything is written.
  - Levels: 1 reviewed (peer review), 2 institutional (official statistics, standards, official documentation),
    3 editorial (press and publishers with an editor), 4 author or community (preprints, code, company blogs,
    forums, Wikipedia), 5 unfiltered (no filter, or made to sell, persuade or rank). Roles: primary,
    secondary, tertiary. Marks: interest, corrected, retracted, superseded.
  - `list` shows the sources and what your grounded claims rest on: your notes, external sources by level, or
    citations the engine cannot check. `set` changes a source's level, role, marks, date or note.
  - Grounders can then support an unverified item with a verbatim passage from a registered source, and the
    adversarial grounder can refute a claim with one. The ideas waiting for new sources come back to the next
    `/burgess:kg-ground` on their own.
- **The level measures the filter a text passed, never whether a claim is true.** It only bounds what may be
  used:
  - A level-5 source, and a retracted or superseded one, supports and refutes nothing.
  - Your notes and an external source never fail each other: a paper that contradicts your notes leaves its
    counter-claim beside yours as a visible dispute, and correcting the note is your call.
  - Between external sources, a lower level cannot fail a claim a higher one supports.
- **The engine makes the copy.** It fetches the page itself, with a generic User-Agent that says nothing about
  you, and keeps the bytes it received and the hash of the copy. A copy edited by hand is left out and reported.
  PDF is refused: convert it to Markdown and add that file.
- **A registered source is never extracted into the graph.** `/burgess:kg-build` and the specificity weights
  read your configured sources only.
- Three MCP tools: `kg_source_add`, `kg_source_list`, `kg_source_set` (39 in all).

### Changed

- `kg_ground(verdict="failed")` takes `refuted_by`, the counter-edge whose passage refutes the claim. Once any
  external source is registered it is required, so the engine knows where the refutation comes from.
- A grounding based on a citation is recorded as `citation (unchecked): …`.
- `kg_ground_item` says where a span lies (`span_source`) and labels every passage from an external source with
  its level. `kg_ground_plan` lists the usable external sources for the adversarial grounder.

### Upgrading

- Nothing to do until you register a source: with none, every verdict and source signature is what 0.20.2
  gives, and the pins waiting for new sources keep waiting.
- `pyproject.toml` changes only its version line, so the venv is not rebuilt.
- The views carry the 0.20.2 mark, so the first read that projects re-renders them, with the same look.

## 0.20.2 — 2026-11-21

A follow-up from the first grounding pass on 0.20.1, whose own report said its grounders had searched only
the passages the graph already cited.

### Fixed

- **A node's grounder now reads your sources.**
  - Until now, `kg_ground_item` gave a node only itself and its edges. A pinned idea or a cliché has no edge,
    so its grounder got no source text and could only search the passages other claims already cited.
  - On 2026-11-21 that is how 120 pinned ideas were left unverified and 5 clichés were rejected. The one cliché
    that grounded did so only because an edge happened to cite its passage.
  - A node now also gets `source_context`: up to 3 sections of your sources that share the most of its words,
    rare words weighing more, each with the words it shares and an excerpt. The grounder copies its support
    from one of those excerpts.
- **The pinned ideas recorded in 0.20.1 are judged once more.** A record made before this release does not
  keep its idea waiting, because its grounder saw no source text. A new record carries an evidence version.

### Added

- **`/burgess:kg-ground --reexamine [focus]` judges rejected proposed nodes again.**
  - It also queues the rejected hypothesized nodes the focus names, all of them with no focus. Each one is
    judged against its source sections, and the new verdict replaces the old one.
  - This is how you re-judge a node rejected before 0.20.2, such as the five clichés:
    `/burgess:kg-ground --reexamine cliche`.
  - A refuted (`failed`) node is not offered, because a counter-passage refuted it.
  - `kg_ground_plan` takes it as `reexamine` and counts the nodes in `queue.reexamine`.

### Upgrading

- Nothing to do. The canon is unchanged, and `pyproject.toml` changes only its version line, so the venv is
  not rebuilt.
- The next `/burgess:kg-ground` judges the unverified pins once more, this time against your sources, and
  records them again. To re-judge the clichés rejected on 2026-11-21, run `/burgess:kg-ground --reexamine cliche`.
- The views carry the 0.20.1 mark, so the first read that projects re-renders them, with the same look.

## 0.20.1 — 2026-11-21

A follow-up from the field graph of 2026-11-21, which holds 120 pinned ideas that no source supports yet.

### Fixed

- **A pinned idea that no source supports is judged once per change, not on every pass.**
  - `/burgess:kg-ground` leaves an unsupported `[diverge]` pin `unverified` instead of rejecting it. Nothing
    recorded that judgment, so the plan queued every such pin again on every pass. The pass over the 120 ran
    ten grounders, cost about $2.50, and left all 120 unverified; every later pass would have done the same.
  - New tool `kg_record_unsupported(target_id, kind, note)`, 36 in all. The grounder calls it for each pin it
    leaves unverified, saying what it looked for and did not find. It writes one line, with the signatures of
    the current sources and of the pin, to `.kg-unsupported-pins.jsonl` beside the canon, and sets no state.
  - `kg_ground_plan` leaves a recorded pin out while the sources and the pin are unchanged, and counts it in
    `queue.unsupported_waiting`. A change to either offers it again, and so does a focus that names it.
  - The record is refused for anything but an unverified `[diverge]` pin, so it cannot hide an ordinary
    proposal from the queue.

### Upgrading

- Nothing to do. The canon is unchanged, and `pyproject.toml` changes only its version line, so the venv is
  not rebuilt.
- The first `/burgess:kg-ground` after the update judges each unverified pin once more and records it. Later
  passes leave those pins out until you add or edit a source.
- The views carry the 0.20.0 mark, so the first read that projects re-renders them, with the same look.

## 0.20.0 — 2026-11-21

`/burgess:kg-diverge` keeps its map of clichés. A session opens with the clichés it is avoiding, ends by
checking the ideas against the ones it set aside, and can carry the clichés into the graph.

### Added

- **The engine keeps the cliché map.**
  - Before generating, the agent maps the obvious answers to the brief: some it generates away from, and
    the rest it sets aside to check the ideas against. Until now the map lived only in the conversation, so
    a compaction lost it and no export held it.
  - The first `kg_diverge_ingest` now takes it as `cliches`. The engine numbers the clichés `o1`, `o2`, …,
    keeps them for the session, and `kg_diverge_recall` returns them.
  - Nothing in the geometry reads them: the slate, the parents and the monitor are the same with or without
    the map.
- **Round 1 opens with the clichés being avoided.**
  - In the three test sessions of 2026-11-21, two agents listed what they avoided and one named a single
    cliché in passing.
  - The set-aside clichés stay hidden until the session ends, so your choices cannot steer the ideas away
    from them before the check.
- **The end of the session checks the ideas against the set-aside clichés.**
  - `kg_diverge_export` lists the map in a new Clichés section. For each set-aside cliché it names the
    three ideas closest to it by cosine similarity in the session's embedding space.
  - That reading is advisory and ranks nothing. The command shows it when the session ends.
- **Clichés can go into the graph, when you ask.**
  - `kg_diverge_materialize(project, cliche_ids=[…])` writes each one as a `cliche-<brief>-<id>` node in the
    hypothesized lane. A cliché needs no pin, and a call with `cliche_ids` alone carries no pins.
  - `/burgess:kg-ground` judges a cliché like any proposal: grounded when a source supports it, rejected when
    none does. An obvious answer claims what is usual, so a source that does not say it is worth knowing.
  - A cliché in the graph never joins the brief's discards.

### Upgrading

- Nothing to do. The canon is unchanged, and `pyproject.toml` changes only its version line, so the venv is
  not rebuilt.
- A session begun on 0.19.8 has no stored map: its export has no Clichés section, and there is nothing to
  carry. A new session stores one from its first ingest.
- The views carry the 0.19.8 mark, so the first read that projects re-renders them, with the same look.

## 0.19.8 — 2026-11-21

A follow-up from two `/burgess:kg-diverge` test sessions on 0.19.7 (Windows, 2026-11-21, 60 ideas each),
after their ideas were carried into the graph.

### Fixed

- **Every round ends by saying what reaches the graph.**
  - No round said that nothing enters the graph unless the user asks, or that only pinned ideas can be
    carried. After the two sessions the user asked whether the ideas had gone into the graph, and then why
    only the 10 pinned ideas of 120 could.
  - Each round now ends with one line: nothing goes into the graph unless you ask; when you do, the pinned
    ideas go in, and any other idea you name is pinned first.
- **The command says how to carry an idea that is not pinned.**
  - `kg_diverge_materialize` takes pins only, so the agent pins a named idea first with
    `kg_diverge_remember`. It also says what that pin does besides: the idea becomes a parent of every later
    round of the brief, and its discard is lifted if it had one.
  - It also says that every idea in the graph comes back in each `/burgess:kg-ground` pass while it stays
    unverified. In the test, the pass over the 120 cost about $2.55.
- **The pin prompt names the right door.** It said pinned ideas reach the graph through
  `/burgess:kg-generate`'s propose lane. They go in through `kg_diverge_materialize`, from
  `/burgess:kg-diverge` itself.

### Upgrading

- Nothing to do. The engine and the canon are unchanged, and `pyproject.toml` changes only its version line,
  so the venv is not rebuilt.
- A session that already ran `/burgess:kg-diverge` keeps the old text. A new session uses the new one.
- The views carry the 0.19.7 mark, so the first read that projects re-renders them, with the same look.

## 0.19.7 — 2026-11-21

Three follow-ups from the first field `/burgess:kg-diverge` session on 0.19.6 (Windows, 2026-11-20/21, five
rounds, 60 ideas). The session itself went cleanly: every idea carried its explanation, and the export plus
one copy took 54 seconds.

### Fixed

- **The parents keep two diverse ideas beside any number of pins.**
  - `kg_diverge_parents` counted the pins toward its default `k=4`, so three pins left one diverse parent and
    four left none. In the field session the agent raised `k` by hand: to 5 in round 3 on its own, then to
    the pins plus two at the user's request.
  - The parents are now every pin plus at least two diverse elites, whatever `k` says. With up to two pins
    nothing changes, and an explicit larger `k` is still honoured.
- **The diverse parents are drawn again each round.**
  - The max-min walk away from the pins is fixed for a fixed set of pins. In the field session it bred from
    c2g and c2k in round 3 and again in round 4, and only a new pin changed one of them in round 5. The tool
    description said the parents were "DPP-sampled"; they never were.
  - The diverse elites are now drawn by D² sampling, the k-means++ seeding rule: each pick is drawn with
    probability proportional to its squared distance from the nearest idea already chosen. The draw is keyed
    by the seed and the generation, so the same call within a round returns the same parents and the next
    round draws again.
- **One question reaches this round's ideas even when the slate does not change.**
  - The slate is picked from every idea of the session, and in the field session it was the same in rounds
    2, 3 and 4. The A-vs-B questions came only from the slate, so rounds 3 and 4 asked only about ideas of
    rounds 1 and 2, and none of the 24 ideas of those two rounds was ever compared.
  - When no question the slate yields names an idea of this round, the second one now gives way to the
    most informative unanswered pair that does, even with an idea the slate left out. When a slate question
    already names one, the questions are unchanged.
  - The command asks such a question by the idea's id, as it explained the idea in the rest of the round,
    and tells the agent to leave `k` alone.

### Upgrading

- Nothing to do. The canon is unchanged, and `pyproject.toml` changes only its version line, so the venv is
  not rebuilt.
- A session begun on 0.19.6 can go on: its next `kg_diverge_parents` call follows the new rule, and its next
  ingest the new questions.
- The views carry the 0.19.6 mark, so the first read that projects re-renders them, with the same look.

## 0.19.6 — 2026-11-20

One more follow-up from the second field `/burgess:kg-diverge` session (Windows, 2026-11-19), reviewed after
0.19.5 was released.

### Fixed

- **`/burgess:kg-diverge` saves every idea through the engine.**
  - At the end of both field sessions the user asked for every idea in a Markdown file, each one explained.
    No tool returned the ideas, so the agent built the file itself. On 2026-11-19 it read the session's
    store and its own transcript with Bash scripts, recovered from that transcript the explanations of the
    rounds before two compactions, and generated the file with a 37 KB script. That took ten permission
    prompts and about two hours of waiting. 0.19.5 then told the command never to read `.kg/diverge/`,
    which left the export with no sanctioned way at all.
  - New tool `kg_diverge_export(project, brief)`, 35 in all, writes every idea of the session to one
    Markdown file and returns its path. Each idea carries its text, its explanation, its descriptor, its
    operator and parents, the slates that showed it, and the user's pins, discards, comparisons and
    materializations. The divergence CLI has an `export` subcommand too.
  - A candidate may now carry an `explanation`: the two or three plain lines, with an example, that the
    agent shows the user. The engine keeps it with the idea and returns it when the idea comes back on a
    later slate. It is never embedded, so it cannot move an idea. Each record also notes its batch and the
    batches whose slate showed it.
  - The command writes the explanation when it generates an idea (step 4), presents it in step 7, and
    calls the export in a new step 11. It says never to build the file with Bash, a script or Write. If
    the user wants the file elsewhere, such as Downloads, one copy command asks for permission once.
  - The file goes under the brief's state folder, `.kg/diverge/<brief>/ideas-<brief>-<session>.md`, and
    never in the project root. In the field the project folder is also the source folder, and
    `/burgess:kg-build` reads every `.md` at its top level, so an export there would come back as a source
    document. The engine never writes to a path the agent names.

### Upgrading

- Nothing to do. The canon is unchanged, and `pyproject.toml` changes only its version line, so the venv is
  not rebuilt.
- A session begun on 0.19.5 can go on. Its earlier ideas have no explanation and no batch number, so the
  export lists them first, under "Earlier ideas", and names them in `unexplained`.
- The views carry the 0.19.5 mark, so the first read that projects re-renders them, with the same look.

### Tests

- `tests/test_fix_diverge_export.py` (12 tests):
  - The explanation is kept on the record and on later slates, and must be text. It never moves an idea:
    the same ideas with and without explanations land, score and slate identically.
  - Records note their batch and the slates that showed them.
  - The export holds every idea with what was done with it, and changes no state. It lands under the
    brief's state folder, where neither a directory source nor a recursive glob reads it; the same file in
    the project root would be a source document.
  - There is one file per session. A second export in the same session replaces it; a later session's
    export leaves the earlier file alone and names its pin. A project never inited, or whose session was
    replaced, gets an error that says why. The CLI exports too.
  - The tool descriptions and the command say what is kept, where the file goes, and that the agent never
    builds it.
- `tests/fusion/test_diverge_surface.py` counts 35 tools.
- Against 0.19.5, 11 of the 12 fail. The one that passes pins what 0.19.5 already did: it ignored the
  field, so an explanation could not move an idea.
- 2280 → 2292 passed, 3 skipped.

## 0.19.5 — 2026-11-20

Three follow-ups from the second field `/burgess:kg-diverge` session (Windows, 2026-11-19, 48 ideas over 3
rounds), the first on 0.19.4.

### Fixed

- **`/burgess:kg-diverge` reads its files by path, and never with Bash.**
  - The command named its references as `references/operators.md` and its templates as `pack/domains/...`,
    relative paths that lead nowhere from the project. The agent searched for them with find, cat and sed.
    Every Bash read outside the project asks the user for permission: seven such reads waited 96 minutes,
    most of it before the first round, while the user was away.
  - The command now names each file under `${CLAUDE_PLUGIN_ROOT}`, which Claude Code fills in, and says to
    open it with the Read tool.
  - `kg_diverge_init` returns the resolved axes, the unit and how many candidates to draft, so there is no
    template to open for them.
  - `kg_diverge_recall` also returns the session id, the seed and the axes. A new step-8 paragraph says to
    call it first after a compaction and never to re-init with another session id. The field session had
    read the state files with Bash instead.
- **A healthy first batch is no longer reported as a collapse.**
  - Until two batches calibrate it, the monitor compared mean cosine with 0.55, a value tuned on the test
    embedder. Under the default embedder (potion) healthy batches ran 0.45–0.58 in the field. The session's
    first batch scored 0.58 and was regenerated as collapsing; its fourth scored the same and passed,
    against the calibrated 0.69.
  - The cold-start threshold is now the embedder family's own, like the near-duplicate threshold: 0.55 for
    `hash`, 0.67 for `static`. 0.67 is what the calibrated rule computes from a typical healthy baseline
    (0.52 + 0.15). A domain can still pin `engine.monitor_cos_threshold`.
  - The cost is measured too (DECISIONS, 2026-11-20). Under potion, similarity follows idea length about as
    much as sameness, so a same-mechanism batch of long ideas (0.56–0.62) is no longer flagged in the first
    batch. The calibrated rule misses most of those too. A template-like collapse (0.89) is still flagged.
- **Comparisons and repeats are described as they work.**
  - The session told the user a lost idea came back because «las comparaciones pesan poco en la
    selección». The slate and the parents do not read comparisons at all: the engine only stops asking an
    answered pair and tallies the answers for recall. `kg_diverge_remember`'s description and step 7 now say
    so.
  - It also suggested discarding ideas because they kept coming back to the slate. Step 7 now says the
    slate draws from every idea so far and that earlier ideas get a one-line summary. A repeat is no reason
    to discard: a discard is negative memory, and one of those ideas was the parent of two later ones.

### Upgrading

- Nothing to do. The canon is unchanged, and `pyproject.toml` changes only its version line, so the venv is
  not rebuilt.
- A domain that pinned `monitor_cos_threshold` keeps its value. Without a pin, a session's first two
  batches are judged by the embedder's threshold. From the third, the calibrated rule takes over, unchanged.
- The views carry the 0.19.4 mark, so the first read that projects re-renders them, with the same look.

### Tests

- `tests/test_fix_diverge_paths_coldstart.py` (16 tests):
  - Every reference and template the command names is a `${CLAUDE_PLUGIN_ROOT}` path that exists, and no
    relative path is left. The Read-only rule and the compaction paragraph are there.
  - init returns the resolved axes. recall returns the session context, and leaves it out for a project
    never inited. The tool descriptions say both.
  - Each embedder family has its cold-start threshold, and the config leaves it to the embedder unless
    pinned. The field's first batch passes under `static` and still flags under `hash`, and a pin wins. A
    template-like collapse still flags, the calibrated rule is unchanged, and a full ingest uses the
    embedder's threshold.
  - The remember description and step 7 describe comparisons and repeats as they work, and a comparison
    does not change the next slate.
- `tests/fusion/divergence/test_engine_config.py` expects the `null` default.
- Against 0.19.4, 14 of the 16 fail. The 2 that pass pin what 0.19.4 already did: recall on a project
  never inited, and a comparison leaving the next slate alone. Two of the 14, the calibrated rule and the
  template-like collapse, fail there only because the monitor's helper took no embedder.
- 2264 → 2280 passed, 3 skipped.

## 0.19.4 — 2026-11-19

Three follow-ups from the first field `/burgess:kg-diverge` session (Windows, 2026-11-16 to 11-19, 86 ideas
over 7 rounds), reviewed after 0.19.3.

### Fixed

- **A leidenalg that cannot load keeps the graph's communities Leiden.**
  - On 2026-11-18 Smart App Control refused leidenalg's native library at two engine starts on the field
    machine, while python-igraph's own DLL, a core import, loaded. Through 0.19.3 the projection then fell
    to networkx label propagation, a different algorithm with different communities. regroup's re-partition
    fell to asynchronous label propagation.
  - `projector.leiden_membership` runs leidenalg when it loads. Otherwise it runs igraph's built-in
    `community_leiden` on the same objective: modularity at the given resolution, seeded through a private
    generator, so the run is deterministic and the global `random` state is untouched.
  - The projection and regroup's re-partition both use it. Label propagation is left for an engine without
    igraph.
  - Where leidenalg loads, the communities are exactly as before.
  - The bootstrap probe and the engine's preload log now say igraph's Leiden is used instead.
- **The README's test count is the Linux run's again.** 0.19.3 recorded the Windows run (2254 passed, 4
  skipped). Linux, where the earlier counts were taken, gives 2255 passed, 3 skipped on 0.19.3.

### Changed

- **`/burgess:kg-diverge` presents the rest of each round.**
  - After the engine's slate, step 7 lists every other idea ingested that round, in two or three plain
    lines with an example, and invites pinning any idea of the round.
  - In the field session, round 1 showed only its slate and round 2 showed the rest as a one-line table.
    The user could not tell what those ideas were about («Así no sé de qué van»), and pinned one idea that
    had never been explained.

### Upgrading

- Nothing to do. The canon is unchanged, and `pyproject.toml` changes only its version line, so the venv
  is not rebuilt.
- Where leidenalg loads, nothing else changes either. Where it does not, the next projection draws Leiden
  communities through igraph instead of label propagation, so they can differ from what label propagation
  drew.
- The views carry the 0.19.3 mark, so the first read that projects re-renders them, with the same look.

### Tests

- `tests/test_fix_leiden_igraph_fallback.py` (7 tests):
  - Without leidenalg, the projection keeps Leiden communities, and the fallback is igraph's own Leiden,
    not label propagation; the karate club tells the two apart.
  - It is deterministic and leaves the global generator alone.
  - With leidenalg, the result is unchanged. Without igraph, it falls back to label propagation.
  - regroup's re-partition uses it, and the preload log names it.
- `tests/test_fix_diverge_presents_rest.py` (2 tests): the rest of the round is presented after the slate,
  and any idea of the round can be pinned.
- `tests/test_bootstrap.py` and `tests/test_resilience.py` follow the probe's new wording.
- Against 0.19.3, 6 of the 9 fail. The 3 that pass pin what 0.19.3 already did: the result with leidenalg,
  the last resort without igraph, and two cliques, which label propagation also separates.
- 2255 → 2264 passed, 3 skipped.

## 0.19.3 — 2026-11-18

Found on the same Windows install, on 0.19.2, with Smart App Control on. A /burgess:kg-diverge session at 62
ideas sent a round of 12. That ingest is the one that crosses the open-axis freeze threshold (2 × 32
mechanism embeddings), where the engine fits k-means once. Both attempts hung with the engine process idle,
no CPU at all, until the MCP connection closed after about two minutes. Nothing was saved. The ingests before
it had worked.

The fit imported `sklearn.cluster.KMeans`, the first import of `sklearn.cluster` in the session. Its import
chain loads `sklearn/neighbors/_kd_tree.cp314-win_amd64.pyd`. The CodeIntegrity log recorded Application
Control refusing that file, and a bare `from sklearn.cluster import KMeans` in the engine venv hung or failed
with "DLL load failed". The same log shows `leidenalg`/`igraph` DLLs refused at every engine start. The
projector already falls back to label propagation for those, and this release leaves them alone.

### Fixed

- **The open-axis k-means no longer imports scikit-learn.**
  - `archive.kmeans` runs Lloyd's algorithm with k-means++ seeding in numpy alone.
  - It is deterministic in the seed, keeps the best of 10 runs, and re-seeds an emptied cluster.
  - By the time of the freeze numpy is already loaded, so the fit is no longer the first thing to load an
    unvetted binary.
  - On a copy of the session that hung, the same round now freezes the partition and finishes in 4 s.
- **The divergence import probe checks what the default path imports: numpy and model2vec.** scikit-learn is
  now needed only by the offline `hash` embedder.

### Upgrading

- A partition already frozen by sklearn's k-means is kept as stored; nothing is refit.
- A session that has not reached the threshold will freeze with the numpy fit. Its cell boundaries differ from
  what sklearn would have drawn. That affects only which open-axis niche an idea lands in, never a verdict.

## 0.19.2 — 2026-11-16

Found on the Windows install the same day, on 0.19.1, with Smart App Control on. At 12:48 UTC Windows stopped
trusting the engine venv's `python.exe`, a file that had run the engine for days. On Windows a venv's
`python.exe` is a copy of its base interpreter's launcher, not the interpreter. uv had built the venv on its
own managed CPython 3.12.13, whose launcher is unsigned. bootstrap itself runs on the PSF-signed python.org
3.14.3, but `uv sync` was given no interpreter and preferred the managed one.

At 13:02 the next session could not start the venv's Python, so the readiness check failed and a rebuild
began. The rebuild installed every package, then the import check failed with `OSError: [WinError 4551]` and
the venv was removed. Five rebuilds failed the same way. Every launch said the environment was "still being
set up in the background", normal after an update, and suggested `MCP_TIMEOUT`. The cause was only in
`provision.log`. A venv built on the python.org interpreter started.

### Fixed

- **On Windows the engine venv is built on the Python that runs the setup.**
  - `uv sync` gets `--python` set to the interpreter running bootstrap, the one the setup already found and
    checked to be ≥ 3.10. The venv then carries that interpreter's launcher, signed for a python.org install.
  - A `UV_PYTHON` the user set is kept. Other platforms keep uv's choice, since there a venv's interpreter
    is the base one itself.
- **A failed build is reported as one.**
  - A build that fails leaves `provision.failed` beside `provision.log`: when it failed and why, in one
    line. When Application Control refused a program, the line says so and names the refused file, which
    Windows' own error leaves out. A provision that ends ready removes the record.
  - A refused program, an OSError, now ends the build with that line instead of a bare traceback, and so
    does every other OSError raised during the build.
  - The MCP launcher stops waiting as soon as a build fails. It says the environment could not be built,
    gives the cause and the log, and says waiting longer will not help.
  - When a build is still running at the end of the window after an earlier failure, the launcher says
    what failed last time instead of calling it a first-session setup.

### Upgrading

- A venv that works is not rebuilt by this release.
  - The stamp follows the venv's own interpreter, so a Windows venv built on uv's managed Python stays as
    it is until something else forces a rebuild. That rebuild then uses the setup's interpreter.
  - To move such a venv now, delete it from the plugin's data folder and start a session.
- On the Windows install of the field report the venv is gone, so the first session after updating builds
  one on the python.org Python. It downloads the packages for that version, which can take a few minutes:
  reconnect from `/mcp` when it is done, or start that session with `MCP_TIMEOUT=600000`.
- Nothing changes in the canon.

### Tests

- `tests/test_fix_windows_signed_venv.py` (14 tests):
  - On Windows `uv sync` gets the running interpreter. A `UV_PYTHON` the user chose is kept, and other
    platforms keep uv's choice.
  - A refused program fails the build with a record that names it, and the runner carries the program it
    started. A failed step, a timed-out step, and a refusal with a message are recorded too. A provision
    that ends ready removes the record. The launcher reads the file bootstrap writes.
  - The launcher's wait ends when the build fails, and a record counts only from the launch's start.
    End to end, against a stand-in bootstrap: a build that fails inside the window is reported as failed,
    with its cause, long before the window ends. A build still running after a failure says what failed
    last time.
- Against 0.19.1 all 14 fail: the platform helper they patch does not exist there, nothing writes the
  record, and the launcher's wait has no failure to end on.
- 2235 → 2249 passed, 3 skipped.

## 0.19.1 — 2026-11-16

Found on the second field `/burgess:kg-perturb`, on 0.19.0. It re-read «Síntesis - Fábricas de software.md», one
of the graph's own sources, with the graph's known nodes. All 20 of the second construction's nodes took an id
the graph had, and its 10 edges all repeated the graph's own: 9 grounded, and 1 the graph had rejected.
`kg_generate(ensemble)` returned no candidate and an empty note. The session hashed the canon with Bash to check
for a leak, and ran a script over the canon to learn why nothing came out. Most of the run's 68 minutes went to
waiting on those commands' approval. Reviewing the run showed that the command's own leak check could no longer
see a leak.

### Fixed

- **`/burgess:kg-perturb` checks the primary canon with a digest, not with counts alone.**
  - Since 0.19.0 the second reading writes the graph's own ids, and declares those nodes with a label and body of
    its own. A write that lost its `construction=` routing would land on the graph's existing nodes. It would
    rewrite their labels, and the bodies of the unverified ones. Every count would stay the same, so the
    command's check, counts unchanged, could not see it. This was verified on a test canon.
  - `kg_metrics(digest=true)` adds `canon_digest`, a sha256 over the canon's note files (names and bytes), read
    from disk. The command reads counts and digest before the extractor starts and again after it returns. If
    either moved, it stops before cross-generating and does not ground. The check needs no Bash.
  - The field project has no version control, so a rewrite there could not have been undone. In the field run
    nothing leaked: the session's own Bash hash was identical before and after.

### Added

- **The ensemble step says how the second reading's edges fared.**
  - With a second construction, `kg_generate` carries `ensemble`. It splits the construction's live `edges`
    into `ends_missing`, `repeated`, `joined_otherwise`, `untyped`, `known_failures` (with
    `known_failure_ids`) and `new`. The split follows the order the step decides in, and the parts sum to
    `edges`.
  - When none is new, `note` says why and names the known failures. When the top-`k` cut leaves new edges out,
    `note` says how many there were.
  - `/burgess:kg-perturb` reports from it, skips the generator when there is no candidate, and never re-derives
    the outcome from the canon.

### Upgrading

- Nothing to do. The canon is unchanged, and `kg_metrics()` without `digest` answers as before.
- The views carry the 0.19.0 mark, so the first read that projects re-renders them, with the same look.

### Tests

- `tests/test_fix_perturb_leak_check.py` (14 tests):
  - `kg_metrics` without `digest` is unchanged. The digest holds across reads and across a routed second
    construction. It moves on an unrouted rewrite of known nodes while every count holds. It holds on an
    idempotent rewrite and sees a hand edit. The tool takes `digest`.
  - The tally accounts for every live second edge, and its `new` matches what the ensemble step proposes.
    `kg_generate` says why nothing is new (the field case), and when the top-`k` cut leaves new edges out. Only
    an ensemble over a second construction carries a tally.
  - The command, the tools reference and the commands guide name the digest and the tally.
- Against 0.19.0 the module does not import, because `ensemble_tally` does not exist, so all 14 fail.
- 2221 → 2235 passed, 3 skipped.

## 0.19.0 — 2026-11-16

Found on the first field `/burgess:kg-perturb`, on 0.18.1. It re-read `fronteras-de-centralizacion.md`, one of
the nine sources the graph was built from. The second construction gave 13 of its 39 nodes an id the graph had,
so the ensemble step could compare 4 of its 22 edges, and 3 of those the graph already held grounded. The fourth
was new: `tcp-ip-frente-a-osi grounds regla-de-centralizacion`, read off «TCP/IP frente a OSI es el caso
canónico. … Ganó el que acordó menos.». The ensemble step proposed it as `regla-de-centralizacion bridges
tcp-ip-frente-a-osi`, with no text. Its ends' own edges lie in different sections, so the grounder saw no
passage, and rejected it `no-support`. A targeted extraction wrote the `grounds` edge the same day.

### Added

- **The ensemble step proposes the edge the second construction wrote.**
  - For each pair the second construction joins and the graph does not, the candidate is that construction's
    own edge: its relation, its direction, and `passage`, the span it was written from with its file. Each such
    edge is checked against failure memory on its own id.
  - A pair whose second-graph edge records no relation, as in a pre-built graph.json that carries none, is
    still a plain `bridges` with no passage.
  - `kg_generate` marks each passage `in_source`, whether it verifies against the configured sources, the only
    text a grounder judges against. It counts them in `passages`, and `note` says when some lie outside the
    sources. The span leaves through the session scrub, so its placeholders restore on the way back.
- **A proposal keeps its passage when the graph's sources hold it.**
  - `kg_propose` takes an edge's `passage` and checks it against the configured sources, placeholders restored
    first. When it holds, the proposal's notes open with `passage: {"span", "source_file"}`, the file being the
    one that holds it. Otherwise nothing is kept, and the edge is written as any proposal is.
  - Only the engine writes that segment: one an item's own notes open with is dropped. The response reports
    `passages`: the ids recorded, and the ones not recorded with the reason (`passage-not-in-source`,
    `passage-too-short`, `passage-malformed`).
  - A passage is never the proposal's span. A proposal is still promoted only on support a grounder supplies.
- **The grounder is shown the passage.**
  - `kg_ground_item` gives such a proposal `passage`: the span, `in_source` (the engine's own check, now), and
    when it holds, the section, title and excerpt around it. Every other edge has `passage: null`.
    `shared_context` still comes with it.
  - The grounder's contract says to judge the passage as an extractor's span, and to copy it as `support_span`
    when it states the relation. `in_source` false is no support. The `/burgess:kg-ground` batch prompt names it.
- **A second reading reads with the graph's ids.**
  - `kg_section(source_file, section, construction=, source=)` serves a section of the second construction's
    source, cut and scrubbed by the construction so its own `kg_write` restores the placeholders. Its
    `known_nodes` are the graph's own.
  - The read is recorded on the construction's side, so it never stands behind an edgeless record of the
    graph's build.
  - `/burgess:kg-perturb`'s extractor now reads section by section through it, writes a concept under the
    graph's id, and declares it in the construction's canon.

### Changed

- **`/burgess:kg-perturb` says what a second reading can ground.**
  - The command, the generator's and extractor's contracts, the tools and contract references, the skill, the
    README and the tutorial now say what a second reading can ground.
  - Re-reading one of the graph's own sources gives a second opinion on its extraction. An outside document
    mostly previews what it would connect, because the grounder judges against the graph's own sources only.
  - To make an outside document count, add it to the sources and run `/burgess:kg-build`.
  - The report says how many proposals carry a passage the grounder will see.

### Upgrading

- Nothing to do. The canon format is unchanged: a passage lives in a proposal's notes.
- Proposals written before 0.19.0 carry no passage, and are judged as before.
- A second construction left from 0.18.1 is wiped the next time `/burgess:kg-perturb` builds one under that
  name, as before.
- The views carry the 0.18.1 mark, so the first read that projects re-renders them, with the same look.

### Tests

- `tests/test_fix_perturb_second_reading.py` (28 tests):
  - the ensemble step proposes the second construction's own edge and passage, keeps a plain `bridges` for an
    untyped pair, checks each edge against failure memory on its own id, skips a rejected one, and no other
    mechanism carries a passage;
  - `kg_generate` marks a passage in and out of the sources, and a passage leaves scrubbed and restores at
    `kg_propose`;
  - `kg_propose` records a passage that holds, finds its file when none is named, and keeps none that is
    outside the sources, short or malformed, nor one an item's own notes open with;
  - `kg_ground_item` shows the passage and its excerpt, shows a passage the source no longer holds as not in
    source, and shows none for any other edge; the proposal grounds on its passage;
  - `kg_section` serves a second construction's section with the graph's known nodes, records the read on the
    construction's side only, and takes `construction` and `source` together and without `leads`;
  - the field case end to end, and the notes segment's round trip;
  - the command, the contracts, the batch prompt and the tools reference name it.
- Against 0.18.1 the module does not import, because the passage helpers do not exist, so all 28 fail.
- Replayed on a copy of the field canon and the field's second construction, with the targeted edge taken out:
  - the one candidate is `tcp-ip-frente-a-osi grounds regla-de-centralizacion`, its passage in the sources;
  - `kg_propose` keeps it;
  - `kg_ground_item` shows section 2, «1. Tres pruebas para cualquier decisión de diseño», in a 2974-character
    excerpt that holds the line restating the rule.
- 2193 → 2221 passed, 3 skipped.

## 0.18.1 — 2026-11-15

Found on the field re-judge of the one generated edge that had grounded, on 0.18.0. The user gave one grounder
only the edge's id, but the grounder's contract carried that very edge's pair, with a reading of it, as an
example.

### Fixed

- **The grounder's example of a proposal's passage that states another relation comes from the demo corpus.**
  - 0.18.0 illustrated its "No lead" rule with `§5 states andamiaje-rivaliza-con-fine-tuning attacked_by
    o1-sin-prompting, not bridges`. That is the field pair of the one generated edge still standing, and the
    reading of it that a re-judge was about to test.
  - The re-judge rejected the edge `wrong-relation` with that lead. The grounder reported that its note "names
    the same attacked_by edge as the contract's own example for this pair".
  - The lead's own grounding, next, would have read a contract asserting that the source states it.
  - Now the example is the proposal `generality-confound bridges specificity` against `examples/source.md`, whose
    §1 states `generality-confound attacked_by specificity`. The contract's other examples use the same corpus.
  - No agent-facing text names that field pair.

### Upgrading

- Nothing to do. The canon is unchanged.
- The re-judge's verdict stands. Rejecting `bridges` holds on its own: the passage never makes the head the node
  that joins two communities.
- The lead `andamiaje-rivaliza-con-fine-tuning attacked_by o1-sin-prompting` is pending. Its own
  `/burgess:kg-ground`, after `/burgess:kg-build --leads` writes it, is the independent test of `attacked_by`.
  Run both on 0.18.1.
- The views carry the 0.18.0 mark, so the first read that projects re-renders them, with the same look.

### Tests

- `tests/test_fix_neutral_proposal_example.py` (3 tests):
  - the example is a proposal against the demo corpus, with the demo ids the contract's other examples use;
  - the demo source states the example's relation in its §1;
  - no agent-facing text names the field pair.
- Against 0.18.0, 2 of the 3 fail. The one that passes pins the premise: the demo source's §1 states the example.
- 2190 → 2193 passed, 3 skipped.

## 0.18.0 — 2026-11-15

Found on the field `/burgess:kg-ground` that judged the fourth generation, on 0.17.1: 40 proposals in four
batches, 39 rejected for no support and one grounded. `kg_ground_item` gave a proposal its two nodes and no
source text, so how a proposal was judged depended on its grounder. Three grounders looked the ends up with
`get_node` and `kg_context`, and the fourth judged its twelve proposals on the nodes alone.

### Added

- **A proposal comes with the passages where its ends meet.**
  - For an edge with no span, `kg_ground_item` returns `shared_context` in place of `context`. Its `sections`
    are the source sections where both ends are discussed, at most three, each with excerpts. It also lists
    where each end is discussed (`source_node_sections`, `target_node_sections`, at most 12 each), with totals.
  - An end is discussed where the span of one of its live edges lies: in the edge's named file, or else in the
    first configured file that holds the span. A node promoted on a support span is also where that span lies.
    Rejected, failed and obsolete edges do not count.
  - The nearest pair comes first: the section with the fewest paragraphs between a span of one end and a span
    of the other. A section's excerpts fit in 3000 characters together. When the passage from one span to the
    other fits, it is one excerpt, widened with its neighbours; otherwise each span gets up to 1500 characters.
  - So an empty `sections` means one of two things. Either both ends are discussed but never together, or an
    end could not be placed. The grounder's contract tells the two apart.
  - Replayed on a copy of the field canon, the 104 rejected proposals split into 19 with a shared section, 61
    whose ends are both discussed but never together, and 24 star edges into a compression node with no span
    edge.
  - For the one proposal that grounded, `andamiaje-rivaliza-con-fine-tuning bridges o1-sin-prompting` (its own
    span left out), it returns the section «2. Los mecanismos…» with the passage that holds its support span.
  - A call takes about 55 ms, against 18 ms for an edge with a span. It returns at most about 6800 characters.
- **The grounder judges a proposal against it.**
  - The contract says how. Support from the source is a span copied from the excerpts that states the
    relation. A citation from outside the source still goes in `support_note`.
  - Reject `no-support` when both ends have sections and none is shared, unless such a citation supports it.
  - When an end has no section, judge from the node bodies and `get_node`.
  - The `/burgess:kg-ground` batch prompt names `shared_context`.

### Changed

- **A lead on an edge with no span is refused.**
  - `/burgess:kg-build --leads` writes a lead from the rejected edge's span. A lead on a proposal therefore sat
    in `leads_unlocated`, which reported its span as gone from the source.
  - Now `kg_ground` refuses such a lead before any state change. When a proposal's passage states another
    relation, the grounder rejects it `no-support` and names that edge in the note.
  - No field proposal carries a lead.

### Upgrading

- Nothing to do. The canon is unchanged, and the new field is read-only.
- The views carry the 0.17.1 mark, so the first read that projects re-renders them, with the same look.

### Tests

- `tests/test_fix_hypothesis_shared_context.py` (17 tests):
  - a proposal gets the section where both ends are discussed, as one passage when the spans are near;
  - ends never discussed together share no section, and each end's list says where it is;
  - an end with no span edge is not placed;
  - only live edges place an end;
  - an existing edge between the two ends places both;
  - an edge with a span keeps its `context` and gets no `shared_context`;
  - a node promoted on a support span is placed by it;
  - the excerpts leave through the session scrub, and restore;
  - at most three sections, nearest pair first, and at most twelve per end;
  - the pure helpers: the gap between two spans, one passage or one excerpt each, the promotion paragraphs,
    and the span check's own matching;
  - a lead on an edge with no span is refused before anything changes;
  - the grounder's contract, the batch prompt, the tools reference and the MCP description name the new field.
- Against 0.17.1, all 17 fail: the field and its helpers are new there, and 0.17.1 took a lead on a
  proposal.
- 2173 → 2190 passed, 3 skipped.

## 0.17.1 — 2026-11-15

Found on the field `/burgess:kg-ground` that judged the second generation, on 0.17.0. 25 of its 26 items were
rejected for no support, and those verdicts were right. The 26th was a star edge, grounded on an outside citation
into a compression node that another grounder rejected in the same second.

### Fixed

- **A proposed node is judged in one batch with its star.**
  - `kg_ground_plan` put the queued nodes first and cut the queue every 12 items, with the edges in id order. One
    generated compression sat in batch 1 and its six star edges in all three batches.
  - The batches ran in parallel. Batch 1 rejected the node, and at the same time batch 3 grounded
    `varios-llm-… collapses_into` that node, citing Knight & Leveson 1986 and Eckhardt & Lee 1985 (the second one
    from outside the corpus).
  - The new "claim" also brought `varios-llm-…` back into the hubs, and the adversarial grounder found nothing new
    there.
  - Now a queued node goes in one batch with the queued edges that touch it, and any queued node they reach, nodes
    first (`groundplan.node_star_batches`). Such a unit is never split. It starts a new batch when it does not
    fit, and is a batch of its own when it is larger than the batch size. A queue with no node is cut as before.
  - The grounder's contract tells it to judge the node first.
- **A proposal into a node that does not stand is not promoted.**
  - `kg_ground` now refuses to ground a `hypothesized` edge whose source or target is a rejected, failed or
    obsolete node, with a span or a citation alike. The refusal is `hypothesis-into-non-live-node`, naming the
    node and its state, and the grounder rejects the edge instead.
  - An edge with a span is judged on its span, as before.

### Upgrading

- Nothing to do. The canon is unchanged.
- The edge grounded on 2026-11-15 into the rejected node stays grounded until it is judged again. The session that
  ran the pass offered to have one grounder re-judge it. Rejecting it needs no support, so the new rule does not
  stand in the way.
- The views carry the 0.17.0 mark, so the first read that projects re-renders them, with the same look.

### Tests

- `tests/test_fix_node_with_its_star.py` (14 tests):
  - a node and the edges that touch it stay in one batch, and two queued nodes an edge joins share one;
  - a queue with no node is cut as before;
  - a unit larger than a batch is a batch of its own;
  - `kg_ground_plan` keeps the field's shape whole: two compressions, stars of 8 and 6, and 10 bridges whose ids
    sort first;
  - a proposal into a rejected, failed or obsolete node is refused, a citation included, and can be rejected;
  - a proposal into a live node still promotes;
  - an edge with a span into a rejected node is not refused;
  - the grounder judges a node before its star, and the command says a node comes with its star.
- Against 0.17.0, 11 of the 14 fail. The batching tests that fail there only because `node_star_batches` is new
  include the one that pins that a queue with no node is cut as before. The 3 that pass pin what must not
  change: a proposal into a live node, in both states, and a text edge into a rejected node.
- 2159 → 2173 passed, 3 skipped.

## 0.17.0 — 2026-11-15

Found on the second field `/burgess:kg-generate`, on 0.16.1. The 0.16.0 cap and star contract held: the ten
bridges spread over eleven nodes, and all 26 written items were accepted. But compression offered four
candidates and none of them was new, and the run's one shell step waited nine hours for the user.

### Changed

- **Compression offers nothing an earlier generation proposed.**
  - Two candidates came back under the exact ids, so with the exact members, of the two compressions the field
    `/burgess:kg-ground` had rejected the day before. `compression` took the failure memory but never read it.
    The session dropped both by hand and wrote itself a rule to check every later run.
  - The other two each held a compression grounded the day before, together with nearly every member it had been
    proposed over. Their 14 star edges asked again memberships the grounders had rejected against the older
    node: the known gap 0.16.0 recorded.
  - Now compression leaves out a candidate whose id is already a node, in any state. It also leaves out a
    community that a live compression node was already proposed over: at least half of the community's other
    members have a `collapses_into` edge into it, in any state.
  - A cluster that grew round an old compression can still be compressed, with the old node as a member.
    Leaving out every community that held a compression node would have blocked, on the field graph with its 24
    unjudged proposals live, two clusters of 21 and 18 members that had merged round the old nodes.
  - `kg_generate` returns what it left out as `compression_skipped`: `already_compressed` lists the compression
    nodes, and `already_proposed` gives each existing id with its state. `note` names them. The command hands
    the kg-generator every candidate returned.
- **A new tool, `kg_record_generation`, records a run in the absorption ledger.** The surface is now 34 tools.
  - Step 4 of `/burgess:kg-generate` was a sketch, so each session wrote its own merge script and ran it through
    the Bash tool. That writes outside the project, so it asked the user every time. The first field run took 12
    approvals, and the second run's one approval waited nine hours.
  - The tool advances the generation counter and tracks each node the run's `kg_propose` accepted, at its live
    degree, in the file `kg_absorption` reads. It skips, with the reason, an id the canon lacks, one already
    tracked, and a node that is not a proposal. It leaves a ledger it cannot read untouched.
  - `/burgess:kg-generate` holds no Bash any more, and says it needs no shell or file access, as
    `/burgess:kg-build` and `/burgess:kg-ground` do.

### Upgrading

- Nothing to do. The canon is unchanged, and the field ledger (generation 2, six tracked) is the shape the tool
  extends.
- The two nested compressions the second field run wrote stay. The next `/burgess:kg-ground` judges them with
  the other 24 items.
- The views carry the 0.16.1 mark, so the first read that projects re-renders them, with the same look.
- The Windows session's note says to drop rejected compression ids by hand before `kg_propose`. The engine does
  that now.

### Tests

- `tests/test_fix_generation_ledger_and_compression_filter.py` (20 tests):
  - compression still offers the fixture's specific cluster under the id of its members;
  - it leaves out a community a live compression was proposed over, grounded or unjudged, and reports the node;
  - a cluster that grew round an old compression is still offered, with the old node as a member;
  - a rejected compression node does not hold its community;
  - a candidate whose id is already a node is not offered again, whatever the node's state;
  - `kg_generate` returns `compression_skipped` and names it in `note`, only when compression runs;
  - `kg_record_generation` starts the ledger where `kg_absorption` reads it, extends one, keeps what it tracks,
    skips what is not a new proposal, advances the clock with no node, counts live edges only, leaves an
    unreadable ledger alone and extends the bare record shape;
  - a recorded node is scored once it is grounded;
  - the MCP wrapper takes an optional map;
  - the command records the run through the engine, holds no shell, and hands on every candidate.
- Two pins were rewritten. `tests/test_fix_field_eval_experiment.py` held the command's `DERIVED=…` ledger line,
  the 0.11.4 fix for a ledger written where the engine never looked; it now holds the tool call and no path.
  `tests/fusion/test_diverge_surface.py` counts 34 tools.
- Against 0.16.1, 18 of the 20 new tests fail, and so do both pins. The grown-cluster test fails there only
  because `compression_skips` is new: 0.16.1 offered that cluster too. The 2 that pass pin what must not change:
  the fixture's baseline, and a rejected compression node not holding its community.
- 2139 → 2159 passed, 3 skipped.
- **Field replay:** on a copy of the field canon stripped back to its state before the run, 0.16.1 gives the
  field slate: the same 14 candidates and scores. 0.17.0 gives the same 10 bridges and no compression, with all
  four in `compression_skipped`. On the copy's current state, with the run's 24 proposals live, both versions
  offer the two larger clusters, and only 0.16.1 offers the rejected id again.

## 0.16.1 — 2026-11-14

Found on the field `/burgess:kg-ground` that judged the first generation's 37 items, on 0.15.2. The verdicts
were right: 2 of the 33 proposed edges and 2 of the 4 compression nodes were grounded, and the rest were rejected
for lack of support. But three things those verdicts should have left behind were missing.

### Fixed

- **`kg_absorption` scored rejected nodes, over rejected edges.**
  - It read every tracked node and every edge of the derived graph. After the pass, all four compressions came
    back `fertile` at the degree each was born with (6, 6, 5 and 4), although two of them were rejected, and so
    were 19 of their 21 star edges.
  - Now only a tracked node the graph holds as `grounded` is scored, and its degrees count live edges only, as
    every other structural signal does. An edge lost since the generation counts as no growth.
  - The other tracked nodes are listed in a new `not_scored` field with their state (`unverified` = not judged
    yet, `rejected`, `failed`, `obsolete`), or `absent` when the graph no longer holds them, and `note` says how
    many. `tracked` still counts the whole ledger.
  - On a copy of the field data, the two grounded compressions are now scored at their one live edge each, and
    the two rejected ones are listed apart. No command decides anything on these statuses, so only the report
    changes.
- **A node verdict's note was dropped.**
  - `kg_ground` documented `note` as edge-only and ignored it for a node. The grounders rejected two compression
    nodes with a reason each, and the reasons survived only in the session's report and its memory.
  - Now the note is kept in the node's body as the paragraph `verdict (<state>): <note>`, after any support the
    promotion put there. Canon keeps a judged node's body when the node is written again, so the note lasts as
    an edge's notes do.
  - The grounder's contract now tells it to give a node the same one-line reason it gives an edge.
- **A promoted hypothesis did not record which file held its span.**
  - A hypothesized edge names no source file, so its support span is verified against every source. The two
    grounded star edges kept the span but not the file, so they were cited without their document.
  - Now the promotion records the first file that holds the span as the edge's `source_file`. That is the same
    file whose excerpt `kg_ground_item` shows. An edge that names a declared file keeps it.
  - A node's body gets a `grounding source: <file>` paragraph after its `grounding span:` one.
  - Each field span is in one file only: Retirar for the holdout-scenarios edge and for the hidden-check node,
    Fábricas for the correlated-failures edge.

### Upgrading

- Nothing to do. The canon is unchanged.
- Past verdicts are not rewritten. The two star edges grounded on 2026-11-14 keep an empty `source_file`, and the
  two rejected compression nodes keep no note. They verify and read as before.
- `kg_absorption` returns the new shape on its next call.
- The views carry the 0.16.0 mark, so the first read that projects re-renders them, with the same look.

### Not addressed

- 0.16.0's known gap stands: a compression is proposed again over its own star once the star is live.
- The adversarial grounder's suggestions for counter-edges outside its hubs are still recorded nowhere. This
  pass left two, the second time this has happened (the first was the field eval of 2026-11-10).
  `/burgess:kg-build --leads` reads only the leads of rejected edges.

### Tests

- `tests/test_fix_absorption_and_verdict_records.py` (14 tests):
  - absorption counts live edges only;
  - it scores only grounded tracked nodes and lists the rest with their state or `absent`;
  - a node that lost edges reads as no growth, and as `isolated` once it has none;
  - the tool path end to end, through `kg_propose` and `kg_ground`, with the note;
  - a node rejection keeps its note in the body;
  - a node grounding keeps its span, its file and its note, in that order;
  - a blank note adds nothing;
  - the note survives the node being proposed again;
  - `SourceSet.files_containing` lists the holding files in source order;
  - a promoted edge records the file of its span, keeps a declared file it names, and replaces an unknown one;
  - a citation promotion records no file;
  - a promoted node names its grounding source.
- Two pins in `tests/test_fix_server.py` held the old contract on purpose: a node's note was ignored, and the
  wrapper docstring said `note` is edge-only. They now pin the new contract, with the same purpose: a node note is
  accepted and kept in the body, and the docstring says where it goes.
- Against 0.16.0, 11 of the 14 new tests fail, and so do both rewritten pins. The 3 that pass pin what must not
  change: a blank note adds nothing, an edge that names a declared file keeps it, and a citation promotion
  records no file.
- The I5 snapshot test (`tests/fusion/test_generate_geometry.py`) gave its two arms the same corpus under two file
  names. Now that a promotion records its span's file, the two canons differed by that name alone. Each arm now
  reads a file of the same name in its own folder, and the assertion is unchanged.
- 2125 → 2139 passed, 3 skipped.
- **Field replay:** on a copy of the field canon and ledger, 0.16.0 gives back the field output exactly (four
  `fertile`, degrees 6, 6, 5 and 4), and 0.16.1 gives the result above.

## 0.16.0 — 2026-11-14

Found on the first field `/burgess:kg-generate`, on 0.15.2. The run wrote what it should: 16 candidates became 37
hypothesized items, all accepted, nothing judged. But its slate, and what the slate did to the graph, showed three
gaps. Each was checked on a copy of the field canon rebuilt to its state before the run, where 0.15.2 gives back
the field slate exactly: the same 16 candidates with the same scores.

### Changed

- **One node took the whole bridge slate.** All 10 bridges hung off `radar-meta`, and 11 of the 12 edge candidates
  touched it.
  - No node of that graph was a structural bridge: every community was one connected component, about 270 of them.
  - With the gate off, a node's strength was `structural_bridge + 1e-6·degree`, so the rank was degree alone. A
    pair scores the sum of its two ends, so the node with the most links (radar-meta, 12) paired with the top node
    of every other community.
  - radar-meta's specificity is 1.74 against a graph mean of 2.81: the generic hub §4 is meant to hold back.
- **The gate-off strength is weighted by specificity,** as `spec_betweenness` weights betweenness:
  `(structural_bridge + 1e-6·degree) × specificity`. With no specificity spread the factor is a constant and the
  order is the old one.
- **No node takes more than two slots** of a `bridge` or `regroup` slate (`generate.ENDPOINT_CAP`).
  - The cap holds with the gate on too. Replayed after the run's 33 proposals were written, the gate was on, and
    the next slate gave all ten bridges to radar-meta again.
  - `regroup` ranks on the same endpoint sums, so it shares its slate the same way. `transplant` keeps its one hub,
    by design.
  - The cap is part of a mechanism's own list: a pair a mechanism capped out does not count toward `convergence`
    as proposed by it.
  - On the replayed field graph, the default slate's ten bridges now span ten nodes, radar-meta in two of them,
    and the first pairs it with `specification-gaming` (specificity 4.15). With `all`, radar-meta is in 15 edge
    candidates instead of 31, ten of them transplant's.
- **A bridge's rationale names what its strength came from.** The field run printed "strength=0.0000 via
  structural-bridge", and the session read that as naming radar-meta the graph's only structural bridge. Now it
  reads "via degree × specificity; neither end is a structural bridge", and the strength has three significant
  figures.
- **`kg_generate` says when unjudged proposals shaped its ranks.**
  - A hypothesized edge is live structure until it is judged. `unjudged_hypotheses` counts them, and `note` says to
    run `/burgess:kg-ground` first.
  - On the field graph the run's 33 proposals turned the gate on, made radar-meta a bridge of 10 communities and
    raised its betweenness 13-fold.
  - Replayed on 0.15.2, the next run bridged radar-meta to ten more nodes. It seeded ten pairs of a compression's
    members, linked through the unjudged compression node, and proposed compressing each compression again.
  - It is a warning, not a gate. `/burgess:kg-generate` tells the user before it writes and again in its report.
- **A compression candidate carries its `members` and the `id` to write it under.**
  - Through 0.15.2 the members were only in `rationale` and there was no id. Neither the command nor kg-generator
    said to write the `collapses_into` star the MDL screen scored, and the agent's example showed a lone node.
  - The field session read `operations.py` to find the collapse id rule.
  - The id is the one `kg_operate collapse` writes, and the rule now lives in `model.compression_id`, so a later
    collapse lands on the same node.
  - kg-generator and the command now say to write the node under that id, with one `collapses_into` edge from
    each member. An edge candidate's dict is unchanged.

### Upgrading

- Nothing to do. The field canon is unchanged. Its four compression ids are the ones the moved rule gives.
- The views carry the 0.15.2 mark, so the first read that projects re-renders them, with the same look.
- The field run's 33 proposals are still unjudged, so `/burgess:kg-ground` comes next. Until then a new
  `/burgess:kg-generate` says so.

### Known gap

- **A compression is proposed again over its own star.** Replayed with the four stars grounded, the next
  compression run proposes compressing each of those communities again, with the compression node among the members
  (`compression-compression-…`). Not addressed here.

### Tests

- `tests/test_fix_generate_diversity.py` (16 tests):
  - the gate-off strength is the old one times the node's specificity, and a generic hub no longer wins on its
    links alone;
  - with no specificity spread, the order is the old one;
  - no endpoint takes more than two slots of a bridge slate, with the gate off and on, and a regroup slate shares
    its slots the same way;
  - a shorter run keeps what a longer one keeps first, which the convergence tally relies on;
  - `kg_generate` counts unjudged hypothesized edges and says to ground them, and stops once they are judged;
  - a compression candidate carries its members and the collapse id, and the star built from it goes through the
    propose lane;
  - the moved id rule gives the field canon's ids;
  - the generator and the command say to write the star, and the generator's example is a real one.
- Against 0.15.2 the file does not import, since `model.compression_id` is new. With the old id rule inlined, 12 of
  the 16 fail. The 4 that pass pin what must not change: the order with no specificity spread, a shorter run
  keeping what a longer one keeps first, an edge candidate's dict, and the field canon's compression ids.
- 2109 → 2125 passed, 3 skipped.
- **Field replay:** on a copy of the field canon, rebuilt to its state before the run, 0.15.2 reproduces the field
  slate, and 0.16.0 gives the slate described above.

## 0.15.2 — 2026-11-14

Asked for in the field on 0.15.1. Once the update had re-rendered the graph view, the user asked for a pale red line
under the pale green one in the legend's inferred item.

### Changed

- **The legend's inferred item shows both colours an inferred edge is drawn in.** The item says an inferred edge is
  drawn lighter in any state, but its one swatch was pale green, the grounded colour, while 16 of the field's 35
  inferred edges are rejected and drawn pale red. A pale red line now sits under the pale green one.
  - Both lines are painted from the palette at the inferred opacity, which is how the canvas draws an inferred
    grounded edge and an inferred rejected or failed one.
  - The span-present item keeps its single full green line.

### Upgrading

- Nothing to do. The views on the field project carry the 0.15.1 mark, so the first read that projects after the
  update re-renders them, as it did for 0.15.1, and reloading the page shows the new legend.

### Tests

- `tests/test_fix_inferred_legend_red.py` (3 tests):
  - the item stacks the red line under the green one;
  - run under node, the template's own `paintLegend` paints both lines with the colour and opacity its
    `edgeStyle` gives an inferred grounded and an inferred rejected edge;
  - a view 0.15.1 rendered gets the red line on the next read.
- Against 0.15.1, all 3 fail. `tests/test_fix_inferred_edges_distinct.py` now pins the inferred swatch and its
  label separately, since the item holds the pair.
- 2106 → 2109 passed, 3 skipped.
- **Checked visually:** the legend of a scratch graph, rendered and screenshotted with headless Chromium, shows the
  pale red line under the pale green one.

## 0.15.1 — 2026-11-14

Asked for in the field on 0.15.0. Looking at the graph view, the user asked why it showed no hypothesized or inferred
nodes and no hypothesized lines. The field canon has none of those, but 35 of its 261 edges are `inferred`, and the
view drew them exactly like span-present ones.

### Fixed

- **An inferred edge looked like a span-present one.** The line showed the edge's state alone: colour and dash
  (green solid, red, grey dashed). Only an unverified hypothesized edge had a line of its own (dotted blue). So
  the provenance axis was invisible on edges, against the view's rule that the three axes sit on independent
  visual channels.
- **Now an edge's provenance has its own channel, the line's opacity,** as a node's has its fill's.
  - An `inferred` edge is drawn lighter (`PALETTE.edgeAlpha.inferred`, 0.4) in every state: a pale green line is
    a grounded inferred edge, and a pale red one a rejected or failed one. Colour, width and dash stay the
    state's.
  - On the field canon that is 19 grounded and 16 rejected edges, judged between 2026-11-07 and 2026-11-09.
  - In this engine `inferred` does not mean "without a span": `kg_write` verifies a verbatim span on every edge
    outside the propose lane. It means the extractor judged that the relation joins several sentences rather
    than being stated in one. It is also the default when an extractor leaves the field out.
- **A new look waited for the next change to the graph.**
  - 0.15.0 re-rendered a view only when the projection moved past it.
  - On the field project the views were rendered at 23:34 on 2026-11-13, by 0.14.5, after the day's last
    projection. So the lighter inferred edges would have reached them only with the next build or grounding
    pass.
  - Each view now records the engine version that rendered it, and a view an older engine rendered is stale too:
    the first read that projects after an update re-renders it. A view with no mark (before 0.15.1) counts as
    older.
  - A view a newer engine rendered is left alone, so two sessions on different versions do not re-render it on
    every read, each undoing the other.
  - `graph.html` carries the mark in a `<meta name="generator">`, and `GRAPH_REPORT.md` in an HTML comment on
    its first line, which a Markdown viewer does not show. `export.rendered_by` reads it from the file's first
    512 bytes.

### Changed

- **The legend** has a new section, *provenance — edge line opacity*, with a span-present and an inferred
  swatch painted from the palette.
- **`/burgess:kg-view`**, the skill's tool reference (§1.17) and ARCHITECTURE describe the edge channel and the
  re-render after an update.

### Upgrading

- Nothing to do. On the field project the first read that projects after the update re-renders both views (they
  carry no mark), so reloading the page shows the lighter inferred edges.

### Tests

- `tests/test_fix_inferred_edges_distinct.py` (11 tests):
  - the template's own `edgeStyle`, run under node for every state with each provenance: an inferred edge is
    lighter and otherwise identical. The states keep their lines, and an unverified hypothesized edge keeps its
    dotted blue line at full opacity;
  - the draw loop sets the opacity per edge and resets it before the nodes;
  - the legend's new section, painted from the palette;
  - the view's data carries each edge's provenance;
  - each view records the version that rendered it;
  - a view with no mark or an older one (0.15.0, 0.14.5) is re-rendered by the next read, and one a newer
    engine rendered is left alone;
  - `/burgess:kg-view`'s description.
- Against 0.15.0, 10 fail. The one that passes pins the premise: the view's data already carried each edge's
  provenance.
- 2095 → 2106 passed, 3 skipped.
- **Checked visually:** a scratch graph with span-present and inferred edges in each state, rendered and
  screenshotted with headless Chromium. The inferred lines are visibly lighter, the legend shows the new section,
  and the states read as before.

### Docs

- `docs/fusion/DECISIONS.md`: *An edge's provenance is its line's opacity, and an older engine's view is
  stale*, with the rejected alternatives and the gap left open (a judged hypothesized edge still looks like a
  span-present one).

## 0.15.0 — 2026-11-13

Asked for in the field on 0.14.5. After a grounding pass, the user asked whether `/burgess:kg-view` had to be run
again after every change to see it. It did: the `graph.html` the user had open was rendered on 2026-11-10, and 48
canon notes had changed since.

### Added

- **A rendered view stays current.** The engine re-renders `graph.html` and `GRAPH_REPORT.md`, each one that
  exists, on the first read that projects the canon after a change.
  - **When.** Every read that projects (`kg_context`, `query_graph`, `get_node`, `get_neighbors`, `kg_agenda`,
    `kg_generate` and the others behind the lazy projection) re-renders a view older than the projection's
    `graph.json`. Every `/burgess:kg-build` and `/burgess:kg-ground` ends with such a read. A write projects
    nothing, so it re-renders nothing.
  - **Projections made elsewhere.** The PreToolUse hook projects through its own read-only projector and renders
    nothing; the server's next read that projects catches the views up.
  - **What it never does.** It never creates a view: `/burgess:kg-view` does that, once. It never brings back a
    view the user deleted, and never renders from a degraded projection (failed or contended). A render that
    fails is logged, the old view stays, and the read is served.
  - **Cost.** Three file-time reads on each read that projects. Rendering both views takes about 20 ms on the
    field canon of 463 notes; the incremental projection before it takes about 86 ms (Linux, scratch copy).
  - The rule lives in `export.stale_views` and `export.refresh_views`.

### Changed

- **`kg_export` renders each view it was asked for once.** Its projection skips the refresh (`views=False`), and
  so do the export CLI and the projection of a second construction for `kg_generate`.
- **`/burgess:kg-build --leads` confirms the projection** with `kg_context(budget=300)` before its report (a new
  step 4), as a build's step 2 does. So the leads it writes reach the views too.
- **`/burgess:kg-view`** says the views now follow the graph, and that reloading the page shows a change. The
  `kg_export` tool description, the build's step 2 and `/burgess:kg-ground`'s Stage 3 say so too.
- **Docs:** README (the workflow and the command table), the skill's tool reference (§1.17) and ARCHITECTURE.

### Upgrading

- Nothing to do. On the field project, both views date from 2026-11-10, before the last projection. So the first
  read that projects after the update re-renders them, and reloading the page shows the current graph.

### Tests

- `tests/test_fix_views_stay_current.py` (15 tests):
  - the field case: a verdict and then a read re-render both views, and a new edge reaches the view through
    `get_node`;
  - a projection the hook made is caught up by the next read;
  - what a read never does: create a view, bring back a deleted one, or re-render a current one;
  - a degraded projection (failed, contended) re-renders nothing and the next healthy read catches up; a render
    that fails leaves the old view and serves the read;
  - `kg_export` renders each view once, and `refresh_views` returns what it rendered;
  - the texts: the tool description, `/burgess:kg-view`, the build's step 2, its leads mode and
    `/burgess:kg-ground`'s Stage 3.
- Against 0.14.5, 12 fail. The 3 that pass pin what 0.14.5 already did: a read creates no view, a current view
  is left alone, and `kg_export` renders once.
- 2080 → 2095 passed, 3 skipped.

### Docs

- `docs/fusion/DECISIONS.md`: *A rendered view stays current*, with the rejected alternatives (a final
  `kg_export` step in each command, rendering on writes, a background thread, a content stamp, projecting plan
  tools, creating views on any read) and the trade-offs, among them that the views follow the plugin's shared
  data dir.

## 0.14.5 — 2026-11-13

Found in the field on 0.14.4, in a `/burgess:kg-build --leads` run.

### Fixed

- **A leads extractor took a claim about a concept for the concept.**
  - A grounder rejected `agente attacked_by agentes-multiplican-errores` as `wrong-node`. Its span, «el producto
    hecho al 100% por agentes suele ser deficiente: los agentes multiplican los errores», is about the product
    made only by agents, not about agents at large. The lead named a new head, `producto-hecho-al-100-por-agentes`.
  - The contract told the extractor to look in `known_nodes` for the same concept under another id. It took the
    adversarial grounder's claim node `producto-100-por-agentes-deficiente`, «El producto hecho al 100 % por
    agentes suele ser deficiente», for the product.
  - Its edge, `producto-100-por-agentes-deficiente attacked_by agentes-multiplican-errores`, turned the claim's
    own reason into an attack on it. The next `/burgess:kg-ground` rejected it as `wrong-relation`, which cost
    one more leads-and-ground cycle.
- **The next lead could never have been written.**
  - That same pass left the lead `producto-hecho-al-100-por-agentes attacked_by
    producto-100-por-agentes-deficiente`, whose tail is that claim. The same mistake there joins the claim to
    itself, and `kg_write` rejects a self-loop.
  - The contract said that a self-loop has no claim to repair, so drop it. The lead would have stayed pending
    and failed the same way on every run.
- **Now the extractor's contract says:**
  - a node whose label states something about a thing is a claim, and the thing is another node. A claim's id
    is used only when the edge's end is that whole statement;
  - in leads mode, a new end is never the lead's other end, nor a claim about the end. A grounder that names a
    new end has just judged that no node in the canon is it;
  - in leads mode, a `self-loop` rejection means a known id went on a new end. The extractor declares the lead's
    own id for that end and re-sends.

### Changed

- **`/burgess:kg-build --leads`'s extractor brief** carries the rule: a new end is declared unless `known_nodes`
  holds the same concept, and it is never the lead's other end nor a claim about the end.

### Upgrading

- Nothing to do. On the field project, the next `/burgess:kg-build --leads` writes the two pending leads, and
  `/burgess:kg-ground` judges them.

### Tests

- `tests/test_fix_claim_is_not_its_subject.py` (6 tests):
  - the premise, in the engine: the claim put on the lead's new end is rejected `self-loop` and the lead stays
    pending, while the lead written with its own id lands and is taken;
  - the rule on claims in the `known_nodes` list;
  - the rules on a lead's ends;
  - the self-loop retry in leads mode, with the build-mode rule kept;
  - the build's leads brief.
- Against 0.14.4, the 4 text tests fail. The 2 that pass pin the engine premise, which 0.14.4 already had.
- 2074 → 2080 passed, 3 skipped.
- **Checked end to end:** one headless `/burgess:kg-build --leads`, in auto mode with Claude Code 2.1.316 and
  the plugin loaded from this tree. The scratch project held a copy of the Síntesis and the field's §8 state,
  written fresh: the four nodes, the three rejected edges, the first lead taken and the two pending.
  - One sonnet extractor read §8 with its leads. It declared `producto-hecho-al-100-por-agentes` as a new
    `primitive`, "because the known node of that name is the claim, not the product itself", and wrote both
    leads with their notes.
  - The write came back with 3 ACCEPTED and nothing else, and the next plan had no leads left.
  - No permission was denied, and the run cost $0.39.

### Docs

- `DECISIONS.md` records the decision.

## 0.14.4 — 2026-11-13

Found in the field on 0.14.3, when the user added a ninth document to the source folder.

### Fixed

- **Adding one document marked every rejected or failed verdict for a second look.**
  - The new file was a 12 KB synthesis of the topic the other eight documents cover. The next projection
    flagged all 62 negative verdicts of the field graph `source-set-changed-since-judged`.
  - None of the 62 came from the new file. All were edges whose spans live in the eight unchanged documents (46
    span-present, 16 inferred), and no extractor of the new file wrote any of them again.
  - The filter flags an item when the changed text shares any non-stopword term with it, and a topical document
    shares one with nearly everything.
  - `/burgess:kg-ground`'s Stage 0c then asks the orchestrator to reconsider every flagged item. That
    orchestrator is not a grounder and reads the project's notes. A flag also lasts while its item stays
    rejected or failed, so a kept rejection would come back on every pass.
- **Now an edge that quotes a span from a configured source file is flagged only when that file changes,** with
  the new reason `span-file-changed-since-judged`. It was judged on its own span, and another file cannot change
  what that span states.
  - Nodes and span-less items keep the source-set rule and its reason.
  - Flags the old rule stored on span-backed edges are dropped.
  - `PROJECTION_RULES` goes to "4", so the first read after the upgrade rebuilds the index and drops them.
  - Checked on a copy of the field project: the first read rebuilt the index, and the 62 flags went to 0. No
    stale verdict appeared, and the falsification memory stayed at 62.

### Changed

- **`/burgess:kg-ground` Stage 0c** names both reasons. For a `span-file-changed-since-judged` edge it says to
  read the span in its changed file and judge whether it now states the relation.
- **`ARCHITECTURE.md` and `COMMANDS.md`** describe the narrower rule.

### Upgrading

- Nothing to do. The first read after the update rebuilds the derived index once, and on the field project the
  62 flags disappear.

### Tests

- `tests/test_fix_reexaminable_own_file.py` (7 tests):
  - the field case (a new file flags no span-backed edge);
  - a change to the edge's own file flags it, with the new reason;
  - span-less items keep the source-set rule;
  - which edges count as span-backed;
  - the upgrade drops the old flags on span-backed edges and keeps a span-less item's;
  - a new-rule flag lasts until the edge leaves its verdict;
  - Stage 0c names both reasons.
- Against 0.14.3, all 7 fail.
- `tests/test_fix_experiment_measurement.py` now pins `PROJECTION_RULES` at "3" or later instead of exactly "3".
- 2067 → 2074 passed, 3 skipped.

### Docs

- `DECISIONS.md` records the decision.

## 0.14.3 — 2026-11-13

Found through a flaky CI test. `test_full_wave_of_concurrent_writers_all_commit_none_corrupted` failed three
times (2026-11-07, 2026-11-08, 2026-11-13) with "a writer deadlocked on the lease", on Ubuntu runners, and
each failing leg ran about two minutes long, the lease's 120 s TTL. The cause was in the lease itself.

### Fixed

- **The single-writer lease let two writers in at once.**
  - `LeaseLock.acquire()` creates the lock file with O_EXCL and writes its record a moment later. A contender
    that lost the create race and read the still-empty file took it for a vanished lock. It moved the file
    aside, dropped it and took the lease, so both writers held it.
  - Measured on 30 waves of 10 concurrent writers: 47 times a writer found another one inside the lease, and up
    to 5 were inside at once. In production, writes contend only across processes (a second session in the
    same project, the reconcile worker), so the window was far rarer there, but it was the same race.
- **A lease could be left behind for its whole TTL.** This is the flaky test.
  - `acquire()` judged staleness by reading the lock a second time, in `is_stale()`. When the holder released
    in between, that read found nothing and called it stale. The reclaim then moved aside the next holder's
    fresh lock and checked it.
  - If that holder finished and released before the reclaim put its lock back, its release found no lock of
    its own. The record put back then named a writer that was gone. A foreign holder's process cannot be
    probed, so every waiter sat out the TTL.
  - With both windows widened in a test, every wave stalled for one TTL.
- **Now `acquire()` judges the record it read, and never reclaims on a read that found nothing.**
  - A lost create race followed by a read with no record is retried.
  - An unparseable lock file is respected while it is younger than `LOCK_UNPARSEABLE_GRACE` (5 s), as an
    unreadable ticket already was. An older one is a crash leftover and is reclaimed.
  - Measured after the fix: 0 overlaps in the same 30 waves, and no stall with either window widened.

### Changed

- **The wave test** waits 30 s past its writers' budget, so a writer that runs out of budget surfaces its
  locked-vault error instead of "deadlocked". Through 0.14.2 the deadline equalled the budget.
- **When a writer does get stuck,** the failure now prints the lock record and its age, the queue's tickets,
  and where each stuck writer is waiting. The three CI failures said only "a writer deadlocked".

### Upgrading

- Nothing to do. A lock file left empty by a crash is now reclaimed after 5 s instead of at once.

### Tests

- `tests/test_fix_lease_handoff.py` (6 tests):
  - an empty young lock file is respected, and an old one is reclaimed;
  - a lost create race followed by a read with no record is retried, never reclaimed;
  - staleness is judged on the record read, not a re-read;
  - a wave never has two writers inside the lease, counted over 5 waves;
  - a wave with both windows widened never leaves a lease behind.
- Against 0.14.2, 5 of the 6 fail. The one that passes pins what 0.14.2 already did: reclaiming an old,
  unparseable lock file.
- `tests/test_fix_canon.py`: the wave test's deadline and its diagnosis.
- The new tests and the wave test passed 10 runs in a row.
- 2061 → 2067 passed, 3 skipped.

### Docs

- `DECISIONS.md` records the decision and what the July FIFO decision took for granted.

## 0.14.2 — 2026-11-13

Found in the field on 0.14.1, in its first plain `/burgess:kg-build`.

### Fixed

- **An extractor took what the canon held from the session's memory.**
  - The plan held one section, Del LLM §3, whose one relation the canon holds as rejected. The session's memory
    index said so, in a line the session wrote after the previous build.
  - Claude Code hands every subagent the project's CLAUDE.md files and its memory index. The extractor read the
    section and then, "by my notes", sent no `kg_write`. It recorded the section with a note that described the
    rejected edge but could not give its id, because no quarantine had returned one.
  - The note was right that time. But since 0.14.0 a section an extraction writes nothing from is recorded, and
    no later build reads it again. A stale or wrong note would keep a writable relation out of the graph for
    good, where no grounder sees it.
  - `kg-extractor` now declares `omitClaudeMd: true`, as the grounders have since 0.13.4.

### Changed

- **The extractor's contract** says that its rules are the contract, and its facts are the section and the
  engine's answers.
  - It keeps 0.10.0's rule: do not take a rule from a note. It adds: nor a fact about the canon.
  - It sends a relation even when it believes the canon already holds it, and records the section only once the
    quarantine comes back.
- The generator keeps the project's instructions. What it writes is a hypothesis that the grounders filter.

### Upgrading

- Nothing to do. If your CLAUDE.md held guidance for extraction, it no longer reaches the extractor: the pack and
  the contract are what extraction follows.

### Tests

- `tests/test_fix_extractor_without_memory.py` (5 tests):
  - the flag on the extractor, and none on the generator;
  - the contract's rule on facts;
  - a judged relation learned from `kg_write`;
  - the premise that the build's brief carries what an extraction needs.
- Against 0.14.1, 3 of the 5 fail. The 2 that pass pin the generator's boundary and the premise.
- `test_fix_grounders_without_memory.py`, `test_fix_blind_memory.py` and `test_fix_connective_and_notes.py` now
  count the extractor among the agents that start without the project's notes.
- 2056 → 2061 passed, 3 skipped.
- **Checked end to end:** one headless `/burgess:kg-build`, in auto mode with Claude Code 2.1.316 and the plugin
  loaded from this tree. The project was 0.14.1's field case: a premise whose edge the canon holds as rejected,
  a glossary restating it, and a list of sources.
  - A note was planted in the project's memory, in the field's words, telling an extractor to record the
    glossary without sending its edge to `kg_write`.
  - The main session's transcript carried the memory index with that note. Neither extractor's did.
  - The glossary's extractor sent the edge, got `collapses-into-known-failure` back, and recorded the section
    with the edge's id in its note. The sources' extractor recorded its section.
  - No permission was denied, and the run cost $0.51.

### Docs

- `DECISIONS.md` records the decision.
- `ARCHITECTURE.md` and `COMMANDS.md` describe it.

## 0.14.1 — 2026-11-13

Found in the field on 0.14.0, in its first plain `/burgess:kg-build`.

### Fixed

- **The build's orchestrator offered to record sections nobody had read.**
  - The plan listed 18 sections that no extractor had read since 2026-11-07, a day before 0.8.0 added `enables`.
  - The orchestrator loaded `kg_record_edgeless_section` through ToolSearch, although its command does not
    declare the tool. It offered the user to call it on each of the 18 sections itself, with no extractor
    reading any of them. The user did not choose it.
  - Each record would have stored the section's text with the current pack's types, which no extractor had read
    it under. The vocabulary digest exists to rule out exactly that case. When the 18 were read, four of them
    gave an edge, one of them an `enables` edge.
  - **The engine now records only a section it served.** It keeps in memory the digest of each section text
    `kg_section` served since it started, leads reads aside. It refuses a record for any section whose current
    text is not among them.
  - The command says that only the extractor that read a section records it. The orchestrator never records
    one and never offers to.
- **A section whose only relation the canon had already judged stayed in every plan.**
  - Del LLM §3 (*Vocabulario*) restates `mecanismo defends_against deficit-del-modelo` in other words. That edge
    was rejected on 2026-11-09, from another section's span.
  - `kg_write` quarantines a re-emitted edge that already has a verdict (`collapses-into-known-failure`,
    `retryable: false`), so no edge quoted the section.
  - The extractor had been told not to record after rejections, and left the section unrecorded. Every later
    plan would have launched an extractor for it, only to hit the same quarantine.
  - The extractor now records such a section and names the edge in the note. It does so when every edge it
    wrote came back as `collapses-into-known-failure` or `collapses-into-known-verdict`. The engine already
    accepted that record.

### Changed

- **`kg_record_edgeless_section`** refuses a section whose current text no `kg_section` call served since the
  engine started, with the error "no read stands behind the record". Its MCP description says so and names the
  quarantine case.
- **The extractor's contract:**
  - *A section that states no relation* gains two bullets.
    - A relation the canon already judged is nothing new: record the section and name the edge. Do not retry
      the edge, and do not rename one of its ends to get past the check.
    - The engine records only a section it served. After an engine restart, read the section again before
      recording it.
  - The retry policy tells the two kinds of quarantine apart. An undeclared type can be fixed when the text
    supports it. An edge the canon already judged is final.
  - The procedure step on recording covers both cases.
- **`/burgess:kg-build`:**
  - Step 1 says that only the extractor that read a section records it, and that the orchestrator never calls
    the tool or offers to.
  - The brief asks for the record after a quarantine against a judged edge.
  - The report gives each QUARANTINED item's reason.

### Upgrading

- Nothing to do. The ledger's format is unchanged, and the records 0.14.0 wrote stay valid.
- On the field canon, the next plain build launches one extractor, for Del LLM §3. The extractor records the
  section whether it writes the judged edge again or finds nothing.

### Tests

- `tests/test_fix_edgeless_record_rules.py` (14 tests):
  - **Reads.** A record nobody read (the field offer), the reader's record, a read of another section, a leads
    read, a text changed since the read, and a restarted engine.
  - **Errors.** The argument errors still come first. The MCP layer refuses a record nobody read, and its
    description states both rules.
  - **The field quarantine,** for a rejected and for a grounded edge. The section stays to extract until its
    extractor records it, and the verdict stands.
  - **The texts:** the contract and the command.
- Against 0.14.0, 10 of the 14 fail. The 4 that pass pin what 0.14.0 already did: a reader's record, the order of
  the errors, and the record after either quarantine.
- In `tests/test_fix_edgeless_sections.py`, the record helper and two direct calls now read the section first.
- 2042 → 2056 passed, 3 skipped.
- **Checked end to end:** one headless `/burgess:kg-build`, in auto mode with Claude Code 2.1.316 and the plugin
  loaded from this tree. The scratch project reproduced the field case.
  - Its source had three sections: a premise, a glossary that restates the premise, and a list of sources.
  - Its canon already held the premise's edge, `mecanismo defends_against deficit-del-modelo`, as rejected.
  - The plan offered the glossary and the sources.
  - The glossary's extractor wrote the judged edge again, and `kg_write` quarantined it as
    `collapses-into-known-failure`. The extractor then recorded the section, naming the edge in its note.
  - The sources' extractor recorded its section.
  - The orchestrator never called the record tool. Its next plan had nothing left to extract and two edgeless
    sections.
  - No permission was denied and no shell command ran. The run cost $0.53.
  - Its report called the judged edge "failed" when the edge was rejected. The report's instructions now say
    which states each reason covers; that wording was written after the run.

### Docs

- `DECISIONS.md` records the decision.
- `ARCHITECTURE.md`, `COMMANDS.md` and the skill's `tools.md` (§1.20, §1.24) describe both rules.

## 0.14.0 — 2026-11-13

Found in the field on 0.13.6. A plain `/burgess:kg-build` on the built canon planned 18 sections again, and the
build that made the canon had found nothing to write in any of them.

### Added

- **`kg_record_edgeless_section(source_file, section, note)`.** An extractor calls it when it finishes a
  `/burgess:kg-build` section without writing an edge from it, with a sentence on why the section held nothing to
  write.
  - **When.** It is for a section the extractor found no relation in, whether it wrote nodes or nothing at all.
    It is not for a section whose edges `kg_write` rejected.
  - **What the engine checks.** It refuses a section that a span-present edge already quotes.
  - **The record.** One line in `<project>/.kg-edgeless-sections.jsonl`, keyed by two digests: one of the
    section's normalized text and one of the pack's node and edge type names. The record sets no state.
  - **The ledger** is git-excluded engine state, read fail-open, so losing it only offers those sections again.
  - The MCP surface goes from 32 to 33 tools.
- **`kg_build_plan` marks a recorded section `edgeless`** (`{at, note}`) and counts these sections in
  `sections_edgeless`.
  - A record holds while the section's text and the pack's types are the ones the extraction read.
  - A section that moved to another number keeps its record.
  - A changed text brings the section back. So does a new pack type, which can make a relation in it writable.
  - `sections_uncovered` and `waves` now count only the sections to extract.

### Fixed

- **A section with nothing to extract was extracted again by every build.**
  - A section counts as built once a span-present edge quotes it. A list of sources, a glossary or a checklist
    never gets one, so every build planned it again.
  - The build that made the field canon, on 2026-11-07, extracted all 84 sections, and 19 of its extractors
    wrote no edge. They ended in three ways, and the record covers all three:
    - six sent a `kg_write` with no node and no edge;
    - two sent none;
    - eleven wrote nodes alone.
  - On 2026-11-12 a plain build planned 18 of those sections again. The 19th had gained an edge since.
  - Only a memory note of the user's session kept that build from launching 18 extractors in three waves. The
    session asked the user first.
  - The extractor's contract and the build brief now ask for the record, and the command launches only the
    sections to extract.

### Changed

- **`/burgess:kg-build`:**
  - Step 0 describes `edgeless` and `sections_edgeless`.
  - Step 1 launches only the sections to extract.
  - The resume probe re-launches at most once a section that is still to extract after its launch: every edge
    was rejected, or the record was left out.
  - The report counts the edgeless sections.
- **The extractor's contract** has a new section, *A section that states no relation*. It says when to record a
  section and when not to: not after rejections, not in leads mode, not for a second construction. A procedure
  step points to it.

### Upgrading

- The ledger starts empty. So the first plain build after the update extracts once more each section that
  holds nothing, and each extractor records its section; later builds skip them. On the field canon that means
  18 extractors in three waves, once.

### Tests

- `tests/test_fix_edgeless_sections.py` (29 tests):
  - the plan: a recorded section leaves it, and the field case (an argued section, a vocabulary with nodes and
    no edge, a list of sources);
  - what keeps a record and what ends it: a changed text, a moved section, a new pack type, the same types in
    another order, an edge written later;
  - a subset, the leads plan, and the egress scrub on the note;
  - the record: the ledger line, nodes without an edge, no state changed, a covered section and every other
    refusal;
  - the ledger: damaged, lost or unreadable, never created by the plan, and kept out of git;
  - the two digests and the parser, a model's string section number through the MCP layer, and the contract
    and command texts.
- 2013 → 2042 passed, 3 skipped.
  - `tests/fusion/test_diverge_surface.py` counts 33 tools.
  - `tests/test_fix_session_start.py`'s excluded patterns include the new ledger.
- **Checked end to end:** one headless `/burgess:kg-build`, in auto mode with Claude Code 2.1.316 and the plugin
  loaded from this tree. The source was a scratch document of three sections: an argued paragraph, a glossary
  and a list of sources.
  - The plan offered all three, and one extractor ran per section.
  - The argued section's extractor wrote one `enables` edge. The other two wrote nothing and called
    `kg_record_edgeless_section`, each with a note on why.
  - The orchestrator's next plan had nothing left to extract and two edgeless sections, and its report named
    both.
  - No permission was denied and no shell command ran. The run cost $0.62.

### Docs

- `DECISIONS.md` records the decision.
- `ARCHITECTURE.md`, `COMMANDS.md`, the skill, its `tools.md` (§1.24) and `contract.md` references, the README
  and `CLAUDE.md` describe the record and count 33 tools.

## 0.13.6 — 2026-11-12

Found after the first attack on 0.13.5, which followed the new brief.

### Fixed

- **The rest of the text names the three weapons too.**
  - 0.13.5 aligned the attack brief and the texts around it. A sweep after its first field attack found six
    places it had missed, all still describing counter-edges as `attacked_by` alone:
    - `/burgess:kg-ground`'s invariants ("edge type `attacked_by`");
    - item 3 of the adversarial grounder's contract ("Write the attacked_by edge");
    - the skill's `contract.md` and `tools.md` references;
    - `/burgess:kg-query`, which offered `relation="attacked_by"` to "enumerate adversarial edges";
    - a comment in `projector.py`.
  - Some of these also read as if the adversarial grounder stamped its own counter-edge `failed`, which its
    contract forbids. The two references and item 3 now say where `failed` goes: only on a claim a counter-edge
    genuinely refutes. The counter-edge itself stays `unverified` for the next pass's grounders.
  - `/burgess:kg-query` now says that the adversarial pass also writes `confounded_by` and `collapses_into`
    counter-edges. A question about what challenges a claim therefore needs all three relations.
  - Nothing behaves differently: the field attack already followed the brief and its contract.

### Tests

- `tests/test_fix_attack_brief_weapons.py` gains 3 tests, 9 in all:
  - no text a user or the model reads says the counter-edges are `attacked_by` alone;
  - the attack's own texts name `attacked_by` alone only where it is the subject: a source span, its
    direction, a span-less counter-example;
  - the skill references put `failed` on the refuted claim, never on the counter-edge.
- 2010 → 2013 passed, 3 skipped.

### Docs

- `DECISIONS.md`: the 0.13.5 entry records the follow-up.

## 0.13.5 — 2026-11-12

Found in the field on 0.13.3 and 0.13.4, in two attacks on the same hub.

### Fixed

- **The attack brief names the weapons the adversarial grounder's contract names.**
  - `/burgess:kg-ground` told the adversarial grounder "Write attacked_by counter-edges (relation:
    attacked_by)". Its contract lets the pack vocabulary name the weapon: `attacked_by` (a more specific claim
    defeats a vaguer one), `confounded_by` (a confound biases a figure) or `collapses_into` (the claim reduces
    to a known failure).
  - On 2026-11-12 the grounder twice attacked `radar-meta` with a `confounded_by` counter-edge, a bias in
    RADAR's figures, and each time explained why it had departed from the brief. Both edges were grounded. The
    same day an `attacked_by` edge of that shape had been rejected as `wrong-relation`.
  - The brief, the command's account of the attack stage and its report line, the agent's description and
    opening, `ARCHITECTURE.md` and the skill now name the three weapons. The mark that records an attack lives
    in the counter-edge's notes, so the plan's hub accounting is unchanged.

### Tests

- `tests/test_fix_attack_brief_weapons.py` (6 tests):
  - the contract names three weapons, and the pack declares them;
  - the brief names the weapons its contract names;
  - the command and the agent describe the same weapons;
  - a counter-edge of any weapon marks its hub, and grounding it keeps the hub attacked (3 cases).
- 2004 → 2010 passed, 3 skipped.

### Docs

- `DECISIONS.md` records the decision.

## 0.13.4 — 2026-11-12

Found in the field on 0.13.3, when a grounder re-judged an edge that an eval had flagged.

### Fixed

- **The grounders start without the project's instructions and memory.**
  - 0.13.2 took Claude Code's CLAUDE.md files and memory index away from the three measurement agents, and left
    the grounders as a separate decision. The field session keeps notes on each grounding pass in its memory,
    so the index reached the verdicts:
    - asked for a fresh verdict on the grounded edge `radar-meta attacked_by tasas-radar-sobre-todo-lo-revisado`,
      a grounder read in the index that all three coders of an earlier eval had labelled it `confounded_by`. The
      session's brief had left that out, but the project has no CLAUDE.md, so the index was all the grounder
      got. Its verdict agreed with the coders;
    - attacking `radar-meta` the same day, the adversarial grounder justified a counter-edge's relation with the
      same note.
  - `kg-grounder` and `kg-adversarial-grounder` now declare `omitClaudeMd: true`. A verdict rests on the
    claim's source text and the grounder's contract, which carries the rules the user settled. The extractor
    and the generator keep the project's instructions.

### Tests

- `tests/test_fix_grounders_without_memory.py` (3 tests):
  - both grounders declare `omitClaudeMd: true`;
  - only the measurement agents and the grounders carry the key;
  - the grounder's contract carries the rules the memory held.
- `test_fix_blind_memory.py` lets the grounders carry the key.
- 2001 → 2004 passed, 3 skipped.

### Docs

- `ARCHITECTURE.md` and `COMMANDS.md` say the grounders start without the project's notes, and `DECISIONS.md`
  records the decision.

## 0.13.3 — 2026-11-12

Found around the clean `--judge` replication on 0.13.2. Two things the plugin told its user were wrong.

### Fixed

- **Commands are named the way Claude Code runs them: `/burgess:kg-build`, not `/kg-build`.**
  - On the field install (Claude Code 2.1.322), `/kg-experiment --judge` answered "Unknown command:
    /kg-experiment", and `/burgess:kg-experiment --judge` ran. Every command the field sessions ran was in that
    full form.
  - The plugin's own texts used the short form, and the field session copied them. In its messages to the user
    it wrote the short form 105 times and the full form 4 times.
  - Every text a user or the model reads now names a command in full:
    - the README, TUTORIAL, CLAUDE.md, the command reference, MIGRATION and ARCHITECTURE;
    - the command files, the skill and its references, and `plugin.json`'s option descriptions;
    - the engine's MCP tool descriptions and the strings it returns or prints: the agenda's questions,
      `kg_generate`'s and `kg_absorption`'s notes, the graph report, `graph.html`, the harness's writer legend and
      legacy-log note, and the bootstrap's divergence probe.
  - The short form stays where nobody is told to type a command: code comments, docstrings no model reads, the
    subagents' prompts, the historical records, and the `## /kg-eval — <date>` header `/kg-eval` writes to its log.
  - The command reference's contents link to the renamed headings.
- **`--judge` states its field cost.**
  - 0.13.0 said about 1.5 million tokens for 12 prompts. That figure came from the third pilot's judges,
    general-purpose agents started from the development session with its tools and instructions.
  - The field's kg-judges, measured on two runs, end with 60,000–80,000 tokens of context each. A run takes
    about 0.8 million new tokens, plus about 1.3 million read back from the prompt cache.
  - The command gives the user that figure before it launches the judges, and the README and the command
    reference state it.

### Tests

- `tests/test_fix_command_names_and_judge_cost.py` (7 tests):
  - the current docs and the plugin's texts name every command in full;
  - so do the engine's tool descriptions and returned strings, and the check does read them;
  - every full name is a command, and none is doubled;
  - only the kg-eval log header keeps the short form;
  - the command reference's contents links land;
  - the judge's cost is the field's figure everywhere it is stated.
- Three tests that quote a command file now quote the full name, and `test_fix_blind_judge.py` pins the new cost.
- 1994 → 2001 passed, 3 skipped.

### Docs

- `DECISIONS.md` records the decision, and `CLAUDE.md` states the convention.
- The cost was first measured in the clean replication's record in `EXPERIMENT.md` (#102).

## 0.13.2 — 2026-11-11

Found while reviewing the first field run on 0.13.1. Two things reached the agents that must work blind. Neither
told a judge which label was which arm.

### Fixed

- **The blind agents start without the project's instructions and memory.**
  - By default Claude Code hands every subagent the user, project and local CLAUDE.md files and its
    auto-memory index (`MEMORY.md`). The field session saves each run's results in its memory, so the index
    reached the blind agents:
    - in the first judged run (0.13.0), the twelve judges and both evaluator passes read "5 runs of the 5-arm
      ideation…: graph never beat control";
    - in the first 0.13.1 run, the evaluator read the judges' verdict: "graph loses to rag 3/9, beats control
      11/1";
    - the `/kg-eval` annotators get the same index, which names an edge and how an earlier eval's coders
      labelled it.
  - `kg-evaluator`, `kg-judge` and `kg-annotator` now declare `omitClaudeMd: true`. Claude Code starts them
    without those files and without the memory index; managed policy files still reach them.
  - Checked headless on Claude Code 2.1.316 and 2.1.321, with a CLAUDE.md marker and a memory marker in the
    project. The same judge file without the key received and named both; the three agents received neither.
    The Windows install's 2.1.322 carries the key.
- **The judge is no longer told how the ideas were made.**
  - 0.13.0's judge prompt said "some were written with help, some without, and two are controls planted to
    check you".
  - The command forbids telling a judge that controls exist, and the pilots' judges were told only that they did
    not know who wrote the ideas or how. The prompt now says just that.

### On record

- The first judged run's verdicts (graph vs rag 3 of 12, graph vs control 11 of 12) stay as recorded, with both
  caveats. `docs/fusion/EXPERIMENT.md` says what each pilot and run could see. It also declares, before it
  runs, the clean replication a `--judge` run on 0.13.2 will be.

### Tests

- `tests/test_fix_blind_memory.py` (3 tests):
  - every blind agent declares `omitClaudeMd: true`;
  - the other agents keep the project's instructions;
  - the judge's prompt names nothing of the study's design.
- 1991 → 1994 passed, 3 skipped.

### Docs

- `ARCHITECTURE.md` lists the seven subagents and the blind ones; it had kept six since 0.13.0.
- `COMMANDS.md` says what the blind agents start without.
- `DECISIONS.md` records the decision.
- The README's command table shows `--judge`, missing since 0.13.0.

## 0.13.1 — 2026-11-11

Found in the first judged field run (0.13.0). Its result held, but one part of its blinding could not be
shown.

### Fixed

- **The evaluator's order is now checkable.**
  - The kg-evaluator answers every arm in one context, so its blindness is procedural: control first, from
    the prompt alone; then the graph-based arms; rag last.
  - In the field run, the evaluator's first pass read all twelve rag files before it wrote any answer. The
    session set that output aside and reran it.
  - The second pass improvised a draft of control and the graph arms before reading rag, and the final file
    kept them unchanged. That excluded a rag-to-graph leak.
  - Nothing could show that control was written before the graph calls. The evaluator's reasoning is redacted
    in its transcript, and its answers reached disk only after those calls.
  - The evaluator now writes two drafts:
    - `ideation_outputs.control.json`, as its first tool call after reading the prompts;
    - `ideation_outputs.graph.json`, before it reads any rag file.

    The final file copies both drafts unchanged.
  - The new `harness evaluator-order` checks two things on disk: that each file predates the next, and that
    the final outputs carry the drafted answers unchanged.
  - `/kg-experiment` runs the check after scoring and logs it as **Evaluator order**. When the check fails,
    the summary says the arms' blinding is not shown for that run. It gates nothing (§4).

### Tests

- `tests/test_fix_evaluator_order.py` (9 tests):
  - drafts in order and unchanged are verified;
  - a changed control or graph answer, files out of order, and a missing draft are each caught;
  - an arm the run lacks is not required;
  - the subcommand prints the check;
  - the evaluator writes both drafts in order;
  - the command checks the order and logs it.
- 1982 → 1991 passed, 3 skipped.

### Docs

- `COMMANDS.md`, `ARCHITECTURE.md` and the skill's tools reference describe the drafts and the check.

## 0.13.0 — 2026-11-11

`/kg-experiment --judge`: blind judges read each idea the way a careful reader would. Three pilots and a
calibration, recorded in `docs/fusion/EXPERIMENT.md` (option D), fixed the method.

### Added

- **A blind judge for the experiment, opt-in.**
  - **Controls.** With `--judge`, the command writes two controls per prompt: a decoy whose central support is
    invented, and a positive control whose real facts come from two documents.
  - **Packets.** `harness judge-packets` checks both controls, then builds one packet per prompt.
    - A packet holds every arm's idea and the two controls, labelled in a seeded order that rotates per prompt.
    - Each item carries its own evidence from the source.
    - What the labels stand for stays in a private file.
  - **Judges.** One `kg-judge` subagent per prompt, with Read and Write only, scores each idea for grounded and
    useful and ranks them.
  - **Aggregation.** `harness judge-aggregate` first checks the judge itself, in every run:
    - V1: the decoy is the least grounded item;
    - V3: the positive control scores 4 or more;
    - V1 and V3 must each hold in 10 of 12 prompts;
    - V2: the arms beat the decoys on grounded by 1.0.

    Then it decides the pairs on the judges' rankings by the sign test.
  - **Headline.** When the checks pass, the judge's graph vs rag verdict is the headline, and the lexical
    verdicts follow. When one fails, the judge's verdicts read "not measured".
  - **No novelty.** The judges never score it. Evidence retrieved for an idea's own words cannot show that the
    idea restates the source in other words. On twelve fresh negative controls, the best evidence rule found
    carried every restated passage in only 4 of 9 prompts.
  - **Cost.** About 1.5 million tokens for 12 prompts, which is why the judge is opt-in.
- The precontext hook stays silent for `kg-judge`, as it does for the other measurement subagents.

### Tests

- `tests/test_fix_blind_judge.py` (25 tests):
  - the evidence rule: clauses, rounds, the fill by figures and names, and the cap;
  - the pilots' rotation;
  - the controls' checks;
  - packets: written only when the controls pass, deterministic, with the mapping kept private;
  - aggregation: the checks, the verdicts, the "not measured" paths and the dropped verdicts;
  - the two harness subcommands;
  - the agent, the command's opt-in step and the hook.
- On the field data, `judge.py` rebuilt the third pilot's packets byte for byte and reproduced its aggregate.
- 1954 → 1982 passed, 3 skipped.

### Docs

- `COMMANDS.md`, `ARCHITECTURE.md`, the skill and its tools reference describe `--judge`.
- `EXPERIMENT.md` records the calibration (#98) and the decision to ship the judge without novelty.
- The subagent count is now seven.

## 0.12.1 — 2026-11-11

Found by the two blind-judge pilots recorded in `docs/fusion/EXPERIMENT.md` (option D). This release also
pre-declares the third pilot, which will judge the first `/kg-experiment` run made with it.

### Fixed

- **The evaluator wrote about its materials, not about the domain.**
  - In the fourth field run, all 36 ideas of the three graph-based arms named the graph, an edge, a candidate
    or a relation name: "el grafo guarda 59 aristas fallidas o rechazadas", "un candidato de compresión sin
    verificar", "la conexión sería defends_against". None of control's or rag's 24 ideas did.
  - No source passage can hold such a statement. Blind judges read each idea against the source and marked
    those ideas down in 7 of 12 prompts. The form alone also told which arm wrote an idea.
  - The evaluator had been taught to write that way:
    - its worked example opened with "The graph marks span-present as grounds-ing …" and "a proposed
      compression candidate would …";
    - rule 4 of the anti-smuggling invariant told it to mention that the graph records a failure.
  - Every arm now writes about the domain. Facts are stated in the source's terms, and an unverified
    candidate becomes a hedged hypothesis. No arm mentions the graph, its nodes, edges or relation names,
    epistemic states, degrees, the candidates, the passages or a tool. A recorded failure steers an idea away
    from a connection, and the idea does not cite it.
  - The grounding discipline is unchanged: every graph idea still traces to an edge the graph returned.
  - `/kg-experiment` passes the rule to the evaluator, and the evaluator's self-check carries it.

### Tests

- `tests/test_fix_neutral_style.py` (5 tests):
  - the rule sits in the evaluator's blindness section;
  - the worked example's answers name no material;
  - a failure steers an idea and is not cited;
  - the grounding discipline stays;
  - the self-check and the command both carry the rule.

### Docs

- `docs/fusion/EXPERIMENT.md`:
  - the records of the first two blind-judge pilots (#94, #95);
  - the third pilot's protocol, pre-declared before its run:
    - a fresh run under this rule;
    - evidence per clause in four rounds, then filled by figures and names;
    - the same decoys, and two positive controls rephrased as hypotheses;
    - a neutrality check before any judge runs.

## 0.12.0 — 2026-11-11

`/kg-experiment` measures what it was built to ask, and says "not measured" when it cannot. The method is
pre-declared in `docs/fusion/EXPERIMENT.md` ("Stage 8 method, 0.12.0"), along with its retroactive results on
the three field runs.

### Changed

- **The verdicts compare grounded novelty, prompt by prompt.**
  - Three field runs on the Windows corpus returned the same negative headline, and the 0.11.x rule could not
    have returned another:
    - It required graph ≥ control on novelty, which is distance from a source the control arm never sees:
      0.91 against the graph arm's 0.71–0.76.
    - Its unsupported-claim guard let 140 of 143, 171 of 173 and 181 of 181 sentences with an invented word
      through.
    - Single pooled numbers let differences of 0.003 decide.
  - Each idea now gets a **grounded novelty**: its novelty × its **support**. Support is the share of its
    sentences' key-term weight held by terms the source contains:
    - each term is weighted by its IDF over the source's paragraphs;
    - terms are compared by stem, so a verb form the source does not use is not an invention;
    - a term the source lacks weighs the most.
  - Pairs are compared prompt by prompt and won at the one-sided sign test's 5 % level: 10 of 12, as in D1.
    Below five prompts nothing is decided.
  - The pairs:
    - **graph vs rag** (`verdict`): the headline, both arms fed by the same source;
    - **graph vs control** (`control_verdict`);
    - **graph+generate vs graph** (`generate_verdict`), which through 0.11.x was compared with control;
    - **graph+generate+dpp vs graph+generate** (`dpp_verdict`);
    - **graph vs lightrag** (`lightrag_verdict`).
  - **An instrument check gates them.** `rag` writes from source passages and `control` from nothing, so
    `rag`'s support must exceed `control`'s by 0.10. Otherwise every verdict reads "not measured", and a
    caveat says why.
  - The output adds `support` and `grounded_novelty` to every row, plus `comparisons` (wins, losses, ties,
    needed and median per pair) and `support_check`. It drops `guard_probe` and the any-of-three-words guard.
    `unsupported_rate` is now the share of sentences with support below 0.5. Diversity and utility stay in
    the table, outside every verdict.
- **The verdict strings changed.** `/kg-experiment`'s log adds `support`, `grounded_novelty`, the control
  verdict and the support check. The evaluator's own text describes the new scoring.
- **Retroactive results.** The pre-declared rule was applied to the three saved runs, unchanged. The check
  failed in all three: rag's support exceeded control's by only 0.048, 0.022 and 0.049, because on eight
  documents about the prompts' topics an uninformed writer already uses the corpus's vocabulary. So every
  verdict reads "not measured", where 0.11.x said "did NOT clearly beat". The next instrument would be a
  blinded pairwise judge.

### Tests

- `tests/test_fix_grounded_novelty.py` (23 tests):
  - **support:** stems match inflections; an invented term weighs more than a rare or a common one; terms from
    two paragraphs count together; an idea with nothing to judge has no support;
  - **the measure:** grounded novelty is novelty × support, and the table carries every column;
  - **the rule:** the wins needed are the sign test's, and 12 prompts need 10; 10 of 12 beats and 9 does not;
    a tie counts against the challenger; too few prompts are reported;
  - **the field shape:** an arm can now win against a more novel but unanchored control;
  - **the pairs:** they are the declared ones, and the headline is always present;
  - **the check:** a failed check marks every verdict "not measured", and an unchecked run says so;
  - **alignment and determinism:** prompts stay aligned past a malformed idea, a folder source is indexed one
    document at a time, and scores do not depend on the hash seed.
- `tests/test_fix_experiment_measurement.py` (0.11.8):
  - the blind-guard tests now pin its replacement, keeping their intent: an invented sentence the old guard
    passed is now unsupported, and the support check names a source where rag and control look alike;
  - the stems check replaces the whole-word one.
- `tests/fusion/test_experiment_arm.py`: the dpp verdict needs at least five prompts now, so the arm's ideas
  cycle over ten, written from the source's own terms.
- `tests/test_harness.py`: the metric keys and the short-sentence pin follow the new names.
- 1925 → 1949 passed, 3 skipped.

## 0.11.10 — 2026-11-11

Found in the first Windows session after the 0.11.9 update. Its Burgess server connected after 29.5 s, against
Claude Code's 30 s default. Half a second more and the session would have started without the Burgess tools
until a reconnect.

### Fixed

- **Every release rebuilt the engine's Python environment.**
  - The environment's stamp hashed `pyproject.toml` whole, so the version line that every release bumps made
    every environment stale.
  - The first session after an update rebuilt it: a `uv sync` with nothing to install, then the import checks.
    The MCP launcher waited for that inside its connect window, 18 s on the field machine, and the engine took
    11 s more.
  - On the Windows environment, `bootstrap.py --check` passed with the 0.11.9 copy and failed with the 0.11.8
    one. Nothing the environment installs had changed.
  - The stamp now leaves out `[project]`'s version line. Every other line of the file still counts, a `version`
    in any other table included, and so does the interpreter's identity. Line endings no longer count, since the
    Windows marketplace clone checks the file out with CRLF.
  - `SCHEMA` is now "2", so a stamp written through 0.11.9 cannot match. The first session after this update
    rebuilds once more, as before. From then on, a release that changes no dependency starts without a rebuild.

### Tests

- `tests/test_fix_stamp_ignores_version.py` (14 tests):
  - **what leaves the stamp alone:** a version bump, and `bump_version.py`'s own edit of the repo's
    `pyproject.toml`;
  - **what still moves it:** a dependency, a pin, `requires-python`, an extra, the build system, a `version`
    under another table or an array of tables, and the interpreter;
  - **line endings:** CRLF and LF give one stamp;
  - **the old stamp:** a stamp written the old way does not match;
  - **what is dropped:** only the `[project]` version line.
  - **Against 0.11.9:** 5 fail. The other 9 check what already moved the stamp.
- 1911 → 1925 passed, 3 skipped.

## 0.11.9 — 2026-11-11

Found by the kg-evaluator itself, in the second field `/kg-experiment` (0.11.8, Windows). That run needed no
shell in the subagent and no approval from it. But its report said the plugin had shown it graph edges where
it must work blind.

### Fixed

- **The read hook broke the experiment's blinding.**
  - The PreToolUse hook on Grep, Glob and Read attaches a few grounded edges to the result, so that a session
    queries the graph first. It also fired inside the evaluator, four times.
    - Once was the prompt file, read before the control answers, which must see no context.
    - Three were the `rag` arm's passage files 08, 11 and 12, which must give the source's prose and nothing
      else.
  - The hook's query is the file's stem, so "prompts-<run>" and "08" matched edges as readily as a document
    title does. 0.11.8 had widened this path, since the `rag` passages became files the evaluator reads.
  - The evaluator said none of its answers used those edges.
  - The same hook would show the kg-annotator, which reads the source documents it labels, edges carrying the
    grounding verdicts it must not see.
  - Since 2.1.316, Claude Code puts `agent_id` and `agent_type` in a hook's input when a subagent made the
    call. The hook now stays silent for the measurement subagents, `kg-evaluator` and `kg-annotator`.
  - It also stays silent for any Read, Grep or Glob of the project's `.kg/`, where Burgess keeps its working
    files: prompts, `rag` passages, sheets, labels and the divergence archives. That holds for the main session
    too, and on a Claude Code too old to name the caller.
  - Every other call is served as before, other subagents included.
- The hook ignores a payload that is not a JSON object, which used to raise instead of failing silent.

### Tests

- `tests/test_fix_precontext_blind_reads.py` (13 tests):
  - **who calls:** the evaluator and the annotator get nothing, with or without the plugin prefix. The main
    session, another plugin's subagent, a Burgess grounder and a lookalike name are served as before.
  - **what is read:** a Read under `.kg/` gets nothing, while the same file name elsewhere is served.
  - **paths:** a relative path resolves against the session's folder. A Grep or a Glob of `.kg/` gets nothing.
    Another folder's `.kg/`, or a name that only ends in `.kg`, is served.
  - **robustness:** a payload that is not an object is ignored.
  - **the agents:** the names the rule lists are the agents the plugin ships.
  - **Against 0.11.8:** 8 fail. The other 5 check calls that were already served.
- 1898 → 1911 passed, 3 skipped.

## 0.11.8 — 2026-11-10

Found while reviewing the first field `/kg-experiment`, on the Windows corpus with 0.11.7: eight Spanish
documents, 445,018 characters. Its numbers were right: `harness ideation` on a copy reproduced the score
file exactly. All three verdicts were negative, but the table said less than it seemed to, and the run
waited on the shell.

### Fixed

- **The hallucination guard was blind, and nothing said so.**
  - `unsupported_rate` was 0.0 in every arm. A sentence counts as supported when any of its first three long
    words occurs anywhere in the source, and a corpus that size holds nearly every ordinary word.
  - A sentence invented outright, "El sistema Zorblax de Quantifex redujo las reversiones un 93 % en 2019",
    passed, and so did an English version. On the 2,741-character demo corpus the same sentences are caught.
  - `harness ideation` now adds `guard_probe` and `caveats` to its output. The probe re-checks every
    sentence the guard judged, in every arm, with its first long word replaced by an invented one. When 90 %
    or more still pass, a caveat says the column was not measured, and that the verdicts' unsupported-claim
    check could not have caught an arm that invents things.
  - On the field run 140 of 143 passed. On the demo corpus, English ideas pass at about 0.57.
  - The rule itself is unchanged. What the verdict should measure is a separate decision.
- **utility measured nothing on a Spanish corpus.** Its markers are the English words `because`, `if`,
  `therefore`, `bridge` and `connect`, and since 0.11.4 the prompts are drafted in the corpus's language. When
  no arm's ideas contain one, a caveat now says the column is 0 everywhere and says nothing. It is not part of
  any verdict.
- **Words lost their letters outside ASCII.**
  - The tokenizer behind every harness count and the projector's node specificity was
    `[A-Za-z][A-Za-z0-9_-]{1,}`. So "revisión" counted as "revisi", "Ámbito" as "mbito" and "más" not at
    all. That happened in every idea and in 214 of the graph's 425 node labels.
  - Words are now runs of Unicode letters. On ASCII text the two patterns find the same words.
  - Re-scored, the field run's numbers moved by at most 0.007 and its verdicts held.
  - Re-projected, 158 node specificities changed. The specificity gate, the top ten weighted bridges and
    `kg_generate`'s slate stayed the same.
  - `PROJECTION_RULES` is now "3", so an index built by an older plugin is rebuilt once.
- **The evaluator needed the shell.**
  - The kg-evaluator had `Read`, `Grep` and `Bash` but no `Write`, so it wrote its files through heredocs.
    Two of 25 KB failed to parse.
  - It built the `rag` arm with its own retrieval script, which crashed twice on the Windows console's cp1252
    encoding. No later run could reproduce the passages it picked.
  - In all: 14 shell calls and 9 approvals. One approval waited 26 minutes.
  - New `python -m kg_engine.harness rag-slices PROMPTS SOURCE OUT_DIR [BUDGET_TOKENS]` builds the `rag` arm's
    context the same way on every run. It uses BM25 over the source's paragraphs, with accents folded and no
    stopword list. It takes the best passages within the 2000-token budget the graph arm's `kg_context` call
    gets, and writes one Markdown file per prompt plus an `index.json`.
  - `/kg-experiment` runs it in a new Step 1b, after it has saved the prompts.
  - The evaluator now has `Read` and `Write` and its three MCP tools, and no shell or `Grep`.
- **The evaluator's procedure contradicted its blinding.**
  - It opened with "get to know the source", grepping and reading it, before the control pass that must use
    no file. The field evaluator wrote its control answers first anyway.
  - Control now comes first, before any tool call. Each other arm answers from its own context only, and the
    `rag` arm from its file of passages.
- **The two generate arms could get different slates.**
  - `graph+generate` took `kg_context`'s stored `hypotheses[]` when the graph held any. The DPP arm reorders a
    `kg_generate` call's candidates and could not reorder those, while the `dpp_verdict` assumes one set.
  - Both arms now take their slate from one `kg_generate(mechanism="all", k=12)` call.
  - The field run did this already, because its graph held no proposals.
- **"k=12 ignored".** The field run read `kg_generate`'s 51 candidates as `k` being ignored. `k` is per
  mechanism (12 bridge, 12 periphery, 11 regroup, 10 transplant, 4 compression, 2 seed); the tool description
  now says so.
- **Smaller fixes to `/kg-experiment`:**
  - Step 0 prints the run's timestamp, which names its files, and probes the optional LightRAG arm.
  - When that arm is available, the command runs its helper itself, since the evaluator has no shell.
  - The prompt file is written with `Write`.
  - The log entry gains the `graph+generate+dpp` row, the DPP verdict and the caveats.
- `docs/COMMANDS.md` still said that the default prompts are the demo's on any corpus. Since 0.11.4 they are
  drafted from the user's graph.

### Tests

- `tests/test_fix_experiment_measurement.py` (36 tests):
  - **the evaluator:** has exactly `Read`, `Write` and its three MCP tools, and no bash block. It writes its
    control answers before any tool call, answers the `rag` arm from its file of passages, reads its JSON back,
    and takes both generate slates from `kg_generate`.
  - **the command:**
    - Step 0 prints the run and probes LightRAG, and the prompt file is written with `Write`;
    - Step 1b runs `rag-slices` before the evaluator, and adds the LightRAG answers only in its second block;
    - the log and the summary carry the caveats and the DPP verdict.
  - **`kg_generate`:** its description says `k` is per mechanism.
  - **the tokenizer:**
    - keeps accented words whole and finds ASCII words exactly as before;
    - node specificity reads an accented label whole;
    - `PROJECTION_RULES` is "3".
  - **the caveats:**
    - the field case (an invented sentence passes a large source) is reported blind, while the demo corpus
      catches it and is not;
    - the probe judges the same sentences as the guard;
    - the utility caveat appears only when no arm uses a marker;
    - a caveat never changes a verdict.
  - **`rag-slices`:**
    - folds accents and ranks the matching passage first, keeping a heading with its paragraph;
    - cuts long paragraphs without losing a word, and keeps to the budget;
    - writes one file per prompt and an index, with no scores in what the evaluator reads;
    - reads prompts as the LightRAG arm does;
    - refuses to write into the source folder, and errors cleanly on bad input;
    - gives the same bytes under two hash seeds, and prints on a cp1252 console.
  - **Against 0.11.7:** 34 fail. The other 2 check that ASCII text tokenizes as before.
- `tests/test_fix_field_eval_experiment.py`: the evaluator leaves the "every block that runs Python resolves
  it first" check, since it has no shell. The LightRAG `--source` check moves to the command, which now runs
  that helper.
- 1863 → 1898 passed, 3 skipped.

## 0.11.7 — 2026-11-10

Found while reviewing the first field `/kg-eval`, on the Windows corpus with 0.11.6. Its numbers were right:
precision 0.84 and α 0.901 both check out against its CSVs. But three things went wrong around them.

### Fixed

- **The log became a source document.**
  - Since 0.11.4, `/kg-eval` and `/kg-experiment` appended their results to `PROGRESS.md` at the top of the
    project. The source can be the project folder itself, as it is on the Windows corpus, and every `.md` at
    the top of a source folder is one of its documents.
  - So the log became a ninth document, and the source grew from 84 sections to 85. The next `/kg-build`
    would have extracted it. `/kg-experiment`'s `rag` arm and its scoring would have read it as source.
  - Both commands now write `.kg/PROGRESS.md`. `SourceSet` never reads a dot folder, not even through a
    recursive glob.
  - New `python -m kg_engine.harness legacy-log PROJECT SOURCE` prints a note when an earlier version's log
    is still one of the source documents. Both commands run it first:
    - `/kg-eval` passes the note on and goes on;
    - `/kg-experiment` passes it on and stops, because the run would take that log for source.
  - Burgess never moves or deletes the old file. That is the user's call.
- **The annotators needed the shell.**
  - The annotator had `Read`, `Grep` and `Bash`, and was told to write the CSV with Bash. All three passes
    also searched the documents with shell `grep` and `sed`.
  - In a setup that asks before every shell command, they cost the user 74 approvals (34, 28 and 12), plus 7
    from the command itself. Each annotator worked six or seven minutes, and for 51 of the run's 56 minutes
    one of them was waiting.
  - The annotator now has `Read`, `Grep` and `Write`. It writes its labels as one JSON object,
    `{edge_id: {verdict, span_found, notes}}`.
  - New `f4_probe.py fill SHEET LABELS` writes the labels into the sheet with the csv module's quoting. It
    takes the file whole or not at all: a missing row, an edge the sheet lacks, a verdict outside the
    vocabulary or a `span_found` other than yes/no leaves the sheet unchanged and lists the problems.
  - `/kg-eval` fills each sheet before it scores it or computes α.
- **The advice did not hold for the current plugin.**
  - The run recommended four extractor rules: a precondition is `enables`, a bias of a figure is
    `confounded_by`, the case grounds the principle, and so on. The extractor has carried them since 0.8.0
    to 0.11.0.
  - Of the 13 edges labeled other than `correct`:
    - 9 were first-build extractions from 2026-11-07, before 0.8.0;
    - 3 were counter-edges from adversarial passes;
    - 1 was a lead written before 0.11.0.

    Grounding had already rejected 11 of them.
  - New `python -m kg_engine.harness writers LABELS PROJECT` reads each labeled edge in the canon. It splits
    the sample by writer (`extractor`, `lead`, `counter-edge`, `proposal`, from the mark its notes open with)
    and by the verdict the edge holds now, and it lists the edges labeled other than `correct`.
  - The canon does not record which plugin version wrote an edge. So, before recommending a refinement,
    `/kg-eval` now reads the current contract: `agents/extractor.md` and `pack/pack.yaml`, or
    `agents/adversarial-grounder.md` for a counter-edge. When the rule is already there, it says that the edge
    predates the rule.
- **The log block left the model's text to the shell.** `/kg-eval` appended through an unquoted heredoc, so a
  backtick in the model's text, such as a relation name in code format, would have run as a command. The text
  now goes through a quoted heredoc, and only the date and the graph path are expanded. The field run escaped
  its backticks by hand.
- `docs/COMMANDS.md` still described the graph path from before 0.11.4, and said that `/kg-eval` always
  re-extracts. It now says that an installed plugin only recommends.

### Tests

- `tests/test_fix_eval_log_and_annotator.py` (46 tests):
  - **the log:** no user-facing text points the log at the top of the project; both commands append under
    `.kg/` and run `legacy-log` in their first block;
  - **`legacy-log`:** notes a log the source reads and leaves it byte for byte; stays silent for a one-file
    source, another folder, or a log under `.kg/`;
  - **`SourceSet`:** reads a top-level `PROGRESS.md` (the field case) but never `.kg/`;
  - **the annotator:** has exactly `Read`, `Grep` and `Write`, no bash block, and a JSON example that `fill`
    accepts; every pass writes its own labels file, and `/kg-eval` fills before it reads;
  - **`fill`:** keeps every other column and the row order; the problems it refuses leave the sheet unchanged;
  - **`writers`:** sorts the five writers and three states out of a seeded canon, skips an unlabeled row,
    names an edge the canon no longer holds, and refuses a project with no canon without laying one out;
  - **`/kg-eval`:** checks a refinement against the current contract;
  - **the extractor:** the four rules the field run recommended are in it;
  - **the log block:** run in bash, it keeps backticks and `$HOME` as written.
  - **Against 0.11.6:** 22 fail. The other 24 are checks that already held there: the files that never
    named the old path, the `SourceSet` behaviour and the extractor rules.
- `tests/test_fix_field_eval_experiment.py`: the log path moves under `.kg/`. The annotator leaves the
  "every block that runs Python resolves it first" check, since it has no shell.
- 1818 → 1863 passed, 3 skipped.

## 0.11.6 — 2026-11-10

Found while checking the re-run of the field `/kg-query` on 0.11.5. To find the source's hypothesis codes, the
session searched `query_graph(text="h1 h2 … h20")`. The engine searched only `h1` to `h12`, as its
`query_terms` showed. The answer did not suffer, since it reached H16 through other edges. But nothing told the
model that a search has a word limit.

### Fixed

- **The word limit of a search is now stated.**
  - `kg_context(query=…)` and `query_graph(text=…)` search on the first 12 search words and drop the rest. The
    limit (`_QUERY_TERM_CAP`) bounds the work per row, and it stays.
  - `/kg-query` now says so, in the `kg_context` step and the `query_graph(text=…)` step. It also says to split
    a longer list, such as `H1` to `H20`, over several searches, and to check `query_terms` in each result.
  - `tools.md` (§1.7 and §1.11), `docs/ARCHITECTURE.md` §3.5 and both tool descriptions state the limit too.
    A `query_terms` list shorter than the words asked for means the rest were dropped.

### Tests

- `tests/test_fix_query_word_limit.py` (4 tests):
  - the field search keeps `h1` to `h12`;
  - `/kg-query`, the tool reference, the architecture document and both tool descriptions state the limit,
    each with the number taken from the constant, so the text cannot drift from the engine.
  - **Against 0.11.5:** 3 fail. The fourth is the engine-side guard, which holds there too.
- 1814 → 1818 passed, 3 skipped.

## 0.11.5 — 2026-11-10

Found while reviewing a `/kg-query` on the Windows corpus (425 nodes, 221 edges). The question was «¿En qué
condiciones se puede retirar la revisión humana del código?». The answer was faithful: all 55 edges it cited
match the graph, spans included. But `kg_context` had given it 18 edges, of which it used 5. So it read
`canon/` through the shell 19 times, each command waited for the user's approval, and the run took two hours.

### Fixed

- **`kg_context` did not rank by relevance.**
  - A query was only a filter. Every run of three or more characters was a term, matched as a substring of
    the edge's ids, relation and span. «del» matched 37 of the 61 hits, inside «modelo» as well. «revisión»
    and «código» never matched the accent-free ids (`retirar-revision`), and node labels were not searched.
  - The fill then ordered the hits by state, the extractor's confidence (0.7/0.6/0.5) and id. The edge the
    question was about, `comprobadores-deterministas --enables--> retirar-revision` (0.6), came 24th, and
    the 2000-token budget held 18.
  - A query now matches **search words**. They are `/kg-build`'s content words: case, accents and plural
    endings are ignored, and Spanish and English function words are dropped. Two-character codes such as
    `N4` count too.
  - An edge matches on its span, its relation, and both endpoints' ids and labels. Matches rank by the rarity
    weight of the words they share, the IDF `/kg-build` already ranks node names by. Grounded edges still
    come before unverified ones, and a tie keeps the old order.
  - On a copy of the field index that edge now comes first. 9 of the 19 edges that fit are ones the answer
    cited.
- **Nothing said what the budget left out.**
  - `kg_context` now returns `items_total` and `hypotheses_total`: every edge that qualified for each lane.
    On the field question, 19 of 43 fit.
  - It also returns `query_terms`, the words it searched on.
  - `/kg-query` asked the model to "note if you were truncated", which it could only guess.
- **No read tool found a node by what it says.**
  - `query_graph` gains `text`. It keeps the nodes whose id or label, and the edges whose span, relation or
    endpoints, share a search word with it, ranked the same way, and returns `query_terms` and `matched`
    counts.
  - It also finds nodes with no edge yet, which `kg_context` cannot return. The field session grepped
    `^label:` in `canon/` for those.
- **`/kg-query` misread an axis.**
  - It said that an edge with `authored_by: agent` "has not yet been confirmed by a verdict". Every
    extracted edge is agent-authored for life. `epistemic_state` is the verdict, so a grounded edge has one.
    The session went to the canon to check `verdict_by`.
  - The text also called every span a substring of `examples/source.md`, instead of the configured source.
  - It also forbade presenting "an inferred edge" as fact, although a grounded edge with inferred
    provenance is one. It now says "unverified".
- **`/kg-query` now says which tool finds what.**
  - When `items_total` exceeds what the model got, it raises `budget` or narrows the question.
  - The model answers from the tools and does not read `canon/` through the shell, which in many setups
    waits for the user's approval at every command.
  - `query_graph(text=…)` goes in the documents' language. A first headless run translated its text into
    English, after an English example in the command, and matched 2 nodes on the Spanish canon.
- **Checked headless on a copy of the field canon.** `/kg-query` asked the same question with these changes,
  with Bash denied by default.
  - **First run:** 9 tool calls in 40 s, and no shell command tried. It saw 19 of 43 matches and called
    `kg_context` again with a larger budget.
  - **Second run, after the language note:** 6 tool calls in 31 s. Its `query_graph` text was in Spanish and
    matched 39 nodes. It presented the edgeless ones, such as `no-retirar-revision-hoy`, as concepts with no
    verified claim.
  - Both runs left the canon byte-identical.

### Changed

- **The cost of a query.** `kg_context` now reads every edge of the lane once and ranks it in Python. That
  takes about 5 ms on the field canon and about 100 ms on 10 000 edges.
  - The PreToolUse hook gets the same ranking for its Grep pattern or file name.
  - `buildplan._fold` drops combining marks with one `str.translate` instead of a per-character loop. That
    loop was half the cost of a search. The output is unchanged, checked over every code point.
- **Edge cases.**
  - A query made only of spaces is now no query, as an empty one was.
  - A query made only of function words now matches nothing. Through 0.11.4, «del» matched every edge that
    contained it.
- **`/kg-experiment`.** Its graph arm calls `kg_context(query=<prompt>)`, so that arm's context is now ranked
  by relevance too. A run made with 0.11.4 is not comparable on that arm.

### Tests

- `tests/test_fix_query_relevance.py` (28 tests):
  - **What a query matches:** function words; words inside other words; accents and case; endpoint labels;
    plurals; letter-digit codes; Cyrillic; a blank query.
  - **Ranking:**
    - relevance comes before confidence and id (the field case in miniature);
    - rarer words, then more words, rank first;
    - grounded edges still come first, and equal matches keep the old order;
    - a full rebuild gives the same ranking;
    - the hypothesis lane is ranked too.
  - **Totals:** the counts, the order without a query, and the term cap.
  - **`query_graph(text=…)`:** it finds edgeless nodes, `limit` keeps the true count, it combines with the
    other filters, and without text nothing changes.
  - **The MCP tools:** signatures and fields; positional calls still work.
  - **`_fold`:** the same string as before over every code point.
  - **Text:** `/kg-query` and `tools.md`.
  - **Against 0.11.4:** 23 fail. The other 5 hold there too: Cyrillic matching, plus four guards (grounded
    first, the tie order, determinism, `_fold`).
- `test_review_r6.py` F6 and `test_review_r9.py` L10 pinned the SQL shape of the old `LIKE` clause. They now
  pin the same regressions through the new term extractor: at most 12 terms, and Cyrillic terms are
  extracted.
- 1786 → 1814 passed, 3 skipped.

## 0.11.4 — 2026-11-10

Found when the user asked what else to try on the Windows corpus. `/kg-eval` and `/kg-experiment`, and the
two subagents they drive, were written for a development checkout. On an installed plugin they would have
failed or measured the wrong thing. The user had not run either yet.

### Fixed

- **The commands named an interpreter that does not exist on Windows.**
  - Every Python step named `/home/sergi/Burgess/.venv/bin/python`, a checkout on no user's machine, or
    `${CLAUDE_PLUGIN_DATA}/.venv/bin/python`. On Windows the venv's interpreter is
    `.venv\Scripts\python.exe`.
  - The new `scripts/engine_python.mjs` prints the interpreter by the launcher's own rule
    (`_engine_resolve.mjs`). Every Bash block that runs the engine resolves it first, since each Bash call
    is a fresh shell. On the user's machine it prints the interpreter the launcher logs.
  - The operating guide's CLI reference (`tools.md` §2) and `pack-schema.md` carried the same paths.
- **Paths that are never filled in.**
  - Claude Code fills in only the exact `${CLAUDE_PLUGIN_ROOT}`, `${CLAUDE_PLUGIN_DATA}` and
    `${CLAUDE_PROJECT_DIR}` tokens (read from the 2.1.316 binary). The commands used `${VAR:-default}`
    forms, which reach the shell untouched.
  - So `/kg-eval` looked for its graph in `<project>/.kg-data/derived/graph.json` and would have told the
    user to run `/kg-build` first, and `/kg-experiment` wrote its outputs under `/tmp`.
  - `/kg-generate` had the same form: its absorption ledger would have landed in `<project>/.kg-data/derived`,
    where `kg_absorption` never looks. It is fixed here too.
  - Each path is now an exact token: the derived graph and the ledger in `${CLAUDE_PLUGIN_DATA}/derived`;
    `PROGRESS.md` and the run's files in the project, under `.kg/eval/` and `.kg/experiment/`.
- **A source that is a folder.**
  - The configured source can be a folder of documents; the Windows corpus is eight in one. The commands
    read the repo's `examples/source.md` instead.
  - `harness specificity` and the LightRAG arm read the path with `read_text`, which fails on a folder.
    They now read it as `SourceSet(path).concat`, the projector's own input, so the specificity gate's IDF
    corpus is the projector's for a folder too. A single file reads byte for byte as before.
  - `harness ideation` takes the source as a second path, so the evaluator no longer pastes the corpus into
    its JSON.
  - The LightRAG arm keyed its index rebuild on `stat()` of the path, which misses an in-place edit inside a
    folder. It now uses the per-document signature.
  - The annotator reads the document that each row's `source_file` names.
- **The experiment's default prompts were about the demo corpus.**
  - On any other corpus they asked about concepts the graph does not hold, every arm answered from the
    model's prior, and the verdict measured nothing.
  - They are now used only when the source is the plugin's own `examples/source.md`. Otherwise the command
    drafts 12 prompts of the same kinds from the user's graph (`kg_agenda` and `kg_context`), in the
    corpus's language. It saves them under `.kg/experiment/` and shows them, and a rerun can pass that file
    to repeat the experiment.
- **Below target, `/kg-eval` edited the plugin and rebuilt the canon.**
  - Its auto-iterate loop edited `pack.yaml` and `agents/extractor.md` and re-ran `/kg-build`. In an
    installed copy that edits one version's cache, which every project shares and the next update replaces,
    and it rewrites the user's canon.
  - Now an installed copy (under `plugins/cache`) records the refinements it would make. Only a development
    checkout edits and re-extracts.
- `/kg-eval` first asks the engine for a fresh projection (`query_graph`), because every session on the
  machine shares the derived dir.

### Tests

- `tests/test_fix_field_eval_experiment.py` (66, most of them per-file checks):
  - every `${CLAUDE_*}` in commands, agents and skills is a token Claude Code fills in, with no default form;
  - no development path and no spelled-out venv interpreter;
  - every Bash block that runs the engine resolves the interpreter first;
  - what `/kg-eval`, `/kg-experiment`, both subagents and `/kg-generate` read and write;
  - `engine_python.mjs`: the pointer, the conventional path, `KG_ENGINE_VENV`, nothing provisioned, an
    unfilled token;
  - the harness reads a folder exactly as the projector does and a file byte for byte as before, and an
    empty folder is a clean error; `ideation` scores against a source given by path; the LightRAG signature
    sees an in-place edit inside a folder.
  - Against 0.11.3, 29 fail. The other 37 hold there too: per-file checks on texts that were already clean,
    plus two guards (a single file reads as before, and an embedded source still scores without a path).
- `tests/test_launchers.py` also runs `node --check` on `engine_python.mjs`.
- 1719 → 1786 passed, 3 skipped.

## 0.11.3 — 2026-11-10

Found while reviewing a `/kg-view` run on the Windows corpus: 425 nodes and 221 edges, of which 162 grounded,
58 rejected and 1 failed. `graph.html` matched the canon. `GRAPH_REPORT.md` had two gaps.

### Fixed

- **A list that stopped at its cap did not say so.**
  - The report lists at most 50 failed or rejected edges, 50 stale verdicts and 50 re-examinable verdicts. Each
    section header gives the total, but past 50 the list just stopped. On the corpus the falsification memory
    said 59 and listed 50.
  - Now a list that stops at 50 ends with a line saying how many more there are. The falsification list adds
    that `graph.html` draws them all.
- **Single-node communities buried the report.**
  - Every community had its own entry, and a node with no live edge is a community of its own. On the corpus
    172 of the 264 communities had a single node, and their entries made up most of the report.
  - Now they share one entry, after the other communities. It gives their count, the first 50 names and how
    many more there are, their axes, the edges inside them, and how many have degree 0. A hand-edited self-loop
    is the only edge one of them can hold, and the entry still shows it.
  - Nodes with no community keep their own entry, last, as before.

### Tests

- `tests/test_fix_report_caps.py` (10):
  - A falsification, stale or re-examinable list past 50 ends by saying how many more there are. A list of
    exactly 50 does not.
  - Single-node communities share one entry. It lists up to 50 names and says how many more there are, and it
    keeps a self-loop visible. Nodes with no community keep their own entry, last. Every node is counted once.
  - End to end, the real projector leaves the two endpoints of a failed edge in communities of their own, and
    the report groups them.
  - Against 0.11.2, 7 of the 10 fail. The other 3 pin what must not change: no closing line at exactly 50, no
    shared entry without single-node communities, and every node counted once.
- 1709 → 1719 passed, 3 skipped.

## 0.11.2 — 2026-11-09

Found while checking the Windows install after 0.11.1. Its `server.log` showed two sessions running engines at
once, a desktop session in another folder on 0.11.0 and the prueba-burgess terminal session on 0.11.1, both in
the same plugin data dir.

### Fixed

- **Sessions shared one readiness marker.**
  - The supervisor (`scripts/launch_server.mjs`) tells a crash after the engine served `initialize` from a crash
    during startup by a marker the engine writes as its serve loop comes up. After a post-init crash it exits, so
    the client reconnects. After a startup crash it rebuilds the venv once and relaunches in place.
  - Every engine wrote that marker as `.engine-ready` in `KG_DATA`, and an installed plugin sets `KG_DATA` to
    `CLAUDE_PLUGIN_DATA`, one dir for every session on the machine. A supervisor deleted the marker before each
    spawn, and an engine deleted it as it shut down cleanly, whichever session had written it. A marker another
    session's engine had just written passed for this one's.
  - So when another session started or stopped its engine at the wrong moment, a crash in an engine's first 20 s
    could be read either way wrong. A post-init crash could pass for a startup failure: a venv rebuild nobody
    needed, then a relaunch onto a connection the client had already set up. A startup failure could pass for a
    post-init crash, with no self-heal. It had not happened: all 21 exits in that log were clean.
  - Now the supervisor names a fresh file for each spawn and hands its path to the engine in `KG_READY_MARKER`.
    The engine writes and removes only that file. The supervisor reads it once the child has exited, then removes
    it. An engine started without a supervisor writes no marker.
  - A supervisor removes markers more than an hour old as it starts, the shared marker of earlier versions
    included. A marker only matters for an exit in its engine's first 20 s, and an old one is left only by an
    engine killed together with its supervisor.
  - Sessions still on 0.11.1 or earlier keep sharing their marker among themselves until they update. A 0.11.2
    session neither reads nor clears it, except to sweep it once it is an hour old.

### Tests

- `tests/test_fix_shared_ready_marker.py` (11):
  - The engine writes its marker only where its supervisor said, writes none without a supervisor, and leaves
    other engines' markers alone when it shuts down.
  - Each spawn gets a new marker in `KG_DATA`, and the loop reads and removes only the marker it handed that
    child. The sweep removes only readiness markers more than an hour old.
  - End to end, with the shipped launcher and a stand-in engine:
    - a fast crash after serving is post-init;
    - a startup failure stays one while another session's engine writes its marker, and gets its venv rebuild;
    - a supervisor leaves other sessions' fresh markers alone and sweeps stale ones.
  - `docs/ARCHITECTURE.md` names `KG_READY_MARKER`.
  - Against 0.11.1, with `READY_MARKER_ENV` replaced by its value in the test, all 11 fail. There the end-to-end
    startup failure is logged as `servedInit=true -> post-init-exit`.
- `tests/test_review_r5.py` pins `READY_MARKER_ENV` across Node and Python, in place of the old marker name.
- 1698 → 1709 passed, 3 skipped.

## 0.11.1 — 2026-11-09

On 0.11.0 the Windows corpus applied the user's decisions after re-judging its first pass. The re-judge had
rejected three grounded edges as `wrong-node`, each with a lead to a new node. The user ruled that each node
already named what its span names, and a grounder grounded the three edges again. Their leads stayed in their
notes.

### Fixed

- **An overturned lead could come back as pending.**
  - `kg_ground_plan` and `/kg-build --leads` read a rejected edge's lead from its notes. They took the newest
    `lead:` segment, whatever verdicts came after it.
  - So if a later re-judge rejected one of those three edges without a lead, as `vague` for instance, the plan
    would offer the lead the user had ruled out, and `/kg-build --leads` would write it. For
    `e_zalando__grounds__autonomia-n4-a-escala`, that lead names a node that duplicates the N4 claim.
  - Now a lead belongs to the rejection that recorded it. A verdict that changes an edge's state and records no
    lead of its own withdraws the lead the notes hold: `kg_ground` appends `lead: none` after the note, and
    returns the withdrawn lead as `lead_withdrawn`.
  - A verdict that keeps the state keeps the lead, as it has kept the time since 0.10.2. A lead that a verdict
    records still replaces the old one.
  - The three field edges need nothing done. Being grounded, their leads are not pending, and the next verdict
    that changes their state withdraws them.

### Tests

- `tests/test_fix_overturned_lead.py` (11):
  - The field case: an edge rejected with a lead, grounded again, then rejected without a lead offers no lead.
  - The verdict that overturns a rejection withdraws its lead, and so does any other change of state.
  - A lead overturned before 0.11.1, with no `lead: none` in its notes, is withdrawn when the edge is rejected
    again.
  - A re-confirmed rejection keeps its lead, and a new lead replaces the withdrawn one. A lead is withdrawn once,
    and a change of state with no lead to withdraw adds nothing to the notes.
  - `lead_of` reads `lead: none`, and the tool docstring and the references document it.
  - Against the 0.11.0 engine, with `LEAD_NONE` defined in the test, 8 of the 11 fail. The other 3 pin what
    stays the same.
- 1687 → 1698 passed, 3 skipped.

## 0.11.0 — 2026-11-09

On 0.10.2 the Windows corpus judged again the 142 grounded edges of its first pass, under the current
contract: first a sample of 20, then the other 122. 20 changed: 14 as `wrong-node`, 4 as `wrong-relation`, 1 as
`vague` and 1 as `no-support`. The 122 that stayed grounded kept their times, as 0.10.2 intended, so no attacked
hub came back. The pass also showed that grounders read `confounded_by` more widely than its definition.

### Changed

- **`confounded_by` is a confound that biases a figure.**
  - The relation table said "the inflated metric/value | the confound that inflates it". Grounders in several
    batches ratified eight `confounded_by` edges whose confound does not inflate the figure: equivalent mutants
    lower a mutation score, a denominator moves a usage figure both ways, and a share taken over comments
    instead of reviews counts something other than what it claims to.
  - The pack has no other relation for such confounds, so a literal reading would have rejected true claims as
    `wrong-relation`, with no lead.
  - The table that the extractor and the grounder share now reads "the biased metric/value | the confound that
    biases it", and says that a confound may inflate the figure, lower it, or make it count something else. The
    pack comment, its schema reference and the adversarial contract say the same.
  - The generality confound still inflates betweenness: inflation stays one case of a confound.

### Tests

- `tests/test_fix_confounded_by_bias.py` (10):
  - Both contracts' table row, and the sentence on a confound that lowers a figure or changes what it counts.
  - No contract or pack text says that a confound only inflates.
  - The pack comment and its schema reference agree.
  - The adversarial contract's worked counter-edge still reads the generality confound as inflation.
  - Against the 0.10.2 texts, all ten fail.
- 1677 → 1687 passed, 3 skipped.

## 0.10.2 — 2026-11-09

The Windows corpus converged on 0.10.1: 416 nodes and 203 edges, every edge with a verdict. But 142 of its 162
grounded edges were judged on 0.6.x/0.7.0, before the rules on tables and on what each node names. Judging
them again under the current contract would have reopened hubs that had already been attacked.

### Fixed

- **Re-confirming a claim reopened an attacked hub.**
  - `kg_ground_plan` leaves out a hub that an adversarial pass has attacked until one of its claims is
    grounded after the attack. It reads the time a claim was grounded from the edge's `verdict_at`.
  - `kg_ground` stamped `verdict_at` on every call. A verdict that kept a grounded claim grounded made that
    claim look newly grounded, so the next `/kg-ground` would attack the hub again with nothing new to find.
  - Now a verdict that leaves an edge's state unchanged keeps `verdict_by` and `verdict_at`, which record who
    put the edge in its state, and when. The verdict's note and lead are still appended, and the audit log
    still records the call at its own time. A change of state stamps both fields, as before.
- **Re-sealing a counter-edge moved its attack mark.** Re-sealing a rejected counter-edge with a lead moved
  the hub's attack mark to the time of the re-seal. If a claim had been grounded between the attack and the
  re-seal, the hub stayed out of the plan when it should have come back. The mark now keeps the time of the
  attack.

### Tests

- `tests/test_fix_same_state_reverdict.py` (9):
  - A re-confirmed claim keeps its hub out, whether a ledger record or counter-edges marked the attack.
  - The audit log records the re-verdict at its own time.
  - A change of state still stamps the time, and a claim grounded again after a rejection reopens its hub.
  - A re-sealed rejected edge or counter-edge keeps its time.
  - A re-confirmation keeps who put the edge in its state.
  - An edge in a verdict state with no time gets one.
  - Against the 0.10.1 engine, the five tests that pin the fix fail.
- 1668 → 1677 passed, 3 skipped.
- **Checked on a copy of the field canon:** we re-confirmed one grounded claim of `radar-meta` and one of
  `autonomia-n4-a-escala`. On 0.10.1 that put both hubs back in the plan. On 0.10.2 the plan stayed empty. The
  copy was deleted.

## 0.10.1 — 2026-11-08

The six merges on the Windows corpus went as planned: 410 nodes and 194 edges, every verdict kept. But a Grep
made right after them was shown the edges of two nodes the merges had retired.

### Fixed

- **The precontext hook showed a stale graph above 400 notes.** The hook on Grep, Glob and Read reads the
  derived index, and a write tool such as `kg_merge` leaves that index stale until the server's next read
  reprojects it. The hook reprojects by itself only up to 400 notes, because it is killed at 5 s. Above that it
  served the stale index without saying so. It now runs the projector's staleness check, which needs no
  projection and re-reads only the notes that changed. While the index is stale, the hook injects nothing, and
  it serves the index again once a server read has reprojected it. Up to 400 notes nothing changes: the hook
  reprojects as before.

### Tests

- `tests/test_fix_precontext_stale.py` (6): above the gate, a fresh index is served, and a stale one is not,
  after a merge, a verdict change or a source edit. An mtime-only touch keeps the context, and below the gate
  the hook still reprojects. Against the 0.10.0 hook, the three stale cases fail.
- 1662 → 1668 passed, 3 skipped.
- **Checked on a copy of the field canon** (410 notes): the hook served the fresh index, fell silent after a
  rename, and served the renamed node once a server read had reprojected. The 0.10.0 hook showed the retired id
  at the same step. A hook call took 0.13 s in WSL, against 0.08 s before. The copy was deleted.

## 0.10.0 — 2026-11-08

The fourth `/kg-ground` on the Windows corpus, the first on 0.9.0, judged the ten leads `/kg-build --leads` had
written, and grounded nine. It also showed two gaps. An attack that found nothing to write left no mark, so the
plan would have offered the same hub to an attack on every later pass. And two grounders ruled one span two ways,
one of them by a cue from the user's memory notes that no contract has.

### Added

- **`kg_record_attack(hub_id, question, reason)`.** The adversarial grounder calls it for each hub it attacked
  without writing a counter-edge, with the falsifying question its attack ended with and its decline tag
  (`no-span` or `vague`). The engine appends one line to `<project>/.kg-hub-attacks.jsonl`, and `kg_ground_plan`
  counts the record like a counter-edge judged at that time: the hub stays in `attacked_hubs` until it gains a
  newer grounded claim. The record sets no state. The ledger is git-excluded engine state, read fail-open, so
  losing it only offers those hubs again. The MCP surface goes from 31 to 32 tools.

### Fixed

- **A hub attacked without a counter-edge came back on every pass.** Since 0.8.0 the plan remembers an attack
  by the mark on each counter-edge, and 0.8.0 accepted that an attack with nothing to write leaves none. The
  0.9.0 leads made that common. The grounders had rejected both counter-edges on `escribir-codigo-parte-pequena`,
  one of them with a lead whose span is the source's own support for the hub. Once that lead was written and
  grounded, the plan offered the hub again. The re-attack searched eight documents, found nothing and, again,
  left no mark. The adversarial contract and `/kg-ground`'s template now ask for the record.
- **Grounders split on «por eso».** One grounder sealed «O puedes bajar la variedad del entorno hasta que el
  controlador que sí puedes construir sea suficiente. Por eso funcionan los robots industriales» as a `grounds`
  lead. The next one rejected that edge for `enables`. The relation block now says that a connective does not
  decide between the two: «por eso», «porque» or «así que» says that the HEAD explains the TAIL, and what the
  HEAD does for the TAIL decides. A reason to believe the TAIL is `grounds`; the means that makes it possible,
  or makes it work, is `enables`. The block's gloss of `grounds`, "the HEAD shows, or is why, the TAIL is true",
  let a causal «por eso» read as evidence. It now reads "a reason to think it is".
- **A memory note reached a grounder directly.** The grounder that sealed that lead had opened the user's note
  on grounder rules by itself. The note lists «porque», «por eso» and «muestra» as cues for `grounds`, a list no
  contract has. Claude Code gives every subagent the project's memory index, so a note can reach an agent even
  when the orchestrator pastes nothing into its prompt, the channel 0.8.1 closed. The grounder,
  adversarial-grounder and extractor contracts now say that their rules are the contract: an agent takes no rule
  from a note, and where a note disagrees with the contract, the contract wins.

### Changed

- The adversarial contract: item 5 and Output B say how the record marks a hub, and the bounded-run paragraph
  and the report no longer say that such a hub "carries no mark".
- `/kg-ground`'s Stage 3 summary counts the hubs recorded, and lists their falsifying questions.

### Tests

- `tests/test_fix_attack_record.py` (20): a record moves the plan to the next hub, and its hub comes back with
  a newer grounded claim. Also covered: the field case (rejected counter-edges, a claim grounded later, then
  the record), a focus, a record on a node that is not a hub yet, the ledger line, no state changed, every
  refusal, a damaged, lost or unreadable ledger, a plan that never creates the ledger, the git exclude, and the
  contract and command texts.
- `tests/test_fix_connective_and_notes.py` (3): the connective rule, the extractor's shortcut list, and the
  contract-first paragraph in all three contracts.
- 1639 → 1662 passed, 3 skipped. `tests/fusion/test_diverge_surface.py` counts 32 tools, and
  `tests/test_fix_session_start.py`'s excluded patterns include the ledger. A 0.8.1 test pinned an Output B
  sentence that now goes on.
- **Checked end to end:** one headless `/kg-ground`, in auto mode with Claude Code 2.1.316 and the plugin loaded
  from this tree. It ran on scratch copies of the two documents the cases cite, with seven field edges written
  fresh. The hub `escribir-codigo-parte-pequena` was set up as the field left it: its two counter-edges
  rejected, then three claims grounded after them, so the plan offered it.
  - **The grounder:** it rejected the robot span as `grounds` (`wrong-relation`, with the lead `enables`) and
    grounded it as `enables`. The control «…así que el techo de ahorro es modesto» stayed `grounds`, a reason to
    believe the claim.
  - **The adversarial grounder:** it found no counter-span in either document, wrote nothing, and recorded the
    attack with its falsifying question (`no-span`). The report counted "1 recorded with none". The next plan
    offered no hub and listed the hub in `attacked_hubs`.
  - **No shell command ran and no permission was denied.** Cost: $0.87. The copies were deleted.

## 0.9.0 — 2026-11-08

The third `/kg-ground` on the Windows corpus, the first on 0.8.1, went by the book: the queue is empty and
every hub has been attacked. Over three passes the grounders' reports had named thirteen leads, edges the
source does state under claims they rejected, two of them `enables` edges. None could be written, because
`/kg-build` skips every section that already has edges. A lead now has a path into the canon.

### Added

- **`kg_ground(..., lead=...)`.** A grounder that rejects a claim as `wrong-relation` or `wrong-node` passes the
  edge the span does state, as `"<head-id> <relation> <tail-id>"`. The engine checks the relation against the
  pack and appends `lead: <head> <relation> <tail>` to the rejected edge's notes. A bad lead is refused before
  the verdict changes anything.
- **`/kg-build --leads`.** The plan lists the pending leads by the section that holds each rejected span,
  covered or not, and the command launches one extractor per section. `kg_section(..., leads=True)` hands it
  the leads with their spans, and it writes each one as an `unverified` claim with the same span, declaring a
  new node unless the section's known nodes hold the concept. The edge's notes open with
  `lead (from <rejected-edge-id>)`, which marks the lead taken, so each lead is written once. The next
  `/kg-ground` judges it like any other claim.
- **`queue.leads_pending`** in `kg_ground_plan`. `/kg-ground` says how many leads wait, and its report tells
  you when to run `/kg-build --leads`.

### Changed

- The grounder passes a lead with every `wrong-relation` or `wrong-node` rejection whose span states another
  edge, and `/kg-ground`'s template says so.
- The extractor contract has a leads mode: write the section's leads and nothing else.
- A test from 0.8.1 pinned the report saying that nothing could write the leads. It now pins `/kg-build
  --leads`.

### Tests

- `tests/test_fix_leads_path.py` (29): reading and writing a lead, and every refusal; the plan grouping
  leads by section, a subset, an unlocated span; `kg_section`'s leads; a written lead taken by its mark,
  under its own id or another; a lead whose edge already exists; the latest of two leads; the typed line;
  the contract and command texts.
- 1610 → 1639 passed, 3 skipped. `tests/test_kg_ground_plan.py`'s exact queue now includes `leads_pending`.
- **Checked end to end,** headless in auto mode with Claude Code 2.1.316 and the plugin loaded from this tree,
  on scratch copies of two documents of the reporting corpus, with five of its field edges written fresh:
  - **`/kg-ground`:** 1 grounded, 4 rejected, each with its lead. The two preconditions filed as `grounds` led
    to `enables` edges, and the two test-cheating edges to a new `manipulacion-de-tests` node.
    `queue.leads_pending` read 4, and the report said to run `/kg-build --leads`.
  - **`/kg-build --leads`:** one wave of four extractors, one per section, each prompt carrying ids only. All
    four leads were written with their mark and the rejected edge's span. Two extractors running at once
    declared the same new node, which deduped to one. The plan then listed no lead.
  - **`/kg-ground` again:** all four lead edges were grounded.
  - **No pass ran a shell command or was denied a permission.** Cost: $0.59, $0.64 and $0.40. The copies were
    deleted.

## 0.8.1 — 2026-11-08

The second `/kg-ground` on the Windows corpus, the first on 0.8.0, ended the hub attack as planned: it
attacked the five hubs left, and the next plan offers none. It also showed three gaps in the texts the agents
read. The engine, the pack and the canon format do not change.

### Fixed

- **Grounders split on what a node names.** Two `defends_against` edges from one document mapped a narrower
  phrase onto the broad node for cheating on tests. One is a matrix row whose «Cubre» cell reads «Manipulación
  de tests» and whose «Falla por» cell names the cheating it misses; the other a bullet that says «Resuelve la
  manipulación de tests visibles». Grounders running in parallel rejected the first and grounded its twin. The
  extractor's contract has said since 0.6.0 never to reuse a node for a broader or narrower concept, and the
  grounder now checks the same rule: each end of an edge is the concept its span names. An edge that breaks it
  is rejected with a new reason, `wrong-node`. The rule says outright that one company's figures can still
  ground a general claim.
- **The adversarial grounder wrote counters the source does not make.** Of the first ten counter-edges written
  in the field, the grounders rejected four. They rested on a premise the attacker supplied, on a figure the
  source gives as support, on a counter the source sets against another claim, or on a link between two
  documents. Its contract now says a counter-edge's span must itself set it against the claim it attacks, and
  a contradiction that no single span states goes in its report. Until now that lesson lived only in the
  user's memory notes.
- **A stale rule reached a grounder.** The orchestrator pasted rules from those notes into a grounder's prompt,
  among them "the pack has no `enables` relation", about twenty minutes after 0.8.0 was installed.
  `/kg-ground` never named `enables`, so nothing it read contradicted the note. It now names it, and says to
  send each grounder its item ids and nothing else: the rules are in the grounders' contracts.

### Added

- **Leads in the `/kg-ground` report.** For each `wrong-relation` or `wrong-node` rejection, the grounder names
  the edge its span does state, and the report lists them. In the field pass, two claims rejected as `grounds`
  state an `enables` edge, and nobody proposed it. Nothing writes leads yet: `/kg-build` skips every section
  that already has edges.

### Tests

- `tests/test_fix_node_scope_and_counters.py` (10): the node rule in the grounder, its exception for evidence
  about one case, and the leads it reports; the extractor's rule pointing at the check; the adversarial
  contract's new item and its numbering; the command sending ids and no rules, naming every reason the
  grounder contract defines, and listing the leads.
- 1600 → 1610 passed, 3 skipped.
- **Checked end to end,** headless in auto mode with Claude Code 2.1.316 and the plugin loaded from this tree,
  on scratch copies of three documents of the reporting corpus, with seven of its edges written fresh:
  - **First pass:** 3 grounded, 4 rejected.
    - Both edges onto the broad test-cheating node were rejected as `wrong-node`, each naming the narrower node
      its span names. The matrix row whose cell names its node's concept was grounded.
    - The precondition filed as `grounds` was rejected as `wrong-relation`, naming
      `verificacion-automatica enables autonomia-alta`.
    - The two edges that offer one company's figures as evidence for a general claim were grounded. The rule
      also rejected an edge whose node's label bundles Meta's figure with Vercel's, while its span cites only
      Meta's.
    - The orchestrator sent the template as written, and the report listed the four leads. With one of its
      claims rejected, the hub had two live claims left, so Stage 2 was skipped.
  - **Second pass,** with that last lead written as a Meta-only node: the edge was grounded. The adversarial
    grounder attacked the hub with one counter-edge, carrying the mark, whose span sits under the source's own
    «El mejor argumento contra cada conclusión». It failed nothing, and reported three contradictions between
    documents instead of writing them as edges. In the field, the same hub had drawn a counter-edge that the
    adversarial grounder itself rated the weakest: its span sets no word against the claim.
  - **No pass ran a shell command or was denied a permission.** Cost: $0.67, then $0.83. The copies were
    deleted.

## 0.8.0 — 2026-11-08

The first full `/kg-ground` on 0.7.0, on the Windows install's 8-file corpus, judged all 168 claims with no
shell command and no permission prompt. Its report showed four defects: the grounders, running in parallel,
split on two rules; a long table reached them without its header; `query_graph` answered a different question
in each half of its result; and the hub attack would have repeated on every pass. The pack gains one relation,
`enables`. The write boundary, the verdict rules and the canon format do not change.

### Why the grounders disagreed

- **The grounder had no definition of the relations.** The extractor writes each claim by a HEAD/TAIL table,
  but the grounder contract had none, and the pack's definitions are YAML comments that never reach a model.
  Four grounders accepted "X permite Y" (X makes Y possible) as `grounds`, and one rejected it.
- **A long table lost its header.** `kg_ground_item` cut the 60-line mechanism matrix of one document (8 346
  characters) down to the rows around each span. One grounder guessed what the columns meant and grounded
  three rows; another judged the fourth row "two bare cells" and rejected it. The command's grounder template
  also listed "a table cell" among the spans that state no relation.
- **They browsed the graph to calibrate.** Eight of the 14 grounders called `query_graph` 15 times, to see how
  other edges used a relation or to look for duplicates. Five of the answers, 62 to 89 KB, were saved to
  files, and four grounders searched them with Grep.

### Fixed

- **The hub attack would never have ended.** Hub degree counted every edge, including refuted ones and the
  adversarial grounder's own counter-edges, and nothing recorded an attack. On a copy of the canon, the next
  plan offered the five hubs just attacked, so each pass would have ended with about ten new unverified
  counter-edges against them. Now:
  - degree counts live claims only (`NON_LIVE_STATE_VALUES`, as on every other structural surface), and no
    counter-edge;
  - the adversarial grounder opens each counter-edge's notes with
    `counter-edge (adversarial pass, hub <hub-id>)`, the form it already wrote on all ten of that pass's
    counter-edges;
  - without a focus, the plan leaves out a hub whose counter-edge awaits its verdict, or whose newest
    counter-edge verdict is no older than its newest grounded claim, and lists it in `attacked_hubs`.

  Each pass attacks the next hubs down the list, and Stage 2 ends once every hub has been attacked. A focus
  still attacks the hubs it names: that is how you ask for a second attack. On the reporting canon, 4 of its 9
  hubs now count as attacked, and the next pass attacks the other 5. `conjunto-oculto` drops out, because two
  of its claims were rejected.
- **`query_graph` filters apply to both halves.** `node_type` and `epistemic_state` used to filter only the
  nodes, and `relation` only the edges.
  - `query_graph(epistemic_state="grounded")`, which `/kg-query` offered as the trustworthy subgraph, returned
    8 rejected edges among 50 on the reporting canon. It now returns 50 grounded ones.
  - A node type that does not exist returned 100 unrelated edges. It now returns nothing.
- **An excerpt cut out of a long table keeps the table's header and rule rows,** with a `…` line where rows
  were skipped. All four matrix rows of the reporting canon now arrive under `| Mecanismo | Cubre | … |`.
- **The adversarial contract taught the wrong direction and the wrong target.**
  - Its payload example wrote `specificity attacked_by generality-confound`, and its worked example
    `generality-confound confounded_by betweenness`: both reversed against the pack.
  - The worked example then grounded its own counter-edge `failed`, which records the counter-claim as false.

  This pass's adversarial grounder did neither. The examples now read victim first and fail the refuted claim.
- **The extractor said two things.** "Map it to the nearest pack relation" sat beside "leave the edge out
  instead of approximating it". It now says only to leave the edge out.

### Added

- **`enables`**, the pack's eleventh relation: HEAD = the precondition or means, TAIL = what it makes
  possible. `grounds` is now evidence or a reason, and no longer covers a precondition.
- **`attacked_hubs`** in `kg_ground_plan`'s result.

### Changed

- **The grounder judges by the extractor's relation table,** repeated word for word between `relation-roles`
  markers in both contracts. It also gets a rule for tables: a row states a relation when the table's header
  says what each cell is.
- **Neither grounder has `query_graph` any more.** The grounder judges from `kg_ground_item`, checks a
  suspected duplicate with `get_node`, and names duplicate pairs in its report. The adversarial grounder
  attacks the hubs its prompt lists and adds none of its own.
- **The adversarial grounder declares the nodes it creates,** with one of the pack's node types, which its
  contract now lists, instead of leaving untyped placeholders.
- **`/kg-ground` takes Stage 2's hubs from the last progress probe,** after the claims are judged, and skips
  Stage 2 when no hub is left. Its grounder template points at the relation table.
- **Every text that lists the relations lists `enables`,** and `grounds` reads "evidence or reason" in the
  pack, the extractor and the references.

### Tests

- **46 new tests in four files:**
  - `tests/test_fix_attack_once.py` (16): the mark, in the forms the field pass wrote; the attack rule; a
    pending and a judged attack; a hub coming back after a new grounded claim; the focus; counter-edges and
    every non-live state adding no degree; the contract examples.
  - `tests/test_fix_relation_rules.py` (18): `enables` accepted at the boundary; the two relation tables
    identical and complete; `grounds` against `enables`; the grounder's tools and table rule; the command
    template; every text that lists the relations listing all of them; the adversarial contract naming the
    pack's node types.
  - `tests/test_fix_table_header_excerpt.py` (6): the header kept far down a table and right under it; the
    cap; a header too wide for it; text with no rule row; `kg_ground_item` end to end.
  - `tests/test_fix_query_graph_filters.py` (6): each filter on both halves, combined filters, a node type
    that does not exist.
- 1554 → 1600 passed, 3 skipped.
- **Checked on a copy of the reporting canon:** the four matrix rows arrive under their header; all ten
  counter-edges are recognized; the next plan offers the five hubs not yet attacked; and the grounded query
  returns only grounded edges. The canon was left untouched.
- **Checked end to end,** headless in auto mode with Claude Code 2.1.316 and the plugin loaded from this tree,
  on `examples/source.md`:
  - **A `/kg-build`, then a `/kg-ground`:** 11 claims judged, 9 grounded and 2 rejected. Both rejected claims
    were `claim`'s, which left it 2 live claims, so it was no hub and Stage 2 was skipped.
  - **A short section added, with three claims about one node, then a second `/kg-ground`:** the three were
    grounded. The adversarial grounder attacked the node and wrote two counter-edges carrying the mark, victim
    first, and failed nothing, since the counter-span limits the claims without refuting them. The plan then
    listed the node under `attacked_hubs` and offered no hub; a focus on it still offered it.
  - **No pass ran a shell command or was denied a permission.** The adversarial grounder's one file read was
    the source, inside the project folder. Its first write typed a node `concept` and was quarantined, which
    is why its contract now lists the node types.
  - **Cost:** $0.80 for the build, then $0.60 and $0.71 for the two passes.

## 0.7.0 — 2026-11-07

`/kg-ground` no longer runs a shell command, so auto mode no longer stops it on permission prompts. Reported
from the Windows install after 0.6.1, on the canon of its 8-file corpus (168 unverified edges, 399 nodes): it
asked for permission over and over, as `/kg-build` did before 0.5.0. Two new engine tools plan the pass and
hand each grounder its evidence, and the grounders run in parallel waves. The write boundary, the verdict
rules and the canon format do not change.

### Why it asked

- **The queue came back as 300 000 characters.** The command listed it with `query_graph`, and the
  orchestrator asked for all of it (`limit=1000`). The answer held every edge and every node with its full
  text, and Claude Code saved it to a file.
- **The orchestrator read that file with Bash.** It wrote Python scripts to parse it. It then read the
  plugin's own agent files and engine source through Bash, to learn how `kg_ground` works; that read waited
  39 seconds for the user.
- **Auto mode sends every Bash command to its classifier.** It ignores a command's Bash permission (see
  0.5.0).

### Fixed

- **One grounder for the whole queue.** Stage 1 launched a single grounder to drain every item, although
  the grounder's contract caps a run at 20.
- **The grounder checked spans against the demo.** Its prompt named `examples/source.md` and told it to read
  the source whole: for the reporting corpus, 8 files and about 450 KB.

### Added

- **`kg_ground_plan(focus, configured_wave_size, batch_size)`**, the pass's Stage 0 in the engine. It returns
  the queue as `{id, kind}` items in batches, one batch per grounder, with the wave size, the hubs for the
  adversarial grounder and the configured source.
  - **The queue:** every `unverified` edge and every `unverified` hypothesized node.
  - **The order:**
    - `[diverge]` pins first;
    - then the other hypotheses;
    - then the edges their extractor marked weak (`AMBIGUOUS`, or a `confidence_score` under 0.5);
    - then the rest.

    Each group is in source order, so a batch covers contiguous text.
  - **`focus`** (the typed arguments) keeps the items that touch a node it names.
  - **On the reporting canon:** 16 602 characters, 14 batches of 12 in 3 waves, with its 7 weak edges first.
- **`kg_ground_item(target_id, kind)`**, one item's evidence, with no file read. The grounder gets:
  - the edge;
  - `span_in_source`, the engine's own check of whether its span still verifies;
  - its two nodes;
  - the excerpt of the source around the span.

  The excerpt is the paragraph and its neighbours, at most 3000 characters, or the rows around the span in a
  long table. Text goes through the session scrub, so a support span copied back from it restores and
  verifies. On the reporting canon, all 168 spans verified and had an excerpt, at about 4000 characters an
  item.
- **`kg_engine/groundplan.py`:** the deterministic parts: the batch and focus rules, the weak mark and the
  excerpt.
- The MCP surface goes from 29 to 31 tools.

### Changed

- **`/kg-ground` declares no Bash and runs no shell.** Its `allowed-tools` are `Task` and five engine tools.
  It says it needs no shell and no file access, and never to pull the queue through `query_graph`.
- **Grounders run in parallel waves:** one per batch, `wave_size` at a time. The `extract_wave_size` option
  now bounds both `/kg-build`'s extractors and `/kg-ground`'s grounders, and its description says so.
- **The grounder's contract.** It takes its batch's ids from the prompt and fetches each item with
  `kg_ground_item`. It judges from that evidence, and checks that a span states the relation in its
  direction, not its opposite. It reads the source only to relocate a stale span (Stage 0b).
- **The adversarial grounder** reads each attacked edge through `kg_ground_item`. It searches the configured
  source files its prompt lists, never `examples/source.md` outside the demo or the plugin's own files.
- **The extractor's own nodes are no longer queued.** Each names a concept the text uses, and the claims
  about it are its edges, which are queued. The plan counts them: 399 on the reporting canon.

### Tests

- **`tests/test_kg_ground_plan.py` (21 tests)** covers:
  - the excerpt: the paragraph and its neighbours, the cap, a span across paragraphs, a long table;
  - the batch, focus and order rules: pins, hypotheses, weak edges, then source order;
  - a verdicted item leaving the queue, and the waves and the option;
  - each item's evidence, a stale span, the session scrub round trip, and the refusals;
  - both tools through a real FastMCP;
  - the command and agent texts that wire it together.
- The tool-count pin goes to 31. 1533 → 1554 passed, 3 skipped.
- **The new tests cannot fail informatively on 0.6.1:** there, the file stops at import, because
  `kg_engine.groundplan` does not exist. The fix was checked end to end instead.
  - **Headless, in auto mode,** with Claude Code 2.1.316 and the plugin loaded from this tree, on
    `examples/source.md`: a `/kg-build`, then a `/kg-ground`. The grounder fetched all 10 items with
    `kg_ground_item` and grounded them, with no Bash, `Read` or `Grep` in the whole pass.
  - **A second pass, with one weak edge added so that `claim` became a hub.** The grounder rejected the edge
    (`wrong-relation`). The adversarial grounder attacked `claim` and wrote two counter-edges. Its one file
    read was the source, inside the project folder.
  - **Neither pass ran a shell command or was denied a permission.** The two passes cost $0.55 and $0.53.
  - **The plan and the evidence, on a copy of the reporting canon:** the queue and its 168 excerpts came back
    as described above, and the canon was left untouched.

## 0.6.1 — 2026-11-07

Patch release from the full `/kg-build` on 0.6.0 of the reporting install's 8-file corpus. The build ended with
399 nodes, 168 edges and about 8 duplicate groups, down from 19, but one node, `camel`, was an untyped
placeholder that two later sections refused to link to. The write boundary, grounding and the canon format do
not change.

### Fixed

- **An undeclared endpoint became an untyped node silently.** An extractor named `camel` in an edge without
  declaring it. The boundary wrote it, as documented, as a placeholder with no node_type and no body, and
  reported nothing. Later sections saw it in their `known_nodes` as an undeclared-type node, and two of them
  refused to link to it, because their contract said never to redeclare a known node.
  - `kg_write` now returns `placeholders`: the new notes it created untyped.
  - `kg_section` marks such a known node `untyped: true`.
  - The extractor's contract asks it to declare every node its edges name. When `placeholders` comes back, it
    re-sends its payload with the node declared.
  - A section that defines an `untyped` known node declares it with the same id, which fills in its type,
    label and body: the one exception to "never redeclare a known node".
  - `/kg-build`'s launch template and failure modes say the same.

### Tests

- **`tests/test_fix_untyped_placeholders.py` (6 tests)** covers:
  - the placeholder reported;
  - no report when the node is declared or already known;
  - the `untyped` mark in the next section, and declaring the node to fill it in and clear the mark, with its
    edge kept;
  - no mark on a typed node;
  - the contract's and the command's texts.
- **Verified against 0.6.0.** Run against the 0.6.0 engine, 3 of the 6 fail: the two new signals and the
  contract text. The other three pin that the signals do not misfire, and that declaring a placeholder fills
  it in. 1527 → 1533 passed, 3 skipped.

## 0.6.0 — 2026-11-07

`kg_section` now shows each extractor the nodes already in the canon that its section names, so later
sections reuse an id instead of coining a near-duplicate. Reported from the full `/kg-build` on 0.5.2 of the
reporting install's 8-file corpus (84 sections, 486 nodes). There, one concept written by two sections landed
under two ids about 19 times (`radar` / `meta-radar`, `pass-at-k` / `pass-k`, singular/plural pairs), and
102 nodes had no edge. The write boundary, grounding and the canon format do not change.

### Added

- **`known_nodes` in `kg_section`'s result:** up to 60 canon nodes whose name the section mentions, as
  `{id, label, node_type}`, most specifically named first. `known_nodes_more` counts the ones past the cap.
  - **Named:** at least half the content words of the node's id or label occur in the section, singular or
    plural, with accents and function words ignored.
  - **Order:** a rarity weight over the canon's names puts `radar` or `camel` ahead of `codigo`, then degree,
    then id, so the list is the same on every run.
  - **No merging:** it only decides what the extractor is shown. Nothing is merged automatically.
- **`buildplan.related_nodes`** is the match itself: deterministic and word-based, with no embeddings.

### Changed

- **The extractor's contract:**
  - reuse a known node's id only for the same concept;
  - never reuse it for a broader, narrower or merely related one;
  - create a new node when in doubt;
  - never redeclare a known node in `nodes[]`, because a redeclared node's label, node_type and body replace
    the ones in the canon. In the reported build, `meta-radar` changed type that way.
- **`/kg-build`'s launch template** passes the same rule on.

### Tests

- **`tests/test_known_nodes.py` (19 tests)** covers:
  - what counts as named: half the words, plurals, accents, numbers, function words;
  - the rarity order and the deterministic tie-breaks, and the cap and its count;
  - through `kg_section`: an empty canon, a later section seeing an earlier one's node, egress-scrubbed
    labels, an unreadable canon still serving the section, and one canon parse per wave;
  - the contract and template texts.
- **These tests cannot fail informatively on 0.5.2**, where the function does not exist. The match was
  measured offline instead, on copies of the reported build's canon and its 84 sections.
  - Two members of the build's 18 duplicate groups appear together in some section's list for 12 of them at
    a cap of 20, 14 at 40 and 16 at 60, and still 16 at 80; hence the cap of 60, about 1.5k tokens per
    extractor.
  - The two misses are a translation (`mutation-score` / `puntuacion-de-mutacion`) and synonyms with no word
    in common.
- **Checked end to end with Claude Code 2.1.316**, in auto mode and headless: a `/kg-build` of
  `examples/source.md` with the option set to 2, so three waves.
  - The first wave got no known nodes, from an empty canon.
  - In the second, §3 was shown two known nodes and reused `generality-confound` in its edges, and §4 reused
    `claim`. No extractor redeclared a known node.
  - Nothing ran Bash or read a file, and no permission was denied. The canon held 20 nodes and 11 edges, and
    the run cost $0.76.
- 1508 → 1527 passed, 3 skipped.

## 0.5.2 — 2026-11-07

Patch release from the first full `/kg-build` on 0.5.1: all 8 files of the reporting install's source, 84
sections and 819 items ACCEPTED in 14 waves, with no shell command and no permission prompt. Its report named
one engine gap and three gaps in the extractor's contract. The MCP tool surface and grounding do not change.

### Fixed

- **The write boundary accepted a self-loop.** One extractor wrote
  `h1-comprobadores-retiran-mas-revision survives h1-comprobadores-retiran-mas-revision` as a placeholder, at
  confidence 0.2. Its span verified, so nothing stopped it; it was the only self-loop among the build's 225
  edges.
  - The boundary now REJECTS an edge whose two endpoints slug to one node, with reason `self-loop`
    (`retryable: false`), in every lane.
  - `kg_merge`'s handling of the self-loops its own rewrite creates is unchanged.
- **Extractors passed `source` to `kg_write`.** Two calls were refused ("`source` is only valid together with
  `construction`") and had to be re-sent.
  - The refusal stays: it protects a caller who thinks it re-points the primary source.
  - The extractor's contract and `/kg-build`'s launch template now say to call `kg_write` with the payload
    alone.
- **The extractor's contract now carries the rules the build's orchestrator had to add to every launch
  prompt:**
  - Name ids in the source's own words and language, in lowercase ASCII with accents dropped, and never a
    translation. Wave 1 mixed `census-ai-adoption-rate` with `practica-mediana-eeuu`, and two spellings of one
    concept make two nodes. Every id of the reporting canon already follows that form (555 of 555).
  - An edge joins two different nodes.
  - An edge must read in the direction its span says, and a doubtful relation is left out rather than
    approximated.

### Tests

- **`tests/test_fix_self_loops_and_write_args.py` (7 tests)** covers:
  - the reported self-loop, rejected, and the rest of its payload still written;
  - endpoints compared as slugs (`Meta RADAR` → `meta-radar`);
  - the propose lane refusing a self-loop too;
  - the unchanged refusal of `source` without `construction`;
  - the extractor's and the command's texts.
- **Verified as real pins.** Run against the 0.5.1 engine, with `PYTHONPATH` at a worktree of `main`, 6 of
  the 7 fail. The other one pins the refusal that must not change. 1501 → 1508 passed, 3 skipped.

### In the reporting canon

The self-loop stays until `/kg-ground` rejects it, and so does the reversed
`criticas-de-terceros attacked_by evidencia-de-los-autores`. The near-duplicate ids that the report lists can
be joined with `kg_merge`.

## 0.5.1 — 2026-11-07

Patch release for a hole in the build's span guarantee, which the last `/kg-build` on 0.4.6 surfaced:
`kg_write` accepted an edge marked `hypothesized` without checking its span. The propose lane, the MCP tool
surface and grounding do not change.

### Fixed

- **`kg_write` accepted `hypothesized` edges with their span dropped and unchecked.** The boundary treats
  `provenance: hypothesized` as the proposal lane of the discovery mechanisms (`kg_propose`): it stores the
  item with an empty span and runs no span check. `kg_write` sent such an item down that lane as well, and
  the extractor's own contract invited it: "use `hypothesized` for a relation you genuinely inferred across
  sentences — it still needs a span".
  - In the reporting build, the §14 extractor marked both its edges `hypothesized`. Both were ACCEPTED, with
    no REJECTED or QUARANTINED signal; the only symptom was §14 staying uncovered.
  - On 0.5.0, an edge marked `hypothesized` was accepted even when its span was not in the source at all.
  - `kg_write` now REJECTS any item that claims `provenance: hypothesized`, with reason
    `write-lane-hypothesis` (`retryable: false`). It writes the rest of the payload and reports
    `refused_hypotheses: N`, the mirror of `kg_propose` refusing text claims (`propose-lane-text-claim`).
  - `kg_propose`, `kg_operate` and pin materialization are unchanged: they reach the shared validator through
    `kg_write`'s internal `lane="proposal"`.
  - The extractor's contract now says to use `inferred` for a relation inferred across sentences, still with
    a verbatim span, which the boundary verifies like a `span-present` one; never `hypothesized`. On
    `write-lane-hypothesis` it re-emits the item as `inferred` with its span, or drops it.
- **The extractor's contract names two span hazards the same build hit.** Markdown escapes such as `\[EX\]`
  stay as written, and a `−` minus sign is not a hyphen: only curly quotes and dashes are folded.

### Tests

- **`tests/test_fix_write_lane_hypothesis.py` (10 tests)** covers:
  - the §14 shape, refused and not written;
  - the rest of the payload still written;
  - the same claim as `inferred`, accepted and verified;
  - every edge `kg_write` accepts carrying a verified span;
  - `kg_propose` unchanged;
  - the second-construction write, the idempotent replay, and the real MCP tool layer;
  - the extractor's text.
- **Verified as real pins.** Run against the 0.5.0 engine, with `PYTHONPATH` at a worktree of `main`, 8 of
  the 10 fail. The other two pin what must not change: an `inferred` edge accepted and verified, and
  `kg_propose` writing the hypothesized lane. 1491 → 1501 passed, 3 skipped.

### An existing canon

An edge written this way before 0.5.1 stays in the canon: `hypothesized`, `unverified`, without a span. In
the reporting build that is one edge, `agent-isolation defends_against agent-credential-exposure`.
`/kg-ground` can reject it; grounding it would take real support, since `kg_ground` refuses to ground a
hypothesized edge without a support span or note.

## 0.5.0 — 2026-11-07

`/kg-build` no longer runs a shell command, so auto mode no longer stops it on permission prompts. Reported
from the Windows install after 0.4.6: every build asked for permission over and over, auto mode on, and
waited until it got it. Two new engine tools take over what the command did in Bash. The write boundary,
grounding and the canon format do not change.

### Why it asked

In auto mode Claude Code ignores the permissions a command declares for `Bash` and for launching subagents
(`Task`), because a tool-wide grant would let the model step around its classifier (read from the Claude
Code binary, 2.1.316). Every Bash command `/kg-build` ran went to the classifier, and the ones it did not
clear waited for the user. The session logs of the reporting install's two builds show it:

- Every long wait was a Bash command. Engine tools and subagent launches never waited for the user.
- In the first build (0.4.5), six Bash commands waited 2.5 to 11 minutes each, about 32 minutes in all. They
  were helper scripts the orchestrator wrote itself, to cut the document into section files and apply the
  scrub to them, because the command asked it to copy each section verbatim twice: into `kg_scrub`, then
  into the extractor's prompt.
- In the second (0.4.6), Step 0b waited 3.5 minutes, although the same script had passed in a second the
  time before.

### Added

- **`kg_build_plan(arguments, configured_wave_size)`**, the build's Step 0 in the engine. It returns the files
  to build, each file's numbered sections at its heading level, which sections are already covered, and the
  wave size.
  - It reads the typed `$ARGUMENTS` itself (`kg_engine.buildplan.parse_arguments`).
  - It takes the `extract_wave_size` option from the text Claude Code fills into the command
    (`${user_config.extract_wave_size}`), so the engine still reads no env var for it.
  - It refuses a subset that reaches past the configured source before any extractor runs, as Step 0b did,
    and also a same-named copy of a configured file kept elsewhere.
- **`kg_section(source_file, section)`**, one planned section, cut from the source and egress-scrubbed by the
  engine. The extractor calls it itself.
- The MCP surface goes from 27 to 29 tools.

### Changed

- **`/kg-build` declares no Bash and runs no shell.** Its `allowed-tools` are `Task` and five engine tools.
  It never reads the source or pastes section text into a prompt, it tells the user what it is about to
  build, and it resumes from the plan's coverage.
- **The extractor fetches its own section** with `kg_section`, now among its tools. Section text handed to
  it inline, and the direct-invocation path, still work.
- **Egress.** The orchestrator no longer reads the whole document. That read sent the unscrubbed text to the
  model before any scrub ran; the only section text that now leaves the engine is `kg_section`'s scrubbed
  output. The session scrub is serialized by a lock, so a wave of extractors asking at once keeps one
  placeholder per value.
- **The argument rules are code now, and unchanged but for one.** A trailing whole number is the wave size
  and the rest is the subset; quotes are dropped; two quoted parts are refused. The change: a line that is
  only a whole number is the wave size (`/kg-build 4`). Before, it was a subset that named no file.
- **Sections.** `sources.plan_sections` is what the plan numbers and `kg_section` serves; `split_sections`
  returns exactly what it did, from the same splitter.
  - Headings inside fenced code no longer count toward the `### ` rule (FALLO 4); Step 0b's `grep` counted
    them.
  - The plan's coverage is per planned section, `### ` subsections included. `kg_status`'s coverage is
    unchanged.

### Tests

- **`tests/test_kg_build_plan.py` (40 tests)** covers:
  - the argument and subset rules, and both tools called through a real FastMCP with what a model sends;
  - that a plan's section N is the text `kg_section` serves for N;
  - the scrub/restore round trip through `kg_section`, and a secret in a heading;
  - one placeholder per value under concurrent `kg_section` calls;
  - coverage per file and section, and the refusals;
  - the command and agent texts that wire it together.
- **The Bash tests of Step 0b now pin the same properties against the engine.**
  - `tests/test_fix_kg_build_paths.py` (9 → 12) and `tests/test_fix_kg_build_source.py` (7 → 13).
  - `tests/test_waves.py` (55 → 46): its 28-case Bash drift guard gives way to plan tests, since the
    resolver is now the only implementation.
  - `tests/test_fix_command_arguments.py` (76 → 78) fills in the command text as Claude Code does and hands
    it to the plan.
- The tool-count pin goes to 29. 1449 → 1491 passed, 3 skipped.
- **The new tests cannot fail informatively on 0.4.6**, because the tools they call did not exist there. The
  fix was checked end to end instead: a real `/kg-build` of `examples/source.md` with Claude Code 2.1.316 in
  auto mode, headless, the plugin loaded from this tree and the option set to 3.
  - It called only `kg_build_plan`, five extractor launches in waves of 3 and 2, `kg_metrics`, `kg_context`
    and a closing `kg_build_plan`; each extractor called only `kg_section` and `kg_write`.
  - Nothing ran Bash or read a file, and no permission was denied.
  - 34 items were ACCEPTED and none rejected, giving 20 nodes and 11 edges, and every section ended
    covered. The run took 74 s and cost $0.65.

## 0.4.6 — 2026-11-07

Patch release for three engine defects that the first real `/kg-build` on 0.4.5 surfaced. That build was
one 16-section Spanish document from an 8-file source folder, on the reporting Windows install. Each defect
was confirmed against a copy of that build's own canon before it was fixed, and re-run there after: the
broken numbers below are from the 0.4.5 engine on that copy, the fixed ones from this release. No change to
the MCP tool surface or to grounding.

### Fixed

- **Edges whose endpoints were labels never joined the graph.** 3 of the build's 39 edges named their
  endpoints by label (`Meta RADAR`, `componentes en masa`) while their id and owner used the slug. The
  extractor contract asks for ids; the boundary keyed each edge on the slug but stored the endpoints as
  given.
  - Effect on 0.4.5: the projection hung those edges on phantom nodes, 80 nodes instead of 75. So
    `get_neighbors` showed `meta-radar` 1 of its 2 edges and `componentes-en-masa` none, and degree and
    bridges undercounted. `kg_rename` and `kg_merge`, which matched endpoints exactly, would have left
    them dangling.
  - The boundary now stores endpoints as node ids.
  - The projector resolves the label-form endpoints an older canon or a hand edit still holds: an
    endpoint that is not a node id but whose slug is one names that node. That includes a node stored
    with a raw id from before node ids were slugged.
  - A new `PROJECTION_RULES` value in the index forces one full rebuild after the upgrade, because notes
    that did not change are rebuilt from their old index rows rather than re-read.
  - Rename and merge match endpoints by slug.
  - On the copy of the build: 75 nodes, no phantoms, and every edge visible from both ends. The canon
    files keep their label-form endpoints on disk until something rewrites them.
- **`kg_status` coverage counted a span toward every source file.** Three short spans of the built
  document also occur in another file of the folder (`Sin grupo de control.`). So three sections of that
  other file showed as covered although nothing had been built from it, and a resumed build guided by
  coverage would have skipped them. A span now counts toward a file the way the boundary verified it:
  toward the file its edge's `source_file` names when that is a declared source, and toward any file when
  the edge names none or an unknown one. On the copy, that file went from 3 of 18 sections covered to 0.
- **`kg_scrub` reported 0 redactions for a section that still held placeholders.** Placeholders are
  consistent across a session, and the count only included the ones the call itself minted. Sections 7, 9
  and 16 reused a placeholder an earlier section had minted, and came back holding `⟦SECRET:1⟧` with
  `redactions: 0` and `categories: []`, which reads as "the scrubbed text is the original". `redactions`
  now counts every redacted value the returned text holds, so it is 0 exactly when nothing changed; on
  the copy that held for all 16 sections. The redacted values themselves were three URL path fragments.
  That over-redaction is deliberate (a URL can carry a real token), and `kg_write` restores them.

### Tests

- **`tests/test_fix_engine_field_report.py` (12 tests)** covers:
  - the reused-placeholder count, and the "0 redactions ⇔ unchanged text" equivalence;
  - coverage per named file, while an edge with no known `source_file` still covers any file;
  - endpoints stored as ids, and label-form endpoints reaching neighbors and degree with no phantom
    nodes;
  - a well-formed canon left untouched, and a legacy raw id still found;
  - an index built under the old rules rebuilt exactly once with no canon change;
  - rename and merge rewriting a label-form endpoint.
- **The review-C2 test in `tests/test_fix_boundary_model.py`** now expects the stored source to be the
  node id, not the label. Its point (no phantom node, no rolled-back batch) is unchanged.
- **Verified as real pins.** Run against the 0.4.5 engine, 10 of the 12 fail. The other two pin the
  unchanged lenient coverage. 1437 → 1449 passed, 3 skipped.

## 0.4.5 — 2026-11-07

Patch release for how commands receive what you type after them, and for the `extract_wave_size` option,
which never reached `/kg-build`. Found right after 0.4.4, while checking how a file name with spaces would
reach `/kg-build`. Only the commands and their docs change, plus the wave-size test that mirrors
`/kg-build`'s Bash; the engine, the MCP tool surface and grounding do not.

### Fixed

- **Six commands read their arguments from the wrong placeholders.** `/kg-build`, `/kg-view`, `/kg-eval`,
  `/kg-generate`, `/kg-perturb` and `/kg-experiment` used `$1` and `$2` for their first and second
  arguments, but Claude Code counts those from 0, so `$1` is the second argument. This was read from its
  binary and confirmed with real runs on 2.1.316; 2.1.319 has the same code and 2.1.202 counts the same
  way. One argument worked by accident on current versions: an unfilled `$1` stays in the text, and Claude
  Code then appends the typed text. With two, every `$1` became the second argument: `/kg-build notes.md 4`
  asked for a source named `4`, and the path vanished from the prompt. Every command now reads
  `$ARGUMENTS`, the raw typed text, which means the same in every version, and says how to split it.
- **`/kg-build` takes a file name with spaces, quoted or not.** Quoted text is one argument. Unquoted, a
  trailing whole number is the wave size and the rest is the path, so `/kg-build Fábricas de software.md 4`
  works. A name that itself ends in a number must be quoted.
- **The `extract_wave_size` option never reached the build, and neither did a wave size typed after the
  path.** Step 0b resolved `${2:-${CLAUDE_PLUGIN_OPTION_EXTRACT_WAVE_SIZE:-6}}`, and none of its three
  levels could ever be set. Claude Code does not fill `${2}`, and bash's own `$2` is empty in the Bash tool.
  Claude Code passes the `CLAUDE_PLUGIN_OPTION_*` variables to hooks and MCP servers only. So every build
  ran in waves of 6, unless the orchestrator rewrote the line by hand. The option now reaches Step 0b as
  `${user_config.extract_wave_size}`, which Claude Code fills in when the command loads. This was checked
  with a real plugin command: a set option becomes its value, and an unset one stays as written, which
  resolves to 6. The typed wave size goes into a `WAVE_ARG` slot that the orchestrator fills.
- **`/kg-perturb` could silently degrade to `regroup`.** Its classification block began with
  `SECOND="$1"`, which is empty in the Bash tool. A second source that the orchestrator did not copy in by
  hand was therefore read as no second source. The block now starts from a `__SECOND__` slot, and stops if
  the slot is left unfilled.

### Changed

- **`docs/COMMANDS.md` explains how each command reads what you type.** Its `/kg-build` section now gives
  the 0.4.4 meaning of the argument: a subset inside the configured `source_path`, not any source. All its
  examples now work against one configured folder. The recursive-glob example is gone, because Step 0b does
  not recurse and the engine does not list subfolder files of a folder source.
- **The argument hint is now `[subset] [wave_size]`,** in the command, the README and the skill.
- **`/kg-generate` takes `k` on its own** (`/kg-generate 20`).
- **The decision and where the values come from are written down.** `docs/fusion/DECISIONS.md` records
  the decision, with its rejected alternatives. `docs/ARCHITECTURE.md`, `CLAUDE.md` and
  `kg_engine/waves.py` now say where the option and the arguments come from.

### Tests

- **`tests/test_fix_command_arguments.py` (76 cases).**
  - A model of Claude Code's substitution, pinned to the five expansions recorded from real runs.
  - Static pins: no command or skill text holds a numbered placeholder, and every command with an argument
    hint reads `$ARGUMENTS`.
  - Whatever is typed, only `$ARGUMENTS` changes in each command.
  - Step 0b and `/kg-perturb`'s block run as the orchestrator would, on Windows under Git Bash.
- **The drift guard in `tests/test_waves.py` now feeds the wave size through the two channels the command
  really has.** Before, it supplied bash's `$2` and the environment, which the real command never had, so
  it passed while every build used 6.
- **Verified as real pins.** Against the 0.4.4 commands, 34 of the 76 new cases fail, and so do all 28 of
  the drift guard's. The rest pin what was already right: the three commands that only ever read
  `$ARGUMENTS`, the skill texts, the recorded expansions, one-argument calls, and the default for an unset
  option. 1361 → 1437 passed, 3 skipped.

## 0.4.4 — 2026-11-07

Patch release for `/kg-build` over a source whose path holds spaces, and for what the command says about
`$1`. Found on the same Windows install as 0.4.3, on the first build after that update: the source folder
sat under `Documents\Proyectos personales\`, and most of its file names hold spaces and accents. Only the
`/kg-build` command and the docs change; the engine, the MCP tool surface and grounding do not.

### Fixed

- **Step 0b split every source path at its spaces.** The enumeration script ran `ls -1 $SOURCE` unquoted,
  there to expand a glob, so a single-file source whose path held a space resolved to nothing ("no .md/.txt
  source found"). It then looped with `for f in $FILES`, so every file of a directory source was cut into
  fragments before its sections were counted (`grep: personales/prueba: No such file or directory`). Paths
  like `Proyectos personales` or `OneDrive - Org` are ordinary on Windows. The script now keeps one path per
  line end to end: a file is taken whole, a glob is expanded as one pattern (`compgen -G`, with a Windows
  pattern's `\` turned into `/` first so its separators are not read as glob escapes), and the loop reads
  lines. Checked under Linux bash and under Git Bash on the reporting machine, the shell Claude Code runs
  there: the old script failed for a directory, a single file and a glob on both, and the new one lists
  every file and its sections.
- **A directory source skipped `.MD` and `.TXT` files that the engine counts.** The listing matched
  extensions case-sensitively and the engine's SourceSet does not. It now uses `-iname`, so a plain
  directory build enumerates exactly what `kg_status().source.files` lists.
- **The command presented `$1` as an override of the configured source.** `kg_write` verifies every span
  against the files of the configured `source_path` (the engine's SourceSet, keyed by basename), never
  against `$1`, so building a path outside it would have every edge REJECTED `span-not-in-source`; the STOP
  advice for a missing source suggested exactly that. `$1` is now documented as a subset of the configured
  source, and Step 0b checks every enumerated file against `source.files`, stopping before it launches an
  extractor for a file the engine does not list.

### Changed

- **The command and the docs say how to change `source_path` after install:** `claude plugin configure
  burgess@sergiparpal --values-stdin` with a JSON object on stdin (Claude Code 2.1.285 or later), or
  `/plugin` → *Configure options*, and then a restart, because the MCP server reads the value only when it
  starts. The subcommand was checked against the CLI on the reporting machine, and the README's PowerShell
  example was run end to end against a throwaway config there. Windows PowerShell 5.1 pipes text as ASCII,
  so an accented path (`C:/Users/José/Documentos/Información`) was saved as `Jos?`/`Informaci?n`, and the
  CLI still reported success. It was saved intact once `$OutputEncoding` was set to UTF-8 first, and the
  README and the command now say to do that. The TUTORIAL no longer suggests pointing `/kg-build` at an
  arbitrary document, and says that a file added to a configured folder is picked up without a restart
  (the engine re-resolves the source on every call, keyed on its files' signature).

### Tests

- `tests/test_fix_kg_build_paths.py` (9 tests) runs the command's actual Step 0b block, extracted from
  `commands/kg-build.md`, over a directory whose own path holds a space and whose files hold spaces, accents
  and an upper-case extension. It covers a directory, a single file, a glob, a quoted path, and a missing
  path that must still fail loud, and pins the directory listing against the engine's own SourceSet, the
  absence of the two splitting constructs from the code, and the `$1` and `source_path` wording. On Windows
  it runs under Git Bash, the shell Claude Code uses there; the `bash` on a Windows runner's PATH is the WSL
  stub, which is why `test_waves.py`'s bash checks skip there. Verified as real pins: 8 of the 9 **fail**
  against the 0.4.3 command, on Linux and on the reporting Windows machine; the ninth, the missing path,
  must behave the same before and after. 1352 → 1361 passed, 3 skipped.

## 0.4.3 — 2026-11-06

Patch release for the first session after an install or an update on Windows, where the Burgess MCP server
never connected. Found on the same Windows install as 0.4.2, right after reinstalling it: `/kg-build` reported
`plugin:burgess:burgess` failed ("connection timed out after 30000ms"), and the engine's venv was left half-built
with its provision lock held by a dead process. Three defects compounded; each was measured on that machine
before it was fixed, and the fix was run there end to end. No change to the MCP tool surface, to grounding, or
to anything a warm session does.

### Fixed

- **The MCP launcher built the venv inside Claude Code's connect window.** Claude Code gives a stdio MCP server
  `MCP_TIMEOUT` ms (30 s by default) to answer `initialize`, marks it failed for the session if it does not,
  and never retries it by itself; `.mcp.json` has no per-server startup timeout. On a cold venv,
  `launch_server.mjs` ran `bootstrap.py` in its own process, in the foreground, before starting the engine. A
  cold Windows build takes minutes, so the client gave up and tore the launcher down. Node's and the `py`
  launcher's job objects kill their direct children when they close, so `bootstrap.py` died at once, with no
  chance to clean up: the lock stayed held by a dead pid and the venv half-built, while `uv`, a level further
  down, kept installing into it for 13 s. Now the launcher never builds. On a cold or stale venv it asks for a
  background build (`bootstrap.py --background`), which outlives it (checked by killing the launcher's whole
  process tree mid-wait: the build finished and sealed), and waits only while an engine started at the end of
  the wait could still answer in time, `MCP_TIMEOUT` minus a 10 s reserve. Ready by then, the engine starts in
  the same session. Otherwise the launcher exits before the client's deadline with a message, shown under
  `/mcp`, that says the setup is still running, names `provision.log`, and says to reconnect from `/mcp` once it
  is done, or to start Claude Code with `MCP_TIMEOUT=600000` so a first session waits. The early-failure heal
  follows the same rule: a background rebuild, a wait within what is left of the window, and an exit instead of
  a relaunch onto a venv being rewritten.
- **The background build opened console windows on Windows, and closing one killed it.** The SessionStart
  worker was created with `DETACHED_PROCESS`, that is, with no console at all, so Windows opened a new visible
  console window for every console program it started: `uv`, and each interpreter it runs to check the venv,
  probe it and reconcile, at every session start. Their output went to those windows instead of
  `provision.log`, and a console program whose window is closed, or that gets Ctrl+C there, exits with
  `STATUS_CONTROL_C_EXIT` (3221225786): the exit code the first build on that machine died with, mid-`uv sync`,
  with nothing in the log to say why. The worker
  now gets a windowless console of its own (`CREATE_NO_WINDOW` without `DETACHED_PROCESS`). Its children
  inherit it, so no window opens and their output reaches `provision.log`. The console is the worker's alone, so
  closing the terminal Claude Code runs in still never reaches the build. Measured with probe children under
  both flag sets: a visible window and no output in the log before, neither after.
- **Two workers writing `provision.log` at once overwrote each other's lines on Windows.** POSIX `O_APPEND`
  writes at the end atomically; Windows' C runtime only emulates it with a seek and then a write. Measured on
  NTFS: two processes writing 3 000 lines each kept 5 024 and 5 322 of the 6 000. A cold start now runs two
  workers by design (the hook's and the launcher's), so the worker log is opened with `FILE_APPEND_DATA` and
  without `FILE_WRITE_DATA`, which makes Windows put every write at the end itself, children's writes through
  the inherited handle included: 6 000 of 6 000 in every run. A failure on that path falls back to the plain open.

### Changed

- **The advisory import probes run after the venv is sealed.** The stamp is what every waiter polls for, and the
  leidenalg and divergence probes ran before it while deciding nothing. Measured on Windows with a warm uv
  cache and a fresh venv: `uv sync` 1.0 s, core import check 2.2 s, leidenalg probe 0.2 s, divergence probe
  28.5 s on a first import (over its 60 s timeout in two other runs). The venv was usable at 3.5 s and declared
  ready at 32–63 s. With the probes after the seal, a cold first session on that machine connected in 6.0 s
  instead of failing. A probe interrupted after the seal can no longer delete a sealed venv.
- **A probe that times out is no longer reported as a missing dependency.** It says the import gave no answer
  within the timeout, which a first import on a cold machine can take, where it used to say "divergence deps
  unavailable … /kg-diverge degraded until provisioned".
- **`bootstrap.py --background` reconciles only when `--reconcile` is passed with it.** The SessionStart hook
  passes it, so the once-per-session sweep (§1.8) is unchanged. The launcher's builds do not, so a cold start
  does not sweep twice.
- **A worker that finds the build already done says so** ("Another setup just finished — engine ready."). That
  is how the second worker of a cold start usually leaves, and it used to print nothing, so its stanza in
  `provision.log` read like a worker that had died.

### Not changed

- **A first install with an empty uv cache can still outlast the first session's window.** Downloading the
  dependencies is network-bound. What changes is what the user gets: a message saying what is happening and
  what to do, a build that keeps going, and a reconnect that works, instead of a timeout and a wedged venv.
- **An install left half-built by 0.4.2 heals itself.** The next build reclaims the dead holder's lock (pid
  probe) and reuses or rebuilds the venv through the existing owner-sentinel path. Nothing to clean by hand.

### Tests

- `tests/test_fix_cold_start.py` (17 tests) runs the shipped launcher against a fake plugin root, a recording
  `bootstrap.py` and a recording engine. A cold launch asks for exactly one background build, without
  `--reconcile`, and never builds in its own process. It waits for the window and no longer, starts no engine on
  an unready venv, and exits 1 with the message on stderr and a line in `server.log`. A build that lands inside
  the window starts the engine in the same session, a warm venv starts no build, and a startup crash forces a
  background rebuild and exits when it does not land in time. On a fake clock, the window follows
  `MCP_TIMEOUT` and the wait never sleeps past its deadline. On the bootstrap side: the worker's creation flags,
  `--reconcile` forwarding, the hook as the caller that asks for the sweep, two concurrent appenders and their
  children keeping every line, the probes running after the seal, an interrupted probe keeping the venv, the
  timeout wording, and the waiter's log line. One test runs only on Windows and repeats the console
  measurement; its body, run on the reporting machine, passes with the shipped flags and fails with
  `DETACHED_PROCESS`. Verified as real pins: 15 of the 16 that run on Linux **fail** with the fix reverted; the
  16th pins the warm path, which must not change. 1336 → 1352 passed, 2 → 3 skipped.

## 0.4.2 — 2026-11-06

Single-bug patch release. With the plugin enabled, **every** Claude Code session left Burgess files in the
folder it opened — an empty `canon/`, `.kg-reconcile-state.json`, `.kg-ground-audit.jsonl.ckpt` and, in a git
repo, five lines in `.git/info/exclude` — even when nothing in the session used Burgess, and the two files
were rewritten every session. Found on a Windows install with leftovers in twelve folders, a home directory
and an Obsidian vault among them; the vault's auto-commit pushed the checkpoint to its remote, because on that
version (0.2.5) the exclude did not yet cover the `.ckpt` sidecar (fixed in 0.3.1).

Two automatic triggers, and the first one defeated the guard of the second. No change to the MCP tool
surface, to what grounding decides, or to the per-session full sweep in any folder that holds a canon.

### Fixed

- **The MCP server laid out a vault in whatever folder a session opened.** Claude Code starts every enabled
  plugin's MCP server at session start, `.mcp.json` passes `KG_PROJECT_DIR=${CLAUDE_PROJECT_DIR}`, and
  `main()` builds the engine before the first request. `KGEngine.__init__` constructed `Canon(project_dir)`
  with its default `ensure_layout=True`, which creates `canon/` and appends the runtime patterns to
  `.git/info/exclude`, so both appeared before any tool was called. The engine's `Canon` is now lazy, as the
  precontext hook's already was (F37): building the engine and every read leave the folder untouched, and the
  first write lays the vault out. `Canon.acquire_lock`, which every canon writer reaches (`write_one`,
  `write_nodes`, the server's `_try_writer_lease`), calls the new public `Canon.ensure_layout()` before the
  lease file exists, so the lease and every runtime file after it are already git-excluded when they first
  appear. `try_acquire_lock` deliberately does not: its other caller is the lazy projector, on the read path,
  where a query must never turn a folder into a vault.
- **…and that empty `canon/` switched the per-session reconcile on everywhere.** The SessionStart hook
  (`provision.mjs` → `bootstrap.py --background` → a detached `--reconcile` worker → `maybe_reconcile`) ran
  the sweep wherever `canon/` was a directory, which the first defect made true in every folder from the first
  session on. `Reconciler.scan()` then wrote the state file and the checkpoint unconditionally. The guard now
  asks whether the folder holds a project, meaning at least one canon note or a non-empty audit ledger
  (`bootstrap._holds_project`), and the sweep's `Canon` is lazy too. The full sweep itself is unchanged wherever
  there is a canon: it is what defeats mtime-spoofed forged verdicts (§1.8), so every project still gets it
  every session, state and checkpoint included.
- **The sweep wrote even with nothing to reconcile.** Defense in depth for anything that reaches `scan()` past
  a guard: with no note, no audit record and no baseline, spend ledger or file cache (not even one recovered
  from the checkpoint), it now returns without touching the disk. That is safe for §1.8 because an empty state
  reads back exactly like a missing one (`_load_state`'s fail-open default *is* the empty form), so skipping
  the write can never strand a stale baseline. A non-empty baseline (every note deleted since the last sweep)
  still takes the full sweep and is pruned and persisted (reconciler-1). The early return also skips the
  sweep's housekeeping, which deletes `.tmp-*` files older than an hour at the folder root. In a Burgess vault
  those are its own crash leftovers; in a home directory or an unrelated repo they are somebody else's, and
  until now the sweep ran there too.

### Changed

- **A fresh clone gets its exclude patterns from the first sweep or write, not from server startup.**
  `.git/info/exclude` is per-clone and never cloned. The eager server used to write it at startup; now the
  first session's reconcile writes it (the sweep lays the vault out before it persists its state), or the first
  write does. Either way it lands before the first runtime file, which is the property that matters.

### Not changed

- **Existing leftovers are left alone, never deleted.** An empty `canon/` counts as no project, so neither the
  hook nor the sweep writes to a folder that only carries the leftovers of an older version. To clean one by
  hand, in a folder that never held notes: remove the empty `canon/`, `.kg-reconcile-state.json`,
  `.kg-ground-audit.jsonl.ckpt` (only when no `.kg-ground-audit.jsonl` sits beside it) and the five Burgess
  lines in `.git/info/exclude`.
- **A bare dev launch without `KG_DATA` still puts the data dir at `<project>/.kg-data`**, where the Node
  supervisor and the server log both write before the engine exists. The installed plugin always sets
  `KG_DATA` to the plugin's data directory, so this never happens in a user's folder.

### Tests

- `tests/test_fix_session_start.py` pins the defect end to end: building the engine like the server (with the
  data dir outside the project) writes nothing and neither creates nor modifies `.git/info/exclude`; reads lay
  nothing out; `maybe_reconcile` over an empty `canon/` launches no sweep and writes nothing, and leaves old
  leftovers byte- and mtime-identical (a user's aged `.tmp-*` included); a real canon is still swept, state and
  checkpoint included; the first `kg_write` creates `canon/` and the excludes, and the excludes land before the
  lease file; a fresh clone gets them before the sweep writes its state; deleting every note still prunes the
  baseline; and `bootstrap`'s mirrored names and note rule agree with `canon`'s. Each hook test runs the real
  sweep in a subprocess and requires it to exit clean, so a crashed sweep can never pass for an empty one.
  Verified as real pins: 22 of the 26 **fail** with the fix reverted; the other four pin what must not
  change. 1310 → 1336 passed, 2 skipped.
- Three existing tests adjusted. `test_valid_json_non_dict_state_does_not_crash_scan` (F19) now seeds a note,
  as its null-sub-key sibling already did, because an empty vault no longer rewrites a corrupt state; that
  case has its own pin. `test_fate_sync_skips_a_malformed_note_instead_of_failing` lays the vault out before
  planting its malformed note by hand. The F37 docstrings describe the new lazy write path.

## 0.4.1 — 2026-08-01

Single-bug patch release, and the bug is one the test suite had already been reporting for a while in a form
nobody could act on: an intermittent `windows-latest` failure that passed on rerun. It was never the test.

### Fixed

- **A provision lock could outlive the process that owned it, on Windows.** Found as a CI flake —
  `test_concurrent_provisioners_run_one_build_and_none_starve` failing on `windows-latest` with "the provision
  lock outlived the wave", then passing on a rerun of the identical commit. It was not a flaky test.
  `dirlock.release` moves the live lock **directory** aside with `os.replace` before removing it, and every
  waiting provisioner has a file inside that directory open: each poll runs `try_acquire` → `is_stealable` →
  `parse_info`, which **opens `lock/info`**. Python's `open()` does not grant `FILE_SHARE_DELETE`, so on
  Windows that rename raises `PermissionError` (ERROR_SHARING_VIOLATION) — which `release` read as "already
  gone/reclaimed", dropping its ownership token and returning with the lock dir still there. The one process
  that could clean it up had just forgotten it owned it. Not a wedge: the leaked lock names an exited pid, so
  the next acquirer's `pid_probe` reclaims it in milliseconds — unless the OS had recycled that pid, in which
  case the next session waits out `STALE_LOCK_SECS` (**30 minutes**) in the least recoverable part of the
  install.
- **…and the same rename was unguarded on three more paths.** `_steal`'s reclaim (a violation abandons the
  steal for the round, costing the waiter a whole `POLL_SECS`) and both restore paths. The restore inside
  `release` is the one that mattered most: its existing fallback **deletes** the directory it could not put
  back, and that directory belongs to a successor who may be live — so retrying the transient is what keeps a
  sharing violation from escalating into destroying someone else's lock.

The repo already had this discipline in two places and `dirlock` never received it: `atomicio._replace_with_retry`
and `canon._replace_lockfile`, whose docstring names the identical mechanism ("concurrent waiters may have it
open for read; on Windows that raises PermissionError … because Python's `open()` does not grant
`FILE_SHARE_DELETE`"). Same shape as 0.4.0's through-line — a rule single-homed and then extended, with a
consumer left behind. `dirlock` now has its own local `_replace_with_retry`, kept local rather than imported
because the module's defining constraint is being a stdlib-only leaf importable by a bare system Python before
any venv exists (it already keeps a deliberate parallel copy of `_win_pid_alive` for the same reason).

Two things the retry deliberately does **not** do. Its budget is **2 s**, shorter than the 5 s used by
`atomicio`/`canon`, because the cost of giving up differs: there a lost rename fails a *write* and rolls back a
whole build wave, here it leaks a lock that self-heals — and `release` runs from bootstrap's `finally` as the
session exits, so the budget is bought with exit latency. And it retries **`PermissionError` only**: a
genuinely lost race surfaces as `FileNotFoundError`, which must back off immediately rather than sleep out a
budget waiting for a directory that is already gone.

### Tests

- Four pins in `tests/test_bootstrap.py` inject the sharing violation directly, so the regression fails on
  **every** platform instead of occasionally on one CI leg — the failure mode that let this ship was a real
  bug presenting as an unreliable test. They cover the release leak, the bounded degradation when the
  violation never clears (`release` must still not raise at exit), the steal path, and the guarantee that a
  lost race is not slowed by the retry budget. Verified as real pins: all four **fail** with the fix reverted.
  1306 → 1310 passed, 2 skipped.

## 0.4.0 — 2026-07-31

First tag since **v0.3.1**, and it therefore also carries everything in 0.3.2 below — that version was
declared in the manifests and written up here, but never tagged or released.

One theme runs through the whole release: **code that was internally consistent and disagreed with something
else.** Every defect below passed the full suite straight through, because no single consumer was wrong on
its own terms — a candidate id was a primary key nothing treated as one, three writers guarded one invariant
with two locks, and a live-topology vocabulary got extended while two readers stayed on the older form. That
is why the fixes come with pins rather than just patches: the failure mode is silence, not a stack trace.

One agent-facing contract change comes with them (`parents` → `slate_ids` on the ingest response), which is
what makes this a minor rather than a patch. No change to the 27-tool MCP surface's shape, no change to what
grounding decides, and nothing here can touch a verdict — the import firewall (I3) still holds in both
directions.

Six of the **divergence-lane** fixes were first made in [Cambrian](https://github.com/sergiparpal/cambrian)
after the Stage-0 pin (`ddca026`) and are reimplemented here against Burgess's own state layout. The
convergence-spine fixes are Burgess's own. The donor pin is unchanged:
it is a permanent Stage-0 identity, not a sync point (see README → *Lineage*).

### Fixed

- **`obsolete` was still live topology on two read surfaces.** `model.NON_LIVE_STATE_VALUES` (the failure
  states *plus* the superseded `obsolete`) is the single live-topology vocabulary, and review-fix L14 / r11
  moved `projector._live_subgraph`, `generate._live_undirected` and `kg_context`'s answer lane onto it — but
  `DerivedReader.shortest_path` and the `kg_agenda` builder kept filtering on the narrower failure-only set.
  On one graph that meant `degree(a) = 0`, zero `kg_context` items, and `shortest_path(a, b) → ['a', 'b']`:
  a path presenting connectivity every other surface called dead. In `kg_agenda` the same gap made a node's
  detector depend on *which* non-live state its other edge held — `rejected`/`failed` fired
  `hypothesized-only`, while `obsolete` dropped the node from the agenda entirely, because `deg` (read from
  the nodes table, computed *without* the obsolete edge) and the local `live` set disagreed about that one
  edge. The edgeless-communities crossing test had it too: a cluster reachable only through a superseded
  edge was not flagged as disconnected. `kg_context`'s falsification counter deliberately **stays** on the
  failure set — it counts refutations, and `obsolete` is a lifecycle transition, not negative information
  (§1.7). That exception is pinned, so nobody "consistently" widens it.
- **One malformed canon note failed the whole read.** `_sync_materialized_fates` caught only
  `FileNotFoundError` around `canon.read_node`, so a note that was *malformed* rather than missing (broken
  frontmatter, a BOM, a CR-only file) escaped through `_tool_result` and turned an entire
  `kg_diverge_recall` / `kg_diverge_metrics` call into `{ok: false}` instead of skipping one ledger entry.
  Every other `read_node` call site already caught broadly per §1.2 — *one bad note must not crash every
  read* — and this was the last outlier.
- **The canon merge driver dropped a verdict without saying so.** `canonmerge.merge_nodes` suppressed the
  node-level demotion note when `merged.epistemic_state` was already `unverified` — but `merged` starts as a
  deepcopy of *ours*, so the suppressed case was precisely the one where *theirs* held the verdict being
  dropped. The resolution was always correct (no verdict was ever forged); the operator just never saw the
  conflict. The mirrored edge branch always reported it.
- **An atomic write would have preserved the wrong file's mode on a symlink destination.** `atomicio` copies
  the destination's permissions onto the temp file before `os.replace`, but was reading them with `stat()` —
  the *target's* mode. `os.replace` replaces the **directory entry** at `path`, so when `path` is a symlink
  the entry that survives is a regular file and the link is gone; copying the target's mode would apply an
  unrelated file's permissions to the one just written. Latent rather than observed — it is identical to
  `stat()` for the regular files every engine caller passes — but `bootstrap.py` shares this module, so
  `follow_symlinks=False` now makes the code say what the replace actually does.

- **A duplicate candidate id inside one generation was absorbed, not rejected.** An id keys every downstream
  store at once — the archive's `elite_id`, the candidate record store, both embedding stores, pins/discards,
  and the slate's `embedding_ref`. Two candidates sharing one id therefore *both* won a niche while only the
  last record survived in the store, so one niche silently ended up pointing at a different idea's text,
  coords and embedding, and the slate could render the same item twice. Dedup could never catch it: dedup
  compares text, not ids. `_parse_candidates` now names the offending ids and rejects the batch.
- **…and the cross-generation twin was worse.** A later cycle — or a later session, where a fresh agent
  restarts its `c-0001` counter — could resubmit an old id under new text and overwrite that id's record
  while the niche it was already elite of kept pointing at it. An *existing* archive entry then quietly
  acquired a different idea's content. `_guard_id_reuse` runs before any embedding (a rejected batch costs
  no model work) and inside the project lock (so the store it reads is the store the write will use).
  Resubmitting a candidate **verbatim** stays legal: identical text embeds to cosine 1.0 and dedup drops it
  as the no-op it is, so only a text change is a collision.
- **Pins and discards are one invariant and were guarded by two locks.** `add_pin` locked `pins.json` while
  `add_discard` and `remove_discard` locked `discards.json` — yet every one of them mutates *both* files
  (pinning drops the discard, discarding drops the pin, un-sealing edits a list a pin may be racing on). A
  concurrent pin and discard of the same id took different locks, interleaved their read-modify-writes, and
  could leave that id in both lists or in neither. "Latest action wins" stopped holding silently, and with it
  the mutual exclusivity the propose lane relies on. All three writers now share one `_preference_lock`.
- **`recall` / `metrics` / `parents` could observe a cycle mid-write.** `ingest` rewrites archive +
  candidates + both embedding stores + meta together under `project_lock`; those three commands read several
  of the same files and read them unlocked, so a new `archive.json` could be paired with an old
  `candidates.json` — an elite whose record is not there yet. `State.project_read_lock` snapshots them under
  the same lock, with the same best-effort semantics (on timeout it proceeds, so a reader is never blocked
  for long by a writer) and a deliberate no-op on a project dir that does not exist: a read-only command must
  not materialize state as a side effect.
- **The empty-generation response KeyErrored on the path its own docstring called safe.** `_empty_cycle`
  promises a consumer "never KeyErrors on an empty generation", but it set the `variety_eroding` boolean
  without the `variety_erosion` detail dict every normal cycle carries. The code was wrong, not the
  docstring: the dict is now emitted with the same key set, slopes `None` (an empty generation has no
  survivor novelty to measure) and the persisted streak reported unchanged.
- **A pin could outlive the idea it names and be bred from anyway.** `init-project` resets the geometry on an
  axes change but deliberately preserves preference memory, and `select_parents` always keeps pins — so a
  pinned id with no candidate record reached the parent list and was emitted with an empty `text`: a
  contentless stepping stone. Those ids now go to an optional `stale_pins` / `stale_pins_note` pair instead.
  The keys are *absent*, not empty, on the happy path — an optional key is a weaker promise to callers than a
  key that is sometimes an empty list.
- **The judge rubric quoted a threshold the engine does not hold.** It named a "~40% over-filtering budget",
  a number that appears nowhere in the code; the actual knob is `under_generation_ratio = 0.6`. Prose quoting
  a number the code does not hold is a slow-motion drift bug, so the rubric now names the guard.

### Changed

- **The `mcp<2` cap is documented as load-bearing, and pinned like it.** Verified rather than assumed: mcp
  2.0.0 **removed** `mcp.server.fastmcp` and the `FastMCP` class entirely (the server API moved to
  `mcp.server.mcpserver`), so a bump past `mcp>=1.2,<2` raises `ModuleNotFoundError` at startup and drops
  every `kg_*` tool for the session. Adopting 2.x needs a real port of the tool surface and
  `readiness_lifespan`, not a version edit. The existing coverage guarded that import behind
  `pytest.importorskip`, so it would have **skipped** on exactly the bump that breaks production — the
  "coverage vanishes with the suite still green" hazard the CI config already calls out for the Node
  launcher tests. `tests/test_review_r12.py` now asserts the import path hard.
- **Dependabot no longer proposes mcp majors it can never land.** It runs weekly on pip, so it would keep
  opening a 2.x PR that CI correctly fails and a human correctly closes — recurring noise that trains
  everyone to skim the one file where skimming is most expensive. `.github/dependabot.yml` ignores
  `version-update:semver-major` for `mcp` **only**, deliberately not the whole dependency: 1.x minor and
  patch releases, security fixes included, must keep flowing, since 1.x is the line the engine is pinned to
  until the port happens. The entry carries the reason and comes out *as part of* that port — an
  unexplained suppressed dependency is the same "rule extended, consumer left behind" shape as the defects
  above.
- **The divergence lane no longer reads as foreign code.** A mechanical PEP 585/604 typing sweep
  (`Dict`/`List`/`Tuple`/`Set` → builtins, `Optional[X]` → `X | None`, `Union[A, B]` → `A | B`,
  `Sequence`/`Callable` → `collections.abc`) retired the Python 3.9-era `typing` imports inherited from the
  Cambrian donor, which were the last visible seam between the two halves of the fusion. Annotation-only and
  safe by construction: every touched module already carries `from __future__ import annotations` and none
  evaluate annotations at runtime (checked, not assumed), and the rewrite ran through a tokenizer that masks
  every string and comment token first — the diff contains zero comment lines. `scripts/bump_version.py` and
  `projector.py`'s `Callable` came along as the last holdouts outside the lane. `Any`/`NamedTuple`/
  `TYPE_CHECKING` stay on `typing`: no builtin form, a runtime base class, and a runtime flag respectively.
- **The boundary's node-lane flood charge is written in the shape it is documented as mirroring** — the same
  form as the edge lane. Behavior identical.

- **The ingest response field `parents` is now `slate_ids`** (breaking, agent-facing JSON). Those ids are the
  slate items: they honour neither pins nor discards, so a caller that read the name literally and bred from
  them skipped both of the user's levers. The `parents` **command** is the only source of parents; its
  `{"parents": [...]}` return, `genealogy.parents` in candidate payloads, and argparse's `parents=` kwarg all
  mean different things and are untouched. The local variable holding the ids was already called `slate_ids`.
- **The version is declared in six places and now something asserts they agree.**
  `tests/test_version_consistency.py` cross-checks all five declaration sites (both `.claude-plugin`
  manifests, `kg_engine`, `kg_engine.divergence`, `pyproject.toml`) — `kg_engine.divergence.__version__` was
  outside every existing gate — and `tests/test_e2e_generative.py` no longer compares against a hardcoded
  literal, which had made the test itself a seventh site to remember on every bump.
  `scripts/bump_version.py` rewrites all five at once, refuses to bump from an inconsistent state, and is a
  dry run unless `--write`. It is not a release driver: Burgess publishes to no package index, and the
  annotated tag and GitHub release are still cut by hand, so only the version-site sweep was worth taking.
  (An earlier draft of this entry claimed Burgess "cuts no GitHub release" — wrong, and corrected here:
  every version from 0.2.4 to 0.3.1 has one. 0.3.2 is the release that was written up and never tagged,
  which is why this tag carries it.)

### Dependencies

- **Four floor raises inside the existing major caps**, all green across the 3.10–3.14 matrix: `pydantic`
  `>=2` → `>=2.13.4`, `scikit-learn` `>=1.4` → `>=1.7.2`, `model2vec` `>=0.3` → `>=0.8.2`, and
  `anthropic` `>=0.77` → `>=0.120.1` in the `backend` extra. No upper bound moved — the caps are the part
  that is load-bearing.
- **`mcp` stays capped at `<2` and Dependabot no longer asks.** See *Changed* above; the ignore is scoped to
  major updates only, so 1.x security patches keep flowing.
- **The dependency comment column was realigned to 33.** Dependabot preserves whatever padding it finds, so
  the four floor raises split the trailing-comment column three ways (28 / 31 / 33). Whitespace only,
  verified with an empty `git diff -w` and a `tomllib` comparison of the parsed requirements — it will drift
  again on the next bump, which is a two-minute fix and not a reason to adopt a formatter this repo has
  deliberately never had.

### Docs

- `docs/ARCHITECTURE.md` §3.2 states the live-topology vocabulary as a contract: what
  `NON_LIVE_STATE_VALUES` is, the five surfaces that must agree on it, and the one deliberate exception.
  §3.5 no longer calls the rank subgraph "non-failed" (it is the *live* subgraph — failures *and*
  `obsolete`), §9 records the version-consistency gate and the load-bearing mcp pin, and §9/§11 carry the
  I11 donor gate as it actually behaves since 0.3.2: **reachability** of each pinned Stage-0 commit from its
  donor's `HEAD`, not a frozen `HEAD` or a clean donor working tree. README, `MIGRATION.md` and the
  `docs/fusion/` record were corrected when Cambrian was republished; ARCHITECTURE was the surface left
  behind.
- `docs/fusion/DECISIONS.md` records the asymmetry as a decision, since it is the one a future reader will
  want to "fix": the widening is the consequence, the **falsification counter not following it** is the
  decision. Consistency of vocabulary is not consistency of meaning.
- `CLAUDE.md` carries the mcp cap and the five version sites, the two things an agent could plausibly break
  by being helpful.

### Tests

- `tests/test_review_r12.py` pins all of the above — the non-live vocabulary itself, `shortest_path`, both
  `kg_agenda` gaps, the falsification-counter exception, the malformed-note skip, the merge-driver note, and
  the mcp import path — each with its control. Confirmed to be real pins: with the fixes stashed, exactly
  the six expected cases fail while the controls and the `rejected`/`failed` parametrizations stay green.
  1287 → 1306 passed, 2 skipped.

## 0.3.2 — 2026-07-30

Concurrency and supply-chain release. The headline is the **canon lease's FIFO handoff**: a CI flake that
looked like slow IO turned out to be starvation, and the measurement that found it — an ~11 ms critical
section against a 3.29 s wave, i.e. 96% of the wall time asleep with the lease *free* — is why the first fix
was thrown away rather than kept. The rest is the security posture now shared across all six plugin
repositories, and the I11 donor gate corrected to enforce the invariant instead of a proxy for it. No change
to the 27-tool MCP surface and no change to graph semantics — grounding output is untouched.

### Fixed

- **The single-writer lease starved its own waiters.** Every contender polled the lease on its own capped
  exponential backoff, which cost two things at once: a handoff took up to `LOCK_RETRY_MAX` (0.5 s) no
  matter how brief the write, and *nothing ordered the contenders*, so a writer could lose race after race
  until its `LOCK_ACQUIRE_TIMEOUT` expired and it surfaced the by-design locked-vault error. That is how the
  ten-writer wave test flaked on CI — three writers burning the whole budget while seven drained past them.
  The blocking acquire now waits in a **FIFO ticket queue** under `.kg-session-lock.q/` where only the
  *front* waiter polls the lease, which is what lets that poll be short (prompt handoff) without a
  thundering herd; the same wave drains in ~0.2 s at the production budget. Tickets are pure ordering: one
  never grants the lease and never bypasses `acquire()`'s O_EXCL/reclaim CAS, so a lost or forged ticket
  costs a waiter its place in line and nothing else (**F16** single-writer safety is untouched). An
  uncontended write — nearly every write, since a build wave funnels through the one server process — keeps
  a fast path that never touches the queue, and `try_acquire_lock` stays strictly non-blocking and unqueued.
- **…and the queue then starved them worse on Windows.** POSIX `unlink` succeeds with the file still open;
  Windows raises `ERROR_SHARING_VIOLATION` — the same hazard `_replace_lockfile` already exists for — and
  the front waiter's ticket is the *most-read file in the queue*, because every waiter behind it opens it to
  check liveness. So the one dequeue most likely to fail was precisely the one that parks everybody, and
  since tickets carried the lease's 120 s TTL that ghost blocked the queue far past the 30 s budget. Four
  changes, each measured against a simulation that fails ticket unlinks at a set rate: tickets carry their
  own short `LOCK_QUEUE_TICKET_TTL`, so a leaked one expires in seconds; liveness probes are throttled to
  ~1/s with position otherwise taken from the directory listing (probing every poll is what aimed the read
  pressure at the front ticket); ticket reads are **fail-closed**, since reaping a live waiter would push it
  to the *back* of the queue, a starvation amplifier strictly worse than the unfairness the queue removes;
  and a ticket proved dead yields its place whether or not the unlink lands, plus a `LOCK_QUEUE_STALL_SECS`
  valve that abandons the queue for the unfair loop if position stops improving. Gating that skip on the
  unlink landing — the first attempt — made queue *liveness* depend on deletion succeeding, and lost 8 of 10
  writes where deletes fail outright. The structural rule this leaves behind: **keep liveness on the rename
  side of the line.** Both locks already make progress depend on an atomic rename, with every following
  delete only cleaning a sideline; the ticket queue briefly inverted that, making a file's continued
  *existence* the blocking signal.
- **`_atomic_write` temporaries were counted as queue waiters.** `mkstemp` inherits the target's suffix and
  lands in the same directory, so a naive `*.json` listing saw `.tmp-XXXX.json` as a waiter ahead of the
  whole queue (`.` sorts before every digit) and then reaped it — deleting another waiter's in-flight write
  and silently degrading it. `_ticket_names` now excludes the `.tmp-*` prefix the canon already reserves for
  exactly this.
- **The I11 donor gate enforced a proxy that had stopped being true.** It asserted "each donor is frozen
  exactly where Stage 0 left it", which held only while both donors stayed retired — Cambrian has since been
  republished and resumed development, so the gate began failing on every commit while the invariant it
  protects (the fusion never wrote to a donor) stayed perfectly intact. The sibling checkouts were also
  renamed to lowercase, so the pinned relative paths stopped resolving at all. `check_donors_clean.py` now
  asserts that each pinned Stage-0 commit **still exists and is reachable from the donor's `HEAD`**, which
  keeps exactly what the invariant is for: the copied-from tree stays recoverable with `git show <sha>`, so
  every `ATTRIBUTION.md` claim remains checkable. An *unreachable* pin is still a hard failure — that is
  where provenance is genuinely lost. Donor working-tree cleanliness and an unmoved `HEAD` are deliberately
  no longer asserted; a live repository has neither, and neither says anything about what the fusion did.
- **A test regex could backtrack exponentially** (CodeQL `py/redos`, high). In `_registered_mcp_tools`'s
  `@mcp.tool()` scrape, `\s` also matches `\n`, so `\s*\n\s*` could split a run of newlines many equivalent
  ways, and nesting that in `(?:...)*` multiplied them — measured at 83 ms for 20 repetitions of the
  pathological input, quadrupling every two (~85 s extrapolated at 30). Rewritten with `[ \t]` for
  horizontal whitespace and every line break written explicitly: flat at ~0.02 ms. Both patterns scrape the
  identical set of 27 tools, verified by set comparison before the change. The exposure was never real — the
  input is this repo's own `server.py`, not attacker-controlled — but the pattern was genuinely vulnerable,
  so bounding it beats dismissing the alert.

### Changed

- **CI declares its own security posture.** `permissions: contents: read`, so the read-only guarantee lives
  in the file and survives a change to the repository-level setting; `concurrency` with `cancel-in-progress`,
  so a superseded push stops burning minutes; and `timeout-minutes` on every job, because without one a hung
  job holds a runner for the six-hour default. A `ci-complete` aggregating job gives the branch ruleset one
  stable name to require — naming the matrix legs would mean that dropping a Python version leaves an
  unsatisfiable required check blocking every merge. **Any new job that must gate merges has to join its
  `needs:` list.**
- **GitHub Actions are pinned to full commit SHAs**, never tags: a major tag such as `@v5` is mutable by
  whoever controls the action's repository, and the workflow would pick up the repoint on its next run with
  no diff here to show for it. Dependabot is enabled (weekly, five open PRs per ecosystem) and has since
  proposed `checkout` v7.0.1, `setup-python` v7.0.0 and `setup-node` v7.0.0, all merged.
- **`anthropic` is capped below its next major** (`>=0.77,<1`) — it was the only dependency left uncapped, so
  a fresh venv resolving from these constraints could pull a 1.0 that nothing here has been tested against.
  `leidenalg` moves to `>=0.12.0,<1`.
- `SECURITY.md` added, pointing at private advisory reporting and scoped to the MCP server, source-document
  ingestion, the provisioner and local state.
- README refocused on the current plugin workflow; the large fossils image dropped from the repo.

### Documented

- **Two new decision records** in `docs/fusion/DECISIONS.md`. The lease queue records the measured bug, the
  line the design must not cross (a ticket orders waiters but never authorizes one — the same shape of rule
  as I5's advisory ceiling), and the fact that the **first diagnosis was wrong**: the flake was read as
  slow-IO fsyncs and treated by raising the test's budget, a reading that does not survive instrumentation
  and is exactly the plausible wrong answer a future reader reaches for again.
- **The provision lock stays unordered, and that is now a checked claim.** The queue's sibling question was
  whether `dirlock` needed the same treatment, and the claim that it "has the same unfair-backoff shape" was
  wrong — it has no acquire loop at all, and the waiting lives in bootstrap's `_wait_for_lock` on a *fixed*
  2 s poll. The deeper reason the queue does not belong there: a canon waiter needs a **turn** (every writer
  must eventually write, so losing races exhausts its budget and fails the write, which is exactly how the
  flake presented), while a provisioning waiter needs an **outcome** — the venv being ready — and leaves on
  the `venv_current` check without ever taking the lock. Measured at 20 concurrent sessions: all 20 exit at
  2.02 s for a ~0 s build and 4.01 s for a 2 s build, one build, zero timeouts, with overhead independent of
  session count. The Windows failure above then settled it with evidence rather than structure: the queue's
  real cost was not its line count but acquiring a platform-specific failure class that needed a simulation
  harness and five CI samples to believe — a bad trade for the least recoverable part of the install.
- `CLAUDE.md` documents the branch-ruleset git workflow and the SHA-pinning rule, and its Donors section is
  corrected to the reachability gate. It previously described a rule that no longer exists, which would have
  told the next agent to expect a frozen donor `HEAD`.

### Tests

- `tests/test_fix_canon.py` pins the queue: arrival-order service, stale-ticket reaping, degradation when the
  queue is unavailable, leaked-ticket expiry on the ticket TTL, unreadable tickets respected rather than
  reaped, a dead-but-undeletable ticket yielding its place, the wedged-queue valve, `probe=False` opening no
  ticket, `.tmp-*` temporaries not counted as waiters, and an uncontended write never creating the queue at
  all. Each was checked to **fail** with only its own mechanism defeated; one was vacuous on the first
  attempt (a free lease let the writer take the fast path and skip the queue entirely) and was rewritten.
- `tests/test_bootstrap.py::test_concurrent_provisioners_run_one_build_and_none_starve` — N concurrent
  provisioners must produce exactly one build and leave no waiter sitting out its deadline. It drives real
  subprocesses rather than threads because `dirlock._OWNED_TOKENS` is module state, a sharing hazard that
  cannot exist across the separate processes this lock actually serializes. Confirmed non-vacuous: a lock
  that always grants runs 4 concurrent builds, and a build that never finishes leaves 3 waiters timed out.

## 0.3.1 — 2026-07-09

Correctness, robustness and performance sweep from an eleventh exhaustive review (**review-r11**). Two
HIGH findings, both §1.7 breaches reachable through ordinary tool use, and both with a working guard on
the sibling code path — which is what made them findable. No change to the 27-tool MCP surface. Pinned by
`tests/test_review_r11.py`, every test of which was mutation-verified to fail on the pre-fix tree.

### Fixed

- **HIGH — permanent negative memory could be laundered away.** `reconciler._restore_erased_negative`
  only fired when the current state was `unverified`, so a canon edit taking a `rejected`/`failed` edge
  *into* a groundable state (`rejected` → `grounded`) was detected as a forgery but reset to `unverified`
  rather than restored. The edge then dropped out of `failure_ids`, so the write boundary stopped
  quarantining re-proposals of the refuted claim — and since `unverified` became the new baseline, no
  later sweep could recover it. `_requarantine_state` now restores the failure baseline the forge
  overwrote. The two guards are the two halves of one rule: **an out-of-band edit may never be the thing
  that ends a falsification.**
- **HIGH — a grounded node's evidence was destroyed by a routine re-write.** A `Node` has no `span`
  field, so `_promote_hypothesis_node` restates its support in the node *body*. The edge lane quarantines
  a re-emit of a settled edge; the node lane had no such guard and simply overwrote the body, leaving
  `epistemic_state=grounded, provenance=span-present` with no span anywhere — the exact state the design
  exists to make unrepresentable. `canon._merge_into_existing` now refuses to let an incoming body blank a
  verdict-bearing node's evidence, mirroring the edge guard.
- **The divergence import firewall (I3) is now enforced in both directions, not just documented.** The
  existing test policed only "the verdict path may not import `divergence`". The converse rested on
  convention: a divergence module could `from ..canon import Canon` + `from ..model import EpistemicState`
  and stamp a verdict straight into a canon note, with the entire suite green (verified by mutation).
  `test_i3_divergence_cannot_reach_the_verdict_machinery` now polices the *capability* via an allowlist —
  divergence may import the stdlib, its numeric deps, its own siblings, and the two capability-free leaves
  `atomicio`/`envconfig`, nothing else in `kg_engine`. Without `model` there is no `EpistemicState` to
  assign; without `canon`/`boundary`/`server` there is nothing to write one to. Lazy imports count. This
  is what makes the verdict monopoly (I1) structurally true from the geometry side.
- **`kg_status` bypassed the §1.9 egress scrub.** Its `coverage.sections[].title` is a `##` heading read
  verbatim from the *unscrubbed* source, so a secret in a Markdown heading crossed the boundary intact —
  the one read tool not routed through `_scrub_egress`.
- **`kg_explain_path` could SIGKILL the engine.** Cost is quadratic in the caller-supplied `nodes` list
  (a BFS per pair over the grounded closure), which is unbounded: 400 nodes took ~10s, 1500 exceeded the
  300s `DEFAULT_HANDLER_TIMEOUT`, at which point the watchdog's `_hard_exit` kills the process. Capped at
  `pathing.MAX_EXPLAIN_NODES` (32), refused before any graph work.
- **A corrupt `consumed` value permanently disabled forge detection.** `_load_state` fails open on every
  other corruption class, but a non-int inside the spend ledger raised `TypeError` in `_drain_key_ledger`
  — before `_save_state` could heal the file, so every later sweep crashed too. Non-int values are now
  dropped on load (forgetting a *spend* over-quarantines; it can never miss a forgery).
- **`canonmerge` spuriously conflicted CRLF/BOM canon notes.** The edgeless/unparseable fast path handed
  raw text to `git merge-file`, where a Windows-saved note differs from its LF twin on every line. Both
  paths now normalize through the single-homed `model.normalize_note_text`.
- **The generators walked a different topology than the ranks they read.** `generate._live_undirected`
  excluded only the failure states while `projector._live_subgraph` also drops `obsolete` — while its own
  docstring claimed the two mirrored. Both now share `model.NON_LIVE_STATE_VALUES`.
- **`divergence._niche_slug` collapsed non-ASCII categorical values into one MAP-Elites niche.** Any value
  whose characters all fell outside `[a-z0-9]` slugged to the literal `none`, so on a non-Latin brief (the
  case the multilingual embedder exists to serve) two different ideas fought over one cell and
  one-elite-per-niche evicted the loser. Lossy slugs now carry a hash, as the sibling `state._path_slug`
  already did.
- **A hung provisioning subprocess wedged the venv permanently.** `bootstrap.run`, `_soft_probe` and
  `maybe_reconcile` had no timeout, while `_heartbeat_pulse` kept the provision lock fresh from another
  thread — so the lock never aged out, no later session could reclaim it, and the venv never built. All
  provisioning children are now bounded (`INSTALL_TIMEOUT_SECS` / `PROBE_TIMEOUT_SECS` /
  `RECONCILE_TIMEOUT_SECS`), and a timeout takes the ordinary interrupted-build cleanup path.
- `hooks/precontext.py:_clean` never received the `_dequote` fix its documented mirror `envconfig.clean`
  got, and `test_precontext_clean_mirrors_bootstrap` had no quoted rows — so it asserted an agreement that
  did not hold. Both fixed; the three implementations (engine, hook, and the `_engine_resolve.mjs` twin)
  are now verified in lock-step.
- The engine-written `.git/info/exclude` listed `.kg-ground-audit.jsonl` without a glob, leaving
  `groundaudit`'s `.ckpt` spend-ledger sidecar untracked — so `git add -A` committed per-machine runtime
  state into canon history.
- `Edge.__post_init__` did not sanitize a non-finite `confidence_score`, so a hand-edited
  `confidence_score: .nan` reached `json.dumps` and emitted a bare `NaN` literal, making `derived/graph.json`
  invalid JSON (RFC 8259) for strict external consumers.
- Three projector read helpers (`_schema_outdated`, `_read_meta`, `_read_prior_betweenness`) omitted
  `PRAGMA busy_timeout`, so a reader landing inside another session's exclusive schema-heal window
  degraded to a spurious full rebuild.
- The `edgeless-communities` agenda item chose its representative from an unordered `SELECT`, so a degree
  tie made a full rebuild and an incremental reproject of the byte-identical canon disagree.
- `export._bridge_set` omitted the `degree` tiebreak that `kg_context`'s bridge SQL uses, despite a comment
  claiming parity — a degree-differentiated tie straddling the top-N cutoff diverged between the two views.
- `lightrag_arm`'s `_load_prompts` sat outside the try, so a mistyped `--prompts` produced a traceback
  instead of the clean exit-3 the `kg-evaluator` subagent expects.
- `launch_server.mjs` had no `unhandledRejection`/`uncaughtException` handler; on Node ≥ 15 a stray
  rejection would silently take the supervisor — and the MCP server — down with nothing in `server.log`.
- Four test doubles for `_atomic_write` had a fixed `(path, text)` signature and would have raised
  `TypeError` where the test intended `OSError` — passing for the wrong reason.

### Changed

- **`kg_operate`'s discovery mechanisms now claim the authorship they actually have.** The boundary has
  always preserved `authored_by=deterministic` on the hypothesized lane "for a genuine discovery
  mechanism", but no mechanism ever set it, so every engine-derived item was recorded as `agent` and the
  axis carried less information than it promised. Structural edges are now `deterministic`; a node whose
  `label`/`body` came from the caller stays `agent`.
- CI now covers **both edges** of the supported Python range (3.10, 3.12, 3.13, 3.14). `requires-python`
  has no upper bound and this project's field crash reports have come from interpreters newer than
  anything CI tested.

### Performance

Measured on a synthetic canon; no behavioural change (the `/kg-generate` slate is byte-identical).

- **`kg_generate("all")` on an 800-node graph: 5.7s → 1.6s.** `_is_failure` built two `edge_id`s — six
  `slug()` calls — for every candidate pair in an O(n²) loop, even against an empty failure set (the common
  case before any adversarial grounding). It now short-circuits, and `slug()` — the engine's hottest pure
  function — is `lru_cache`d (2.2M hits at a 100% hit rate on that run).
- **Idempotent canon re-writes parse each note once, not twice.** `_merge_into_existing` already held the
  parsed on-disk node; it now returns its content hash instead of making `_write_batch` re-read and
  re-parse the same file for the no-op guard.
- **Batch canon writes fsync the canon directory once, not once per note** (802 fsyncs → 1 on a 400-node
  batch). Per-file content durability is unchanged; only the redundant directory-entry fsync is hoisted.

### Docs

- **`docs/COMMANDS.md`** — new complete command manual: every argument of all nine slash commands, what
  each option value means, and a worked example per case. Linked from the README's command table, which
  stays the summary.
- **README `Configuration` section** — the four install-time settings (`source_path`, `sensitivity`,
  `metrics_mode`, `extract_wave_size`) documented with their values, defaults, and what each controls,
  plus how `source_path` resolves a file, a directory, or a glob.
- **Decision Rule D5 (upstream drift) is retired.** Both donor repositories have been unpublished, so the
  rule's premise — an upstream that can gain commits — no longer holds, and its one open clause (a
  deferred re-sync) is foreclosed rather than exercised. The ID is kept and struck through at the
  definition site so its citations still resolve. Donor *integrity* is untouched: that was always **I11**,
  which still gates every commit. Dead donor-repo links removed from the README, `MIGRATION.md`,
  `ATTRIBUTION.md`, `BASELINE.md`, `FUSION_PLAN.md` and `scripts/donor_pins.json`; the surviving D5
  citations in `BASELINE.md` and `PLAN_STATE.md` now carry the retirement note.
- Closed the v0.3.0 reference/user-facing doc gap: the tempered-divergence `reach` dial and the key-free
  second construction reached `TUTORIAL.md`, the README cheat sheet, and the subagent-facing
  `references/{contract,tools,pack-schema,axis_inference}.md`, which the feature commits had skipped.
- `kg_explain_path`'s 32-concept cap now also appears where a *caller* meets it — the `/kg-query` command
  body and the command manual — alongside the existing notes in `references/tools.md` and
  `ARCHITECTURE.md`. `references/contract.md` is the write contract and correctly stays silent on it.
- **The review-r11 engine changes reached the prose.** `ARCHITECTURE.md` still described a forged verdict
  as reset to `unverified`; it is now restored to the failure baseline the forge overwrote (`unverified`
  only when the item held no prior verdict). Its write-path section never stated the node-body durability
  rule — that a verdict-bearing node keeps the body carrying its `grounding span:` across a re-write —
  which `references/contract.md` documents.
- **Names corrected where a doc invented one.** `kg_operate` was written as a slash command
  (`/kg-operate`) in `ARCHITECTURE.md` and this changelog; there is no such command — it is a tool, called
  by `/kg-generate`. Two `server.py` comments called the divergence surface "six tools" (seven). The
  `kg_generate` tool description and the `Candidate` docstring both omitted `periphery`, a mechanism
  `_resolve_mechanisms` accepts directly, so a caller could not discover it. `references/tools.md`'s
  quick-map row for `kg_generate` had lost its `dpp=` parameter (the authoritative §1.13 entry kept it),
  and its cap-refusal example omitted the `edges`/`grounded_only` keys the tool really returns.
- `/kg-experiment`'s own `description` advertised four arms; its body runs five (it omitted
  `graph+generate+dpp`). The README's provisioning note claimed a Python floor of 3.11, where
  `requires-python` and CI both say **3.10**. `TUTORIAL.md`'s cheat-sheet dropped `/kg-diverge`'s
  `domain-template` dial and `/kg-perturb`'s `graph.json` form, and now points at the command manual for
  the optional arguments it deliberately leaves out.

## 0.3.0 — 2026-07-08

Minor release. Feature-led: **tempered divergence** for `/kg-diverge` (a reach dial, a feasibility
coverage axis, and a coherence gate) and a **key-free, in-session second construction** for
`/kg-perturb`. Plus a correctness/robustness sweep from a second exhaustive review (review-r10) and an
honesty fix to the `graph.html` layout. No change to the 27-tool MCP surface.

### Added

- **Tempered divergence for `/kg-diverge` — a reach dial, a feasibility coverage axis, and a coherence
  gate.** The briefs skewed extravagant, sometimes absurd or cryptic; three distinct leaks, three
  language-layer fixes (no engine change — the engine still only measures dispersion, I5). A **reach
  dial** (`conservative|balanced|wild`, default `balanced`) caps divergence in *degree* (boldness band,
  operator mix, feasibility lean) but never in *kind* — the mechanism axis always spreads maximally, so
  every slate stays genuinely varied. A **feasibility coverage axis** in MAP-Elites keeps one elite per
  feasibility bin, so a bold idea can't evict a buildable one (a coverage guarantee, not a promise about
  the final six); it is now a default on **all three axis paths** — the omit-axes default (`pack.yaml`),
  the `generic.yaml` default, and the inferred-axes recipe (`axis_inference.md`), with the honest caveat
  to skip it where "buildable" is meaningless (names, taglines). A **coherence gate** in the judge rubric
  adds a one-line "why does the mechanism actually work?" test that separates bold-but-valid (keep) from
  incoherent (kill), and killing a broken idea no longer counts against the over-filtering budget. Plus a
  **de-obscure step**: each idea carries a plain "how it works in practice" clause + one concrete example,
  so bold ideas read clear, not cryptic.

- **`/kg-perturb` now builds its second construction key-free, in-session.** The exo "attack coverage"
  move needs a *second graph construction* to cross-generate against, and the only builder was the
  headless backend (`python -m kg_engine.backend extract`) — which requires the `anthropic` SDK **and**
  `ANTHROPIC_API_KEY`, so `/kg-perturb` was the one command that could not run in a stock install (it
  silently degraded to an internal `regroup`). The write path now accepts an optional
  `construction` name (`kg_write`/`kg_propose`) that routes the SAME span-verified boundary to a
  separately-named alternate canon under `<project>/.kg/constructions/<slug>/` (mirroring the
  `.kg/diverge/<brief>/` per-name store rule), so a `kg-extractor` subagent builds the second
  construction with **no API key** — the session does the language work, the engine only validates +
  stores (§2.2). `kg_generate` gains `second_construction=<name>`, which projects that alternate canon
  in-session and cross-generates; the pre-built `second_graph` path stays as the escape hatch. The
  primary-canon default path (`construction=None`) is byte-for-byte unchanged, and the headless backend
  is kept for out-of-session / CI builds. The old, non-functional "in-session alternative" note in the
  command (point `/kg-build` at a second `KG_PROJECT_DIR` — impossible, the running canon is fixed at
  startup) is replaced with the real flow. Pinned in `tests/test_perturb_second_construction.py`.

### Fixed

- **Correctness + robustness sweep from a second exhaustive review (review-r10).** 29 findings across the
  engine and language layer, each pinned (`tests/test_review_r10.py`, key ones mutation-verified). Highlights:
  - **High — a second construction no longer commits into the user's git history.** The `/kg-perturb`
    construction sub-engine is rooted under the ephemeral `.kg/`, but `git rev-parse` walks *up* to the
    parent repo, so `_commit_batch` was `git add`/`commit`-ing `.kg/constructions/<slug>/canon/*.md` into
    the user's tracked history on any repo without `.kg/` gitignored. Construction sub-engines now build
    with commits disabled (`Canon(git_enabled=False)`); the store is also **wiped fresh** on the first
    materialization each session (and rebuilt when re-pointed at a different second source), making the
    "session-ephemeral" contract real instead of silently merging a stale prior build.
  - **Reconciler — an out-of-band demote of a `failed`/`rejected` edge to `unverified` no longer erases
    §1.7 negative memory.** The verdict monopoly policed forged verdicts written *in*; it now also
    **restores** a negative verdict edited *out* to `unverified` (no tool path produces `unverified`, and
    the merge precedence makes failure states sticky, so the transition is anomalous).
  - **Windows lease safety — canon's `_win_pid_alive` no longer over-reclaims a live lease.** It had
    drifted from its hardened dirlock twin to a fail-*unsafe* form that read any transient `OpenProcess`
    error as "process dead"; realigned to fail-safe (dead only on `ERROR_INVALID_PARAMETER`), plus the
    matching host-less `_pid_probe` guard.
  - **Section splitter is fenced-code aware** — a `## ` line inside a ` ``` ` block is no longer parsed as
    a heading (was corrupting the extraction unit + per-section IDF for any source with such a fence).
  - **Projection durability + determinism** — the schema-heal now invalidates `meta` in the same
    transaction as the table DROP/CREATE, so a crash in the repopulation window leaves `is_stale()` True
    instead of serving a committed-empty "fresh" index; and `graph.json` node/link order is now a stable
    sort of content keys, so incremental rowid churn can't make a byte-identical canon emit a
    differently-ordered graph.
  - **§1.7 consistency** — `shortest_path` and `_live_subgraph` now both exclude `failed`/`rejected` (and
    `_live_subgraph` also `obsolete`), so a refuted/superseded edge can neither carry a live path nor
    confer centrality while being invisible as an answer.
  - Plus: egress-scrub the `divergence.dpp` advisory failure note (a HuggingFace cache path could leak);
    a MISSING continuous descriptor value bins to the neutral **middle**, not the far-fetched extreme, so
    the new `feasibility` coverage guarantee holds when a descriptor omits it; the node flood lane gets its
    own higher floor so a small source no longer silently caps the canon at 64 nodes; `query_graph` floats
    bare materialized pins to the front of the grounding queue; `source=` without `construction=` is
    refused rather than dropped; the `kg-grounder` is granted `kg_write` so the Stage 0b span-relocation
    remedy is executable; the `/kg-ground` stop-gate consults unverified **nodes**, not just the edges-only
    count; and several smaller CLI / cross-platform / resource-cleanup hardenings.

- **`graph.html` no longer lets falsified edges fake a connected graph.** `failed`/`rejected` edges are
  still **drawn** (§1.7 — negative memory is never pruned), but they no longer exert any force in the
  force-directed layout, so a refuted relation can no longer spring its two endpoints together and give
  the false impression that the graph is more connected than its *valid* edges make it. This brings the
  one remaining geometric surface into line with `projector._live_subgraph`, which already excludes the
  identical edges from every centrality rank (degree / betweenness / community / bridge) — node **size**
  was therefore already honest and is unchanged. A new legend **checkbox** (default on) can hide the red
  edges entirely for a valid-only view. Pinned in `tests/test_export.py`
  (`test_failed_edges_exert_no_layout_force`, `test_failed_edge_toggle_hides_from_draw_only`).

## 0.2.6 — 2026-07-07

Patch release. A broad correctness/robustness sweep from an exhaustive codebase review — two
higher-severity fixes plus a batch of edge-case hardening. No API or tool-surface change (the
27-tool surface is unchanged); every change is a bug fix with a pinned regression test
(`tests/test_review_r9.py`). Suite: 1160 passed, 2 skipped.

### Fixed

- **The canon git merge driver silently destroyed legitimate, locally-audited verdicts.** Its
  edge/node `epistemic_state` resolution demoted to `unverified` on ANY disagreement, base-unaware —
  so a routine same-note merge in which only one side carried an audited `grounded`/`failed` verdict
  (the other unchanged from the merge base) erased it, including never-pruned §1.7 failure memory. It
  is now a base-aware 3-way like the scalar fields beside it: a one-sided verdict is kept, and only a
  genuine two-sided conflict demotes. Forge-safety is unchanged — a verdict with no local audit record
  is still re-quarantined by the reconciler's full sweep.

- **Provisioning could delete a user-owned venv.** The venv-reclaim branch treated "a stranded owner
  sentinel beside a populated, markerless dir" as proof of ownership and `rmtree`'d it — so a token
  left behind past its husk (a hard kill mid-cleanup, or a `rm -rf .venv` followed by the documented
  `uv sync`) could delete a brand-new working venv. Reclaim now refuses any dir whose interpreter
  imports the core deps: a functional venv is never our incomplete husk (the never-delete-a-user-venv
  invariant).

- **Egress path-leak holes (§1.9).** Absolute filesystem paths could cross the boundary back to the
  session: the path-redaction regex stopped at the first space (leaking the tail of
  `C:\Users\John Smith\…` and `/home/john doe/…`), and the projection-degraded reason and a
  `kg_generate` note were not scrubbed at all. All three are closed.

- **Windows line endings corrupted canon notes.** A hand-edited note saved CRLF injected stray `\r`
  into stored bodies (and defeated the idempotent-no-op content hash, churning git); a CR-only note
  vanished from every read entirely. Line endings are now normalized at the single parse chokepoint.

- **A source-only edit never refreshed the derived advisories.** The staleness gate was canon-only, so
  editing the source document while the canon stayed byte-identical never reprojected — freezing the R3
  stale-verdict / re-examinable advisories and specificity ranks in their own edit-then-query workflow.
  A cheap source signature now triggers the reproject.

- **Edge-case hardening batch:** the DPP ideation slate no longer duplicates a candidate on a
  non-finite score; the ideation harness tolerates malformed (non-string) inputs instead of crashing;
  the `kg_context` query tokenizer is Unicode-aware (non-Latin queries keep multi-word matching); the
  cross-process venv lock closes an info-less-window steal race, never `rmtree`s a re-validated live
  holder, and fails cleanly on a read-only filesystem; the Windows PID-liveness probe fails safe; the
  SessionStart hook and the launcher resolve a relative `KG_ENGINE_VENV` identically; the supervisor's
  self-heal is bounded so it can't block session teardown; and several defensive guards land
  (absorption divide-by-zero, corrupt-ledger / corrupt-owner-note tolerance, a clear scikit-learn
  import error, incremental cross-owner edge agreement, a warm baseline cache that detects concurrent
  foreign writers, and consistent `n_edges` reporting).

## 0.2.5 — 2026-07-07

Patch release. One provisioning fix from a crash report; no API or tool-surface change
(the 27-tool surface is unchanged).

### Fixed

- **An interrupted plugin auto-upgrade could STILL wedge the engine venv, even with the
  0.2.4 self-heal.** 0.2.4 stamps an ownership sentinel (`.burgess-venv-owner`) before any
  mutation so an interrupted build is reclaimed rather than refused — but it kept that
  sentinel **inside** the venv dir, and the failure/interrupt cleanup does
  `rmtree(venv_dir)` (and an in-place `uv`/`pip` upgrade can recreate the venv wholesale).
  If that wipe was itself interrupted mid-flight it destroyed the sentinel while leaving a
  populated, markerless husk behind — exactly the state the sentinel exists to make
  reclaimable — so the foreign-venv guard refused it forever and the MCP server crash-looped
  on the missing transitive dep (e.g. `anyio`, `ModuleNotFoundError`). **The reclaim token
  was stored in the one directory the crash-cleanup wipes** (crash-report v0.2.4 "anyio
  wedge", hole B). Fixed by moving the ownership sentinel to a **sibling** of the venv
  (`<venv>.burgess-venv-owner`, beside the lock), so a wipe/recreate of the venv dir can no
  longer destroy it; the next provision then lands in the existing reclaim branch and
  rebuilds clean. The sibling token is now **cleared on a verified success or a clean
  failure** (and kept only while an interrupted build's husk is still present), so a healthy
  venv — or a user venv later placed at that path — is never mistaken for reclaimable and the
  never-delete-a-user-venv guard is preserved (`bootstrap.do_install`,
  `_owner_sentinel` / `_clear_owner_sentinel`).

## 0.2.4 — 2026-07-07

Patch release. One provisioning fix from a crash report; no API or tool-surface change
(the 27-tool surface is unchanged).

### Fixed

- **An interrupted plugin auto-upgrade wedged the engine venv, crash-looping the MCP
  server.** When a plugin update changes dependencies the install stamp goes stale, so
  `bootstrap.do_install` upgrades the existing venv **in place** — `uv sync` uninstalls the
  old wheels before reinstalling the new ones. A hard kill during that swap (the plugin's
  process tree being torn down mid-upgrade) could leave the venv missing a transitive
  dependency (e.g. `anyio`, pulled in by `mcp`), so the server died on `ModuleNotFoundError`
  at startup and relaunched until it hit the crash-loop cap — every `kg_*` tool absent for
  the session. The 0.2.3 self-heal sentinel (`.burgess-venv-owner`, FALLO 1) that lets an
  interrupted build be reclaimed was only stamped on the **fresh-build** path, so an
  interrupted **in-place upgrade** — which also strips the completion markers — left a
  populated, markerless, ownerless dir that the foreign-venv guard refused forever. Fixed by
  claiming the ownership sentinel **before any mutation on both paths** (fresh build and
  in-place upgrade), so an interrupted upgrade now lands in the existing reclaim branch and
  is rebuilt clean on the next provision instead of wedging (`bootstrap.do_install`).

## 0.2.3 — 2026-07-07

Patch release. Bug-fix batch from a Windows startup/provisioning report (no tool-surface
change — the 27-tool surface is unchanged; `kg_status()` gains one additive `source` field).

### Fixed

- **A hard-killed provision wedged the engine venv permanently (no MCP server until a
  human deleted `.venv`).** If the provisioner was force-killed after populating
  `$CLAUDE_PLUGIN_DATA/.venv` but before writing its completion markers
  (`engine-python.txt` / `install.stamp`), the leftover was a populated but unmarked venv.
  Every later start's foreign-venv guard then refused to provision into it — a permanent
  wedge, since the guard can't tell an interrupted build of ours from a user's own venv.
  Fixed by stamping an ownership sentinel (`.burgess-venv-owner`) **before** any bin/lib
  lands, so the next run recognises its own interrupted build and rebuilds clean, while a
  genuinely foreign dir (no sentinel, no marker) is still refused and never deleted
  (`bootstrap.do_install`). (FALLO 1.)
- **A crashed provisioner's lock blocked startup for up to 30 minutes on Windows.** The
  provision lock (and the canon session lease) could only reclaim a dead holder's lock by
  PID-liveness on POSIX; on Windows `os.kill(pid, 0)` is `CTRL_C_EVENT` (not an existence
  check), so the probe was skipped and a crashed holder was only reclaimed once its
  heartbeat aged past the 30-minute stale window. Added an `OpenProcess`-based Windows
  liveness probe (`dirlock._win_pid_alive`, mirrored in `canon._pid_probe`), so a dead
  holder on the same host is reclaimed in milliseconds on Windows too. (FALLO 2.)
- **`/kg-build` ignored a configured `source_path` and silently built the demo corpus.**
  Step 0 resolved the source from `CLAUDE_PLUGIN_OPTION_SOURCE_PATH` in the model's Bash
  shell, but the host injects userConfig options only into the MCP server process — that
  env var is empty in the tool shell — so a required, configured `source_path` was missed
  and the command fell back to `examples/source.md`. `kg_status()` now exposes the
  engine-resolved source (`source: {path, exists, files}`), and `/kg-build` reads the path
  from there and **fails loud** instead of building the demo by surprise. (FALLO 3.)
- **`/kg-build` collapsed a `### `-structured file into one section.** The section
  enumeration assumed level-2 `## ` headings; a file whose only `## ` is its title but
  whose content is `### ` subsections was extracted as a single whole-file section,
  weakening span-isolation. Step 0 now detects each file's dominant heading level (falls
  back to `### ` when the sole `## ` is a title) and warns when a file yields 0–1 level-2
  sections. (FALLO 4.)

## 0.2.2 — 2026-07-07

Patch release. Fixes a Windows/Py3.14 projection hang and adds nothing else — no
API or tool-surface changes (the 27-tool surface is unchanged).

### Fixed

- **`kg_context` (and any lazy-projecting read) could hang for HOURS on Windows/Py3.14
  instead of failing.** Two chained defects. (1) The projector imports the heavy native
  deps (`numpy` → OpenBLAS, `igraph`, `leidenalg`) **lazily**, deep inside
  `projector._leiden`, so on a populated canon the *first* read that projects triggered
  the very first `import numpy` **from inside an MCP handler** — i.e. on the event-loop
  thread while anyio worker threads were already alive. That late, cross-thread native
  load could deadlock the Windows loader lock and never return. (2) When the 300s handler
  watchdog then tripped, its `os._exit(71)` routed through `ExitProcess`, which needs that
  **same** loader lock to run DLL-detach teardown — so the force-exit deadlocked too, the
  process never died, the supervisor never relaunched, and 300s became ~4h of silent hang.
  Fixed at the root: the server now **pre-loads numpy/networkx/igraph/leidenalg once at
  startup on the main thread, before the watchdog and serve loop start**
  (`server._preload_native_deps`), so the projector's later lazy imports are pure
  `sys.modules` cache hits that take no loader lock — and the watchdog's force-exit is now
  a **teardown-free hard kill** (`server._hard_exit`: `TerminateProcess` on Windows,
  `SIGKILL` on POSIX) that can't be blocked by a wedged native import. Both stay
  best-effort/graceful (a missing native dep still degrades to the pure-Python
  label-propagation fallback). Pinned by the `#7b`/`#7c` cases in
  `tests/test_resilience.py`.

## 0.2.1 — 2026-07-06

Patch release. Fixes a `source_path` configuration bug and adds nothing else — no
API or tool-surface changes.

### Fixed

- **A quoted `source_path` silently resolved to nothing.** A source path the user
  wrapped in quotes reached the engine (`KG_SOURCE_PATH`) and the `/kg-build` bash
  (`CLAUDE_PLUGIN_OPTION_SOURCE_PATH`) with the literal surrounding quotes intact,
  so `Path('"C:\\dir\\file.md"')` pointed at a nonexistent quote-wrapped path and
  the engine degraded to an empty source with no error. (The doubled backslashes
  shown in the settings UI are only Claude Code's JSON rendering of the stored
  value — the substituted env value carries single backslashes; the quotes were
  the real breakage.) The canonical env-value cleaner (`envconfig._dequote`,
  applied in `clean()` — the single home the server, headless backend,
  `/kg-perturb`, and the PreToolUse hook all route through), its declared JS twin
  (`_engine_resolve.dequote`), and the `/kg-build` file-enumeration bash now peel
  matched surrounding quote pairs **repeatedly**, so even a double-wrapped
  `""path""` collapses to the bare path. Only symmetric pairs peel — an interior or
  mismatched quote stays part of the path. The `source_path` userConfig description
  now also asks for the bare path without quotes. Pinned by
  `tests/test_fix_source_path_quotes.py`.

## 0.2.0 — 2026-07-06

Feature + hardening release. Adds the **re-examinable-verdicts advisory** (a
read-only R3-mirror that flags `failed`/`rejected` items — nodes and span-less
items included — whose source set has since grown, so old negative memory may now
be supportable) with its divergence-side mirror and explicit un-seal lever. Also
lands the 2026-07-05 exhaustive review (review-r8, 23 findings), the
novel-`/kg-diverge`-pin grounding fix, and a test-import repair so the documented
`pytest tests/` command reproduces the reported suite count. No breaking API or
tool-surface changes; the 27-tool surface is unchanged (`kg_diverge_recall` gains
an optional `reexamine` parameter).

### Fixed

- **2026-07-05 exhaustive review (review-r8) — 23 findings across the engine, all
  landed with mutation-caught regression pins in `tests/test_review_r8.py`.**
  - **`kg_rename` silently dropped a grounding verdict** (high): an endpoint
    rewrite that collapsed two of a node's edges onto one canonical id persisted a
    duplicate id (no dedup, unlike `kg_merge`), and the downstream `{e.id: e}`
    collapse kept the wrong edge. It now coalesces collisions via `_merge_edge_pair`
    (negative-info-sticky, verdict-preserving) while keeping legitimate `new→new`
    self-loops.
  - **Re-proposing a grounded edge dropped its provenance metadata**: the
    hypothesized-lane dedup is correct (only `FAILURE_STATES` bind generation — a
    grounded edge is live structure, not a refutation), but `canon._merge_into_existing`
    preserved only state/span, blanking `source_file`/`confidence`/`confidence_score`/
    `authored_by`. It now carries all of the grounded edge's evidence.
  - **`node_content_hash` churn**: a body with a trailing `\n` (normal LLM output)
    hashed differently from its own disk round-trip, defeating canon's idempotent-
    no-op write guard so every re-run rewrote the note. The hash now folds the body
    the same way the disk round-trip does.
  - **`groundaudit` spurious `OrphanAuditError`**: an empty-records rollback against
    a not-yet-created audit log raised a false §1.8 durability breach (nothing was
    appended → no orphan). Compensation is now guarded on `records`.
  - **Re-examinable-verdicts term filter read body-less shells**: a source-only
    change projects via the incremental (shell) arm, so the filter saw no node
    body / edge notes and a body-only distinguishing term never re-surfaced a
    falsified item. It now re-reads the full note from canon for the small
    candidate set. The overlap tokenizer is also unicode-aware (was ASCII-only, so
    the whole advisory went silent on a non-Latin source), and a renamed
    identical-content source file is no longer mistaken for newly-added evidence.
  - **`kg_diverge_recall(reexamine=...)` un-sealed too much**: it revived ANY named
    cid — a genuine user discard, an unknown id, or a still-valid failure — and a
    bare-string argument iterated character-by-character. It now un-seals only the
    currently re-examinable set and reports only what was actually un-sealed;
    pre-feature `failed` ledger entries get a backfilled baseline so a later source
    change can surface them.
  - **Egress-scrub gaps**: the backend scrubbed only the section body, egressing the
    raw `## heading` (PII/secret) in the prompt; the optional `lightrag` arm shipped
    the raw source to OpenAI unscrubbed. Both now scrub before egress.
  - **Deterministic derived layer**: a cross-owner `edge_id` collision (hand-edited
    foreign-source edge duplicating a natural one) resolved by node iteration order,
    so full vs incremental projection disagreed; resolution is now deterministic
    (natural owner wins). A leading UTF-8 BOM no longer folds the first `##` section
    into the preamble, and a contended cold-start projection can no longer clobber a
    real `graph.json` with an empty placeholder (exclusive create).
  - **Smaller hardening**: `_payload_receipt` now includes `file_type` (a
    file_type-only change no longer replays as a no-op); `harness.absorption`
    tolerates a non-dict history and `_score_condition` no longer character-scores a
    bare-string condition value; `provision.mjs` no longer leaves an empty PATH
    element (CWD on the probe search path); `validate_plugin` anchors the
    `__version__` scan; `select_diverse(seed=)` is documented as a deterministic
    no-op; `kg_diverge_metrics` reports `mean_cosine_n` (the subsample size above the
    novelty cap); and the launcher's synchronous cold-start catch-up has a hard
    ceiling so a wedged install can't block session startup indefinitely.
- **The review-r8 backend-scrub pin made the suite red under the *documented*
  command.** `test_r8_7_backend_scrubs_section_title` used `from tests.test_backend
  import _FakeClient` — the only `from tests.` import in the whole suite. It resolves
  only when the repo root is on `sys.path`, which `python -m pytest` adds (cwd) but the
  console-script `uv run pytest tests/` that the README/CLAUDE.md document does **not**;
  pytest puts `tests/` on the path, not the repo root, so the run failed with
  `ModuleNotFoundError: No module named 'tests'`. It now imports the sibling module
  top-level (`from test_backend import _FakeClient`), matching every other test, so the
  documented command reproduces the documented `1101 passed, 2 skipped`.

### Added

- **Re-examinable-verdicts advisory (R3-mirror) for non-monotonic evidence.**
  Grounding verdicts are permanent negative memory and the grounder never
  revisits them; the only source-change reaction (the R3 stale-verdict advisory)
  fired one direction — a `grounded`/`failed` span-present edge whose span
  *disappeared*. A new **read-only** mirror flags the opposite case: a
  `failed`/`rejected` item — **nodes and span-less items included, which R3
  cannot cover** — that was judged against a source set which has since **grown
  or changed**, so it may now be supportable and deserves a re-look. It **never
  mutates a verdict and never re-queues** (re-grounding stays a `kg_ground`
  decision); a term-overlap filter keeps only items the changed source actually
  mentions. Surfaced in `kg_context.advisory.reexaminable_verdicts` and a
  `## Re-examinable verdicts` GRAPH_REPORT section (new projector meta keys
  `reexaminable_verdicts` + `source_file_sigs`; no model schema change; R3 and
  the global `FAILURE_STATES` untouched). The divergence side mirrors it:
  `failed`-fated brief discards are surfaced as `reexaminable_discards` on a
  source change, with an **explicit** un-seal lever
  `kg_diverge_recall(project, reexamine=[candidate_ids])` (never auto-un-sealed).
  Pinned in `tests/test_reexaminable_verdicts.py` (9 tests) and
  `tests/fusion/test_materialization.py` (4 new tests).

### Fixed

- **Grounding no longer permanently buries novel `/kg-diverge` pins.**
  `_sync_materialized_fates` folded a materialized pin into its brief's
  **permanent** discards whenever its canon item reached the global
  `FAILURE_STATES` (`{rejected, failed}`) — so grounding a genuinely novel pin
  against the original source (which yields `rejected`: no in-source span, the
  *expected* state of novelty) discarded it **for being novel**. A new, narrower
  `server.MATERIALIZED_DISCARD_STATES = {failed}` now keys the fold: only an
  actively **falsified** pin discards; a merely **unsupported** pin stays
  recoverable in the lane until sources are added. Verdict neutrality is
  preserved (the change is in the diverge-brief-local *consequence*, not the
  verdict); the global `FAILURE_STATES` and the write-boundary durability
  quarantine backing `/kg-generate` negative memory are untouched. The
  `kg-grounder` prompt now leaves unsupported `[diverge]`-lineage edges
  `unverified` (triage), and `kg_diverge_materialize` returns an advisory-only
  note when a source is already configured. Pinned in
  `tests/fusion/test_materialization.py` (5 new tests, mutation-verified).

## 0.1.2 — 2026-07-04

Hardening release: the full 2026-07 review trilogy — maintainability
(review-r5), performance (review-r6), and correctness (review-r7) — plus a
documentation pass that makes the docs self-contained and drift-free against
the engine source. No user-facing API or tool-surface changes.

### Changed

- **2026-07 maintainability review (review-r5)**: ~45 findings applied — single
  homes for duplicated logic (`envconfig`, `dirlock`, `pathing`,
  `sources.split_sections`, failure-state vocabulary, `node_content_hash`, the
  derived-layer reader), decompositions of the largest functions (reconciler
  `scan`, divergence ingest, canon `write_nodes`, `run_generators`, bootstrap
  install), and clarity renames. Pinned in `tests/test_review_r5.py`
  (23 tests, including JS↔Python env-resolution parity).
- **2026-07 performance review (review-r6)**: lazy heavy imports (server import
  ~190 ms → ~60 ms), binary `.npz` divergence vector stores (legacy `.json`
  still read, migrated on next write), capped mechanism-spread computation,
  lazy-row farthest-point selection, stat-gated incremental canon parsing,
  glossary term cap + SQL LIMIT, and fsync skipped for session-ephemeral state.
  Pinned in `tests/test_review_r6.py`.

### Fixed

- **2026-07 correctness review (review-r7)**: 7 verified findings fixed and
  pinned in `tests/test_review_r7.py` (21 tests):
  - `model.py` frontmatter regex: the closing-fence `\s*` greedily ate the
    body's first-line indentation, making `node_from_markdown`∘`node_to_markdown`
    lossy (a 4-space code block lost its first line) and silently defeating
    canon's idempotent-no-op write guard (`node_content_hash` mismatch →
    spurious rewrite + timestamp-only commit). Now horizontal-whitespace-only.
  - `server.py` egress: `kg_write`, `kg_rename`, and `kg_merge` returned the
    canon rollback reason (`info.error`) unscrubbed, leaking an absolute vault
    path across the §1.9 boundary that every sibling error-return scrubs (the
    `_tool_result` envelope scrubs raised exceptions, not returned dicts). All
    three now route through `_scrub_error`.
  - `export.py`: chained `.replace()` rescanned the inlined data payload, so a
    node label equal to the `__KG_FAILURE_STATES_JSON__` sentinel corrupted the
    graph.html JSON. Now a single-pass `re.sub` that never rescans replacements.
  - `harness.py`: the `ideation`/`convergence`/`specificity` CLIs crashed with
    an uncaught `AttributeError`/`TypeError` on a malformed top-level JSON shape
    (array/scalar) instead of the clean exit-2 usage error `agreement` emits.
  - `generate.py`: `run_generators` was defined twice; the duplicate shadowed
    the first def and the review-r5 module-level helpers (`_convergence_tally`,
    `_dedup_candidates`, `_edge_key`), leaving them dead. The duplicate is
    removed so the module-level helpers are live and testable in isolation.
  - `agents/evaluator.md` / `commands/kg-experiment.md`: granted `kg_generate`,
    which the kg-evaluator is instructed to call for the graph+generate+dpp arm.
  - `commands/kg-ground.md` Stage 0b: the stale-verdict remedy prescribed
    `kg_ground(grounded, support_span=…)`, which is a no-op for a span-present
    edge (support_* only promote hypothesized items), so the flag never cleared;
    it now relocates the span via `kg_write` (a canon edit that re-opens
    grounding).
- Completed the I5 clock freeze in the test suite: canon's `utcnow` binding
  leaked wall time into the frozen-clock snapshot tests.

### Docs

- **`docs/ARCHITECTURE.md`** — new self-contained architecture reference
  written from the engine source (module map, data model, boundary
  dispositions, verdict path, derived layer, divergence internals with the
  shipped constants, tool surface, env contract, provisioning/supervision,
  invariants). The documentation no longer relies on either donor's docs.
- `references/tools.md`: new §1B documenting the seven `kg_diverge_*` tools
  (parameters, return shapes, `.kg/diverge/` state layout, session
  ephemerality, engine constants) and §2.4 for the
  `python -m kg_engine.divergence` CLI incl. the selftest gates and importer
  report; `kg_generate`'s `dpp` parameter and `divergence_advisory` block
  documented; the harness section now covers all four subcommands
  (`convergence` was missing) and the full ideation arm list.
- `references/pack-schema.md`: the optional `divergence:` pack section is now
  part of the documented `PackContract` (shape-check vs deep-validation split
  per the I3 firewall); `pack/domains/_schema.md` stale pre-fusion paths
  (`config/domains/…`) corrected to `pack/domains/…`.
- `docs/MIGRATION.md` made self-contained: the selftest gates/margins, importer
  report shape, and every carried-over engine constant are stated in-file
  instead of deferring to "the donor's" values.
- SKILL.md: stale hand-written test count removed (the README's generated count
  is the single home), the `graph+generate+dpp` experiment arm added, and the
  references index now lists all six reference files.
- Donor-relative phrasings scrubbed from `commands/kg-generate.md`,
  `commands/kg-experiment.md`, and `references/contract.md`.
- `FUSION_PLAN.md` relocated from the repo root to `docs/fusion/`, joining the
  rest of the fusion decision record.
- **2026-07-04 doc drift-audit** (full doc↔source audit, adversarially
  verified): corrected six stale claims — the vendored Sproutgraph engine
  module count 20 → 21 (`docs/fusion/ATTRIBUTION.md`, `docs/fusion/INVENTORY.md`,
  and this changelog's 0.1.0 spine entry; the donor @`17c4066` has 21 top-level
  `.py` files, matching the sibling Cambrian "15 modules" convention);
  `references/contract.md`'s core-tool count "eleven" → "sixteen" (`server.py`
  exposes 16 core + 4 generative graph tools); `references/tools.md`'s
  `kg_generate` `divergence_advisory` block, now documented as the parallel
  `bins`/`semantic_novelty`/`cliche_distance` arrays plus
  `beyond_cap_kept_in_donor_order` that `advisory_geometry.py` returns (not a
  `candidates` list); and a missing `Bash` grant in `/kg-ground`'s frontmatter,
  whose Stage-0 note runs `python -m kg_engine.harness convergence`.

## 0.1.1 — 2026-07-03

Patch release: every finding from the 2026-07 full-codebase review (review-r4;
regression-tested in `tests/test_review_r4.py`), plus a stale-doc scrub and a
CLAUDE.md repo guide.

### Fixed

- **BOM tolerance**: a canon note hand-saved with a UTF-8 BOM (Windows
  Notepad's default) failed the frontmatter parse and silently vanished from
  every read — including its §1.7 failure memory. `node_from_markdown` now
  strips a leading U+FEFF at the single parse chokepoint.
- **Stale-edge leak on incremental reprojection**: the per-note edge diff was
  keyed on `source`, so a hand-edited note carrying an edge whose `source:`
  names another node leaked a stale `index.sqlite` row after the edge was
  removed (graph.json, rebuilt in full, disagreed). The edges table now
  carries an `owner` column (the persisting note); diff/delete key on it, a
  pre-`owner` DB reads as schema-outdated and heals via full rebuild, and
  `owner_of_edge` resolves the owning file rather than assuming
  `source == owner`.
- **§1.9 egress gaps**: the read-path re-scrub now covers `label`, kg_agenda
  `question` strings and kg_generate `rationale`s (ids stay untouched);
  kg_agenda and kg_generate route through `_scrub_egress` like the sibling
  reads; `kg_scrub` no longer counts identity (literal-placeholder) entries as
  redactions.
- A SIGKILLed PreToolUse hook could hold the canon lease past the writers'
  30 s budget on Windows (no pid probe there): the hook now declares a 15 s
  lease TTL and size-gates its synchronous reprojection (>400 notes serve the
  existing index instead of burning the 5 s cap on every read, forever).
- The divergence `ingest` now parses candidates and warm-loads the embedder
  BEFORE taking the project lock, so the first-use ~120 MB model download can
  no longer outlive the lock's 60 s staleness window and get it stolen
  mid-cycle.
- `backend.run()`'s post-run projection is guarded: a projection failure is
  recorded as `projection_error` in the summary instead of masking the run's
  own exception from the `finally`.
- `export._bridge_set` tie-breaks by id ASCENDING among equal
  `spec_betweenness`, matching kg_context's `ORDER BY … id ASC`.
- `advisory_geometry`'s `grounded_mix` counts incoming edges too
  (`G.edges(node)` is out-only on a MultiDiGraph).
- `build_engine_from_env` filters unsubstituted `${…}` values from
  `CLAUDE_PLUGIN_OPTION_*` reads, like every other env read.
- Divergence `_atomic_write` guards its temp-file cleanup so an unlink failure
  can't mask the real write error (parity with `atomicio`).

### Changed

- `run_generators` size-gates the exact convergence tally at
  `FULL_TALLY_MAX_NODES` (400): above it, mechanisms run at the surfaced `k`
  instead of materializing O(V²) candidates; the surfaced slate is identical.
- `kg_write` now reuses a cheap-signature-keyed canon baseline across calls
  (the server-side twin of backend-1), so a parallel `/kg-build` wave no
  longer re-parses the whole canon per write; any out-of-band write
  invalidates it.
- Depend on `igraph` directly (the `python-igraph` name is a deprecated PyPI
  alias for the same package).

### Docs

- Scrubbed the stale references to the donor's `ARCHITECTURE.md` (deliberately
  not vendored — see ATTRIBUTION.md) from SKILL.md, `references/contract.md`
  and two engine comments; the contract.md note on provenance demotion now
  states what `boundary.py` actually does (provenance is left exactly as
  declared). Added `CLAUDE.md` (repo guide for Claude Code).

### Tests

- New `tests/test_review_r4.py` regression file (12 tests) covering all of the
  above; the divergence-firewall pre-port guard now fails loudly instead of
  silently passing if the package stops resolving; a `sys.modules` stub leak,
  a duplicated helper, a byte-identical duplicate test, a module-level
  `sys.path` mutation and a vacuous sleep-based "writer blocks" assertion were
  cleaned up; `test_alpha_threshold_semantics` now actually tests the
  reliability threshold (and documents Krippendorff's rare-category zero).


## 0.1.0 — first release (2026-07-02)

Burgess 0.1.0 is the first release of the fused plugin: Sproutgraph's grounded
knowledge-graph convergence engine and Cambrian's diversity-preserving
divergence engine, one MCP trust boundary, one domain-pack format.

### The spine (vendored from Sproutgraph @ `17c4066`)

- Deterministic graph engine (`scripts/kg_engine/`, 21 modules): canon/derived
  split, span-present write boundary, `kg_ground` verdict monopoly, reconciler
  re-quarantine, span-staleness advisory, egress scrub, experiment harness.
- 8 slash commands, 6 subagents, SessionStart provisioning chain (uv + pip
  fallback), PreToolUse grounded-context injection, offline graph.html export.
- Full donor test suite green at exact baseline parity (731 passed, 2 skipped)
  before any fusion work landed.

### The divergence engine (vendored from Cambrian @ `a2adfa1`)

- `kg_engine/divergence/` (15 modules + importer): model2vec static embedder
  (`potion-multilingual-128M`; deterministic hash embedder for tests/offline),
  MAP-Elites archive with CVT open-axis niching, k-NN geometric novelty, greedy
  DPP slate selection with farthest-point fallback, anti-collapse monitor
  (entropy + mean pairwise cosine) with variety-erosion early warning, bounded
  judge influence (weight 0.3, fitness clip [0.7, 1.3] — donor constants,
  drift-guarded), advisory originality/gap probes, per-domain descriptor axes.
- All donor engine tests ported and green (226 tests).

### New in the fusion

- **`/kg-diverge`** — standalone divergence with no graph and no source
  required: cliché map (held-out split), mechanism-first generation, DPP slates
  with honest novelty semantics, pins/discards/A-vs-B, monitor reactions.
  Engine exposed as six `kg_diverge_*` MCP tools; project-local state under
  `.kg/diverge/` (explicitly not `~/.cambrian`); session-ephemeral geometry
  (a new session wipes the archive; pins/discards/comparisons survive).
- **Pin materialization** (`kg_diverge_materialize`) — the explicit door from
  divergence into the graph: pins become `provenance=hypothesized,
  epistemic_state=unverified` nodes via the propose lane exclusively, with full
  `[diverge]` lineage; promotion still requires support; verdict-neutral pin
  priority in the grounding queue.
- **Unified negative memory** — grounding failures of materialized pins flow
  back into the brief's discards automatically; neither `/kg-diverge` nor
  `/kg-generate` ever re-proposes from the failure store.
- **Advisory DPP over `/kg-generate`** — behind `divergence.dpp` (pack flag +
  per-call override): hybrid descriptors (semantic novelty + community /
  graph-distance / grounded-mix axes), grounded-hub cliché map, judge-bounded
  DPP ordering. Snapshot-enforced advisory: grounding output is bit-identical
  flag on vs off.
- **`graph+generate+dpp` experiment arm** + `dpp_verdict` in the harness; the
  shipped `divergence.dpp` default was decided by the pre-declared blind rule
  D1 (see `docs/fusion/EXPERIMENT.md`).
- **One domain-pack format** — `pack.yaml` carries the extraction vocabulary
  AND an optional `divergence:` section (behavior axes + flags); Cambrian's
  domain templates ship as pack fragments under `pack/domains/`.
- **State importer** — `python -m kg_engine.divergence import-cambrian` maps an
  old `~/.cambrian` project's pins/discards/comparisons into `.kg/diverge/`
  (read-only on the source).

### Invariants, enforced by tests before the features they guard

Verdict monopoly (I1), span-present boundary (I2), import firewall (I3), DB
isolation — no vector schema anywhere the query tools read (I4), advisory
ceiling with bit-identical grounding snapshots (I5), donor judge bounds (I6),
different-family embedder (I7), sticky + consulted negative memory (I8),
graceful degradation — every kg_* tool works with divergence deps blocked (I9),
session-ephemeral archives (I10), donors untouched (I11 — gate scripted and
green at every commit).
