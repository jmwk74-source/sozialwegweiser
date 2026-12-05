const $ = s => document.querySelector(s), app = $("#app"), back = $("#back");
let D, filter = "alle", lastList = "#/";
const ic = p => `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${p}</svg>`;
// Eigene, einfache Piktogramme (spaeter z. B. gegen Lucide austauschbar)
const ICON = {
 SOFORT:'<path d="M12 3 22 20H2z"/><path d="M12 10v5M12 17.5v.5"/>',
 PSYCHE:'<path d="M12 21s-8-5.5-8-11a4.5 4.5 0 0 1 8-2.5A4.5 4.5 0 0 1 20 10c0 5.5-8 11-8 11z"/>',
 FAMILIE:'<path d="M3 11l9-8 9 8v10H3z"/><path d="M10 21v-6h4v6"/>',
 GEWALT:'<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
 MOBBING:'<path d="M4 4h16v12H9l-5 4z"/><path d="M8 9h8M8 12h5"/>',
 LIEBE:'<circle cx="9" cy="12" r="5"/><circle cx="15" cy="12" r="5"/>',
 GELD:'<circle cx="12" cy="12" r="9"/><path d="M15 9a4 4 0 1 0 0 6M8 11h6M8 13h6"/>',
 SCHULE:'<path d="M2 9l10-5 10 5-10 5z"/><path d="M6 11v5c3 2 9 2 12 0v-5"/>',
 SUCHT:'<circle cx="12" cy="12" r="9"/><path d="M5.6 5.6l12.8 12.8"/>',
 RECHT:'<path d="M12 3v18M5 21h14M4 7h16M6 7l-3 7a3 3 0 0 0 6 0zM18 7l-3 7a3 3 0 0 0 6 0z"/>',
 LEBENSLAGE:'<circle cx="9" cy="8" r="3"/><path d="M3 20c0-3.5 2.7-6 6-6s6 2.5 6 6"/><circle cx="17" cy="9" r="2.5"/><path d="M17 14c2.5 0 4 2 4 5"/>'};
const P = '<circle cx="12" cy="8" r="3.5"/><path d="M5 20c0-4 3-6 7-6s7 2 7 6"/>';
const T = '<path d="M6 3h4l2 5-2.5 1.5a11 11 0 0 0 5 5L16 12l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 5a2 2 0 0 1 2-2z"/>';
const TYP = {pers:["Persönlich vor Ort", ic(P)], online:["Online / Telefon", ic(T)], beides:["Persönlich und online/telefonisch", ic(P)+ic(T)]};
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const lin = s => esc(s)
 .replace(/(https?:\/\/[^\s<]+|www\.[^\s<]+)/g, u => { const t = u.replace(/[.,;)]+$/, ""); return `<a href="${t.startsWith("www") ? "https://" + t : t}" target="_blank" rel="noopener">${t}</a>${u.slice(t.length)}`; })
 .replace(/[\w.+-]+@[\w-]+\.[\w.-]*\w/g, m => `<a href="mailto:${m}">${m}</a>`);
