# Capteur de lit par Wi-Fi : intégration dans l'application (Python + Next.js)

Ce dossier contient tout ce qu'il faut pour brancher la détection dans l'application de l'équipe.

| Dossier | Contenu |
|---|---|
| `backend/capteur_lit/` | Le service Python : réception des cartes, détection, voix GPT-Live, alarme, API |
| `backend/capteur_lit/statique/index.html` | L'interface de référence à onglets (Détection, Plan, Caméra, IA, Capteur), servie par le service |
| `backend/capteur_lit/materiel/` | Le programme du capteur (ESP32-S3) prêt à installer, et l'outil qui y enregistre le Wi-Fi |
| `materiel-sources/` | Nos ajouts au programme open source RuView (LED, buzzer, écoute d'un émetteur précis) |
| `donnees/` | Réglages du service et clé OpenAI, propres à chaque machine (jamais envoyés sur GitHub) |
| `frontend/CapteurLit.tsx` | Un composant Next.js (vue simplifiée : Détection et IA) qui lit le service |

## Ce qui a été vérifié, et ce qui ne l'a pas été (4 déc. 2026)

- **Vérifié** : le moteur Python redonne les chiffres de la page de test d'origine sur l'enregistrement de la
  séance du 4 déc. à 10h59 (écart de 7 % au plus sur la médiane de chaque phase ; `python essai_moteur.py`).
- **Vérifié** : le service complet, en rejouant cet enregistrement en direct par le réseau : états, épisodes,
  alerte, voix déclenchée dans l'ordre chuchoté puis ferme.
- **Vérifié** : la voix GPT-Live (`gpt-live-1.1`, voix françaises « brise » et « sillage ») de bout en bout par le
  service : premier mot 1,6 s après la demande quand la session est ouverte, 3,4 s sinon. Personne ne l'a encore
  jugée à l'oreille au moment où ces lignes sont écrites.
- **Vérifié** : l'interface de référence s'affiche sans défilement et sans erreur dans Chrome.
- **Pas vérifié** : le composant `CapteurLit.tsx` compile, mais n'a jamais tourné dans une vraie application Next.js.
- **Pas vérifié** : le service derrière de vraies cartes en direct (elles étaient hors réseau pendant le portage).
- **Pas vérifié** : l'envoi de l'alarme vers une adresse (`alarme_url`), faute d'adresse à appeler.

## Lancer le service

```bash
cd backend
pip install -r requirements.txt
python -m capteur_lit --source udp:5005 --donnees ../donnees --reseau
```

- Les cartes ESP32 doivent envoyer leurs mesures à cette machine, port 5005.
- L'interface de référence est sur `http://<machine>:8765/`.
- `--reseau` rend le service visible des autres appareils ; sans cette option, cette machine seulement.
- Derrière le logiciel de réception RuView, s'il tourne déjà sur la machine :
  `python -m capteur_lit --source ws://localhost:3001/ws/sensing --donnees ../donnees`

**Clé OpenAI** (pour la voix) : une ligne dans `<donnees>/cle_openai.txt`, ou la variable d'environnement
`OPENAI_API_KEY`. Elle ne sort jamais du service. Le plus simple : la coller dans l'onglet « IA (voix) » de l'interface, qui la vérifie auprès d'OpenAI avant de l'enregistrer, et permet de la supprimer. Sans clé, l'interface parle avec la voix du navigateur.

> La clé n'est jamais dans le dépôt : `donnees/cle_openai.txt` est ignoré par git. Chacun y dépose la sienne,
> sur la machine qui lance le service.

**Voix** : GPT-Live d'OpenAI (`wss://api.openai.com/v1/live/sessions`, modèle `gpt-live-1.1`). GPT-Live se paie à la durée de session (de l'ordre de 0,05 $ la
minute) : le service ouvre la session au début d'un épisode d'agitation et la referme après 90 s sans phrase.

## Le capteur : matériel et Wi-Fi

- **Matériel** : une carte ESP32-S3 (testé sur Freenove ESP32-S3 WROOM et sur une ESP32-S3 16 Mo), alimentée en USB.
- **Principe** : la carte mesure comment le signal d'un émetteur Wi-Fi (la borne, ou un téléphone en partage de
  connexion) est perturbé par les mouvements. Le lit doit être sur la ligne entre l'émetteur et la carte.
- **Le capteur ne comprend que le Wi-Fi 2,4 GHz**, et il envoie ses mesures à une adresse fixe : il faut donc le
  régler à chaque changement de Wi-Fi ou d'ordinateur.
- **Onglet « Capteur » de l'interface** : brancher la carte en USB sur la machine du service, connecter cette machine
  au Wi-Fi voulu, vérifier les cases pré-remplies (nom du Wi-Fi, adresse de la machine, émetteur), saisir le mot de
  passe, enregistrer. Une carte neuve reçoit d'abord le programme par le bouton « Capteur neuf ».
- Outils nécessaires sur la machine : `pip install esptool esp-idf-nvs-partition-gen pyserial` (inclus dans
  `requirements.txt`). Dans un conteneur Docker, le port USB n'est pas visible : lancer le service hors conteneur
  pour cette opération.
