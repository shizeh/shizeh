"""La plume de shizeh.

Une plume écrit SHIZEH dans une grille de contributions GitHub, puis balaie le
tout. Chaque case du mot prend la couleur d'une vraie journée : les jours les
plus récents remplissent les lettres, du plus ancien au plus récent.

    python serpent.py           génère dist/ à partir des vraies contributions
    python serpent.py --demo    génère dist/ avec des couleurs inventées
"""
import json
import math
import os
import random
import sys
import urllib.request
from datetime import date, timedelta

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
# niveaux : du jour le plus calme au plus actif
THEMES = {
    "dark": dict(niveaux=["#196c2e", "#2ea043", "#56d364", "#aff5b4"], vide="#161b22", contour="#21262d",
                 cadre="#30363d", texte="#8b949e", eclat="#d2ffd9",
                 plume=("#f0f6fc", "#b1bac4", "#6e7681"), bec="#3fb950"),
    "light": dict(niveaux=["#6fdd8b", "#2da44e", "#116329", "#04381a"], vide="#ebedf0", contour="#dfe2e6",
                  cadre="#d0d7de", texte="#59636e", eclat="#1a7f37",
                  plume=("#57606a", "#32383f", "#d0d7de"), bec="#1a7f37"),
}
LARGEUR = 53
PAS = 16                 # taille d'une case, espace compris
GAUCHE, HAUT = 52, 62    # position de la grille
ECRITURE = 0.085         # secondes par case : plus petit = plume plus rapide
LECTURE = 2.6            # secondes pour lire le mot
BALAYAGE = 2.3           # secondes pour tout effacer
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


def centre(c):
    return GAUCHE + c[0] * PAS + PAS / 2, HAUT + c[1] * PAS + PAS / 2


def par_lettre(jours):
    groupes, precedent = [], None
    for c in sorted(jours):
        if precedent is None or c[0] - precedent > 1:
            groupes.append([])
        groupes[-1].append(c)
        precedent = c[0]
    return groupes


def grille(t, w, h):
    """Le calendrier vide : cadre, mois, jours, légende."""
    cases = "".join(f'<use href="#v" x="{x:g}" y="{y:g}"/>'
                    for x, y in (centre((i, j)) for i in range(LARGEUR) for j in range(7)))
    textes = [f'<text x="{GAUCHE - 10}" y="{HAUT + j * PAS + 12}" text-anchor="end">{n}</text>'
              for j, n in ((1, "Mon"), (3, "Wed"), (5, "Fri"))]
    dimanche = date.today() - timedelta(days=(date.today().weekday() + 1) % 7)
    mois, dernier = None, -9
    for i in range(LARGEUR):
        d = dimanche - timedelta(weeks=LARGEUR - 1 - i)
        if d.month != mois:
            if mois is not None and i - dernier > 2 and i < LARGEUR - 1:
                nom = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[d.month - 1]
                textes.append(f'<text x="{GAUCHE + i * PAS + 2}" y="{HAUT - 8}">{nom}</text>')
                dernier = i
            mois = d.month
    bas, droite = HAUT + 7 * PAS + 24, GAUCHE + LARGEUR * PAS - 2
    legende = "".join(
        f'<rect x="{droite - 118 + k * 16}" y="{bas - 10}" width="12" height="12" rx="2.5" fill="{c}"/>'
        for k, c in enumerate([t["vide"]] + t["niveaux"]))
    textes += [f'<text x="{droite - 125}" y="{bas}" text-anchor="end">Less</text>',
               f'<text x="{droite}" y="{bas}" text-anchor="end">More</text>']
    return (f'<rect x="1" y="26" width="{w - 2}" height="{h - 27}" rx="6" fill="none" stroke="{t["cadre"]}"/>'
            f'{cases}<g class="x">{"".join(textes)}</g>{legende}')


