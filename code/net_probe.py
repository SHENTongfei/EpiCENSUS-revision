# -*- coding: utf-8 -*-
"""net_probe.py — REBUILD_SPEC §1 网络纪律第一步：代理 1099/10807 现探 + 直连矩阵。
输出 C:/EpiPrev/logs/net_probe.txt。CPU only，无下载动作。"""
import socket, urllib.request, urllib.error, ssl, json, time

OUT = r"C:/EpiPrev/logs/net_probe.txt"
TIMEOUT = 12

TARGETS = [
    ("zenodo_api", "https://zenodo.org/api/records/10448728"),
    ("zenodo_static", "https://zenodo.org/records/10448728"),
    ("github_api", "https://api.github.com/repos/kepsi/Dolphyn"),
    ("github_codeload", "https://codeload.github.com/kepsi/Dolphyn/zip/refs/heads/main"),
    ("osf", "https://api.osf.io/v2/nodes/"),
    ("springer", "https://www.nature.com/"),
    ("hf_mirror", "https://hf-mirror.com/"),
]

ROUTES = [("direct", None),
          ("proxy_1099", "http://127.0.0.1:1099"),
          ("proxy_10807", "http://127.0.0.1:10807")]

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE


def probe(route_name, proxy):
    lines = [f"--- route: {route_name} (proxy={proxy}) ---"]
    # 1) TCP 层：代理端口是否开着
    if proxy:
        host, port = proxy.replace("http://", "").split(":")
        s = socket.socket()
        s.settimeout(3)
        try:
            s.connect((host, int(port)))
            lines.append(f"  port {port}: OPEN")
        except Exception as e:
            lines.append(f"  port {port}: CLOSED ({type(e).__name__})")
        finally:
            s.close()
    # 2) HTTP 层逐目标
    for name, url in TARGETS:
        t0 = time.time()
        try:
            handlers = []
            if proxy:
                handlers.append(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
            else:
                handlers.append(urllib.request.ProxyHandler({}))
            opener = urllib.request.build_opener(*handlers)
            opener.addheaders = [("User-Agent", "EpiCENSUS-rebuild/1.0")]
            req = urllib.request.Request(url, method="GET")
            with opener.open(req, timeout=TIMEOUT) as r:
                head = r.read(200)
                dt = time.time() - t0
                lines.append(f"  {name}: HTTP {r.status} {dt:.1f}s bytes>= {len(head)}")
        except urllib.error.HTTPError as e:
            lines.append(f"  {name}: HTTP {e.code} (HTTPError)")
        except Exception as e:
            lines.append(f"  {name}: FAIL {type(e).__name__}: {e}")
    return lines


def main():
    out = ["net_probe start " + time.strftime("%Y-%m-%d %H:%M:%S")]
    for route_name, proxy in ROUTES:
        out += probe(route_name, proxy)
    out.append("net_probe done")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print("written", OUT)


if __name__ == "__main__":
    main()
