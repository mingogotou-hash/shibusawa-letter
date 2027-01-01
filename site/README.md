# サイト「渋沢栄一からの手紙」

会社名と本社所在地を入れると、その場で無料枠の Gemini が挨拶と助言を書き、照合済みの話と見通しの段落に差し込んで手紙にする。

- `public/` 画面。`public/industry.js` は会社名から仕事を推測する（外れたら本人が選び直す）
- `src/worker.js` 中継（Cloudflare Workers）。Gemini の鍵を隠し、1つの接続元から1分に3通までにする。手紙は Durable Objects（無料プラン）の中で書き続け、画面を離れても戻れば受け取れる。入力と手紙は1日で消す
- `src/letter.js` 書き手への指示 → 機械の点検 → 点検係（別の Gemini）→ 組み立て。問題が残れば書き直し、最後まで残れば出さない
- `src/library.json`、`src/writer_prompt.json` は `python3 site/build_library.py` で作る。直接直さない。元は `trials/v13/letters_e/` と `trials/live/`
- `node --test site/test/unit.mjs` AI を使わない試験
- `site/test/run.txt` に `reviewer` か `generate` と書いて作業ブランチに push すると、Gemini で試す（`site_trial.yml`）
- main に入ると `deploy_site.yml` が公開する。Cloudflare の API トークンは Secret の SHIBUSAWA（または CLOUDFLARE_API_TOKEN）から読む

費用: 支払い方法を登録しない限り、Gemini も Cloudflare も上限で止まる。
