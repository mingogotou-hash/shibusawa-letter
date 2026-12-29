"""書いた手紙1通を、これまでの試作の「使い回し」（canon/stock_v7.json）と照らし、書き直しの指示を出す。

使い方: python scripts/stock_check.py <手紙.md> [--json]
終了コード: 書き直しが要らなければ 0、要れば 1。

手紙を書くAIは、書き終えたらこれを走らせ、指示に従って書き直す（persona_v7「書く前の手順」5）。
1通だけを見ても使い回しは分からないので、過去の手紙で宛先をまたいで繰り返し出たものを物差しにする。
"""
import json, re, sys

STOCK = json.load(open("canon/stock_v7.json", encoding="utf-8"))


def split(path):
    t = open(path, encoding="utf-8").read()
    lines = t.split("\n")
    last = max((i for i, l in enumerate(lines) if l.strip() == "渋沢栄一"), default=len(lines))
    return "\n".join(lines[:last]), "\n".join(lines[last:])


def check(path):
    body, tail = split(path)
    ids = set(re.findall(r"(?<![A-Za-z0-9])((?:[VJBRSLE]\d+[a-z]?))(?![A-Za-z0-9])", tail))
    quotes_in_body = re.findall(r"「([^」]{6,})」", body)
    flat = re.sub(r"\s", "", body)
    hits = []
    for i in sorted(ids & set(STOCK["quotes"])):
        hits.append({"kind": "使い回しの引用", "what": i,
                     "fix": f"{i} はこれまでの試作で10通に{STOCK['quotes'][i]}通の割で出た。宛先の事情がこの語を必要としているのでなければ、宛先の業や土地に結びつく別の引用に替えるか、引用をやめて自分の経験で語る。"})
    if len(quotes_in_body) > STOCK["max_quotes"]:
        hits.append({"kind": "引用が多い", "what": f"{len(quotes_in_body)}か所",
                     "fix": f"引用は{STOCK['max_quotes']}つまで。宛先に一番効くものを残し、他は地の文にするか削る。"})
    for ph in STOCK["phrases"]:
        if re.sub(r"\s", "", ph) in flat:
            hits.append({"kind": "使い回しの言い回し", "what": ph, "fix": "これまでの手紙に何度も出た言い回し。同じ中身を、この宛先の事情に引き付けた別の言葉で書く。"})
    for name, rx in STOCK["patterns"].items():
        found = re.findall(rx, body)
        found = [f if isinstance(f, str) else "".join(f) for f in found]
        if name == "重役会への定期報告":
            if len(found) > STOCK["max_report_pattern"]:
                hits.append({"kind": name, "what": f"{len(found)}か所",
                             "fix": "処置が「定期に重役会へ報告」の型に寄っている。2つまでにし、他は業の現場の単位（店・車種・一件の貸付・仕込み・職員一人の受け持ちなど）での取り決めに書き直す。"})
        elif found:
            hits.append({"kind": name, "what": "、".join(sorted(set(found)))[:60], "fix": "persona の禁則にある型。書き直す。"})
    return hits


def main():
    path = sys.argv[1]
    hits = check(path)
    if "--json" in sys.argv:
        print(json.dumps({"file": path, "rewrite": bool(hits), "hits": hits}, ensure_ascii=False, indent=1))
    else:
        if not hits:
            print("書き直し不要")
        for h in hits:
            print(f"[{h['kind']}] {h['what']}\n  → {h['fix']}")
    sys.exit(1 if hits else 0)


if __name__ == "__main__":
    main()
