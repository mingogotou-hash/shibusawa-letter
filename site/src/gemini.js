// Gemini API（無料枠）を呼ぶ。上限や混雑のときは例外を投げ、呼び出し側が次のモデルへ移る。
export function geminiCaller(key, fetchImpl = fetch) {
  return async (model, { system, user }, { temperature, timeout }) => {
    const r = await fetchImpl(`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`, {
      method: "POST", signal: AbortSignal.timeout(timeout),
      headers: { "Content-Type": "application/json", "x-goog-api-key": key },
      body: JSON.stringify({ systemInstruction: { parts: [{ text: system }] }, contents: [{ role: "user", parts: [{ text: user }] }],
        generationConfig: { temperature, responseMimeType: "application/json" } }),
    });
    if (!r.ok) throw new Error(`HTTP ${r.status} ${(await r.text()).replace(/\s+/g, " ").slice(0, 160)}`);
    const d = await r.json();
    return (d.candidates?.[0]?.content?.parts ?? []).map((p) => p.text ?? "").join("");
  };
}
