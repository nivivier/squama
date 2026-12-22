"""Traduction des erreurs Python en explications simples, en français.

Fonction principale : expliquer(exc, fichier) -> dict.

Pour ajouter ou améliorer une explication :
  - erreurs de syntaxe : voir _expliquer_syntaxe() ;
  - erreurs d'exécution : chaque type d'erreur a sa fonction _xxx(), et les
    messages de TypeError / ValueError sont reconnus grâce aux listes
    REGLES_TYPE et REGLES_VALEUR (une expression régulière -> une explication).
Chaque explication renvoie (explication, conseil). Le conseil peut être None.
"""

import ast
import builtins
import difflib
import keyword
import linecache
import os
import re
import sys

# ---------------------------------------------------------------------------
# Vocabulaire
# ---------------------------------------------------------------------------

NOMS_TYPES = {
    "int": "un nombre entier (int)",
    "float": "un nombre à virgule (float)",
    "complex": "un nombre complexe (complex)",
    "str": "un texte (str)",
    "bool": "un booléen (bool)",
    "list": "une liste (list)",
    "tuple": "un tuple (tuple)",
    "dict": "un dictionnaire (dict)",
    "set": "un ensemble (set)",
    "NoneType": "None (la valeur « rien »)",
    "function": "une fonction",
    "builtin_function_or_method": "une fonction",
    "method": "une méthode",
    "module": "un module",
    "range": "un range",
    "type": "un type",
}

# Noms souvent utilisés sans avoir importé leur module.
IMPORTS_OUBLIES = {
    "sqrt": "math", "pi": "math", "cos": "math", "sin": "math", "tan": "math",
    "floor": "math", "ceil": "math", "exp": "math", "log": "math", "fabs": "math",
    "radians": "math", "degrees": "math", "gcd": "math", "factorial": "math",
    "randint": "random", "random": "random", "choice": "random",
    "shuffle": "random", "uniform": "random", "randrange": "random", "sample": "random",
    "sleep": "time", "time": "time",
    "forward": "turtle", "left": "turtle", "right": "turtle", "goto": "turtle",
    "penup": "turtle", "pendown": "turtle", "circle": "turtle", "color": "turtle",
    "mean": "statistics", "median": "statistics",
}

# Fonctions que les élèves cherchent en français -> nom en Python.
NOMS_FRANCAIS = {
    "afficher": "print", "affiche": "print", "imprimer": "print", "ecrire": "print", "écrire": "print",
    "saisir": "input", "lire": "input", "demander": "input", "longueur": "len", "taille": "len",
    "vrai": "True", "faux": "False", "rien": "None", "null": "None", "entier": "int",
    "arrondir": "round", "somme": "sum", "maximum": "max", "minimum": "min",
}

# Méthodes d'autres langages, ou d'un autre type : (type, nom) -> conseil.
AJOUTER_LISTE = "Pour ajouter un élément à la fin d'une liste, écris : liste.append(valeur)"
LONGUEUR = "Pour connaître la taille, utilise la fonction len() : len(x)"
AJOUTER_TEXTE = "Pour ajouter des lettres à un texte, utilise + : texte = texte + \"abc\""
METHODES = {
    ("list", "push"): AJOUTER_LISTE, ("list", "add"): AJOUTER_LISTE, ("list", "ajouter"): AJOUTER_LISTE,
    ("tuple", "append"): "Un tuple ne peut pas être modifié : utilise une liste [ ] à la place.",
    ("set", "append"): "Pour ajouter un élément à un ensemble, écris : ensemble.add(valeur)",
    ("dict", "append"): "Pour ajouter une valeur à un dictionnaire, écris : dico[cle] = valeur",
    ("dict", "add"): "Pour ajouter une valeur à un dictionnaire, écris : dico[cle] = valeur",
    ("str", "append"): AJOUTER_TEXTE, ("str", "add"): AJOUTER_TEXTE,
    ("str", "reverse"): "Pour inverser un texte, écris : texte[::-1]",
    ("list", "contains"): "Pour savoir si une valeur est dans la liste, écris : if x in liste:",
    ("str", "contains"): "Pour savoir si un morceau est dans le texte, écris : if \"a\" in texte:",
    ("list", "join"): "join s'écrit sur le séparateur : \", \".join(liste)",
    ("list", "split"): "split fonctionne avec un texte, pas avec une liste.",
}

COULEURS = {
    "rouge": "red", "bleu": "blue", "vert": "green", "jaune": "yellow", "noir": "black", "blanc": "white",
    "rose": "pink", "gris": "gray", "violet": "purple", "marron": "brown", "orange": "orange",
}

CATEGORIES = [
    (IndentationError, "Erreur d'indentation"),
    (SyntaxError, "Erreur de syntaxe"),
    (UnboundLocalError, "Variable locale sans valeur"),
    (NameError, "Nom inconnu"),
    (ModuleNotFoundError, "Module introuvable"),
    (ImportError, "Problème d'importation"),
    (AttributeError, "Attribut ou méthode inconnu"),
    (UnicodeError, "Problème d'encodage"),
    (TypeError, "Erreur de type"),
    (ValueError, "Valeur incorrecte"),
    (IndexError, "Indice hors limites"),
    (KeyError, "Clé introuvable"),
    (ZeroDivisionError, "Division par zéro"),
    (RecursionError, "Récursion infinie"),
    (FileNotFoundError, "Fichier introuvable"),
    (PermissionError, "Accès refusé"),
    (OSError, "Erreur de fichier ou du système"),
    (OverflowError, "Nombre trop grand"),
    (AssertionError, "Vérification échouée"),
    (EOFError, "Saisie manquante"),
    (MemoryError, "Mémoire insuffisante"),
    (StopIteration, "Plus rien à lire"),
    (NotImplementedError, "Partie pas encore écrite"),
    (RuntimeError, "Erreur pendant l'exécution"),
]


def nom_type(nom):
    return NOMS_TYPES.get(nom, "un objet de type « %s »" % nom)


def _de(nom):
    """« de » ou « d' » : d'un texte, d'une liste, de None."""
    return ("d'" if nom[:1] in "aeiouAEIOU" else "de ") + nom


def _majuscule(texte):
    return texte[:1].upper() + texte[1:]


def _nom_fonction(nom):
    """Nom simple d'une fonction : « A.__init__ » -> « A », « f.<locals>.g » -> « g »."""
    parties = [p for p in nom.split(".") if p != "<locals>"]
    if parties[-1] == "__init__" and len(parties) > 1:
        return parties[-2]
    return parties[-1]


def _est_methode(nom):
    """Vrai pour « A.f » (méthode d'une classe), faux pour « f » ou « f.<locals>.g »."""
    parties = nom.split(".")
    return len(parties) > 1 and parties[-2] != "<locals>"


def _ligne(cadre):
    """Texte de la ligne de l'élève qui a échoué."""
    return linecache.getline(cadre.f_code.co_filename, cadre.f_lineno).strip() if cadre is not None else ""


def _proche(nom, candidats):
    """Nom le plus ressemblant parmi les candidats (faute de frappe probable)."""
    candidats = {c for c in candidats if c and not c.startswith("_") and c != nom}
    for c in candidats:
        if c.lower() == nom.lower():
            return c
    trouves = difflib.get_close_matches(nom, candidats, n=1, cutoff=0.7)
    return trouves[0] if trouves else None


def _conseil_suggestion(nom, candidats):
    s = _proche(nom, candidats)
    return "Tu voulais peut-être écrire « %s » ?" % s if s else None


def _modules_standards():
    noms = getattr(sys, "stdlib_module_names", None)
    if noms:
        return {n for n in noms if not n.startswith("_")}
    return {"math", "random", "turtle", "time", "datetime", "string", "os", "sys",
            "json", "csv", "statistics", "itertools", "collections", "tkinter",
            "fractions", "decimal", "copy", "re", "calendar", "functools"}


def _fichier_masque(nom_module, dossier):
    """Vrai si un fichier de l'élève porte le même nom qu'un module de Python."""
    module = sys.modules.get(nom_module)
    fichier = getattr(module, "__file__", None)
    if fichier and os.path.dirname(os.path.abspath(fichier)) == dossier:
        return True
    return nom_module in _modules_standards() and os.path.exists(
        os.path.join(dossier, nom_module + ".py"))


def _conseil_masque(nom_module):
    return ("Ton dossier contient un fichier « %s.py » : il porte le même nom que le "
            "module « %s » de Python, et Python l'utilise à la place du vrai module. "
            "Renomme ton fichier (par exemple « mon_%s.py »)." % (nom_module, nom_module, nom_module))


# ---------------------------------------------------------------------------
# Erreurs de syntaxe (détectées avant l'exécution)
# ---------------------------------------------------------------------------

PARENTHESES = {"(": ")", "[": "]", "{": "}"}
NOMS_PARENTHESES = {
    "(": "La parenthèse « ( »", ")": "La parenthèse « ) »",
    "[": "Le crochet « [ »", "]": "Le crochet « ] »",
    "{": "L'accolade « { »", "}": "L'accolade « } »",
}

CARACTERES_INTERDITS = {
    "2019": "une apostrophe typographique ’ (au lieu de l'apostrophe droite ')",
    "2018": "une apostrophe typographique ‘ (au lieu de l'apostrophe droite ')",
    "201C": "un guillemet typographique “ (au lieu du guillemet droit \")",
    "201D": "un guillemet typographique ” (au lieu du guillemet droit \")",
    "00AB": "un guillemet français « (au lieu du guillemet droit \")",
    "00BB": "un guillemet français » (au lieu du guillemet droit \")",
    "00A0": "une espace insécable (souvent tapée avec Alt+Espace ou Option+Espace)",
    "202F": "une espace fine insécable",
    "2013": "un tiret long – (au lieu du signe moins -)",
    "2014": "un tiret long — (au lieu du signe moins -)",
    "00D7": "le signe × (en Python, la multiplication s'écrit *)",
    "00F7": "le signe ÷ (en Python, la division s'écrit /)",
}

# « ouvert » ou « ouverte », « au crochet » ou « à la parenthèse »...
FEMININ = {"(": "e", ")": "e", "[": "", "]": "", "{": "e", "}": "e"}
A_PARENTHESE = {"(": "à la parenthèse « ( »", "[": "au crochet « [ »", "{": "à l'accolade « { »"}

# Mots français ou d'un autre langage en début de ligne -> mot de Python.
MOTS_ETRANGERS = {
    "si": "if", "sinon": "else", "sinonsi": "elif", "elseif": "elif", "pour": "for",
    "tantque": "while", "fonction": "def", "function": "def", "importer": "import",
    "retourner": "return", "retourne": "return", "renvoyer": "return", "renvoie": "return",
    "essayer": "try", "classe": "class", "afficher": "print", "switch": "match",
}

DEBUT_BLOC = r"(if|elif|else|for|while|def|class|try|except|finally|with)\b"


