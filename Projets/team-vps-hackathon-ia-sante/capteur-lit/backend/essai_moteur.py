# -*- coding: utf-8 -*-
"""Vérifie le moteur Python contre la page de test : on rejoue l'enregistrement brut de la séance guidée
du 4 déc. (10h59, téléphone près de l'évier) et on compare, phase par phase, aux chiffres affichés par la page.

Usage : python essai_moteur.py <fichier.jsonl> [autre fichier…]
"""
import json
import sys

from capteur_lit import Moteur, quantile

# Phases et chiffres relevés dans la page (médiane de l'indice, en %) : (clé, début ms, fin ms, ESP 1, ESP 2)
PHASES = [
    ('pièce vide',       1796378384239, 1796378404239, 2.89, 3.09),
    ('à ta place, calme', 1796378428492, 1796378448492, 3.58, 6.76),
    ('bras',             1796378456238, 1796378471238, 3.47, 17.78),
    ('buste et jambes',  1796378479491, 1796378494491, 4.13, 19.80),
    ('retour au calme',  1796378501738, 1796378513738, 3.28, 6.62),
]
lignes = []
for f in sys.argv[1:]:
    with open(f, encoding='utf-8') as fh:
        for l in fh:
            try:
                d = json.loads(l)
            except ValueError:
                continue
            if PHASES[0][1] - 240000 <= d['ts'] <= PHASES[-1][2] + 120000:
                lignes.append(d)
lignes.sort(key=lambda d: d['ts'])
print('%d trames rejouées' % len(lignes))

m = Moteur({'mode': '2', 'voix_active': True})
mesures = {p[0]: {1: [], 2: []} for p in PHASES}
etats = {p[0]: {} for p in PHASES}
evenements = []
i, t = 0, lignes[0]['ts'] / 1000
fin = lignes[-1]['ts'] / 1000
while t <= fin:
    while i < len(lignes) and lignes[i]['ts'] / 1000 <= t:
        d = lignes[i]; i += 1
        m.trame(d.get('n', 1), d['a'], d.get('rssi'), d['ts'] / 1000)
    etat, ev = m.tick(t)
    evenements += [(t, e) for e in ev]
    for (nom, deb, fi, _, _) in PHASES:
        if deb / 1000 <= t <= fi / 1000:
            for c in etat['cartes']:
                if c['indice'] is not None:
                    mesures[nom][c['id']].append(c['indice'])
            etats[nom][etat['etat']] = etats[nom].get(etat['etat'], 0) + 1
    t += 0.25

print('\nphase                 ESP 1 : page / Python     ESP 2 : page / Python     états vus par le moteur Python')
pire = 0
for (nom, _, _, p1, p2) in PHASES:
    m1, m2 = quantile(mesures[nom][1], 0.5), quantile(mesures[nom][2], 0.5)
    pire = max(pire, abs(m1 - p1) / p1, abs(m2 - p2) / p2)
    tot = sum(etats[nom].values()) or 1
    print('%-20s  %5.2f / %5.2f             %5.2f / %5.2f             %s' % (nom, p1, m1, p2, m2,
          ', '.join('%s %d %%' % (k, round(100 * v / tot)) for k, v in sorted(etats[nom].items()))))
print('\nécart le plus grand entre la page et Python : %.1f %%' % (100 * pire))
print('seuil en fin de séance : %.1f %% · événements : %s' % (m.seuil, ', '.join(sorted({e['type'] for _, e in evenements}))))
print('voix déclenchées :', [(round(t - PHASES[0][1] / 1000), 'palier %d' % e['palier']) for t, e in evenements if e['type'] == 'voix'])
