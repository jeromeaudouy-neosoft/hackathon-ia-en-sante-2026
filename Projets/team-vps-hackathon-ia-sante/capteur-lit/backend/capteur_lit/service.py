# -*- coding: utf-8 -*-
"""Service web du capteur de lit : reçoit les mesures des cartes, fait tourner le moteur, parle au patient,
prévient en cas d'alerte et alimente l'interface.

Lancement seul :
    python -m capteur_lit --source udp:5005
    python -m capteur_lit --source ws://localhost:3001/ws/sensing      (derrière le logiciel de réception RuView)

Dans une application Python existante (FastAPI ou Starlette) :
    from capteur_lit.service import creer_app
    app.mount('/capteur', creer_app(source='udp:5005', donnees='./donnees'))

Ce que l'interface peut appeler (tout est en JSON, sauf les sons) :
    WS   /ws                 flux : l'état 4 fois par seconde, et les événements (alerte, voix, calibrage, épisodes)
    GET  /api/etat           dernier état
    GET  /api/reglages       réglages ; POST pour en changer une partie
    POST /api/calibrer       lance 20 s de calibrage, patient en place et calme
    GET  /api/journal        derniers épisodes d'agitation
    GET  /api/voix           état de la voix GPT-Live
    POST /api/voix/essai     {"palier": 1|2|3} : fait dire le palier, le son arrive par /ws (messages « voix », « son », « son_fin »)
    POST /api/voix/wav       même chose, mais rend le son entier (audio/wav) une fois la phrase finie
    GET  /api/voix/son/<id>  son complet d'une phrase déjà dite (l'identifiant est le « flux » du message « voix »)
    GET  /api/plan           plan de la pièce ; POST pour l'enregistrer
    GET  /api/cle            dit si une clé OpenAI est en place (jamais la clé elle-même) ; POST {"cle": "sk-…"} la dépose
                             après vérification auprès d'OpenAI ; POST /api/cle/supprimer l'efface (machine du service seulement)
    GET  /api/carte          cartes branchées en USB et Wi-Fi actuel de cette machine (depuis cette machine seulement)
    POST /api/carte/regler   enregistre un Wi-Fi dans la carte ; POST /api/carte/installer installe le programme
"""
import asyncio
import base64
import contextlib
import json
import math
import os
import struct
import time
import urllib.error
import urllib.request
import uuid

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import FileResponse, JSONResponse, Response
from starlette.routing import Route, WebSocketRoute
from starlette.websockets import WebSocketDisconnect

from . import carte
from .moteur import Moteur
from .voix import CADENCE, TEXTES_DEFAUT, VOIX_DEFAUT, VOIX_POSSIBLES, Voix, wav

MAGIC = 0xC5110001          # en-tête des trames de mesure envoyées par les cartes
N_FREQ = 56
ICI = os.path.dirname(os.path.abspath(__file__))


