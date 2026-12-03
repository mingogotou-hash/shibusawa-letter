"""persona_v2 と evidence_v2 の整合を機械で確認する。

1. persona_v2.md の［ ］内の id がすべて evidence_v2.jsonl にある
2. evidence_v2 の id が重複しない
3. source_id が rongo: の証拠は、data/rongo/rongo.jsonl の該当項に quote が一字一句含まれる
4. rongo: 証拠がすべて persona_v2 から参照されている
"""
import json, re, sys

ev = [json.loads(l) for l in open("canon/evidence_v2.jsonl", encoding="utf-8")]
ids = [e["id"] for e in ev]
rongo = {json.loads(l)["id"]: json.loads(l) for l in open("data/rongo/rongo.jsonl", encoding="utf-8")}
persona = open("canon/persona_v2.md", encoding="utf-8").read()
refs = set()
for br in re.findall(r"［([^］]+)］", persona):
    for tok in re.split(r"[,、\s]+", br):
        if re.fullmatch(r"[A-Z]+\d*[a-z]?", tok):
            refs.add(tok)
ng = 0
dup = {i for i in ids if ids.count(i) > 1}
if dup:
    print("DUPLICATE", dup); ng += 1
missing = sorted(refs - set(ids))
if missing:
    print("persona refs missing in evidence:", missing); ng += 1
rv = [e for e in ev if e["source_id"].startswith("rongo:")]
for e in rv:
    cid = e["source_id"][6:]
    if e["quote"] not in rongo[cid]["text"] or e["quote_display"] != e["quote"]:
        print("QUOTE NG", e["id"]); ng += 1
unused = [e["id"] for e in rv if e["id"] not in refs]
if unused:
    print("rongo evidence not referenced:", unused); ng += 1
print(f"refs={len(refs)} evidence={len(ev)} rongo_evidence={len(rv)} errors={ng}")
sys.exit(1 if ng else 0)
