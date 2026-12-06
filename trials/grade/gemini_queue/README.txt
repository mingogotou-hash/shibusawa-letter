Gemini 採点の待ち行列。L*.md は1通ずつ、P*.md は2通の比較（a/b は順番違い）。
PC = v3/v4（較正）、PV = v4/v5（鍵 pair_key_v4v5.json）、PW = v5/v6（鍵 pair_key_v5v6.json）。
L = v5 の版を伏せた20通（鍵 trials/v5/blind/key.json）、LW = v6 の版を伏せた20通（鍵 trials/v6/blind/key.json）。
採点済みの結果は trials/grade/gemini_results_YYYYMMDD.jsonl（"model" にモデル名）。採点し終えたファイルは待ち行列から外す。
2026-12-06 2回目: PW は 3-flash-preview が20回中18回Aを選んだ（順番の偏り）ので、偏りの出なかった gemini-flash-latest でやり直す。
