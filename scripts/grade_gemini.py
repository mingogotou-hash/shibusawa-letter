"""Google Gemini（無料枠の API）で手紙を採点する。GitHub Actions 用（ユーザー承認 2026-12-06）。

使い方: GEMINI_API_KEY=... python scripts/grade_gemini.py
入力: trials/grade/gemini_queue/*.md
  - 名前が L で始まるもの: 1通。trials/grade/rubric_local.md で6観点を採点
  - 名前が P で始まるもの: 同じ宛先の2通（手紙A・手紙B）。trials/grade/rubric_pair.md で比較
出力: 標準出力に1行1件の JSON（ジョブのログに残す。リポジトリには書き込まない）

モデルは、API が返す一覧から GEMINI_MODELS の順に、使えるものを選ぶ。
無料枠の毎分の上限を超えないよう、呼び出しの間を空ける。429 のときは待って再試行する。
2026-12-06: Pro 系は無料枠が使えず（429）。Flash 系は1モデルにつき1日20回（GenerateRequestsPerDayPerProjectPerModel-FreeTier）。
2通並べの比較で順番に引きずられにくかったのは gemini-flash-latest（v4/v5 で5社とも両順で一致）。3-flash-preview は20回中18回Aを選んだ。
日次の上限（PerDay）に当たったら待たずに次のモデルへ移る。どのモデルで採点したかは結果の "model" に残る。
処理の順は GEMINI_ORDER の接頭辞の順（大事なものから）。
"""
import json, os, pathlib, re, sys, time, urllib.error, urllib.request

KEY = os.environ["GEMINI_API_KEY"]
BASE = "https://generativelanguage.googleapis.com/v1beta"
PREFER = os.environ.get("GEMINI_MODELS", "gemini-flash-latest,gemini-3.8-flash,gemini-3.7-flash,gemini-3.6-flash,gemini-3.5-flash,gemini-3-flash-preview,gemma-4-31b-it").split(",")
GAP = float(os.environ.get("GEMINI_GAP_SECONDS", "15"))
ORDER = os.environ.get("GEMINI_ORDER", "PC,PW,LW,PV,L").split(",")


def order_key(f):
    for i, p in enumerate(ORDER):
        if f.stem.startswith(p):
            return (i, f.stem)
    return (len(ORDER), f.stem)


def call(url, body=None):
    req = urllib.request.Request(url, json.dumps(body).encode() if body else None,
                                 {"Content-Type": "application/json", "x-goog-api-key": KEY})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)


def available_models():
    names, page = [], ""
    while True:
        d = call(f"{BASE}/models?pageSize=200" + (f"&pageToken={page}" if page else ""))
        names += [m["name"].split("/", 1)[1] for m in d.get("models", [])
                  if "generateContent" in m.get("supportedGenerationMethods", [])]
        page = d.get("nextPageToken")
        if not page:
            break
    print("available:", ",".join(sorted(names)), file=sys.stderr)
    ms = [p.strip() for p in PREFER if p.strip() in names]
    if not ms:
        sys.exit("no preferred model available")
    return ms


def generate(model, system, user):
    if model.startswith("gemma"):  # Gemma は systemInstruction と JSON 指定を受け付けないので、本文にまとめる
        body = {"contents": [{"role": "user", "parts": [{"text": system + "\n\n" + user + "\n\nJSON だけを出力すること。"}]}],
                "generationConfig": {"temperature": 0}}
    else:
        body = {"systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}],
                "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}
    for attempt in range(3):
        try:
            d = call(f"{BASE}/models/{model}:generateContent", body)
            return "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"])
        except urllib.error.HTTPError as e:
            full = e.read().decode(errors="replace")
            msg = full[:300]
            if e.code == 429 and ("PerDay" in full or "limit: 0" in full):
                print(f"HTTP 429 daily/zero quota for {model}: " + " ".join(re.findall(r"quotaId[^,]*|limit: \d+", full)[:4]), file=sys.stderr)
                raise RuntimeError("quota")
            if e.code in (429, 500, 503):
                wait = 30 * (attempt + 1)
                print(f"HTTP {e.code}, retry in {wait}s: {msg}", file=sys.stderr)
                time.sleep(wait)
                continue
            if e.code in (400, 403, 404):  # このキーでは使えないモデル → 次のモデルへ
                print(f"HTTP {e.code} for {model}: {msg}", file=sys.stderr)
                raise RuntimeError("unavailable")
            raise SystemExit(f"HTTP {e.code}: {msg}")
    raise RuntimeError("quota")


def main():
    models = available_models()
    print("models in order:", models, file=sys.stderr)
    rub = pathlib.Path("trials/grade/rubric_local.md").read_text(encoding="utf-8")
    rub_pair = pathlib.Path("trials/grade/rubric_pair.md").read_text(encoding="utf-8")
    for f in sorted(pathlib.Path("trials/grade/gemini_queue").glob("*.md"), key=order_key):
        text = f.read_text(encoding="utf-8")
        pair = f.stem.startswith("P")
        t0 = time.time()
        while True:
            try:
                raw = generate(models[0], rub_pair if pair else rub, text if pair else "## 採点する手紙\n\n" + text)
                break
            except RuntimeError:
                print(f"{models[0]} is unavailable or out of quota; switching", file=sys.stderr)
                models.pop(0)
                if not models:
                    # 無料枠の1日の上限。ここまでの結果は出力済みなので、失敗にはしない（残りは翌日に回す）
                    print("all models out of quota; stopping here (remaining files: run again tomorrow)", file=sys.stderr)
                    return
        model = models[0]
        try:
            res = json.loads(re.search(r"\{.*\}", raw, re.S).group(0)); ok = True
        except Exception:
            res, ok = {"raw": raw[:2000]}, False
        res.update({"letter": f.stem, "model": model, "parsed": ok, "seconds": round(time.time() - t0)})
        print(json.dumps(res, ensure_ascii=False), flush=True)
        time.sleep(GAP)


if __name__ == "__main__":
    main()
