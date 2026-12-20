/* Squama (version web) — exécution des programmes Python dans un « worker ».
 *
 * Le worker tourne à côté de la page : un programme long ou une boucle infinie
 * ne fige pas l'interface. Python vient de Pyodide (dossier pyodide/).
 *
 * Mémoire partagée avec la page (si le navigateur l'autorise, voir api-web.js) :
 *   controle[0] : état de la saisie (0 = rien, 1 = réponse prête, 2 = arrêt demandé)
 *   controle[1] : longueur de la réponse (en octets, dans « donnees »)
 *   controle[2] : nombre de paquets de texte envoyés mais pas encore affichés
 *   interruption[0] = 2 : demande à Python de s'arrêter (KeyboardInterrupt)
 * Sans mémoire partagée, dans une page intégrée à un autre site : input() passe par le
 * service worker (voir sw.js) ; « page » identifie alors la page dans les questions.
 */
import { loadPyodide } from "./pyodide/pyodide.mjs";

const INTERVALLE_ENVOI = 30;      // ms entre deux paquets de texte
const TAILLE_MAX_PAQUET = 20000;  // caractères
const PAQUETS_EN_ATTENTE_MAX = 3; // au-delà, Python attend que la page ait affiché

let pyodide = null;
let executer = null;
let controle = null, donnees = null;
let page = null, numeroQuestion = 0;
const PAUSE_SANS_PARTAGE = 60;    // ms entre deux gros paquets quand la page ne peut pas dire « attends »
let tampon = "", dernierEnvoi = 0;
let numero = 0; // numéro de l'exécution en cours, joint à chaque message (voir api-web.js)
const decodeur = new TextDecoder();

function envoyerTexte() {
  if (!tampon) return;
  if (controle) {
    // La page n'affiche pas aussi vite qu'une boucle peut écrire : on attend un peu.
    while (Atomics.load(controle, 2) >= PAQUETS_EN_ATTENTE_MAX) {
      Atomics.wait(controle, 2, Atomics.load(controle, 2), 50);
      if (Atomics.load(controle, 0) === 2) break;
    }
    Atomics.add(controle, 2, 1);
  }
  postMessage({ type: "texte", texte: tampon, numero });
  tampon = "";
  dernierEnvoi = Date.now();
}

function ecrire(texte) {
  tampon += texte;
  if (!controle && tampon.length >= TAILLE_MAX_PAQUET) {
    while (Date.now() - dernierEnvoi < PAUSE_SANS_PARTAGE); // boucle infinie de print : la page doit suivre
  }
  if (tampon.length >= TAILLE_MAX_PAQUET || Date.now() - dernierEnvoi >= INTERVALLE_ENVOI) envoyerTexte();
}

function lireLigne() {
  envoyerTexte();
  if (!controle) {
    const reponse = page ? demanderAuServiceWorker() : null;
    if (reponse) return reponse.arret ? undefined : reponse.ligne;
    postMessage({ type: "sansSaisie", numero });
    return undefined; // devient None en Python (null deviendrait « jsnull »)
  }
  postMessage({ type: "attente", numero });
  Atomics.wait(controle, 0, 0);
  const etat = Atomics.load(controle, 0);
  const longueur = Atomics.load(controle, 1);
  Atomics.store(controle, 0, 0);
  if (etat === 2) return undefined; // « Arrêter » : None en Python
  return decodeur.decode(donnees.slice(0, longueur));
}

/* Requête synchrone : Python attend ici, sans figer la page. null si ce n'est pas possible. */
function demanderAuServiceWorker() {
  postMessage({ type: "attente", numero });
  const adresse = new URL("saisie-squama", import.meta.url);
  adresse.searchParams.set("question", page + "-" + (++numeroQuestion));
  try {
    for (;;) {
      const requete = new XMLHttpRequest();
      requete.open("GET", adresse.href, false);
      requete.send();
      if (requete.status === 200) return JSON.parse(requete.responseText);
      if (requete.status !== 204) return null; // 204 : pas encore de réponse, on redemande
    }
  } catch (e) {
    return null;
  }
}

async function demarrer(message) {
  page = message.page || null;
  if (message.partage) {
    controle = new Int32Array(message.partage.controle);
    donnees = new Uint8Array(message.partage.donnees);
  }
  pyodide = await loadPyodide({ indexURL: new URL("./pyodide/", import.meta.url).href });
  if (message.partage) pyodide.setInterruptBuffer(new Uint8Array(message.partage.interruption));
  const sortieBrute = { write: (o) => { ecrire(decodeur.decode(o)); return o.length; } };
  pyodide.setStdout(sortieBrute);
  pyodide.setStderr(sortieBrute);

  // Les fichiers Python de Squama (dont les explications d'erreur) vont sur le disque virtuel.
  // (dans python.json, car beaucoup d'hébergeurs refusent d'envoyer des fichiers .py)
  const reponse = await fetch(new URL("python.json", import.meta.url), { cache: "no-cache" }); // revérifié : jamais une ancienne version
  if (!reponse.ok) throw new Error("le fichier python.json est introuvable (erreur " + reponse.status + ")");
  const FS = pyodide.FS;
  FS.mkdirTree("/home/pyodide/squama");
  for (const [nom, texte] of Object.entries(await reponse.json())) {
    FS.writeFile("/home/pyodide/" + nom, texte);
  }
  pyodide.runPython("import sys; sys.path.insert(0, '/home/pyodide')");
  executer = pyodide.pyimport("execution_web").executer;
  // Prépare les explications d'erreur dès maintenant (première erreur plus rapide).
  pyodide.runPython("import squama.erreurs");
  postMessage({ type: "pret", python: pyodide.runPython("import sys; sys.version.split()[0]") });
}

function lancer(message) {
  numero = message.numero;
  tampon = "";
  dernierEnvoi = Date.now();
  let code = 1;
  try {
    code = executer(message.source, message.nom, message.autres || "{}", ecrire, lireLigne,
                    (info) => { envoyerTexte(); postMessage({ type: "erreur", info: JSON.parse(info), numero }); },
                    (fichiers) => postMessage({ type: "fichiers", fichiers: JSON.parse(fichiers), numero }));
  } catch (e) {
    ecrire("\n" + String(e) + "\n");
  }
  envoyerTexte();
  postMessage({ type: "fin", code, numero });
}

onmessage = async (e) => {
  const message = e.data;
  try {
    if (message.type === "init") await demarrer(message);
    else if (message.type === "executer") lancer(message);
  } catch (err) {
    postMessage({ type: "echec", message: String(err && err.message || err) });
  }
};
