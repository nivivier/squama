<?php
/* Squama (version web) — page d'administration : installer la dernière version publiée.
 *
 * Inactive tant que le fichier mot-de-passe.php n'a pas été déposé par FTP dans ce dossier.
 *
 * Règles de sécurité, à garder si cette page change :
 *  - Un programme Python d'élève s'exécute sur ce même site et peut y envoyer des requêtes
 *    (module js). Donc : aucune session ni cookie, le mot de passe est demandé à chaque action, et
 *    seule une vraie visite du navigateur est acceptée (en-têtes Sec-Fetch-*, qu'aucun programme
 *    ne peut falsifier dans un navigateur).
 *  - Aucun JavaScript ici, et tout texte affiché passe par h().
 *  - L'archive vient toujours du dépôt officiel : aucune adresse ni aucun nom de fichier n'est
 *    lu dans la requête. Son empreinte doit être celle que donne GitHub.
 *  - Jamais de fichier .php ni .htaccess écrit sur le site : même une fausse version publiée ne
 *    pourrait pas exécuter de code sur le serveur. Ces fichiers-là se remplacent par FTP.
 */
declare(strict_types=1);

const DEPOT = 'nivivier/squama';
const URL_API = 'https://api.github.com/repos/' . DEPOT . '/releases?per_page=10';
const URL_ARCHIVE = 'https://github.com/' . DEPOT . '/releases/download/v%s/Squama-web.zip';
const NOM_ARCHIVE = 'Squama-web.zip';
const PROTOCOLES = 2;  // CURLPROTO_HTTPS : jamais de http, même après une redirection

const TAILLE_MAX_ARCHIVE = 40 * 1024 * 1024;
const TAILLE_MAX_SITE = 100 * 1024 * 1024;
const FICHIERS_MAX = 400;
const EXTENSIONS = 'html|css|js|mjs|json|wasm|zip|woff2|txt|svg|png|ico';
const INDISPENSABLES = ['index.html', 'e/index.html', 'app.js', 'api-web.js', 'worker.js', 'sw.js',
                        'style.css', 'python.json', 'infos-python.json'];
const MANUELS = ['.htaccess', 'e/.htaccess', 'admin/.htaccess', 'admin/index.php'];  // par FTP

const ESSAIS_ADRESSE = 5;      // mots de passe faux par adresse…
const DUREE_ADRESSE = 900;     // … en 15 minutes
const ESSAIS_TOUS = 60;        // et au total…
const DUREE_TOUS = 3600;       // … en une heure
const DUREE_CACHE = 600;       // GitHub : une question toutes les 10 minutes au plus
const MOT_DE_PASSE_MIN = 12;
const MOT_DE_PASSE_MAX = 72;   // octets : bcrypt ignore la suite

const RACINE = __DIR__ . '/..';
const DONNEES = __DIR__ . '/donnees';
const GARDE = "<?php exit; ?>\n";  // un fichier de données ouvert dans un navigateur reste vide

