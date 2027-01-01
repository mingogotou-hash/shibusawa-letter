"""会社名と所在地から、その場で手紙を書かせる試し書き（Gemini 無料枠、GitHub Actions 用）。結果はログに1行1件の JSON。
slot: AI は話と見通しを選び、挨拶と助言だけを書く。話と見通しの段落は照合済みの文をそのまま差し込む。
free: 同じ資料を渡し、手紙全体を AI が書く。"""
import concurrent.futures as cf, json, os, pathlib, re, sys, time, urllib.error, urllib.request
D = pathlib.Path("trials/live"); KEY = os.environ["GEMINI_API_KEY"]
BASE = "https://generativelanguage.googleapis.com/v1beta/models"
LIB = json.loads((D/"library.json").read_text()); C = json.loads((D/"config.json").read_text())
COMMON = (D/"prompt_common.md").read_text()
EPS = "\n".join(f"[{k}] {v['label']}\n{v['text']}" for k, v in LIB["episodes"].items())
OUT = "\n".join(f"[{k}]（向く宛先: {v['for']}）{v['text']}" for k, v in LIB["outlooks"].items())
MAT = f"\n# 使ってよい話（原文と照合済み）\n{EPS}\n\n# 使ってよい見通し（国の資料で確認済み）\n{OUT}\n"
SLOT = """
# 書き方
この会社に一番効く話と見通しを一つずつ選ぶ。話と見通しの段落は、選んだ文がそのまま手紙に入る。あなたが書くのは挨拶と助言だけ。話と見通しの文はすでに手紙に入っているので、書き写さない。宛名も書かない。
次の JSON だけを出す。
{"industry":"名前から分かる仕事。分からなければ空","episode":"E..","outlook":"O..","why":"選んだ理由を一文","greeting":"挨拶。60〜120字。日付の季節と土地の様子、相手の仕事へのねぎらい","advice":"助言。230〜330字。見通しがこの会社の仕事に何をもたらすかを一文で受けてから、手放すものを言う"}
"""
REVISE = """
# 直し
下の下書きを厳しく読み、次に当たるところを直して、同じ JSON の形で greeting と advice を出し直す。
- 手放すものが、別の業種の会社にもそのまま言えるほどぼんやりしている（この仕事の現場の物や場面の言葉で言い直す）
- 話のどこが助言につながるのか読み取れない
- 手本の文を写している（「まず反対の声が上がるはずです」「他社にない強みを手放すことになります」など）
- 見通しや話を書き写している。渡された話にない史実を足している。会社の内情を知っているように書いている
- 失うものを書いていない。言い切っていない
"""
FREE = """
# 書き方
この会社に一番効く話と見通しを一つずつ選び、挨拶（季節・土地・ねぎらい）→ 話 → 見通し → 助言 の順に、宛名と署名を除く本文を600〜700字で書く。
次の JSON だけを出す。
{"industry":"名前から分かる仕事。分からなければ空","episode":"E..","outlook":"O..","letter":"本文。段落は空行で分ける"}
"""
def gen(model, system, user):
    body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"temperature": 0.9, "responseMimeType": "application/json"}}
    for a in range(3):
        try:
            r = urllib.request.Request(f"{BASE}/{model}:generateContent", json.dumps(body).encode(), {"Content-Type": "application/json", "x-goog-api-key": KEY})
            with urllib.request.urlopen(r, timeout=60) as h: d = json.load(h)
            return "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"]), d.get("usageMetadata", {})
        except urllib.error.HTTPError as e:
            m = e.read().decode(errors="replace"); print(model, e.code, " ".join(m[:300].split()), file=sys.stderr)
            if e.code in (500, 503) or (e.code == 429 and "PerDay" not in m and "limit: 0" not in m): time.sleep(8*(a+1)); continue
            return None, {}
        except Exception as e:
            print(model, repr(e), file=sys.stderr); return None, {}
    return None, {}
def main():
    with cf.ThreadPoolExecutor(12) as ex: list(ex.map(run, [(m, c) for m in C["models"] for c in C["companies"] if c["id"] in C["ids"]]))
def run(mc):
    model, c = mc
    if True:
        if True:
            for mode in C["models"][model]:
                t = time.time()
                raw, u = gen(model, COMMON+MAT+(FREE if mode == "free" else SLOT), f"会社名: {c['name']}\n本社所在地: {c['address']}\n手紙の日付: {c['date']}")
                r = {"id": c["id"], "name": c["name"], "model": model, "mode": mode, "sec": round(time.time()-t, 1), "in": u.get("promptTokenCount"), "out": u.get("candidatesTokenCount"), "think": u.get("thoughtsTokenCount")}
                if mode == "slot2" and raw:
                    first = raw
                    raw, u2 = gen(model, COMMON+MAT+SLOT+REVISE, f"会社名: {c['name']}\n本社所在地: {c['address']}\n手紙の日付: {c['date']}\n\n下書き:\n{first}")
                    r["sec"] = round(time.time()-t, 1)
                try:
                    d = json.loads(re.search(r"\{.*\}", raw, re.S).group(0)); r.update(d)
                    if mode != "free": r["letter"] = "\n\n".join([d["greeting"], LIB["episodes"][d["episode"]]["text"], LIB["outlooks"][d["outlook"]]["text"], d["advice"]])
                except Exception as e: r["error"] = repr(e); r["raw"] = (raw or "")[:500]
                print("RESULT "+json.dumps(r, ensure_ascii=False), flush=True); time.sleep(2)
main()
