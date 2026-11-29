"""デジタル版『渋沢栄一伝記資料』本編の本文ページを巻ごとに取得し、資料単位の JSONL.gz にする。

- 資料ごとの著作権ステータス（PDM 1.0 / CC BY 4.0 / 文化庁長官裁定 / 無表示）を記録する。
- 本文テキストを保存するのは PDM 1.0 と CC BY 4.0 のみ。それ以外は書誌情報だけ残す。
- 綱文（編者による事実要約、ステータス表示なし）は事実索引用に保存し、手紙への引用には使わない。
- 負荷配慮: 1リクエストごとに WAIT 秒待つ。取得済みの巻は飛ばす（再開可能）。
使い方: python scripts/crawl_denki.py 1 15
"""
import gzip, html, json, os, re, sys, time, urllib.request
BASE = "https://eiichi.shibusawa.or.jp/denkishiryo/digital/main/index.php?"
UA = {"User-Agent": "shibusawa-letter-research/0.1 (non-commercial; GitHub Actions)"}
WAIT = float(os.environ.get("WAIT", "4"))
OUT = "data/denki"; os.makedirs(OUT, exist_ok=True)
ALLOWED = {"PDM 1.0 DEED": "PDM 1.0", "CC BY 4.0": "CC BY 4.0"}

def get(q, tries=4):
    for k in range(tries):
        time.sleep(WAIT * (k + 1))
        try:
            with urllib.request.urlopen(urllib.request.Request(BASE + q, headers=UA), timeout=90) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception as e:
            print("retry", q, e, flush=True)
    return None

def txt(s):
    s = re.sub(r"<br[^>]*>", "\n", s)
    s = re.sub(r'<span class ="txtGray">- 第\d+巻 p\.\d+ -.*?ページ画像</a></span></span>', "", s, flags=re.S)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    return re.sub(r"[ \t]+\n", "\n", re.sub(r"\n{3,}", "\n\n", s)).strip()

def parse(page, kid):
    heads = {}
    for tag, key in (("h3", "hen"), ("h4", "bu")):
        m = re.search(rf'<{tag} class="cmnH\d" >(.*?)</{tag}>', page)
        if m: heads[key] = txt(m.group(1))
    m = re.search(r'<div class="cmnH5[^"]*" >(.*?)</div>', page)
    if m: heads["sho"] = txt(m.group(1))
    blocks = re.split(r'<div class="box_title" >', page)[1:]
    kobun, items = None, []
    for b in blocks:
        title_part, _, rest = b.partition('<div class="box_contents" >')
        body = rest.split("</div>", 1)[0]
        aid = re.search(r'id="(DK\d+[a-z]-\d+)"', title_part)
        pg = re.search(r'<span class ="txtGray">(第\d+巻 p\.[\d\-]+)', title_part)
        if not aid:
            kobun = {"pages": pg.group(1) if pg else None, "text": txt(body)}
            continue
        st = re.search(r'class ="auth auth_main"><a [^>]*>([^<]+)</a>', title_part)
        status = st.group(1).strip() if st else "無表示"
        tt = re.search(r'<span class="mincho1">(.*?)</span>', title_part)
        rec = {"id": aid.group(1), "kobun_id": kid, "title": txt(tt.group(1)) if tt else "",
               "pages": pg.group(1) if pg else None, "status": status, **heads,
               "url": f"{BASE}{kid}_text#{aid.group(1)}"}
        if status in ALLOWED:
            rec["license"] = ALLOWED[status]
            rec["text"] = txt(body)
        items.append(rec)
    return kobun, items

def crawl_volume(v):
    path = f"{OUT}/vol{v:02d}.jsonl.gz"
    if os.path.exists(path):
        print("skip", path); return
    idx = get(f"{v:02d}")
    kids = sorted(set(re.findall(rf"\?(DK{v:02d}\d{{4}}k)", idx or "")))
    if not kids:
        print("no kobun found; not writing", v, flush=True); return
    print(f"vol {v}: {len(kids)} kobun", flush=True)
    rows = []
    for kid in kids:
        page = get(f"{kid}_text")
        if not page:
            rows.append({"kobun_id": kid, "error": "fetch_failed"}); continue
        kobun, items = parse(page, kid)
        rows.append({"kobun_id": kid, "kobun": kobun, "n_items": len(items), "type": "kobun"})
        rows.extend(items)
    with gzip.open(path + ".tmp", "wt", encoding="utf-8") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(path + ".tmp", path)
    print("wrote", path, len(rows), flush=True)

if __name__ == "__main__":
    a, b = int(sys.argv[1]), int(sys.argv[2])
    for v in range(a, b + 1):
        crawl_volume(v)
