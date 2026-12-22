# Intégrer et partager

[Retour au README](../README.md) · La [page pour les enseignants](https://squama.app/enseignants.html#integrer) prépare le
code à coller, avec un programme de départ.

## Dans une page web

Pour un cours en ligne, un blog… Le dossier `e/` n'affiche que l'éditeur,
le bouton Exécuter / Arrêter et la console.

```html
<iframe src="https://web.squama.app/e/#code=print(%22Bonjour%22)" title="Éditeur Python Squama"
        width="100%" height="420" style="border: 1px solid #ccc; border-radius: 8px" loading="lazy"></iframe>
```

- `#code=…` (facultatif) : le programme de départ, encodé avec `encodeURIComponent`.
- Pour obtenir ce code avec le programme affiché : flèche à droite d'Enregistrer >
  « Intégrer dans une page web », ou l'icône `<>` en bas à droite de l'éditeur intégré.
- Python n'est chargé qu'au premier clic dans l'éditeur. Rien n'est enregistré : recharger la page
  remet le programme de départ.
- `input()` y passe par `sw.js`, car un navigateur n'isole pas une page affichée dans un autre site.
- Sur un autre hébergement, c'est aussi l'adresse de Squama suivie de `e/`.

## Partager un programme par un lien

Flèche à droite d'Enregistrer > « Partager par un lien ». Le lien contient le programme
affiché, compressé, après le `#` (`#p=…`) ; il n'est donc jamais envoyé au serveur. Il s'ouvre dans la
version web, dans un nouvel onglet, et n'est jamais exécuté tout seul. `#code=…` y est accepté aussi.
