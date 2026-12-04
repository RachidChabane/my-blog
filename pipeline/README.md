# `pipeline/` — the autonomous content engine

The scheduled editorial writing engine (`docs/writing-flow.md`, `M-6`, `NFR-10`).
One run writes one bilingual article (or one radar brief) and commits it. This
package is **tooling that commits markdown to the repo**, not a hosted service.

## How a run is driven

A run is a **slate** of dependent tasks. [`pipeline/engine`](./engine) drives it:
each task is a Python **stage program** that starts a Claude session only where a
model has to decide something (search, write, judge, revise) and does the rest
itself (dedup, validation, gates, publish, commit).

```
essay:  research ──▶ select ──▶ argue ──▶ draft (FR+EN) ──▶ publish
radar:  research ──▶ draft (FR+EN) ──▶ publish
```

| Task       | Sessions (nothing to repair)                          | Done by the engine                                   |
| ---------- | ----------------------------------------------------- | ---------------------------------------------------- |
| `research` | 1 author                                              | validates `candidates.json`                          |
| `select`   | 1 author                                              | semantic dedup, validates `brief.md`                 |
| `argue`    | 2 judges (argument, source independence)              | builds each judge's payload, runs the two gates      |
| `draft`    | 1 author + 4 judges (evidence, editorial, reader ×2)  | structural checks, the gates of `invariants.yaml`    |
| `publish`  | 1 concept-extraction session (essay), none (radar)    | publishes both languages or neither, commits         |

- **One session = one prompt.** The builders live in [`prompts/`](./prompts) and
  [`radar/prompts.py`](./radar/prompts.py); the stage programs in
  [`engine/essay.py`](./engine/essay.py) and [`radar/program.py`](./radar/program.py).
- **Judge ≠ author by construction.** A judge is a fresh session whose prompt
  names the only files it may read; it writes its own findings file and a gate
  reads it. Nobody edits a verdict.
- **Revise loop.** When a draft gate fails, one revise session gets the failing
  gates' output; only the judges whose input files changed run again
  (`engine/judges.py`, by content hash). After `max_revise_rounds` the draft
  blocks (`engine/revise.py`).
- **Reader verdict and notes.** A reader judge answers for the post as a whole:
  `clean` when it reads as a person's, `revision_needed` when it reads as
  generated. The passages it quotes on a `clean` verdict are notes; one polish
  session works on them, and its result is kept only when every check and
  judge still passes.
- **Fallback.** A blocked `argue` or `draft` re-drives both on the brief's next
  fallback topic (`gate/fallback.py`), `fallback_topic_attempts` times.
- `publish depends_on [draft]`, so a blocked draft never publishes:
  **bilingual-or-nothing** (`NFR-11`).