def _sans_commentaire(ligne):
    """Retire le commentaire # d'une ligne (en ignorant les # dans les textes)."""
    guillemet = None
    for i, c in enumerate(ligne):
        if guillemet:
            if c == guillemet:
                guillemet = None
        elif c in "'\"":
            guillemet = c
        elif c == "#":
            return ligne[:i]
    return ligne


def _parenthese_non_fermee(lignes):
    """Cherche la dernière parenthèse/crochet/accolade jamais fermé(e).

    Renvoie (caractère, numéro de ligne) ou None.
    """
    pile = []
    guillemet = None
    for num, ligne in enumerate(lignes, start=1):
        i = 0
        while i < len(ligne):
            c = ligne[i]
            if guillemet:
                if ligne.startswith(guillemet, i):
                    i += len(guillemet)
                    guillemet = None
                    continue
                if c == "\\":
                    i += 1
            elif c == "#":
                break
            elif c in "'\"":
                guillemet = c * 3 if ligne.startswith(c * 3, i) else c
                i += len(guillemet)
                continue
            elif c in PARENTHESES:
                pile.append((c, num))
            elif c in ")]}":
                if pile and PARENTHESES[pile[-1][0]] == c:
                    pile.pop()
            i += 1
        if guillemet and len(guillemet) == 1:
            guillemet = None  # un texte simple s'arrête à la fin de la ligne
    return pile[-1] if pile else None


def _sans_textes(code):
    """Remplace chaque texte entre guillemets par "" : on ne cherche les signes que dans le code."""
    return re.sub(r"\"[^\"]*\"|'[^']*'", '""', code)


def _compile(source):
    try:
        compile(source, "<essai>", "exec")
        return True
    except (SyntaxError, ValueError):
        return False


def _syntaxe_precise(m, msg, code):
    """Erreurs reconnues au message précis de Python, ou à la ligne seule."""
    st = _sans_textes(code)
    if re.match(DEBUT_BLOC, code) and re.search(r"(?<![=(,\[:])\s*\{\s*\}?$", st) and not re.search(r"\bin\s*\{", st):
        return ("En Python, un bloc ne s'écrit pas avec des accolades { }.",
                "Termine la ligne par « : » et décale les lignes du bloc de 4 espaces. Supprime aussi "
                "l'accolade } de la fin.")
    if re.match(r"for\s*\([^)]*;", st) or re.match(r"for\s+\w+\s*=", st):
        return ("Cette boucle for n'est pas écrite comme en Python.",
                "Pour compter de 0 à 9, écris : for i in range(10):")
    if "unicodeescape" in m:
        return ("Dans un texte, le signe \\ a un sens spécial : Python ne peut pas lire ce chemin.",
                "Écris le chemin avec des / : \"C:/Users/...\", ou ajoute un r devant le texte : "
                "r\"C:\\Users\\...\"")
    if "unterminated string" in m or "invalid syntax" in m:
        sans_doubles = re.sub(r'"[^"]*"', '""', code)
        if re.search(r"'(?:[^'\"]*[^\w'\"])?(?:[ldjmtscn]|qu|aujourd)'[^\W\d_]", sans_doubles, re.I):
            return ("L'apostrophe à l'intérieur du texte est prise pour la fin du texte.",
                    "Entoure le texte de guillemets doubles : \"l'eau\" et non 'l'eau'.")
    if "f-string" in m:
        if "expecting '}'" in m:
            return ("Dans ce texte f\"...\", une accolade { n'est pas fermée, ou son contenu est mal écrit.",
                    "Chaque variable s'écrit entre deux accolades : f\"Bonjour {prenom}\"")
        if "single '}'" in m:
            return ("Dans ce texte f\"...\", une accolade } est en trop.",
                    "Chaque variable s'écrit entre deux accolades : f\"Bonjour {prenom}\". "
                    "Pour afficher une vraie accolade, écris }}.")
        return ("Dans ce texte f\"...\", ce qui est entre les accolades { } n'est pas correct.",
                "Mets entre les accolades une variable ou un calcul : f\"Total : {a + b}\"")
    r = re.match(r"(%s)\s*=(?!=)" % "|".join(keyword.kwlist), code)
    if r:
        return ("« %s » est un mot réservé de Python : il ne peut pas servir de nom de variable." % r.group(1),
                "Choisis un autre nom, par exemple « classe » ou « valeur ».")
    if "duplicate" in m and ("argument" in m or "parameter" in m):
        r = re.search(r"'(\w+)'", msg)
        return ("Deux paramètres de la fonction portent le même nom%s." % (" : « %s »" % r.group(1) if r else ""),
                "Donne un nom différent à chaque paramètre.")
    if "without a default follows" in m or "non-default argument follows" in m:
        return ("Un paramètre sans valeur par défaut est placé après un paramètre qui en a une.",
                "Mets d'abord les paramètres simples : def f(b, a=1): et non def f(a=1, b):")
    if "keyword argument repeated" in m:
        return ("Le même paramètre est donné deux fois dans cet appel.", "Garde une seule des deux valeurs.")
    if "expression cannot contain assignment" in m:
        return ("Entre les parenthèses, le signe = est mal placé.",
                "Pour comparer deux valeurs, utilise ==. Pour donner une valeur à une variable, "
                "fais-le sur une ligne à part, avant l'appel.")
    if "leading zeros" in m:
        return ("Un nombre entier ne peut pas commencer par 0.",
                "Écris 12 et non 012. Pour garder le zéro (numéro de téléphone, code postal), "
                "utilise un texte : \"012\".")
    if "after line continuation" in m:
        return ("Le signe \\ ne peut pas être utilisé ici.", "Pour diviser, utilise / (ou // pour la division entière).")
    if "one or more names after 'import'" in m:
        return ("Il manque ce que tu veux importer, après le mot import.",
                "Écris par exemple : import random, ou from math import sqrt")
    if "used prior to global" in m or "assigned to before global" in m:
        return ("La ligne global arrive trop tard : la variable a déjà été utilisée dans la fonction.",
                "Place la ligne global tout au début de la fonction.")
    if "is parameter and global" in m:
        return ("Cette variable est à la fois un paramètre de la fonction et une variable global.",
                "Supprime la ligne global, ou donne un autre nom au paramètre.")
    if "expected 'else' after" in m:
        return ("Ce « if » écrit sur une seule ligne n'a pas de « else ».",
                "Écris par exemple : x = 5 if a > 3 else 0. Sinon, écris un if normal sur plusieurs lignes.")
    if "follows an 'else' block" in m:
        return ("Ce elif est placé après le else.", "Le else doit toujours venir en dernier, après tous les elif.")
    if "after dictionary key" in m or ("forgot a comma" in m and
                                       re.search(r'\{(?:[^{}]*,)?\s*""\s+[\w\[(]', st)):
        return ("Dans ce dictionnaire, il manque « : » entre une clé et sa valeur.",
                "Écris par exemple : {\"pommes\": 3, \"poires\": 5}")
    if "expected '('" in m or re.match(r"def\s+\w+\s*:", code):
        if re.match(r"def\s+\w+\s+\w", code):
            return ("Un nom de fonction s'écrit en un seul mot, suivi de parenthèses.",
                    "Remplace les espaces du nom par des _ : def ma_fonction():")
        if code.startswith("def"):
            return ("Il manque les parenthèses après le nom de la fonction.",
                    "Même sans paramètre, écris les parenthèses : def ma_fonction():")
    if "cannot assign to" in m and not re.match(r"(if|elif|while|return|assert)\b", code):
        if re.match(r"[^\W\d]\w*(-[^\W\d]\w*)+\s*=(?!=)", code):
            return ("Un nom de variable ne peut pas contenir de tiret : Python le lit comme une soustraction.",
                    "Remplace le tiret par _ : ma_variable et non ma-variable.")
        r = re.match(r"([^=]+?)\s*=\s*([^\W\d]\w*)$", code)
        conseil = ("Écris la variable à gauche et le calcul à droite : resultat = a + b "
                   "(et non a + b = resultat).")
        if r and r.group(2) not in keyword.kwlist and "," not in r.group(1):
            conseil = "Écris dans l'autre sens : %s = %s" % (r.group(2), r.group(1))
        return ("À gauche du signe =, il doit y avoir un nom de variable.", conseil)
    return None


