// 本番と同じ流れで手紙を書かせる（Gemini 無料枠）。
import { readFileSync } from "node:fs";
import { makeLetter } from "../src/letter.js";
import { geminiCaller } from "../src/gemini.js";
const call = geminiCaller(process.env.GEMINI_API_KEY);
const cs = JSON.parse(readFileSync(new URL("./companies.json", import.meta.url)));
await Promise.all(cs.map(async (c, i) => {
  await new Promise((r) => setTimeout(r, i * 3000));
  const t = Date.now(), logs = [];
  const r = await makeLetter({ date: "2027年1月1日", ...c }, call, (m) => logs.push(m.slice(0, 1200)));
  console.log("RESULT " + JSON.stringify({ company: c.company, sec: Math.round((Date.now() - t) / 1000), ...r, logs }));
}));
