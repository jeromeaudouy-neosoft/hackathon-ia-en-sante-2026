# -*- coding: utf-8 -*-
"""Moteur de détection du capteur de lit : toute la logique, sans réseau ni fichier.

Portage en Python, fidèle au calcul de la page de test `banc.html` (validé le 4 déc. en pièce calme) :
  trames des cartes  ->  indice d'agitation par carte  ->  seuil  ->  épisodes  ->  alerte  ->  paliers de voix.

Usage :
    m = Moteur()
    m.trame(carte, amplitudes, lien_dbm, t)      # à chaque trame reçue d'une carte (t en secondes)
    etat, evenements = m.tick(t)                 # 4 fois par seconde

`etat` est un dictionnaire prêt à être envoyé à l'interface ; `evenements` est la liste de ce qui vient de se
produire (début et fin d'épisode, alerte, voix à diffuser, fin de calibrage).
"""
import math
from collections import deque

FENETRE = 1.0            # l'indice se calcule sur la dernière seconde
MUET_APRES = 2.0         # une carte sans trame nouvelle depuis 2 s est considérée muette
DEBUT_EPISODE = 1.0      # un épisode commence après 1 s au-dessus du seuil
FIN_EPISODE = 2.0        # et se termine après 2 s en dessous
DELAI_AMPLE = {3: 0, 8: 3, 15: 8}     # délai d'alerte quand le mouvement est ample, selon le profil de risque
CALIBRAGE = 20.0         # durée du calibrage, patient en place et calme
OUBLI = 30.0             # une carte muette depuis 30 s n'est plus montrée (montage à une seule carte)


def quantile(valeurs, p):
    """Même règle que la page : l'élément de rang floor(n * p) de la liste triée."""
    v = sorted(x for x in valeurs if x is not None)
    return v[min(len(v) - 1, int(len(v) * p))] if v else None


def indice(trames):
    """Indice d'agitation, en %, sur une liste de trames (chacune : liste d'amplitudes par fréquence).

    1. chaque trame est divisée par sa moyenne, pour retirer les variations de gain de la carte ;
    2. pour chaque fréquence, on mesure de combien elle varie autour de sa moyenne (écart type / moyenne) ;
    3. on prend la médiane sur les fréquences.
    """
    n = len(trames)
    if n < 5:
        return None
    k_max = min(len(a) for a in trames)
    valides = [k for k in range(k_max) if sum(a[k] for a in trames) / n >= 1]
    if len(valides) < 8:
        return None
    moyennes = [sum(a[k] for k in valides) / len(valides) for a in trames]
    cvs = []
    for k in valides:
        s = s2 = 0.0
        for i in range(n):
            v = trames[i][k] / moyennes[i]
            s += v
            s2 += v * v
        m = s / n
        cvs.append(math.sqrt(max(0.0, s2 / n - m * m)) / m if m else 0.0)
    cvs.sort()
    return 100 * cvs[len(cvs) >> 1]


class Carte:
    def __init__(self, numero):
        self.id = numero
        self.trames = deque()          # (t, amplitudes) sur 2 s
        self.derniere = None           # dernière trame vue, pour écarter les répétitions
        self.vu = 0.0
        self.lien = None
        self.idx = None
        self.calme = deque(maxlen=180)
        self.plancher = None


