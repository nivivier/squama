# Installer et mettre à jour les applications

[Retour au README](../README.md) · Téléchargements : [squama.app](https://squama.app/#telechargements)

Rien à installer avec la [version web](https://web.squama.app/). Pour l'héberger soi-même :
[Héberger la version web](heberger.md).

Les applications ne sont pas encore signées. Windows et macOS affichent donc un avertissement au premier
lancement ; il peut revenir après une mise à jour.

## Windows, installateur

**Installer** : lancer `Squama-windows-installation.exe`. Si Windows affiche « Windows a protégé votre
ordinateur », cliquer sur *Informations complémentaires*, puis *Exécuter quand même*. Par défaut, Squama s'installe
pour l'utilisateur seul, sans droits administrateur. Il s'ajoute au menu Démarrer et au menu « Ouvrir avec » des
fichiers `.py`.

**Mettre à jour** : lancer l'installateur de la nouvelle version, qui remplace l'ancienne.

**Désinstaller** : *Paramètres > Applications*.

### Déployer dans un établissement

Pour tous les utilisateurs du poste, dans `Program Files` (droits administrateur) :

```
Squama-windows-installation.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /ALLUSERS
```

Sans `/ALLUSERS`, l'installation se fait pour l'utilisateur courant. La même commande met à jour une version déjà
installée. Pour désinstaller :

```
"C:\Program Files\Squama\unins000.exe" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART
```

## Windows, version portable

**Installer** : clic droit sur `Squama-windows.zip` > *Propriétés* > cocher *Débloquer*, puis décompresser et lancer
`Squama.exe`. Si le zip n'a pas été débloqué, Windows peut afficher « Windows a protégé votre ordinateur » :
*Informations complémentaires*, puis *Exécuter quand même*.

**Mettre à jour** : fermer Squama, supprimer l'ancien dossier `Squama` et mettre le nouveau à la place. Ne pas y ranger
de programmes d'élèves : ils seraient supprimés avec lui.

**Sur un lecteur réseau** : garder `Squama.exe.config` à côté de `Squama.exe`. Sans lui, Windows refuse de charger une
partie de l'application (« Failed to resolve Python.Runtime.Loader.Initialize »). Si l'erreur persiste, le zip
n'avait pas été débloqué. Le démarrage est plus lent que depuis le disque de l'ordinateur.

## macOS

Il faut un Mac avec puce Apple (M1 ou plus récent).

**Installer** : décompresser `Squama-macos.zip` et glisser `Squama.app` dans Applications. L'ouvrir une fois : macOS
refuse. Aller ensuite dans *Réglages Système > Confidentialité et sécurité* et cliquer sur *Ouvrir quand même*.

**Mettre à jour** : quitter Squama, puis glisser la nouvelle `Squama.app` dans Applications et choisir *Remplacer*.

**Désinstaller** : mettre `Squama.app` à la corbeille.

## Linux

**Installer** : décompresser `Squama-linux.tar.gz` et lancer `Squama/Squama`. Le paquet WebKitGTK doit être installé
(`gir1.2-webkit2-4.1` sur Debian et Ubuntu ; il l'est déjà sur la plupart des bureaux GNOME). L'application est
construite sur Ubuntu 22.04 : une distribution plus ancienne risque de ne pas convenir.

**Mettre à jour** : fermer Squama et remplacer le dossier `Squama` par le nouveau.

## Vérification des mises à jour

Squama ne se met pas à jour tout seul. Une fois par jour au plus, l'application lit le numéro de la dernière version sur
`squama.app` et affiche une pastille orange si une version plus récente existe. Aucun identifiant n'est envoyé.

Pour désactiver cette vérification, fermer Squama et mettre `"verifier_mises_a_jour": false` dans le fichier de
réglages. S'il n'existe pas, le créer avec seulement `{ "verifier_mises_a_jour": false }`.

| Système | Fichier de réglages (un par utilisateur) |
|---|---|
| Windows | `%APPDATA%\Squama\parametres.json` |
| macOS | `~/Library/Application Support/Squama/parametres.json` |
| Linux | `~/.config/squama/parametres.json` |

Une mise à jour ne touche ni aux réglages ni aux programmes des élèves.

## Adresses à autoriser

Si le réseau de l'établissement filtre les sites :

- `web.squama.app` : version web ;
- `squama.app` : présentation et vérification des mises à jour ;
- `github.com` et `*.githubusercontent.com` : téléchargement des applications.
