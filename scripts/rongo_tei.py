"""『論語と算盤』TEI/XML（渋沢栄一記念財団, CC BY 4.0）を項ごとの JSONL に変換する。

入力: data/rongo/rongotosoroban.xml
出力: data/rongo/rongo.jsonl  （1行 = 1項）

各行のフィールド:
  id        "1.2" など TEI の div@n
  part      章（篇）名  例: 処世と信条
  title     項名        例: 士魂商才
  pages     本文の底本頁の範囲 [first, last]
  source    出典記事（財団の比定）: {id, title, journal, issue, date, pages, denki}
  text      読み用テキスト: <choice> は corr を採り、財団が補った <add> を含む
  text_sic  底本どおり: <choice> は sic を採り、<add> を除く
  page_at   text 中の文字オフセット → 頁 の対応 [[offset, page], ...]

加工: 財団のテキスト化仕様（旧字体→新字体、ルビ・傍点・訓点の省略）をそのまま継承する。
本スクリプトは要素の展開と空白の除去のみを行い、文字は変えない。
"""
import json
import sys
import xml.etree.ElementTree as ET

NS = {"t": "http://www.tei-c.org/ns/1.0"}
T = "{http://www.tei-c.org/ns/1.0}"


def flat(el, mode, out, pages, cur):
    """mode='read' or 'sic'. out: list of str; pages: list of [offset,page]."""
    tag = el.tag.replace(T, "")
    if tag == "pb":
        pages.append([sum(map(len, out)), el.get("n")])
        cur[0] = el.get("n")
    elif tag == "fw":
        pass
    elif tag == "add":
        if mode == "read":
            out.append(el.text or "")
            for c in el:
                flat(c, mode, out, pages, cur)
    elif tag == "choice":
        want = "corr" if mode == "read" else "sic"
        for c in el:
            if c.tag == T + want:
                flat(c, mode, out, pages, cur)
    elif tag == "g":
        out.append(el.text or "")
    else:
        if el.text and tag not in ("choice",):
            out.append(el.text)
        for c in el:
            flat(c, mode, out, pages, cur)
            continue
    if el.tail and tag != "TEI":
        out.append(el.tail)


def clean(s):
    return "".join(s.split())


def main(src, dst):
    root = ET.parse(src).getroot()
    bibl = {}
    for b in root.iter(T + "bibl"):
        bid = b.get("{http://www.w3.org/XML/1998/namespace}id")
        if not bid:
            continue
        titles = {t.get("level"): "".join(t.itertext()) for t in b.findall("t:title", NS)}
        issue = b.find("t:biblScope[@unit='issue']", NS)
        pg = b.find("t:biblScope[@unit='page']", NS)
        date = b.find("t:date", NS)
        note = b.find("t:note", NS)
        bibl[bid] = {
            "id": bid,
            "title": titles.get("a"),
            "journal": titles.get("j") or titles.get("m"),
            "issue": issue.text if issue is not None else None,
            "date": date.get("when") if date is not None else None,
            "pages": pg.text if pg is not None else None,
            "denki": (note.text or "").replace("『渋沢栄一伝記資料』の掲載：", "") if note is not None else None,
        }

    rows = []
    cur = [None]
    # walk in document order to track current page
    for el in root.iter():
        if el.tag == T + "pb":
            cur[0] = el.get("n")
        if el.tag == T + "div" and el.get("type") == "chapter":
            part = None
            n = el.get("n")
            start_page = cur[0]
            row = {"id": n, "part": None, "title": None}
            head = el.find("t:head", NS)
            row["title"] = clean("".join(head.itertext())).lstrip("◎") if head is not None else None
            srcs = [s.lstrip("#") for s in (el.get("source") or "").split()]
            row["source"] = [bibl.get(s, {"id": s}) for s in srcs]
            for mode, key in (("read", "text"), ("sic", "text_sic")):
                out, pages = [], []
                c = [start_page]
                for ch in el:
                    if ch.tag == T + "head":
                        if ch.tail:
                            out.append(ch.tail)
                        continue
                    flat(ch, mode, out, pages, c)
                # remove whitespace while remapping page offsets
                raw = "".join(out)
                keep, mapped, j = [], [], 0
                offs = {p[0]: p[1] for p in pages}
                pm = []
                for i, chx in enumerate(raw):
                    if i in offs:
                        pm.append([len(keep), offs[i]])
                    if not chx.isspace():
                        keep.append(chx)
                row[key] = "".join(keep)
                if key == "text":
                    row["page_at"] = [[0, start_page]] + pm
                    row["pages"] = [start_page, (pm[-1][1] if pm else start_page)]
            rows.append(row)
    # attach part titles
    for part in root.iter(T + "div"):
        if part.get("type") == "part":
            h = part.find("t:head", NS)
            pname = clean("".join(h.itertext())) if h is not None else None
            ids = {d.get("n") for d in part.iter(T + "div") if d.get("type") == "chapter"}
            for r in rows:
                if r["id"] in ids:
                    r["part"] = pname
    with open(dst, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(len(rows), "chapters,", sum(len(r["text"]) for r in rows), "chars")


if __name__ == "__main__":
    main(*(sys.argv[1:3] or ["data/rongo/rongotosoroban.xml", "data/rongo/rongo.jsonl"]))
