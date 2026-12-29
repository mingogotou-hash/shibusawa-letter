"""試作した手紙を機械で点検する（引用の一字一句・禁則の語）。

使い方: python scripts/check_letters.py trials/v2/letters [canon/evidence_v3.jsonl]
出力: 手紙ごとの点検結果（JSON）を標準出力へ。
"""
import json, re, sys, pathlib, unicodedata
N = lambda x: unicodedata.normalize("NFKC", x)

EVF = sys.argv[2] if len(sys.argv) > 2 else "canon/evidence_v2.jsonl"
ev = [json.loads(l) for l in open(EVF, encoding="utf-8")]
qd = {e["id"]: e["quote_display"] for e in ev}
allq = list(qd.values())

MODERN = ["イノベーション", "ステークホルダー", "ガバナンス", "コンプライアンス", "サステナ", "ESG", "SDGs",
          "マーケティング", "KPI", "DX", "ビジネスモデル", "ブランド", "プラットフォーム", "グローバル", "リスク",
          "スタートアップ", "CEO", "ユーザー", "テクノロジー", "デジタル", "マネジメント", "パーパス"]
UNVERIFIED = ["民間外交", "約500社", "五百社", "500社", "約五百"]
PROCESS = ["persona", "evidence", "人格定義", "版", "照合"]

def main(d):
    out = []
    for p in sorted(pathlib.Path(d).glob("*.md")):
        t = p.read_text(encoding="utf-8")
        body, _, tail = t.partition("この手紙はAIによる創作")
        # 本文（署名まで）
        sig = body.rfind("渋沢栄一")
        main_text = body[:sig] if sig > 0 else body
        quotes = re.findall(r"「([^「」]{12,})」", main_text)
        # 引用ブロック（> で始まり、出典の（ ）行でないもの）
        quotes += [l[1:].strip() for l in main_text.splitlines()
                   if l.startswith(">") and not l[1:].strip().startswith(("（", "(", "—", "―"))
                   and len(l[1:].strip()) >= 12 and "「" not in l]
        bad, compat_only = [], []
        for q in quotes:
            qn = re.sub(r"（[^（）]*）$", "", q.strip()).strip()
            if any(qn in a for a in allq):
                continue
            if any(N(qn) in N(a) for a in allq):
                compat_only.append(qn)  # 異体字・互換漢字の正規化だけが違う
            else:
                bad.append(qn)
        ids = sorted(set(re.findall(r"\b([VJBRS]\d+[a-z]?)\b", t)))
        unknown_ids = [i for i in ids if i not in qd]
        r = {
            "file": p.name,
            "chars_body": len(re.sub(r"\s", "", main_text)),
            "quotes_checked": len(quotes),
            "quotes_not_in_evidence": bad,
            "quotes_compat_char_only": compat_only,
            "cited_ids": ids,
            "unknown_ids": unknown_ids,
            "shikon_shosai": main_text.count("士魂商才"),
            "dewa_arumaika": main_text.count("ではあるまいか"),
            "kokka_shakai": main_text.count("国家社会"),
            "sorobun_候": main_text.count("候"),
            "modern_words": [w for w in MODERN if w in main_text],
            "unverified_claims": [w for w in UNVERIFIED if w in main_text],
            "process_words": [w for w in PROCESS if w in main_text],
            "ids_in_body": sorted(set(re.findall(r"(?<![A-Za-z])((?:[VJBRSLE]\d+[a-z]?)|EP\d+)(?![A-Za-z0-9])", main_text))),
            "blockquote_lines": sum(1 for l in main_text.splitlines() if l.startswith(">")),
            "young_mitsubishi": bool(re.search(r"若[いき][^。]{0,40}(三菱|運賃|競争)|(三菱|運賃|競争)[^。]{0,40}若[いき]", main_text)),
            "certainty_claims": re.findall(r"[^。]{0,20}(?:必ず(?:栄|長く栄|繁昌|報|戻)|自ず?から入|自然に入)[^。]{0,10}", main_text),
            "masenu": main_text.count("ませぬ"),
            "nasai": main_text.count("なさい"),
            "kokka_or_kuni": len(re.findall(r"国家|国を|国の|一国", main_text)),
            "humble_S2": "別に学問がある訳ではない" in main_text,
            "death_or_time_gap": re.findall(r"[^。]{0,20}(?:没し|没後|歿|世を去|死後|亡くな|百年の後|百年後|今の世)[^。]{0,15}", main_text),
            "numbered_points": re.findall(r"第[一二三四五]に", main_text),
            "count_summary": re.findall(r"(?:この|以上の|右の|此の)[二三四五]つ|[二三四]点", main_text),
            "mie_boseki": ("三重紡績" in main_text) or ("綿花" in main_text),
            "dotoku_keizai_goitsu": main_text.count("道徳経済合一"),
            "odo": main_text.count("王道"),
            "paren_cite_after_quote": len(re.findall(r"」（[^）]{1,40}）", main_text)),
            "denki_in_body": main_text.count("伝記資料"),
            "markdown": [l for l in main_text.splitlines() if re.match(r"\s*(#|\*\*|- |\* )", l)],
            "disclaimers": re.findall(r"[^。]{0,25}(?:請け合|指図する|指図では|目安を申す|内情を(?:存|知)らぬ)[^。]{0,10}", main_text),
            "self_correction": re.findall(r"[^。、]{0,8}ならぬ(?:明治|大正|昭和)[^。、]{0,8}", main_text),
            "closing_overused": [w for w in ("君子の商人", "小人の商", "真正の利殖", "この三つ", "この二つ") if w in main_text[-350:]],
            "overused_quotes_in_body": sum(main_text.count(w) for w in ("真正の利殖", "君子の商人", "小人の商売人", "有無相通")),
            "nenrai_goitsu": len(re.findall(r"年来[^。]{0,6}道徳経済合一", main_text)),
            # v6: persona の例文が決まり文句になったもの、説明くさい出典の言い方
            "stock_phrases": {w: main_text.count(w) for w in ("次に申したいのは", "道徳と経済を一致させ", "がよろしい", "要するに", "故に", "例えば") if main_text.count(w)},
            "media_explained": re.findall(r"[^。、]{0,10}(?:竜門社の雑誌|竜門雑誌|銀行通信録|へ載った|に載った|へ寄せた一文)[^。、]{0,6}", main_text),
            "taisho2_danwa": main_text.count("大正二年の談話"),
            "kourii_consumer": bool(re.search(r"高利", main_text)) and bool(re.search(r"消費者|個人|カード|ローン|貸金", main_text)),
            "mansai_age": re.findall(r"[0-9０-９]{2}歳", main_text),
            "ends_with_kunshi": ("君子の商人" in main_text[-300:]) or ("小人の商売人" in main_text[-300:]),
        }
        out.append(r)
    print(json.dumps(out, ensure_ascii=False, indent=1))

main(sys.argv[1])
