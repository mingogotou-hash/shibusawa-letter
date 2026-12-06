"""evidence_v5.jsonl の本文での言い及び方（body_ref）を短くして evidence_v6.jsonl を作る。

使い方: python scripts/build_evidence_v6.py

v5 の試験で、body_ref（例「大正八年に銀行通信録へ載った話で」）が説明くさく、本人が掲載誌を
解説しているように読まれた。また『論語と算盤』の項のうち初出が『青淵百話』（縮刷 1913.07）の
ものを「大正二年の談話で」と誤って表示していた（縮刷版の年が漏れた。『青淵百話』は明治四十五年刊）。
v6 では
  - 雑誌・新聞・会報の名を本文で言わない。言い及ぶのは年（と、分かる場合は場面・宛名）だけ
  - 初出が『青淵百話』の項は『青淵百話』とする（本人の著書なので名を挙げてよい）
  - 場面のずれやすい証拠に note を足す（E12/E13 は祝宴の演説での冗談まじりの話、V8c は1914年の中国視察）
"""
import json, re

FIX_REF = {
    # 場面が分かっていて、年だけでは誤解されるもの
    "E12": "大正十二年の暮れ、銀行家の集まりで", "E13": "大正十二年の暮れ、銀行家の集まりで",
    "E9": "大正十年、綿業の人々に話したときに", "E10": "明治三十五年、欧米から帰って",
    "V8c": "大正三年、支那から帰って", "V7a": "大正五年、日印協会の席で",
    "J11c": "大正四年、昔夢会の席で", "J5c": "明治四十一年、郷里の学生の会で",
    "J6c": "明治四十三年、伊藤公を偲んで", "V12a": "明治四十年、竜門社の会で",
    "J8d": "大正五年、郷里の喜寿碑の除幕式で", "V5d": "明治四十年、竜門社の会で", "J10e": "明治三十九年、竜門社の会で",
    "V9c": "昭和四年の訓話で", "R5b": "国際聯盟協会の書類に書き付けて",
}
# 掲載の年でなく、話した年（cite の中の演説の日付、綱文）に直す。v6 の採点役の指摘による
FIX_WHEN = {"J8d": "大正五年", "V5d": "明治四十年", "V12a": "明治四十年", "J10e": "明治三十九年",
            "E12": "大正十二年", "E13": "大正十二年"}
NOTE_ADD = {
    "E12": "【v6】祝宴の演説で笑いを交えて言った話。相手は銀行家、話は会社の社債の金利。個人向けの貸金の物差しに使わない。",
    "E13": "【v6】同じ演説で、以前に肥料会社の人に言ったと披露した言葉（笑声が入っている）。社債の金利の話。",
    "V8c": "【v6】1914年の中国視察の談話。1909年の渡米の場面の語として使わない。",
}


def short_ref(e):
    if not e["own"]:
        return None
    if e["id"] in FIX_REF:
        return FIX_REF[e["id"]]
    c, ref, when = e["cite"], e["body_ref"], e["when"]
    if e["source_id"].startswith("rongo:"):
        if "初出（財団の比定）：青淵百話" in c:
            return "『青淵百話』で"
        return f"{when}の談話で" if when else "かつての談話で"
    if "青淵百話" in ref:
        return "『青淵百話』で"
    if "論語講義" in ref:
        return "論語の講義で"
    if "雨夜譚" in ref:
        return "『雨夜譚』で"
    if "君に宛てた手紙で" in ref:
        return ref.replace("に宛てた手紙で", "への手紙で")
    if ref in ("晩年の昔語りで", "孫に昔語りをしたときに"):
        return ref
    if "回顧談" in ref:
        return "王子製紙の昔話をしたときに"
    # 雑誌・新聞・会報の名は落とし、年だけにする
    return f"{when}に" if when else "かつて"


def main():
    out = []
    for l in open("canon/evidence_v5.jsonl", encoding="utf-8"):
        e = json.loads(l)
        e["body_ref"] = short_ref(e)
        e["when"] = FIX_WHEN.get(e["id"], e["when"])
        if e["id"] in NOTE_ADD:
            e["note"] = (e.get("note") or "") + NOTE_ADD[e["id"]]
        if e["source_id"].startswith("rongo:") and "初出（財団の比定）：青淵百話" in e["cite"]:
            e["when"] = "明治四十五年"
        out.append(e)
    with open("canon/evidence_v6.jsonl", "w", encoding="utf-8") as f:
        for e in out:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    from collections import Counter
    for k, v in Counter(e["body_ref"] for e in out).most_common():
        print(v, k)


if __name__ == "__main__":
    main()