- Vérifié le 4 déc. : réglage d'une carte par cet onglet, puis reconnexion et reprise des mesures (30 par seconde).
  L'installation du programme par le bouton n'a pas été essayée telle quelle (elle l'a été en ligne de commande).

## Le monter dans une application FastAPI ou Starlette existante

```python
from capteur_lit.service import creer_app

app.mount('/capteur', creer_app(source='udp:5005', donnees='./donnees', alarme_url='http://localhost:8000/api/alertes'))
```

## Ce que le service expose

| Adresse | Rôle |
|---|---|
| `WS /ws` | Flux : l'état 4 fois par seconde, et les événements |
| `GET /api/etat` | Dernier état |
| `GET` ou `POST /api/reglages` | Réglages (`mode`, `risque`, `auto`, `seuil`, `voix_active`, `voix`, `textes`, `alarme_url`) |
| `POST /api/calibrer` | 20 s de calibrage, patient en place et calme |
| `GET /api/journal` | Derniers épisodes d'agitation |
| `GET /api/voix` | État de la voix GPT-Live, voix possibles, textes |
| `POST /api/voix/essai` | `{"palier": 1, "texte": "…", "voix": "brise"}` fait dire le palier ; le son arrive par `/ws` |
| `POST /api/voix/wav` | Même demande, mais rend le son entier (`audio/wav`) une fois la phrase finie |
| `GET /api/voix/son/<id>` | Son complet d'une phrase déjà dite (`<id>` = le `flux` du message `voix`) |
| `GET` ou `POST /api/plan` | Plan de la pièce |
| `GET /api/carte` | Capteurs branchés en USB et Wi-Fi actuel de la machine (depuis la machine elle-même seulement) |
| `POST /api/carte/regler` | Enregistre un Wi-Fi dans le capteur : `port`, `ssid`, `mot_de_passe`, `adresse`, `emetteur` |
| `POST /api/carte/installer` | Installe le programme sur un capteur neuf : `port` |

**État** (message `etat`) :

```json
{ "type": "etat", "etat": "calme", "indice": 4.6, "seuil": 9.5, "decide": 2, "auto": false,
  "cartes": [{ "id": 2, "indice": 4.6, "plancher": 4.1, "lien": -53, "vif": true }],
  "episode": null, "calibrage_en_cours": null, "voix_active": true }
```

`etat` vaut `deconnecte`, `attente`, `calme`, `agite`, `alerte_agitation` ou `alerte_ample`.

**Événements** : `episode_debut`, `episode_fin`, `alerte`, `calibrage`, et pour la voix, dans l'ordre :

- `{"type": "voix", "palier": 1, "texte": "…", "voix": "brise", "flux": "ab12…", "cadence": 24000}` : une phrase commence ;
- `{"type": "son", "flux": "ab12…", "pcm": "<base64>"}` : un morceau de son (PCM 16 bits, mono, 24 kHz), à jouer
  bout à bout avec le précédent ;
- `{"type": "son_fin", "flux": "ab12…", "ok": true, "secondes": 4.7}` : la phrase est finie. Si `ok` est faux et
  qu'aucun morceau n'est arrivé, l'interface dit le texte avec la voix du navigateur.

**Alarme vers l'application** : si `alarme_url` est réglée, chaque alerte y est envoyée par `POST` en JSON :

```json
{ "source": "capteur-lit-wifi", "type": "agitation", "horodatage": "2026-12-04T11:02:04+0100",
  "risque_delai_s": 8, "pic": 30.1, "seuil": 9.5 }
```

`type` vaut `agitation` ou `mouvement_ample`.

## Le composant Next.js

Copier `frontend/CapteurLit.tsx` dans `components/`, puis :

```tsx
import CapteurLit from '@/components/CapteurLit';

<div style={{ height: 520 }}>
  <CapteurLit url="http://localhost:8765" />
</div>
```

L'adresse peut aussi venir de `NEXT_PUBLIC_CAPTEUR_URL`. Le composant montre les onglets Détection et IA (voix).
Pour afficher aussi le Plan et la Caméra tels quels : `<iframe src="http://localhost:8765/" />`.

## Les règles, en clair

- **Indice d'agitation** : sur la dernière seconde, de combien le signal Wi-Fi reçu par une carte varie, en %.
- **Seuil** : automatique (2 fois le niveau calme des 3 dernières minutes) ou fixé par le calibrage
  (2,5 fois la médiane du calme, et au moins 1,3 fois son 90e centile). Calibrer avec le patient en place :
  un seuil appris sur une pièce vide est trop bas et donne de fausses alertes.
- **Épisode** : commence après 1 s au-dessus du seuil, finit après 2 s en dessous.
- **Alerte** : quand l'épisode dure plus que le délai du profil de risque (3, 8 ou 15 s) ; plus tôt si le
  mouvement est ample (plus de 3 fois le seuil).
- **Voix** : la première intervention est toujours chuchotée ; puis voix normale si l'agitation dure jusqu'à
  l'alerte, voix ferme si le mouvement est ample. Textes et délais provisoires, à valider par le médecin.

## Limites à dire

- On n'est détecté que sur la ligne entre l'émetteur et la carte qui écoute, ou à 30 cm environ de part et d'autre.
- L'indice mesure le mouvement, pas la présence : un patient immobile et un lit vide se ressemblent.
- Mesures faites sur une seule personne, dans une seule pièce calme. C'est un démonstrateur.
- La voix passe par OpenAI (GPT-Live) : démonstration seulement, pas de vrais patients.