const badge = a => `<span class="badge ${a.typ}">${TYP[a.typ][1]}${TYP[a.typ][0]}</span>` + (a.h24 ? '<span class="badge h24">24/7</span>' : "");
const F = [["alle","Egal"],["pers","Persönlich vor Ort"],["online","Online / Telefon"]];
const withF = (base, f) => `${base}${base.includes("?") ? "&" : "?"}f=${f}`;
const vis = a => filter === "alle" || a.typ === "beides" || a.typ === filter;
const bar = base => `<div class="chips" role="group" aria-label="Wie möchtest du Kontakt aufnehmen?">${F.map(([k,l]) => `<a class="chip" aria-current="${filter === k}" href="${withF(base,k)}">${l}</a>`).join("")}</div>`;
const card = a => `<li><a class="card" href="#/a/${a.id}"><strong>${esc(a.name)}</strong><span>${badge(a)}</span><span class="sub">${esc(a.gebiet)}</span><span class="txt">${esc(a.kurz)}</span></a></li>`;
function cards(items, base, showFilter) {
  const v = items.filter(vis);
  return (showFilter ? bar(base) : "") + (v.length ? `<ul class="list">${v.map(card).join("")}</ul>`
    : `<p>Mit diesem Filter gibt es keine Treffer.</p><a class="btn" href="${withF(base,"alle")}">Alle anzeigen</a>`);
}
function start() {
  filter = "alle"; lastList = "#/";
  app.innerHTML = `<h1>Wobei brauchst du Unterstützung?</h1>
   <form id="sf" role="search"><input id="q" type="search" placeholder="Suchbegriff, z. B. Schulden" aria-label="Suchbegriff"><button class="btn">Suchen</button></form>
   <div class="tiles">${D.kacheln.map(t => `<a class="tile ${t.code}" href="#/k/${t.code}">${ic(ICON[t.code])}<span>${esc(t.name)}</span></a>`).join("")}</div>`;
  $("#sf").onsubmit = e => { e.preventDefault(); location.hash = "#/s?q=" + encodeURIComponent($("#q").value.trim()); };
}
function list(code) {
  const t = D.kacheln.find(k => k.code === code); if (!t) return start();
  const base = "#/k/" + code; lastList = location.hash;
  const extra = code === "SOFORT" ? '<p class="note">Bei akuter Gefahr rufe den Notruf <strong>112</strong> an.</p>'
    : code === "GEWALT" ? '<p class="note"><a class="btn" href="https://www.google.de" onclick="location.replace(this.href);return false">Seite schnell verlassen</a><br>Hinweis: Der Verlauf deines Browsers kann diese Seite weiterhin anzeigen.</p>' : "";
  app.innerHTML = `<h1>${esc(t.name)}</h1>${extra}` + cards(D.angebote.filter(a => a.kacheln.includes(code)), base, code !== "SOFORT");
}
function search(q) {
  const w = q.toLowerCase().split(/\s+/).filter(Boolean); lastList = location.hash;
  const hit = D.angebote.filter(a => w.every(x => (a.name + " " + a.stichworte + " " + a.kurz).toLowerCase().includes(x)));
  app.innerHTML = `<h1>Suche: „${esc(q)}“</h1>` + cards(hit, "#/s?q=" + encodeURIComponent(q), true);
}
function detail(id) {
  const a = D.angebote.find(x => x.id === id); if (!a) return start();
  const row = (l, v, raw) => v ? `<dt>${l}</dt><dd>${raw ? lin(v) : esc(v)}</dd>` : "";
  app.innerHTML = `<h1>${esc(a.name)}</h1><p>${badge(a)}</p>
   ${a.typ === "pers" ? '<p class="note">Die Beratung findet vor Ort statt. Wie du den ersten Kontakt aufnimmst, steht unter „Erreichbarkeit“.</p>' : ""}
   <dl>${row("Wofür", a.kurz)}${row("Für wen", a.zielgruppe)}${row("Wo", a.gebiet)}${row("Erreichbarkeit", a.zeiten, 1)}${row("Kontakt", a.kontakt, 1)}${row("Mehr Informationen", a.text)}</dl>`;
}
function route() {
  const [path, qs] = location.hash.slice(1).split("?"), p = new URLSearchParams(qs || ""), s = path.split("/").filter(Boolean);
  if (s[0] === "k" || s[0] === "s") filter = p.get("f") || "alle";
  ({k: () => list(s[1]), a: () => detail(s[1]), s: () => search(p.get("q") || "")}[s[0]] || start)();
  back.hidden = !s.length; back.href = s[0] === "a" ? lastList : "#/";
  window.scrollTo(0, 0); app.focus();
}
$("#restart").onclick = e => { if (!location.hash || location.hash === "#/") { e.preventDefault(); route(); } };
fetch("data/angebote.json").then(r => r.json()).then(d => {
  D = d;
  $("#foot").textContent = `Datenstand: ${d.erzeugt}. Alle Angaben ohne Gewähr, bitte direkt beim Angebot prüfen.`;
  addEventListener("hashchange", route); route();
}).catch(() => { app.innerHTML = "<p>Die Daten konnten nicht geladen werden. Bitte lade die Seite neu.</p>"; });
