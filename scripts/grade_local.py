"""ローカルの公開モデル（llama-server, OpenAI 互換API）で手紙を採点する。GitHub Actions 用。

使い方: python scripts/grade_local.py <モデル名ラベル> <shard番号> <shard総数>
入力: trials/grade/queue/*.md（匿名化した手紙）、trials/grade/rubric_local.md
      名前が P で始まるファイルは2通を並べた比較用で、trials/grade/rubric_pair.md を使う
出力: trials/grade/local/<label>/<手紙名>.json
"""
import json, pathlib, re, sys, time, urllib.request

label, shard, nshard = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
rubric = pathlib.Path("trials/grade/rubric_local.md").read_text(encoding="utf-8")
rubric_pair = pathlib.Path("trials/grade/rubric_pair.md").read_text(encoding="utf-8")
files = sorted(pathlib.Path("trials/grade/queue").glob("*.md"))[shard::nshard]
out = pathlib.Path(f"trials/grade/local/{label}"); out.mkdir(parents=True, exist_ok=True)

def ask(letter, pair=False):
    body = {"messages": [{"role": "system", "content": rubric_pair if pair else rubric},
                         {"role": "user", "content": letter if pair else "## 採点する手紙\n\n" + letter}],
            "temperature": 0, "max_tokens": 900, "response_format": {"type": "json_object"}}
    req = urllib.request.Request("http://127.0.0.1:8080/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=3000) as r:
        return json.load(r)["choices"][0]["message"]["content"]

for f in files:
    letter = f.read_text(encoding="utf-8")
    t0 = time.time(); raw = ask(letter, pair=f.stem.startswith("P")); dt = time.time() - t0
    try:
        res = json.loads(re.search(r"\{.*\}", raw, re.S).group(0)); ok = True
    except Exception:
        res, ok = {"raw": raw}, False
    res.update({"letter": f.stem, "model": label, "parsed": ok, "seconds": round(dt)})
    (out / f"{f.stem}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f.stem, ok, round(dt), "s", flush=True)
