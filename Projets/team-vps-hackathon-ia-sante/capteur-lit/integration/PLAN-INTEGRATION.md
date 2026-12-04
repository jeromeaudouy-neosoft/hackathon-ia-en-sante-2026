# Plan d'intégration du capteur de lit dans l'application VPS

Rédigé le 4 décembre 2026 à partir de la lecture du dépôt `hackathon-ia-sante` (branche `main`, dernier commit
`a03f22c`). Rien n'a été modifié ni envoyé : ce document décrit ce qu'il faudrait faire.

## But

La veille de nuit par capteur devient une fonction de l'application : un onglet « Veille de nuit » dans l'interface
soignant, branché sur l'API existante, puis une alerte du capteur visible sur le patient concerné.

## Principe

- Des fichiers neufs, et cinq petites retouches dans l'existant.
- Tout se coupe par une variable (`CAPTEUR_LIT=0`) : sans elle, l'application se comporte exactement comme avant.
  Les tests de l'équipe et le déploiement Coolify ne changent donc pas.
- L'interface à onglets autonome (celle de la démo) reste disponible telle quelle, en secours.

## Étape 0 : la branche

1. Créer la branche `capteur-lit-wifi` à partir de `main` (déjà faite en local, sans la clé OpenAI).
2. Ouvrir une demande de fusion, relue par un équipier.
3. Fusionner dans `main` une fois les vérifications passées (voir la fin).

## Étape 1 : le service dans l'API (fichiers neufs)

| Fichier | Rôle |
|---|---|
| `backend/capteur_lit/` | Le service : réception des mesures, détection, alerte, voix GPT-Live, API et flux |
| `backend/tests/test_capteur_lit.py` | Vérifie que l'application démarre capteur coupé, et que le service répond capteur activé |

Aucune dépendance à ajouter pour la détection et la voix : FastAPI apporte Starlette, et `uvicorn[standard]` apporte
`websockets`. Les outils de réglage du capteur par USB (`esptool`, `pyserial`, `esp-idf-nvs-partition-gen`) restent
facultatifs : ils ne servent que hors conteneur.

## Étape 2 : les retouches dans l'API existante

| Fichier | Retouche | Taille |
|---|---|---|
| `backend/main.py` | Importer le service ; le démarrer et l'arrêter dans `lifespan` ; `app.mount('/capteur', …)` ; le tout seulement si `CAPTEUR_LIT=1` | 8 lignes |
| `backend/Dockerfile` | `COPY backend/capteur_lit ./capteur_lit` | 1 ligne |
| `compose.yaml` (service `backend`) | Ouvrir le port des mesures (`5005:5005/udp`), passer `CAPTEUR_LIT` et `OPENAI_API_KEY`, un volume pour les réglages | 6 lignes |
| `backend/.env.example` | `CAPTEUR_LIT`, `CAPTEUR_SOURCE`, `OPENAI_API_KEY` (noms seulement) | 3 lignes |

Deux adaptations de notre côté avant de brancher :

- **Démarrage explicite.** FastAPI n'exécute pas le cycle de vie d'une application montée : notre service doit
  exposer `demarrer()` et `arreter()`, appelés depuis le `lifespan` de `main.py`. Aujourd'hui il démarre tout seul,
  ce qui ne marche que lancé à part.
- **Règles d'accès.** Retirer notre réglage permissif et laisser s'appliquer celui de `main.py` (origine de
  l'interface seulement).

## Étape 3 : l'interface

| Fichier | Retouche | Taille |
|---|---|---|
| `frontend/src/app/CapteurLit.tsx` | Nouveau : le composant (onglets Détection et IA) | fichier neuf |
| `frontend/src/app/page.tsx` | Ajouter la vue `"veille"` au type de `view`, un bouton « Veille de nuit » dans la barre latérale, et l'affichage du composant avec l'adresse `${API_URL}/capteur` | 4 lignes |

`page.tsx` est en fins de ligne CRLF : les conserver, comme le demande `CONTEXTE.md`.

Variante sans toucher à `page.tsx` : une page à part (`frontend/src/app/capteur/page.tsx`), atteinte par un lien.

À harmoniser ensuite : le composant a ses propres couleurs (fond sombre), pas celles de `styles.css`.

## Étape 4 : relier le capteur à un patient (l'alarme)

C'est ce qui fait de la détection une vraie fonction de l'application. Plus long, et à décider avec l'équipe.

1. Dans l'onglet, choisir le **patient surveillé** parmi les patients actifs.
2. À chaque alerte, le service appelle une fonction de `main.py` qui ajoute l'événement dans le JSON de l'épisode
   en cours (`alertes : date, type, pic`). Pas de nouvelle colonne, conformément à la règle « pas de migration ».
3. Sur le tableau de bord, une pastille « Alerte capteur » sur la ligne du patient, avec l'heure.

Fichiers touchés : `backend/main.py` (une fonction et une route de lecture), `frontend/src/app/page.tsx` (affichage
de la pastille).

## Étape 5 : faire tourner la démo sur le PC de présentation

- Lancer l'application de l'équipe : `docker compose up -d --build db backend frontend`.
- **Port 3000** : l'interface de l'équipe le prend. L'ancien logiciel de réception du capteur, qui l'occupe
  aujourd'hui, n'est plus nécessaire : le service reçoit directement les mesures.
- **Régler le capteur** (onglet « Capteur ») ne marche pas depuis un conteneur, qui ne voit pas le port USB : garder
  pour cela l'interface autonome (`python -m capteur_lit`, port 8765), lancée hors conteneur.
- **Clé OpenAI** : dans `backend/.env` sur le PC, jamais dans le dépôt.

## Ordre conseillé et durées

Les durées sont des estimations, non mesurées.

| Lot | Contenu | Durée estimée | Risque |
|---|---|---|---|
| A | Étapes 0 à 3, essayées en local sur le PC de présentation | 30 à 40 min | Le composant n'a jamais tourné dans Next 16 ; arrivée des mesures dans le conteneur à vérifier |
| B | Étape 4, lien avec le patient | 30 à 45 min de plus | Touche davantage `page.tsx`, à faire avec son auteur |
| Repli | Aucune intégration : un lien de l'application vers l'interface autonome | 5 min | Aucun |

## Vérifications avant de fusionner

1. `cd backend && pytest` : les tests de l'équipe passent, capteur coupé.
2. `cd frontend && npm run lint && npm run build`.
3. Démo de bout en bout sur le PC : calme, agitation, alerte, voix, et l'onglet dans l'application.
4. Aucun secret dans la branche (`.env` et `donnees/` ignorés).

## Décisions à prendre

1. Onglet dans l'application (`page.tsx`) ou page à part ?
2. Le lot B avant le pitch, ou seulement présenté comme la suite ?
3. Qui relit et fusionne ?
4. Le dépôt prévoit une procédure de « proposal » (`docs/vault/Proposals/`) pour les plans : l'appliquer ici, ou
   s'en dispenser pour le hackathon ?
