const $ = s => document.querySelector(s), app = $("#app");
let D, filter = "alle", lastList = "#/", fresh = null, ctx;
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
const F = [["pers","Persönlich vor Ort"],["online","Online / Telefon"]];
const withF = (base, f) => `${base}${base.includes("?") ? "&" : "?"}f=${f}`;
const vis = a => filter === "alle" || a.typ === "beides" || a.typ === filter;
const bar = base => `<p class="sub" id="fl">Wie möchtest du Kontakt aufnehmen? (optional, zum Abwählen erneut antippen)</p><div class="chips" role="group" aria-labelledby="fl">${F.map(([k,l]) => `<a class="chip" aria-current="${filter === k}" href="${withF(base, filter === k ? "alle" : k)}">${l}</a>`).join("")}</div>`;
const card = a => `<li><a class="card" href="#/a/${a.id}"><strong>${esc(a.name)}</strong><span>${badge(a)}</span><span class="sub">${esc(a.gebiet)}</span><span class="txt">${esc(a.kurz)}</span></a></li>`;
function cards(items, base, showFilter) {
  const v = items.filter(vis);
  return (showFilter ? bar(base) : "") + (v.length ? `<ul class="list">${v.map(card).join("")}</ul>`
    : `<p>Mit diesem Filter gibt es keine Treffer.</p><a class="btn" href="${withF(base,"alle")}">Filter entfernen</a>`);
}
function start() {
  filter = "alle"; lastList = "#/";
  app.innerHTML = `<h1>Wobei brauchst du Unterstützung?</h1>
   <div class="tiles">${D.kacheln.map(t => `<a class="tile ${t.code}" href="#/k/${t.code}">${ic(ICON[t.code])}<span>${esc(t.name)}</span></a>`).join("")}</div>`;
}
// Suchfeld fuer die Unterseiten (durchsucht immer alle Angebote)
const SEARCH = '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>';
const searchBox = (q = "") => `<form id="sf" role="search"><input id="q" name="q" type="search" value="${esc(q)}" placeholder="In allen Angeboten suchen, z. B. lesbisch" aria-label="Suchbegriff"><button class="btn" aria-label="Suchen">${ic(SEARCH)}<span>Suchen</span></button></form>`;
app.addEventListener("submit", e => {
  if (e.target.id !== "sf") return; e.preventDefault();
  const q = e.target.q.value.trim(); if (q) location.hash = "#/s?q=" + encodeURIComponent(q);
});
function list(code) {
  const t = D.kacheln.find(k => k.code === code); if (!t) return start();
  const base = "#/k/" + code; lastList = location.hash;
  const extra = code === "SOFORT" ? '<p class="note">Bei akuter Gefahr rufe den Notruf <strong>112</strong> an.</p>'
    : code === "GEWALT" ? '<p class="note"><a class="btn" href="https://www.google.de" onclick="location.replace(this.href);return false">Seite schnell verlassen</a><br>Hinweis: Der Verlauf deines Browsers kann diese Seite weiterhin anzeigen.</p>' : "";
  app.innerHTML = `<h1>${esc(t.name)}</h1>${extra}${searchBox()}` + cards(D.angebote.filter(a => a.kacheln.includes(code)), base, code !== "SOFORT");
}
const norm = s => String(s).toLowerCase().replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").replace(/ß/g, "ss").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, " ");
// Treffer: Wortanfang; bei laengeren Woertern auch ohne die letzten 1-2 Buchstaben (Endungen wie "lesbische"); sehr kurze Woerter nur exakt
const has = (a, x) => x.length <= 2 ? a.idx.includes(" " + x + " ") : a.idx.includes(" " + x) || (x.length >= 6 && a.idx.includes(" " + x.slice(0, -1))) || (x.length >= 7 && a.idx.includes(" " + x.slice(0, -2)));
function search(q) {
  const w = norm(q).split(" ").filter(Boolean); lastList = location.hash;
  const hit = w.length ? D.angebote.filter(a => w.every(x => has(a, x))) : [];
  app.innerHTML = `<h1>Suche: „${esc(q)}“</h1>${searchBox(q)}` + (hit.length ? cards(hit, "#/s?q=" + encodeURIComponent(q), true)
    : `<p>Dazu habe ich nichts gefunden. Probiere ein anderes Wort oder wähle eine Kachel.</p><a class="btn" href="#/">Zu den Kacheln</a>`);
}
function detail(id) {
  const a = D.angebote.find(x => x.id === id); if (!a) return start();
  const row = (l, v, raw) => v ? `<dt>${l}</dt><dd>${raw ? lin(v) : esc(v)}</dd>` : "";
  app.innerHTML = `<h1>${esc(a.name)}</h1><p>${badge(a)}</p>
   ${a.typ === "pers" ? '<p class="note">Die Beratung findet vor Ort statt. Wie du den ersten Kontakt aufnimmst, steht unter „Erreichbarkeit“.</p>' : ""}
   <dl>${row("Wofür", a.kurz)}${row("Für wen", a.zielgruppe)}${row("Wo", a.gebiet)}${row("Erreichbarkeit", a.zeiten, 1)}${row("Kontakt", a.kontakt, 1)}${row("Mehr Informationen", a.text)}</dl>`;
}
const ARROW = '<path d="M19 12H5M12 5l-7 7 7 7"/>';
const RESET = '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>';
const endTiles = back => `<div class="tiles endnav"><a class="tile nav ZURUECK" href="${back}">${ic(ARROW)}<span>Zurück</span></a><a class="tile nav NEU" href="#/">${ic(RESET)}<span>Neu starten</span></a></div>`;
// Kurze, ruhige Zuspruchstexte: bewusst ohne Versprechen ("alles wird gut") und ohne Euphorie
const MSG = {
 SOFORT: "Gut, dass du jetzt Hilfe suchst. Du bist damit nicht allein.",
 PSYCHE: "Darüber zu sprechen braucht Mut. Du musst das nicht allein tragen.",
 FAMILIE: "Stress zu Hause ist belastend. Es ist in Ordnung, dir Unterstützung zu holen.",
 GEWALT: "Was dir passiert, ist ernst zu nehmen. Du verdienst Unterstützung.",
 MOBBING: "Du verdienst Respekt. Es ist stark, dass du dir Hilfe suchst.",
 LIEBE: "Fragen zu Liebe, Körper und Sexualität sind normal. Hier bist du richtig.",
 GELD: "Geldsorgen kennen viele. Der erste Schritt ist oft der schwerste, du gehst ihn gerade.",
 SCHULE: "Ein Schritt nach dem anderen. Du bist schon dabei.",
 SUCHT: "Es braucht Mut, hinzuschauen. Du musst nicht perfekt sein, um Hilfe zu holen.",
 RECHT: "Gut, dass du dich informierst. Wissen gibt Sicherheit.",
 LEBENSLAGE: "Du darfst so sein, wie du bist. Hier findest du Angebote, die sich auskennen.",
 offer: "Eine Nachricht oder ein Anruf ist ein guter erster Schritt."};
