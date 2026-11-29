"""第2回接続調査: 伝記資料の本文ページ形式、著作物リスト、実験論語のデータ、NDL全文APIの入口。"""
import json, os, time, urllib.parse, urllib.request
OUT = "data/probe2"; os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "shibusawa-letter-research/0.1 (non-commercial; GitHub Actions)"}
log = []
def get(url, name, keep=400_000, wait=4):
    time.sleep(wait); rec = {"url": url}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            b = r.read(); rec.update(status=r.status, ctype=r.headers.get("Content-Type"), bytes=len(b))
            open(f"{OUT}/{name}", "wb").write(b[:keep])
    except Exception as e:
        rec.update(error=repr(e))
    log.append(rec); print(rec)
D = "https://eiichi.shibusawa.or.jp/denkishiryo/digital/main/index.php?"
for q in ["DK010001k_text", "DK010001k_list", "01", "volumelink", "preface", "B1", "58", "search"]:
    get(D + q, f"denki_{q}.html")
J = "https://eiichi.shibusawa.or.jp/features/jikkenrongo/"
for p in ["asset/js/main.js", "asset/js/lib.js", "asset/js/wordcloud.js"]:
    get(J + p, "jikken_" + p.split("/")[-1])
# NDL: 論語と算盤・青淵百話の書誌（前回429）
for k, t in {"rongo_soroban": "論語と算盤", "seien_hyakuwa": "青淵百話", "kungenshu": "渋沢栄一訓言集"}.items():
    get("https://ndlsearch.ndl.go.jp/api/opensearch?" + urllib.parse.urlencode({"title": t, "cnt": "40"}), f"ndlsearch_{k}.xml", wait=15)
# NDL 全文の入口候補（論語講義 1925 上: pid 970987）
for u, n in [
    ("https://lab.ndl.go.jp/dl/api/book/970987", "lab_book.json"),
    ("https://lab.ndl.go.jp/dl/api/book/fulltext-json/970987", "lab_fulltext.json"),
    ("https://lab.ndl.go.jp/dl/api/page/970987_1", "lab_page.json"),
    ("https://dl.ndl.go.jp/api/iiif/970987/manifest.json", "dl_manifest.json"),
    ("https://dl.ndl.go.jp/pid/970987", "dl_pid.html"),
    ("https://dl.ndl.go.jp/api/item/search/info:ndljp/pid/970987", "dl_item.json"),
]:
    get(u, n, wait=6)
json.dump(log, open(f"{OUT}/log.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
