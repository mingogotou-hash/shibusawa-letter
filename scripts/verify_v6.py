"""persona_v6・episodes_v6・evidence_v6 の整合を機械で確認する。

1. persona_v6.md と episodes_v6.md の［ ］・表の中の evidence id がすべて evidence_v6.jsonl にある
2. evidence_v6 の id が重複しない
3. rongo: の証拠は data/rongo/rongo.jsonl の該当項に一字一句含まれる
4. v3・v4 で足した伝記資料の証拠（E*, J7g〜J7j）は data/denki の該当記事に一字一句含まれ、PDM か CC BY
5. episodes_v6.md に書いた綱文 id（DK……k）がコーパスにある
"""
import glob, gzip, json, re, sys

ev = [json.loads(l) for l in open("canon/evidence_v6.jsonl", encoding="utf-8")]
ids = [e["id"] for e in ev]
idset = set(ids)
rongo = {json.loads(l)["id"]: json.loads(l) for l in open("data/rongo/rongo.jsonl", encoding="utf-8")}
denki, kobun = {}, set()
for p in sorted(glob.glob("data/denki/vol*.jsonl.gz")):
    for l in gzip.open(p, "rt", encoding="utf-8"):
        r = json.loads(l)
        if "kobun" in r:
            kobun.add(r["kobun_id"])
        elif r.get("text"):
            denki[r["id"]] = r
persona = open("canon/persona_v6.md", encoding="utf-8").read()
episodes = open("canon/episodes_v6.md", encoding="utf-8").read()
tok = re.compile(r"\b([VJBRSLE]\d+[a-z]?)\b")
ng = 0
dup = {i for i in ids if ids.count(i) > 1}
if dup:
    print("DUPLICATE", dup); ng += 1
refs = set()
for br in re.findall(r"［([^］]+)］", persona):
    refs |= set(tok.findall(br))
# episodes: 表の「引用できる原文」列と本文中の id（範囲表記 V4a〜V4c は両端を確認）
for line in episodes.splitlines():
    if line.startswith("|"):
        refs |= set(tok.findall(line))
refs = {r for r in refs if not re.fullmatch(r"[A-Z]\d+", r) or r[0] in "LE"}  # V1 など項目名は除く
missing = sorted(refs - idset)
if missing:
    print("refs missing in evidence:", missing); ng += 1
for e in ev:
    if e["source_id"].startswith("rongo:"):
        if e["quote"] not in rongo[e["source_id"][6:]]["text"]:
            print("QUOTE NG (rongo)", e["id"]); ng += 1
    elif e["id"].startswith("E") or e["id"] in ("J7g", "J7h", "J7i", "J7j"):
        r = denki.get(e["source_id"])
        if not r or e["quote"] not in r["text"] or r["license"] not in ("PDM 1.0", "CC BY 4.0"):
            print("QUOTE NG (denki)", e["id"]); ng += 1
for k in sorted(set(re.findall(r"DK\d{6}k(?!-)", episodes))):
    if k not in kobun:
        print("kobun id not found:", k); ng += 1
for e in ev:
    if "own" not in e or "body_ref" not in e:
        print("NO body_ref field", e["id"]); ng += 1
    elif e["own"] and (not e["body_ref"] or "伝記資料" in e["body_ref"]):
        print("BAD body_ref", e["id"], e["body_ref"]); ng += 1
    elif e["own"] and re.search(r"竜門雑誌|竜門社の雑誌|銀行通信録|雑誌|新聞|『(?!青淵百話|雨夜譚)", e["body_ref"]):
        print("MEDIA in body_ref", e["id"], e["body_ref"]); ng += 1
    if e["source_id"].startswith("rongo:") and "初出（財団の比定）：青淵百話" in e["cite"] and e["body_ref"] != "『青淵百話』で":
        print("SEIEN origin not labelled", e["id"]); ng += 1
eps = re.findall(r"^\| (EP\d+) \|", episodes, re.M)
print(f"refs={len(refs)} evidence={len(ev)} episodes={len(eps)} kobun_refs={len(set(re.findall(r'DK[0-9]{6}k(?!-)', episodes)))} errors={ng}")
sys.exit(1 if ng else 0)
