# -*- coding: utf-8 -*-
"""删除环境前，先把「重建配方」完整备份出来（这是删 env 的前置条件）。"""
import os, sys, json, shutil, subprocess, platform, datetime

PY = r"C:\Users\TS\.conda\envs\plm_master\python.exe"
ENV = r"C:\Users\TS\.conda\envs\plm_master"
BK = r"C:\EpiPrev\results\env_backup"
os.makedirs(BK, exist_ok=True)

report = {"generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
          "source_env": ENV, "backup_dir": BK, "artifacts": []}


def save(name, text):
    p = os.path.join(BK, name)
    with open(p, "w", encoding="utf-8", errors="replace") as f:
        f.write(text)
    report["artifacts"].append({"file": name, "bytes": os.path.getsize(p)})
    return p


def run(args, **kw):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=300,
                           encoding="utf-8", errors="replace", **kw)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return -1, "ERR:" + str(e)


# 1) pip freeze
rc, out = run([PY, "-m", "pip", "freeze"])
save("plm_master_pip_freeze.txt", out)
report["pip_freeze_rc"] = rc
report["pip_freeze_lines"] = len([x for x in out.splitlines() if x.strip()])

# 2) pip list --format=json（更结构化）
rc2, out2 = run([PY, "-m", "pip", "list", "--format=json"])
if out2.strip().startswith("["):
    save("plm_master_pip_list.json", out2)

# 3) conda list（若 conda 可用）
conda = shutil.which("conda")
if conda:
    rc3, out3 = run([conda, "list", "-p", ENV, "--json"])
    if out3.strip().startswith("["):
        save("plm_master_conda_list.json", out3)
    rc3b, out3b = run([conda, "env", "export", "-p", ENV])
    if out3b.strip():
        save("plm_master_env_export.yml", out3b)
    report["conda"] = conda
else:
    report["conda"] = None

# 4) 关键运行时版本指纹
probe = r'''
import json, sys
d = {"python": sys.version, "executable": sys.executable, "prefix": sys.prefix}
try:
    import torch; d["torch"] = torch.__version__; d["cuda_available"] = torch.cuda.is_available()
    d["cuda_version"] = getattr(torch.version, "cuda", None)
    d["cudnn"] = getattr(torch.backends.cudnn, "version", lambda: None)()
    if torch.cuda.is_available(): d["gpu"] = torch.cuda.get_device_name(0)
except Exception as e: d["torch_err"] = str(e)
for m in ["esm","safetensors","transformers","einops","numpy","pandas","scikit_learn","scipy","biotite","huggingface_hub"]:
    try:
        mod = __import__(m); d[m] = getattr(mod, "__version__", "?")
    except Exception as e: d[m] = "MISSING"
print(json.dumps(d, ensure_ascii=False, indent=1))
'''
rc4, out4 = run([PY, "-c", probe])
save("plm_master_runtime_fingerprint.json", out4)

# 5) sitecustomize.py（本地 ESM 路由补丁 —— 缺它 ESM3 必炸）
sc = os.path.join(ENV, "Lib", "site-packages", "sitecustomize.py")
if os.path.isfile(sc):
    shutil.copy2(sc, os.path.join(BK, "sitecustomize.py"))
    report["artifacts"].append({"file": "sitecustomize.py", "bytes": os.path.getsize(sc),
                                "note": "本地 ESM 权重路由补丁，新环境必须放回 Lib/site-packages/"})
    report["sitecustomize_src"] = sc
else:
    report["sitecustomize_src"] = None

# 6) conda-meta/history（包来源与安装顺序）
h = os.path.join(ENV, "conda-meta", "history")
if os.path.isfile(h):
    shutil.copy2(h, os.path.join(BK, "conda_meta_history.txt"))
    report["artifacts"].append({"file": "conda_meta_history.txt", "bytes": os.path.getsize(h)})

# 7) 备胎环境是否存在
alt = r"C:\Users\TS\.conda\envs\ribefusion_l1\python.exe"
report["alternate_env"] = {"path": alt, "exists": os.path.isfile(alt)}

with open(os.path.join(BK, "ENV_BACKUP_REPORT.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=1)

print("BACKUP DONE ->", BK)
for a in report["artifacts"]:
    print("   %-42s %8s B" % (a["file"], format(a["bytes"], ",")))
print("pip freeze lines:", report.get("pip_freeze_lines"))
print("alternate env (ribefusion_l1) exists:", report["alternate_env"]["exists"])
print()
print(out4[:1400])
