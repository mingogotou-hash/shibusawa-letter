import { DurableObject } from "cloudflare:workers";
import { makeLetter, cleanInput } from "./letter.js";
import { geminiCaller } from "./gemini.js";

// Gemini の無料枠は、欧州経済領域・スイス・英国の利用者には使えない（利用規約）
const NO_FREE = new Set("AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE IS LI NO CH GB".split(" "));
const KEEP = 24 * 3600 * 1000; // 手紙を預かる時間
const LIMIT = 10 * 60 * 1000; // 1通にかける時間。alarm は15分で切られるので、それより短く
const json = (body, status = 200) => Response.json(body, { status, headers: { "Cache-Control": "no-store" } });

// 手紙1通ごとの預かり場所。画面が閉じても alarm の中で書き続け、できた手紙を1日だけ預かる。
export class LetterJob extends DurableObject {
  async start(input) {
    await this.ctx.storage.put("input", input);
    await this.ctx.storage.setAlarm(Date.now());
  }
  async read() {
    const result = await this.ctx.storage.get("result");
    if (result) return result;
    return (await this.ctx.storage.get("input")) ? { writing: true } : null;
  }
  async alarm(info) {
    const input = await this.ctx.storage.get("input");
    if (!input) return this.ctx.storage.deleteAll(); // 預かる時間が過ぎた
    let result = { error: "busy" };
    // 途中で止まったときは alarm がもう一度呼ばれる。やり直しは2回まで。
    if ((info?.retryCount ?? 0) <= 2) {
      // 会社名は記録しない。モデル名と失敗の種類だけを残す。
      const log = (m) => console.log(m.startsWith("round") ? m.split(" rejected")[0] + " rejected" : m.slice(0, 120));
      try {
        const r = await makeLetter(input, geminiCaller(this.env.GEMINI_API_KEY, { base: this.env.GEMINI_BASE }), log, { limit: LIMIT });
        result = r.letter ? { letter: r.letter } : { error: r.error };
      } catch (e) { console.log(`failed: ${e.name}`); }
    }
    console.log(`done: ${result.error ?? "letter"}`);
    await this.ctx.storage.put("result", result);
    await this.ctx.storage.delete("input");
    await this.ctx.storage.setAlarm(Date.now() + KEEP);
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const [, id] = url.pathname.match(/^\/api\/letter(?:\/([0-9a-f]{64}))?$/) ?? [null, null];
    if (!url.pathname.startsWith("/api/")) return env.ASSETS.fetch(request);
    if (id) {
      if (request.method !== "GET") return json({ error: "method" }, 405);
      let job;
      try { job = env.JOBS.get(env.JOBS.idFromString(id)); } catch { return json({ error: "gone" }, 404); }
      const r = await job.read();
      return r ? json(r) : json({ error: "gone" }, 404);
    }
    if (url.pathname !== "/api/letter") return json({ error: "gone" }, 404);
    if (request.method !== "POST") return json({ error: "method" }, 405);
    if (request.headers.get("Origin") !== url.origin) return json({ error: "origin" }, 403);
    if (NO_FREE.has(request.cf?.country)) return json({ error: "region" }, 403);
    const ip = request.headers.get("CF-Connecting-IP") ?? "none";
    if (env.LIMIT && !(await env.LIMIT.limit({ key: ip })).success) return json({ error: "slow" }, 429);
    const text = await request.text();
    if (text.length > 2000) return json({ error: "input" }, 400);
    let input;
    try { input = JSON.parse(text); } catch { return json({ error: "input" }, 400); }
    const company = cleanInput(input?.company, 60), address = cleanInput(input?.address, 80);
    if (!company || !address) return json({ error: "input" }, 400);
    const date = new Intl.DateTimeFormat("ja-JP", { timeZone: "Asia/Tokyo", year: "numeric", month: "long", day: "numeric" }).format(new Date());
    const jobId = env.JOBS.newUniqueId();
    // Gemini が使えない地域を避けるため、東アジア北部（日本など）に置くよう頼む
    await env.JOBS.get(jobId, { locationHint: "apac-ne" }).start({ company, address, industry: String(input.industry ?? "").slice(0, 40), date });
    return json({ id: jobId.toString() }, 202);
  },
};