function hope(k) {
  const h = app.querySelector("h1");
  if (h && MSG[k]) h.insertAdjacentHTML("afterend", `<p class="hope" role="status">${esc(MSG[k])}</p>`);
}
function chime() {   // weiche Tonfolge C-E-G, synthetisch (keine Audiodatei), leise
  try {
    ctx = ctx || new (window.AudioContext || window.webkitAudioContext)();
    if (ctx.state === "suspended") ctx.resume();
    [[523.25, 0, .06], [659.25, .15, .05], [783.99, .30, .04]].forEach(([f, t, v]) => {
      const o = ctx.createOscillator(), g = ctx.createGain(), s = ctx.currentTime + t;
      o.type = "sine"; o.frequency.value = f;
      g.gain.setValueAtTime(.0001, s); g.gain.exponentialRampToValueAtTime(v, s + .04); g.gain.exponentialRampToValueAtTime(.0001, s + 1.1);
      o.connect(g); g.connect(ctx.destination); o.start(s); o.stop(s + 1.15);
    });
  } catch (e) {}
}
function route() {
  const [path, qs] = location.hash.slice(1).split("?"), p = new URLSearchParams(qs || ""), s = path.split("/").filter(Boolean);
  if (s[0] === "k" || s[0] === "s") filter = p.get("f") || "alle";
  ({k: () => list(s[1]), a: () => detail(s[1]), s: () => search(p.get("q") || "")}[s[0]] || start)();
  if (s.length && !app.querySelector(".tile:not(.nav)")) app.insertAdjacentHTML("beforeend", endTiles(s[0] === "a" ? lastList : "#/"));
  if (fresh) { hope(fresh); fresh = null; }
  window.scrollTo(0, 0); app.focus();
}
app.addEventListener("click", e => {   // Zuspruch nur bei bewusster Auswahl einer Kachel oder eines Angebots
  const a = e.target.closest("a.tile:not(.nav), a.card"); if (!a) return;
  const k = a.classList.contains("card") ? "offer" : a.getAttribute("href").split("/")[2];
  fresh = k;
  if (k !== "GEWALT" && !(k === "offer" && lastList.includes("/k/GEWALT"))) chime();   // im Bereich Gewalt bewusst ohne Ton
});
fetch("data/angebote.json").then(r => r.json()).then(d => {
  D = d; D.angebote.forEach(a => a.idx = " " + norm([a.name, a.stichworte, a.kurz, a.schlag, a.zielgruppe, a.traeger, a.gebiet, a.text, ...a.kacheln.map(c => D.kacheln.find(k => k.code === c).name)].join(" ")) + " ");
  $("#foot").textContent = `Datenstand: ${d.erzeugt}. Alle Angaben ohne Gewähr, bitte direkt beim Angebot prüfen.`;
  addEventListener("hashchange", route); route();
}).catch(() => { app.innerHTML = "<p>Die Daten konnten nicht geladen werden. Bitte lade die Seite neu.</p>"; });