const LOGO = 'M21.879 11.305C22.209 11.089 22.528 10.63 22.659 10.329C22.79 10.027 22.703 9.76 22.663 9.495C22.624 9.23 22.529 8.98 22.421 8.738C22.313 8.497 22.173 8.263 22.017 8.045C21.861 7.828 21.679 7.622 21.486 7.434C21.293 7.247 21.078 7.076 20.857 6.923C20.636 6.77 20.398 6.634 20.158 6.514C19.918 6.394 19.67 6.286 19.418 6.202C19.165 6.117 18.904 6.06 18.644 6.007C18.385 5.953 18.124 5.907 17.863 5.879C17.602 5.851 17.339 5.838 17.078 5.838C16.818 5.837 16.558 5.852 16.302 5.875C16.046 5.897 15.793 5.933 15.542 5.972C15.292 6.012 15.046 6.06 14.801 6.111C14.557 6.163 14.316 6.22 14.076 6.282C13.836 6.344 13.598 6.41 13.361 6.485C13.124 6.56 12.889 6.64 12.656 6.731C12.423 6.823 12.191 6.922 11.963 7.035C11.736 7.148 11.51 7.271 11.292 7.408C11.073 7.545 10.858 7.695 10.652 7.859C10.447 8.023 10.246 8.201 10.059 8.393C9.872 8.586 9.693 8.792 9.531 9.012C9.368 9.231 9.216 9.465 9.084 9.71C8.952 9.954 8.834 10.213 8.739 10.479C8.644 10.745 8.566 11.024 8.513 11.307C8.461 11.59 8.428 11.883 8.423 12.177C8.418 12.47 8.437 12.772 8.483 13.067C8.53 13.362 8.604 13.661 8.702 13.947C8.8 14.232 8.928 14.515 9.073 14.779C9.219 15.042 9.392 15.296 9.576 15.529C9.759 15.762 9.964 15.978 10.173 16.175C10.382 16.372 10.605 16.549 10.827 16.711C11.05 16.873 11.28 17.015 11.507 17.146C11.735 17.277 11.965 17.391 12.191 17.497C12.418 17.603 12.644 17.695 12.867 17.782C13.09 17.868 13.312 17.944 13.53 18.016C13.748 18.087 13.964 18.151 14.177 18.212C14.39 18.273 14.6 18.327 14.808 18.381C15.015 18.434 15.22 18.483 15.421 18.531C15.623 18.579 15.821 18.624 16.016 18.669C16.211 18.715 16.403 18.758 16.591 18.802C16.778 18.846 16.962 18.89 17.14 18.935C17.318 18.98 17.492 19.025 17.657 19.072C17.823 19.119 17.984 19.166 18.134 19.216C18.284 19.266 18.428 19.317 18.559 19.369C18.691 19.421 18.813 19.475 18.922 19.529C19.032 19.582 19.13 19.637 19.217 19.691C19.303 19.746 19.377 19.8 19.442 19.855C19.507 19.91 19.561 19.964 19.607 20.021C19.654 20.079 19.692 20.137 19.723 20.201C19.754 20.264 19.778 20.331 19.794 20.403C19.81 20.476 19.82 20.553 19.82 20.634C19.821 20.715 19.814 20.801 19.797 20.887C19.78 20.974 19.755 21.065 19.72 21.154C19.684 21.244 19.64 21.335 19.586 21.425C19.532 21.515 19.468 21.605 19.395 21.694C19.321 21.782 19.238 21.87 19.145 21.956C19.053 22.041 18.95 22.126 18.839 22.207C18.728 22.288 18.607 22.367 18.48 22.442C18.352 22.517 18.215 22.589 18.073 22.656C17.931 22.724 17.781 22.787 17.627 22.845C17.473 22.904 17.312 22.957 17.148 23.005C16.985 23.053 16.817 23.096 16.646 23.132C16.476 23.169 16.302 23.2 16.127 23.225C15.952 23.25 15.775 23.268 15.596 23.28C15.418 23.293 15.237 23.299 15.056 23.298C14.875 23.297 14.693 23.29 14.51 23.276C14.327 23.263 14.143 23.242 13.959 23.216C13.775 23.189 13.59 23.156 13.405 23.117C13.22 23.078 13.035 23.032 12.85 22.981C12.666 22.93 12.481 22.873 12.297 22.811C12.114 22.749 11.93 22.681 11.748 22.609C11.566 22.536 11.384 22.458 11.204 22.376C11.024 22.293 10.844 22.206 10.666 22.114C10.489 22.023 10.312 21.927 10.137 21.827C9.962 21.728 9.788 21.624 9.615 21.517C9.443 21.41 9.272 21.298 9.102 21.185C8.932 21.071 8.764 20.954 8.597 20.835C8.429 20.716 8.249 20.583 8.097 20.471C7.944 20.359 7.765 20.225 7.682 20.163L7.6 20.1L7.665 20.181C7.731 20.261 7.874 20.434 7.997 20.58C8.12 20.726 8.265 20.898 8.402 21.055C8.539 21.213 8.677 21.369 8.819 21.523C8.96 21.677 9.104 21.83 9.252 21.98C9.399 22.13 9.55 22.278 9.704 22.423C9.858 22.568 10.016 22.71 10.177 22.849C10.338 22.988 10.503 23.125 10.671 23.257C10.84 23.389 11.012 23.519 11.188 23.643C11.364 23.768 11.544 23.89 11.728 24.006C11.913 24.122 12.101 24.235 12.293 24.341C12.485 24.448 12.681 24.55 12.881 24.646C13.082 24.742 13.286 24.833 13.494 24.916C13.702 25 13.915 25.077 14.13 25.147C14.346 25.217 14.565 25.281 14.787 25.336C15.009 25.391 15.235 25.439 15.462 25.478C15.69 25.518 15.92 25.549 16.151 25.572C16.383 25.595 16.616 25.61 16.851 25.615C17.086 25.621 17.323 25.618 17.56 25.604C17.798 25.591 18.037 25.568 18.276 25.533C18.516 25.498 18.757 25.453 18.996 25.394C19.236 25.334 19.477 25.263 19.715 25.174C19.952 25.086 20.19 24.984 20.421 24.863C20.652 24.743 20.881 24.606 21.099 24.45C21.316 24.295 21.53 24.121 21.727 23.929C21.924 23.738 22.112 23.527 22.28 23.301C22.447 23.076 22.601 22.831 22.731 22.576C22.86 22.32 22.972 22.048 23.056 21.769C23.139 21.49 23.201 21.196 23.233 20.902C23.265 20.608 23.27 20.302 23.245 20.003C23.22 19.703 23.165 19.397 23.082 19.106C23 18.814 22.884 18.523 22.749 18.253C22.613 17.983 22.446 17.723 22.268 17.485C22.09 17.248 21.887 17.027 21.681 16.828C21.475 16.628 21.252 16.449 21.032 16.286C20.811 16.122 20.582 15.98 20.357 15.847C20.132 15.715 19.904 15.601 19.681 15.493C19.457 15.385 19.234 15.291 19.015 15.201C18.795 15.111 18.578 15.031 18.364 14.955C18.15 14.878 17.939 14.808 17.731 14.74C17.522 14.673 17.317 14.61 17.114 14.549C16.912 14.487 16.712 14.429 16.516 14.372C16.319 14.315 16.125 14.26 15.936 14.205C15.746 14.15 15.559 14.097 15.378 14.043C15.196 13.99 15.017 13.937 14.845 13.883C14.673 13.83 14.504 13.776 14.344 13.722C14.183 13.668 14.027 13.613 13.881 13.558C13.735 13.502 13.595 13.446 13.466 13.389C13.337 13.333 13.216 13.276 13.106 13.219C12.996 13.162 12.897 13.104 12.806 13.047C12.716 12.99 12.637 12.934 12.565 12.876C12.493 12.818 12.43 12.761 12.374 12.7C12.317 12.639 12.268 12.577 12.225 12.509C12.181 12.441 12.144 12.369 12.112 12.29C12.081 12.212 12.056 12.127 12.038 12.037C12.021 11.948 12.01 11.851 12.008 11.752C12.007 11.652 12.013 11.547 12.028 11.442C12.044 11.336 12.069 11.227 12.104 11.119C12.139 11.012 12.183 10.903 12.238 10.796C12.293 10.69 12.357 10.583 12.431 10.481C12.506 10.379 12.59 10.278 12.684 10.183C12.777 10.088 12.881 9.995 12.992 9.91C13.103 9.824 13.224 9.742 13.351 9.669C13.478 9.596 13.613 9.528 13.753 9.47C13.894 9.412 14.041 9.361 14.191 9.322C14.341 9.283 14.498 9.253 14.654 9.237C14.81 9.22 14.97 9.215 15.128 9.222C15.285 9.229 15.444 9.25 15.598 9.28C15.752 9.31 15.904 9.353 16.052 9.401C16.199 9.449 16.342 9.507 16.481 9.568C16.62 9.628 16.755 9.695 16.886 9.762C17.018 9.828 17.145 9.899 17.271 9.969C17.398 10.038 17.524 10.109 17.645 10.18C17.766 10.252 17.882 10.324 17.997 10.399C18.112 10.474 18.221 10.554 18.335 10.629C18.449 10.704 18.56 10.777 18.68 10.847C18.799 10.918 18.92 10.984 19.052 11.052C19.185 11.119 19.32 11.185 19.476 11.253C19.632 11.32 19.787 11.394 19.988 11.456C20.188 11.519 20.366 11.653 20.681 11.628C20.996 11.603 21.549 11.522 21.879 11.305Z';  // le S de Squama
const ICONE = 'data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAxMDI0IDEwMjQiIHdpZHRoPSIxMDI0IiBoZWlnaHQ9IjEwMjQiPgogIDxkZWZzPgogICAgPGxpbmVhckdyYWRpZW50IGlkPSJmb25kIiB4MT0iMCIgeTE9IjAiIHgyPSIxIiB5Mj0iMSI+CiAgICAgIDxzdG9wIG9mZnNldD0iMCIgc3RvcC1jb2xvcj0iIzNlZTBhMSIvPjxzdG9wIG9mZnNldD0iMSIgc3RvcC1jb2xvcj0iIzA3ODRiNSIvPgogICAgPC9saW5lYXJHcmFkaWVudD4KICAgIDxsaW5lYXJHcmFkaWVudCBpZD0icmVmbGV0IiB4MT0iMCIgeTE9IjAiIHgyPSIwIiB5Mj0iMSI+CiAgICAgIDxzdG9wIG9mZnNldD0iMCIgc3RvcC1jb2xvcj0iI2ZmZmZmZiIgc3RvcC1vcGFjaXR5PSIwLjIyIi8+PHN0b3Agb2Zmc2V0PSIwLjUiIHN0b3AtY29sb3I9IiNmZmZmZmYiIHN0b3Atb3BhY2l0eT0iMCIvPgogICAgPC9saW5lYXJHcmFkaWVudD4KICAgIAogIDwvZGVmcz4KICA8ZyA+CiAgICA8cmVjdCB4PSIwIiB5PSIwIiB3aWR0aD0iMTAyNCIgaGVpZ2h0PSIxMDI0IiByeD0iMjMwLjQiIGZpbGw9InVybCgjZm9uZCkiLz4KICAgIDxyZWN0IHg9IjAiIHk9IjAiIHdpZHRoPSIxMDI0IiBoZWlnaHQ9IjEwMjQiIHJ4PSIyMzAuNCIgZmlsbD0idXJsKCNyZWZsZXQpIi8+CiAgPC9nPgogIDxnIHRyYW5zZm9ybT0idHJhbnNsYXRlKDAgMCkgc2NhbGUoMzIuMCkiPgogIDxkZWZzPjxmaWx0ZXIgaWQ9InBvcnRlIiB4PSItMjAlIiB5PSItMjAlIiB3aWR0aD0iMTQwJSIgaGVpZ2h0PSIxNDAlIj48ZmVEcm9wU2hhZG93IGR4PSIwIiBkeT0iMC4zMiIgc3RkRGV2aWF0aW9uPSIwLjM1IiBmbG9vZC1jb2xvcj0iIzA0MzQyYyIgZmxvb2Qtb3BhY2l0eT0iMC4xNiIvPjwvZmlsdGVyPjwvZGVmcz48ZGVmcz48bGluZWFyR3JhZGllbnQgaWQ9Im1vZGVsZSIgeDE9IjAiIHkxPSIwIiB4Mj0iMCIgeTI9IjEiPjxzdG9wIG9mZnNldD0iMCIgc3RvcC1jb2xvcj0iI2ZmZiIvPjxzdG9wIG9mZnNldD0iMSIgc3RvcC1jb2xvcj0iI2Q5ZjNlYyIvPjwvbGluZWFyR3JhZGllbnQ+PC9kZWZzPjxkZWZzPjxtYXNrIGlkPSJvZWlsIiBtYXNrVW5pdHM9InVzZXJTcGFjZU9uVXNlIiB4PSIwIiB5PSIwIiB3aWR0aD0iMzIiIGhlaWdodD0iMzIiPjxyZWN0IHdpZHRoPSIzMiIgaGVpZ2h0PSIzMiIgZmlsbD0iI2ZmZiIvPjxjaXJjbGUgY3g9IjIwLjI5MyIgY3k9IjguMjYxIiByPSIxLjA1IiBmaWxsPSIjMDAwIi8+PC9tYXNrPjwvZGVmcz48ZyB0cmFuc2Zvcm09InRyYW5zbGF0ZSguMiAuOCkiIG1hc2s9InVybCgjb2VpbCkiPjxwYXRoIGZpbHRlcj0idXJsKCNwb3J0ZSkiIGQ9Ik0yMS44NzkgMTEuMzA1QzIyLjIwOSAxMS4wODkgMjIuNTI4IDEwLjYzIDIyLjY1OSAxMC4zMjlDMjIuNzkgMTAuMDI3IDIyLjcwMyA5Ljc2IDIyLjY2MyA5LjQ5NUMyMi42MjQgOS4yMyAyMi41MjkgOC45OCAyMi40MjEgOC43MzhDMjIuMzEzIDguNDk3IDIyLjE3MyA4LjI2MyAyMi4wMTcgOC4wNDVDMjEuODYxIDcuODI4IDIxLjY3OSA3LjYyMiAyMS40ODYgNy40MzRDMjEuMjkzIDcuMjQ3IDIxLjA3OCA3LjA3NiAyMC44NTcgNi45MjNDMjAuNjM2IDYuNzcgMjAuMzk4IDYuNjM0IDIwLjE1OCA2LjUxNEMxOS45MTggNi4zOTQgMTkuNjcgNi4yODYgMTkuNDE4IDYuMjAyQzE5LjE2NSA2LjExNyAxOC45MDQgNi4wNiAxOC42NDQgNi4wMDdDMTguMzg1IDUuOTUzIDE4LjEyNCA1LjkwNyAxNy44NjMgNS44NzlDMTcuNjAyIDUuODUxIDE3LjMzOSA1LjgzOCAxNy4wNzggNS44MzhDMTYuODE4IDUuODM3IDE2LjU1OCA1Ljg1MiAxNi4zMDIgNS44NzVDMTYuMDQ2IDUuODk3IDE1Ljc5MyA1LjkzMyAxNS41NDIgNS45NzJDMTUuMjkyIDYuMDEyIDE1LjA0NiA2LjA2IDE0LjgwMSA2LjExMUMxNC41NTcgNi4xNjMgMTQuMzE2IDYuMjIgMTQuMDc2IDYuMjgyQzEzLjgzNiA2LjM0NCAxMy41OTggNi40MSAxMy4zNjEgNi40ODVDMTMuMTI0IDYuNTYgMTIuODg5IDYuNjQgMTIuNjU2IDYuNzMxQzEyLjQyMyA2LjgyMyAxMi4xOTEgNi45MjIgMTEuOTYzIDcuMDM1QzExLjczNiA3LjE0OCAxMS41MSA3LjI3MSAxMS4yOTIgNy40MDhDMTEuMDczIDcuNTQ1IDEwLjg1OCA3LjY5NSAxMC42NTIgNy44NTlDMTAuNDQ3IDguMDIzIDEwLjI0NiA4LjIwMSAxMC4wNTkgOC4zOTNDOS44NzIgOC41ODYgOS42OTMgOC43OTIgOS41MzEgOS4wMTJDOS4zNjggOS4yMzEgOS4yMTYgOS40NjUgOS4wODQgOS43MUM4Ljk1MiA5Ljk1NCA4LjgzNCAxMC4yMTMgOC43MzkgMTAuNDc5QzguNjQ0IDEwLjc0NSA4LjU2NiAxMS4wMjQgOC41MTMgMTEuMzA3QzguNDYxIDExLjU5IDguNDI4IDExLjg4MyA4LjQyMyAxMi4xNzdDOC40MTggMTIuNDcgOC40MzcgMTIuNzcyIDguNDgzIDEzLjA2N0M4LjUzIDEzLjM2MiA4LjYwNCAxMy42NjEgOC43MDIgMTMuOTQ3QzguOCAxNC4yMzIgOC45MjggMTQuNTE1IDkuMDczIDE0Ljc3OUM5LjIxOSAxNS4wNDIgOS4zOTIgMTUuMjk2IDkuNTc2IDE1LjUyOUM5Ljc1OSAxNS43NjIgOS45NjQgMTUuOTc4IDEwLjE3MyAxNi4xNzVDMTAuMzgyIDE2LjM3MiAxMC42MDUgMTYuNTQ5IDEwLjgyNyAxNi43MTFDMTEuMDUgMTYuODczIDExLjI4IDE3LjAxNSAxMS41MDcgMTcuMTQ2QzExLjczNSAxNy4yNzcgMTEuOTY1IDE3LjM5MSAxMi4xOTEgMTcuNDk3QzEyLjQxOCAxNy42MDMgMTIuNjQ0IDE3LjY5NSAxMi44NjcgMTcuNzgyQzEzLjA5IDE3Ljg2OCAxMy4zMTIgMTcuOTQ0IDEzLjUzIDE4LjAxNkMxMy43NDggMTguMDg3IDEzLjk2NCAxOC4xNTEgMTQuMTc3IDE4LjIxMkMxNC4zOSAxOC4yNzMgMTQuNiAxOC4zMjcgMTQuODA4IDE4LjM4MUMxNS4wMTUgMTguNDM0IDE1LjIyIDE4LjQ4MyAxNS40MjEgMTguNTMxQzE1LjYyMyAxOC41NzkgMTUuODIxIDE4LjYyNCAxNi4wMTYgMTguNjY5QzE2LjIxMSAxOC43MTUgMTYuNDAzIDE4Ljc1OCAxNi41OTEgMTguODAyQzE2Ljc3OCAxOC44NDYgMTYuOTYyIDE4Ljg5IDE3LjE0IDE4LjkzNUMxNy4zMTggMTguOTggMTcuNDkyIDE5LjAyNSAxNy42NTcgMTkuMDcyQzE3LjgyMyAxOS4xMTkgMTcuOTg0IDE5LjE2NiAxOC4xMzQgMTkuMjE2QzE4LjI4NCAxOS4yNjYgMTguNDI4IDE5LjMxNyAxOC41NTkgMTkuMzY5QzE4LjY5MSAxOS40MjEgMTguODEzIDE5LjQ3NSAxOC45MjIgMTkuNTI5QzE5LjAzMiAxOS41ODIgMTkuMTMgMTkuNjM3IDE5LjIxNyAxOS42OTFDMTkuMzAzIDE5Ljc0NiAxOS4zNzcgMTkuOCAxOS40NDIgMTkuODU1QzE5LjUwNyAxOS45MSAxOS41NjEgMTkuOTY0IDE5LjYwNyAyMC4wMjFDMTkuNjU0IDIwLjA3OSAxOS42OTIgMjAuMTM3IDE5LjcyMyAyMC4yMDFDMTkuNzU0IDIwLjI2NCAxOS43NzggMjAuMzMxIDE5Ljc5NCAyMC40MDNDMTkuODEgMjAuNDc2IDE5LjgyIDIwLjU1MyAxOS44MiAyMC42MzRDMTkuODIxIDIwLjcxNSAxOS44MTQgMjAuODAxIDE5Ljc5NyAyMC44ODdDMTkuNzggMjAuOTc0IDE5Ljc1NSAyMS4wNjUgMTkuNzIgMjEuMTU0QzE5LjY4NCAyMS4yNDQgMTkuNjQgMjEuMzM1IDE5LjU4NiAyMS40MjVDMTkuNTMyIDIxLjUxNSAxOS40NjggMjEuNjA1IDE5LjM5NSAyMS42OTRDMTkuMzIxIDIxLjc4MiAxOS4yMzggMjEuODcgMTkuMTQ1IDIxLjk1NkMxOS4wNTMgMjIuMDQxIDE4Ljk1IDIyLjEyNiAxOC44MzkgMjIuMjA3QzE4LjcyOCAyMi4yODggMTguNjA3IDIyLjM2NyAxOC40OCAyMi40NDJDMTguMzUyIDIyLjUxNyAxOC4yMTUgMjIuNTg5IDE4LjA3MyAyMi42NTZDMTcuOTMxIDIyLjcyNCAxNy43ODEgMjIuNzg3IDE3LjYyNyAyMi44NDVDMTcuNDczIDIyLjkwNCAxNy4zMTIgMjIuOTU3IDE3LjE0OCAyMy4wMDVDMTYuOTg1IDIzLjA1MyAxNi44MTcgMjMuMDk2IDE2LjY0NiAyMy4xMzJDMTYuNDc2IDIzLjE2OSAxNi4zMDIgMjMuMiAxNi4xMjcgMjMuMjI1QzE1Ljk1MiAyMy4yNSAxNS43NzUgMjMuMjY4IDE1LjU5NiAyMy4yOEMxNS40MTggMjMuMjkzIDE1LjIzNyAyMy4yOTkgMTUuMDU2IDIzLjI5OEMxNC44NzUgMjMuMjk3IDE0LjY5MyAyMy4yOSAxNC41MSAyMy4yNzZDMTQuMzI3IDIzLjI2MyAxNC4xNDMgMjMuMjQyIDEzLjk1OSAyMy4yMTZDMTMuNzc1IDIzLjE4OSAxMy41OSAyMy4xNTYgMTMuNDA1IDIzLjExN0MxMy4yMiAyMy4wNzggMTMuMDM1IDIzLjAzMiAxMi44NSAyMi45ODFDMTIuNjY2IDIyLjkzIDEyLjQ4MSAyMi44NzMgMTIuMjk3IDIyLjgxMUMxMi4xMTQgMjIuNzQ5IDExLjkzIDIyLjY4MSAxMS43NDggMjIuNjA5QzExLjU2NiAyMi41MzYgMTEuMzg0IDIyLjQ1OCAxMS4yMDQgMjIuMzc2QzExLjAyNCAyMi4yOTMgMTAuODQ0IDIyLjIwNiAxMC42NjYgMjIuMTE0QzEwLjQ4OSAyMi4wMjMgMTAuMzEyIDIxLjkyNyAxMC4xMzcgMjEuODI3QzkuOTYyIDIxLjcyOCA5Ljc4OCAyMS42MjQgOS42MTUgMjEuNTE3QzkuNDQzIDIxLjQxIDkuMjcyIDIxLjI5OCA5LjEwMiAyMS4xODVDOC45MzIgMjEuMDcxIDguNzY0IDIwLjk1NCA4LjU5NyAyMC44MzVDOC40MjkgMjAuNzE2IDguMjQ5IDIwLjU4MyA4LjA5NyAyMC40NzFDNy45NDQgMjAuMzU5IDcuNzY1IDIwLjIyNSA3LjY4MiAyMC4xNjNMNy42IDIwLjFMNy42NjUgMjAuMTgxQzcuNzMxIDIwLjI2MSA3Ljg3NCAyMC40MzQgNy45OTcgMjAuNThDOC4xMiAyMC43MjYgOC4yNjUgMjAuODk4IDguNDAyIDIxLjA1NUM4LjUzOSAyMS4yMTMgOC42NzcgMjEuMzY5IDguODE5IDIxLjUyM0M4Ljk2IDIxLjY3NyA5LjEwNCAyMS44MyA5LjI1MiAyMS45OEM5LjM5OSAyMi4xMyA5LjU1IDIyLjI3OCA5LjcwNCAyMi40MjNDOS44NTggMjIuNTY4IDEwLjAxNiAyMi43MSAxMC4xNzcgMjIuODQ5QzEwLjMzOCAyMi45ODggMTAuNTAzIDIzLjEyNSAxMC42NzEgMjMuMjU3QzEwLjg0IDIzLjM4OSAxMS4wMTIgMjMuNTE5IDExLjE4OCAyMy42NDNDMTEuMzY0IDIzLjc2OCAxMS41NDQgMjMuODkgMTEuNzI4IDI0LjAwNkMxMS45MTMgMjQuMTIyIDEyLjEwMSAyNC4yMzUgMTIuMjkzIDI0LjM0MUMxMi40ODUgMjQuNDQ4IDEyLjY4MSAyNC41NSAxMi44ODEgMjQuNjQ2QzEzLjA4MiAyNC43NDIgMTMuMjg2IDI0LjgzMyAxMy40OTQgMjQuOTE2QzEzLjcwMiAyNSAxMy45MTUgMjUuMDc3IDE0LjEzIDI1LjE0N0MxNC4zNDYgMjUuMjE3IDE0LjU2NSAyNS4yODEgMTQuNzg3IDI1LjMzNkMxNS4wMDkgMjUuMzkxIDE1LjIzNSAyNS40MzkgMTUuNDYyIDI1LjQ3OEMxNS42OSAyNS41MTggMTUuOTIgMjUuNTQ5IDE2LjE1MSAyNS41NzJDMTYuMzgzIDI1LjU5NSAxNi42MTYgMjUuNjEgMTYuODUxIDI1LjYxNUMxNy4wODYgMjUuNjIxIDE3LjMyMyAyNS42MTggMTcuNTYgMjUuNjA0QzE3Ljc5OCAyNS41OTEgMTguMDM3IDI1LjU2OCAxOC4yNzYgMjUuNTMzQzE4LjUxNiAyNS40OTggMTguNzU3IDI1LjQ1MyAxOC45OTYgMjUuMzk0QzE5LjIzNiAyNS4zMzQgMTkuNDc3IDI1LjI2MyAxOS43MTUgMjUuMTc0QzE5Ljk1MiAyNS4wODYgMjAuMTkgMjQuOTg0IDIwLjQyMSAyNC44NjNDMjAuNjUyIDI0Ljc0MyAyMC44ODEgMjQuNjA2IDIxLjA5OSAyNC40NUMyMS4zMTYgMjQuMjk1IDIxLjUzIDI0LjEyMSAyMS43MjcgMjMuOTI5QzIxLjkyNCAyMy43MzggMjIuMTEyIDIzLjUyNyAyMi4yOCAyMy4zMDFDMjIuNDQ3IDIzLjA3NiAyMi42MDEgMjIuODMxIDIyLjczMSAyMi41NzZDMjIuODYgMjIuMzIgMjIuOTcyIDIyLjA0OCAyMy4wNTYgMjEuNzY5QzIzLjEzOSAyMS40OSAyMy4yMDEgMjEuMTk2IDIzLjIzMyAyMC45MDJDMjMuMjY1IDIwLjYwOCAyMy4yNyAyMC4zMDIgMjMuMjQ1IDIwLjAwM0MyMy4yMiAxOS43MDMgMjMuMTY1IDE5LjM5NyAyMy4wODIgMTkuMTA2QzIzIDE4LjgxNCAyMi44ODQgMTguNTIzIDIyLjc0OSAxOC4yNTNDMjIuNjEzIDE3Ljk4MyAyMi40NDYgMTcuNzIzIDIyLjI2OCAxNy40ODVDMjIuMDkgMTcuMjQ4IDIxLjg4NyAxNy4wMjcgMjEuNjgxIDE2LjgyOEMyMS40NzUgMTYuNjI4IDIxLjI1MiAxNi40NDkgMjEuMDMyIDE2LjI4NkMyMC44MTEgMTYuMTIyIDIwLjU4MiAxNS45OCAyMC4zNTcgMTUuODQ3QzIwLjEzMiAxNS43MTUgMTkuOTA0IDE1LjYwMSAxOS42ODEgMTUuNDkzQzE5LjQ1NyAxNS4zODUgMTkuMjM0IDE1LjI5MSAxOS4wMTUgMTUuMjAxQzE4Ljc5NSAxNS4xMTEgMTguNTc4IDE1LjAzMSAxOC4zNjQgMTQuOTU1QzE4LjE1IDE0Ljg3OCAxNy45MzkgMTQuODA4IDE3LjczMSAxNC43NEMxNy41MjIgMTQuNjczIDE3LjMxNyAxNC42MSAxNy4xMTQgMTQuNTQ5QzE2LjkxMiAxNC40ODcgMTYuNzEyIDE0LjQyOSAxNi41MTYgMTQuMzcyQzE2LjMxOSAxNC4zMTUgMTYuMTI1IDE0LjI2IDE1LjkzNiAxNC4yMDVDMTUuNzQ2IDE0LjE1IDE1LjU1OSAxNC4wOTcgMTUuMzc4IDE0LjA0M0MxNS4xOTYgMTMuOTkgMTUuMDE3IDEzLjkzNyAxNC44NDUgMTMuODgzQzE0LjY3MyAxMy44MyAxNC41MDQgMTMuNzc2IDE0LjM0NCAxMy43MjJDMTQuMTgzIDEzLjY2OCAxNC4wMjcgMTMuNjEzIDEzLjg4MSAxMy41NThDMTMuNzM1IDEzLjUwMiAxMy41OTUgMTMuNDQ2IDEzLjQ2NiAxMy4zODlDMTMuMzM3IDEzLjMzMyAxMy4yMTYgMTMuMjc2IDEzLjEwNiAxMy4yMTlDMTIuOTk2IDEzLjE2MiAxMi44OTcgMTMuMTA0IDEyLjgwNiAxMy4wNDdDMTIuNzE2IDEyLjk5IDEyLjYzNyAxMi45MzQgMTIuNTY1IDEyLjg3NkMxMi40OTMgMTIuODE4IDEyLjQzIDEyLjc2MSAxMi4zNzQgMTIuN0MxMi4zMTcgMTIuNjM5IDEyLjI2OCAxMi41NzcgMTIuMjI1IDEyLjUwOUMxMi4xODEgMTIuNDQxIDEyLjE0NCAxMi4zNjkgMTIuMTEyIDEyLjI5QzEyLjA4MSAxMi4yMTIgMTIuMDU2IDEyLjEyNyAxMi4wMzggMTIuMDM3QzEyLjAyMSAxMS45NDggMTIuMDEgMTEuODUxIDEyLjAwOCAxMS43NTJDMTIuMDA3IDExLjY1MiAxMi4wMTMgMTEuNTQ3IDEyLjAyOCAxMS40NDJDMTIuMDQ0IDExLjMzNiAxMi4wNjkgMTEuMjI3IDEyLjEwNCAxMS4xMTlDMTIuMTM5IDExLjAxMiAxMi4xODMgMTAuOTAzIDEyLjIzOCAxMC43OTZDMTIuMjkzIDEwLjY5IDEyLjM1NyAxMC41ODMgMTIuNDMxIDEwLjQ4MUMxMi41MDYgMTAuMzc5IDEyLjU5IDEwLjI3OCAxMi42ODQgMTAuMTgzQzEyLjc3NyAxMC4wODggMTIuODgxIDkuOTk1IDEyLjk5MiA5LjkxQzEzLjEwMyA5LjgyNCAxMy4yMjQgOS43NDIgMTMuMzUxIDkuNjY5QzEzLjQ3OCA5LjU5NiAxMy42MTMgOS41MjggMTMuNzUzIDkuNDdDMTMuODk0IDkuNDEyIDE0LjA0MSA5LjM2MSAxNC4xOTEgOS4zMjJDMTQuMzQxIDkuMjgzIDE0LjQ5OCA5LjI1MyAxNC42NTQgOS4yMzdDMTQuODEgOS4yMiAxNC45NyA5LjIxNSAxNS4xMjggOS4yMjJDMTUuMjg1IDkuMjI5IDE1LjQ0NCA5LjI1IDE1LjU5OCA5LjI4QzE1Ljc1MiA5LjMxIDE1LjkwNCA5LjM1MyAxNi4wNTIgOS40MDFDMTYuMTk5IDkuNDQ5IDE2LjM0MiA5LjUwNyAxNi40ODEgOS41NjhDMTYuNjIgOS42MjggMTYuNzU1IDkuNjk1IDE2Ljg4NiA5Ljc2MkMxNy4wMTggOS44MjggMTcuMTQ1IDkuODk5IDE3LjI3MSA5Ljk2OUMxNy4zOTggMTAuMDM4IDE3LjUyNCAxMC4xMDkgMTcuNjQ1IDEwLjE4QzE3Ljc2NiAxMC4yNTIgMTcuODgyIDEwLjMyNCAxNy45OTcgMTAuMzk5QzE4LjExMiAxMC40NzQgMTguMjIxIDEwLjU1NCAxOC4zMzUgMTAuNjI5QzE4LjQ0OSAxMC43MDQgMTguNTYgMTAuNzc3IDE4LjY4IDEwLjg0N0MxOC43OTkgMTAuOTE4IDE4LjkyIDEwLjk4NCAxOS4wNTIgMTEuMDUyQzE5LjE4NSAxMS4xMTkgMTkuMzIgMTEuMTg1IDE5LjQ3NiAxMS4yNTNDMTkuNjMyIDExLjMyIDE5Ljc4NyAxMS4zOTQgMTkuOTg4IDExLjQ1NkMyMC4xODggMTEuNTE5IDIwLjM2NiAxMS42NTMgMjAuNjgxIDExLjYyOEMyMC45OTYgMTEuNjAzIDIxLjU0OSAxMS41MjIgMjEuODc5IDExLjMwNVoiIGZpbGw9InVybCgjbW9kZWxlKSIvPjwvZz48L2c+Cjwvc3ZnPg==';  // icône de l'onglet

