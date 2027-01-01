"""合格した手紙（trials/v13/letters_e）の典拠欄と trials/live/library.json から、サイトで使う話と見通しの部品 site/src/library.json を作る。"""
import json, pathlib, re
R = pathlib.Path(__file__).resolve().parents[1]
L = json.loads((R/"trials/live/library.json").read_text())
def secs(n):
    t = (R/f"trials/v13/letters_e/{n}.md").read_text().split("\n---", 1)[1]
    out, cur = {}, None
    for line in t.splitlines():
        s = line.strip()
        m = re.match(r"^(もとにした原文|今の言葉での大意|出来事の典拠|今後の見通し(?:と法)?の典拠)(.*)$", s)
        if m:
            cur = m.group(1).replace("と法", ""); out[cur] = [m.group(2)] if cur == "今の言葉での大意" else []
            if cur == "もとにした原文" and m.group(2): out[cur] = [m.group(2).strip("（）")]
        elif cur and s: out[cur].append(s.removeprefix("- "))
    return out
FIX = {  # 時がたつと誤りになる言い方を、年の入った言い方に替える
 "O03": ("国は昨年の暮れから、", "国は2025年の暮れから、"),
 "O07": ("この五年で二割以上減りました", "2025年までの五年で二割以上減りました"),
 "O09": ("この一年で、日本銀行は", "2026年の一年で、日本銀行は"),
}
EXTRA = {"O11": ["国土交通省「建設業を取り巻く状況等について」：就業者685万人（平成9年）→478万人（令和7年）、55歳以上36.6% https://www.mlit.go.jp/tochi_fudousan_kensetsugyo/const/content/002047681.pdf"],
 "O12": ["経済産業省 産業人材課「2040年の就業構造推計（改訂版）と人材需給ミスマッチを踏まえた取組について」（2026年6月）：不足 約340万人、余剰 約440万人（推計） https://www.mhlw.go.jp/content/12602000/001715120.pdf"],
 "O13": ["厚生労働省「令和8年度地域別最低賃金」（2026年9月3日公表）：全国加重平均 1,121円→1,177円 https://www.mhlw.go.jp/stf/newpage_75950.html"]}
eps, outs = {}, {}
for k, v in L["episodes"].items():
    s = secs(v["source_letter"])
    assert s.get("出来事の典拠"), k
    eps[k] = {"label": v["label"], "text": v["text"], "original": s.get("もとにした原文", []), "gist": " ".join(s.get("今の言葉での大意", [])).lstrip(":： "), "sources": s["出来事の典拠"]}
for k, v in L["outlooks"].items():
    t = v["text"]
    if k in FIX: assert FIX[k][0] in t, (k, t); t = t.replace(*FIX[k])
    src = EXTRA.get(k) or secs(v["source"])["今後の見通しの典拠"]
    if k == "O09": src = [x for x in src if "日本銀行" in x]
    if k == "O03": src = [x.replace("メルカリは指定事業者ではない", "") .replace("。）", "）") for x in src]
    assert src, k
    outs[k] = {"for": v["for"], "text": t, "sources": src}
(R/"site/src/library.json").write_text(json.dumps({"episodes": eps, "outlooks": outs}, ensure_ascii=False, indent=1))
for k, v in outs.items(): print(k, v["text"][:40], "|", v["sources"])
for k, v in eps.items(): print(k, len(v["original"]), v["gist"][:30], len(v["sources"]))

# 書き手への指示。元は trials/live/prompt_common.md（手本つき）
(R/"site/src/writer_prompt.json").write_text(json.dumps((R/"trials/live/prompt_common.md").read_text(), ensure_ascii=False))
