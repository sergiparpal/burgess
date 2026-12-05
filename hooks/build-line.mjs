#!/usr/bin/env node
// PostToolUse hook on kg_build_plan (0.36.3): show the user what a build is building, as soon as its plan returns.
//
// /burgess:kg-build used to ask the orchestrator to say it, in the line that ended the first wave's message. In an
// interactive session each extractor starts as soon as its call is written, and in the first field builds on 0.36.1
// and 0.36.2 the first extractors had reported before that line: the orchestrator answered their notices and said
// what it was building only in its report. A line asked for before the wave's calls stayed in the model's thinking.
// So the plugin says it: the engine writes the line into the first plan of a build (`announce`), and this hook hands
// it to Claude Code as the hook's `systemMessage`, which Claude Code shows the user (not the model) before the
// orchestrator writes anything. A progress probe (`since`) carries no `announce`.
//
// Pure Node and no engine call. Claude Code 2.1.337 hands an MCP tool's result to the hook as its content blocks
// ([{type: "text", text: "<the plan's JSON>"}]); a string or an object is read too. Anything unexpected leaves the hook
// silent, and it never blocks the tool.

let buf = "";
let finished = false;
const done = () => {
  if (finished) return;
  finished = true;
  let line = "";
  try {
    line = announceOf(JSON.parse(buf));
  } catch {
    /* silent: the build goes on without the line */
  }
  if (!line) process.exit(0);
  // Exit once the line is out: a write to a pipe can finish after the call returns (macOS), and an exit before
  // then would drop the line.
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

function announceOf(payload) {
  if (!payload || typeof payload !== "object") return "";
  if (payload.tool_input && payload.tool_input.since) return ""; // a progress probe
  const plan = planOf(payload.tool_response);
  if (!plan || plan.ok !== true || typeof plan.announce !== "string") return "";
  return plan.announce.trim();
}

function planOf(resp) {
  if (typeof resp === "string") return parse(resp);
  if (Array.isArray(resp)) {
    for (const block of resp) {
      const plan = block && block.type === "text" ? parse(block.text) : null;
      if (plan) return plan;
    }
    return null;
  }
  if (resp && typeof resp === "object") {
    if (Array.isArray(resp.content)) return planOf(resp.content);
    if (resp.structuredContent && typeof resp.structuredContent === "object") return resp.structuredContent;
    return resp;
  }
  return null;
}

function parse(text) {
  if (typeof text !== "string") return null;
  try {
    const value = JSON.parse(text);
    return value && typeof value === "object" ? value : null;
  } catch {
    return null;
  }
}
