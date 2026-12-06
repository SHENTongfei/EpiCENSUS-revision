# -*- coding: utf-8 -*-
"""dl_stage1.py — REBUILD_SPEC §1 数据重下 stage 1:
(1) Zenodo 10448728 元数据落盘
(2) hfc_pubEpitopes.csv 83MB 下载 (md5 校验 439afa380a4c9154dc8e90a3b8514bc4, 断点续传)
(3) GitHub kepsi/Dolphyn codeload zip (默认分支)
路线: zenodo 走代理 1099; github 直连。404=跳过。全部日志落盘。
"""
import json, os, sys, time, hashlib, urllib.request, urllib.error, ssl, shutil

RAW = r"C:/EpiPrev/data/raw"
LOG = r"C:/EpiPrev/logs/dl_stage1.txt"
PROXY = "http://127.0.0.1:1099"
REC_ID = "10448728"
CSV_MD5 = "439afa380a4c9154dc8e90a3b8514bc4"
UA = "EpiCENSUS-rebuild/1.0"

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE


def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%H:%M:%S')}] {msg}\n")


def opener(proxy):
    ph = {"http": proxy, "https": proxy} if proxy else {}
    op = urllib.request.build_opener(
        urllib.request.ProxyHandler(ph),
        urllib.request.HTTPSHandler(context=ctx))
    op.addheaders = [("User-Agent", UA)]
    return op


def fetch_json(url, proxy, max_retry=4):
    for attempt in range(1, max_retry + 1):
        try:
            with opener(proxy).open(url, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            if attempt == max_retry:
                raise
            log(f"  fetch_json attempt {attempt} {type(e).__name__}: {e}")
            time.sleep(min(5 * attempt, 15))


def md5_file(path, buf=1 << 20):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(buf), b""):
            h.update(blk)
    return h.hexdigest()


def download(url, dest, proxy, expect_md5=None, max_retry=4):
    """断点续传下载。404 返回 False(跳过不重试)；其余异常重试。"""
    for attempt in range(1, max_retry + 1):
        try:
            part = dest + ".part"
            have = os.path.getsize(part) if os.path.exists(part) else 0
            headers = {"User-Agent": UA}
            if have > 0:
                headers["Range"] = f"bytes={have}-"
            op = opener(proxy)
            req = urllib.request.Request(url, headers=headers)
            with op.open(req, timeout=120) as r:
                total = r.headers.get("Content-Length")
                mode = "ab" if have > 0 and r.status == 206 else "wb"
                if have > 0 and r.status != 206:
                    mode = "wb"
                    have = 0
                with open(part, mode) as f:
                    n = have
                    t0 = time.time()
                    while True:
                        blk = r.read(1 << 20)
                        if not blk:
                            break
                        f.write(blk)
                        n += len(blk)
                        if time.time() - t0 > 30:
                            log(f"  progress {os.path.basename(dest)} {n>>20}MB")
                            t0 = time.time()
            os.replace(part, dest)
            if expect_md5:
                got = md5_file(dest)
                if got != expect_md5:
                    log(f"  MD5 MISMATCH {os.path.basename(dest)} got={got} expect={expect_md5} -> restart")
                    os.remove(dest)
                    continue
                log(f"  md5 OK {os.path.basename(dest)}")
            log(f"  DONE {os.path.basename(dest)} {os.path.getsize(dest)} bytes")
            return True
        except urllib.error.HTTPError as e:
            if e.code == 404:
                log(f"  SKIP 404 {url}")
                return False
            log(f"  attempt {attempt} HTTPError {e.code} {url}")
        except Exception as e:
            log(f"  attempt {attempt} {type(e).__name__}: {e} {url}")
        time.sleep(min(5 * attempt, 20))
    log(f"  GIVEUP {url}")
    return False


def main():
    os.makedirs(RAW, exist_ok=True)
    log("stage1 start")

    # (1) Zenodo 元数据
    rec_path = os.path.join(RAW, f"zenodo_{REC_ID}.json")
    try:
        meta = fetch_json(f"https://zenodo.org/api/records/{REC_ID}", PROXY)
        with open(rec_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
        files = meta.get("files", [])
        log(f"zenodo record ok: {len(files)} files, title={meta.get('metadata', {}).get('title', '')[:80]}")
        for x in files:
            log(f"  file {x.get('key')} size={x.get('size')} md5={x.get('checksum')}")
    except Exception as e:
        log(f"zenodo metadata FAIL {type(e).__name__}: {e}")
        files = []

    # (2) hfc_pubEpitopes.csv
    target = None
    for x in files:
        if x.get("key") == "hfc_pubEpitopes.csv":
            target = x
            break
    if target is None and files:
        log("hfc_pubEpitopes.csv NOT in file list; listed keys above")
    elif target is not None:
        dest = os.path.join(RAW, "hfc_pubEpitopes.csv")
        if os.path.exists(dest) and md5_file(dest) == CSV_MD5:
            log("hfc_pubEpitopes.csv already present, md5 OK, skip")
        else:
            download(target["links"]["self"], dest, PROXY, expect_md5=CSV_MD5)
    else:
        # 元数据失败时兜底: 直接构造下载链接 (Zenodo 惯例 /records/<id>/files/<name>)
        url = f"https://zenodo.org/records/{REC_ID}/files/hfc_pubEpitopes.csv?download=1"
        dest = os.path.join(RAW, "hfc_pubEpitopes.csv")
        download(url, dest, PROXY, expect_md5=CSV_MD5)

    # (3) Dolphyn zip (github 直连)
    try:
        repo = fetch_json("https://api.github.com/repos/kepsi/Dolphyn", None)
        branch = repo.get("default_branch", "main")
        log(f"dolphyn default_branch={branch}")
    except Exception as e:
        log(f"github repo meta FAIL {type(e).__name__}: {e}; fallback branch=main")
        branch = "main"
    zdest = os.path.join(RAW, f"Dolphyn-{branch}.zip")
    if not os.path.exists(zdest):
        download(f"https://codeload.github.com/kepsi/Dolphyn/zip/refs/heads/{branch}",
                 zdest, None)

    log("stage1 done")


if __name__ == "__main__":
    main()