def dessin(jours, t):
    random.seed(11)
    w, h = GAUCHE + LARGEUR * PAS + 18, HAUT + 7 * PAS + 40
    temps, etapes, ecrites = 0.9, [], []
    # 1. la plume écrit le nom, lettre par lettre
    for g in par_lettre(jours):
        for y in range(7):
            for c in sorted((c for c in g if c[1] == y), reverse=bool(y % 2)):
                ecrites.append((c, temps))
                etapes.append((temps, *centre(c), 0))
                temps += ECRITURE
        etapes.append((temps + .05, etapes[-1][1] + 14, etapes[-1][2] - 26, 8))
        temps += .32
    x0, y0 = etapes[0][1:3]
    # 2. elle se pose à droite, et une vague de lumière traverse le nom
    droite, milieu = GAUCHE + 50.4 * PAS, HAUT + 5 * PAS
    vague = temps + .5
    balai = temps + .4 + LECTURE
    etapes += [(temps + .4, droite, milieu, 12), (balai - .7, droite, milieu - 4, 9), (balai - .25, droite + 6, milieu + 4, 18)]
    # 3. elle revient en balayant les cases
    for k in range(13):
        etapes.append((balai + BALAYAGE * k / 12, droite - (droite - GAUCHE + 6) * k / 12,
                       HAUT + (8 if k % 2 else 3.6) * PAS, -34 if k % 2 else -4))
    duree = balai + BALAYAGE + 1.3
    pose = f"transform:translate({x0:g}px,{y0:g}px)rotate(0deg)"
    etapes.append((balai + BALAYAGE + .7, x0, y0, 0))

    def pc(s):
        return f"{100 * s / duree:.2f}%"

    css = [f".e,.d{{animation:{duree:.2f}s linear infinite}}.x{{font:11px -apple-system,'Segoe UI',Helvetica,Arial,sans-serif;fill:{t['texte']}}}",
           f"@keyframes q{{0%,{pc(.8)}{{{pose}}}"
           + "".join(f"{pc(a)}{{transform:translate({x:.1f}px,{y:.1f}px)rotate({r}deg)}}" for a, x, y, r in etapes)
           + f"100%{{{pose}}}}}#q{{animation:q {duree:.2f}s linear infinite}}"]
    mot, poussiere = [], []
    for i, (c, a) in enumerate(ecrites):
        x, y = centre(c)
        f = t["niveaux"][jours[c] - 1]
        v = vague + c[0] / LARGEUR * .9 + c[1] * .025
        z = balai + BALAYAGE * (droite + 10 - x) / (droite - GAUCHE + 6) + random.random() * .12
        dx, dy = random.randint(-95, -35), random.randint(-60, 14)
        css.append(
            f"@keyframes e{i}{{0%,{pc(a - .03)}{{transform:scale(0)}}{pc(a + .07)}{{transform:scale(1.25);fill:{t['eclat']}}}"
            f"{pc(a + .35)},{pc(v)}{{transform:none;fill:{f}}}{pc(v + .13)}{{transform:scale(1.15);fill:{t['eclat']}}}"
            f"{pc(v + .45)},{pc(z)}{{transform:none;opacity:1;fill:{f}}}"
            f"{pc(z + .3)}{{transform:translate({dx * .6:.0f}px,{dy * .45:.0f}px)rotate({random.randint(-120, 120)}deg)scale(.5);opacity:.8}}"
            f"{pc(z + .85)},99.9%{{transform:translate({dx}px,{dy}px)rotate({random.randint(-260, 260)}deg)scale(.1);opacity:0}}"
            f"100%{{transform:scale(0);opacity:1}}}}#e{i}{{animation-name:e{i}}}")
        mot.append(f'<g transform="translate({x:g} {y:g})"><rect id="e{i}" class="e" x="-6" y="-6" width="12" height="12" rx="2.5" fill="{f}"/></g>')
        if i % 2 == 0:
            css.append(f"@keyframes d{i}{{0%,{pc(z)}{{transform:none;opacity:0}}{pc(z + .08)}{{opacity:.9}}"
                       f"{pc(z + 1.05)},100%{{transform:translate({random.randint(-120, -30)}px,{random.randint(-75, 25)}px);opacity:0}}}}#d{i}{{animation-name:d{i}}}")
            poussiere.append(f'<g transform="translate({x + random.randint(-5, 5):g} {y + random.randint(-5, 5):g})">'
                             f'<rect id="d{i}" class="d" width="3" height="3" rx=".8" fill="{f}"/></g>')
    clair, ombre, nervure = t["plume"]
    plume = (f'<path d="M4 -8C10 -24 18 -36 31 -50" stroke="{ombre}" stroke-width="2.2" fill="none"/>'
             f'<path d="M0 0l3.2-9 3 1.4z" fill="{t["bec"]}"/>'
             f'<path d="M9 -19C4 -34 14 -56 40 -66C42 -46 32 -26 12 -20z" fill="{clair}"/>'
             f'<path d="M12 -20C20 -36 27 -48 40 -66C42 -46 32 -26 12 -20z" fill="{ombre}"/>'
             f'<path d="M8 -15C15 -32 25 -47 39 -64M14 -29l-5-5M20 -39l-4-7M19 -37l9-1M25 -46l8-2" stroke="{nervure}" fill="none"/>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">
<title>Une plume écrit SHIZEH dans la grille de contributions GitHub de {UTILISATEUR}</title>
<style>{"".join(css)}</style>
<defs><rect id="v" x="-5.5" y="-5.5" width="11" height="11" rx="2.5" fill="{t["vide"]}" stroke="{t["contour"]}"/></defs>
{grille(t, w, h)}
{"".join(mot + poussiere)}
<g id="q">{plume}</g>
</svg>
"""


if __name__ == "__main__":
    jours = lettres(demo() if "--demo" in sys.argv else contributions())
    os.makedirs("dist", exist_ok=True)
    for nom, theme in THEMES.items():
        with open(f"dist/snake-{nom}.svg", "w", encoding="utf-8") as f:
            f.write(dessin(jours, theme))
    print(f"{len(jours)} cases")
