"""launch_when_gpu_free.py -- detached ignition sequencer (2026-09-10).

Runs OUTSIDE the agent session (started via Start-Process), so WB session
events cannot kill it (previous run_in_background loops were killed).

Sequence (lead ruling, 5-min polling):
  1. Poll torch free VRAM every 300 s, max 12 polls (60 min window).
  2. free >= 6 GB  ->  run --gpu-smoke three-tower real-model gate
     (logs/r1_gpu_smoke_auto.txt); assert "ALL TOWERS PASS".
  3. Smoke PASS  ->  launch gpuq scheduler detached
     (tasks_scheduler_ready.json: peds_embed_all PRI1 only; ext tasks
     rejoin after AUDIT-EXT PASS).
  4. Any failure -> IGNITION-FAILED state + exit code, await human ruling.

All steps append to logs/vram_watchloop_5min.txt (poll log, lead contract)
and logs/ignition_state.txt (state machine + pids).
"""
import os
import sys
import time
import json
import subprocess

PY = sys.executable
ROOT = "C:/EpiPrev"
WATCH_LOG = os.path.join(ROOT, "logs", "vram_watchloop_5min.txt")
STATE_LOG = os.path.join(ROOT, "logs", "ignition_state.txt")
SMOKE_LOG = os.path.join(ROOT, "logs", "r1_gpu_smoke_auto.txt")
IGNITION_LOG = os.path.join(ROOT, "logs", "gpuq_ignition.txt")

POLL_INTERVAL_S = 300
MAX_POLLS = 12
FREE_GB_MIN = 6.0

SMOKE_CMD = [PY, "-u", os.path.join(ROOT, "code", "extract_peds_embeds.py"),
             "--gpu-smoke", "--chain-local"]
SCHED_SCRIPT = ("C:/Users/TS/.workbuddy/skills/gpuq/scripts/"
                "start_scheduler.py")
SCHED_ARGS = [PY, "-u", SCHED_SCRIPT,
              "--config", os.path.join(ROOT, "gpuq", "scheduler_config.json"),
              "--tasks", os.path.join(ROOT, "gpuq", "tasks_scheduler_ready.json")]


def log(path, msg):
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    line = "%s %s" % (stamp, msg)
    with open(path, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line, flush=True)


def state(msg):
    log(STATE_LOG, msg)


def free_gb():
    import torch
    free, _total = torch.cuda.mem_get_info()
    return free / 2 ** 30


def main():
    state("IGNITION-SEQUENCER started pid=%d poll=%ds x%d free_min=%.1fGB"
          % (os.getpid(), POLL_INTERVAL_S, MAX_POLLS, FREE_GB_MIN))
    # ---- 1. poll ----
    ready = False
    for i in range(1, MAX_POLLS + 1):
        try:
            gb = free_gb()
            log(WATCH_LOG, "poll#%d free_GB=%.2f" % (i, gb))
            if gb >= FREE_GB_MIN:
                log(WATCH_LOG, "GPU-READY free_GB=%.2f" % gb)
                state("GPU-READY free_GB=%.2f at poll#%d" % (gb, i))
                ready = True
                break
        except Exception as exc:
            log(WATCH_LOG, "poll#%d ERROR %r" % (i, exc))
        time.sleep(POLL_INTERVAL_S)
    if not ready:
        log(WATCH_LOG, "WATCHTIMEOUT-60min still-blocked")
        state("IGNITION-ABORTED vram window never opened in 60min")
        sys.exit(2)

    # ---- 2. gpu-smoke gate ----
    state("GPU-SMOKE starting (three-tower real-model gate)")
    with open(SMOKE_LOG, "w", encoding="utf-8") as f:
        rc = subprocess.call(SMOKE_CMD, stdout=f, stderr=subprocess.STDOUT,
                             cwd=os.path.join(ROOT, "code"))
    with open(SMOKE_LOG, "r", encoding="utf-8", errors="replace") as f:
        tail = f.read()[-2000:]
    ok = rc == 0 and "ALL TOWERS PASS" in tail
    state("GPU-SMOKE rc=%d pass=%s (log: %s)" % (rc, ok, SMOKE_LOG))
    if not ok:
        state("IGNITION-FAILED gpu-smoke gate did not pass; await ruling")
        sys.exit(3)

    # ---- 3. launch scheduler (detached) ----
    os.makedirs(os.path.dirname(IGNITION_LOG), exist_ok=True)
    logf = open(IGNITION_LOG, "w", encoding="utf-8")
    proc = subprocess.Popen(
        SCHED_ARGS, stdout=logf, stderr=subprocess.STDOUT,
        cwd=os.path.join(ROOT, "gpuq"),
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP |
        subprocess.DETACHED_PROCESS)
    state("SCHEDULER-LAUNCHED pid=%d (peds_embed_all PRI1; ext tasks join "
          "after AUDIT-EXT PASS) log: %s" % (proc.pid, IGNITION_LOG))
    log(WATCH_LOG, "SCHEDULER-LAUNCHED pid=%d" % proc.pid)
    state("IGNITION-COMPLETE")
    sys.exit(0)


if __name__ == "__main__":
    main()
