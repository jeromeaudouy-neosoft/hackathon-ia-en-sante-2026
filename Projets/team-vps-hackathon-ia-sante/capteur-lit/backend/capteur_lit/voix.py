# -*- coding: utf-8 -*-
"""Voix pour le patient, par GPT-Live d'OpenAI (la voix en direct de ChatGPT, dernière version).

Connexion : `wss://api.openai.com/v1/live/sessions`, `session.start`, `session.instructions.append`, son dans
`session.output_audio.delta`. Le son
est demandé en bonne qualité (24 kHz) et renvoyé morceau par morceau, pour être joué au fil de l'eau sur les
haut-parleurs ou l'enceinte. Vérifié le 4 déc. 2026 avec `gpt-live-1.1` et la voix française « brise » : la parole
commence environ 1,6 s après la demande.

GPT-Live envoie du son en continu, silence compris, et se paie à la durée de session (de l'ordre de 0,05 $ la
minute) : la session est donc ouverte à la demande et refermée après 90 s sans phrase.

La clé OpenAI est lue dans le fichier donné à la création, sinon dans la variable d'environnement OPENAI_API_KEY.
Elle n'est jamais renvoyée à l'interface ni écrite dans un journal.
"""
import asyncio
import base64
import json
import os
import re
import struct
import time
import unicodedata

from websockets.asyncio.client import connect

URL = 'wss://api.openai.com/v1/live/sessions'
MODELE = 'gpt-live-1.1'
CADENCE = 24000
# Voix de GPT-Live. Les deux premières sont françaises ; les autres ont un accent.
VOIX_POSSIBLES = ['brise', 'sillage', 'marin', 'cedar', 'coral', 'sage', 'ash', 'alloy', 'ballad', 'echo', 'shimmer', 'verse',
                  'quartz', 'ripple', 'vesper', 'willow', 'stone', 'gleam', 'meridian', 'nuri', 'juni', 'flitz']
VOIX_DEFAUT = 'brise'
REPOS = 90.0               # la session se referme après ce temps sans phrase
SILENCE = base64.b64encode(b'\x00' * 960).decode('ascii')       # 20 ms de silence : GPT-Live attend un micro en continu

CONSIGNE = (
    "Tu es la voix de veille de nuit d'un service de clinique, en France. Tu parles, par une enceinte posée près du lit, "
    "à un patient âgé qui peut être désorienté ou à moitié endormi. Tu parles uniquement en français de France, tu "
    "vouvoies. Le ton à prendre t'est donné avec chaque phrase, et il change d'une phrase à l'autre, du chuchotement "
    "à l'ordre ferme : tu le respectes à la lettre, sans l'adoucir et sans garder le ton de la phrase précédente. Tu ne "
    "prends jamais la parole de toi-même : tu attends qu'on "
    "te donne une phrase à dire, tu la dis exactement, mot pour mot, une seule fois, sans rien ajouter avant ni après, "
    "sans poser de question, sans conseil médical, puis tu gardes le silence.")
TONS = {
    1: "Chuchote : parle tout bas, très doucement et lentement, avec chaleur, dans un souffle, comme à quelqu'un qui dort "
       "peut-être encore et qu'on ne veut surtout pas réveiller.",
    2: "Parle d'une voix douce et posée, chaleureuse, à volume normal, lentement, sur un ton rassurant.",
    # Palier 3 : la personne se lève. Ce n'est plus le moment de rassurer, c'est une consigne de sécurité.
    3: "Ton d'autorité. Donne un ordre : voix forte, pleine, nette et assurée, celle d'une infirmière-chef qui donne une "
       "consigne de sécurité et qui doit être obéie tout de suite. Débit normal, décidé, sans traîner. Chaque mot est "
       "articulé et appuyé. Aucune douceur, aucun sourire dans la voix, aucune hésitation, aucune intonation qui monte "
       "comme pour une question. Appuie très fort sur « devez » et sur « sécurité ». Tu ne demandes pas, tu ne supplies "
       "pas, tu ne rassures pas : tu ordonnes. Sans crier et sans agressivité.",
}
TEXTES_DEFAUT = {
    1: "Tout va bien. Vous êtes à la clinique. Restez allongé, on veille sur vous.",
    2: "Tout va bien, vous êtes en sécurité. Restez dans votre lit, s'il vous plaît. Si vous voulez vous lever, "
       "appuyez sur la sonnette : une infirmière viendra vous aider.",
    3: "Vous devez rester dans votre lit, c'est important pour votre sécurité. Une infirmière va venir vous assister.",
}