def _syntaxe_devinee(code):
    """Pour « invalid syntax » : erreurs fréquentes reconnues à la ligne."""
    st = _sans_textes(code)

    # --- Mots qui n'existent pas en Python ---
    r = re.match(r"([^\W\d]+)(\s+(?:si|que)\b)?", st)
    mot = (r.group(1) + (r.group(2) or "").strip()).lower() if r else ""
    if r and r.group(1) not in keyword.kwlist and not re.match(r"\s*[=.,\[]", st[r.end():]):
        if mot not in MOTS_ETRANGERS:
            mot = r.group(1).lower()
        if mot in MOTS_ETRANGERS:
            return ("« %s » n'existe pas en Python." % code[:r.end() if mot != r.group(1).lower() else r.end(1)],
                    "Écris « %s » à la place." % MOTS_ETRANGERS[mot])
        if mot in ("repeat", "répéter", "repeter", "répète", "repete"):
            return ("« %s » n'existe pas en Python." % r.group(1),
                    "Pour répéter 3 fois, écris : for i in range(3):")
        if re.match(r"(var|let|const|int|float|str|string)\s+\w+\s*(=|$)", st):
            return ("En Python, on ne met rien devant le nom d'une variable pour la créer.",
                    "Écris simplement le nom et sa valeur : x = 3")

    # --- Signes ---
    for faux, vrai in (("=>", ">="), ("=<", "<="), ("=!", "!="), ("===", "=="), ("<>", "!=")):
        if faux in st and (faux != "=!" or re.match(r"(if|elif|while)\b", code)):
            return ("Le signe « %s » n'existe pas en Python." % faux, "Écris « %s »." % vrai)
    r = re.search(r"([<>!=])\s+=(?!=)", st)
    if r:
        return ("Il y a un espace au milieu du signe « %s= »." % r.group(1),
                "Écris « %s= » sans espace.%s" % (r.group(1), " Pour donner une valeur à une variable, "
                                                  "un seul = suffit." if r.group(1) == "=" else ""))
    if "&&" in st:
        return ("Le signe « && » n'existe pas en Python.", "Écris « and » : if x > 0 and x < 10:")
    if "||" in st:
        return ("Le signe « || » n'existe pas en Python.", "Écris « or » : if x == 1 or x == 2:")
    r = re.search(r"(\w+)\s*(\+\+|--)\s*(?:[;):]|$)", st)
    if r:
        return ("« %s » n'existe pas en Python." % r.group(2),
                "Écris : %s %s= 1" % (r.group(1), r.group(2)[0]))
    if re.search(r"!(?!=)", st):
        return ("Le signe « ! » seul n'existe pas en Python.", "Pour dire le contraire, écris « not » : if not gagne:")
    if re.match(r"\w+\s*:=", st):
        return ("Le signe « := » ne s'utilise pas ici.", "Pour donner une valeur à une variable, écris simplement =.")
    r = re.search(r"[$?]", st)
    if r:
        return ("Le signe « %s » n'est pas utilisé en Python." % r.group(0), "Supprime-le.")

    # --- Boucles et conditions ---
    r = re.match(r"(?:if|elif|while)\b[^(\[{]*?(?<![\w.])(\d+),(\d+)", st)
    if r:
        return ("Un nombre à virgule s'écrit avec un point en Python.", "Écris %s.%s" % r.groups())
    if re.match(DEBUT_BLOC, code):
        r = re.search(r"\b(then|do|alors|faire)\s*:?$", st)
        if r:
            return ("« %s » n'existe pas en Python." % r.group(1),
                    "Termine simplement la ligne par « : ».")
        if re.match(r"for\s+in\b", st):
            return ("Il manque le nom de la variable entre for et in.", "Écris par exemple : for i in range(10):")
        if re.match(r"for\s+\w+(\s*,\s*\w+)*\s+(?!in\b)\w", st):
            return ("Il manque le mot « in » après la variable de la boucle for.",
                    "Écris par exemple : for i in range(10):")
        if re.match(r"for\b.*\brange\s+\w", st):
            return ("Il manque les parenthèses après range.", "Écris par exemple : for i in range(10):")
    r = re.search(r"\b(and|or)\s*(<=|>=|==|!=|<|>)", st)
    if r:
        return ("Après « %s », il faut une comparaison complète." % r.group(1),
                "Répète la variable : if x > 3 and x < 5: (et non if x > 3 and < 5:).")
    r = re.match(r"(else|elif|except|finally)\b", code)
    if r:
        debut = "if 1:\n pass\n" if r.group(1) in ("else", "elif") else "try:\n pass\n"
        if _compile(debut + code) or _compile(debut + code + " pass"):
            parent = "if" if r.group(1) in ("else", "elif") else "try"
            return ("Ce « %s » n'est rattaché à aucun « %s »." % (r.group(1), parent),
                    "Il doit avoir le même décalage que son « %s », et aucune ligne non décalée ne doit "
                    "les séparer." % parent)

    # --- Fonctions, importations ---
    if re.match(r"def\s+\w+\s*\((?:[^()]*,)?\s*(?:\d|\"\")", st):
        return ("Dans la définition d'une fonction, les parenthèses contiennent des noms, pas des valeurs.",
                "Écris def f(x): puis donne la valeur lors de l'appel : f(3)")
    if re.match(r"import\s+\w+\s+\w", st):
        return ("Pour importer plusieurs modules, il faut les séparer par une virgule.",
                "Écris par exemple : import math, random")
    if re.match(r'(import|from)\s+""', st):
        return ("Le nom d'un module s'écrit sans guillemets.", "Écris par exemple : import math")
    if re.match(r"from\s+[\w.]+$", st):
        return ("Il manque la fin de la ligne : que veux-tu importer ?", "Écris par exemple : from math import sqrt")
    if re.match(r"global\s+\w+\s*=", st):
        return ("La ligne global ne peut pas donner une valeur en même temps.",
                "Écris deux lignes : global x, puis x = 3")

    # --- Nombres, virgules, fin de ligne ---
    if re.search(r"\d\.\d+\.\d", st):
        return ("Un nombre ne peut contenir qu'un seul point.", "Si ce n'est pas un nombre (une version, une date), "
                "mets-le entre guillemets.")
    if re.search(r",\s*,", st):
        return ("Il y a deux virgules de suite.", "Supprime une virgule, ou ajoute la valeur qui manque entre les deux.")
    if re.search(r"[(\[][^)\]]*;", st):
        return ("Les valeurs se séparent par des virgules, pas par des points-virgules.",
                "Remplace « ; » par « , ».")
    r = re.search(r"(\*\*|//|[-+*/%=<>]=?|\b(?:and|or|not|in|is))\s*:?$", st)
    if r:
        return ("Il manque une valeur après « %s »." % r.group(1), "Complète la ligne, ou supprime ce signe.")
    if re.match(r"(if|for|while|def|with)\b.*:\s*(if|for|while|def|with|try)\b", st):
        return ("Deux instructions qui se terminent par « : » ne peuvent pas être sur la même ligne.",
                "Passe à la ligne après les premiers deux-points, et décale la suite de 4 espaces.")
    return None


def _expliquer_syntaxe(exc, lignes):
    """Renvoie (explication, conseil, ligne_corrigée_ou_None)."""
    msg = exc.msg or ""
    m = msg.lower()
    texte = (exc.text or "").rstrip("\n")
    code = _sans_commentaire(texte).strip()

    # --- Indentation -----------------------------------------------------
    if isinstance(exc, TabError) or "inconsistent use of tabs" in m:
        return ("Cette ligne mélange des tabulations et des espaces pour le décalage.",
                "Utilise uniquement des espaces (la touche Tab de Squama insère 4 espaces). "
                "Efface le décalage de la ligne et refais-le.", None)
    if isinstance(exc, IndentationError):
        if "expected an indented block" in m:
            return ("Python attendait un bloc de code décalé vers la droite (indenté) ici.",
                    "Après une ligne qui se termine par « : » (if, for, while, def...), "
                    "les lignes du bloc doivent être décalées de 4 espaces.", None)
        if "unexpected indent" in m:
            return ("Cette ligne est décalée vers la droite alors qu'elle ne devrait pas l'être.",
                    "Supprime les espaces au début de la ligne pour l'aligner avec la ligne du dessus.",
                    None)
        if "unindent does not match" in m:
            return ("Le décalage de cette ligne ne correspond à aucun bloc au-dessus.",
                    "Aligne-la exactement avec le bloc auquel elle appartient "
                    "(le même nombre d'espaces au début de la ligne).", None)
        return ("Le décalage (indentation) de cette ligne est incorrect.",
                "Chaque bloc doit être décalé de 4 espaces par rapport à la ligne qui le contient.",
                None)

    # --- Caractères interdits --------------------------------------------
    r = re.search(r"U\+([0-9A-Fa-f]{4,6})", msg)
    if r and ("invalid character" in m or "non-printable" in m):
        code_car = r.group(1).upper()
        quoi = CARACTERES_INTERDITS.get(code_car, "le caractère « %s », que Python ne comprend pas"
                                       % chr(int(code_car, 16)))
        return ("Cette ligne contient %s." % quoi,
                "Efface ce caractère et retape-le directement au clavier. Attention aux "
                "textes copiés depuis un traitement de texte ou une page web.", None)

    precise = _syntaxe_precise(m, msg, code)
    if precise:
        return precise + (None,)

    # --- Textes (guillemets) ---------------------------------------------
    if "triple-quoted" in m:
        return ("Un texte commencé par trois guillemets (\"\"\" ou ''') n'est jamais fermé.",
                "Ajoute les trois mêmes guillemets à la fin du texte.", None)
    if "unterminated string" in m or "eol while scanning" in m:
        return ("Un texte (entre guillemets) n'est pas fermé sur cette ligne.",
                "Un texte doit commencer et finir par le même guillemet : \"Bonjour\" ou 'Bonjour'.",
                None)

    # --- Parenthèses -----------------------------------------------------
    r = re.search(r"'(.)' was never closed", msg)
    if r:
        return ("{0} ouvert{1} ici n'est jamais fermé{1}.".format(NOMS_PARENTHESES[r.group(1)], FEMININ[r.group(1)]),
                "Ajoute le symbole fermant « %s » au bon endroit." % PARENTHESES.get(r.group(1), "?"), None)
    r = re.search(r"closing parenthesis '(.)' does not match opening parenthesis '(.)'", msg)
    if r:
        return ("%s ne correspond pas %s ouvert%s avant."
                % (NOMS_PARENTHESES[r.group(1)], A_PARENTHESE[r.group(2)], FEMININ[r.group(2)]),
                "Chaque ( se ferme avec ), chaque [ avec ] et chaque { avec }.", None)
    r = re.search(r"unmatched '(.)'", msg)
    if r:
        return ("%s est en trop : rien n'a été ouvert avant." % NOMS_PARENTHESES[r.group(1)],
                "Compte les parenthèses : il doit y avoir autant d'ouvrantes que de fermantes.", None)
    if "unexpected eof" in m or "was never closed" in m:
        trouve = _parenthese_non_fermee(lignes)
        if trouve:
            return ("%s n'est jamais fermé%s." % (NOMS_PARENTHESES[trouve[0]], FEMININ[trouve[0]]),
                    "Ajoute le symbole fermant « %s » au bon endroit." % PARENTHESES[trouve[0]], trouve[1])
        return ("Le programme s'arrête alors qu'une instruction n'est pas terminée.",
                "Vérifie les parenthèses, crochets et guillemets : sont-ils tous fermés ?", None)

    # --- Messages précis de Python ---------------------------------------
    if "missing parentheses in call to 'print'" in m:
        return ("print est une fonction : ce qu'on veut afficher doit être entre parenthèses.",
                "Écris par exemple : print(\"Bonjour\")", None)
    if "maybe you meant '=='" in m or ("cannot assign to" in m and "==" in m):
        return ("Le signe = sert à donner une valeur à une variable, pas à comparer.",
                "Pour comparer deux valeurs, utilise == (par exemple : if x == 3:).", None)
    # « else » ne prend jamais de condition (avant « expected ':' », que Python donne aussi ici).
    if re.match(r"else\s+if\b", code):
        return ("« else if » n'existe pas en Python.", "Écris « elif » à la place.", None)
    if re.match(r"else\b\s*[^\s:]", code):
        return ("else ne prend pas de condition : il s'applique dans tous les autres cas.",
                "Pour tester une autre condition, écris elif (par exemple : elif x == 1:). "
                "Sinon, écris simplement else: sans rien entre else et les deux-points.", None)
    if "expected ':'" in m:
        return ("Il manque les deux-points « : » à la fin de cette ligne.",
                "Les lignes qui commencent par if, elif, else, for, while, def ou class "
                "se terminent toujours par « : ».", None)
    if "invalid decimal literal" in m or "invalid digit" in m:
        return ("Un nombre est collé à des lettres.",
                "Un nom de variable ne peut pas commencer par un chiffre. Et pour multiplier, "
                "il faut écrire le signe * (2*x et non 2x).", None)
    if "perhaps you forgot a comma" in m:
        return ("Python pense qu'il manque une virgule entre deux éléments.",
                "Sépare les valeurs par des virgules, par exemple : print(\"Age :\", age)", None)
    if "'return' outside function" in m:
        return ("return est utilisé en dehors d'une fonction.",
                "return ne peut être utilisé qu'à l'intérieur d'une fonction (def). "
                "Vérifie le décalage de cette ligne.", None)
    if "'break' outside loop" in m or "'continue' not properly in loop" in m or "'continue' outside loop" in m:
        return ("break ou continue est utilisé en dehors d'une boucle.",
                "Ces mots ne fonctionnent qu'à l'intérieur d'une boucle for ou while. "
                "Vérifie le décalage de cette ligne.", None)
    if "positional argument follows keyword argument" in m:
        return ("Dans l'appel de fonction, une valeur simple est placée après une valeur nommée (nom=valeur).",
                "Mets d'abord les valeurs simples, puis les valeurs nommées : print(a, b, sep=\"-\")", None)
    if "expected 'except' or 'finally'" in m:
        return ("Un bloc try: doit être suivi d'un bloc except: (ou finally:).",
                "Ajoute un bloc except: aligné avec le try:.", None)
    if "cannot assign to" in m:
        return ("À gauche du signe =, il doit y avoir un nom de variable.",
                "Écris la variable à gauche et le calcul à droite : resultat = a + b "
                "(et non a + b = resultat).", None)

    # --- « invalid syntax » : on essaie de deviner -----------------------
    trouve = _parenthese_non_fermee(lignes[: (exc.lineno or 1) - 1])
    if trouve:
        return ("{0} ouvert{1} à la ligne {2} n'est jamais fermé{1}.".format(
                    NOMS_PARENTHESES[trouve[0]], FEMININ[trouve[0]], trouve[1]),
                "Ajoute le symbole fermant « %s » à la fin de l'instruction." % PARENTHESES[trouve[0]],
                trouve[1])
    devinee = _syntaxe_devinee(code)
    if devinee:
        return devinee + (None,)
    if re.match(r"(if|elif|while)\b", code) and re.search(r"(?<![=!<>])=(?!=)", code):
        return ("Le signe = sert à donner une valeur à une variable, pas à comparer.",
                "Pour comparer deux valeurs, utilise == (par exemple : if x == 3:).", None)
    if re.match(DEBUT_BLOC, code) and not code.endswith(":"):
        return ("Il manque probablement les deux-points « : » à la fin de cette ligne.",
                "Les lignes qui commencent par if, elif, else, for, while, def ou class "
                "se terminent toujours par « : ».", None)
    if code.count('"') % 2 == 1 or ('"' not in code and code.count("'") % 2 == 1):
        return ("Un texte (entre guillemets) n'est pas fermé sur cette ligne.",
                "Un texte doit commencer et finir par le même guillemet : \"Bonjour\" ou 'Bonjour'.",
                None)
    mot = re.match(r"([A-Za-z_]\w*)", code)
    if mot and mot.group(1) not in keyword.kwlist:
        s = _proche(mot.group(1), keyword.kwlist)
        if s:
            return ("Python ne comprend pas cette ligne.",
                    "Tu voulais peut-être écrire le mot-clé « %s » ?" % s, None)
    if code.endswith(":") and not re.match(r"(%s)\b" % "|".join(keyword.kwlist), code):
        return ("Cette ligne se termine par « : », mais il manque un mot au début (if, for, while, def...).",
                "Pour tester une condition, écris par exemple : if x == 3:", None)
    return ("Python ne comprend pas cette ligne : elle n'est pas écrite selon les règles du langage.",
            "Vérifie les deux-points « : » en fin de ligne, les parenthèses, les guillemets, "
            "les virgules... et regarde aussi la ligne juste au-dessus.", None)


