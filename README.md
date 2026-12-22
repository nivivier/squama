<h1><a href="https://squama.app/"><img src="docs/logo-squama.png" alt="Squama" width="300"></a></h1>

Un éditeur Python **simple**, **léger** et **en français**, pour apprendre à programmer dans l'enseignement secondaire.

- **[Essayer dans le navigateur](https://web.squama.app/)**, sans rien installer
- [Présentation](https://squama.app/) et [page pour les enseignants](https://squama.app/enseignants.html)
  (quelle version choisir, limites, vie privée)

![L'interface de Squama : le programme à gauche avec la ligne fautive surlignée, la console à droite avec l'erreur expliquée en français et un conseil](docs/interface.png)

## Ce qu'il fait

- Messages d'erreur expliqués en français, avec la ligne surlignée et un conseil
- Exécuter (F5) et Arrêter, avec une console où `input()` fonctionne
- Coloration, numéros de ligne, indentation automatique, complétion simple (après 2 lettres, ou Ctrl+Espace)
- Plusieurs fichiers ouverts, en onglets ou en colonne ; un programme peut importer les autres
- Rechercher et remplacer (Ctrl/Cmd+F), commenter des lignes (Ctrl/Cmd+/)
- Partage d'un programme par un lien, et [intégration dans une page web](docs/integrer.md)
- Plein écran et taille du texte réglable (Ctrl/Cmd + et −), pratiques au vidéoprojecteur
- Apparence automatique, claire, sombre, fantaisie ou Squama

Squama est encore en développement : des bugs restent possibles.
[Les signaler](https://github.com/nivivier/squama/issues) aide beaucoup.

## Télécharger

| Système | Téléchargement |
|---|---|
| Windows 10 / 11 (64 bits) | [Installateur](https://github.com/nivivier/squama/releases/latest/download/Squama-windows-installation.exe) ou [version portable](https://github.com/nivivier/squama/releases/latest/download/Squama-windows.zip) (zip) |
| macOS (puce Apple, M1 ou plus récent) | [Squama-macos.zip](https://github.com/nivivier/squama/releases/latest/download/Squama-macos.zip) |
| Linux (64 bits, avec WebKitGTK) | [Squama-linux.tar.gz](https://github.com/nivivier/squama/releases/latest/download/Squama-linux.tar.gz) |
| Site web à héberger | [Squama-web.zip](https://github.com/nivivier/squama/releases/latest/download/Squama-web.zip) |

Les applications ne sont pas encore signées : Windows et macOS affichent un avertissement au premier lancement.
[Installer Squama](docs/installer.md) explique comment l'ouvrir. Les versions précédentes sont dans les
[*Releases*](https://github.com/nivivier/squama/releases).

## Documentation

| Page | Contenu |
|---|---|
| [Installer et mettre à jour les applications](docs/installer.md) | Windows, macOS, Linux, déploiement dans un établissement |
| [Héberger la version web](docs/heberger.md) | Installation sur un hébergement, mises à jour avec `/admin`, dépannage |
| [Intégrer et partager](docs/integrer.md) | Squama dans une page web, liens de partage |
| [Contribuer](CONTRIBUTING.md) | Lancer le projet, organisation du code, messages d'erreur, construction |

## Licence

Squama est sous [licence MIT](LICENSE). Il contient d'autres logiciels libres, chacun sous sa propre licence :
[liste et licences](docs/licences.md).
