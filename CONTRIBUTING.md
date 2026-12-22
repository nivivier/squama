# Contribuer

[Retour au README](README.md) · Bugs, idées et messages d'erreur mal expliqués :
[ouvrir un ticket](https://github.com/nivivier/squama/issues). Le code, les commentaires et l'interface sont en français.

## Lancer le projet

Il faut Python 3.10 ou plus récent.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py                    # lancer l'éditeur
.venv/bin/python -m unittest discover tests # lancer les tests
.venv/bin/python outils/apercu.py           # voir l'interface dans un navigateur (http://localhost:8765)
```

Version web : `.venv/bin/python outils/construire_web.py --servir` construit `dist/web/` et l'ouvre sur
http://localhost:8766 (sans `--servir`, produit seulement `dist/web/` et `dist/Squama-web.zip`).

`outils/apercu.py` remplace Python par une fausse API : pratique pour retoucher le style sans relancer l'application.
Avec `SQUAMA_DEBUG=1`, l'application ouvre les outils de développement du moteur web.

## Organisation du code

| Fichier | Rôle |
|---|---|
| `main.py` | Point d'entrée (éditeur, ou exécution d'un programme élève avec `--executer`) |
| `squama/interface.py` | Fenêtre pywebview et pont Python ↔ interface (fichiers, exécution, réglages) |
| `squama/ui/index.html` | Structure de l'interface |
| `squama/ui/style.css` | Apparence : couleurs des thèmes, adaptations Windows / macOS / Linux |
| `squama/ui/app.js` | Logique de l'interface : éditeur, console, complétion, raccourcis |
| `squama/ui/vendor/` | CodeMirror empaqueté et police JetBrains Mono (ne pas modifier à la main) |
| `squama/executeur.py` | Lance et arrête le programme élève dans un processus séparé |
| `squama/execution_eleve.py` | Code qui tourne dans ce processus séparé |
| `squama/erreurs.py` | **Traduction des erreurs en français** |
| `squama/parametres.py` | Lecture et écriture des réglages |
| `squama/fichiers.py` | Écriture sûre des fichiers |
| `squama/mises_a_jour.py` | Vérification quotidienne d'une nouvelle version |
| `squama/instance_unique.py` | Une seule fenêtre à la fois (Windows et Linux) |
| `squama/barre_titre_mac.py`, `barre_titre_windows.py`, `clic_droit.py`, `associations.py` | Adaptations à chaque système |
| `squama/ressources/` | Icônes de l'application (.icns, .ico, .png), générées par `outils/icones.py` |
| `web/` | Version web : `api-web.js` (remplace `interface.py`), `worker.js` et `execution_web.py` (exécution avec Pyodide), `sw.js`, `.htaccess` |
| `web/admin/` | Page de mise à jour de la version web, en PHP (voir [Héberger](docs/heberger.md#sécurité)) |
| `outils/construire_web.py` | Assemble la version web dans `dist/web/` (télécharge et vérifie Pyodide) |
| `outils/installateur_windows.iss` | Installateur Windows (Inno Setup) |
| `outils/video_erreur.mjs` | Enregistre la vidéo de démonstration du site (Chrome, Node et ffmpeg) |
| `exemples/` | Programme d'exemple |
| `tests/` | Tests (messages d'erreur, exécution, réglages…) |
| `interface_src/` | Sert uniquement à mettre à jour CodeMirror (`npm install && npm run build`) |

## Améliorer un message d'erreur

Tout se trouve dans `squama/erreurs.py` :

- erreurs de syntaxe : fonction `_expliquer_syntaxe()` ;
- `TypeError` et `ValueError` : listes `REGLES_TYPE` et `REGLES_VALEUR` (une expression régulière sur le message anglais de Python donne une explication et un conseil) ;
- autres erreurs : une fonction par type, déclarée dans `EXPLICATIONS`.

Ajouter un test dans `tests/test_erreurs.py` pour chaque nouveau cas.

## Construire l'application autonome

```bash
.venv/bin/pip install pyinstaller==6.22.3
.venv/bin/python build.py
```

Taille obtenue sous macOS : environ 40 Mo (20 Mo zippé).

Le résultat se trouve dans `dist/`. PyInstaller construit uniquement pour le système sur lequel il tourne. GitHub Actions (`.github/workflows/build.yml`) construit les versions Windows (installateur et zip), macOS, Linux et web : lancement manuel depuis l'onglet *Actions*, ou automatique en poussant une étiquette comme `v0.4.13`, qui crée aussi la *Release*.

## Changer l'icône

Le dessin est dans `outils/icones.py`. Après modification :

```bash
.venv/bin/pip install resvg-py pillow
.venv/bin/python outils/icones.py
```

Sur macOS, le script produit les trois formats. Sur les autres systèmes, il ne régénère pas `icone.icns`. Pense aussi à mettre à jour le petit logo de `squama/ui/index.html`.

## Ajouter un module externe (ex. pygame)

La bibliothèque standard est incluse, sauf quelques modules inutiles en classe (`EXCLUS` dans `build.py`). Pour un module externe, il suffit de l'installer (`pip install pygame`), puis de l'ajouter à `MODULES_SUPPLEMENTAIRES` dans `build.py`. Il faut aussi l'ajouter à `MODULES_CONNUS` dans `squama/interface.py` pour la complétion, et mettre à jour le conseil de `_module_introuvable` dans `erreurs.py`.