# ---------------------------------------------------------------------------
# Erreurs d'exécution
# ---------------------------------------------------------------------------

def _nom_inconnu(exc, cadre, dossier):
    msg = str(exc)
    r = re.search(r"'(\w+)'", msg)
    nom = getattr(exc, "name", None) or (r.group(1) if r else "?")
    explication = "« %s » n'existe pas : Python ne connaît aucune variable ou fonction avec ce nom." % nom
    if nom in IMPORTS_OUBLIES:
        module = IMPORTS_OUBLIES[nom]
        return explication, ("« %s » vient du module %s. Ajoute en haut du programme : "
                             "from %s import %s" % (nom, module, module, nom))
    candidats = list(dir(builtins)) + keyword.kwlist
    if cadre is not None:
        variables = list(cadre.f_locals) + list(cadre.f_globals)
        candidats += variables
        if nom.lower() in NOMS_FRANCAIS and not _proche(nom, variables):
            return explication, "En Python, écris « %s »." % NOMS_FRANCAIS[nom.lower()]
    conseil = _conseil_suggestion(nom, candidats)
    if conseil is None:
        conseil = ("Vérifie l'orthographe (les majuscules comptent). Si c'est une variable, elle doit "
                   "recevoir une valeur (avec =) avant d'être utilisée. Si c'est un texte, "
                   "mets-le entre guillemets : \"%s\"." % nom)
    return explication, conseil


def _locale_sans_valeur(exc, cadre, dossier):
    r = re.search(r"'(\w+)'", str(exc))
    nom = r.group(1) if r else "?"
    return ("La variable « %s » est utilisée dans la fonction avant d'y avoir reçu une valeur." % nom,
            "Si « %s » est créée en dehors de la fonction, le mieux est de la donner en paramètre "
            "à la fonction et d'utiliser return. Sinon, ajoute « global %s » au début de la fonction."
            % (nom, nom))


def _module_introuvable(exc, cadre, dossier):
    nom = getattr(exc, "name", None) or "?"
    racine = nom.split(".")[0]
    if "is not a package" in str(exc):
        module, _, element = nom.rpartition(".")
        return ("On ne peut pas importer « %s » de cette façon." % nom,
                "Écris : from %s import %s" % (module, element))
    conseil = _conseil_suggestion(racine, _modules_standards())
    if conseil is None:
        conseil = ("Vérifie l'orthographe du nom. Seuls les modules standards de Python sont "
                   "disponibles dans Squama (math, random, turtle, time...).")
    return "Le module « %s » n'existe pas ou n'est pas disponible." % nom, conseil


def _importation(exc, cadre, dossier):
    msg = str(exc)
    r = re.search(r"cannot import name '(\w+)' from '([\w.]+)'", msg)
    if r:
        nom, module = r.group(1), r.group(2)
        if _fichier_masque(module, dossier) or "partially initialized" in msg:
            return ("Impossible d'importer « %s » depuis « %s »." % (nom, module), _conseil_masque(module))
        conseil = _conseil_suggestion(nom, dir(sys.modules.get(module)) if module in sys.modules else [])
        return ("Le module « %s » ne contient rien qui s'appelle « %s »." % (module, nom),
                conseil or "Vérifie l'orthographe (les majuscules comptent).")
    return "L'importation a échoué : %s" % msg, None


def _variable_de(nom, objet, cadre):
    """« x » ou « self.x » dans « x.nom » sur la ligne fautive, si c'est bien lui qui vaut objet."""
    if cadre is None:
        return None
    for chemin in re.findall(r"(?<![\w.\])])(\w+(?:\.\w+)*)\s*\.\s*%s\b" % re.escape(nom), _sans_textes(_ligne(cadre))):
        premier, *suite = chemin.split(".")
        valeur = cadre.f_locals.get(premier, cadre.f_globals.get(premier))
        for partie in suite:  # sans getattr, qui pourrait lancer du code de l'élève
            valeur = getattr(valeur, "__dict__", {}).get(partie)
        if valeur is objet:
            return chemin
    return None


def _conseil_autre_type(type_nom, nom, objet, cadre):
    """La méthode existe, mais pour un autre type : la variable n'a sans doute pas la valeur prévue."""
    types = [t for t in (list, str, dict, set) if t.__name__ != type_nom and hasattr(t, nom)][:2]
    if nom.startswith("_") or not types:
        return None
    voulu = " ou ".join(nom_type(t.__name__) for t in types)
    variable = _variable_de(nom, objet, cadre)
    if not variable:
        return "%s s'utilise avec %s. Vérifie la valeur placée avant le point." % (nom, voulu)
    exemple = {list: "[]", str: '""', dict: "{}", set: "set()"}[types[0]]
    return ("%s s'utilise avec %s, mais ici %s vaut %s. Vérifie les lignes qui donnent une valeur à %s, par exemple : %s = %s"
            % (nom, voulu, variable, _valeur_courte(objet, type_nom), variable, variable, exemple))


def _valeur_courte(objet, type_nom):
    """La valeur elle-même si c'est un nombre court (« 5 »), sinon son type."""
    if type(objet) in (int, float, bool) and (type(objet) is not int or abs(objet) < 10 ** 12):
        return repr(objet)
    return nom_type(type_nom)


def _attribut(exc, cadre, dossier):
    msg = str(exc)
    nom = getattr(exc, "name", None)
    r = re.search(r"module '([\w.]+)' has no attribute '(\w+)'", msg)
    if r:
        module, nom = r.group(1), r.group(2)
        if _fichier_masque(module, dossier) or "partially initialized" in msg:
            return ("Le module « %s » ne contient pas « %s »." % (module, nom), _conseil_masque(module))
        conseil = _conseil_suggestion(nom, dir(sys.modules.get(module)) if module in sys.modules else [])
        if module == "datetime" and nom in ("now", "today", "strptime"):
            conseil = "Le module contient un type du même nom. Écris : datetime.datetime.%s(...)" % nom
        return ("Le module « %s » ne contient rien qui s'appelle « %s »." % (module, nom),
                conseil or "Vérifie l'orthographe (les majuscules comptent).")
    r = re.search(r"'(\w+)' object has no attribute '(\w+)'", msg) or \
        re.search(r"type object '(\w+)' has no attribute '(\w+)'", msg)
    if r:
        type_nom, nom = r.group(1), r.group(2)
        if type_nom == "NoneType":
            conseil = ("Ta variable vaut None. Souvent, c'est parce qu'une fonction ne renvoie rien "
                       "(pas de return), ou parce que tu as écrit liste = liste.append(x) : "
                       "append, sort, reverse... modifient la liste et renvoient None. "
                       "Écris simplement liste.append(x).")
        else:
            objet = getattr(exc, "obj", None)
            if objet is None:
                objet = getattr(builtins, type_nom, None)
            conseil = _conseil_suggestion(nom, dir(objet)) if objet is not None else None
            if type_nom in ("list", "str", "tuple", "dict", "set") and nom in ("length", "size", "len", "longueur"):
                conseil = LONGUEUR
            autre_type = _conseil_autre_type(type_nom, nom, objet, cadre)
            if type_nom in NOMS_TYPES:  # plus sûr qu'un nom qui ressemble ; pas pour une classe de l'élève
                conseil = autre_type if conseil != LONGUEUR and autre_type else conseil
            conseil = METHODES.get((type_nom, nom)) or conseil or autre_type or "Vérifie l'orthographe, ou le type de la valeur avec print(type(...))."
        return ("%s n'a pas d'attribut ou de méthode « %s »." % (_majuscule(nom_type(type_nom)), nom),
                conseil)
    return "Attribut inconnu : %s" % (nom or msg), None


def _conseil_input(types):
    if "str" in types and ({"int", "float"} & set(types)):
        return ("Une des valeurs est un texte. Si elle vient de input(), transforme-la en nombre "
                "avec int() ou float() : age = int(input(\"Ton âge ? \"))")
    if "NoneType" in types:
        return ("Une des valeurs vaut None : une fonction sans return renvoie None. "
                "Vérifie que ta fonction se termine par return.")
    return "Vérifie le type de chaque valeur, par exemple avec print(type(x))."


