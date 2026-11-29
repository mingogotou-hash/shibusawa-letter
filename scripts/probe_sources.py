"""接続テスト＋入口の構造調査。結果は data/probe/ に保存（HTML/JSONの先頭とステータス）。
財団サイトへの負荷配慮: リクエスト間隔 3 秒、総数を絞る。"""
import json, os, re, time, urllib.parse, urllib.request, zipfile, io, csv

OUT = "data/probe"
os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "shibusawa-letter-research/0.1 (non-commercial; GitHub Actions)"}
log = []

def get(url, name=None, keep=200_000):
    time.sleep(3)
    rec = {"url": url}
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read()
            rec.update(status=r.status, ctype=r.headers.get("Content-Type"), bytes=len(body))
    except Exception as e:
        rec.update(error=repr(e)); body = b""
    if name and body:
        open(f"{OUT}/{name}", "wb").write(body[:keep])
    log.append(rec); print(rec)
    return body

# 1) 伝記資料デジタル版
get("https://eiichi.shibusawa.or.jp/denkishiryo/digital/main/", "denki_top.html")
get("https://eiichi.shibusawa.or.jp/denkishiryo/digital/main/?about", "denki_about.html")
get("https://eiichi.shibusawa.or.jp/denkishiryo/digital/main/index.php?DK570024k", "denki_DK570024k.html")
get("https://eiichi.shibusawa.or.jp/denkishiryo/digital/main/index.php?DK010001k", "denki_DK010001k.html")
get("https://eiichi.shibusawa.or.jp/features/jikkenrongo/", "jikkenrongo_top.html")

# 2) 国立国会図書館サーチ OpenSearch で核原典の書誌と DL 永続ID を探す
queries = {
  "rongo_soroban": {"title": "論語と算盤", "creator": "渋沢栄一"},
  "seien_hyakuwa": {"title": "青淵百話", "creator": "渋沢栄一"},
  "rongo_kogi": {"title": "論語講義", "creator": "渋沢栄一"},
  "amayogatari": {"title": "雨夜譚"},
  "seien_kaikoroku": {"title": "青淵回顧録"},
  "kungenshu": {"title": "渋沢栄一訓言集"},
}
for k, q in queries.items():
    q = dict(q, cnt="30")
    get("https://ndlsearch.ndl.go.jp/api/opensearch?" + urllib.parse.urlencode(q), f"ndlsearch_{k}.xml")

# 3) 国立国会図書館デジタルコレクション / 次世代DL の API 入口
get("https://dl.ndl.go.jp/", "ndl_dl_top.html", keep=50_000)
get("https://lab.ndl.go.jp/dl/", "ndl_lab_dl_top.html", keep=50_000)

# 4) 青空文庫: 人物一覧CSVから渋沢関連を抽出
b = get("https://www.aozora.gr.jp/index_pages/list_person_all_extended_utf8.zip")
if b:
    z = zipfile.ZipFile(io.BytesIO(b))
    rows = list(csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8-sig")))
    hits = [rows[0]] + [r for r in rows[1:] if re.search("渋[沢澤]|澁[沢澤]", ",".join(r))]
    json.dump(hits, open(f"{OUT}/aozora_shibusawa.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

json.dump(log, open(f"{OUT}/log.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
