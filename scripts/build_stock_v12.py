"""これまでの試作の手紙から「使い回し」の一覧を作る（canon/stock_v12.json）。

使い方: python scripts/build_stock_v12.py

v3〜v6 の試作で、persona の版を上げるたびに新しい決まり文句が生まれた（v3「若い頃に」、v5「次に申したいのは」、
v6 J10b「會社の財產は他人の物」）。人が気づいてから persona を直すのでは後手になる。そこで、過去の手紙
（trials/v4〜v11 の letters、各10社）を機械で数え、宛先をまたいで繰り返し出たものを一覧にする。
  - quotes:   出典一覧に挙がった evidence id のうち、10通中 QUOTE_MIN 通以上で使われたもの
  - phrases:  本文の12字の連なりのうち、別々の宛先の手紙 PHRASE_MIN 通以上に出たもの（引用の中は除く）
  - episodes: 経験談の目印の語（台帳の EP）のうち、その話が接点表で当たらない宛先にまで出たもの
一覧は scripts/stock_check.py が使う。新しい試作をしたら、このスクリプトに足して作り直す。
"""
import collections, json, re

TRIALS = ["v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11"]
QUOTE_MIN = 3
QUOTE_TOTAL_MIN = 4  # 全試作を通した通数（40通なら1割）
PHRASE_MIN = 3
N = 12

# 経験談の目印（本文にこの語があればその話を使ったとみなす）と、その話が「当たり」になる宛先の番号
EPISODE_MARK = {
    "EP13 大阪紡績": ("大阪紡績", {"01", "09"}),
    "EP05 王子の工場の立地": ("パルプ", {"02"}),
    "EP18 株式取引所": ("取引所", {"03"}),
    "EP09 三重紡績": ("三重紡績", {"01", "05", "08"}),
    "EP01 藍玉の掛売り": ("藍玉", {"07", "09"}),
    "EP08 養育院": ("養育院", {"10"}),
    "EP06 七十七銀行": ("七十七", {"04"}),
}


def body(path):
    lines = open(path, encoding="utf-8").read().split("\n")
    last = max(i for i, l in enumerate(lines) if l.strip() == "渋沢栄一")
    return "\n".join(lines[:last])


def tail_ids(path):
    t = open(path, encoding="utf-8").read()
    tail = t[t.rfind("\n---"):]
    return set(re.findall(r"(?<![A-Za-z0-9])((?:[VJBRSLE]\d+[a-z]?))(?![A-Za-z0-9])", tail))


def main():
    letters = {(v, f"{i:02d}"): f"trials/{v}/letters/{i:02d}.md" for v in TRIALS for i in range(1, 11)}
    q = collections.Counter()
    qv = {v: collections.Counter() for v in TRIALS}
    grams = collections.defaultdict(set)
    ep = collections.defaultdict(set)
    for (v, no), p in letters.items():
        for i in tail_ids(p):
            q[i] += 1
            qv[v][i] += 1
        b = body(p)
        plain = re.sub(r"「[^」]*」|『[^』]*』", "", b)
        for para in plain.split("\n"):
            para = re.sub(r"\s", "", para)
            for k in range(len(para) - N + 1):
                grams[para[k:k + N]].add(no)
        for name, (mark, home) in EPISODE_MARK.items():
            if mark in b and no not in home:
                ep[name].add(f"{v}/{no}")
    quotes = {i: round(c / len(TRIALS), 1) for i, c in q.items() if max(qv[v][i] for v in TRIALS) >= QUOTE_MIN or c >= QUOTE_TOTAL_MIN}
    # 重なった連なりは、つながる限りつないで1本にする
    common = {g for g, s in grams.items() if len(s) >= PHRASE_MIN}
    by_prefix = {g[:N - 1]: g for g in common}
    starts = [g for g in common if not any(h[1:] == g[:N - 1] for h in common)]
    phrases = []
    for g in starts:
        cur, seen = g, {g}
        while cur[-(N - 1):] in by_prefix and by_prefix[cur[-(N - 1):]] not in seen:
            nxt = by_prefix[cur[-(N - 1):]]; seen.add(nxt); cur += nxt[-1]
        phrases.append(cur)
    out = {
        "_note": "trials の手紙で宛先をまたいで繰り返し出たもの。scripts/build_stock_v12.py で作る。数は10通あたりの平均通数。",
        "built_from": TRIALS,
        "quotes": dict(sorted(quotes.items(), key=lambda x: -x[1])),
        # 文法だけの連なり（「ということであります」など）は除く。漢字が3字以上あるものだけ残す
        "phrases": sorted({x.strip("、。") for x in phrases if len(re.findall(r"[一-龥]", re.sub(r"[〇一二三四五六七八九十百年明治大正昭和]", "", x))) >= 3}, key=len, reverse=True),
        "episodes_outside_home": {k: sorted(v) for k, v in ep.items() if len(v) >= 2},
        "patterns": {
            "重役会への定期報告": r"[^。]*(?:重役会|取締役会|役員会|理事会)[^。]*(?:月|季|期|年|ごと|毎|度|席)[^。]*。",
            "決まり文句（v5）": r"次に申したいのは|道徳と経済を一致させ|がよろしい|要するに|故に",
            "掲載誌の説明": r"竜門社の雑誌|竜門雑誌|銀行通信録|に載った|へ寄せた一文",
            "現代の企業倫理の言い換え": r"安全文化|苦情(?:の)?窓口|相談窓口|サプライチェーン|供給網|監査(?!役)|責任ある(?:貸付|調達|経営)|持続可能|社外取締役|自社株|買戻し|内部通報|説明責任|透明性|多様性|働き方",
            "道理と利益の言い直し（v12）": r"[^。]*(?:道理|道徳|義)[^。]{0,12}(?:利益|利|経済|勘定|儲け)[^。]{0,20}(?:一つ|離れぬ|離れない|分けられぬ|別のもの|一致|出会)[^。]*。",
            "結びの望み型（v11）": r"[^。]*(?:であってほしい|であって欲しい|てほしいと|ことを願|を願って|願っており|願ひ|願います|望んでおり|望みます|望んで止|を望む|ことを祈)[^。]*。",
            "断り書き（宛先の内情を知らないと断る）": r"[^。]*(?:存じません|存じませぬ|知りません|知りませぬ|分かりかねます|わかりかねます|心得ておりません|知る者ではありませぬ|知る者ではありません|不案内)[^。]*。",
            "論語と算盤の地の文ごと引く": r"「[^」]*(?:といふ句がある|と云ふ句がある|とある)[^」]*」",
            "自分の言葉を年つきで引く": r"(?:明治|大正|昭和)[^。「]{0,20}(?:談話|講義|演説|手紙|席|会|話|折|頃)[^。「]{0,20}「",
        },
        "max_quotes": 2,
        "max_report_pattern": 2,
        "max_dated_self_quote": 1,
    }
    out["quotes"].setdefault("J12d", 0.3)
    out["quotes"].setdefault("J12a", 0.3)  # J12d と同じ文（版違い）。v11 の清書で2通に出た  # v10 の下書きで3通に出た（清書で2通から外した）
    json.dump(out, open("canon/stock_v12.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("quotes", out["quotes"])
    print("phrases", len(out["phrases"]))
    for p in out["phrases"][:30]:
        print("  ", p)
    print("episodes", out["episodes_outside_home"])


if __name__ == "__main__":
    main()
