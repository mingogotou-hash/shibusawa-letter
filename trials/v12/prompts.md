# v12 の生成手順（エージェントへの指示の控え）

## 1. 書き手（各社1つ、Sonnet）
作業ディレクトリ /home/claude/shibusawa-letter。読むのは canon/persona_v12.md、canon/episodes_v12.md、canon/evidence_v12.jsonl、canon/exemplars_v12/ の3本（全文）、trials/v12/inputs.json の自分の宛先の項（facts を含む）だけ。trials/ の他の版の手紙、blind、review は読まない。
persona の「書く前の手順」0〜6 に従い、手紙を trials/v12/drafts/NN.md に書く。形式は 宛名 → 本文 → 「渋沢栄一」の行 → `---` → 「この手紙はAIによる創作です。」→ 引用した原文の出典（evidence の cite どおり、id つき）。stock_check で出た指示は直してから保存する（2回まで）。

## 2. 批評役（各社1つ、書き手とは別のエージェント、Sonnet）
canon/critic_v12.md に従って trials/v12/drafts/NN.md を読み、trials/v12/critiques/NN.md に直す箇所を書く。史実は台帳・evidence・scripts/corpus.py で確かめる。手紙は書き直さない。

## 3. 清書（各社1つ、さらに別のエージェント、Sonnet）
下書きと批評を読み、persona_v12 に従って trials/v12/letters/NN.md に清書する。批評の各項は直すか、直さない理由を trials/v12/critiques/NN.md の末尾に「清書の対応」として一行ずつ書く。清書後に stock_check を通す。
