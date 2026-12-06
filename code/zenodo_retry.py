# -*- coding: utf-8 -*-
"""zenodo_retry.py — hfc_pubEpitopes.csv 耐心重试器（SPEC §1 项③）
record 10448728 (v2), 83MB, md5=439afa380a4c9154dc8e90a3b8514bc4
路线 failover: proxy 1099 <-> 直连, 断点续传, 404 跳过, 504 抖动耐心重试。
"""
import json, os, time, hashlib, urllib.request, urllib.error, ssl

DEST = r"C:/EpiPrev/data/raw/hfc_pubEpitopes.csv"
META = r"C:/EpiPrev/data/raw/zenodo_10448728.json"
LOG = r"C:/EpiPrev/logs/zenodo_retry.txt"
PROXY = "http://127.0.0.1:1099"
MD5 = "439afa380a4c9154dc8e90a3b8514bc4"
UA = "EpiCENSUS-rebuild/1.0"
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE


def log(m):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%H:%M:%S')}] {m}\n")


def opener(proxy):
    ph = {"http": proxy, "https": proxy} if proxy else {}
    op = urllib.request.build_opener(urllib.request.ProxyHandler(ph),
                                     urllib.request.HTTPSHandler(context=ctx))
    op.addheaders = [("User-Agent", UA)]
    return op


def md5_file(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def get_file_url():
    # 先 API 拿精确文件链接（含 checksum 交叉验证），失败退回构造链接
    for route, proxy in (("api_proxy", PROXY), ("api_direct", None)):
        try:
            with opener(proxy).open("https://zenodo.org/api/records/10448728", timeout=90) as r:
                meta = json.loads(r.read().decode())
            with open(META, "w", encoding="utf-8") as f:
                json.dump(meta, f, ensure_ascii=False, indent=2)
            for x in meta.get("files", []):
                if x.get("key") == "hfc_pubEpitopes.csv":
                    log(f"api ok via {route}: {x.get('key')} {x.get('size')} {x.get('checksum')}")
                    return x["links"]["self"]
            log(f"api ok via {route} but file not listed")
        except Exception as e:
            log(f"api {route} FAIL {type(e).__name__}: {e}")
    return "https://zenodo.org/records/10448728/files/hfc_pubEpitopes.csv?download=1"


def download(url):
    for attempt in range(1, 11):  # 10 轮耐心
        for route, proxy in (("proxy1099", PROXY), ("direct", None)):
            try:
                part = DEST + ".part"
                have = os.path.getsize(part) if os.path.exists(part) else 0
                headers = {"User-Agent": UA}
                if have:
                    headers["Range"] = f"bytes={have}-"
                req = urllib.request.Request(url, headers=headers)
                with opener(proxy).open(req, timeout=180) as r:
                    mode = "ab" if have and r.status == 206 else "wb"
                    n = have if mode == "ab" else 0
                    t0 = time.time()
                    with open(part, mode) as f:
                        while True:
                            blk = r.read(1 << 20)
                            if not blk:
                                break
                            f.write(blk)
                            n += len(blk)
                            if time.time() - t0 > 60:
                                log(f"  progress {n>>20}MB via {route}")
                                t0 = time.time()
                os.replace(part, DEST)
                got = md5_file(DEST)
                if got == MD5:
                    log(f"MD5 OK ({n} bytes) via {route}")
                    return True
                log(f"  md5 mismatch got={got}, restart")
                os.remove(DEST)
            except urllib.error.HTTPError as e:
                log(f"  attempt {attempt} {route} HTTP {e.code}")
                if e.code == 404:
                    return False
            except Exception as e:
                log(f"  attempt {attempt} {route} {type(e).__name__}: {e}")
        time.sleep(min(30 * attempt, 120))
    return False


def main():
    if os.path.exists(DEST) and md5_file(DEST) == MD5:
        log("already present, md5 OK")
        return
    url = get_file_url()
    ok = download(url)
    log("SUCCESS" if ok else "GIVEUP after all attempts")


if __name__ == "__main__":
    main()
