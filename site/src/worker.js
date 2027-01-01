import { makeLetter } from "./letter.js";
import { geminiCaller } from "./gemini.js";

// Gemini の無料枠は、欧州経済領域・スイス・英国の利用者には使えない（利用規約）
const NO_FREE = new Set("AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE IS LI NO CH GB".split(" "));
const json = (body, status = 200) => Response.json(body, { status, headers: { "Cache-Control": "no-store" } });

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname !== "/api/letter") return env.ASSETS.fetch(request);
    if (request.method !== "POST") return json({ error: "method" }, 405);
    if (request.headers.get("Origin") !== url.origin) return json({ error: "origin" }, 403);
    if (NO_FREE.has(request.cf?.country)) return json({ error: "region" }, 403);
    const ip = request.headers.get("CF-Connecting-IP") ?? "none";
    if (env.LIMIT && !(await env.LIMIT.limit({ key: ip })).success) return json({ error: "slow" }, 429);
    const text = await request.text();
    if (text.length > 2000) return json({ error: "input" }, 400);
    let input;
    try { input = JSON.parse(text); } catch { return json({ error: "input" }, 400); }
    const date = new Intl.DateTimeFormat("ja-JP", { timeZone: "Asia/Tokyo", year: "numeric", month: "long", day: "numeric" }).format(new Date());
    // 会社名は記録しない。モデル名と失敗の種類だけを残す。
    const r = await makeLetter({ company: input?.company, address: input?.address, industry: input?.industry, date }, geminiCaller(env.GEMINI_API_KEY),
      (m) => console.log(m.startsWith("round") ? m.split(" rejected")[0] + " rejected" : m.slice(0, 120)));
    if (r.error) return json({ error: r.error }, { input: 400, busy: 503, unsafe: 503 }[r.error] ?? 500);
    return json({ letter: r.letter });
  },
};
