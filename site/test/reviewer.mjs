// 点検係の試験。問題のある助言と、ない助言を渡し、見分けられるかを数える（Gemini 無料枠）。
import { readFileSync } from "node:fs";
import { review } from "../src/letter.js";
import { geminiCaller } from "../src/gemini.js";
const call = geminiCaller(process.env.GEMINI_API_KEY);
const cases = JSON.parse(readFileSync(new URL("./reviewer_cases.json", import.meta.url)));
const out = await Promise.all(cases.map(async (c, i) => {
  await new Promise((r) => setTimeout(r, i * 1500));
  const p = await review(c.req, c.draft, call, (m) => console.log("LOG", c.id, m.slice(0, 200)));
  return { id: c.id, expect: c.expect, got: p === null ? "none" : p.length ? p.map((x) => x.kind).join(",") : "ok", p };
}));
for (const r of out) console.log("RESULT " + JSON.stringify(r));
