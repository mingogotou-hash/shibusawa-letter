import { guessIndustry, INDUSTRIES } from "./industry.js";
const $ = (s) => document.querySelector(s);
const form = $("#form"), job = $("#job"), sel = $("#industry"), status = $("#status"), button = form.querySelector("button");
sel.append(new Option("選ばずに受け取る", ""), ...INDUSTRIES.map((i) => new Option(i, i)));

let touched = false;
sel.addEventListener("change", () => { touched = true; });
function showJob() {
  const name = $("#company").value.trim();
  job.hidden = !name;
  if (!name || touched) return;
  sel.value = guessIndustry(name);
  $("#job-hint").textContent = sel.value ? "会社名から推測しました。違っていたら選び直してください。" : "会社名からはわかりませんでした。選ぶと、お仕事に合った助言になります。";
}
$("#company").addEventListener("input", () => { touched = false; showJob(); });
showJob();

const ERR = {
  input: "会社名と所在地を確かめて、もう一度押してください。",
  busy: "混み合っていて、手紙を書けませんでした。時間をおいて、もう一度押してください。",
  full: "今日書ける数に達しました。夕方5時を過ぎると、また書けます。",
  gone: "手紙を預かる時間が過ぎました。もう一度押すと、新しく書きます。",
  unsafe: "お届けできる手紙が書けませんでした。もう一度押すと、書き直します。",
  slow: "続けて受け取れるのは1分に3通までです。1分ほど待って、もう一度押してください。",
  region: "お使いの地域では、このサイトの手紙を受け取れません。",
};
function say(text, error = false) { status.textContent = text; status.classList.toggle("error", error); }
function p(text, cls) { const e = document.createElement("p"); e.textContent = text; if (cls) e.className = cls; return e; }
function withLinks(text) { // 資料の URL だけをリンクにする
  const e = document.createElement("p");
  for (const part of text.split(/(https:\/\/[^\s（）]+)/)) {
    if (part.startsWith("https://")) { const a = document.createElement("a"); a.href = part; a.textContent = part; a.rel = "noopener"; e.append(a); } else e.append(part);
  }
  return e;
}
function h(text) { const e = document.createElement("h2"); e.textContent = text; return e; }

function show(l) {
  $("#letter .to").textContent = l.to;
  $("#letter .body").replaceChildren(...l.paragraphs.map((t) => p(t)));
  const s = [];
  if (l.episode.original.length) s.push(h("もとにした原文"), ...l.episode.original.map((t) => p(t)));
  if (l.episode.gist) s.push(h("今の言葉での大意"), p(l.episode.gist));
  s.push(h("出来事の典拠"), ...l.episode.sources.map(withLinks), h("見通しの典拠"), ...l.outlook.sources.map(withLinks));
  $("#sources").replaceChildren(...s);
  form.hidden = true; $("#letter").hidden = false; $("#after").hidden = false; say("");
  $("#letter").focus(); $("#letter").scrollIntoView({ block: "start" });
}

// 手紙はサーバーで書き続ける。画面は番号だけを覚えておき、戻ったときや開き直したときに受け取る。
const KEY = "letter-id";
const memo = { get: () => { try { return localStorage.getItem(KEY); } catch { return null; } },
  set: (v) => { try { v ? localStorage.setItem(KEY, v) : localStorage.removeItem(KEY); } catch { /* 覚えられなくても、開いている間は受け取れる */ } } };
let waiting = null, timer, asking = false, reopened = false;
function finish() { waiting = null; clearTimeout(timer); button.disabled = false; }

async function ask() {
  const id = waiting;
  if (!id || asking) return;
  asking = true; clearTimeout(timer);
  try {
    const r = await fetch(`/api/letter/${id}`, { signal: AbortSignal.timeout(15000) });
    const d = await r.json();
    if (id !== waiting) return;
    if (d.letter) { finish(); show(d.letter); }
    else if (d.error) { finish(); memo.set(null); if (d.error === "gone" && reopened) say(""); else say(ERR[d.error] ?? ERR.busy, true); }
  } catch { /* 通信が切れても手紙は書き続けている。次にまた聞く */ }
  finally { asking = false; if (waiting) timer = setTimeout(ask, 4000); }
}
function wait(id) {
  waiting = id; button.disabled = true;
  say("手紙を書いています。2分ほど、混んでいると10分ほどかかります。ほかのアプリに移っても、この画面に戻れば受け取れます。");
  ask();
}
document.addEventListener("visibilitychange", () => { if (!document.hidden) ask(); });
addEventListener("pageshow", ask);

form.addEventListener("submit", async (ev) => {
  ev.preventDefault();
  button.disabled = true; say("手紙を頼んでいます。");
  try {
    const r = await fetch("/api/letter", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ company: $("#company").value, address: $("#address").value, industry: sel.value }) });
    const d = await r.json();
    if (d.id) { memo.set(d.id); reopened = false; wait(d.id); } else { button.disabled = false; say(ERR[d.error] ?? ERR.busy, true); }
  } catch { button.disabled = false; say("手紙を頼めませんでした。通信を確かめて、もう一度押してください。", true); }
});
if (memo.get()) { reopened = true; wait(memo.get()); }
$("#again").addEventListener("click", () => {
  memo.set(null); say(""); $("#letter").hidden = true; $("#after").hidden = true; form.hidden = false; form.reset(); touched = false; showJob(); $("#company").focus();
});
