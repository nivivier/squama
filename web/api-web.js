/* Squama (version web) — remplace la partie Python de l'application.
 *
 * L'interface (ui/app.js) est la même que dans l'application : elle appelle
 * `pywebview.api.nom_methode(...)`. Ici, ces méthodes sont écrites en JavaScript :
 *   - fichiers : fenêtres Ouvrir / Enregistrer du navigateur (ou import / téléchargement) ;
 *   - exécution : Python (Pyodide) dans un worker, voir worker.js ;
 *   - réglages et brouillon : stockés dans le navigateur (localStorage).
 *
 * Chaque onglet de l'interface désigne son fichier par une « référence » : ici une
 * clé (« f1 », « f2 »…) qui renvoie à la poignée du fichier donnée par le navigateur
 * (Chrome, Edge). Sans poignée (Firefox, Safari), la référence est null.
 *
 * Page intégrée dans un autre site (e/index.html, classe « integre ») : rien n'est gardé dans
 * le navigateur, Python ne se charge que quand on s'en sert, et le programme de départ peut
 * être donné dans l'adresse (…/e/#code=…).
 */
"use strict";

(function () {
  const RACINE = new URL(".", document.currentScript.src).href;  // la page intégrée est dans e/
  const INFOS_URL = RACINE + "infos-python.json";
  const DOSSIER_ELEVE = "/home/pyodide/eleve/";
  const CLE_REGLAGES = "squama.reglages";
  const CLE_BROUILLON = "squama.brouillon";
  const CLE_MISE_A_JOUR = "squama.mise_a_jour";  // {date, derniere} : une vérification par jour
  const DELAI_ARRET_FORCE = 1500; // ms avant de couper le worker si Python ne s'arrête pas

  const integre = document.body.classList.contains("integre");
  const partageOk = typeof SharedArrayBuffer !== "undefined" && self.crossOriginIsolated;
  let regles = null;    // défauts, choix et bornes des réglages (parametres.py, via infos-python.json)
  let infosSite = null; // infos-python.json : version de cette page, adresse de la dernière version…
  let reglages = null;
  const poignees = new Map();   // référence → fichier (Chrome, Edge) : on peut y réenregistrer
  let numeroPoignee = 0;
  let nomExecute = "sans_titre.py";
  let refsExecutees = {};      // nom du fichier dans Python → référence de l'onglet

  /* ---------------- Isolation (indispensable pour input() et Arrêter) ---------------- */
  // Le navigateur n'accepte la mémoire partagée que si la page est « isolée ».
  // Le fichier .htaccess s'en charge ; sinon, un service worker (sw.js) le fait.
  async function isoler() {
    if (integre || partageOk || !window.isSecureContext || !("serviceWorker" in navigator)) return true;
    try {
      await navigator.serviceWorker.register(RACINE + "sw.js");
      await navigator.serviceWorker.ready; // actif : il s'appliquera après le rechargement
      if (!navigator.serviceWorker.controller && !sessionStorage.getItem("squama.recharge")) {
        sessionStorage.setItem("squama.recharge", "1");
        location.reload();
        return false;
      }
    } catch (e) {
      console.warn("Service worker indisponible :", e);
    }
    return true;
  }

  /* ---------------- input() dans une page intégrée (voir sw.js) ---------------- */
  // Un navigateur n'isole pas une page affichée dans un autre site : pas de mémoire partagée.
  let canal = null;              // null : pas utilisé (mémoire partagée) ou pas possible
  let idPage = null;             // change avec chaque worker : pas de réponse à un ancien programme
  let reponses = [];             // lignes tapées, pas encore demandées par le programme
  let question = null;           // question en attente d'une réponse
  let derniere = { question: null, contenu: null };  // redonnée si la question est reposée
  let attendSaisie = false;

  async function ouvrirCanal() {
    if (partageOk) return;
    try {
      const sw = navigator.serviceWorker;
      const suivi = new Promise((ok) => { sw.addEventListener("controllerchange", ok, { once: true }); setTimeout(ok, 3000); });
      await sw.register(RACINE + "sw.js", { updateViaCache: "none" });
      const { active } = await sw.ready;
      if (!sw.controller) {
        active.postMessage("suivre");
        await suivi;
      }
      const c = new BroadcastChannel("squama-saisie");
      c.onmessage = ({ data }) => {
        if (!data.question || !data.question.startsWith(idPage + "-")) return;
        question = data.question;
        repondre();
      };
      canal = c;
    } catch (e) {  // stockage interdit dans les pages intégrées (réglage du navigateur)
      console.warn("input() indisponible dans cette page :", e);
    }
  }

  function repondre() {
    if (!canal || !question) return;
    if (question !== derniere.question) {
      if (!arrete && !reponses.length) return;
      derniere = { question, contenu: arrete ? { arret: true } : { ligne: reponses.shift() } };
      attendSaisie = false;
    }
    canal.postMessage({ reponseA: question, contenu: derniere.contenu });
    question = null;
  }

  // Page intégrée : Python (14 Mo) se charge au premier clic dans la page, pas avant.
  let preparation = null;
  function preparer() {
    if (!preparation) preparation = ouvrirCanal().then(creerWorker);
  }

  /* ---------------- Exécution ---------------- */
  let erreurChargement = null; // message si Python n'a pas pu démarrer
  let worker = null, pret = false, enAttente = null, enCours = false, arrete = false;
  // numero : exécution affichée par l'interface. occupe : le worker exécute encore un programme
  // (peut-être un ancien, en train de s'arrêter) : le suivant attend dans enAttente.
  let numero = 0, occupe = false, numeroWorker = 0;
  let partage = null, controle = null, donnees = null, interruption = null;
  const encodeur = new TextEncoder();

  function creerWorker() {
    pret = false;
    occupe = false;
    erreurChargement = null;
    if (partageOk && !partage) {
      partage = {
        controle: new SharedArrayBuffer(16),
        donnees: new SharedArrayBuffer(256 * 1024),
        interruption: new SharedArrayBuffer(1),
      };
      controle = new Int32Array(partage.controle);
      donnees = new Uint8Array(partage.donnees);
      interruption = new Uint8Array(partage.interruption);
    }
    worker = new Worker(RACINE + "worker.js", { type: "module" });
    worker.onmessage = (e) => recevoirDuWorker(e.data);
    worker.onerror = (e) => echec(e.message || "un fichier du site n'a pas pu être chargé");
    idPage = Math.random().toString(36).slice(2);
    question = null;
    worker.postMessage({ type: "init", partage, page: canal ? idPage : null });
  }

  function envoyerALInterface(evenements) {
    window.squama.recevoir(evenements);
  }

  function texteEtat(texte) {
    const etat = document.getElementById("etat");
    if (!etat || etat.hidden) return;
    etat.textContent = texte;
    etat.classList.toggle("chargement", !pret);
  }

  function finir(code) {
    if (!enCours) return;
    enCours = false;
    envoyerALInterface([["fin", { code, arrete }]]);
  }

  function messageEchec() {
    return "Python n'a pas pu démarrer dans le navigateur : " + erreurChargement + ".\n"
      + "Recharge la page. Si le problème continue, le site est peut-être mal installé "
      + "(voir « Version web » dans le README de Squama).\n";
  }

  // Une erreur au chargement arrive souvent avant le premier clic sur Exécuter :
  // on la garde pour l'afficher à ce moment-là au lieu d'attendre indéfiniment.
  function echec(message) {
    console.error("Squama :", message);
    if (!pret) erreurChargement = message;
    if (enCours) {
      enAttente = null;
      envoyerALInterface([["texte", pret ? "Erreur interne : " + message + "\n" : messageEchec()]]);
      finir(1);
    }
  }

  function recevoirDuWorker(m) {
    if (m.type === "pret") {
      pret = true;
      lancerEnAttente();
    } else if (m.type === "texte") {
      if (m.numero === numero && enCours && !arrete) envoyerALInterface([["texte", m.texte]]);
      if (controle) { Atomics.sub(controle, 2, 1); Atomics.notify(controle, 2); }
    } else if (m.type === "erreur") {
      if (m.numero !== numero || !enCours || arrete) return;
      const info = m.info;
      info.fichierCourant = info.fichier === DOSSIER_ELEVE + nomExecute;
      if (!info.fichierCourant && info.fichier) {
        info.nomFichier = info.fichier.split("/").pop();
        if (info.fichier.startsWith(DOSSIER_ELEVE)) info.refFichier = refsExecutees[info.nomFichier];
      }
      envoyerALInterface([["erreur", info]]);
    } else if (m.type === "fichiers") {
      // Fichiers ouverts dans d'autres onglets que le programme a modifiés (open(..., "w")).
      if (m.numero !== numero) return;
      envoyerALInterface([["fichiers", Object.entries(m.fichiers).map(
        ([nom, contenu]) => ({ nom, ref: refsExecutees[nom], contenu }))]]);
    } else if (m.type === "attente") {
      attendSaisie = m.numero === numero && !reponses.length;
    } else if (m.type === "sansSaisie") {
      if (m.numero !== numero) return;
      if (integre) {
        envoyerALInterface([["texte", "\n[input() ne peut pas fonctionner dans cette page : le navigateur l'empêche. "
          + "Ouvre Squama en entier pour lancer ce programme : " + RACINE + "]\n"]]);
        return;
      }
      envoyerALInterface([["texte",
        "\n[input() ne peut pas fonctionner ici : le site n'est pas réglé pour (fichier .htaccess de Squama) "
        + "ou le navigateur est trop ancien. Le programme s'arrête.]\n"]]);
    } else if (m.type === "fin") {
      occupe = false;
      if (m.numero === numero) finir(m.code);  // sinon : fin d'un ancien programme, arrêté
      lancerEnAttente();
    } else if (m.type === "echec") {
      echec(m.message);
    }
  }

  function nomPourPython(n) {
    return /^[^/\\]+\.py$/i.test(n || "") ? n : "sans_titre.py";
  }

  function lancerEnAttente() {
    if (!enAttente || !pret || occupe) return;
    const a = enAttente;
    enAttente = null;
    texteEtat("En cours");
    lancer(a);
  }

  function lancer(demande) {
    occupe = true;
    demande.numero = numeroWorker = numero;
    reponses = [];
    question = null;
    attendSaisie = false;
    if (controle) {
      Atomics.store(controle, 0, 0);
      Atomics.store(controle, 2, 0);
      interruption[0] = 0;
    }
    worker.postMessage(Object.assign({ type: "executer" }, demande));
  }

  /* ---------------- Fichiers ---------------- */
  /* Comme _lire_fichier (interface.py) : tabulations → 4 espaces dans un programme seulement. */
  function nettoyer(texte, nomFichier) {
    texte = texte.replace(/^﻿/, "").replace(/\r\n?/g, "\n");
    return /\.py$/i.test(nomFichier) ? texte.replace(/\t/g, "    ") : texte;
  }

  function avecExtension(n) {
    return /\.py$/i.test(n) ? n : n + ".py";
  }

  const TYPES = [{ description: "Programmes Python", accept: { "text/x-python": [".py"] } }];
  const annule = (e) => e && e.name === "AbortError";

  function choisirFichierClassique() {
    return new Promise((resoudre) => {
      const champ = document.createElement("input");
      champ.type = "file";
      champ.accept = ".py,text/x-python,text/plain";
      champ.onchange = () => resoudre(champ.files[0] || null);
      champ.addEventListener("cancel", () => resoudre(null));
      champ.click();
    });
  }

  function telecharger(nomFichier, contenu) {
    const lien = document.createElement("a");
    lien.href = URL.createObjectURL(new Blob([contenu], { type: "text/x-python;charset=utf-8" }));
    lien.download = nomFichier;
    document.body.appendChild(lien);
    lien.click();
    lien.remove();
    setTimeout(() => URL.revokeObjectURL(lien.href), 10000);
  }

  async function ecrireDans(p, contenu) {
    const flux = await p.createWritable();
    await flux.write(contenu);
    await flux.close();
  }

  /* ---------------- Réglages et brouillon ---------------- */
  function lireReglages() {
    reprendreAnciennesCles();
    let lus = {};
    try { lus = JSON.parse(localStorage.getItem(CLE_REGLAGES) || "{}") || {}; } catch (e) { /* illisible */ }
    if (lus.theme === "squamata") lus.theme = "squama";  // thème renommé avec l'application
    return valider(lus);
  }

  /* L'application s'appelait Squamata : ses réglages, son brouillon… sont repris une fois. */
  function reprendreAnciennesCles() {
    try {
      for (const cle of [CLE_REGLAGES, CLE_BROUILLON, CLE_MISE_A_JOUR]) {
        const ancienne = cle.replace(/^squama\./, "squamata.");
        const valeur = localStorage.getItem(ancienne);
        if (valeur !== null && localStorage.getItem(cle) === null) localStorage.setItem(cle, valeur);
      }
    } catch (e) { /* stockage interdit : rien à reprendre */ }
  }

  /* Mêmes règles que parametres.charger() : une valeur invalide reprend sa valeur par défaut. */
  function valider(lus) {
    const { defauts, choix, limites } = regles;
    const r = {};
    for (const [cle, defaut] of Object.entries(defauts)) {
      const v = lus[cle];
      if (choix[cle]) r[cle] = choix[cle].includes(v) ? v : defaut;
      else {
        const [min, max] = limites[cle];
        const n = Number.isInteger(defaut) ? Math.round(+v) : +v;
        r[cle] = Number.isFinite(n) && v !== null && v !== "" ? Math.max(min, Math.min(max, n)) : defaut;
      }
    }
    return r;
  }

  // Le travail en cours (tous les onglets) est gardé dans le navigateur :
  // un rechargement de page ne le perd pas.
  let dernierBrouillon = null;
  function sauverBrouillon() {
    const lire = window.squama && window.squama.etatOnglets;
    if (!lire) return;
    const etat = lire();
    // Rien de nouveau ici : ne pas écraser ce qu'une autre fenêtre de Squama a gardé depuis
    // (un lien reçu s'ouvre souvent dans une deuxième fenêtre).
    const texte = JSON.stringify(etat);
    if (texte === dernierBrouillon) return;
    dernierBrouillon = texte;
    const vide = etat.onglets.length === 1 && !etat.onglets[0].contenu && !etat.onglets[0].aUnFichier;
    try {
      if (vide) localStorage.removeItem(CLE_BROUILLON);
      else localStorage.setItem(CLE_BROUILLON, texte);
    } catch (e) { /* stockage plein ou interdit : tant pis */ }
  }

  function lireBrouillon() {
    try {
      const b = JSON.parse(localStorage.getItem(CLE_BROUILLON) || "null");
      if (b && typeof b.contenu === "string") {  // brouillon d'une version sans onglets
        return { actif: 0, onglets: [{ nom: b.nom || "sans titre", contenu: b.contenu, aUnFichier: false }] };
      }
      return b && Array.isArray(b.onglets) ? b : null;
    } catch (e) {
      return null;
    }
  }

  async function trouverPoignee(p) {
    for (const [ref, autre] of poignees) {
      try { if (await autre.isSameEntry(p)) return ref; } catch (e) { /* ignorée */ }
    }
    return null;
  }

  async function memoriserPoignee(p) {
    const deja = await trouverPoignee(p);
    if (deja) return deja;
    const ref = "f" + (++numeroPoignee);
    poignees.set(ref, p);
    return ref;
  }

  /* Numéros de version : comme mises_a_jour.py (« 0.3.12 » → [0, 3, 12]). */
  function numeroVersion(v) {
    return typeof v === "string" && /^\d+(\.\d+){0,3}$/.test(v.trim()) ? v.trim().split(".").map(Number) : null;
  }
  function plusRecente(derniere, actuelle) {
    const a = numeroVersion(derniere), b = numeroVersion(actuelle);
    if (!a || !b) return false;
    for (let i = 0; i < Math.max(a.length, b.length); i++) {
      if (i >= a.length) return false;  // « 1.0 » avant « 1.0.1 », comme les tuples de Python
      if (i >= b.length) return true;
      if (a[i] !== b[i]) return a[i] > b[i];
    }
    return false;
  }

  function plateforme() {
    const p = (navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || "";
    if (/mac|iphone|ipad/i.test(p)) return "mac";
    if (/win/i.test(p)) return "windows";
    return "linux";
  }

  /* Programme contenu dans l'adresse. Après le #, il n'est pas envoyé au serveur.
       #code=print(%22Bonjour%22)  le programme en clair (pages intégrées, écrit à la main) ;
       #p=…                        {nom, code} compressé, fait par « Partager » (lienDePartage, app.js).
     Le lien peut venir de n'importe qui : on n'en garde que deux textes, jamais du HTML, le nom est
     nettoyé, la taille limitée, et le programme n'est jamais lancé tout seul.
     Renvoie null (pas de programme), {nom, contenu, ref} ou {erreur}. */
  async function programmeDeLAdresse() {
    const m = location.hash.match(/^#(code|p)=(.+)$/);
    if (!m) return null;
    try {
      let nom = "programme.py", code;
      if (m[1] === "code") code = decodeURIComponent(m[2]);
      else {
        const lu = JSON.parse(await decompresser(m[2]));
        code = lu.code;
        nom = nomRecu(lu.nom);
      }
      if (typeof code !== "string") throw new Error("pas de programme");
      if (code.length > infosSite.tailleMaxFichier) throw new Error("trop long");
      return code ? { nom, contenu: nettoyer(code, nom), ref: null } : null;
    } catch (e) {
      return { erreur: "Ce lien est incomplet ou abîmé : redemande-le à la personne qui te l'a envoyé." };
    }
  }

  /* Seulement un nom de fichier Python : pas de dossier, ni de caractères invisibles ou qui
     changent le sens de lecture (qui feraient passer un nom pour un autre). */
  function nomRecu(nom) {
    const propre = typeof nom === "string"
      ? nom.normalize("NFC").replace(/[^\p{L}\p{M}\p{N} _.()-]/gu, "").replace(/^[ .]+/, "").replace(/\.py$/i, "").slice(0, 60).trim() : "";
    return (propre || "programme") + ".py";
  }

  /* Base64 (variante pour les adresses) → texte décompressé. On s'arrête dès que le résultat est
     trop gros : quelques Ko bien choisis peuvent se décompresser en plusieurs Go. */
  async function decompresser(texte) {
    const octets = Uint8Array.from(atob(texte.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
    const lecteur = new Blob([octets]).stream().pipeThrough(new DecompressionStream("deflate-raw")).getReader();
    const morceaux = [];
    let taille = 0;
    for (;;) {
      const { done, value } = await lecteur.read();
      if (done) break;
      taille += value.length;
      if (taille > infosSite.tailleMaxFichier) { lecteur.cancel().catch(() => {}); throw new Error("trop long"); }
      morceaux.push(value);
    }
    return new TextDecoder("utf-8", { fatal: true }).decode(await new Blob(morceaux).arrayBuffer());
  }

  /* Page entière : le programme reçu s'ouvre dans un nouvel onglet, à côté du travail en cours. Il
     quitte l'adresse (recharger la page ne l'ouvre pas une deuxième fois). */
  async function prendreProgrammeRecu() {
    const recu = await programmeDeLAdresse();
    if (/^#(code|p)=/.test(location.hash)) window.history.replaceState(null, "", location.pathname + location.search);
    return recu;
  }
  // Lien collé dans l'adresse d'une page déjà ouverte : le navigateur ne la recharge pas.
  if (!integre) addEventListener("hashchange", async () => {
    if (!infosSite || !window.squama) return;
    const recu = await prendreProgrammeRecu();
    if (recu) window.squama.recevoirProgramme(recu);
  });

  /* ---------------- L'API vue par l'interface ---------------- */
  const api = {
    async demarrer() {
      if (!(await isoler())) return new Promise(() => {}); // la page se recharge
      const infos = await (await fetch(INFOS_URL, { cache: "no-cache" })).json(); // revérifié : jamais une ancienne version
      regles = infos.reglages;
      infosSite = infos;
      if (integre) {
        // Aucun réglage ni brouillon : chaque affichage repart du programme donné par la page.
        reglages = valider({});
        for (const type of ["pointerdown", "keydown", "focusin"]) addEventListener(type, preparer, { once: true, capture: true });
        const recu = await programmeDeLAdresse();
        return Object.assign(infos, {
          reglages, integre, plateforme: plateforme(),
          onglets: recu && !recu.erreur ? [recu] : [],
        });
      }
      reglages = lireReglages();
      creerWorker();
      setInterval(sauverBrouillon, 3000);
      addEventListener("pagehide", sauverBrouillon);
      addEventListener("beforeunload", sauverBrouillon);
      // Les poignées de fichiers ne survivent pas au rechargement : les onglets
      // reviennent sans fichier (« Enregistrer » demandera où enregistrer).
      const brouillon = lireBrouillon();
      return Object.assign(infos, {
        reglages,
        plateforme: plateforme(),
        // Firefox, Safari : pas de fenêtre « Enregistrer sous », seulement un téléchargement,
        // comme « Enregistrer ». L'interface retire alors ce choix, qui n'apporterait rien.
        enregistrerSous: !!window.showSaveFilePicker,
        onglets: brouillon ? brouillon.onglets.map((o) => ({
          nom: o.nom || "sans titre", contenu: String(o.contenu || ""), ref: null,
          aUnFichier: !!o.aUnFichier, enregistre: o.enregistre != null ? String(o.enregistre) : null,
        })) : [],
        ongletActif: brouillon ? brouillon.actif : 0,
        recu: await prendreProgrammeRecu(),
      });
    },

    signaler_modification(modifie, titre) {
      if (titre) document.title = titre + " — Squama";
    },

    async ouvrir() {
      let fichier = null, ref = null;
      try {
        if (window.showOpenFilePicker) {
          const [p] = await showOpenFilePicker({ types: TYPES, multiple: false });
          fichier = await p.getFile();
          ref = await memoriserPoignee(p);
        } else {
          fichier = await choisirFichierClassique();
        }
      } catch (e) {
        if (annule(e)) return null;
        return { erreur: "Impossible d'ouvrir le fichier : " + e.message };
      }
      if (!fichier) return null;
      const max = infosSite.tailleMaxFichier;  // parametres.py, via infos-python.json
      if (fichier.size > max) {
        return { erreur: "« " + fichier.name + " » est trop gros pour être un programme Python (plus de "
          + Math.floor(max / 2 ** 20) + " Mo)." };
      }
      return { nom: fichier.name, contenu: nettoyer(await fichier.text(), fichier.name), ref };
    },

    async enregistrer(ref, contenu) {
      const p = ref && poignees.get(ref);
      if (!p) return api.enregistrer_sous(ref, contenu);
      try {
        await ecrireDans(p, contenu);
      } catch (e) {
        return { erreur: "Impossible d'enregistrer « " + p.name + " » : " + e.message };
      }
      setTimeout(sauverBrouillon, 0);
      return { nom: p.name, ref };
    },

    async enregistrer_sous(ref, contenu) {
      const ancien = ref && poignees.get(ref);
      const nomActuel = window.squama && window.squama.etatOnglets
        ? (window.squama.etatOnglets().onglets.find((o) => o.ref === ref) || {}).nom : null;
      const propose = ancien ? ancien.name
        : nomActuel && nomActuel !== "sans titre" ? avecExtension(nomActuel) : "mon_programme.py";
      let resultat;
      if (window.showSaveFilePicker) {
        try {
          const p = await showSaveFilePicker({ suggestedName: propose, types: TYPES });
          await ecrireDans(p, contenu);
          resultat = { nom: p.name, ref: await memoriserPoignee(p) };
        } catch (e) {
          if (annule(e)) return null;
          return { erreur: "Impossible d'enregistrer : " + e.message };
        }
      } else {
        // Firefox, Safari : le fichier va dans le dossier Téléchargements.
        // On ne sait pas si l'élève valide ou annule la fenêtre du navigateur qui peut
        // s'ouvrir : pas de coche « enregistré » (telecharge).
        telecharger(propose, contenu);
        resultat = { nom: propose, ref: null, telecharge: true };
      }
      setTimeout(sauverBrouillon, 0);
      return resultat;
    },

    executer(ref, contenu, nom) {
      // Les autres onglets vont aussi sur le disque de Python : le programme peut les importer
      // (outils.py) ou les ouvrir (open("donnees.txt")), et ses modifications reviennent dans
      // les onglets à la fin (voir « fichiers » plus haut).
      nomExecute = nomPourPython(nom);
      refsExecutees = {};
      const autres = {};
      const etat = window.squama && window.squama.etatOnglets ? window.squama.etatOnglets() : { onglets: [] };
      for (const o of etat.onglets) {
        if (o.nom === nom || !/^[^/\\]+\.[^/\\.]+$/.test(o.nom) || o.nom === nomExecute) continue;
        autres[o.nom] = o.contenu;
        if (o.ref) refsExecutees[o.nom] = o.ref;
      }
      const demande = { source: contenu, nom: nomExecute, autres: JSON.stringify(autres) };
      numero++;
      enCours = true;
      arrete = false;
      if (integre) preparer();
      if (pret && !occupe) lancer(demande);
      else if (erreurChargement) {
        setTimeout(() => { envoyerALInterface([["texte", messageEchec()]]); finir(1); }, 0);
      } else {
        enAttente = demande;  // Python se charge, ou l'ancien programme s'arrête
        if (!pret) setTimeout(() => { if (enAttente !== null) texteEtat("Chargement de Python…"); }, 0);
      }
      if (!integre) sauverBrouillon();
      return { nom: nom || "sans titre", enregistre: false };
    },

    envoyer(ligne) {
      if (canal) { reponses.push(String(ligne)); repondre(); }
      if (!controle) return;
      const octets = encodeur.encode(String(ligne)).slice(0, donnees.length);
      donnees.set(octets);
      Atomics.store(controle, 1, octets.length);
      Atomics.store(controle, 0, 1);
      Atomics.notify(controle, 0);
    },

    arreter() {
      if (!enCours) return;
      arrete = true;
      if (enAttente !== null) { enAttente = null; finir(-9); return; }
      if (controle) {
        interruption[0] = 2;                     // Python lève KeyboardInterrupt
        Atomics.store(controle, 0, 2);           // réveille un input() en attente
        Atomics.notify(controle, 0);
        Atomics.store(controle, 2, 0);           // débloque un print() en attente
        Atomics.notify(controle, 2);
      }
      // Page intégrée : un input() en attente s'arrête proprement ; sinon on coupe le worker.
      const enSaisie = !!canal && attendSaisie;
      if (enSaisie) repondre();
      // Si Python ne répond pas (calcul dans du code non Python), on coupe le worker.
      // (Le programme suivant, s'il y en a un, attend dans enAttente et démarre ensuite.)
      const arrete_ = numeroWorker;
      setTimeout(() => {
        if (!occupe || numeroWorker !== arrete_) return;
        worker.terminate();
        creerWorker();
        if (numero === arrete_) finir(-9);
      }, controle || enSaisie ? DELAI_ARRET_FORCE : 0);
    },

    /* Comme l'application : le site qui héberge cette page n'est pas forcément à jour.
       On lit la dernière version publiée sur le site officiel, au plus une fois par jour. */
    async mise_a_jour() {
      const verifier = reglages.verifier_mises_a_jour !== false;
      let memo = {};
      try { memo = JSON.parse(localStorage.getItem(CLE_MISE_A_JOUR) || "{}") || {}; } catch (e) { /* illisible */ }
      const aujourdhui = new Date().toLocaleDateString("sv");  // AAAA-MM-JJ, jour local
      if (verifier && memo.date !== aujourdhui) {
        try {
          const r = await fetch(infosSite.urlVersion, { cache: "no-cache", credentials: "omit" });
          const v = r.ok ? (await r.json()).version : null;
          if (numeroVersion(v)) {
            memo = { date: aujourdhui, derniere: v };
            try { localStorage.setItem(CLE_MISE_A_JOUR, JSON.stringify(memo)); } catch (e) { /* tant pis */ }
          }
        } catch (e) { /* pas de réseau, site injoignable : on réessaiera au prochain chargement */ }
      }
      const derniere = verifier && numeroVersion(memo.derniere) ? memo.derniere : null;
      return { actuelle: infosSite.version, derniere, plusRecente: plusRecente(derniere, infosSite.version) };
    },

    changer_reglages(changements) {
      reglages = valider(Object.assign({}, reglages, changements));
      if (integre) return reglages;
      try {
        localStorage.setItem(CLE_REGLAGES, JSON.stringify(reglages));
      } catch (e) { /* stockage interdit (navigation privée…) : réglages pour cette visite seulement */ }
      return reglages;
    },

    quitter() {},
  };

  if (integre) delete api.mise_a_jour;
  window.pywebview = { api };
})();
