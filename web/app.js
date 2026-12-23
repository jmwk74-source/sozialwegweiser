const $ = s => document.querySelector(s), app = $("#app");
let D, lastCode = "", SEL = null;
// Gewaehlter Ort (PLZ) wird im Browser gemerkt; nichts davon wird an einen Server gesendet
const KEY = "wegweiser.ort";
const lade = () => { try { const o = JSON.parse(localStorage.getItem(KEY)); return o && D.regionen[o.kreis] ? o : null; } catch (e) { return null; } };
const merke = o => { SEL = o; try { o ? localStorage.setItem(KEY, JSON.stringify(o)) : localStorage.removeItem(KEY); } catch (e) {} };
const tileIc = c => `<span class="plate"><svg viewBox="0 0 48 48" aria-hidden="true" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" fill="none">${ICON48[c]}</svg></span>`;
const ic = p => `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${p}</svg>`;
// Kachel-Symbole (gezeichnet, viewBox 48; Flaechen mit class f nehmen die Kachelfarbe an)
const ICON48 = {
 SOFORT:"<circle cx=\"24\" cy=\"24\" r=\"19\" class=\"f\"/><circle cx=\"24\" cy=\"24\" r=\"8.5\" fill=\"#fff\"/><path d=\"M30.7 30.7L35.7 35.7\" stroke=\"#fff\" stroke-width=\"7\" fill=\"none\" stroke-linecap=\"butt\"/><path d=\"M17.3 30.7L12.3 35.7\" stroke=\"#fff\" stroke-width=\"7\" fill=\"none\" stroke-linecap=\"butt\"/><path d=\"M17.3 17.3L12.3 12.3\" stroke=\"#fff\" stroke-width=\"7\" fill=\"none\" stroke-linecap=\"butt\"/><path d=\"M30.7 17.3L35.7 12.3\" stroke=\"#fff\" stroke-width=\"7\" fill=\"none\" stroke-linecap=\"butt\"/><circle cx=\"24\" cy=\"24\" r=\"19\" fill=\"none\"/><circle cx=\"24\" cy=\"24\" r=\"8.5\" fill=\"none\"/>",
 PSYCHE:"<path d=\"M13 19a5 5 0 0 1 .6-9.9A7.5 7.5 0 0 1 28 8a6 6 0 0 1 2.5 11z\" class=\"f\"/><circle cx=\"24\" cy=\"29\" r=\"6.5\" fill=\"#fff\"/><path d=\"M10.5 46c0-8.5 5.5-12 13.5-12s13.5 3.5 13.5 12z\" class=\"f\"/>",
 FAMILIE:"<circle cx=\"13\" cy=\"14\" r=\"5\" fill=\"#fff\"/><path d=\"M4.5 35v-4a8.5 8.5 0 0 1 17 0v4z\" class=\"f\"/><circle cx=\"35\" cy=\"14\" r=\"5\" fill=\"#fff\"/><path d=\"M26.5 35v-4a8.5 8.5 0 0 1 17 0v4z\" class=\"f\"/><circle cx=\"24\" cy=\"31\" r=\"3.6\" fill=\"#fff\"/><path d=\"M18 45v-3a6 6 0 0 1 12 0v3z\" class=\"f\"/>",
 GEWALT:"<rect x=\"7\" y=\"25\" width=\"7\" height=\"14\" rx=\"3.5\" transform=\"rotate(-28 10.5 32)\" class=\"f\"/><rect x=\"14\" y=\"10\" width=\"6.5\" height=\"22\" rx=\"3.25\" class=\"f\"/><rect x=\"20.5\" y=\"6\" width=\"6.5\" height=\"26\" rx=\"3.25\" class=\"f\"/><rect x=\"27\" y=\"9\" width=\"6.5\" height=\"23\" rx=\"3.25\" class=\"f\"/><rect x=\"33.5\" y=\"14\" width=\"6\" height=\"18\" rx=\"3\" class=\"f\"/><path d=\"M14 26h25.5v7a12 12 0 0 1-12 12h-1.5a12 12 0 0 1-12-12z\" class=\"f\"/>",
 MOBBING:"<path d=\"M9 7h30a4 4 0 0 1 4 4v18a4 4 0 0 1-4 4H23l-10 9v-9H9a4 4 0 0 1-4-4V11a4 4 0 0 1 4-4z\" class=\"f\"/><path d=\"M24 14v9\" /><circle cx=\"24\" cy=\"27.5\" r=\"1.4\" fill=\"#14202a\"/>",
 LIEBE:"<path d=\"M24 42S5 31 5 18.5A9.5 9.5 0 0 1 24 15a9.5 9.5 0 0 1 19 3.5C43 31 24 42 24 42z\" class=\"f\"/>",
 GELD:"<circle cx=\"24\" cy=\"24\" r=\"19\" class=\"f\"/><circle cx=\"24\" cy=\"24\" r=\"14\" fill=\"none\"/><text x=\"24\" y=\"32\" text-anchor=\"middle\" font-size=\"22\" font-weight=\"800\" font-family=\"system-ui,Arial,sans-serif\" fill=\"#14202a\" stroke=\"none\">€</text>",
 SCHULE:"<path d=\"M24 11C18 7 10 7 4 9v29c6-2 14-2 20 2 6-4 14-4 20-2V9c-6-2-14-2-20 2z\" class=\"f\"/><path d=\"M24 11v29\"/><path d=\"M10 16c4-.8 8 0 11 1.5M10 23c4-.8 8 0 11 1.5M38 16c-4-.8-8 0-11 1.5M38 23c-4-.8-8 0-11 1.5\" fill=\"none\"/>",
 SUCHT:"<rect x=\"12\" y=\"5\" width=\"6\" height=\"12\" rx=\"1.5\" fill=\"#fff\"/><rect x=\"7\" y=\"15\" width=\"16\" height=\"28\" rx=\"5\" class=\"f\"/><rect x=\"7\" y=\"26\" width=\"16\" height=\"9\" fill=\"#fff\"/><g transform=\"rotate(-38 36 30)\"><rect x=\"25\" y=\"24\" width=\"22\" height=\"12\" rx=\"6\" fill=\"#fff\"/><path d=\"M36 24h5a6 6 0 0 1 0 12h-5z\" class=\"f\"/></g>",
 RECHT:"<circle cx=\"24\" cy=\"24\" r=\"19\" class=\"f\"/><text x=\"24\" y=\"34\" text-anchor=\"middle\" font-size=\"28\" font-weight=\"800\" font-family=\"system-ui,Arial,sans-serif\" fill=\"#14202a\" stroke=\"none\">§</text>",
 LEBENSLAGE:"<path d=\"M5 36a19 19 0 0 1 38 0\" stroke=\"#e53935\" stroke-width=\"4.5\" fill=\"none\"/><path d=\"M11 36a13 13 0 0 1 26 0\" stroke=\"#fbc02d\" stroke-width=\"4.5\" fill=\"none\"/><path d=\"M17 36a7 7 0 0 1 14 0\" stroke=\"#1e88e5\" stroke-width=\"4.5\" fill=\"none\"/><path d=\"M2 42a4 4 0 0 1 2-7.5 5 5 0 0 1 9.5 0 4 4 0 0 1 .5 7.5zM34 42a4 4 0 0 1 .5-7.5 5 5 0 0 1 9.5 .5 4 4 0 0 1 2 7z\" fill=\"#fff\"/>"};
