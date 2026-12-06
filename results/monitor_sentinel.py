#!/usr/bin/env python
# chain-monitor sentinel v2 (SIR-9 F2/F3): heartbeat+progress dual-stamp, file health, lock audit, torch VRAM
# Usage: python monitor_sentinel.py  -> verdict lines to stdout + append to sentinel_log.txt
import os, sys, json, time, datetime, glob

import psutil
RESULTS = r"C:\EpiPrev\results"
GPUQ = r"C:\EpiPrev\gpuq"
LOGDIRS = [
    os.path.join(RESULTS, "logs"),                       # legacy path
    os.path.join(GPUQ, "runtime", "log"),                # P15 conventional runtime
    r"C:\WorkBuddyBigFiles\routeb\gpuq-runtime\log",     # RouteB (non-ours, GPU consumer watch)
]
EXTRA_LOGBINS = [GPUQ]

def nonws(path):
    try:
        with open(path, "r", errors="replace") as f:
            return sum(1 for c in f.read() if not c.isspace())
    except Exception:
        return -1

def main():
    now = datetime.datetime.now()
    lines = [f"=== sentinel {now.strftime('%F %T')} ==="]
    alerts = []

    # 1) torch VRAM (never trust nvidia-smi CLI)
    try:
        import torch
        if torch.cuda.is_available():
            fb, tb = torch.cuda.mem_get_info(0)
            lines.append(f"GPU torch: free={fb/2**30:.2f}GiB total={tb/2**30:.2f}GiB")
            if fb/2**30 < 1.0:
                alerts.append(f"GPU free {fb/2**30:.2f}GiB < 1GiB (OOM risk)")
        else:
            lines.append("GPU torch: cuda NOT available")
            alerts.append("torch.cuda NOT available (driver/torch regression)")
    except Exception as e:
        lines.append(f"GPU torch: ERROR {e}")
        alerts.append(f"torch probe failed: {e}")

    # 2) lock audit
    locks = glob.glob(os.path.join(GPUQ, "chain.lock"))
    for lk in locks:
        try:
            pid = int(open(lk).read().strip().split()[0])
            alive = psutil.pid_exists(pid)
            lines.append(f"chain.lock owner={pid} alive={alive}")
            if not alive:
                alerts.append(f"STALE LOCK: chain.lock owner PID {pid} dead (needs rename-archive)")
        except Exception as e:
            lines.append(f"chain.lock unreadable: {e}")
    if not locks:
        lines.append("chain.lock: none (slot free)")

    # 3) heartbeat/progress dual-stamp sweep
    state_file = os.path.join(RESULTS, "sentinel_state.json")
    prev = {}
    if os.path.exists(state_file):
        try: prev = json.load(open(state_file))
        except Exception: prev = {}
    seen = set()
    for d in LOGDIRS:
        if not os.path.isdir(d): continue
        for hb in glob.glob(os.path.join(d, "*.heartbeat")):
            if ".stale" in hb: continue
            base = hb[:-len(".heartbeat")]
            name = os.path.basename(base)
            seen.add(name)
            mtime = os.path.getmtime(hb)
            age_min = (time.time() - mtime) / 60
            hnw = nonws(hb)
            prog = base + ".progress"
            pw = os.path.getmtime(prog) if os.path.exists(prog) else 0
            pc = nonws(prog) if os.path.exists(prog) else -1
            prev_pc = prev.get(name, {}).get("pc")
            pc_changed = (prev_pc is None) or (pc != prev_pc)
            lines.append(f"{name}: hb_age={age_min:.0f}min hb_nonws={hnw} prog_nonws={pc} prog_changed={pc_changed}")
            # health: whitespace-corrupted heartbeat
            if hnw == 0:
                alerts.append(f"FILE HEALTH: {name}.heartbeat blank-corrupted (0 non-ws chars)")
            # fake-alive: heartbeat fresh but progress stamp unchanged across checks (run-phase only)
            if age_min < 45 and prev_pc is not None and not pc_changed and age_min > 0:
                # heartbeat ticked but progress identical -> possible fake-alive; only alert if this persists
                fake_count = prev.get(name, {}).get("fake_streak", 0) + 1
                prev[name] = {"pc": pc, "fake_streak": fake_count}
                if fake_count >= 3:
                    alerts.append(f"FAKE-ALIVE: {name} heartbeat ticking but progress unchanged {fake_count} checks")
                    continue
            else:
                prev[name] = {"pc": pc, "fake_streak": 0}
            # dead-heartbeat: 45min criterion (loading exemption handled by runbooks, report anyway)
            if age_min > 45:
                alerts.append(f"HEARTBEAT STALE: {name} last beat {age_min:.0f}min ago (>45min)")
    # forget stale names no longer on disk
    prev = {k: v for k, v in prev.items() if k in seen}
    json.dump(prev, open(state_file, "w"))

    # 4) chunk progress (embeddings dir if present)
    for emb in [r"C:\EpiPrev\data\peds_15mer\embeddings", r"C:\EpiPrev\data\embeddings"]:
        if os.path.isdir(emb):
            n = len(glob.glob(os.path.join(emb, "chunk_*.npz"))) + len(glob.glob(os.path.join(emb, "*.npy")))
            man = os.path.exists(os.path.join(emb, "manifest.json"))
            lines.append(f"embdir {emb}: products={n} manifest={man}")

    lines.append("VERDICT: " + ("ALERT " + " | ".join(alerts) if alerts else "clean"))
    out = "\n".join(lines)
    print(out)
    with open(os.path.join(RESULTS, "sentinel_log.txt"), "a", encoding="utf-8") as f:
        f.write(out + "\n")

if __name__ == "__main__":
    main()