def lire_trame(paquet):
    """Trame brute d'une carte -> (numéro de carte, lien en dBm, amplitudes), ou None."""
    if len(paquet) < 20 or struct.unpack_from('<I', paquet, 0)[0] != MAGIC:
        return None
    n = min(struct.unpack_from('<H', paquet, 6)[0], N_FREQ, (len(paquet) - 20) // 2)
    if n <= 0:
        return None
    iq = struct.unpack_from('<%db' % (2 * n), paquet, 20)
    return paquet[4], struct.unpack_from('<b', paquet, 16)[0], [round(math.hypot(iq[2 * k], iq[2 * k + 1]), 2) for k in range(n)]


class Service:
    def __init__(self, source='udp:5005', donnees='.', cle=None, alarme_url=None):
        self.source = source
        self.fichier = os.path.join(donnees, 'capteur_lit.json')
        os.makedirs(donnees, exist_ok=True)
        garde = {}
        with contextlib.suppress(Exception):
            with open(self.fichier, encoding='utf-8') as f:
                garde = json.load(f)
        self.moteur = Moteur(garde.get('moteur'))
        self.voix = Voix(cle or os.path.join(donnees, 'cle_openai.txt'))
        self.voix.voix = garde.get('voix') if garde.get('voix') in VOIX_POSSIBLES else VOIX_DEFAUT
        self.textes = {int(k): v for k, v in (garde.get('textes') or {}).items()} or dict(TEXTES_DEFAUT)
        self.plan = garde.get('plan')
        self.alarme_url = alarme_url or garde.get('alarme_url')
        self.alarme_lit = garde.get('alarme_lit')          # identifiant du lit surveillé dans l'application de l'équipe
        self.alarme_cle = os.environ.get('CAPTEUR_ALARME_CLE') or self._lit_cle(os.path.join(donnees, 'cle_alarme.txt'))
        self.alarme_dernier = None                         # ce que l'application a répondu à la dernière alarme
        self.clients = set()
        self.sons = {}
        self.etat = {'type': 'etat', 'etat': 'deconnecte', 'cartes': []}
        self.taches = []

    # ---- réglages gardés d'un lancement à l'autre ----------------------------------------------------------
    def reglages(self):
        return dict(self.moteur.reglages, seuil=self.moteur.seuil, voix=self.voix.voix, voix_possibles=VOIX_POSSIBLES,
                    textes={str(k): v for k, v in self.textes.items()}, alarme_url=self.alarme_url, alarme_lit=self.alarme_lit,
                    alarme_dernier=self.alarme_dernier)

    def garder(self):
        with contextlib.suppress(Exception):
            with open(self.fichier, 'w', encoding='utf-8') as f:
                json.dump({'moteur': dict(self.moteur.reglages, seuil=self.moteur.seuil), 'voix': self.voix.voix,
                           'textes': self.textes, 'plan': self.plan, 'alarme_url': self.alarme_url, 'alarme_lit': self.alarme_lit},
                          f, ensure_ascii=False, indent=1)

    # ---- sources de mesures --------------------------------------------------------------------------------
    async def _source_udp(self, port):
        service = self

        class Cartes(asyncio.DatagramProtocol):
            def datagram_received(self, paquet, adresse):
                lu = lire_trame(paquet)
                if lu:
                    service.moteur.trame(lu[0], lu[2], lu[1], time.time())

        await asyncio.get_running_loop().create_datagram_endpoint(Cartes, local_addr=('0.0.0.0', port))

    async def _source_ws(self, url):
        """Derrière le logiciel de réception RuView, qui redistribue déjà les mesures des cartes."""
        from websockets.asyncio.client import connect
        while True:
            with contextlib.suppress(Exception):
                async with connect(url, max_size=2 ** 22, open_timeout=5) as ws:
                    async for brut in ws:
                        d = json.loads(brut)
                        if d.get('type') != 'sensing_update':
                            continue
                        maintenant = time.time()
                        for carte in d.get('nodes') or []:
                            if carte.get('amplitude'):
                                self.moteur.trame(carte.get('node_id', 1), carte['amplitude'], carte.get('rssi_dbm'), maintenant)
            await asyncio.sleep(1)

    # ---- boucle principale ---------------------------------------------------------------------------------
    async def diffuser(self, message):
        texte = json.dumps(message, ensure_ascii=False)
        for client in list(self.clients):
            try:
                await client.send_text(texte)
            except Exception:
                self.clients.discard(client)

    async def _parler(self, palier, texte=None, voix=None):
        """Fait dire une phrase par GPT-Live et l'envoie à l'interface au fil de l'eau : un message « voix » pour
        annoncer, des messages « son » (morceaux de PCM 16 bits, 24 kHz, en base64), puis « son_fin »."""
        texte = texte or self.textes.get(palier, TEXTES_DEFAUT[palier])
        flux = uuid.uuid4().hex[:12]
        await self.diffuser({'type': 'voix', 'palier': palier, 'texte': texte, 'voix': voix or self.voix.voix, 'flux': flux, 'cadence': CADENCE})
        morceaux = []
        try:
            async for pcm in self.voix.dire(palier, texte, voix):
                morceaux.append(pcm)
                await self.diffuser({'type': 'son', 'flux': flux, 'pcm': base64.b64encode(pcm).decode('ascii')})
            self.sons[flux] = wav(b''.join(morceaux))
            while len(self.sons) > 20:
                self.sons.pop(next(iter(self.sons)))
            await self.diffuser({'type': 'son_fin', 'flux': flux, 'ok': True, 'secondes': round(sum(map(len, morceaux)) / (2 * CADENCE), 1)})
        except Exception as e:
            # sans son reçu, c'est à l'interface de dire le texte avec la voix du navigateur
            await self.diffuser({'type': 'son_fin', 'flux': flux, 'ok': False, 'recu': bool(morceaux), 'erreur': str(e)})
        return flux, morceaux

    @staticmethod
    def _lit_cle(fichier):
        with contextlib.suppress(Exception):
            with open(fichier, encoding='utf-8-sig') as f:
                return f.read().strip() or None
        return None

    def _prevenir(self, alerte):
        """Alarme vers le reste de l'application : un POST en JSON à l'adresse réglée (alarme_url).

        Si un lit est réglé (alarme_lit), le corps est celui que l'application de l'équipe attend de son capteur,
        `{"bedId": "<lit>"}` sur `POST /api/capteurs/sortie-lit` ; elle répond 201 avec l'alerte créée, ou 200 avec
        `{"ignoree": "<raison>"}` (lit vide, patient autonome, alerte déjà en cours). Sans lit réglé, on envoie notre
        propre description de l'alerte. La clé éventuelle (en-tête X-API-Key) vient de CAPTEUR_ALARME_CLE ou du
        fichier `cle_alarme.txt` du dossier de données ; elle n'est jamais renvoyée par le service."""
        corps = {'bedId': self.alarme_lit} if self.alarme_lit else alerte
        entetes = {'Content-Type': 'application/json'}
        if self.alarme_cle:
            entetes['X-API-Key'] = self.alarme_cle
        bilan = {'heure': time.strftime('%H:%M:%S'), 'lit': self.alarme_lit, 'genre': alerte.get('type')}
        try:
            req = urllib.request.Request(self.alarme_url, data=json.dumps(corps, ensure_ascii=False).encode('utf-8'), headers=entetes, method='POST')
            with urllib.request.urlopen(req, timeout=4) as rep:
                bilan['code'] = rep.status
                with contextlib.suppress(Exception):
                    bilan['reponse'] = json.loads(rep.read(4000).decode('utf-8'))
        except urllib.error.HTTPError as e:
            bilan['code'] = e.code
            with contextlib.suppress(Exception):
                bilan['reponse'] = json.loads(e.read(4000).decode('utf-8'))
        except Exception as e:
            bilan['erreur'] = type(e).__name__
        self.alarme_dernier = bilan

    async def _boucle(self):
        while True:
            debut = time.time()
            etat, evenements = self.moteur.tick(debut)
            etat['voix_active'] = self.moteur.reglages['voix_active']
            self.etat = etat
            await self.diffuser(etat)
            for ev in evenements:
                if ev['type'] == 'voix':
                    asyncio.create_task(self._parler(ev['palier']))
                    continue
                if ev['type'] == 'calibrage':
                    self.garder()
                if ev['type'] == 'episode_debut' and self.moteur.reglages['voix_active']:
                    asyncio.create_task(self.voix.connecter())      # la session GPT-Live s'ouvre dès que ça bouge
                if ev['type'] == 'alerte' and self.alarme_url:
                    alerte = {'source': 'capteur-lit-wifi', 'type': 'mouvement_ample' if ev['ample'] else 'agitation',
                              'horodatage': time.strftime('%Y-%m-%dT%H:%M:%S%z', time.localtime(ev['t'])),
                              'risque_delai_s': self.moteur.reglages['risque'], 'pic': round(ev['pic'], 1), 'seuil': self.moteur.seuil}
                    asyncio.get_running_loop().run_in_executor(None, self._prevenir, alerte)
                await self.diffuser(ev)
            await asyncio.sleep(max(0.0, 0.25 - (time.time() - debut)))

    async def demarrer(self):
        if self.source.startswith('ws'):
            self.taches.append(asyncio.create_task(self._source_ws(self.source)))
        else:
            await self._source_udp(int(self.source.split(':')[-1]))
        self.taches.append(asyncio.create_task(self._boucle()))

    async def arreter(self):
        for tache in self.taches:
            tache.cancel()
        await self.voix.fermer()
        self.garder()


def creer_app(source='udp:5005', donnees='.', cle=None, alarme_url=None, autonome=True):
    """Fabrique l'application du capteur.

    `autonome=True` (défaut) : elle se lance seule (`python -m capteur_lit`) et démarre elle-même la réception.
    `autonome=False` : pour la monter dans une application existante (`app.mount('/capteur', capteur)`). FastAPI
    n'exécute pas le cycle de vie d'une application montée : l'application hôte doit donc appeler elle-même
    `await capteur.state.demarrer()` au démarrage et `await capteur.state.arreter()` à l'arrêt. Dans ce mode, les
    règles d'accès entre origines sont celles de l'application hôte."""
    s = Service(source, donnees, cle, alarme_url)

    @contextlib.asynccontextmanager
    async def vie(app):
        await s.demarrer()
        yield
        await s.arreter()

    async def flux(ws):
        await ws.accept()
        s.clients.add(ws)
        try:
            await ws.send_text(json.dumps({'type': 'reglages', **s.reglages()}, ensure_ascii=False))
            while True:
                await ws.receive_text()
        except (WebSocketDisconnect, RuntimeError):
            pass
        finally:
            s.clients.discard(ws)

    async def etat(request):
        return JSONResponse(s.etat)

    async def reglages(request):
        if request.method == 'POST':
            d = await request.json()
            moteur = {k: d[k] for k in ('mode', 'risque', 'auto', 'seuil', 'voix_active') if k in d}
            if 'mode' in moteur:
                moteur['mode'] = str(moteur['mode'])
            if 'risque' in moteur:
                moteur['risque'] = int(moteur['risque'])
            s.moteur.regler(**moteur)
            if d.get('voix') in VOIX_POSSIBLES:
                s.voix.voix = d['voix']
                await s.voix.fermer()
            for k, v in (d.get('textes') or {}).items():
                if int(k) in (1, 2, 3):
                    s.textes[int(k)] = str(v).strip()[:400] or TEXTES_DEFAUT[int(k)]
            if 'alarme_url' in d:
                s.alarme_url = d['alarme_url'] or None
            if 'alarme_lit' in d:
                s.alarme_lit = str(d['alarme_lit']).strip()[:64] or None
            s.garder()
            await s.diffuser({'type': 'reglages', **s.reglages()})
        return JSONResponse(s.reglages())

    async def calibrer(request):
        s.moteur.calibrer(time.time())
        return JSONResponse({'ok': True, 'duree_s': 20})

    async def journal(request):
        return JSONResponse(list(s.moteur.journal))

    async def voix_etat(request):
        return JSONResponse(dict(s.voix.etat(), textes={str(k): v for k, v in s.textes.items()}))

    def _demande(d):
        palier = int(d.get('palier', 2))
        return (palier if palier in (1, 2, 3) else 2), (d.get('texte') or None), (d.get('voix') if d.get('voix') in VOIX_POSSIBLES else None)

    async def voix_essai(request):
        """Fait dire un palier tout de suite : le son arrive au fil de l'eau par le flux /ws, comme pour une vraie alerte."""
        asyncio.create_task(s._parler(*_demande(await request.json())))
        return JSONResponse({'ok': True})

    async def voix_wav(request):
        """Même chose, mais attend la fin et rend le son entier (audio/wav) : pour un client qui ne lit pas le flux."""
        debut = time.time()
        flux, morceaux = await s._parler(*_demande(await request.json()))
        if not morceaux:
            return JSONResponse({'erreur': s.voix.erreur or 'pas de son'}, status_code=502)
        return Response(wav(b''.join(morceaux)), media_type='audio/wav', headers={'X-Duree-Ms': str(int((time.time() - debut) * 1000))})

    async def voix_son(request):
        son = s.sons.get(request.path_params['cle'])
        return Response(son, media_type='audio/wav') if son else JSONResponse({'erreur': 'son inconnu'}, status_code=404)

    async def plan(request):
        if request.method == 'POST':
            s.plan = await request.json()
            s.garder()
        return JSONResponse(s.plan)

    # ---- réglage du capteur par son câble USB : réservé à la machine où tourne le service ----
    def _local(request):
        return request.client is not None and request.client.host in ('127.0.0.1', '::1', 'localhost')

    # ---- clé OpenAI : déposée et supprimée depuis l'interface, jamais renvoyée ------------------------------
    # Réservé à la machine du service, et à l'interface du service elle-même : une autre page ouverte dans le
    # navigateur ne doit pas pouvoir remplacer ni effacer la clé.
    def _cle_permis(request):
        origine = request.headers.get('origin')
        return _local(request) and (origine is None or origine.split('://')[-1] == request.headers.get('host'))

    def _cle_etat():
        fichier = s.voix.fichier_cle
        dans_fichier = bool(fichier and os.path.isfile(fichier) and open(fichier, encoding='utf-8-sig').read().strip())
        return {'presente': s.voix._cle() is not None, 'ou': 'fichier' if dans_fichier else ('variable' if s.voix._cle() else None)}

    def _cle_verifie(valeur):
        """Demande à OpenAI si la clé est acceptée. Rend True, False, ou None si OpenAI est injoignable."""
        try:
            urllib.request.urlopen(urllib.request.Request('https://api.openai.com/v1/models', headers={'Authorization': 'Bearer ' + valeur}), timeout=8).read(1)
            return True
        except urllib.error.HTTPError as e:
            return False if e.code in (401, 403) else None
        except Exception:
            return None

    async def cle(request):
        if request.method == 'GET':
            return JSONResponse(_cle_etat())
        if not _cle_permis(request):
            return JSONResponse({'ok': False, 'message': "La clé se gère depuis l'ordinateur où tourne le service."}, status_code=403)
        valeur = ''.join(str((await request.json()).get('cle') or '').split())
        if not (valeur.startswith('sk-') and 20 <= len(valeur) <= 400):
            return JSONResponse({'ok': False, 'message': "Ce texte ne ressemble pas à une clé OpenAI (elle commence par « sk- »)."}, status_code=400)
        accepte = await asyncio.to_thread(_cle_verifie, valeur)
        if accepte is False:
            return JSONResponse({'ok': False, 'message': "OpenAI refuse cette clé : elle n'a pas été enregistrée."}, status_code=400)
        os.makedirs(os.path.dirname(s.voix.fichier_cle) or '.', exist_ok=True)
        with open(s.voix.fichier_cle, 'w', encoding='utf-8') as f:
            f.write(valeur + '\n')
        await s.voix.fermer()                    # la prochaine phrase ouvrira une session avec la nouvelle clé
        s.voix.erreur = None
        return JSONResponse(dict(_cle_etat(), ok=True, message='Clé enregistrée et acceptée par OpenAI.' if accepte else "Clé enregistrée. OpenAI n'a pas pu être joint pour la vérifier."))

    async def cle_supprimer(request):
        if not _cle_permis(request):
            return JSONResponse({'ok': False, 'message': "La clé se gère depuis l'ordinateur où tourne le service."}, status_code=403)
        with contextlib.suppress(OSError):
            os.remove(s.voix.fichier_cle)
        await s.voix.fermer()
        etat = _cle_etat()
        return JSONResponse(dict(etat, ok=True, message="Clé supprimée de cet ordinateur. La voix de l'ordinateur prendra le relais." if not etat['presente']
                                 else "Fichier supprimé, mais une clé reste fournie par la variable OPENAI_API_KEY de cette machine."))

    async def carte_etat(request):
        if not _local(request):
            return JSONResponse({'erreur': "Le capteur se règle depuis l'ordinateur sur lequel il est branché."}, status_code=403)
        return JSONResponse({'ports': await asyncio.to_thread(carte.ports), 'wifi': await asyncio.to_thread(carte.wifi_actuel)})

    async def carte_regler(request):
        if not _local(request):
            return JSONResponse({'ok': False, 'sortie': "Réservé à l'ordinateur sur lequel le capteur est branché."}, status_code=403)
        d = await request.json()
        ok, sortie = await asyncio.to_thread(carte.regler, d.get('port'), (d.get('ssid') or '').strip(), d.get('mot_de_passe') or '',
                                             (d.get('adresse') or '').strip(), (d.get('emetteur') or '').strip(), int(d.get('numero') or 2))
        return JSONResponse({'ok': ok, 'sortie': sortie})

    async def carte_installer(request):
        if not _local(request):
            return JSONResponse({'ok': False, 'sortie': "Réservé à l'ordinateur sur lequel le capteur est branché."}, status_code=403)
        ok, sortie = await asyncio.to_thread(carte.installer, (await request.json()).get('port'))
        return JSONResponse({'ok': ok, 'sortie': sortie})

    async def page(request):
        return FileResponse(os.path.join(ICI, 'statique', 'index.html'), headers={'Cache-Control': 'no-store'})

    regles = [Middleware(CORSMiddleware, allow_origins=['*'], allow_methods=['*'], allow_headers=['*'], expose_headers=['X-Duree-Ms', 'X-Comment'])]
    app = Starlette(lifespan=vie if autonome else None, middleware=regles if autonome else [], routes=[
        WebSocketRoute('/ws', flux),
        Route('/api/etat', etat), Route('/api/reglages', reglages, methods=['GET', 'POST']), Route('/api/calibrer', calibrer, methods=['POST']),
        Route('/api/journal', journal), Route('/api/voix', voix_etat), Route('/api/voix/essai', voix_essai, methods=['POST']), Route('/api/voix/wav', voix_wav, methods=['POST']),
        Route('/api/voix/son/{cle}', voix_son), Route('/api/plan', plan, methods=['GET', 'POST']),
        Route('/api/cle', cle, methods=['GET', 'POST']), Route('/api/cle/supprimer', cle_supprimer, methods=['POST']),
        Route('/api/carte', carte_etat), Route('/api/carte/regler', carte_regler, methods=['POST']), Route('/api/carte/installer', carte_installer, methods=['POST']),
        Route('/', page),
    ])
    app.state.demarrer, app.state.arreter, app.state.service = s.demarrer, s.arreter, s
    return app
