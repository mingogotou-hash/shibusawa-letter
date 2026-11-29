"""国立国会図書館デジタルコレクションから核原典の全文テキスト（OCR）を取得する。
権利コードが pdm（パブリックドメイン）の資料だけを保存する。"""
import gzip, json, os, re, time, urllib.parse, urllib.request
OUT = "data/ndl"; os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "shibusawa-letter-research/0.1 (non-commercial; GitHub Actions)"}
log = []
def get(url, wait=6, tries=3):
    for k in range(tries):
        time.sleep(wait * (k + 1))
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.status, r.read()
        except Exception as e:
            err = repr(e)
            if "429" not in err and "50" not in err: break
    return None, err.encode()

# 核原典（戦前の原版）。pid はNDLサーチで確認済みのもの＋検索で補う。
BOOKS = {
    "論語講義_乾_1925": "970987", "論語講義_坤_1925": "970988",
    "青淵百話_乾_1912": "781539", "青淵百話_坤_1912": "781540",
    "青淵回顧録_1927_a": "1034825", "青淵回顧録_1927_b": "1224583",
    "青淵回顧録_1927_c": "1908667", "青淵回顧録_1927_d": "1224604",
}
for title, extra in [("論語と算盤", {}), ("渋沢栄一訓言集", {}), ("雨夜譚", {"from": "1880", "until": "1931"})]:
    st, b = get("https://ndlsearch.ndl.go.jp/api/opensearch?" + urllib.parse.urlencode({"title": title, "cnt": "40", **extra}), wait=20)
    t = (b or b"").decode("utf-8", "ignore")
    for it in re.findall(r"<item>(.*?)</item>", t, flags=re.S):
        d = re.search(r"<dc:date[^>]*>(\d{4})", it); pids = re.findall(r"dl\.ndl\.go\.jp/(?:info:ndljp/pid/|pid/)(\d+)", it)
        tt = re.search(r"<title>(.*?)</title>", it)
        if pids and d and int(d.group(1)) <= 1945 and tt and title in tt.group(1):
            BOOKS[f"{title}_{d.group(1)}_{pids[0]}"] = pids[0]
    log.append({"search": title, "status": st})

for name, pid in BOOKS.items():
    st, b = get(f"https://dl.ndl.go.jp/api/item/search/info:ndljp/pid/{pid}")
    rec = {"name": name, "pid": pid, "item_status": st}
    if not st:
        log.append(rec); continue
    item = json.loads(b)["item"]
    rec["rights"] = (item.get("rights") or {}).get("code")
    rec["permission"] = (item.get("permission") or {}).get("type")
    meta = item.get("meta") or {}
    rec["meta"] = {k: v for k, v in meta.items() if k in ("0010Dtct", "0001Dtct", "0058Dod", "0270Dpb", "0280Dpd") or "Dtct" in k}
    if rec["rights"] != "pdm" or rec["permission"] != "internet":
        rec["skipped"] = "not public-domain/internet"; log.append(rec); continue
    bundle = item["contentsBundles"][0]
    path = (bundle.get("extra") or {}).get("fulltextPath")
    rec["fulltextPath"] = path
    got = None
    for u in [f"https://dl.ndl.go.jp/{path}", f"https://dl.ndl.go.jp/api/{path}", f"https://dl.ndl.go.jp/api/fulltext/{pid}"]:
        st2, b2 = get(u)
        rec.setdefault("tries", []).append([u, st2, len(b2 or b"")])
        if st2 == 200 and b2 and len(b2) > 1000:
            got = b2; break
    if got:
        with gzip.open(f"{OUT}/{name}_{pid}.fulltext.json.gz", "wb") as f: f.write(got)
        rec["saved"] = True
    log.append(rec); print(rec, flush=True)
json.dump(log, open(f"{OUT}/log.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
