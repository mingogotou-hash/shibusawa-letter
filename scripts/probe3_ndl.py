"""NDLデジタルコレクションの全文テキスト取得口を特定する。"""
import json, os, re, time, urllib.request
OUT = "data/probe3"; os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "shibusawa-letter-research/0.1 (non-commercial; GitHub Actions)"}
log = []
def get(url, hdr=None, wait=3):
    time.sleep(wait)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={**UA, **(hdr or {})}), timeout=60) as r:
            b = r.read(); log.append({"url": url, "status": r.status, "ctype": r.headers.get("Content-Type"), "bytes": len(b), "head": b[:300].decode("utf-8", "ignore")}); return b
    except urllib.error.HTTPError as e:
        body = e.read()[:500].decode("utf-8", "ignore"); log.append({"url": url, "status": e.code, "body": body})
    except Exception as e:
        log.append({"url": url, "error": repr(e)})
    return None
# 1) ビューアJSから API パスを拾う
top = get("https://dl.ndl.go.jp/pid/970987") or b""
assets = set(re.findall(rb'/assets/[\w\-\.]+\.js', top))
found = set()
seen = set()
queue = list(assets)
while queue and len(seen) < 120:
    a = queue.pop(); 
    if a in seen: continue
    seen.add(a)
    js = get("https://dl.ndl.go.jp" + a.decode(), wait=1) or b""
    for m in re.findall(rb'["`\']([^"`\']*(?:fulltext|ocr|text|download|extra)[^"`\']*)["`\']', js):
        if len(m) < 200: found.add(m.decode("utf-8", "ignore"))
    for m in re.findall(rb'(?:\./|/assets/)[\w\-\.]+\.js', js):
        queue.append(b"/assets/" + m.split(b"/")[-1])
json.dump(sorted(found), open(f"{OUT}/js_strings.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# 2) 候補エンドポイント
pid, bundle = "970987", "1a7b1efb-27f0-4dc7-977f-7aebd2769f7b"
for u in [
    f"https://dl.ndl.go.jp/contents/{pid}/{bundle}/extra/fulltext.json",
    f"https://dl.ndl.go.jp/api/item/fulltext/{pid}",
    f"https://dl.ndl.go.jp/api/item/download/fulltext/{pid}",
    f"https://dl.ndl.go.jp/api/item/{pid}/fulltext",
    f"https://dl.ndl.go.jp/api/fulltext/item/{pid}",
    f"https://dl.ndl.go.jp/api/item/search/info:ndljp/pid/{pid}/fulltext",
    f"https://lab.ndl.go.jp/dl/api/book/fulltext/{pid}",
    f"https://lab.ndl.go.jp/dl/api/page/{pid}_8",
    f"https://lab.ndl.go.jp/dl/api/page/search?f-book={pid}&size=3",
    f"https://lab.ndl.go.jp/dl/api/book/search?keyword=論語講義&size=3",
]:
    b = get(u, {"Referer": f"https://dl.ndl.go.jp/pid/{pid}"})
    if b: open(f"{OUT}/cand_{len(log)}.bin", "wb").write(b[:300000])
json.dump(log, open(f"{OUT}/log.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
