"""v9 の手本（本人の書翰・談話の全文）を伝記資料コーパスから書き出す。
加工は「 - 第N巻 p.M -ページ画像 」の頁区切りの除去だけ。本文の字句は変えない。"""
import gzip, json, re, glob

PICK = [
    ("ex1_letter_hirosawa_1890.md", "DK150076k-0008", 15,
     "書翰（代筆。末尾の「（自筆）」以下は本人の手）。開墾の予算書を、何年でどこまで開くかという目論見が立つまで送金しないと突き返す手紙。",
     "宛先の出した数字を自分で仕訳し直し、何が分からないかを具体に挙げ、見込みが立つまで金を出さないという処置を示している。"),
    ("ex2_talk_dotoku_keizai_1918.md", "DK410008k-0002", 41,
     "講演筆記（斯文会、大正七年十二月一日）。本人の口述を筆記したもの。",
     "道徳経済合一を、自分の転身と銀行経営から理屈立てて説き、論語の章句（民無信不立）を講じて時事（欧州大戦）に当てている。謙遜は冒頭に一度だけ。"),
    ("ex3_talk_shihon_rodo_1919.md", "DK310102k-0022", 31,
     "談話（『商店雑誌』大正八年七月号に載った談話を竜門雑誌が転載）。記者の筆が入っている可能性がある。",
     "新しい社会問題について、学者・政治家・資本家・労働者の言い分を並べて量り、自分の限界を認めたうえで、組合を認めよという自分の判断を出している。"),
]

def find(sid, vol):
    for l in gzip.open(f"data/denki/vol{vol:02d}.jsonl.gz", "rt"):
        d = json.loads(l)
        if d.get("id") == sid:
            return d
    raise SystemExit(f"not found {sid}")

for fn, sid, vol, kind, why in PICK:
    d = find(sid, vol)
    assert d.get("license") == "PDM 1.0", sid
    body = re.sub(r"\s*- 第\d+巻 p\.\d+ -ページ画像\s*", "", d["text"])
    head = (f"# 手本: {d['title']}\n\n"
            f"- 出典: 『渋沢栄一伝記資料』第{vol}巻 {sid}（渋沢栄一記念財団 デジタル版）・ライセンス {d['license']}\n"
            f"- 種類: {kind}\n- この手本で見るところ: {why}\n"
            f"- 加工: 頁区切りの表示（第N巻 p.M）とその前後の改行を除いた。字句はコーパスのまま。\n\n---\n\n")
    open(f"canon/exemplars_v9/{fn}", "w", encoding="utf-8").write(head + body.strip() + "\n")
    print(fn, len(body))