class Probleme extends Exception {}  // message prévu pour être affiché

/* ---------------- Sortie ---------------- */

function h($texte): string {
    return htmlspecialchars((string) $texte, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

function page(string $contenu, int $code = 200): void {
    $nonce = base64_encode(random_bytes(16));
    http_response_code($code);
    header_remove('X-Powered-By');
    header('Content-Type: text/html; charset=utf-8');
    header("Content-Security-Policy: default-src 'none'; style-src 'nonce-$nonce'; img-src data:; form-action 'self'; "
        . "frame-ancestors 'none'; base-uri 'none'");
    header('X-Frame-Options: DENY');
    header('X-Content-Type-Options: nosniff');
    header('X-Robots-Tag: noindex, nofollow');
    header('Referrer-Policy: no-referrer');
    header('Cross-Origin-Opener-Policy: same-origin');
    header('Cache-Control: no-store');
    $logo = LOGO;
    $onglet = ICONE;
    // Mêmes styles que squama.app (site/style.css), recopiés ici : la page ne charge aucun fichier.
    echo <<<HTML
<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Administration de Squama</title>
<link rel="icon" type="image/svg+xml" href="$onglet">
<style nonce="$nonce">
  :root {
    --texte: #10221f; --doux: #4f625f; --discret: #7b8c89; --fond: #fff; --fond-2: #f3f8f6; --bordure: #dde8e4;
    --vert: #34d399; --canard: #0891b2; --accent: #0d8a80; --lien: #0b766e; --teinte: #e3f6ef; --fond-vert: #f4fbf8; --bord-vert: #bfe6d9;
    --orange: #f59e0b; --orange-texte: #b45309; --teinte-orange: #fef1dc; --fond-orange: #fffaf0; --bord-orange: #f6dcae;
    --rayon: 12px; color-scheme: light dark;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --texte: #e6eeec; --doux: #a7b6b3; --discret: #7f8f8c; --fond: #121615; --fond-2: #1a201f; --bordure: #2a3432;
      --accent: #4fd1b5; --lien: #4fd1b5; --teinte: #16352e; --fond-vert: #13211d; --bord-vert: #24493f;
      --orange-texte: #f7b955; --teinte-orange: #3a2a10; --fond-orange: #1e1910; --bord-orange: #4b3817;
    }
  }
  * { box-sizing: border-box; }
  body { position: relative; isolation: isolate; margin: 0; background: var(--fond); color: var(--texte); font: 16px/1.55 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
  body::before {
    content: ""; position: absolute; z-index: -1; left: 0; top: 0; right: 0; height: 820px; max-height: 100%;
    background: var(--canard); opacity: .08; pointer-events: none;
    --ecailles: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='36' height='36'%3E%3Cpath d='M0 18A18 18 0 0 1 36 18M-18 36A18 18 0 0 1 18 36M18 36A18 18 0 0 1 54 36' fill='none' stroke='%23000' stroke-width='1.2'/%3E%3C/svg%3E");
    -webkit-mask-image: var(--ecailles), linear-gradient(#000, transparent); mask-image: var(--ecailles), linear-gradient(#000, transparent);
    -webkit-mask-composite: source-in; mask-composite: intersect;
  }
  @media (prefers-color-scheme: dark) { body::before { background: var(--vert); opacity: .065; } }
  .page { max-width: 720px; min-height: 100vh; margin: 0 auto; padding: 0 24px 48px; }
  header { padding: 22px 0; }
  .marque { display: inline-flex; align-items: baseline; text-decoration: none; font-weight: 600; font-size: 28px; line-height: 1.15; letter-spacing: -0.01em; }
  .marque svg { height: 0.72em; width: auto; aspect-ratio: 15.7 / 19.8; flex: none; margin-right: 0.02em; transform: translateY(0.015em); fill: var(--vert); }
  .marque span { background: linear-gradient(90deg, var(--vert), var(--canard)); -webkit-background-clip: text; background-clip: text; color: transparent; }
  h1 { font-size: clamp(32px, 5.4vw, 46px); line-height: 1.1; letter-spacing: -0.02em; font-weight: 600; margin: 24px 0 32px; }
  h2 { display: flex; align-items: center; gap: 12px; font-size: 22px; margin: 0 0 20px; letter-spacing: -0.01em; }
  section { padding: 40px 0; border-top: 1px solid var(--bordure); }
  svg.trait { fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; flex: none; width: 21px; height: 21px; }
  .pastille { display: grid; place-items: center; flex: none; width: 38px; height: 38px; border-radius: 11px; color: var(--lien); background: var(--teinte); }
  .orange .pastille { color: var(--orange-texte); background: var(--teinte-orange); }
  p, li { color: var(--doux); } p { margin: 0 0 16px; } p:last-child { margin-bottom: 0; } b { color: var(--texte); }
  a { color: var(--lien); text-underline-offset: 3px; } .orange a { color: var(--orange-texte); }
  dl { display: grid; grid-template-columns: minmax(0, 15em) minmax(0, 1fr); margin: 0 0 40px; border-top: 1px solid var(--bordure); }
  dt, dd { margin: 0; padding: 14px 0; border-bottom: 1px solid var(--bordure); } dt { font-weight: 600; padding-right: 20px; } dd { color: var(--doux); }
  dl:has(+ section) { margin-bottom: 0; } dl:has(+ section) dt:nth-last-child(2), dl:has(+ section) dd:last-child { border-bottom: 0; }
  .statut { display: inline-flex; align-items: center; gap: 8px; margin-left: 10px; font-size: 13px; font-weight: 500; border: 1px solid var(--bordure); border-radius: 99px; padding: 1px 11px; background: var(--fond); white-space: nowrap; }
  .statut::before { content: ""; width: 7px; height: 7px; border-radius: 50%; background: var(--vert); } .statut.nouvelle::before { background: var(--orange); }
  .message { display: flex; gap: 12px; margin: 0 0 28px; padding: 16px 18px; border: 1px solid var(--bord-vert); border-radius: var(--rayon); background: var(--fond-vert); }
  .message svg { margin-top: 2px; color: var(--lien); } .message p { color: var(--texte); }
  .message.erreur, .message.alerte { border-color: var(--bord-orange); background: var(--fond-orange); } .message.erreur svg, .message.alerte svg { color: var(--orange-texte); }
  label { display: block; margin: 0 0 6px; font-weight: 600; }
  input { display: block; width: 100%; max-width: 380px; height: 46px; margin: 0 0 18px; padding: 0 14px; font: inherit; color: var(--texte); background: var(--fond); border: 1px solid var(--bordure); border-radius: 10px; }
  input:focus { outline: 2px solid var(--accent); outline-offset: -1px; }
  button { height: 50px; padding: 0 22px; font: 600 16px system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; color: #fff; border: 1px solid transparent; border-radius: var(--rayon); background: linear-gradient(135deg, var(--vert), var(--canard)) border-box; cursor: pointer; transition: transform .08s, filter .15s, background .15s; }
  button:hover { filter: brightness(1.06); } button:active { transform: scale(0.98); }
  button.second { color: var(--texte); border-color: var(--bordure); background: var(--fond); } button.second:hover { filter: none; background: var(--fond-2); }
  button:focus-visible, a:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  code { font: 0.9em ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; background: var(--fond-2); border: 1px solid var(--bordure); border-radius: 5px; padding: 1px 5px; color: var(--texte); }
  pre { margin: 0 0 16px; padding: 12px 14px; background: var(--fond-2); border: 1px solid var(--bordure); border-radius: 10px; } pre code { background: none; border: 0; padding: 0; white-space: pre-wrap; overflow-wrap: anywhere; }
  ul { list-style: none; margin: 0 0 16px; padding-left: 20px; } li { position: relative; margin: 7px 0; }
  li::before { content: ""; position: absolute; left: -20px; top: .55em; width: 8px; height: 8px; border-radius: 3px; background: var(--orange); }
  @media (max-width: 600px) { dl { grid-template-columns: 1fr; } dt { border-bottom: 0; padding-bottom: 2px; } dd { padding-top: 0; } }
</style>
</head>
<body><div class="page">
<header><a class="marque" href="../" aria-label="Ouvrir Squama"><svg viewBox="7.8 6.6 15.7 19.8" aria-hidden="true"><mask id="oeil" maskUnits="userSpaceOnUse" x="7" y="6" width="17" height="21"><rect x="7" y="6" width="17" height="21" fill="#fff"/><circle cx="20.293" cy="8.261" r="1.05" fill="#000"/></mask><g transform="translate(.2 .8)" mask="url(#oeil)"><path d="$logo"/></g></svg><span aria-hidden="true">quama</span></a></header>
<main>
<h1>Administration</h1>
$contenu
</main></div></body>
</html>

HTML;
}

const ICONES = [
    'ok' => '<circle cx="12" cy="12" r="9"/><path d="m8.5 12.2 2.4 2.4 4.8-5"/>',
    'alerte' => '<path d="M12 4 2.8 19.5h18.4zM12 10v4.5M12 17v.01"/>',
    'cle' => '<circle cx="8" cy="15" r="4"/><path d="m11 12 8-8M16 7l3 3"/>',
    'fichier' => '<path d="M14 3H6v18h12V7zM14 3v4h4"/>',
    'telecharger' => '<path d="M12 4v11M7.5 10.5 12 15l4.5-4.5M5 20h14"/>',
    'retour' => '<path d="M9 14 4 9l5-5M4 9h10a6 6 0 0 1 0 12h-3"/>',
];

function icone(string $nom): string {
    return '<svg class="trait" viewBox="0 0 24 24" aria-hidden="true">' . ICONES[$nom] . '</svg>';
}

function titre(string $icone, string $texte): string {
    return '<h2><span class="pastille">' . icone($icone) . '</span>' . h($texte) . '</h2>';
}

function bloc(string $genre, string $texte): string {
    return '<div class="message ' . $genre . '">' . icone($genre === 'ok' ? 'ok' : 'alerte') . '<p>' . h($texte) . '</p></div>';
}

/* ---------------- Qui demande ? ---------------- */

/* Une vraie visite (adresse ouverte, formulaire envoyé) et non une requête faite par un programme.
   Le navigateur remplit lui-même ces en-têtes ; un script ne peut ni les changer ni les enlever. */
function verifier_visite(bool $envoi): void {
    $mode = $_SERVER['HTTP_SEC_FETCH_MODE'] ?? '';
    $cible = $_SERVER['HTTP_SEC_FETCH_DEST'] ?? '';
    $origine = $_SERVER['HTTP_SEC_FETCH_SITE'] ?? '';
    if ($mode === '') {
        throw new Probleme('Ce navigateur est trop ancien pour cette page.');
    }
    if ($mode !== 'navigate' || $cible !== 'document' || ($envoi && $origine !== 'same-origin')) {
        // Cas normal possible : un ancien sw.js, encore actif dans ce navigateur, relaie la visite.
        throw new Probleme("Demande refusée. Si vous avez ouvert cette page vous-même, attendez quelques secondes "
            . 'puis rechargez-la : le navigateur utilisait encore un fichier de la version précédente.');
    }
}

function connexion_sure(): bool {
    $s = $_SERVER['HTTPS'] ?? '';
    return ($s !== '' && strtolower($s) !== 'off') || ($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? '') === 'https'
        || in_array($_SERVER['REMOTE_ADDR'] ?? '', ['127.0.0.1', '::1'], true);
}

function empreinte_mot_de_passe(): ?string {
    $chemin = __DIR__ . '/mot-de-passe.php';
    if (!is_file($chemin)) return null;
    ob_start();
    $e = include $chemin;
    ob_end_clean();
    if (!is_string($e) || !password_get_info($e)['algo']) {
        throw new Probleme('Le fichier mot-de-passe.php est mal écrit : il faut le refaire.');
    }
    return $e;
}

/* ---------------- Fichiers de données (dossier donnees/) ---------------- */

function preparer_donnees(): void {
    if (!is_dir(DONNEES) && !@mkdir(DONNEES, 0755)) {
        throw new Probleme("Le serveur n'a pas le droit d'écrire dans le dossier admin.");
    }
    if (!is_file(DONNEES . '/.htaccess')) @file_put_contents(DONNEES . '/.htaccess', "Require all denied\n");
}

function lire_donnees(string $nom): array {
    $texte = @file_get_contents(DONNEES . "/$nom.php");
    if (!is_string($texte) || strncmp($texte, GARDE, strlen(GARDE)) !== 0) return [];
    $d = json_decode(substr($texte, strlen(GARDE)), true);
    return is_array($d) ? $d : [];
}

function ecrire_donnees(string $nom, array $d): void {
    // JSON_HEX_TAG : aucun « <?php » possible dans le fichier, quoi qu'il contienne.
    $texte = GARDE . json_encode($d, JSON_HEX_TAG | JSON_UNESCAPED_SLASHES);
    if (@file_put_contents(DONNEES . "/$nom.php", $texte, LOCK_EX) !== strlen($texte)) {
        throw new Probleme("Le serveur n'a pas pu écrire dans le dossier admin/donnees.");
    }
}

function verrou(string $nom, bool $attendre) {
    $f = @fopen(DONNEES . "/$nom.verrou", 'c');
    if (!$f) throw new Probleme("Le serveur n'a pas pu écrire dans le dossier admin/donnees.");
    if (!flock($f, $attendre ? LOCK_EX : LOCK_EX | LOCK_NB)) throw new Probleme('Une mise à jour est déjà en cours.');
    return $f;  // libéré à la fermeture
}

/* ---------------- Essais de mot de passe ---------------- */

function cle_adresse(): string {
    $ip = @inet_pton((string) ($_SERVER['REMOTE_ADDR'] ?? '')) ?: '';
    if (strlen($ip) === 16) $ip = substr($ip, 0, 8);  // IPv6 : tout le réseau d'un même abonné
    return substr(hash('sha256', __DIR__ . $ip), 0, 32);
}

/* L'essai est compté avant la vérification : des essais envoyés en même temps comptent tous. */
function compter_essai(int $change): void {
    $v = verrou('essais', true);
    $t = time();
    $d = lire_donnees('essais');
    $adresses = array_filter($d['adresses'] ?? [], fn($e) => $t - $e[1] < DUREE_ADRESSE);
    $tous = $d['tous'] ?? [0, $t];
    if ($t - $tous[1] >= DUREE_TOUS) $tous = [0, $t];
    $cle = cle_adresse();
    $ici = $adresses[$cle] ?? [0, $t];
    if ($change > 0 && ($ici[0] >= ESSAIS_ADRESSE || $tous[0] >= ESSAIS_TOUS)) {
        throw new Probleme('Trop de mots de passe faux : réessayez plus tard.');
    }
    if ($change > 0) $adresses[$cle] = [$ici[0] + 1, $ici[1]];
    else unset($adresses[$cle]);
    $tous[0] = max(0, $tous[0] + $change);
    ecrire_donnees('essais', ['adresses' => $adresses, 'tous' => $tous]);
    fclose($v);
}

function verifier_mot_de_passe(string $empreinte): void {
    compter_essai(1);
    $mdp = $_POST['mot_de_passe'] ?? '';
    if (!is_string($mdp) || strlen($mdp) > MOT_DE_PASSE_MAX || !password_verify($mdp, $empreinte)) {
        throw new Probleme('Mot de passe faux.');
    }
    compter_essai(-1);
}

/* ---------------- GitHub ---------------- */

function telecharger(string $url, int $max, $fichier = null): string {
    $texte = '';
    $recu = 0;
    $c = curl_init($url);
    curl_setopt_array($c, [
        CURLOPT_HTTPHEADER => ['User-Agent: Squama', 'Accept: ' . ($fichier ? 'application/octet-stream' : 'application/vnd.github+json')],
        CURLOPT_FOLLOWLOCATION => true, CURLOPT_MAXREDIRS => 5,
        CURLOPT_PROTOCOLS => PROTOCOLES, CURLOPT_REDIR_PROTOCOLS => PROTOCOLES,
        CURLOPT_SSL_VERIFYPEER => true, CURLOPT_SSL_VERIFYHOST => 2,
        CURLOPT_CONNECTTIMEOUT => 10, CURLOPT_TIMEOUT => $fichier ? 180 : 10,
        CURLOPT_WRITEFUNCTION => function ($c, $bloc) use (&$texte, &$recu, $max, $fichier) {
            $recu += strlen($bloc);
            if ($recu > $max) return 0;  // trop gros : curl s'arrête
            if ($fichier) return (int) fwrite($fichier, $bloc);
            $texte .= $bloc;
            return strlen($bloc);
        },
    ]);
    $ok = curl_exec($c);
    $code = curl_getinfo($c, CURLINFO_RESPONSE_CODE);
    if ($ok === false || $code !== 200) throw new Probleme("GitHub n'a pas répondu comme prévu. Réessayez dans quelques minutes.");
    return $texte;
}

function version_valide($v): bool {
    return is_string($v) && preg_match('/^\d{1,4}\.\d{1,4}\.\d{1,4}\z/', $v) === 1;
}

/* Dernière release qui contient l'archive web : {version, sha256, taille}. */
function chercher_release(): array {
    $releases = json_decode(telecharger(URL_API, 5 * 1024 * 1024), true);
    foreach (is_array($releases) ? $releases : [] as $r) {
        if (!is_array($r) || !empty($r['draft']) || !empty($r['prerelease'])) continue;
        $v = preg_replace('/^v/', '', (string) ($r['tag_name'] ?? ''));
        if (!version_valide($v)) continue;
        foreach ($r['assets'] ?? [] as $a) {
            if (($a['name'] ?? '') !== NOM_ARCHIVE || ($a['state'] ?? '') !== 'uploaded') continue;
            if (!preg_match('/^sha256:([0-9a-f]{64})\z/', (string) ($a['digest'] ?? ''), $m)) continue;
            return ['version' => $v, 'sha256' => $m[1], 'taille' => (int) ($a['size'] ?? 0)];
        }
    }
    throw new Probleme('Aucune version publiée trouvée sur GitHub.');
}

function derniere_version(): ?string {
    $d = lire_donnees('release');
    $v = $d['version'] ?? null;
    if (time() - (int) ($d['date'] ?? 0) >= DUREE_CACHE) {
        ecrire_donnees('release', ['date' => time(), 'version' => $v]);  // les autres visites n'attendent pas
        try {
            $v = chercher_release()['version'];
            ecrire_donnees('release', ['date' => time(), 'version' => $v]);
        } catch (Probleme $e) { /* GitHub injoignable : dernière réponse connue */ }
    }
    return version_valide($v) ? $v : null;
}

/* ---------------- Installation ---------------- */

function version_installee(): ?string {
    $d = json_decode((string) @file_get_contents(RACINE . '/infos-python.json'), true);
    $v = is_array($d) ? ($d['version'] ?? null) : null;
    return version_valide($v) ? $v : null;
}

/* Un nom de fichier que cette page a le droit d'écrire : dossiers simples, extension connue, et
   aucune extension de programme cachée au milieu (Apache peut exécuter « x.php.js »). */
function nom_autorise(string $nom): bool {
    if (strlen($nom) > 150 || !preg_match('#^(?:[A-Za-z0-9_-]+/){0,4}[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*\.(?:' . EXTENSIONS . ')\z#', $nom)) return false;
    if (preg_match('#\.(?:php\d*|phtml?|pht|phar|phps|cgi|fcgi|pl|py|rb|sh|shtml|asp|aspx|jsp)(?:\.|\z)#i', $nom)) return false;
    return strtolower(explode('/', $nom)[0]) !== 'admin';
}

function vider(string $dossier): void {
    if (is_link($dossier) || !is_dir($dossier)) return;
    foreach (scandir($dossier) as $n) {
        if ($n === '.' || $n === '..') continue;
        $c = "$dossier/$n";
        if (is_dir($c) && !is_link($c)) vider($c); else @unlink($c);
    }
    @rmdir($dossier);
}

function creer_dossier(string $racine, string $nom): void {
    $d = dirname("$racine/$nom");
    if (!is_dir($d) && !@mkdir($d, 0755, true) && !is_dir($d)) throw new Probleme("Le serveur n'a pas pu créer un dossier.");
    // Un lien symbolique ne doit pas faire écrire ailleurs.
    if (strpos(realpath($d) . '/', realpath($racine) . '/') !== 0) throw new Probleme('Un dossier du site mène ailleurs : mise à jour refusée.');
}

/* Vérifie toute l'archive, puis la décompresse dans $dossier. Rend [version, fichiers, manuels]. */
function ouvrir_archive(string $archive, string $dossier): array {
    $z = new ZipArchive();
    if ($z->open($archive, ZipArchive::RDONLY) !== true) throw new Probleme('Archive illisible.');
    try {
        if ($z->numFiles > FICHIERS_MAX) throw new Probleme('Archive refusée : trop de fichiers.');
        $total = 0;
        $fichiers = $manuels = $vus = [];
        for ($i = 0; $i < $z->numFiles; $i++) {
            $s = $z->statIndex($i);
            $nom = (string) $s['name'];
            $total += $s['size'];
            if ($total > TAILLE_MAX_SITE) throw new Probleme('Archive refusée : trop volumineuse.');
            if (isset($vus[strtolower($nom)])) throw new Probleme('Archive refusée : fichier en double.');
            $vus[strtolower($nom)] = true;
            if (in_array($nom, MANUELS, true)) {
                $manuels[$nom] = empreinte_texte((string) $z->getFromIndex($i));
            } elseif (nom_autorise($nom)) {
                $fichiers[$i] = [$nom, $s['size']];
            } else {
                throw new Probleme('Archive refusée : fichier inattendu.');
            }
        }
        $noms = array_column($fichiers, 0);
        if (array_diff(INDISPENSABLES, $noms)) throw new Probleme('Archive refusée : elle est incomplète.');
        vider($dossier);
        if (!@mkdir($dossier, 0755)) throw new Probleme("Le serveur n'a pas pu créer un dossier.");
        foreach ($fichiers as $i => [$nom, $taille]) {
            creer_dossier($dossier, $nom);
            $lu = $z->getStream($z->getNameIndex($i));
            $ecrit = @fopen("$dossier/$nom", 'xb');
            $n = ($lu && $ecrit) ? stream_copy_to_stream($lu, $ecrit, $taille + 1) : false;
            if ($lu) fclose($lu);
            if ($ecrit && !fclose($ecrit)) $n = false;
            if ($n !== $taille) throw new Probleme("L'archive n'a pas pu être décompressée (place disponible ?).");
            @chmod("$dossier/$nom", 0644);
        }
        $infos = json_decode((string) file_get_contents("$dossier/infos-python.json"), true);
        $version = is_array($infos) ? ($infos['version'] ?? null) : null;
        if (!version_valide($version)) throw new Probleme('Archive refusée : version inconnue.');
        return [$version, $noms, $manuels];
    } finally {
        $z->close();
    }
}

function empreinte_texte(string $t): string {
    return hash('sha256', str_replace("\r\n", "\n", $t));  // le FTP peut changer les fins de ligne
}

function sauvegarder(array $noms, string $archive): void {
    @unlink("$archive.tmp");
    $z = new ZipArchive();
    if ($z->open("$archive.tmp", ZipArchive::CREATE | ZipArchive::EXCL) !== true) throw new Probleme("La copie de l'ancienne version a échoué.");
    foreach ($noms as $nom) {
        if (is_file(RACINE . "/$nom") && !$z->addFile(RACINE . "/$nom", $nom)) throw new Probleme("La copie de l'ancienne version a échoué.");
    }
    if (!$z->close() || !@rename("$archive.tmp", $archive)) throw new Probleme("La copie de l'ancienne version a échoué.");
}

/* Met en place les fichiers préparés dans $dossier. Les pages en dernier, infos-python.json (le
   numéro de version) tout à la fin : une installation coupée reste annoncée comme pas faite. */
function mettre_en_place(string $dossier, array $noms, array $anciens): void {
    $rang = fn($n) => $n === 'infos-python.json' ? 2 : (substr($n, -5) === '.html' ? 1 : 0);
    usort($noms, fn($a, $b) => $rang($a) <=> $rang($b));
    foreach ($noms as $nom) {
        $place = RACINE . "/$nom";
        if (is_file($place) && !is_link($place) && hash_file('sha256', $place) === hash_file('sha256', "$dossier/$nom")) continue;
        creer_dossier(RACINE, $nom);
        if (!@rename("$dossier/$nom", RACINE . "/$nom")) throw new Probleme("Le serveur n'a pas pu remplacer un fichier du site.");
    }
    foreach (array_diff($anciens, $noms) as $nom) {
        if (nom_autorise($nom)) @unlink(RACINE . "/$nom");
    }
}

/* $archive : nouvelle version, ou copie de la précédente. L'archive en place est toujours gardée. */
function installer(string $archive, ?string $attendue): string {
    ignore_user_abort(true);
    @set_time_limit(300);
    $dossier = DONNEES . '/nouveau';
    $precedente = DONNEES . '/precedente.zip';
    $encours = DONNEES . '/en-cours';
    [$version, $noms, $manuels] = ouvrir_archive($archive, $dossier);
    if ($attendue !== null && $version !== $attendue) throw new Probleme("Archive refusée : ce n'est pas la version annoncée.");

    $etat = lire_donnees('installation');
    $anciens = array_values(array_filter($etat['fichiers'] ?? [], fn($n) => is_string($n) && nom_autorise($n)));
    $tous = array_values(array_unique(array_merge($anciens, $noms)));
    // Installation précédente coupée au milieu : la copie gardée est la bonne, pas le mélange actuel.
    if (!is_file($encours) && version_installee() !== null) sauvegarder($tous, $precedente);
    file_put_contents($encours, '');
    ecrire_donnees('installation', ['fichiers' => $tous, 'manuels' => $etat['manuels'] ?? []]);
    try {
        mettre_en_place($dossier, $noms, $tous);
    } catch (Throwable $e) {
        try {  // tout remettre comme avant
            [, $avant] = ouvrir_archive($precedente, $dossier);
            mettre_en_place($dossier, $avant, $tous);
            @unlink($encours);
        } catch (Throwable $e2) {
            throw new Probleme("L'installation s'est arrêtée au milieu et l'ancienne version n'a pas pu être remise. "
                . 'Recommencez, ou envoyez les fichiers par FTP.');
        }
        throw new Probleme('Un fichier du site n\'a pas pu être remplacé : la version précédente a été remise.');
    }
    ecrire_donnees('installation', ['fichiers' => $noms, 'manuels' => $manuels]);
    @unlink($encours);
    vider($dossier);
    return $version;
}

function mettre_a_jour(): string {
    $r = chercher_release();
    ecrire_donnees('release', ['date' => time(), 'version' => $r['version']]);
    $demandee = $_POST['version'] ?? '';
    if ($demandee !== $r['version']) throw new Probleme('Une autre version vient de sortir : rechargez la page.');
    $installee = version_installee();
    if ($installee !== null && !is_file(DONNEES . '/en-cours') && version_compare($r['version'], $installee, '<=')) {
        throw new Probleme('Cette version est déjà installée.');
    }
    $chemin = DONNEES . '/telechargement.tmp';
    try {
        $f = @fopen($chemin, 'wb');
        if (!$f) throw new Probleme("Le serveur n'a pas pu écrire dans le dossier admin/donnees.");
        telecharger(sprintf(URL_ARCHIVE, $r['version']), TAILLE_MAX_ARCHIVE, $f);
        fclose($f);
        if (!hash_equals($r['sha256'], (string) hash_file('sha256', $chemin))) {
            throw new Probleme("Fichier refusé : son empreinte n'est pas celle annoncée par GitHub.");
        }
        return installer($chemin, $r['version']);
    } finally {
        @unlink($chemin);
    }
}

function version_precedente(): ?string {
    $z = new ZipArchive();
    if (!is_file(DONNEES . '/precedente.zip') || $z->open(DONNEES . '/precedente.zip', ZipArchive::RDONLY) !== true) return null;
    $d = json_decode((string) $z->getFromName('infos-python.json'), true);
    $z->close();
    $v = is_array($d) ? ($d['version'] ?? null) : null;
    return version_valide($v) ? $v : null;
}

function revenir(): string {
    // Copie de travail : installer() remplace precedente.zip par la version en place.
    $copie = DONNEES . '/retour.tmp';
    if (!@copy(DONNEES . '/precedente.zip', $copie)) throw new Probleme('Aucune version précédente à remettre.');
    try {
        return installer($copie, null);
    } finally {
        @unlink($copie);
    }
}

/* ---------------- La page ---------------- */

function champ_mot_de_passe(string $id): string {
    return '<label for="' . $id . '">Mot de passe</label><input type="password" id="' . $id
        . '" name="mot_de_passe" required maxlength="72" autocomplete="current-password">';
}

function premiere_utilisation(): string {
    $envoye = ($_POST['action'] ?? '') === 'empreinte';
    $resultat = '';
    if ($envoye) {
        $a = $_POST['mot_de_passe'] ?? '';
        $b = $_POST['encore'] ?? '';
        if (!is_string($a) || !is_string($b) || $a !== $b) $resultat = bloc('erreur', 'Les deux mots de passe sont différents.');
        elseif (mb_strlen($a) < MOT_DE_PASSE_MIN) $resultat = bloc('erreur', 'Mot de passe trop court : 12 caractères au moins.');
        elseif (strlen($a) > MOT_DE_PASSE_MAX) $resultat = bloc('erreur', 'Mot de passe trop long.');
        else {
            $fichier = "<?php return '" . password_hash($a, PASSWORD_BCRYPT, ['cost' => 12]) . "';";
            return '<section>' . titre('fichier', 'Dernière étape') . '<p>Créez un fichier <code>mot-de-passe.php</code> contenant '
                . 'exactement cette ligne :</p><pre><code>' . h($fichier) . '</code></pre><p>Envoyez-le par FTP dans le dossier <code>admin</code> du site, '
                . 'puis <a href="./">rechargez cette page</a>.</p><p>Cette ligne est une empreinte : '
                . 'le mot de passe ne s\'y lit pas. Il n\'est enregistré nulle part.</p></section>';
        }
    }
    return $resultat . '<section>' . titre('cle', 'Première utilisation') . '<p>Cette page est inactive. Pour l\'activer, choisissez un mot de passe : '
        . 'elle donnera un petit fichier à déposer par FTP.</p><form method="post" action="./"><input type="hidden" name="action" value="empreinte">'
        . '<label for="a">Mot de passe (12 caractères au moins)</label><input type="password" id="a" name="mot_de_passe" required minlength="12" maxlength="72" autocomplete="new-password">'
        . '<label for="b">Encore une fois</label><input type="password" id="b" name="encore" required minlength="12" maxlength="72" autocomplete="new-password">'
        . '<button>Préparer le fichier</button></form></section>';
}

function etat(): string {
    $installee = version_installee();
    $derniere = derniere_version();
    $encours = is_file(DONNEES . '/en-cours');
    $nouvelle = $derniere !== null && ($encours || $installee === null || version_compare($derniere, $installee, '>'));
    $statut = $derniere === null ? '' : ($nouvelle ? '<span class="statut nouvelle">Mise à jour disponible</span>' : '<span class="statut">À jour</span>');
    $html = '<dl><dt>Version installée</dt><dd>' . h($installee ?? 'inconnue') . $statut . '</dd><dt>Dernière version publiée</dt><dd>'
        . h($derniere ?? 'GitHub ne répond pas') . '</dd></dl>';
    if ($encours) $html = bloc('alerte', "La dernière installation s'est arrêtée au milieu : recommencez-la.") . $html;
    if ($nouvelle) {
        $html .= '<section>' . titre('telecharger', 'Mettre à jour') . '<form method="post" action="./"><input type="hidden" name="action" value="maj">'
            . '<input type="hidden" name="version" value="' . h($derniere) . '">' . champ_mot_de_passe('m1')
            . '<button>Installer la ' . h($derniere) . '</button></form></section>';
    }
    $manuels = [];
    foreach (lire_donnees('installation')['manuels'] ?? [] as $nom => $empreinte) {
        if (in_array($nom, MANUELS, true) && empreinte_texte((string) @file_get_contents(RACINE . "/$nom")) !== $empreinte) $manuels[] = $nom;
    }
    if ($manuels) {
        $html .= '<section class="orange">' . titre('alerte', 'À remplacer par FTP') . '<p>Par sécurité, cette page ne touche jamais à ces fichiers. '
            . 'Ils sont différents de ceux de la version installée :</p><ul><li>' . implode('</li><li>', array_map(fn($n) => '<code>' . h($n) . '</code>', $manuels)) . '</li></ul>'
            . '<p>Ils sont dans <a href="https://github.com/' . DEPOT . '/releases/latest" rel="noreferrer">' . NOM_ARCHIVE . '</a>.</p></section>';
    }
    $avant = version_precedente();
    if ($avant !== null) {
        $html .= '<section>' . titre('retour', 'Revenir en arrière') . '<p>Une copie de la ' . h($avant) . ' est gardée sur le serveur.</p>'
            . '<form method="post" action="./"><input type="hidden" name="action" value="retour">' . champ_mot_de_passe('m2')
            . '<button class="second">Remettre la ' . h($avant) . '</button></form></section>';
    }
    return $html;
}

function main(): void {
    ini_set('display_errors', '0');
    $message = '';
    try {
        $envoi = ($_SERVER['REQUEST_METHOD'] ?? '') === 'POST';
        if (!$envoi && ($_SERVER['REQUEST_METHOD'] ?? '') !== 'GET') throw new Probleme('Demande refusée.');
        verifier_visite($envoi);
        if (!connexion_sure()) throw new Probleme('Cette page ne fonctionne qu\'en HTTPS.');
        foreach (['curl', 'zip', 'mbstring'] as $extension) {
            if (!extension_loaded($extension)) throw new Probleme("Il manque l'extension « $extension » de PHP sur ce serveur.");
        }
    } catch (Probleme $e) {
        page(bloc('erreur', $e->getMessage()), 403);
        return;
    }
    try {
        $empreinte = empreinte_mot_de_passe();
        if ($empreinte === null) {
            page(premiere_utilisation());
            return;
        }
        if (!is_writable(RACINE) || !is_writable(RACINE . '/index.html')) {
            $message = bloc('alerte', "Le serveur n'a pas le droit de modifier les fichiers du site : la mise à jour échouera.");
        }
        preparer_donnees();
        if ($envoi) {
            verifier_mot_de_passe($empreinte);
            $v = verrou('installation', false);
            switch ($_POST['action'] ?? '') {
                case 'maj': $message .= bloc('ok', 'Squama ' . mettre_a_jour() . ' est installée.'); break;
                case 'retour': $message .= bloc('ok', 'Squama ' . revenir() . ' est remise en place.'); break;
                default: throw new Probleme('Demande refusée.');
            }
            fclose($v);
        }
    } catch (Probleme $e) {
        $message .= bloc('erreur', $e->getMessage());
    } catch (Throwable $e) {
        error_log('Squama admin : ' . $e->getMessage());
        $message .= bloc('erreur', 'Une erreur imprévue est survenue (détails dans le journal du serveur).');
    }
    try {
        page($message . etat());
    } catch (Throwable $e) {
        page($message !== '' ? $message : bloc('erreur', $e instanceof Probleme ? $e->getMessage() : 'Une erreur imprévue est survenue.'), 500);
    }
}

main();
