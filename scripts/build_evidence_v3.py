"""evidence_v2.jsonl に v3 用の証拠を足して evidence_v3.jsonl を作る。

使い方: python scripts/build_evidence_v3.py
  - 追加する引用は、原典（data/rongo/rongo.jsonl または data/denki）に一字一句含まれることを確認し、
    含まれなければ停止する。
  - v2 の J7b は出典の日付を直す（引用は同じ文書の2通目、明治27年11月2日付の書翰にある）。
"""
import glob, gzip, json, string, sys
sys.path.insert(0, "scripts")
from build_evidence_v2 import cite_of, page_of

# (item, 出典, quote, speaker, note)   出典は rongo:<項id> か 伝記資料の記事id
NEW = [
    ("L", "rongo:4.3", "論語の中に『富と貴とはこれ人の欲する所なり、其の道を以てせずして之を得れば処らざるなり、貧と賤とはこれ人の悪む所なり、其の道を以てせずして之を得れば去らざるなり』といふ句がある", "渋沢本人（論語の章句を引く）", "論語 里仁篇。本人はこの句を富を卑しむ意味でなく「道を以て得た富ならよい」と読む（同項）。"),
    ("L", "rongo:5.2", "孔子の言に『之を知る者は之を好む者に如かず、之を好む者は之を楽む者に如かず』とある", "渋沢本人（論語の章句を引く）", "論語 雍也篇。V6g（職掌への熱誠）の直前。"),
    ("L", "rongo:1.5", "論語には己を修め人に交はる日常の教が説いてある", "渋沢本人", "明治六年に官を辞して商売で身を立てると決めたときの回想。"),
    ("L", "rongo:5.4", "我々は飽くまでも己れの欲せざる所は人にも施さずして、東洋流の道徳を進め", "渋沢本人（論語の章句を踏まえる）", "論語 衛霊公篇「己の欲せざる所は人に施す勿れ」。国と国の関係に当てた文脈（1915）。"),
    ("J4", "rongo:10.7", "成功や失敗の如きは、唯丹精した人の身に残る糟粕のやうなものである", "渋沢本人", "成敗を基準にしない。「道理を守れば必ず栄える」と断言しないための歯止め。"),
    ("J4", "rongo:10.7", "世の中には悪運が強くて成功したかの如くに見える人がないでもない、併し人を見るに、単に成功とか又は失敗とかを標準とするのが根本的誤りではあるまいか", "渋沢本人", "悪運で成功する者もあると本人が認めている。J1c/J1d「道理に悖る者は必ず亡ぶ」と組で使い、決定論にしない。"),
    ("J7", "DK100018k-0008", "以来ハ大約二ケ月分使用之綿花を存し候事ニ御確定", "渋沢本人（書翰）", "三重紡績・伊藤伝七宛（明治27年11月2日）。原料在庫の上限を数字で示した実例。続けて、それを超える買置は取締役会の評議と相談役の意見を経よ、とする。"),
    ("J7", "DK100018k-0008", "工業之拡大ニ随ひ、視聴之精密を欠き候処も一分相存し可申と存候", "渋沢本人（書翰）", "同じ書翰。工費（単位は書翰に明記なし）が明治24年前季の1銭7厘7毛から27年前季の2銭8厘5毛余まで上がったことを数字で示したうえで、規模の拡大につれて目が行き届かなくなった、と指摘する。"),
    ("E", "DK010003k-0001", "藍の善悪の分らぬことはない、好シ、一番父上の留守中に買て見せやう", "渋沢本人（雨夜譚）", "1853年ころ（13歳前後）、父の留守中に藍葉の買付けをやってみせようと思い立った回想（雨夜譚、1887口述）。"),
    ("E", "DK110013k-0001", "此は自分などの実地に暗かつた所から生じた過で、何とも赤面の次第であるが", "渋沢本人（回顧談）", "王子製紙の回顧談。木材パルプの工場を東京に置いた判断の誤りを自分の失敗として語る。"),
    ("E", "DK300046k-0006", "私は東京市養育院のことに就て、明治七年から相談相手になつて居ります", "渋沢本人（演説）", "竜門雑誌263号（1910.04）「慈善救済事業に就て」。"),
]


def load_denki():
    D = {}
    for p in sorted(glob.glob("data/denki/vol*.jsonl.gz")):
        for l in gzip.open(p, "rt", encoding="utf-8"):
            r = json.loads(l)
            if r.get("text"):
                D[r["id"]] = r
    return D


def main():
    rongo = {json.loads(l)["id"]: json.loads(l) for l in open("data/rongo/rongo.jsonl", encoding="utf-8")}
    denki = load_denki()
    v2 = [json.loads(l) for l in open("canon/evidence_v2.jsonl", encoding="utf-8")]
    used = {e["id"] for e in v2}
    out = []
    for e in v2:
        if e["id"] == "J7b":
            e = dict(e)
            e["cite"] = e["cite"].replace("明治二七年八月二七日", "明治二七年八月二七日・同年一一月二日（引用は一一月二日付の書翰）")
            e["note"] = "伊藤伝七宛書翰（明治27年11月2日）。綿花在庫は約2か月分に定め（J7g）、超える買置は取締役会と相談役の評議を経よと指示。v3 で出典日付を訂正（v2 は同じ記事の1通目の日付を付けていた）。"
        out.append(e)
    errors = 0
    for item, src, q, speaker, note in NEW:
        if src.startswith("rongo:"):
            r = rongo[src[6:]]
            k = r["text"].find(q)
            if k < 0:
                print("NOT FOUND", src, q, file=sys.stderr); errors += 1; continue
            cite, s = cite_of(r, page_of(r, k))
            lic, date = "CC BY 4.0", s.get("date")
        else:
            r = denki[src]
            if q not in r["text"]:
                print("NOT FOUND", src, q, file=sys.stderr); errors += 1; continue
            lic = r["license"]
            if lic not in ("PDM 1.0", "CC BY 4.0"):
                print("LICENSE NG", src, lic, file=sys.stderr); errors += 1; continue
            cite = f"『渋沢栄一伝記資料』{r['pages']} {src}・{r['title']}・{lic}"
            if src == "DK100018k-0008":
                cite = cite.replace("明治二七年八月二七日", "明治二七年八月二七日・同年一一月二日（引用は一一月二日付の書翰）")
            date = None
        nid = next(item + str(i) if item in ("L", "E") else item + c
                   for i, c in enumerate(string.ascii_lowercase, 1)
                   if (item + str(i) if item in ("L", "E") else item + c) not in used)
        used.add(nid)
        out.append({"id": nid, "item": item, "quote": q, "quote_display": q, "source_id": src, "cite": cite,
                    "license": lic, "speaker": speaker, "source_date": date, "note": note})
    if errors:
        sys.exit(1)
    with open("canon/evidence_v3.jsonl", "w", encoding="utf-8") as f:
        for e in out:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    print(len(v2), "+", len(out) - len(v2), "=", len(out))
    for e in out[len(v2):]:
        print(e["id"], e["source_id"], e["cite"][:70])


if __name__ == "__main__":
    main()