class Moteur:
    def __init__(self, reglages=None):
        self.cartes = {}
        self.reglages = {
            'mode': '2',               # '1', '2', '3' : cette carte décide seule ; 'accord' : toutes d'accord ; 'une' : une seule suffit
            'risque': 8,               # délai d'alerte en secondes : 3 (élevé), 8 (modéré), 15 (faible)
            'auto': True,              # seuil automatique : 2 fois le niveau calme des 3 dernières minutes
            'seuil': 9.0,
            'voix_active': False,
            'calibrage': None,         # résultat du dernier calibrage : {date, med, p90, seuil, cartes}
        }
        if reglages:
            self.reglages.update(reglages)
        self.seuil = float(self.reglages['seuil'])
        self.calme = deque(maxlen=180)
        self.plancher = None
        self._seconde = 0.0
        self._dessus = None
        self._dessous = None
        self.episode = None            # épisode d'agitation en cours
        self.journal = deque(maxlen=50)
        self._calib = None             # calibrage en cours : {'fin': t, 'ech': [...]}
        self._derniere_voix = -1e9
        self.decide = None

    # ---- entrées -------------------------------------------------------------------------------------------
    def trame(self, carte, amplitudes, lien, t):
        c = self.cartes.get(carte)
        if c is None:
            c = self.cartes[carte] = Carte(carte)
        if amplitudes == c.derniere:           # le logiciel de réception renvoie plusieurs fois la même trame
            return
        c.derniere = amplitudes
        c.vu = t
        c.lien = lien
        c.trames.append((t, amplitudes))

    def regler(self, **changements):
        for cle, valeur in changements.items():
            if cle in self.reglages:
                self.reglages[cle] = valeur
        if 'seuil' in changements and not self.reglages['auto']:
            self.seuil = max(0.5, float(changements['seuil']))

    def calibrer(self, t):
        """Lance 20 s de mesure avec le patient en place et calme ; le seuil est fixé à la fin."""
        self._calib = {'fin': t + CALIBRAGE, 'ech': []}

    # ---- calcul --------------------------------------------------------------------------------------------
    def _fusion(self, t):
        for c in self.cartes.values():
            while c.trames and t - c.trames[0][0] > 2.0:
                c.trames.popleft()
            c.idx = indice([a for (tt, a) in c.trames if t - tt <= FENETRE]) if t - c.vu < MUET_APRES else None
        ok = sorted((c for c in self.cartes.values() if c.idx is not None), key=lambda c: c.id)
        if not ok:
            self.decide = None
            return None
        mode = str(self.reglages['mode'])
        seule = next((c for c in ok if str(c.id) == mode), None)
        if seule or len(ok) == 1:
            c = seule or ok[0]
            self.decide = c.id
            return c.idx
        self.decide = None
        prets = all(c.plancher is not None for c in ok)
        rel = [c.idx / max(c.plancher, 1) if prets else c.idx for c in ok]
        ref = sum(max(c.plancher, 1) for c in ok) / len(ok) if prets else 1
        return (max(rel) if mode == 'une' else min(rel)) * ref

    def tick(self, t):
        ev = []
        idx = self._fusion(t)
        vif = any(t - c.vu < MUET_APRES for c in self.cartes.values())

        # une fois par seconde : niveaux calmes et seuil automatique
        if t - self._seconde >= 1.0:
            self._seconde = t
            if idx is not None:
                self.calme.append(idx)
            self.plancher = quantile(self.calme, 0.2) if len(self.calme) >= 30 else None
            for c in self.cartes.values():
                if c.idx is not None:
                    c.calme.append(c.idx)
                c.plancher = quantile(c.calme, 0.2) if len(c.calme) >= 30 else None
            if self.reglages['auto'] and self.plancher is not None:
                self.seuil = min(25.0, max(4.0, math.floor(self.plancher * 4 + 0.5) / 2))      # arrondi au demi-point, comme la page

        # calibrage en cours
        if self._calib is not None:
            self._calib['ech'].append((idx, {c.id: c.idx for c in self.cartes.values()}))
            if t >= self._calib['fin']:
                ech, self._calib = self._calib['ech'], None
                v = [i for (i, _) in ech if i is not None]
                if len(v) < 6:
                    ev.append({'type': 'calibrage', 'ok': False, 'pourquoi': 'pas assez de mesures'})
                else:
                    med, p90 = quantile(v, 0.5), quantile(v, 0.9)
                    seuil = min(25.0, max(6.0, math.floor(max(2.5 * med, 1.3 * p90) * 2 + 0.5) / 2))
                    par_carte = {}
                    for numero in {k for (_, par) in ech for k in par}:
                        w = [par.get(numero) for (_, par) in ech if par.get(numero) is not None]
                        if w:
                            par_carte[str(numero)] = {'med': quantile(w, 0.5), 'p90': quantile(w, 0.9)}
                    self.reglages.update(auto=False, seuil=seuil,
                                         calibrage={'date': t, 'med': med, 'p90': p90, 'seuil': seuil, 'cartes': par_carte})
                    self.seuil = seuil
                    ev.append({'type': 'calibrage', 'ok': True, 'med': med, 'p90': p90, 'seuil': seuil})

        # état, épisodes, alerte, voix
        etat = 'deconnecte'
        if vif and idx is None:
            etat = 'attente'
            self._dessus = None
        elif idx is not None:
            agite = idx > self.seuil
            ep = self.episode
            if agite:
                self._dessous = None
                if self._dessus is None:
                    self._dessus = t
                if ep is None and t - self._dessus >= DEBUT_EPISODE:
                    ep = self.episode = {'debut': self._dessus, 'fin': None, 'pic': idx, 'ample': False, 'alerte': None, 'voix': 0}
                    ev.append({'type': 'episode_debut', 't': ep['debut']})
                if ep is not None:
                    ep['pic'] = max(ep['pic'], idx)
            else:
                self._dessus = None
                if self._dessous is None:
                    self._dessous = t
                if ep is not None and t - self._dessous >= FIN_EPISODE:
                    ep['fin'] = self._dessous
                    self.journal.appendleft(dict(ep))
                    ev.append({'type': 'episode_fin', 'episode': dict(ep)})
                    ep = self.episode = None
            if ep is not None:
                if idx > 3 * self.seuil:
                    ep['ample'] = True
                base = int(self.reglages['risque'])
                delai = DELAI_AMPLE.get(base, base) if ep['ample'] else base
                if ep['alerte'] is None and agite and t - ep['debut'] >= delai:
                    ep['alerte'] = t
                    ev.append({'type': 'alerte', 't': t, 'ample': ep['ample'], 'pic': ep['pic']})
                # Voix pour le patient. La première intervention est toujours chuchotée, au cas où il dormirait encore ;
                # ensuite on monte : voix normale si l'agitation dure jusqu'à l'alerte, voix ferme si le mouvement est ample.
                # On laisse à chaque phrase le temps d'être entendue (7 s après le chuchotement, 12 s après la voix normale).
                # S'il a déjà entendu un chuchotement il y a moins de 30 s, il est réveillé : on commence à la voix normale.
                if self.reglages['voix_active'] and agite and self._calib is None:
                    palier, depuis = 0, t - ep.get('t_voix', -1e9)
                    if ep['voix'] == 0:
                        if t - ep['debut'] >= (2.0 if ep['ample'] else max(2.0, base * 0.5)):
                            palier = 1 if t - self._derniere_voix > 30 else 2
                    elif ep['voix'] == 1 and ep['alerte'] is not None and depuis >= 7:
                        palier = 3 if ep['ample'] else 2
                    elif ep['voix'] == 2 and ep['ample'] and ep['alerte'] is not None and depuis >= 12:
                        palier = 3
                    if palier:
                        ep['voix'] = palier
                        ep['t_voix'] = t
                        if palier == 1:
                            self._derniere_voix = t
                        ev.append({'type': 'voix', 'palier': palier, 't': t})
            if ep is not None and ep['alerte'] is not None:
                etat = 'alerte_ample' if ep['ample'] else 'alerte_agitation'
            else:
                etat = 'agite' if agite else 'calme'

        arr = lambda v, d=2: None if v is None else round(v, d)
        return {
            'type': 'etat', 't': t, 'etat': etat, 'indice': arr(idx), 'seuil': self.seuil, 'plancher': arr(self.plancher),
            'decide': self.decide, 'auto': self.reglages['auto'],
            'cartes': [{'id': c.id, 'indice': arr(c.idx), 'plancher': arr(c.plancher), 'lien': c.lien, 'vif': t - c.vu < MUET_APRES}
                       for c in sorted(self.cartes.values(), key=lambda c: c.id) if t - c.vu < OUBLI],
            'episode': None if self.episode is None else {k: (arr(v) if isinstance(v, float) else v) for k, v in self.episode.items()},
            'calibrage_en_cours': None if self._calib is None else max(0, round(self._calib['fin'] - t)),
        }, ev