def _propre(message):
    """OpenAI recopie un bout de la clé dans ses messages d'erreur : on l'enlève."""
    message = re.sub(r'sk-[A-Za-z0-9_*-]+', '[clé masquée]', str(message))
    return re.sub(r'You can find your API key at \S+', '', message).strip()[:300]


def _simple(texte):
    """Texte ramené à ses lettres, pour comparer ce qui a été dit à ce qui était demandé."""
    texte = unicodedata.normalize('NFD', texte.lower())
    return re.sub(r'[^a-z0-9]+', '', ''.join(c for c in texte if unicodedata.category(c) != 'Mn'))


def _parle(pcm):
    """Vrai si ce morceau de son contient de la parole (le silence de GPT-Live est un zéro parfait)."""
    n = len(pcm) // 2
    if not n:
        return False
    ech = struct.unpack('<%dh' % n, pcm[:2 * n])
    return max(abs(v) for v in ech[::8]) > 300


def wav(pcm):
    return (b'RIFF' + struct.pack('<I', 36 + len(pcm)) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 1, CADENCE, CADENCE * 2, 2, 16)
            + b'data' + struct.pack('<I', len(pcm)) + pcm)


class Voix:
    def __init__(self, fichier_cle=None, modele=MODELE):
        self.fichier_cle = fichier_cle
        self.modele = modele
        self.voix = VOIX_DEFAUT
        self.erreur = None
        self._ws = None
        self._taches = []
        self._ecoute = None            # file des événements de la phrase en cours
        self._verrou = asyncio.Lock()
        self._dernier = 0.0
        self._n = 0

    def _cle(self):
        if self.fichier_cle and os.path.isfile(self.fichier_cle):
            with open(self.fichier_cle, encoding='utf-8-sig') as f:
                valeur = f.read().strip().split()
            if valeur:
                return valeur[0]
        return (os.environ.get('OPENAI_API_KEY') or '').strip() or None

    def etat(self):
        return {'pret': self._ws is not None, 'cle': self._cle() is not None, 'modele': self.modele, 'voix': self.voix,
                'voix_possibles': VOIX_POSSIBLES, 'erreur': self.erreur}

    async def fermer(self):
        ws, self._ws = self._ws, None
        taches, self._taches = self._taches, []
        for tache in taches:
            tache.cancel()
        if ws is not None:
            try:
                await ws.send(json.dumps({'type': 'session.close'}))
                await ws.close()
            except Exception:
                pass

    async def _ouvrir(self):
        cle = self._cle()
        if not cle:
            self.erreur = 'clé OpenAI absente'
            raise RuntimeError(self.erreur)
        ws = await connect(URL, additional_headers={'Authorization': 'Bearer ' + cle}, open_timeout=10, close_timeout=1, max_size=2 ** 22)
        await ws.send(json.dumps({'type': 'session.start', 'session': {
            'model': self.modele, 'store': False, 'delegation': {'type': 'client'}, 'instructions': CONSIGNE,
            'audio': {'format': {'type': 'audio/pcm', 'rate': CADENCE}, 'output': {'voice': self.voix}}}}))
        while True:
            ev = json.loads(await asyncio.wait_for(ws.recv(), 10))
            if ev.get('type') == 'session.started':
                break
            if ev.get('type') == 'error':
                await ws.close()
                raise RuntimeError(_propre(json.dumps(ev.get('error'), ensure_ascii=False)))
        self._ws, self.erreur, self._dernier = ws, None, time.time()
        self._taches = [asyncio.create_task(self._nourrit(ws)), asyncio.create_task(self._lit(ws))]

    async def _nourrit(self, ws):
        """Silence envoyé en continu à la place d'un micro, et fermeture de la session après un temps sans phrase."""
        try:
            while True:
                await ws.send(json.dumps({'type': 'session.input_audio.append', 'audio': SILENCE}))
                await asyncio.sleep(0.02)
                if self._ecoute is None and time.time() - self._dernier > REPOS:
                    asyncio.create_task(self.fermer())
                    return
        except Exception:
            pass

    async def _lit(self, ws):
        """Lit tout ce que GPT-Live envoie ; ne garde que ce qui concerne la phrase en cours."""
        try:
            async for brut in ws:
                if self._ecoute is not None:
                    ev = json.loads(brut)
                    if ev.get('type') in ('session.output_audio.delta', 'session.output_transcript.delta', 'error', 'session.closed'):
                        self._ecoute.put_nowait(ev)
        except Exception:
            pass
        finally:
            if self._ws is ws:
                self._ws = None
            if self._ecoute is not None:
                self._ecoute.put_nowait({'type': 'session.closed'})

    async def connecter(self):
        """Ouvre la session à l'avance (par exemple dès le début d'un épisode d'agitation) : la phrase partira plus vite."""
        async with self._verrou:
            if self._ws is None:
                try:
                    await self._ouvrir()
                except Exception as e:
                    self.erreur = _propre(e)

    async def dire(self, palier, texte, voix=None):
        """Fait dire la phrase au ton du palier. Rend les morceaux de son (PCM 16 bits, 24 kHz, mono) au fil de l'eau,
        du premier mot au dernier. Lève une erreur si GPT-Live ne répond pas."""
        texte = re.sub(r'[«»"]', '', texte or '').strip()[:400] or TEXTES_DEFAUT.get(palier, TEXTES_DEFAUT[2])
        if palier == 3:
            # Palier ferme : les phrases sont données comme des ordres (point d'exclamation), sauf la dernière.
            # Mesuré le 4 déc. 2026 : la voix descend d'un demi-ton environ ; les mots dits restent les mêmes.
            texte = re.sub(r'\s*\.(?=\s+\S)', ' !', texte)
        async with self._verrou:
            if voix in VOIX_POSSIBLES and voix != self.voix:      # la voix se choisit à l'ouverture de la session
                self.voix = voix
                await self.fermer()
            try:
                if self._ws is None:
                    await self._ouvrir()
                self._n += 1
                self._ecoute = asyncio.Queue()
                await self._ws.send(json.dumps({'type': 'session.instructions.append', 'event_id': 'dire-%d' % self._n, 'delegation_id': None,
                                                'content': '%s Parle tout de suite. Dis exactement cette phrase, une seule fois, puis garde le silence : %s'
                                                           % (TONS.get(palier, TONS[2]), texte)}, ensure_ascii=False))
                attendu, dit, a_parle, muet, debut = _simple(texte), '', False, 0.0, time.time()
                limite = 8.0 + len(texte) * 0.14
                while True:
                    ev = await asyncio.wait_for(self._ecoute.get(), 8)
                    genre = ev.get('type')
                    if genre == 'session.output_audio.delta':
                        pcm = base64.b64decode(ev.get('delta') or '')
                        if _parle(pcm):
                            a_parle, muet = True, 0.0
                        elif a_parle:
                            muet += len(pcm) / (2 * CADENCE)
                        if a_parle and muet < 0.4:
                            yield pcm
                        # fini : tout le texte a été dit et 0,8 s de silence a suivi (ou 2,5 s de silence, par sécurité)
                        if a_parle and ((muet >= 0.8 and _simple(dit).endswith(attendu[-24:])) or muet >= 2.5):
                            break
                    elif genre == 'session.output_transcript.delta':
                        dit += ev.get('delta', '')
                    elif genre == 'error':
                        raise RuntimeError(_propre(json.dumps(ev.get('error'), ensure_ascii=False)))
                    elif genre == 'session.closed':
                        raise RuntimeError('session fermée par OpenAI')
                    if time.time() - debut > limite:
                        if not a_parle:
                            raise RuntimeError('pas de voix reçue')
                        break
                self.erreur = None
            except Exception as e:
                self.erreur = _propre(e) or 'GPT-Live ne répond pas'
                self._ecoute = None
                await self.fermer()
                raise RuntimeError(self.erreur)
            finally:
                self._ecoute = None
                self._dernier = time.time()
