/* Squama (version web) — service worker de secours.
 *
 * input() et le bouton Arrêter ont besoin que la page soit « isolée » (en-têtes
 * Cross-Origin-Opener-Policy et Cross-Origin-Embedder-Policy). Le fichier .htaccess
 * les ajoute sur un serveur Apache ; si l'hébergeur ne le permet pas, ce service
 * worker les ajoute lui-même à chaque fichier du site.
 *
 * Page intégrée dans un autre site (e/index.html) : l'isolation est impossible, quels que
 * soient les en-têtes. input() passe alors par ici : le worker Python demande « saisie-squama »
 * et reste bloqué jusqu'à la réponse, que la page donne par un BroadcastChannel.
 */
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));

// Page chargée sans service worker (premier affichage, rechargement forcé) : elle demande à être suivie.
self.addEventListener("message", (e) => { if (e.data === "suivre") e.waitUntil(self.clients.claim()); });

// Le navigateur coupe un service worker qui répond trop tard : après ce délai, réponse vide (204),
// et le worker Python repose la même question.
const ATTENTE_MAX = 20000;
function attendreReponse(question) {
  return new Promise((resoudre) => {
    const canal = new BroadcastChannel("squama-saisie");
    const finir = (reponse) => { clearTimeout(minuteur); canal.close(); resoudre(reponse); };
    const minuteur = setTimeout(() => finir(new Response(null, { status: 204 })), ATTENTE_MAX);
    canal.onmessage = (e) => {
      if (e.data.reponseA === question) finir(new Response(JSON.stringify(e.data.contenu)));
    };
    canal.postMessage({ question });
  });
}

self.addEventListener("fetch", (e) => {
  const requete = e.request;
  if (requete.cache === "only-if-cached" && requete.mode !== "same-origin") return;
  const url = new URL(requete.url);
  if (url.origin !== self.location.origin) return;
  // Page d'administration : jamais relayée ici, et refusée aux programmes (elle les refuse aussi).
  if (url.pathname.startsWith(new URL("admin", self.registration.scope).pathname)) {
    if (requete.mode !== "navigate") e.respondWith(new Response(null, { status: 403 }));
    return;
  }
  if (url.pathname.endsWith("/saisie-squama")) {
    e.respondWith(attendreReponse(url.searchParams.get("question")));
    return;
  }
  e.respondWith(fetch(requete).then((reponse) => {
    if (reponse.status === 0) return reponse;
    const entetes = new Headers(reponse.headers);
    entetes.set("Cross-Origin-Opener-Policy", "same-origin");
    entetes.set("Cross-Origin-Embedder-Policy", "require-corp");
    entetes.set("Cross-Origin-Resource-Policy", "same-origin");
    // Le programme de l'élève ne peut rien envoyer à un autre site (voir .htaccess).
    if (url.pathname.endsWith("/worker.js")) {
      entetes.set("Content-Security-Policy", "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; connect-src 'self'");
    }
    return new Response(reponse.body, { status: reponse.status, statusText: reponse.statusText, headers: entetes });
  }));
});