const P = '<circle cx="12" cy="8" r="3.5"/><path d="M5 20c0-4 3-6 7-6s7 2 7 6"/>';
const T = '<path d="M6 3h4l2 5-2.5 1.5a11 11 0 0 0 5 5L16 12l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 5a2 2 0 0 1 2-2z"/>';
const TYP = {pers:["Persönlich vor Ort", ic(P)], online:["Online / Telefon", ic(T)], beides:["Persönlich und online/telefonisch", ic(P)+ic(T)]};
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
// Verknuepfung von Telefon, Mail, Web, Instagram; Zeile fuer Zeile, damit Hinweise wie "WhatsApp/SMS" zur richtigen Nummer gehoeren
const RX = /(https?:\/\/[^\s<]+|www\.[^\s<]+)|([\w.+-]+@[\w-]+\.[\w.-]*\w)|(\+\d{2}(?:[ ()\/\-–]*\d+){3,8}|\b0\d{2,5}(?:[ \/\-–]\d+){1,6}|\b116 ?\d{3}\b)|(?<![\w.])@([\w.]{2,30})/g;
const lin = s => String(s ?? "").split("\n").map(line => {
  const wa = /whatsapp/i.test(line), sms = /\bsms\b/i.test(line), sig = /signal/i.test(line), insta = /instagram/i.test(line);
  return esc(line).replace(RX, (m, url, mail, tel, handle) => {
    if (url) { const t = url.replace(/[.,;)]+$/, ""); return `<a href="${t.startsWith("www") ? "https://" + t : t}" target="_blank" rel="noopener">${t}</a>${url.slice(t.length)}`; }
    if (mail) return `<a href="mailto:${mail}">${mail}</a>`;
    if (tel) {
      const digits = tel.replace(/\D/g, "");
      if (digits.length < 6 || (digits.length < 7 && !digits.startsWith("116"))) return m;
      const dial = digits.startsWith("116") ? digits : tel.trim().startsWith("+") ? "+" + digits : "+49" + digits.slice(1);
      let out = `<a href="tel:${dial}">${tel}</a>`;
      if (/^01[567]/.test(digits)) {   // Handynummer: Messenger-Hinweise der selben Zeile als eigene Links
        if (wa) out += ` <a class="mini" href="https://wa.me/${dial.slice(1)}" target="_blank" rel="noopener">WhatsApp</a>`;
        if (sms) out += ` <a class="mini" href="sms:${dial}">SMS</a>`;
        if (sig) out += ` <a class="mini" href="https://signal.me/#p/${dial}" target="_blank" rel="noopener">Signal</a>`;
      }
      return out;
    }
    return insta ? `<a href="https://www.instagram.com/${handle}" target="_blank" rel="noopener">@${handle}</a>` : m;
  });
}).join("\n");
const badge = a => `<span class="badge ${a.typ}">${TYP[a.typ][1]}${TYP[a.typ][0]}</span>` + (a.h24 ? '<span class="badge h24">24/7</span>' : "");
const TYPK = {pers:"Persönlich", online:"Online / Telefon", beides:"Persönlich + online"};
const sbadge = a => `<span class="badge ${a.typ}">${TYP[a.typ][1]}${TYPK[a.typ]}</span>` + (a.h24 ? '<span class="badge h24">24/7</span>' : "");
// Reihenfolge: zuerst Angebote im Landkreis, darin 24/7 zuerst, dann alphabetisch
const lokal = a => D.plz ? !!SEL && a.kreise.includes(SEL.kreis) : a.regional;
const sichtbar = () => !D.plz ? D.angebote : D.angebote.filter(a => a.kreise.includes("DE") || (SEL && a.kreise.includes(SEL.kreis)));
const ord = (a, b) => (lokal(b) - lokal(a)) || (b.h24 - a.h24) || a.name.localeCompare(b.name, "de");
const otile = (a, code) => `<li><a class="otile c-${code || a.kacheln[0]}" href="#/a/${a.id}">${tileIc(code || a.kacheln[0])}<strong>${esc(a.name)}</strong><span class="bd">${sbadge(a)}</span></a></li>`;
function grid(items, code) {
  const loc = items.filter(lokal).sort(ord), oth = items.filter(a => !lokal(a)).sort(ord);
  const g = l => `<ul class="otiles">${l.map(a => otile(a, code)).join("")}</ul>`;
  const luecke = D.plz && SEL && !D.angebote.some(a => a.kreise.includes(SEL.kreis))
    ? `<p class="note">Für ${esc(D.regionen[SEL.kreis])} liegen noch keine geprüften Angebote vor. Hier siehst du die bundesweiten Angebote.</p>` : "";
  return luecke + (!items.length ? "<p>Hier gibt es noch keine Angebote.</p>"
    : loc.length && oth.length ? `<h2>${D.plz ? "Bei dir vor Ort: " + esc(D.regionen[SEL.kreis]) : "Im Landkreis Tübingen"}</h2>${g(loc)}<h2>Überregional und online</h2>${g(oth)}` : g(loc.concat(oth)));
}
const PIN = '<path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>';
function ortBox(aendern) {
  if (!D.plz) return "";
  if (SEL && !aendern) return `<p class="ort">${ic(PIN)}<span><strong>${esc(SEL.plz)} ${esc(SEL.ort)}</strong> · ${esc(D.regionen[SEL.kreis])}</span><a href="#/ort">Ändern</a></p>`;
  return `<form id="pf" class="plzbox" autocomplete="off"><label for="plz">Wo bist du? Gib deine Postleitzahl ein, dann zeige ich dir Angebote in deiner Nähe.</label>
   <input id="plz" inputmode="numeric" pattern="[0-9]*" maxlength="5" autocomplete="postal-code" placeholder="z. B. 72074"><div id="pz" aria-live="polite"></div></form>`;
}
app.addEventListener("input", e => {
  if (e.target.id !== "plz") return;
  const v = e.target.value = e.target.value.replace(/\D/g, "").slice(0, 5), out = $("#pz"); out.innerHTML = "";
  if (v.length < 5) return;
  const t = D.plz[v];
  if (!t) { out.innerHTML = '<p class="note">Diese Postleitzahl kenne ich in Baden-Württemberg nicht. Bitte prüfe die Eingabe.</p>'; return; }
  const wahl = (ort, kreis) => { merke({plz: v, ort, kreis}); location.hash === "#/ort" ? (location.hash = "#/") : route(); };
  if (t.length === 1) return wahl(t[0][0], t[0][1]);
  out.innerHTML = `<p>Welcher Ort ist es?</p>` + t.map(([o, k], i) => `<button type="button" class="btn" data-i="${i}">${esc(o)} · ${esc(D.regionen[k])}</button>`).join("");
  out.onclick = ev => { const b = ev.target.closest("button[data-i]"); if (b) wahl(...t[+b.dataset.i]); };
});
function start(aendern) {
  lastCode = "";
  app.innerHTML = `<h1>Wobei brauchst du Unterstützung?</h1>${ortBox(aendern)}
   <div class="tiles">${D.kacheln.map(t => `<a class="tile ${t.code}" href="#/k/${t.code}">${tileIc(t.code)}<span>${esc(t.name)}</span></a>`).join("")}</div>`;
}
// Suchfeld fuer die Unterseiten (durchsucht immer alle Angebote)
const SEARCH = '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>';
const searchBox = (q = "") => `<form id="sf" role="search"><input id="q" name="q" type="search" value="${esc(q)}" placeholder="Suchen, z. B. lesbisch" aria-label="Suchbegriff"><button class="btn" aria-label="Suchen">${ic(SEARCH)}<span>Suchen</span></button></form>`;
app.addEventListener("submit", e => {
  if (e.target.id !== "sf") return; e.preventDefault();
  const q = e.target.q.value.trim(); if (q) location.hash = "#/s?q=" + encodeURIComponent(q);
});
function list(code) {
  const t = D.kacheln.find(k => k.code === code); if (!t) return start();
  lastCode = code;
  const extra = code === "SOFORT" ? '<p class="note notruf">Bei akuter Gefahr rufe den Notruf <a href="tel:112"><strong>112</strong></a> an.</p>'
    : code === "GEWALT" ? '<p class="note"><a class="btn" href="https://www.google.de" onclick="location.replace(this.href);return false">Seite schnell verlassen</a><br>Hinweis: Der Verlauf deines Browsers kann diese Seite weiterhin anzeigen.</p>' : "";
  app.innerHTML = `<h1>${esc(t.name)}</h1>${ortBox()}${extra}` + grid(sichtbar().filter(a => a.kacheln.includes(code)), code) + searchBox();
}
const norm = s => String(s).toLowerCase().replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").replace(/ß/g, "ss").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, " ");
// Treffer: Wortanfang; bei laengeren Woertern auch ohne die letzten 1-2 Buchstaben (Endungen wie "lesbische"); sehr kurze Woerter nur exakt
const has = (a, x) => x.length <= 2 ? a.idx.includes(" " + x + " ") : a.idx.includes(" " + x) || (x.length >= 6 && a.idx.includes(" " + x.slice(0, -1))) || (x.length >= 7 && a.idx.includes(" " + x.slice(0, -2)));
function search(q) {
  const w = norm(q).split(" ").filter(Boolean); lastCode = "";
  const hit = w.length ? sichtbar().filter(a => w.every(x => has(a, x))) : [];
  app.innerHTML = `<h1>Suche: „${esc(q)}“</h1>` + (hit.length ? grid(hit, "") : "<p>Dazu habe ich nichts gefunden. Probiere ein anderes Wort.</p>") + searchBox(q);
}
function detail(id) {
  const a = D.angebote.find(x => x.id === id); if (!a) return start();
  const row = (l, v, raw) => v ? `<dt>${l}</dt><dd>${raw ? lin(v) : esc(v)}</dd>` : "";
  const code = lastCode && a.kacheln.includes(lastCode) ? lastCode : a.kacheln[0];
  app.innerHTML = `<section class="detail c-${code}"><h1>${esc(a.name)}</h1><p>${badge(a)}</p>
   ${a.auto ? `<p class="note">ⓘ ${esc(a.auto)}</p>` : ""}
   ${a.typ === "pers" ? '<p class="note">Die Beratung findet vor Ort statt. Wie du den ersten Kontakt aufnimmst, steht unter „Erreichbarkeit“.</p>' : ""}
   <dl>${row("Wofür", a.kurz)}${row("Für wen", a.zielgruppe)}${row("Wo", a.gebiet)}${row("Erreichbarkeit", a.zeiten, 1)}${row("Kontakt", a.kontakt, 1)}${row("Mehr Informationen", a.text)}${row("Quelle zuletzt automatisch geprüft", a.geprueft)}</dl></section>`;
}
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
const HEART = '<path d="M12 21s-8-5.2-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 10c0 5.8-8 11-8 11z"/>';
function hope(k) {
  const h = app.querySelector("h1");
  if (h && MSG[k]) h.insertAdjacentHTML("afterend", `<p class="hope"><span class="hi">${ic(HEART)}</span><span>${esc(MSG[k])}</span></p>`);
}
function route() {
  const [path, qs] = location.hash.slice(1).split("?"), p = new URLSearchParams(qs || ""), s = path.split("/").filter(Boolean);
  ({k: () => list(s[1]), a: () => detail(s[1]), s: () => search(p.get("q") || ""), ort: () => start(true)}[s[0]] || (() => start()))();
  if (s[0] === "k" && D.kacheln.some(k => k.code === s[1])) hope(s[1]); else if (s[0] === "a" && D.angebote.some(a => a.id === s[1])) hope("offer");
  window.scrollTo(0, 0); app.focus();
}
Promise.all([fetch("data/angebote.json").then(r => r.json()),
  fetch("data/plz.json").then(r => r.ok ? r.json() : null).catch(() => null)]).then(([d, plz]) => {
  D = d; D.plz = plz; SEL = plz ? lade() : null;
  D.angebote.forEach(a => a.idx = " " + norm([a.name, a.stichworte, a.kurz, a.schlag, a.zielgruppe, a.traeger, a.gebiet, a.text, ...a.kacheln.map(c => D.kacheln.find(k => k.code === c).name)].join(" ")) + " ");
  $("#stand").textContent = `Datenstand: ${d.erzeugt}. Alle Angaben ohne Gewähr, bitte direkt beim Angebot prüfen.` + (plz ? " Postleitzahlen: GeoNames, CC BY 4.0." : "");
  addEventListener("hashchange", route); route();
}).catch(() => { app.innerHTML = "<p>Die Daten konnten nicht geladen werden. Bitte lade die Seite neu.</p>"; });
