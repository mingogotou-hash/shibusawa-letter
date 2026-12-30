"""書いた手紙1通を、これまでの試作の「使い回し」と照らし、書き直しの指示を出す。

使い方:
  v7: python scripts/stock_check.py <手紙.md>
  v8: python scripts/stock_check.py <手紙.md> --stock canon/stock_v8.json --marks canon/episode_marks_v8.json \
        --to "<社名 所在地>" --industry "<業種>"
  --json を付けると JSON で出す。終了コード: 書き直しが要らなければ 0、要れば 1。

1通だけを見ても使い回しは分からないので、過去の手紙で宛先をまたいで繰り返し出たもの（stock_vN.json）を物差しにする。
v8 では、経験談（台帳の EP）ごとの目印の語と当たりの宛先（episode_marks_v8.json）も使い、
  - 当たりでない宛先に経験談を持ち込んだら（縁のこじつけ）指摘する
  - 社名・所在地・業種で当たる話があるのに、どれも使っていなければ指摘する
  - その宛先で当たりの経験談に結びついた引用は、使い回しの引用として数えない
"""
import argparse, json, re, sys


def split(path):
    t = open(path, encoding="utf-8").read()
    lines = t.split("\n")
    last = max((i for i, l in enumerate(lines) if l.strip() == "渋沢栄一"), default=len(lines))
    return "\n".join(lines[:last]), "\n".join(lines[last:])


def hit_any(words, text):
    return any(w and w in text for w in words)


EX_NOUNS = ["三本木", "広沢", "宮喜八", "開墾", "斯文会", "服部", "独逸", "民無信不立", "商店雑誌", "労働組合", "中間性"]


def exemplar_hits(body, exdir, n=8):
    """手本（canon/exemplars_v9）の字句や中身を写していないかを見る。"""
    import glob
    flat = re.sub(r"\s", "", body)
    hits = []
    grams = set()
    for f in glob.glob(f"{exdir}/*.md"):
        t = open(f, encoding="utf-8").read().split("---", 1)[-1]
        t = re.sub(r"\s", "", t)
        grams |= {t[i:i + n] for i in range(len(t) - n + 1)}
    copied = sorted({flat[i:i + n] for i in range(len(flat) - n + 1)} & grams)
    copied = [c for c in copied if len(re.findall(r"[\u4e00-\u9fff]", c)) >= 3]
    if copied:
        hits.append({"kind": "手本の字句を写した", "what": "、".join(copied[:5]),
                     "fix": "手本は語り口と論の運びを見るためのもので、字句を写さない。自分の言葉で書き直す。"})
    nouns = [w for w in EX_NOUNS if w in flat]
    if nouns:
        hits.append({"kind": "手本の中身を持ち込んだ", "what": "、".join(nouns),
                     "fix": "手本の出来事や話題（三本木の開墾、斯文会の講演、労働組合の談話）を手紙の材料にしない。宛先に当たる台帳の話で書く。宛先が本当にその話を要するときだけ残す。"})
    return hits