def _arguments(nombre):
    return nombre.replace("from ", "de ").replace(" to ", " à ")


def _moins_un(nombre):
    """Retire self du nombre de valeurs annoncé par Python (« 2 », « from 1 to 3 »)."""
    return re.sub(r"\d+", lambda n: str(max(0, int(n.group()) - 1)), nombre)


def _trop_de_valeurs(r):
    nom, attendu, recu = r.groups()
    if _est_methode(nom):
        if attendu == "0":
            return ("La fonction « %s » de la classe n'a pas de paramètre self." % _nom_fonction(nom),
                    "Dans une classe, le premier paramètre de chaque fonction est self : def %s(self):"
                    % _nom_fonction(nom))
        attendu, recu = _moins_un(attendu), _moins_un(recu)
    return ("La fonction « %s » a reçu %s valeur(s) entre parenthèses, mais en attend %s."
            % (_nom_fonction(nom), recu, _arguments(attendu)),
            "Compare les valeurs données lors de l'appel avec la définition de la fonction (def).")


def _pas_convertible(r):
    """int(None), float([1])..."""
    return ("%s() ne peut pas transformer %s en nombre." % (r.group(1), nom_type(r.group(2))),
            "La valeur vaut None : une fonction sans return renvoie None." if r.group(2) == "NoneType" else
            "Pour une liste, transforme ses éléments un par un : %s(liste[0])" % r.group(1)
            if r.group(2) in ("list", "tuple") else "Donne un texte ou un nombre.")


def _texte_attendu(type_recu):
    return ("Python attendait un texte, mais a reçu %s." % nom_type(type_recu),
            "Transforme la valeur en texte avec str()." if type_recu in ("int", "float") else
            "Vérifie le type de la valeur avec print(type(x)).")


REGLES_TYPE = [
    (r"can only concatenate (list|tuple) \(not \"(\w+)\"\) to",
     lambda r: ("Avec +, %s ne peut être assemblé%s qu'avec %s, pas avec %s."
                % (nom_type(r.group(1)), "e" if r.group(1) == "list" else "",
                   "une autre liste" if r.group(1) == "list" else "un autre tuple", nom_type(r.group(2))),
                AJOUTER_LISTE if r.group(1) == "list" else "Pour un seul élément, écris (valeur,) avec une virgule.")),
    (r"sequence item (\d+): expected str instance, (\w+) found",
     lambda r: ("join ne peut assembler que des textes, mais la liste contient %s." % nom_type(r.group(2)),
                "Transforme d'abord chaque élément en texte : \", \".join(str(x) for x in liste)")),
    (r"'in <string>' requires string as left operand, not (\w+)",
     lambda r: ("On ne peut pas chercher %s dans un texte." % nom_type(r.group(1)),
                "Transforme la valeur cherchée en texte : if str(n) in texte:")),
    (r"must be real number, not (\w+)",
     lambda r: ("Python attendait un nombre, mais a reçu %s." % nom_type(r.group(1)),
                _conseil_input(["int", r.group(1)]))),
    (r"(int|float)\(\) argument must be .*, not '(\w+)'", _pas_convertible),
    (r"bad operand type for (\w+)\(\): '(\w+)'",
     lambda r: ("%s() ne fonctionne pas avec %s." % (r.group(1), nom_type(r.group(2))),
                _conseil_input(["int", r.group(2)]))),
    (r"type (\w+) doesn't define __round__ method",
     lambda r: ("round() ne fonctionne pas avec %s." % nom_type(r.group(1)),
                _conseil_input(["int", r.group(1)]))),
    (r"cannot unpack non-iterable (\w+) object",
     lambda r: ("Il y a plusieurs variables à remplir, mais une seule valeur : %s." % nom_type(r.group(1)),
                "Vérifie que ta fonction se termine par un return avec toutes les valeurs : return a, b"
                if r.group(1) == "NoneType" else
                "Il faut autant de valeurs que de variables : a, b = 1, 2")),
    (r"exceptions must derive from BaseException",
     lambda r: ("raise doit être suivi d'une erreur, pas d'un texte ou d'une autre valeur.",
                "Écris par exemple : raise ValueError(\"Le nombre doit être positif\")")),
    (r"([\w.<>]+)\(\) got multiple values for argument '(\w+)'",
     lambda r: ("Le paramètre « %s » de « %s » reçoit deux valeurs." % (r.group(2), _nom_fonction(r.group(1))),
                "Il est déjà rempli par une des premières valeurs de l'appel : donne-le une seule fois.")),
    (r"(sep|end) must be None or a string, not (\w+)",
     lambda r: ("Dans print(), %s doit être un texte, pas %s." % (r.group(1), nom_type(r.group(2))),
                "Mets la valeur entre guillemets : %s=\" \"" % r.group(1))),
    (r"write\(\) argument must be str, not (\w+)",
     lambda r: ("On ne peut écrire que du texte dans un fichier, pas %s." % nom_type(r.group(1)),
                "Transforme la valeur en texte : fichier.write(str(x))")),
    (r"(?:argument \d+|first arg|argument) must be str(?: or a tuple of str)?, not (\w+)",
     lambda r: _texte_attendu(r.group(1))),
    (r"^must be str or None, not (\w+)", lambda r: _texte_attendu(r.group(1))),
    (r"'(\w+)' object doesn't support item deletion",
     lambda r: ("On ne peut pas supprimer un élément %s." % _de(nom_type(r.group(1))),
                "Utilise une liste [ ] si tu dois supprimer des éléments." if r.group(1) == "tuple" else
                "Crée un nouveau texte, par exemple avec replace()." if r.group(1) == "str" else None)),
    (r"ord\(\) expected",
     lambda r: ("ord() attend un texte d'une seule lettre.", "Écris par exemple : ord(\"a\")")),
    (r"slice indices must be integers",
     lambda r: ("Dans liste[debut:fin], le début et la fin doivent être des nombres entiers.",
                "Utilise int(x) ou la division entière //.")),
    (r"not all arguments converted during string formatting",
     lambda r: ("Le signe % appliqué à un texte ne calcule pas un reste : il sert à remplir le texte.",
                "Si le texte contient un nombre venu de input(), transforme-le avec int(). "
                "Pour remplir un texte, utilise plutôt f\"Total : {x}\".")),
    (r"not enough arguments for format string|format: a real number is required",
     lambda r: ("Les valeurs données après % ne correspondent pas à ce que le texte attend.",
                "C'est plus simple avec un texte f : f\"Total : {x}\"")),
    (r"__init__\(\) should return None",
     lambda r: ("La fonction __init__ d'une classe ne doit rien renvoyer.", "Supprime le return de __init__.")),
    (r"(__\w+__) returned non-string",
     lambda r: ("La fonction %s doit renvoyer un texte." % r.group(1), "Utilise str() : return str(self.valeur)")),
    (r"'(\w+)' object is not an iterator",
     lambda r: ("next() ne fonctionne pas directement avec %s." % nom_type(r.group(1)),
                "Pour le premier élément d'une liste, écris : liste[0]")),
    (r"'module' object is not callable",
     lambda r: ("Tu utilises un module comme si c'était une fonction (avec des parenthèses).",
                "Écris le nom du module, un point, puis la fonction : random.randint(1, 6)")),
    (r"can only concatenate str \(not \"(\w+)\"\) to str",
     lambda r: ("Tu essaies de coller avec + un texte et %s." % nom_type(r.group(1)),
                "Pour afficher un nombre dans un texte, utilise str(nombre). Si le texte "
                "contient un nombre venu de input(), transforme-le avec int() ou float().")),
    (r"unsupported operand type\(s\) for (.+?): '(\w+)' and '(\w+)'",
     lambda r: ("L'opération « %s » est impossible entre %s et %s."
                % (r.group(1).replace(" or pow()", ""), nom_type(r.group(2)), nom_type(r.group(3))),
                "Si ces textes contiennent des nombres, transforme-les avec int() ou float()."
                if r.group(2) == r.group(3) == "str" else _conseil_input([r.group(2), r.group(3)]))),
    (r"bad operand type for unary (.+?): '(\w+)'",
     lambda r: ("L'opération « %s » est impossible sur %s." % (r.group(1), nom_type(r.group(2))),
                _conseil_input([r.group(2), "int"]))),
    (r"'(.+?)' not supported between instances of '(\w+)' and '(\w+)'",
     lambda r: ("Impossible de comparer avec « %s » %s et %s."
                % (r.group(1), nom_type(r.group(2)), nom_type(r.group(3))),
                _conseil_input([r.group(2), r.group(3)]))),
    (r"can't multiply sequence by non-int of type '(\w+)'",
     lambda r: ("Un texte ou une liste ne peut être multiplié que par un nombre entier, pas par %s."
                % nom_type(r.group(1)),
                _conseil_input(["str", "int"]) if r.group(1) == "str"
                else "Utilise int() pour obtenir un nombre entier.")),
    (r"'(\w+)' object is not callable",
     lambda r: ("Tu utilises %s comme si c'était une fonction (avec des parenthèses)." % nom_type(r.group(1)),
                "Deux causes fréquentes : un signe * oublié (écris 2*(x+1) et non 2(x+1)), ou une "
                "variable qui porte le nom d'une fonction (par exemple max = 5, puis max(...)).")),
    (r"'(\w+)' object is not subscriptable",
     lambda r: ("On ne peut pas utiliser des crochets [ ] sur %s." % nom_type(r.group(1)),
                {"NoneType": "La valeur vaut None : une fonction sans return renvoie None.",
                 "function": "Pour appeler une fonction, utilise des parenthèses ( ) et non des crochets [ ].",
                 "builtin_function_or_method": "Pour appeler une fonction, utilise des parenthèses ( ) "
                                               "et non des crochets [ ].",
                 "int": "Pour accéder aux chiffres d'un nombre, transforme-le d'abord en texte : str(n)[0]",
                 }.get(r.group(1), "Les crochets servent pour les textes, listes et dictionnaires."))),
    (r"(?:'(\w+)' object is not iterable|argument of type '(\w+)' is not (?:a container or )?iterable)",
     lambda r: ("On ne peut pas parcourir %s (avec for ou in)." % nom_type(r.group(1) or r.group(2)),
                "Pour répéter n fois, utilise range : for i in range(n):"
                if (r.group(1) or r.group(2)) in ("int", "float") else
                "La valeur vaut None : une fonction sans return renvoie None."
                if (r.group(1) or r.group(2)) == "NoneType" else
                "for et in fonctionnent avec un texte, une liste, un range ou un dictionnaire.")),
    (r"object of type '(\w+)' has no len\(\)",
     lambda r: ("len() ne fonctionne pas avec %s." % nom_type(r.group(1)),
                "len() compte les éléments d'un texte ou d'une liste. Pour compter les chiffres "
                "d'un nombre, transforme-le en texte : len(str(n))"
                if r.group(1) in ("int", "float") else None)),
    (r"'(\w+)' object cannot be interpreted as an integer",
     lambda r: ("Python attendait un nombre entier mais a reçu %s." % nom_type(r.group(1)),
                _conseil_input(["str", "int"]) if r.group(1) == "str" else
                "Utilise int(x) ou la division entière // pour obtenir un nombre entier.")),
    (r"([\w.<>]+)\(\) takes (.+?) positional arguments? but (\d+) (?:was|were) given",
     _trop_de_valeurs),
    (r"([\w.<>]+)\(\) takes no arguments",
     lambda r: ("La fonction « %s » ne prend aucune valeur entre parenthèses." % r.group(1),
                "Appelle-la avec des parenthèses vides : %s()" % r.group(1))),
    (r"([\w.<>]+)\(\) missing (\d+) required (?:positional |keyword-only )?arguments?: (.+)",
     lambda r: ("Il manque %s valeur(s) pour appeler « %s » : %s."
                % (r.group(2), _nom_fonction(r.group(1)), r.group(3).replace(" and ", " et ")),
                "Ajoute les valeurs manquantes entre les parenthèses lors de l'appel.")),
    (r"([\w.<>]+)\(\) got an unexpected keyword argument '(\w+)'",
     lambda r: ("La fonction « %s » n'a pas de paramètre nommé « %s »." % (_nom_fonction(r.group(1)), r.group(2)),
                "Vérifie l'orthographe du nom du paramètre.")),
    (r"(\w+)(?:\(\))? expected (at most |at least )?(\d+) arguments?, got (\d+)",
     lambda r: ("« %s » accepte %s%s valeur(s), mais en a reçu %s."
                % (r.group(1), {"at most ": "au plus ", "at least ": "au moins "}.get(r.group(2), ""),
                   r.group(3), r.group(4)),
                "Pour mettre plusieurs choses dans input(), assemble d'abord le texte : "
                "input(f\"Note de {prenom} ? \")" if r.group(1) == "input" else
                "range a besoin d'au moins un nombre : range(5) donne 0, 1, 2, 3, 4 ; "
                "range(1, 6) donne 1, 2, 3, 4, 5." if r.group(1) == "range" else None)),
    # Fonctions de Python écrites en C : abs(), len(), round()…
    (r"([\w.<>]+)\(\) takes (exactly |at most |at least )?(one|\d+) (?:positional )?arguments? \((\d+) given\)",
     lambda r: ("« %s » accepte %s%s valeur(s), mais en a reçu %s."
                % (r.group(1), {"exactly ": "", "at most ": "au plus ", "at least ": "au moins "}.get(r.group(2), ""),
                   "1" if r.group(3) == "one" else r.group(3), r.group(4)),
                "Vérifie les valeurs données entre les parenthèses.")),
    (r"([\w.<>]+)\(\) missing required argument '(\w+)'",
     lambda r: ("Il manque une valeur pour appeler « %s » (le paramètre « %s »)." % r.groups(),
                "Ajoute la valeur manquante entre les parenthèses.")),
    (r"([\w.<>]+)\(\) must have at least (two|\d+) arguments",
     lambda r: ("« %s » a besoin d'au moins %s valeurs entre les parenthèses."
                % (r.group(1), "2" if r.group(2) == "two" else r.group(2)),
                "Par exemple : map(int, liste) applique int à chaque élément de la liste."
                if r.group(1) == "map" else None)),
    (r"expected str, bytes or os.PathLike object, not (\w+)",
     lambda r: ("Python attendait un nom de fichier (un texte), mais a reçu %s." % nom_type(r.group(1)),
                "Écris le nom du fichier entre guillemets, par exemple open(\"donnees.txt\").")),
    (r"(?:list|tuple|string|str) indices must be integers(?: or slices)?, not '?(\w+)'?",
     lambda r: ("Entre les crochets, il faut un nombre entier, pas %s." % nom_type(r.group(1)),
                _conseil_input(["str", "int"]) if r.group(1) == "str" else
                "Utilise int(x) ou la division entière // pour obtenir un nombre entier.")),
    (r"string indices must be integers",
     lambda r: ("Entre les crochets d'un texte, il faut un nombre entier.",
                "Les lettres d'un texte sont numérotées 0, 1, 2...")),
    (r"'(\w+)' object does not support item assignment",
     lambda r: ("On ne peut pas modifier un élément %s." % _de(nom_type(r.group(1))),
                {"str": "Un texte ne peut pas être modifié lettre par lettre : crée un nouveau texte.",
                 "tuple": "Un tuple ne peut pas être modifié : utilise une liste [ ] à la place.",
                 "NoneType": "La valeur vaut None : une fonction sans return renvoie None."}
                .get(r.group(1)))),
    (r"unhashable type: '(\w+)'",
     lambda r: ("%s ne peut pas servir de clé de dictionnaire ni être mis dans un ensemble."
                % _majuscule(nom_type(r.group(1))),
                "Utilise un tuple ( ) à la place d'une liste.")),
]

