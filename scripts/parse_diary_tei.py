"""伝記資料 別巻1・2（日記・集会日時通知表）TEI → JSONL。
出典: 渋沢栄一記念財団『渋沢栄一伝記資料』別巻第一・第二 TEI/XML版（CC BY 4.0）
https://github.com/shibusawa-dlab/lab1
"""
import json, re, sys
import xml.etree.ElementTree as ET
from collections import Counter
NS = {"t": "http://www.tei-c.org/ns/1.0"}
T = "{http://www.tei-c.org/ns/1.0}"

def clean(s):
    return re.sub(r"\s+", "", s or "")

def text_of(el):
    return clean("".join(el.itertext()))

def main(src_dir, out_dir):
    entries = []
    for vol in ("DKB01", "DKB02"):
        root = ET.parse(f"{src_dir}/{vol}.xml").getroot()
        for div in root.iter(T + "div"):
            if div.get("type") is None or "{http://www.w3.org/XML/1998/namespace}id" not in div.attrib:
                continue
            if div.find(T + "div") is not None:
                continue  # leaf entries only
            did = div.get("{http://www.w3.org/XML/1998/namespace}id")
            head = div.find(T + "head")
            dates = [d.get("when") for d in div.iter(T + "date") if d.get("when") and d.get("type") != "旧暦"]
            body = "".join(text_of(p) for p in div if p.tag != T + "head")
            ent = lambda tag: sorted({((e.get("corresp") or e.get("ref") or "").lstrip("#") or text_of(e)) for e in div.iter(T + tag)} - {""})
            entries.append({
                "id": did, "vol": vol, "type": div.get("type"),
                "date": dates[0] if dates else None,
                "head": text_of(head) if head is not None else "",
                "text": body,
                "places": ent("placeName"), "orgs": ent("orgName"), "persons": ent("persName"),
                "source": f"デジタル版『渋沢栄一伝記資料』別巻第{1 if vol=='DKB01' else 2} {did}",
                "license": "CC BY 4.0",
            })
    with open(f"{out_dir}/diary.jsonl", "w", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    pc, oc = Counter(), Counter()
    for e in entries:
        pc.update(e["places"]); oc.update(e["orgs"])
    json.dump({"entries": len(entries),
               "date_range": [min(e["date"] for e in entries if e["date"]), max(e["date"] for e in entries if e["date"])],
               "top_places": pc.most_common(150), "top_orgs": oc.most_common(300)},
              open(f"{out_dir}/diary_stats.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(entries), "entries")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
