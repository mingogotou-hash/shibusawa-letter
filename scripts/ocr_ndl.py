"""NDLデジタルコレクションのパブリックドメイン資料を IIIF 画像で取得し、NDLOCR-Lite でテキスト化する。
- 権利コード pdm かつインターネット公開の資料だけ処理する。
- 画像は処理後に削除し、テキストだけを data/ndl/ に保存する（ページ＝IIIFのコマ番号）。
使い方: python scripts/ocr_ndl.py 970987 970988 ...
"""
import gzip, json, os, re, shutil, subprocess, sys, time, urllib.parse, urllib.request
UA = {"User-Agent": "shibusawa-letter-research/0.1 (non-commercial; GitHub Actions)"}
OUT = "data/ndl"; os.makedirs(OUT, exist_ok=True)
def get(url, wait=float(os.environ.get("WAIT", "3")), tries=6):
    for k in range(tries):
        time.sleep(wait * (k + 1))
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read()
        except Exception as e:
            print("retry", url, e, flush=True)
    raise RuntimeError(url)

def search(title):
    b = get("https://ndlsearch.ndl.go.jp/api/opensearch?" + urllib.parse.urlencode({"title": title, "cnt": "60"}), wait=10)
    t = b.decode("utf-8", "ignore"); hits = []
    for it in re.findall(r"<item>(.*?)</item>", t, flags=re.S):
        d = re.search(r"<dc:date[^>]*>(\d{4})", it); pids = re.findall(r"dl\.ndl\.go\.jp/(?:info:ndljp/pid/|pid/)(\d+)", it)
        tt = re.search(r"<title>(.*?)</title>", it); pub = re.search(r"<dc:publisher>(.*?)</dc:publisher>", it)
        hits.append({"title": tt.group(1) if tt else "", "year": d.group(1) if d else "", "publisher": pub.group(1) if pub else "", "pids": sorted(set(pids))})
    return hits

def ocr(pid):
    out = f"{OUT}/{pid}.pages.jsonl.gz"
    if os.path.exists(out): print("skip", pid); return
    item = json.loads(get(f"https://dl.ndl.go.jp/api/item/search/info:ndljp/pid/{pid}"))["item"]
    rights = (item.get("rights") or {}).get("code"); perm = (item.get("permission") or {}).get("type")
    meta = item.get("meta") or {}
    info = {"pid": pid, "rights": rights, "permission": perm, "title": meta.get("0001Dtct"), "creator": meta.get("0010Dtct"), "date": meta.get("0058Dod") or meta.get("0280Dpd")}
    print(info, flush=True)
    if rights != "pdm" or perm != "internet":
        json.dump(info | {"skipped": True}, open(f"{OUT}/{pid}.skipped.json", "w", encoding="utf-8"), ensure_ascii=False); return
    man = json.loads(get(f"https://dl.ndl.go.jp/api/iiif/{pid}/manifest.json"))
    canvases = man["sequences"][0]["canvases"]
    img = f"/tmp/img_{pid}"; txt = f"/tmp/txt_{pid}"
    shutil.rmtree(img, ignore_errors=True); os.makedirs(img)
    for i, c in enumerate(canvases, 1):
        sid = c["images"][0]["resource"]["service"]["@id"]
        open(f"{img}/{i:04d}.jpg", "wb").write(get(f"{sid}/full/2400,/0/default.jpg"))
    subprocess.run(["ndlocr-lite", "--sourcedir", img, "--output", txt], check=True)
    with gzip.open(out, "wt", encoding="utf-8") as f:
        for i in range(1, len(canvases) + 1):
            p = f"{txt}/{i:04d}.txt"
            t = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
            f.write(json.dumps({"pid": pid, "koma": i, "text": t, "source": f"https://dl.ndl.go.jp/pid/{pid}/1/{i}", "license": "PDM (NDL rights=pdm)", "method": "NDLOCR-Lite"}, ensure_ascii=False) + "\n")
    json.dump(info | {"pages": len(canvases)}, open(f"{OUT}/{pid}.info.json", "w", encoding="utf-8"), ensure_ascii=False)
    shutil.rmtree(img, ignore_errors=True)

if __name__ == "__main__":
    if sys.argv[1] == "--search":
        res = {t: search(t) for t in sys.argv[2:]}
        json.dump(res, open(f"{OUT}/search.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    else:
        for pid in sys.argv[1:]:
            ocr(pid)