REGLES_VALEUR = [
    (r"invalid literal for int\(\) with base \d+: (.*)",
     lambda r: ("Impossible de transformer le texte %s en nombre entier." % r.group(1),
                "Tu as validé sans rien écrire : il faut taper un nombre." if r.group(1) in ("''", '""') else
                "Pour un nombre à virgule, utilise float() et écris un point (3.5 et non 3,5)."
                if ("." in r.group(1) or "," in r.group(1)) else
                "Vérifie que c'est bien un nombre, sans lettres ni espaces.")),
    (r"could not convert string to float: (.*)",
     lambda r: ("Impossible de transformer le texte %s en nombre à virgule." % r.group(1),
                "Écris un point et non une virgule : 3.5 et non 3,5." if "," in r.group(1) else
                "Tu as validé sans rien écrire : il faut taper un nombre." if r.group(1) in ("''", '""') else
                "Vérifie que c'est bien un nombre, sans lettres ni espaces.")),
    (r"factorial\(\) not defined for negative",
     lambda r: ("La factorielle d'un nombre négatif n'existe pas.", "Vérifie que le nombre est positif ou nul.")),
    (r"math domain error|expected a (?:nonnegative|positive) input|expected a number in range",
     lambda r: ("Calcul mathématique impossible.",
                "Par exemple : la racine carrée d'un nombre négatif, ou le logarithme de 0 "
                "ou d'un nombre négatif.")),
    (r"list\.remove\(x\): x not in list",
     lambda r: ("L'élément que tu veux retirer n'est pas dans la liste.",
                "Vérifie d'abord qu'il y est : if x in liste:")),
    (r"(list|tuple)\.index\(x\): x not in",
     lambda r: ("La valeur cherchée n'est pas dans %s." % {"list": "la liste", "tuple": "le tuple"}[r.group(1)],
                "Vérifie d'abord qu'elle y est : if x in liste:")),
    (r"(.+) is not in list",
     lambda r: ("La valeur %s n'est pas dans la liste." % r.group(1),
                "Vérifie d'abord qu'elle y est : if x in liste:")),
    (r"substring not found",
     lambda r: ("Le morceau de texte cherché n'a pas été trouvé.",
                "Utilise plutôt find(), qui renvoie -1 au lieu de provoquer une erreur.")),
    (r"too many values to unpack \(expected (\d+)",
     lambda r: ("Il y a plus de valeurs que de variables pour les recevoir (%s variable(s))." % r.group(1),
                "Il faut autant de variables à gauche du = que de valeurs à droite.")),
    (r"not enough values to unpack \(expected (\d+), got (\d+)\)",
     lambda r: ("Il y a %s variable(s) mais seulement %s valeur(s)." % r.groups(),
                "Il faut autant de variables à gauche du = que de valeurs à droite.")),
    (r"not enough values to unpack",
     lambda r: ("Il n'y a pas assez de valeurs pour remplir toutes les variables.",
                "Il faut autant de variables à gauche du = que de valeurs à droite.")),
    (r"empty separator",
     lambda r: ("split() ne peut pas couper un texte avec un séparateur vide.",
                "Pour obtenir la liste des lettres, écris : list(texte)")),
    (r"range\(\) arg 3 must not be zero|slice step cannot be zero",
     lambda r: ("Le pas (le troisième nombre) ne peut pas être 0.",
                "Utilise 1 pour avancer, ou -1 pour reculer.")),
    (r"Sample larger than population",
     lambda r: ("Tu demandes plus d'éléments au hasard que la liste n'en contient.",
                "Vérifie la taille de la liste avec len().")),
    (r"^month must be in", lambda r: ("Ce mois n'existe pas.", "Le mois va de 1 à 12. L'ordre est : année, mois, jour.")),
    (r"^day .*(?:must be in|out of range)",
     lambda r: ("Ce jour n'existe pas dans ce mois.", "Vérifie le jour. L'ordre est : année, mois, jour.")),
    (r"^(hour|minute|second) must be in",
     lambda r: ("Cette heure n'existe pas.", "Les heures vont de 0 à 23, les minutes et secondes de 0 à 59.")),
    (r"time data (.+) does not match format (.+)",
     lambda r: ("La date %s n'est pas écrite selon le modèle %s." % r.groups(),
                "Par exemple, le modèle \"%d/%m/%Y\" correspond à 25/12/2026.")),
    (r"sleep length must be non-negative",
     lambda r: ("La durée d'une pause ne peut pas être négative.", "Donne un nombre de secondes positif.")),
    (r"requires at least (?:one|two|\d+) data points?|no (?:median|mode) for empty data",
     lambda r: ("La liste ne contient pas assez de valeurs pour ce calcul.",
                "Vérifie que la liste n'est pas vide avant : if len(liste) > 0:")),
    (r"Unknown format code '(.)' for object of type '(\w+)'",
     lambda r: ("Le format « %s » ne fonctionne pas avec %s." % (r.group(1), nom_type(r.group(2))),
                "Transforme d'abord le texte en nombre avec int() ou float()." if r.group(2) == "str" else
                "Pour deux chiffres après la virgule, écris : f\"{x:.2f}\"")),
    (r"Single '([{}])' encountered in format string",
     lambda r: ("Une accolade %s est seule dans ce texte." % r.group(1),
                "Les accolades vont par deux : \"Bonjour {}\".format(prenom)")),
    (r"invalid mode: (.+)",
     lambda r: ("Le mode d'ouverture %s n'existe pas." % r.group(1),
                "Utilise \"r\" pour lire, \"w\" pour écrire (efface le contenu) ou \"a\" pour ajouter à la fin.")),
    (r"I/O operation on closed file",
     lambda r: ("Le fichier est déjà fermé.",
                "Lis ou écris avant close(), ou à l'intérieur du bloc with open(...).")),
    (r"^not readable", lambda r: ("Ce fichier est ouvert pour écrire, pas pour lire.",
                                  "Ouvre-le en lecture : open(\"fichier.txt\", \"r\")")),
    (r"^not writable", lambda r: ("Ce fichier est ouvert pour lire, pas pour écrire.",
                                  "Ouvre-le en écriture : open(\"fichier.txt\", \"w\") efface son contenu, "
                                  "\"a\" ajoute à la fin.")),
    (r"chr\(\) arg not in range", lambda r: ("Aucun caractère ne correspond à ce nombre.",
                                            "Les lettres de a à z vont de chr(97) à chr(122).")),
    (r"Exceeds the limit \((\d+) digits\)",
     lambda r: ("Ce nombre a plus de %s chiffres : Python refuse de le convertir." % r.group(1),
                "Vérifie ton calcul : une puissance ou une boucle donne peut-être un nombre immense.")),
    (r"^(?:Expecting|Extra data|Unterminated string|Invalid control|Illegal trailing)",
     lambda r: ("Ce texte n'est pas du JSON correct.",
                "En JSON, les textes et les clés s'écrivent avec des guillemets doubles : {\"nom\": \"Léa\"}")),
    (r"empty range",
     lambda r: ("Le tirage au hasard est impossible : l'intervalle est vide.",
                "Dans randint(a, b), a doit être plus petit ou égal à b.")),
    (r"(max|min)\(\) (?:arg is an empty sequence|iterable argument is empty)",
     lambda r: ("Impossible de calculer %s() d'une liste vide." % r.group(1),
                "Vérifie que la liste contient des éléments avant d'appeler %s()." % r.group(1))),
]


