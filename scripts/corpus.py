"""取り込み済みコーパスを一括で読み、キーワード検索する（照合作業用）。
出力は常に出典ID・ライセンス付き。PDM/CC BY 以外の本文は含まない。
使い方: python scripts/corpus.py 道理 信用 --n 20 --width 120
"""
import argparse, glob, gzip, json, re, unicodedata

def norm(s):
    return unicodedata.normalize("NFKC", s)

def load():
    docs = []
    for p in sorted(glob.glob("data/denki/vol*.jsonl.gz")):
        for l in gzip.open(p, "rt", encoding="utf-8"):
            r = json.loads(l)
            if r.get("text"):
                docs.append({"src": "伝記資料", "id": r["id"], "cite": f"デジタル版『渋沢栄一伝記資料』{r['pages']} {r['id']}", "title": r["title"], "license": r["license"], "text": r["text"]})
    for p in sorted(glob.glob("data/ndl/*.pages.jsonl.gz")):
        for l in gzip.open(p, "rt", encoding="utf-8"):
            r = json.loads(l)
            if r["text"].strip():
                docs.append({"src": "NDL", "id": f"{r['pid']}/{r['koma']}", "cite": r["source"], "title": r["pid"], "license": "PDM", "text": r["text"]})
    for l in open("data/processed/diary.jsonl", encoding="utf-8"):
        r = json.loads(l)
        docs.append({"src": "日記", "id": r["id"], "cite": r["source"], "title": r["head"], "license": "CC BY 4.0", "text": r["text"]})
    return docs

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("terms", nargs="+"); ap.add_argument("--n", type=int, default=15)
    ap.add_argument("--width", type=int, default=100); ap.add_argument("--title", default=None); ap.add_argument("--src", default=None)
    a = ap.parse_args()
    docs = load(); print(len(docs), "docs")
    shown = 0
    for d in docs:
        if a.src and d["src"] != a.src: continue
        if a.title and not re.search(a.title, d["title"]): continue
        t = norm(d["text"])
        if all(norm(x) in t for x in a.terms):
            i = t.find(norm(a.terms[0]))
            print(f"[{d['cite']}] {d['title'][:50]} ({d['license']})\n   …{t[max(0,i-a.width):i+a.width]}…")
            shown += 1
            if shown >= a.n: break
