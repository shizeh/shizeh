"""Serpent de shizeh.

Les contributions GitHub forment le mot SHIZEH, et un serpent vient les manger
en grandissant. Chaque case du mot prend la couleur d'une vraie journée : les
jours les plus récents remplissent les lettres, du plus ancien au plus récent.

    python serpent.py           génère dist/ à partir des vraies contributions
    python serpent.py --demo    génère dist/ avec des couleurs inventées
"""
import json
import math
import os
import random
import sys
import urllib.request
from collections import deque

UTILISATEUR = "shizeh"
MOT = """
.######..##...##..####..#######..#######..##...##
##.......##...##...##........##..##.......##...##
##.......##...##...##......##....##.......##...##
.#####...#######...##.....##.....#####....#######
.....##..##...##...##....##......##.......##...##
.....##..##...##...##...##.......##.......##...##
######...##...##..####..#######..#######..##...##
"""
THEMES = {
    "dark": dict(vide="#161b27", cases=["#5b3a99", "#7d4ccb", "#a66cf0", "#d3aaff"],
                 corps="#3fae80", tete="#6fe0ae", oeil="#0d1117", langue="#ff6f91"),
    "light": dict(vide="#ecebf3", cases=["#c9aef0", "#a677e6", "#7f3fd0", "#561f9c"],
                  corps="#3aa678", tete="#1f8a5f", oeil="#ffffff", langue="#e0456b"),
}
PAS, MARGE = 16, 24          # taille d'une case, bordure autour de la grille
SECONDES_PAR_CASE = 0.11     # plus petit = serpent plus rapide
LECTURE = 2.5                # secondes pour lire le mot avant l'arrivée du serpent
PAUSE = 1.5                  # secondes de grille vide à la fin
SEGMENTS = 34                # longueur finale du serpent
LARGEUR = 53
NIVEAUX = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
           "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def contributions():
    """Renvoie les niveaux (0 à 4) de chaque jour, du plus ancien au plus récent."""
    requete = """query($login:String!){user(login:$login){contributionsCollection{
      contributionCalendar{weeks{contributionDays{contributionLevel}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": requete, "variables": {"login": UTILISATEUR}}).encode(),
        headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
                 "User-Agent": "serpent-jardin"})
    with urllib.request.urlopen(req, timeout=30) as r:
        rep = json.load(r)
    if rep.get("errors"):
        sys.exit(f"Erreur GitHub : {rep['errors']}")
    semaines = rep["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [NIVEAUX[j["contributionLevel"]] for s in semaines for j in s["contributionDays"]]


def demo():
    random.seed(9)
    return random.choices([0, 1, 2, 3, 4], [5, 4, 3, 2, 2], k=365)


def lettres(niveaux):
    """Renvoie {(colonne, ligne): niveau de 1 à 4} pour les cases du mot."""
    lignes = MOT.split()
    debut = (LARGEUR - max(map(len, lignes))) // 2
    cases = sorted((x + debut, y) for y, l in enumerate(lignes)
                   for x, c in enumerate(l) if c == "#")
    recents = ([1] * len(cases) + niveaux)[-len(cases):]
    return {c: max(1, n) for c, n in zip(cases, recents)}


def chemin(depart, direction, but, largeur):
    """Plus court trajet sans demi-tour sur place."""
    file, vus = deque([(depart, direction, ())]), {(depart, direction)}
    while file:
        (x, y), d, trajet = file.popleft()
        if (x, y) == but:
            return trajet, d
        for n in (d, (d[1], d[0]), (-d[1], -d[0])):
            p = (x + n[0], y + n[1])
            if -4 <= p[0] <= largeur + 3 and -1 <= p[1] <= 7 and (p, n) not in vus:
                vus.add((p, n))
                file.append((p, n, trajet + (p,)))


def parcours(jours, largeur):
    pos, d = (-4, 3), (1, 0)
    cases, reste = [pos], set(jours)
    while reste:
        gauche = min(x for x, _ in reste)
        but = min(reste, key=lambda c: (abs(c[0] - pos[0]) + abs(c[1] - pos[1])
                                        + 1.6 * (c[0] - gauche), c))
        trajet, d = chemin(pos, d, but, largeur)
        cases += trajet
        reste -= set(trajet)
        pos = but
    trajet, d = chemin(pos, d, (largeur + 3, 3), largeur)
    return cases + list(trajet)


def centre(c):
    return MARGE + c[0] * PAS + PAS / 2, MARGE + c[1] * PAS + PAS / 2


def trace(cases):
    """Points du trajet (x, y, angle, distance), virages arrondis, et distance à chaque case."""
    r = PAS / 2
    x, y = centre(cases[0])
    angle = math.degrees(math.atan2(cases[1][1] - cases[0][1], cases[1][0] - cases[0][0]))
    points, dist, total = [(x, y, angle, 0)], [0], 0
    for a, b, c in zip(cases, cases[1:], cases[2:]):
        u, v = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
        x, y = centre(b)
        if u == v:
            total += PAS
            dist.append(total)
            continue
        arc = math.pi * r / 2
        debut = total + PAS - r
        dist.append(debut + arc / 2)
        sens = u[0] * v[1] - u[1] * v[0]
        ox, oy = x + (v[0] - u[0]) * r, y + (v[1] - u[1]) * r
        for k in range(5):
            f = math.pi / 2 * k / 4
            points.append((ox - v[0] * r * math.cos(f) + u[0] * r * math.sin(f),
                           oy - v[1] * r * math.cos(f) + u[1] * r * math.sin(f),
                           angle + sens * 90 * k / 4, debut + arc * k / 4))
        angle += sens * 90
        total += PAS - 2 * r + arc
    x, y = centre(cases[-1])
    points.append((x, y, angle, total + PAS))
    return points, dist, total + PAS


def dessin(jours, t):
    w, h = 2 * MARGE + LARGEUR * PAS, 2 * MARGE + 7 * PAS
    cases = parcours(jours, LARGEUR)
    points, dist, longueur = trace(cases)
    vitesse = PAS / SECONDES_PAR_CASE
    marche = longueur / vitesse
    ecart = PAS * 0.3 / vitesse
    duree = LECTURE + marche + SEGMENTS * ecart + PAUSE
    arrivee = {}
    for c, s in zip(cases, dist):
        arrivee.setdefault(c, LECTURE + s / vitesse)

    css, fond, mot = [], [], []
    for x in range(LARGEUR):
        for y in range(7):
            cx, cy = centre((x, y))
            fond.append(f"M{cx - 6:g} {cy - 6:g}h12v12h-12z")
    for i, (c, n) in enumerate(sorted(jours.items())):
        x, y = centre(c)
        p = 100 * (arrivee[c] - 0.06) / duree
        # les cases reviennent en vague, de gauche à droite, avant la boucle suivante
        retour = 100 - 100 * (1.1 - c[0] / LARGEUR * 0.7) / duree
        css.append(f"@keyframes k{i}{{0%,{p:.2f}%{{transform:none}}"
                   f"{p + 14 / duree:.2f}%,{retour:.2f}%{{transform:scale(0)}}"
                   f"{retour + 30 / duree:.2f}%,100%{{transform:none}}}}#k{i}{{animation-name:k{i}}}")
        mot.append(f'<g transform="translate({x:g} {y:g})"><rect id="k{i}" class="c" x="-6" y="-6" '
                   f'width="12" height="12" rx="2.5" fill="{t["cases"][n - 1]}"/></g>')

    # trajet commun à toute la bête : chaque segment le suit avec un léger retard
    etapes = "".join(
        f"{100 * (LECTURE + s / vitesse) / duree:.3f}%{{transform:translate({x:.1f}px,{y:.1f}px) rotate({a:g}deg)}}"
        for x, y, a, s in points)
    x0, y0, a0, _ = points[0]
    x1, y1, a1, _ = points[-1]
    css.append(f"@keyframes t{{0%{{transform:translate({x0:g}px,{y0:g}px) rotate({a0:g}deg)}}{etapes}"
               f"100%{{transform:translate({x1:g}px,{y1:g}px) rotate({a1:g}deg)}}}}")

    def suit(forme, i):
        # le serpent entre petit, puis gagne un segment au fil des cases mangées
        pousse = max(0, (i - 6) / (SEGMENTS - 6)) * marche * 0.8
        if pousse:
            p = 100 * (LECTURE + pousse) / duree
            css.append(f"@keyframes g{i}{{0%,{p:.2f}%{{opacity:0}}{p + 0.01:.2f}%,100%{{opacity:1}}}}"
                       f"#g{i}{{animation:g{i} {duree:.2f}s linear {i * ecart:.3f}s infinite both}}")
            forme = f'<g id="g{i}">{forme}</g>'
        return f'<g class="s" style="animation-delay:{i * ecart:.3f}s">{forme}</g>'

    corps = "".join(
        suit(f'<circle r="{6 - 3.4 * (i / SEGMENTS) ** 2:.2f}" fill="{t["corps"]}"/>', i)
        for i in range(SEGMENTS, 0, -1))
    tete = (f'<path d="M8 0h5l2.5-1.8M13 0l2.5 1.8" stroke="{t["langue"]}" stroke-width="1.2" fill="none" stroke-linecap="round"/>'
            f'<ellipse cx="1.5" rx="8" ry="6.8" fill="{t["tete"]}"/>'
            f'<g fill="{t["oeil"]}"><circle cx="4" cy="-3" r="1.5"/><circle cx="4" cy="3" r="1.5"/></g>')
    serpent = corps + suit(tete, 0)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">
<title>Un serpent mange les contributions GitHub de {UTILISATEUR}, qui forment le mot SHIZEH</title>
<style>.c{{animation:{duree:.2f}s ease-out infinite}}.s{{animation:t {duree:.2f}s linear infinite both}}
{"".join(css)}</style>
<path fill="{t["vide"]}" stroke="{t["vide"]}" stroke-linejoin="round" d="{"".join(fond)}"/>
{"".join(mot)}
{serpent}
</svg>
"""


if __name__ == "__main__":
    jours = lettres(demo() if "--demo" in sys.argv else contributions())
    os.makedirs("dist", exist_ok=True)
    for nom, theme in THEMES.items():
        with open(f"dist/snake-{nom}.svg", "w", encoding="utf-8") as f:
            f.write(dessin(jours, theme))
    print(f"{len(jours)} cases")