def _par_regles(regles, exc, defaut):
    msg = str(exc)
    for motif, fabrique in regles:
        r = re.search(motif, msg)
        if r:
            return fabrique(r)
    return defaut(msg), _conseil_input([])


# --- Opérations entre un texte et un nombre ----------------------------------
# Python donne le même message pour « "Age : " + age » (on veut afficher) et pour
# « age + 10 » où age vient de input() (on veut calculer). On regarde donc la ligne
# et les vraies valeurs des variables pour donner le bon conseil.

SYMBOLES = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.FloorDiv: "//",
            ast.Mod: "%", ast.Pow: "**"}
COMPARAISONS = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">="}
INCONNU = object()


def _valeur_simple(noeud, cadre):
    """Valeur d'une constante ou d'une variable (INCONNU pour le reste)."""
    if isinstance(noeud, ast.Constant):
        return noeud.value
    if isinstance(noeud, ast.Name) and cadre is not None:
        for espace in (cadre.f_locals, cadre.f_globals):
            if noeud.id in espace:
                return espace[noeud.id]
    return INCONNU


def _est_nombre_en_texte(valeur):
    try:
        float(str(valeur).strip().replace(",", "."))
        return True
    except ValueError:
        return False


def _ligne_input(nom, cadre):
    """Cherche la ligne « nom = input(...) » dans le fichier. Renvoie (numéro, correction) ou None."""
    if cadre is None:
        return None
    fichier = cadre.f_code.co_filename
    motif = re.compile(r"^(\s*)%s\s*=\s*(input\(.*\))\s*(#.*)?$" % re.escape(nom))
    for numero, ligne in enumerate(linecache.getlines(fichier), start=1):
        r = motif.match(ligne.rstrip("\n"))
        if r:
            return numero, "%s = int(%s)" % (nom, r.group(2))
    return None


def _operation_texte_nombre(cadre, code):
    """Analyse « texte + nombre » sur la ligne. Renvoie (explication, conseil) ou None."""
    try:
        arbre = ast.parse(code.strip())
    except SyntaxError:
        return None
    for noeud in ast.walk(arbre):
        if isinstance(noeud, ast.BinOp) and type(noeud.op) in SYMBOLES:
            gauche, droite, symbole = noeud.left, noeud.right, SYMBOLES[type(noeud.op)]
        elif isinstance(noeud, ast.Compare) and len(noeud.ops) == 1 and type(noeud.ops[0]) in COMPARAISONS:
            gauche, droite, symbole = noeud.left, noeud.comparators[0], COMPARAISONS[type(noeud.ops[0])]
        else:
            continue
        vg, vd = _valeur_simple(gauche, cadre), _valeur_simple(droite, cadre)
        for texte, v_texte, autre, v_autre in ((gauche, vg, droite, vd), (droite, vd, gauche, vg)):
            if not isinstance(v_texte, str):
                continue
            if v_autre is not INCONNU and not isinstance(v_autre, (int, float)):
                continue
            expression = ast.get_source_segment(code.strip(), noeud) or symbole

            # Cas 1 : une variable contient un nombre écrit en texte (souvent venu de input()).
            if isinstance(texte, ast.Name) and _est_nombre_en_texte(v_texte):
                nom = texte.id
                explication = ("La variable « %s » contient le texte %r et non un nombre : "
                               "Python ne peut pas calculer « %s »." % (nom, v_texte, expression))
                trouve = _ligne_input(nom, cadre)
                if trouve:
                    conseil = ("input() donne toujours du texte. Transforme-le en nombre dès la saisie, "
                               "ligne %d : %s" % trouve)
                else:
                    conseil = ("Transforme le texte en nombre avec int() (nombre entier) ou float() "
                               "(nombre à virgule) : int(%s)" % nom)
                return explication, conseil

            # Cas 2 : on veut coller un nombre dans un texte pour l'afficher.
            if symbole == "+":
                morceau = ast.get_source_segment(code.strip(), autre) or "valeur"
                explication = "On ne peut pas coller avec + un texte et un nombre."
                conseil = ("Pour mettre un nombre dans un texte, transforme-le en texte avec str() : "
                           "str(%s). Dans print(), tu peux aussi séparer les valeurs par des virgules."
                           % morceau)
                return explication, conseil
    return None


def _remplissage(exc, cadre):
    """« a, b = ... » ou « for a, b in ... » : conseil selon ce qu'il y a sur la ligne."""
    if "unpack" not in str(exc):
        return None
    code = _ligne(cadre)
    r = re.match(r"for\s+\w+\s*,\s*\w+\s+in\s+(\w+)\s*:", code)
    if r and isinstance(_valeur_simple(ast.Name(id=r.group(1)), cadre), dict):
        return ("Parcourir un dictionnaire donne seulement ses clés, pas ses valeurs.",
                "Pour avoir les deux, écris : for cle, valeur in %s.items():" % r.group(1))
    if re.search(r"=\s*input\(", code) and "split" not in code:
        return ("input() donne un seul texte : il ne remplit pas plusieurs variables.",
                "Utilise un input() par variable, ou coupe le texte aux espaces : a, b = input().split()")
    return None


def _virgule_decimale(cadre):
    """« x = 1,5 » crée deux valeurs (un tuple) : l'erreur n'arrive que plus tard, au premier calcul."""
    code = _ligne(cadre)
    r = re.search(r"[-+*/=]=?\s*-?(\d+),(\d+)\s*(?:#.*)?$", _sans_textes(code))
    if r:
        return ("%s,%s n'est pas un nombre : avec une virgule, Python crée deux valeurs." % r.groups(),
                "Écris un point : %s.%s" % r.groups())
    if cadre is None:
        return None
    for nom in re.findall(r"[^\W\d]\w*", _sans_textes(code)):
        if not isinstance(_valeur_simple(ast.Name(id=nom), cadre), tuple):
            continue
        motif = re.compile(r"\s*%s\s*=\s*(-?\d+),(\d+)\s*(?:#.*)?$" % re.escape(nom))
        for numero, ligne in enumerate(linecache.getlines(cadre.f_code.co_filename), start=1):
            r = motif.match(ligne)
            if r:
                return ("« %s » n'est pas un nombre : écrit avec une virgule, %s,%s crée deux valeurs."
                        % ((nom,) + r.groups()),
                        "Écris un point, ligne %d : %s = %s.%s" % ((numero, nom) + r.groups()))
    return None


def _type(exc, cadre, dossier):
    msg = str(exc)
    if "tuple" in msg:
        virgule = _virgule_decimale(cadre)
        if virgule:
            return virgule
    remplissage = _remplissage(exc, cadre)
    if remplissage:
        return remplissage
    if cadre is not None and ("concatenate str" in msg or "unsupported operand" in msg
                              or "not supported between" in msg):
        code = linecache.getline(cadre.f_code.co_filename, cadre.f_lineno)
        analyse = _operation_texte_nombre(cadre, code)
        if analyse:
            return analyse
    r = re.search(r"'(int|float)' (?:object )?is not (?:a container or )?iterable", msg)
    code = _ligne(cadre)
    if r and code and not re.match(r"for\b.*\bin\s+[\w.]+\s*:", code):
        if re.search(r"\bin\b", code) and "for" not in code:
            return ("« in » ne peut pas chercher dans %s." % nom_type(r.group(1)),
                    "in fonctionne avec un texte, une liste ou un dictionnaire : if x in [1, 2, 3]:")
        return ("Python attendait une liste (ou un texte), mais a reçu %s." % nom_type(r.group(1)),
                "Mets les valeurs dans une liste, par exemple : max([3, 5])")
    return _par_regles(REGLES_TYPE, exc,
                       lambda msg: "Une opération a été faite avec une valeur du mauvais type (%s)." % msg)


def _valeur(exc, cadre, dossier):
    remplissage = _remplissage(exc, cadre)
    if remplissage:
        return remplissage
    expl, conseil = _par_regles(REGLES_VALEUR, exc,
                                lambda msg: "Une valeur n'est pas correcte pour cette opération : %s" % msg)
    if conseil == _conseil_input([]):
        conseil = None
    return expl, conseil


def _indice(exc, cadre, dossier):
    msg = str(exc)
    if "Cannot choose from an empty sequence" in msg:
        return ("Impossible de choisir au hasard : la liste est vide.",
                "Vérifie que la liste contient des éléments avant : if len(liste) > 0:")
    if "Replacement index" in msg:
        return ("Le texte contient plus d'accolades {} que de valeurs données à format().",
                "Donne une valeur par accolade, ou utilise un texte f : f\"Bonjour {prenom}\"")
    if "pop index out of range" in msg:
        return ("Tu veux retirer un élément qui n'existe pas : le numéro donné à pop() est trop grand.",
                "Les numéros commencent à 0. Pour retirer le dernier élément, écris : liste.pop()")
    if "assignment index out of range" in msg and not _ligne(cadre).startswith("del"):
        return ("On ne peut pas ajouter un élément en écrivant liste[i] = ... après la fin de la liste.",
                "Pour ajouter un élément à la fin d'une liste, utilise liste.append(valeur).")
    if "pop from" in msg:
        return ("Impossible de retirer un élément : la liste est vide.",
                "Vérifie que la liste n'est pas vide avant : if len(liste) > 0:")
    quoi = "une lettre" if "string" in msg else "un élément"
    return ("Tu demandes %s qui n'existe pas : le numéro entre crochets (l'indice) est en dehors des limites." % quoi,
            "Les indices commencent à 0 : une liste de 5 éléments va de l'indice 0 à l'indice 4. "
            "Utilise len() pour connaître la taille.")


