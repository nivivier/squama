# Héberger la version web

[Retour au README](../README.md) · Squama est déjà en ligne sur [web.squama.app](https://web.squama.app/) : l'héberger
soi-même est facultatif.

La même interface, dans le navigateur : Python tourne sur l'ordinateur de l'élève grâce à
[Pyodide](https://pyodide.org/) (Python compilé pour le web). Le serveur ne fait que livrer
des fichiers : un **hébergement mutualisé** suffit, sans base de données (PHP ne sert
qu'à la page d'administration, facultative).

## Installer

Décompresser `Squama-web.zip` et envoyer tout son contenu
(y compris le fichier caché `.htaccess`) dans un dossier du site, par FTP par exemple.
L'adresse du dossier ouvre directement Squama.

- Le fichier `.htaccess` (serveurs Apache, le cas de la plupart des mutualisés) ajoute deux
  en-têtes indispensables à `input()` et au bouton Arrêter. Sur un autre serveur, il faut ajouter
  ces en-têtes à toutes les réponses :
  `Cross-Origin-Opener-Policy: same-origin` et `Cross-Origin-Embedder-Policy: require-corp`.
  Sans eux, `sw.js` essaie de les ajouter lui-même (site en HTTPS obligatoire).
- Il ajoute aussi à `worker.js` un en-tête `Content-Security-Policy` : le programme de l'élève ne
  peut rien envoyer à un autre site (par exemple le contenu des autres onglets). À reprendre aussi
  sur un autre serveur, surtout si l'on ouvre des programmes reçus par un lien.
- Le site doit être servi en **HTTPS** (ou `localhost`).
- Premier chargement : environ 14 Mo (Python), ensuite gardé en cache par le navigateur.

Pour les versions suivantes, voir [Mettre à jour](#mettre-à-jour-admin).

## Mettre à jour (`/admin`)

La page `admin/` du site (par exemple `https://web.squama.app/admin/`) installe la dernière version publiée
sur GitHub en un clic, et peut remettre la précédente. Il faut PHP 7.4 ou plus, avec les extensions `curl`,
`zip` et `mbstring`, et le droit d'écrire dans le dossier du site.

### Première utilisation

La page est inactive tant que ce n'est pas fait.

1. Ouvrir `admin/` et choisir un mot de passe de 12 caractères au moins, qui ne sert nulle part ailleurs.
2. La page affiche une ligne à enregistrer dans un fichier `mot-de-passe.php`. Elle contient l'empreinte du
   mot de passe, pas le mot de passe lui-même.
3. Déposer ce fichier par FTP dans le dossier `admin/`, puis recharger la page. Il doit rester en ligne.

### Installer une version, revenir en arrière

La page compare la version du site avec la dernière publiée (elle interroge GitHub
toutes les 10 minutes au plus). Taper le mot de passe, puis « Installer ». Si un fichier ne peut pas être
remplacé, l'ancienne version est remise.

**Revenir en arrière** : la version remplacée est gardée sur le serveur, une seule à la fois.

### Fichiers à envoyer par FTP

La page ne remplace jamais `admin/index.php` ni les `.htaccess`, qui agissent
sur le serveur lui-même : un compte GitHub piraté ne suffit donc pas pour en prendre le contrôle. Quand l'un
d'eux a changé, elle le signale ; le prendre dans `Squama-web.zip`.

**À ne pas effacer** par FTP : `admin/mot-de-passe.php` et `admin/donnees/` (version précédente, essais de mot
de passe). Ils n'existent que sur le serveur, pas dans `Squama-web.zip`.

### Dépannage

| Problème | Solution |
|---|---|
| Mot de passe oublié ou à changer | Supprimer `admin/mot-de-passe.php` par FTP, puis refaire la première utilisation. |
| « Demande refusée » | Attendre quelques secondes et recharger : le navigateur utilisait encore un ancien fichier. |
| « Trop de mots de passe faux » | Attendre 15 minutes (5 essais par adresse), ou une heure si beaucoup d'essais viennent d'ailleurs. |
| « Le serveur n'a pas le droit… » | Donner à PHP le droit d'écrire dans le dossier du site et dans `admin/`. |
| « L'installation s'est arrêtée au milieu » | La relancer. Si elle échoue encore, envoyer le contenu de `Squama-web.zip` par FTP. |
| Pas de PHP sur le serveur | Supprimer le dossier `admin/` et mettre à jour par FTP. |

### Sécurité

À garder en tête avant de modifier `web/admin/index.php` :

- Un programme Python lancé dans Squama tourne sur le même site que cette page. Le mot de passe est donc demandé
  à chaque action, sans session ni cookie, et les demandes qui ne sont pas une vraie visite sont refusées.
- L'archive vient toujours de ce dépôt, et son empreinte SHA-256 est comparée à celle donnée par GitHub.
- Seuls des types de fichiers connus sont acceptés, jamais de `.php`. La page ne contient aucun JavaScript.

## Différences avec l'application

- pas de `turtle` ni de `tkinter` (un message l'explique à l'élève) ;
- Ouvrir / Enregistrer : vraies fenêtres de fichiers dans Chrome et Edge ; dans Firefox et Safari,
  Ouvrir importe un fichier et Enregistrer le télécharge ;
- les onglets ouverts sont gardés dans le navigateur : recharger la page ne les perd pas ;
- certains raccourcis du navigateur ne peuvent pas être remplacés (ex. Ctrl/Cmd+N ouvre une fenêtre,
  Ctrl/Cmd+W ferme la page : on ferme un onglet de fichier avec sa croix) ;
- un programme peut importer les autres fichiers ouverts dans des onglets (`import outils`).
