"""The MCP server (§2.4): the graphify-shaped tool surface + our grounding semantics.

Tool logic lives in the importable `KGEngine` facade so it is unit-testable without an MCP client;
the FastMCP wrappers are thin. Elicitation requests always declare a default applied if unanswered,
so the flow never stalls (§2.4, §4).
"""
from __future__ import annotations

import contextlib
import copy
import functools
import hashlib
import json
import logging
from collections import Counter, OrderedDict
import math
import os
import re
import shutil
import sqlite3
import sys
import threading
import time
import traceback
from logging.handlers import RotatingFileHandler
from pathlib import Path

from . import __version__, envconfig, sameconcept
from .canon import (EDGELESS_SECTIONS, GROUND_REQUESTS, HUB_ATTACKS, READ_SECTIONS, SOURCE_SEARCHES,
                    UNSUPPORTED_PINS, Canon)
from .groundaudit import GroundAuditLog
from .model import (
    AuthoredBy,
    DEFAULT_MAX_EDGES_PER_KB,
    Disposition,
    Edge,
    EpistemicState,
    FAILURE_STATES,
    FAILURE_STATE_VALUES,
    GROUNDABLE_STATES,
    MIN_SPAN_CHARS,
    NON_LIVE_STATE_VALUES,
    Node,
    Provenance,
    UNDECLARED_TYPE,
    edge_id,
    normalize_text,
    slug,
    stays_with_node,
    utcnow,
)
from .projector import BEARING_WORDS, Projector
from .reconciler import GROUND_AUDIT, Reconciler
from .buildplan import (WRITTEN_LIMIT, edgeless_records, file_units, other_names, parse_arguments, read_after,
                        read_record, read_units, related_nodes, resolve_subset, section_digest, section_units,
                        section_was_read, twin_names, unit_digest, unread_units, vocabulary_digest)
from .scrub import Scrubber, placeholders_in
from .sources import (LONG_SECTION_CHARS, MANY_SUBSECTIONS, MANY_SUBSECTIONS_CHARS, PREAMBLE_TITLE, SourceSet,
                      opens_with_a_byline, plan_sections, section_numbered, split_sections)
from .evidence import (CITATION_MARK, COUNTER_RELATIONS, NOTES_NONE, OWN, REFUTED_BY_MARK, VETO_HINTS as _VETO_HINTS,
                       EvidenceRegistry, Policy, evidence_dir, failed_veto, label as evidence_label,
                       level_unusable, load_policy, load_registry, note_label, registry_signature,
                       span_was_segment, support_segment, supports_of, unusable_reason)
from .waves import explain_wave_size

# Module logger. The engine had no logging seam, so silent `except Exception: pass` fallbacks were
# invisible to an operator. Stays quiet by default (no handler attached) per the library convention; an
# operator opts in via standard logging config. The MCP tool envelope and the index fallbacks log here.
logger = logging.getLogger("kg_engine")

# Single source of truth shared with the reconciler's policed set (model.GROUNDABLE_STATES), so the
# states kg_ground may stamp and the states the reconciler re-quarantines can never drift apart.
VALID_VERDICTS = {s.value for s in GROUNDABLE_STATES}
# The known verdict actors, derived from the AuthoredBy enum (mirroring how VALID_VERDICTS derives from
# GROUNDABLE_STATES) so the clamp tracks the model instead of an inline literal that can drift.
VALID_ACTORS = {a.value for a in AuthoredBy}
# The dispositions that mean "this item persisted to the canon" — derived from the Disposition enum
# (like the two sets above) for kg_write's rollback re-bucketing and the materialize ledger, which
# previously re-typed the two names as raw string literals (review-r5).
PERSISTED_DISPOSITIONS = (Disposition.ACCEPTED.value, Disposition.DEMOTED.value)
# A materialized divergence pin becomes PERMANENT negative memory for its brief (folded into the brief's
# discards by _sync_materialized_fates) ONLY when it is actively FALSIFIED. A pin that is merely REJECTED
# (no verbatim span in the CURRENT source) is the EXPECTED state of a genuinely novel idea awaiting sources
# — not a failure — so it must stay recoverable, never auto-discarded. This is a DELIBERATELY NARROWER set
# than the global model.FAILURE_STATES ({REJECTED, FAILED}, which must NOT be redefined): FAILURE_STATES
# governs projector pruning and the write-boundary durability quarantine (/kg-generate negative memory) and
# is untouched here. Verdict neutrality is likewise untouched — the verdict a pin receives is unchanged and
# identical to a non-pin's; only THIS diverge-brief-local, state-keyed discard CONSEQUENCE is narrowed.
MATERIALIZED_DISCARD_STATES = {EpistemicState.FAILED}
# Ledger keys of materialized.json that are not candidate ids, so the fate sync and the re-examinable
# advisory skip them: unowned edges, the source signature, and (0.20.0) the materialized clichés, which
# are not ideas of the brief and never join its discards.
_LEDGER_RESERVED = ("_edges", "_source_sig", "_cliches")
# The "not found" read shape, defined once for the engine's degraded-miss and the MCP wrapper's
# plain-miss (review-r5: the literal lived in two places). Callers copy before mutating.
_NOT_FOUND = {"error": "not found"}

# Absolute filesystem paths (Windows drive/UNC, or a POSIX path of >=2 segments) — redacted from any
# error string before it crosses the §1.9 egress boundary back to the session, so a raw exception can't
# leak a vault path. A bare "/" or a single-segment "/x" or a mid-word "and/or" is deliberately NOT
# matched (over-redaction of prose), only path-shaped runs.
_ABS_PATH_RE = re.compile(
    # Windows drive path (C:\… / C:/…) or \\server\share UNC. The `X:[\/]` / `\\` anchor is strong
    # enough that it essentially never opens a prose run, so consume the whole line-bounded tail —
    # SPACES AND ALL (`C:\Users\John Smith\vault\x.md`) — rather than stopping at the first space and
    # leaking the rest of the path. A username with a space is the common Windows case, and this
    # plugin targets Windows; over-redacting a few trailing words on the same line is the safe
    # direction for an egress scrubber (review: spaced-Windows-path egress leak). Bounded by EOL/quote.
    r"(?:[A-Za-z]:[\\/]|\\\\)[^\r\n\"'`]*"
    # POSIX absolute path (>=2 segments). A directory segment may contain internal spaces
    # (`/home/john doe/…`) — absorbed ONLY while the segment is still closed by a `/`, so the (sensitive)
    # username dir is redacted rather than left dangling, while the leading-`/`-plus-separator shape
    # still keeps bare prose ("and/or", a lone "/x") out.
    r"|/(?:[^\s\"'`/]+(?: [^\s\"'`/]+)*/)+[^\s\"'`/]*")


def _scrub_error_text(msg, *, sensitivity: str = "medium") -> str:
    """Scrub an error string before it crosses the §1.9 egress boundary back to the session: redact
    absolute filesystem paths AND run the same secret/PII egress scrub `kg_scrub` applies, so a raw
    exception can't leak a vault path or quote un-scrubbed canon content. Uses a THROWAWAY `Scrubber`
    (the session's accumulated egress placeholder namespace is never polluted by error text) and degrades
    to the best partial result if scrubbing itself raises — the error-reporting path must NEVER itself
    raise. This is the single chokepoint both the tool envelope and the handler `{e}` interpolations route
    through."""
    try:
        text = str(msg)
    except Exception:  # noqa: BLE001 — an un-str-able error must not crash the error path
        return "<unprintable error>"
    try:
        text = _ABS_PATH_RE.sub("<path>", text)
    except Exception:  # noqa: BLE001 — path redaction is best-effort
        pass
    try:
        text = Scrubber(sensitivity).scrub(text)[0]
    except Exception:  # noqa: BLE001 — the secret/PII scrub is best-effort; keep the path-redacted text
        pass
    return text


# Filesystem-safe slug for a NAMED alternate canon — the /kg-perturb "second construction" (§9/§15).
# Mirrors divergence/state._path_slug's collision-safe rule (a clean ASCII name round-trips unchanged;
# a lossy slug gets a short hash suffix so two distinct names can never share one dir), but is
# REIMPLEMENTED here rather than imported: the write/verdict path must stay import-firewalled from
# kg_engine.divergence (I3, firewall-tested), even lazily. `construction=None` (every existing caller)
# never reaches this, so a normal write still loads zero divergence code (test_i3_runtime_...).
_CONSTRUCTION_SLUG_RE = re.compile(r"[^A-Za-z0-9._-]+")


def _construction_slug(name: str, fallback: str = "construction") -> str:
    raw = str(name)
    s = _CONSTRUCTION_SLUG_RE.sub("-", raw.strip()).strip("-_.")
    if s == raw:
        return s  # already a clean slug: unchanged
    suffix = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:8]
    return f"{s or fallback}-{suffix}"

# Precedence used when kg_merge dedups two edges that collide on one canonical id (§1.4/§1.7). The
# winning epistemic_state is whichever ranks higher: failed/rejected are sticky NEGATIVE INFORMATION
# (never pruned, §1.7) so they dominate any positive state; then grounded > unverified; `obsolete`
# (a lifecycle state, not a verdict) ranks lowest. The merged state is therefore ALWAYS a state one of
# the two real edges already held — the merge can never forge or upgrade a verdict.
_MERGE_STATE_RANK = {
    EpistemicState.FAILED: 4,
    EpistemicState.REJECTED: 3,
    EpistemicState.GROUNDED: 2,
    EpistemicState.UNVERIFIED: 1,
    EpistemicState.OBSOLETE: 0,
}
# Tie-break (and span-less provenance) order: a verbatim span (span-present) beats an asserted
# inference, which beats a structural guess (hypothesized). Used to keep the cited span + its verdict
# paired on a state tie, never to invent evidence.
_MERGE_PROV_RANK = {
    Provenance.SPAN_PRESENT: 2,
    Provenance.INFERRED: 1,
    Provenance.HYPOTHESIZED: 0,
}


def _types_mergeable(a: str, b: str) -> bool:
    """kg_merge's typing rule: two nodes merge when their types agree, or when either is an untyped placeholder
    (it carries no commitment). A merge never overwrites one DECLARED type with another."""
    return a == b or UNDECLARED_TYPE in (a, b)


# What a refused merge of two types tells the model (0.40.0): the choice is the user's, and how to make it.
_MERGE_TYPES_HINT = ("the two nodes have different types: ask the user which of the two the one node keeps, then call "
                     "kg_merge again with that type as node_type")
_MERGE_LOSS_HINT = ("nothing was merged. Tell the user which verified claims this merge would lose, as would_lose lists "
                    "them, and that a merge has no undo. Call kg_merge again with user_accepts_loss=true only if the "
                    "user, knowing that, still wants it")
# A merge of a node judged not to stand with one that has not that verdict (0.42.4). No argument lifts the refusal.
_MERGE_JUDGED_HINT = ("nothing was merged, and user_accepts_loss does not change it: the merge would drop this verdict "
                      "with its reason, or leave the other node with a verdict nobody gave it, and only a grounder "
                      "gives or lifts one. Tell the user why it was judged so, and that the two stay apart")


def _passage_key(span, source_file) -> "tuple[str, str]":
    """A passage as `KGEngine._carry_passages` compares two (0.23.1): its normalized words, and its file."""
    return normalize_text(span or ""), source_file or ""


def _same_passage(a: "tuple[str, str]", b: "tuple[str, str]") -> bool:
    """The same passage: the same words, in the same file when both name one (0.23.1). An edge written before a
    file was named on every edge (R4) names none, and is not told apart by its file."""
    return a[0] == b[0] and (not a[1] or not b[1] or a[1] == b[1])


def _parse_utc(text) -> "datetime | None":
    """An ISO time as `utcnow` writes it, as an aware datetime (a naive one read as UTC); None when it is not one."""
    from datetime import datetime, timezone
    try:
        at = datetime.fromisoformat(str(text).strip().replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return at if at.tzinfo else at.replace(tzinfo=timezone.utc)


# The start of a node's body `possible_duplicates` shows beside its label (0.30.0): its definition, for the user.
_TWIN_BODY_CHARS = 240

# ---- transport/cancellation hardening (the robustness pass) ----------------------------------------
# A rotating server log so the whole class of stdio-transport/cancellation crash is finally debuggable:
# nothing was persisted before, so a server that "disconnected" left no trace. Lives under KG_DATA next
# to provision.log; the Node supervisor (launch_server.mjs) appends its (re)launch/exit/backoff events to
# the SAME file (Python owns rotation — the supervisor's lines are a few per restart, so they ride along).
SERVER_LOG_NAME = "server.log"
SERVER_LOG_MAX_BYTES = 2_000_000
SERVER_LOG_BACKUP_COUNT = 3
# Distinct non-zero exit codes so the supervisor's logs say WHY the engine died (both are "unexpected",
# so both trigger a relaunch — see launch_server.mjs restartDecision).
EXIT_CRASH = 70         # an exception escaped the serve loop
EXIT_WATCHDOG = 71      # a handler wedged past KG_HANDLER_TIMEOUT and the watchdog forced a fresh process
# A handler that runs longer than this is treated as wedged (a deadlocked write, a runaway projection) and
# the watchdog forces a clean process exit so the supervisor relaunches — never a half-dead "Running…"
# state. Generous by default: the legitimately-slow paths are a cross-process lease wait (capped at
# canon.LOCK_ACQUIRE_TIMEOUT = 30s) plus a projection, both far under this. 0 disables the watchdog.
# This budget is NOT a substitute for bounding caller-supplied work: a handler whose cost is
# superlinear in a model-supplied argument must cap that argument itself, or it turns the watchdog into
# a remote kill switch (pathing.MAX_EXPLAIN_NODES is the worked example — review-r11).
DEFAULT_HANDLER_TIMEOUT = 300.0
# Idempotency: bound the in-memory replay cache so a long-lived server can't grow it without limit.
_WRITE_CACHE_MAX = 256
# Upper bound on distinct NAMED second constructions alive in one session (§9/§15). Names come straight
# from the LLM, and each mints a live sub-engine + an on-disk canon under .kg/constructions/, so an
# unbounded map is a slow resource-exhaustion vector. Normal use is ONE; refuse (never silently evict —
# eviction + the session-fresh wipe below would discard a half-built construction) past this (review-fix).
_MAX_CONSTRUCTIONS = 8


def _hard_exit(code: int) -> None:
    """Terminate THIS process immediately, without running interpreter / DLL-detach teardown.

    Why not a plain ``os._exit`` (BURGESS_BUG_kg_context_hang, failure #2): when the watchdog trips
    because a handler wedged INSIDE a native-extension load — a numpy/OpenBLAS import that deadlocked on
    the Windows loader lock — ``os._exit`` routes through ``ExitProcess``, which needs that SAME loader
    lock to run DLL-detach teardown, so it deadlocks too. The process then never dies, the supervisor
    never sees the exit (so never lets the client reconnect), and a 300s watchdog silently becomes an
    hours-long hang. So force a kill that touches NO teardown path:
      - Windows: ``TerminateProcess(GetCurrentProcess(), code)`` — no DLL detach, never takes the loader lock.
      - POSIX:   ``SIGKILL`` — uncatchable, immediate, no atexit/teardown.
    Both preserve the observable outcome the Node supervisor keys on (a non-clean child exit → it lets the
    client reconnect with a fresh ``initialize`` handshake). ``os._exit`` stays as a last-ditch fallback
    for the (unexpected) case where the OS primitive itself can't be issued."""
    try:
        if sys.platform == "win32":
            import ctypes
            kernel32 = ctypes.windll.kernel32
            # Declare the handle types so the current-process PSEUDO-handle ((HANDLE)-1) isn't truncated
            # to a 32-bit int on 64-bit Windows (ctypes' default int marshalling would sign-lose it).
            kernel32.GetCurrentProcess.restype = ctypes.c_void_p
            kernel32.TerminateProcess.argtypes = [ctypes.c_void_p, ctypes.c_uint]
            kernel32.TerminateProcess(kernel32.GetCurrentProcess(), ctypes.c_uint(code))
        else:
            import signal
            os.kill(os.getpid(), signal.SIGKILL)
    except Exception:  # noqa: BLE001 — if the hard kill can't be issued, fall through to os._exit
        pass
    # Belt-and-braces: SIGKILL / TerminateProcess terminate before reaching here; this only runs if the
    # OS primitive above raised or (impossibly) returned — still leave, just via the softer path.
    os._exit(code)


# The canonical env-value cleaner (empty / ${...} placeholder / bare sentinel → unset). The rule
# itself is single-homed in envconfig (review-r5) — shared with bootstrap, the PreToolUse hook, and
# the lightrag arm; launch_server.clean is its declared JS mirror.
_clean_env = envconfig.clean_env


def resolve_data_dir() -> Path:
    """The engine data dir (where the derived layer + server.log live), resolved exactly as a
    KGEngine would: ``KG_DATA`` if set, else ``<project>/.kg-data`` — the rule lives in
    ``envconfig.resolve_data_dir``, shared with the PreToolUse hook (review-r5). Used to place the
    server log BEFORE the engine is constructed, so even an engine-construction error is captured."""
    return envconfig.resolve_data_dir(envconfig.resolve_project(os.getcwd()))


def server_log_path(data_dir=None) -> Path:
    return (Path(data_dir) if data_dir else resolve_data_dir()) / SERVER_LOG_NAME


# A readiness MARKER the Node supervisor (launch_server.mjs) reads to tell a POST-INIT crash from a
# STARTUP crash without relying solely on a wall-clock proxy: it is written as the stdio serve loop comes
# up (the lifespan __aenter__, AFTER imports + engine construction succeed), so its presence once the child
# has exited proves THIS engine began serving.
#
# One marker per spawn (0.11.2): the supervisor names a fresh file in KG_DATA for each child and hands its
# path over in KG_READY_MARKER. Through 0.11.1 every engine wrote one `.engine-ready` under KG_DATA, which
# an installed plugin points at CLAUDE_PLUGIN_DATA, one dir for every session on the machine. Sessions
# then deleted and passed off each other's markers, and a crash in an engine's first seconds could be
# classified either way wrong (the launcher's comment has the cases). An engine started without a
# supervisor has nobody to read a marker, so it writes none.
READY_MARKER_ENV = "KG_READY_MARKER"  # kept in sync with launch_server.mjs READY_MARKER_ENV


def ready_marker_path() -> "Path | None":
    """The marker path this engine's supervisor handed it, or None when it was started without one."""
    raw = envconfig.clean_env(READY_MARKER_ENV)
    return Path(raw) if raw else None


def write_ready_marker() -> None:
    """Stamp the readiness marker (best-effort; a failure must never block serving)."""
    try:
        p = ready_marker_path()
        if p is None:
            return
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"pid={os.getpid()} t={time.time():.3f}\n", encoding="utf-8")
    except Exception:  # noqa: BLE001 — the marker is advisory; never fail startup on it
        pass


def clear_ready_marker() -> None:
    """Remove the readiness marker on a clean shutdown (best-effort). The supervisor removes it too once
    it has read the child's exit, so a leftover from a hard crash does not linger."""
    p = ready_marker_path()
    if p is None:
        return
    try:
        p.unlink()
    except OSError:
        pass


@contextlib.asynccontextmanager
async def readiness_lifespan(_server=None):
    """FastMCP lifespan: write the readiness marker as the stdio serve loop starts, clear it on exit.

    __aenter__ runs after the transport is established and right BEFORE the session begins reading the
    buffered ``initialize`` request — and crucially AFTER module import + ``build_engine_from_env``, so a
    broken-venv import/construction error (a genuine STARTUP failure) never reaches here and stays
    correctly classified by the supervisor's wall-clock fallback. RESIDUAL GAP: the few milliseconds
    between this point and ``initialize`` actually being answered are attributed to "serving", so a crash
    in that sliver is treated as post-init — acceptable since no engine code runs there (MCP handles the
    handshake) and the alternative (a true on-initialize hook) does not exist in this FastMCP."""
    write_ready_marker()
    try:
        yield {}
    finally:
        clear_ready_marker()


_EXCEPTHOOKS_INSTALLED = False


def _install_excepthooks() -> None:
    """Route uncaught exceptions (main thread AND worker threads) through the logger so the rotating
    file captures the full traceback instead of it vanishing to an unread stderr. Idempotent."""
    global _EXCEPTHOOKS_INSTALLED
    if _EXCEPTHOOKS_INSTALLED:
        return
    prev = sys.excepthook

    def _hook(exc_type, exc, tb):
        if not issubclass(exc_type, (KeyboardInterrupt, SystemExit)):
            logger.critical("uncaught exception", exc_info=(exc_type, exc, tb))
        prev(exc_type, exc, tb)

    sys.excepthook = _hook
    if hasattr(threading, "excepthook"):
        def _thook(args):
            logger.critical("uncaught exception in thread %s",
                            getattr(args, "thread", None),
                            exc_info=(args.exc_type, args.exc_value, args.exc_traceback))
        threading.excepthook = _thook
    _EXCEPTHOOKS_INSTALLED = True


def configure_logging(data_dir=None, *, level=logging.INFO) -> Path | None:
    """Attach a rotating file handler to the root logger (capturing ``kg_engine`` at INFO and the
    ``mcp`` library at WARNING) writing to ``<data_dir>/server.log``, and install the uncaught-exception
    hooks. Best-effort: a logging-setup failure must never stop the server from coming up, so any error
    is swallowed and None returned. Idempotent — a prior kg-server handler is replaced, so repeated calls
    (e.g. in tests) don't accumulate handlers or duplicate lines. Returns the log path on success."""
    try:
        path = server_log_path(data_dir)
        path.parent.mkdir(parents=True, exist_ok=True)
        root = logging.getLogger()
        for h in list(root.handlers):
            if getattr(h, "_kg_server_log", False):
                root.removeHandler(h)
                try:
                    h.close()
                except Exception:  # noqa: BLE001 — closing a stale handler must never raise here
                    pass
        handler = RotatingFileHandler(path, maxBytes=SERVER_LOG_MAX_BYTES,
                                      backupCount=SERVER_LOG_BACKUP_COUNT, encoding="utf-8")
        handler.setFormatter(logging.Formatter(
            "%(asctime)s %(levelname)s %(name)s [pid %(process)d]: %(message)s"))
        handler.setLevel(level)
        handler._kg_server_log = True  # type: ignore[attr-defined]  # marker for idempotent replace
        root.addHandler(handler)
        # Records propagate to the root handler; raise each logger's own level so the records are emitted
        # (the root level only gates records logged directly on root, not propagated ones).
        logging.getLogger("kg_engine").setLevel(level)
        logging.getLogger("mcp").setLevel(logging.WARNING)
        _install_excepthooks()
        return path
    except Exception:  # noqa: BLE001 — logging setup is best-effort; never block server startup on it
        return None


class _Watchdog:
    """A daemon thread that force-exits the process if a single MCP handler runs longer than `timeout`.

    FastMCP runs sync tools directly on the event loop (no thread offload), so a wedged handler — a
    deadlocked write, a runaway projection — blocks the whole loop and the client just sees "Running…"
    forever with no recovery. This observer thread (it never touches the handler, only watches a
    monotonic start stamp the tool envelope updates) breaks that: on timeout it dumps every thread's
    stack to the log and exits, so the Node supervisor relaunches a FRESH process. Crash-safe canon I/O
    (atomic temp+replace, the reclaimable lease) makes a hard exit recoverable; idempotent write receipts
    make a lost in-flight response harmless to retry.

    `on_trip` is injected so tests can assert a trip WITHOUT killing the test process (default
    `_hard_exit` — a teardown-free kill, because a wedged native import can deadlock `os._exit`)."""

    def __init__(self, timeout: float, *, on_trip=None, poll: float | None = None):
        self.timeout = float(timeout)
        self._poll = poll if poll is not None else max(1.0, self.timeout / 10.0)
        self._on_trip = on_trip or (lambda: _hard_exit(EXIT_WATCHDOG))
        self._lock = threading.Lock()
        self._name: str | None = None
        self._started: float = 0.0
        self._depth = 0
        # A multi-file canon write (kg_rename/kg_merge/kg_write) marks a CRITICAL section: a force-exit
        # mid-batch would leave the mutation half-applied (rename/merge are not crash-atomic across files).
        # When a handler overruns while `_critical` is set, the watchdog grants ONE grace extension before
        # tripping, so a slow (e.g. network-vault) atomic batch isn't killed mid-write (review:
        # watchdog-force-exit-mid-multi-file-write). Bounded to a single extension per handler span.
        self._critical = 0
        self._extended = False
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def enter(self, name: str) -> None:
        with self._lock:
            self._depth += 1
            if self._depth == 1:
                self._name, self._started = name, time.monotonic()
                self._extended = False

    def begin_critical(self) -> None:
        with self._lock:
            self._critical += 1

    def end_critical(self) -> None:
        with self._lock:
            self._critical = max(0, self._critical - 1)

    def exit(self) -> None:
        with self._lock:
            self._depth = max(0, self._depth - 1)
            if self._depth == 0:
                self._name, self._started = None, 0.0

    def overdue(self, now: float | None = None) -> "tuple[str, float] | None":
        now = time.monotonic() if now is None else now
        with self._lock:
            if self._depth > 0 and self._name is not None:
                elapsed = now - self._started
                if elapsed > self.timeout:
                    # A multi-file canon write in flight: grant ONE grace extension (reset the clock) so a
                    # slow atomic batch isn't force-killed mid-write, leaving a half-applied rename/merge.
                    if self._critical > 0 and not self._extended:
                        self._extended = True
                        self._started = now
                        return None
                    return self._name, elapsed
        return None

    def start(self) -> "_Watchdog":
        if self.timeout <= 0 or self._thread is not None:
            return self
        self._thread = threading.Thread(target=self._run, name="kg-watchdog", daemon=True)
        self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        while not self._stop.wait(self._poll):
            hit = self.overdue()
            if hit:
                name, elapsed = hit
                self._trip(name, elapsed)
                return

    def _trip(self, name: str, elapsed: float) -> None:
        stacks = []
        for tid, frame in sys._current_frames().items():
            stacks.append(f"--- thread {tid} ---\n" + "".join(traceback.format_stack(frame)))
        logger.critical("watchdog: handler %r exceeded %.0fs (ran %.0fs); forcing a fresh process so "
                        "the supervisor relaunches.\n%s", name, self.timeout, elapsed, "\n".join(stacks))
        # FLUSH (don't logging.shutdown()) before the trip: the default on_trip is a hard kill
        # (_hard_exit — SIGKILL/TerminateProcess), which bypasses the interpreter's atexit flush, so the
        # critical record must be pushed to disk NOW. shutdown() would CLOSE every handler process-wide —
        # harmful to a still-running process and to the test suite.
        for h in logging.getLogger().handlers:
            try:
                h.flush()
            except Exception:  # noqa: BLE001 — a flush hiccup must not stop the trip
                pass
        self._on_trip()


# The active watchdog, set by main(). The tool envelope (_tool_result) feeds it without changing any
# wrapper signature (so the manifest scrape and FastMCP schema are untouched); None disables feeding.
_WATCHDOG: "_Watchdog | None" = None

# The active engine, set by _register(). The module-scope tool envelope has no engine reference, so it
# reads the CONFIGURED sensitivity from here to scrub raised-exception messages at the operator's chosen
# tier (not a hardcoded 'medium') before they cross the §1.9 egress — mirroring the engine's own
# _scrub_error path (review: error-envelope-ignores-configured-sensitivity). None → default 'medium'.
_ACTIVE_ENGINE: "KGEngine | None" = None


def _active_sensitivity() -> str:
    eng = _ACTIVE_ENGINE
    return eng.sensitivity if eng is not None else "medium"


class _SourceResolver:
    """Resolves the configured source path to a SourceSet, memoized on the aggregate
    (resolved-file-list, mtime) signature so an added/removed/edited file is picked up while the
    resolve+read stays off the hot path. Held by KGEngine (kg_scrub/kg_write span verification + the
    projector wiring) and constructed afresh for the read-only PreToolUse-hook projector, so both read
    the IDENTICAL source bytes. A single configured file is a one-entry SourceSet, byte-identical to the
    prior single-blob path."""

    def __init__(self, source_path=None, evidence_dir=None, project_dir=None):
        self.source_path = Path(source_path) if source_path else None
        # The project's evidence directory (0.21.0): registered external copies, verification-only.
        self.evidence_dir = Path(evidence_dir) if evidence_dir else None
        # The project (0.23.0), which a policy's notes path is relative to.
        self.project_dir = (Path(project_dir) if project_dir
                            else (self.evidence_dir.parent if self.evidence_dir else None))
        self._cache: "tuple[tuple, SourceSet] | None" = None  # (signature, SourceSet) memo
        self._ecache: "tuple[tuple, EvidenceRegistry, Policy, list] | None" = None  # (dir sig, registry, policy, problems)
        self._vcache: "tuple[tuple, SourceSet] | None" = None  # (signatures, verification set) memo

    def _evidence(self) -> "tuple[tuple, EvidenceRegistry, Policy, list]":
        """The registry and the policy (0.21.0 / 0.22.0), re-read only when a file of the evidence directory
        moved (`policy.json` lives there too). An absent directory is an empty registry and the defaults."""
        sig = registry_signature(self.evidence_dir)
        if self._ecache is None or self._ecache[0] != sig:
            pol, problems = load_policy(self.evidence_dir)
            self._ecache = (sig, load_registry(self.evidence_dir), pol, problems)
        return self._ecache

    def registry(self) -> EvidenceRegistry:
        return self._evidence()[1]

    def policy(self) -> Policy:
        return self._evidence()[2]

    def notes_path(self) -> "Path | None":
        """The notes this project reads (0.23.0): the policy's `notes_path`, a path inside the project, or no
        notes at all for `none`; with neither, the plugin's `source_path`, one value for every project, which is
        all Claude Code allows a plugin option to be."""
        value = self.policy().notes_path
        if not value:
            return self.source_path
        if value == NOTES_NONE or self.project_dir is None:
            return None
        return self.project_dir / value

    def notes_origin(self) -> str:
        """Where `notes_path()` comes from: `project` (the policy), `none` (the policy says no notes) or
        `global` (the plugin's source_path)."""
        value = self.policy().notes_path
        return "global" if not value else ("none" if value == NOTES_NONE else "project")

    def _split(self) -> "tuple[list, list]":
        """(the registered copies built into the graph, the other registered copies), as paths."""
        reg = self.registry()
        built = [reg.directory / name for name, rec in reg.records.items() if rec.build]
        other = [reg.directory / name for name, rec in reg.records.items() if not rec.build]
        return built, other

    def resolve(self) -> SourceSet:
        """The content set (memoized on the file signatures): what extraction, coverage and the specificity
        corpus read. The configured sources, unless the policy builds from registered sources only, then the
        registered copies marked `build` (0.22.0). Named `resolve` — the old name `set()` read as a mutator
        when it is the getter (review-r5)."""
        pol = self.policy()
        built, _other = self._split()
        path = self.notes_path() if pol.build_from_notes else None
        sig = (SourceSet.signature(path, built, exclude=self.evidence_dir), pol.build_from_notes, str(path))
        if self._cache is None or self._cache[0] != sig:
            self._cache = (sig, SourceSet(path, content=built, exclude=self.evidence_dir))
        return self._cache[1]

    def verify(self) -> SourceSet:
        """The verification set (0.21.0): the configured sources, then the text of every registered
        external source. What span checks, the R3 staleness scan, the grounder's evidence views and the
        source digests read. Its `concat` is the content set's, so the projector's specificity corpus is the
        same; a configured source that is not built (0.22.0) is still verified against, as evidence only.
        With nothing registered and the default policy it holds exactly what `resolve()` holds."""
        pol = self.policy()
        built, other = self._split()
        notes = self.notes_path()
        sig = (SourceSet.signature(notes, built + other, exclude=self.evidence_dir),
               self._ecache[0], pol.build_from_notes, str(notes))
        if self._vcache is None or self._vcache[0] != sig:
            self._vcache = (sig, SourceSet(notes, content=built, extra=other, exclude=self.evidence_dir,
                                           path_is_content=pol.build_from_notes))
        return self._vcache[1]

    def text(self) -> str:
        return self.resolve().concat

    def set_path(self, source_path) -> None:
        """Re-point at a new source (and drop the memo) IN PLACE, so a holder of .resolve/.text —
        e.g. the already-wired projector — sees the change without being reconstructed."""
        self.source_path = Path(source_path) if source_path else None
        self._cache = None
        self._vcache = None


def _wire_projector(canon, derived_dir, *, sources, pack_get, metrics_mode) -> Projector:
    """The SINGLE construction site for a Projector's source-corpus + specificity-seed + metrics wiring,
    shared by the writer engine (KGEngine.__init__) and the read-only PreToolUse hook
    (KGEngine.read_only_projector). Routing both through here means a hook-triggered projection computes
    the SAME IDF/specificity gate, spec_betweenness, and R3 stale-verdict scan as the server — it can
    never write a degraded empty-corpus derived layer the server then serves as fresh (finding:
    precontext-bypasses-facade). `sources` is a _SourceResolver; `pack_get` is a ZERO-ARG loader that
    may return None — a callable (not the pack itself) so the hook's common fast path (fresh index →
    kg_context only) never loads the pack at all; the projector evaluates the seeds lambda only inside
    a real projection (review-r6: hook-import-tax — load_pack pulls pydantic+yaml)."""
    # The projector reads the VERIFICATION set (0.21.0): its R3 staleness scan must find a span grounded on a
    # registered external copy, and its source digest must move when one is registered. Its specificity
    # corpus is that set's `concat`, which is the configured sources alone, so the IDF never sees evidence.
    return Projector(canon, derived_dir, metrics_mode=metrics_mode,
                     source_text=sources.text, source_set=sources.verify,
                     specificity_seeds=lambda: dict(getattr(pack_get(), "specificity_seeds", {}) or {}))


def _load_pack_or_none(pack_path):
    """Load the pack at `pack_path`, or None when the path is absent/nonexistent or the pack is
    invalid — a bad pack must DEGRADE (no vocabulary enforcement, no specificity seeds), never crash
    the server or the read-only hook projector (review-r5: this try/except lived in both
    constructors)."""
    if not (pack_path and Path(pack_path).exists()):
        return None
    # Deferred import (review-r6: hook-import-tax): pack.py pulls pydantic (~75ms) + yaml for its
    # schema models; the read-only hook must reach this only when a projection actually needs seeds.
    from .pack import load_pack
    try:
        return load_pack(pack_path)
    except Exception:  # noqa: BLE001 — a bad pack must not crash engine construction
        return None


class EdgeOwnerUnreadable(Exception):
    """Raised by `_owner_of_edge` when no PARSEABLE note owns an edge id but a CORRUPT note textually
    references it — so `kg_ground` can report "node unreadable" (surfacing the corruption to the
    operator) instead of a misleading "edge not found" (review-low). Carries the offending note path."""


class KGEngine:
    """Stateful facade over canon + boundary + projector + reconciler + scrubber."""

    def __init__(self, project_dir, data_dir=None, *, source_path=None, pack_path=None,
                 sensitivity="medium", metrics_mode="structure_only",
                 max_edges_per_kb=DEFAULT_MAX_EDGES_PER_KB):
        self.project_dir = Path(project_dir)
        self.data_dir = Path(data_dir) if data_dir else (self.project_dir / envconfig.DATA_DIRNAME)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        # LAZY layout: Claude Code builds this engine at session start (.mcp.json → main() →
        # build_engine_from_env) in whatever folder the session opened, Burgess used there or not. An eager
        # Canon left an empty canon/ + .git/info/exclude lines in every such folder — and that canon/ then
        # passed the SessionStart reconcile's "is there a project here?" guard, which wrote the reconcile
        # state + checkpoint beside it. The layout is now created by the first WRITE instead
        # (Canon.acquire_lock → ensure_layout, which every canon writer reaches); reads glob a missing
        # canon dir as empty, so a read-only session leaves the project untouched.
        self.canon = Canon(self.project_dir, ensure_layout=False)
        self.reconciler = Reconciler(self.canon)
        # §1.8 grounding-audit log — the forge-detection WRITER half (the reconciler is the reader). A
        # collaborator, not inline, so the crash-safe append/truncate protocol is unit-testable.
        self._audit_log = GroundAuditLog(self.canon.root / GROUND_AUDIT)
        # The configured source: a single file (back-compat), or a DIRECTORY / GLOB of .md/.txt (R4).
        # Resolution + memo live in _SourceResolver, shared verbatim with the read-only PreToolUse hook. It
        # also holds the project's registered external sources (0.21.0, `<project>/evidence/`).
        self._sources = _SourceResolver(source_path, evidence_dir(self.project_dir), self.project_dir)
        # Load the pack BEFORE constructing the projector so its specificity_seeds are wired through the
        # SAME _wire_projector seam the read-only hook uses — no construction-site drift between the two
        # (finding: precontext-bypasses-facade). The resolved PATH is kept alongside the loaded pack so
        # the kg_diverge_* tools can hand the SAME pack to divergence axes resolution instead of it
        # re-reading KG_PACK_PATH from env — which, unset in a dev launch, silently sent the engine and
        # the divergence tools to DIFFERENT domain configs in one process (review-r5: pack split-brain).
        self.pack_path = Path(pack_path) if (pack_path and Path(pack_path).exists()) else None
        self.pack = _load_pack_or_none(self.pack_path)
        # The projector reads source/specificity lazily, once per real reprojection, off the hot path.
        self.projector = _wire_projector(self.canon, self.data_dir / envconfig.DERIVED_DIRNAME,
                                         sources=self._sources, pack_get=lambda: self.pack,
                                         metrics_mode=metrics_mode)
        self.scrubber = Scrubber(sensitivity)
        self._scrub_map: dict[str, str] = {}  # accumulated egress placeholder -> original (§1.9)
        # Serializes the session scrub (the Scrubber's counters + _scrub_map). Since 0.5.0 a whole wave of
        # extractors calls kg_section at once. mcp 1.x runs a sync tool on the event loop, so those calls
        # already arrive one at a time; the lock keeps placeholder numbering and the restore map consistent
        # if a transport ever runs them on threads, where two values could otherwise share a placeholder.
        self._scrub_lock = threading.Lock()
        self.sensitivity = sensitivity
        self.metrics_mode = metrics_mode
        self.max_edges_per_kb = max_edges_per_kb
        # Reason string the last reprojection failed with (None when projection is healthy). Reads serve
        # the existing/empty derived layer with this flag set rather than raising (defense: a projection
        # hiccup degrades a read, it never crashes a tool — see _ensure_projected).
        self._projection_degraded: str | None = None
        # Idempotency: an in-memory LRU of {idempotency_key → kg_write response} so re-sending an
        # identical write (after a lost transport response) is a TRUE no-op that returns the SAME receipt
        # and counts, not a second pass. Bounded by _WRITE_CACHE_MAX; lost on restart, but the
        # payload-derived `receipt` + id-dedup keep a post-restart retry safe regardless (§1.4).
        self._write_cache: "OrderedDict[str, dict]" = OrderedDict()
        # Canon-baseline cache for kg_write (the server-side twin of backend-1/server-16): the MCP path
        # re-parsed the ENTIRE canon once per kg_write call, making a parallel /kg-build wave
        # O(sections × notes). Holds {id: Node} keyed by the projector's cheap dir signature; after a
        # successful write only the touched notes are re-read (their exact post-merge state). Any
        # out-of-band writer — another process, kg_ground/kg_rename/kg_merge, a hand edit — moves the
        # cheap signature and the next call re-parses in full: the same invalidation primitive the
        # projector itself trusts (review-r4: kg_write-reparses-canon-per-call).
        # (cheap-sig, {id: Node}, {note_name: (size, mtime_ns)}) — the stat map lets _refresh_baseline
        # re-read exactly the notes that moved (ours OR a concurrent foreign writer's) so the cached
        # nodes always match the stored signature (review-low: partial-refresh stale-as-fresh).
        self._baseline_cache: "tuple[str, dict[str, Node], dict[str, tuple[int, int]]] | None" = None
        # §9/§15 — NAMED alternate canons (the /kg-perturb "second construction"): lazily-built,
        # cached sub-engines rooted under <project>/.kg/constructions/<slug>/, one per construction
        # name. The PRIMARY canon (`construction=None` everywhere else) is never in this map, so the
        # default write path is byte-for-byte unchanged. See _construction_engine.
        self._constructions: "dict[str, KGEngine]" = {}
        # the ones opened from disk by a read, with nothing written to them by this engine (0.38.32)
        self._constructions_reopened: "set[str]" = set()
        # (file, section_digest) of every section text kg_section served for extraction since this engine
        # started (0.14.1). kg_record_edgeless_section records only a section whose CURRENT text one of these
        # reads served: a record says an extraction read the section and found nothing to write. On 0.14.0
        # the build's orchestrator, which reads no section, offered to record 18 of them itself (field
        # report). Kept in memory like the write cache: after a restart a record waits for a new read.
        self._sections_read: "set[tuple[str, str]]" = set()
        # The same pairs once the read ledger holds their record (0.26.0, `_record_reads_after_write`), so a
        # second kg_write from one section's extractor does not append the same record again.
        self._reads_recorded: "set[tuple[str, str]]" = set()
        # The canon's node ids when kg_section last served each section, by (file, section_digest) (0.30.0): the
        # nodes its extractor could see. A node another extractor wrote after that read is one it could not, and
        # its kg_write compares the two (`_note_twins`). Leads reads count too. Kept in memory like the reads above.
        self._seen_at_read: "dict[tuple[str, str], frozenset[str]]" = {}
        # The edges whose grounder asked kg_ground_item for `known_nodes` (0.35.2): the canon's nodes the span's section
        # names. A rejection's lead to a node the canon does not hold is refused until its grounder has seen them
        # (`nodes-not-asked`), so a lead names the node the graph already has for its concept instead of a new id no
        # build can write it to. Kept in memory like the reads above: after a restart a grounder asks again.
        self._nodes_asked: "set[str]" = set()
        # The pairs `_note_twins` found, `{first, second, found_at}`, for kg_build_plan's `possible_duplicates`.
        self._twins: "list[dict]" = []
        # What the reader of one concept under two names did (0.41.0): the pairs whose passages it has read, the ones it
        # offers (as `_twins`, with `why` and, for two types, `node_type`), and the `since` of each build it finished.
        self._pairs_read: "set[frozenset[str]]" = set()
        self._same: "list[dict]" = []
        self._compared_since: "set[str]" = set()

    # ---- source set (for span verification) — delegate to the shared resolver
    def source_set(self) -> SourceSet:
        """The resolved {basename → text} view over the configured source(s) (R4), memoized off the hot
        path. A single configured file is a one-entry SourceSet, byte-identical to the prior path."""
        return self._sources.resolve()

    def verify_set(self) -> SourceSet:
        """The configured sources plus every registered external copy (0.21.0), memoized: what a span is
        verified against (kg_write, kg_ground) and what kg_ground_item shows evidence from. Extraction and
        coverage keep reading `source_set()`, so a registered source is never extracted into the graph."""
        return self._sources.verify()

    def evidence_registry(self) -> EvidenceRegistry:
        """The project's registered external sources (0.21.0), memoized on the evidence directory."""
        return self._sources.registry()

    def evidence_policy(self) -> Policy:
        """The project's evidence policy (0.22.0, `evidence.Policy`): the defaults when there is none."""
        return self._sources.policy()

    def source_text(self) -> str:
        """The configured source(s) concatenated — feeds the flood-budget size and the projector's IDF
        corpus. Span verification itself is per-file via source_set().verifies, not this blob."""
        return self._sources.text()

    def _source_signature(self) -> str:
        """sha256 of the current source payload (the verification set's `full_concat`: the configured
        sources, then every registered external copy), matching ``projector._source_hash`` — the
        divergence-side twin of the graph advisory's source-change pre-gate (Stage 5, re-examinable
        verdicts). ``""`` when no source is configured. Used to stamp the source a materialized-pin failure
        was fated against, so a later source change can surface it as re-examinable on the brief side
        exactly as the graph side surfaces failed/rejected items, and by the unsupported-pin ledger (0.20.1):
        registering a source moves it, so the pins waiting for new sources come back (0.21.0). With nothing
        registered the payload is the configured concat, so a 0.20.2 ledger record still matches."""
        try:
            payload = self.verify_set().full_concat
            pol = self.evidence_policy()
        except Exception:  # noqa: BLE001 — a source-read hiccup degrades to "" (no signature), never crashes the sync
            return ""
        # A policy that changes what may support (0.22.0) is part of what an item was judged against, so a
        # change to it offers the waiting items again. The default policy adds nothing: a 0.21.0 record matches.
        if payload and not pol.is_default():
            payload += "\n" + pol.fingerprint()
        return hashlib.sha256(payload.encode()).hexdigest() if payload else ""

    @property
    def source_path(self):
        """The configured source Path (or None), backed by the shared resolver. Kept as a settable
        attribute for back-compat: the headless backend reads `.name`, and a test re-points it — the
        setter mutates the resolver in place so the already-wired projector follows."""
        return self._sources.source_path

    @source_path.setter
    def source_path(self, value) -> None:
        self._sources.set_path(value)

    @property
    def notes_path(self) -> "Path | None":
        """The notes this project reads (0.23.0, `_SourceResolver.notes_path`): its policy's own folder, none,
        or the plugin's `source_path`."""
        return self._sources.notes_path()

    @classmethod
    def read_only_projector(cls, project_dir, data_dir, *, source_path=None, pack_path=None,
                            metrics_mode="structure_only", lease_ttl=None) -> Projector:
        """A Projector wired IDENTICALLY to a live engine's (same source corpus + specificity seeds +
        metrics_mode) but over a no-side-effect Canon(ensure_layout=False) — for the read-only PreToolUse
        hook. Goes through the SAME _wire_projector seam as __init__, so the hook can never project a
        degraded (empty-corpus) derived layer the server then serves as fresh (finding:
        precontext-bypasses-facade). The pack is loaded LAZILY, memoized, on first projection — the
        hook fires on every Grep/Glob/Read and its common path (fresh index → kg_context) never needs
        the pack, so it must not pay load_pack's pydantic+yaml import (review-r6: hook-import-tax); a
        missing or bad pack still degrades to no specificity seeds, exactly as __init__ does.
        ``lease_ttl`` shortens the canon lease for callers that can be SIGKILLed mid-projection (the
        hook's 5s cap — review-r4: hook-kill-wedges-windows-writers) — a constructor seam instead of
        the reach-through ``proj.canon.lock.ttl`` mutation the hook used to do (review-r5)."""
        canon = Canon(project_dir, ensure_layout=False)
        if lease_ttl is not None:
            canon.lock.ttl = float(lease_ttl)
        pack_get = functools.lru_cache(maxsize=1)(lambda: _load_pack_or_none(pack_path))
        return _wire_projector(canon, Path(data_dir) / envconfig.DERIVED_DIRNAME,
                               sources=_SourceResolver(source_path, evidence_dir(project_dir), project_dir),
                               pack_get=pack_get, metrics_mode=metrics_mode)

    # ---- tools -----------------------------------------------------------
    def kg_ping(self) -> dict:
        return {"name": "burgess", "version": __version__,
                "metrics_mode": self.metrics_mode, "sensitivity": self.sensitivity,
                "pack_loaded": self.pack is not None}

    def kg_scrub(self, text: str | None = None) -> dict:
        """Egress scrub (§1.9): redact secrets (always) + PII (per sensitivity) with CONSISTENT
        placeholders before any text is handed to a subagent for semantic work. Accumulates the local
        placeholder->original mapping so kg_write can restore spans to the original for the canon (the
        scrub protects the egress, not the local canon). Pass `text` to scrub a snippet, or omit to scrub
        the configured source. Returns the scrubbed text the subagent should see."""
        src = text if text is not None else self.source_text()
        with self._scrub_lock:
            scrubbed, mapping = self.scrubber.scrub(src)
            self._scrub_map.update(mapping)
        # Count what this TEXT holds, not what this call minted. Placeholders are consistent across the
        # session (one per value), and scrub() returns only the pairs it created now, so a section whose
        # values had all been redacted by an EARLIER call came back with ⟦SECRET:1⟧ in its text and
        # `redactions: 0`, which reads as "the scrubbed text is the original" (field report on 0.4.5).
        # A placeholder counts when the session map sends it to another value. Identity entries (a literal
        # ⟦CAT:N⟧ already present in the source prose, mapped to itself so restore leaves it alone —
        # scrub-2/M4) are protection bookkeeping, not redactions, and stay out of the count and categories.
        real = {ph for ph in placeholders_in(scrubbed) if self._scrub_map.get(ph, ph) != ph}
        return {"scrubbed": scrubbed, "redactions": len(real),
                "sensitivity": self.sensitivity,
                "categories": sorted({ph.split(":")[0].strip("⟦") for ph in real})}

    def _restore_fn(self):
        """The §1.9 span-restore: map placeholder spans back to the original before span verification,
        but ONLY when a scrub happened this session (else None — verify the span as written)."""
        return (lambda s: Scrubber.restore(s, self._scrub_map)) if self._scrub_map else None

    def _scrub_error(self, msg) -> str:
        """Scrub a handler's error string (a `{e}` exception interpolation — a corrupt-node parse error
        quoting un-scrubbed canon content, an OSError carrying a vault path) to the SAME §1.9 egress
        standard `kg_scrub` applies, before it is returned to the session. Uses the engine's configured
        sensitivity; never raises (see `_scrub_error_text`)."""
        return _scrub_error_text(msg, sensitivity=self.sensitivity)

    @contextlib.contextmanager
    def _critical_write(self):
        """Mark a multi-file canon-mutation region as CRITICAL for the watchdog: while it is held, a
        handler that overruns the watchdog timeout is granted ONE grace extension before the force-exit,
        so a slow atomic batch (network vault, contended fsync) isn't killed mid-write leaving a
        half-applied rename/merge (review: watchdog-force-exit-mid-multi-file-write). Best-effort — a
        missing/disabled watchdog is a no-op."""
        wd = _WATCHDOG
        if wd is not None:
            wd.begin_critical()
        try:
            yield
        finally:
            if wd is not None:
                wd.end_critical()

    _LOCKED_ERROR = "canon vault is locked by another live session"

    def _try_writer_lease(self) -> bool:
        """Take the single-writer lease with the bounded-BLOCKING acquire — the shared preamble of
        every canon-mutating handler (kg_ground/kg_rename/kg_merge; review-r5: the pattern and its
        rationale were triplicated). Acquire the lease FIRST, then read canon state FRESH under it:
        reading before locking let a concurrent cross-process writer be clobbered by a stale
        in-memory copy (lost update, F17/L5). The lease then stays held across the whole audit +
        write (+ unlink + commit) sequence so the records and their compensating truncate are atomic
        w.r.t. other writers (server-3); write_one/write_nodes re-acquire re-entrantly.
        Bounded-BLOCKING (never try_acquire_lock): a verdict/rename/merge is a WRITER, so brief
        cross-process contention (the detached reconcile worker, a headless backend holding the
        lease for one note) must SERIALIZE cleanly instead of failing outright; the 30s budget stays
        well under the watchdog timeout (review: writers-use-nonblocking-lock). Returns False when
        the vault stays held past the budget — the caller returns its own
        ``{ok: False, error: _LOCKED_ERROR, ...}`` shape."""
        try:
            self.canon.acquire_lock()
            return True
        except RuntimeError:
            return False

    def _commit_paths(self, touched, removed_id: str, message: str) -> None:
        """Best-effort git stage + commit of exactly ONE mutation's paths — shared by kg_rename and
        kg_merge (review-r5: the block was duplicated verbatim, comments included). Stage only the
        rewritten notes + the removed note, never a whole-tree `git add -A` re-scan (server-9), and
        scope the COMMIT to the same pathspec — a bare `git commit` would sweep any externally-staged
        files in the user's project repo into an engine commit (review:
        unscoped-commit-sweeps-staged-index)."""
        from .canon import _git, _git_ok
        if not _git_ok(self.canon.root):
            return
        paths = [str(self.canon.node_path(n.id)) for n in touched]
        paths.append(str(self.canon.node_path(removed_id)))
        _git(self.canon.root, "add", "--", *paths, check=False)
        _git(self.canon.root, "commit", "-m", message, "--allow-empty", "--", *paths, check=False)

    def _canon_baseline(self) -> "dict[str, Node]":
        """The {id: Node} canon baseline for kg_write's dedup/flood seeding, cached on the projector's
        cheap dir signature. The signature is computed BEFORE the parse: if a foreign writer lands
        mid-parse, the stored signature is already stale and the next call re-parses — the failure
        direction is always a redundant re-parse, never a stale baseline served as fresh."""
        stat_map = self.projector._cheap_stat_map()          # one stat sweep feeds both the sig and the map
        sig = self.projector._sig_of_stat_map(stat_map)
        cache = self._baseline_cache
        if cache is not None and cache[0] == sig:
            return cache[1]
        nodes = {n.id: n for n in self.canon.all_nodes()}
        self._baseline_cache = (sig, nodes, stat_map)
        return nodes

    def _refresh_baseline(self, written_ids) -> None:
        """Keep the canon-baseline cache warm after a write WITHOUT re-parsing the whole canon — and
        WITHOUT the previous stale-as-fresh hazard. The old version re-read only the ids WE wrote and
        stored a fresh aggregate signature, so a CONCURRENT foreign writer landing in the window since
        write_nodes released the lease (its note not in `written_ids`) got folded into the signature but
        NOT into `nodes`, and the next _canon_baseline then served that stale cache as fresh (review-low).
        Diff the per-note stat map instead: re-read EVERY note whose (size, mtime) moved since the cache
        was built (ours OR foreign), drop vanished notes — so the cached nodes always match the stored
        signature. `written_ids` is now only an unused hint (the stat diff subsumes it). Any hiccup drops
        the cache; correctness never depends on it (the next call falls back to a full parse)."""
        cache = self._baseline_cache
        if cache is None:
            return
        try:
            _old_sig, nodes, old_map = cache
            new_map = self.projector._cheap_stat_map()
            if new_map == old_map:
                return                                   # nothing moved (e.g. a true no-op write)
            _nid = lambda name: name[:-3] if name.endswith(".md") else name  # noqa: E731 — note file is <id>.md
            for name, st in new_map.items():
                if old_map.get(name) != st:              # changed or newly-appeared note -> re-read it
                    nid = _nid(name)
                    nodes[nid] = self.canon.read_node(nid)
            for name in old_map.keys() - new_map.keys():  # a note that vanished -> drop it
                nodes.pop(_nid(name), None)
            self._baseline_cache = (self.projector._sig_of_stat_map(new_map), nodes, new_map)
        except Exception:  # noqa: BLE001 — cache maintenance must never fail a write
            self._baseline_cache = None

    def _keep_first_passages(self, nodes: dict, existing_edges) -> "list[str]":
        """An edge written again keeps the passage it was first written with (0.23.1): the ids of the edges this
        write added a passage to.

        Through 0.23.0 a later section's write of an edge the canon already held, still unverified, replaced its
        span, so the section that wrote it first lost its coverage, and re-extracting that section only moved the
        loss to the other one (field build of 2026-11-22: Copilot §35, whose only edge §53 had re-written; noted in
        the field since 2026-11-07). Now, when the stored span still verifies, the incoming edge takes the stored
        span, file, confidence and notes, and its own passage is added as an `also stated:` segment
        (`evidence.also_segment`, at most `ALSO_MAX`, `_carry_passages`), which coverage counts. An incoming edge
        with no span never blanks a stored one. Two cases keep the old update, carrying the passages already kept:
        - the same passage written again (the same words, in the same file when both name one) updates the edge,
          its confidence and notes included, as before: an extractor restating its own edge;
        - a stored span that no longer verifies is replaced: the new passage re-anchors the edge, and the kept
          passages that still verify stay beside it."""
        from .evidence import also_passages
        key, same, carry = _passage_key, _same_passage, self._carry_passages

        prev_by_id = {e.id: e for e in existing_edges}
        vs = None
        added: "list[str]" = []
        for node in nodes.values():
            for e in node.edges:
                prev = prev_by_id.get(e.id)
                if (prev is None or prev.epistemic_state != EpistemicState.UNVERIFIED
                        or not (prev.span and prev.span.strip())):
                    continue
                kept = also_passages(prev.notes)
                has_span = bool(e.span and e.span.strip())
                if has_span and same(key(e.span, e.source_file), key(prev.span, prev.source_file)):
                    carry(e, kept)   # the same passage again: the write updates the edge, as it always has
                    continue
                if vs is None:
                    vs = self.verify_set()
                if not vs.verifies(prev.span, prev.source_file):
                    if has_span:     # the stored passage is gone from its file: the new one re-anchors the edge
                        carry(e, [(sp, f) for sp, f in kept if vs.verifies(sp, f)])
                    continue
                incoming = [(e.span, e.source_file or "")] if has_span else []
                for field_name in ("span", "source_file", "provenance", "confidence", "confidence_score",
                                   "authored_by", "notes"):
                    setattr(e, field_name, getattr(prev, field_name))
                if carry(e, incoming):
                    added.append(e.id)
        return added

    @staticmethod
    def _carry_passages(e: Edge, passages) -> bool:
        """Add to `e`'s notes, as `also stated:` segments (`evidence.also_segment`), the passages it does not hold
        yet: never its own span, never an empty one, at most `ALSO_MAX`. Whether the notes grew.

        The one rule two paths keep a passage by: an edge written again while the canon holds it unverified
        (`_keep_first_passages`, 0.23.1), and an edge a merge folds into another that shares its id
        (`_merge_edge_pair`, 0.37.6). Coverage counts every passage kept this way (`_span_groups`)."""
        from .evidence import ALSO_MAX, also_passages, also_segment
        have = [_passage_key(e.span, e.source_file)] + [_passage_key(sp, f) for sp, f in also_passages(e.notes)]
        grew = False
        for span, source_file in passages:
            k = _passage_key(span, source_file)
            if not k[0] or len(have) > ALSO_MAX or any(_same_passage(k, h) for h in have):
                continue
            e.notes = KGEngine._append_note(e.notes, also_segment(span, source_file or ""))
            have.append(k)
            grew = True
        return grew

    @staticmethod
    def _append_note(existing: str, addition: str) -> str:
        """Append `addition` to a notes field with the load-bearing ` | ` separator (the field is later
        parsed/displayed); names the separator once."""
        return (existing + " | " if existing else "") + addition

    @staticmethod
    def _payload_receipt(payload: dict) -> str:
        """A deterministic receipt token for a write payload: a short hash over the SORTED set of
        canonical ids the payload targets AND their content-bearing fields (node label/body/type/axes;
        edge span/notes/confidence/axes). Same payload → same receipt, independent of dedup status or
        process restarts — so a lost transport response is harmless: re-sending the identical payload
        yields the identical `receipt`, and "did my write land?" becomes a cheap retry rather than an
        out-of-band read of the canon dir. Folding the content in (not just the ids) is what lets the
        idempotency replay branch tell a genuine retry (identical content) apart from a same-ids payload
        whose text CHANGED (e.g. a corrected span) — the latter must be processed, not silently replayed
        (review: receipt-id-only-drops-content-correction)."""
        items = []
        for n in (payload or {}).get("nodes") or []:
            n = n or {}
            nid = n.get("id") or n.get("label") or ""
            content = {k: n.get(k) for k in
                       ("label", "body", "node_type", "file_type", "provenance", "authored_by",
                        "epistemic_state", "confidence") if k in n}
            items.append("node:" + slug(str(nid)) + "|"
                         + json.dumps(content, sort_keys=True, ensure_ascii=True, default=str))
        for e in (payload or {}).get("edges") or []:
            e = e or {}
            eid = edge_id(str(e.get("source", "")), str(e.get("relation", "")),
                          str(e.get("target", "")))
            content = {k: e.get(k) for k in
                       ("span", "notes", "note", "confidence", "confidence_score", "provenance",
                        "authored_by", "epistemic_state", "source_file") if k in e}
            items.append("edge:" + eid + "|"
                         + json.dumps(content, sort_keys=True, ensure_ascii=True, default=str))
        digest = hashlib.sha1("\n".join(sorted(items)).encode("utf-8")).hexdigest()
        return f"rcpt_{digest[:16]}"

    # ---- named alternate canons (the /kg-perturb "second construction", §9/§15) ----------
    def _construction_root(self, construction: str) -> Path:
        """On-disk root of a NAMED alternate canon — a SIBLING of the divergence base
        (`<project>/.kg/diverge`) under the gitignored `.kg/` runtime tree (§12 open-q: keep the two
        concerns in separate dirs). `.kg/` is gitignored but DURABLE on disk (it does not delete itself
        between sessions), so session-ephemerality is enforced by `_construction_engine`, which wipes a
        stale root when a session's first section or write of that construction starts a new reading
        (review-fix: M1), never when one is only read (0.38.32)."""
        return self.project_dir / ".kg" / "constructions" / _construction_slug(construction)

    def _new_construction_engine(self, root: Path, source) -> "KGEngine":
        """Build a fresh sub-engine rooted at a construction dir with git COMMITS DISABLED — the dir
        lives under the parent repo's worktree, so a commit would `git add` the ephemeral construction
        canon into the user's tracked history (§9/§15, review-fix: H1). Everything else is the full
        primary write path (boundary → canon → projector)."""
        root.mkdir(parents=True, exist_ok=True)
        eng = KGEngine(root, source_path=source, pack_path=self.pack_path,
                       sensitivity=self.sensitivity, metrics_mode=self.metrics_mode,
                       max_edges_per_kb=self.max_edges_per_kb)
        eng.canon.git_enabled = False  # H1: never commit an ephemeral construction into the parent repo
        return eng

    def _construction_engine(self, construction: str, source=None, *, read: bool = False) -> "KGEngine":
        """Lazily create + cache a `KGEngine` bound to a SEPARATELY-NAMED alternate canon under
        `<project>/.kg/constructions/<slug>/` — the key-free, in-session "second construction" the
        `/kg-perturb` exo move cross-generates against (§9/§15). The PRIMARY canon is never touched;
        this mirrors `divergence/state.py`'s per-name store rule (perturb-fix finding 5).

        The crux (perturb-fix §6.3): it reuses the FULL primary write path — boundary → canon →
        projector — rooted at the alternate dir (git-disabled, H1), so the session's OWN `kg-extractor`
        can populate a second construction with **no API key** (the "LLM is the session" model, §2.2),
        and spans verify against the construction's OWN `source`.

        Session-ephemerality + staleness (review-fix: M1). `.kg/` persists on disk across sessions, so
        the first section or write of a name this session WIPES any stale root left by a dead session —
        making the store genuinely session-fresh rather than silently merging yesterday's structure. A
        same-session re-point to a DIFFERENT `source` (an edited second source under the same name) also
        rebuilds from scratch; re-passing the SAME source (a per-section build wave) keeps the engine and
        its resolver memo. `source=None` is a projection-only resolve — keep the configured source (spans
        are verified + stored at write time, never re-verified; the projector degrades on an empty
        corpus).

        **A read never wipes (0.38.32).** `read=True` (`kg_generate(second_construction=…)`, through
        `_project_construction`) starts no reading: it opens the one on disk as it is, and the first section or
        write after it still starts a new one. Through 0.38.31 the first call of any kind wiped the root, so when
        the engine had started again between the two halves of `/kg-perturb` (a resumed session, a restarted
        server) the step that crosses the two graphs deleted the reading it had come for, then said it was empty
        and asked to build it first (the end-to-end run of 2026-12-31)."""
        name = str(construction)
        eng = self._constructions.get(name)
        if eng is not None and not read and name in self._constructions_reopened:
            eng = None   # opened from disk to be read, never written this session: a new reading starts clean
        if eng is None:
            if name not in self._constructions and len(self._constructions) >= _MAX_CONSTRUCTIONS:
                raise ValueError(
                    f"too many second constructions this session (limit {_MAX_CONSTRUCTIONS}); reuse an "
                    "existing construction name instead of minting new ones")
            root = self._construction_root(name)
            if read:
                self._constructions_reopened.add(name)
            else:
                self._constructions_reopened.discard(name)
                if root.exists():
                    shutil.rmtree(root, ignore_errors=True)  # M1: drop a stale prior-session build
            eng = self._new_construction_engine(root, source)
            self._constructions[name] = eng
        elif source is not None and eng.source_path != Path(source):
            # the second source CHANGED mid-session (an edited doc under the same name): rebuild from
            # scratch so stale nodes/edges from the old source don't merge with the new (M1). Re-pointing
            # the resolver alone would keep the old structure. `source=None` never reaches here, so a
            # projection-only resolve keeps the configured source and the built structure intact.
            root = self._construction_root(name)
            if root.exists():
                shutil.rmtree(root, ignore_errors=True)
            eng = self._new_construction_engine(root, source)
            self._constructions[name] = eng
        return eng

    # The reason kg_write refuses an item that claims the proposal lane: the mirror of kg_propose's
    # `propose-lane-text-claim`, so each write tool refuses the other tool's lane at its own door.
    _WRITE_LANE_HYPOTHESIS = "write-lane-hypothesis"

    @staticmethod
    def _split_write_lane(payload) -> "tuple[object, list[dict]]":
        """``(payload, refused)``: ``payload`` without the items that explicitly claim
        ``provenance=hypothesized``, and one REJECTED detail per item taken out.

        The boundary handles a hypothesized item as a discovery-mechanism PROPOSAL: it stores the item
        with an EMPTY span and runs no span check (contract §5a). That is right for `kg_propose`, and wrong
        when the item reached the text-claim lane: an extractor that marked an edge `hypothesized` (as
        its own contract invited, for a relation "inferred across sentences") had its span dropped and
        never verified, and the edge was ACCEPTED, so the build's span-support guarantee failed with no
        REJECTED or QUARANTINED signal (field report on 0.4.6: 2 of 61 edges, found only because their
        section stayed uncovered). Refusing it here keeps every edge kg_write accepts span-verified, and
        names the fix: re-emit the claim as `inferred` with its verbatim span, or propose it on purpose
        through kg_propose. A payload of any other shape passes through untouched, for validate_payload
        to judge."""
        if not isinstance(payload, dict):
            return payload, []
        refused: "list[dict]" = []
        out = dict(payload)
        for key, kind in (("nodes", "node"), ("edges", "edge")):
            items = payload.get(key)
            if not isinstance(items, list):
                continue
            kept = []
            for it in items:
                if not (isinstance(it, dict) and it.get("provenance") == Provenance.HYPOTHESIZED.value):
                    kept.append(it)
                    continue
                try:
                    rid = (edge_id(it.get("source") or "", it.get("relation") or "", it.get("target") or "")
                           if kind == "edge" else (it.get("id") or slug(it.get("label") or "")))
                except Exception:  # noqa: BLE001 — a malformed item still gets its refusal, just no id
                    rid = None
                refused.append({"kind": kind, "id": rid, "disposition": Disposition.REJECTED.value,
                                "reason": KGEngine._WRITE_LANE_HYPOTHESIS, "retryable": False})
            out[key] = kept
        return out, refused

    def kg_write(self, payload: dict, *, message: str = "kg_write", existing_nodes=None,
                 idempotency_key: str | None = None, construction: str | None = None,
                 source=None, lane: str = "text-claim") -> dict:
        """Validate an extraction payload at the boundary and write accepted/demoted items.

        `existing_nodes` is the canon baseline used for dedup + rate-limit seeding; it defaults to the
        signature-cached parse in `_canon_baseline` (a full parse only when the canon dir actually
        changed out-of-band). The headless backend threads its own incrementally-maintained baseline
        so it doesn't re-parse the entire canon once per section (backend-1/server-16).

        **Idempotency (a lost response is harmless).** The response always carries a deterministic
        `receipt` derived from the payload (`_payload_receipt`). If `idempotency_key` is supplied and was
        seen before in this process WITH THE SAME PAYLOAD (same receipt), the cached response is returned
        VERBATIM with `idempotent_replay: True` — no re-validation, no second write — so a client that
        retries after a dropped transport result gets the IDENTICAL receipt + dispositions instead of a
        confusing all-deduped second pass. If the same key is reused with a DIFFERENT payload (a caller
        contract violation), the new write is NOT silently dropped: it is processed normally and re-caches
        the key (a warning is logged). Validation is never weakened: a mismatching/first-seen key validates
        and writes normally. Idempotency is also intrinsic without a key — kg_write dedups by canonical id,
        so a re-send creates no duplicates regardless (§1.4).

        **Second construction (§9/§15).** `construction` (a name) routes this SAME key-free, span-verified
        write to a separately-named alternate canon (`_construction_engine`) instead of the primary one,
        and `source` names the second source document the spans are verified against. This is how
        `/kg-perturb` builds its exo "second construction" in-session with no API key. `construction=None`
        (every other caller) is the unchanged primary-canon path.

        **The text-claim lane (0.5.1).** `lane="text-claim"`, the default and the only lane the MCP tool
        exposes, refuses any item that claims `provenance=hypothesized` (REJECTED,
        `write-lane-hypothesis`, see `_split_write_lane`) and writes the rest, so every edge it accepts
        carries a verified span. `kg_propose` alone passes `lane="proposal"`, after forcing its items
        into that lane."""
        if lane not in ("text-claim", "proposal"):
            raise ValueError(f"unknown write lane {lane!r}: use 'text-claim' (kg_write) or 'proposal' "
                             "(kg_propose)")
        if construction:
            # Route to the named alternate canon's own engine — full boundary → canon → projector,
            # rooted elsewhere. The sub-engine computes its own baseline (never the primary's
            # existing_nodes) and uses its own idempotency cache.
            return self._construction_engine(construction, source).kg_write(
                payload, message=message, idempotency_key=idempotency_key, lane=lane)
        if source is not None:
            # `source` only names the second construction's own source; without `construction` it would be
            # silently dropped (the primary source is fixed at startup). Refuse loudly rather than no-op on
            # a caller that thinks it is re-pointing the primary source (review-fix: L3/server-5).
            raise ValueError("`source` is only valid together with `construction` (it names the second "
                             "construction's source document); omit it for a primary-canon write")
        refused: "list[dict]" = []
        if lane == "text-claim":
            payload, refused = self._split_write_lane(payload)
        receipt = self._payload_receipt(payload)
        if idempotency_key:
            cached = self._write_cache.get(idempotency_key)
            if cached is not None:
                if cached.get("receipt") == receipt:
                    self._write_cache.move_to_end(idempotency_key)
                    # Deep-copy so the replayed receipt's nested `dispositions`/`details`/`written_nodes`
                    # do NOT alias the cached objects — a caller mutating a replay can't corrupt the cache.
                    return {**copy.deepcopy(cached), "idempotent_replay": True}
                # same key, DIFFERENT payload: a caller error. Don't replay a stale receipt and silently
                # drop this write — process it normally (it re-caches the key below).
                logger.warning("idempotency_key %r reused with a different payload; processing the new "
                               "write instead of replaying the cached receipt", idempotency_key)
        # if egress scrubbing happened this session, restore placeholder spans to the original before
        # span verification, and store the original in the canon (§1.9).
        restore = self._restore_fn()
        if existing_nodes is None:
            # cached parse keyed on the canon dir signature (see _canon_baseline) — a wave of
            # kg_write calls re-parses only the notes each write touched, not the whole canon.
            existing_nodes = list(self._canon_baseline().values())
        existing_edges = [e for n in existing_nodes for e in n.edges]
        # Deferred import (review-r6: hook-import-tax): boundary pulls pydantic (~75ms), which only
        # this write path needs — the read-only PreToolUse hook imports this module on every
        # Grep/Glob/Read and must not pay for it. Same pattern as generate/advisory_geometry/export.
        from .boundary import merge_results_into_nodes, validate_payload
        # Spans verify against the configured sources AND the registered external copies (0.21.0), so a
        # counter-edge quoting a registered paper is span-present like any other; the flood budget stays
        # sized on the configured corpus (`source_text`).
        results = validate_payload(payload, pack=self.pack, source_text=self.source_text(),
                                   sources=self.verify_set(),
                                   existing=existing_edges,
                                   existing_node_ids={n.id for n in existing_nodes},
                                   restore=restore, max_edges_per_kb=self.max_edges_per_kb)
        nodes = merge_results_into_nodes(results)
        # 0.37.7: the passages as this write sent them, taken before `_keep_first_passages`. That gives a claim the
        # canon holds unverified the span it was first written with, in place, so after it the claim's span names
        # the section that wrote it first, not the one this extraction read.
        sent = self._write_spans(results)
        also_stated = self._keep_first_passages(nodes, existing_edges)
        # The NEW notes this write creates untyped (0.6.1): a node an edge names that the payload does not
        # declare and the canon does not hold yet becomes a placeholder, with no node_type and no body. It
        # used to happen silently; in one field build (0.6.0) `camel` landed that way, and two later
        # extractors refused to link to an untyped node. Reported, the extractor can declare it at once.
        declared = {r.item.id for r in results if r.kind == "node" and r.written}
        known_ids = {n.id for n in existing_nodes}
        placeholders = sorted(nid for nid in nodes if nid not in declared and nid not in known_ids)
        with self._critical_write():
            info = self.canon.write_nodes(list(nodes.values()), message=message) if nodes else None
        rolled_back = bool(info and info.rolled_back)
        summary: dict = {d.value: 0 for d in Disposition}
        for r in results:
            summary[r.disposition.value] += 1
        # CONTRACT (F10/M4): the dispositions summary and written_nodes are built from PRE-write
        # ValidationResults; if the batch ROLLED BACK nothing persisted. Re-bucket the would-have-been
        # ACCEPTED/DEMOTED counts into a `rolled_back` bucket and empty written_nodes so the payload can
        # never contradict `rolled_back: True`. Backend consumers: when rolled_back is True,
        # written_nodes is [] and the accepted/demoted counts must NOT be trusted/accumulated.
        written = list(nodes)
        if rolled_back:
            summary["rolled_back"] = sum(summary.get(d, 0) for d in PERSISTED_DISPOSITIONS)
            for d in PERSISTED_DISPOSITIONS:
                summary[d] = 0
            written = []
        else:
            # keep the canon-baseline cache warm: fold the just-written notes back in (their exact
            # post-merge state) so the NEXT kg_write skips the full canon re-parse. A rollback restored
            # files (mtimes moved), so its stale cache self-invalidates via the signature instead.
            if written:
                self._refresh_baseline(written)
        out = {
            "dispositions": summary,
            "details": [{"kind": r.kind, "id": getattr(r.item, "id", None), "disposition": r.disposition.value,
                         "reason": r.reason, "retryable": r.retryable} for r in results],
            "written_nodes": written,
            "rolled_back": rolled_back,
            # scrub like every sibling error-return (883/926/1065/1113/1218/1276): info.error is str(e)
            # of the canon write fault and can embed an absolute vault path; the _tool_result envelope
            # only scrubs RAISED exceptions, never a returned dict, so an unscrubbed path would cross the
            # §1.9 egress boundary (review-r7).
            "error": (self._scrub_error(info.error) if rolled_back else None),
            "receipt": receipt,
        }
        if placeholders and not rolled_back:
            out["placeholders"] = placeholders
        if also_stated and not rolled_back:
            # edges already in the canon this write gave another passage, keeping the first (0.23.1)
            out["also_stated"] = also_stated
        placed = [{"id": r.identity, "source_file": r.placed} for r in results if r.placed and r.written]
        if placed and not rolled_back:
            # claims that named no file among the sources, each with the one file that holds its span (0.38.32)
            out["placed"] = placed
        if refused:
            # the lane refusals lead the details, and count as REJECTED, exactly as kg_propose folds its own
            out["details"] = refused + out["details"]
            out["dispositions"][Disposition.REJECTED.value] += len(refused)
            out["refused_hypotheses"] = len(refused)
        if lane == "text-claim" and not rolled_back:
            # 0.26.0: an extraction's write records the text of the sections it read (`_record_reads_after_write`),
            # by the passages it sent (0.37.7)
            self._record_reads_after_write(sent)
            # 0.30.0: and compares the nodes it created with those written since its section was read
            self._note_twins(sent, nodes, existing_nodes)
            # 0.38.32: and keeps the passages it sent for claims already judged on another one
            restated = self._note_restated(results, existing_edges)
            if restated:
                out["restated"] = restated
        # Cache the response under the idempotency key (bounded LRU) so an exact retry replays it verbatim.
        # Do NOT cache a rolled-back batch: a rollback is a transient failure (e.g. an I/O error), and a
        # retry should be allowed to actually write, not replay the failure.
        if idempotency_key and not rolled_back:
            # Snapshot a deep copy so the returned `out` (which the caller may mutate) and the cached
            # receipt never share nested structures.
            self._write_cache[idempotency_key] = copy.deepcopy(out)
            self._write_cache.move_to_end(idempotency_key)
            while len(self._write_cache) > _WRITE_CACHE_MAX:
                self._write_cache.popitem(last=False)
        return out

    def kg_propose(self, payload: dict, *, message: str = "kg_propose",
                   construction: str | None = None, source=None) -> dict:
        """Write hypothesized candidates through the boundary (PLAN Stage 1: the propose lane).

        A thin, explicit alias over `kg_write` that keeps the two write lanes legible at the call site:
        every item is forced to `provenance=hypothesized`, and any item that arrives explicitly claiming
        a text-claim provenance (`span-present`/`inferred`) is REFUSED with reason `propose-lane-text-claim`
        rather than silently re-lanned — text claims belong on `kg_write`, proposals belong here. The
        accepted items then transit the SAME boundary (`validate_payload`), so the hypothesized-lane rules
        (no span required, forged verdicts demoted, failure-collapse quarantined, pack vocabulary enforced)
        apply uniformly.

        `construction`/`source` route the propose lane to a named alternate canon exactly like `kg_write`
        (§9/§15), for writing hypothesized edges into a second construction; `construction=None` is the
        unchanged primary-canon path.

        An edge may carry `passage` (0.19.0): the `{"span", "source_file"}` an ensemble candidate came with,
        where a second construction read the edge. It is not the proposal's span. When the span verifies
        against a configured source (placeholders restored first, `MIN_SPAN_CHARS` met), the proposal's notes
        open with it (`groundplan.with_passage`), and `kg_ground_item` later shows the grounder that passage;
        otherwise nothing is kept. Either way the edge is written as any proposal is, and `passages` reports
        `recorded` ids and `not_recorded` ones with the reason. Only the engine opens notes with a passage:
        one an item's own notes open with is dropped (`_take_passage`)."""
        if construction:
            return self._construction_engine(construction, source).kg_propose(payload, message=message)
        if source is not None:
            raise ValueError("`source` is only valid together with `construction` (it names the second "
                             "construction's source document); omit it for a primary-canon propose")
        payload = dict(payload or {})
        refused: list[dict] = []
        passages: dict = {"recorded": [], "not_recorded": []}
        offered = False

        def _lane(items, kind):
            nonlocal offered
            kept = []
            for it in (items or []):
                it = dict(it or {})
                passage = it.pop("passage", None) if kind == "edge" else None
                offered = offered or passage is not None
                prov = it.get("provenance")
                if prov in (Provenance.SPAN_PRESENT.value, Provenance.INFERRED.value):
                    refused.append({"kind": kind,
                                    "id": it.get("id") or it.get("source") or it.get("label"),
                                    "disposition": Disposition.REJECTED.value,
                                    "reason": "propose-lane-text-claim", "retryable": False})
                else:
                    it["provenance"] = Provenance.HYPOTHESIZED.value  # force the lane
                    if kind == "edge":
                        self._take_passage(it, passage, passages)
                    kept.append(it)
            return kept

        clean = {"nodes": _lane(payload.get("nodes"), "node"),
                 "edges": _lane(payload.get("edges"), "edge")}
        if "complete" in payload:
            clean["complete"] = payload["complete"]
        out = self.kg_write(clean, message=message, lane="proposal")
        # fold the call-site refusals into the same response shape kg_write returns
        out["details"] = refused + out["details"]
        out["dispositions"][Disposition.REJECTED.value] = (
            out["dispositions"].get(Disposition.REJECTED.value, 0) + len(refused))
        out["propose_lane"] = True
        out["refused_text_claims"] = len(refused)
        if offered:
            out["passages"] = passages
        return out

    def _take_passage(self, item: dict, passage, passages: dict) -> None:
        """Open a proposed edge's notes with the passage it was handed, when that passage holds in a configured
        source (0.19.0); record the outcome in ``passages``. The item's own notes lose any passage segment they
        open with first, so the one a grounder is shown is always one this check let through."""
        from .groundplan import with_passage, without_passage

        if item.get("notes"):
            item["notes"] = without_passage(str(item["notes"]))
        if passage is None:
            return
        try:
            rid = edge_id(str(item.get("source") or ""), str(item.get("relation") or ""),
                          str(item.get("target") or ""))
        except Exception:  # noqa: BLE001 — a malformed edge still gets its outcome, just no id
            rid = None
        span = passage.get("span") if isinstance(passage, dict) else None
        name = passage.get("source_file", "") if isinstance(passage, dict) else None
        if not (isinstance(span, str) and span.strip() and isinstance(name, str)):
            passages["not_recorded"].append({"id": rid, "reason": "passage-malformed"})
            return
        restore = self._restore_fn()
        check = restore(span) if restore else span
        sources = self.source_set()
        if not sources.verifies(check, name):
            passages["not_recorded"].append({"id": rid, "reason": "passage-not-in-source"})
            return
        if len(normalize_text(check).replace(" ", "")) < MIN_SPAN_CHARS:
            passages["not_recorded"].append({"id": rid, "reason": "passage-too-short"})
            return
        held = SourceSet._key(name) if sources.has_file(name) else (sources.files_containing(check) or [""])[0]
        item["notes"] = with_passage(item.get("notes"), check, held)
        passages["recorded"].append(rid)

    def kg_ground(self, target_id: str, verdict: str, *, by: str = "agent", kind: str = "edge",
                  note: str = "", support_span: str = "", support_note: str = "", lead: str = "",
                  refuted_by: str = "") -> dict:
        """Apply a grounding verdict (the ONLY path that may set a verdict state). Stamps the verdict
        and appends an audit record so the reconciler treats the transition as legitimate (§1.8).

        **Promotion of a hypothesis requires support (PLAN Stage 8 / §1.2-3).** A `hypothesized` edge
        may become `grounded` ONLY when a grounder supplies support, which UPGRADES its provenance:
        `support_span` (a verbatim substring of the source) → `span-present`; `support_note` (an external
        citation, no span) → `inferred`. Without either, grounding a hypothesis to `grounded` is refused
        with `hypothesis-needs-support` — generated ideas become grounded knowledge only by earning it.
        The same gate applies to a hypothesized NODE (a compression node / primitive from the propose
        lane): it too earns grounding only with support, restated into the node body (a Node has no span
        field). `support_*` are ignored for non-hypothesized items and for any verdict other than `grounded`.
        A hypothesized edge into a node in a non-live state (rejected, failed, obsolete) is not promoted:
        `hypothesis-into-non-live-node`, naming the node and its state (0.17.1). The node's verdict settles
        its star, so such an edge is rejected instead.

        `note` is appended to an EDGE's `notes`. A Node has no notes field, so for `kind='node'` the note
        is added to the node's body as the paragraph `verdict (<state>): <note>` (0.16.1; through 0.16.0
        it was ignored).

        `lead` (0.9.0) goes with a `rejected` edge: the edge its span does state instead, typed
        `<head-id> <relation> <tail-id>` (`groundplan.parse_lead`), which `/kg-build --leads` later has an
        extractor write. It is appended to the notes as `lead: <head> <relation> <tail>`, after `note`. A
        lead that is malformed, names a relation the pack does not declare, joins a node to itself, or
        repeats the rejected edge is refused before any state change, like an unsupported promotion. So
        is a lead on an edge with no span, such as a proposal (0.18.0): `--leads` writes a lead from the
        rejected edge's span, and that edge has none.
        A lead belongs to the rejection that recorded it (0.11.1): a verdict that changes the edge's state
        and records no lead of its own withdraws the lead the notes hold, by appending `lead: none` after
        `note`, and returns it as `lead_withdrawn`.

        A verdict that leaves an edge's state where it was (0.10.2) re-confirms it: `verdict_by` and
        `verdict_at` keep saying who put the edge in that state and when, while `note` and `lead` are
        appended and the audit log records the re-verdict at its own time. `kg_ground_plan` reads
        `verdict_at` as when a claim was grounded, so a re-confirmed claim does not reopen a hub.

        **A claim whose passage left its file (0.27.0, `_span_gone`).** An edge with a span of its own, whose file
        is among the sources but no longer holds that span (a sentence deleted or rewritten), is judged again on
        the text as it reads now, with two answers:
        - `grounded` with `support_span`, the passage that states it now. Its span moves there, and its
          `source_file` to the file of the graph's own sources that holds the passage, its own file first. The old
          span stays in the notes as a `span was:` segment. A grounded claim keeps its `verdict_at`, as any
          re-confirmation does. A rejected claim judged again because its file changed (0.22.4) and grounded on
          a passage moves the same way; it may also be rejected again, and stays negative memory. Without a passage the verdict is refused (`span-gone-needs-passage`). The passage
          must lie in a file the graph is built from (`passage-not-in-built-sources`), and the moved claim must
          rest on usable support, as any grounding must.
        - `obsolete`, superseded: the claim leaves live topology, is not negative memory, and stays in the canon.
          It is refused on an edge whose span still verifies (`obsolete-span-still-present`), on one with no
          passage of its own (`obsolete-needs-a-span`), and on a rejected or failed claim
          (`obsolete-not-for-negative-memory`). Since 0.28.3 it also waits for one request of its grounder's
          (`kg_ground_item` with `terms`, ranked over the claim's file) against the sources as they are, and is
          refused with `terms-not-asked` until then, unless a move of the claim is held for a second grounder
          (`_obsolete_terms_not_asked`): a sentence rewritten in other words shares none of the words the
          grounder's view is ranked by.
        A live claim whose passage is gone is never rejected (`span-gone-not-rejected`). One whose file is not
        among the sources (moved, renamed, another notes folder) gets no verdict but `failed`
        (`span-file-not-among-sources`). Nodes are unchanged.

        **Levels of sources (0.21.0 external sources; 0.22.0 every source, under the project's policy).** Spans
        verify against the configured sources and the registered external copies, and the level decides only
        what may be used:
        - support (a promotion span, or the support of an edge being grounded) must lie in a usable source: at
          or above the policy's `required_level` (4 by default), neither unfiltered, retracted nor superseded.
          The notes have a level too (`notes_level`, 4 unless set per file). When every file that holds it is
          unusable the verdict is refused with `support-not-usable`, naming the file, its level and why. A
          promotion records the usable file of the highest level that holds its span.
        - an edge that carries its span can be grounded on another passage (0.22.0): `support_span` from a
          usable source, recorded in the notes as a `support:` segment beside the span it was extracted from.
        - `failed` names its refutation in `refuted_by`, the id of the counter-edge (`attacked_by`,
          `confounded_by` or `collapses_into`, touching the claim) whose span refutes it, and is required
          once any external source is registered: the engine must know where the refuting span lies. The
          level is a veto, never the winner (`evidence.failed_veto`): an unusable source refutes nothing;
          the configured sources and an external source never fail each other (`failed-across-own-and-
          external`: the counter-edge stands as a visible dispute, and the user corrects the note); a lower
          level cannot fail a higher one (`failed-by-lower-level`). The id is appended to the notes as
          `refuted by: <id>`.
        - a `support_note` promotion is recorded as `citation (unchecked): <note>`: the engine cannot check
          it. Registering the source and citing its span is how such support becomes checkable.

        **A grounded claim judged again on request (0.31.0, `kg_rejudge`, `_rejudge_gate`).** An edge the user asked
        to have judged again takes the verdict today's rules give it. `grounded` re-confirms it, as any
        re-confirmation does: its state, its verdict time and its lead stay. `rejected`, and `unverified` with a note
        when today's rules would leave it waiting for a source (`_withdraw_edge`), are held for a second grounder,
        because they overturn a verdict another grounder gave: nothing changes but the hold. The second grounder's
        same verdict applies it; its `grounded` declines it, and the grounding stands. When the two overturn it
        differently, one rejecting and one withdrawing, the withdrawal applies: both found that the grounding does
        not stand, and of the two only a withdrawal is undone by a new source. Each outcome adds a `judged again on
        request (0.31.0)` segment to the notes.

        **A rejected claim judged again on request (0.32.0, `_rejudge_rejected_gate`).** `rejected` re-confirms it:
        its state and its verdict time stay, and its lead is the re-judge's own (a lead given replaces the old one,
        none withdraws it). `grounded` is held for a second grounder, because it overturns another grounder's
        rejection; the second grounder's `grounded` applies it (a new verdict time, the old lead withdrawn), and its
        `rejected` declines it. `unverified` is refused: a rejection is never lifted to unverified (§1.7). Each
        outcome adds a `judged again on request (0.32.0)` segment to the notes.

        **A rejected claim stated elsewhere in its file (0.33.0, `_rejected_move`).** `grounded` with a `support_span`
        that lies in the claim's own file and does not hold its span moves the claim's span to that passage, and the
        old one stays in the notes as a `span was:` segment, as a gone claim's does. It overturns another grounder's
        rejection on a passage that grounder never judged, so it is held for a second grounder (`_hold_move`; on
        request, the 0.32.0 hold carries the passage), who confirms it by grounding the claim on the held passage
        (any other grounding is refused, `move-held-needs-passage`) or declines it with `rejected`. A passage that
        holds the claim's span (the span and the sentence next to it), and one of another file, keep the rules they
        had. `kg_ground_item` shows such a claim the text its file gained since its rejection (`since_rejection`)."""
        # Strip/normalize inputs like kg_rename/kg_merge do, so a stray-whitespace verdict (" grounded ")
        # isn't mis-classified as invalid and a stray-whitespace `kind` is canonicalized before dispatch.
        verdict = verdict.strip().lower()
        if verdict == EpistemicState.UNVERIFIED.value:
            # not a verdict state: the withdrawal of a grounding, with its own narrow gate: a pin's (0.24.7), or a
            # claim's judged again on request (0.31.0)
            if (kind or "").strip() == "edge":
                return self._withdraw_edge(target_id, note, by)
            return self._withdraw_support(target_id, kind, note, by)
        if verdict not in VALID_VERDICTS:
            return {"ok": False, "error": f"invalid verdict {verdict!r}"}
        # `kind` selects the dispatch branch; reject anything outside {node,edge} up front (mirroring the
        # verdict clamp) so a typo'd `kind` (e.g. 'Node', 'edges', '') can't fall through the else into the
        # edge path and surface a misleading 'edge not found' for what was meant as a node verdict.
        kind = kind.strip()
        if kind not in ("node", "edge"):
            return {"ok": False, "error": f"invalid kind {kind!r}; expected node|edge"}
        triple = None
        if lead and lead.strip():
            from .groundplan import parse_lead
            if kind != "edge" or verdict != "rejected":
                return {"ok": False, "error": "a lead goes with a rejected edge: the edge its span does state "
                                              "instead"}
            if self.pack is None:
                return {"ok": False, "error": "a lead needs the pack's relations, and no pack is loaded"}
            triple, problem = parse_lead(lead, self.pack.edge_types)
            if problem:
                return {"ok": False, "error": f"lead: {problem}"}
        # `by` is provenance, not a free-text field: clamp to the known actors so a stray value can't
        # masquerade as a verdict author (the MCP tool surface already pins this to "agent").
        by = by if by in VALID_ACTORS else "agent"
        state = EpistemicState(verdict)
        promoted_to = None
        withdrawn = None   # the lead this verdict withdraws (0.11.1): edge verdicts only
        confirming = None  # the held verdict this one confirms (0.24.6), or None
        rejudged = None    # what a claim judged again on request makes of this verdict (0.31.0): edge verdicts only
        reanchor, moved_from = None, ""   # a gone claim's new passage and its old file (0.27.0): edge verdicts only
        from .groundplan import item_signature
        # Lease-first read-modify-write; the full rationale (F17/L5, server-3,
        # writers-use-nonblocking-lock) lives once on _try_writer_lease.
        if not self._try_writer_lease():
            return {"ok": False, "error": self._LOCKED_ERROR}
        try:
            if kind == "node":
                # Canonicalize the node id like kg_rename/kg_merge (`slug`) so a non-canonical id doesn't
                # yield a false "node not found". Edge ids already arrive canonical from reads, so the edge
                # branch below deliberately does NOT slug `target_id`.
                target_id = slug(target_id)
                if not self.canon.exists(target_id):
                    return {"ok": False, "error": "node not found"}
                try:
                    node = self.canon.read_node(target_id)  # corrupt/invalid-UTF-8 note → structured error (F13/L1)
                except Exception as e:  # noqa: BLE001 — surface as a structured error, not an MCP exception
                    return {"ok": False, "error": self._scrub_error(f"node unreadable: {e}")}
                corroboration = None
                sig_before = item_signature("node", node)   # what a request or a hold was made against
                # The level veto on a refutation (0.21.0), decided before any state change like every gate here.
                if state == EpistemicState.FAILED:
                    refusal = self._failed_refusal("node", node, refuted_by)
                    if refusal:
                        return {"ok": False, **refusal}
                # the hypothesized→grounded promotion gate applies to NODES too: kg_operate writes
                # hypothesized compression nodes/primitives via the propose lane, so a generated node must
                # earn grounding with support, not become grounded knowledge for free (mirrors the edge
                # gate; decided BEFORE any state change so a refusal leaves the node untouched).
                if node.provenance == Provenance.HYPOTHESIZED and state == EpistemicState.GROUNDED:
                    promoted_to, err = self._promote_hypothesis_node(node, support_span, support_note)
                    if err:
                        return {"ok": False, **err} if isinstance(err, dict) else {"ok": False, "error": err}
                # Support found after the grounder's own search is held for a second grounder (0.24.6), decided
                # after the support checks and before any state change: nothing is written but the hold.
                from .groundplan import DIVERGE_MARK
                gate = self._hold_or_confirm("node", node.id, sig_before, state, support_span, support_note, note,
                                             refuted_by=refuted_by, pin=DIVERGE_MARK in (node.body or ""))
                if gate is not None and "confirming" not in gate:
                    return gate
                confirming = gate.get("confirming") if gate else None
                frm = node.epistemic_state.value
                node.epistemic_state = state
                if state == EpistemicState.FAILED and refuted_by.strip():
                    node.body = self._append_body(node.body, REFUTED_BY_MARK + refuted_by.strip())
                # A node verdict keeps its note (0.16.1). A Node has no notes field, so the note goes in
                # the body, after any support the promotion put there, as the paragraph
                # `verdict (<state>): <note>`. Canon keeps a judged node's body when the node is written
                # again, so the note lasts as an edge's notes do. Through 0.16.0 the note was ignored for
                # a node: the field kg-ground of 2026-11-14 rejected two generated compression nodes with
                # a reason each, and both reasons were lost.
                if note and note.strip():
                    node.body = self._append_body(node.body, f"verdict ({verdict}): {note.strip()}")
                if confirming:
                    node.body = self._append_body(node.body, f"verdict ({verdict}): "
                                                             f"{self._confirmation_line(confirming)}")
                key = f"node:{node.id}"
            else:
                try:
                    node = self._owner_of_edge(target_id)
                except EdgeOwnerUnreadable as e:
                    return {"ok": False, "error": self._scrub_error(f"node unreadable: {e}")}
                if node is None:
                    return {"ok": False, "error": "edge not found"}
                edge = next(e for e in node.edges if e.id == target_id)
                sig_before = item_signature("edge", edge)   # what a request or a hold was made against
                if triple and edge_id(*triple) == edge.id:  # decided before any state change, like the gate below
                    return {"ok": False, "error": "lead: it repeats the edge being rejected"}
                # A lead is written from the rejected edge's span (`_lead_section`), so an edge with none, a
                # proposal, has no passage to give it (0.18.0). Through 0.17.1 such a lead was taken and then
                # sat in `/kg-build --leads`'s `leads_unlocated`, told its span had left the source. Since
                # 0.18.0 a grounder reads a proposal against the passages where its ends meet, so it may well
                # find another relation stated there, and the note is where that goes.
                if triple and not (edge.span and edge.span.strip()):
                    return {"ok": False, "error": "lead: this edge has no span, so /burgess:kg-build --leads "
                                                  "would have no passage to write the lead from. Reject it "
                                                  "without a lead, and name in the note the edge the passage "
                                                  "states"}
                # A lead to a node the canon does not hold (0.35.2): its grounder must first have seen the nodes the
                # span's section names (kg_ground_item's `known_nodes`), so that it names the node the graph already
                # has for the concept instead of a new id. A lead to a new id for a concept the canon holds is one no
                # build writes as given: its extractor reuses the node, and the relation may then be one the graph
                # holds with a verdict, which is quarantined, so the lead stays pending for good (field, 2026-12-04).
                # The lead a held rejection already carries passed this check when its first grounder gave it.
                if triple and edge.id not in self._nodes_asked:
                    from .groundplan import parse_lead as _parse_lead
                    known = self._canon_baseline()
                    missing = [x for x in (triple[0], triple[2]) if x not in known]
                    held = (self._open_holds().get(("edge", edge.id)) or {}).get("lead") or ""
                    if missing and (not held or _parse_lead(held, self.pack.edge_types)[0] != triple):
                        return {"ok": False, "error": "nodes-not-asked", "missing": missing,
                                "hint": ("this lead names a node the canon does not hold. Ask "
                                         "kg_ground_item(target_id, known_nodes=true) for the canon's nodes the "
                                         "span's section names, and name the one that names the concept the span "
                                         "states; a new id only when none of them does")}
                # The level veto on a refutation (0.21.0): where the refuting span lies decides whether this
                # claim may be stamped failed at all.
                if state == EpistemicState.FAILED:
                    refusal = self._failed_refusal("edge", edge, refuted_by)
                    if refusal:
                        return {"ok": False, **refusal}
                # A claim whose passage left its file (0.27.0, `_span_gone`). Its verdict is judged again on the
                # text as it reads now, with two answers: grounded on the passage that states it now, which moves
                # its span there (`_reanchor`), or obsolete, superseded, which leaves live topology without
                # becoming negative memory. A rejection would be permanent negative memory for a sentence the user
                # edited, and would bar the claim if the sentence came back, so a live claim whose passage is gone
                # is never rejected; a refutation (failed) is about the claim, not its passage, and stays open. A
                # claim whose file is not among the sources is not judged at all: a moved file or another notes
                # folder looks the same as every sentence of a file deleted at once. Through 0.26.0 a gone span
                # was grounded again without a passage, rejected by its grounder as not in the source, and
                # `obsolete` was accepted on any edge.
                vs_now = self.verify_set()
                lane = self._span_gone(edge, vs_now)
                reanchor = None
                live_claim = edge.epistemic_state in (EpistemicState.GROUNDED, EpistemicState.UNVERIFIED,
                                                      EpistemicState.OBSOLETE)
                if state == EpistemicState.OBSOLETE:
                    refusal = self._obsolete_refusal(edge, lane) or self._obsolete_terms_not_asked(edge, sig_before)
                    if refusal:
                        return {"ok": False, **refusal}
                elif lane == "unplaced" and live_claim and state != EpistemicState.FAILED:
                    return {"ok": False, **self._unplaced_refusal(edge)}
                elif lane == "gone" and state == EpistemicState.REJECTED and live_claim:
                    return {"ok": False, "error": "span-gone-not-rejected",
                            "hint": "this claim's span left its file, and a rejection is permanent negative "
                                    "memory: ground it on the passage that states it now (support_span), or "
                                    "mark it obsolete with a note on what the text says now"}
                elif lane == "gone" and state == EpistemicState.GROUNDED:
                    # whatever the state it comes from: a rejected claim a source changed under (0.22.4), judged
                    # again and grounded on a passage of its file, moves to that passage too
                    reanchor, problem = self._reanchor(edge, support_span, vs_now)
                    if problem:
                        return {"ok": False, **problem}
                # A rejected claim grounded on another passage of its own file (0.33.0, `_rejected_move`): its span moves
                # there, and the grounding is held for a second grounder (below), who confirms it by citing the held
                # passage. Through 0.32.0 such a grounding left the span on the passage judged not to state the claim,
                # with the new one beside it as support, and applied at once.
                move, open_hold = None, None
                if state == EpistemicState.GROUNDED and lane is None and edge.epistemic_state == EpistemicState.REJECTED:
                    move, problem = self._rejected_move(edge, support_span, vs_now)
                    if problem:
                        return {"ok": False, **problem}
                    open_hold = self._open_holds().get(("edge", edge.id))
                    refusal = self._held_move_refusal(edge, open_hold, move) if open_hold is not None else None
                    if refusal:
                        return {"ok": False, **refusal}
                    if move is not None:
                        reanchor = move
                # Support counts only from a usable source (0.21.0; since 0.22.0 under the project's policy, for
                # every source). A promotion is checked inside its gate below. An edge that already carries its
                # span may be grounded on another passage instead (0.22.0): a `support_span` from a usable
                # source, recorded beside the span it was extracted from. Under a strict policy that is how a
                # claim the notes state is verified by a reviewed source. A gone claim's `support_span` is the
                # passage it moves to instead, checked above.
                corroboration = None
                if (state == EpistemicState.GROUNDED and edge.provenance != Provenance.HYPOTHESIZED
                        and reanchor is None):
                    if support_span and support_span.strip():
                        restore = self._restore_fn()
                        check = restore(support_span) if restore else support_span
                        vs = self.verify_set()
                        if not vs.verifies(check):
                            return {"ok": False, "error": "support-span-not-in-source"}
                        if len(normalize_text(check).replace(" ", "")) < MIN_SPAN_CHARS:
                            return {"ok": False, "error": "support-span-too-short"}
                        problem = self._support_problem(check, vs)
                        if problem:
                            return {"ok": False, **problem}
                        corroboration = (check, self._support_file(check, "", vs))
                    elif edge.span and edge.span.strip():
                        held = self._edge_support(edge)
                        if held is not None and not self._usable_file(held):
                            return {"ok": False, **self._unusable_refusal(held)}
                # the hypothesized→grounded promotion gate: a span-less proposal earns grounding only with
                # support, which upgrades its provenance. Decided BEFORE any state change so a refusal leaves
                # the edge untouched (no audit record, no write).
                if edge.provenance == Provenance.HYPOTHESIZED and state == EpistemicState.GROUNDED:
                    # A proposal into a node that is not live is not promoted (0.17.1): the node's verdict
                    # settles its star. On the field graph of 2026-11-15 one grounder rejected a generated
                    # compression while another, in a parallel batch, grounded an edge into it.
                    dead = self._non_live_end(edge)
                    if dead:
                        return {"ok": False, "error": "hypothesis-into-non-live-node",
                                "node": dead[0], "node_state": dead[1]}
                    promoted_to, err = self._promote_hypothesis(edge, support_span, support_note)
                    if err:
                        return {"ok": False, **err} if isinstance(err, dict) else {"ok": False, "error": err}
                # A grounded claim judged again on request (0.31.0): a verdict that overturns it is held for a second
                # grounder, decided after every check above and before any state change. A rejected one (0.32.0) holds
                # its grounding, and the passage it moves to when it is a move (0.33.0).
                rejudged = self._rejudge_gate(edge, sig_before, state, note, " ".join(triple) if triple else "",
                                              move=move)
                rejudge_line = ""
                if rejudged is not None:
                    if rejudged.get("held") or rejudged.get("ok") is False:
                        return rejudged
                    if "withdraw" in rejudged:
                        # a held withdrawal answered with a rejection: the withdrawal applies (`_rejudge_gate`)
                        return self._apply_edge_withdrawal(node, edge, note, rejudged["record_note"],
                                                           rejudged["line"], by)
                    rejudge_line = rejudged.get("line", "")
                    if "confirming" in rejudged:
                        # the second grounder confirms a held verdict; a held rejection's lead, the first grounder's,
                        # stands when the second names none (a grounding held on a rejected claim has no lead, 0.32.0)
                        held_lead = rejudged["confirming"].get("lead") or ""
                        if not triple and held_lead and self.pack is not None:
                            from .groundplan import parse_lead
                            parsed, problem = parse_lead(held_lead, self.pack.edge_types)
                            triple = parsed if not problem and parsed and edge_id(*parsed) != edge.id else None
                # The move of a rejected claim (0.33.0) is held for a second grounder whatever its grounder searched;
                # with a grounding held on it already, this verdict is the second grounder's, and confirms it below.
                if move is not None and rejudged is None and open_hold is None:
                    return self._hold_move(edge, sig_before, move, note)
                # held for a second grounder when the support came after the item's own search (0.24.6)
                gate = self._hold_or_confirm("edge", edge.id, sig_before, state, support_span, support_note, note)
                if gate is not None and "confirming" not in gate:
                    return gate
                confirming = gate.get("confirming") if gate else None
                if rejudged is not None and "confirming" in rejudged:
                    confirming = rejudged["confirming"]
                frm = edge.epistemic_state.value
                # A lead belongs to the rejection that recorded it (0.11.1). A verdict that changes the
                # state and records no lead of its own withdraws the lead the notes hold, so an overturned
                # lead cannot come back as pending: through 0.11.0, an edge rejected with a lead, grounded
                # again, then rejected once more without one offered its first lead again. A re-confirmation
                # keeps the lead, as it keeps the time (0.10.2); a lead it records replaces the old one. A rejection
                # judged again on request (0.32.0) carries the re-judge's own lead: its grounder never saw the old
                # one, which the hidden notes hold, so a re-confirmation that records none withdraws it.
                own_lead = bool(rejudged is not None and rejudged.get("own_lead"))
                if (edge.epistemic_state != state or own_lead) and not triple:
                    from .groundplan import lead_of
                    withdrawn = lead_of(edge.notes)
                # A verdict that leaves the state where it was re-confirms it (0.10.2). `verdict_by` and
                # `verdict_at` keep saying who put the edge in that state and when; the re-verdict's note
                # and lead go to the notes below, and the audit log records it at its own time. Through
                # 0.10.1 every call stamped them anew, and `kg_ground_plan` reads `verdict_at` as when a
                # claim was grounded: re-confirming a grounded claim of a hub an adversarial pass had
                # attacked made the claim look new, so the plan offered that hub to another attack with
                # nothing new to find. An edge in a verdict state with no `verdict_at`, which only a hand
                # edit leaves (the merge driver and the reconciler clear both fields only with `unverified`),
                # gets stamped, as any other verdict would stamp it.
                if not (edge.epistemic_state == state and edge.verdict_at):
                    edge.verdict_by = by
                    edge.verdict_at = utcnow()
                edge.epistemic_state = state
                if note:
                    edge.notes = self._append_note(edge.notes, note)
                if reanchor:
                    # the span it rested on stays in the notes; the claim now cites the passage that states it
                    edge.notes = self._append_note(edge.notes, span_was_segment(edge.span, edge.source_file or ""))
                    moved_from = edge.source_file or ""
                    edge.span, edge.source_file = reanchor
                if state == EpistemicState.FAILED and refuted_by.strip():
                    edge.notes = self._append_note(edge.notes, REFUTED_BY_MARK + refuted_by.strip())
                if corroboration:
                    edge.notes = self._append_note(edge.notes, support_segment(*corroboration))
                if confirming and not confirming.get("rejudge"):
                    edge.notes = self._append_note(edge.notes, self._confirmation_line(confirming))
                if rejudge_line:
                    edge.notes = self._append_note(edge.notes, rejudge_line)
                if triple:
                    from .groundplan import LEAD_MARK
                    edge.notes = self._append_note(edge.notes, LEAD_MARK + " ".join(triple))
                elif withdrawn:
                    from .groundplan import LEAD_NONE
                    edge.notes = self._append_note(edge.notes, LEAD_NONE)
                key = edge.id
            # Append the audit record BEFORE persisting the verdict (a CRASH between the two leaves an
            # audit record with no state change — harmless, unconsumed — rather than a verdict with no
            # audit record, which the reconciler would re-quarantine), and truncate it back on a caught
            # write failure so an orphan record can't inflate _forged's count (server-3). The crash-safe
            # offset/truncate dance lives in GroundAuditLog.audited_write, shared with kg_rename.
            err_holder: dict = {}

            def _attempt():
                try:
                    self.canon.write_one(node)
                    return True, None
                except Exception as e:  # noqa: BLE001 — surface as a structured error, not an MCP exception
                    err_holder["error"] = self._scrub_error(f"write failed: {e}")
                    return False, None

            self._audit_log.audited_write([(key, frm, verdict, by)], _attempt)
            if err_holder:  # the transition never happened; its record was truncated
                return {"ok": False, "error": err_holder["error"]}
            out = {"ok": True, "key": key, "from": frm, "to": verdict, "by": by}
            if promoted_to:  # a hypothesis was promoted — its provenance was upgraded (PLAN Stage 8)
                out["provenance_upgraded_to"] = promoted_to
                if promoted_to == Provenance.INFERRED.value:
                    out["support"] = "unchecked-citation"
                else:
                    held = edge.source_file if kind == "edge" else self._node_support_file(node)
                    if held:
                        out["support_source"] = self._source_side(held)
            if state == EpistemicState.FAILED and refuted_by.strip():
                out["refuted_by"] = refuted_by.strip()
            if kind == "edge" and corroboration:
                out["support_source"] = self._source_side(corroboration[1])
            if kind == "edge" and reanchor:
                # its span moved to the passage that states it now (0.27.0); the old one is in its notes
                out["reanchored"] = {"source_file": reanchor[1], "from_file": moved_from or None}
                out["support_source"] = self._source_side(self._edge_support(edge))
            if triple:
                out["lead"] = " ".join(triple)
            if withdrawn:
                out["lead_withdrawn"] = " ".join(withdrawn)
            if confirming:
                # a verdict held for a second grounder, confirmed by this one (0.24.6)
                out["confirmed"] = True
                out["search_terms"] = confirming.get("terms") or []
            if kind == "edge" and rejudged is not None:
                # a claim judged again on request: a grounded one (0.31.0) grounded again, declined, or rejected; a
                # rejected one (0.32.0) rejected again, declined, or grounded
                out["rejudge"] = rejudged.get("outcome")
            return out
        finally:
            self.canon.release_lock()

    def _promote_support(self, *, verify, apply_span, apply_note, support_span, support_note):
        """The shared §1.2-3 / PLAN-Stage-8 hypothesized→grounded promotion SKELETON (review-r5: the
        edge and node gates were ~80% identical twins): a span-less proposal earns grounding only
        with support, which UPGRADES its provenance. `support_span` (a verbatim source substring,
        placeholder-restored first) must verify via `verify` and meet MIN_SPAN_CHARS → span-present;
        else `support_note` (an external citation) → inferred; neither → `hypothesis-needs-support`.
        A span that lies only in unusable external copies (level 5, retracted, superseded) is refused
        with `support-not-usable` (0.21.0), returned as a dict naming the file and why.
        The `apply_*` callbacks mutate the item in place ONLY after the checks pass, so a refusal
        leaves it untouched (no state change, no audit, no write). Returns (promoted_to, None) on
        success, (None, error) on refusal."""
        restore = self._restore_fn()
        if support_span and support_span.strip():
            check = restore(support_span) if restore else support_span
            if not verify(check):
                return None, "support-span-not-in-source"
            if len(normalize_text(check).replace(" ", "")) < MIN_SPAN_CHARS:
                return None, "support-span-too-short"
            problem = self._support_problem(check)
            if problem:
                return None, problem
            apply_span(check)
            return Provenance.SPAN_PRESENT.value, None
        if support_note and support_note.strip():
            apply_note(support_note.strip())
            return Provenance.INFERRED.value, None
        return None, "hypothesis-needs-support"

    def _non_live_end(self, edge) -> "tuple[str, str] | None":
        """`(node id, state)` of the first end of `edge` that is a node in a non-live state (rejected, failed
        or obsolete), or None. A missing or unreadable end is not one: the promotion gate only stops a
        proposal into a node that was judged not to stand (0.17.1)."""
        for end in (slug(edge.source), slug(edge.target)):
            if not self.canon.exists(end):
                continue
            try:
                node = self.canon.read_node(end)
            except Exception:  # noqa: BLE001 — an unreadable note is reported by other paths, not here
                continue
            if node.epistemic_state.value in NON_LIVE_STATE_VALUES:
                return end, node.epistemic_state.value
        return None

    def _promote_hypothesis(self, edge, support_span: str, support_note: str):
        """The EDGE promotion gate over `_promote_support`. Source-aware (R4): the span verifies
        against the edge's named source if it has one, else any declared source — the
        not-in-ANY-source contract is unchanged (support-span-not-in-source); a promotion span just
        has to exist SOMEWHERE. Support lands on the edge's own fields: the span becomes `edge.span`
        (now citable), a citation is appended to `edge.notes`.

        The span also records its file (0.16.1). An edge that names a declared source was verified
        against that file alone and keeps it. One that names none, or an unknown file, was verified
        against any source, so it takes the first file that holds the span, the same file whose
        excerpt kg_ground_item shows. Through 0.16.0 `source_file` stayed empty, so a promoted
        hypothesis was cited without its document (the two star edges the field kg-ground of
        2026-11-14 grounded)."""
        def apply_span(check):
            edge.span = check
            edge.provenance = Provenance.SPAN_PRESENT        # upgraded: now citable
            # The file the support rests on: the named one when it holds the span at a usable level, else
            # a configured source, else the usable external copy of the highest level (0.21.0).
            held = self._support_file(check, edge.source_file)
            if held:
                edge.source_file = held
        def apply_note(note):
            edge.provenance = Provenance.INFERRED            # upgraded: asserted via external citation
            edge.notes = self._append_note(edge.notes, f"{CITATION_MARK}{note}")
        return self._promote_support(
            verify=lambda s: self.verify_set().verifies(s, source_file=edge.source_file),
            apply_span=apply_span, apply_note=apply_note,
            support_span=support_span, support_note=support_note)

    def _promote_hypothesis_node(self, node, support_span: str, support_note: str):
        """The NODE promotion gate over `_promote_support` (a generated compression node / primitive
        from the propose lane). A Node has no `span`/`notes` field, so the support is restated into
        the node BODY (the only persisted free-text — body prose may restate cited spans) rather
        than a stray span attr; the span verifies against ANY declared source. The first file that
        holds the span follows it as a `grounding source: <file>` paragraph (0.16.1), as an edge
        records its `source_file`."""
        from .groundplan import GROUNDING_SOURCE_MARK, GROUNDING_SPAN_MARK

        def apply_span(check):
            node.body = self._append_body(node.body, f"{GROUNDING_SPAN_MARK}{check}")
            held = self._support_file(check)
            if held:
                node.body = self._append_body(node.body, f"{GROUNDING_SOURCE_MARK}{held}")
            node.provenance = Provenance.SPAN_PRESENT        # upgraded: now citable
        def apply_note(note):
            node.body = self._append_body(node.body, f"{CITATION_MARK}{note}")
            node.provenance = Provenance.INFERRED            # upgraded: asserted via external citation
        return self._promote_support(
            verify=lambda s: self.verify_set().verifies(s),
            apply_span=apply_span, apply_note=apply_note,
            support_span=support_span, support_note=support_note)

    def _withdraw_support(self, target_id: str, kind: str, note: str, by: str) -> dict:
        """`kg_ground(verdict="unverified")` (0.24.7): take back the grounding of a `[diverge]` pin that a
        promotion grounded, when the passage it rests on states a neighbouring claim and not the pin.

        A pin without support is left unverified and waits for a source, never rejected (a rejection is
        permanent negative memory, and an unsupported novel idea is not a refuted one). A grounding taken back
        therefore returns the pin to that state, not to `rejected`:
        - the state goes back to `unverified` and the provenance to `hypothesized`, the pin's lane;
        - the support paragraphs the promotion wrote (`grounding span:`, `grounding source:`, an unchecked
          citation) leave the claim and are kept as one `verdict (unverified): support withdrawn …` paragraph
          with `note`, what the passage lacks. A verdict paragraph never counts as the pin's words;
        - the transition is audited like a verdict, so the reconciler sees a legitimate change;
        - the pin is recorded unsupported against the current sources, so the plan leaves it out until a
          new source comes.

        Only a grounded node with the `[diverge]` marker and a promotion's support can be withdrawn: any other
        node takes a verdict (`rejected`), and an edge has `rejected` for the same case. Through 0.24.6 nothing
        could take a grounding back. Two pins of the field were grounded on passages that each grounder itself
        noted fell short of the idea, and the only verdicts on offer would have rejected them."""
        from .groundplan import (DIVERGE_MARK, GROUNDING_SOURCE_MARK, GROUNDING_SPAN_MARK,
                                 MAX_UNSUPPORTED_NOTE_CHARS, _paragraphs, grounding_spans)
        if (kind or "").strip() != "node":
            return {"ok": False, "error": "withdraw-node-only",
                    "hint": "only a node's support can be withdrawn; reject an edge whose passage does not state it"}
        note = " ".join((note or "").split())
        if not note:
            return {"ok": False, "error": "withdraw-needs-note", "hint": "say what the passage lacks"}
        if len(note) > MAX_UNSUPPORTED_NOTE_CHARS:
            return {"ok": False, "error": f"the note is over {MAX_UNSUPPORTED_NOTE_CHARS} characters"}
        by = by if by in VALID_ACTORS else "agent"
        if not self._try_writer_lease():
            return {"ok": False, "error": self._LOCKED_ERROR}
        try:
            target_id = slug(target_id)
            if not self.canon.exists(target_id):
                return {"ok": False, "error": "node not found"}
            try:
                node = self.canon.read_node(target_id)
            except Exception as e:  # noqa: BLE001 — surface as a structured error, not an MCP exception
                return {"ok": False, "error": self._scrub_error(f"node unreadable: {e}")}
            body = node.body or ""
            if (node.epistemic_state != EpistemicState.GROUNDED or DIVERGE_MARK not in body
                    or not self._promoted(node)):
                return {"ok": False, "error": "withdraw-not-allowed", "state": node.epistemic_state.value,
                        "hint": ("only a grounded [diverge] pin whose grounding a promotion wrote can have its "
                                 "support withdrawn; give any other node its verdict, rejected if no passage "
                                 "states it")}
            rested = [f"«{span}» ({fname})" if fname else f"«{span}»" for span, fname in grounding_spans(body)]
            kept = []
            for para in _paragraphs(body):
                head = para.strip()
                if head.startswith(CITATION_MARK):
                    rested.append(f"the citation «{head[len(CITATION_MARK):].strip()}»")
                    continue
                if head.startswith((GROUNDING_SPAN_MARK, GROUNDING_SOURCE_MARK)):
                    continue
                kept.append(para.strip("\n"))
            line = (f"verdict (unverified): support withdrawn (0.24.7): {note} It rested on "
                    + "; ".join(rested) + ".")
            node.body = self._append_body("\n\n".join(kept), line)
            frm = node.epistemic_state.value
            node.epistemic_state = EpistemicState.UNVERIFIED
            node.provenance = Provenance.HYPOTHESIZED
            key = f"node:{node.id}"
            err_holder: dict = {}

            def _attempt():
                try:
                    self.canon.write_one(node)
                    return True, None
                except Exception as e:  # noqa: BLE001 — surface as a structured error, not an MCP exception
                    err_holder["error"] = self._scrub_error(f"write failed: {e}")
                    return False, None

            self._audit_log.audited_write([(key, frm, EpistemicState.UNVERIFIED.value, by)], _attempt)
            if err_holder:
                return {"ok": False, "error": err_holder["error"]}
            at, problem = self._append_unsupported("node", node.id, node, note)
            out = {"ok": True, "key": key, "from": frm, "to": EpistemicState.UNVERIFIED.value, "by": by,
                   "withdrawn": True, "recorded_unsupported": at is not None}
            if problem:
                out["warning"] = problem + ": record it with kg_record_unsupported, or the plan offers it again"
            return out
        finally:
            self.canon.release_lock()

    def _append_unsupported(self, kind: str, item_id: str, item, note: str) -> "tuple[str | None, str | None]":
        """Append one unsupported record for `item` against the current sources (`groundplan.unsupported_record`),
        fsync'd. The caller holds the writer lease. `(at, None)`, or `(None, why it could not be written)`."""
        from .atomicio import fsync_dir
        from .groundplan import item_signature, unsupported_record
        at = utcnow()
        path = self.canon.root / UNSUPPORTED_PINS
        line = unsupported_record(kind, item_id, at, self._source_signature(), item_signature(kind, item), note,
                                  usable=self._usable_state()["usable"])
        try:
            with open(path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
                f.flush()
                os.fsync(f.fileno())
            fsync_dir(path.parent)
        except OSError as e:
            return None, self._scrub_error(f"record not written: {e}")
        return at, None

    # ---- a grounded claim judged again on request (0.31.0) -------------------------------------------------

    # How many of the claims grounded before a date one request judges again, unless the user asks for all of them:
    # the size of the sample the user drew on 2026-11-09, when 20 claims were judged again first and the rest only
    # because several of the 20 changed.
    REJUDGE_SAMPLE = 20
    REJUDGE_MARK = "judged again on request (0.31.0): "
    # A rejected claim judged again on request (0.32.0) gets the mark of the release that opened the path to it.
    REJUDGE_REJECTED_MARK = "judged again on request (0.32.0): "
    _REJUDGE_WITHDRAWN = "grounding withdrawn, confirmed by a second grounder; it waits for a source"
    _REJUDGE_CROSSED = ("grounding withdrawn: one grounder would reject it and the other withdraw it, and of the two "
                        "only a withdrawal is undone by a new source; it waits for a source")

    def kg_rejudge(self, edges: "list[str] | str | None" = None, before: str = "",
                   limit: "int | str | None" = None) -> dict:
        """Ask for grounded claims to be judged again under the grounders' rules as they read now (0.31.0), and
        since 0.32.0 for rejected claims named by their ids.

        A verdict is given under the contract of its day, and the rules keep changing: a passage that only reports
        another work's finding supports nothing since 0.29.5, a cited result waits for its own work since 0.29.6,
        and the relation table has moved more than once. Through 0.30.0 nothing judged a grounded claim again unless
        its passage left its file (0.27.0): `--reexamine` brought back nodes only, and for a claim that today's rules
        would leave waiting for a source the only verdict on offer was `rejected`, permanent negative memory for a
        claim no source contradicts. On 2026-11-09, when the user had the notes project's 142 oldest groundings
        judged again by hand, 20 changed; in the reviewed-papers project, seven groundings were known to rest on
        rules since replaced.

        `edges` names the claims (edge ids, a list or a string split on spaces and commas). `before` takes a date
        (YYYY-MM-DD, or an ISO time, UTC) instead: every claim grounded before it, judged by `verdict_at`. More than
        `limit` of those (`REJUDGE_SAMPLE`, 20, unless given; 0 or `all` for every one) are sampled: the first
        `limit` by a hash of the date and the id, so the same request draws the same sample, and the answer counts
        the `candidates`. A claim qualifies when it is grounded, has a span of its own, was grounded by an agent
        and not by a person, its passage is still in its file (a claim whose passage left it is judged again by
        0.27.0 already), and no verdict on it is held for a second grounder. Each one is recorded in the
        grounder-request ledger (`canon.GROUND_REQUESTS`) as an open request, with the state it was asked in; the
        others are listed in `skipped` (or counted in `not_eligible` for a date) with the reason, and a claim
        already asked for in `already_open`.

        A rejected claim (0.32.0) qualifies on the same terms when it is named, never by a date: a rejection is
        negative memory, and the user decides which one to look at again. It also needs both ends live (a claim
        into a node judged not to stand stays with it, `end-not-live`, as a proposal does since 0.17.1), and its
        span in a source the project accepts (`support-not-usable`): only a grounding could overturn it, and an
        unusable passage supports nothing. A refuted claim (`failed`) is not judged again this way (`refuted`): its
        counter-edge's span still stands. Through 0.31.0 a rejected claim was skipped (`not-grounded`).

        An open request queues the claim in `kg_ground_plan`, marked `rejudge`, until a verdict answers it
        (`_open_rejudges`). Its grounder sees it without the reasons of its earlier verdict (`_rejudge_view`), and
        a verdict that overturns it is held for a second grounder (`_rejudge_gate`). Writes only the ledger: no
        node, edge or verdict changes."""
        from .groundaudit import read_audit_index
        from .groundplan import item_signature
        named = re.split(r"[\s,]+", edges) if isinstance(edges, str) else list(edges or [])
        named = [str(x).strip() for x in named if str(x).strip()]
        before = (before or "").strip()
        if named and before:
            return {"ok": False, "error": "name the claims or give `before`, not both"}
        if not named and not before:
            return {"ok": False, "error": "nothing to judge again",
                    "hint": "name the claims by their edge ids, or give `before`, a date: every claim grounded "
                            "before it"}
        cutoff = _parse_utc(before) if before else None
        if before and cutoff is None:
            return {"ok": False, "error": "before-not-a-date",
                    "hint": "give a date as YYYY-MM-DD, or a time as YYYY-MM-DDTHH:MM:SS (UTC)"}
        if limit in (None, ""):
            cap = self.REJUDGE_SAMPLE
        elif str(limit).strip().lower() == "all":
            cap = 0
        else:
            try:
                cap = int(str(limit).strip())
            except ValueError:
                cap = -1
            if cap < 0:
                return {"ok": False, "error": "limit-not-a-count", "hint": "a whole number, or 0 or all for every claim"}
        edges_by_id = {e.id: e for n in self._canon_baseline().values() for e in n.edges}
        vs = self.verify_set()
        holds = self._open_holds()
        open_requests = self._open_rejudges()

        def refusal(e) -> "str | None":
            state = e.epistemic_state
            if state == EpistemicState.FAILED:
                return "refuted"
            if state == EpistemicState.UNVERIFIED:
                return "no-verdict"
            if state not in (EpistemicState.GROUNDED, EpistemicState.REJECTED):
                return state.value          # obsolete: it left live topology and comes back with its sentence
            if not (e.span and e.span.strip()):
                return "no-span"
            if (e.verdict_by or "") == AuthoredBy.HUMAN.value:
                return "human-verdict"
            lane = self._span_gone(e, vs)
            if lane == "gone":
                return "span-gone"
            if lane == "unplaced":
                return "file-not-among-sources"
            if state == EpistemicState.REJECTED:
                # only a grounding could overturn a rejection (0.32.0): one into a node judged not to stand stays
                # with that node, and an unusable passage supports nothing
                if self._non_live_end(e) is not None:
                    return "end-not-live"
                support = self._edge_support(e, vs)
                if support is not None and not self._usable_file(support, vs):
                    return "support-not-usable"
            if ("edge", e.id) in holds:
                return "held"
            if e.id in open_requests:
                return "already-open"
            return None

        chosen: "list" = []
        already: "list[str]" = []
        skipped: "list[dict]" = []
        extra: dict = {}
        if named:
            for iid in dict.fromkeys(named):
                e = edges_by_id.get(iid)
                why = refusal(e) if e is not None else "not-found"
                if why == "already-open":
                    already.append(iid)
                elif why:
                    skipped.append({"id": iid, "reason": why,
                                    **({"state": e.epistemic_state.value} if e is not None else {})})
                else:
                    chosen.append(e)
            basis = "named"
        else:
            pool, not_eligible = [], Counter()
            for e in edges_by_id.values():
                at = _parse_utc(e.verdict_at or "") if e.epistemic_state == EpistemicState.GROUNDED else None
                if at is None or at >= cutoff:
                    continue
                why = refusal(e)
                if why == "already-open":
                    already.append(e.id)
                elif why:
                    not_eligible[why] += 1
                else:
                    pool.append(e)
            sampled = bool(cap) and len(pool) > cap
            if sampled:
                pool.sort(key=lambda e: hashlib.sha256(f"{before}\n{e.id}".encode("utf-8")).hexdigest())
                chosen = pool[:cap]
            else:
                chosen = sorted(pool, key=lambda e: e.id)
            already.sort()
            basis = f"before {before}"
            extra = {"before": before, "candidates": len(pool), "sampled": sampled,
                     "not_eligible": dict(sorted(not_eligible.items()))}
        mark = read_audit_index(self.canon.root / GROUND_AUDIT).size
        umark = self._unsupported_marks()[0]
        requested: "list[str]" = []
        for e in chosen:
            problem = self._log_ground_request({"type": "rejudge", "kind": "edge", "item": e.id,
                                                "item_sig": item_signature("edge", e),
                                                "state": e.epistemic_state.value, "verdict_at": e.verdict_at,
                                                "verdict_by": e.verdict_by, "basis": basis, "mark": mark,
                                                "unsupported_mark": umark})
            if problem:
                return self._scrub_egress({"ok": False, "error": problem, "requested": requested})
            requested.append(e.id)
        return self._scrub_egress({
            "ok": True, "requested": requested, "already_open": already, "skipped": skipped, **extra,
            "hint": ("the next /burgess:kg-ground judges each requested claim again, and any already open: a "
                     "verdict that overturns one (the rejection or the withdrawal of a grounded claim, the "
                     "grounding of a rejected one) is held for a second grounder in the same pass"
                     if requested or already else "no claim to judge again")})

    def _open_rejudges(self) -> "dict[str, dict]":
        """`edge id -> request` for every claim asked to be judged again (`kg_rejudge`) that nothing has answered:
        the edge still in the state it was asked in (grounded, or rejected since 0.32.0; a request made before
        0.32.0 names none and was made for a grounded claim) and as it read when asked, no verdict on it recorded
        in the grounding audit log beyond the request's `mark`, and no unsupported record for it beyond its
        `unsupported_mark`. Any verdict answers it, a re-confirmation included. Read without projecting, like the
        plan."""
        from .groundaudit import audit_key, read_audit_index
        from .groundplan import item_signature
        records = [r for r in self._ground_requests() if r.get("type") == "rejudge"]
        if not records:
            return {}
        audit = read_audit_index(self.canon.root / GROUND_AUDIT)
        _size, recorded = self._unsupported_marks()
        edges = {e.id: e for n in self._canon_baseline().values() for e in n.edges}
        out: "dict[str, dict]" = {}
        for rec in records:
            iid = rec.get("item")
            e = edges.get(iid)
            mark, umark = rec.get("mark"), rec.get("unsupported_mark")
            asked_in = rec.get("state") or EpistemicState.GROUNDED.value
            answered = (e is None or e.epistemic_state.value != asked_in
                        or item_signature("edge", e) != rec.get("item_sig")
                        or audit.judged_since(audit_key("edge", iid), mark if isinstance(mark, int) else 0)
                        or recorded.get(("edge", iid), -1) >= (umark if isinstance(umark, int) else 0))
            if answered:
                out.pop(iid, None)
            else:
                out[iid] = rec
        return out

    def _rejudge_view(self, edge, request: dict) -> dict:
        """What the grounder of a claim judged again on request is told (`kg_ground_item`'s `rejudge`): a grounded
        claim (0.31.0), or a rejected one (0.32.0), whose notes hide the lead its rejection gave as well."""
        if edge.epistemic_state == EpistemicState.REJECTED:
            return {"was": "rejected", "requested_at": request.get("at"), "rejected_at": edge.verdict_at,
                    "basis": request.get("basis"), "notes_hidden": True,
                    "rule": ("this claim was rejected, and the user asked for it to be judged again under your "
                             "contract as it reads now. Its notes, which hold the reasons of its earlier verdict and "
                             "the lead it gave, are hidden so that they do not anchor yours. Judge it as if it were "
                             "new, on its span and its context: ground it if they state it, which is held for a "
                             "second grounder, since it overturns a rejection another grounder gave; reject it again "
                             "if they do not, with the reason and, for wrong-relation or wrong-node, a lead (its state "
                             "and its time stay, and your lead, or none, replaces the one it had). A rejection is "
                             "never lifted to unverified: when its only statement is a report of another work, or "
                             "lies only in sources this project does not accept, reject it again with a note that "
                             "says so. You cannot ask for passages with terms")}
        return {"was": "grounded", "requested_at": request.get("at"), "grounded_at": edge.verdict_at,
                "basis": request.get("basis"), "notes_hidden": True,
                "rule": ("this claim was grounded, and the user asked for it to be judged again under your contract "
                         "as it reads now. Its notes, which hold the reasons of its earlier verdict, are hidden so that "
                         "they do not anchor yours. Judge it as if it were new, on its span and its context: ground it "
                         "again if they state it (its state and its time stay); reject it, with the reason and a lead, "
                         "if they do not; or, if today's rules leave it waiting for a source (its only statement is a "
                         "report of another work, or lies only in sources this project does not accept), withdraw its "
                         "grounding with verdict unverified and a note that says why. A rejection or a withdrawal is "
                         "held for a second grounder. You cannot ask for passages with terms")}

    def _rejudge_gate(self, edge, sig: str, state, note: str, lead: str, move: "tuple | None" = None) -> "dict | None":
        """What a `grounded` or `rejected` verdict does to a claim judged again on request (`kg_rejudge`), or None
        when the claim is not under one. Decided after every check of `kg_ground` and before any state change.
        - `grounded` re-confirms it, and declines a held verdict: `{"line", "outcome"}`, the notes segment.
        - `rejected` with nothing held is held for a second grounder (`_hold_rejudge`): the hold's answer.
        - `rejected` on a held rejection confirms it: `{"confirming": hold, "line", "outcome"}`.
        - `rejected` on a held withdrawal applies the withdrawal: `{"withdraw": hold, "record_note", "line"}`. Both
          grounders found that the grounding does not stand, and of their two verdicts only a withdrawal is undone
          by a new source. When the held one no longer qualifies (the sources changed since), the rejection is
          confirmed instead.
        A rejected claim under such a request (0.32.0) goes to `_rejudge_rejected_gate`, with `move`, the passage
        elsewhere in its file a grounding cites (0.33.0, `_rejected_move`), which its hold carries."""
        if state not in (EpistemicState.GROUNDED, EpistemicState.REJECTED):
            return None
        hold = self._open_holds().get(("edge", edge.id))
        held = hold if hold is not None and hold.get("rejudge") else None
        request = self._open_rejudges().get(edge.id)   # open only while the claim is in the state it was asked in
        if held is None and request is None:
            return None
        if edge.epistemic_state == EpistemicState.REJECTED:
            return self._rejudge_rejected_gate(edge, sig, state, note, held, move=move)
        if edge.epistemic_state != EpistemicState.GROUNDED:
            return None
        mark = self.REJUDGE_MARK
        if state == EpistemicState.GROUNDED:
            if held is None:
                return {"line": mark + "grounded again", "outcome": "grounded-again"}
            what = "rejection" if held.get("verdict") == EpistemicState.REJECTED.value else "withdrawal"
            return {"line": f"{mark}grounded again by a second grounder, who declined the held {what}",
                    "outcome": "declined"}
        if held is None:
            return self._hold_rejudge(edge, sig, EpistemicState.REJECTED.value, note, lead)
        if held.get("verdict") == EpistemicState.REJECTED.value:
            return {"confirming": held, "line": mark + "rejected, confirmed by a second grounder",
                    "outcome": "rejected"}
        held_note = str(held.get("note") or "")
        if self._recordable("edge", edge, False, held_note):
            return {"withdraw": held, "record_note": held_note, "line": mark + self._REJUDGE_CROSSED}
        return {"confirming": held, "outcome": "rejected",
                "line": mark + "rejected, confirmed by a second grounder; the withdrawal held for it no longer applies"}

    def _rejudge_rejected_gate(self, edge, sig: str, state, note: str, held: "dict | None",
                               move: "tuple | None" = None) -> dict:
        """What a `grounded` or `rejected` verdict does to a rejected claim judged again on request (0.32.0).
        - `rejected` re-confirms it (its state and time stay, as any re-confirmation's, 0.10.2), and declines a
          held grounding: `{"line", "outcome", "own_lead": True}`. The rejection's lead is the re-judge's own: a lead
          it records replaces the old one, and none withdraws it (`lead: none`). Its grounder never saw the old
          lead, which its hidden notes hold, so the old lead cannot stand for a reading it was not part of.
        - `grounded` with nothing held is held for a second grounder (`_hold_rejudge`): the hold's answer. It
          overturns another grounder's rejection, and a rejection is negative memory.
        - `grounded` on a held grounding confirms it: `{"confirming": hold, "line", "outcome"}`. The claim is live
          again: a new verdict time, and the lead of the rejection withdrawn, as on any change of state (0.11.1).
        A rejection is never lifted to unverified on this path (`_withdraw_edge` refuses it): §1.7 keeps negative
        memory from being erased, and the reconciler restores a rejection it finds reset to unverified.
        A grounding on a passage elsewhere in the claim's file (0.33.0, `move`) is held with that passage, which the
        second grounder confirms by citing it (`_held_move_refusal`), and the claim's span moves there."""
        mark = self.REJUDGE_REJECTED_MARK
        if held is not None and held.get("verdict") != EpistemicState.GROUNDED.value:
            held = None   # only a grounding is ever held on a rejected claim
        if state == EpistemicState.REJECTED:
            if held is None:
                return {"line": mark + "rejected again", "outcome": "rejected-again", "own_lead": True}
            return {"line": mark + "rejected again by a second grounder, who declined the held grounding",
                    "outcome": "declined", "own_lead": True}
        if held is None:
            return self._hold_rejudge(edge, sig, EpistemicState.GROUNDED.value, note, "", move=move)
        return {"confirming": held, "outcome": "grounded",
                "line": mark + "grounded, confirmed by a second grounder: the rejection is overturned"}

    def _hold_rejudge(self, edge, sig: str, verdict: str, note: str, lead: str, move: "tuple | None" = None) -> dict:
        """Hold a verdict that overturns a claim judged again on request, for a second grounder (0.31.0): a
        `rejected`, with its lead, or the withdrawal of its grounding; on a rejected claim (0.32.0), its grounding.
        The first grounder's reason and lead are kept for the record and never shown to the second one. The hold
        records the state the claim is in, so the second grounder is told what it would overturn. A grounding on a
        passage elsewhere in the claim's file (0.33.0, `move`) records that passage as the held span, and the span it
        would move from, as `_hold_move` does."""
        from .groundaudit import read_audit_index
        record = {"type": "hold", "verdict": verdict, "kind": "edge", "item": edge.id, "item_sig": sig,
                  "rejudge": True, "state": edge.epistemic_state.value, "terms": [],
                  "span": (edge.span or "")[:3000],
                  "support_file": edge.source_file or None, "note": (note or "")[:1000], "lead": lead or "",
                  "mark": read_audit_index(self.canon.root / GROUND_AUDIT).size,
                  "unsupported_mark": self._unsupported_marks()[0]}
        if move is not None:
            record.update({"move": True, "span": move[0][:3000], "support_file": move[1] or None,
                           "from_span": (edge.span or "")[:3000]})
        problem = self._log_ground_request(record)
        if problem:
            return {"ok": False, "error": problem}
        was = edge.epistemic_state.value
        out = {"ok": True, "held": True, "needs_confirmation": True, "kind": "edge", "target_id": edge.id,
               "verdict": verdict, "rejudge": "held",
               "hint": (f"held: this claim was {was}, and a verdict that overturns it applies only when a second "
                        f"grounder agrees. Report it as held; do not call kg_ground on it again")}
        if move is not None:
            out["move"] = True
        return out

    def _withdraw_edge(self, target_id: str, note: str, by: str) -> dict:
        """`kg_ground(verdict="unverified", kind="edge")` (0.31.0): take back the grounding of a claim judged again
        on request, when today's rules leave it waiting for a source instead.

        A claim waits rather than being rejected when what keeps it from being grounded is where its passage lies,
        not what it says: its only statement is an outside text's report of another work's finding (0.29.5, a note
        that begins `reported: <the cited work>`), or it lies only in sources the project does not accept
        (0.22.0). Those are the cases `kg_record_unsupported` records for an unverified claim (`_recordable`), and
        the same check holds here (`withdraw-not-waiting`). A rejection would say that no source states it.

        Only a grounded claim under such a request, or with such a withdrawal or rejection held, can be withdrawn
        (`withdraw-not-allowed`), and the first withdrawal is held for a second grounder (`_hold_rejudge`), whose
        withdrawal applies it (`_apply_edge_withdrawal`), and whose withdrawal of a held rejection applies too (see
        `_rejudge_gate`). A rejected claim judged again on request (0.32.0) is refused with its own hint: its
        rejection is never lifted to unverified (`_rejudge_rejected_gate`)."""
        from .groundplan import MAX_UNSUPPORTED_NOTE_CHARS, item_signature
        note = " ".join((note or "").split())
        if not note:
            return {"ok": False, "error": "withdraw-needs-note",
                    "hint": "say why it waits: 'reported: <the cited work>', or the usable support it lacks"}
        if len(note) > MAX_UNSUPPORTED_NOTE_CHARS:
            return {"ok": False, "error": f"the note is over {MAX_UNSUPPORTED_NOTE_CHARS} characters"}
        by = by if by in VALID_ACTORS else "agent"
        if not self._try_writer_lease():
            return {"ok": False, "error": self._LOCKED_ERROR}
        try:
            try:
                node = self._owner_of_edge(target_id)
            except EdgeOwnerUnreadable as e:
                return {"ok": False, "error": self._scrub_error(f"node unreadable: {e}")}
            if node is None:
                return {"ok": False, "error": "edge not found"}
            edge = next(e for e in node.edges if e.id == target_id)
            hold = self._open_holds().get(("edge", edge.id))
            held = hold if hold is not None and hold.get("rejudge") else None
            request = self._open_rejudges().get(edge.id)   # open only while the claim is in the state it was asked in
            if edge.epistemic_state == EpistemicState.REJECTED and (held is not None or request is not None):
                # A rejected claim judged again on request (0.32.0) is grounded or rejected again, never lifted to
                # unverified: that would erase negative memory (§1.7), which the reconciler restores anyway.
                return {"ok": False, "error": "withdraw-not-allowed", "state": edge.epistemic_state.value,
                        "hint": ("a rejected claim judged again on request is grounded, which a second grounder "
                                 "confirms, or rejected again: a rejection is negative memory and is never lifted to "
                                 "unverified. When its only statement is a report of another work, or lies only in "
                                 "sources this project does not accept, reject it again with a note that says so")}
            if edge.epistemic_state != EpistemicState.GROUNDED or (held is None and request is None):
                return {"ok": False, "error": "withdraw-not-allowed", "state": edge.epistemic_state.value,
                        "hint": ("only a grounded claim the user asked to have judged again (/burgess:kg-ground "
                                 "--rejudge) can have its grounding withdrawn. Give any other edge its verdict; an "
                                 "unverified one that waits for a source is recorded with kg_record_unsupported")}
            if not self._recordable("edge", edge, False, note):
                return {"ok": False, "error": "withdraw-not-waiting",
                        "hint": ("today's rules leave this claim waiting only when its one statement is an outside "
                                 "text's report of another work (a note that begins 'reported: <the cited work>') or "
                                 "lies only in sources this project does not accept. Otherwise ground it again or "
                                 "reject it")}
            if held is None:
                return self._hold_rejudge(edge, item_signature("edge", edge), EpistemicState.UNVERIFIED.value,
                                          note, "")
            line = self.REJUDGE_MARK + (self._REJUDGE_WITHDRAWN
                                        if held.get("verdict") == EpistemicState.UNVERIFIED.value
                                        else self._REJUDGE_CROSSED)
            return self._apply_edge_withdrawal(node, edge, note, note, line, by)
        finally:
            self.canon.release_lock()

    def _apply_edge_withdrawal(self, node, edge, note: str, record_note: str, line: str, by: str) -> dict:
        """Withdraw `edge`'s grounding, confirmed by a second grounder (0.31.0); the caller holds the writer lease.
        The claim goes back to unverified with no verdict on it; its notes keep the earlier verdict's reasons as
        history, then `note` and `line`. The transition is audited like a verdict, so the reconciler sees a
        legitimate change, and the claim is recorded unsupported with `record_note`, so the plan leaves it out until
        a new source comes, and `/burgess:kg-sources find` lists it with the work a report names."""
        from .groundplan import reported_work
        frm = edge.epistemic_state.value
        if (note or "").strip():
            edge.notes = self._append_note(edge.notes, " ".join(note.split()))
        edge.notes = self._append_note(edge.notes, line)
        edge.epistemic_state = EpistemicState.UNVERIFIED
        # an unverified claim carries no verdict: the reconciler and the merge driver clear both fields with it
        edge.verdict_by = None
        edge.verdict_at = None
        err_holder: dict = {}

        def _attempt():
            try:
                self.canon.write_one(node)
                return True, None
            except Exception as e:  # noqa: BLE001 — surface as a structured error, not an MCP exception
                err_holder["error"] = self._scrub_error(f"write failed: {e}")
                return False, None

        self._audit_log.audited_write([(edge.id, frm, EpistemicState.UNVERIFIED.value, by)], _attempt)
        if err_holder:
            return {"ok": False, "error": err_holder["error"]}
        at, problem = self._append_unsupported("edge", edge.id, edge, record_note)
        out = {"ok": True, "key": edge.id, "from": frm, "to": EpistemicState.UNVERIFIED.value, "by": by,
               "withdrawn": True, "confirmed": True, "rejudge": "withdrawn", "recorded_unsupported": at is not None}
        work = reported_work(record_note)
        if work:
            out["reported"] = work
        if problem:
            out["warning"] = problem + ": record it with kg_record_unsupported, or the plan offers it again"
        return out

    # ---- every source in a verdict (0.21.0 external sources; 0.22.0 one level and one policy for all)

    def _source_side(self, name: "str | None", vs: "SourceSet | None" = None) -> dict:
        """What a file is to a verdict, with `usable` under the project's policy (0.22.0): a configured
        source's `evidence.note_label` (class "own", its level from the policy, 4 unless set), a registered
        copy's `evidence.label` (class "external"), or ``{"class": "none"}`` for no file or one not in the set."""
        vs = vs if vs is not None else self.verify_set()
        if not name or not vs.has_file(name):
            return {"class": "none"}
        key = SourceSet._key(name)
        pol = self.evidence_policy()
        if vs.is_extra(key):
            rec = self.evidence_registry().get(key)
            return evidence_label(rec, pol.required_level) if rec is not None else {"class": "none"}
        return note_label(pol, key)

    def _usable_file(self, name: str, vs: "SourceSet | None" = None) -> bool:
        """True iff a span lying in `name` may support or refute under the project's policy."""
        return bool(self._source_side(name, vs).get("usable"))

    def _support_problem(self, span: str, vs: "SourceSet | None" = None) -> "dict | None":
        """None when `span` lies in a usable source, or in no file at all (the span checks report that); else
        the `support-not-usable` refusal naming the first file that holds it, its level and why it cannot
        support under the policy."""
        vs = vs if vs is not None else self.verify_set()
        holders = vs.files_containing(span)
        if not holders or any(self._usable_file(h, vs) for h in holders):
            return None
        return self._unusable_refusal(holders[0], vs)

    def _unusable_refusal(self, name: str, vs: "SourceSet | None" = None) -> dict:
        side = self._source_side(name, vs)
        return {"error": "support-not-usable", "source": name, "unusable": side.get("unusable", "unregistered"),
                "source_level": side.get("level"), "required_level": self.evidence_policy().required_level,
                "hint": "this project accepts support only from sources at or above its required level that are "
                        "neither unfiltered, retracted nor superseded; cite a passage from a usable source "
                        "(kg_ground_item's support_context lists them) as support_span, or leave the item "
                        "unverified and record it with kg_record_unsupported"}

    def _support_file(self, span: str, source_file: str = "", vs: "SourceSet | None" = None) -> "str | None":
        """The file a support span rests on: the named file when it holds the span and is usable, else the
        usable file of the highest level that holds it (a configured source first among equals, 0.22.0), else
        the first file that holds it. None when no file holds it."""
        vs = vs if vs is not None else self.verify_set()
        holders = vs.files_containing(span)
        if not holders:
            return None
        named = SourceSet._key(source_file) if source_file else ""
        if named in holders and self._usable_file(named, vs):
            return named
        return self._best_of(holders, vs) or holders[0]

    def _best_of(self, files: "list[str]", vs: "SourceSet | None" = None) -> "str | None":
        """The usable file of the highest level among `files` (configured sources first among equals, then
        their order), or None when none is usable."""
        vs = vs if vs is not None else self.verify_set()
        usable = [(self._source_side(f, vs)["level"], 1 if vs.is_extra(f) else 0, i, f)
                  for i, f in enumerate(files) if self._usable_file(f, vs)]
        return min(usable)[3] if usable else None

    def _span_holder(self, span: "str | None", source_file: str = "", vs: "SourceSet | None" = None) -> "str | None":
        """The file a stored span lies in: its named file when that holds it, else the first file of the
        verification set that does (configured sources first). None for no span, or a span no file holds.
        `vs` lets a loop over the canon pass one verification set instead of re-statting the sources per item."""
        if not (span and span.strip()):
            return None
        vs = vs if vs is not None else self.verify_set()
        named = SourceSet._key(source_file) if source_file else ""
        if named and vs.has_file(named) and vs.verifies(span, named):
            return named
        held = vs.files_containing(span)
        return held[0] if held else None

    def _support_passages(self, edge) -> "list[tuple[str, str]]":
        """``(span, source_file)`` of every passage an edge's support may rest on: its own span, then the ones it was
        grounded on (`support:` segments, 0.22.0).

        A claim recorded with `reported: <work>` (0.29.5) is another matter: a grounder judged that its own span only
        reports what another work found, which supports nothing. Once grounded on a passage cited since that record,
        it rests on the passages cited since, alone (0.38.27). Neither its span nor a passage of a grounding withdrawn
        before the record counts, though both stay in the canon as its history. Grounded since on no passage beside
        its span, it rests on that span: its grounder read it as the text's own finding after all. Through 0.38.26
        all of them counted, so a claim that had waited for the work it cites was still said to rest on the text that
        reports it, and marking the work retracted left the claim among those with usable support (the second field
        project on 2026-12-30: 4 of its 10 grounded claims with a cited passage)."""
        from .groundplan import notes_since
        own, given = (edge.span or "", edge.source_file or ""), supports_of(edge.notes)
        if given:   # the ledger is read only for an edge with a passage beside its span
            since = notes_since(self._unsupported_pins(reported=True).get(("edge", edge.id)), edge)
            if since is not None:
                return supports_of(since) or [own]
        return [own, *given]

    def _edge_support(self, edge, vs: "SourceSet | None" = None) -> "str | None":
        """The file an edge's support rests on now: the usable file of the highest level among the files of its
        passages (`_support_passages`), else the first of those files (unusable), else None (no span the engine can
        place)."""
        vs = vs if vs is not None else self.verify_set()
        files = [h for span, name in self._support_passages(edge) if (h := self._span_holder(span, name, vs))]
        if not files:
            return None
        return self._best_of(files, vs) or files[0]

    def _node_support_file(self, node, vs: "SourceSet | None" = None) -> "str | None":
        """The file a node's support rests on: the usable file of the highest level among the files of its
        promotion spans (`grounding span:` / `grounding source:` paragraphs), else the first of them, or None."""
        from .groundplan import grounding_spans
        vs = vs if vs is not None else self.verify_set()
        files = [h for span, name in grounding_spans(node.body) if (h := self._span_holder(span, name, vs))]
        if not files:
            return None
        return self._best_of(files, vs) or files[0]

    def _claim_side(self, kind: str, item, vs: "SourceSet | None" = None) -> dict:
        """Where the support of a claim about to be failed lies, for the level veto. An edge: its best support
        (`_edge_support`; "none" with no span). A node: the file of its best promotion span; a node that is not
        a hypothesis was extracted from the configured sources, so it stands at their default level; a
        hypothesis with no span (a citation, or nothing yet) has no support to protect."""
        vs = vs if vs is not None else self.verify_set()
        if kind == "edge":
            return self._source_side(self._edge_support(item, vs), vs)
        held = self._node_support_file(item, vs)
        if held:
            return self._source_side(held, vs)
        if item.provenance not in (Provenance.HYPOTHESIZED, Provenance.INFERRED):
            side = note_label(self.evidence_policy(), "")
            side.pop("file", None)
            return side
        return {"class": "none"}

    def _failed_refusal(self, kind: str, item, refuted_by: str) -> "dict | None":
        """None when `item` may be stamped failed on the refutation `refuted_by` names, else the refusal (0.21.0).

        `refuted_by` is the counter-edge whose span refutes the claim. It is required once any external
        source is registered, so a refutation can never come from a file the engine did not place; with none
        registered a failed verdict without it is accepted as through 0.20.2 (the configured sources refuting
        themselves). When given it must be an existing counter-edge (`evidence.COUNTER_RELATIONS`) touching the
        claim, with a span the engine can place, and `evidence.failed_veto` must allow its source against the
        claim's: since 0.22.0 by level alone, for every source."""
        rid = (refuted_by or "").strip()
        if not rid:
            if self.evidence_registry():
                return {"error": "failed-needs-refuted-by",
                        "hint": "external sources are registered, so a failed verdict names the counter-edge "
                                "whose span refutes the claim (refuted_by=<its id>)"}
            return None
        try:
            owner = self._owner_of_edge(rid)
        except EdgeOwnerUnreadable as e:
            return {"error": self._scrub_error(f"refuted-by unreadable: {e}"), "refuted_by": rid}
        if owner is None:
            return {"error": "refuted-by-not-found", "refuted_by": rid}
        counter = next(e for e in owner.edges if e.id == rid)
        if counter.relation not in COUNTER_RELATIONS:
            return {"error": "refuted-by-not-a-counter-edge", "refuted_by": rid,
                    "hint": f"a refutation is an edge typed {', '.join(COUNTER_RELATIONS)}"}
        ends = {slug(item.source), slug(item.target)} if kind == "edge" else {item.id}
        if kind == "edge" and counter.id == item.id:
            return {"error": "refuted-by-is-the-claim", "refuted_by": rid}
        if not ({slug(counter.source), slug(counter.target)} & ends):
            return {"error": "refuted-by-unrelated", "refuted_by": rid,
                    "hint": "the counter-edge must touch the claim it refutes"}
        vs = self.verify_set()
        refuting = self._source_side(self._span_holder(counter.span, counter.source_file, vs), vs)
        claim = self._claim_side(kind, item, vs)
        code = failed_veto(claim, refuting)
        if code:
            return {"error": code, "refuted_by": rid, "claim_source": claim, "refuting_source": refuting,
                    "hint": _VETO_HINTS.get(code, "")}
        return None

    # ---- a claim whose passage left its file (0.27.0) ---------------------------------------------------------

    @staticmethod
    def _has_own_passage(edge) -> bool:
        """Whether `edge` is a claim with a passage of its own: a span, and not a proposal (whose span the write
        lane never keeps)."""
        return edge.provenance != Provenance.HYPOTHESIZED and bool(edge.span and edge.span.strip())

    @staticmethod
    def _own_file(edge, vs: "SourceSet") -> str:
        """The file a claim's passage belongs to (0.27.0): the file it names, when that is among the sources; for
        a claim that names none (written before files were recorded), the one file the graph is built from, when
        there is exactly one; else ``""``. A name that is not among the sources is never mapped to another file:
        that is how a moved file or another notes folder looks."""
        own = SourceSet._key(edge.source_file) if edge.source_file else ""
        if own:
            return own if vs.has_file(own) else ""
        content = vs.content_names
        return content[0] if len(content) == 1 else ""

    def _span_gone(self, edge, vs: "SourceSet | None" = None) -> "str | None":
        """Where a claim's passage stands now (0.27.0). None when the claim has no passage of its own (a proposal)
        or its span still verifies (in its file, or anywhere when it names no file among the sources);
        ``"gone"`` when its file (`_own_file`) no longer holds the span (a sentence deleted or rewritten);
        ``"unplaced"`` when no source holds the span and it has no file among the sources (a file moved or
        renamed, another notes folder, or a claim that names no file among several). A gone claim is judged again
        by `/burgess:kg-ground`; an unplaced one is not, because a configuration change looks the same as every
        sentence of a file deleted at once."""
        if not self._has_own_passage(edge):
            return None
        vs = vs if vs is not None else self.verify_set()
        if vs.verifies(edge.span, edge.source_file):
            return None
        return "gone" if self._own_file(edge, vs) else "unplaced"

    @staticmethod
    def _unplaced_refusal(edge) -> dict:
        own = SourceSet._key(edge.source_file) if edge.source_file else ""
        return {"error": "span-file-not-among-sources", "source_file": own or None,
                "hint": (f"no source holds this claim's span, and its file {own!r} is not among the sources "
                         if own else "no source holds this claim's span, and it names no file ")
                        + "(moved, renamed, or another notes folder): nothing is judged until its file is back "
                          "among the sources. Restore the file or the notes folder"}

    def _obsolete_refusal(self, edge, lane: "str | None") -> "dict | None":
        """None when `edge` may be marked obsolete, else the refusal (0.27.0). `obsolete` says a claim's passage
        left its file: the claim is superseded, not refuted. So it takes a claim with a passage of its own whose
        file is among the sources and no longer holds the span, and that is not negative memory: a rejected or
        failed claim stays what it is."""
        if not self._has_own_passage(edge):
            return {"error": "obsolete-needs-a-span",
                    "hint": "obsolete says a claim's passage left its file, and this edge has no passage of its own "
                            "(a proposal): judge it grounded with support, or rejected"}
        if edge.epistemic_state in FAILURE_STATES:
            return {"error": "obsolete-not-for-negative-memory", "epistemic_state": edge.epistemic_state.value,
                    "hint": "a rejected or failed claim is negative memory and stays so; obsolete is for a claim "
                            "whose passage left its file"}
        if lane is None:
            return {"error": "obsolete-span-still-present",
                    "hint": "its span still verifies against its file: judge the claim on that passage, grounded "
                            "or rejected"}
        if lane == "unplaced":
            return self._unplaced_refusal(edge)
        return None

    def _obsolete_terms_not_asked(self, edge, item_sig: str) -> "dict | None":
        """Why a claim whose passage left its file may not be marked obsolete yet (0.28.3), or None. Its grounder
        sees the sections of its file that share the most of the claim's own words (`_span_gone_view`), and a
        sentence the user rewrote in other words can share none of them: the passage that states the claim now
        then sits in a section the view leaves out, and the claim leaves the live graph while the notes still
        state it. So `obsolete` waits for one request of the grounder's (`kg_ground_item` with `terms`, ranked
        over that file) against the item and the sources as they are (`_current_request`), as a record of an
        item unsupported waits for one across languages (0.28.2, `_terms_not_asked`). Through 0.28.2 the
        contract allowed the request only across languages, and the 0.27.0 live test named the case: a rewrite
        that shares no word with the claim is marked obsolete. None for a claim with a move held for a second
        grounder, who declines it with `obsolete` and may not search (`terms-not-allowed`)."""
        if self._open_holds().get(("edge", edge.id)) is not None:
            return None
        if self._current_request("edge", edge.id, item_sig) is not None:
            return None
        own = self._own_file(edge, self.verify_set())
        return {"error": "terms-not-asked", "source_file": own or None, "max_terms": self.GROUND_TERMS_MAX,
                "hint": (f"before you mark this claim obsolete, ask its file once in other words: call "
                         f"kg_ground_item(target_id, \"edge\", terms=\"…\") with at most {self.GROUND_TERMS_MAX} "
                         "words, in the file's language, saying what the claim says the way the rewritten text may "
                         "say it, and judge the sections of its file in `requested_context`. Then ground it on the "
                         "passage that states it (the verdict is held for a second grounder), or mark it obsolete")}

    def _reanchor(self, edge, support_span: str, vs: "SourceSet | None" = None) -> "tuple[tuple | None, dict | None]":
        """The passage a grounded verdict moves a gone claim's span to (0.27.0): ``((span, file), None)``, or
        ``(None, refusal)``. The passage is where the claim is stated now, so it must verify in a file the graph
        is built from (the notes, or a source registered to be built), its own file first; and the claim, once
        moved, must rest on usable support, as any grounding must (its `support:` segments count)."""
        if not (support_span and support_span.strip()):
            return None, {"error": "span-gone-needs-passage",
                          "hint": "this claim's span left its file: ground it with the passage that states it now "
                                  "as support_span (the engine moves its span there and keeps the old one in its "
                                  "notes), or mark it obsolete with a note on what the text says now"}
        vs = vs if vs is not None else self.verify_set()
        restore = self._restore_fn()
        check = restore(support_span) if restore else support_span
        if not vs.verifies(check):
            return None, {"error": "support-span-not-in-source"}
        if len(normalize_text(check).replace(" ", "")) < MIN_SPAN_CHARS:
            return None, {"error": "support-span-too-short"}
        content = set(vs.content_names)
        holders = [f for f in vs.files_containing(check) if f in content]
        if not holders:
            return None, {"error": "passage-not-in-built-sources",
                          "hint": "the passage that states a claim must lie in a file the graph is built from (the "
                                  "notes, or a source registered to be built); when none states it any more, mark it "
                                  "obsolete"}
        own = self._own_file(edge, vs)
        holder = own if own in holders else holders[0]
        moved = copy.copy(edge)
        moved.span, moved.source_file = check, holder
        held = self._edge_support(moved, vs)
        if held is not None and not self._usable_file(held, vs):
            return None, self._unusable_refusal(held, vs)
        return (check, holder), None

    # ---- a rejected claim stated elsewhere in its file (0.33.0) -------------------------------------------------------

    def _rejected_move(self, edge, support_span: str, vs: "SourceSet | None" = None) -> "tuple[tuple | None, dict | None]":
        """The passage a grounded verdict moves a rejected claim's span to (0.33.0): ``((span, file), None)``, ``(None,
        None)`` when the verdict is no such move, or ``(None, refusal)``.

        A rejection judges the claim's own span. A grounder who grounds the claim on another passage of the same
        file, one that does not hold that span, grounds it on a passage the rejection never judged: that passage is
        where the claim is stated, so the claim's span moves there, as a gone claim's does (`_reanchor`), and the
        old one stays in its notes. The verdict overturns another grounder's rejection, so `kg_ground` holds it for a
        second grounder (`_hold_move`, or the 0.32.0 hold on request). It is no move when the passage holds the
        claim's span (its span and the sentence next to it, 0.29.5, which completes it where it stands), or lies in
        another file (another source's corroboration, 0.22.0): both keep the rules they had. A claim whose span left
        its file moves at once (0.27.0): its own sentence was rewritten, and the passage that states it now is that
        sentence moved, not another one."""
        if edge.epistemic_state != EpistemicState.REJECTED or not (support_span and support_span.strip()):
            return None, None
        if not self._has_own_passage(edge):
            return None, None
        vs = vs if vs is not None else self.verify_set()
        own = self._own_file(edge, vs)
        if not own:
            return None, None
        restore = self._restore_fn()
        check = restore(support_span) if restore else support_span
        if not vs.verifies(check, own) or normalize_text(edge.span) in normalize_text(check):
            return None, None
        if len(normalize_text(check).replace(" ", "")) < MIN_SPAN_CHARS:
            return None, {"error": "support-span-too-short"}
        moved = copy.copy(edge)
        moved.span, moved.source_file = check, own
        held = self._edge_support(moved, vs)
        if held is not None and not self._usable_file(held, vs):
            return None, self._unusable_refusal(held, vs)
        return (check, own), None

    @staticmethod
    def _held_move_refusal(edge, hold: dict, move: "tuple | None") -> "dict | None":
        """Why a grounded verdict cannot answer the grounding held on a rejected claim (0.33.0), or None. A second
        grounder confirms a held move by grounding the claim on the held passage: any other grounding would overturn
        the rejection on a passage the first grounder never cited, or leave the claim's span on the passage that was
        judged not to state it. A held grounding on the claim's own span (0.32.0) is confirmed on that span, and a
        move found while confirming it is another grounding, which nobody else has judged."""
        if (hold.get("verdict") or EpistemicState.GROUNDED.value) != EpistemicState.GROUNDED.value:
            return None   # a held rejection, withdrawal or refutation: its own gates decide
        if not hold.get("move"):
            if move is None:
                return None
            return {"error": "move-not-held",
                    "hint": ("the grounding held on this rejected claim cites its own span: confirm it on that span "
                             "(with the sentence next to it when the two together state it), or reject it, which "
                             "declines it. A passage elsewhere in its file is another grounding, for another pass")}
        held_span = str(hold.get("span") or "")
        if move is not None and normalize_text(move[0]) == normalize_text(held_span):
            return None
        return {"error": "move-held-needs-passage", "held_span": held_span,
                "hint": ("a grounding of this rejected claim on another passage of its file is held for a second "
                         "grounder: confirm it by grounding the claim with the held passage as support_span (the "
                         "engine moves its span there), or reject it, which declines the move and keeps the rejection")}

    def _hold_move(self, edge, sig: str, move: tuple, note: str) -> dict:
        """Hold the grounding of a rejected claim on another passage of its file for a second grounder (0.33.0,
        `_rejected_move`): the passage it would move to, with its file and the span it moves from. The first
        grounder's reason is kept for the record and never shown to the second one. The words of a request the
        grounder made against these sources go in `terms`, as a 0.24.6 hold's do."""
        from .groundaudit import read_audit_index
        request = self._current_request("edge", edge.id, sig)
        record = {"type": "hold", "verdict": EpistemicState.GROUNDED.value, "kind": "edge", "item": edge.id,
                  "item_sig": sig, "move": True, "state": edge.epistemic_state.value,
                  "terms": (request.get("terms") if request else None) or [],
                  "span": move[0][:3000], "support_file": move[1] or None, "from_span": (edge.span or "")[:3000],
                  "note": (note or "")[:1000],
                  "mark": read_audit_index(self.canon.root / GROUND_AUDIT).size,
                  "unsupported_mark": self._unsupported_marks()[0]}
        problem = self._log_ground_request(record)
        if problem:
            return {"ok": False, "error": problem}
        return {"ok": True, "held": True, "needs_confirmation": True, "kind": "edge", "target_id": edge.id,
                "verdict": EpistemicState.GROUNDED.value, "move": True,
                "hint": ("held: this claim was rejected on its span, and grounding it on another passage of its file "
                         "overturns that rejection, so it applies only when a second grounder agrees; its span would "
                         "move to the passage you cited. Report it as held; do not call kg_ground on it again")}

    @staticmethod
    def _append_body(existing: str, addition: str) -> str:
        """Append `addition` as its own paragraph to a node body, preserving any existing prose."""
        existing = (existing or "").rstrip("\n")
        return (existing + "\n\n" if existing else "") + addition

    def _owner_of_edge(self, edge_id: str) -> Node | None:
        # O(1) lookup via the derived index (id -> source) instead of an O(N) full-canon scan per
        # kg_ground call, which made draining the grounding queue quadratic (server-2). The index is
        # read-only here; on a miss (just-written edge not yet projected, or no index) fall back to a
        # scan so correctness never depends on derived freshness.
        #
        # Do NOT _ensure_projected() here (review-M3): every prior kg_ground bumps node.updated_at, so
        # is_stale() returns True on the next call and _ensure_projected would run a full
        # betweenness/gate reproject — making a /kg-ground drain O(N * V*E), exactly the quadratic the
        # index was added to remove. Correctness doesn't need freshness: a just-written edge the index
        # hasn't seen is found by the canon-scan fallback below.
        try:
            src = self.projector.owner_of_edge(edge_id)
            if src and self.canon.exists(src):
                node = self.canon.read_node(src)
                if any(e.id == edge_id for e in node.edges):
                    return node
        except Exception as e:  # noqa: BLE001 — index trouble must never break grounding; fall back
            logger.debug("edge-owner index lookup failed (%s); falling back to full canon scan", e)
        # Scan by note path (not all_nodes(), which silently DROPS a note that fails to parse): a
        # corrupt note owning this edge would otherwise make us return None and report a misleading
        # "edge not found", masking the real corruption. Remember an unreadable note that textually
        # references the id and, if the edge is found nowhere parseable, surface it as unreadable
        # (mirrors the node branch's "node unreadable"; review-low).
        unreadable: "Path | None" = None
        for p in self.canon.note_paths():
            try:
                n = self.canon.read_node(p.stem)
            except Exception:  # noqa: BLE001 — a corrupt note must not blind the scan to the rest
                try:
                    if edge_id in p.read_text(encoding="utf-8", errors="replace"):
                        unreadable = unreadable or p
                except OSError:
                    pass
                continue
            if any(e.id == edge_id for e in n.edges):
                return n
        if unreadable is not None:
            raise EdgeOwnerUnreadable(str(unreadable))
        return None

    def _audit_path(self) -> Path:
        """The grounding-audit log path. Thin accessor (the durability protocol lives in GroundAuditLog);
        kept because tests read the raw audit bytes through it."""
        return self._audit_log.path

    def _rewrite_endpoints(self, edge, old: str, new: str):
        """Rewrite an edge's old→new endpoints, recompute its deterministic id from the new endpoints,
        and report the integration-1 migration. Returns (changed, migration | None) where migration =
        (new_id, state_value) iff the id actually CHANGED and the edge is in a policed (verdict-or-
        obsolete) state — the load-bearing record that preserves grounding/failure memory across a
        rename, kept in ONE place so the two rename loops can never drift apart."""
        old_eid = edge.id
        # Match by slug, the key `old` already is: an endpoint stored as a label ('Meta RADAR' for
        # meta-radar, written before 0.4.6 or by hand) names the same node, and an exact match missed it.
        if slug(edge.source) == old:
            edge.source = new
        if slug(edge.target) == old:
            edge.target = new
        edge.id = edge_id(edge.source, edge.relation, edge.target)  # keep id consistent with endpoints
        changed = edge.id != old_eid
        migration = ((edge.id, edge.epistemic_state.value)
                     if changed and edge.epistemic_state in GROUNDABLE_STATES else None)
        return changed, migration

    def kg_rename(self, old_id: str, new_id: str, *, message: str = "kg_rename") -> dict:
        """Rename a node and rewrite every edge endpoint referencing it (single-canonical-edge safe)."""
        old, new = slug(old_id), slug(new_id)
        # Lease FIRST, then read the canon fresh under it and compute the migration set + touched
        # notes before write_nodes (the rationale lives on _try_writer_lease; the rename-specific
        # hazard: reading before locking let a concurrent verdict on a SIBLING edge of a touched node
        # be clobbered by this rename's stale verbatim write — a lost update of grounding memory the
        # reconciler can't recover, F17/L5).
        if not self._try_writer_lease():
            return {"ok": False, "error": self._LOCKED_ERROR, "old": old, "new": new}
        try:
            if not self.canon.exists(old):
                return {"ok": False, "error": "node not found"}
            if self.canon.exists(new):
                return {"ok": False, "error": "target id exists"}
            try:
                node = self.canon.read_node(old)  # corrupt/invalid-UTF-8 note → structured error (F13/L1)
            except Exception as e:  # noqa: BLE001 — surface as a structured error, not an MCP exception
                return {"ok": False, "error": self._scrub_error(f"node unreadable: {e}"),
                        "old": old, "new": new}
            # A rename recomputes edge ids (and the node id), but the kg_ground audit record + reconciler
            # baseline are keyed by those ids. Collect every policed-state (verdict OR obsolete) item whose
            # id CHANGES so we can write a migrating audit record for the NEW id — otherwise the reconciler
            # sees a verdict at an id with no audit record and re-quarantines it, silently erasing the
            # grounding/failure memory (integration-1).
            migrations: list[tuple[str, str]] = []  # (new_key, state_value)
            if node.epistemic_state in GROUNDABLE_STATES:
                migrations.append((f"node:{new}", node.epistemic_state.value))
            node.id = new
            for e in node.edges:
                _, mig = self._rewrite_endpoints(e, old, new)
                if mig:
                    migrations.append(mig)
            node.edges = self._dedup_rename_edges(node.edges)
            touched = [node]
            for other in self.canon.all_nodes():
                if other.id == old:
                    continue
                node_changed = False
                for e in other.edges:
                    changed, mig = self._rewrite_endpoints(e, old, new)
                    node_changed |= changed
                    if mig:
                        migrations.append(mig)
                if node_changed:
                    other.edges = self._dedup_rename_edges(other.edges)
                    touched.append(other)
            # Emit the migrating audit records (compensated by truncation if the batch rolls back, like
            # kg_ground), then write the corrected nodes VERBATIM (merge=False): merging would
            # re-introduce each note's pre-rename edges (different id -> not deduped) and leave dangling
            # old endpoints. The offset/truncate dance lives in GroundAuditLog.audited_write, shared with
            # kg_ground; here the failure SIGNAL is info.rolled_back from write_nodes, not a caught exception.
            def _attempt():
                info = self.canon.write_nodes(touched, message=message, commit=False, merge=False)
                return (not info.rolled_back), info

            records = [(new_key, EpistemicState.UNVERIFIED.value, state, "agent")
                       for new_key, state in migrations]
            with self._critical_write():
                info = self._audit_log.audited_write(records, _attempt)
            if info.rolled_back:
                # the batch rolled back — do NOT unlink the old note, or the node would be lost entirely
                # (its migrating audit records were already truncated by GroundAuditLog.audited_write).
                # scrub: info.error can embed an absolute vault path (str of the write fault), and the
                # _tool_result envelope never scrubs a returned dict — mirror the sibling branch below (review-r7).
                return {"ok": False, "error": self._scrub_error(f"rename rolled back: {info.error}"),
                        "old": old, "new": new}
            try:
                self.canon.node_path(old).unlink(missing_ok=True)
            except OSError as e:  # the new note already landed; surface a structured error, not a raw raise
                return {"ok": False, "old": old, "new": new, "touched": [n.id for n in touched],
                        "error": self._scrub_error(f"rename wrote '{new}' but could not remove old '{old}': {e}")}
            self._commit_paths(touched, old, message)
            return {"ok": True, "old": old, "new": new, "touched": [n.id for n in touched]}
        finally:
            self.canon.release_lock()

    @staticmethod
    def _merge_edge_pair(a: Edge, b: Edge) -> Edge:
        """Coalesce two edges that collide on ONE canonical id into a single edge — the dedup step of
        kg_merge — deterministically and WITHOUT forging, upgrading, or inventing a verdict/span.

        The merged epistemic_state is whichever of the two ranks higher (failed/rejected sticky as
        never-pruned negative information §1.7, else grounded > unverified), so the state is ALWAYS one
        a real edge already held. The verbatim span and verdict note are kept non-empty (never invented),
        and the verdict attribution (`verdict_by`/`verdict_at`) travels WITH the winning state so a
        grounded/failed edge is never left as a verdict floating over empty support (§1.8).

        The edge folded away keeps its passages (0.37.6): its span, and the `also stated:` passages its notes
        held, stay on the merged edge as `also stated:` segments (`_carry_passages`), unless the merged edge
        already holds them. Through 0.37.5 only the winner's span and notes were kept, so the section the other
        edge quoted lost its coverage, and the next build read it again as never extracted, free to coin the
        retired id once more. The 2026-12-07 field merge of `a-estrella-optimo` into `optimalidad-de-a-estrella`
        dropped the cell of the report's §5 table, the only claim that section had given. The `support:` and
        `span was:` segments of the folded edge's notes are not carried: they record its verdict, which the
        merge does not keep.

        Either order keeps the same state and, up to `ALSO_MAX`, the same passages. On a full tie (the same state
        and provenance) the first edge wins: its span, notes and verdict attribution stay, and the second's span
        joins them as an `also stated:` passage."""
        ra, rb = _MERGE_STATE_RANK[a.epistemic_state], _MERGE_STATE_RANK[b.epistemic_state]
        if ra != rb:
            hi, lo = (a, b) if ra > rb else (b, a)
        else:
            # same state — keep the record carrying real evidence so its span + verdict stay paired.
            hi, lo = ((a, b) if _MERGE_PROV_RANK[a.provenance] >= _MERGE_PROV_RANK[b.provenance]
                      else (b, a))
        state = hi.epistemic_state
        # Keep a non-empty verbatim span, preferring the winning-state edge's (the span its verdict
        # cited). A surviving real span IS span-present; otherwise keep the stronger spanless provenance.
        span = hi.span or lo.span
        if span:
            provenance = Provenance.SPAN_PRESENT
        else:
            provenance = (a.provenance if _MERGE_PROV_RANK[a.provenance] >= _MERGE_PROV_RANK[b.provenance]
                          else b.provenance)
        verdict_by, verdict_at = ((hi.verdict_by, hi.verdict_at)
                                  if state in GROUNDABLE_STATES else (None, None))
        merged = Edge(source=hi.source, target=hi.target, relation=hi.relation,
                      provenance=provenance, authored_by=hi.authored_by, epistemic_state=state,
                      span=span, source_file=hi.source_file or lo.source_file,
                      confidence=hi.confidence, confidence_score=hi.confidence_score,
                      verdict_by=verdict_by, verdict_at=verdict_at, notes=(hi.notes or lo.notes))
        from .evidence import also_passages
        KGEngine._carry_passages(merged, [(lo.span, lo.source_file)] + also_passages(lo.notes))
        return merged

    def _dedup_rename_edges(self, edges: "list[Edge]") -> "list[Edge]":
        """Coalesce edges that collide on ONE canonical id AFTER a rename rewrote their endpoints —
        the dedup half of kg_rename, mirroring `_rewrite_dedup_edges` (which serves kg_merge) but on
        edges whose ids were ALREADY recomputed by `_rewrite_endpoints`. Two edges can only collide on
        an id iff they share a source, and a note holds only its own source's edges, so a collision is
        always within ONE note — this dedup is per-note. Collisions coalesce via the negative-info-
        sticky, never-forging `_merge_edge_pair`, so a grounding verdict / §1.7 failure memory survives a
        rename instead of being silently dropped by the downstream `{e.id: e}` collapse (review-r8-1).

        UNLIKE kg_merge's `_rewrite_dedup_edges`, self-loops are NOT dropped: a rename that yields
        `new→new` (from a pre-rename `old→old` self-relation, or an `old→new`/`new→old` edge) is a
        distinct edge, not the merge artifact of collapsing two nodes into one. A rename only carries what
        the canon already holds; since 0.5.2 the write boundary refuses to create a self-loop (`self-loop`),
        so one here comes from an older canon, a hand edit, or kg_merge's preserved failure memory."""
        survivors: "dict[str, Edge]" = {}
        for e in edges:
            prev = survivors.get(e.id)
            survivors[e.id] = e if prev is None else self._merge_edge_pair(prev, e)
        return list(survivors.values())

    def _rewrite_dedup_edges(self, edges: "list[Edge]", frm: str, into: str, report: dict):
        """Rewrite every `frm`→`into` endpoint on a node's edge list, recompute each deterministic id,
        DROP self-loops (a rewrite that collapsed source==target), and DEDUP edges that now share one
        canonical id via `_merge_edge_pair`. Two edges can only collide on an id iff they share a source
        (edge_id is a function of source), and a node file holds only its own source's edges — so a
        collision is always within ONE file, which is why this dedup is per-node. Mutates `report`'s
        counters and returns (deduped_edges, changed).

        `report["lost"]` (0.42.2) gets each grounded claim that no longer stands as one, as ``(the edge as it was, the
        one at its id now or None, the rejected or failed edge it folded into, as it was)``: negative information wins
        a collision (§1.7) and a self-loop is dropped, so either way the grounding goes. `report["outvoted"]` gets
        the unverified ones a rejected edge took in the same way, which no grounder would ever judge."""
        survivors: dict[str, Edge] = {}
        changed = False
        was = [copy.copy(e) for e in edges]
        for e in edges:
            # by slug, the key `frm`/`into` already are (see _rewrite_endpoints): a label-form endpoint
            # names the same node
            rewritten = (slug(e.source) == frm) or (slug(e.target) == frm)
            if slug(e.source) == frm:
                e.source = into
            if slug(e.target) == frm:
                e.target = into
            e.id = edge_id(e.source, e.relation, e.target)
            if rewritten:
                report["edges_rewritten"] += 1
                changed = True
            if slug(e.source) == slug(e.target):  # the rewrite collapsed an endpoint pair into a self-loop
                # Negative information is NEVER pruned (§1.7): a failed/rejected edge lying directly
                # between the two merged nodes must survive the merge as a degenerate self-loop so its
                # verdict + span stay in falsification_counters. Only a positive/unverified self-loop is
                # discarded (review: merge-selfloop-drops-negative-info). A preserved negative self-loop
                # falls through to the survivors/dedup path below (its migrating audit record is emitted
                # by kg_merge's precisely-sized `migrations` set, since its id changed).
                if e.epistemic_state not in (EpistemicState.FAILED, EpistemicState.REJECTED):
                    report["self_loops_dropped"].append(e.id)
                    changed = True
                    continue
                changed = True
            prev = survivors.get(e.id)
            if prev is None:
                survivors[e.id] = e
            else:
                survivors[e.id] = self._merge_edge_pair(prev, e)
                report["edges_deduped"].append(
                    {"id": e.id, "state": survivors[e.id].epistemic_state.value})
                changed = True
        for old, e in zip(was, edges):
            if old.epistemic_state not in (EpistemicState.GROUNDED, EpistemicState.UNVERIFIED):
                continue
            # a rejected claim between the two stays as a self-loop, and that is nothing to judge a claim against
            stands = survivors.get(e.id) if slug(e.source) != slug(e.target) else None
            if stands is not None and stands.epistemic_state not in (EpistemicState.FAILED, EpistemicState.REJECTED):
                continue
            against = next((o for o, x in zip(was, edges) if stands is not None and x.id == e.id
                            and o.epistemic_state == stands.epistemic_state), None)
            if old.epistemic_state == EpistemicState.GROUNDED:
                report["lost"].append((old, stands, against))
            elif stands is not None:
                report["outvoted"].append((old, stands, against))
        return list(survivors.values()), changed

    @staticmethod
    def _merge_report() -> dict:
        return {"edges_rewritten": 0, "edges_deduped": [], "self_loops_dropped": [], "lost": [], "outvoted": []}

    def _would_lose(self, frm: str, into: str, nodes: "dict[str, Node]") -> list:
        """What is verified and merging ``frm`` into ``into`` would lose (`_rewrite_dedup_edges`), on copies of the edges
        of ``nodes``: nothing changes. Which claims go does not depend on the direction. An idea's own verdict does: a
        verified idea folded into a concept that is not verified goes with its node."""
        report = self._merge_report()
        self._rewrite_dedup_edges([copy.copy(e) for i in (into, frm) for e in nodes[i].edges], frm, into, report)
        for n in nodes.values():
            # a claim of another node moves only when it points at the retired one
            if n.id not in (frm, into) and any(slug(e.target) == frm for e in n.edges):
                self._rewrite_dedup_edges([copy.copy(e) for e in n.edges], frm, into, report)
        idea = nodes[frm] if nodes[frm].epistemic_state == EpistemicState.GROUNDED else None
        if idea is not None and nodes[into].epistemic_state != EpistemicState.GROUNDED:
            report["lost"].append((idea, None, None))
        return report["lost"]

    def kg_merge(self, from_id: str, into_id: str, node_type: str = "", user_accepts_loss: bool = False, *,
                 message: str = "kg_merge") -> dict:
        """Merge node `from_id` INTO `into_id`: rewrite every edge endpoint referencing `from_id` to
        `into_id`, dedup edges that then collide on one canonical id (negative-info-sticky, never forging
        a verdict), drop the self-loops the rewrite creates, and RETIRE `from_id`. A DELIBERATE merge —
        deliberately a distinct verb from kg_rename, which stays strict (errors on a target collision) so
        a name clash can never silently fold two concepts together. Operates on the CANON only (never the
        projection seam); the reconciler re-attaches surviving verdicts to their new ids (§1.8).

        ``node_type`` (0.40.0) is the type the one node keeps, one of the two nodes' own, and is the user's choice.
        Two nodes of different declared types merge only with it: without it the merge is refused and the answer
        gives both types, so no type is ever overwritten unasked. Through 0.39.0 such a pair could not be merged at
        all, and no tool changes a node's type. Of the 70 pairs of nodes in the seven test graphs that two judges
        read as one concept (2027-01-01), 24 have different types, `rl` and `aprendizaje-por-refuerzo` among them:
        two extractors often type one concept differently (an `operation`, a `primitive`).

        ``into`` keeps the retired node's names as its own other names (``also_called``, 0.40.0,
        ``buildplan.other_names``), so a section or a search that uses one of them finds it.

        **What it loses (0.42.2).** A verified claim of one node that the other holds rejected becomes rejected, since
        negative information wins (§1.7), and a verified claim that relates the two is dropped. Through 0.42.1 the
        answer gave only the state left (`state: rejected`) or the id dropped, so nobody was told: in the end-to-end
        run of 2027-01-01 one of 19 merges cost a verified claim, and two of the six pairs its review of the whole
        graph offered would have undone a grounder's correction. A merge has no undo, so one that loses a verified
        claim is refused with ``would_lose`` until ``user_accepts_loss``: the user answers, having read it.

        The user has said that the two are one thing, so their two verdicts on it cannot both hold, and the rejection
        was given without the other's passage. The claim is queued to be judged again on it (`_note_merged`).

        **A node judged not to stand (0.42.4)** merges only with one that has the same verdict
        (`sameconcept.judged_apart`). Through 0.42.3 a rejected idea merged into a concept went with its verdict and
        its reason, and a concept of the notes merged into a rejected idea became rejected, both unsaid. A rejection
        is negative memory (§1.7): no write, no edit by hand (`Reconciler._restore_erased_negative`) and no withdrawal
        lifts one, so ``user_accepts_loss`` does not either. The refusal gives the reason and, for an idea, the command
        that has it judged again. Two nodes with the same verdict merge, and the one that stays keeps both reasons."""
        frm, into = slug(from_id), slug(into_id)
        node_type = (node_type or "").strip()
        if frm == into:
            return {"ok": False, "error": "cannot merge a node into itself", "from": frm, "into": into}
        # Lease FIRST, then read everything fresh under it — same ordering as kg_rename/kg_ground
        # (the rationale lives on _try_writer_lease, F17/L5).
        if not self._try_writer_lease():
            return {"ok": False, "error": self._LOCKED_ERROR, "from": frm, "into": into}
        try:
            if not self.canon.exists(frm):
                return {"ok": False, "error": "source node not found", "from": frm, "into": into}
            if not self.canon.exists(into):
                return {"ok": False, "error": "target node not found", "from": frm, "into": into}
            try:
                from_node = self.canon.read_node(frm)   # corrupt/invalid-UTF-8 note → structured error
                into_node = self.canon.read_node(into)
            except Exception as e:  # noqa: BLE001 — surface as a structured error, not an MCP exception
                return {"ok": False, "error": self._scrub_error(f"node unreadable: {e}"),
                        "from": frm, "into": into}
            # Typing safety: keep `into`'s node_type/label, but REFUSE a merge that would silently
            # overwrite one DECLARED type with a different one — a wrong merge must not corrupt typing.
            # An undeclared-type placeholder on either side is not a conflict (it carries no commitment).
            # Since 0.40.0 the user may say which of the two types stays (`node_type`), and then it is not silent.
            types = {"from_type": from_node.node_type, "into_type": into_node.node_type}
            apart = sameconcept.judged_apart(from_node, into_node)
            if apart:
                return self._merge_judged_refusal(*apart, frm, into)
            if node_type and (node_type == UNDECLARED_TYPE or node_type not in types.values()):
                return {"ok": False, "error": "node_type must be the type of one of the two nodes",
                        **types, "from": frm, "into": into}
            others = [n for n in self.canon.all_nodes() if n.id not in (frm, into)]
            lost = self._lost_view(self._would_lose(frm, into, {n.id: n for n in (from_node, into_node, *others)}))
            if not node_type and not _types_mergeable(from_node.node_type, into_node.node_type):
                return {"ok": False, "error": "node_type conflict — refusing to merge", **types,
                        "hint": _MERGE_TYPES_HINT, "from": frm, "into": into, **({"would_lose": lost} if lost else {})}
            if lost and not user_accepts_loss:
                return {"ok": False, "error": "the merge would lose verified claims", "would_lose": lost,
                        "hint": _MERGE_LOSS_HINT, "from": frm, "into": into}
            into_node.node_type = node_type or into_node.node_type
            into_node.also_called = other_names(into_node, from_node)
            if from_node.epistemic_state in FAILURE_STATES:     # then both have that verdict (`judged_apart`)
                kept = sameconcept.verdict_paragraphs(into_node)
                for paragraph in sameconcept.verdict_paragraphs(from_node):
                    if paragraph not in kept:
                        into_node.body = self._append_body(into_node.body, paragraph)

            # Snapshot every (edge_id, state) present BEFORE the rewrite. We emit a migrating audit
            # record ONLY for a surviving policed edge whose (id, state) is NEW — i.e. its verdict now
            # sits where the audit history can't justify it (the rewrite changed its id, OR a dedup
            # lifted the state at an existing id). An edge whose (id, state) is unchanged already has its
            # baseline record, so we leave no spurious spendable record behind (mirrors kg_rename's
            # precisely-sized migration set; §1.8).
            pre_states = {(e.id, e.epistemic_state.value)
                          for n in [from_node, into_node, *others] for e in n.edges}

            report = self._merge_report()
            # `into` absorbs its own edges PLUS every edge sourced at `from` (all of which rewrite onto
            # `into`); rewrite + dedup the combined list as one file.
            into_node.edges, _ = self._rewrite_dedup_edges(
                list(into_node.edges) + list(from_node.edges), frm, into, report)
            touched = [into_node]
            for n in others:
                n.edges, changed = self._rewrite_dedup_edges(n.edges, frm, into, report)
                if changed:
                    touched.append(n)

            migrations = [(e.id, e.epistemic_state.value)
                          for e in (into_node.edges + [e for n in others for e in n.edges])
                          if e.epistemic_state in GROUNDABLE_STATES
                          and (e.id, e.epistemic_state.value) not in pre_states]
            records = [(eid, EpistemicState.UNVERIFIED.value, state, "agent")
                       for eid, state in migrations]

            def _attempt():
                # merge=False: every endpoint is already rewritten + deduped, so re-merging would
                # re-introduce the pre-rewrite edges (different id → not deduped) — same posture as
                # kg_rename. The failure SIGNAL is info.rolled_back, not a caught exception.
                info = self.canon.write_nodes(touched, message=message, commit=False, merge=False)
                return (not info.rolled_back), info

            with self._critical_write():
                info = self._audit_log.audited_write(records, _attempt)
            if info.rolled_back:
                # the batch rolled back — do NOT unlink `from` (its migrating records were already
                # truncated by audited_write); the graph is left exactly as it was.
                # scrub: info.error can embed an absolute vault path (str of the write fault), and the
                # _tool_result envelope never scrubs a returned dict — mirror the sibling branch below (review-r7).
                return {"ok": False, "error": self._scrub_error(f"merge rolled back: {info.error}"),
                        "from": frm, "into": into}
            try:
                self.canon.node_path(frm).unlink(missing_ok=True)  # retire the now-empty source node
            except OSError as e:
                return {"ok": False, "from": frm, "into": into, "touched": [n.id for n in touched],
                        "error": self._scrub_error(f"merge wrote '{into}' but could not remove old '{frm}': {e}")}
            self._commit_paths(touched, frm, message)
            again = self._note_merged(report)
            return {"ok": True, "from": frm, "into": into, "touched": [n.id for n in touched],
                    "node_type": into_node.node_type,
                    **({"verified_lost": lost} if lost else {}), **({"judged_again": again} if again else {}),
                    **(self._scrub_egress({"also_called": into_node.also_called}) if into_node.also_called else {}),
                    "edges_rewritten": report["edges_rewritten"],
                    "edges_deduped": report["edges_deduped"],
                    "self_loops_dropped": report["self_loops_dropped"],
                    "nodes": len(others) + 1,
                    "edges": sum(len(n.edges) for n in others) + len(into_node.edges)}
        finally:
            self.canon.release_lock()

    def _merge_judged_refusal(self, judged: Node, other: Node, frm: str, into: str) -> dict:
        """What `kg_merge` answers when ``judged`` is rejected or failed and ``other`` has not that verdict (0.42.4).
        ``judge_again`` is the command that has an idea judged again; a refuted node, and a node no generator
        proposed, have none (`kg_ground_plan(reexamine=True)` queues neither)."""
        scrubber = Scrubber(self.sensitivity)
        again = (judged.epistemic_state == EpistemicState.REJECTED and judged.provenance == Provenance.HYPOTHESIZED)
        return {"ok": False, "error": "one of the two nodes is judged not to stand",
                "judged": sameconcept.judged_view(judged, lambda text: scrubber.scrub(text)[0]),
                "other": {"id": other.id, "state": other.epistemic_state.value}, "hint": _MERGE_JUDGED_HINT,
                **({"judge_again": f"/burgess:kg-ground --reexamine {judged.id}"} if again else {}),
                "from": frm, "into": into}

    def _lost_view(self, lost: list) -> "dict | None":
        """What a merge would lose (`_would_lose`), as the user is shown it, or None."""
        scrubber = Scrubber(self.sensitivity)
        return sameconcept.losses(lost, lambda text: scrubber.scrub(text)[0]) if lost else None

    def _note_merged(self, report: dict) -> "list[str]":
        """After a merge (0.42.2): keep, for each claim left rejected, the passage of the verified or waiting claim
        that folded into it, and return those claims. It is a `restated` record (0.38.32) with ``merged_from``, so
        `kg_ground_plan` queues the claim to be judged again and its grounder is shown that passage.

        A verified claim always comes back: two grounders gave opposite verdicts on what the user says is one claim,
        on one passage or on two. A waiting one comes back only when its passage is another statement than the
        rejected claim's own, which its grounder has judged. A `failed` claim never does: a counter-edge refuted it.
        Never fatal: the merge already landed, and the passages stay in the claim's notes."""
        from .groundaudit import read_audit_index
        again: "list[str]" = []
        try:
            vs, units = self.verify_set(), {}
            mark = read_audit_index(self.canon.root / GROUND_AUDIT).size
            for old, stands, against in report["lost"] + report["outvoted"]:
                if stands is None or stands.epistemic_state != EpistemicState.REJECTED:
                    continue
                verified = old.epistemic_state == EpistemicState.GROUNDED
                for span, source_file in (self._support_passages(old) if verified else [(old.span, old.source_file)]):
                    if not (span or "").strip() or not vs.verifies(span, source_file or ""):
                        continue
                    if not verified and against is not None and self._same_statement(span, against.span, vs, units):
                        continue
                    problem = self._log_ground_request({
                        "type": "restated", "kind": "edge", "item": stands.id, "state": stands.epistemic_state.value,
                        "span": span, "source_file": SourceSet._key(source_file) if source_file else "", "mark": mark,
                        "merged_from": sameconcept.claim_text(old), "was": old.epistemic_state.value})
                    if problem:
                        logger.warning("a merged claim's passage was not kept to be judged (%s)", problem)
                    elif stands.id not in again:
                        again.append(stands.id)
        except Exception as e:  # noqa: BLE001 — the merge already landed; never report it as failed for this
            logger.warning("merged claims not queued to be judged again (%s)", type(e).__name__)
        return again

    def kg_metrics(self, digest: bool = False) -> dict:
        """Summary counts. ``digest=True`` adds ``canon_digest`` (``_canon_digest``, 0.19.1)."""
        out = self._metric_counts()
        if digest:
            out["canon_digest"] = self._canon_digest()
        return out

    def _canon_digest(self) -> str:
        """sha256 over the canon's note files, each one's name and bytes, in name order (0.19.1). Equal
        digests mean not one note changed in between, which counts cannot say.

        /burgess:kg-perturb checks that its second construction's build left the primary canon alone, and
        through 0.19.0 it compared node and edge counts. But since 0.19.0 that build writes the graph's own
        ids, and declares those nodes with a label and body from the second text. A write that lost its
        `construction=` routing would therefore land on the primary as deduped writes, and
        `_merge_into_existing` adopts an incoming label on any note and an incoming body on an unverified
        one. Counts stay identical. The field run of 2026-11-16 (20 nodes, all the graph's) left the canon byte-identical,
        but only its session's own Bash hash could show that; the field project has no git, so an overwrite
        there could not be undone. Read from disk, never from a cache, so a write the baseline cache has not
        seen still moves it. An unreadable note is hashed by name with a marker, so a note that vanishes
        or locks mid-read moves the digest instead of raising."""
        h = hashlib.sha256()
        for p in self.canon.note_paths():
            h.update(p.name.encode("utf-8") + b"\0")
            try:
                data = p.read_bytes()
            except OSError:
                h.update(b"\0unreadable\0")
                continue
            h.update(len(data).to_bytes(8, "big"))
            h.update(data)
        return h.hexdigest()

    def _metric_counts(self) -> dict:
        # When the derived index is already fresh, serve counts from it with O(1) SQL instead of
        # re-parsing the whole canon (server-3). kg_metrics is not itself a projection trigger, so when
        # the index is stale we fall back to the authoritative canon parse rather than forcing a project.
        try:
            if self.projector.db_path.exists() and not self.projector.is_stale():
                con = self.projector._ro()
                try:
                    n = con.execute("SELECT COUNT(*) FROM nodes").fetchone()[0]
                    e = con.execute("SELECT COUNT(*) FROM edges").fetchone()[0]
                    by_state = dict(con.execute(
                        "SELECT epistemic_state, COUNT(*) FROM edges GROUP BY epistemic_state"))
                finally:
                    con.close()
                return {"nodes": n, "edges": e, "edges_by_epistemic_state": by_state}
        except Exception as e:  # noqa: BLE001 — any index hiccup falls back to the canon parse below
            logger.debug("metrics index read failed (%s); falling back to canon parse", e)
        nodes = self.canon.all_nodes()
        edges = [e for n in nodes for e in n.edges]
        by_state = dict(Counter(e.epistemic_state.value for e in edges))  # same idiom as kg_status
        return {"nodes": len(nodes), "edges": len(edges), "edges_by_epistemic_state": by_state}

    @staticmethod
    def _span_groups(edges, texts) -> "tuple[dict[str, set[str]], set[str]]":
        """``(named, anywhere)``: the distinct normalized spans of ``edges``, grouped the way the boundary
        VERIFIED them (SourceSet.verifies). An edge whose `source_file` names a declared basename counts
        toward THAT file only (``named[basename]``), and an empty or unknown one (a single-source canon
        written before R4, an agent typo) toward any file (``anywhere``), as the lenient check accepted
        it. Pooling every edge's span across files let a short span of one document ("Sin grupo de
        control.") mark a section of ANOTHER document covered, so a resumed build would have skipped that
        section (field report on 0.4.5). Shared by kg_status's coverage and kg_build_plan's."""
        from .evidence import also_passages
        named: dict[str, set[str]] = {}
        anywhere: set[str] = set()
        for e in edges:
            # the edge's span, then (0.23.1) every other passage a later section quoted for it
            for span, source_file in [(e.span, e.source_file)] + also_passages(getattr(e, "notes", "")):
                sp = normalize_text(span) if span and span.strip() else ""
                if not sp:
                    continue
                key = SourceSet._key(source_file) if source_file else ""
                (named.setdefault(key, set()) if key in texts else anywhere).add(sp)
        return named, anywhere

    def _coverage(self, edges) -> dict:
        """Which configured source files / `##` sections already have at least one ANCHORED (span-present)
        edge — the resume signal: a section with no covered span hasn't been extracted yet. Reads the
        source text (cheap, memoized) + the canon spans only; never the derived layer."""
        try:
            texts = self.source_set().texts  # {basename → raw_text} (a property)
        except Exception as e:  # noqa: BLE001 — a source-read hiccup degrades coverage, never crashes kg_status
            return {"files": [], "sections": [], "note": f"source unavailable ({type(e).__name__})"}
        # DEDUP the normalized spans (many edges re-cite the same span) so the scan below is bounded by
        # DISTINCT spans, then INVERT the matching: walk each span once, marking the file + every section
        # it anchors and SKIPPING anything already covered, so a covered section/file is never re-scanned
        # and the loop short-circuits once a file is fully covered. Identical result to the old per-section
        # `any(sp in body for sp in spans)` (covered iff some span is a substring), without the
        # files×sections×spans worst case.
        #
        named, anywhere = self._span_groups(edges, texts)
        files, sections = [], []
        for fname, raw in texts.items():
            spans = named.get(fname, set()) | anywhere
            # the SAME `##` unit /kg-build extracts per subagent — the rule is single-homed in
            # sources.split_sections (review-r5), shared with the headless backend's slicer.
            secs = split_sections(raw, preamble_title=PREAMBLE_TITLE)
            # 0.42.0: a title and a byline before the first heading are no section here either. Through 0.41.2 they
            # were one, which no build planned, so such a file never counted as covered in full.
            if opens_with_a_byline(raw):
                secs = secs[1:]
            norm_bodies = [normalize_text(body) for _title, body in secs]
            covered_flags = [False] * len(secs)
            norm_file = normalize_text(raw)
            file_covered = False
            remaining = len(secs)  # sections still uncovered
            for sp in spans:
                if file_covered and remaining == 0:
                    break  # nothing left to discover in this file
                if not file_covered and sp in norm_file:
                    file_covered = True
                if remaining:
                    for i, nb in enumerate(norm_bodies):
                        if not covered_flags[i] and sp in nb:
                            covered_flags[i] = True
                            remaining -= 1
            for (title, _body), covered in zip(secs, covered_flags):
                sections.append({"file": fname, "title": title, "covered": covered})
            files.append({"file": fname, "covered": file_covered,
                          "sections": len(secs), "covered_sections": sum(covered_flags)})
        return {"files": files, "sections": sections}

    def _source_info(self) -> dict:
        """The engine-resolved source — the single source of truth for /kg-build's Step 0 (FALLO 3).

        The MCP server process receives the configured source via ``KG_SOURCE_PATH`` (from
        ``.mcp.json``'s ``${user_config.source_path}``) and dequotes/resolves it here; the model's Bash
        tool shell does NOT (the host injects userConfig options only into the server process env). So a
        command that resolved the path from a shell env var read it as EMPTY and silently fell back to
        ``examples/source.md`` — ignoring a REQUIRED, configured ``source_path``. Exposing the already-
        resolved path here lets /kg-build read it from this tool instead of the (absent) env var, and lets
        it fail loud when nothing is configured rather than building the demo corpus by surprise.

        ``path`` is the configured/resolved path string (or None when nothing is configured — the demo
        fallback only fires when it exists under the project); ``exists`` is True iff it resolves to at
        least one readable ``.md``/``.txt`` file; ``files`` is the ordered basename list (R4). It echoes
        the user's OWN declared config back to their OWN session — no canon content crosses here."""
        sp = self.notes_path
        origin = self._sources.notes_origin()
        try:
            files = self.source_set().basenames
        except Exception as e:  # noqa: BLE001 — a source-read hiccup still reports the path, never crashes kg_status
            return {"path": str(sp) if sp else None, "notes_from": origin, "exists": False, "files": [],
                    "note": f"source unreadable ({type(e).__name__})"}
        if sp is None and not files:
            return {"path": None, "notes_from": origin, "exists": False, "files": []}
        # `path` is where the notes are, and `notes_from` says whose choice that is (0.23.0): the project's
        # policy or the plugin's source_path. `files` is what a build reads, the registered copies marked
        # `build` included, so under build_from_notes off it no longer pairs the notes folder with those copies.
        return {"path": str(sp) if sp else None, "notes_from": origin, "exists": bool(files), "files": files,
                "builds_from": ("notes" if self.evidence_policy().build_from_notes else "registered sources")}

    def kg_status(self) -> dict:
        """A cheap, projection-FREE status + coverage probe (resume a partial build after any transport
        hiccup without grepping the filesystem). Reads ONLY the canon (and the source text for coverage) —
        it never triggers or refreshes the derived layer, so it is safe and instant even mid-build while a
        projection would be expensive. Reports node/edge counts, edges by epistemic state, the
        still-`unverified` grounding-queue size, the engine-resolved `source` (path + files — /kg-build's
        source of truth, FALLO 3), and which source files/`##` sections already have an anchored edge.
        `derived_present` is a path-existence check only (no db open); `projection_degraded` echoes any
        last reprojection failure (a read, not this probe, sets it)."""
        nodes = self.canon.all_nodes()
        edges = [e for n in nodes for e in n.edges]
        by_state = dict(Counter(e.epistemic_state.value for e in edges))
        nodes_by_state = dict(Counter(n.epistemic_state.value for n in nodes))
        return {
            "ok": True,
            "version": __version__,
            "nodes": len(nodes),
            "edges": len(edges),
            "edges_by_epistemic_state": by_state,
            "nodes_by_epistemic_state": nodes_by_state,
            "unverified_edges": by_state.get(EpistemicState.UNVERIFIED.value, 0),
            "source": self._source_info(),
            # `coverage` embeds free source text: `sections[].title` is a `##` heading read VERBATIM off
            # the raw (unscrubbed) source file, so unlike every other kg_status field it can carry a
            # secret across the §1.9 egress boundary. The extractor only ever sees the kg_scrub-ed source;
            # this read must not be the hole that hands it the original. Scrub it like every sibling read
            # (get_node/kg_context/query_graph/explain_path) — `title` is in _EGRESS_TEXT_KEYS (review-r11).
            "coverage": self._scrub_egress(self._coverage(edges)),
            "derived_present": self.projector.db_path.exists(),
            "projection_degraded": self._projection_degraded,
        }

    # ---- the /kg-build plan (0.5.0) ---------------------------------------
    _NO_SOURCE = ("no source is configured: name this project's notes with /burgess:kg-sources policy "
                  "notes_path=<a folder inside the project>, or set the plugin's source_path option, which "
                  "applies to every project, then restart Claude Code")

    def kg_build_plan(self, arguments: "str | None" = "",
                      configured_wave_size: "str | int | None" = None, since: "str | None" = None) -> dict:
        """What `/kg-build` builds: the files, their sections, which are already covered, and the wave
        size — Step 0 of the build, which through 0.4.6 ran as a Bash block. In auto mode Claude Code
        ignores a command's `Bash` permission, so that block (and the helper scripts orchestrators wrote
        around it) went to the classifier and could stop the build on a permission prompt; an MCP tool
        the command declares runs without one (field report on 0.4.6).

        ``arguments`` is the typed `$ARGUMENTS`, verbatim: ``buildplan.parse_arguments`` splits it into
        a subset and a wave size. ``configured_wave_size`` is the `extract_wave_size` option as the
        command's own text carries it (Claude Code fills `${user_config.extract_wave_size}` when the
        command loads, and leaves the placeholder when the option is unset, which reads as unset here).
        The engine still holds no wave-size setting of its own (tests/test_manifests.py): both values
        come in as arguments, resolved by ``waves.explain_wave_size``.

        Sections follow ``sources.plan_sections``, the rule ``kg_section`` serves them by, so section N
        here is the text an extractor asking for N receives. A section is ``covered`` when a span-present
        edge attributed to its file (or to no known file, as the lenient span check allows) quotes it,
        heading included. An uncovered section carries ``edgeless`` (0.14.0, ``{at, note}``) when the ledger
        records an extraction of it that wrote no edge (``kg_record_edgeless_section``) and the section's
        text and the pack's types are still the ones that extraction read. ``sections_uncovered`` counts the
        uncovered sections to extract, not edgeless, and ``sections_edgeless`` the others.

        **A covered section with nothing new to read is listed by its number (0.38.3).** A file's ``sections`` holds
        the sections the build acts on or accounts for: the ones to extract (uncovered, or ``changed``), the ones
        recorded ``edgeless``, and the ones it leaves out (``skipped``). A covered section with no new text is no row
        of it: the file's ``covered_sections`` lists its number, and the counts take it as before. Through 0.38.2
        every section had a row. The first test project holds 253 sections, 203 of them covered with nothing new,
        and once the NeSy report joined it (2026-12-09) its plan came to 58,206 characters. Claude Code saves an
        answer past about 50 KB to a file, and `/kg-build` declares no tool to read one: its orchestrator read each
        plan with a PowerShell script it wrote, against the command's text, and Claude Code stopped three of those
        calls in two builds for the user's approval. On a copy of that project as its next build finds it, the plan comes
        to 57,739 characters with a row per section and to 25,019 without the covered ones. ``sections_covered``
        (0.38.4) counts them, so that every section is in one count: ``sections_total`` is the sum of
        ``sections_covered``, ``sections_uncovered``, ``sections_changed``, ``sections_edgeless`` and
        ``sections_skipped``. On 2026-12-10 the orchestrator of that project's next build, which had nothing to
        extract, added up the eleven lists by hand and told the user that 184 sections were built, for 204.

        **A long section is planned at its subsections (0.36.0).** A `##` section of ``LONG_SECTION_CHARS`` characters
        or more whose body holds two or more `###` subsections gives one row, and one extractor, per subsection, titled
        ``section › subsection``; the file's ``long_sections`` lists each such section with the section numbers its
        pieces took (``_long_sections``). On the field notes' 44K list of 38 source cards (the field build of 2026-12-03
        and copies of it), one extractor wrote 4 to 6 claims and none of the cards' caveats, and the list counted as
        covered once one card was quoted, so the others never came back; one extractor per card wrote several times as
        many. A section built whole before is covered piece by piece now: a piece no claim quotes is offered as a
        section never built.

        **So is a section with many subsections (0.37.0).** A `##` section of ``MANY_SUBSECTIONS_CHARS`` characters or
        more whose body holds ``MANY_SUBSECTIONS`` `###` subsections or more is planned at them too, and listed in
        ``long_sections`` with the long ones (``sources._cut_at_subsections``). On copies of four mid-size sections of
        the field notes, built whole they gave 11 grounded claims (the field holds 7 edges from them), and one
        extractor per subsection gave 38; three of the four list parallel items (structures, tools, phases), and the
        fourth, four subsections of prose, gave as many either way.

        **A covered section whose text changed (0.26.0).** Through 0.25.2 a covered section was never extracted
        again, so a claim added to it after its build never reached the graph (end-to-end run of 2026-11-25).
        Each extraction now leaves a record of the units it read (``_record_reads``, ``canon.READ_SECTIONS``),
        and a covered section holding a unit no record of its file holds carries ``changed`` (``{new_units, of,
        since}``) and is extracted again, for what is new (``kg_section``'s ``changed``). ``sections_changed``
        counts these, and ``waves`` covers them and the uncovered ones. ``--again`` marks every covered section
        of the subset ``changed`` (``{again: true, units}``), and since 0.34.0 every section of it an extraction
        recorded as holding no edge too (``{again: true, units, was_edgeless}``, the record's time), unless the
        plan leaves it out (``skip_reason``, which ``--all`` lifts): the record holds while the text and the pack's
        types do, so a change in what the extractor's contract reads as a relation reached such a section only
        through ``--again``. Its extractor reads it whole, as a section never built. A file the ledger holds no record of (built before
        0.26.0, or the ledger lost) gets a ``baseline``: the plan records its covered sections' current text as
        the text their extraction read, so an edit made before that moment goes unseen. That record is the only
        thing the plan writes, with the non-blocking lease: a held lease leaves it for the next plan or the first
        extraction (``baseline.not_recorded``). ``restated`` (0.38.32) counts the judged claims an extraction read
        stated in a passage no grounder has judged, which the next ``/burgess:kg-ground`` judges again
        (``_note_restated``). ``spans_gone`` (``_spans_gone``) counts the claims whose span no
        longer verifies against these files, which `/burgess:kg-ground` judges again since 0.27.0. The plan is
        projection-free: it reads the canon spans, the source and the ledgers, and section titles and notes
        leave through the egress scrub.

        **A covered section no build drew a claim from (0.38.7).** A section counts as covered once any claim quotes
        it, and a claim written elsewhere can do that: a grounder's counter-edge, or a passage another section
        states too. No read of such a section is on record, so every unit of it looks new. It is still offered,
        and its extractor reads it whole, but it is marked ``changed: {never_built: true, units}``, not
        ``{new_units, of, since}``, when the ledger holds none of its units and no record of its file bears its
        title, nor the title of the section it was cut from (0.37.1's rule, `buildplan.section_was_read`).
        ``sections_never_built`` counts these among ``sections_changed``, and ``announce`` counts them apart.
        Through 0.38.6 they read as sections whose text changed since they were built. In the first test project,
        a list of sources every build had left out (2026-12-10) and a section that two extractions had recorded as
        holding no edge (2026-12-11) were each quoted by a hub attack's counter-edge. The next build told the user
        about each as text that had changed, and in the second case that only the new text was read, though no one
        had touched either. A section whose title a record bears, or that holds a unit the ledger holds, keeps
        ``{new_units, of, since}``: a heading renamed together with a new paragraph is a change.

        ``ok: false`` means do not build, with ``error`` (and ``problems`` for a subset that reaches past
        the configured source) saying why: nothing configured, nothing readable, or a subset naming files
        outside it. A subset only narrows the configured source; it never replaces it.

        ``--leads`` first on the line (0.9.0) plans the leads mode instead (``_leads_plan``): ``mode:
        "leads"`` and ``leads[]``, the sections holding the spans of rejected edges whose leads no edge has
        taken yet, covered or not, for an extractor to write those leads and nothing else.

        **One concept under two ids (0.30.0).** Every plan carries ``planned_at``. The build keeps its first plan's
        and passes it as ``since`` on each later plan, and those list ``possible_duplicates``: the pairs of nodes
        two extractors of the build's waves wrote under near-identical names, neither able to see the other's
        (``_note_twins``, ``_possible_duplicates``). The build asks the user whether to merge them. A plan without
        ``since`` lists none, so a later build never offers again a pair the user already answered."""
        args = parse_arguments(arguments)
        cfg = envconfig.clean(str(configured_wave_size)) if configured_wave_size is not None else ""
        wave, origin = explain_wave_size(args.wave_size, cfg)
        source = self._source_info()
        out = {"ok": False, "arguments": arguments or "", "subset": args.subset or None,
               "wave_size": wave, "wave_size_from": origin, "source": source}
        if args.problem:
            return {**out, "error": args.problem}
        pol = self.evidence_policy()
        if not source["exists"]:
            if not pol.build_from_notes or source.get("notes_from") == "none":
                return {**out, "error": "this project builds only from registered sources (build_from_notes is "
                                        "off, or its notes path is none), and none is registered with build: "
                                        "/burgess:kg-sources add one"}
            if source["path"] is None:
                return {**out, "error": self._NO_SOURCE}
            if source.get("notes_from") == "project":   # 0.23.0: the project's own notes path
                return {**out, "error": f"this project's notes path ({pol.notes_path}) resolves to no readable "
                                        ".md/.txt file: /burgess:kg-sources policy notes_path=<folder> names "
                                        "another, or notes_path=default goes back to the plugin's source_path"}
            return {**out, "error": "the configured source_path resolves to no readable .md/.txt file"}
        texts = self.source_set().texts
        # What extraction reads (0.22.0): the configured files unless the policy builds from registered sources
        # only, then the registered copies marked `build`, in the content set's order.
        built = [self._evidence_dir() / n for n, r in self.evidence_registry().records.items() if r.build]
        declared = (SourceSet.resolve(self.notes_path, exclude=self._evidence_dir())
                    if pol.build_from_notes else []) + built
        skipped: "list[str]" = []
        if args.subset:
            names, problems = resolve_subset(args.subset, project_dir=self.project_dir, declared=declared)
            problems += [f"{n} is in the configured source but could not be read as UTF-8 text"
                         for n in names if n not in texts]
            if problems:
                return {**out, "error": problems[0] if len(problems) == 1
                        else f"{len(problems)} problems with the subset", "problems": problems}
        else:
            names = [p.name for p in declared if p.name in texts]
            skipped = [p.name for p in declared if p.name not in texts]
        if args.leads:
            plan = self._leads_plan(out, names, texts, wave)
            announce = None if since else self._announce(plan)    # 0.36.3: hooks/build-line.mjs shows it
            if announce:
                plan["announce"] = announce
            return self._scrub_egress(self._with_twins(plan, since))
        edges = [e for n in self.canon.all_nodes() for e in n.edges]
        named, anywhere = self._span_groups(edges, texts)
        records, vocabulary = self._edgeless_sections(), vocabulary_digest(self.pack)
        reads = self._read_sections()
        from .buildplan import skip_reason
        files, total, uncovered, edgeless, left_out, changed, never_built = [], 0, 0, 0, 0, 0, 0
        baseline: "dict[str, list]" = {}
        for name in names:
            level, secs = plan_sections(texts[name])
            spans = named.get(name, set()) | anywhere
            file_reads = reads.get(name)
            rows = []
            for s in secs:
                norm = normalize_text(s.text)
                row = {"section": s.index, "title": s.title or "(whole file)", "chars": len(s.text),
                       "covered": any(sp in norm for sp in spans)}
                if s.preamble:
                    row["preamble"] = True      # 0.42.0: the text before the file's first heading
                if row["covered"]:
                    # 0.26.0: a covered section is offered again once it holds text no extraction read
                    units = section_units(s.text)
                    if args.again:
                        row["changed"] = {"again": True, "units": len(units)}
                    elif file_reads is None:
                        baseline.setdefault(name, []).append(s)
                    else:
                        new = sum(1 for u in units if unit_digest(u) not in file_reads["units"])
                        if new and new == len(units) and not section_was_read(file_reads, s):
                            # 0.38.7: the ledger records no read of it and holds none of its text. It counts as covered
                            # only because a claim written elsewhere quotes it (a grounder's counter-edge, or a passage
                            # another section states too), so it is read whole, but its text did not change since a
                            # build: none drew a claim from it
                            row["changed"] = {"never_built": True, "units": new}
                        elif new:
                            row["changed"] = {"new_units": new, "of": len(units), "since": file_reads["at"]}
                record = None if row["covered"] else records.get((name, section_digest(s.text), vocabulary))
                # a reference list, a publisher's back matter or a section with no text below its heading (0.23.1);
                # a subsection of a long reference list is left out with it (0.36.0)
                why = "" if row["covered"] or args.every else skip_reason(s.heading_title, s.text, s.parent)
                if record and args.again and not why:
                    # 0.34.0: `--again` reads again a section an extraction recorded as holding no edge, as it reads
                    # a covered one. The record is keyed on the text and the pack's types alone, so a reading the
                    # extractor's contract has since changed (an attack that does not refute, 0.34.0) never reached
                    # it otherwise. Its time only: the record's note stays out of the plan, as out of the brief.
                    row["changed"] = {"again": True, "units": len(section_units(s.text)), "was_edgeless": record["at"]}
                elif record:
                    row["edgeless"] = dict(record)
                elif why:
                    row["skipped"] = why
                rows.append(row)
            total += len(rows)
            uncovered += sum(1 for r in rows if not r["covered"] and "edgeless" not in r and "skipped" not in r
                             and "changed" not in r)
            edgeless += sum(1 for r in rows if "edgeless" in r)
            left_out += sum(1 for r in rows if "skipped" in r)
            changed += sum(1 for r in rows if "changed" in r)
            never_built += sum(1 for r in rows if (r.get("changed") or {}).get("never_built"))
            # 0.38.3: a covered section with nothing new to read is no row, only a number (a covered row is never
            # edgeless or skipped, so `changed` is the one thing that keeps it a row)
            entry = {"file": name, "heading_level": level,
                     "sections": [r for r in rows if not r["covered"] or "changed" in r],
                     "covered_sections": [r["section"] for r in rows if r["covered"] and "changed" not in r]}
            if level == 3:
                entry["note"] = "the sections are this file's ### subsections: its only ## heading is its title"
            elif len(secs) == 1 and not secs[0].title:
                entry["note"] = "no heading to split at: the whole file is one section"
            long_sections = self._long_sections(secs)
            if long_sections:
                # 0.36.0: a long ## section is planned at its ### subsections, one extractor each; 0.37.0: and so
                # is a shorter one with many of them
                entry["long_sections"] = long_sections
                entry["note"] = (f"a ## section of {LONG_SECTION_CHARS:,} characters or more with two or more ### "
                                 f"subsections, or of {MANY_SUBSECTIONS_CHARS:,} or more with {MANY_SUBSECTIONS} or "
                                 "more, is planned at those subsections, one extractor each: their titles read "
                                 "«section › subsection»")
            files.append(entry)
        plan = {**out, "ok": True, "files": files, "sections_total": total,
                # 0.38.4: the covered sections with nothing new to read, which the files' `covered_sections` list by
                # number: counted here, so that no report adds those lists up by hand
                "sections_covered": sum(len(f["covered_sections"]) for f in files),
                "sections_uncovered": uncovered, "sections_edgeless": edgeless,
                # left out by `buildplan.skip_reason` (0.23.1); `--all` as the first word plans them too
                "sections_skipped": left_out,
                # covered sections holding text no extraction read, or every covered one under `--again` (0.26.0),
                # and under `--again` the sections recorded as holding no edge (0.34.0)
                "sections_changed": changed,
                # 0.38.7: of those, the ones no build drew a claim from (`changed.never_built`), so that no line
                # and no report calls them changed since they were built
                "sections_never_built": never_built,
                "waves": -(-(uncovered + changed) // wave)}
        if args.again:
            plan["again"] = True
        if baseline:
            # 0.26.0: a file whose covered sections were extracted before the read ledger existed. Their text
            # now stands for the text their extraction read; an edit made before this moment goes unseen.
            n = sum(len(v) for v in baseline.values())
            if self._record_reads(baseline, "baseline", wait=False):
                plan["baseline"] = {"sections": n, "files": sorted(baseline)}
            else:
                plan["baseline"] = {"sections": 0, "files": [], "not_recorded": n}
        gone = self._spans_gone(set(names), edges)
        if gone:
            plan["spans_gone"] = gone
        # what a merge joined (0.42.2, `_note_merged`) is queued too, and is no extractor's reading
        restated = sorted(i for i, rows in self._open_restated().items() if not all(r.get("merged_from") for r in rows))
        if restated:
            # judged claims an extraction read stated in a passage no grounder judged (0.38.32, `_note_restated`)
            plan["restated"] = {"claims": len(restated), "ids": restated[:10]}
        if skipped:
            plan["skipped"] = skipped
            plan["note"] = "skipped files could not be read as UTF-8 text"
        announce = None if since else self._announce(plan)        # 0.36.3: hooks/build-line.mjs shows it
        if announce:
            plan["announce"] = announce
        return self._scrub_egress(self._with_twins(plan, since))

    _WAVE_SIZE_FROM = {"argument": "wave size from the command line",
                       "option": "wave size from the extract_wave_size option",
                       "default": "the default wave size"}

    @classmethod
    def _announce(cls, plan: dict) -> "str | None":
        """``announce`` (0.36.3): one line on what the build builds, carried by the first plan of a build that has
        something to extract (a plan given ``since`` is a progress probe, and carries none). The plugin's PostToolUse
        hook on ``kg_build_plan`` (``hooks/build-line.mjs``) shows it to the user as the hook's ``systemMessage`` as
        soon as the plan returns, before the orchestrator writes anything or launches an extractor.

        Through 0.36.2 the orchestrator said it, in the line that ended the first wave's message. In an interactive
        session each extractor starts as soon as its call is written, and in the first field builds on 0.36.1 and
        0.36.2 the first ones had reported before that line: the orchestrator answered their notices and said what it
        was building only in its report. A line asked for before the wave's calls stayed in the model's thinking in
        four of four headless checks (0.36.3's first draft, discarded). So the line is code now: the files with
        sections to extract, how many, the waves and the wave size and where it came from, and the pieces to extract
        of the sections planned at their subsections; under ``--leads``, the leads and their sections.

        **Several cut sections share one sentence (0.37.0).** Through 0.36.3 each section planned at its subsections
        had a sentence of its own, with its file's name: four of them made the study's line five sentences long, and
        the first test project's next build on 0.37.0 cuts six more. One such section keeps its sentence; two or more
        share one that counts their pieces and names the first three, each with its pieces to extract. A plan with
        one section to extract, changed since it was built, says so in those words (through 0.36.3, «1 of them
        changed since they were built»).

        **A section never built is not called changed (0.38.7).** The sections of ``sections_changed`` that no build
        drew a claim from (``sections_never_built``, `changed.never_built`) are counted apart: «cited by a claim but
        never built». Through 0.38.6 they were counted among those that changed since they were built. In the first
        test project's build of 2026-12-11 the line said «1 of them changed since it was built» of a section whose
        text no one had touched. Two extractions had read that section and recorded it as holding no edge, and it
        counted as covered only because a hub attack's counter-edge had quoted it the day before."""
        waves = plan.get("waves") or 0
        if not plan.get("ok") or waves <= 0:
            return None

        def n(k: int, word: str) -> str:
            return f"{k} {word}" + ("" if k == 1 else "s")

        origin = cls._WAVE_SIZE_FROM.get(plan.get("wave_size_from"), "wave size")
        size = f"in {n(waves, 'wave')} of {plan.get('wave_size')} ({origin})"
        if plan.get("mode") == "leads":
            return (f"Burgess is writing {n(plan.get('leads_total') or 0, 'lead')} in "
                    f"{n(len(plan.get('leads') or []), 'section')}, {size}.")
        todo = []
        for entry in plan.get("files") or []:
            rows = [r for r in entry.get("sections") or []
                    if "changed" in r or not (r.get("covered") or "edgeless" in r or "skipped" in r)]
            if rows:
                todo.append((entry, rows))
        names = [entry["file"] for entry, _ in todo]
        where = ", ".join(names) if len(names) <= 3 else f"{len(names)} files"
        count = (plan.get("sections_uncovered") or 0) + (plan.get("sections_changed") or 0)
        if plan.get("again") and plan.get("sections_changed"):
            head = f"Burgess is reading {where} again (--again): {n(count, 'section')} to extract"
        else:
            head = f"Burgess is building {where}: {n(count, 'section')} to extract"
            # 0.38.7: a section no build drew a claim from is never called changed since it was built
            never = min(plan.get("sections_never_built") or 0, plan.get("sections_changed") or 0)
            changed = (plan.get("sections_changed") or 0) - never
            said: "list[str]" = []
            for k, one, many in ((changed, "changed since it was built", "changed since they were built"),
                                 (never, "cited by a claim but never built", "cited by claims but never built")):
                if not k:
                    continue
                if count == 1:
                    said.append(one)
                elif k == count:
                    said.append(f"all of them {many}")
                else:
                    said.append(f"{k}{'' if said else ' of them'} {one if k == 1 else many}")
            if said:
                head += f" ({', '.join(said)})"
        parts = [f"{head}, {size}."]
        cut = []                                    # (title, file, pieces to extract) of each section cut at its ###
        for entry, rows in todo:
            for long in entry.get("long_sections") or []:
                first, last = long["sections"]
                pieces = sum(1 for r in rows if first <= r["section"] <= last)
                if pieces:
                    cut.append((long["title"], entry["file"], pieces))
        if len(cut) == 1:
            title, file, pieces = cut[0]
            parts.append(f"The section «{title}» of {file} is built piece by piece: {n(pieces, 'piece')} to extract, "
                         "one extractor each.")
        elif cut:
            named = [f"«{title}» ({pieces})" for title, _file, pieces in cut[:3]]
            more = len(cut) - len(named)
            listed = (", ".join(named) + f" and {more} more") if more else (", ".join(named[:-1]) + " and " + named[-1])
            total = sum(c[2] for c in cut)
            parts.append(f"{'All' if total == count else total} of them are pieces of {len(cut)} sections built "
                         f"piece by piece, one extractor each: {listed}.")
        return " ".join(parts)

    @staticmethod
    def _long_sections(secs) -> "list[dict]":
        """``long_sections`` of one file in ``kg_build_plan`` (0.36.0): each long `##` section planned at its `###`
        subsections, by title, with the first and last section numbers its pieces took and their length together
        (``chars``, the section's length less an empty stretch between its heading and its first `###`)."""
        out: "list[dict]" = []
        for s in secs:
            if not s.parent:
                continue
            last = out[-1] if out else None
            if last is not None and last["title"] == s.parent and last["sections"][1] == s.index - 1:
                last["sections"][1] = s.index
                last["chars"] += len(s.text) + 1
            else:
                out.append({"title": s.parent, "chars": len(s.text), "sections": [s.index, s.index]})
        return out

    def _with_twins(self, plan: dict, since: "str | None") -> dict:
        """A plan that came out ``ok`` with ``planned_at``, and, given ``since``, the ``possible_duplicates``
        found since then (0.30.0). A ``since`` that is not a time lists none and says so (``since_unread``): the
        build goes on either way, and the pairs stay in the canon as two nodes, as before 0.30.0.

        ``new_concepts`` (0.41.0) counts the concepts written since then, for the build to have them compared with the
        others, and ``concepts_compared`` says its reader has finished (``kg_same_concepts``)."""
        if not plan.get("ok"):
            return plan
        plan["planned_at"] = utcnow()
        if since:
            if _parse_utc(since) is None:
                plan["since_unread"] = ("since is not a time: pass the planned_at of this build's first plan, "
                                        "as it came")
            else:
                plan["new_concepts"] = len(sameconcept.split_new(
                    self._canon_baseline().values(), _parse_utc(since), _parse_utc)[0])
                if since.strip() in self._compared_since:
                    plan["concepts_compared"] = True
                pairs = self._possible_duplicates(since)
                if pairs:
                    plan["possible_duplicates"] = pairs
        return plan

    def kg_section(self, source_file: str, section: "int | str", leads: bool = False, *,
                   construction: str | None = None, source=None, again: bool = False) -> dict:
        """One section of the configured source, cut and egress-scrubbed by the engine: what a
        `kg-extractor` launched by `/kg-build` extracts from (0.5.0). ``source_file`` is a basename and
        ``section`` a number, both from ``kg_build_plan``; the cut is ``sources.plan_sections``, the same
        rule the plan numbered by.

        The extractor asks for its own text, so the orchestrator never copies a section into a prompt.
        Through 0.4.6 it copied each one twice (into kg_scrub, then into the launch), and on a long
        document it reached for helper scripts in Bash rather than trust its copy, which in auto mode
        meant permission prompts; a copy that changed one character also cost the section its spans. The
        text here is the source's own bytes, heading line included, through the session scrub
        (``kg_scrub``): consistent placeholders, recorded so ``kg_write`` restores a placeholder span to
        the original. ``redactions``/``categories``/``sensitivity`` are kg_scrub's, for this text.

        ``leads=True`` (0.9.0, the extractor `/kg-build --leads` launches) adds ``leads``: the pending leads
        whose rejected edge's span lies in this section (``_section_leads``).

        A read without ``leads`` is what ``kg_record_edgeless_section`` asks for (0.14.1): the engine keeps the
        digest of the text it served, and records only a section whose current text was served. A leads read
        writes a rejected claim's leads, not the section, so it never stands behind a record.

        **A piece of a long section (0.36.0).** A `##` section of ``LONG_SECTION_CHARS`` characters or more whose body
        holds two or more `###` subsections is planned at those subsections (``sources.plan_sections``), and since
        0.37.0 so is one of ``MANY_SUBSECTIONS_CHARS`` or more holding ``MANY_SUBSECTIONS`` or more. Each piece comes
        with ``parent``, the cut section's title, and a subsection's ``heading_level`` is 3.

        ``construction`` and ``source`` (0.19.0, together, as on the kg_write calls that build it) serve a
        section of `/kg-perturb`'s second construction instead: see ``_construction_section``.

        **A section read again (0.26.0).** A covered section that holds units (paragraphs, list items, table rows)
        no read record of its file holds gets ``changed`` (``_changed_view``): ``new``, those units, and
        ``written``, the claims already written from the section, so its extractor writes what is new.
        ``again=True`` (`/kg-build --again`) makes every unit new, and a view where every unit is new says
        ``whole: true`` in place of ``new``, since that text is ``text`` itself (0.34.1). A covered section no build
        drew a claim from says ``never_built: true`` and gives no ``since`` (0.38.7): no read of it is on record, its
        text did not change since a build, and its extractor reads it whole. An uncovered section
        gets no ``changed``: it is extracted whole, as ever, and so is one recorded as holding no edge that
        ``--again`` brings back (0.34.0): no claim was written from it.

        **A claim whose passage left the file (0.38.32).** Whether or not the section comes back changed, the read
        carries ``spans_gone``, the file's live claims whose passage it no longer holds (`_section_spans_gone`), so
        an extractor that reads a sentence rewritten in other words writes the claim it knows, not a second one."""
        if construction or source is not None:
            if not construction or not source:
                return {"ok": False, "error": "construction and source go together: name the second "
                                              "construction and its source document, as on its kg_write calls"}
            if leads:
                return {"ok": False, "error": "leads belong to the graph's own sources, not to a second "
                                              "construction: drop leads, or drop construction and source"}
            if again:
                return {"ok": False, "error": "again reads the graph's own sources again, not a second "
                                              "construction: drop again, or drop construction and source"}
            return self._construction_section(construction, source, source_file, section)
        if leads and again:
            return {"ok": False, "error": "leads and again do not go together: a leads read writes the leads "
                                          "grounders recorded, again reads the section's text again"}
        texts = self.source_set().texts
        name = SourceSet._key(source_file or "")
        if name not in texts:
            return {"ok": False, "error": "not a configured source file: use a file name kg_build_plan "
                                          "listed", "source_file": name, "files": list(texts)}
        try:
            idx = int(section)
        except (TypeError, ValueError):
            return {"ok": False, "error": "section must be a section number kg_build_plan listed",
                    "source_file": name}
        level, secs = plan_sections(texts[name])
        s = section_numbered(secs, idx)
        if s is None:
            return self._no_section(name, secs, idx)
        if not leads:
            self._sections_read.add((name, section_digest(s.text)))
        self._note_seen(name, s)
        scrubbed = self.kg_scrub(s.text)
        # 0.36.0: a `###` subsection cut from a long `##` section sits at level 3 in a level-2 file
        out = {"ok": True, "source_file": name, "section": idx, "of": secs[-1].index,
               "heading_level": 3 if s.parent and s.heading_title != s.title else level,
               "title": self.kg_scrub(s.title)["scrubbed"] if s.title else "(whole file)",
               "text": scrubbed["scrubbed"], "redactions": scrubbed["redactions"],
               "categories": scrubbed["categories"], "sensitivity": scrubbed["sensitivity"]}
        if s.parent:
            out["parent"] = self.kg_scrub(s.parent)["scrubbed"]
        if s.preamble:
            out["preamble"] = True              # 0.42.0: the text before the file's first heading
        out.update(self._known_nodes(s.text))
        if leads:
            out["leads"] = self._section_leads(name, idx, texts)
        else:
            try:
                out.update(self._section_spans_gone(name, s))
            except Exception as e:  # noqa: BLE001 — the section text is what matters; serve it without them
                logger.warning("gone claims skipped (%s)", type(e).__name__)
            try:
                view = self._changed_view(name, s, again=bool(again))
            except Exception as e:  # noqa: BLE001 — the section text is what matters; serve it whole
                logger.warning("changed view skipped (%s)", type(e).__name__)
                view = None
            if view:
                out["changed"] = view
        return out

    @staticmethod
    def _no_section(name: str, secs, idx: int) -> dict:
        """The refusal of a section number `kg_build_plan` never gave. ``of`` is the last section's number; a file
        whose opening text is a section has a section 0 as well (0.42.0)."""
        last = secs[-1].index if secs else 0
        zero = " and a section 0, the text before its first heading" if secs and secs[0].preamble else ""
        return {"ok": False, "error": f"{name} has {last} section(s){zero}, so there is no section {idx}",
                "source_file": name, "of": last}

    SPANS_GONE_MAX = 20   # the gone claims of its file kg_section shows with a section

    def _section_spans_gone(self, name: str, s) -> dict:
        """``{spans_gone, spans_gone_more}`` for a kg_section read of a file that no longer holds the passage of some
        of its live claims (0.38.32), else ``{}``: those claims, grounded or unverified (`_span_gone`), the ones that
        share the most words with this section first, each with its three parts, its state and the passage it had.

        A sentence rewritten in other words states a claim the graph holds, and nothing else told its extractor so.
        ``changed.written`` lists the claims whose passage the section still holds, which this one is not, and
        ``known_nodes`` lists the nodes the text names, which a paraphrase may not. In the end-to-end run of
        2026-12-31 «Pedir expresamente ideas originales mejora…» was rewritten as an instruction to look for the
        original. Its extractor wrote the claim again under a new node, `decir-que-busquen-lo-original` beside
        `pedir-ideas-originales`, and once /kg-ground had moved the old claim to the new sentence the graph held
        it twice. The section the claim was written from is not known any more, so every section of the file
        read again gets the list, and its extractor acts on a claim only when its own section states it.

        An obsolete claim is left out: it is not live, so a new claim beside it repeats nothing."""
        vs = self.verify_set()
        by_id = self._canon_baseline()
        gone = [e for n in by_id.values() for e in n.edges
                if e.epistemic_state in (EpistemicState.GROUNDED, EpistemicState.UNVERIFIED)
                and self._own_file(e, vs) == name and self._span_gone(e, vs) == "gone"]
        if not gone:
            return {}
        from .groundplan import rank_units, text_forms
        forms = [text_forms(s.text)]

        def shared(e) -> int:
            rows = rank_units(forms, Projector._claim_words(e, "edge", by_id), need=0)
            return len(rows[0][2]) if rows else 0
        gone.sort(key=lambda e: (-shared(e), e.id))
        return {"spans_gone": [{"id": e.id, "source": e.source, "relation": e.relation, "target": e.target,
                                "epistemic_state": e.epistemic_state.value, "span": self.kg_scrub(e.span)["scrubbed"]}
                               for e in gone[:self.SPANS_GONE_MAX]],
                "spans_gone_more": max(0, len(gone) - self.SPANS_GONE_MAX)}

    def _construction_section(self, construction: str, source, source_file: str, section: "int | str") -> dict:
        """One section of a second construction's source (0.19.0), for the extractor `/kg-perturb` launches.

        The construction cuts and scrubs the text itself (its own kg_section), so its own kg_write restores
        the placeholders of the spans copied from it; the read is recorded there, never in this engine, so it
        can never stand behind an edgeless record of the graph's own build. ``known_nodes`` are THIS canon's:
        the graph's nodes the section names, so the extractor can write the same concept under the graph's id.
        The ensemble step pairs the two constructions by id alone. In the field test of 2026-11-16 the second
        reading, which saw no known nodes, gave 13 of its 39 nodes an id the graph had, so 18 of its 22 edges
        could not be compared at all (`atribucion-asimetrica-de-culpa → trinquete-de-controles` against the
        graph's `asimetria-de-culpa → trinquete`)."""
        eng = self._construction_engine(construction, source)
        out = eng.kg_section(source_file, section)
        if not out.get("ok"):
            return out
        text = section_numbered(plan_sections(eng.source_set().texts[out["source_file"]])[1], out["section"]).text
        out.update(self._known_nodes(text))
        out["construction"] = construction
        return out

    # ---- the text an extraction read (0.26.0) ------------------------------------------------------------
    def _read_sections(self) -> "dict[str, dict]":
        """Per file, the digests of every unit the read ledger holds and its newest record's time
        (`buildplan.read_units`). Fail-open like the edgeless ledger: a missing or unreadable ledger is no
        record, so the next plan lays a new baseline, and a bad line only spoils itself. Never creates it."""
        try:
            with open(self.canon.root / READ_SECTIONS, encoding="utf-8", errors="replace") as f:
                return read_units(f)
        except OSError:
            return {}

    def _covered_spans(self, texts) -> "tuple[dict[str, set[str]], set[str]]":
        """``_span_groups`` over the canon's edges, from the kg_write baseline cache (one parse per change)."""
        return self._span_groups([e for n in self._canon_baseline().values() for e in n.edges], texts)

    @staticmethod
    def _read_line(name: str, s, by: str, at: str, mark: "int | None" = None) -> str:
        return read_record(name, s.index, s.title or "(whole file)", section_digest(s.text), section_units(s.text),
                           at, by, mark)

    def _audit_mark(self) -> "int | None":
        """The grounding audit log's size now, for a read record (0.27.0, `read_record`'s ``audit_mark``); None when
        it cannot be read, and the record then falls back to its time."""
        try:
            return self._audit_log.size()
        except OSError:
            return None

    def _record_reads(self, sections: "dict[str, list]", by: str, *, wait: bool) -> bool:
        """Append a read record for each ``(file -> [sections])``, recorded ``by`` (`buildplan.READ_BY`). A file
        the ledger holds no record of yet first gets the baseline of its other covered sections: their text now
        is taken as the text their extraction read. Without it, the first record of a file built before 0.26.0
        would make every other covered section of it look changed in full, and the next build would read them
        all again. A passage one of the sections recorded now also holds lays no baseline (0.38.2): that section
        is where it was read. False when the lease or the file could not be had (`_append_read_lines`)."""
        reads = self._read_sections()
        texts = self.source_set().texts
        at, lines, groups, mark = utcnow(), [], None, self._audit_mark()
        for name, secs in sections.items():
            if name not in reads and name in texts and by != "baseline":
                if groups is None:
                    groups = self._covered_spans(texts)
                # 0.38.2: a passage a section read now holds shows nothing about another section that holds it
                # too. A file's first record is most often the first write of its first build, whose passages
                # are the only ones the file has, so through 0.38.1 any other section that repeated one of them
                # was recorded read without an extractor. In the field build of 2026-12-09 the NeSy report's §2
                # (its summary) quoted «las restricciones de formato degradan el razonamiento», which §16's source
                # table repeats: §16 was recorded `baseline` at that first write and no plan offered it again.
                # A file built before 0.26.0 keeps the baseline its old passages lay; one of them that the
                # section read now holds too leaves the other section to be offered once, `changed`, and read.
                read_now = [normalize_text(s.text) for s in secs]
                spans = {sp for sp in groups[0].get(name, set()) | groups[1]
                         if not any(sp in text for text in read_now)}
                taken = {s.index for s in secs}
                for s in plan_sections(texts[name])[1]:
                    if s.index not in taken and any(sp in normalize_text(s.text) for sp in spans):
                        lines.append(self._read_line(name, s, "baseline", at, mark))
            lines += [self._read_line(name, s, by, at, mark) for s in secs]
        return self._append_read_lines(lines, wait=wait)

    def _append_read_lines(self, lines: "list[str]", *, wait: bool) -> bool:
        """Append ledger lines, fsync'd, under the writer lease: the bounded-blocking acquire when ``wait`` (an
        extraction's write or record, which serializes with other writers anyway), the non-blocking one
        otherwise (the plan's baseline, which never holds a plan up). False when the lease or the file was not
        to be had: only the record is lost, and a section whose read went unrecorded is offered once more."""
        from .atomicio import fsync_dir
        if not lines:
            return True
        if not (self._try_writer_lease() if wait else self.canon.try_acquire_lock()):
            return False
        try:
            path = self.canon.root / READ_SECTIONS
            with open(path, "a", encoding="utf-8") as f:
                f.write("".join(line + "\n" for line in lines))
                f.flush()
                os.fsync(f.fileno())
            fsync_dir(path.parent)
            return True
        except OSError as e:
            logger.warning("read ledger not written (%s)", type(e).__name__)
            return False
        finally:
            self.canon.release_lock()

    def _record_reads_after_write(self, spans: "list[tuple[str, str]]") -> None:
        """After a text-claim kg_write (0.26.0): record as read each section kg_section served this engine whose
        current text one of ``spans`` quotes, the passages the write sent (`_write_spans`). Under /kg-build an
        extractor reads its section with kg_section and sends one kg_write, so that write is where its extraction
        ends; a crash before it records nothing, and the section stays offered. Never fatal: a write is never
        refused or undone for its record.

        The passages are the ones the write sent, taken before `_keep_first_passages` (0.37.7). A claim the canon
        holds unverified keeps the span it was first written with, and the passage written later goes beside it
        as `also stated:`, which coverage counts. Through 0.37.6 the record read the edge after that swap, so the
        span named the section that wrote the claim first. A section whose only claims another section had
        written never had its read recorded, and every plan offered it `changed` while those claims stayed
        unjudged. In the field build of 2026-12-07 the classical-AI report's §4.15 re-stated one claim §2 had
        written, and the build launched a second extractor for it a minute after the first."""
        if not self._sections_read or not spans:
            return
        try:
            texts = self.source_set().texts
            todo: "dict[str, list]" = {}
            for name in sorted({n for n, _d in self._sections_read}):
                mine = [sp for sp, f in spans if not f or f == name]
                if name not in texts or not mine:
                    continue
                for s in plan_sections(texts[name])[1]:
                    key = (name, section_digest(s.text))
                    if key in self._sections_read and key not in self._reads_recorded:
                        norm = normalize_text(s.text)
                        if any(sp in norm for sp in mine):
                            todo.setdefault(name, []).append(s)
            if todo and self._record_reads(todo, "write", wait=True):
                self._reads_recorded.update((n, section_digest(s.text)) for n, secs in todo.items() for s in secs)
        except Exception as e:  # noqa: BLE001 — the record is bookkeeping; the write already landed
            logger.warning("read of the written sections not recorded (%s)", type(e).__name__)

    @staticmethod
    def _write_spans(results) -> "list[tuple[str, str]]":
        """``(normalized span, file key or "")`` for each edge of a write that carries a span: what ties the write
        to the sections its extractor read (``_record_reads_after_write``, ``_note_twins``). kg_write takes them
        before `_keep_first_passages` changes a re-stated claim's span (0.37.7)."""
        spans: "list[tuple[str, str]]" = []
        for r in results:
            item = getattr(r, "item", None)
            span = getattr(item, "span", "") if r.kind == "edge" else ""
            if span and span.strip():
                spans.append((normalize_text(span), SourceSet._key(item.source_file) if item.source_file else ""))
        return spans

    # ---- two extractors of one wave, one concept (0.30.0) --------------------------------------------------
    def _note_seen(self, name: str, s) -> None:
        """Keep the canon's node ids as kg_section serves section ``s`` of ``name``: the nodes its extractor could
        see, as ``known_nodes`` when its section names them. The last read of a section wins: an extractor that
        reads again sees the canon of that moment. Never fatal: without it, a write compares nothing."""
        try:
            self._seen_at_read[(name, section_digest(s.text))] = frozenset(self._canon_baseline())
        except Exception as e:  # noqa: BLE001 — bookkeeping for a merge offer; the section is what matters
            logger.debug("read snapshot skipped (%s)", type(e).__name__)

    def _note_twins(self, spans: "list[tuple[str, str]]", nodes: "dict[str, Node]", existing_nodes) -> None:
        """After a text-claim kg_write (0.30.0): pair each node the write created with any node another write added
        after this write's section was read, when their names are near-identical (``buildplan.twin_names``) and a
        merge could join them (``_types_mergeable``). Those are the nodes two extractors of one wave wrote for one
        concept, each unable to see the other's: the extractors of a wave read their sections before any of them
        writes, so ``known_nodes`` never shows one the other's nodes (both end-to-end runs, `span-present` and
        `span-present-provenance`). The pairs wait for kg_build_plan's ``possible_duplicates``, and the build asks
        the user; nothing merges here.

        The write's sections are the ones kg_section served whose current text one of ``spans`` quotes, the
        passages the write sent, as for the read ledger (`_record_reads_after_write`, 0.37.7). A node the write
        itself names, new or not, is never a twin of another node of the same write: one extractor that writes
        both means two concepts. Never fatal: a write is never refused or undone for its comparison."""
        if not self._seen_at_read:
            return
        try:
            before = {n.id: n for n in existing_nodes}
            new = [n for nid, n in nodes.items() if nid not in before]
            if not (new and spans):
                return
            texts = self.source_set().texts
            seen: "set[str] | None" = None
            for name in sorted({n for n, _d in self._seen_at_read}):
                mine = [sp for sp, f in spans if not f or f == name]
                if name not in texts or not mine:
                    continue
                for s in plan_sections(texts[name])[1]:
                    ids = self._seen_at_read.get((name, section_digest(s.text)))
                    if ids is not None and any(sp in normalize_text(s.text) for sp in mine):
                        seen = set(ids) if seen is None else seen | ids
            if seen is None:
                return
            unseen = [n for nid, n in before.items() if nid not in seen and nid not in nodes]
            have = {frozenset((t["first"], t["second"])) for t in self._twins}
            at = utcnow()
            for n in new:
                for u in unseen:
                    pair = frozenset((u.id, n.id))
                    if pair in have or not _types_mergeable(n.node_type, u.node_type) or not twin_names(n, u):
                        continue
                    self._twins.append({"first": u.id, "second": n.id, "found_at": at})
                    have.add(pair)
        except Exception as e:  # noqa: BLE001 — a merge offer is advisory; the write already landed
            logger.warning("same-wave twins not compared (%s)", type(e).__name__)

    def _possible_duplicates(self, since: str) -> "list[dict]":
        """kg_build_plan's ``possible_duplicates`` (0.30.0): the pairs ``_note_twins`` found at or after ``since``
        (the build's first ``planned_at``) whose two nodes are still in the canon, apart, and of types a merge
        accepts. ``first`` is the node written first, ``second`` the one a later write of the same wave created;
        each comes with its label, type, the start of its body and its number of edges, for the user to judge.

        Once the build's reader has finished (0.41.0, ``kg_same_concepts``), the pairs are the ones it offers instead,
        ``first`` the one to keep, with ``why`` and, when the two types differ, the ``node_type`` it proposes. It had
        the near-identical names of this list among what it read, and kept the ones that are one concept."""
        start = _parse_utc(since)
        pairs = self._same if since.strip() in self._compared_since else self._twins
        if start is None or not pairs:
            return []
        return self._pairs_view(pairs, start)

    def _pairs_view(self, pairs: "list[dict]", start) -> "list[dict]":
        """The ``pairs`` found at or after ``start`` (every one of them when it is None) that are still two nodes, as
        the user is shown them. A pair the reader offers may have two types, and then names the one it proposes."""
        nodes = self._canon_baseline()
        degree: "Counter[str]" = Counter()
        for n in nodes.values():
            for e in n.edges:
                degree[slug(e.source)] += 1
                degree[slug(e.target)] += 1

        clean = Scrubber(self.sensitivity)

        def view(n: Node) -> dict:
            body = " ".join(clean.scrub(n.body or "")[0].split())     # before the cut: half a secret looks like none
            if len(body) > _TWIN_BODY_CHARS:
                body = body[:_TWIN_BODY_CHARS].rstrip() + "…"
            return {"id": n.id, "label": n.label, "node_type": n.node_type, "body": body, "edges": degree[n.id]}

        out, listed = [], set()
        for t in pairs:
            found = _parse_utc(t["found_at"])
            a, b = nodes.get(t["first"]), nodes.get(t["second"])
            pair = frozenset((t["first"], t["second"]))
            if found is None or (start is not None and found < start) or a is None or b is None or pair in listed:
                continue
            keeps = t.get("node_type")
            if not _types_mergeable(a.node_type, b.node_type) and keeps not in (a.node_type, b.node_type):
                continue
            if sameconcept.judged_apart(a, b):     # judged since it was found: kg_merge would refuse the pair
                continue
            # FastMCP calls a sync tool in its event loop, so two writes never overlap and `_note_twins` notes a
            # pair once; were they ever to run side by side, both could note it, and the user is asked once.
            listed.add(pair)
            lost = self._lost_view(self._would_lose(b.id, a.id, nodes))
            out.append({"first": view(a), "second": view(b),
                        **({"node_type": keeps} if keeps and a.node_type != b.node_type else {}),
                        **({"would_lose": lost} if lost else {}),
                        **({"why": clean.scrub(t["why"])[0]} if t.get("why") else {})})
        return out

    # ---- one concept under two names: the reader's two tools (0.41.0) -------------------------------------

    def kg_concept_list(self, since: str = "", part: int = 1) -> dict:
        """The graph's concepts as the reader of one concept under two names (`agents/matcher.md`) compares them: one
        line each (``sameconcept.concept_line``), the ``new`` ones, created at or after ``since``, and the ``known``
        ones before it. Without ``since`` every concept is new, which is how a whole graph is reviewed on request.
        A list too long for one answer comes in ``parts``. ``near_names`` are the pairs the engine itself noted in
        this build's waves (``_note_twins``), for the reader to judge with the rest.

        Read from the canon, so nothing is projected. Proposals and nodes judged not to stand are left out
        (``sameconcept.compared``)."""
        since = (since or "").strip()
        start = _parse_utc(since) if since else None
        if since and start is None:
            return {"ok": False, "error": "since is not a time: pass the planned_at of the build's first plan, as it "
                                          "came, or leave it out to compare the whole graph"}
        new, known = sameconcept.split_new(self._canon_baseline().values(), start, _parse_utc)
        clean = Scrubber(self.sensitivity)
        cut = sameconcept.parts(new, known, lambda text: clean.scrub(text)[0])
        try:
            n = int(part)
        except (TypeError, ValueError):
            n = 0
        if not 1 <= n <= len(cut):
            return {"ok": False, "error": f"part is a number from 1 to {len(cut)}", "parts": len(cut)}
        near = [[p["first"]["id"], p["second"]["id"]] for p in self._pairs_view(self._twins, start)] if start else []
        return {"ok": True, "since": since or None, "new_concepts": len(new), "known_concepts": len(known), "part": n,
                "parts": len(cut), "line": "id | label | type | definition", "new": "\n".join(cut[n - 1]["new"]),
                "known": "\n".join(cut[n - 1]["known"]), **({"near_names": near} if near and n == 1 else {})}

    def kg_same_concepts(self, pairs: "list | None" = None, since: str = "", offer_to_user: bool = False) -> dict:
        """The reader's second look, and a build's offer. First each of ``pairs`` (``{a, b}``, ids of the list) comes
        back with both definitions and the passages their claims quote. With ``offer_to_user``, ``pairs`` are the ones
        it keeps, each with ``keep``, the id whose name stays, ``why`` and, when the two have different types, the
        ``node_type`` it proposes: they become ``possible_duplicates`` in the build's next plan, and come back as the
        user is to see them. Nothing is written to the canon, and nothing merges: that is the user's answer
        (``kg_merge``). The parameter says so in full: under its first name, `final`, Claude Code's auto mode took the
        offer for the merge in two of three live runs and refused it. A review of the whole graph belongs to no build,
        so no plan lists its pairs, and its reader only reports them.

        A pair is offered only once its passages were read (``not-read``): a reader that judged by the lists alone was
        right in 76 of 101, and with the passages in 66 of 75 (``sameconcept``). An empty offer is an answer too: the
        comparison is done and found none."""
        since = (since or "").strip()
        start = _parse_utc(since) if since else None
        if since and start is None:
            return {"ok": False, "error": "since is not a time: pass the one kg_concept_list was given"}
        if offer_to_user and start is None:
            return {"ok": False, "error": "without since there is no build to list the pairs in: report them instead"}
        rows = pairs if isinstance(pairs, list) else []
        if not offer_to_user and not rows:
            return {"ok": False, "error": "pairs is a list of {a, b}, two ids of kg_concept_list"}
        baseline = self._canon_baseline()
        new = {n.id for n in sameconcept.split_new(baseline.values(), start, _parse_utc)[0]}
        good, problems, seen = [], [], set()
        for i, row in enumerate(rows, 1):
            row = row if isinstance(row, dict) else {}
            a, b = (slug(str(row.get(k) or "")) for k in ("a", "b"))
            pair, na, nb = frozenset((a, b)), baseline.get(a), baseline.get(b)
            why = None
            if na is None or nb is None:
                why = f"no such concept: {', '.join(x or '(empty)' for x, n in ((a, na), (b, nb)) if n is None)}"
            elif a == b or pair in seen:
                why = "the same concept twice" if a == b else "the same pair twice"
            elif not (sameconcept.compared(na) and sameconcept.compared(nb)):
                why = "one of them is a proposal, or was judged not to stand"
            elif not pair & new:
                why = "neither is new: pairs of earlier concepts are not this comparison's"
            elif offer_to_user and pair not in self._pairs_read:
                why = "not-read: ask for its passages first, without offer_to_user"
            elif offer_to_user and slug(str(row.get("keep") or "")) not in pair:
                why = "keep is the id of the one whose name stays, one of the two"
            elif (offer_to_user and not _types_mergeable(na.node_type, nb.node_type)
                  and row.get("node_type") not in (na.node_type, nb.node_type)):
                why = f"two types: node_type is the one you propose, {na.node_type} or {nb.node_type}"
            elif not offer_to_user and len(good) >= sameconcept.MAX_PAIRS:
                why = f"past {sameconcept.MAX_PAIRS} pairs: send it in another call"
            if why:
                problems.append({"pair": i, "a": a, "b": b, "problem": why})
                continue
            seen.add(pair)
            good.append((row, na, nb))
        told = {"problems": problems} if problems else {}
        if not offer_to_user:
            quoted, scrubber = sameconcept.passages(baseline.values()), Scrubber(self.sensitivity)
            clean = lambda text: scrubber.scrub(text)[0]  # noqa: E731
            views, size = [], 0
            for _r, na, nb in good:
                lost = self._lost_view(self._would_lose(nb.id, na.id, baseline))
                view = {"a": sameconcept.concept_view(na, quoted, nb.id, clean),
                        "b": sameconcept.concept_view(nb, quoted, na.id, clean),
                        **({"would_lose": lost} if lost else {})}
                size += len(json.dumps(view, ensure_ascii=False, indent=2))
                if views and size > sameconcept.PART_CHARS:     # the reader has no tool to open a file the rest went to
                    problems.append({"a": na.id, "b": nb.id, "problem": "past one answer: send it in another call"})
                    continue
                self._pairs_read.add(frozenset((na.id, nb.id)))
                views.append(view)
            return self._scrub_egress({"ok": True, **({"problems": problems} if problems else {}), "pairs": views})
        at, offered = utcnow(), []
        for row, na, nb in good:
            keep = slug(str(row["keep"]))
            kept, other = (na, nb) if keep == na.id else (nb, na)
            why = " ".join(str(row.get("why") or "").split())[:sameconcept.MAX_WHY_CHARS]
            offered.append({"first": kept.id, "second": other.id, "found_at": at, "why": why,
                            **({"node_type": row["node_type"]}
                               if not _types_mergeable(na.node_type, nb.node_type) else {})})
        again = {frozenset((t["first"], t["second"])) for t in offered}
        self._same = [t for t in self._same if frozenset((t["first"], t["second"])) not in again] + offered
        if good or not rows:     # an offer with nothing right in it is still to be made
            self._compared_since.add(since)
        return self._scrub_egress({"ok": True, **told, "offered": self._pairs_view(offered, None)})

    def _changed_view(self, name: str, s, *, again: bool) -> "dict | None":
        """`changed` for kg_section (0.26.0): for a covered section that holds units no read record of its file
        holds (or every unit, under ``again``), those units and the claims already written from the section,
        so its extractor writes what is new. None for an uncovered section (a whole extraction, as ever), for a
        section with nothing new, and for a file the ledger holds nothing of (the plan lays its baseline).

        When every unit is new, as always under ``again``, the view says ``whole: true`` in place of ``new``
        (0.34.1): the new text is the section's ``text`` itself, which the answer already holds. Through 0.34.0
        ``new`` repeated it unit by unit, so the answer held the section twice. In the field, on 2026-12-03,
        a 44 KB section read with ``--again`` came to about 95,000 characters, past the tool's output limit, and
        its extractor had to read the answer from the file the harness saved.

        **A section never built (0.38.7).** A section none of whose units the read ledger holds, and whose title no
        record of its file bears either (`buildplan.section_was_read`), says ``never_built: true`` and gives no
        ``since``. Its
        ``written`` claims were drawn from it elsewhere (a grounder's counter-edge, or a passage another section
        states too). Through 0.38.6 its view gave the file's newest read as ``since``, and the extractor's contract
        told it that the section had been extracted before and that its text had changed since. Neither was true of
        the field's «Lagunas» on 2026-12-11.

        A claim is written from the section when its span lies in it, or (0.37.7) one of the passages a later
        section's write of it kept beside the span (`also stated:`, 0.23.1), which coverage counts too. ``span``
        is then that passage, the words the section states the claim with, and ``also_stated: true`` says the
        claim's own span lies elsewhere. Through 0.37.6 such a claim was left out, so the extractor of the section
        that re-stated it was never told it was written and wrote it again."""
        from .evidence import also_passages
        texts = self.source_set().texts
        named, anywhere = self._covered_spans(texts)
        norm = normalize_text(s.text)
        if not any(sp in norm for sp in named.get(name, set()) | anywhere):
            return None
        reads = self._read_sections().get(name)
        units = section_units(s.text)
        if again:
            new = units
        elif reads is None:
            return None
        else:
            new = [u for u in units if unit_digest(u) not in reads["units"]]
        if not new:
            return None
        written = []   # (edge, the passage the section states it with, whether that is a kept `also stated:` one)
        for n in self._canon_baseline().values():
            for e in n.edges:
                for i, (span, source_file) in enumerate([(e.span, e.source_file)] + also_passages(e.notes)):
                    own = SourceSet._key(source_file) if source_file else ""
                    if span and span.strip() and own in ("", name) and normalize_text(span) in norm:
                        written.append((e, span, i > 0))
                        break
        written.sort(key=lambda w: w[0].id)
        scrub = lambda t: self.kg_scrub(t)["scrubbed"] if t else t  # noqa: E731 — the session scrub, as for text
        # 0.38.7: a section the ledger records no read of, and holds none of the text of, was never built: no `since`
        never = not again and len(new) == len(units) and not section_was_read(reads, s)
        view = {"again": again, "since": reads["at"] if reads and not never else None}
        if never:
            view["never_built"] = True
        if len(new) == len(units):
            view["whole"] = True        # 0.34.1: the new text is `text` itself, never sent twice
        else:
            view["new"] = [scrub(u) for u in new]
        view["written"] = [{"id": e.id, "source": e.source, "relation": e.relation, "target": e.target,
                            "epistemic_state": e.epistemic_state.value, "span": scrub(span),
                            **({"also_stated": True} if also else {})}
                           for e, span, also in written[:WRITTEN_LIMIT]]
        view["written_more"] = max(0, len(written) - WRITTEN_LIMIT)
        return view

    def _spans_gone(self, names, edges) -> "dict | None":
        """The live claims whose span the plan's files no longer hold (0.26.0): a sentence was deleted or
        rewritten after they were written. Since 0.27.0 the next `/burgess:kg-ground` judges each one again
        (`_span_gone`: its file is among the sources and no longer holds its span): grounded on the passage that
        states it now, which moves its span there, or obsolete. An ``unverified`` one an extraction of the new
        text writes again with a span that holds is re-anchored by that write instead (0.23.1). A claim whose file
        is not among the sources is not counted here: the ground plan counts it in ``files_missing``. Through
        0.26.0 a grounded one kept its verdict unexamined and an unverified one was rejected by its grounder.
        Counted so the build can say so; None when none."""
        vs, grounded, unverified = None, [], 0
        for e in edges:
            if e.epistemic_state not in (EpistemicState.GROUNDED, EpistemicState.UNVERIFIED):
                continue
            vs = vs or self.verify_set()
            own = self._own_file(e, vs)
            if not (own and own in names):
                continue
            if self._span_gone(e, vs) != "gone":
                continue
            if e.epistemic_state == EpistemicState.GROUNDED:
                grounded.append(e.id)
            else:
                unverified += 1
        if not grounded and not unverified:
            return None
        return {"grounded": len(grounded), "unverified": unverified, "grounded_ids": sorted(grounded)[:10]}

    def _edgeless_sections(self) -> "dict[tuple[str, str, str], dict]":
        """The sections the ledger records an extraction of that wrote no edge (`buildplan.edgeless_records`).
        Fail-open, like the attack ledger: a missing or unreadable ledger is no record, and a bad byte only
        spoils its line. Never creates the ledger or the canon directory (the plan is read-only)."""
        try:
            with open(self.canon.root / EDGELESS_SECTIONS, encoding="utf-8", errors="replace") as f:
                return edgeless_records(f)
        except OSError:
            return {}

    def kg_record_edgeless_section(self, source_file: str, section: "int | str", note: str) -> dict:
        """Record a `/kg-build` section whose extraction wrote no edge (0.14.0), so `kg_build_plan` stops
        offering it while its text and the pack's types stay the ones that extraction read.

        ``source_file`` and ``section`` are the plan's, as for ``kg_section``; ``note`` is the extractor's
        sentence on why the section held nothing to write (a list of sources, a glossary, a checklist, or a
        relation the canon already holds with a verdict, which ``kg_write`` quarantines). The result's
        ``recorded`` says which record was made: ``edgeless`` for such a section.

        **A covered section read again (0.26.0).** Through 0.25.2 a section a span-present edge already quoted
        was refused here: the plan never offered it. The plan now offers a covered section again once it holds
        text no extraction read (`changed`), and when that new text holds nothing new to write, its extractor
        records it here all the same. Such a section is covered, so it never goes in the edgeless ledger: its
        read goes in the read ledger (``canon.READ_SECTIONS``, ``recorded: "read"``), and the plan stops offering
        it until its text changes again. A section recorded here that `/kg-build --again` brought back (0.34.0),
        whose new read again found nothing, is recorded once more: a new line, of which the plan reads the newest.

        **A record needs a read (0.14.1).** It is refused unless a ``kg_section`` call (not a leads read)
        served the section's current text since this engine started. A record says that a read of that text,
        under the current pack, found nothing to write, and the digest it stores is of the text that read
        saw. On 0.14.0 the build's orchestrator, which reads no section, offered to record 18 sections
        itself, without an extractor reading any of them (field report).

        The record goes to the ledger beside the canon (``canon.EDGELESS_SECTIONS``), one fsync'd JSON line
        under the writer lease, keyed by the digests of the section's text and of the pack's types
        (``buildplan.section_digest`` and ``vocabulary_digest``). It sets no state: no node, edge or verdict
        changes, and the nodes the extraction wrote stay. Through 0.13.6 such a section left nothing behind,
        and every later build launched an extractor for it again (field report on 0.13.6)."""
        from .atomicio import fsync_dir
        from .buildplan import MAX_EDGELESS_NOTE_CHARS, edgeless_record
        texts = self.source_set().texts
        name = SourceSet._key(source_file or "")
        if name not in texts:
            return {"ok": False, "error": "not a configured source file: use a file name kg_build_plan "
                                          "listed", "source_file": name, "files": list(texts)}
        try:
            idx = int(section)
        except (TypeError, ValueError):
            return {"ok": False, "error": "section must be a section number kg_build_plan listed",
                    "source_file": name}
        _level, secs = plan_sections(texts[name])
        s = section_numbered(secs, idx)
        if s is None:
            return self._no_section(name, secs, idx)
        note = " ".join((note or "").split())
        if not note:
            return {"ok": False, "error": "a record carries a note saying why the section held nothing to "
                                          "write", "source_file": name, "section": idx}
        if len(note) > MAX_EDGELESS_NOTE_CHARS:
            return {"ok": False, "error": f"the note is over {MAX_EDGELESS_NOTE_CHARS} characters",
                    "source_file": name, "section": idx}
        title = s.title or "(whole file)"
        digest = section_digest(s.text)
        if (name, digest) not in self._sections_read:
            return {"ok": False, "error": "no kg_section call since the engine started served this section's "
                                          "current text, so no read stands behind the record: nothing "
                                          "recorded. Only the extractor that read the section records it",
                    "source_file": name, "section": idx}
        if not self._try_writer_lease():
            return {"ok": False, "error": self._LOCKED_ERROR, "source_file": name, "section": idx}
        try:
            # Read the spans fresh under the lease: an edge another extractor wrote a moment ago counts.
            named, anywhere = self._span_groups([e for n in self.canon.all_nodes() for e in n.edges], texts)
            norm = normalize_text(s.text)
            if any(sp in norm for sp in named.get(name, set()) | anywhere):
                # 0.26.0: a covered section the plan offered again (`changed`) whose new text held nothing new
                # to write. It is covered, so it never goes in the edgeless ledger; its read goes in the read
                # ledger, and the plan stops offering it until its text changes again.
                if not self._record_reads({name: [s]}, "record", wait=True):
                    return {"ok": False, "error": "the read could not be recorded (the ledger beside the canon "
                                                  "was not writable): nothing recorded",
                            "source_file": name, "section": idx}
                self._reads_recorded.add((name, digest))
                return self._scrub_egress({"ok": True, "source_file": name, "section": idx, "title": title,
                                           "recorded": "read", "covered": True})
            at = utcnow()
            path = self.canon.root / EDGELESS_SECTIONS
            line = edgeless_record(name, idx, title, digest, vocabulary_digest(self.pack), at, note)
            try:
                with open(path, "a", encoding="utf-8") as f:
                    f.write(line + "\n")
                    f.flush()
                    os.fsync(f.fileno())
                fsync_dir(path.parent)
            except OSError as e:
                return {"ok": False, "error": self._scrub_error(f"section not recorded: {e}"),
                        "source_file": name, "section": idx}
        finally:
            self.canon.release_lock()
        return self._scrub_egress({"ok": True, "source_file": name, "section": idx, "title": title, "at": at,
                                   "recorded": "edgeless"})

    # ---- the /kg-ground plan (0.7.0) -------------------------------------------------------------------
    def kg_ground_plan(self, focus: "str | None" = "", configured_wave_size: "str | int | None" = None,
                       batch_size: "int | str | None" = None, reexamine: bool = False) -> dict:
        """What `/kg-ground` verdicts, in batches for parallel grounders: the grounding loop's Stage 0, which
        through 0.6.1 the orchestrator assembled from `query_graph`. On a real canon that call returned
        300 000 characters, which Claude Code saved to a file, and the orchestrator read it with scripts run
        through Bash, which auto mode stops on permission prompts (field report on 0.6.1).

        The queue holds every `unverified` edge, in any lane, and every `unverified` HYPOTHESIZED node (a
        /kg-diverge pin or a generated proposal). An extractor's unverified nodes stay out of it: each one
        names a concept the text uses, and the claims about it are its edges, which are queued. They are
        counted in `queue.extractor_nodes_not_queued`. `focus` (the command's `$ARGUMENTS`) keeps the items
        that touch a node it names, with the word rules of `buildplan`; one or more full ids, of nodes or of edges,
        name those items alone (0.42.3, `groundplan.focus_ids`). The order is: `[diverge]`-pinned items
        first (the FUSION Stage 4 preference), then the other hypothesized ones, then the text edges their
        extractor marked weak (`groundplan.is_weak`, counted in `queue.weak_edges`), then the other text
        edges. Inside each group the order is the source's (file, then section), so one batch covers
        contiguous text. Items are `{id, kind}` only: an edge id already names its endpoints and relation
        (`e_<source>__<relation>__<target>`), and each grounder fetches what it judges with
        `kg_ground_item`.

        A queued node goes in one batch with the queued edges that touch it, node first, and a unit larger
        than `batch_size` is a batch of its own (0.17.1, `groundplan.node_star_batches`). So one grounder
        judges a generated compression together with its star.

        A `[diverge]` pin a grounder left unverified and recorded with `kg_record_unsupported` stays out of
        the queue while the sources and the pin are the ones it was judged against (0.20.1), counted in
        `queue.unsupported_waiting`. A change to either offers it again, and so does a `focus`, as for an
        attacked hub. Through 0.20.0 every pass judged every pin again. A record made before 0.20.2, when a
        node's grounder saw no source text, does not count: the pin is offered again once.

        `reexamine=True` (0.20.2, the command's `--reexamine`) also queues the REJECTED hypothesized nodes
        the focus names (all of them with no focus), each item marked `"reexamine": true`, counted in
        `queue.reexamine`. Through 0.20.1 a node was judged without any source text, so such a rejection
        rested on the spans other edges cited; this is how the user asks for those nodes to be judged
        again with the sections `kg_ground_item` now gives a node. A failed node is not offered: it was
        refuted by a counter-span, not judged unsupported.

        Every pass also queues the REJECTED items a source changed under since they were judged (0.22.4,
        `_open_reexaminations`): the projector's re-examination flags, all of them, after everything new, each
        marked `"reexamine": true` and counted in `queue.reexaminable`, in the focus like any item. A flag no
        usable file raised is held back, counted in `queue.reexaminable_held`, as `kg_context` holds it. So is one
        on a proposal into a node judged not to stand (0.38.11, `model.stays_with_node`), counted in
        `queue.reexaminable_end_not_live`: it can only be rejected again until that node is live. A flag
        a verdict has answered since is left out, read from the grounding audit log without projecting, so
        the progress probe drops an item once a grounder has judged it again, whatever the verdict. A failed
        item is not queued: its refutation stands on a counter-edge's span, which a new source does not
        remove. Through 0.22.3 the command's Stage 0c asked the orchestrator to re-check these items, and the
        orchestrator never calls kg_ground.

        Claims whose passage left their file (0.27.0, `_span_gone`: the file is among the sources and no longer
        holds the span, a sentence deleted or rewritten) are judged again, each marked `"span_gone": true` and
        counted in `queue.spans_gone`: a grounded one after everything new, an unverified one in its usual place
        (counted in `queue.edges` too). Its grounder grounds it on the passage that states it now, which moves its
        span there, or marks it obsolete. An obsolete claim comes back marked `"reexamine": true`, counted in
        `queue.obsolete_returned`, when its span verifies again or a build read new text of its file that bears on
        it since its verdict (`_obsolete_returns`). A live claim no source holds whose file is not among the
        sources is not judged: `files_missing` counts such claims per file, the whole canon's whatever the focus,
        because a moved file or another notes folder looks the same as every sentence of a file deleted at once.
        Through 0.26.0 the command's Stage 0b routed the R3 advisory's stale verdicts to a grounder, which re-emitted
        a moved claim with kg_write (quarantined as a claim already judged, so its span never moved) or rejected
        one whose text was gone, and an unverified claim whose span was gone was rejected.

        `configured_wave_size` is the `extract_wave_size` option as the command text carries it (the same
        channel as `kg_build_plan`): how many grounders run at once. `batch_size` is the items per grounder,
        1–20, default 12.

        `hubs` are the adversarial grounder's candidates: at most 5 nodes with 3 or more live claims, the
        most connected first. A claim is a live edge (`model.NON_LIVE_STATE_VALUES` is not live, as on every
        other structural surface) that is not itself a counter-edge (`groundplan.attacked_hub`). A node an
        adversarial pass has attacked, with no claim grounded since, is left out and listed in
        `attacked_hubs` instead (`groundplan.already_attacked`), so each pass attacks the next hubs down the
        list and Stage 2 ends once every hub has been attacked. Such a hub comes back (0.35.0) when a build has read
        text that bears on it since its attack was settled (`_hub_new_text`): its entry then carries `new_text`,
        `{since, sections}`, the sections of that text, which its attack could not search. Since 0.38.6 it comes after
        the hubs no pass has attacked since their last grounded claim, and text bears on it only where a paragraph
        holds a quarter of its words too, as for a waiting item's wake. An attack that wrote no counter-edge counts
        once the adversarial grounder records it with `kg_record_attack` (0.10.0): the record stands for a
        counter-edge judged at its time. A `focus` skips that memory: naming a concept is how a user asks
        for a second attack on it. Through 0.7.0 the degree counted every edge, refuted ones and the
        attack's own counter-edges included, so every pass offered the same hubs again (field report on
        0.7.0).

        A grounded claim the user asked to have judged again (0.31.0, `kg_rejudge`, `_open_rejudges`) is queued after
        everything new, marked `"rejudge": true` and counted in `queue.rejudge`, in the focus like any item, until a
        verdict answers the request. A rejection or a withdrawal its grounder gives is held, and the item then
        comes marked `confirm` instead, for a second grounder. One whose passage left its file is judged as such
        (`span_gone`), which answers the request too. A rejected claim named by the user (0.32.0) is queued the same
        way, and a grounding its grounder gives is held and confirmed the same way; with no usable source both are
        left out and counted in `blocked`, since only a grounding overturns a rejection. Read-only; it never
        projects."""
        from .groundplan import (ATTACK_RECORDED, DEFAULT_BATCH_SIZE, DIVERGE_MARK, already_attacked,
                                 attack_settled_at, attacked_hub, clamp_batch_size, focus_ids, focus_matches,
                                 is_weak, node_star_batches)

        size = clamp_batch_size(batch_size) if batch_size not in (None, "") else DEFAULT_BATCH_SIZE
        cfg = envconfig.clean(str(configured_wave_size)) if configured_wave_size is not None else ""
        wave, origin = explain_wave_size("", cfg)
        nodes = list(self._canon_baseline().values())
        focus = (focus or "").strip()
        # items named by their full ids are asked for alone (0.42.3); any other focus is read as words
        named = focus_ids(focus, nodes)
        in_focus, claims_named = named or (
            {n.id for n in nodes if focus_matches(focus, n.id, n.label, n.also_called)}, set())

        def edge_in_focus(e) -> bool:
            return (not focus or e.id in claims_named
                    or slug(e.source) in in_focus or slug(e.target) in in_focus)

        texts = self.source_set().texts
        vs = self.verify_set()
        file_rank = {name: i for i, name in enumerate(texts)}
        sections: "dict[str, list[str]]" = {}

        def position(e) -> "tuple[int, int]":
            """(file rank, section index) of the section that holds the edge's span; unknown last."""
            name = SourceSet._key(e.source_file) if e.source_file else ""
            if name in texts and e.span and e.span.strip():
                if name not in sections:
                    sections[name] = [normalize_text(s.text) for s in plan_sections(texts[name])[1]]
                nspan = normalize_text(e.span)
                for i, norm in enumerate(sections[name]):
                    if nspan in norm:
                        return file_rank[name], i
                return file_rank[name], len(sections[name])
            return len(texts), 0

        seen: "set[str]" = set()
        items: "list[tuple[tuple, str, str]]" = []
        ends: "dict[str, tuple[str, str]]" = {}   # queued edge -> its two nodes, to batch a node with its star
        degree: "Counter[str]" = Counter()        # live claims per node
        newest_claim: "dict[str, str]" = {}       # node -> when its latest grounded claim was grounded
                                                  # (verdict_at; a re-confirmation keeps it, 0.10.2)
        attacks: "dict[str, list[tuple[str, str | None]]]" = {}   # hub -> (state, verdict_at) per counter-edge
        weak_edges = 0
        # claims whose passage left its file (0.27.0): the grounded ones queued again, the obsolete ones to test
        # for a return, and, per file not among the sources, the live claims that cite it
        gone_grounded: "set[str]" = set()
        obsolete: "list[Edge]" = []
        missing: "Counter[str]" = Counter()
        missing_states: "Counter[str]" = Counter()
        nameless: "list[str]" = []   # the ones that name no file at all (0.38.32)
        # Pins a grounder judged unsupported against these sources (0.20.1) wait for the sources to change.
        # A focus skips that memory, as it does for an attacked hub: naming a pin asks for a fresh look.
        unsupported = {} if focus else self._unsupported_pins()
        current_sig = self._source_signature() if unsupported else ""
        state = self._usable_state() if unsupported else {}
        unsupported_waiting = 0
        wake = self._wake_context(state, nodes) if unsupported else None
        # Grounded verdicts held for a second grounder (0.24.6): such an item is queued only to be confirmed, in
        # a batch of its own after everything else, so the grounder that found its support never confirms it.
        holds = self._open_holds()
        confirm_rows: "list[tuple[str, str]]" = []
        # grounded claims the user asked to have judged again (0.31.0), and rejected ones named by id (0.32.0), until a
        # verdict answers each request
        rejudges = self._open_rejudges()
        rejudged_rejections: "set[str]" = set()

        def waits(kind: str, item) -> bool:
            return self._item_waits(kind, item, unsupported.get((kind, item.id)), current_sig, state, wake)

        for n in nodes:
            for e in n.edges:
                if e.id in seen:
                    continue
                seen.add(e.id)
                hub = attacked_hub(e.notes)
                if hub is not None:
                    attacks.setdefault(hub, []).append((e.epistemic_state.value, e.verdict_at))
                elif e.epistemic_state.value not in NON_LIVE_STATE_VALUES:
                    for end in (slug(e.source), slug(e.target)):
                        degree[end] += 1
                        if e.epistemic_state == EpistemicState.GROUNDED and e.verdict_at:
                            newest_claim[end] = max(newest_claim.get(end, ""), e.verdict_at)
                # A claim whose passage left its file (0.27.0, `_span_gone`): a grounded one is queued to be judged
                # again after everything new, an unverified one where it always was, both marked `span_gone`. One
                # whose file is not among the sources is not judged at all, only counted with its file.
                lane = (self._span_gone(e, vs) if e.epistemic_state in (EpistemicState.GROUNDED,
                                                                         EpistemicState.UNVERIFIED,
                                                                         EpistemicState.OBSOLETE) else None)
                if lane == "unplaced" and e.epistemic_state != EpistemicState.OBSOLETE:
                    missing[SourceSet._key(e.source_file) if e.source_file else ""] += 1
                    if not e.source_file:
                        nameless.append(e.id)
                    missing_states[e.epistemic_state.value] += 1
                    continue
                in_scope = edge_in_focus(e)
                if e.epistemic_state == EpistemicState.GROUNDED:
                    if lane == "gone" and in_scope and ("edge", e.id) not in holds:
                        items.append(((2, 1, 1, position(e), e.id), e.id, "edge:span_gone"))
                        ends[e.id] = (slug(e.source), slug(e.target))
                        gone_grounded.add(e.id)
                    elif e.id in rejudges and in_scope and ("edge", e.id) not in holds:
                        # judged again on request (0.31.0), after everything new; a held verdict on it is confirmed
                        # below instead
                        items.append(((2, 1, 1, position(e), e.id), e.id, "edge:rejudge"))
                        ends[e.id] = (slug(e.source), slug(e.target))
                    continue
                if e.epistemic_state == EpistemicState.OBSOLETE:
                    if in_scope and ("edge", e.id) not in holds:
                        obsolete.append(e)
                    continue
                if e.epistemic_state == EpistemicState.REJECTED:
                    if e.id in rejudges and in_scope and ("edge", e.id) not in holds:
                        # a rejected claim judged again on request (0.32.0), where a grounded one goes; a grounding
                        # held on it is confirmed below instead. One a source changed under too is queued once, here.
                        items.append(((2, 1, 1, position(e), e.id), e.id, "edge:rejudge"))
                        ends[e.id] = (slug(e.source), slug(e.target))
                        rejudged_rejections.add(e.id)
                    continue
                if e.epistemic_state != EpistemicState.UNVERIFIED:
                    continue
                if not in_scope:
                    continue
                pinned = DIVERGE_MARK in (e.notes or "")
                # A recorded item waits while the sources, the policy and the item are the ones it was judged
                # against: a pin (0.20.1), or since 0.22.0 an item the policy leaves without usable support.
                if ("edge", e.id) in holds:
                    continue   # queued only to be confirmed, below
                if unsupported and waits("edge", e):
                    unsupported_waiting += 1
                    continue
                hypothesized = e.provenance == Provenance.HYPOTHESIZED
                weak = not hypothesized and is_weak(e.confidence, e.confidence_score)
                weak_edges += weak
                items.append(((0 if pinned else 1, 0 if hypothesized else 1, 0 if weak else 1, position(e), e.id),
                              e.id, "edge:span_gone" if lane == "gone" else "edge"))
                ends[e.id] = (slug(e.source), slug(e.target))
        # Obsolete claims that come back (0.27.0, `_obsolete_returns`): the sentence is back, or a build read new
        # text of their file that bears on them since their verdict. Judged again after everything new, marked
        # `reexamine`; any verdict answers it.
        returned = self._obsolete_returns(obsolete, {n.id: n for n in nodes}, vs) if obsolete else {}
        for e in obsolete:
            if e.id in returned:
                items.append(((2, 1, 1, position(e), e.id), e.id, "edge:returned"))
                ends[e.id] = (slug(e.source), slug(e.target))
        skipped = 0
        reexamined = 0
        for n in nodes:
            # A verdict is held on it: queued only to be confirmed, below. Since 0.42.1 for every state, so that
            # `--reexamine` on a rejected idea whose grounding is held, or on a grounded one whose refutation is,
            # lists it once. Through 0.42.0 only the unverified ones were left out here.
            if ("node", n.id) in holds:
                continue
            if (reexamine and n.epistemic_state == EpistemicState.REJECTED and n.id in in_focus
                    and n.provenance == Provenance.HYPOTHESIZED):
                # a rejection judged again on request (0.20.2), queued with the other hypotheses
                items.append(((1, 0, 1, (len(texts), 0), n.id), n.id, "node:reexamine"))
                reexamined += 1
                continue
            # A grounding judged again on request (0.24.7): a node a promotion grounded, named by the focus. Never
            # without a focus, so `--reexamine` alone keeps its 0.20.2 meaning and judges no grounding again.
            if (reexamine and focus and n.epistemic_state == EpistemicState.GROUNDED and n.id in in_focus
                    and self._promoted(n)):
                items.append(((1, 0, 1, (len(texts), 0), n.id), n.id, "node:reexamine"))
                reexamined += 1
                continue
            if n.epistemic_state != EpistemicState.UNVERIFIED or n.id not in in_focus:
                continue
            if n.provenance != Provenance.HYPOTHESIZED:
                skipped += 1
                continue
            pinned = DIVERGE_MARK in (n.body or "")
            if unsupported and waits("node", n):
                unsupported_waiting += 1
                continue
            items.append(((0 if pinned else 1, 0, 1, (len(texts), 0), n.id), n.id, "node"))
        # Rejected items a source changed under since they were judged (0.22.4, `_open_reexaminations`), after
        # everything new, each marked `reexamine` for a grounder to judge again. Through 0.22.3 the command's
        # Stage 0c left them to the orchestrator, which never calls kg_ground, and a confirmed rejection kept
        # its flag. One held back (every file that flagged it unusable, or nothing usable at all) is counted,
        # not queued. A failed item is not queued: it was refuted by a counter-edge whose span still stands.
        # A proposal into a node judged not to stand waits for that node (0.38.11, `model.stays_with_node`), counted
        # apart: through 0.38.10 it came back on every source change that bore on it, for a grounder to reject it
        # again (37 of the first test project's 89 second looks, 13 of one pass's 20). Its flag stays open, so the
        # probe after its node is lifted queues it.
        reexaminable = reexaminable_held = reexaminable_end_not_live = 0
        flags = self._open_reexaminations()
        if flags:
            usable_now = set(self._usable_files())
            edge_of = {e.id: e for n in nodes for e in n.edges}
            node_of = {n.id: n for n in nodes}
            non_live = {n.id for n in nodes if n.epistemic_state.value in NON_LIVE_STATE_VALUES}
            queued_ids = {i for _, i, _ in items}
            for flag in flags:
                item_id, kind = flag.get("item_id"), flag.get("kind")
                item = edge_of.get(item_id) if kind == "edge" else node_of.get(item_id)
                if item is None or item.epistemic_state != EpistemicState.REJECTED or item_id in queued_ids:
                    continue
                if (kind, item_id) in holds:
                    # a grounding held on a rejected claim or idea: judged again on request (0.32.0), grounded on
                    # another passage of its file (0.33.0), or found by its grounder's own search; confirmed below
                    continue
                if kind == "edge":
                    if not edge_in_focus(item):
                        continue
                elif item_id not in in_focus:
                    continue
                if kind == "edge" and stays_with_node(item.span, slug(item.source), slug(item.target), non_live):
                    reexaminable_end_not_live += 1
                    continue
                files = [f for f in (flag.get("files") or []) if f]
                if not (set(files) & usable_now if files else usable_now):
                    reexaminable_held += 1
                    continue
                hypothesized = item.provenance == Provenance.HYPOTHESIZED
                where = position(item) if kind == "edge" else (len(texts), 0)
                items.append(((2, 0 if hypothesized else 1, 1, where, item_id), item_id, f"{kind}:flagged"))
                if kind == "edge":
                    ends[item_id] = (slug(item.source), slug(item.target))
                queued_ids.add(item_id)
                reexaminable += 1
        items.sort(key=lambda row: row[0])
        # Every held verdict, whatever the item's state (0.24.6; a refutation of a grounded pin since 0.25.0), in
        # the focus like any item, while the item is live. Since 0.28.3 an obsolete claim too: one that came back
        # (`_obsolete_returns`) and whose grounder found the passage that states it after asking for one, a move
        # held for a second grounder. The obsolete list above leaves a held claim out, so without this row its
        # hold, which only a verdict answers, would keep it out of every plan.
        node_by_id = {n.id: n for n in nodes}
        edge_by_id = {e.id: e for n in nodes for e in n.edges}
        live = (EpistemicState.UNVERIFIED, EpistemicState.GROUNDED)
        for (hkind, hid) in holds:
            held_item = node_by_id.get(hid) if hkind == "node" else edge_by_id.get(hid)
            # a rejected claim too when a grounding of it is held: one judged again on request (0.32.0), one
            # grounded on another passage of its file (0.33.0), or one grounded after its grounder's own search.
            # Since 0.42.1 a rejected idea too, which only that search gets held: a source that bears on it came, or
            # the user asked with `--reexamine`. Through 0.42.0 this row took edges alone, and the loops above leave
            # a held item to it, so the idea was in no plan: it stayed rejected, with its grounding waiting for a
            # second grounder nobody launched and no report saying so (the end-to-end run of 2027-01-01).
            held_grounding = (holds[(hkind, hid)].get("verdict") or EpistemicState.GROUNDED.value) \
                == EpistemicState.GROUNDED.value
            if held_item is None or not (held_item.epistemic_state in live
                                         or (hkind == "edge" and held_item.epistemic_state == EpistemicState.OBSOLETE)
                                         or (held_item.epistemic_state == EpistemicState.REJECTED and held_grounding)):
                continue
            if hkind == "node" and hid not in in_focus:
                continue
            if hkind == "edge" and not edge_in_focus(held_item):
                continue
            confirm_rows.append((hid, hkind))
        pin_attacks = self._pin_attacks(nodes, in_focus, holds)
        # No source usable at all under the policy (0.22.1): a hypothesis can be neither grounded nor rejected for
        # its level, so judging it would only repeat the verdict-less outcome, and an attack could fail nothing.
        # Both are left out and counted in `blocked`. An extracted claim stays queued: its span can still be
        # rejected for what it says. On 2026-11-22 a policy requiring level 1, with only level-4 notes and a
        # level-4 preprint, would have sent 119 pins to 10 grounders for nothing.
        pol = self.evidence_policy()
        nothing_usable = not self._usable_files()
        blocked_items = 0
        if nothing_usable:
            # a claim judged again on request (0.31.0) stays too, and so does a verdict held on one: it can still be
            # rejected for what its span says, or wait, and neither needs a usable source. A rejected one (0.32.0),
            # and the grounding held on one, are left out: only a grounding overturns a rejection, and nothing
            # usable can support one.
            kept = [row for row in items if row[2] in ("edge", "edge:rejudge") and row[0][1] == 1
                    and row[1] not in rejudged_rejections]
            kept_confirm = [row for row in confirm_rows if (holds.get((row[1], row[0])) or {}).get("rejudge")
                            and (holds.get((row[1], row[0])) or {}).get("verdict") != EpistemicState.GROUNDED.value]
            blocked_items = len(items) - len(kept) + len(confirm_rows) - len(kept_confirm)
            items = kept
            confirm_rows = kept_confirm
        # A queued node goes in one batch with the queued edges that touch it, node first (0.17.1): one
        # grounder judges a generated compression and its star together, instead of parallel grounders
        # rejecting the node while grounding an edge into it.
        def entry(i: str, k: str) -> dict:
            if k == "edge:span_gone":   # a claim whose passage left its file (0.27.0)
                return {"id": i, "kind": "edge", "span_gone": True}
            if k == "edge:rejudge":     # a grounded claim judged again on request (0.31.0)
                return {"id": i, "kind": "edge", "rejudge": True}
            if ":" in k:
                return {"id": i, "kind": k.split(":")[0], "reexamine": True}
            return {"id": i, "kind": k}
        planned = node_star_batches([entry(i, k) for _, i, k in items], ends, size)
        # the held verdicts last, in batches of their own (0.24.6): a new grounder confirms or declines each
        confirm_rows.sort(key=lambda row: (row[1] != "node", row[0]))
        planned += [[{"id": i, "kind": k, "confirm": True} for i, k in confirm_rows[at:at + size]]
                    for at in range(0, len(confirm_rows), size)]
        # attacks that wrote no counter-edge (0.10.0), each counted like a counter-edge judged at its time
        for hub, times in self._hub_attacks().items():
            attacks.setdefault(hub, []).extend((ATTACK_RECORDED, at) for at in times)
        by_id = {n.id: n for n in nodes}
        eligible = [(nid, d) for nid, d in sorted(degree.items(), key=lambda kv: (-kv[1], kv[0]))
                    if d >= 3 and (not focus or nid in in_focus)]
        # a focus names what to attack, so it is how a user asks for a second attack: memory applies without one
        done = set() if focus else {nid for nid, _ in eligible
                                    if already_attacked(attacks.get(nid, []), newest_claim.get(nid))}
        # An attacked hub comes back when a build has read text that bears on it since its attack was settled
        # (0.35.0, `_hub_new_text`): text its attack could not search. Through 0.34.1 only a newer grounded claim
        # brought one back, and a note added after the attack was never searched against it.
        reopened: "dict[str, dict]" = {}
        if done:
            reads, ucache = self._read_sections(), {}
            for nid in sorted(done):
                since = attack_settled_at(attacks.get(nid, []))
                found = (self._hub_new_text(by_id[nid], since, reads, vs, ucache)
                         if since and reads and nid in by_id else [])
                if found:
                    reopened[nid] = {"since": since, "sections": found}
            done -= set(reopened)
        # A hub back on new text alone goes after the hubs no pass has attacked since their last grounded claim
        # (0.38.6): its attack already searched every other text. On 2026-12-10, 7 of the 13 hubs the first test
        # project's passes attacked for the first time got a counter-edge, and none of the 19 that new text
        # reopened got one from that text; ranked by degree, the reopened ones took the first places of each pass.
        # Within each group the order stays the degree's (a stable sort).
        open_hubs = sorted(((nid, d) for nid, d in eligible if nid not in done), key=lambda row: row[0] in reopened)
        hubs = [{"id": nid, "label": by_id[nid].label if nid in by_id else nid, "degree": d,
                 **({"new_text": reopened[nid]} if nid in reopened else {})}
                for nid, d in open_hubs][:5]
        # Set whenever nothing is usable (0.22.2), even when nothing was left out because every such item was
        # already waiting: the field pass of 2026-11-22 read `blocked: null` under a policy no source met.
        blocked = None
        if nothing_usable:
            blocked = {"reason": "no-usable-source", "items": blocked_items, "hubs": len(hubs),
                       "required_level": pol.required_level,
                       "hint": f"no source is usable under this project's policy (it requires level "
                               f"{pol.required_level} or better): register one with /burgess:kg-sources add, or "
                               f"lower the required level with /burgess:kg-sources policy"}
            hubs = []
        reexamined = sum(1 for _, _, k in items if k == "node:reexamine")
        restated = self._open_restated()
        return self._scrub_egress({
            "ok": True, "focus": focus or None,
            "queue": {"edges": sum(1 for _, i, k in items
                                   if k == "edge" or (k == "edge:span_gone" and i not in gone_grounded)),
                      "weak_edges": weak_edges,
                      "nodes": sum(1 for _, _, k in items if k == "node"),
                      # claims whose passage left its file (0.27.0), grounded or unverified, marked `span_gone`
                      "spans_gone": sum(1 for _, _, k in items if k == "edge:span_gone"),
                      # obsolete claims judged again: the sentence is back, or new text of their file bears on
                      # them (0.27.0), marked `reexamine`
                      "obsolete_returned": sum(1 for _, _, k in items if k == "edge:returned"),
                      # grounded claims the user asked to have judged again (0.31.0, `kg_rejudge`), marked `rejudge`
                      "rejudge": sum(1 for _, _, k in items if k == "edge:rejudge"),
                      # rejected hypothesized nodes queued to be judged again (0.20.2, `reexamine=True`)
                      "reexamine": reexamined,
                      # rejected items a source changed under since they were judged, queued to be judged
                      # again (0.22.4), and those held back because no file that flagged them is usable
                      "reexaminable": reexaminable, "reexaminable_held": reexaminable_held,
                      # rejected proposals a source changed under that wait for a node judged not to stand (0.38.11)
                      "reexaminable_end_not_live": reexaminable_end_not_live,
                      # of the claims queued to be judged again, those an extraction read stated in a passage no
                      # grounder judged (0.38.32, `_note_restated`)
                      "restated": sum(1 for _, i, k in items if i in restated and k.startswith("edge:")),
                      # grounded verdicts held because their support came after the grounder's own search
                      # (0.24.6), queued last for a second grounder to confirm or decline
                      "confirm": len(confirm_rows),
                      # pins a usable source was found against, for the adversarial grounder (0.25.0)
                      "pin_attacks": len(pin_attacks),
                      "extractor_nodes_not_queued": skipped,
                      # pins judged unsupported against these sources, left out until the sources change
                      # (0.20.1); always 0 with a focus, which offers them again
                      "unsupported_waiting": unsupported_waiting,
                      # leads rejected claims carry that no edge has taken yet (0.9.0): `/kg-build --leads`
                      # writes them; the whole canon's, whatever the focus
                      "leads_pending": len(self._pending_leads(nodes))},
            "batch_size": size, "wave_size": wave, "wave_size_from": origin,
            "batches": planned, "waves": -(-len(planned) // wave), "hubs": hubs,
            "attacked_hubs": [nid for nid, _ in eligible if nid in done],
            # the [diverge] pins a usable source was found against (0.25.0), for the adversarial grounder
            "pin_attacks": pin_attacks,
            # the configured files, for the adversarial grounder that searches them for counter-spans
            "source": self._source_info(),
            # the usable registered external sources (0.21.0), which it may search too
            "evidence": self._evidence_info(),
            # what no usable source could settle (0.22.1): left out of the batches and the hubs, or None
            "blocked": blocked,
            # live claims no source holds whose file is not among the sources (0.27.0): not judged, counted per
            # file, the whole canon's whatever the focus; or None
            "files_missing": ({"grounded": missing_states.get(EpistemicState.GROUNDED.value, 0),
                               "unverified": missing_states.get(EpistemicState.UNVERIFIED.value, 0),
                               "files": [{"file": f or None, "claims": c, **({} if f else {"ids": sorted(nameless)[:10]})}
                                         for f, c in sorted(missing.items(), key=lambda kv: (-kv[1], kv[0]))],
                               "hint": self._missing_hint(len(nameless), sum(missing.values()))}
                              if missing else None)})

    @staticmethod
    def _missing_hint(nameless: int, total: int) -> str:
        """What to do about the claims `kg_ground_plan` counts in `files_missing` (0.27.0). Those that name a file
        wait for it; those that name none (0.38.32: written before kg_write recorded the file itself) wait for
        nobody, since no file is missing. Through 0.38.31 one hint told the user to restore a file for both."""
        parts = []
        if total > nameless:
            parts.append("claims that cite a file that is not among the sources (moved, renamed, or another notes "
                         "folder), and whose span no source holds: nothing judges them until the file is back. "
                         "Restore it, or point the notes folder at it again")
        if nameless:
            parts.append("claims that name no file (file null, listed in ids): no file is missing. They were written "
                         "without one, and their sentence has since changed or gone from the notes, so nothing says "
                         "which note to judge them against. In canon/<source node>.md, set the edge's source_file to "
                         "the note it came from, and the next /burgess:kg-ground judges it again there")
        return "; ".join(parts)

    # ---- a judged claim an extraction reads stated elsewhere (0.38.32) ----------------------------------------
    # Why a rejected claim is queued to be judged again when an extraction found it stated in another passage.
    REEX_RESTATED = "stated-in-a-passage-not-judged"
    RESTATED_MAX = 3   # the passages of one claim kg_ground_item shows

    @staticmethod
    def _same_statement(a: str, b: str, vs: "SourceSet", cache: dict) -> bool:
        """Whether two passages are one statement of the text (0.38.32): the same words, one inside the other, or
        two cuts of one paragraph, list item or table row (``buildplan.section_units``) of any source. Which file
        each names does not matter: the same sentence copied into a second note says nothing new. ``cache`` keeps
        each file's units for one pass."""
        x, y = normalize_text(a or ""), normalize_text(b or "")
        if not x or not y:
            return False
        if x in y or y in x:
            return True
        held = set(vs.files_containing(b))
        for name in vs.files_containing(a):
            if name in held:
                if name not in cache:
                    cache[name] = [normalize_text(u) for s in plan_sections(vs.for_file(name))[1]
                                   for u in section_units(s.text)]
                if any(x in u and y in u for u in cache[name]):
                    return True
        return False

    def _restatable(self, edge, vs: "SourceSet") -> bool:
        """Whether a passage that states `edge` anew is worth a grounder's look (0.38.32): a rejected claim, an
        obsolete one, or a grounded one whose own passage left its file. A `failed` claim was refuted by a
        counter-edge that still stands, and a grounded one whose passage is in place needs no second one."""
        if edge.epistemic_state in (EpistemicState.REJECTED, EpistemicState.OBSOLETE):
            return True
        return edge.epistemic_state == EpistemicState.GROUNDED and self._span_gone(edge, vs) == "gone"

    def _note_restated(self, results, existing_edges) -> "list[dict]":
        """After a text-claim kg_write (0.38.32): keep each passage it sent for a claim the canon holds with a
        verdict, when no grounder has judged the claim on that passage, and return those claims (`{id,
        epistemic_state, source_file}`). `kg_ground_plan` then queues the claim, and `kg_ground_item` shows its
        grounder the passage.

        The boundary QUARANTINES such an edge (`collapses-into-known-failure`, `collapses-into-known-verdict`): an
        extraction never reopens a verdict. But a verdict judges the claim's own passage, and an extractor that
        reads the same claim in another one has found what nobody judged. Through 0.38.31 that finding was dropped
        and its section recorded as read. The claim came back only when the new paragraph shared
        `projector.BEARING_WORDS` of its words, so one whose two ends are a word each could stay rejected for good
        while the notes stated it. In the end-to-end run of 2026-12-31 the extractor read «La mutación también
        permite refinar, es decir, reforzar cada opción ya elegida» and wrote the rejected `mutacion enables
        refinar`, the build said it was already rejected, and nothing said it could be judged again; asked for by
        id, two grounders grounded it on that sentence.

        One look per passage: a passage already kept for the claim (`_same_statement`) is not kept again, answered
        or not, so an extractor that reads the same text again (`--again`) brings nothing back. Neither is one
        that is the claim's own, or one its notes hold. Never fatal: the write already landed."""
        from .boundary import KNOWN_VERDICT_REASONS
        from .evidence import also_passages
        try:
            sent = [r for r in results if r.kind == "edge" and r.reason in KNOWN_VERDICT_REASONS
                    and (r.item.span or "").strip()]
            if not sent:
                return []
            by_id = {e.id: e for e in existing_edges}
            vs, kept, audit, waiting = self.verify_set(), None, None, None
            units: "dict[str, list[str]]" = {}
            out: "dict[str, dict]" = {}
            for r in sent:
                prev = by_id.get(r.identity)
                if prev is None or not self._restatable(prev, vs):
                    continue
                span, fname = r.item.span, SourceSet._key(r.item.source_file) if r.item.source_file else ""
                judged = [prev.span] + [sp for sp, _f in also_passages(prev.notes)]
                if any(self._same_statement(span, old, vs, units) for old in judged):
                    continue
                if kept is None:
                    kept = [rec for rec in self._ground_requests() if rec.get("type") == "restated"]
                row = {"id": prev.id, "epistemic_state": prev.epistemic_state.value, "source_file": fname}
                if any(rec.get("item") == prev.id and self._same_statement(span, str(rec.get("span") or ""), vs, units)
                       for rec in kept):
                    if waiting is None:
                        waiting = self._open_restated()
                    if any(self._same_statement(span, rec["span"], vs, units) for rec in waiting.get(prev.id, ())):
                        out.setdefault(prev.id, row)     # kept before, and still waiting for its grounder
                    continue
                if audit is None:
                    from .groundaudit import read_audit_index
                    audit = read_audit_index(self.canon.root / GROUND_AUDIT)
                rec = {"type": "restated", "kind": "edge", "item": prev.id, "state": prev.epistemic_state.value,
                       "span": span, "source_file": fname, "mark": audit.size}
                problem = self._log_ground_request(rec)
                if problem:
                    logger.warning("a passage that states a judged claim was not kept (%s)", problem)
                    continue
                kept.append(rec)
                out.setdefault(prev.id, row)
            return list(out.values())
        except Exception as e:  # noqa: BLE001 — the write already landed; never refuse or undo it for this
            logger.warning("passages of judged claims not compared (%s)", type(e).__name__)
            return []

    def _open_restated(self) -> "dict[str, list[dict]]":
        """`edge id -> passages` an extraction read stating a judged claim, that no verdict has answered (0.38.32,
        `_note_restated`), oldest first: the claim still in the state it was in, no verdict on it in the grounding
        audit log beyond the passage's `mark`, and the passage still in its file. Read without projecting."""
        records = [r for r in self._ground_requests() if r.get("type") == "restated" and r.get("span")]
        if not records:
            return {}
        from .groundaudit import audit_key, read_audit_index
        audit = read_audit_index(self.canon.root / GROUND_AUDIT)
        edges = {e.id: e for n in self._canon_baseline().values() for e in n.edges}
        vs = self.verify_set()
        out: "dict[str, list[dict]]" = {}
        for rec in records:
            e, mark = edges.get(rec.get("item")), rec.get("mark")
            if (e is None or e.epistemic_state.value != rec.get("state") or not self._restatable(e, vs)
                    or audit.judged_since(audit_key("edge", e.id), mark if isinstance(mark, int) else 0)
                    or not vs.verifies(str(rec["span"]), str(rec.get("source_file") or ""))):
                continue
            out.setdefault(e.id, []).append(rec)
        return out

    def _restated_view(self, edge, scrub, names: "list[str] | None" = None) -> "dict | None":
        """What kg_ground_item adds for a judged claim an extraction read in another passage (0.38.32): the newest
        `RESTATED_MAX` of them, each with its file, its section and the text around it, and the rule; or None."""
        rows = self._open_restated().get(edge.id)
        if not rows:
            return None
        passages = []
        for rec in rows[-self.RESTATED_MAX:]:
            span, fname = str(rec["span"]), str(rec.get("source_file") or "")
            passages.append({"span": scrub(span), "read_at": rec.get("at"),
                             **({"merged_from": scrub(str(rec["merged_from"])), "was": rec.get("was")}
                                if rec.get("merged_from") else {}),
                             **(self._span_context(span, fname, scrub, names) or {"source_file": fname or None})})
        if all(rec.get("merged_from") for rec in rows[-self.RESTATED_MAX:]):
            return {"passages": passages,
                    "rule": ("the user merged two concepts into one, and with them this rejected claim and another one: "
                             "`merged_from`, as it read before, with the state it had (`was`) and its passage here. "
                             "The rejection was given without that passage, or under the other name. Read the concept "
                             "with all its names (`also_called`) and judge the claim as it reads now: if a passage "
                             "states it, this relation in this direction, ground it with that passage as support_span, "
                             "verbatim. If none does, reject it again and say in the note what the passage says instead. "
                             "Neither earlier verdict decides yours, and any verdict answers this")}
        return {"passages": passages,
                "rule": ("an extraction read these passages as stating this claim, and no grounder has judged the claim "
                         "on them. Judge that for yourself: if one states it, this relation in this direction between "
                         "what the two nodes name, ground it with that passage as support_span, verbatim. If none does, "
                         "give the verdict the claim's own views call for, and say in the note what the passage says "
                         "instead. Any verdict answers this")}

    def _open_reexaminations(self) -> "list[dict]":
        """The re-examination flags to judge (0.22.4): the ones the last projection stored (`_projected_flags`),
        and one for each rejected claim an extraction has since read in a passage no grounder judged (0.38.32,
        `_open_restated`), with the files that hold those passages. A claim flagged both ways keeps the
        projection's flag, with both sets of files."""
        flags = self._projected_flags()
        restated = self._open_restated()
        if not restated:
            return flags
        edges = {e.id: e for n in self._canon_baseline().values() for e in n.edges}
        at = {f["item_id"]: i for i, f in enumerate(flags) if f.get("kind") == "edge"}
        for eid, rows in restated.items():
            if edges[eid].epistemic_state != EpistemicState.REJECTED:
                continue
            files = list(dict.fromkeys(str(r["source_file"]) for r in rows if r.get("source_file")))
            if eid in at:
                own = [f for f in (flags[at[eid]].get("files") or []) if f]
                if own:   # a flag that names no file is held to any usable one: naming some would narrow it
                    flags[at[eid]] = {**flags[at[eid]], "files": list(dict.fromkeys(own + files))}
            else:
                flags.append({"item_id": eid, "kind": "edge", "epistemic_state": EpistemicState.REJECTED.value,
                              "reason": self.REEX_RESTATED, "files": files})
        return flags

    def _projected_flags(self) -> "list[dict]":
        """The re-examination flags the last projection stored (`advisory.reexaminable_verdicts`, every one,
        not the 50 the advisory shows) that no verdict has answered since (0.22.4). Read without projecting, as
        the plan reads: a verdict recorded in the grounding audit log beyond a flag's mark answers it
        (`Projector._refilter_reexaminable`), so a progress probe drops what a grounder has just judged. A flag
        stored before 0.22.4 has no mark, and counts only the verdicts recorded after the projection that
        carried it wrote the index. Fail-open: no index, or an unreadable one, is no flag."""
        from .groundaudit import audit_key, read_audit_index
        from .projector import REEX_MARK
        proj = self.projector
        try:
            if not proj.db_path.exists():
                return []
            meta = proj._read_meta()
        except Exception:  # noqa: BLE001 — an index hiccup must not break the plan
            return []
        flags = [f for f in (meta.get("reexaminable_verdicts") or []) if isinstance(f, dict) and f.get("item_id")]
        if not flags:
            return []
        audit = read_audit_index(self.canon.root / GROUND_AUDIT)
        legacy = None
        nodes = edges = None
        cache: dict = {}
        out = []
        for flag in flags:
            kind, key = flag.get("kind"), audit_key(flag.get("kind"), flag["item_id"])
            mark = flag.get(REEX_MARK)
            if not isinstance(mark, int):
                if legacy is None:
                    since = proj._index_written_at(meta)
                    legacy = audit.mark_after(since) if since else audit.size
                mark = legacy
                if audit.judged_since(key, mark):
                    continue
                # Stored before 0.22.4 and not yet re-tested by a projection: tested here by the same rule
                # (`Projector._retest_before_0_22_4`), so the plan and the next projection agree.
                if nodes is None:
                    nodes = self._canon_baseline()
                    edges = {e.id: e for n in nodes.values() for e in n.edges}
                item = nodes.get(flag["item_id"]) if kind == "node" else edges.get(flag["item_id"])
                if item is None:
                    continue
                keep, files = proj._retest_before_0_22_4(flag, item, kind, nodes, self.verify_set(), audit, cache)
                if not keep:
                    continue
                flag = {k: v for k, v in flag.items() if k != "files"}
                if files:
                    flag["files"] = files
            if not audit.judged_since(key, mark):
                out.append(flag)
        return out

    def _reexamine_view(self, kind: str, item, scrub) -> "dict | None":
        """What `kg_ground_item` adds for an item flagged for re-examination that no verdict has answered yet
        (0.22.4), or None: `reason` (why it was flagged), `files` (the sources whose changed text bears on it,
        each with its level and `usable`; empty for a flag made before 0.22.3, which names none),
        `new_text` with `new_text_total` (0.38.17, `_flag_new_text`), the new paragraphs of those files that raised
        the flag, and `context`, the usable sections of those files that share the most of the item's words (of
        every usable source for a flag that names none), old text and new. An edge flagged because its own span's
        file changed has no `context` here: its own `context` is that file's text now. Neither has one flagged
        because an extraction read it in another passage (0.38.32): `restated` shows that. Through 0.22.3 a proposal
        re-checked this way came with the sections where its ends' spans lie, all in the notes it had been judged
        against, and nothing from the source that flagged it."""
        from .groundplan import node_terms
        from .projector import REEX_SPAN_FILE
        flag = next((f for f in self._open_reexaminations()
                     if f.get("item_id") == item.id and f.get("kind") == kind), None)
        if flag is None:
            return None
        vs = self.verify_set()
        names = [f for f in (flag.get("files") or []) if f]
        out = {"reason": flag.get("reason"), "files": [self._source_side(f, vs) for f in names],
               "new_text": None, "new_text_total": 0, "context": None}
        if flag.get("reason") in (REEX_SPAN_FILE, self.REEX_RESTATED):
            return out   # its own context, or the passages in `restated`, say what changed
        if kind == "node":
            terms = node_terms(item.label, item.body)
        else:
            nodes = self._canon_baseline()
            src, tgt = nodes.get(slug(item.source)), nodes.get(slug(item.target))
            words = " ".join(x for x in ((src.label if src else item.source), (tgt.label if tgt else item.target)) if x)
            terms = node_terms(words, item.span or "")
        usable = [f for f in names if self._usable_file(f, vs)]
        out["new_text"], out["new_text_total"] = self._flag_new_text(flag, usable, terms, scrub, vs)
        out["context"] = self._ranked_context(terms, scrub, files=set(usable) if names else None)
        return out

    def _flag_new_text(self, flag: dict, usable: "list[str]", terms: "list[str]", scrub,
                       vs: "SourceSet") -> "tuple[list[dict] | None, int]":
        """The new paragraphs that raised a source-set flag (0.38.17), `(entries, total)`: the units the projector
        stored with it (`projector.REEX_UNITS`, the new units of each file that share `BEARING_WORDS` of the
        item's words), found by digest in the usable files of ``usable`` as they read now, ranked by the view's
        ``terms`` and then in source order, at most `NEW_TEXT_MAX`, each `NEW_TEXT_CHARS` long at most. `(None, 0)`
        when the flag names none (raised before 0.38.17, or by a file read whole) or none is in its file any more.
        Through 0.38.16 the grounder was shown only `context`, the sections of the whole file ranked by the item's
        words, which may rank old text above the paragraph that raised the flag: in the field ground of
        2026-12-06 it happened to show the rewritten passage, which ranked high."""
        from .groundplan import rank_units, text_forms
        from .projector import REEX_UNITS
        stored = flag.get(REEX_UNITS)
        if not isinstance(stored, dict):
            return None, 0
        rows: "list[tuple[str, object, str]]" = []
        for fname in usable:
            want = {d for d in (stored.get(fname) or []) if isinstance(d, str)}
            if not want:
                continue
            text = vs.for_file(fname)
            ranges = Projector._section_ranges(text)
            for a, _b, u in Projector._units_of(text):
                d = unit_digest(u)
                if d in want:
                    want.discard(d)   # a paragraph the file repeats is shown once
                    sec = next((s for sa, sb, s in ranges if sa <= a < sb), None)
                    rows.append((fname, sec, u))
        if not rows:
            return None, 0
        ranked = (rank_units([text_forms(u) for _f, _s, u in rows], terms, need=0) if terms
                  else [(0.0, i, []) for i in range(len(rows))])
        entries = []
        for _score, i, matched in ranked[:self.NEW_TEXT_MAX]:
            fname, sec, u = rows[i]
            entries.append({"source_file": fname, "section": sec.index if sec else None,
                            "title": (scrub(sec.title) if sec.title else "(whole file)") if sec
                            else "(before the first section)",
                            "matched": [scrub(t) for t in matched],
                            "excerpt": scrub(u[:self.NEW_TEXT_CHARS]), "source": self._source_side(fname, vs)})
        return entries, len(rows)

    # The unit digests a build read first after a verdict (0.27.0; `buildplan.read_after` since 0.37.1, where the
    # projector reaches it too).
    _read_after = staticmethod(read_after)

    def _obsolete_returns(self, edges, by_id: dict, vs: "SourceSet | None" = None) -> "dict[str, str]":
        """Which obsolete claims come back to be judged again (0.27.0): ``{edge id: why}``.
        - ``"span"``: its span verifies again, as when a sentence is restored from a copy or an edit is undone.
        - ``"new_text"``: since the claim's last verdict, an extraction read text of its own file that no read of
          that file held before (`buildplan.read_units`' ``first``), and a paragraph of that text shares
          `BEARING_WORDS` of the claim's words (`Projector._claim_words`, the bar a re-examination flag and a new
          source's wake use).
        - ``"restated"`` (0.38.32): an extraction read the claim in another passage (`_open_restated`), whatever
          words the two share.
        Any verdict answers a return: the claim's latest record in the grounding audit log is then later than the
        read, and a verdict on a returned sentence changes the state. A plan's baseline is not a read: text a
        baseline took as read when the ledger began, or began again after a loss, brings nothing back. Without
        this, `obsolete` would be a one-way door, since a build that writes the claim again is quarantined as a
        claim already judged."""
        from .groundaudit import read_audit_index
        from .groundplan import rank_units, text_forms
        vs = vs if vs is not None else self.verify_set()
        out: "dict[str, str]" = {}
        reads = audit = None
        units: "dict[str, list[tuple[str, str]]]" = {}
        restated = self._open_restated()
        for e in edges:
            if e.id in restated:
                out[e.id] = "restated"
                continue
            if not self._has_own_passage(e):
                continue
            if vs.verifies(e.span, e.source_file):
                out[e.id] = "span"
                continue
            own = self._own_file(e, vs)
            if not own:
                continue
            if reads is None:
                reads = self._read_sections()
            first = (reads.get(own) or {}).get("first") or {}
            if not first:
                continue
            if audit is None:
                audit = read_audit_index(self.canon.root / GROUND_AUDIT)
            last, since = audit.last.get(e.id), audit.last_at.get(e.id) or e.verdict_at or ""
            fresh = self._read_after(first, last, since)
            if not fresh:
                continue
            if own not in units:
                units[own] = [(unit_digest(u), u) for s in plan_sections(vs.for_file(own))[1]
                              for u in section_units(s.text)]
            new = [u for d, u in units[own] if d in fresh]
            if new and rank_units([text_forms(u) for u in new], Projector._claim_words(e, "edge", by_id),
                                  BEARING_WORDS):
                out[e.id] = "new_text"
        return out

    def _usable_files(self, vs: "SourceSet | None" = None) -> "list[str]":
        """The files that may support or refute anything under the project's policy, in the set's order."""
        vs = vs if vs is not None else self.verify_set()
        return [n for n in vs.basenames if self._usable_file(n, vs)]

    def _usable_state(self, vs: "SourceSet | None" = None) -> dict:
        """What the unsupported-item ledger compares (0.22.1): `usable`, the sha256 of each usable file;
        `configured`, the sha256 of each configured file; `configured_sig`, the 0.20.x source signature of the
        configured files as they are now, so a record made before 0.22.1 can be read against them."""
        vs = vs if vs is not None else self.verify_set()
        texts = vs.texts
        digest = lambda s: hashlib.sha256(s.encode()).hexdigest()  # noqa: E731
        configured = [n for n in texts if not vs.is_extra(n)]
        joined = "\n".join(texts[n] for n in configured)
        usable = self._usable_files(vs)
        return {"usable": [digest(texts[n]) for n in usable],
                "configured": [digest(texts[n]) for n in configured],
                "configured_sig": digest(joined) if joined else "",
                # which file each usable hash is (0.24.0): a new usable file wakes only the items it bears on
                "files": {digest(texts[n]): n for n in usable}}

    def _evidence_info(self) -> dict:
        """`{path, files, notes, required_level}` for the adversarial grounder (0.21.0): `files` are the usable
        registered external sources (`{name, level, level_name, role, title}`), `notes` the configured files
        with their level and whether they may refute (0.22.0). An unusable source refutes nothing, so it is not
        offered."""
        reg, pol, vs = self.evidence_registry(), self.evidence_policy(), self.verify_set()
        files = [{"name": r.name, "level": r.level, "level_name": evidence_label(r)["level_name"],
                  "role": r.role, "title": r.title}
                 for r in reg.records.values() if not unusable_reason(r, pol.required_level)]
        notes = [{"name": n, "level": lab["level"], "usable": lab["usable"]}
                 for n in vs.basenames if not vs.is_extra(n) for lab in [note_label(pol, n)]]
        return {"path": str(self._evidence_dir()), "files": files, "notes": notes,
                "required_level": pol.required_level}

    def _sources_against(self, item_id: str) -> "list[str]":
        """The usable registered sources found AGAINST an item (0.25.0), by name."""
        return sorted(r.name for r in self.evidence_registry().records.values()
                      if item_id in (r.found_against or ()) and self._usable_file(r.name))

    def _pin_attacks(self, nodes, in_focus, holds) -> "list[dict]":
        """The `[diverge]` pins to attack (0.25.0): a live pin (unverified or grounded) that a usable registered
        source was found AGAINST (`found_against`), and that has a source of those no attack has answered yet. An
        attack answers the sources it names: an attack record (`kg_record_attack`) or a held refutation stores the
        sources found against the pin when it was made, so a source registered later is one it did not answer,
        whatever the clock says (both are stamped to the second). A pin with a counter-edge marked for it that
        still waits for its verdict, or with a held verdict, is not offered. Each is `{id, label, sources}`, the
        sources not yet answered. A pin is never a hub, so through 0.24.7 nothing attacked one, and a source found
        against an idea led nowhere."""
        from .groundplan import DIVERGE_MARK, attack_sources, attacked_hub
        against: "dict[str, list[str]]" = {}
        for rec in self.evidence_registry().records.values():
            if rec.found_against and self._usable_file(rec.name):
                for iid in rec.found_against:
                    against.setdefault(iid, []).append(rec.name)
        if not against:
            return []
        try:
            with open(self.canon.root / HUB_ATTACKS, encoding="utf-8", errors="replace") as f:
                answered = attack_sources(f)
        except OSError:
            answered = {}
        for r in self._ground_requests():
            if r.get("type") == "hold" and r.get("verdict") == EpistemicState.FAILED.value and r.get("kind") == "node":
                answered.setdefault(str(r.get("item")), set()).update(str(x) for x in r.get("sources") or [])
        pending = {attacked_hub(e.notes) for n in nodes for e in n.edges
                   if e.epistemic_state == EpistemicState.UNVERIFIED and attacked_hub(e.notes)}
        out = []
        for n in nodes:
            names = against.get(n.id)
            if (not names or n.id not in in_focus or DIVERGE_MARK not in (n.body or "")
                    or n.epistemic_state not in (EpistemicState.UNVERIFIED, EpistemicState.GROUNDED)
                    or ("node", n.id) in holds or n.id in pending):
                continue
            fresh = sorted(set(names) - answered.get(n.id, set()))
            if fresh:
                out.append({"id": n.id, "label": n.label, "sources": fresh})
        return out

    def _hub_attacks(self) -> "dict[str, list[str]]":
        """The attacks the ledger records by hub (`groundplan.attack_records`). Fail-open, like the
        reconcile cache: a missing or unreadable ledger is no record, and a bad byte only spoils its line.
        Never creates the ledger or the canon directory (the plan is read-only)."""
        from .groundplan import attack_records
        try:
            with open(self.canon.root / HUB_ATTACKS, encoding="utf-8", errors="replace") as f:
                return attack_records(f)
        except OSError:
            return {}

    HUB_NEW_TEXT_SECTIONS = 8   # at most this many sections name a reopened hub's new text (0.35.0)

    def _hub_new_text(self, node, since: str, reads: dict, vs: "SourceSet", cache: dict) -> "list[dict]":
        """The sections whose text is new to a hub's last attack (0.35.0): `[{source_file, section, title}]`, in
        source order, at most `HUB_NEW_TEXT_SECTIONS`; empty when there is none, and the hub stays attacked.

        A unit (a paragraph) is new to the attack when an extraction read it first after the attack was settled
        (`groundplan.attack_settled_at`; `_read_after`, the rule an obsolete claim comes back by): a note added or
        edited since, once a build has read it. A unit a baseline took is not, and neither is text no build has read
        yet, which has no time to measure from. It must lie in a usable source, since an attack could fail nothing
        with it, and a paragraph of it must share `BEARING_WORDS` of the hub's own words (`Projector._claim_words`)
        and, since 0.38.6, `WAKE_SHARE` of them, rounded up: the bar a waiting item's wake uses since 0.37.4. A note
        that says nothing about the hub never reopens it, and neither does a long one that shares three common words
        with a hub of many. ``reads`` is `_read_sections()`; ``cache`` keeps each file's units for one plan.

        Text a build reads for the first time counts as new even when it was in the file before the attack (a
        section no build had read): such a hub is attacked once more, and that attack marks it again. On the field
        graph of 2026-12-04 the rule reopens the hub a new note bore on, where two of the note's 287 paragraphs
        share three of the hub's seven words, and leaves the other attacked hub closed. On 2026-12-10 a 252 KB report
        on neighbouring topics reopened 19 hubs of the first test project on three words, and none of their 19
        attacks found anything in it. A quarter keeps 7 of them closed, hubs of 14 to 18 words, and still reopens
        the hub of 2026-12-04, three of whose seven words its note holds."""
        from .groundplan import rank_units, text_forms
        words = Projector._claim_words(node, "node", {})
        if not words:
            return []
        out: "list[dict]" = []
        for name in vs.basenames:
            first = (reads.get(name) or {}).get("first") or {}
            fresh = self._read_after(first, None, since) if first else set()
            if not fresh or not self._usable_file(name, vs):
                continue
            if name not in cache:
                cache[name] = [(s, unit_digest(u), u) for s in plan_sections(vs.for_file(name))[1]
                               for u in section_units(s.text)]
            rows = [(s, u) for s, d, u in cache[name] if d in fresh]
            hits = (rank_units([text_forms(u) for _, u in rows], words, BEARING_WORDS, self.WAKE_SHARE)
                    if rows else [])
            seen: "set[int]" = set()
            for _score, i, _matched in sorted(hits, key=lambda h: h[1]):
                s = rows[i][0]
                if s.index not in seen:
                    seen.add(s.index)
                    out.append({"source_file": name, "section": s.index, "title": s.title or "(whole file)"})
        return out[:self.HUB_NEW_TEXT_SECTIONS]

    def kg_record_attack(self, hub_id: str, question: str, reason: str = "no-span") -> dict:
        """Record an adversarial attack that wrote no counter-edge (0.10.0), so `kg_ground_plan` stops
        offering the hub until it gains a newer grounded claim, as a counter-edge's mark already does, or a build
        reads text that bears on it (0.35.0).

        `question` is the falsifying question the attack ended with (the adversarial contract's Output B),
        `reason` its decline tag: `no-span` (a counter is plausible but no span states it) or `vague`. The
        record goes to the ledger beside the canon (`canon.HUB_ATTACKS`), one fsync'd JSON line under the
        writer lease. It sets no state: no node, edge or verdict changes, so it cannot vouch for the hub,
        only say that an attack found nothing to write. Through 0.9.0 such an attack left nothing behind,
        and the plan offered the hub again on every pass (field report on 0.9.0)."""
        from .atomicio import fsync_dir
        from .groundplan import ATTACK_REASONS, MAX_QUESTION_CHARS, attack_record
        if not (hub_id or "").strip():
            return {"ok": False, "error": "name the hub the attack was on"}
        hub = slug(hub_id.strip())
        reason = (reason or "").strip().lower()
        if reason not in ATTACK_REASONS:
            return {"ok": False, "error": f"invalid reason {reason!r}; expected {'|'.join(ATTACK_REASONS)}",
                    "hub": hub}
        question = " ".join((question or "").split())
        if not question:
            return {"ok": False, "error": "an attack record carries the falsifying question the attack ended "
                                          "with", "hub": hub}
        if len(question) > MAX_QUESTION_CHARS:
            return {"ok": False, "error": f"the question is over {MAX_QUESTION_CHARS} characters", "hub": hub}
        if not self._try_writer_lease():
            return {"ok": False, "error": self._LOCKED_ERROR, "hub": hub}
        try:
            if not self.canon.exists(hub):
                return {"ok": False, "error": "node not found", "hub": hub}
            at = utcnow()
            path = self.canon.root / HUB_ATTACKS
            try:
                with open(path, "a", encoding="utf-8") as f:
                    f.write(attack_record(hub, at, reason, question, self._sources_against(hub)) + "\n")
                    f.flush()
                    os.fsync(f.fileno())
                fsync_dir(path.parent)
            except OSError as e:
                return {"ok": False, "error": self._scrub_error(f"attack not recorded: {e}"), "hub": hub}
        finally:
            self.canon.release_lock()
        return {"ok": True, "hub": hub, "at": at, "reason": reason}

    def _unsupported_pins(self, reported: bool = False) -> "dict[tuple[str, str], dict[str, str]]":
        """The pins the ledger records as judged unsupported (`groundplan.unsupported_records`), keyed by
        (kind, id); with `reported`, only the claims recorded as another work's finding (0.38.27). Fail-open like
        `_hub_attacks`: a missing or unreadable ledger is no record, so the pins are offered again. Never creates
        the ledger (the plan is read-only)."""
        from .groundplan import unsupported_records
        try:
            with open(self.canon.root / UNSUPPORTED_PINS, encoding="utf-8", errors="replace") as f:
                return unsupported_records(f, reported=reported)
        except OSError:
            return {}

    def kg_record_unsupported(self, target_id: str, kind: str = "node", note: str = "") -> dict:
        """Record that a grounder judged a `[diverge]`-pinned hypothesis and left it `unverified` for want
        of support (0.20.1), so `kg_ground_plan` leaves it out until the sources or the pin change.

        Only an `unverified`, hypothesized item whose body (a node) or notes (an edge) carry the
        `[diverge] pinned` marker can be recorded: any other item gets a verdict from `kg_ground`, so this
        can never hide an ordinary proposal from the queue (the other kinds `_recordable` names came with
        0.22.0 and 0.29.5). `note` says what the grounder looked for and did not find; a note that begins
        `reported:` names the work an outside text reported the claim from, and the answer echoes what
        follows the mark as `reported`. The record goes to the ledger beside the canon (`canon.UNSUPPORTED_PINS`), one
        fsync'd JSON line under the writer lease, with the signatures of the current sources and of the
        pin. It sets no state: no node, edge or verdict changes. Through 0.20.0 nothing recorded such a
        judgment, and every pass judged every pin again (field pass of 2026-11-21: 120 pins, about $2.50,
        all left unverified)."""
        from .groundplan import DIVERGE_MARK, MAX_UNSUPPORTED_NOTE_CHARS, reported_work
        kind = (kind or "").strip().lower()
        if kind not in ("node", "edge"):
            return {"ok": False, "error": f"invalid kind {kind!r}; expected node|edge"}
        if not (target_id or "").strip():
            return {"ok": False, "error": "name the pin you judged"}
        item_id = slug(target_id.strip()) if kind == "node" else target_id.strip()
        note = " ".join((note or "").split())
        if not note:
            return {"ok": False, "error": "a record carries a note on what you looked for and did not find",
                    "item": item_id}
        if len(note) > MAX_UNSUPPORTED_NOTE_CHARS:
            return {"ok": False, "error": f"the note is over {MAX_UNSUPPORTED_NOTE_CHARS} characters",
                    "item": item_id}
        if not self._try_writer_lease():
            return {"ok": False, "error": self._LOCKED_ERROR, "item": item_id}
        try:
            nodes = self._canon_baseline()
            item = None
            if kind == "node":
                item = nodes.get(item_id)
                marked = item is not None and DIVERGE_MARK in (item.body or "")
            else:
                item = next((e for n in nodes.values() for e in n.edges if e.id == item_id), None)
                marked = item is not None and DIVERGE_MARK in (item.notes or "")
            if item is None:
                return {"ok": False, "error": f"{kind} not found", "item": item_id}
            if item.epistemic_state != EpistemicState.UNVERIFIED or not self._recordable(kind, item, marked, note):
                return {"ok": False, "item": item_id,
                        "error": "only an unverified [diverge]-pinned hypothesis, an unverified edge whose span "
                                 "lies only in sources this project does not accept, an unverified edge whose "
                                 "span is a registered outside text's report of another work (a note that "
                                 "begins 'reported: <the cited work>'), or a hypothesis while the notes are below "
                                 "the required level can be recorded as unsupported; give any other item its "
                                 "verdict with kg_ground"}
            missing = self._terms_not_asked(kind, item)
            if missing is not None:
                return {"ok": False, "item": item_id, "error": "terms-not-asked", **missing}
            at, problem = self._append_unsupported(kind, item_id, item, note)
            if problem:
                return {"ok": False, "error": problem, "item": item_id}
        finally:
            self.canon.release_lock()
        out = {"ok": True, "item": item_id, "kind": kind, "at": at}
        work = reported_work(note)
        if work:
            out["reported"] = work
        return out

    def _terms_not_asked(self, kind: str, item) -> "dict | None":
        """Why `kg_record_unsupported` may not record `item` yet (0.28.2), or None. An item a usable registered
        source was found for (`found_for`) is recorded only after the grounder's own request against the sources
        as they are (`kg_ground_item(..., terms=…)`, `_current_request`). Such a source is usually in another
        language than the item, and the excerpts the grounder gets show a few sections only: the source's sections
        ranked by the item's own words (which reach nothing across languages) and by the scout's words
        (`search_context`), and the passage that states the item can sit in a section neither ranks. Through 0.28.1
        the request was the grounder's choice. In the forced run of 2026-11-26 (Windows, 0.28.1) the grounder of a
        Spanish pin saw an English source's three sections that matched the scout's words and none of the item, and
        recorded the pin unsupported twice without asking, while the section that states it sat unseen.
        None for an item with a hold open, whose second grounder declines it by recording it and may not search
        (`terms-not-allowed`), and for an item no usable source was found for."""
        from .groundplan import item_signature
        if self._open_holds().get((kind, item.id)) is not None:
            return None
        files = sorted(r.name for r in self.evidence_registry().records.values()
                       if item.id in (r.found_for or ()) and self._usable_file(r.name))
        if not files:
            return None
        if self._current_request(kind, item.id, item_signature(kind, item)) is not None:
            return None
        return {"files": files, "max_terms": self.GROUND_TERMS_MAX,
                "hint": (f"a usable source was found for this item ({', '.join(files)}), and you have made no "
                         "request against the sources as they are: call kg_ground_item(target_id, kind, "
                         f"terms=\"…\") once, with at most {self.GROUND_TERMS_MAX} words in the source's language "
                         "naming what the item claims, and judge its `requested_context`. Then ground the item if "
                         "a passage states it (the verdict is held for a second grounder), or record it "
                         "unsupported again")}

    def _recordable(self, kind: str, item, marked: bool, note: str = "") -> bool:
        """Whether an unverified item may wait for new sources (`kg_record_unsupported`): a `[diverge]` pin
        (0.20.1), or, since 0.22.0, an item the policy itself leaves without usable support, which a grounder
        must leave unverified rather than reject: an edge whose own span lies only in sources the project
        does not accept, or a hypothesis while the notes, at their default level, are below the required
        level. A rejection is permanent negative memory, and "not at this level" is not "not supported".

        Since 0.29.5 also an edge whose span lies in a registered outside text, recorded with a note that
        names the work that text reports the claim from (`reported: <work>`, `groundplan.reported_work`). A
        passage that attributes its finding to another work supports nothing, since the finding and its level
        are the cited work's (agents/grounder.md), and a rejection would say that no source states the claim.
        The engine cannot tell a report from the text's own result, which is the grounder's judgment; it holds
        the lane to where the rule applies. A span in the notes never qualifies, since the notes are the text
        the graph is built from, and a proposal has no span: it keeps its own fate. In phase 3 of the field
        test (2026-11-22) five claims were grounded on related-work passages of two reviewed papers that only
        reported the works they cite, one of them a preprint."""
        from .groundplan import reported_work
        if item.provenance == Provenance.HYPOTHESIZED and marked:
            return True
        if kind == "edge" and item.span and item.span.strip():
            held = self._edge_support(item)
            if held is not None and not self._usable_file(held):
                return True
            return bool(reported_work(note)) and self._span_in_registered_copy(item)
        if item.provenance == Provenance.HYPOTHESIZED:
            pol = self.evidence_policy()
            return bool(level_unusable(pol.notes_level, [], pol.required_level))
        return False

    def _span_in_registered_copy(self, edge, vs: "SourceSet | None" = None) -> bool:
        """True iff the file that holds `edge`'s own span is a registered external copy, built or not
        (`SourceSet.is_extra`), rather than one of the configured sources (0.29.5)."""
        vs = vs if vs is not None else self.verify_set()
        holder = self._span_holder(edge.span, edge.source_file, vs)
        return bool(holder) and vs.is_extra(holder)

    # ---- external sources (0.21.0, evidence.py) ----------------------------------------------------------

    def _evidence_dir(self) -> Path:
        return evidence_dir(self.project_dir)

    def _is_configured_source(self, p: Path) -> bool:
        try:
            target = p.resolve()
            return any(q.resolve() == target for q in SourceSet.resolve(self.notes_path))
        except OSError:
            return False

    def kg_source_add(self, url: str = "", path: str = "", level="", role: str = "", title: str = "",
                      published: str = "", marks="", derives_from: str = "", note: str = "",
                      preview: bool = False, build=False, for_items="", against_items="") -> dict:
        """Register an external source (0.21.0): the engine copies it into `<project>/evidence/` and records
        its level, so a grounder may cite a verbatim span from it.

        Exactly one of `url` (http/https: the engine fetches the bytes itself, never through WebFetch, whose
        answer is a model's paraphrase) or `path` (a local .md/.markdown/.txt copied verbatim, or .html/.htm
        by the fixed rule; relative to the project). PDF is refused: convert it to Markdown and register the
        file. `preview=true` fetches or reads it and returns the title, the authors the page names (0.25.1), the
        date the page declares, its metadata and the first characters, writing nothing: what to propose a level
        and a role from. The record keeps those authors, and the answer gives them back.
        Otherwise `level` (1 reviewed, 2 institutional, 3 editorial, 4 author or community, 5 unfiltered)
        and `role` (primary | secondary | tertiary) are required; `marks` (interest, corrected, retracted,
        superseded), `published` (YYYY[-MM[-DD]]; else the page's own date when it declares one),
        `derives_from` (a registered source this one repeats), `title` and `note` (why this level) are
        optional. A copy whose text is already registered is never registered twice: when `for_items`,
        `against_items` or the search ledger name items its record lacks, they are linked to it (0.38.25, `linked`;
        its level, role and marks stay as they are), else it is refused (`already-registered`); a preview says so
        (`registered_as`, with the items it would link in `links_for` and `links_against`). A URL already
        registered with other text is accepted and named in `same_url_as`, so one of the two can be marked
        superseded. The level is recorded as set by the agent (`level_by`); only a hand edit of the sidecar
        says "human". `build=true` (0.22.0) also extracts the source into the graph like a configured source,
        so `/burgess:kg-build` plans its sections and its claims carry its level. `for_items` (0.24.0, item ids,
        comma- or space-separated) names the waiting items it was found for; the items the search ledger shows it
        was read or proposed for are added on their own (by URL, DOI or title). They are recorded in `found_for`,
        and only they, with the items whose words the source contains, wake for the next /burgess:kg-ground.
        `against_items` (0.25.0) names the items it was found AGAINST; the items a scout proposed it for with the
        stance `refutes` are added on their own. They are recorded in `found_against`, are not woken to be
        grounded on it, and, when the copy is usable, are attacked by the next /burgess:kg-ground (`to_attack`).
        `comes_back` (0.24.5) lists the waiting items the copy wakes, each with `why`: `found_for`, or `words`
        (a paragraph shares three of its words, and a quarter of them for an item of more than 12 since 0.37.4,
        listed), or `no-words` (it has none to test, so any new usable source wakes it); `still_waiting` counts
        the others.
        Writes only the evidence directory: no node, edge or verdict changes."""
        from . import evidence as ev

        url, path = (url or "").strip(), (path or "").strip()
        if bool(url) == bool(path):
            return {"ok": False, "error": "give-url-or-path", "hint": "pass exactly one of url or path"}
        edir = self._evidence_dir()
        origin, blocked = "url" if url else "file", ""
        try:
            if url:
                got = ev.fetch(url)
                copy = ev.copy_from_bytes(got.data, got.content_type, got.charset, final_url=got.final_url)
            else:
                p = Path(path).expanduser()
                if not p.is_absolute():
                    p = self.project_dir / p
                if not p.is_file():
                    return {"ok": False, "error": "file-not-found", "path": str(p)}
                if self._is_configured_source(p):
                    return {"ok": False, "error": "already-a-configured-source", "path": str(p),
                            "hint": "the configured sources are the user's own notes, outside the scale"}
                if SourceSet._inside(p, edir):
                    return {"ok": False, "error": "already-in-evidence", "path": str(p),
                            "hint": "register the original, not a file inside the evidence directory"}
                copy = ev.copy_from_file(p)
        except ev.EvidenceError as e:
            if e.code != "fetch-blocked":
                return {"ok": False, "error": e.code, "detail": e.detail}
            blocked = e.detail   # a bot check with no text to make a copy of (0.38.26)
        # A site's bot check is not the document (0.23.1): refused at the preview already, with the way around.
        blocked = blocked or ev.blocked_page(copy)
        if blocked:
            return {"ok": False, "error": "fetch-blocked", "detail": blocked,
                    "hint": ("the site sent a bot check instead of the page. Open the page in your browser, save "
                             "it as an .html file (Ctrl+S, HTML only) and register that file by its path"
                             if origin == "url" else
                             "this file is a site's bot check, not the document: open the page in your "
                             "browser, let it load, and save it again")}
        reg = self.evidence_registry()
        text_sha = hashlib.sha256(copy.text.encode("utf-8")).hexdigest()
        dup = next((r for r in reg.records.values() if r.sha256_text == text_sha), None)
        if dup is not None:
            return self._add_registered(dup, copy, url, path, for_items, against_items, preview=preview)
        if preview:
            return {"ok": True, "preview": True, "url": url, "path": path, **ev.preview(copy)}
        try:
            lvl = ev.parse_level(level)
            rl = ev.parse_role(role)
            mk = ev.parse_marks(marks)
            pub = ev.parse_published(published)
            bld = ev.parse_bool(build, "bad-build")
        except ev.EvidenceError as e:
            return {"ok": False, "error": e.code, "detail": e.detail}
        wanted, wanted_against, problem = self._named_items(for_items, against_items)
        if problem:
            return problem
        derives_from = (derives_from or "").strip()
        if derives_from and reg.get(derives_from) is None:
            return {"ok": False, "error": "derives-from-unknown", "derives_from": derives_from,
                    "registered": sorted(reg.records)}
        detected = ev.page_published(copy.meta)
        name_title = (title or copy.title or "").strip()
        doi = ev.page_doi(copy.meta)
        raw_sha = hashlib.sha256(copy.raw).hexdigest()
        # The ledger's matches, by the stance of the proposals (0.25.0); what the caller names wins over them.
        auto_for, auto_against = self._found_items(url, copy.final_url if url else "", doi, ev.page_titles(copy),
                                                   raw_sha)
        found_against = sorted(set(wanted_against) | (set(auto_against) - set(wanted)))
        found_for = sorted((set(wanted) | set(auto_for)) - set(found_against))
        rec = ev.EvidenceRecord(
            name=ev.make_name(name_title, url, Path(path).stem if path else "", text_sha), title=name_title,
            url=url, final_url=copy.final_url if url else "", origin=origin, retrieved_at=utcnow(),
            published=pub or detected, published_from="caller" if pub else ("page" if detected else ""),
            level=lvl, level_by="agent", role=rl, marks=mk, derives_from=derives_from,
            note=(note or "").strip(), content_type=copy.content_type, extractor=copy.extractor,
            sha256_raw=raw_sha, build=bld, doi=doi, found_for=found_for, found_against=found_against,
            **ev.page_authors(copy))
        same_url = sorted(r.name for r in reg.records.values()
                          if url and (r.url == url or (copy.final_url and r.final_url == copy.final_url)))
        # A fetched page, or a local HTML file, keeps its raw bytes: the extraction can be redone from them.
        keep_raw = origin == "url" or copy.extractor != ev.VERBATIM
        # What the copy brings back (0.24.5): the items waiting before it is written and not after. Fail-open:
        # the registration never depends on its report.
        waiting_before = self._waiting_now()
        try:
            ev.store(edir, rec, copy.text, copy.raw if keep_raw else None, copy.raw_ext)
        except OSError as e:
            return {"ok": False, "error": self._scrub_error(f"write failed: {e}")}
        out = {"ok": True, "name": rec.name, "source": evidence_label(rec, self.evidence_policy().required_level),
               "chars": len(copy.text),
               "retrieved_at": rec.retrieved_at, "published_from": rec.published_from,
               "directory": str(edir)}
        if rec.authors:
            # who the page says wrote it (0.25.1), recorded with the source: the names to give, never others
            out["authors"], out["authors_total"] = list(rec.authors), rec.authors_total
        if same_url:
            out["same_url_as"] = same_url
            out["hint"] = ("this URL was registered before with other text; if this copy replaces that one, "
                           "mark the old one superseded with kg_source_set")
        if found_for:
            # the waiting items it was found for (0.24.0): they wake for the next /burgess:kg-ground
            out["found_for"] = found_for
        if found_against:
            # the items it was found against (0.25.0): the next /burgess:kg-ground attacks them, if it is usable
            out["found_against"] = found_against
            if out["source"].get("usable"):
                out["to_attack"] = found_against
        if waiting_before is not None:
            try:
                out.update(self._comes_back(rec, copy.text, waiting_before))
            except Exception:  # noqa: BLE001 — the report is advisory; the source is registered
                pass
        return out

    def _named_items(self, for_items, against_items) -> "tuple[list[str], list[str], dict | None]":
        """`(for, against, None)`, the ids of the graph's items the caller names for a source, or `([], [], refusal)`
        for an id the graph does not hold or one named on both sides."""
        def ids(value) -> "list[str]":
            return [x for x in re.split(r"[,\s]+", value if isinstance(value, str) else
                                        " ".join(str(v) for v in (value or []))) if x]

        wanted, wanted_against = [], []
        for names, into, field_name in ((ids(for_items), wanted, "for_items"),
                                        (ids(against_items), wanted_against, "against_items")):
            for iid in names:
                _kind, item, _nodes = self._canon_item(iid)
                if item is None:
                    return [], [], {"ok": False, "error": "item-not-found", "item": iid,
                                    "hint": f"{field_name} names node or edge ids of the graph"}
                into.append(item.id)
        both = sorted(set(wanted) & set(wanted_against))
        if both:
            return [], [], {"ok": False, "error": "item-for-and-against", "items": both,
                            "hint": "a source is registered for an item or against it, not both"}
        return wanted, wanted_against, None

    # ---- a source linked after it was registered (0.38.25) ---------------------------------------------------

    @staticmethod
    def _links(rec, wanted, wanted_against, auto_for=(), auto_against=()) -> "tuple[list[str], list[str]]":
        """`(for, against)`: the items a registered source's record lacks among the ones the caller names (`wanted`,
        `wanted_against`) and the ones the search ledger matches (`auto_for`, `auto_against`). What the caller names
        moves an item from one side to the other; the ledger never does."""
        has_for, has_against = set(rec.found_for), set(rec.found_against)
        new_for = (set(wanted) | (set(auto_for) - has_against - set(wanted_against))) - has_for
        new_against = (set(wanted_against) | (set(auto_against) - has_for - set(wanted))) - has_against
        return sorted(new_for), sorted(new_against)

    @staticmethod
    def _link(rec, new_for, new_against) -> None:
        """Write the links of `_links` into a record (in memory), stamping when each item was named for the source
        (`linked_at`), which is what wakes one recorded before then (`_linked_since`)."""
        at = utcnow()
        rec.found_for = sorted((set(rec.found_for) | set(new_for)) - set(new_against))
        rec.found_against = sorted((set(rec.found_against) | set(new_against)) - set(new_for))
        rec.linked_at = {**{i: t for i, t in rec.linked_at.items() if i in rec.found_for},
                         **{i: at for i in new_for}}
        rec.updated_at = at

    def _linked_report(self, rec, new_for, new_against, before: "set | None") -> dict:
        """What a link brings: `found_for` and `found_against`, the items linked now; `to_attack` when the copy is
        usable; and `comes_back`, as a registration reports it."""
        out: dict = {}
        if new_for:
            out["found_for"] = new_for
        if new_against:
            out["found_against"] = new_against
            if self._usable_file(rec.name):
                out["to_attack"] = new_against
        if before is not None:
            try:
                out.update(self._comes_back(rec, self.verify_set().texts.get(rec.name, ""), before, new_for))
            except Exception:  # noqa: BLE001 — the report is advisory; the link is written
                pass
        return out

    def _waiting_now(self) -> "set | None":
        """`_waiting_items`, or None on a ledger or canon hiccup: it costs a report, never a registration."""
        try:
            return self._waiting_items()
        except Exception:  # noqa: BLE001
            return None

    def _add_registered(self, dup, copy, url: str, path: str, for_items, against_items, *, preview: bool) -> dict:
        """`kg_source_add` on a text already registered (0.38.25). The copy, its level, role and marks stay as they
        are. What can still be missing is which items it was found for: the ones the caller names and the ones the
        search ledger matches by URL, DOI or title are linked to the record (`_links`), and an item that waits
        wakes for it (`_linked_since`). With none to link it is refused, as before (`already-registered`).

        Through 0.38.24 it always was, so a source the engine had failed to match to its claim could not be given to
        it: `kg_source_set` had no such field, and the claim's next record listed the copy among the files it had
        been judged against, though no grounder had been shown it (field run of 2026-12-29)."""
        import copy as _copy
        from . import evidence as ev
        wanted, wanted_against, problem = self._named_items(for_items, against_items)
        if problem:
            return problem
        doi = ev.page_doi(copy.meta)
        auto_for, auto_against = self._found_items(url, copy.final_url if url else "", doi, ev.page_titles(copy),
                                                   hashlib.sha256(copy.raw).hexdigest())
        new_for, new_against = self._links(dup, wanted, wanted_against, auto_for, auto_against)
        source = evidence_label(dup, self.evidence_policy().required_level)
        if preview:
            return {"ok": True, "preview": True, "url": url, "path": path, **ev.preview(copy),
                    "registered_as": dup.name, "source": source, "links_for": new_for, "links_against": new_against}
        if not new_for and not new_against:
            return {"ok": False, "error": "already-registered", "name": dup.name}
        before = self._waiting_now()
        rec = _copy.deepcopy(dup)   # the registry in memory changes only when the record is read back
        rec.doi = rec.doi or doi
        self._link(rec, new_for, new_against)
        try:
            ev.write_record(self._evidence_dir(), rec)
        except OSError as e:
            return {"ok": False, "error": self._scrub_error(f"write failed: {e}")}
        return {"ok": True, "linked": True, "name": rec.name, "source": source,
                **self._linked_report(rec, new_for, new_against, before)}

    COMES_BACK_MAX = 30

    def _waiting_items(self) -> "set[tuple[str, str]]":
        """`(kind, id)` of every item the plan leaves waiting for a source now: an unverified edge or unverified
        hypothesized node whose unsupported record still holds (`_item_waits`), as `kg_ground_plan` decides it with
        no focus. Read-only."""
        unsupported = self._unsupported_pins()
        if not unsupported:
            return set()
        nodes = self._canon_baseline()
        current_sig = self._source_signature()
        state = self._usable_state()
        wake = self._wake_context(state, nodes)
        out: "set[tuple[str, str]]" = set()
        for n in nodes.values():
            items = [("edge", e) for e in n.edges if e.epistemic_state == EpistemicState.UNVERIFIED]
            if n.epistemic_state == EpistemicState.UNVERIFIED and n.provenance == Provenance.HYPOTHESIZED:
                items.append(("node", n))
            for kind, item in items:
                if self._item_waits(kind, item, unsupported.get((kind, item.id)), current_sig, state, wake):
                    out.add((kind, item.id))
        return out

    def _comes_back(self, rec, text: str, before: "set[tuple[str, str]]", linked: "list[str] | None" = None) -> dict:
        """What a copy just registered brings back to the next /burgess:kg-ground (0.24.5): `comes_back`, the items
        that waited for a source before it and wait no more, each with `why` (`found_for`: it was found for them;
        `words`: a paragraph of it shares `WAKE_WORDS` of their words and `WAKE_SHARE` of them (0.37.4), listed once
        each; `no-words`: an item with no words to test, which any new usable source wakes; `other` should nothing
        here explain it), at most
        `COMES_BACK_MAX` of them; `comes_back_total`; and `still_waiting`. Through 0.24.4 the report gave
        `found_for` alone, and on the field the agent told the user that an item found for the copy came back
        because it shared words with it.

        `found_for_not_back` (0.38.18): each item of `found_for` that does not come back, with `why`: `judged` (it
        has a verdict, its `state`), `not-waiting` (unverified, and not waiting for a source: nothing held it
        back), `still-waiting` (it waits on, as every waiting item does for a copy the policy does not accept), or
        `no-such-item` (the graph holds no such id any more: merged or deleted). Absent when every one comes
        back. Through 0.38.17 the report left them out without a word: in the field run of 2026-11-30 an item the
        search log matched had been grounded the night before, and the session told the user the engine did not
        say why it was missing.

        `linked` (0.38.25) names the items a copy already registered was just linked to: the report is then about
        them, not about every item its record names."""
        from .groundplan import distinct_words, rank_units, text_forms, text_units
        after = self._waiting_items()
        nodes = self._canon_baseline()
        edges = {e.id: e for n in nodes.values() for e in n.edges}
        forms = [text_forms(text[a:b]) for a, b in text_units(text or "")]
        found = set(rec.found_for or ()) if linked is None else set(linked)
        items = []
        for kind, iid in sorted(before - after, key=lambda ki: (ki[1] not in found, ki[1])):
            if iid in found:
                items.append({"id": iid, "kind": kind, "why": "found_for"})
                continue
            item = nodes.get(iid) if kind == "node" else edges.get(iid)
            words = Projector._claim_words(item, kind, nodes) if item is not None else []
            best = rank_units(forms, words, need=self.WAKE_WORDS, share=self.WAKE_SHARE) if words else []
            if best:
                items.append({"id": iid, "kind": kind, "why": "words", "words": distinct_words(best[0][2])})
            else:
                items.append({"id": iid, "kind": kind, "why": "no-words" if item is not None and not words
                              else "other"})
        out = {"comes_back": items[:self.COMES_BACK_MAX], "comes_back_total": len(items),
               "still_waiting": len(after)}
        listed = {i["id"] for i in items}
        not_back = []
        for iid in sorted(found - listed):
            kind, item = ("edge", edges[iid]) if iid in edges else ("node", nodes.get(iid))
            if item is None:
                not_back.append({"id": iid, "why": "no-such-item"})
            elif (kind, iid) in after:
                not_back.append({"id": iid, "kind": kind, "why": "still-waiting"})
            elif item.epistemic_state != EpistemicState.UNVERIFIED:
                not_back.append({"id": iid, "kind": kind, "why": "judged", "state": item.epistemic_state.value})
            else:
                not_back.append({"id": iid, "kind": kind, "why": "not-waiting"})
        if not_back:
            out["found_for_not_back"] = not_back
        return out

    # ---- finding sources (0.24.0) -----------------------------------------------------------------------

    _search_lock = threading.Lock()   # one engine per session; its scouts log from parallel tool calls
    FIND_LIMIT = 6
    FIND_LIMIT_MAX = 20
    _FIND_EGRESS_KEYS = frozenset({"text", "abstract", "looked_for", "reported_work", "query"})

    def _wake_context(self, state: dict, nodes) -> dict:
        """What `_new_source_wakes` needs for one plan: the usable files by hash with their texts, the items each
        registered source was found for, the canon by id, and a cache of paragraph forms. Since 0.37.1 also what
        tells an edited note's new text from its old (`_edited_note_forms`): the usable hashes now, which files are
        notes, the ledger of sections read (read once, when a note asks for it), and a cache of each note's new
        text by the time it is measured from."""
        vs = self.verify_set()
        records = self.evidence_registry().records.values()
        found_for = {r.name: set(r.found_for) for r in records if r.found_for}
        # when each item was linked to a copy already registered (0.38.25), by file
        linked = {r.name: dict(r.linked_at) for r in records if r.linked_at}
        by_id = nodes if isinstance(nodes, dict) else {n.id: n for n in nodes}
        return {"files": state.get("files") or {}, "texts": vs.texts, "found_for": found_for, "linked": linked,
                "by_id": by_id,
                "cache": {}, "usable": set(state.get("usable") or ()),
                "notes": {n for n in vs.basenames if not vs.is_extra(n)}, "reads": None, "new_text": {},
                "units": {}, "forms": {}}

    # A paragraph must share this many of an item's words to wake it (0.24.4; all of them when it has fewer). Two
    # (the re-examination rule of the time) woke 15 of the field's Spanish pins for an English page found for one:
    # each shared exactly two cognates or generic words with it (agentes/agents, planes/plan, tests, local, token,
    # final…). Since 0.24.5 the re-examination rule asks for as many (`projector.BEARING_WORDS`), and both count
    # words, not spellings.
    WAKE_WORDS = BEARING_WORDS

    # …and at least this share of them, rounded up (0.37.4, `groundplan.share_need`), so it decides only for an item
    # of more than 12 words. Three words alone wake a long item by chance. On 2026-12-07, a 200 KB report added to
    # the field's first test project woke 68 of its 120 waiting ideas, each on three or four common words (agente,
    # deja, tarea, aunque…), 9 to 19 % of an idea's words. No wake by words had ever ended in a grounding. On copies
    # a quarter wakes 4 of the 68, none of the four earlier field wakes by words (all recorded unsupported again,
    # at 14 to 21 % of an idea's words), and 627 of the 636 paragraphs the three-word rule finds for the graph's own
    # concepts. The re-examination flags keep three words alone: their items are short.
    WAKE_SHARE = 0.25

    def _item_waits(self, kind: str, item, record: "dict | None", current_sig: str, state: dict,
                    wake: "dict | None") -> bool:
        """Whether an unverified item's unsupported record still keeps it waiting for a source: the one rule
        `kg_ground_plan`, `kg_source_find` and a registration's report share (`groundplan.waits_for_sources`, with
        the wake test of `_new_source_wakes` and the copies linked to the item since, `_linked_since`)."""
        from .groundplan import item_signature, waits_for_sources
        if not record:
            return False
        return waits_for_sources(record, current_sig, item_signature(kind, item), usable=state.get("usable"),
                                 configured_sig=state.get("configured_sig"), configured=state.get("configured"),
                                 wakes=lambda new: self._new_source_wakes(kind, item, new, wake, record),
                                 linked=bool(self._linked_since(item.id, record, wake)))

    @staticmethod
    def _linked_since(item_id: str, record: "dict | None", ctx: "dict | None") -> "list[str]":
        """The usable registered copies named for an item after it was recorded unsupported (0.38.25,
        `EvidenceRecord.linked_at`), by name. Such a copy may have been usable when the item was judged, but its
        grounder was not shown it as the item's. Both times are stamped to the second; a tie counts as after, which
        costs one more look and never loses one."""
        since = str((record or {}).get("at") or "")
        if not since or not ctx:
            return []
        usable = set(ctx["files"].values())
        return sorted(name for name, items in ctx["linked"].items()
                      if name in usable and items.get(item_id, "") >= since)

    def _new_source_wakes(self, kind: str, item, new_hashes, ctx: dict, record: "dict | None" = None) -> bool:
        """Whether a usable file an item was not judged against wakes it: `_waking_files` names one, or cannot
        name a file at all."""
        files = self._waking_files(kind, item, new_hashes, ctx, record, first=True)
        return files is None or bool(files)

    def _waking_files(self, kind: str, item, new_hashes, ctx: dict, record: "dict | None" = None,
                      first: bool = False) -> "list[str] | None":
        """The usable files an item was not judged against that wake it, by name, or None when the context cannot
        name one of them. ``first`` stops at the first, all a plan needs; a grounder's view (0.38.25,
        `_waited_view`) names them all. The rule is one, so what wakes an item is what its grounder is shown.

        A usable file an item was not judged against wakes it (0.24.0) when `find` looked for it for the item (the
        record's `found_for`), or when a paragraph of it shares at least `WAKE_WORDS` of the item's words (the
        paragraph rule of the 0.22.4 re-examination, `Projector._bearing_files`, with a higher bar since 0.24.4)
        and, since 0.37.4, at least `WAKE_SHARE` of them, in a new file and in an edited note's new text alike.
        A file the context cannot name, or an item with no words to test, wakes it, as every new usable file did
        through 0.23.1. A source in another language than the item does not bear on it by words: a source
        registered by hand for it is reached with a focus, or named for it with `for_items`.

        A note edited since the item was judged (0.37.1) is tested by its new text alone (`_edited_note_forms`):
        the rest was there when its grounder judged it. `_edited_notes` says which notes those are, from ``record``,
        the item's unsupported record. Its time is
        when the item was judged, and its `usable` list the files it was judged against. A note counts as edited
        when its old text is among them: each note new to the record that the ledger of sections read knew when
        the item was judged (`_ledger_knew`, 0.37.5) must have an old hash of its own, one the record lists and no
        usable file has now. When there are not that many, a note may be one added since, or one a looser policy
        made usable, and every new file is tested whole. Through 0.37.0 every edited note was: a two-sentence edit
        of a 59 KB note woke 112 of the field's 120 waiting pins, each by a paragraph it had been judged against,
        where its new text alone wakes 3.

        A note a build read only after the record is one added since, as one the ledger does not know is: it is
        tested whole and stands for no old hash. Through 0.37.4 the ledger's knowledge was read as of the plan,
        so the build of an added note made two notes stand for the edited note's one old hash, and the edited
        note was tested whole as well: on the field, a 200 KB report's build woke 16 waiting pins by paragraphs of
        a note edited the day before, paragraphs they had been judged against, and all 16 were recorded
        unsupported again. The plan before that build woke none of them."""
        from .groundplan import rank_units
        names = [ctx["files"].get(h) for h in new_hashes]
        if not all(names):
            return None
        out = {n for n in names if item.id in ctx["found_for"].get(n, ())}
        if out and first:
            return sorted(out)
        words = Projector._claim_words(item, kind, ctx["by_id"])
        if not words:
            return sorted(names)
        since = str((record or {}).get("at") or "")
        edited = self._edited_notes(names, record, ctx)
        whole: "dict[str, str]" = {}
        for n in names:
            if n not in ctx["texts"]:
                continue
            forms = self._edited_note_forms(n, since, ctx) if n in edited else None
            if forms is None:
                whole[n] = ctx["texts"][n]
            elif rank_units(forms, words, self.WAKE_WORDS, self.WAKE_SHARE):
                out.add(n)
                if first:
                    return [n]
        out.update(Projector._bearing_files(words, whole, ctx["cache"], need=self.WAKE_WORDS, share=self.WAKE_SHARE))
        return sorted(out)

    def _edited_notes(self, names: "list[str]", record: "dict | None", ctx: dict) -> "set[str]":
        """Which of the files new to an unsupported record (`names`) are notes edited since it was made, and not
        files added since: `_waking_files` has the rule (0.37.1, 0.37.5)."""
        since = str((record or {}).get("at") or "")
        recorded = (record or {}).get("usable")
        if not since or not isinstance(recorded, list):
            return set()
        notes = [n for n in names if n in ctx["notes"] and self._ledger_knew(n, since, ctx)]
        return set(notes) if notes and len(notes) <= len(set(recorded) - ctx["usable"]) else set()

    def _ledger_read(self, name: str, ctx: dict) -> "dict | None":
        """`read_units`' entry for a file in the ledger of sections read, read once per plan (0.37.1): None when
        the ledger holds no unit of it."""
        if ctx["reads"] is None:
            ctx["reads"] = self._read_sections()
        read = ctx["reads"].get(name)
        return read if read and read.get("units") else None

    def _ledger_knew(self, name: str, since: str, ctx: dict) -> bool:
        """Whether the ledger of sections read held some of a note's text at ``since``, the time an item was
        recorded unsupported (0.37.5): a unit a baseline took, or one a build read first by then. The measure is
        `read_after`'s, the one `_edited_note_forms` reads a note's new text by, so a note this counts holds old
        text that the measure can tell from its new text. A note every unit of which a build read first after the
        record was not built when the item was judged; `_new_source_wakes` tests it whole."""
        read = self._ledger_read(name, ctx)
        if not read:
            return False
        first = read.get("first") or {}
        return bool(set(first) - read_after(first, None, since))

    def _edited_note_forms(self, name: str, since: str, ctx: dict) -> "list | None":
        """The paragraph forms of the text an edited note gained since ``since`` (0.37.1), the time an item was
        recorded unsupported: `buildplan.unread_units` measured from it (`read_after`), the paragraphs no build has
        read, in sections a build has read, and those a build read first after the record. None when the ledger
        holds no unit of the note, and the note is tested whole.
        - A paragraph that was in the note but unread then counts as new, once: the item's next record is later.
          On the field, a pin recorded before the ledger began was woken that way by a row a build read later.
        - One in a section no build has read yet (a new section) wakes nothing until a build reads it, since a
          build leaves some sections out for good (a reference list). /burgess:kg-build comes before
          /burgess:kg-ground.
        - Text the ledger's baseline took counts as old, whenever it was written: a baseline stands for what a build
          had read."""
        from .groundplan import text_forms
        key = (name, since)
        if key not in ctx["new_text"]:
            read = self._ledger_read(name, ctx)
            rows = self._edited_note_rows(name, since, ctx) if read else None
            if rows is None:
                ctx["new_text"][key] = None
            else:
                forms = ctx["forms"]   # a unit's forms, for every time a note is measured from
                for _s, u in rows:
                    if u not in forms:
                        forms[u] = text_forms(u)
                ctx["new_text"][key] = [forms[u] for _s, u in rows]
        return ctx["new_text"][key]

    def _edited_note_rows(self, name: str, since: str, ctx: dict) -> "list | None":
        """`(section, unit)` for the text an edited note gained since ``since``: what `_edited_note_forms` tests and
        `_waited_view` shows. None when the ledger holds no unit of the note."""
        read = self._ledger_read(name, ctx)
        if not read:
            return None
        if name not in ctx["units"]:
            ctx["units"][name] = file_units(ctx["texts"][name])
        return unread_units(ctx["texts"][name], read, read_after(read["first"], None, since), ctx["units"][name])

    def _source_searches(self) -> "list[dict]":
        """Every record of the source-search ledger (`canon.SOURCE_SEARCHES`), oldest first. Fail-open: a missing
        or unreadable ledger is no record and a bad line is skipped. Never creates the ledger."""
        out: "list[dict]" = []
        try:
            with open(self.canon.root / SOURCE_SEARCHES, encoding="utf-8", errors="replace") as f:
                for line in f:
                    try:
                        rec = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(rec, dict) and isinstance(rec.get("type"), str):
                        out.append(rec)
        except OSError:
            return []
        return out

    def _log_source_search(self, records: "list[dict]") -> "str | None":
        """Append `records` to the search ledger, each stamped `at`. Returns why it could not be written, or None:
        the search itself stands, since the ledger is a log and a lost line only means searching once more."""
        if not records:
            return None
        at = utcnow()
        lines = "".join(json.dumps({"at": at, **r}, ensure_ascii=False) + "\n" for r in records)
        path = self.canon.root / SOURCE_SEARCHES
        try:
            with self._search_lock:
                path.parent.mkdir(parents=True, exist_ok=True)
                with open(path, "a", encoding="utf-8") as f:
                    f.write(lines)
                    f.flush()
        except OSError as e:
            return self._scrub_error(f"not logged: {e}")
        return None

    def _canon_item(self, item_id: str) -> "tuple[str | None, object, dict]":
        """`(kind, item, nodes)` for a node id (or a label that slugs to one) or an edge id, or `(None, None,
        nodes)` when the canon holds neither."""
        nodes = self._canon_baseline()
        iid = (item_id or "").strip()
        if iid:
            for key in (iid, slug(iid)):
                if key in nodes:
                    return "node", nodes[key], nodes
            for n in nodes.values():
                for e in n.edges:
                    if e.id == iid:
                        return "edge", e, nodes
        return None, None, nodes

    @staticmethod
    def _claim_text(kind: str, item, nodes: dict) -> str:
        """What an item claims, as a scout reads it: a node's label and body without its lineage lines and verdict
        paragraphs; an edge's two ends with its relation, and its span."""
        if kind == "node":
            body = "\n".join(line for line in (item.body or "").splitlines()
                             if not line.strip().startswith(("[", "verdict ("))).strip()
            label = item.label or item.id
            if body and body.startswith(label.rstrip(".… ")):
                return body   # a pin's label is its body's first words, cut
            return label + ("\n" + body if body else "")
        src, tgt = nodes.get(slug(item.source)), nodes.get(slug(item.target))
        text = f"{src.label if src else item.source} —{item.relation}→ {tgt.label if tgt else item.target}"
        return text + (f"\nspan: {item.span}" if item.span else "")

    def _query_problem(self, query: str) -> str:
        """Why `query` may not leave the machine, or "": empty, over `QUERY_MAX_CHARS`, or holding what the §1.9
        scrub would redact (a secret, a personal detail, or a ⟦CAT:N⟧ placeholder standing for one)."""
        from .evidence import QUERY_MAX_CHARS
        q = " ".join((query or "").split())
        if len(q) < 2:
            return "write a query of at least two characters"
        if len(q) > QUERY_MAX_CHARS:
            return f"a query is at most {QUERY_MAX_CHARS} characters"
        if placeholders_in(q) or Scrubber(self.sensitivity).scrub(q)[0] != q:
            return ("the query holds what the engine keeps private (a secret, a personal detail or a ⟦…⟧ "
                    "placeholder): search with topic words only")
        return ""

    def kg_source_find(self, focus: str = "", limit=None) -> dict:
        """The items waiting for a source, for `/burgess:kg-sources find` (0.24.0): every item a grounder recorded
        as unsupported (`kg_record_unsupported`) that still waits, because no usable source it was not judged
        against was found for it or bears on it. `focus` keeps the items where every word of it occurs in what the
        item claims (its `text`, below) or in its id (an edge's: its two ends'), singular or plural, accents ignored,
        or, when it is made of full ids, those items and the edges that touch such a node (0.42.3)
        (the word rules of `kg_ground_plan`; through 0.24.0 only the id and the label, and a pin's label is cut at
        80 characters). At most `limit` (default 6, at most 20) are returned, the ones
        never searched first, then the ones searched longest ago. Each comes with what it claims (`text`), its
        content words (`terms`), what its grounder looked for and did not find (`looked_for`), the work it waits for
        when it was recorded as another work's finding (`reported_work`, 0.38.28), and the searches, proposals and
        notes already logged for it (`_earlier_find`). Read-only."""
        from .evidence import QUERY_MAX_CHARS
        from .groundplan import focus_ids, focus_matches, node_terms
        try:
            limit = int(limit) if limit not in (None, "") else self.FIND_LIMIT
        except (TypeError, ValueError):
            return {"ok": False, "error": "limit is a number from 1 to 20"}
        limit = max(1, min(limit, self.FIND_LIMIT_MAX))
        focus = " ".join((focus or "").split())
        unsupported = self._unsupported_pins()
        nodes = self._canon_baseline()
        state = self._usable_state() if unsupported else {}
        current_sig = self._source_signature() if unsupported else ""
        wake = self._wake_context(state, nodes) if unsupported else None
        edges = {e.id: e for n in nodes.values() for e in n.edges}
        named = focus_ids(focus, nodes.values())                # items asked for by their full ids come alone (0.42.3)
        waiting = []
        for (kind, iid), rec in unsupported.items():
            item = nodes.get(iid) if kind == "node" else edges.get(iid)
            if item is None or item.epistemic_state != EpistemicState.UNVERIFIED:
                continue
            if not self._item_waits(kind, item, rec, current_sig, state, wake):
                continue
            # The focus reads what the item claims, not only its id and label (0.24.1): a pin's id names its brief
            # and candidate, and its label is its first 80 characters. In the field, `find compresión 3` found
            # nothing because the one pin about compression has the label "…vigilar la ratio de compresió...".
            ids = item.id if kind == "node" else f"{item.source} {item.target}"
            if named is not None:
                if item.id not in named[0] | named[1] and not (
                        kind == "edge" and {slug(item.source), slug(item.target)} & named[0]):
                    continue
            elif focus and not focus_matches(focus, ids, self._claim_text(kind, item, nodes)):
                continue
            waiting.append((kind, item, rec))
        log = self._source_searches()
        by_item: "dict[str, list[dict]]" = {}
        for r in log:
            if isinstance(r.get("item"), str):
                by_item.setdefault(r["item"], []).append(r)
        last = lambda iid: max((r.get("at", "") for r in by_item.get(iid, ()) if r.get("type") == "search"),  # noqa: E731
                               default="")
        waiting.sort(key=lambda w: (last(w[1].id) != "", last(w[1].id), w[1].id))
        items = []
        for kind, item, rec in waiting[:limit]:
            if kind == "node":
                terms = node_terms(item.label, item.body)
            else:
                terms = Projector._claim_words(item, kind, nodes)
            history = by_item.get(item.id, [])
            items.append({
                "id": item.id, "kind": kind, "text": self._claim_text(kind, item, nodes),
                "terms": [t for t in terms if not t.isdigit()][:16],
                "looked_for": rec.get("note", ""), "reported_work": self._work_waited_for(rec),
                "waiting_since": rec.get("at", ""),
                "searched": [{k: r.get(k) for k in ("at", "backend", "query", "stance", "results")}
                             for r in history if r.get("type") == "search"][-8:],
                **self._earlier_find(history, log)})
        today = utcnow()[:10]
        out = {"ok": True, "focus": focus, "items": items, "waiting_total": len(waiting),
               "never_searched": sum(1 for w in waiting if not last(w[1].id)), "limit": limit,
               "required_level": self.evidence_policy().required_level,
               "openalex_searches_today": sum(1 for r in log if r.get("type") == "search"
                                              and r.get("backend") == "openalex"
                                              and str(r.get("at", "")).startswith(today)),
               "openalex_budget_left_usd": self._budget_left(log),
               "query_max_chars": QUERY_MAX_CHARS}
        if not unsupported:
            out["note"] = ("nothing waits for a source: an item waits once a /burgess:kg-ground grounder judged it "
                           "and recorded that no usable source supports it")
        elif not waiting:
            out["note"] = ("no waiting item matches" if focus else
                           "every recorded item has a new usable source to be judged against: run /burgess:kg-ground")
        return self._scrub_egress(out, self._FIND_EGRESS_KEYS)

    @staticmethod
    def _budget_left(log: "list[dict]") -> "float | None":
        """What OpenAlex said at the last catalogue search was left of the network's free daily budget (0.24.3), or None
        once that budget was renewed, or when the ledger does not say until when the figure holds (0.38.31). Through
        0.38.30 it was the last figure of the UTC day, and OpenAlex does not renew the budget at midnight: in the field
        run of 2026-12-30 the user was told 0.057 USD of a budget renewed since."""
        last = next((r for r in reversed(log) if r.get("type") == "search" and "budget_left_usd" in r), {})
        return last.get("budget_left_usd") if str(last.get("budget_until") or "") > utcnow() else None

    EARLIER_CANDIDATES = 8
    EARLIER_NOTES = 3
    WORK_NAME_CHARS = 200

    @classmethod
    def _work_waited_for(cls, rec: "dict | None") -> str:
        """The work an unsupported record names (`groundplan.reported_work`), or "" (0.38.28). A grounder writes its
        reason after the name in the same note, so what is given is the note's start: the whole of it is the
        item's `looked_for`."""
        from .groundplan import reported_work
        work = reported_work((rec or {}).get("note", ""))
        return work if len(work) <= cls.WORK_NAME_CHARS else work[:cls.WORK_NAME_CHARS].rstrip() + "…"

    def _earlier_find(self, history: "list[dict]", log: "list[dict]") -> dict:
        """What the earlier runs found for an item, from its ledger records (0.38.28): `proposed`, each work once, as
        it was last proposed (`at`), with `registered_as` when it is a source already and `same_title_as` when a source
        has its title and no DOI or address in common (`_source_already`), and `page_refused` (0.38.31), the engine's refusal
        the last time it tried the work's own page (`_own_page_read`); `proposed_total` when more
        were proposed than the `EARLIER_CANDIDATES` shown, the work the item waits for never being one left out; and
        `run_notes`, the last `EARLIER_NOTES` notes the scouts left, where a run says why it proposed nothing.
        Through 0.38.27 the answer held the last six candidates with no date, a work proposed twice counted twice,
        and the notes were never read again: in the field run of 2026-12-30 a second search found the cited works
        of three claims in the log and told the user of none."""
        from .evidence import same_title

        def norm(u) -> str:
            return str(u or "").strip().rstrip("/").lower()

        def same(a: dict, b: dict) -> bool:
            return bool((a.get("doi") and a.get("doi") == b.get("doi"))
                        or (norm(a.get("url")) and norm(a.get("url")) == norm(b.get("url")))
                        or same_title(str(a.get("title") or ""), [str(b.get("title") or "")])
                        or same_title(str(b.get("title") or ""), [str(a.get("title") or "")]))

        works: "list[dict]" = []
        notes: "list[dict]" = []
        for r in history:
            if r.get("type") != "proposed":
                continue
            for c in r.get("candidates") or []:
                if not isinstance(c, dict):
                    continue
                c = {**c, "at": r.get("at", "")}
                known = next((w for w in works if same(w, c)), None)
                if known is not None:   # proposed again: the later reading stands, in the later place
                    works.remove(known)
                    c = {**known, **c}
                works.append(c)
            if str(r.get("note") or "").strip():
                notes.append({"at": r.get("at", ""), "note": r["note"]})
        for w in works:
            w.update(self._source_already(urls=[w.get("url")], doi=w.get("doi"), titles=[w.get("title")]))
            read = self._own_page_read(w.get("url"), w.get("doi"), log)
            if read is not None and not read.get("ok"):
                w["page_refused"] = str(read.get("error") or "")
        named = [w for w in works if w.get("is_reported_work")]
        rest = [w for w in works if not w.get("is_reported_work")]
        room = max(0, self.EARLIER_CANDIDATES - len(named))
        shown = named + (rest[-room:] if room else [])
        out: dict = {"proposed": shown, "run_notes": notes[-self.EARLIER_NOTES:]}
        if len(works) > len(shown):
            out["proposed_total"] = len(works)
        return out

    def _source_already(self, urls=(), doi: str = "", titles=(), raw_sha: str = "") -> dict:
        """What the project's sources already hold of a work a scout met (0.38.30), empty when nothing:

        - `registered_as`, the sources that are the same page: its bytes, its DOI or one of its addresses;
        - `same_title_as`, the others with one of its `titles` (`evidence.same_work_title`), each with what tells whether
          this version adds anything: `level`, `usable`, `published`, `doi` and `chars`, the length of its text. It may
          be the same text, or a preprint of it, or a page with only its abstract, so the engine names it and the
          scout says what the new one adds.

        Through 0.38.29 only a probe looked, by bytes, DOI and address, and a page saved from a browser can have none of
        them: in the field run of 2026-12-30 a scout proposed as new a source the project was built from."""
        from .evidence import address, same_work_title
        places = {address(u) for u in urls if u}
        if doi:
            places.add(f"doi:{doi}")
        titles = [str(t) for t in titles if t]
        page: "list[str]" = []
        titled: "list[dict]" = []
        vs = None
        for name, r in sorted(self.evidence_registry().records.items()):
            own = {address(u) for u in (r.url, r.final_url) if u} | ({f"doi:{r.doi}"} if r.doi else set())
            if (raw_sha and r.sha256_raw == raw_sha) or places & own:
                page.append(name)
            elif r.title and any(same_work_title(t, r.title) for t in titles):
                vs = vs if vs is not None else self.verify_set()
                titled.append({"name": name, "level": r.level, "usable": self._usable_file(name, vs),
                               "published": r.published, "doi": r.doi, "chars": len(vs.texts.get(name) or "")})
        return {**({"registered_as": page} if page else {}), **({"same_title_as": titled} if titled else {})}

    @staticmethod
    def _own_page_read(url, doi, log: "list[dict]") -> "dict | None":
        """The last probe in the ledger `log` of a work's own page: the one at `url`, or at an address that names its
        `doi` (0.38.31); None when nobody tried it. The DOI a page declares does not count: a copy on arXiv declares
        the published article's, and a copy that opens says nothing of the page the user would register."""
        from .evidence import address, url_doi

        def places(*urls) -> "set[str]":
            return {address(u) for u in urls if u} | {f"doi:{d}" for d in map(url_doi, urls) if d}

        own = places(url) | ({f"doi:{doi}"} if doi else set())
        return next((r for r in reversed(log) if r.get("type") == "probe"
                     and own & places(r.get("url"), r.get("final_url"))), None)

    def _catalogued_copies(self, urls, doi: str = "") -> "list[dict]":
        """The open copies the ledger holds of the work at one of `urls` or with `doi` (0.38.30: what a search listed or a
        refused probe asked for, `evidence.open_copies`), the latest first, without the page just read."""
        from .evidence import address, url_doi
        read = {address(u) for u in urls if u}
        places = read | {f"doi:{d}" for d in (doi, *(url_doi(u) for u in urls)) if d}
        for r in reversed(self._source_searches()):
            for w in (r.get("found") or []) if r.get("type") == "search" else [r] if r.get("type") == "probe" else ():
                if not isinstance(w, dict) or not isinstance(w.get("open_copies"), list):
                    continue
                copies = [c for c in w["open_copies"] if isinstance(c, dict) and c.get("url")]
                known = {address(w.get("url"))} | {f"doi:{d}" for d in (w.get("doi"), url_doi(w.get("url"))) if d}
                known |= {address(c.get(k)) for c in copies for k in ("url", "html_url") if c.get(k)}
                if places & known:
                    return [c for c in copies if address(c.get("html_url") or c["url"]) not in read]
        return []

    def kg_source_search(self, query: str, item_id: str = "", stance: str = "for", results=None) -> dict:
        """Search OpenAlex, the open catalogue of scholarly works, for `query` (0.24.0): through the engine, so the
        query is the only thing that leaves (no key, no contact address) and every search is logged for the item
        it was run for (`item_id`, with its `stance`: for | against). Each result carries its title, its first
        authors (0.25.1), DOI, landing page, open-access copies (0.38.30: the ones the catalogue lists, not only the first),
        date, type, venue and venue type, whether it was retracted, its citations, the abstract, and a level hint
        from the catalogue's facts that the user confirms or corrects; and whether the project has it as a source
        already (0.38.30, `_source_already`). A query holding a secret or a personal detail is refused before
        anything is sent. Since 0.24.3 the engine paces its catalogue requests and retries once on a rate limit
        (`evidence._openalex_get`); `budget` is what OpenAlex says is left of the network's free daily budget,
        `search-budget` means it is spent, and `search-rate-limited` that OpenAlex still asked to slow down after a
        pause, with budget left."""
        from . import evidence as ev
        problem = self._query_problem(query)
        if problem:
            return {"ok": False, "error": "query-refused", "detail": problem}
        query = " ".join(query.split())
        stance = (stance or "for").strip().lower()
        if stance not in ("for", "against"):
            return {"ok": False, "error": "stance is for or against"}
        kind, item, _nodes = self._canon_item(item_id) if item_id else (None, None, None)
        if item_id and item is None:
            return {"ok": False, "error": "item-not-found", "item": item_id}
        try:
            n = int(results) if results not in (None, "") else ev.SEARCH_RESULTS
        except (TypeError, ValueError):
            n = ev.SEARCH_RESULTS
        try:
            found, budget = ev.openalex_search(query, n)
        except ev.EvidenceError as e:
            self._log_source_search([{"type": "search", "backend": "openalex", "item": item.id if item else "",
                                      "kind": kind or "", "query": query, "stance": stance, "results": 0,
                                      "error": e.code}])
            out = {"ok": False, "error": e.code, "detail": e.detail, "query": query}
            if e.code == "search-budget":
                out["hint"] = ("the network's free daily budget is spent: search the web for the rest of the run, "
                               "or come back after it is renewed")
            elif e.code == "search-rate-limited":
                out["hint"] = ("OpenAlex asked to slow down even after a pause: the budget is not spent; search this "
                               "stance on the web and go on with the next search")
            return out
        record = {"type": "search", "backend": "openalex", "item": item.id if item else "", "kind": kind or "",
                  "query": query, "stance": stance, "results": len(found),
                  "found": [{"title": w["title"][:200], "doi": w["doi"], "url": w["url"],
                             **({"open_copies": w["open_copies"]} if w.get("open_copies") else {})} for w in found]}
        for w in found:
            w.update(self._source_already(urls=[w["url"], w["oa_url"]], doi=w["doi"], titles=[w["title"]]))
        if "remaining_usd" in budget:
            record["budget_left_usd"] = budget["remaining_usd"]
            if "reset_s" in budget:   # when OpenAlex renews it, and this figure stops holding (0.38.31)
                from datetime import datetime, timedelta, timezone
                until = datetime.now(timezone.utc) + timedelta(seconds=min(max(budget["reset_s"], 0), 7 * 86400))
                record["budget_until"] = until.isoformat(timespec="seconds")
        logged = self._log_source_search([record])
        out = {"ok": True, "backend": "openalex", "query": query, "stance": stance, "results": found,
               "count": len(found)}
        if budget:
            out["budget"] = budget
        if logged:
            out["log_problem"] = logged
        return self._scrub_egress(out, self._FIND_EGRESS_KEYS)

    _PROBE_BLOCKED_HINT = ("the site sent the engine a bot check: the user can open the page in a browser, save it as an "
                           ".html file and add that file")

    def kg_source_probe(self, url: str, item_id: str = "", terms: str = "") -> dict:
        """Read a candidate page for an item, writing nothing to the evidence (0.24.0): the ENGINE fetches it (never
        WebFetch, whose answer is a model's paraphrase), refuses a site's bot check (`fetch-blocked`), and returns
        its title, the authors it names (0.25.1), the date and DOI it declares, its journal, the level hint its metadata
        gives, and the paragraphs that share the most of `terms` (the scout's search words, in the page's language)
        and of the item's own words, cut from the page as the engine would copy it, then up to three more
        (`other_passages`, 0.38.28) for the words the page holds and none of those shows. `words_not_shown` names
        any still left. `registered_as` names a registered copy of the same page and `same_title_as` the sources
        with its title (0.38.30, `_source_already`). `open_copies` (0.38.30, `_catalogued_copies`) are the work's
        other open copies the catalogue listed, given with a refusal too: that is when they are needed. The read is
        logged for the item, so registering the page later wakes it."""
        from . import evidence as ev
        from .groundplan import node_terms
        url = (url or "").strip()
        kind, item, nodes = self._canon_item(item_id) if item_id else (None, None, {})
        if item_id and item is None:
            return {"ok": False, "error": "item-not-found", "item": item_id}
        record = {"type": "probe", "item": item.id if item else "", "kind": kind or "", "url": url}
        try:
            got = ev.fetch(url)
            copy = ev.copy_from_bytes(got.data, got.content_type, got.charset, final_url=got.final_url)
        except ev.EvidenceError as e:
            out = {"ok": False, "error": e.code, "detail": e.detail, "url": url}
            if e.code == "pdf-not-supported":
                out["hint"] = "look for the article's HTML page (its DOI's landing page or an open-access copy)"
            elif e.code == "fetch-blocked":   # a bot check with no text to make a copy of (0.38.26)
                record["final_url"], out["hint"] = got.final_url, self._PROBE_BLOCKED_HINT
            return self._refused_probe(out, {**record, "ok": False, "error": e.code})
        blocked = ev.blocked_page(copy)
        doi = ev.page_doi(copy.meta)
        if blocked:
            return self._refused_probe({"ok": False, "error": "fetch-blocked", "detail": blocked, "url": url,
                                        "hint": self._PROBE_BLOCKED_HINT},
                                       {**record, "final_url": copy.final_url, "ok": False, "error": "fetch-blocked"})
        words = node_terms(terms or "", "")
        if item is not None:
            own = node_terms(item.label, item.body) if kind == "node" else Projector._claim_words(item, kind, nodes)
            words += [w for w in own if w not in words and not w.isdigit()]
        passages = ev.best_passages(copy.text, words)
        others = ev.other_passages(copy.text, words, passages)
        venue = copy.meta.get("citation_journal_title") or copy.meta.get("citation_conference_title") or ""
        hint, why = (1, f"declares a journal or conference ({venue}): level 1 when it is peer-reviewed") if venue \
            else (None, "the page's metadata names no journal or conference")
        already = self._source_already(urls=[url, copy.final_url], doi=doi, titles=ev.page_titles(copy),
                                       raw_sha=hashlib.sha256(copy.raw).hexdigest())
        copies = self._catalogued_copies([url, copy.final_url], doi)
        logged = self._log_source_search([{**record, "final_url": copy.final_url, "doi": doi,
                                           "title": copy.title[:200], "ok": True, "passages": len(passages)}])
        out = {"ok": True, "url": url, "final_url": copy.final_url, "title": copy.title, **ev.page_authors(copy),
               "doi": doi, "published": ev.page_published(copy.meta), "venue": venue,
               "publisher": copy.meta.get("citation_publisher", ""), "site": copy.meta.get("og:site_name", ""),
               "chars": len(copy.text), "extractor": copy.extractor, "level_hint": hint, "level_hint_reason": why,
               "passages": passages, "terms": words}
        if others:
            out["other_passages"] = others
        left_out = ev.words_not_shown(copy.text, words, passages + others)
        if left_out:
            out["words_not_shown"] = left_out
        out.update(already)
        if copies:
            out["open_copies"] = copies
        if logged:
            out["log_problem"] = logged
        return self._scrub_egress(out, self._FIND_EGRESS_KEYS)

    def _refused_probe(self, refusal: dict, record: dict) -> dict:
        """A probe's refusal, logged, with the work's other open copies (0.38.30). They come from the ledger, or from the
        catalogue when it lists none and the address names the work's DOI: a scout may try a page before any search has
        met the work (the first live run did), and the record of one work costs nothing (`evidence.openalex_copies`).
        `open_copies` is empty when the catalogue lists none, and absent when the engine cannot tell."""
        from . import evidence as ev
        urls = [u for u in (record["url"], record.get("final_url")) if u]
        copies: "list[dict] | None" = self._catalogued_copies(urls) or None
        doi = next((d for d in map(ev.url_doi, urls) if d), "")
        if copies is None and doi and not self._query_problem(doi):
            read = {ev.address(u) for u in urls}
            try:
                copies = [c for c in ev.openalex_copies(doi) if ev.address(c.get("html_url") or c["url"]) not in read]
            except ev.EvidenceError:   # no such work, or a catalogue that does not answer: the refusal stands as it is
                copies = None
        self._log_source_search([{**record, **({"open_copies": copies} if copies else {})}])
        if copies is None:
            return refusal
        hint = "the work has other open copies: read those in `open_copies` before you call it unreadable" if copies else ""
        hints = "; ".join(h for h in (hint, refusal.get("hint")) if h)
        return {**refusal, "open_copies": copies, **({"hint": hints} if hints else {})}

    def kg_source_record_search(self, item_id: str, searches=None, proposed=None, note: str = "") -> dict:
        """Log what a scout did for an item that the engine did not see (0.24.0): its web searches (`searches`:
        `[{query, stance, results}]`, `results` the number of hits it looked at, 0 for an empty search) and the
        candidates it proposes (`proposed`: `[{url, title, doi, level, stance, is_reported_work}]`), with a `note`.
        Empty searches are logged too: what was searched and found nothing is part of the record. Since 0.24.2 the
        answer names the required searches still `missing` for the item (`_missing_searches`), so a scout that
        skipped one learns it before it reports. Since 0.38.28 it names in `check_stance` the candidates logged as
        `supports` for an item that waits for another work (`reported_work`) without being marked as that work
        (`is_reported_work`): another study with a similar result does not state what that work found, and in the
        field run of 2026-12-30 two such were recommended to the user. The engine cannot tell whose finding a claim
        is, so it asks and changes nothing. Since 0.38.30 it names in `check_registered` the candidates that are a
        source already, or have a source's title (`_source_already`), and since 0.38.31 in `check_page` those whose own
        page nobody tried (`_own_page_read`): in the field run of 2026-12-30 a scout read an article's copy and called
        the article readable, and the site refuses the engine its page. Writes only the ledger."""
        kind, item, _nodes = self._canon_item(item_id)
        if item is None:
            return {"ok": False, "error": "item-not-found", "item": item_id}

        def as_list(value):
            if isinstance(value, str):
                try:
                    value = json.loads(value) if value.strip() else []
                except ValueError:
                    return None
            return value if isinstance(value, list) else None

        searches, proposed = as_list(searches or []), as_list(proposed or [])
        if searches is None or proposed is None:
            return {"ok": False, "error": "searches and proposed are lists of objects"}
        records = []
        for s_ in searches:
            if not isinstance(s_, dict):
                return {"ok": False, "error": "each search is {query, stance, results}"}
            query = " ".join(str(s_.get("query") or "").split())
            stance = str(s_.get("stance") or "for").lower()
            if not query or stance not in ("for", "against"):
                return {"ok": False, "error": "each search names its query and a stance of for or against"}
            try:
                hits = max(0, int(s_.get("results") or 0))
            except (TypeError, ValueError):
                hits = 0
            records.append({"type": "search", "backend": "web", "item": item.id, "kind": kind,
                            "query": query[:300], "stance": stance, "results": hits})
        keep = []
        for c in proposed:
            if not isinstance(c, dict) or not str(c.get("url") or c.get("doi") or "").strip():
                return {"ok": False, "error": "each proposed candidate names its url (or doi)"}
            from .evidence import bare_doi
            cand = {"url": str(c.get("url") or "")[:500], "title": str(c.get("title") or "")[:200],
                    "doi": bare_doi(c.get("doi") or c.get("url") or ""),
                    "level": c.get("level") if c.get("level") in (1, 2, 3, 4, 5) else None,
                    "stance": str(c.get("stance") or "")[:20]}
            if isinstance(c.get("is_reported_work"), bool):
                cand["is_reported_work"] = c["is_reported_work"]
            keep.append(cand)
        if keep or note:
            records.append({"type": "proposed", "item": item.id, "kind": kind, "candidates": keep,
                            "note": " ".join((note or "").split())[:1000]})
        problem = self._log_source_search(records)
        if problem:
            return {"ok": False, "error": problem, "item": item.id}
        out = {"ok": True, "item": item.id, "searches": len(searches), "proposed": len(keep),
               "missing": self._missing_searches(item.id)}
        hints = []
        if out["missing"]:
            hints.append("run the missing searches for this item, then record them (searches only: the proposals "
                         "are logged already)")
        work = self._work_waited_for(self._unsupported_pins().get((kind, item.id)))
        near = [c["title"] or c["url"] or c["doi"] for c in keep
                if c["stance"].strip().lower() == "supports" and not c.get("is_reported_work")] if work else []
        if near:
            out["reported_work"], out["check_stance"] = work, near
            hints.append("this item waits for `reported_work`. A candidate that is not that work supports the claim "
                         "only when its passage states the claim itself, as its own finding: a similar result of "
                         "another study, or a report of that work, is `related`. Correct the stance in what you "
                         "return and record the corrected candidates again (the last stance stands), with "
                         "`is_reported_work: true` on the work itself")
        ours, untried = [], []
        log = self._source_searches() if keep else []
        for c in keep:
            name = c["title"] or c["url"] or c["doi"]
            already = self._source_already(urls=[c["url"]], doi=c["doi"], titles=[c["title"]])
            if already:
                ours.append({"title": name, **already})
            elif self._own_page_read(c["url"], c["doi"], log) is None:
                untried.append(name)
        if ours:
            out["check_registered"] = ours
            hints.append("the project has the works in `check_registered` as sources already. Leave out of what you "
                         "return one with `registered_as`, and one with `same_title_as` unless its version has what that "
                         "source lacks (a level the project accepts, or the text where the source is much shorter): "
                         "then name the source in `already_source` and say in `note` what this version adds")
        if untried:
            out["check_page"] = untried
            hints.append("nobody tried the own page of the works in `check_page`, and a copy that opens does not show "
                         "that the page does: probe each one's `url` for this item, and return it with `readable: "
                         "false` when the engine refuses it (the candidate is logged already)")
        if hints:
            out["hint"] = "; ".join(hints)
        return self._scrub_egress(out, self._FIND_EGRESS_KEYS)

    # The three searches a scout owes every item (0.24.2): the catalogue for and against, and the web for. On the
    # field run of 2026-11-23 two scouts with three items each ran no `against` search for any of the six and the
    # web search for two, where the scout given one item had run all three.
    REQUIRED_SEARCHES = (("openalex", "for"), ("openalex", "against"), ("web", "for"))
    FIND_RUN_WINDOW_S = 2 * 3600

    def _missing_searches(self, item_id: str) -> "list[str]":
        """The required searches (`REQUIRED_SEARCHES`) the ledger holds for no item `item_id` in the last
        `FIND_RUN_WINDOW_S` seconds, as `"<backend> <stance>"`. A logged search counts whatever it found. A catalogue
        search that failed (0.24.3) is owed to the web with the same stance, so an item whose catalogue search
        against was refused still gets a search against; through 0.24.2 the failed search counted as tried. When
        OpenAlex refused for want of budget in that window, both catalogue searches are owed to the web."""
        from datetime import datetime, timedelta, timezone
        since = (datetime.now(timezone.utc) - timedelta(seconds=self.FIND_RUN_WINDOW_S)).isoformat(timespec="seconds")
        recent = [r for r in self._source_searches()
                  if r.get("type") == "search" and str(r.get("at", "")) >= since]
        mine = [r for r in recent if r.get("item") == item_id]
        done = {(r.get("backend"), r.get("stance")) for r in mine if not r.get("error")}
        failed = {(r.get("backend"), r.get("stance")) for r in mine if r.get("error")}
        spent = any(r.get("backend") == "openalex" and r.get("error") == "search-budget" for r in recent)
        out: "list[str]" = []
        for backend, stance in self.REQUIRED_SEARCHES:
            if backend == "openalex" and (backend, stance) not in done and (spent or (backend, stance) in failed):
                backend = "web"   # the catalogue could not be searched for this stance: the web owes it
            need = f"{backend} {stance}"
            if (backend, stance) not in done and need not in out:
                out.append(need)
        return out

    def _found_for(self, url: str, final_url: str, doi: str, title: str, raw_sha: str) -> "list[str]":
        """The items the search ledger says a page was looked at or proposed for, any stance (0.24.0)."""
        found, against = self._found_items(url, final_url, doi, title, raw_sha)
        return sorted(set(found) | set(against))

    def _found_items(self, url: str, final_url: str, doi: str, title: "str | list[str]",
                     raw_sha: str) -> "tuple[list[str], list[str]]":
        """`(found for, found against)`: the items the search ledger says a page was looked at or proposed for
        (0.24.0), by a probe or a proposal with its URL, final URL or DOI, a search result with its URL or DOI, or a
        proposal with its title: one of the titles the page gives itself (`evidence.page_titles`), as
        `evidence.same_title` compares them (0.38.25; letter for letter through 0.38.24). What a page saved from a
        browser keeps of its address is its DOI and title, so those are matched too. Split by the stance of the
        proposals that match (0.25.0): an item whose matching proposals
        all say `refutes` was found AGAINST, and is attacked rather than woken; any other match (a proposal of
        another stance, or only a probe or a search result) was found for it."""
        from .evidence import same_title

        def norm(u: str) -> str:
            return (u or "").strip().rstrip("/").lower()

        urls = {norm(u) for u in (url, final_url) if u}
        titles = [title] if isinstance(title, str) else list(title)
        matched: "set[str]" = set()
        stances: "dict[str, set[str]]" = {}
        for r in self._source_searches():
            iid = r.get("item")
            if not isinstance(iid, str) or not iid:
                continue
            kind = r.get("type")
            if kind == "probe" and r.get("ok"):
                if norm(r.get("url", "")) in urls or norm(r.get("final_url", "")) in urls or (doi and r.get("doi") == doi):
                    matched.add(iid)
            elif kind in ("proposed", "search"):
                for c in (r.get("candidates") if kind == "proposed" else r.get("found")) or []:
                    if not isinstance(c, dict):
                        continue
                    if (doi and c.get("doi") == doi) or (norm(c.get("url", "")) in urls) or \
                            (kind == "proposed" and same_title(str(c.get("title") or ""), titles)):
                        matched.add(iid)
                        if kind == "proposed":
                            stances.setdefault(iid, set()).add(str(c.get("stance") or "").strip().lower())
        against = {i for i, st in stances.items() if st and st <= {"refutes"}}
        return sorted(matched - against), sorted(against)

    def kg_source_set(self, name: str, level=None, role: "str | None" = None, marks=None,
                      published: "str | None" = None, derives_from: "str | None" = None,
                      title: "str | None" = None, note: "str | None" = None, build=None, for_items="",
                      against_items="") -> dict:
        """Change the record of a registered source (0.21.0): `level`, `role`, `marks` (the whole set: "" clears
        them), `published` ("" clears it), `derives_from` ("" clears it), `title`, `note`. `for_items` and
        `against_items` (0.38.25, ids of the graph's items) add the ones named to the items it was found for or
        against, as `kg_source_add` records them: an item that waits for a source comes back for it, and the answer
        reports what comes back. A parameter left out
        is unchanged. The copy itself is never rewritten. A level set here is recorded as the agent's. A change
        bears on verdicts given from now on (a source marked retracted supports nothing any more); verdicts
        already given keep their state, and kg_source_list counts those resting on an unusable source.

        `name` may also be a configured file, one of the user's notes (0.22.0): its `level`, `role`, `marks`
        and `note` are kept in the project's policy (`policy.json`); a note with no record of its own stands
        at the policy's `notes_level`. `build` (true/false) applies to a registered source: whether it is
        extracted into the graph."""
        import copy as _copy
        from . import evidence as ev

        reg = self.evidence_registry()
        key = SourceSet._key((name or "").strip())
        rec = reg.get(key)
        vs = self.verify_set()
        if rec is None and key and vs.has_file(key) and not vs.is_extra(key):
            return self._note_set(key, level=level, role=role, marks=marks, note=note,
                                  others={"published": published, "derives_from": derives_from, "title": title,
                                          "build": build, "for_items": for_items, "against_items": against_items})
        if rec is None:
            return {"ok": False, "error": "source-not-found", "name": name, "registered": sorted(reg.records),
                    "notes": [n for n in vs.basenames if not vs.is_extra(n)]}
        # Changed on a copy: a refused field or a failed write must leave the registry in memory as it is on disk
        # (through 0.38.24 a level given beside a role that was refused stayed in force for the session).
        rec = _copy.deepcopy(rec)
        wanted, wanted_against, problem = self._named_items(for_items, against_items)
        if problem:
            return problem
        new_for, new_against = self._links(rec, wanted, wanted_against)
        waiting_before = self._waiting_now() if new_for or new_against else None
        changed = []
        try:
            if level is not None and str(level).strip() != "":
                lvl = ev.parse_level(level)
                if lvl != rec.level:
                    rec.level, rec.level_by = lvl, "agent"
                    changed.append("level")
            if role is not None and role.strip():
                rl = ev.parse_role(role)
                if rl != rec.role:
                    rec.role = rl
                    changed.append("role")
            if marks is not None:
                mk = ev.parse_marks(marks)
                if mk != rec.marks:
                    rec.marks = mk
                    changed.append("marks")
            if published is not None:
                pub = ev.parse_published(published)
                if pub != rec.published:
                    rec.published, rec.published_from = pub, ("caller" if pub else "")
                    changed.append("published")
        except ev.EvidenceError as e:
            return {"ok": False, "error": e.code, "detail": e.detail}
        if derives_from is not None:
            df = derives_from.strip()
            if df and (df == rec.name or reg.get(df) is None):
                return {"ok": False, "error": "derives-from-unknown", "derives_from": df,
                        "registered": sorted(n for n in reg.records if n != rec.name)}
            if df != rec.derives_from:
                rec.derives_from = df
                changed.append("derives_from")
        for field_name, value in (("title", title), ("note", note)):
            if value is not None and value.strip() != getattr(rec, field_name):
                setattr(rec, field_name, value.strip())
                changed.append(field_name)
        if build is not None and str(build).strip() != "":
            try:
                bld = ev.parse_bool(build, "bad-build")
            except ev.EvidenceError as e:
                return {"ok": False, "error": e.code, "detail": e.detail}
            if bld != rec.build:
                rec.build = bld
                changed.append("build")
        if new_for or new_against:
            self._link(rec, new_for, new_against)
            changed += [k for k, v in (("found_for", new_for), ("found_against", new_against)) if v]
        required = self.evidence_policy().required_level
        if not changed:
            return {"ok": True, "name": rec.name, "changed": [], "source": evidence_label(rec, required)}
        rec.updated_at = utcnow()
        try:
            ev.write_record(self._evidence_dir(), rec)
        except OSError as e:
            return {"ok": False, "error": self._scrub_error(f"write failed: {e}")}
        out = {"ok": True, "name": rec.name, "changed": changed, "source": evidence_label(rec, required)}
        if "build" in changed:
            out["hint"] = ("run /burgess:kg-build to extract it" if rec.build else
                           "its claims already in the graph stay; it is no longer planned for extraction")
        if new_for or new_against:
            out.update(self._linked_report(rec, new_for, new_against, waiting_before))
        return out

    def _note_set(self, name: str, *, level, role, marks, note, others: dict) -> dict:
        """`kg_source_set` on a configured file (0.22.0): the record lives in the project's policy."""
        import copy as _copy
        from . import evidence as ev

        given = [k for k, v in others.items() if v is not None and str(v).strip() != ""]
        if given:
            return {"ok": False, "error": "not-for-notes", "fields": given,
                    "hint": "a configured file takes level, role, marks and note; it is your own text"}
        pol = _copy.deepcopy(self.evidence_policy())
        before = dict(pol.notes.get(name) or {})
        entry = {"level": before.get("level", pol.notes_level), "role": before.get("role", ""),
                 "marks": list(before.get("marks", [])), "note": before.get("note", ""),
                 "updated_at": before.get("updated_at", "")}
        changed = []
        try:
            if level is not None and str(level).strip() != "":
                lvl = ev.parse_level(level)
                if lvl != entry["level"] or not before:
                    entry["level"] = lvl
                    changed.append("level")
            if role is not None and role.strip():
                rl = ev.parse_role(role)
                if rl != entry["role"]:
                    entry["role"] = rl
                    changed.append("role")
            if marks is not None:
                mk = ev.parse_marks(marks)
                if mk != entry["marks"]:
                    entry["marks"] = mk
                    changed.append("marks")
        except ev.EvidenceError as e:
            return {"ok": False, "error": e.code, "detail": e.detail}
        if note is not None and note.strip() != entry["note"]:
            entry["note"] = note.strip()
            changed.append("note")
        if changed:
            entry["updated_at"] = utcnow()
            pol.notes[name] = entry
            try:
                ev.write_policy(self._evidence_dir(), pol)
            except OSError as e:
                return {"ok": False, "error": self._scrub_error(f"write failed: {e}")}
        return {"ok": True, "name": name, "changed": changed, "source": note_label(pol, name)}

    def kg_source_policy(self, required_level=None, notes_level=None, build_from_notes=None,
                         notes_path=None) -> dict:
        """Read or change the project's evidence policy (0.22.0, `evidence.Policy`, `policy.json` in the
        evidence directory). With no argument it only reads.

        `required_level` (1-4) is the worst level that may still support or refute: 4, the default, accepts
        everything but unfiltered sources; 1 accepts only peer-reviewed ones, so the notes (level 4 unless set)
        only propose claims and a claim is verified on a reviewed source's passage. `notes_level` (1-5) is the
        level of a configured file with no record of its own. `build_from_notes` (true/false) says whether the
        configured sources are extracted; false, with registered sources added with `build`, builds a graph
        from those sources alone. A change bears on verdicts from now on. A looser policy offers again the items
        waiting for sources when it makes usable a file they were not judged against; a stricter one leaves them
        waiting (0.22.1). Verdicts already given keep their state, and `on_unusable_total` counts the grounded
        claims that no longer rest on a usable source.

        `notes_path` (0.23.0) names this project's own notes: a folder, file or glob inside the project, `none`
        for no notes, or `default` for the plugin's `source_path` (the same for every project: Claude Code keeps
        plugin options per user). A path outside the project, or one of the engine's folders, is refused."""
        import copy as _copy
        from . import evidence as ev

        pol = _copy.deepcopy(self.evidence_policy())
        changed = []
        try:
            if required_level is not None and str(required_level).strip() != "":
                v = ev.parse_required_level(required_level)
                if v != pol.required_level:
                    pol.required_level = v
                    changed.append("required_level")
            if notes_level is not None and str(notes_level).strip() != "":
                v = ev.parse_level(notes_level)
                if v != pol.notes_level:
                    pol.notes_level = v
                    changed.append("notes_level")
            if build_from_notes is not None and str(build_from_notes).strip() != "":
                v = ev.parse_bool(build_from_notes, "bad-build-from-notes")
                if v != pol.build_from_notes:
                    pol.build_from_notes = v
                    changed.append("build_from_notes")
            if notes_path is not None and str(notes_path).strip() != "":
                v = ev.parse_notes_path(notes_path, self.project_dir)
                if v != pol.notes_path:
                    pol.notes_path = v
                    changed.append("notes_path")
        except ev.EvidenceError as e:
            return {"ok": False, "error": e.code, "detail": e.detail}
        if changed:
            try:
                ev.write_policy(self._evidence_dir(), pol)
            except OSError as e:
                return {"ok": False, "error": self._scrub_error(f"write failed: {e}")}
        report = self._support_report()
        out = {"ok": True, "changed": changed,
               "policy": {"required_level": pol.required_level, "notes_level": pol.notes_level,
                          "build_from_notes": pol.build_from_notes, **self._notes_where()},
               "notes": self._notes_listing(), "on_unusable_total": report["on_unusable_total"],
               "problems": list(self._sources._evidence()[3])}
        return {**out, **self._usable_summary(pol)}

    def _notes_where(self) -> dict:
        """`notes_path` as the policy stores it ("" for the plugin's source_path), `notes_from` (`project`, `none`
        or `global`) and `notes_folder`, the path the notes are read from now, or None (0.23.0)."""
        where = self.notes_path
        return {"notes_path": self.evidence_policy().notes_path, "notes_from": self._sources.notes_origin(),
                "notes_folder": str(where) if where else None}

    def _usable_summary(self, pol: "Policy | None" = None) -> dict:
        """`usable_sources`, how many files may support or refute under the policy, and, when none may, a
        `warning` saying what that means and how to change it (0.22.1)."""
        pol = pol if pol is not None else self.evidence_policy()
        n = len(self._usable_files())
        out = {"usable_sources": n}
        if n == 0:
            out["warning"] = (f"no source is usable under this policy (it requires level {pol.required_level} or "
                              "better): nothing can be grounded or refuted until a source at that level is "
                              "registered or the required level is lowered, and /burgess:kg-ground leaves the "
                              "items that need support out of its queue until then")
        return out

    def _notes_listing(self) -> "list[dict]":
        """The configured files, each with its label under the policy, whether the user set its level, its
        size, and whether a build extracts it (`built`: not that the graph already holds it; 0.22.0)."""
        vs, pol = self.verify_set(), self.evidence_policy()
        return [{"name": n, **note_label(pol, n), "recorded": pol.note(n)["recorded"], "chars": len(vs.for_file(n)),
                 "built": n in vs.content_names}
                for n in vs.basenames if not vs.is_extra(n)]

    def kg_source_list(self) -> dict:
        """The sources and what the grounded claims rest on (0.21.0; the notes and the policy since 0.22.0).

        `sources` are the registered external sources with their records; `notes` the configured files with
        their level (the policy's `notes_level` unless set per file), whether they are usable under the policy
        and whether a build extracts them (`built`); `policy` the project's evidence policy. `problems` and
        `unregistered` name what the registry leaves out and why.

        `support` counts grounded edges and nodes by where their best support lies: `own` (the notes) and
        `external`, each by level, `unchecked_citation` (a support_note promotion: provenance `inferred`, which
        the engine cannot check), and `unlocated` (a span no file holds now: R3 flags those). `on_unusable` lists
        the claims whose best support is no longer usable under the policy (a source since marked retracted, or
        below a required level raised since), and `external_items` / `unchecked_items` name the claims behind
        those counts (at most 50 each). Read-only."""
        reg, pol = self.evidence_registry(), self.evidence_policy()
        vs = self.verify_set()
        sources = []
        for rec in reg.records.values():
            sources.append({"name": rec.name, **evidence_label(rec, pol.required_level),
                            "retrieved_at": rec.retrieved_at, "published_from": rec.published_from,
                            "level_by": rec.level_by, "note": rec.note, "origin": rec.origin,
                            "build": rec.build, "chars": len(vs.for_file(rec.name))})
            if rec.authors:
                sources[-1].update(authors=list(rec.authors), authors_total=rec.authors_total)
        by_level = Counter(str(rec.level) for rec in reg.records.values())
        return {"ok": True, "directory": str(self._evidence_dir()), "sources": sources,
                "by_level": dict(sorted(by_level.items())),
                "usable": sum(1 for rec in reg.records.values() if not unusable_reason(rec, pol.required_level)),
                "notes": self._notes_listing(),
                "policy": {"required_level": pol.required_level, "notes_level": pol.notes_level,
                           "build_from_notes": pol.build_from_notes, **self._notes_where()},
                "problems": list(reg.problems) + list(self._sources._evidence()[3]),
                "unregistered": list(reg.unregistered), "support": self._support_report(),
                **self._usable_summary(pol)}

    def _support_report(self) -> dict:
        """`kg_source_list`'s `support`: where each grounded claim's best support lies, and whether it is usable
        under the policy now."""
        cap = 50
        vs = self.verify_set()
        pol = self.evidence_policy()

        def bucket() -> dict:
            return {"own": {}, "external": {}, "unchecked_citation": 0, "unlocated": 0}

        counts = {"edges": bucket(), "nodes": bucket()}
        external_items, unchecked_items, on_unusable = [], [], []

        def tally(kind: str, item_id: str, side: "dict | None", inferred: bool) -> None:
            b = counts["edges" if kind == "edge" else "nodes"]
            if side is None or side.get("class") not in ("own", "external"):
                if inferred:
                    b["unchecked_citation"] += 1
                    if len(unchecked_items) < cap:
                        unchecked_items.append({"id": item_id, "kind": kind})
                else:
                    b["unlocated"] += 1
                return
            level = str(side.get("level", "?"))
            b[side["class"]][level] = b[side["class"]].get(level, 0) + 1
            if side["class"] == "external" and len(external_items) < cap:
                external_items.append({"id": item_id, "kind": kind, "source": side.get("file", ""), "level": level})
            if not side.get("usable"):
                on_unusable.append({"id": item_id, "kind": kind, "source": side.get("file", ""),
                                    "unusable": side.get("unusable", "")})

        for n in self._canon_baseline().values():
            if n.epistemic_state == EpistemicState.GROUNDED:
                held = self._node_support_file(n, vs)
                if held:
                    side = self._source_side(held, vs)
                elif n.provenance not in (Provenance.HYPOTHESIZED, Provenance.INFERRED):
                    side = note_label(pol, "")   # extracted from the configured sources, at their default level
                else:
                    side = None
                tally("node", n.id, side, n.provenance == Provenance.INFERRED)
            for e in n.edges:
                if e.epistemic_state != EpistemicState.GROUNDED:
                    continue
                held = self._edge_support(e, vs)
                tally("edge", e.id, self._source_side(held, vs) if held else None,
                      e.provenance == Provenance.INFERRED and not (e.span and e.span.strip()))
        for b in counts.values():
            b["own"] = dict(sorted(b["own"].items()))
            b["external"] = dict(sorted(b["external"].items()))
        return {**counts, "external_items": external_items, "unchecked_items": unchecked_items,
                "on_unusable": on_unusable[:cap], "on_unusable_total": len(on_unusable)}

    def kg_ground_item(self, target_id: str, kind: str = "edge", terms: str = "", known_nodes: bool = False) -> dict:
        """Everything a grounder judges ONE queued item by (0.7.0), so it never reads a file.

        `known_nodes` (0.35.2, an edge): also `known_nodes` and `known_nodes_more`, the canon's nodes that the section
        holding the edge's span names (`_lead_nodes`), for a grounder about to give a lead: it names the node the graph
        already has for the concept the span states, and a new id only when none of them does. Asking is recorded,
        and `kg_ground` refuses a lead to a node the canon does not hold until it was (`nodes-not-asked`).

        Across languages (0.24.6, `_with_search_views`): an item a registered source was found for also gets
        `search_context`, that source's sections ranked by the words the scout searched for the item with. Words
        chosen before anyone judged, by someone else. `terms` (at most `GROUND_TERMS_MAX` words, in the language
        of the sources) is the grounder's own request: `requested_context`, the usable sections that share the
        most of them. One request per item against the sources as they are, recorded; a second gets the first
        one's words and sections back. That answer holds the item and those sections, none of the other views (0.38.29,
        `not_repeated`). A grounded verdict given after such a request is held for a second grounder
        (`kg_ground`'s `needs_confirmation`), and an item with a held verdict gets `confirm`, the held passage
        with its context, and refuses `terms`.

        For an edge: the edge itself (its span among the fields), `span_in_source`, which says whether the
        span still verifies against its file now (the engine's own check, so a stale span shows as false),
        its two endpoint nodes, and `context`, the excerpt of the source section that holds the span
        (``groundplan.span_excerpt``: the paragraph and its neighbours, at most 3000 characters; rows cut out
        of a long table keep the table's header rows, 0.8.0). A span that several sections of its file repeat
        word for word is shown in the one that names the edge's two nodes, and `context.also_in` lists the
        others (0.38.5, `_span_context`). An edge with no span, a proposal, has no
        `context` and gets `shared_context` instead (0.18.0, ``_shared_context``): the source sections where
        both its ends are discussed, with excerpts, and the sections where each end is. A proposal whose notes
        open with a passage (0.19.0: an ensemble edge a second construction read from the source, recorded by
        kg_propose) also gets `passage` (``_passage_view``): that span, `in_source`, and the excerpt around it;
        every other edge gets `passage: null`. For a node: the node with its whole body, since its label and body
        are the claim judged (0.38.12, up to `groundplan.NODE_BODY_CHARS`), and its incident edges. An edge's end
        is context and comes with the start of its body (`END_BODY_CHARS`). `body_more` says how many characters
        a node's `body` leaves out. An item flagged for
        re-examination that no verdict has answered gets `reexamine` (0.22.4, `_reexamine_view`): the sections
        of the sources that flagged it. A claim whose passage left its file, unless it is failed, gets `span_gone`
        (0.27.0, `_span_gone_view`): its old span, the sections of its file now that share the most of its words,
        the files that hold the old span word for word, and the passages it was also written with that still
        verify, and (0.28.3, `_new_text_view`) the paragraphs of its file written or rewritten since it was last
        judged; every other edge gets `span_gone: null`. Such a claim's `terms` request ranks the sections of its
        own file instead of the usable sections of every source (0.28.3, `_with_search_views`), and is due before
        it is marked obsolete (`_obsolete_terms_not_asked`). A rejected claim whose span is still in its file gets
        `since_rejection` (0.33.0, `_since_rejection_view`): the paragraphs of its file written or rewritten since it
        was rejected, on which it may be grounded, its span moving there; every other edge, and one with a verdict
        held on it, gets `since_rejection: null`. A judged claim an extraction has since read stated in a passage no
        grounder judged gets `restated` (0.38.32, `_restated_view`), else null. An item recorded unsupported before
        (0.38.25, `_waited_view`) gets
        `waited`: why it waited, the sources that bring it back, and their sections. All free text leaves through the
        SESSION
        scrub, the same as kg_section,
        so a support span the grounder copies back to kg_ground, placeholders included, restores and verifies.
        Read-only."""
        if kind not in ("edge", "node"):
            return {"ok": False, "error": "kind must be 'edge' or 'node'", "target_id": target_id}
        nodes = self._canon_baseline()

        def scrub(text: "str | None") -> "str | None":
            return self.kg_scrub(text)["scrubbed"] if text else text

        from .groundplan import END_BODY_CHARS, NODE_BODY_CHARS, cut_body

        def view(n, limit: int = END_BODY_CHARS) -> "dict | None":
            if n is None:
                return None
            # Scrubbed, then cut (0.38.12): cut first, half a key matches no pattern and goes out as it is.
            body, more = cut_body(scrub(n.body), limit)
            # the other names too (0.40.0): a claim a merge brought over quotes a sentence that writes the retired one
            return {"id": n.id, "label": scrub(n.label), "node_type": n.node_type,
                    **({"also_called": [scrub(x) for x in n.also_called]} if n.also_called else {}),
                    "provenance": n.provenance.value, "epistemic_state": n.epistemic_state.value,
                    "body": body, "body_more": more}

        if kind == "node":
            n = nodes.get(target_id) or nodes.get(slug(target_id or ""))
            if n is None:
                return {"ok": False, "error": "node not found", "target_id": target_id}
            incident = [{"id": e.id, "source": e.source, "relation": e.relation, "target": e.target,
                         "epistemic_state": e.epistemic_state.value}
                        for m in nodes.values() for e in m.edges
                        if n.id in (slug(e.source), slug(e.target))][:20]
            out = {"ok": True, "kind": "node", "node": view(n, NODE_BODY_CHARS), "edges": incident,
                   "source_context": self._node_source_context(n, scrub),
                   "reexamine": self._reexamine_view("node", n, scrub)}
            if n.epistemic_state == EpistemicState.GROUNDED and self._promoted(n):
                out["grounded_on"] = self._grounded_on_view(n, scrub)
            return self._with_search_views(out, "node", n, scrub, terms)
        try:
            owner = self._owner_of_edge(target_id)
        except EdgeOwnerUnreadable as e:
            return {"ok": False, "error": self._scrub_error(f"node unreadable: {e}"), "target_id": target_id}
        if owner is None:
            return {"ok": False, "error": "edge not found", "target_id": target_id}
        e = next(x for x in owner.edges if x.id == target_id)
        has_span = bool(e.span and e.span.strip())
        names = self._claim_names(e, nodes)   # where a passage that several sections repeat is shown (0.38.5)
        context = self._span_context(e.span, e.source_file, scrub, names) if has_span else None
        shared = None if has_span else self._shared_context(e, nodes, scrub)
        passage = None if has_span else self._passage_view(e, scrub, names)
        # Where usable support could be (0.22.0): an edge whose own support lies in a source the policy does
        # not accept, or a proposal none of whose shared sections is usable, also gets the usable sections that
        # share the most of its words, so a grounder can verify it on another passage without reading a file.
        support = None
        vs = self.verify_set()
        if has_span:
            held = self._edge_support(e, vs)
            needs = held is not None and not self._usable_file(held, vs)
        else:
            needs = not any(s.get("source", {}).get("usable") for s in (shared or {}).get("sections", []))
        if needs:
            from .groundplan import node_terms
            src, tgt = nodes.get(slug(e.source)), nodes.get(slug(e.target))
            words = " ".join(x for x in ((src.label if src else e.source), (tgt.label if tgt else e.target)) if x)
            support = self._ranked_context(node_terms(words, e.span or ""), scrub)
        # A grounded claim judged again on request (0.31.0), or a rejected one (0.32.0): its grounder, and the second
        # grounder of a verdict held on it, judge it without the reasons of its earlier verdict, which its notes hold
        # and which would anchor theirs, a rejection's lead among them. The canon keeps them.
        rejudge = self._open_rejudges().get(e.id)   # open only while the claim is in the state it was asked in
        hold = self._open_holds().get(("edge", e.id))
        hidden = rejudge is not None or bool(hold is not None and hold.get("rejudge"))
        out = self._with_search_views({"ok": True, "kind": "edge",
                "edge": {"id": e.id, "source": e.source, "relation": e.relation, "target": e.target,
                         "provenance": e.provenance.value, "authored_by": e.authored_by.value,
                         "epistemic_state": e.epistemic_state.value, "confidence": e.confidence,
                         "confidence_score": e.confidence_score, "source_file": e.source_file,
                         "span": scrub(e.span), "notes": None if hidden else scrub(e.notes)},
                # a grounded claim the user asked to have judged again (0.31.0), or a rejected one (0.32.0), with
                # nothing held on it; or None
                "rejudge": self._rejudge_view(e, rejudge) if rejudge is not None and hold is None else None,
                "span_in_source": self.verify_set().verifies(e.span, e.source_file) if has_span else None,
                # Where the span lies (0.21.0): a configured source ("own") or a registered external copy,
                # with its level and whether it may support at all.
                "span_source": self._source_side(self._span_holder(e.span, e.source_file, vs), vs) if has_span else None,
                "support_source": self._source_side(self._edge_support(e, vs), vs) if has_span else None,
                "source_node": view(nodes.get(slug(e.source))), "target_node": view(nodes.get(slug(e.target))),
                "context": context, "shared_context": shared, "passage": passage, "support_context": support,
                # a rejected item a source changed under since it was judged (0.22.4), or None
                "reexamine": self._reexamine_view("edge", e, scrub),
                # a claim whose passage left its file (0.27.0): live, obsolete, or rejected and judged again
                # because its file changed (0.22.4); or None
                "span_gone": (self._span_gone_view(e, nodes, scrub, vs)
                              if e.epistemic_state != EpistemicState.FAILED and self._span_gone(e, vs) == "gone"
                              else None),
                # a rejected claim whose span is still in its file (0.33.0): the text of its file written since it was
                # rejected, which may state it; or None. Left out while a verdict is held on it: its second grounder
                # judges the held passage, in `confirm`.
                "since_rejection": (self._since_rejection_view(e, nodes, scrub, vs)
                                    if e.epistemic_state == EpistemicState.REJECTED and has_span and hold is None
                                    and self._span_gone(e, vs) is None else None),
                # a judged claim an extraction read stated in a passage no grounder judged (0.38.32), or None; left
                # out, like since_rejection, while a verdict is held on it
                "restated": self._restated_view(e, scrub, names) if hold is None else None}, "edge", e, scrub, terms)
        if known_nodes and out.get("ok"):
            out.update(self._lead_nodes(e, vs))
            self._nodes_asked.add(e.id)
        return out

    def _lead_nodes(self, edge, vs: "SourceSet") -> dict:
        """`{known_nodes, known_nodes_more}` for a grounder about to give a lead (0.35.2): the canon's nodes that the
        section holding the edge's span names (`_known_nodes`, the list kg_section gives an extractor, the one that
        writes the lead). Empty when the span lies in no section now. Through 0.35.1 a grounder saw only the edge's
        two nodes, and in the field (2026-12-04) two grounders gave a lead to a new id for a concept the graph held
        under another, with the relation already grounded: the lead stayed pending, since no build could write it."""
        names = self._claim_names(edge, self._canon_baseline())   # the section its context shows (0.38.5)
        found = self._span_section(edge.span, edge.source_file, vs.texts, {}, names) if edge.span else None
        if found is None:
            return {"known_nodes": [], "known_nodes_more": 0}
        return self._known_nodes(found[1].text)

    # ---- a grounding judged again (0.24.7) -------------------------------------------------------------------

    @staticmethod
    def _promoted(node) -> bool:
        """Whether a node is grounded by a promotion (0.24.7): its body holds the support the promotion wrote, a
        `grounding span:` paragraph or an unchecked citation (`_promote_hypothesis_node`). A pin, a cliché, a
        generated compression: a hypothesis that earned its grounding, which `--reexamine` may judge again."""
        from .groundplan import grounding_spans
        body = node.body or ""
        return bool(grounding_spans(body)) or any(p.strip().startswith(CITATION_MARK) for p in body.split("\n\n"))

    def _grounded_on_view(self, node, scrub) -> dict:
        """What a grounded promotion rests on, for the grounder judging it again (0.24.7): each support span with
        its file and the section around it, and any unchecked citation."""
        from .groundplan import grounding_spans
        spans = []
        for span, fname in grounding_spans(node.body):
            ctx = self._span_context(span, fname, scrub, self._node_names(node))
            spans.append({"span": scrub(span), "source_file": fname or None, "context": ctx})
        citations = [scrub(p.strip()[len(CITATION_MARK):]) for p in (node.body or "").split("\n\n")
                     if p.strip().startswith(CITATION_MARK)]
        return {"spans": spans, "citations": citations,
                "rule": ("judged again on request: does this passage state the node itself, its mechanism and what "
                         "makes it this claim? If so, ground it again. If not, and nothing else here does, a "
                         "[diverge] pin's support is withdrawn (verdict unverified) and any other node is rejected")}

    # ---- passages across languages (0.24.6) ----------------------------------------------------------------

    # How many words a grounder may ask for passages with, once per item. Enough to name a mechanism in the
    # source's language ("quorum sensing threshold decay"), too few to fish with a list of everything it might say.
    GROUND_TERMS_MAX = 8
    _requests_lock = threading.Lock()   # parallel grounders log their requests and holds through one engine
    # What the answer to such a request holds besides `requested_context` (0.38.29): the item it is judged for, and
    # none of the views the answer without `terms` gives. Named one by one, so a view added later stays out too.
    _REQUEST_ITEM = ("ok", "kind", "edge", "node", "source_node", "target_node", "span_in_source")
    _NOT_REPEATED = ("only the item and the sections you asked for: every other excerpt and view of this item is in the "
                     "answer without `terms`. If you have not read that one, call kg_ground_item again without `terms` "
                     "before you judge")

    def _with_search_views(self, out: dict, kind: str, item, scrub, terms: str) -> dict:
        """`out` (a kg_ground_item answer) with the 0.24.6 views of `item`: `search_context` when a registered
        usable source was found for it and the scout's searches for it are on record; `confirm` when a grounded
        verdict on it is held; `requested_context` for the grounder's own `terms`. A refusal of `terms`
        (`terms-too-many`, `terms-empty`, `terms-not-allowed`) replaces the answer, so the grounder asks again
        without them.

        The answer to `terms` holds the item and `requested_context` alone (0.38.29, `_REQUEST_ITEM`). Its grounder
        read the other views in the answer before, and through 0.38.28 it got them all again beside the new sections:
        59,021 characters for one claim of the field (2026-12-30), 55.5 KB for an idea (2026-12-05). Claude Code saves
        an answer past 50,000 to a file, and a grounder has no tool to read one, so it handed the item back unjudged;
        the first words stand while the sources do, so every later grounder would have met the same answer.

        A claim whose passage left its file (0.28.3, `out["span_gone"]`) asks its own file: `requested_context`
        ranks the sections of that file, whatever its level, as `span_gone.sections` does with the claim's own
        words, and carries `files`. That file is where the claim can move to (`_reanchor`), and the usable
        sections of every source are not: an external copy is evidence, not text the graph is built from, and
        under a strict policy the notes are left out of them altogether."""
        from .groundplan import item_signature, node_terms
        hold = self._open_holds().get((kind, item.id))
        gone = out.get("span_gone") if kind == "edge" else None
        if (terms or "").strip():
            if hold is not None:
                return {"ok": False, "error": "terms-not-allowed",
                        "hint": "a verdict on this item is held for a second grounder: judge the passage in "
                                "`confirm`, without searching"}
            if out.get("rejudge"):
                return {"ok": False, "error": "terms-not-allowed",
                        "hint": "a claim judged again on request is judged on its own span and the excerpts given: "
                                "ground it again, reject it, or withdraw its grounding"}
            words = node_terms(terms, "")
            if not words:
                return {"ok": False, "error": "terms-empty", "hint": "give content words, not only stopwords"}
            if len(words) > self.GROUND_TERMS_MAX:
                return {"ok": False, "error": "terms-too-many", "max": self.GROUND_TERMS_MAX, "terms": words,
                        "hint": f"at most {self.GROUND_TERMS_MAX} words, naming what the item claims in the "
                                f"language of the source"}
            sig = item_signature(kind, item)
            prior = self._current_request(kind, item.id, sig)
            if prior is not None:
                words = [str(w) for w in prior.get("terms") or []]
            else:
                problem = self._log_ground_request({"type": "request", "kind": kind, "item": item.id,
                                                    "item_sig": sig, "source_sig": self._source_signature(),
                                                    "terms": words})
                if problem:
                    return {"ok": False, "error": problem}
            if gone:
                own = gone["source_file"]
                ctx = {**self._file_context(words, own, scrub), "files": [own]}
            else:
                ctx = self._ranked_context(words, scrub)
            out["requested_context"] = {**ctx, "repeated": prior is not None,
                                        "note": ("one request per item against these sources: the sections "
                                                 "for the words asked first" if prior is not None else
                                                 "recorded: a grounded verdict on this item now needs a second "
                                                 "grounder's confirmation")}
            return {**{k: out[k] for k in self._REQUEST_ITEM if k in out},
                    "requested_context": out["requested_context"], "not_repeated": self._NOT_REPEATED}
        search = self._search_context(kind, item.id, scrub)
        if search is not None:
            out["search_context"] = search
        against = self._search_context(kind, item.id, scrub, against=True)
        if against is not None:
            out["against_context"] = against
        # an item that waited for a source (0.38.25): why, and the sources that bring it back, without the sections
        # another view of this answer already gives
        shown = {sec.get("excerpt") for view in ("source_context", "support_context", "search_context",
                                                 "against_context")
                 for sec in (out.get(view) or {}).get("sections", ())}
        waited = self._waited_view(kind, item, self._canon_baseline(), scrub, shown)
        if waited is not None:
            out["waited"] = waited
        if hold is not None:
            names = (self._claim_names(item, self._canon_baseline()) if kind == "edge"
                     else self._node_names(item))   # the section its passage is shown in (0.38.5)
            out["confirm"] = self._confirm_view(hold, scrub, gone=bool(gone), names=names,
                                                rejected=item.epistemic_state == EpistemicState.REJECTED)
        return out

    def _search_context(self, kind: str, item_id: str, scrub, against: bool = False) -> "dict | None":
        """The sections of the usable sources found for an item (`found_for`) that share the most of the words
        its scout searched for it with (the ledger's `search` records, both stances), or None. The scout chose
        them before any passage was judged, so they rank a source in another language than the item without
        giving the grounder the choice. Through 0.24.5 such a source was ranked by the item's own words alone:
        across languages only cognates matched. `against=True` (0.25.0) ranks the sources found AGAINST the item
        (`found_against`) instead, the passages its adversarial attacker judges."""
        from .groundplan import node_terms
        files = {r.name for r in self.evidence_registry().records.values()
                 if item_id in ((r.found_against if against else r.found_for) or ()) and self._usable_file(r.name)}
        if not files:
            return None
        queries = [str(r.get("query") or "") for r in self._source_searches()
                   if r.get("type") == "search" and r.get("item") == item_id and r.get("kind", kind) == kind]
        words = node_terms(" ".join(q for q in queries if q), "")
        if not words:
            return None
        ctx = self._ranked_context(words, scrub, files=files)
        if not ctx["sections"]:
            return None
        return {**ctx, "files": sorted(files)}

    def _ground_requests(self) -> "list[dict]":
        """Every record of the grounder-request ledger (`canon.GROUND_REQUESTS`), oldest first. Fail-open: a
        missing or unreadable ledger is no record and a bad line is skipped. Never creates the ledger."""
        out: "list[dict]" = []
        try:
            with open(self.canon.root / GROUND_REQUESTS, encoding="utf-8", errors="replace") as f:
                for line in f:
                    try:
                        rec = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(rec, dict) and rec.get("type") in ("request", "hold", "rejudge", "restated"):
                        out.append(rec)
        except OSError:
            return []
        return out

    def _log_ground_request(self, record: dict) -> "str | None":
        """Append `record`, stamped `at`, to the grounder-request ledger. Returns why it could not be written, or
        None. Unlike the search ledger this record is a safeguard, so its callers refuse what they were asked
        when it cannot be written: a request that left no trace would let a grounded verdict through unheld."""
        line = json.dumps({"at": utcnow(), **record}, ensure_ascii=False) + "\n"
        path = self.canon.root / GROUND_REQUESTS
        try:
            with self._requests_lock:
                path.parent.mkdir(parents=True, exist_ok=True)
                with open(path, "a", encoding="utf-8") as f:
                    f.write(line)
                    f.flush()
        except OSError as e:
            return self._scrub_error(f"not recorded: {e}")
        return None

    def _current_request(self, kind: str, item_id: str, item_sig: str) -> "dict | None":
        """The latest request a grounder made for this item while it read as it does now and the sources and the
        policy were what they are now (`_source_signature`), or None. A changed item or a new source is a new
        look, with a request of its own."""
        sig = self._source_signature()
        for rec in reversed(self._ground_requests()):
            if (rec.get("type") == "request" and rec.get("kind") == kind and rec.get("item") == item_id
                    and rec.get("item_sig") == item_sig and rec.get("source_sig") == sig):
                return rec
        return None

    def _open_holds(self) -> "dict[tuple[str, str], dict]":
        """`(kind, id) -> hold` for every grounded verdict held for a second grounder that nothing has answered:
        no verdict on the item recorded in the grounding audit log beyond the hold's `mark`, no unsupported record
        for it in its ledger beyond the hold's `unsupported_mark`, and the item still as it read when held. Both
        are byte offsets, as in the audit index: records are stamped to the second, and a pin recorded
        unsupported in the very second its next grounder was held must not count as that hold's answer. Read
        without projecting, like the plan."""
        from .groundaudit import audit_key, read_audit_index
        from .groundplan import item_signature
        holds = [r for r in self._ground_requests() if r.get("type") == "hold"]
        if not holds:
            return {}
        audit = read_audit_index(self.canon.root / GROUND_AUDIT)
        _size, recorded = self._unsupported_marks()
        nodes = self._canon_baseline()
        edges = {e.id: e for n in nodes.values() for e in n.edges}
        out: "dict[tuple[str, str], dict]" = {}
        for hold in holds:
            kind, iid = hold.get("kind"), hold.get("item")
            item = nodes.get(iid) if kind == "node" else edges.get(iid)
            key = (kind, iid)
            mark, umark = hold.get("mark"), hold.get("unsupported_mark")
            answered = (item is None or item_signature(kind, item) != hold.get("item_sig")
                        or audit.judged_since(audit_key(kind, iid), mark if isinstance(mark, int) else 0)
                        or recorded.get(key, -1) >= (umark if isinstance(umark, int) else 0))
            if answered:
                out.pop(key, None)
            else:
                out[key] = hold
        return out

    def _unsupported_marks(self) -> "tuple[int, dict[tuple[str, str], int]]":
        """`(size, {(kind, id): offset of its latest record})` of the unsupported-item ledger, in bytes, the
        points a hold compares against (`_open_holds`). Fail-open: no ledger is `(0, {})`."""
        size, last = 0, {}
        try:
            with open(self.canon.root / UNSUPPORTED_PINS, "rb") as f:
                for line in f:
                    try:
                        rec = json.loads(line.decode("utf-8", "replace"))
                    except ValueError:
                        rec = None
                    if isinstance(rec, dict) and rec.get("kind") in ("node", "edge") and isinstance(rec.get("item"), str):
                        last[(rec["kind"], rec["item"])] = size
                    size += len(line)
        except OSError:
            return 0, {}
        return size, last

    def _confirm_view(self, hold: dict, scrub, gone: bool = False, names: "list[str] | None" = None,
                      rejected: bool = False) -> dict:
        """What a second grounder judges a held verdict by: the passage the first one cited, the section around it,
        the words its search used, and the rule. A held refutation (0.25.0) shows the counter-edge instead. For a
        claim whose passage left its file (`gone`, 0.28.3) the held verdict is a move, and the rule says to decline
        it with `obsolete`: such a claim is never recorded unsupported, and only a move or `obsolete` settles it.
        A verdict held on a grounded claim judged again on request (0.31.0, `rejudge`) is a rejection or a
        withdrawal: the claim's own span and section, and the rule, without the first grounder's reason. On a
        rejected claim (0.32.0) it is a grounding, shown the same way. A grounding on a passage elsewhere in a
        rejected claim's file (0.33.0, `move`), on request or not, shows that passage and the span it would move
        from (`was_span`).
        On an item that is ``rejected`` (0.42.1), a grounding its grounder's own search found is declined by
        rejecting the item again, and the view says `was: "rejected"`. Through 0.42.0 its rule was the unverified
        item's, to leave it unverified and record it: the engine refuses both for a rejected item, so a second
        grounder who followed it answered nothing and the hold stayed open."""
        span = str(hold.get("span") or "")
        context = self._span_context(span, str(hold.get("support_file") or ""), scrub, names) if span else None
        if hold.get("move"):
            rule = ("this claim was rejected on its span (was_span), and another grounder would ground it on this "
                    "passage of its file instead: the claim's span moves there if you agree. Judge it yourself, by "
                    "your contract as it reads now: does this passage, read in its context, state this relation in "
                    "this direction between what the two nodes name? If it does, ground it with this span as "
                    "support_span, verbatim, which confirms it: the rejection is overturned. If it does not, reject "
                    "it, with the reason and, for wrong-relation or wrong-node, a lead, which declines it: the "
                    "rejection stands. Never leave it unverified. You cannot search")
            out = {"verdict": EpistemicState.GROUNDED.value, "move": True, "span": scrub(span) if span else None,
                   "was_span": scrub(str(hold.get("from_span") or "")) or None, "context": context,
                   "held_at": hold.get("at"), "rule": rule}
            if hold.get("rejudge"):
                out.update({"rejudge": True, "was": hold.get("state") or EpistemicState.REJECTED.value})
            return out
        if hold.get("rejudge"):
            was = hold.get("state") or EpistemicState.GROUNDED.value   # a hold made before 0.32.0 names none
            if was == EpistemicState.REJECTED.value:
                rule = ("this claim was rejected, and another grounder who judged it again on request would ground "
                        "it. Judge it yourself, on its span and context, by your contract as it reads now. If they "
                        "state this relation between what the two nodes name, ground it too, which confirms it: the "
                        "rejection is overturned (pass the span and the sentence next to it as support_span when the "
                        "two together state it, as your contract allows). If they do not, reject it, with the reason "
                        "and, for wrong-relation or wrong-node, a lead, which declines the grounding: the rejection "
                        "stands. Never leave it unverified: a rejection is not lifted. You cannot search")
            elif hold.get("verdict") == EpistemicState.REJECTED.value:
                rule = ("this claim was grounded, and another grounder who judged it again on request would reject it. "
                        "Judge it yourself, on its span and context, by your contract as it reads now. If they do not "
                        "state this relation between what the two nodes name, reject it too, with the reason and, for "
                        "wrong-relation or wrong-node, a lead. If they do, ground it again, which declines the "
                        "rejection. If its only statement is a report of another work, or lies only in sources this "
                        "project does not accept, withdraw its grounding (verdict unverified, with a note that says "
                        "why), and it waits for a source. You cannot search")
            else:
                rule = ("this claim was grounded, and another grounder who judged it again on request would leave it "
                        "waiting for a source: its only statement is a report of another work, or lies only in sources "
                        "this project does not accept. Judge it yourself, on its span and context. Withdraw its "
                        "grounding too (verdict unverified, the note 'reported: <the cited work>' or the usable "
                        "support it lacks), or ground it again if the passage states it as the text's own, which "
                        "declines the withdrawal. A rejection here applies the withdrawal: both of you found that the "
                        "grounding does not stand. You cannot search")
            return {"verdict": hold.get("verdict"), "rejudge": True, "was": was, "span": scrub(span) if span else None,
                    "context": context, "held_at": hold.get("at"), "rule": rule}
        if hold.get("verdict") == EpistemicState.FAILED.value:
            return {"verdict": "failed", "refuted_by": hold.get("refuted_by"), "span": scrub(span) if span else None,
                    "context": context, "held_at": hold.get("at"),
                    "rule": ("an adversarial grounder found this passage refutes the idea. Judge only whether it "
                             "does: it shows the idea's own mechanism failing for the idea's purpose, or states the "
                             "contrary of the idea. Confirm with kg_ground(verdict failed, refuted_by this "
                             "counter-edge). If it only limits the idea, or refutes a neighbouring claim, decline: "
                             "record the idea unsupported if it is unverified, or ground it again if it is grounded, "
                             "saying what the passage does to it")}
        if gone:
            rule = ("this claim's passage left its file, and another grounder found this passage after asking for "
                    "passages with its own words. Judge only whether this passage, read in its context, states the "
                    "claim. Ground it with this span as support_span (the engine moves the claim's span there), or "
                    "mark it obsolete with a note on what the passage lacks; you cannot search for others")
        elif rejected:
            rule = ("this item was rejected, and another grounder would ground it on this passage, found after asking "
                    "for passages with its own words. Judge only whether this passage, read in its context, states "
                    "the item. If it does, ground it with this span, which confirms it: the rejection is overturned. "
                    "If it does not, reject it again with a note on what the passage lacks, which declines it. Never "
                    "leave it unverified or record it unsupported: both are refused for a rejected item. You cannot "
                    "search for others")
        else:
            rule = ("another grounder found this support after asking for passages with its own words. Judge "
                    "only whether this passage, read in its context, states the item. Ground it with this "
                    "span, or leave the item unverified and record it; you cannot search for others")
        return {"verdict": "grounded", **({"was": EpistemicState.REJECTED.value} if rejected and not gone else {}),
                "span": scrub(span) if span else None,
                "support_note": scrub(hold.get("support_note") or "") or None,
                "context": context, "terms": hold.get("terms") or [], "held_at": hold.get("at"), "rule": rule}

    def _hold_or_confirm(self, kind: str, item_id: str, item_sig: str, state, support_span: str,
                         support_note: str, note: str = "", refuted_by: str = "",
                         pin: bool = False) -> "dict | None":
        """Two verdicts that a second grounder confirms before they apply, and None for every other one.
        - A grounded verdict that brings support after the item's own search (0.24.6): held when the item had a
          request against these sources.
        - A `failed` verdict on a `[diverge]` pin (0.25.0, `pin=True`): always held, since a refutation is permanent
          negative memory and only an adversarial grounder, which goes looking for one, ever gives it.
        With a held verdict of the same kind open on the item, this one is the second grounder's: `{"confirming":
        hold}`. A verdict of another kind proceeds and answers the hold (its audit record lies past the mark),
        except a refutation of a pin, which is held in turn. The engine cannot tell one grounder from another:
        `/burgess:kg-ground` gives a held item to a new grounder in a batch of its own, and the grounders' rules
        forbid confirming their own hold."""
        from .groundaudit import read_audit_index
        refutation = state == EpistemicState.FAILED and pin and kind == "node"
        grounding = state == EpistemicState.GROUNDED and ((support_span or "").strip() or (support_note or "").strip())
        if not (refutation or grounding):
            return None
        hold = self._open_holds().get((kind, item_id))
        if hold is not None and (hold.get("verdict") or EpistemicState.GROUNDED.value) == state.value:
            return {"confirming": hold}
        if refutation:
            return self._hold_refutation(item_id, item_sig, refuted_by, note)
        request = self._current_request(kind, item_id, item_sig)
        if request is None:
            return None
        restore = self._restore_fn()
        span = (restore(support_span) if restore else support_span) if (support_span or "").strip() else ""
        record = {"type": "hold", "kind": kind, "item": item_id, "item_sig": item_sig,
                  "terms": request.get("terms") or [], "span": span[:3000],
                  "support_file": self._support_file(span) if span else None,
                  "support_note": (support_note or "")[:1000],
                  # the first grounder's reason, kept for the record and never shown to the second one, whose
                  # judgment it would anchor
                  "note": (note or "")[:1000],
                  "mark": read_audit_index(self.canon.root / GROUND_AUDIT).size,
                  "unsupported_mark": self._unsupported_marks()[0]}
        problem = self._log_ground_request(record)
        if problem:
            return {"ok": False, "error": problem}
        return {"ok": True, "held": True, "needs_confirmation": True, "kind": kind, "target_id": item_id,
                "terms": record["terms"],
                "hint": ("held: the support came after this item's own search, so a second grounder confirms "
                         "it. Report it as held; do not record it unsupported and do not ground it again")}

    def _hold_refutation(self, item_id: str, item_sig: str, refuted_by: str, note: str) -> dict:
        """Record a refutation of a pin held for a second grounder (0.25.0): the counter-edge it rests on, with
        its span and file, and the attacker's note, kept and never shown to the second one."""
        from .groundaudit import read_audit_index
        rid = (refuted_by or "").strip()
        counter = None
        try:
            owner = self._owner_of_edge(rid) if rid else None
            counter = next((e for e in owner.edges if e.id == rid), None) if owner else None
        except EdgeOwnerUnreadable:
            counter = None
        record = {"type": "hold", "verdict": EpistemicState.FAILED.value, "kind": "node", "item": item_id,
                  "item_sig": item_sig, "refuted_by": rid, "terms": [],
                  # the sources found against it that this attack answered (`_pin_attacks`)
                  "sources": self._sources_against(item_id),
                  "span": ((counter.span if counter else "") or "")[:3000],
                  "support_file": (counter.source_file if counter else None) or None,
                  "note": (note or "")[:1000],
                  "mark": read_audit_index(self.canon.root / GROUND_AUDIT).size,
                  "unsupported_mark": self._unsupported_marks()[0]}
        problem = self._log_ground_request(record)
        if problem:
            return {"ok": False, "error": problem}
        return {"ok": True, "held": True, "needs_confirmation": True, "kind": "node", "target_id": item_id,
                "refuted_by": rid,
                "hint": ("held: refuting a [diverge] idea is permanent, so a second grounder confirms it. Report it "
                         "as held; do not stamp it again")}

    @staticmethod
    def _confirmation_line(hold: dict) -> str:
        if hold.get("move"):
            return ("confirmed by a second grounder (0.33.0): grounded on a passage of its file other than the span "
                    "it was rejected on, where its span moved")
        if hold.get("verdict") == EpistemicState.FAILED.value:
            return (f"confirmed by a second grounder (0.25.0): the refutation an adversarial grounder found, on "
                    f"{hold.get('refuted_by') or '?'}")
        words = ", ".join(str(w) for w in hold.get("terms") or []) or "?"
        return (f"confirmed by a second grounder (0.24.6): the support was found after the first grounder asked "
                f"for passages with its own words ({words})")

    def _section_index(self) -> dict:
        """The units of every section of the configured sources (`groundplan.text_units`: paragraphs, and the
        lines of a long table) with the forms of their content words (`groundplan.text_forms`), for
        `_node_source_context`. `sections` holds `(file, section, units, first unit index)` in source order;
        `forms` and `owner` run over every unit. Cached on the sources' signature: a pass asks for a node's
        sections once per node, and the field corpus is 445 000 characters."""
        from .groundplan import text_forms, text_units
        sig = self._source_signature()
        cached = getattr(self, "_section_index_cache", None)
        if cached is not None and cached[0] == sig:
            return cached[1]
        # Every USABLE source (0.21.0), under the project's policy since 0.22.0: a source that can support
        # nothing (level 5, retracted, superseded, or below the required level, the notes included) is never
        # shown to a grounder as evidence. The cache key, the source signature, moves with the policy.
        texts = self.verify_set().texts
        sections, forms, owner = [], [], []
        for fname in texts:
            if not self._usable_file(fname):
                continue
            for s in plan_sections(texts[fname])[1]:
                units = text_units(s.text)
                sections.append((fname, s, units, len(forms)))
                for a, b in units:
                    forms.append(text_forms(s.text[a:b]))
                    owner.append(len(sections) - 1)
        index = {"sections": sections, "forms": forms, "owner": owner}
        self._section_index_cache = (sig, index)
        return index

    def _node_source_context(self, node, scrub) -> dict:
        """What a grounder judges a node against (0.20.2): the source sections whose best paragraph shares the
        most of the node's words, rare words weighing more (`groundplan.rank_units`), at most `NODE_SECTIONS`,
        each with the words that paragraph shares (`matched`) and the excerpt around it, cut from the source
        text itself (`groundplan.unit_excerpt`). `terms` are the node's words, from its label and body without
        its lineage and verdict lines; `sections_total` counts every section with such a paragraph.

        The paragraph is what is scored, not the section: a long section uses many common words in unrelated
        paragraphs, and on the field corpus such sections outranked the one paragraph that states a cliché.

        Through 0.20.1 a node's grounder got only the node and its incident edges. A pin or a cliché has no
        edge, so it got no source text, and could find support only among the spans other edges already
        cited. The field pass of 2026-11-21 judged 120 pins and 6 clichés that way, and its report said so."""
        from .groundplan import node_terms
        return self._ranked_context(node_terms(node.label, node.body), scrub)

    def _ranked_context(self, terms: "list[str]", scrub, files: "set | None" = None) -> dict:
        """`{terms, sections, sections_total}`: the usable sections whose best paragraph shares the most of
        `terms`, rare words weighing more (`_node_source_context`'s rule, 0.20.2), each labelled with its
        `source` (0.22.0). Also a claim's `support_context` when its own support is not usable. `files`
        (0.22.4) keeps the sections of those files only: a re-examined item's `reexamine.context`."""
        from .groundplan import NODE_SECTIONS

        index = self._section_index()
        order = self._ranked_sections(terms, files)
        # The best sections overall, then (0.21.0) up to as many more from registered external copies, so a
        # source registered for this node is never crowded out by a large set of notes. With nothing
        # registered the list is the 0.20.2 one.
        vs = self.verify_set()
        picked = order[:NODE_SECTIONS]
        chosen = {sec for sec, _ in picked}
        picked += [row for row in order if row[0] not in chosen
                   and vs.is_extra(index["sections"][row[0]][0])][:NODE_SECTIONS]
        return {"terms": [scrub(t) for t in terms], "sections": [self._section_row(r, scrub, vs) for r in picked],
                "sections_total": len(order)}

    def _ranked_sections(self, terms: "list[str]", files: "set | None" = None,
                         only: "dict[str, set[int]] | None" = None, **bar) -> "list[tuple]":
        """`(section, (score, unit, matched))` for every usable section with a paragraph that shares enough of
        `terms` (`groundplan.rank_units`: two of them, or what `bar`, its `need` and `share`, asks for), best first,
        by its best such paragraph; `files` keeps those files' sections only, and `only` those units of a file it
        names."""
        from .groundplan import rank_units
        index = self._section_index()
        best: "dict[int, tuple[float, int, list[str]]]" = {}
        for score, ui, matched in rank_units(index["forms"], terms, **bar):
            sec = index["owner"][ui]
            fname = index["sections"][sec][0]
            if (files is not None and fname not in files) or (only and fname in only and ui not in only[fname]):
                continue
            best.setdefault(sec, (score, ui, matched))
        return sorted(best.items(), key=lambda kv: (-kv[1][0], kv[0]))

    def _section_row(self, ranked: tuple, scrub, vs: "SourceSet") -> dict:
        """One ranked section (`_ranked_sections`) as a grounder reads it: where it is, the words its best paragraph
        shares, the excerpt around that paragraph, and its source with its level."""
        from .groundplan import unit_excerpt
        sec, (_score, ui, matched) = ranked
        fname, s, units, first = self._section_index()["sections"][sec]
        return {"source_file": fname, "section": s.index, "title": scrub(s.title) if s.title else "(whole file)",
                "matched": [scrub(t) for t in matched], "excerpt": scrub(unit_excerpt(s.text, units, ui - first)),
                "source": self._source_side(fname, vs)}

    # How many sections of the sources that brought a waiting item back its grounder is shown (0.38.25).
    WAITED_SECTIONS = 6

    def _waited_view(self, kind: str, item, nodes: dict, scrub, shown: "set[str]") -> "dict | None":
        """What a grounder needs to know of an item that was judged before and left waiting for a source (0.38.25), or
        None for any other: `since` and `reason`, when and why it was recorded unsupported; `new_files`, the usable
        sources that bring it back now (`_waking_files`, `_linked_since`); and `context`, the sections of those files
        with a paragraph that would wake the item (`WAKE_WORDS`, `WAKE_SHARE`), each shown at that paragraph and
        ranked as `_ranked_context` ranks. A file found for the item with no such paragraph, one in another language
        for instance, gives up to `NODE_SECTIONS` that share two of its words. Each file gives its best section
        before any gives a second, at most `WAITED_SECTIONS` in all; `not_shown` names the files with none, for want
        of shared words or of room. A section whose excerpt another view of the same answer holds (`shown`) is not
        repeated, and `repeated` counts those. A note edited since the item was recorded (`edited`) was there when it
        was judged, so only the paragraphs it gained are ranked, the ones that wake the item (0.37.1).

        Through 0.38.24 a source that brought an edge back by its words was in no view of its grounder:
        `search_context` holds only the sources found for the item, and `support_context` comes only when the edge's
        own support is unusable. In the field run of 2026-12-29 a paper registered for a claim brought four edges
        back; no grounder was shown a line of it. Three were recorded again for the reason of the record before, and
        the fourth was grounded on the very passage three records had found to be a report of another work.

        None while a verdict is held on the item: its second grounder judges the held passage, in `confirm`."""
        from .groundplan import NODE_SECTIONS, item_signature, record_stands
        if item.epistemic_state != EpistemicState.UNVERIFIED:
            return None
        record = self._unsupported_pins().get((kind, item.id))
        if not record_stands(record, item_signature(kind, item)) or self._open_holds().get((kind, item.id)):
            return None
        state = self._usable_state()
        wake = self._wake_context(state, nodes)
        recorded = record.get("usable")
        new = set(state["usable"]) - set(recorded) if isinstance(recorded, list) else set()
        files = list(dict.fromkeys(self._linked_since(item.id, record, wake)
                                   + (self._waking_files(kind, item, new, wake, record) or [])))
        names = [wake["files"].get(h) for h in new]
        edited = sorted(self._edited_notes([n for n in names if n], record, wake) & set(files))
        only = {f: self._new_units(f, str(record.get("at") or ""), wake) for f in edited}
        words = Projector._claim_words(item, kind, nodes)
        by_file: "dict[str, list]" = {}
        total = 0
        if files and words:
            sections = self._section_index()["sections"]
            for row in self._ranked_sections(words, set(files), only, need=self.WAKE_WORDS,
                                             share=self.WAKE_SHARE):
                by_file.setdefault(sections[row[0]][0], []).append(row)
                total += 1
            rest: "dict[str, list]" = {}
            for row in self._ranked_sections(words, set(files) - set(by_file), only):
                rest.setdefault(sections[row[0]][0], []).append(row)
                total += 1
            by_file.update({f: found[:NODE_SECTIONS] for f, found in rest.items()})
        vs = self.verify_set()
        rows, repeated, given = [], 0, set()
        for rank in range(max(map(len, by_file.values()), default=0)):
            for fname in by_file:   # the file with the best section first
                if rank >= len(by_file[fname]) or len(rows) + repeated >= self.WAITED_SECTIONS:
                    continue
                view = self._section_row(by_file[fname][rank], scrub, vs)
                given.add(fname)
                if view["excerpt"] in shown:
                    repeated += 1
                else:
                    rows.append(view)
        return {"since": record.get("at", ""), "reason": scrub(record.get("note") or ""), "new_files": files,
                **({"edited": edited} if edited else {}),
                "context": {"terms": [scrub(t) for t in words], "sections": rows, "sections_total": total,
                            "repeated": repeated, "not_shown": [f for f in files if f not in given]},
                "rule": ("another grounder judged this item then and left it waiting for `reason`. Judge it on the text "
                         "of `new_files` first, which that grounder was not shown"
                         + (" (a note in `edited` was there already: only paragraphs it gained since are picked)"
                            if edited else "")
                         + ". To ground it on a passage it already had, say in your note why `reason` does not hold")}

    def _new_units(self, name: str, since: str, ctx: dict) -> "set[int]":
        """The units of the section index (`_section_index`) that hold text an edited note gained since ``since``
        (`_edited_note_rows`), or all of the note's when the ledger holds none of it. The ledger cuts a section its
        own way (`buildplan.section_units`), so a unit is new when it holds a new one or lies in it."""
        index = self._section_index()
        rows = self._edited_note_rows(name, since, ctx)
        gained: "dict[int, list[str]]" = {}
        for s, u in rows or ():
            gained.setdefault(s.index, []).append(u)
        out: "set[int]" = set()
        for fname, s, units, first in index["sections"]:
            if fname != name:
                continue
            for i, (a, b) in enumerate(units):
                text = s.text[a:b].strip()
                if rows is None or any(u.strip() in text or text in u for u in gained.get(s.index, ())):
                    out.add(first + i)
        return out

    def _file_context(self, terms: "list[str]", fname: str, scrub, vs: "SourceSet | None" = None) -> dict:
        """`{terms, sections, sections_total}` over one file: its sections whose best paragraph shares the most of
        `terms`, ranked as `_ranked_context` ranks (0.27.0), whatever the file's level. Where a claim whose span left
        that file may be stated now: the passage that states a claim is where it is stated, and its support is
        checked when it is grounded, so a file the policy does not accept still shows its text here."""
        from .groundplan import NODE_SECTIONS, rank_units, text_forms, text_units, unit_excerpt
        vs = vs if vs is not None else self.verify_set()
        secs, forms, owner = [], [], []
        for s in plan_sections(vs.for_file(fname))[1]:
            units = text_units(s.text)
            secs.append((s, units, len(forms)))
            for a, b in units:
                forms.append(text_forms(s.text[a:b]))
                owner.append(len(secs) - 1)
        best: "dict[int, tuple[float, int, list[str]]]" = {}
        for score, ui, matched in rank_units(forms, terms):
            best.setdefault(owner[ui], (score, ui, matched))
        side = self._source_side(fname, vs)
        sections = []
        for sec, (_score, ui, matched) in sorted(best.items(), key=lambda kv: (-kv[1][0], kv[0]))[:NODE_SECTIONS]:
            s, units, first = secs[sec]
            sections.append({"source_file": fname, "section": s.index,
                             "title": scrub(s.title) if s.title else "(whole file)",
                             "matched": [scrub(t) for t in matched],
                             "excerpt": scrub(unit_excerpt(s.text, units, ui - first)), "source": side})
        return {"terms": [scrub(t) for t in terms], "sections": sections, "sections_total": len(best)}

    # How many paragraphs of a gone claim's new text its view shows at most, and how many characters of each (0.28.3,
    # `_new_text_view`). An edit touches a few paragraphs; a file rewritten since the verdict shows its best six, and
    # `new_text_total` counts the rest, which the grounder's request still reaches.
    NEW_TEXT_MAX = 6
    NEW_TEXT_CHARS = 2000

    def _new_text_view(self, edge, own: str, terms: "list[str]", scrub,
                       vs: "SourceSet | None" = None, *,
                       since_state: bool = False) -> "tuple[list[dict] | None, int]":
        """The paragraphs of a gone claim's file that are new to the claim (0.28.3), `(entries, total)`: the text
        written or rewritten there since the claim was last judged, whatever its words, read from the ledger of
        sections read (0.26.0, `buildplan.read_units`; the rule is `buildplan.unread_units` since 0.37.1, which a
        waiting item's wake and a re-examination flag share). A unit of the file as it reads now is new when
        - no record of the file holds it, in a section a build has read (one whose title a record of the file
          bears): text added or rewritten since that section was last read. A section no build ever read is left
          out, since a build leaves some out for good (`buildplan.skip_reason`: a reference list in the notes);
        - or its earliest record is an extraction's made after the claim's last verdict (`_read_after`, the rule an
          obsolete claim comes back by): text a build read since. A claim with no verdict on record has nothing to
          measure this from, so for it only the first kind counts.
        Ranked by the claim's words (`terms`, the view's own) and then in source order, so a paraphrase that shares
        none still shows, at most `NEW_TEXT_MAX`. `(None, 0)` when the ledger holds no record of the file: there is
        nothing to tell new text from. Through 0.28.2 the view showed the file's sections ranked by the claim's
        words alone, and in the live test of 2026-11-27 a sentence rewritten in other words stayed out of it, and out
        of the grounder's own request, which shared one word with it: the claim was marked obsolete while the notes
        still stated it.

        `since_state` (0.33.0, a rejected claim's `since_rejection`) measures from the verdict that put the claim in
        the state it is in (`AuditIndex.entered`) instead of its last one. A re-confirmation keeps a claim's state
        and its time (0.10.2), and its grounder may never have seen the new text: through 0.32.0 a rejected claim
        judged again because its file changed saw only its own section, and in the field of 2026-12-03 a grounder
        re-confirmed a rejection that way, after a build had read the sentence that now stated it."""
        from .groundaudit import read_audit_index
        from .groundplan import rank_units, text_forms
        vs = vs if vs is not None else self.verify_set()
        reads = (self._read_sections().get(own) or {})
        held = reads.get("units") or set()
        if not held:
            return None, 0
        audit = read_audit_index(self.canon.root / GROUND_AUDIT)
        if since_state:
            last, since = audit.entered.get(edge.id), audit.entered_at.get(edge.id) or edge.verdict_at or ""
        else:
            last, since = audit.last.get(edge.id), audit.last_at.get(edge.id) or edge.verdict_at or ""
        fresh = self._read_after(reads.get("first") or {}, last, since) if (last is not None or since) else set()
        rows = unread_units(vs.for_file(own), reads, fresh) or []
        ranked = (rank_units([text_forms(u) for _, u in rows], terms, need=0) if terms
                  else [(0.0, i, []) for i in range(len(rows))])
        entries = []
        for _score, i, matched in ranked[:self.NEW_TEXT_MAX]:
            s, u = rows[i]
            entries.append({"source_file": own, "section": s.index,
                            "title": scrub(s.title) if s.title else "(whole file)",
                            "matched": [scrub(t) for t in matched],
                            "excerpt": scrub(u[:self.NEW_TEXT_CHARS]), "source": self._source_side(own, vs)})
        return entries, len(rows)

    def _span_gone_view(self, edge, nodes: dict, scrub, vs: "SourceSet | None" = None) -> dict:
        """What kg_ground_item adds for a claim whose passage left its file (0.27.0, `_span_gone`): the span it was
        written or grounded on and its file; `sections`, the sections of that file now that share the most of the
        claim's words (`terms`, from its two ends and its old span; `_file_context`); `elsewhere`, the other files
        of the graph's own sources that hold the old span word for word, where a paragraph may have moved; and
        `also_present`, the `also stated:` passages the claim was written with that still verify, each with the
        section around it. `new_text` (0.28.3, `_new_text_view`): the paragraphs of that file written or rewritten
        since the claim was last judged, whatever their words, with `new_text_total`; null when no record says what a
        build read of the file. Its grounder grounds it on the passage that states it now, which moves its span
        there, or marks it obsolete."""
        from .evidence import also_passages
        from .groundplan import node_terms
        vs = vs if vs is not None else self.verify_set()
        own = self._own_file(edge, vs)
        src, tgt = nodes.get(slug(edge.source)), nodes.get(slug(edge.target))
        words = " ".join(x for x in ((src.label if src else edge.source), (tgt.label if tgt else edge.target)) if x)
        terms = node_terms(words, edge.span or "")
        ctx = self._file_context(terms, own, scrub, vs)
        new_text, new_total = self._new_text_view(edge, own, terms, scrub, vs)
        content = set(vs.content_names)
        names = self._claim_names(edge, nodes)
        also = [{"span": scrub(span), "source_file": fname or None,
                 "context": self._span_context(span, fname, scrub, names)}
                for span, fname in also_passages(edge.notes) if vs.verifies(span, fname)]
        return {"span": scrub(edge.span), "source_file": own, **ctx,
                "new_text": new_text, "new_text_total": new_total,
                "elsewhere": [f for f in vs.files_containing(edge.span) if f in content and f != own],
                "also_present": also,
                "rule": ("this claim's passage left its file. If the text now states it (in other words, elsewhere "
                         "in the file, in also_present, or word for word in a file of elsewhere), ground it with that "
                         "passage as support_span: the engine moves its span there. These sections share the claim's "
                         "own words; new_text holds the paragraphs of the file written or rewritten since the claim "
                         "was last judged, whatever their words, and a sentence rewritten in other words is among "
                         "them. When none of these states it, ask once with terms, words the new text may use, and "
                         "judge the sections of this file they find (a passage found that way is held for a second "
                         "grounder). If nothing states it any more, mark it obsolete, with a note on what the text "
                         "says now. Never reject it for this: its passage was edited, not refuted")}

    def _since_rejection_view(self, edge, nodes: dict, scrub, vs: "SourceSet | None" = None) -> "dict | None":
        """What kg_ground_item adds for a rejected claim whose span is still in its file (0.33.0): the paragraphs of
        that file written or rewritten since it was rejected (`_new_text_view` with `since_state`), whatever their
        words, ranked by the claim's words; or None when there is none, or the ledger holds no record of the file.
        A rejection judges the claim's own span: when the user writes elsewhere in the file the sentence that states
        it, that sentence is where the claim is stated now, and its grounder grounds it there (`_rejected_move`: the
        span moves, and a second grounder confirms it first). Through 0.32.0 such a claim, judged again because its
        file changed, saw only the section of its own span, so a grounder never saw the new sentence."""
        from .groundplan import node_terms
        vs = vs if vs is not None else self.verify_set()
        own = self._own_file(edge, vs)
        if not own or not self._has_own_passage(edge):
            return None
        src, tgt = nodes.get(slug(edge.source)), nodes.get(slug(edge.target))
        words = " ".join(x for x in ((src.label if src else edge.source), (tgt.label if tgt else edge.target)) if x)
        entries, total = self._new_text_view(edge, own, node_terms(words, edge.span or ""), scrub, vs,
                                             since_state=True)
        if not entries:
            return None
        return {"rejected_at": edge.verdict_at, "source_file": own, "new_text": entries, "new_text_total": total,
                "rule": ("this claim was rejected on its span, and its file has text written or rewritten since: "
                         "new_text, whatever its words, those that share the claim's words first. If a passage there "
                         "states the claim, this relation in this direction between what the two nodes name, ground it "
                         "with that passage as support_span, verbatim: the engine moves its span there, keeps the old "
                         "one in its notes, and holds the grounding for a second grounder, since it overturns a "
                         "rejection on a passage its grounder never judged. Cite the passage that states it, not its "
                         "span with a sentence next to it, which is judged as before. If no passage here states it, "
                         "judge it on its span as before")}

    def _span_context(self, span: str, source_file: str, scrub, names: "list[str] | None" = None) -> "dict | None":
        """The excerpt of the source section that holds ``span`` (``groundplan.span_excerpt``), in
        ``source_file`` when that is a configured file, else in the first configured file that holds it:
        ``{source_file, section, title, excerpt}``, or None when no section does. What kg_ground_item shows
        around an edge's span, and around a proposal's passage (0.19.0).

        A passage that several sections of the file repeat word for word (0.38.5) is shown in the one that names
        ``names`` best, the ids and labels of the claim's nodes (`_naming_section`), and ``also_in`` gives the
        others, at most `ALSO_IN_SECTIONS`, each with its excerpt. Through 0.38.4 it was shown in the first, and
        a sheet's template line, which every fact sheet of a report may hold, reached its grounder under the
        first sheet that has it: in the field ground of 2026-12-10 an attack on DeepProbLog cited the NeSy
        report's «No hay línea base simbólica», which three of its sheets state, and kg_ground_item showed it
        under semantic loss's."""
        from .groundplan import span_excerpt

        nspan = normalize_text(span)
        if not nspan:
            return None
        vs = self.verify_set()   # a span may lie in a registered external copy (0.21.0)
        texts = vs.texts
        name = SourceSet._key(source_file) if source_file else ""
        for fname in ([name] if name in texts else list(texts)):
            found = []
            for s in plan_sections(texts[fname])[1]:
                if nspan in normalize_text(s.text):   # a quick test first: most sections do not hold it
                    excerpt = span_excerpt(s.text, span)
                    if excerpt is not None:
                        found.append((s, excerpt))
            if not found:
                continue
            pick = self._naming_section([s for s, _ in found], span, names, [x for _, x in found])
            s, excerpt = found[pick]
            out = {"source_file": fname, "section": s.index, "title": scrub(s.title) if s.title else "(whole file)",
                   "excerpt": scrub(excerpt), "source": self._source_side(fname, vs)}
            others = [row for i, row in enumerate(found) if i != pick][:self.ALSO_IN_SECTIONS]
            if others:
                out["also_in"] = [{"section": o.index, "title": scrub(o.title) if o.title else "(whole file)",
                                   "excerpt": scrub(x)} for o, x in others]
            return out
        return None

    def _passage_view(self, edge, scrub, names: "list[str] | None" = None) -> "dict | None":
        """What kg_ground_item shows of the passage a proposal's notes open with (0.19.0): the span a second
        construction wrote the edge from, `in_source` (whether it verifies against the configured sources now,
        the engine's own check), and, when it does, the section and excerpt around it. None for a proposal
        with no passage."""
        from .groundplan import passage_of

        found = passage_of(edge.notes)
        if found is None:
            return None
        span, name = found
        held = bool(self.verify_set().verifies(span, name))
        out = {"span": scrub(span), "source_file": name, "in_source": held}
        context = self._span_context(span, name, scrub, names) if held else None
        if context:
            out.update(context)
        return out

    def _shared_context(self, edge, nodes: dict, scrub) -> dict:
        """What a grounder judges an edge with no span against (0.18.0): the source sections where both of
        its ends are discussed.

        An end is discussed where the span of one of its live edges lies (``_span_section``: the edge's
        named file, else the first configured file that holds it), and, for a node promoted from a
        proposal, where its own grounding span lies (``groundplan.grounding_spans``). A rejected, failed or
        obsolete edge does not count: its claim about the node does not stand. ``sections`` holds the
        sections where a span of each end lies, at most ``SHARED_SECTIONS``, nearest pair first
        (``nearest_pair``: the fewest paragraphs between a span of one end and a span of the other), each with
        ``pair_excerpts``' excerpts. ``sections_total`` counts every such section, and
        ``source_node_sections`` / ``target_node_sections`` list where each end is, in source order, at most
        ``END_SECTIONS`` each, with their totals. So an empty ``sections`` says two things apart: an end with
        no section is one the engine cannot place, and two ends that each have sections but share none are
        never discussed together.

        Through 0.17.1 a proposal came with its two nodes and no source text, so whether it was judged
        against the source depended on its grounder. On the field graph of 2026-11-15 three grounders
        looked the ends up with get_node and kg_context, and a fourth judged its twelve proposals on what
        kg_ground_item gave. The one proposal that grounded that day was found in the section where both of
        its ends are discussed."""
        from .groundplan import END_SECTIONS, SHARED_SECTIONS, grounding_spans, nearest_pair, pair_excerpts

        vs = self.verify_set()   # an end's live span may lie in a registered external copy (0.21.0)
        texts = vs.texts
        rank = {name: i for i, name in enumerate(texts)}
        ends = (slug(edge.source), slug(edge.target))
        spans: "dict[str, list[tuple[str, str, str]]]" = {end: [] for end in ends}
        claim_names: "dict[str, list[str]]" = {}
        for m in nodes.values():
            for x in m.edges:
                if (x.id == edge.id or x.epistemic_state.value in NON_LIVE_STATE_VALUES
                        or not (x.span and x.span.strip())):
                    continue
                touched = (slug(x.source), slug(x.target))
                for end in spans:
                    if end in touched:
                        spans[end].append((x.id, x.span, x.source_file))
                        # a span that several sections repeat counts where it names its own claim's nodes (0.38.5)
                        claim_names[x.id] = self._claim_names(x, nodes)
        cache: dict = {}
        where: "dict[str, dict[tuple[int, int], tuple[str, object, list[str]]]]" = {}
        for end in spans:
            node = nodes.get(end)
            own = [("", span, name) for span, name in grounding_spans(node.body if node is not None else "")]
            found: "dict[tuple[int, int], tuple[str, object, list[str]]]" = {}
            for x_id, span, name in own + sorted(spans[end]):
                names = claim_names.get(x_id) if x_id else (self._node_names(node) if node is not None else None)
                hit = self._span_section(span, name, texts, cache, names)
                if hit is not None:
                    fname, s = hit
                    found.setdefault((rank[fname], s.index), (fname, s, []))[2].append(span)
            where[end] = found
        a, b = ends

        def entry(fname: str, s) -> dict:
            return {"source_file": fname, "section": s.index,
                    "title": scrub(s.title) if s.title else "(whole file)", "source": self._source_side(fname, vs)}

        shared = []
        for key in set(where[a]) & set(where[b]):
            fname, s, spans_a = where[a][key]
            pair = nearest_pair(s.text, spans_a, where[b][key][2])
            shared.append(((pair is None, pair[0] if pair else 0, key), fname, s, pair))
        shared.sort(key=lambda row: row[0])
        sections = []
        for _order, fname, s, pair in shared[:SHARED_SECTIONS]:
            excerpts = pair_excerpts(s.text, pair[1], pair[2]) if pair is not None else []
            sections.append({**entry(fname, s), "excerpts": [scrub(x) for x in excerpts]})
        return {"sections": sections, "sections_total": len(shared),
                "source_node_sections": [entry(*where[a][k][:2]) for k in sorted(where[a])][:END_SECTIONS],
                "source_node_sections_total": len(where[a]),
                "target_node_sections": [entry(*where[b][k][:2]) for k in sorted(where[b])][:END_SECTIONS],
                "target_node_sections_total": len(where[b])}

    def _known_nodes(self, text: str) -> dict:
        """``{known_nodes, known_nodes_more}`` for kg_section (0.6.0): the canon nodes whose name `text`
        mentions (``buildplan.related_nodes``), as ``{id, label, node_type}`` (and ``also_called`` when it has other
        names, 0.40.0), so the extractor can reuse an id instead of coining a near-duplicate of a concept another
        section already wrote.
        ``known_nodes_more`` counts the named nodes the list leaves out (past the cap and the nodes named by a
        proper name that follow it, 0.38.21). Read from the kg_write baseline cache (one canon parse per
        change, not per section); labels leave through the egress scrub like every other read. Never fatal: a canon that cannot be read yields an empty list, and the section is
        still served."""
        try:
            nodes = list(self._canon_baseline().values())
        except Exception as e:  # noqa: BLE001 — the hint is optional; the section text is what matters
            logger.debug("known_nodes skipped: canon unreadable (%s)", e)
            return {"known_nodes": [], "known_nodes_more": 0}
        degree: "Counter[str]" = Counter()
        for n in nodes:
            for e in n.edges:
                degree[slug(e.source)] += 1
                degree[slug(e.target)] += 1
        shown, total = related_nodes(text, nodes, degree=degree)
        # `untyped` (0.6.1) marks a node with no pack type: a placeholder an edge created without declaring
        # it (a node declared with an off-pack type is QUARANTINED and never reaches the canon, so in practice
        # nothing else is untyped but a hand edit). The section that defines it may declare it, which is the
        # one case the contract allows redeclaring a known node.
        # `also_called` (0.40.0) gives the other names of a node the user merged another one into: one of them may be
        # all the section writes, and the extractor has to see why the node is listed.
        listed = [{"id": n.id, "label": n.label, "node_type": n.node_type,
                   **({"also_called": n.also_called} if n.also_called else {}),
                   **({"untyped": True} if n.node_type == UNDECLARED_TYPE else {})} for n in shown]
        return {"known_nodes": self._scrub_egress(listed), "known_nodes_more": total - len(shown)}

    # ---- leads (0.9.0) ----------------------------------------------------------------------------------
    def _pending_leads(self, nodes) -> "list[tuple[Edge, tuple[str, str, str]]]":
        """The leads still to write, as ``(rejected edge, (head, relation, tail))``: each rejected edge's
        latest lead (``groundplan.lead_of``), unless an edge's notes open with ``lead (from <its id>)``,
        which marks the lead taken, or the lead's own edge already exists in any state. So a lead is
        written once, and a lead edge rejected in turn is failure memory like any other. A lead that a
        later change of state withdrew (`lead: none`, 0.11.1) is not offered again."""
        from .groundplan import lead_from, lead_of
        edges: "dict[str, Edge]" = {}
        for n in nodes:
            for e in n.edges:
                edges.setdefault(e.id, e)
        taken = {lead_from(e.notes) for e in edges.values()} - {None}
        out = []
        for e in edges.values():
            if e.epistemic_state != EpistemicState.REJECTED or e.id in taken:
                continue
            lead = lead_of(e.notes)
            if lead is not None and edge_id(*lead) not in edges:
                out.append((e, lead))
        return out

    @staticmethod
    def _lead_section(edge, texts: dict, cache: dict, names: "list[str] | None" = None) -> "tuple[str, object] | None":
        """``(file, section)`` holding a rejected edge's span, by the rule ``kg_ground_plan`` orders spans
        with (its named file, else any configured file); None when the span verifies in no section, which
        happens once the source changed under it. ``cache`` keeps each file's normalized sections. A span that
        several sections repeat is placed by ``names``, the ids and labels of the lead's ends (0.38.5,
        `_lead_names`): its extractor reads the section that names what the lead is about."""
        return KGEngine._span_section(edge.span, edge.source_file, texts, cache, names)

    @staticmethod
    def _span_section(span: str, source_file: str, texts: dict, cache: dict,
                      names: "list[str] | None" = None) -> "tuple[str, object] | None":
        """``(file, section)`` holding ``span``: the section of ``source_file`` when that is a configured
        file, else of the first configured file that holds it; None when no section does. ``cache`` keeps
        each file's normalized sections across calls. When several sections of that file hold it (0.38.5),
        the one that names ``names`` best (`_naming_section`); through 0.38.4 the first."""
        if not (span and span.strip()):
            return None
        name = SourceSet._key(source_file) if source_file else ""
        nspan = normalize_text(span)
        for fname in ([name] if name in texts else list(texts)):
            if fname not in cache:
                cache[fname] = [(s, normalize_text(s.text)) for s in plan_sections(texts[fname])[1]]
            found = [s for s, norm in cache[fname] if nspan in norm]
            if found:
                return fname, found[KGEngine._naming_section(found, span, names)]
        return None

    # At most this many other sections that repeat a claim's passage come with its context (0.38.5, `also_in`).
    ALSO_IN_SECTIONS = 3

    @staticmethod
    def _naming_section(sections: list, span: str, names: "list[str] | None",
                        excerpts: "list[str] | None" = None) -> int:
        """Which of ``sections`` a claim's passage is placed in, by index (0.38.5). ``sections`` all hold ``span``,
        in source order; ``names`` are the ids and labels of the claim's nodes (`_claim_names`). The section
        whose excerpt around the passage (``groundplan.span_excerpt``, or ``excerpts`` when the caller has them)
        holds the most of their words wins, then the one whose whole text does (``buildplan.names_found``),
        then the first. One section, or no names, is the first, as every passage was through 0.38.4.

        A report of fact sheets can close several sheets with the same template line («No hay línea base
        simbólica» closes three of the NeSy report's), and such a line is a whole limit the extractor and the
        adversarial grounder write against the sheet's concept (0.38.0). Only the sheet around it says which
        concept: the claim's own nodes pick it. On a copy of the first test project (2026-12-10) 8 of its 757
        spans lie in more than one section, and 2 are now placed in a later one: an attack on DeepProbLog on that
        line, and a limit of PDDL planning («depende de un solo modelo») whose first section holds the phrase in
        LINC's sheet, negated. The rule is ``groundplan.naming_index``, which the projector reads new text by
        too."""
        from .groundplan import naming_index

        return naming_index([s.text for s in sections], span, names, excerpts)

    @staticmethod
    def _claim_names(edge, nodes: dict) -> "list[str]":
        """The ids and labels of ``edge``'s two ends (0.38.5): what `_naming_section` places its passage by. An end
        the canon does not hold gives its id alone (``groundplan.claim_names``)."""
        from .groundplan import claim_names

        return claim_names((edge.source, edge.target), nodes)

    @staticmethod
    def _node_names(node) -> "list[str]":
        """A node's id, label and other names (0.40.0), for `_naming_section`, as `_claim_names` for an edge."""
        return [node.id, node.label, *node.also_called]

    @staticmethod
    def _lead_names(lead: "tuple[str, str, str]", nodes: dict) -> "list[str]":
        """The ids and labels of a lead's two ends (0.38.5), for `_lead_section`: a new node's id alone."""
        from .groundplan import claim_names

        head, _relation, tail = lead
        return claim_names((head, tail), nodes)

    def _leads_plan(self, out: dict, names: "list[str]", texts: dict, wave: int) -> dict:
        """``kg_build_plan`` for ``--leads``: the pending leads of the files to build, grouped by the section
        that holds each rejected edge's span, one extractor per section. ``leads[]`` carries ids only (the
        rejected edge and the lead): the extractor reads each lead's span from ``kg_section(..., leads=True)``.
        A lead whose span no longer verifies in any section goes to ``leads_unlocated``: its rejected edge has
        to be grounded again against the changed source first."""
        by_id = self._canon_baseline()
        nodes = list(by_id.values())
        rank = {name: i for i, name in enumerate(names)}
        groups: "dict[tuple[str, int], dict]" = {}
        unlocated: "list[str]" = []
        cache: dict = {}
        for e, lead in self._pending_leads(nodes):
            named = SourceSet._key(e.source_file) if e.source_file else ""
            if named in texts and named not in rank:
                continue  # a file the subset leaves out
            where = self._lead_section(e, texts, cache, self._lead_names(lead, by_id))
            if where is None:
                unlocated.append(e.id)
                continue
            fname, s = where
            if fname not in rank:
                continue
            group = groups.setdefault((fname, s.index), {"source_file": fname, "section": s.index,
                                                         "title": s.title or "(whole file)", "leads": []})
            group["leads"].append({"from_edge": e.id, "lead": " ".join(lead)})
        ordered = [groups[k] for k in sorted(groups, key=lambda k: (rank[k[0]], k[1]))]
        plan = {**out, "ok": True, "mode": "leads", "leads": ordered,
                "leads_total": sum(len(g["leads"]) for g in ordered), "waves": -(-len(ordered) // wave)}
        if unlocated:
            plan["leads_unlocated"] = unlocated
            plan["note"] = "leads_unlocated: the rejected edge's span is no longer in the source"
        return plan

    def _section_leads(self, name: str, index: int, texts: dict) -> list:
        """The pending leads whose rejected edge's span lies in section ``index`` of ``name``, for the
        extractor ``/kg-build --leads`` launches: each with that span through the SESSION scrub (the
        placeholders of kg_section's own text, so the extractor finds it there and kg_write restores it)
        and whether each end is a node the canon already holds."""
        by_id = self._canon_baseline()
        nodes = list(by_id.values())
        ids = {n.id for n in nodes}
        cache: dict = {}
        out = []
        for e, (head, relation, tail) in self._pending_leads(nodes):
            where = self._lead_section(e, texts, cache, self._lead_names((head, relation, tail), by_id))
            if where is None or where[0] != name or where[1].index != index:
                continue
            out.append({"from_edge": e.id, "head": head, "relation": relation, "tail": tail,
                        "head_known": head in ids, "tail_known": tail in ids,
                        "span": self.kg_scrub(e.span)["scrubbed"]})
        return out

    def _failure_ids(self, G=None) -> set:
        """Forward edge ids in failure memory (rejected/failed). The generators also check the reverse,
        so forward ids suffice for invariant 5 (PLAN §13: failure memory binds generation).

        When the caller already loaded the derived graph (kg_generate/kg_operate both do, right before
        calling this), pass it in to derive the ids from the in-memory edges instead of re-parsing the
        whole canon (server-6). The index keeps failure memory (§1.7 never prunes it), so the set is
        identical; EpistemicState subclasses str, so the string compare matches."""
        if G is not None:
            fail = {s.value for s in FAILURE_STATES}
            return {d.get("id") for _, _, d in G.edges(data=True) if d.get("epistemic_state") in fail}
        return {e.id for e in self.canon.all_edges() if e.epistemic_state in FAILURE_STATES}

    def kg_generate(self, mechanism: str = "bridge", k: int = 10, second_graph: str | None = None,
                    dpp: bool | None = None, second_construction: str | None = None) -> dict:
        """Generate hypothesized candidates from the derived graph (PLAN Stage 3 — the generative
        engine). Projects if stale, reads precomputed ranks O(1), dispatches to the chosen mechanism(s)
        (`bridge|seed|compression|regroup|transplant|ensemble`, or `all`/`default`), and returns ranked
        candidates: each mechanism's own top `k`, so `all` returns up to seven times `k` before
        `_dedup_candidates` merges the pairs two mechanisms both proposed (a field run read k=12 as a
        total and its 51 candidates as k ignored, 2026-11-10). **READ-ONLY** — it never writes the canon;
        `/kg-generate` routes the candidates through the propose lane (`kg_propose`). Generate
        offensively; grounding judges later.

        When compression runs, the payload carries `compression_skipped` (0.17.0): the live compression
        nodes whose communities it did not compress again, and the existing nodes candidates' ids named,
        with their states (`generate._compression_skip`). `note` names them.

        An ensemble candidate read off a second construction is that construction's own edge, and carries
        `passage` (0.19.0): the span it was written from, with `in_source`, whether that span verifies
        against the configured sources (`_annotate_passages`). The payload then counts them in `passages`,
        and `note` says when some passage lies outside the sources, where no grounder can check it. With a
        second construction the payload also carries `ensemble` (0.19.1, `generate.ensemble_tally`): how
        each of its live edges fared, and `note` says why when none of them is new here.

        FUSION Stage 5: when `dpp` is true (default: the pack's `divergence.dpp` flag, shipped OFF),
        the SAME candidate set is reordered by hybrid-descriptor DPP (one semantic axis + graph-
        structural axes, judge-bounded quality) and a `divergence_advisory` block labels the slate.
        Purely advisory (I5): never adds/drops/mutates a candidate; grounding output is snapshot-
        proven bit-identical flag on vs off; any advisory failure keeps the donor ordering (I9)."""
        from .generate import compression_skips, ensemble_tally, resolve_mechanisms, run_generators
        self._ensure_projected()
        G = self.projector.load_graph()
        corpus = self.projector._corpus()
        failures = self._failure_ids(G)
        gate_on = int(next((G.nodes[n].get("gate_on", 0) for n in G.nodes()), 0) or 0)  # `or 0`: tolerate gate_on=None
        G2, note, reopened = None, "", ""
        # §9/§15: a NAMED in-session second construction — project its alternate canon to a graph.json
        # and cross against it. Key-free (the session's kg-extractor built it via kg_write(construction=…)).
        # An explicit `second_graph` PATH (the pre-built escape hatch, §11) takes precedence.
        if second_construction and not second_graph:
            try:
                second_graph = str(self._project_construction(second_construction))
                reopened = self._reopened_note(second_construction)
            except Exception as e:  # noqa: BLE001 — an unbuilt/failed construction degrades to regroup, never crashes
                # Scrubbed for the same §1.9 reason as the load failure below (the message can name a path).
                note = (f"second_construction could not be built ({self._scrub_error(e)}); "
                        "ensemble degraded to regroup")
        if second_graph and not note:
            try:
                G2 = self._second_graph(second_graph)
            except Exception as e:  # noqa: BLE001 — a bad second graph degrades, never crashes
                # Scrub the exception: it can carry the caller-supplied `second_graph` path, and `note`
                # is an _EGRESS_TEXT_KEYS field whose _scrub_egress pass does secrets/PII only, NOT path
                # redaction — so route it through _scrub_error to strip an absolute path (§1.9).
                note = f"second_graph could not be loaded ({self._scrub_error(e)}); ensemble degraded to regroup"
        if not note and G2 is None and mechanism in ("ensemble", "all"):
            note = ("no second construction supplied; ensemble degraded to regroup "
                    "(run /burgess:kg-perturb to supply one)")
        cands = run_generators(G, mechanism, pack=self.pack, corpus=corpus, failures=failures,
                               k=k, second_graph=G2)
        # 0.16.0: an unjudged hypothesized edge is live topology (only failure memory and `obsolete` are
        # not), so the ranks this run read include every proposal not yet through /burgess:kg-ground. On the
        # field graph of 2026-11-14 one generation's 33 proposals turned the gate on, made radar-meta a
        # structural bridge of 10 communities and raised its betweenness 13-fold. Replayed, the next run
        # bridged radar-meta to 10 more nodes and seeded pairs whose shared neighbour was an unjudged
        # compression node. Said here, not gated: generation is never gatekept (the inversion).
        unjudged = sum(1 for _, _, d in G.edges(data=True)
                       if d.get("provenance") == Provenance.HYPOTHESIZED.value
                       and d.get("epistemic_state") == EpistemicState.UNVERIFIED.value)
        if unjudged:
            note = ((note + "; ") if note else "") + (
                f"{unjudged} hypothesized edge(s) are not judged yet and count as graph structure here, so "
                "these candidates were ranked partly on earlier proposals; run /burgess:kg-ground first to "
                "rank on the judged graph")
        if reopened:
            note = ((note + "; ") if note else "") + reopened
        payload = {"mechanism": mechanism, "k": int(k), "gate_on": gate_on,
                   "unjudged_hypotheses": unjudged,
                   "count": len(cands), "candidates": [c.to_dict() for c in cands],
                   "note": note}
        passages = self._annotate_passages(payload["candidates"])
        if passages:
            payload["passages"] = passages
            if passages["outside_source"]:
                payload["note"] = ((payload["note"] + "; ") if payload["note"] else "") + (
                    f"{passages['outside_source']} ensemble candidate(s) carry a passage that is not in the "
                    "configured sources; the grounder judges against those sources only, so such a passage "
                    "cannot support the edge (add its document to the sources and /burgess:kg-build it for "
                    "that)")
        # 0.19.1: how each of the second construction's edges fared, so a slate of few or no candidates
        # explains itself (generate.ensemble_tally). The field run of 2026-11-16 got 0 candidates, an empty
        # note, and a session that scripted over the canon to learn why.
        if G2 is not None and "ensemble" in resolve_mechanisms(mechanism):
            tally = ensemble_tally(G, G2, failures=failures)
            payload["ensemble"] = tally
            told = self._ensemble_note(tally, int(k))
            if told:
                payload["note"] = ((payload["note"] + "; ") if payload["note"] else "") + told
        # 0.17.0: compression leaves out a community a live compression node was already proposed over and a
        # candidate whose id is already a node (generate._compression_skip). Said here, so a run that
        # offers no compression is not read as finding no dense community, and so nobody drops by hand
        # what the engine already dropped (the second field run's session did, 2026-11-15).
        if "compression" in resolve_mechanisms(mechanism):
            skipped = compression_skips(G)
            payload["compression_skipped"] = skipped
            parts = []
            if skipped["already_compressed"]:
                parts.append("communities a live compression node was already proposed over ("
                             + ", ".join(skipped["already_compressed"]) + ")")
            if skipped["already_proposed"]:
                parts.append("candidates whose id is already a node ("
                             + ", ".join(f"{i}: {s}" for i, s in skipped["already_proposed"].items()) + ")")
            if parts:
                payload["note"] = ((payload["note"] + "; ") if payload["note"] else "") + \
                    "compression left out " + " and ".join(parts)
        use_dpp = dpp
        if use_dpp is None:
            from .advisory_geometry import pack_dpp_default
            use_dpp = pack_dpp_default(self.pack)
        if use_dpp and len(payload["candidates"]) > 1:
            try:
                from .advisory_geometry import order_candidates
                ordered, advisory = order_candidates(payload["candidates"], G)
                payload["candidates"] = ordered
                payload["divergence_advisory"] = advisory
            except Exception as e:  # noqa: BLE001 — the advisory layer must never break generation (I9)
                # Scrub: the embedder-load failure can carry a HuggingFace cache path (~/.cache/...), and
                # `note` is egress'd through _scrub_egress which does secrets/PII only, NOT path redaction
                # (§1.9) — so route it through _scrub_error like the sibling notes above (review-fix).
                payload["note"] = ((payload["note"] + "; ") if payload["note"] else "") + \
                    f"divergence.dpp advisory ordering unavailable ({self._scrub_error(e)}); donor ordering kept"
        # Echo projection_degraded like the sibling reads so a caller can tell "no candidates because the
        # graph is genuinely empty" from "no candidates because projection failed/was contended"
        # (review: generative-reads-omit-degraded-flag). Scrubbed like the sibling reads: candidate
        # `label`/`rationale` strings embed canon labels (§1.9, review-r4: egress-label-gap).
        return self._with_degraded(self._scrub_egress(payload))

    @staticmethod
    def _ensemble_note(tally: dict, k: int) -> str:
        """The `note` clause for an ensemble tally (0.19.1): why nothing was proposed, or that the top-k cut
        left some of the second construction's new edges out. Empty otherwise."""
        if tally["new"] > k:
            return (f"the second construction wrote {tally['new']} edge(s) between nodes this graph does not "
                    f"join; ensemble returns its top {k} (raise k for the rest)")
        if tally["new"] or tally["untyped"]:
            return ""
        if not tally["edges"]:
            return "the second construction holds no live edge, so ensemble had nothing to cross"
        parts = []
        if tally["repeated"]:
            parts.append(f"already edges of this graph: {tally['repeated']}")
        if tally["joined_otherwise"]:
            parts.append(f"joining a pair this graph joins by another edge: {tally['joined_otherwise']}")
        if tally["known_failures"]:
            ids = tally["known_failure_ids"]
            parts.append(f"known failures: {tally['known_failures']} ("
                         + ", ".join(ids[:5]) + (", …" if tally["known_failures"] > 5 else "") + ")")
        if tally["ends_missing"]:
            parts.append(f"with an end this graph does not have: {tally['ends_missing']}")
        return (f"none of the second construction's {tally['edges']} edge(s) is new here — "
                + "; ".join(parts))

    def _annotate_passages(self, candidates: list) -> "dict | None":
        """Mark each candidate's `passage` (an ensemble edge read off a second construction, 0.19.0) with
        `in_source`: whether its span verifies against the configured sources, the only text a grounder
        judges against. The span leaves through the SESSION scrub, like kg_section's text, so the
        placeholders `kg_propose` is handed back restore before it checks the span. Returns
        ``{"in_source": n, "outside_source": m}``, or None when no candidate carries a passage."""
        counts = {"in_source": 0, "outside_source": 0}
        sources = None
        for c in candidates:
            p = c.get("passage")
            if not p:
                continue
            if sources is None:
                sources = self.source_set()
            span = p.get("span") or ""
            held = bool(sources.verifies(span, p.get("source_file") or ""))
            p["in_source"] = held
            p["span"] = self.kg_scrub(span)["scrubbed"]
            counts["in_source" if held else "outside_source"] += 1
        return counts if counts["in_source"] or counts["outside_source"] else None

    def _second_graph(self, path: str):
        """Load a SECOND construction's graph.json into a NetworkX graph (raises on failure)."""
        from .generate import load_second_graph
        return load_second_graph(path)

    def _project_construction(self, construction: str) -> Path:
        """Project a NAMED second construction's alternate canon to its own `derived/graph.json` and
        return that path — the in-session, key-free `second_graph` source for `kg_generate(ensemble)`
        (§9/§15). The construction must have been BUILT first via `kg_write(..., construction=<name>)`;
        an absent or empty construction raises (kg_generate catches it and degrades to `regroup`, so a
        typo or a not-yet-built name never silently cross-generates against an empty graph)."""
        root = self._construction_root(construction)
        if not root.exists():
            raise FileNotFoundError(
                f"construction {construction!r} does not exist — build it first with "
                f"kg_write(..., construction={construction!r})")
        eng = self._construction_engine(construction, read=True)
        if not eng.canon.note_paths():
            raise ValueError(
                f"construction {construction!r} is empty — build it first with "
                f"kg_write(..., construction={construction!r})")
        eng._ensure_projected(views=False)   # this projection feeds kg_generate, never a view (0.15.0)
        # _ensure_projected never raises — a failed/contended projection sets _projection_degraded and
        # leaves an EMPTY graph.json behind (_ensure_degraded_db). Surface that here so kg_generate
        # degrades to `regroup` with a note, instead of silently cross-generating against an empty second
        # graph the caller can't distinguish from a real one (review-fix: L2/server-4).
        if eng._projection_degraded:
            raise RuntimeError(
                f"construction {construction!r} failed to project ({eng._projection_degraded})")
        path = eng.projector.graph_path
        if not path.exists():
            raise FileNotFoundError(f"construction {construction!r} failed to project a graph.json")
        return path

    def _reopened_note(self, construction: str) -> str:
        """What kg_generate says of a second reading written before this engine started (0.38.32): when, since it may
        be yesterday's, or one an interrupted session left half done. "" for one written in this session."""
        if str(construction) not in self._constructions_reopened:
            return ""
        from datetime import datetime, timezone
        paths = self._constructions[str(construction)].canon.note_paths()
        when = max((p.stat().st_mtime for p in paths), default=0)
        stamp = datetime.fromtimestamp(when, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        return (f"the second reading was not written in this session: this is the one on disk, last written {stamp}. "
                "If it is not the one you mean, or its sections were not all read, build it again with "
                "/burgess:kg-perturb")

    def kg_ensemble_graph(self, path: str) -> dict:
        """Load and summarise a SECOND construction's graph.json (PLAN Stage 7 — the §9/§15 ensemble /
        perturb path). Confirms a second construction projected before cross-generating against it via
        kg_generate(mechanism="ensemble", second_graph=<path>). Returns {ok, nodes, edges, path} or
        {ok: False, error}."""
        try:
            G2 = self._second_graph(path)
        except Exception as e:  # noqa: BLE001 — a missing/bad second graph is a structured error
            return {"ok": False, "error": str(e), "path": path}
        return {"ok": True, "path": path, "nodes": G2.number_of_nodes(), "edges": G2.number_of_edges()}

    def kg_absorption(self) -> dict:
        """Score the absorption window of grounded-from-hypothesized nodes (§14, PLAN Stage 5): how long
        each stayed perturbing before the graph renormalised. Reads the current derived graph plus the
        generation timeline at `derived/generations.json` — a `{generation: int, tracked: {id:
        {introduced_at, introduced_degree, mechanism}}}` ledger the /kg-generate command appends to.
        Returns per-node {half_life, status ∈ fertile|absorbed|isolated} so the slate can prefer the
        fertile middle. With no ledger yet, returns an empty result with a note (never an error).

        Only a tracked node the graph holds as grounded is scored, over live edges (0.16.1,
        `harness.absorption_window`). `not_scored` maps each other tracked node to its state, or to
        `absent` when the graph no longer holds it, and the note says how many there are. `tracked`
        still counts every record in the ledger."""
        from .harness import absorption_window
        self._ensure_projected()
        try:
            data = json.loads(self.projector.graph_path.read_text(encoding="utf-8")) \
                if self.projector.graph_path.exists() else {"nodes": [], "links": []}
        except (ValueError, OSError):
            data = {"nodes": [], "links": []}
        hist_path = self.projector.derived / "generations.json"
        history, now = {}, None
        if hist_path.exists():
            try:
                blob = json.loads(hist_path.read_text(encoding="utf-8"))
                if isinstance(blob, dict):
                    history = blob.get("tracked", {}) if "tracked" in blob else blob
                    now = blob.get("generation")
            except (ValueError, OSError):
                history = {}
        result, not_scored = absorption_window(data, history, now=now)
        summary = {s: sum(1 for v in result.values() if v["status"] == s)
                   for s in ("fertile", "absorbed", "isolated")}
        if not history:
            note = "no generations.json yet — run /burgess:kg-generate to start tracking the absorption window"
        elif not_scored:
            note = (f"{len(not_scored)} tracked node(s) not scored: only a node the graph holds as grounded "
                    "has an absorption window. not_scored gives each one's state (unverified = not judged "
                    "yet, absent = no longer in the graph)")
        else:
            note = ""
        return self._with_degraded({"tracked": len(result) + len(not_scored), "summary": summary,
                                    "nodes": result, "not_scored": not_scored, "note": note})

    # Longest mechanism name the absorption ledger takes; the names are short words (`compression`).
    MAX_LEDGER_MECHANISM_CHARS = 40

    def kg_record_generation(self, nodes=None) -> dict:
        """Record one `/kg-generate` run in the absorption ledger (0.17.0): advance the generation counter
        and track each node the run proposed, so `kg_absorption` can later score how long it stayed
        perturbing (§14).

        ``nodes`` maps each node id the run's `kg_propose` ACCEPTED to the mechanism that proposed it
        (``{"compression-…-1772d76d": "compression"}``). Call it once per run, after the write, even with no
        node: the counter still advances, and it is the clock every tracked window is read against. A
        recorded node gets ``{introduced_at: <the new generation>, introduced_degree: <its live degree now>,
        mechanism}``. The degree counts the node's live edges in the canon (rejected, failed and obsolete
        ones left out), as `kg_absorption` counts it in the projection. An id the canon lacks, one already
        tracked, a node that is not a proposal (its provenance is not `hypothesized`) and an entry with no
        mechanism are skipped with the reason; the rest are recorded.

        The ledger is ``derived/generations.json``, the file `kg_absorption` reads, rewritten whole and
        atomically under the writer lease. A file this engine cannot read as a ledger is left as it is, and
        nothing is recorded. It sets no state: no node, edge or verdict changes.

        Through 0.16.1, Step 4 of `/kg-generate` was a sketch the session completed with a script of its own
        run through the Bash tool. That writes outside the project, so it asked the user every time: the
        second field run's write waited nine hours for the approval (2026-11-15)."""
        from collections import Counter
        from .atomicio import atomic_write_text
        if nodes is None:
            nodes = {}
        if not isinstance(nodes, dict):
            return {"ok": False, "error": "nodes maps each node id the run proposed to the mechanism that "
                                          "proposed it, e.g. {\"<id>\": \"compression\"}"}
        if not self._try_writer_lease():
            return {"ok": False, "error": self._LOCKED_ERROR}
        try:
            path = self.projector.derived / "generations.json"
            generation, tracked = 0, {}
            if path.exists():
                try:
                    blob = json.loads(path.read_text(encoding="utf-8"))
                except (ValueError, OSError) as e:
                    return {"ok": False, "error": self._scrub_error(
                        f"derived/generations.json is not a ledger this engine can read ({e}); nothing "
                        "recorded, and the file is left as it is")}
                if isinstance(blob, dict) and "tracked" in blob:
                    generation, tracked = blob.get("generation", 0), blob["tracked"]
                elif isinstance(blob, dict):
                    # The bare {id: record} shape kg_absorption also reads: its clock is its newest record.
                    tracked = blob
                    generation = max((r.get("introduced_at", 0) for r in blob.values() if isinstance(r, dict)),
                                     default=0)
                else:
                    tracked = None  # a list, a string, a number: not a ledger
                if not (isinstance(tracked, dict) and isinstance(generation, int)
                        and not isinstance(generation, bool) and generation >= 0):
                    return {"ok": False, "error": "derived/generations.json is not a ledger this engine can "
                                                  "extend ({generation: int, tracked: {id: record}}); nothing "
                                                  "recorded, and the file is left as it is"}
            new_generation = generation + 1
            live_degree: Counter = Counter()
            for e in self.canon.all_edges():
                if e.epistemic_state.value not in NON_LIVE_STATE_VALUES:
                    live_degree[slug(e.source)] += 1
                    live_degree[slug(e.target)] += 1
            recorded: dict = {}
            skipped: dict = {}
            for raw_id, raw_mechanism in nodes.items():
                nid = slug(str(raw_id))
                mechanism = " ".join(str(raw_mechanism or "").split())
                if not mechanism or len(mechanism) > self.MAX_LEDGER_MECHANISM_CHARS:
                    skipped[nid] = "give the mechanism that proposed it, in a word"
                elif nid in tracked:
                    since = tracked[nid].get("introduced_at") if isinstance(tracked[nid], dict) else None
                    skipped[nid] = f"already tracked since generation {since}"
                elif not self.canon.exists(nid):
                    skipped[nid] = "not in the canon"
                else:
                    try:
                        node = self.canon.read_node(nid)
                    except Exception as e:  # noqa: BLE001 — one unreadable note must not stop the record
                        skipped[nid] = self._scrub_error(f"unreadable: {e}")
                        continue
                    if node.provenance != Provenance.HYPOTHESIZED:
                        skipped[nid] = f"not a proposal: its provenance is {node.provenance.value}"
                    else:
                        recorded[nid] = {"introduced_at": new_generation,
                                         "introduced_degree": live_degree.get(nid, 0),
                                         "mechanism": mechanism}
            ledger = {"generation": new_generation, "tracked": {**tracked, **recorded}}
            try:
                atomic_write_text(path, json.dumps(ledger, ensure_ascii=False, indent=2) + "\n")
            except OSError as e:
                return {"ok": False, "error": self._scrub_error(f"generation not recorded: {e}")}
        finally:
            self.canon.release_lock()
        return self._scrub_egress({"ok": True, "generation": new_generation, "tracked": len(ledger["tracked"]),
                                   "recorded": recorded, "skipped": skipped})

    # ---- measurement without a shell (0.28.0) -----------------------------
    # /kg-eval, /kg-experiment and /kg-perturb ran their deterministic steps as Bash blocks that started the
    # plugin's Python from the plugin's folder. Under `permissions.blockReadsOutsideWorkingDirectories` Claude
    # Code asks the person before every such command and the auto mode's classifier cannot answer for them, so
    # on 2026-11-25 /kg-eval measured nothing. The steps run here instead (`kg_engine.measure`). They read the
    # canon and the sources, and write only under the project's `.kg/`: never the canon, never a verdict.

    _EVAL_STEPS = ("sample", "score", "agreement", "specificity", "validate_pack", "log")
    _EXPERIMENT_STEPS = ("start", "rag", "score", "judge_packets", "judge_score", "log")

    def _measure_source(self) -> str:
        """The path the measurement command lines read as the project's source (`python -m kg_engine.paths
        source`): the notes when the build reads them alone, else a fresh copy of the files it reads."""
        from . import paths
        return paths.write_content(self._sources, self.data_dir)

    def _built_notes(self):
        """The notes, when the build reads them: where a log an older version left in the source would be."""
        return self._sources.notes_path() if self.evidence_policy().build_from_notes else None

    def _measure(self, command: str, step: str, run_step) -> dict:
        """Run one measurement step; a step that cannot run as asked answers `ok: false` with its reason."""
        from . import evalsheet, harness, measure
        try:
            return self._scrub_egress(run_step())
        except (measure.MeasureError, evalsheet.SheetError, harness._LoadError) as e:
            return {"ok": False, "command": command, "step": step, "error": str(e)}

    def kg_eval(self, step: str, run: str = "", graph: str = "", iterations: str = "") -> dict:
        """One step of /burgess:kg-eval (0.28.0): `sample`, `score`, `agreement`, `specificity`,
        `validate_pack`, `log`. See `kg_engine.measure` and the tool's description."""
        from . import measure
        step = str(step or "").strip().lower()
        if step not in self._EVAL_STEPS:
            return {"ok": False, "command": "kg-eval", "error": f"step {step!r} is not one of {list(self._EVAL_STEPS)}"}

        def sample():
            if str(graph or "").strip():
                path = Path(str(graph).strip().strip("\"'")).expanduser()
                path = path if path.is_absolute() else self.project_dir / path
                given = True
            else:
                self._ensure_projected(views=False)
                path, given = self.projector.graph_path, False
            return measure.eval_sample(self.project_dir, graph_path=path, graph_given=given,
                                       documents=self.verify_set().texts, source_path=self._measure_source(),
                                       notes_path=self._built_notes(), run=run)

        steps = {
            "sample": sample,
            "score": lambda: measure.eval_score(self.project_dir, run=run,
                                                edges={e.id: e for e in self.canon.all_edges()}),
            "agreement": lambda: measure.eval_agreement(self.project_dir, run=run),
            "specificity": lambda: measure.eval_specificity(self.project_dir, run=run),
            "validate_pack": lambda: measure.eval_validate_pack(self.project_dir, run=run, pack_path=self.pack_path),
            "log": lambda: measure.eval_log(self.project_dir, run=run, iterations=iterations),
        }
        return self._measure("kg-eval", step, steps[step])

    def kg_experiment(self, step: str, run: str = "", prompts: str = "", prompt_source: str = "",
                      judge_note: str = "") -> dict:
        """One step of /burgess:kg-experiment (0.28.0): `start`, `rag`, `score`, `judge_packets`,
        `judge_score`, `log`. See `kg_engine.measure` and the tool's description."""
        from . import measure
        step = str(step or "").strip().lower()
        if step not in self._EXPERIMENT_STEPS:
            return {"ok": False, "command": "kg-experiment",
                    "error": f"step {step!r} is not one of {list(self._EXPERIMENT_STEPS)}"}
        steps = {
            "start": lambda: measure.experiment_start(self.project_dir, source_path=self._measure_source(),
                                                      notes_path=self._built_notes(),
                                                      prompts=str(prompts or "").strip().strip("\"'")),
            "rag": lambda: measure.experiment_rag(self.project_dir, run=run, source_path=self._measure_source()),
            "score": lambda: measure.experiment_score(self.project_dir, run=run, source_path=self._measure_source()),
            "judge_packets": lambda: measure.experiment_judge_packets(self.project_dir, run=run,
                                                                      source_path=self._measure_source()),
            "judge_score": lambda: measure.experiment_judge_score(self.project_dir, run=run),
            "log": lambda: measure.experiment_log(self.project_dir, run=run, prompt_source=prompt_source,
                                                  judge_note=judge_note),
        }
        return self._measure("kg-experiment", step, steps[step])

    def kg_perturb_plan(self, arguments: str = "") -> dict:
        """Classify /burgess:kg-perturb's argument (0.28.0), the step its Bash block did: no argument → `degrade`
        (a re-partition, `regroup`); a `.json` file → `graph` (a pre-built graph to cross against); any other
        file → `source` (a second source to build into a named construction, whose name the engine derives as
        the block did: the file's name without its extension, lowercased, each run of other characters a hyphen).
        A relative path is the project's. A path that names no file is refused before anything is built."""
        raw = str(arguments or "").strip()
        if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
            raw = raw[1:-1].strip()
        if not raw:
            return {"ok": True, "mode": "degrade",
                    "note": "no second source: ensemble degrades to regroup, a re-partition of this graph"}
        path = Path(raw).expanduser()
        path = path if path.is_absolute() else self.project_dir / path
        if not path.is_file():
            return {"ok": False, "error": f"no file at {path}: give a second source document or a graph.json"}
        if path.suffix.lower() == ".json":
            return {"ok": True, "mode": "graph", "second_graph": str(path)}
        name = re.sub(r"[^a-z0-9._-]+", "-", path.stem.lower()).strip("-_.") or "second"
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            return {"ok": False, "error": self._scrub_error(f"the second source cannot be read as UTF-8 text: {e}")}
        _level, planned = plan_sections(text)
        own = self.source_set().texts.get(path.name)

        def norm(t: str) -> str:
            return t.lstrip("\ufeff").replace("\r\n", "\n")
        return {"ok": True, "mode": "source", "construction": name, "second_source": str(path),
                "source_file": path.name, "sections": len(planned),
                # 0.42.0: 0 when the text before its first heading is a section, so that the second reading has it too
                "first_section": planned[0].index if planned else 1,
                "own_source": own is not None and norm(own) == norm(text)}

    def kg_operate(self, op: str, *, target: str | None = None, label: str = "", body: str = "",
                   members=None, k: int | None = None) -> dict:
        """Run one of the four endo operations (§8, PLAN Stage 4), persisting the result through the
        propose lane. collapse → compression node + collapses_into edges; explode → latent facet
        children; regroup → §8 re-partition bridges; open → a new primitive + attachment points. The
        write goes through kg_propose, so it lands hypothesized/unverified with no span — never a
        verdict, never a forged text anchor."""
        from . import operations as ops
        op = (op or "").lower()
        fn = ops.DISPATCH.get(op)
        if fn is None:
            return {"ok": False, "error": f"unknown op {op!r}; expected collapse|explode|regroup|open"}
        self._ensure_projected()
        G = self.projector.load_graph()
        if op == "collapse":
            payload, info = fn(G, target=target, members=members, label=label, body=body)
        elif op == "explode":
            payload, info = fn(G, target=target, k=k, label=label, body=body)
        elif op == "regroup":
            payload, info = fn(G, failures=self._failure_ids(G), k=k or ops.DEFAULT_REGROUP_K)
        else:  # open
            payload, info = fn(G, label=label, body=body, k=k or ops.DEFAULT_OPEN_POINTS)
        if not payload or not (payload.get("nodes") or payload.get("edges")):
            return {"ok": False, "op": op, "error": "no structure to operate on", "info": info}
        result = self.kg_propose(payload, message=f"kg_operate:{op}")
        result.update({"ok": True, "op": op, "info": info})
        return result

    # ---- read surface (projects if stale, then reads precomputed ranks)
    def _ensure_projected(self, *, views: bool = True) -> None:
        """Project-if-stale on the read path — and NEVER raise. A projection failure (a sqlite hiccup, a
        native-dep blowup in community detection, a corrupt derived db) must DEGRADE a read, not crash the
        tool: log it, remember the reason in `_projection_degraded`, and make sure an empty-schema'd
        derived layer exists so the read tools return canon-empty data with the degraded flag instead of
        blowing up on a missing table. Writes never come through here — kg_write/kg_propose/kg_ground/
        kg_rename touch only the canon — so projection can never block or fail a write (defense #6).

        Then, with `views` and a projection that is not degraded, it brings the human-facing views up to
        date (0.15.0, `_refresh_views`). kg_export passes `views=False`, because it renders the views it was
        asked for anyway."""
        try:
            report = None
            if not self.projector.db_path.exists() or self.projector.is_stale():
                report = self.projector.project()
            # A cold-start reproject that could NOT take the canon lease (another process holds it) bails
            # out having synthesized an EMPTY/stale derived layer and returns contended=True. Surface that
            # as a degraded read so an empty result is not mistaken for a genuinely empty graph — it
            # self-heals on the next uncontended read (review: contended-projection-looks-empty).
            if report is not None and getattr(report, "contended", False):
                self._projection_degraded = ("projection contended: another process holds the canon lease; "
                                             "serving an empty/stale derived layer (refreshes on next read)")
            else:
                self._projection_degraded = None
        except Exception as e:  # noqa: BLE001 — a projection failure degrades the read, never crashes it
            # Scrub the reason before it is stored: _with_degraded splices this string into ~10 read
            # tools' return dicts, and a projection error frequently carries an absolute vault/data path
            # (e.g. sqlite `unable to open database file: …/derived/index.sqlite`). Route it through the
            # same §1.9 egress path-redaction the tool-envelope uses so it can't leak across the boundary
            # (review: _projection_degraded path leak — the class review-r7 fixed for info.error).
            self._projection_degraded = f"{type(e).__name__}: {self._scrub_error(e)}"
            logger.warning("projection failed (%s); serving degraded derived layer", e, exc_info=True)
            self._ensure_degraded_db()
        if views and not self._projection_degraded:
            self._refresh_views()

    def _refresh_views(self) -> None:
        """Re-render each view `/kg-view` rendered that the projection has moved past (0.15.0), or that an
        older engine rendered (0.15.1) — and NEVER raise. Through 0.14.5 a view changed only when the user
        ran `/kg-view` again. On the field project
        (2026-11-13) the graph.html in the user's browser was three days and 48 changed canon notes old.
        Now the first projecting read after a change re-renders it: every `/kg-build` and `/kg-ground` ends
        with one (`kg_context`). The rule and its anchor live in `export.refresh_views`.

        It is skipped on a degraded projection (failed or contended), so a view is never re-rendered from
        an empty or stale derived layer. It costs three file-time reads when nothing is stale, and a render
        when something is: about 20 ms for both views on the field canon of 463 notes. A render that fails
        is logged, the old view stays, and the read is served as if nothing had happened. The views are a
        convenience; the read is the work."""
        try:
            from . import export as _export   # deferred, like kg_export's: export pulls the HTML template
            _export.refresh_views(self)
        except Exception as e:  # noqa: BLE001 — a view that cannot be re-rendered never fails the read
            logger.warning("could not re-render the graph views (%s); they stay as they were", e,
                           exc_info=True)

    def _ensure_degraded_db(self) -> None:
        """Best-effort: guarantee a schema'd (possibly empty/stale) derived layer exists so a read after a
        projection failure returns data instead of crashing on a missing table. Mirrors the projector's
        cold-contended path (an idempotent CREATE TABLE IF NOT EXISTS + an empty graph.json)."""
        try:
            import networkx as nx
            # import from the owning leaves directly (review-r5: these used to be re-imported
            # THROUGH the projector, hiding where they live)
            from .atomicio import atomic_write_text
            from .graphio import node_link_data
            if not self.projector.db_path.exists() or self.projector._schema_outdated():
                self.projector._connect().close()
            if not self.projector.graph_path.exists():
                atomic_write_text(self.projector.graph_path, json.dumps(node_link_data(nx.MultiDiGraph())))
        except Exception as e:  # noqa: BLE001 — purely defensive; a read that still can't project errors via _tool_result
            logger.debug("could not materialise a degraded derived layer (%s)", e)

    def _with_degraded(self, result):
        """Annotate a dict read result with the projection-degraded reason, when set, so a caller can tell
        "the derived layer is stale/unavailable" apart from a genuinely empty graph. Non-dict results
        (lists, None) pass through untouched."""
        if isinstance(result, dict) and self._projection_degraded:
            result = {**result, "projection_degraded": self._projection_degraded}
        return result

    # Free-text fields of a read result that may quote canon/source content (a verbatim edge span, a
    # verdict note, a node body). kg_write deliberately stores the ORIGINAL (un-scrubbed) span in the
    # canon (§1.9 restore protects the egress, not the local canon), so a secret that was scrubbed BEFORE
    # extraction lives in the canon span — and must be re-scrubbed on the READ path before it crosses back
    # to the model. Structural fields (ids/relation/type/axes) are deliberately excluded so referential
    # integrity is preserved (review: reads-return-canon-spans-unscrubbed).
    # `label` is included: it is extracted free text like the body, and identity lives in the slug id
    # (which stays untouched), so scrubbing it costs no referential integrity. `question` (kg_agenda)
    # and `rationale` (kg_generate candidates) are derived FROM labels, so they must be covered too or
    # the same secret round-trips through a differently-named field (review-r4: egress-label-gap).
    # `title` is kg_status's coverage section heading — raw source text, hence scrubbable free text
    # like the rest of these (review-r11). `also_called` is a node's other labels, a list (0.40.0).
    _EGRESS_TEXT_KEYS = frozenset({"span", "notes", "note", "body", "support_note",
                                   "label", "also_called", "question", "rationale", "title"})

    def _scrub_egress(self, obj, keys: "frozenset[str] | None" = None):
        """Re-run the §1.9 egress scrub over the free-text fields of a read result before it returns to
        the session, so a secret restored into a canon span can't round-trip to the model on a read. Uses
        a THROWAWAY Scrubber at the engine's configured sensitivity (never pollutes the session's
        write-restore map `_scrub_map`); a no-op on ordinary conceptual text (nothing matches). Recurses
        through nested dicts/lists (items[]/hypotheses[]/edges[]/…). `keys` widens the fields scrubbed for
        one result (0.24.0: the source-finding tools also scrub `text`, `abstract` and `looked_for`)."""
        scrubber = Scrubber(self.sensitivity)
        keys = self._EGRESS_TEXT_KEYS | (keys or frozenset())

        def _walk(x):
            if isinstance(x, dict):
                return {k: (scrubber.scrub(v)[0]
                            if (k in keys and isinstance(v, str) and v)
                            else [scrubber.scrub(s)[0] for s in v]
                            if k == "also_called" and isinstance(v, list)
                            else _walk(v))
                        for k, v in x.items()}
            if isinstance(x, list):
                return [_walk(v) for v in x]
            return x

        return _walk(obj)

    @property
    def projection_degraded(self) -> "str | None":
        """The last reprojection-failure reason (None when projection is healthy) — the public form
        of `_projection_degraded`, so the MCP wrappers that surface the flag never reach into a
        private attribute of the facade (review-r5)."""
        return self._projection_degraded

    @property
    def _proj(self) -> Projector:
        """The lazy-projection read seam: ensure the derived layer is fresh, then return the projector.
        The single edit point for the projection trigger every pure read delegate goes through."""
        self._ensure_projected()
        return self.projector

    def get_node(self, node_id: str) -> dict | None:
        res = self._proj.get_node(node_id)
        # On a degraded (empty/stale) derived layer a real canon node looks like a genuine miss; surface
        # the flag on the miss too so a caller can tell "not found" from "couldn't project" (review-M2).
        if res is None and self._projection_degraded:
            return {**_NOT_FOUND, "projection_degraded": self._projection_degraded}
        return self._with_degraded(self._scrub_egress(res))

    def get_neighbors(self, node_id: str, relation: str | None = None) -> list:
        # Returns a LIST, which can't carry the projection_degraded flag without changing the tool's
        # shape; the degraded state is observable via the sibling reads (get_node/kg_context/query_graph/
        # kg_status) that DO carry it. _ensure_projected (via _proj) still degrades-not-raises here.
        return self._scrub_egress(self._proj.get_neighbors(node_id, relation=relation))

    def shortest_path(self, source: str, target: str):
        return self._scrub_egress(self._proj.shortest_path(source, target))

    def explain_path(self, nodes: list[str]) -> dict:
        """Trace the associative chain connecting `nodes` over GROUNDED edges only (read-only
        egress, §2). The algorithm — the grounded-only view, deterministic BFS, and the
        nearest-neighbour walk — lives in the pure `pathing` module (review-r5: it was the one
        large inline algorithm in this facade); this method wires the derived graph in and applies
        the facade's egress policy: re-scrub the grounded spans (a secret restored into a canon
        span must not round-trip to the model — review: reads-return-canon-spans-unscrubbed) and
        mirror shortest_path's `projection_degraded` surfacing so an empty result is never
        confused with a degraded projection."""
        from .pathing import explain_grounded_path
        result = explain_grounded_path(self._proj.load_graph(), nodes)
        return self._with_degraded(self._scrub_egress(result))

    def query_graph(self, **kw) -> dict:
        return self._with_degraded(self._scrub_egress(self._proj.query_graph(**kw)))

    def kg_context(self, query: str | None = None, budget: int = 2000) -> dict:
        usable = self._usable_for_reading()
        out = self._with_degraded(self._scrub_egress(self._proj.kg_context(query, budget=budget, usable=usable)))
        return self._explain_held(out)

    def _usable_for_reading(self) -> "set | None":
        """The files the evidence policy accepts, for the readers that hold back what only unusable sources
        could settle (0.22.2, 0.22.3); None on a source hiccup, so the advisory shows as before rather than
        disappearing."""
        try:
            return set(self._usable_files())
        except Exception:  # noqa: BLE001 — never hide the advisory over a source-read problem
            return None

    def _explain_held(self, out: dict) -> dict:
        """Add the policy's level and a hint to `advisory.reexaminable_held`, set by the reader when it held flags
        back: while no source is usable (0.22.2), or, for a flag that records the files that raised it, while
        every one of them is unusable (0.22.3). On 2026-11-22 a policy requiring level 1 over level-4 sources
        still listed 113 rejected items flagged when a preprint was registered; under level 2 they showed again
        because one note counted, and a pass would have re-checked them against that note for nothing."""
        adv = out.get("advisory") if isinstance(out, dict) else None
        held = adv.get("reexaminable_held") if isinstance(adv, dict) else None
        if not isinstance(held, dict):
            return out
        level = self.evidence_policy().required_level
        held["required_level"] = level
        held["hint"] = ("no source is usable under this project's policy (it requires level "
                        f"{level} or better), so none of these verdicts can change; they return once a source at "
                        "that level is registered or the level is lowered"
                        if held.get("reason") == "no-usable-source" else
                        "these items were flagged only by sources the policy does not accept now (below level "
                        f"{level}, unfiltered, retracted or superseded), so re-checking them could change nothing; "
                        "each returns once one of its sources counts")
        return out

    def kg_agenda(self, *, limit: int = 5) -> dict:
        # scrubbed like the sibling reads: the agenda's question strings embed canon labels (§1.9)
        return self._with_degraded(self._scrub_egress(self._proj.kg_agenda(limit=limit)))

    def kg_export(self, kind: str = "all") -> dict:
        """Render the human-facing artifacts (R1): a self-contained `graph.html` + `GRAPH_REPORT.md` under
        the derived dir. Read-only — projects-if-stale, then consumes only the derived layer; never writes
        the canon and never `_atomic_write`s graph.json/index.sqlite. From then on the engine keeps each
        rendered view current (0.15.0, `_refresh_views`); `views=False` here because this call renders the
        views it was asked for."""
        self._ensure_projected(views=False)
        from . import export as _export
        # DELIBERATE, justified path egress (like `_source_info`'s echo of the user's own config): the
        # returned `html_path`/`report_path` are absolute so /kg-view can tell the user WHERE to open the
        # self-contained graph.html — the artifact is unusable without its path, and it lives under the
        # user's own CLAUDE_PLUGIN_DATA. So this is intentionally NOT run through _scrub_error's
        # path-redaction (contrast _projection_degraded / kg_generate notes, which are error text a user
        # never needs). Kept explicit so it isn't mistaken for the §1.9 leak class.
        return self._with_degraded(_export.export(self, kind=kind))

    # ---- divergence surface (FUSION Stages 3-4) --------------------------
    # These live on the facade like every other tool (the module docstring's "the FastMCP wrappers
    # are thin" contract — review-r5: materialize + the fate sync were ~150 lines of real logic in
    # closures inside _register, reachable only by scraping the registered tool table). kg_engine.
    # divergence is imported LAZILY inside each body so this module's import graph stays
    # divergence-free (I3, firewall-tested).

    def _diverge_home(self) -> Path:
        # The USER project, never the plugin data dir: divergence session state is
        # git-friendly project state, like canon — not a cache. The resolution rule
        # (KG_DIVERGE_HOME override first) is single-homed in state.base_dir (review-r5:
        # a hardcoded project path here split a KG_DIVERGE_HOME user's pins/discards
        # between the CLI and these MCP tools, I8).
        from kg_engine.divergence.state import base_dir
        return base_dir(self.project_dir)

    def _sync_materialized_fates(self, project: str) -> list:
        """Unified negative memory (FUSION Stage 4, I8): grounding FALSIFICATIONS flow BACK
        into the brief's discard store. For every materialized pin, read the CURRENT
        epistemic state of its graph items from canon (reads only — verdicts remain
        kg_ground's monopoly); any candidate whose node/edge was actively FALSIFIED
        (`failed`, i.e. in MATERIALIZED_DISCARD_STATES) is added to this brief's discards,
        so no future slate or parent pool ever re-proposes it. Idempotent; fates are
        stamped in materialized.json.

        A merely UNSUPPORTED pin (`rejected` — no verbatim span in the current source) is
        the expected state of a genuinely novel idea awaiting sources, NOT a failure, so it
        is left recoverable and never auto-discarded (that is why the check is against the
        narrow MATERIALIZED_DISCARD_STATES, not the global FAILURE_STATES). Verdict neutrality
        is preserved: the verdict a pin receives is unchanged and identical to a non-pin's —
        only this state-keyed discard consequence was narrowed. Accepted trade-off: a diverge
        pin rejected specifically for being vague/unfalsifiable (the generality confound, §1.6)
        also no longer auto-discards, so a similar idea may reappear in a later slate; the user
        remains the real selector and can discard it in one tap, and burying good novel ideas is
        the primary risk this guards against. (This sync is diverge-brief-scoped and does NOT
        touch /kg-generate negative memory — the write-boundary durability quarantine — which
        still rejects unsupported hypothesized edges into FAILURE_STATES exactly as before.)"""
        from kg_engine.divergence.session import Session as _DSession

        sess = _DSession(project, home=self._diverge_home())
        state = sess.state
        ledger = state.read_materialized()
        if not ledger:
            return []
        try:
            domain = sess.domain
        except Exception:  # no axes snapshot yet — nothing to sync into
            return []
        # The source the fates in this sync are judged against — stamped on each newly-folded entry so a
        # LATER source change can surface it as re-examinable on the brief side (Stage 5, the divergence
        # mirror of the graph R3-mirror). Computed once, off the per-entry loop.
        current_source_sig = self._source_signature()
        newly_discarded: list = []
        changed = False
        for cid, entry in ledger.items():
            if cid in _LEDGER_RESERVED or not isinstance(entry, dict):
                continue  # reserved ledger keys, OR a non-dict value from a corrupt/older ledger — skip
                          # it rather than AttributeError on entry.get() and fail the whole call (the
                          # read-only siblings _reexaminable_discards/_unseal_discards already guard this).
            if entry.get("fate") in FAILURE_STATE_VALUES:
                # Already folded. A pre-Stage-5 entry has a `fate` but no `fate_source_sig`; stamp the
                # CURRENT source as its baseline ONCE so a LATER source change can surface it as
                # re-examinable — otherwise it stays PERMANENTLY non-re-examinable (review-r8-14).
                # Mirrors the graph cold-start rule (establish a baseline now, diff against it later): the
                # sig equals `current` right after backfill, so this never causes a false surface.
                if (entry.get("fate") == EpistemicState.FAILED.value
                        and "fate_source_sig" not in entry and current_source_sig):
                    entry["fate_source_sig"] = current_source_sig
                    changed = True
                continue  # already folded into discards
            # An entry the user EXPLICITLY un-sealed against the CURRENT source stays out of discards
            # until the source changes again (or they re-ground the still-`failed` graph item) — otherwise
            # this very sync would re-fold it and silently undo the un-seal (Stage 5). A source change
            # moves the signature, lifting the guard, so a still-falsified pin re-folds (and re-surfaces
            # as re-examinable) exactly as before. Read-only otherwise; never touches a verdict.
            if entry.get("unsealed_source_sig") and entry.get("unsealed_source_sig") == current_source_sig:
                continue
            failed_state = None
            # Both loops below tolerate ANY read fault on a referenced note, not just FileNotFoundError
            # (§1.2, and the posture of every other read_node call site: _owner_of_edge, kg_ground,
            # kg_rename, kg_merge, _refresh_baseline, projector._full_note_for_terms all catch broadly).
            # A note that is malformed rather than MISSING — a hand-edit that broke the frontmatter, a
            # BOM, a CR-only file — raises ValueError from node_from_markdown, and a ledger id that is
            # not a clean slug raises ValueError from node_path. Narrowing to FileNotFoundError let one
            # such note escape through _tool_result and turn the WHOLE kg_diverge_recall /
            # kg_diverge_metrics call into {ok: False}, instead of skipping that one entry. An unreadable
            # note simply yields no fate this sync; the next one retries it (review-r12).
            for node_id in entry.get("nodes", ()):
                try:
                    node = self.canon.read_node(node_id)
                except Exception:  # noqa: BLE001 — one bad note must not fail the whole fate sync
                    continue
                if node and node.epistemic_state in MATERIALIZED_DISCARD_STATES:
                    failed_state = node.epistemic_state.value
            for ref in entry.get("edges", ()):
                owner, ref_edge_id = ref.get("owner"), ref.get("id")
                try:
                    node = self.canon.read_node(owner) if owner else None
                except Exception:  # noqa: BLE001 — one bad note must not fail the whole fate sync
                    continue
                for e in (node.edges if node else ()):
                    if e.id == ref_edge_id and e.epistemic_state in MATERIALIZED_DISCARD_STATES:
                        failed_state = e.epistemic_state.value
            if failed_state:
                state.add_discard(domain, cid)
                entry["fate"] = failed_state
                # Record the source this failure was fated against (Stage 5). Kept ON THE LEDGER ENTRY
                # only — the returned `newly_discarded` record shape is UNCHANGED ({candidate, fate}), so
                # existing callers/tests that dict-compare it stay green.
                entry["fate_source_sig"] = current_source_sig
                newly_discarded.append({"candidate": cid, "fate": failed_state})
                changed = True
        if changed:
            state.write_materialized(ledger)
        return newly_discarded

    def _reexaminable_discards(self, project: str) -> list:
        """The divergence mirror of the graph R3-mirror advisory (Stage 5): materialized-pin failures
        (`fate == "failed"`) that were fated against a source set which has since CHANGED, so the brief's
        permanent negative memory (I8) deserves a re-look. SURFACE-ONLY — it removes nothing and clears
        no fate (that is the explicit un-seal lever); the discard stays sealed until the user un-seals it.
        Empty when no source is configured. An entry fated before this feature (no `fate_source_sig`) is
        not surfaced on the FIRST post-upgrade sync — there is no baseline source to diff against — but
        `_sync_materialized_fates` then backfills its baseline to the current source, so a subsequent
        source change surfaces it normally (a one-projection lag, not a false burst)."""
        from kg_engine.divergence.session import Session as _DSession

        sess = _DSession(project, home=self._diverge_home())
        ledger = sess.state.read_materialized()
        if not ledger:
            return []
        current = self._source_signature()
        if not current:
            return []  # no source configured → nothing to re-examine (mirror the graph advisory)
        out: list = []
        for cid, entry in ledger.items():
            if cid in _LEDGER_RESERVED or not isinstance(entry, dict):
                continue
            if (entry.get("fate") == EpistemicState.FAILED.value
                    and "fate_source_sig" in entry
                    and entry.get("fate_source_sig") != current):
                out.append({"candidate": cid, "fate": entry["fate"],
                            "reason": "source-set-changed-since-judged"})
        return out

    def _unseal_discards(self, project: str, candidate_ids: list) -> list:
        """The EXPLICIT un-seal lever (Stage 5): for each named candidate THAT IS CURRENTLY
        RE-EXAMINABLE (a materialized `fate == "failed"` pin whose source set has changed since it was
        fated — exactly the set `_reexaminable_discards` surfaces), drop it from the brief's discards
        (return it to the proposal pool) and clear its `fate` in materialized.json so it can be
        re-materialized / re-grounded against the new source. Records `unsealed_source_sig` so the next
        fate-sync does NOT immediately re-fold the still-`failed` graph item (see _sync_materialized_fates).
        NEVER auto-invoked and NEVER touches a graph verdict.

        A requested cid that is NOT currently re-examinable — a genuine user discard, an unknown id, or a
        failed pin whose source has not changed — is IGNORED, never revived: the brief's permanent negative
        memory (I8) stays sealed outside the surfaced set, and the return list is the candidates ACTUALLY
        un-sealed, not merely the ones requested (review-r8-6)."""
        from kg_engine.divergence.session import Session as _DSession

        # coerce a bare string so reexamine="c1" un-seals "c1", not the chars "c"+"1" (review-r8-11)
        if isinstance(candidate_ids, str):
            candidate_ids = [candidate_ids]
        requested = {str(c) for c in (candidate_ids or [])}
        # gate on the advisory's current re-examinable set — the lever's ONLY licensed inputs.
        allowed = {d["candidate"] for d in self._reexaminable_discards(project)}
        targets = requested & allowed
        if not targets:
            return []
        sess = _DSession(project, home=self._diverge_home())
        state = sess.state
        try:
            domain = sess.domain
        except Exception:  # no axes snapshot yet — no discard namespace to un-seal from
            return []
        current_source_sig = self._source_signature()
        ledger = state.read_materialized()
        unsealed: list = []
        changed = False
        for cid in sorted(targets):
            state.remove_discard(domain, cid)  # return to the proposal pool (locked read-modify-write)
            entry = ledger.get(cid) if isinstance(ledger, dict) else None
            if isinstance(entry, dict):
                entry.pop("fate", None)          # clear the failure fate — re-open for re-grounding
                entry.pop("fate_source_sig", None)
                entry["unsealed_source_sig"] = current_source_sig
                changed = True
            unsealed.append(cid)
        if changed:
            state.write_materialized(ledger)
        return unsealed

    def kg_diverge_materialize(self, project: str, candidate_ids=None,
                               node_type: str = "claim", edges=None, cliche_ids=None) -> dict:
        """Materialize PINNED ideas into the graph — the EXPLICIT action (nothing enters the
        graph implicitly; kickoff Q5). Each pinned candidate becomes a node in the hypothesized
        lane via the propose door (kg_propose -> kg_write -> boundary): it lands
        `provenance=hypothesized, epistemic_state=unverified`, carrying its full lineage in the
        node body. `candidate_ids` defaults to every pin with a live session record; a pin from
        an ENDED session has no record left (I10) and is reported as skipped. Optional `edges`
        transit the SAME boundary (claimed verdicts stripped, text-claim provenance refused).

        `cliche_ids` (0.20.0) carries clichés of the session's map through the same door, each as a
        `cliche-<brief>-<id>` node whose body ends with a `[cliche] …` line instead of the pin's
        `[diverge] pinned …` one. The grounder treats it as an ordinary hypothesis: grounded with
        support, rejected without. With `cliche_ids` and no `candidate_ids`, no pin goes in. A cliché
        materialization is kept apart in the ledger (`_cliches`), so a failed cliché never joins the
        brief's discards."""
        from kg_engine.divergence.session import Session as _DSession

        sess = _DSession(project, home=self._diverge_home())
        state = sess.state
        domain = sess.domain
        spec = sess.spec
        open_axis = spec.primary_axis
        session_id = state.read_session().get("session_id", "")
        pins = state.read_pins(domain)
        cand_store = state.read_candidates()

        if candidate_ids is not None:
            wanted = [str(c) for c in candidate_ids]
        else:
            wanted = list(pins) if cliche_ids is None else []
        results: list[dict] = []
        nodes_payload: list[dict] = []
        node_for_cid: dict[str, str] = {}
        node_for_cliche: dict[str, str] = {}
        if cliche_ids is not None:
            if isinstance(cliche_ids, str):
                cliche_ids = [cliche_ids]
            mapped = {str(c.get("id")): c for c in state.read_cliches()}
            for oid in [str(c) for c in cliche_ids]:
                c = mapped.get(oid)
                if not c or not str(c.get("text") or "").strip():
                    results.append({"cliche": oid, "status": "refused",
                                    "reason": "unknown-cliche: not in this session's cliché map"})
                    continue
                text = str(c["text"]).strip()
                node_id = f"cliche-{slug(project)}-{slug(oid)}"
                label = text if len(text) <= 80 else text[:77] + "..."
                lineage = (f"[cliche] id={oid} role={c.get('role', '')} brief={project} "
                           f"session={session_id}")
                nodes_payload.append({"id": node_id, "label": label, "node_type": node_type,
                                      "body": f"{text}\n\n{lineage}\n"})
                node_for_cliche[oid] = node_id
        for cid in wanted:
            if cid not in pins:
                results.append({"candidate": cid, "status": "refused",
                                "reason": "not-pinned: materialization is an explicit "
                                          "action on PINNED ideas only"})
                continue
            rec = cand_store.get(cid)
            if not rec or not rec.get("text"):
                results.append({"candidate": cid, "status": "skipped",
                                "reason": "no-session-record: geometry state is session-"
                                          "ephemeral (I10) — re-ingest this idea in the "
                                          "current session, then materialize"})
                continue
            text = str(rec["text"]).strip()
            descriptor = rec.get("descriptor") or {}
            mechanism = str(descriptor.get(open_axis.name, "")) if open_axis else ""
            operator = str((rec.get("genealogy") or {}).get("operator_id", ""))
            node_id = f"idea-{slug(project)}-{slug(cid)}"
            label = text if len(text) <= 80 else text[:77] + "..."
            lineage = (f"[diverge] pinned candidate={cid} brief={project} "
                       f"session={session_id} mechanism={mechanism!r} operator={operator}")
            nodes_payload.append({"id": node_id, "label": label, "node_type": node_type,
                                  "body": f"{text}\n\n{lineage}\n"})
            node_for_cid[cid] = node_id

        edges_payload: list[dict] = []
        for e in (edges or []):
            e = dict(e or {})
            # candidate_id is OUR routing key (ledger mapping), not a boundary field —
            # the boundary's extra="forbid" would rightly reject it as schema-invalid.
            e.pop("candidate_id", None)
            marker = (f"[diverge] pinned brief={project} session={session_id}")
            e["notes"] = f"{e.get('notes', '')} {marker}".strip()
            edges_payload.append(e)

        if not nodes_payload and not edges_payload:
            return {"ok": True, "materialized": 0, "results": results}

        out = self.kg_propose({"nodes": nodes_payload, "edges": edges_payload},
                              message="kg_diverge_materialize")

        by_id = {d.get("id"): d for d in out.get("details", [])}
        ledger = state.read_materialized()
        for cid, node_id in node_for_cid.items():
            detail = by_id.get(node_id, {})
            status = detail.get("disposition", "UNKNOWN")
            results.append({"candidate": cid, "status": status, "node": node_id,
                            "reason": detail.get("reason", "")})
            if status in PERSISTED_DISPOSITIONS:
                entry = ledger.setdefault(cid, {"nodes": [], "edges": []})
                if node_id not in entry["nodes"]:
                    entry["nodes"].append(node_id)
                entry["session"] = session_id
        for oid, node_id in node_for_cliche.items():
            detail = by_id.get(node_id, {})
            status = detail.get("disposition", "UNKNOWN")
            results.append({"cliche": oid, "status": status, "node": node_id,
                            "reason": detail.get("reason", "")})
            if status in PERSISTED_DISPOSITIONS:
                bucket = ledger.get("_cliches")
                if not isinstance(bucket, dict):
                    bucket = ledger["_cliches"] = {}
                entry = bucket.setdefault(oid, {"nodes": []})
                if node_id not in entry["nodes"]:
                    entry["nodes"].append(node_id)
                entry["session"] = session_id
        for e, raw in zip(edges_payload, edges or []):
            eid = edge_id(e.get("source", ""), e.get("relation", ""), e.get("target", ""))
            detail = by_id.get(eid, {})
            if detail.get("disposition") in PERSISTED_DISPOSITIONS:
                cid = str((raw or {}).get("candidate_id", "")) or "_edges"
                entry = ledger.setdefault(cid, {"nodes": [], "edges": []})
                ref = {"id": eid, "owner": e.get("source", "")}
                if ref not in entry["edges"]:
                    entry["edges"].append(ref)
                entry["session"] = session_id
        state.write_materialized(ledger)

        materialized_count = sum(1 for r in results if r.get("status") in PERSISTED_DISPOSITIONS)
        result = {"ok": bool(any(out.get("dispositions", {}).get(d, 0) for d in PERSISTED_DISPOSITIONS)),
                  "materialized": materialized_count,
                  "results": results, "propose": out}
        # Advisory only (never a disposition, a return-field change, or a ledger write): if a source is
        # already configured, remind the operator that grounding these hypothesized pins against THAT source
        # will (correctly) leave a genuinely novel idea `unverified` — a novel idea has no in-source span by
        # construction — until supporting sources are gathered. The intended path is to add sources for the
        # pins worth promoting, not to read the leftover `unverified` state as a failure. (Part C.)
        pins_in = sum(1 for r in results if "candidate" in r and r.get("status") in PERSISTED_DISPOSITIONS)
        cliches_in = materialized_count - pins_in
        if self.notes_path is not None and pins_in:
            result["advisory"] = (
                "A source is already configured. Grounding these pins against it will correctly leave a "
                "genuinely novel idea `unverified` (novelty has no in-source span yet) — it is NOT falsified "
                "and stays recoverable in the lane. To promote a pin, gather supporting sources for it, then "
                "ground; only an actively-falsified pin folds back into this brief's discards.")
        if cliches_in:
            result["cliche_advisory"] = (
                "A cliché is an ordinary hypothesis: /burgess:kg-ground grounds it when a source supports it "
                "and rejects it when none does, into the failure memory like any proposal. It never joins "
                "this brief's discards.")
        return result


# --------------------------------------------------------------------------- MCP wiring


def adopt_shared_derived(root: "str | Path", project_data: "str | Path", project: "str | Path") -> list:
    """Carry over, once, what the shared derived layer of 0.22 and earlier held for THIS project (0.23.0): the
    names of the files copied. Through 0.22.4 every project wrote `<KG_DATA>/derived/`, so it holds the index of
    the project last opened and the /burgess:kg-generate ledger of the project that last ran it, maybe two
    different projects. Each file goes where its content belongs:

    - `index.sqlite` and `graph.json` when the index was built from this canon (its notes and the canon's agree
      by 90% or more), so its re-examination flags survive the move; else this project's first read rebuilds;
    - `generations.json` when half or more of the nodes it tracks are in this canon.

    Copies, never moves: the shared folder stays as it was, for the other projects to take their part. Nothing
    is copied over a file the project already has. Fail-silent: a failure only means a rebuild."""
    root, project_data, project = Path(root), Path(project_data), Path(project)
    legacy, target = root / envconfig.DERIVED_DIRNAME, project_data / envconfig.DERIVED_DIRNAME
    adopted: list = []
    if not legacy.is_dir():
        return adopted
    try:
        here = {q.stem for q in (project / "canon").glob("*.md")}
    except OSError:
        return adopted
    if not here:
        return adopted
    try:
        target.mkdir(parents=True, exist_ok=True)
        old_db, new_db = legacy / envconfig.INDEX_DB_NAME, target / envconfig.INDEX_DB_NAME
        if old_db.is_file() and not new_db.exists():
            # a proper file URI (percent-encoded, `file:///C:/…` on Windows), read-only and, unless a write-ahead
            # log still holds data, immutable, so SQLite creates no -shm/-wal beside it (0.23.1): through 0.23.0
            # the read left those two side files in the shared folder
            wal = old_db.with_name(old_db.name + "-wal")
            immutable = "" if (wal.is_file() and wal.stat().st_size > 0) else "&immutable=1"
            src = sqlite3.connect(old_db.resolve().as_uri() + "?mode=ro" + immutable, uri=True)
            try:
                row = src.execute("SELECT value FROM meta WHERE key='file_hashes'").fetchone()
                notes = set(json.loads(row[0])) if row and row[0] else set()
                if notes and len(notes & here) / len(notes | here) >= 0.9:
                    dst = sqlite3.connect(str(new_db))
                    try:
                        src.backup(dst)
                    finally:
                        dst.close()
                    adopted.append(envconfig.INDEX_DB_NAME)
                    graph = legacy / "graph.json"
                    if graph.is_file() and not (target / "graph.json").exists():
                        shutil.copy2(graph, target / "graph.json")
                        adopted.append("graph.json")
            finally:
                src.close()
        ledger = legacy / "generations.json"
        if ledger.is_file() and not (target / "generations.json").exists():
            tracked = (json.loads(ledger.read_text(encoding="utf-8")) or {}).get("tracked") or {}
            if tracked and sum(1 for nid in tracked if nid in here) * 2 >= len(tracked):
                shutil.copy2(ledger, target / "generations.json")
                adopted.append("generations.json")
    except Exception as e:  # noqa: BLE001 — a failed adoption only costs a rebuild, never the server
        logger.warning("could not carry over the shared derived layer (%s); this project rebuilds its own", e)
    if adopted:
        logger.info("carried over from the shared derived layer for this project: %s", ", ".join(adopted))
    return adopted


def build_engine_from_env(*, project=None, data=None, source=None, pack=None) -> KGEngine:
    """Construct a KGEngine from environment config, with optional explicit overrides (CLI flags win
    over env). The resolution RULES — the `${user_config.*}` placeholder filter (an unsubstituted
    literal reads as unset, so the documented `examples/source.md` fallback still fires; review-r4:
    opt-skips-placeholder-filter), the source/pack precedence and project-relative defaults — are
    single-homed in ``envconfig`` (review-r5), shared with the PreToolUse hook and the lightrag arm,
    so the hook can never again resolve a DIFFERENT source/pack/metrics than the server. This
    function keeps only what is server-specific: the explicit-override layering and the flood rate
    limit; every caller (MCP server, headless backend) gets identical behavior."""
    project = project or envconfig.resolve_project(os.getcwd())
    # Each project has its own derived layer under the plugin's data dir (0.23.0); an explicit `data` (a CLI
    # flag) is taken as given, and with no KG_DATA KGEngine defaults to <project>/DATA_DIRNAME, its own already.
    root = _clean_env("KG_DATA")
    if not data and root:
        data = envconfig.resolve_project_data_dir(project)
        adopt_shared_derived(root, data, project)
    src = envconfig.resolve_source(project, explicit=source)
    pack_path = envconfig.resolve_pack_path(project, explicit=pack)
    try:
        rate = float(os.environ["KG_MAX_EDGES_PER_KB"])
        if not math.isfinite(rate) or rate < 0:  # 'nan'/'inf'/negative would crash or disable the limiter
            rate = DEFAULT_MAX_EDGES_PER_KB
    except (KeyError, ValueError):
        rate = DEFAULT_MAX_EDGES_PER_KB
    return KGEngine(project, data, source_path=src, pack_path=pack_path,
                    sensitivity=envconfig.plugin_option("SENSITIVITY", "medium"),
                    metrics_mode=envconfig.plugin_option("METRICS_MODE", "structure_only"),
                    max_edges_per_kb=rate)


# How long an answer of `kg_ground_item` may be and still be shown to its grounder (0.38.29). Claude Code saves an MCP
# tool's answer past 50,000 characters to a file, unless the tool declares a longer one, and a grounder has no tool to
# read a file. An item's first answer was 42,105 characters at the most in the field (2026-12-30), and its views can
# add up to more: up to six sections of 3,000 characters each in `support_context`, `search_context` and `waited`.
# Checked that day on Claude Code 2.1.316 and 2.1.358: 65,802 characters came whole from a tool that declares this and
# went to a file from one that does not.
_WHOLE_ANSWER = {"anthropic/maxResultSizeChars": 100_000}


def _tool_result(fn):
    """Uniform transport-error envelope for every MCP tool (finding: mixed-error-architecture). A RAISED
    exception (e.g. a mid-read sqlite/networkx error escaping a pure-read tool, or a BrokenPipeError /
    EOFError / ConnectionResetError on the stdio transport — all `Exception` subclasses) becomes a
    structured {ok:False, error, error_kind} result + a logged traceback, instead of bubbling into the
    transport serve loop and killing the process. The next request is served normally. SUCCESS returns
    pass through UNCHANGED — including the deliberate {ok:False} DOMAIN dispositions (a locked vault, a
    refused verdict) and the reads' own shapes ({path:...}, {error:"not found"}, lists, None): transport
    ok/error and domain disposition are two ORTHOGONAL axes, so the envelope never collapses a domain
    result into a transport error (the never-stall contract, §2.4/§4).

    It deliberately catches `Exception`, NOT `BaseException`: an `asyncio.CancelledError`,
    `KeyboardInterrupt`, or `SystemExit` MUST propagate so cooperative cancellation / shutdown still
    works (swallowing a CancelledError would hang the framework's cancel of that one request). Per-request
    cancellation already aborts only that request — the mcp serve loop isolates each handler in its own
    task and returns tool errors as messages (raise_exceptions=False) — so a cancelled call never takes
    the loop down. functools.wraps keeps the wrapped signature so FastMCP still builds the right tool
    schema, and the manifest scrape still recognises the `def`."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        wd = _WATCHDOG
        if wd is not None:
            wd.enter(fn.__name__)
        try:
            return fn(*args, **kwargs)
        except Exception as e:  # noqa: BLE001 — uniform transport envelope; a tool must never crash the call
            # Log the RAW exception locally (server.log is a local diagnostic, not egress), but SCRUB the
            # returned `error` so a raised exception can't leak an absolute path or un-scrubbed canon
            # content back across the §1.9 egress to the session. `error_kind` (the type name) is verbatim.
            logger.warning("MCP tool %s raised %s: %s", fn.__name__, type(e).__name__, e, exc_info=True)
            return {"ok": False, "error": _scrub_error_text(str(e), sensitivity=_active_sensitivity()),
                    "error_kind": type(e).__name__}
        finally:
            if wd is not None:
                wd.exit()
    return wrapper


def _register(mcp, engine: KGEngine) -> None:
    # Expose the engine to the module-scope tool envelope so it scrubs error egress at the CONFIGURED
    # sensitivity (review: error-envelope-ignores-configured-sensitivity).
    global _ACTIVE_ENGINE
    _ACTIVE_ENGINE = engine

    @mcp.tool()
    @_tool_result
    def kg_ping() -> dict:
        """Health check: returns the engine version and configuration."""
        return engine.kg_ping()

    @mcp.tool()
    @_tool_result
    def kg_scrub(text: str | None = None) -> dict:
        """Egress PII/secret scrub (§1.9): redact a snippet (or the source) with consistent placeholders
        before handing text to a subagent; the canon later restores spans to the original."""
        return engine.kg_scrub(text)

    @mcp.tool()
    @_tool_result
    def kg_write(payload: dict, idempotency_key: str | None = None,
                 construction: str | None = None, source: str | None = None) -> dict:
        """Validate an extraction payload at the boundary and write accepted/demoted nodes & edges. The
        response carries a deterministic `receipt` (a hash of the payload's target ids); pass an
        `idempotency_key` to make a retry of a write whose transport response was lost a TRUE no-op that
        replays the identical receipt + dispositions (`idempotent_replay: True`) instead of a second pass.
        Without a key the write is still idempotent by canonical id — a re-send creates no duplicates.

        `construction` (optional) routes this SAME key-free, span-verified write to a separately-named
        second construction's alternate canon under `<project>/.kg/constructions/<slug>/` instead of the
        primary canon — the in-session "second construction" `/burgess:kg-perturb` cross-generates against
        (§9/§15). `source` names the second source document so spans verify against IT. Omit both for the
        normal primary-canon write.

        This is the TEXT-CLAIM lane: every edge it accepts carries a span verified against the source. An
        item claiming `provenance=hypothesized` is REJECTED with `write-lane-hypothesis` — use `inferred`
        (still with a verbatim span) for a relation inferred across sentences; proposals go to kg_propose.
        An edge that names no configured `source_file` gets the one configured file that holds its span (`placed`
        lists these); when several hold it, its file is left as sent. An edge the canon already holds with a
        verdict is QUARANTINED (collapses-into-known-failure or -verdict). `restated` lists those a grounder will
        judge again at the next /burgess:kg-ground, on the passage you sent: a rejected or obsolete claim, or a
        grounded one whose own passage left its file, that no grounder has judged on it."""
        return engine.kg_write(payload, idempotency_key=idempotency_key,
                               construction=construction, source=source)

    @mcp.tool()
    @_tool_result
    def kg_propose(payload: dict, construction: str | None = None,
                   source: str | None = None) -> dict:
        """Propose hypothesized candidates (PLAN Stage 1: the propose lane). Forces every item to
        provenance=hypothesized (a discovery-mechanism proposal, no span needed) and REFUSES any
        span-present/inferred text claim with reason `propose-lane-text-claim` — text claims belong on
        kg_write. Candidates land `unverified`; only kg_ground (with support) can ever promote them.
        `construction`/`source` route the proposal to a named second construction's alternate canon
        exactly like kg_write (§9/§15); omit both for the primary canon.
        An edge may carry the `passage` object an ensemble candidate came with (copy it unchanged): when
        its span verifies against a configured source, the proposal's notes open with it and
        kg_ground_item shows it to the grounder; otherwise nothing is kept. It is never the proposal's
        span. `passages` reports the `recorded` edge ids and the `not_recorded` ones with the reason."""
        return engine.kg_propose(payload, construction=construction, source=source)

    @mcp.tool()
    @_tool_result
    def kg_ground(target_id: str, verdict: str, kind: str = "edge", note: str = "",
                  support_span: str = "", support_note: str = "", lead: str = "",
                  refuted_by: str = "") -> dict:
        """Apply a grounding verdict to an edge or node: grounded, rejected, failed, obsolete, or unverified (only
        to withdraw the grounding of a pin, or of a claim judged again on request). Your contract (the grounder's
        prompt) says which verdict each case takes and what to report; this lists what the engine checks.
        Verdicts applied through this tool are always the agent's: a human verdict cannot be forged here (§1.4).
        `note` is appended to an edge's `notes`; for kind='node' it is kept in the node's body as the paragraph
        'verdict (<state>): <note>' (a node has no notes field), so say why there too. To PROMOTE a hypothesized
        edge or node to grounded, supply support: `support_span` (a verbatim source substring, which makes it
        span-present and records its file) or `support_note` (an external citation, recorded as unchecked: it
        becomes inferred). Without either the promotion is refused (`hypothesis-needs-support`), and a
        hypothesized edge into a rejected, failed or obsolete node is refused (`hypothesis-into-non-live-node`).
        An edge that already carries its span may be grounded on another passage: `support_span` from a usable
        source, recorded beside the span.
        `lead`, with `rejected` only: the edge the span does state instead, as '<head-id> <relation> <tail-id>'
        (a pack relation; a new node gets a new slug id), which /burgess:kg-build --leads writes from the rejected
        edge's span. A bad lead, or one on an edge with no span, is refused before any state change. A lead to a
        node the canon does not hold is refused as `nodes-not-asked` until kg_ground_item was asked for the edge's
        `known_nodes` (0.35.2). A verdict that changes an edge's state without a lead withdraws the lead its notes
        held (`lead: none`, returned as `lead_withdrawn`); one that keeps its state re-confirms it, with its time
        and its lead.
        Levels: support must lie in a source usable under the project's policy (`support-not-usable`). `failed`
        takes `refuted_by`, the counter-edge (attacked_by, confounded_by or collapses_into, touching the claim)
        whose span refutes it, required once any external source is registered. An unusable source refutes
        nothing (`failed-by-unusable-source`), and a lower level cannot fail a higher one
        (`failed-by-lower-level`): a refused failed leaves the counter-edge standing as a visible dispute.
        A claim whose passage left its file (`span_gone`) is grounded with `support_span`, the passage that states
        it now, and its span moves there (`reanchored`), or it is marked `obsolete`. It is never rejected
        (`span-gone-not-rejected`), and `obsolete` is refused until you asked kg_ground_item once with your own
        `terms` (`terms-not-asked`).
        Held for a second grounder: a grounded verdict found after a `terms` request, a `failed` on a `[diverge]`
        pin, a rejection or withdrawal of a claim judged again on request, a grounding of a rejected claim judged
        again on request, and a grounding that moves a rejected claim's span to another passage of its file. Such
        a verdict changes nothing and answers `held: true, needs_confirmation: true`: report it as held.
        kg_ground_plan queues the item last, marked `confirm`, and its new grounder confirms the verdict
        (`confirmed: true`) or declines it, as your contract says. Other refusals name their rule, among them
        `span-gone-needs-passage`, `withdraw-not-waiting`, `withdraw-not-allowed`, `move-held-needs-passage` and
        `move-not-held`."""
        return engine.kg_ground(target_id, verdict, by="agent", kind=kind, note=note,
                                support_span=support_span, support_note=support_note, lead=lead,
                                refuted_by=refuted_by)

    @mcp.tool()
    @_tool_result
    def kg_rejudge(edges: list[str] | str = "", before: str = "", limit: str | int | None = "") -> dict:
        """Ask for grounded claims, or rejected ones named by id (0.32.0), to be judged again under the grounders'
        rules as they read now, by /burgess:kg-ground (`--rejudge`). A verdict is given under the rules of its day,
        and the rules change. Name the claims in `edges` (edge ids), or give `before`, a date (YYYY-MM-DD, UTC):
        every claim grounded before it (never a rejected one). More than `limit` of those (20 unless given; `all` for
        every one) are sampled, the same sample for the same date, and `candidates` counts them all. A claim
        qualifies when it is grounded or rejected, has a span of its own, was not judged by a person, its passage is
        still in its file, and no verdict on it is held; a rejected one also needs both ends live and its span in a
        source the project accepts. The others come back in `skipped` with the reason (`not-found`, `no-verdict`,
        `refuted`, `obsolete`, `no-span`, `human-verdict`, `span-gone`, `file-not-among-sources`, `end-not-live`,
        `support-not-usable`, `held`), counted in `not_eligible` for a date, and a claim already asked for in
        `already_open`. Each claim in `requested` stays in kg_ground_plan, marked `rejudge`, until a verdict answers
        it; its grounder judges it without the reasons of its earlier verdict, and a verdict that overturns it (the
        rejection or the withdrawal of a grounded claim, the grounding of a rejected one) is held for a second
        grounder. Writes only the grounder-request ledger beside the canon: no verdict changes here."""
        return engine.kg_rejudge(edges, before, limit)

    @mcp.tool()
    @_tool_result
    def kg_rename(old_id: str, new_id: str) -> dict:
        """Rename a node and rewrite every edge endpoint referencing it. STRICT: refuses when `new_id`
        already exists (a name collision is never silently a merge — use kg_merge for that)."""
        return engine.kg_rename(old_id, new_id)

    @mcp.tool()
    @_tool_result
    def kg_merge(from_id: str, into_id: str, node_type: str = "", user_accepts_loss: bool = False) -> dict:
        """Deliberately MERGE node `from_id` into the existing node `into_id` (both must exist), then
        retire `from_id`. Rewrites every edge endpoint `from_id`→`into_id`; where that collides two edges
        on one canonical id they are DEDUPED — failed/rejected negative information is sticky and never
        pruned (§1.7), else grounded beats unverified, and the verbatim span + verdict note are kept, with
        the other edge's passages beside them as `also stated:`, so the section it quoted stays covered;
        no verdict/span is ever forged, upgraded, or invented. Self-loops the rewrite creates are dropped.
        Merge only the pairs the user named. Keeps `into_id`'s node_type/label and REFUSES a merge across two
        different declared node_types (`from_type`, `into_type`) unless `node_type` says which of the two the one
        node keeps (0.40.0): that is the user's choice too, so ask, and never choose it yourself (a type
        you showed beside a pair they accept is their choice). `into_id` keeps
        `from_id`'s names as `also_called`, and builds and searches find it by them from then on.
        A merge that would lose verified claims is REFUSED and changes nothing (0.42.2): `would_lose` counts them
        (`verified`) and lists them (`claims`): each claim with its passage, what it `becomes` (`rejected` or `failed`
        when the other node holds the same claim judged so, `against`; `dropped` when it relates the two nodes) and
        `corrects` when a grounder wrote it to correct that rejected one, a sign that the two are not one concept. Tell
        the user, and pass `user_accepts_loss: true` only when they still want the merge knowing that (a loss you showed
        beside a pair they accept is known). The answer then gives `verified_lost`, and `judged_again`, the claims left
        rejected that the next /burgess:kg-ground judges again on the lost passage.
        A node judged `rejected` or `failed` merges only with one that has the same verdict (0.42.4): else the answer
        gives `judged`, with the reason, and `judge_again`, the command for the user. Nothing overrides that.
        Returns the edges rewritten/deduped/dropped and the final counts."""
        return engine.kg_merge(from_id, into_id, node_type, user_accepts_loss)

    @mcp.tool(meta=_WHOLE_ANSWER)
    @_tool_result
    def kg_concept_list(since: str = "", part: int = 1) -> dict:
        """The graph's concepts for the `kg-matcher` subagent, which looks for one concept written under two names.
        One line each, `id | label | type | definition`: `new`, the ones created at or after `since` (the
        `planned_at` of a build's first plan), and `known`, the ones before it. Without `since` every concept is
        `new`: the whole graph is compared. A long list comes in `parts`: ask for each one with `part`.
        `near_names` are pairs of ids this build wrote under near-identical names, to judge with the rest.
        Proposals and concepts judged not to stand are left out. Text is egress-scrubbed. Read-only."""
        return engine.kg_concept_list(since, part)

    @mcp.tool(meta=_WHOLE_ANSWER)
    @_tool_result
    def kg_same_concepts(pairs: list, since: str = "", offer_to_user: bool = False) -> dict:
        """Read the passages of pairs that may be one concept, and offer some to the user. It merges nothing and writes
        nothing to the canon: the user says which pairs to merge. For the `kg-matcher` subagent. First, `pairs` as `[{a, b}]` (ids from
        kg_concept_list, at most 40 a call, `since` as it was given there): each pair comes back with both
        definitions and up to three passages per concept (`claims`), and `would_lose` when merging them would lose
        verified claims (0.42.2, as kg_merge lists them). Then, in a build, with `offer_to_user: true`,
        the pairs to ask the user about, each `{a, b, keep, node_type, why}`: `keep` is the id whose name would
        stay, `node_type` the type proposed when the two differ, `why` at most 200 characters. The build's next plan
        lists them as `possible_duplicates`. An empty list with `offer_to_user: true` says there is none.
        `problems` names each pair not taken, and why: an unknown id, neither of them new, or `not-read`, when its
        passages were not asked for first."""
        return engine.kg_same_concepts(pairs, since, offer_to_user)

    @mcp.tool()
    @_tool_result
    def kg_metrics(digest: bool = False) -> dict:
        """Summary counts: nodes, edges, edges by epistemic state. `digest=true` adds `canon_digest`, a
        sha256 of the canon's note files (names and bytes): two equal digests mean no note changed in
        between. /burgess:kg-perturb compares it across its second construction's build, because a write that
        lost its construction routing rewrites the graph's existing nodes without changing any count."""
        # The default call keeps 0.19.0's exact shape, so anything standing in for engine.kg_metrics with
        # the old no-argument signature (tests/test_resilience.py patches it) is called as before.
        return engine.kg_metrics(digest=True) if digest else engine.kg_metrics()

    @mcp.tool()
    @_tool_result
    def kg_status() -> dict:
        """Cheap, projection-FREE status + coverage probe — confirm build progress and RESUME a partial
        build after any transport hiccup without grepping the filesystem. Reads ONLY the canon (+ source
        text for coverage); never triggers/refreshes the derived layer. Returns node/edge counts, edges
        by epistemic state, the still-`unverified` grounding-queue size, the engine-resolved `source`
        (`{path, exists, files}` — /burgess:kg-build reads the source path from HERE, not a shell env var, so a
        configured source_path is never silently ignored), and which source files/`##` sections already
        have an anchored edge. Unlike kg_metrics it never opens the derived db."""
        return engine.kg_status()

    @mcp.tool()
    @_tool_result
    def kg_build_plan(arguments: str = "", configured_wave_size: str | int | None = "", since: str = "") -> dict:
        """Plan a /burgess:kg-build: the configured source files to build, each file's sections (numbered, 0 being
        the text before the first heading, with title, size and whether a span-present edge covers them), and the
        wave size. A covered section
        with nothing new to read is no row: its number is in the file's `covered_sections`, and
        `sections_covered` counts them. Pass the
        command's typed `$ARGUMENTS` VERBATIM as `arguments` — the engine splits it: an optional subset
        (a file, folder or glob inside the configured source_path) and an optional trailing wave size —
        and the `extract_wave_size` option as the command text carries it as `configured_wave_size`.
        An uncovered section marked `edgeless` had an extraction that wrote no edge from it
        (kg_record_edgeless_section), and its text and the pack's types are unchanged since: it is not
        extracted again. A covered section marked `changed` holds paragraphs, list items or table rows no
        extraction read (text added or rewritten after it was built): it is extracted again, for what is new,
        and `sections_changed` counts these. A covered section no build drew a claim from, quoted only by a claim
        written elsewhere, carries `changed.never_built` instead: it is read whole, its text did not change, and
        `sections_never_built` counts these among `sections_changed`. `sections_uncovered` counts the uncovered
        sections to extract, and `waves` both. `--again <file>` first on the line marks every covered section of the named files
        `changed`, to read them again whole, and every section of them recorded `edgeless` too, unless the plan
        leaves it out (`changed.was_edgeless`, the record's time: its extractor reads it whole, as never built).
        `baseline` (once per file) says the plan took the current text of
        a file's covered sections, built before such records existed, as the text their extraction read.
        `spans_gone` counts the claims whose span no longer verifies against these files (a sentence deleted
        or rewritten after they were written), `grounded` ones by id; the next /burgess:kg-ground judges them
        again. `restated` (`claims`, `ids`) counts the claims judged before, most of them rejected, that an
        extraction has since read stated in a passage no grounder judged: the next /burgess:kg-ground judges them
        again too. A `##` section of 20,000 characters or more with two or more `###` subsections, or of 6,000 or
        more with six or more, is planned at those subsections, one section and one extractor each, titled «section ›
        subsection»: the file's `long_sections` lists each such section with the first and last section numbers its
        pieces took.
        `ok: false` means do not build; `error`/`problems` say why. With `--leads` first on the line, the
        plan is `mode: "leads"`: `leads[]`, the sections holding the leads rejected claims carry, one
        extractor per section. Every plan carries `planned_at`: keep the first plan's and pass it as `since`
        on every later plan of the same build, which then lists `possible_duplicates`, pairs of nodes two
        extractors of one wave wrote under near-identical names (`first` and `second`, each with label, type, the
        start of its body and its edge count), for the user to merge or keep apart, and counts `new_concepts`. Once a
        `kg-matcher` has compared those (`concepts_compared`), the pairs are the ones it offers: `first` keeps its
        name, and `node_type` is the type proposed when the two differ. A first plan (no `since`) with something to extract carries `announce`, one
        line on what the build builds, which the plugin itself shows the user as soon as the plan returns: do not
        repeat it. Projection-free; it writes nothing but a file's baseline in the ledger of sections read."""
        return engine.kg_build_plan(arguments, configured_wave_size, since or None)

    @mcp.tool()
    @_tool_result
    def kg_ground_plan(focus: str = "", configured_wave_size: str | int | None = "",
                       batch_size: int | None = None, reexamine: bool = False) -> dict:
        """Plan a /burgess:kg-ground: the grounding queue (every unverified edge, and every unverified
        HYPOTHESIZED node) as compact `{id, kind}` items in batches of `batch_size` (1-20, default 12), one
        batch per kg-grounder, `wave_size` grounders at a time, plus the `hubs` for the adversarial grounder
        (the nodes with the most live claims, leaving out the `attacked_hubs` an earlier pass attacked, with a
        counter-edge or a `kg_record_attack` record, and nothing grounded since; one comes back marked `new_text`,
        `{since, sections}`, once a build has read text that bears on it since that attack, listed after the
        others). Order: [diverge] pins, other
        hypotheses, edges marked weak, the rest. A queued node shares one batch with the queued edges that
        touch it, node first, so one grounder judges a compression and its star. Pass
        the command's `$ARGUMENTS` as `focus` (it keeps the items touching a node it names; full ids name those
        items alone) and the `extract_wave_size` option as the command text carries it. `queue.leads_pending` counts the leads
        rejected claims carry that `/burgess:kg-build --leads` has yet to write. `queue.unsupported_waiting`
        counts the [diverge] pins a grounder already judged unsupported against these sources; they stay out
        until the sources or the pin change, or a focus names them. `reexamine=true` (the command's
        `--reexamine`) also queues the rejected hypothesized nodes the focus names, each item marked
        `"reexamine": true` and counted in `queue.reexamine`: a node rejected before 0.20.2 was judged without
        source text. With a focus it also queues the GROUNDED nodes a promotion grounded that the focus names
        (0.24.7), to have their grounding judged again; never without a focus. Every pass also queues, after
        everything new and marked `"reexamine": true`, the rejected items a source changed under since they were
        judged (`queue.reexaminable`, the flags kg_context lists), leaving out those no usable source flagged
        (`queue.reexaminable_held`) and the proposals, edges with no span, that wait for a node judged not to
        stand (`queue.reexaminable_end_not_live`), each queued once that node is live. `queue.restated` counts
        the claims among those judged again that an extraction read stated in a passage no grounder judged. Any
        new verdict on such an item answers its flag. Last come the items with a grounded verdict held for a
        second grounder (0.24.6: the support came after the grounder's own search), in batches of their own, each
        marked `"confirm": true` and counted in `queue.confirm`; give each such batch to a new grounder.
        `pin_attacks` (0.25.0, counted in `queue.pin_attacks`): the `[diverge]` pins a usable registered source
        was found AGAINST and that nothing has attacked since, `{id, label, sources}`, for the adversarial grounder
        in Stage 2 beside the hubs.
        Claims whose passage left their file (0.27.0: a sentence deleted or rewritten) are judged again, each item
        marked `"span_gone": true` and counted in `queue.spans_gone`: grounded ones after everything new,
        unverified ones in their usual place. An obsolete claim whose sentence is back, or whose file a build read
        new text of that bears on it, comes back marked `"reexamine": true` (`queue.obsolete_returned`).
        `files_missing`: the live claims no source holds whose file is not among the sources, per file; nothing
        judges them until the file is back (or, for those that name no file, until their note names one: its
        `hint`). A grounded claim asked to be judged again (0.31.0, kg_rejudge), or a
        rejected one (0.32.0), comes after everything new, marked `"rejudge": true` and counted in
        `queue.rejudge`, until a verdict answers it; a verdict held on it (a rejection or a withdrawal of a
        grounded claim, the grounding of a rejected one) comes marked `confirm` instead. Read-only."""
        return engine.kg_ground_plan(focus, configured_wave_size, batch_size, reexamine=bool(reexamine))

    @mcp.tool(meta=_WHOLE_ANSWER)
    @_tool_result
    def kg_ground_item(target_id: str, kind: str = "edge", terms: str = "", known_nodes: bool = False) -> dict:
        """Everything needed to judge ONE queued item, so a grounder never reads a file. Your contract (the
        grounder's prompt) says how to judge by each view; this lists them. For an edge: its fields and span,
        `span_in_source` (does the span still verify now), its two endpoint nodes (a long `body` is cut, and
        `body_more` counts the characters left out), and `context`, the excerpt of the source section that
        holds the span. A passage that several sections repeat word for word (0.38.5) is
        shown in the one that names the edge's nodes, and `context.also_in` gives the others, each with its
        excerpt. An edge with no span (a proposal) gets
        `shared_context` instead: up to 3 source sections where both its ends are discussed, with excerpts
        (`sections`, nearest pair first), and where each end is
        (`source_node_sections`, `target_node_sections`); a proposal a second reading wrote may carry `passage`,
        with `in_source` and its section and excerpt. For a node (`kind="node"`): the node with its whole body,
        its incident edges, and `source_context`, the source sections that share the most of its `terms`, each
        with an excerpt; a node's support_span is copied verbatim from one of them.
        Every excerpt carries `source`: the notes or a registered external source, with its `level` and whether
        it is `usable` under the project's policy; an unusable one cannot support. `span_source` and
        `support_source` say where an edge's span and its best support lie, and `support_context` gives usable
        sections to copy a support_span from when its own support is not usable.
        Views that are null or absent when they do not apply: an item flagged because a source changed after it
        was rejected gets `reexamine` (`reason`, `files`, `new_text`, `context`); `search_context`, the sections of a source a
        scout found for the item, ranked by the scout's words; `against_context`, a source found against it;
        `grounded_on`, what a promoted node was grounded on; `span_gone`, for a claim whose passage left its file
        (the sections of that file now, `elsewhere`, `also_present`, `new_text`); `rejudge`, for a claim judged
        again on request, whose `notes` then come back null; `since_rejection`, the text a rejected claim's file
        gained since it was rejected; `restated`, passages an extraction read as stating a claim already judged, that
        no grounder has judged it on; `waited`, for an item judged before and left waiting for a source (`since`,
        `reason`, `new_files`, the sources that bring it back, and `context`, their sections); `confirm`, a verdict
        held for a second grounder, with the held passage, its context and the rule.
        `terms` (at most 8 words, in the language of the sources) asks once for `requested_context`, the usable
        sections that share the most of them (for a claim whose passage left its file, the sections of its own
        file). That answer holds the item and those sections only: read the one without `terms` first. The request
        is recorded, asking again returns the first one, and a grounded verdict found after it
        is held for a second grounder. `terms` is refused on an item judged again on request or with a held
        verdict. `known_nodes=true` (an edge) adds `known_nodes`, the canon's nodes that the span's section names,
        with `known_nodes_more`: ask for them before a lead to a node the canon does not hold, which kg_ground
        refuses until you have (`nodes-not-asked`). Text is egress-scrubbed with the session's placeholders.
        Read-only, except that a request is recorded."""
        return engine.kg_ground_item(target_id, kind, terms, known_nodes)

    @mcp.tool()
    @_tool_result
    def kg_record_attack(hub_id: str, question: str, reason: str = "no-span") -> dict:
        """Record an adversarial attack on a hub that wrote no counter-edge, because no span in the source
        sets itself against the hub or its claims. `question` is the falsifying question the attack ended
        with; `reason` is `no-span` or `vague`. `kg_ground_plan` then leaves the hub out of `hubs` (it is
        listed in `attacked_hubs`) until it gains a newer grounded claim, as a counter-edge's mark does, or a build
        reads text that bears on it.
        Also for a `[diverge]` pin attacked from `pin_attacks` (0.25.0) and not refuted, because its passage only
        limits it or refutes a neighbouring claim: `question` then says what the passage does to the idea, and the
        plan leaves the pin out of `pin_attacks` until a newer source is found against it.
        Writes only the attack ledger beside the canon: no node, edge or verdict changes."""
        return engine.kg_record_attack(hub_id, question, reason)

    @mcp.tool()
    @_tool_result
    def kg_record_unsupported(target_id: str, kind: str = "node", note: str = "") -> dict:
        """Record that you judged an item and left it `unverified` because no usable source supports it yet:
        a `[diverge]`-pinned hypothesis, an edge whose own span lies only in sources this project does not
        accept (below its required level), an edge whose span is a registered outside text's report of what
        another work found, with a note that begins `reported: <the cited work>` (such a passage supports
        nothing; the claim waits for the work itself), or a hypothesis while the notes are below the required
        level. Call it for each such item, with a `note` on what you looked for and did not find. `kg_ground_plan`
        then leaves it out (counted in `queue.unsupported_waiting`) until the sources, the policy or the item
        change, so the next pass does not judge it again for the same answer. Refused for any other item: it
        gets its verdict from kg_ground. For an item a registered source was found for, refused with
        `terms-not-asked` until you have asked once in the source's language (`kg_ground_item` with `terms`)
        and judged what that found. Writes only the ledger beside the canon: no node, edge or verdict
        changes."""
        return engine.kg_record_unsupported(target_id, kind, note)

    @mcp.tool()
    @_tool_result
    def kg_source_add(url: str = "", path: str = "", level: str = "", role: str = "", title: str = "",
                      published: str = "", marks: str = "", derives_from: str = "", note: str = "",
                      preview: bool = False, build: bool = False, for_items: str = "",
                      against_items: str = "") -> dict:
        """Register an external source so a grounder can cite a verbatim span from it. The ENGINE copies
        it into the project's evidence/ directory: give exactly one of `url` (http/https; the engine fetches
        the page itself; never pass WebFetch output, which is a model's paraphrase) or `path` (a local
        .md/.markdown/.txt, or .html; PDF is refused: convert it to Markdown and register that file).
        `preview=true` returns the title, the authors the page names (`authors`, `authors_total`: name a work's
        authors from these, never from memory), the date the page declares, its metadata and the first characters
        without writing anything: propose the level and role from it and let the user confirm. Then call
        again with `level` (1 reviewed: peer-reviewed; 2 institutional: official statistics, standards,
        official documentation; 3 editorial: press or publishers with an editor; 4 author or community:
        preprints, blogs, docs and posts of a company, forums, Wikipedia; 5 unfiltered: no filter, or made
        to sell, persuade or rank, which supports and refutes nothing) and `role` (primary: the origin of
        the fact; secondary: analyses and cites primaries; tertiary: summarizes without the origin).
        Optional: `marks` (comma-separated: interest, corrected, retracted, superseded), `published`
        (YYYY[-MM[-DD]]), `derives_from` (a registered source this one repeats), `title`, `note` (why this
        level), `build` (true: also extract it into the graph like a configured source, so the graph can be
        built from such sources; /burgess:kg-build plans it), `for_items` (the ids of the waiting items
        /burgess:kg-sources find found it for, comma-separated; the ones the search log shows are added on their
        own). The level measures the filter the text passed, never whether a claim is true. Registering a source
        the policy accepts wakes the waiting items it was found for and those with a paragraph of it that shares
        three of their words, and a quarter of them for an item of more than 12 (0.24.0, 0.24.4, 0.37.4); one it
        does not accept leaves them waiting. The answer's `comes_back` lists the items that come back and why
        (`found_for`, `words` with the shared words, `no-words`), and `still_waiting` how many keep waiting;
        `found_for_not_back` the items it was found for that do not come back, with `why` (`judged` with its
        `state`, `not-waiting`, `still-waiting`, `no-such-item`): report those, never guess. `against_items`
        (0.25.0, comma-separated ids) names the items the source was found AGAINST; the ones a scout proposed it
        for with the stance `refutes` are added on their own (`found_against`). They are not woken to be
        grounded on it: when it is usable, the next /burgess:kg-ground has the adversarial grounder attack them
        (`to_attack`). A text already registered is never registered again: a preview says so (`registered_as`, with
        the items it could still be linked to in `links_for` and `links_against`), and the call without `preview`
        links them (`linked`; no level or role needed, the record keeps its own) or answers `already-registered`.
        Writes only the evidence directory."""
        return engine.kg_source_add(url=url, path=path, level=level, role=role, title=title,
                                    published=published, marks=marks, derives_from=derives_from, note=note,
                                    preview=bool(preview), build=bool(build), for_items=for_items,
                                    against_items=against_items)

    @mcp.tool()
    @_tool_result
    def kg_source_find(focus: str = "", limit: int = 6) -> dict:
        """The graph items waiting for an outside source, for /burgess:kg-sources find: the ones a grounder judged
        and recorded as unsupported that no new usable source wakes. Each comes with what it claims (`text`), its
        content words (`terms`), what its grounder looked for and did not find (`looked_for`), the work it waits for
        when a text only reported that work's finding (`reported_work`), and what earlier runs logged for it: the
        searches (`searched`), the works `proposed` (each once, with its date, level and stance,
        `registered_as` when it is a source already, and `page_refused` when the engine could not read its page) and
        the scouts' `run_notes`. The never-searched come first.
        `focus` keeps the items whose text or id holds
        every one of its words (accents ignored), or the items whose full ids it gives; `limit` is 1-20
        (default 6). Also `waiting_total`,
        `required_level` (the project's policy) and `openalex_searches_today`. Read-only."""
        return engine.kg_source_find(focus=focus, limit=limit)

    @mcp.tool()
    @_tool_result
    def kg_source_search(query: str, item_id: str = "", stance: str = "for", results: int = 8) -> dict:
        """Search OpenAlex, the open catalogue of scholarly works, through the engine: only `query` leaves (no key,
        no contact address; a query holding a secret or a personal detail is refused). Pass the `item_id` it is
        for and its `stance` (for | against): every search is logged. Each result has title, authors (the first
        three the catalogue lists; `authors_total` counts them all), doi, url (landing page), oa_url (the
        open-access copy the catalogue puts first), `open_copies` (the others it lists: url, where, version, and
        `html_url` for arXiv's readable page), published, type, venue, venue_type, retracted, cited_by, abstract and a
        `level_hint` with its reason, from the catalogue's facts: propose it, the user confirms. `registered_as` names
        the project's sources that are this work, and `same_title_as` those with its title, with their level, `usable`
        and length (`chars`). `budget` is
        what OpenAlex says is left of the free daily budget a network shares without a key (about 100 searches).
        The engine runs one catalogue search at a time and retries once when OpenAlex asks it to slow down.
        `search-budget`: the budget is spent, search the web for the rest of the run. `search-rate-limited`: it
        still asked to slow down after a pause, with budget left: search that stance on the web and go on."""
        return engine.kg_source_search(query=query, item_id=item_id, stance=stance, results=results)

    @mcp.tool()
    @_tool_result
    def kg_source_probe(url: str, item_id: str = "", terms: str = "") -> dict:
        """Read a candidate page for an item without registering it. The ENGINE fetches the page (never use
        WebFetch, whose answer is a model's paraphrase, not the page): it refuses a site's bot check
        (`fetch-blocked`) and PDF, and returns the title, the authors the page names (`authors`, `authors_total`;
        empty when it names none), published date, DOI, venue, a `level_hint`, and the `passages` (verbatim
        paragraphs) that share the most of `terms` (your search words, in the page's language) and of the item's
        own words. A passage with `cut` is part of a longer paragraph (characters left out `before` and `after`);
        `not_shown` names the matched words only there. `other_passages` are up to three more paragraphs, for the
        words the page holds and none of the passages shows; `words_not_shown` names any still left. All of them are
        a few paragraphs, never the whole page. `registered_as` names a registered copy of the same page, and
        `same_title_as` the sources with its title. `open_copies`, also given when the page cannot be read, are the
        work's other open copies in the catalogue (asked by DOI for a refused page no search listed; `[]`: it lists
        none): read those before you call the work unreadable.
        Logged for the item, so registering the page later wakes it."""
        return engine.kg_source_probe(url=url, item_id=item_id, terms=terms)

    @mcp.tool()
    @_tool_result
    def kg_source_record_search(item_id: str, searches: list | None = None, proposed: list | None = None,
                                note: str = "") -> dict:
        """Log for an item what the engine did not see: your web searches (`searches`: [{query, stance: for |
        against, results: how many hits you looked at, 0 when none}]) and the candidates you propose
        (`proposed`: [{url, title, doi, level, stance, is_reported_work}]), with a `note`. Log every web search, the
        empty ones too. `is_reported_work` is true for the work the item waits for (`reported_work` in
        kg_source_find). `missing` lists the required searches the log does not hold for this item yet (catalogue
        for, catalogue against, web for): run them and record them before you report the item. `check_stance` names
        the candidates you logged as `supports` for an item that waits for another work, `check_registered` those the
        project has as sources already, and `check_page` those whose own page nobody tried: read the `hint`. Writes
        only the search log."""
        return engine.kg_source_record_search(item_id, searches=searches, proposed=proposed, note=note)

    @mcp.tool()
    @_tool_result
    def kg_source_list() -> dict:
        """The registered external sources (name, title, url, level, role, marks, usable, build, dates, and the
        authors the page named when it was registered, since 0.25.1), the user's notes with their level and
        whether they are usable and whether a build extracts them (`built`), the project's `policy`, the
        files the registry leaves out and why (`problems`: an edited copy, a missing text, a bad policy;
        `unregistered`: a text with no record), and `support`: how many grounded edges and nodes rest on the
        notes and on external sources, each by level, or on an unchecked citation, with the claims whose
        support is no longer usable under the policy (`on_unusable`). Read-only."""
        return engine.kg_source_list()

    @mcp.tool()
    @_tool_result
    def kg_source_set(name: str, level: str | None = None, role: str | None = None, marks: str | None = None,
                      published: str | None = None, derives_from: str | None = None,
                      title: str | None = None, note: str | None = None, build: bool | None = None,
                      for_items: str = "", against_items: str = "") -> dict:
        """Change a source's record: `level`, `role`, `marks` (the whole set, comma-separated; "" clears
        them), `note`, and for a registered source also `published` ("" clears it), `derives_from` ("" clears
        it), `title` and `build` (whether it is extracted into the graph). `name` is a registered source
        (`ext-….md`) or one of the user's configured notes (its basename): a note's record lives in the
        project's policy. `for_items` / `against_items` (ids, comma-separated) name more items a registered
        source was found for or against: one that waits for a source comes back for it, and the answer reports it
        as kg_source_add does (`found_for`, `comes_back`, `found_for_not_back`, `still_waiting`, `to_attack`).
        Left out means unchanged. A copy itself is never rewritten. A change bears on
        verdicts from now on (a source marked retracted, superseded, or below the required level supports
        and refutes nothing); verdicts already given keep their state, and kg_source_list names those now
        resting on an unusable source."""
        return engine.kg_source_set(name, level=level, role=role, marks=marks, published=published,
                                    derives_from=derives_from, title=title, note=note, build=build,
                                    for_items=for_items, against_items=against_items)

    @mcp.tool()
    @_tool_result
    def kg_source_policy(required_level: int | None = None, notes_level: int | None = None,
                         build_from_notes: bool | None = None, notes_path: str | None = None) -> dict:
        """Read (no arguments) or change the project's evidence policy. `required_level` (1-4): the worst
        level that may still support or refute; 4 (default) accepts everything but unfiltered sources, 1
        only peer-reviewed ones, so the notes only propose and claims are verified on reviewed sources'
        passages. `notes_level` (1-5): the level of a note with no record of its own (default 4: a text by an
        author nobody reviewed). `build_from_notes` (true/false): whether the configured notes are extracted
        into the graph; false, with sources registered with `build`, builds a graph from those sources
        alone. A change applies to verdicts from now on. Only a looser policy that makes usable a file the
        waiting items were not judged against offers them again; a stricter one never does. `on_unusable_total`
        counts grounded claims that no longer rest on a usable source. `notes_path` names THIS project's notes:
        a folder, file or glob inside the project, `none` for no notes, or `default` for the plugin's
        source_path, which is the same for every project; a path outside the project is refused. The result's
        `policy` says where the notes are read from (`notes_from`: project, none or global; `notes_folder`)."""
        return engine.kg_source_policy(required_level=required_level, notes_level=notes_level,
                                       build_from_notes=build_from_notes, notes_path=notes_path)

    @mcp.tool()
    @_tool_result
    def kg_section(source_file: str, section: int, leads: bool = False,
                   construction: str | None = None, source: str | None = None, again: bool = False) -> dict:
        """The text of ONE section to extract, cut from the configured source and egress-scrubbed by the
        engine: `source_file` and `section` come from kg_build_plan. Returns `text` (the section's heading
        line and body, verbatim but for ⟦CAT:N⟧ placeholders), its `title`, `of` (the last section's
        number), and `known_nodes`, the canon nodes the section names. Section 0, `preamble: true`, is the text
        before the file's first heading. Copy spans from `text` exactly,
        placeholders included — kg_write restores them to the original. `leads=true` (for
        `/burgess:kg-build --leads`) adds `leads`: the edges grounders found stated by spans of this section
        under claims they rejected, each with that span.
        A section extracted before whose text has changed since adds `changed`: `new`, the paragraphs, list
        items and table rows no earlier extraction read, and `written`, the claims already written from the
        section (one another section wrote first comes with the words this section states it in, marked
        `also_stated`). `spans_gone`, when present, lists claims of this file whose passage it no longer holds: if
        this section states one in other words, write that same source, relation and target with the passage that
        states it now, never new nodes. Write claims from `new` only, and none already in `written`. When every
        unit is new, as always with `again=true` (for `/burgess:kg-build --again`), `changed` says `whole: true` instead of `new`:
        the new text is `text` itself, not sent twice. A section with no edge written from it (one recorded as
        holding none, which `--again` brings back) gets no `changed`: extract it whole. One that only claims
        written elsewhere quote, and no build drew a claim from, says `never_built: true` with `whole`: its text did
        not change; extract it whole, leaving out what `written` holds.
        A piece of a `##` section the plan cuts at its `###` subsections (a long one, or one with many
        subsections) adds `parent`, that section's title; extract from the piece alone, as from any section.
        An answer too long to show inline is saved to a file by Claude Code: Read that file whole (allow_large
        if Read asks), never the preview.
        `construction` + `source` (for /burgess:kg-perturb, the same two values as on every kg_write of that
        second construction) serve section `section` of that construction's source document instead
        (`source_file` is its basename), cut and scrubbed by the construction so its kg_write restores the
        placeholders, with `known_nodes` from the graph's own canon: write the same concept under the
        graph's id. Not with `leads`."""
        return engine.kg_section(source_file, section, leads, construction=construction, source=source,
                                 again=again)

    @mcp.tool()
    @_tool_result
    def kg_record_edgeless_section(source_file: str, section: int, note: str) -> dict:
        """Record that extracting ONE /burgess:kg-build section wrote no edge, because nothing in it states a
        relation the pack's types can carry (a list of sources, a glossary, a checklist), or because every
        relation it states is an edge the canon already holds with a verdict (kg_write QUARANTINED it as
        collapses-into-known-failure or collapses-into-known-verdict). For the extractor that read the
        section: refused unless kg_section served the section's current text since the engine started.
        `source_file` and `section` are the plan's, as for kg_section; `note` says in a sentence why.
        kg_build_plan then marks the section `edgeless` and leaves it out of the sections to extract, while
        its text and the pack's types stay the same. For a section kg_build_plan offered again as `changed`
        (a span-present edge already quotes it) whose new text held nothing new to write, it records the read
        instead (`recorded: "read"`), and the plan stops offering the section until its text changes again.
        Writes only the ledgers beside the canon: no node, edge or verdict changes."""
        return engine.kg_record_edgeless_section(source_file, section, note)

    @mcp.tool()
    @_tool_result
    def kg_generate(mechanism: str = "bridge", k: int = 10, second_graph: str | None = None,
                    dpp: bool | None = None, second_construction: str | None = None) -> dict:
        """Generate hypothesized idea candidates from the graph's structure (PLAN Stage 3). Mechanisms:
        bridge (§2/§4), seed (§3 residual), compression (§7 new nodes), regroup (§8), transplant (§5),
        ensemble (§9), periphery (§5 low-degree sources) — or "all"/"default". `k` is per mechanism: each
        one surfaces its own top k, so "all" returns up to seven times k, fewer once duplicates merge.
        READ-ONLY: candidates are proposals (provenance=hypothesized, no span); route them through
        kg_propose. Generate offensively; kg_ground judges later.
        A compression candidate (kind "node") carries `members` and `id`: write the node under that id
        and one `collapses_into` edge from each member to it. `unjudged_hypotheses` counts the
        hypothesized edges not yet judged; they count as structure, so when it is above 0 the slate was
        ranked partly on earlier proposals and `note` says to run /burgess:kg-ground first.
        Compression never offers a community a live compression node was already proposed over (at
        least half of its other members have a collapses_into edge into it), nor a
        candidate whose id is already a node (judged or not): when compression runs,
        `compression_skipped` lists both ({already_compressed: [ids], already_proposed: {id: state}})
        and `note` names them. Hand on every candidate returned; there is nothing left to drop.
        For the `ensemble` exo move, supply EITHER `second_construction` (the NAME of an in-session
        second construction built via kg_write(..., construction=…) — projected here, key-free) OR
        `second_graph` (a path to a pre-built graph.json); with neither, ensemble degrades to `regroup`
        and says so. An ensemble candidate is the edge the second construction wrote between two nodes
        not adjacent here, with its relation and direction, and `passage`: the span it was written from,
        with `in_source` (does that span verify against the configured sources, which are all a grounder
        judges against); `passages` counts them. Pass `passage` on to kg_propose unchanged. A pair whose
        second-graph edge records no relation stays a plain `bridges` with no passage. With a second
        construction, `ensemble` says how each of its live edges fared (they sum to `edges`): `ends_missing`
        (an end not in this graph), `repeated` (this very edge is live here), `joined_otherwise` (the pair
        is joined here by another edge), `untyped`, `known_failures` with `known_failure_ids`, and `new`
        (proposed, before the top-k cut); `note` says why when nothing is new. Report it from there.
        `dpp` (FUSION Stage 5; default = the pack's `divergence.dpp` flag, shipped OFF)
        reorders the SAME candidate set by hybrid-descriptor DPP and adds a `divergence_advisory` block
        with bins, semantic novelty and cliché-hub distances — advisory presentation only,
        verdict-invariant (I5)."""
        return engine.kg_generate(mechanism=mechanism, k=k, second_graph=second_graph, dpp=dpp,
                                  second_construction=second_construction)

    @mcp.tool()
    @_tool_result
    def kg_absorption() -> dict:
        """Absorption window (§14): for each grounded-from-hypothesized node, how long it stayed
        perturbing before the graph renormalised — {half_life, status ∈ fertile|absorbed|isolated}.
        Reads derived/generations.json (written by /burgess:kg-generate). Prefer the fertile middle.
        Only a tracked node the graph holds as grounded is scored, and degrees count live edges only
        (rejected, failed and obsolete edges left out). `not_scored` maps every other tracked node to
        its state (unverified = not judged yet, rejected, failed, obsolete) or to `absent`."""
        return engine.kg_absorption()

    @mcp.tool()
    @_tool_result
    def kg_record_generation(nodes: dict[str, str] | None = None) -> dict:
        """Record one /burgess:kg-generate run in the absorption ledger that kg_absorption reads
        (derived/generations.json): advance the generation counter and track each node the run's
        kg_propose ACCEPTED, given as {"<node id>": "<mechanism that proposed it>"}, at its current live
        degree. Call it once per run, after the write, even with no node (the counter still advances). An
        id the canon lacks, one already tracked, a node whose provenance is not hypothesized and an entry
        with no mechanism are skipped with the reason. Returns {ok, generation, tracked, recorded,
        skipped}. Writes only the ledger: no node, edge or verdict changes."""
        return engine.kg_record_generation(nodes)

    @mcp.tool()
    @_tool_result
    def kg_eval(step: str, run: str = "", graph: str = "", iterations: str = "") -> dict:
        """One step of /burgess:kg-eval, run in the engine so the command needs no shell. Steps, in order:
        `sample` opens a run (pass `graph` only when the user named a graph.json; by default the project's own
        graph, re-projected): it copies into the run's folder under `.kg/eval/` the documents the edges cite
        (`source.folder`, what the annotators read) and the plugin's contract (`contract.folder`: extractor.md,
        adversarial-grounder.md, pack.yaml), and writes three sheets of one seeded sample (`sheets`: labels,
        labels_a, labels_b; each annotator writes the matching file of `labels`). It also returns the graph's
        `summary`, `copy` (`installed` or `development`) and `legacy_log` (a note to pass on, or null). Pass
        the returned `run` to every later step. `score` fills labels.csv from labels.json and returns the
        precision, astrology rate, span-support rate, per-relation precision, calibration and `writers` (by
        writer, by the verdict each edge holds now, and the edges labeled other than correct); `ok: false`
        with `problems` means the labels file does not label the sheet row for row: hand `problems` to the
        same annotator. `agreement` fills labels_a/labels_b and returns Krippendorff's α. `specificity`
        returns the specificity bridge-metric gate. `validate_pack` (a development checkout only) loads the
        pack and reports its coverage of the source. `log` appends the run's entry to `.kg/PROGRESS.md`,
        written from the saved results; pass `iterations`, what only you know (the refinements made in a
        development checkout, or recommended in an installed copy, or "none": a text that begins with "none"
        is recorded as that word alone, so give your reasons to the user instead; any other text longer than
        300 characters is refused with `problems`, and nothing is appended). In a development checkout,
        `sample` with the same `run` samples again after a rebuild (the next pass); `log` records the best
        pass. Writes only under the project's `.kg/`: never the canon, never a verdict."""
        return engine.kg_eval(step, run, graph, iterations)

    @mcp.tool()
    @_tool_result
    def kg_experiment(step: str, run: str = "", prompts: str = "", prompt_source: str = "",
                      judge_note: str = "") -> dict:
        """One step of /burgess:kg-experiment, run in the engine so the command needs no shell (only the
        optional LightRAG arm keeps a Bash step). Steps: `start` opens a run and returns `run` (pass it to
        every later step), `prompts_path` (where the run's prompt set lives: write it there, unless you passed
        the user's file as `prompts`, which the engine reads and saves there and returns as `prompts`),
        `demo_source` (whether the source is the demo the default prompts are written for), `legacy_log` (a
        note: stop on it), `lightrag` {available, reason}, `judge` {judge_possible, problems} and `set_aside`
        (an earlier run's evaluator files cleared from the paths this run's evaluator writes, each with
        `kept_as`, where it now is, and `removed`, true when a copy kept under its run's name already held it).
        `rag` writes the rag arm's passages into `.kg/experiment/rag-<run>/`. `score` scores the evaluator's
        `ideation_outputs.json` against the source and checks the evaluator's order (`ideation`,
        `evaluator_order`). With --judge: `judge_packets` checks the controls in
        `judge-<run>/private/controls.json` and writes one packet per prompt (`ok: false` with `failures` when
        a control failed its check: no packet is written), and `judge_score` aggregates the judges' verdicts.
        `log` appends the run's entry to `.kg/PROGRESS.md`, written from the saved scores; pass
        `prompt_source` (where the prompts came from) and, when --judge was asked for but the judge did not
        run, `judge_note` (why). Writes only under the project's `.kg/`: never the canon, never a verdict."""
        return engine.kg_experiment(step, run, prompts, prompt_source, judge_note)

    @mcp.tool()
    @_tool_result
    def kg_perturb_plan(arguments: str = "") -> dict:
        """Plan a /burgess:kg-perturb: pass the command's typed `$ARGUMENTS` VERBATIM. Returns `mode`:
        `degrade` (no argument: ensemble degrades to regroup), `graph` (a .json file: `second_graph`, for
        kg_generate(second_graph=…)) or `source` (any other file: `construction`, the name every kg_write and
        kg_section of the second reading passes, `second_source`, the absolute path they pass as `source`,
        `source_file`, `sections`, and `own_source`, whether the file is one of the graph's own sources). A
        relative path is the project's. `ok: false` means no such file: nothing is built. Reads only."""
        return engine.kg_perturb_plan(arguments)

    @mcp.tool()
    @_tool_result
    def kg_operate(op: str, target: str | None = None, label: str = "", body: str = "",
                   members: list[str] | None = None, k: int | None = None) -> dict:
        """The four endo operations (§8) that WRITE hypothesized structure via the propose lane:
        collapse (cluster→compression node + collapses_into), explode (node→latent facet children),
        regroup (persist §8 re-partition bridges), open (new primitive + attachment points). Everything
        lands hypothesized/unverified with no span — never a verdict, never a forged anchor.
        `members` names an explicit member set for collapse (else the cluster is inferred from target)."""
        return engine.kg_operate(op, target=target, label=label, body=body, members=members, k=k)

    @mcp.tool()
    @_tool_result
    def query_graph(node_type: str | None = None, relation: str | None = None,
                    epistemic_state: str | None = None, limit: int = 50, text: str | None = None) -> dict:
        """Query nodes and edges by type, relation, or epistemic state; every filter applies to both halves
        (node_type: those nodes and the edges touching one; relation: those edges and the nodes they touch;
        epistemic_state: nodes and edges in that state). Nodes ranked by precomputed degree, edges by id.
        `text` also keeps only the nodes whose id or label, and the edges whose span, relation or endpoints,
        share a word with it (case, accents and function words ignored; rarer words weigh more), best match
        first, and adds `query_terms` (the words used: the first 12 at most, the rest are dropped) and
        `matched` (counts before `limit`). Use it to find a node by what it says, an edgeless one included;
        write it in the documents' language, since a translation finds little."""
        return engine.query_graph(node_type=node_type, relation=relation,
                                  epistemic_state=epistemic_state, limit=limit, text=text)

    @mcp.tool()
    @_tool_result
    def get_node(node_id: str) -> dict:
        """Fetch a node with its incident edges."""
        return engine.get_node(node_id) or dict(_NOT_FOUND)

    @mcp.tool()
    @_tool_result
    def get_neighbors(node_id: str, relation: str | None = None) -> list:
        """Edges incident to a node, optionally filtered by relation."""
        return engine.get_neighbors(node_id, relation)

    @mcp.tool()
    @_tool_result
    def shortest_path(source: str, target: str) -> dict:
        """Shortest path between two nodes over the derived graph."""
        out = {"path": engine.shortest_path(source, target)}
        # surface the degraded signal so an empty path isn't mistaken for "no path" (review-M2)
        if engine.projection_degraded:
            out["projection_degraded"] = engine.projection_degraded
        return out

    @mcp.tool()
    @_tool_result
    def kg_explain_path(nodes: list[str]) -> dict:
        """Trace the associative chain between concepts over GROUNDED edges only (read-only egress, §2).
        Returns the ordered `path`, the grounded `edges` used (relation+span, for audit), and an ADVISORY
        `leap` = path length signalling creative distance — never a verdict, never written, never a score.
        For >2 nodes the order comes from a deterministic nearest-neighbour walk (a TSP approximation,
        byte-stable across processes) over the grounded shortest-path closure.
        EMPTY (path=[], leap=null) with a `reason` when no fully-grounded path exists — informative: the
        concepts are joined only through unverified/hypothesized/refuted links, or not at all."""
        return engine.explain_path(nodes)

    @mcp.tool()
    @_tool_result
    def kg_context(query: str | None = None, budget: int = 2000) -> dict:
        """Grounding-aware, provenance-carrying, token-budgeted context for the session. A `query` keeps the
        edges whose span, relation or endpoint labels share a word with it (case, accents and function words
        ignored), grounded first and then best match first, and echoes the words in `query_terms` (the first
        12 at most; the rest are dropped).
        `items_total`/`hypotheses_total` count every edge that qualified: more than the lane holds means the
        budget left the rest out (raise `budget`, up to 100000, or narrow the query). While no source is usable
        under the project's evidence policy, `advisory.reexaminable_verdicts` comes back empty and
        `advisory.reexaminable_held` says how many items it holds back and why: none could change. Nor could a
        rejected proposal into a node judged not to stand: `advisory.reexaminable_end_not_live` counts those, left
        out until their node is live. A flag in
        that list lasts until its item's next verdict, whatever it is; `kg_ground_plan` queues the rejected
        ones for grounders, so a reader of this list re-verdicts nothing itself."""
        return engine.kg_context(query, budget)

    @mcp.tool()
    @_tool_result
    def kg_agenda(limit: int = 5) -> dict:
        """Read-only structural "suggested questions" (R6). Reads ONLY precomputed derived columns and
        returns ~limit structural gaps split into answerable_now[] (well-grounded neighbourhoods) vs
        blocked_on_grounding[] (orphans, hypothesized-only neighbourhoods, under-grounded hubs,
        disconnected clusters). Ranked by the honest gate-aware signal (mirrors kg_context). It suggests,
        never acts — asserts no edges, copies no spans, stamps no verdicts (measure-never-gate); a
        hypothesized-only neighbourhood surfaces as BLOCKED, never as answerable. Heuristic, not a guarantee."""
        return engine.kg_agenda(limit=limit)

    @mcp.tool()
    @_tool_result
    def kg_export(kind: str = "all") -> dict:
        """Render the human-facing artifacts (R1): a self-contained, offline `graph.html` (vanilla-JS force
        layout encoding the three axes on independent channels — epistemic_state→line, authored_by→border,
        provenance→fill; size=degree; failed/rejected edges drawn, never filtered) and a `GRAPH_REPORT.md`,
        under the derived dir. `kind ∈ {html, report, all}`. READ-ONLY — projects-if-stale, consumes only the
        derived layer, writes only its two disposable artifacts; never forges a verdict or touches the canon.
        Once rendered, a view stays current: the engine re-renders it on the first read that projects the
        canon after a change, so the user reloads the page to see it. Only `/burgess:kg-view` creates one."""
        return engine.kg_export(kind)

    # ------------------------------------------------------------------------- #
    # Divergence surface (FUSION_PLAN Stage 3) — the /kg-diverge flow's eight tools (the eighth,
    # kg_diverge_export, since 0.19.6).
    #
    # Everything here sits BELOW the grounding boundary: these tools organize idea
    # candidates geometrically (embed → MAP-Elites → k-NN novelty → DPP slate →
    # anti-collapse monitor) and can never touch canon, verdicts, or the derived
    # DB (I1–I5: embeddings measure dispersion, never truth). State is project-
    # local and session-ephemeral (.kg/diverge, I4/I10). kg_engine.divergence is
    # imported LAZILY inside each body so this module's import graph stays
    # divergence-free (I3, firewall-tested) and a missing divergence dep degrades
    # only these eight tools with a clear error (I9) — never a kg_* tool.
    # ------------------------------------------------------------------------- #
    @mcp.tool()
    @_tool_result
    def kg_diverge_init(project: str, axes: dict | str | None = None, seed: int = 0,
                        session: str | None = None) -> dict:
        """Begin (or resume) a divergence session for a brief. `project` is the brief slug — one
        state dir per brief under .kg/diverge/. `axes` may be an inline axes spec (dict, e.g. from
        axis inference), a path, a bundled domain-template name (e.g. "generic", "marketing"), or
        omitted — omitted prefers the pack's `divergence:` section, else the generic template.
        `session` follows I10: pass ONE id per chat session (e.g. a timestamp slug) — a new id wipes
        the ephemeral geometry archive; re-passing the same id resumes it; pins/discards always
        survive. Returns the resolved domain, session id, state paths and the resolved `axes`
        (name, type, range, which one is the open axis), `unit_of_generation` and
        `candidates_per_generation` — write every candidate's descriptor with exactly these axis
        names; there is no template file to open for them."""
        from kg_engine.divergence import config as dconfig
        from kg_engine.divergence import pipeline as dpipe
        # pack_path threads the ENGINE's resolved pack into axes resolution, so the divergence
        # domain config can never diverge from the pack the engine loaded (review-r5).
        out = dpipe.init_project(project, dconfig.resolve_axes_source(axes, pack_path=engine.pack_path),
                                 seed=seed, home=engine._diverge_home(), session=session)
        # Unified negative memory (I8): fold grounding failures of previously
        # materialized pins into this brief's discards before the round starts.
        fates = engine._sync_materialized_fates(project)
        if fates:
            out["materialized_failures_discarded"] = fates
        # R3-mirror (Stage 5): surface `failed`-fated discards whose source set has since changed as
        # RE-EXAMINABLE — a re-look candidate, never an auto-un-seal. Surface-only.
        reexaminable = engine._reexaminable_discards(project)
        if reexaminable:
            out["reexaminable_discards"] = reexaminable
        return out

    @mcp.tool()
    @_tool_result
    def kg_diverge_ingest(project: str, candidates: list, axes: dict | str | None = None,
                          seed: int = 0, cliches: dict | None = None) -> dict:
        """One divergence cycle: embed the generated candidates, near-dup dedup, place into the
        MAP-Elites archive, score geometric + mechanism novelty, and select a DPP-diverse slate.
        Each candidate: {"id", "text", "descriptor" {axis: value, ...}, optional "fitness" (the
        judge's bounded validity multiplier), optional "genealogy" {"operator_id", "parents"},
        "explanation" (the two or three plain lines, with a concrete example, that you show the
        user; the engine keeps it with the idea, returns it on later slates and prints it in
        kg_diverge_export, and never embeds it: the geometry reads "text" only)}.
        Returns the slate (with niche coords, novelty, why-picked signals), ask_pairs for A-vs-B,
        and the anti-collapse monitor verdict — `mon.collapsing: true` means REGENERATE with more
        diversity pressure (advisory notice to the user, no question). The ask_pairs come from the
        slate, except that one of them names an idea of this round whenever the round placed one
        and has an unanswered pair for it, even an idea the slate left out: ask it by its id, as
        you explained it with the rest of the round. Discarded ids are never
        re-slated. Purely advisory: nothing here can create graph state or verdicts.
        With the first ingest pass `cliches` = {"avoided": [...], "held_out": [...]}, the obvious
        answers you mapped before generating: the ones you generate away from, and the ones you set
        aside to check the ideas against at the end. The engine numbers them o1, o2, … (avoided
        first), keeps them for this session, returns them in kg_diverge_recall, prints them in
        kg_diverge_export with the ideas closest to each held-out one, and never lets them touch the
        geometry. The result then carries `cliches_stored`."""
        from kg_engine.divergence import config as dconfig
        from kg_engine.divergence import pipeline as dpipe
        return dpipe.ingest(project, candidates,
                            dconfig.resolve_axes_source(axes, pack_path=engine.pack_path),
                            seed=seed, home=engine._diverge_home(), cliches=cliches)

    @mcp.tool()
    @_tool_result
    def kg_diverge_remember(project: str, event: dict) -> dict:
        """Record a durable preference event: {"type": "pin"|"discard"|"comparison", ...}.
        Pins ({"type":"pin","id":...}) are strong stepping-stone signals and always future
        parents; discards ({"type":"discard","id":...}) are NEGATIVE MEMORY — dropped from
        every future slate and parent pool, persisted across sessions (I8); comparisons
        ({"type":"comparison","winner":...,"loser":...}) are the user's A-vs-B answers. The
        engine does NOT use comparisons to pick the slate or the parents: it only stops asking
        a pair already answered and tallies the answers in kg_diverge_recall (win counts and
        the winners' descriptor values). They reach the next round through you, when you
        generate. Never tell the user a comparison moved the slate.
        Pin and discard are mutually exclusive per id (latest wins)."""
        from kg_engine.divergence import pipeline as dpipe
        return dpipe.remember(project, event, home=engine._diverge_home())

    @mcp.tool()
    @_tool_result
    def kg_diverge_parents(project: str, k: int = 4, seed: int = 0) -> dict:
        """Parent set for the NEXT generation, honoring preference memory: every pin, never a
        discard (I8), and at least two diverse archive elites however many pins there are (fewer
        only when the archive has fewer). k is the total, and the set grows past it when needed to
        hold every pin and two diverse elites, so there is no need to raise k yourself.
        The diverse elites are drawn far from the pins and from each other, with a draw keyed by
        seed and the round: the same call in one round returns the same parents, and the next
        round draws again. Use these as the stepping stones the next round of variation
        operators mutates/combines."""
        from kg_engine.divergence import pipeline as dpipe
        return dpipe.parents(project, k=k, seed=seed, home=engine._diverge_home())

    @mcp.tool()
    @_tool_result
    def kg_diverge_metrics(project: str) -> dict:
        """Archive health for the session: niche occupancy/entropy, novelty trend, monitor
        calibration, open-axis (mechanism) partition status, and advisory series (variety
        erosion, surface-vs-mechanism gap when enabled)."""
        from kg_engine.divergence import pipeline as dpipe
        return dpipe.metrics(project, home=engine._diverge_home())

    @mcp.tool()
    @_tool_result
    def kg_diverge_recall(project: str, k: int = 10, reexamine: list | None = None) -> dict:
        """Preference memory for injection at session start: recent pins, discards, and
        comparison summaries for this brief — so a resumed brief generates AWAY from what
        the human already discarded and TOWARD what they pinned. Also syncs the fate of
        previously materialized pins: one whose graph item was FAILED by grounding joins
        this brief's discards (unified negative memory, I8).

        It also returns the session context: `session_id` (the session the archive belongs to —
        the one kg_diverge_init last began or resumed), `seed`, and the resolved `axes`,
        `unit_of_generation` and `candidates_per_generation`, and the session's `cliches` when the
        first ingest stored them (each {id, text, role}; show a held_out one only when the session
        ends). After a compaction in the same chat, this one call restores what the next round
        needs; never read `.kg/diverge/` files for it.

        On a source change it surfaces `failed`-fated discards under `reexaminable_discards` (a re-look
        candidate list — the divergence mirror of the graph R3-mirror; SURFACE-ONLY, never auto-un-sealed).
        Pass `reexamine=[candidate_ids]` to EXPLICITLY un-seal those candidates: each is dropped from the
        brief's discards and its failure fate cleared so it returns to the proposal pool to be
        re-materialized / re-grounded against the new source. Un-sealing never changes a graph verdict."""
        from kg_engine.divergence import pipeline as dpipe
        # Explicit un-seal FIRST, so this call's recall/discard view reflects the un-sealed candidates.
        unsealed = engine._unseal_discards(project, reexamine) if reexamine else []
        out = dpipe.recall(project, k=k, home=engine._diverge_home())
        fates = engine._sync_materialized_fates(project)
        if fates:
            out["materialized_failures_discarded"] = fates
        if unsealed:
            out["reexamined_unsealed"] = unsealed
        reexaminable = engine._reexaminable_discards(project)
        if reexaminable:
            out["reexaminable_discards"] = reexaminable
        return out

    @mcp.tool()
    @_tool_result
    def kg_diverge_materialize(project: str, candidate_ids: list | None = None,
                               node_type: str = "claim",
                               edges: list | None = None,
                               cliche_ids: list | None = None) -> dict:
        """Materialize PINNED ideas into the graph — the EXPLICIT action (nothing enters the
        graph implicitly; kickoff Q5). Each pinned candidate becomes a node in the
        hypothesized lane via the propose door (kg_propose -> kg_write -> boundary): it lands
        `provenance=hypothesized, epistemic_state=unverified`, carrying its full lineage
        ([diverge] pinned / brief / session / mechanism / operator) in the node body. No
        source present? It simply WAITS in the lane — /burgess:kg-ground later promotes it only with
        support (span or citation) and may fail it into permanent negative memory.
        `candidate_ids` defaults to every pin with a live session record; a pin from an
        ENDED session has no record left (I10) — re-ingest it first (reported as skipped).
        Optional `edges` are extra propose-lane edges linking materialized ideas to existing
        nodes ({source, target, relation[, notes]}); they transit the SAME boundary: claimed
        verdicts are stripped, text-claim provenance is refused, unknown fields are rejected.
        Pinned items may be ORDERED FIRST in the grounding queue; being pinned never changes
        a grounding VERDICT (verdict neutrality, I5). When a source is already configured and at
        least one pin materialized, the result carries an advisory-only `advisory` string noting
        that grounding these pins against the existing source will correctly leave a novel idea
        `unverified` until supporting sources are added (Part C — never a disposition or verdict).
        `cliche_ids` (e.g. ["o1", "o4"]) carries clichés of this session's map (kg_diverge_ingest's
        `cliches`) as `cliche-<brief>-<id>` nodes in the same lane, only when the user asks. They
        need no pin, and with `cliche_ids` alone no pin goes in. /burgess:kg-ground judges a cliché
        like any proposal: grounded with support, rejected without; it never joins the brief's
        discards."""
        return engine.kg_diverge_materialize(project, candidate_ids=candidate_ids,
                                             node_type=node_type, edges=edges,
                                             cliche_ids=cliche_ids)

    @mcp.tool()
    @_tool_result
    def kg_diverge_export(project: str, brief: str = "") -> dict:
        """Write every idea of this brief's current session to one Markdown file the user keeps, and
        return its absolute `path`. Call it when the user ends the session or asks to save the ideas.
        Per idea, the file holds its text, the `explanation` it was ingested with, its descriptor, its
        operator and parents, the batch it arrived in and the batches whose slate showed it, and what
        the user did with it: pinned, discarded, compared, materialized into the graph. `brief` (the
        user's own words) heads the file. The engine writes it under .kg/diverge/<project>/, one file
        per session, and never in the project root, which may be the source folder that
        /burgess:kg-build reads. Nothing reads it back. Never assemble the file yourself, with Bash, a
        script, or by reading `.kg/diverge/` or the conversation transcript. `unexplained` lists ideas
        ingested without an `explanation`. Near-duplicates the ingest set aside were never kept, so
        they are not in it. When the session stored a cliché map, the file lists it and the result's
        `cliches` gives each one with its role; a held_out one carries `closest`, the ideas nearest
        to it by cosine similarity in this session's embedding space (advisory, it ranks nothing).
        Purely a record: it changes no state."""
        from kg_engine.divergence import export_ideas as dexport
        return dexport.export_ideas(project, brief=brief, home=engine._diverge_home())


def _preload_native_deps() -> None:
    """Import the heavy native projection deps (numpy, igraph, leidenalg) — and networkx — ONCE at
    startup, on the MAIN thread, BEFORE the asyncio serve loop / anyio worker threads exist.

    Load-bearing, not a mere warm-up (BURGESS_BUG_kg_context_hang, failure #1). The projector imports
    these LAZILY, deep inside ``_leiden``/``_ranks`` — so on a populated canon the FIRST read that
    projects (``kg_context``, ``query_graph``, any lazy-projecting read) triggers the very first
    ``import numpy`` from WITHIN an MCP handler, i.e. on the event-loop thread while anyio worker threads
    are already alive. On Windows that late native-extension load (numpy → OpenBLAS spawning threads) can
    DEADLOCK on the loader lock and never return; the handler hangs, and the watchdog's own force-exit
    then also blocks on that same lock (see ``_hard_exit``). Importing here — single-threaded, before any
    of that exists — both (a) removes the multi-second-to-forever hot-path stall and (b) sidesteps the
    loader-lock deadlock entirely: ``sys.modules`` is warm, so the projector's later lazy imports are pure
    cache hits that take no loader lock. This is the highest-impact / lowest-risk of the reported fixes.

    Best-effort: a genuinely-absent or broken dep must still DEGRADE gracefully — without leidenalg the
    projector runs igraph's own Leiden, and without igraph pure-Python label propagation
    (``projector.leiden_membership`` / ``_leiden``); every ``kg_*`` graph tool keeps working — so an import
    failure here is logged at INFO and swallowed, NEVER a startup failure. Ordered so numpy (the actual
    hang site) is imported first and alone, before igraph pulls it in transitively."""
    fallback = {"leidenalg": "projection will use igraph's built-in Leiden instead",
                "igraph": "projection will fall back to label propagation"}
    for name in ("numpy", "networkx", "igraph", "leidenalg"):
        try:
            __import__(name)
        except Exception as e:  # noqa: BLE001 — a missing/broken native dep must degrade, not block startup
            logger.info("preload: %s unavailable (%s: %s); %s", name, type(e).__name__, e,
                        fallback.get(name, "projection will fall back to the pure-Python path if needed"))


def _start_watchdog() -> "_Watchdog | None":
    """Construct + start the handler watchdog from KG_HANDLER_TIMEOUT (default DEFAULT_HANDLER_TIMEOUT;
    0/negative/invalid disables it), and publish it for the tool envelope to feed. Returns it (or None)."""
    global _WATCHDOG
    try:
        timeout = float(os.environ.get("KG_HANDLER_TIMEOUT", DEFAULT_HANDLER_TIMEOUT))
    except (TypeError, ValueError):
        timeout = DEFAULT_HANDLER_TIMEOUT
    if timeout <= 0:
        return None
    _WATCHDOG = _Watchdog(timeout).start()
    return _WATCHDOG


def main() -> None:
    # Configure the rotating server log + uncaught-exception hooks FIRST, before anything that can fail,
    # so even an engine-construction error lands in <KG_DATA>/server.log with a full traceback (the whole
    # transport-crash class was previously undiagnosable because nothing was persisted).
    configure_logging()
    logger.info("kg_engine.server starting (version=%s pid=%s)", __version__, os.getpid())
    # Pull the heavy native projection deps (numpy/igraph/leidenalg) into sys.modules NOW — on the main
    # thread, before the watchdog thread and the asyncio/anyio serve loop start — so the first read that
    # projects never triggers a late, cross-thread native import that can deadlock the Windows loader lock
    # (BURGESS_BUG_kg_context_hang, fix #1). Before _start_watchdog for a fully single-threaded import.
    _preload_native_deps()
    _start_watchdog()
    try:
        from mcp.server.fastmcp import FastMCP
        # The lifespan writes <KG_DATA>/.engine-ready as the serve loop comes up so the Node supervisor can
        # tell a post-init crash (exit clean -> client reconnects) from a startup crash (relaunch in place).
        mcp = FastMCP("burgess", lifespan=readiness_lifespan)
        engine = build_engine_from_env()
        _register(mcp, engine)
        # mcp.run() returns NORMALLY on a clean client disconnect (stdin EOF closes the stdio transport
        # and the serve loop exits) -> exit 0, and the supervisor does NOT relaunch (session ending). A
        # per-request cancellation does NOT reach here: the mcp serve loop isolates each handler and keeps
        # serving (see _tool_result). Only an UNEXPECTED exception escaping the loop is a crash.
        mcp.run()
    except KeyboardInterrupt:
        logger.info("server interrupted (SIGINT); shutting down cleanly")
    except SystemExit:
        raise
    except BaseException:  # noqa: BLE001 — log EVERY way the serve loop can die before the process goes
        logger.critical("server crashed out of the serve loop; exiting %s so the supervisor relaunches",
                        EXIT_CRASH, exc_info=True)
        # SystemExit triggers normal interpreter shutdown (atexit -> logging flush), so no explicit
        # shutdown() here — that would close handlers before the `finally` line below is logged.
        raise SystemExit(EXIT_CRASH)
    finally:
        logger.info("server exiting (pid=%s)", os.getpid())


if __name__ == "__main__":
    main()