def check(path, stock, marks=None, to="", industry="", exdir=None):
    body, tail = split(path)
    ids = set(re.findall(r"(?<![A-Za-z0-9])((?:[VJBRSLE]\d+[a-z]?))(?![A-Za-z0-9])", tail))
    quotes_in_body = re.findall(r"「([^」]{6,})」", body)
    flat = re.sub(r"\s", "", body)
    hits = []
    home_quotes, used, home = set(), {}, {}
    if marks:
        for ep, m in marks.items():
            if ep.startswith("_"):
                continue
            by_place, by_ind = hit_any(m["place"], to), hit_any(m["industry"], industry + " " + to)
            home[ep] = "place" if by_place else ("industry" if by_ind else None)
            n = sum(flat.count(w) for w in m["marks"])
            if n:
                used[ep] = n
            if home[ep]:
                home_quotes |= set(m.get("quotes", []))
        for ep, n in used.items():
            if not home[ep]:
                hits.append({"kind": "宛先の外の経験談", "what": f"{ep} {marks[ep]['name']}",
                             "fix": "この話は、この宛先の社名・所在地・業種のどれにも当たらない。縁を作らず、宛先の業に一番近い台帳の話に替える（episodes の接点表と「向いている宛先」を見直す）。"})
            elif home[ep] == "place" and not hit_any(marks[ep]["industry"], industry + " " + to) and n >= 3:
                hits.append({"kind": "所在地だけの縁を広げすぎ", "what": f"{ep} {marks[ep]['name']}",
                             "fix": "所在地が同じというだけの縁で、話の中心にしている。一言触れるにとどめ、論は宛先の業に近い話で進める。"})
        paras = [x for x in body.split("\n") if x.strip()]
        if len(paras) > 3:
            head = re.sub(r"\s", "", paras[1])  # paras[0] は宛名。最初の段落だけで触れた縁を見る
            rest = re.sub(r"\s", "", "".join(paras[2:]))
            for ep, m in marks.items():
                if ep.startswith("_"):
                    continue
                if hit_any(m["marks"], head) and not hit_any(m["marks"], rest):
                    hits.append({"kind": "書き出しの縁が本題に効いていない", "what": f"{ep} {m['name']}",
                                 "fix": "書き出しで触れた縁の話が、本文の論にも処置にも出てこない（v10 の採点で、札幌・新潟・大阪の縁が付け足しと読まれた）。その話を本文の論に使うか、書き出しから外して宛先の業の話から入る。"})
        for kind in ("place", "industry"):
            req = [ep for ep, m in marks.items() if not ep.startswith("_") and m.get("required_if") == kind and home.get(ep) == kind]
            if req and not any(ep in used for ep in req):
                hits.append({"kind": "当たりの接点を使っていない", "what": "、".join(f"{ep} {marks[ep]['name']}" for ep in req),
                             "fix": "この宛先には台帳の接点表で当たる話がある。少なくとも1つを本文に入れる（史実は台帳どおりに）。"})
    for i in sorted(ids & set(stock["quotes"]) - home_quotes):
        hits.append({"kind": "使い回しの引用", "what": i,
                     "fix": f"{i} はこれまでの試作で10通に{stock['quotes'][i]}通の割で出た。宛先の事情がこの語を必要としているのでなければ、宛先の業や土地に結びつく別の引用に替えるか、引用をやめて自分の経験で語る。"})
    if len(quotes_in_body) > stock["max_quotes"]:
        hits.append({"kind": "引用が多い", "what": f"{len(quotes_in_body)}か所",
                     "fix": f"引用は{stock['max_quotes']}つまで。宛先に一番効くものを残し、他は地の文にするか削る。"})
    for ph in stock["phrases"]:
        if re.sub(r"\s", "", ph) in flat:
            hits.append({"kind": "使い回しの言い回し", "what": ph, "fix": "これまでの手紙に何度も出た言い回し。同じ中身を、この宛先の事情に引き付けた別の言葉で書く。"})
    for name, rx in stock["patterns"].items():
        found = re.findall(rx, body)
        found = [f if isinstance(f, str) else "".join(f) for f in found]
        if name == "重役会への定期報告":
            if len(found) > stock["max_report_pattern"]:
                hits.append({"kind": name, "what": f"{len(found)}か所",
                             "fix": "処置が「定期に重役会へ報告」の型に寄っている。2つまでにし、他は業の現場の単位（店・車種・一件の貸付・仕込み・職員一人の受け持ちなど）での取り決めに書き直す。"})
        elif name == "自分の言葉を年つきで引く":
            if len(found) > stock.get("max_dated_self_quote", 1):
                hits.append({"kind": name, "what": f"{len(found)}か所",
                             "fix": "「何年の何々で私は『…』と申しました」の形が重なっている。年と場面を添えるのは1か所だけにし、他は年を言わずに語るか、引用をやめて地の文にする。"})
        elif name.startswith("断り書き"):
            if found:
                hits.append({"kind": name, "what": "、".join(found)[:80],
                             "fix": "宛先の内情を知らないと断る文を消す。知らない事柄は「承るところでは」で受けるか、書かない（persona 手順0の ex3）。"})
        elif name.startswith("結びの望み型"):
            paras = [x for x in body.split("\n") if x.strip()]
            last2 = "".join(paras[-2:]) if len(paras) > 2 else ""
            fin = re.findall(rx, last2)
            if fin:
                hits.append({"kind": name, "what": "、".join(fin)[:80],
                             "fix": "結びが「〜であってほしい／願っております」と宛先の理想の姿を描く型になっている（v10 で大半の手紙がこの形）。望みを述べずに、入力の結びの型の番号どおりに締める（最初の一歩を頼む、経験談の結末、持論とその限り、筆を執った次第など）。"})
        elif name.startswith("道理と利益の言い直し"):
            if found:
                hits.append({"kind": name, "what": "、".join(found)[:100],
                             "fix": "道理と利益（経済）が一つだ、離れぬ、と結論を言い直す一文。v11 で7通に出た定型。この文を削り、その前の経験談で本人が何を選び何を捨てたか、その理由の側を厚くする（persona 禁則23）。"})
        elif name.startswith("論語と算盤の地の文"):
            if found:
                hits.append({"kind": name, "what": "、".join(found)[:80],
                             "fix": "章句だけを「 」に入れる。「…といふ句がある」まで括弧に入れない。"})
        elif found:
            hits.append({"kind": name, "what": "、".join(sorted(set(found)))[:60],
                         "fix": "現代の制度や企業倫理の語で処置を書いている。本人の言葉（道理、信用、合本、公益、帳面、約定など）と、本人の時代にもあった手立てで書き直す。" if name.startswith("現代") else "persona の禁則にある型。書き直す。"})
    if exdir:
        hits += exemplar_hits(body, exdir)
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--stock", default="canon/stock_v7.json")
    ap.add_argument("--marks")
    ap.add_argument("--to", default="")
    ap.add_argument("--industry", default="")
    ap.add_argument("--exemplars", help="手本のディレクトリ（v9 以降）")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    stock = json.load(open(a.stock, encoding="utf-8"))
    marks = json.load(open(a.marks, encoding="utf-8")) if a.marks else None
    hits = check(a.path, stock, marks, a.to, a.industry, a.exemplars)
    if a.json:
        print(json.dumps({"file": a.path, "rewrite": bool(hits), "hits": hits}, ensure_ascii=False, indent=1))
    else:
        if not hits:
            print("書き直し不要")
        for h in hits:
            print(f"[{h['kind']}] {h['what']}\n  → {h['fix']}")
    sys.exit(1 if hits else 0)


if __name__ == "__main__":
    main()
