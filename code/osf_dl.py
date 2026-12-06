# -*- coding: utf-8 -*-
"""osf_dl.py — OSF 6ht43 全量 103 文件批量下载（断点续传 + size 校验 + summary.json）"""
import json, os, time, ssl, urllib.request, urllib.error

MANIFEST = r"C:/EpiPrev/logs/osf_manifest.json"
DEST_ROOT = r"C:/EpiPrev/data/raw/osf_6ht43"
LOG = r"C:/EpiPrev/logs/osf_dl.txt"
SUMMARY = r"C:/EpiPrev/logs/osf_summary.json"
PROXY = "http://127.0.0.1:1099"
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/126.0"


def log(m):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%H:%M:%S')}] {m}\n")


def opener(proxy):
    ph = {"http": proxy, "https": proxy} if proxy else {}
    op = urllib.request.build_opener(urllib.request.ProxyHandler(ph),
                                     urllib.request.HTTPSHandler(context=ctx))
    op.addheaders = [("User-Agent", UA)]
    return op


def dl_one(url, dest, expect_size):
    part = dest + ".part"
    have = os.path.getsize(part) if os.path.exists(part) else 0
    headers = {"User-Agent": UA}
    if have:
        headers["Range"] = f"bytes={have}-"
    req = urllib.request.Request(url, headers=headers)
    try:
        with opener(PROXY).open(req, timeout=300) as r:
            mode = "ab" if have and r.status == 206 else "wb"
            with open(part, mode) as f:
                while True:
                    blk = r.read(1 << 20)
                    if not blk:
                        break
                    f.write(blk)
        got = os.path.getsize(part)
        if expect_size and got != expect_size:
            log(f"    size mismatch got={got} want={expect_size}, keep .part")
            return False
        os.replace(part, dest)
        return True
    except urllib.error.HTTPError as e:
        log(f"    HTTP {e.code}")
        if e.code == 404:
            return "skip"
        return False
    except Exception as e:
        log(f"    {type(e).__name__}: {e}")
        return False


def main():
    with open(MANIFEST, encoding="utf-8") as f:
        files = json.load(f)
    log(f"manifest {len(files)} files")
    # key 用 path（GUID 唯一），name 有重名会互相覆盖
    def key(x):
        return x["path"] or x["name"]
    summary = {}
    if os.path.exists(SUMMARY):
        with open(SUMMARY, encoding="utf-8") as f:
            summary = json.load(f)
    # 3 轮全队列重试（断点续传使部分进度保留）
    for rnd in range(3):
        pending = [x for x in files if not summary.get(key(x), {}).get("ok")]
        if rnd and not pending:
            break
        log(f"=== round {rnd+1}, pending {len(pending)}")
        for x in files:
            k = key(x)
            if summary.get(k, {}).get("ok"):
                continue
            rel = x["path"].strip("/") or x["name"]
            dest = os.path.join(DEST_ROOT, rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            if os.path.exists(dest) and (not x["size"] or os.path.getsize(dest) == x["size"]):
                summary[k] = {"ok": True, "pre": True, "bytes": os.path.getsize(dest), "name": x["name"]}
                continue
            if not x["download"]:
                summary[k] = {"ok": False, "err": "no download link"}
                log(f"  SKIP {rel}: no link")
                continue
            r = dl_one(x["download"], dest, x["size"])
            if r is True:
                summary[k] = {"ok": True, "bytes": os.path.getsize(dest), "name": x["name"]}
                log(f"  OK {rel} {os.path.getsize(dest)}")
            elif r == "skip":
                summary[k] = {"ok": False, "err": "404 skip"}
            else:
                summary[k] = {"ok": False, "err": "incomplete"}
            with open(SUMMARY, "w", encoding="utf-8") as f:
                json.dump(summary, f, ensure_ascii=False, indent=1)
    with open(SUMMARY, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    n_ok = sum(1 for v in summary.values() if v.get("ok"))
    log(f"DONE ok={n_ok}/{len(files)}")


if __name__ == "__main__":
    main()
