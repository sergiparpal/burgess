#!/usr/bin/env node
// PostToolUse hook on the tools a Burgess command opens with (0.38.34): tell the user which changes of verdict the
// session-start sweep undid.
//
// Only kg_ground sets a verdict (§1.8), so the reconciler puts back one that was changed in canon/ by any other way.
// It runs in the detached worker of the SessionStart hook, which is async, and Claude Code shows the user nothing an
// async hook returns: through 0.38.33 the only trace was a line in provision.log. The sweep now leaves what it undid
// in the project's `.kg-verdict-reverts.json` (Reconciler._note_reverts), and this hook shows it at the next Burgess
// call as its `systemMessage`, which Claude Code shows the user and not the model. The model is left out on purpose:
// it may be about to launch grounders, and a verdict written by hand says which one somebody would like them to give.
//
// Pure Node and no engine call. It takes the file by renaming it, so of several calls ending together one shows the
// line. In a subagent it stays silent and leaves the file: the line belongs in the user's conversation. Anything
// unexpected leaves the hook silent, and it never blocks the tool.
import { existsSync, readFileSync, renameSync, unlinkSync } from "node:fs";
import { join } from "node:path";
import { clean } from "../scripts/_engine_resolve.mjs";

const REVERTS = ".kg-verdict-reverts.json"; // canon.VERDICT_REVERTS; tests/test_fix_verdict_reverts_told.py pins both
const LEDGER = ".kg-ground-audit.jsonl"; // canon.GROUND_AUDIT, likewise
const SHOWN = 5;

let buf = "";
let finished = false;
const done = () => {
  if (finished) return;
  finished = true;
  let line = "";
  try {
    const payload = JSON.parse(buf);
    const project = clean(process.env.CLAUDE_PROJECT_DIR);
    if (project && payload && typeof payload === "object" && !payload.agent_id) line = lineOf(take(project), project);
  } catch {
    /* silent: the reversal stands, untold */
  }
  if (!line) process.exit(0);
  // Exit once the line is out, as build-line.mjs does: a write to a pipe can finish after the call returns (macOS).
  process.stdout.on("error", () => process.exit(0));
  process.stdout.write(JSON.stringify({ systemMessage: line }), () => process.exit(0));
};
setTimeout(done, 4000).unref(); // never outlive the hook's timeout, even if stdin is never closed
process.stdin.setEncoding("utf8");
process.stdin.on("data", (d) => {
  buf += d;
});
process.stdin.on("end", done);
process.stdin.on("error", () => process.exit(0));

function take(project) {
  const path = join(project, REVERTS);
  if (!existsSync(path)) return [];
  const mine = `${path}.${process.pid}`;
  renameSync(path, mine); // throws when another call took it first
  try {
    const { reverts } = JSON.parse(readFileSync(mine, "utf8"));
    return reverts.filter((r) => r && [r.id, r.written, r.now].every((v) => typeof v === "string" && v));
  } finally {
    unlinkSync(mine);
  }
}

function lineOf(reverts, project) {
  const n = reverts.length;
  if (!n) return "";
  const shown = reverts.slice(0, SHOWN);
  const names = shown.map((r) => `${r.id} (written ${r.written}, now ${r.now})`).join(", ");
  const more = n > SHOWN ? ` and ${n - SHOWN} more` : "";
  const parts = [
    `Burgess undid ${n} change${n === 1 ? "" : "s"} of verdict that it has no record of making: ${names}${more}.`,
    "Only /burgess:kg-ground sets a verdict, so one written in the files of canon/ does not stay.",
  ];
  // A copy of a graph without its ledger (a git clone: the ledger is ignored) loses every verdict at its first sweep.
  const recorded = existsSync(join(project, LEDGER));
  if (!recorded) {
    parts.push(
      `This project has no grounding record (${LEDGER}): if the graph is a copy, copy that file and canon/ again ` +
        "from the original, and open a new session.",
    );
  }
  if (reverts.some((r) => r.now === "unverified")) {
    parts.push(`${recorded ? "What" : "Otherwise, what"} is unverified waits for the next /burgess:kg-ground.`);
  }
  // An edge id begins `e_`, which no node's does; --rejudge takes edges alone, and never a failed one.
  const rejected = shown.filter((r) => r.now === "rejected" && r.id.startsWith("e_")).map((r) => r.id);
  if (rejected.length) parts.push(`To have a rejected claim judged again, type: /burgess:kg-ground --rejudge ${rejected.join(" ")}`);
  return parts.join(" ");
}
