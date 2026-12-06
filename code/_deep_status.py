# -*- coding: utf-8 -*-
"""Deep status probe: CPU util (total + per-core), GPU util/VRAM (torch),
EB process liveness, checkpoint progress, embedding finite/NaN check."""
import os, glob, time
import psutil
import numpy as np

print("== CPU ==")
pct = psutil.cpu_percent(interval=1)
per = psutil.cpu_percent(interval=1, percpu=True)
print("total=%.0f%%  cores_busy=%d/%d  per-core_first8=%s" % (
    pct, sum(1 for x in per if x > 20), len(per), [int(x) for x in per[:8]]))

print("== GPU (torch) ==")
try:
    import torch
    f, t = torch.cuda.mem_get_info()
    print("free=%.2f GiB / %.1f GiB  used=%.2f GiB" % (f/2**30, t/2**30, (t-f)/2**30))
except Exception as e:
    print("torch gpu err", e)

print("== my EB processes ==")
n = 0
for p in psutil.process_iter(['pid','name','cmdline','cpu_percent','memory_info']):
    try:
        cl = ' '.join(p.info['cmdline'] or [])
        if 'eb_loop' in cl or 'eb_engine' in cl or 'eb_guard' in cl:
            mi = p.info['memory_info']
            print("pid=%d cpu=%.0f%% rss=%.0fMB %s" % (p.info['pid'], p.cpu_percent() or 0,
                  (mi.rss/2**20 if mi else -1), cl[:120]))
            n += 1
    except Exception:
        pass
print("eb_procs=%d" % n)

print("== multilen ankh checkpoint progress ==")
ck = sorted(glob.glob(r"C:/EpiPrev/data/peds_15mer/multilen_embeddings/multilen/ankh_base/rckpt_*.npy"))
if ck:
    last = os.path.basename(ck[-1])
    mt = os.path.getmtime(ck[-1])
    age = time.time() - mt
    print("checkpoints=%d last=%s age=%.0fs" % (len(ck), last, age))
else:
    print("no checkpoints")
emb = r"C:/EpiPrev/data/peds_15mer/multilen_embeddings/multilen/ankh_base/embeddings.npz"
print("embeddings.npz exists:", os.path.exists(emb))

print("== VRC esm2_650M progress ==")
ck2 = sorted(glob.glob(r"C:/EpiPrev/data/external/vrc7k/embeddings/vrc/esm2_650M/rckpt_*.npy"))
print("vrc650 ckpts=%d last=%s" % (len(ck2), os.path.basename(ck2[-1]) if ck2 else "-"))
print("vrc650 npz:", os.path.exists(r"C:/EpiPrev/data/external/vrc7k/embeddings/vrc/esm2_650M/embeddings.npz"))

print("== deep validation: existing tower embeddings NaN/zero-row check ==")
def chk(path, name):
    try:
        z = np.load(path, allow_pickle=False)["arr"]
        nan = int(np.isnan(z).sum()); zero = int((np.abs(z).sum(1) == 0).sum())
        print("%-14s shape=%s nan=%d zero_rows=%d" % (name, z.shape, nan, zero))
    except Exception as e:
        print(name, "ERR", e)
chk(r"C:/EpiPrev/data/peds_15mer/eb_embeddings/peds/ankh_base/embeddings.npz", "ankh_peds")
chk(r"C:/EpiPrev/data/peds_15mer/eb_embeddings/peds/esm2_650M/embeddings.npz", "e650_peds")
chk(r"C:/EpiPrev/data/external/vrc7k/embeddings/vrc/ankh_base/embeddings.npz", "ankh_vrc")