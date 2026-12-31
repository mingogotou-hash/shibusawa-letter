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
  busy: "いまは手紙を書けません。混み合っているか、今日書ける数に達しました。時間をおいて、もう一度押してください。",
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

form.addEventListener("submit", async (ev) => {
  ev.preventDefault();
  button.disabled = true;
  say("手紙を書いています。1分ほどかかることがあります。");
  const slow = setTimeout(() => say("まだ書いています。書いた助言を点検し、必要なら書き直しています。"), 45000);
  try {
    const r = await fetch("/api/letter", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ company: $("#company").value, address: $("#address").value, industry: sel.value }) });
    const d = await r.json();
    if (d.letter) show(d.letter); else say(ERR[d.error] ?? ERR.busy, true);
  } catch { say("手紙を受け取れませんでした。通信を確かめて、もう一度押してください。", true); }
  finally { clearTimeout(slow); button.disabled = false; }
});
$("#again").addEventListener("click", () => {
  $("#letter").hidden = true; $("#after").hidden = true; form.hidden = false; form.reset(); touched = false; showJob(); $("#company").focus();
});
