// Service Worker: macht Wegweiser Hilfe installierbar und offline nutzbar.
// Strategie: immer zuerst das Netz (damit neue Daten sofort ankommen), bei fehlender Verbindung der gespeicherte Stand.
// Bei Änderungen an dieser Datei VERSION erhöhen.
const VERSION = "wegweiser-v1";
const DATEIEN = ["./", "index.html", "app.js", "style.css", "impressum.html", "datenschutz.html",
  "data/angebote.json", "data/plz.json", "manifest.webmanifest",
  "icons/icon-192.png", "icons/icon-512.png", "icons/icon-maskable-512.png", "icons/apple-touch-icon.png", "icons/favicon-32.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(DATEIEN)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET" || new URL(req.url).origin !== location.origin) return;  // fremde Seiten, tel:, mailto: nicht anfassen
  e.respondWith(
    fetch(req).then(res => {
      if (res.ok) { const kopie = res.clone(); caches.open(VERSION).then(c => c.put(req, kopie)); }
      return res;
    }).catch(() => caches.match(req, {ignoreSearch: true}).then(r => r || (req.mode === "navigate" ? caches.match("index.html") : Response.error())))
  );
});
