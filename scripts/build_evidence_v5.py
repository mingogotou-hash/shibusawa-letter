"""evidence_v4.jsonl に「手紙の本文での言い及び方」（body_ref）を足して evidence_v5.jsonl を作る。

使い方: python scripts/build_evidence_v5.py

v4 の試験で、手紙の本文に（『渋沢栄一伝記資料』所収の銀行通信録）のような出典注が入った。
伝記資料は没後の刊行であり、論文式の括弧注は手紙の語り口でもない。v5 では各証拠に
  - own:      本人の語か（speaker が「渋沢本人」で始まる）
  - when:     本人がそれを語った・書いた年（和暦の漢数字。分からなければ null）
  - body_ref: 本文でその言葉に触れるときの言い方（例「大正八年に銀行通信録へ寄せた一文で」）
を付ける。出典一覧（手紙の末尾）には従来どおり cite を書く。
"""
import json, re, sys

DIG = "〇一二三四五六七八九"


def kan(n):
    """1〜99 を漢数字に（29 -> 二十九、10 -> 十、1 -> 元）。"""
    if n == 1:
        return "元"
    t, o = divmod(n, 10)
    return ("" if t == 0 else ("" if t == 1 else DIG[t]) + "十") + ("" if o == 0 else DIG[o])


def era_of(text):
    """cite の中の最初の和暦（明治二九年 / 大正一〇年 / 昭和二年 など）を「明治二十九年」の形で返す。"""
    m = re.search(r"(明治|大正|昭和)([〇一二三四五六七八九十]{1,3})年", text)
    if not m:
        return None
    s = m.group(2)
    if "十" in s:
        a, _, b = s.partition("十")
        n = (DIG.index(a) if a else 1) * 10 + (DIG.index(b) if b else 0)
    else:
        n = int("".join(str(DIG.index(c)) for c in s))
    return f"{m.group(1)}{kan(n)}年"


def western_to_era(y):
    y = int(y)
    for name, start in (("昭和", 1926), ("大正", 1912), ("明治", 1868)):
        if y >= start:
            return f"{name}{kan(y - start + 1)}年"


def describe(e):
    c, sid = e["cite"], e["source_id"]
    own = e["speaker"].startswith("渋沢本人")
    if sid.startswith("rongo:"):
        when = western_to_era(e["source_date"][:4]) if e.get("source_date") else None
        where = "談話"  # 『論語と算盤』は本人の談話を集めた本（大正五年刊）
        return own, when, (f"{when}の談話で" if when else "かつての談話で")
    if "青淵百話" in c and "伝記資料" not in c:
        return own, "明治四十五年", "拙著『青淵百話』で"
    if "論語講義" in c:
        return own, "大正十四年", "『論語講義』で"
    seg = c.split("・", 1)[1].rsplit("・", 1)[0] if c.startswith("『渋沢栄一伝記資料』") else c
    when = era_of(seg)
    seg = seg.replace("〔参考〕", "")
    if re.search(r"書翰", seg):
        m = re.search(r"書翰\s*([^\s（]+?)宛", seg.replace("　", " "))
        to = m.group(1).split("・")[0] if m else None
        ref = (f"{when}、{to}君に宛てた手紙で" if when and to else f"{to}君に宛てた手紙で" if to else "ある人に宛てた手紙で")
        return own, when, ref
    if seg.startswith("雨夜譚会"):
        return own, "昭和二年", "晩年の昔語りで"
    if seg.startswith("雨夜譚"):
        return own, "明治二十年", "若い頃のことを語った『雨夜譚』で"
    if seg.startswith("市河晴子筆記"):
        return own, None, "孫に昔語りをしたときに"
    if "回顧談" in seg:
        return own, None, "王子製紙の回顧談で"
    if seg.startswith("竜門雑誌"):
        return own, when, (f"{when}に竜門社の雑誌に載った話で" if when else "竜門社の雑誌に載った話で")
    if seg.startswith("銀行通信録"):
        return own, when, (f"{when}に銀行通信録へ載った話で" if when else "銀行通信録へ載った話で")
    medium = re.split(r"[\s　]", seg, maxsplit=1)[0]
    return own, when, (f"{when}の『{medium}』で" if when else f"『{medium}』で")


# 自動の言い方が不自然なもの、出来事の日付と掲載の日付がずれるものは手で直す
OVERRIDE = {
    "E12": "大正十二年の暮れ、東京銀行倶楽部の晩餐会で", "E13": "大正十二年の暮れ、東京銀行倶楽部の晩餐会で",
    "E9": "大正十年、綿業研究会の講演で", "E14": "明治四十一年、時事新報に語った談話で",
    "E4": "明治三十五年、東京経済雑誌に語った談話で", "E10": "明治三十五年、欧米から帰って銀行家に話したことで",
    "V9c": "昭和四年の訓話で", "R5b": "国際聯盟協会の書類への書き付けで", "J11c": "大正四年、昔夢会の席で",
    "J5c": "明治四十一年、埼玉学生誘掖会の演説で", "V7a": "大正五年、日印協会の総会で",
    "V4e": "大正二年に『戦友』へ寄せた一文で", "J6c": "明治四十三年、伊藤公を偲ぶ演説で",
    "V12a": "明治四十年の竜門社の総会で", "J4d": "大正七年に『向上』へ寄せた一文で", "J4e": "大正七年に『向上』へ寄せた一文で",
    "J1b": "大正八年に『斯文』へ寄せた一文で", "V5c": "大正八年に『斯文』へ寄せた一文で",
    "V2c": "明治四十一年の『開国五十年史』で", "R5a": "明治四十一年の『開国五十年史』で",
}


def main():
    ev = [json.loads(l) for l in open("canon/evidence_v4.jsonl", encoding="utf-8")]
    out = []
    for e in ev:
        own, when, ref = describe(e)
        ref = OVERRIDE.get(e["id"], ref)
        e = dict(e, own=own, when=when, body_ref=ref if own else None)
        out.append(e)
    with open("canon/evidence_v5.jsonl", "w", encoding="utf-8") as f:
        for e in out:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    for e in out:
        print(e["id"], "|", e["own"], "|", e["when"], "|", e["body_ref"])


if __name__ == "__main__":
    main()