def _cle(exc, cadre, dossier):
    cle = repr(exc.args[0]) if exc.args else "?"
    code = _ligne(cadre)
    if "empty set" in cle or "dictionary is empty" in cle:
        return ("Impossible de retirer un élément : il n'y en a plus.",
                "Vérifie avant qu'il reste des éléments, avec len().")
    if ".remove(" in code:
        return ("L'élément %s n'est pas dans l'ensemble." % cle, "Vérifie d'abord qu'il y est : if x in ensemble:")
    if ".format(" in code:
        return ("Le texte contient {%s}, mais format() n'a pas reçu cette valeur." % exc.args[0],
                "Utilise plutôt un texte f : f\"Bonjour {prenom}\"")
    return ("La clé %s n'existe pas dans le dictionnaire." % cle,
            "Vérifie l'orthographe (majuscules comprises), ou teste d'abord : if cle in dico:")


def _division_zero(exc, cadre, dossier):
    return ("Division par zéro : c'est impossible, en Python comme en maths.",
            "Vérifie la valeur du diviseur avant de diviser, par exemple avec : if b != 0:")


def _recursion(exc, cadre, dossier):
    return ("Ta fonction s'appelle elle-même sans jamais s'arrêter (récursion infinie).",
            "Vérifie qu'il existe un cas de base où la fonction ne s'appelle plus, et que chaque "
            "appel s'en rapproche.")


def _fichier_introuvable(exc, cadre, dossier):
    return ("Le fichier « %s » est introuvable." % (exc.filename or "?"),
            "Le fichier doit être dans le même dossier que ton programme (%s). Vérifie aussi "
            "l'orthographe et l'extension (.txt, .csv...)." % dossier)


def _permission(exc, cadre, dossier):
    return ("Tu n'as pas le droit d'accéder au fichier « %s »." % (exc.filename or "?"),
            "Il est peut-être ouvert dans un autre logiciel, ou c'est un dossier et non un fichier.")


def _systeme(exc, cadre, dossier):
    if isinstance(exc, IsADirectoryError):
        return ("« %s » est un dossier, pas un fichier." % (exc.filename or "?"),
                "Ajoute le nom du fichier, par exemple : \"dossier/donnees.txt\"")
    if isinstance(exc, FileExistsError):
        return ("« %s » existe déjà." % (exc.filename or "?"), "Choisis un autre nom, ou vérifie avant avec os.path.exists().")
    return "Erreur liée à un fichier ou au système : %s" % exc, None


def _encodage(exc, cadre, dossier):
    return ("Impossible de lire ou d'écrire ce texte avec cet encodage.",
            "Pour lire un fichier, précise l'encodage : open(\"fichier.txt\", encoding=\"utf-8\")")


def _depassement(exc, cadre, dossier):
    return ("Le nombre est trop grand pour être calculé.",
            "Les nombres à virgule (float) ont une limite. Vérifie ta formule, ou utilise des nombres entiers.")


def _assertion(exc, cadre, dossier):
    detail = " Message : %s" % exc if str(exc) else ""
    return "Une vérification (assert) a échoué : la condition est fausse.%s" % detail, None


def _fin_saisie(exc, cadre, dossier):
    return "Le programme attendait une saisie (input) mais aucune n'est arrivée.", None


def _memoire(exc, cadre, dossier):
    return ("Le programme utilise trop de mémoire.",
            "Une boucle crée peut-être une liste qui grandit sans fin.")


def _execution(exc, cadre, dossier):
    msg = str(exc)
    if "changed size during iteration" in msg or "changed during iteration" in msg:
        quoi = "L'ensemble" if msg.startswith("Set") else "Le dictionnaire"
        return ("%s a été modifié pendant que la boucle for le parcourt." % quoi,
                "Parcours une copie : for x in list(...):")
    if "No active exception" in msg:
        return ("raise est utilisé seul, alors qu'aucune erreur n'est en cours.",
                "Écris par exemple : raise ValueError(\"message\")")
    return msg or "Le programme s'est arrêté pendant l'exécution.", None


def _pas_ecrit(exc, cadre, dossier):
    return ("Cette partie du programme n'est pas encore écrite%s." % (" : %s" % exc if str(exc) else ""),
            "Remplace raise NotImplementedError par le vrai code.")


def _plus_rien(exc, cadre, dossier):
    return ("next() ne trouve plus aucun élément à lire.", "Une boucle for s'arrête toute seule à la fin.")


def _autre(exc, cadre, dossier):
    """Erreurs propres à un module (turtle, tkinter), et tout le reste."""
    msg, nom = str(exc), type(exc).__name__
    if nom == "TurtleGraphicsError":
        r = re.search(r"bad color string: (.*)", msg)
        if r:
            anglais = COULEURS.get(r.group(1).strip().lower())
            return ("turtle ne connaît pas la couleur « %s »." % r.group(1),
                    "Les couleurs s'écrivent en anglais : \"%s\"" % anglais if anglais else
                    "Les couleurs s'écrivent en anglais : \"red\", \"blue\", \"green\", \"yellow\"...")
        if "bad color" in msg:
            return ("turtle ne comprend pas cette couleur.",
                    "Pour utiliser des nombres de 0 à 255, écris d'abord : turtle.colormode(255)")
        r = re.search(r"no shape named (.*)", msg, re.I)
        if r:
            return ("turtle ne connaît pas la forme « %s »." % r.group(1),
                    "Formes possibles : \"arrow\", \"turtle\", \"circle\", \"square\", \"triangle\", \"classic\".")
    return msg or "Le programme s'est arrêté sur une erreur « %s »." % nom, None


EXPLICATIONS = [
    (UnboundLocalError, _locale_sans_valeur),
    (NameError, _nom_inconnu),
    (ModuleNotFoundError, _module_introuvable),
    (ImportError, _importation),
    (AttributeError, _attribut),
    (UnicodeError, _encodage),
    (TypeError, _type),
    (ValueError, _valeur),
    (IndexError, _indice),
    (KeyError, _cle),
    (ZeroDivisionError, _division_zero),
    (RecursionError, _recursion),
    (FileNotFoundError, _fichier_introuvable),
    (PermissionError, _permission),
    (OSError, _systeme),
    (OverflowError, _depassement),
    (AssertionError, _assertion),
    (EOFError, _fin_saisie),
    (MemoryError, _memoire),
    (StopIteration, _plus_rien),
    (NotImplementedError, _pas_ecrit),
    (RuntimeError, _execution),
    (Exception, _autre),
]


# ---------------------------------------------------------------------------
# Fonction principale
# ---------------------------------------------------------------------------

def _categorie(exc):
    for classe, nom in CATEGORIES:
        if isinstance(exc, classe):
            return nom
    return "Erreur (%s)" % type(exc).__name__


def _cadre_eleve(exc, dossier):
    """Dernier endroit de la pile d'appels qui se trouve dans un fichier de l'élève."""
    choix = None
    tb = exc.__traceback__
    while tb is not None:
        fichier = tb.tb_frame.f_code.co_filename
        if not fichier.startswith("<") and os.path.dirname(os.path.abspath(fichier)) == dossier:
            choix = tb
        tb = tb.tb_next
    if choix is None:
        return None, None, None, None
    return choix.tb_frame, choix.tb_lineno, choix.tb_frame.f_code.co_filename, _colonnes(choix)


def _colonnes(tb):
    """Colonnes (début, fin), comptées depuis 0, de l'instruction qui a échoué sur sa ligne,
    ou None si Python ne les connaît pas (ou si l'instruction déborde sur plusieurs lignes)."""
    try:
        positions = list(tb.tb_frame.f_code.co_positions())
        debut_l, fin_l, debut, fin = positions[tb.tb_lasti // 2]
    except (AttributeError, IndexError, ValueError, TypeError):
        return None
    if debut_l != tb.tb_lineno or fin_l != debut_l or debut is None or fin is None or fin <= debut:
        return None
    return debut, fin


def expliquer(exc, fichier_principal):
    """Décrit une erreur en français.

    Renvoie un dictionnaire : type (nom Python de l'erreur, ex. SyntaxError),
    categorie, fichier, ligne, code, colonnes (début et fin de la partie fautive
    de la ligne, ou None), fonction, explication, conseil,
    original (le message Python d'origine).
    """
    fichier_principal = os.path.abspath(fichier_principal)
    dossier = os.path.dirname(fichier_principal)
    fonction = None
    colonnes = None

    if isinstance(exc, SyntaxError):
        fichier = os.path.abspath(exc.filename) if exc.filename else fichier_principal
        try:
            with open(fichier, encoding="utf-8") as f:
                lignes = f.read().split("\n")
        except OSError:
            lignes = []
        explication, conseil, ligne_corrigee = _expliquer_syntaxe(exc, lignes)
        ligne = ligne_corrigee or exc.lineno
        if ligne and 0 < ligne <= len(lignes):
            code = lignes[ligne - 1]
        else:
            code = exc.text or ""
        original = "%s: %s" % (type(exc).__name__, exc.msg)
        # Colonnes données par Python (comptées depuis 1), seulement si elles portent sur cette ligne.
        if ligne == exc.lineno and exc.offset:
            fin = getattr(exc, "end_offset", None)
            if not fin or getattr(exc, "end_lineno", ligne) != ligne or fin <= exc.offset:
                fin = exc.offset + 1
            colonnes = (exc.offset - 1, fin - 1)
    else:
        cadre, ligne, fichier, colonnes = _cadre_eleve(exc, dossier)
        code = linecache.getline(fichier, ligne) if fichier else ""
        if cadre is not None and cadre.f_code.co_name not in ("<module>",):
            fonction = cadre.f_code.co_name
        explication, conseil = "%s" % exc, None
        # L'élève a écrit lui-même « raise ValueError("...") » : on montre simplement son message.
        volontaire = bool(str(exc)) and re.match(
            r"raise\s+%s\b" % re.escape(type(exc).__name__), (code or "").strip()) \
            and not isinstance(exc, NotImplementedError)
        if volontaire:
            explication = "Le programme a signalé lui-même une erreur (raise) : %s" % exc
        for classe, fabrique in [] if volontaire else EXPLICATIONS:
            if isinstance(exc, classe):
                explication, conseil = fabrique(exc, cadre, dossier)
                break
        original = "%s: %s" % (type(exc).__name__, exc) if str(exc) else type(exc).__name__

    code = (code or "").strip("\n").rstrip()
    if colonnes and not isinstance(exc, SyntaxError):
        # Dans la pile d'appels, Python compte les colonnes en octets (UTF-8) : on les ramène en caractères.
        octets = code.encode("utf-8")
        colonnes = tuple(len(octets[:c].decode("utf-8", "ignore")) for c in colonnes)
    if colonnes and colonnes[0] >= len(code):
        colonnes = None

    return {
        "type": type(exc).__name__,
        "categorie": _categorie(exc),
        "fichier": fichier,
        "ligne": ligne,
        "code": code,
        "colonnes": list(colonnes) if colonnes else None,
        "fonction": fonction,
        "explication": explication,
        "conseil": conseil,
        "original": original,
    }