Sessions run as interactive `claude` TUIs in tmux, so they bill to the
subscription. The engine uses [`claude-plan-execute`](https://github.com/RachidChabane/claude-plan-execute)
(cpe) as a library for that transport and for the state file; it does not use
cpe's plan/review/implement cycle. A session that hits the subscription limit
waits for the reset and retries (`engine/session.py`).

## Run-dir contract

```
pipeline/runs/<run_id>/        # radar: pipeline/runs-radar/<run_id>/
  tasks.yaml                   # the slate: tasks, order, gates, commit message
  .claude/settings.json        # what makes a run session a bare worker (below)
  plans/
    state.json                 # cpe State: per-task status, block_reason
    task-<id>/                 # that task's artifacts
      usage.jsonl              # one row per session: label, model, tokens, duration
      judged.json              # which judge read which inputs (content hashes)
```

Every session runs with **cwd = `run_dir`** (inside the repo), so prompts name
repo files by absolute path. `runner.run_settings` writes the run's Claude Code
project settings: no hooks (the owner's end-of-session notification has no
reader in an unattended run), no auto memory, no personal instructions file,
plugins or connectors, and the standard context window.

## Running

```python
from pipeline import PipelineConfig, run
from pipeline.engine import essay
from pipeline.engine.driver import DirectDriver

cfg = PipelineConfig.from_env()                 # discovers the cpe checkout
driver = DirectDriver(cfg, essay.PROGRAMS, commit=essay.COMMIT_PATHS)
result = run("2026-06-02", cfg, driver)         # live: needs tmux + a Claude login
result = run("2026-06-02", cfg, driver, resume=True)   # skips the tasks already done
```

`PIPELINE_MODEL` sets the model of every session (default `sonnet`);
`CLAUDE_PLAN_EXECUTE_HOME` points at the cpe checkout when it is not on `PATH`.

### What a run costs

`plans/task-<id>/usage.jsonl` is the ledger. Sum it per run to compare runs:

```
python3 - <<'PY'
import json, pathlib, sys
rows = [json.loads(l) for p in pathlib.Path(sys.argv[1]).glob("plans/task-*/usage.jsonl")
        for l in p.read_text().splitlines() if l.strip()]
for key in ("input", "output", "cache_read", "cache_create"):
    print(key, sum(r.get(key, 0) for r in rows))
print("sessions", len(rows))
PY
```

## Scheduling (M-5)

The run is driven on a **LOCAL** cron/launchd schedule (not CI — CI has no Claude
subscription login), via `python -m pipeline.schedule.cron`:

```
run      drive one editorial slate (records a heartbeat; alerts on failure/block)
monitor  dead-man's-switch: alert on a missed / stalled / overdue run
pause    pause the schedule  (FR-F4 — a config flag, no code change)
resume   resume the schedule (FR-F4)
status   recent run history + pause state + next fire (FR-F1)
render   print the reference crontab + launchd plist (`--resolve` fills real paths)
```

**Two entries = a dead-man's-switch** (a missed run can't self-report): a
**RUN** on Tuesday and Friday (09:00) plus a **MONITOR** on the same days
(`schedule/cadence.py`). The radar is a third job on Monday, Wednesday and
Friday at 07:00 (`python -m pipeline.radar.cron`). Install them as an
owner runner-setup step (same family as the one-time tmux/subscription login) —
copy `pipeline/schedule/scheduler.cron.example` into `crontab -e` (or load
`scheduler.plist.example` as two LaunchAgents) after editing `<REPO_ROOT>` /
`<STATE_DIR>`, or pipe `python -m pipeline.schedule.cron render --resolve` into
`crontab -`. The schedule code **never** auto-installs or touches the real
crontab. Runtime state (heartbeat/alerts ledgers, the `schedule.json` pause flag,
`cron.log`) lives under `pipeline/schedule/state/` and is gitignored.

**Times are dual-framed, reconciled by run_id.** The local cron `HOUR` is
wall-clock (`0 9 * * 2,5` = 09:00 _local_); the heartbeat `Cadence` is UTC-framed.
They are reconciled by matching the period on the **run_id / calendar day**, not
the instant — so a healthy 07:00-UTC (= 09:00 Paris) record is not mis-read as a
missed 09:00-UTC slot (holds for any offset west of UTC+10).

> **Honest limitations (do not over-claim "alerts on missed runs").** The local
> monitor shares the runner's failure domain: it catches _"machine up, run
> failed/overdue"_ but **not** _"machine asleep/off"_ (macOS cron has no
> catch-up). A wait on the subscription limit shorter than `schedule_grace_hours`
> (an owner knob) reads as a benign in-flight `pending`, never a false missed. The
> build ships **File / Log / Collecting** alert sinks only; a live **email /
> webhook** channel and an **external uptime-ping** dead-man's-switch are
> POST-SECRET seams behind the `AlertSink` Protocol. And the **git push** that
> fires the Cloudflare Pages deploy + reindex is owner/deploy-wiring — **not** a
> push from the schedule code.
>
> **Live runs (post-OQ-5):** set `PIPELINE_EMBEDDER=real` so the `select` stage
> dedups with the real multilingual embedder, not the monolingual offline fake.

## Tests — fully offline

`pytest -q pipeline` runs with **no claude, no tmux, no network, no secrets**.
`test_engine.py` drives the stage programs and the driver with a scripted
`SessionRunner` that writes the files a session would; the stage CLIs, the state
file (cpe's real `State`) and the publish commit (a temp git repository) are
real. `FakeClaudeDriver` covers slate assembly, resume and the fallback loop.
cpe is made importable offline by `conftest.py` (discovery → `sys.path`).

> **Live-only boundary:** the tests prove which sessions a stage starts, what
> each prompt names, and what the engine does with the files that come back.
> They do not prove a live session obeys its prompt; only a real run does.

## Notes

- `pipeline/house_style.md` and `pipeline/invariants.yaml` belong to the
  editorial run and are distinct from the build slate's `docs/persona.md` /
  `docs/invariants.yaml`.
- See `docs/writing-flow.md` for the editorial flow the stages implement.
