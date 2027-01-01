"""SHIZEH, écrit dans un tableau de contributions GitHub.

Image fixe, aux couleurs et aux proportions du vrai tableau. Les mois et la
dernière semaine suivent la date du jour, comme sur le vrai.

    python serpent.py    génère dist/snake-dark.svg et dist/snake-light.svg
"""
import os
import random
from datetime import date, timedelta

MOT = """
.######..##...##..####..#######..#######..##...##
##.......##...##...##........##..##.......##...##
##.......##...##...##......##....##.......##...##
.#####...#######...##.....##.....#####....#######
.....##..##...##...##....##......##.......##...##
.....##..##...##...##...##.......##.......##...##
######...##...##..####..#######..#######..##...##
"""
# les cinq niveaux de GitHub, de « Less » à « More »
THEMES = {
    "dark": dict(niveaux=["#151b23", "#033a16", "#196c2e", "#2ea043", "#56d364"],
                 bord="#ffffff", cadre="#3d444d", texte="#f0f6fc", legende="#9198a1"),
    "light": dict(niveaux=["#eff2f5", "#aceebb", "#4ac26b", "#2da44e", "#116329"],
                  bord="#1f2328", cadre="#d1d9e0", texte="#1f2328", legende="#59636e"),
}
# part de chaque niveau, de 0 à 4, dans le fond et dans les lettres
FOND, LETTRES = {"dark": [2, 9, 2, 0, 0], "light": [3, 9, 0, 0, 0]}, [0, 0, 0, 5, 4]
LARGEUR, PAS, CASE = 53, 13, 10
GAUCHE, HAUT = 44, 34
MOIS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def lettres():
    """Cases (semaine, jour) qui dessinent le mot, centré."""
    lignes = MOT.split()
    debut = (LARGEUR - max(map(len, lignes))) // 2
    return {(x + debut, y) for y, l in enumerate(lignes) for x, c in enumerate(l) if c == "#"}


def dessin(theme, aujourdhui):
    random.seed(21)
    t, mot = THEMES[theme], lettres()
    w, h = GAUCHE + LARGEUR * PAS + 14, HAUT + 7 * PAS + 34
    dimanche = aujourdhui - timedelta(days=(aujourdhui.weekday() + 1) % 7)
    debut = dimanche - timedelta(weeks=LARGEUR - 1)
    cases = []
    for x in range(LARGEUR):
        for y in range(7):
            n = random.choices(range(5), LETTRES if (x, y) in mot else FOND[theme])[0]
            if debut + timedelta(weeks=x, days=y) <= aujourdhui:
                cases.append(f'<use href="#c" x="{GAUCHE + x * PAS}" y="{HAUT + y * PAS}" fill="{t["niveaux"][n]}"/>')
    textes = [f'<text x="{GAUCHE - 7}" y="{HAUT + y * PAS + 9}" text-anchor="end">{nom}</text>'
              for y, nom in ((1, "Mon"), (3, "Wed"), (5, "Fri"))]
    changements = [x for x in range(LARGEUR)
                   if x == 0 or (debut + timedelta(weeks=x)).month != (debut + timedelta(weeks=x - 1)).month]
    for x, suivant in zip(changements, changements[1:] + [LARGEUR]):
        if suivant - x > 2:      # comme GitHub : pas de nom sur un mois trop court
            textes.append(f'<text x="{GAUCHE + x * PAS}" y="{HAUT - 9}">{MOIS[(debut + timedelta(weeks=x)).month - 1]}</text>')
    bas, droite = HAUT + 7 * PAS + 11, GAUCHE + LARGEUR * PAS - 3
    legende = "".join(f'<use href="#c" x="{droite - 95 + i * PAS}" y="{bas}" fill="{c}"/>' for i, c in enumerate(t["niveaux"]))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">
<title>SHIZEH, dessiné dans un tableau de contributions GitHub</title>
<style>text{{font:10.5px -apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif;fill:{t["texte"]}}}.l{{fill:{t["legende"]}}}</style>
<defs><rect id="c" width="{CASE}" height="{CASE}" rx="2" stroke="{t["bord"]}" stroke-opacity=".05"/></defs>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="6" fill="none" stroke="{t["cadre"]}"/>
{"".join(cases)}
{"".join(textes)}
<text class="l" x="{droite - 101}" y="{bas + 9}" text-anchor="end">Less</text>{legende}<text class="l" x="{droite}" y="{bas + 9}" text-anchor="end">More</text>
</svg>
"""


if __name__ == "__main__":
    os.makedirs("dist", exist_ok=True)
    for theme in THEMES:
        with open(f"dist/snake-{theme}.svg", "w", encoding="utf-8") as f:
            f.write(dessin(theme, date.today()))
