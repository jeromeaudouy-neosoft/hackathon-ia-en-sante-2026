# Contexte du projet

Document de reprise pour toute personne (ou agent IA) qui travaille sur ce repo. Le `README.md` décrit l'utilisation ; ce fichier explique **comment le projet est construit et quelles règles respecter**.

## Objectif

Projet de hackathon IA santé (décembre 2026) : **Veille**, une application de prévention des chutes pour un établissement de soins (EHPAD / clinique).

- Les soignants suivent les patients présents, réalisent des évaluations (entrée, bilan tous les 14 jours, sortie) et décident d'actions de prévention en réunion d'équipe.
- Un **modèle IA de démonstration** estime le risque de chute de chaque nouveau patient à partir de son profil ; le tableau de bord trie les patients selon ce risque.

⚠️ **Données exclusivement fictives.** Aucune authentification, aucune validation clinique. Ne jamais saisir de données réelles de santé.

## Architecture

```
navigateur ──► frontend (Next.js, port 3000)
                  │  fetch NEXT_PUBLIC_API_URL
                  ▼
               backend (FastAPI, port 8000) ──► PostgreSQL
                  │
                  └─ backend/risque_chute/ ──► train_model/modele_chutes.joblib
```

| Dossier / fichier | Rôle |
|---|---|
| `frontend/src/app/page.tsx` | nouvelle page d'accueil : plan d'étage (en construction, proposition `floor-plan-dashboard-proposal`) |
| `frontend/src/app/suivi/page.tsx` | l'interface d'origine (composant client unique) : dashboard, formulaires, réunion, archives ; supprimée en fin de phase 1 |
| `frontend/src/lib/` | code partagé du frontend : `api.ts` (client HTTP), `choix.ts` (listes fermées) |
| `frontend/src/styles/` | Tailwind et les jetons du design « WardWatch » (`tokens.css`) |
| `backend/main.py` | API FastAPI : patients, épisodes, évaluations, actions ; données de démo (`seed_demo`) |
| `backend/db.py` | base de données : moteur, session, tables d'origine (`patients`, `patient_profiles`, `facilities`) |
| `backend/service/` | service du plan d'étage : tables `floors`, `bed_assignments`, `alerts`, routes `GET /api/service` (instantané de l'étage) et `GET /api/evenements` (flux temps réel `text/event-stream` ; toute route qui modifie l'étage appelle `service/evenements.py:publier`) ; alertes de sortie de lit : `POST /api/capteurs/sortie-lit` (capteur, corps `{"bedId"}`, en-tête `X-API-Key` si `API_KEY` est définie) et `POST /api/admin/simulation/sortie-lit` (simulateur, sans clé), règles dans `service/alertes.py:declencher_alerte` ; acquittement `POST /api/alertes/{id}/resolution`, historique `GET /api/patients/{id}/alertes` |
| `backend/risque_chute/` | modèle IA : encodage, listes de choix, routes `/api/risque-chute/*` |
| `train_model/` | entraînement du modèle (notebooks, CSV de 30 patients fictifs, modèle sauvegardé) |
| `info-général` | document de référence métier : prévention des chutes et gestion de l'agressivité |
| `compose.yaml` | stack locale complète : PostgreSQL + backend + frontend |

## Données

- Tables PostgreSQL `facilities` (nom de l'établissement) et `patients`. Créées au démarrage du backend (`create_all`), puis remplies avec 7 patients de démo si la table est vide.
- Un patient contient une liste d'**épisodes** (séjours) en JSON. Chaque épisode porte : `risk` (0-100), `actions`, `assessments`, et pour les patients créés avec le modèle : `riskSource: "modele-ia"` et `profil` (les réponses du formulaire IA).
- Pas de migrations : un changement de colonne SQL n'est **pas** appliqué sur une base existante. Préférer stocker les nouvelles informations dans le JSON de l'épisode.
- `POST /api/demo/reset` efface tous les patients et remet les données de démo (route non protégée).

## Modèle IA de risque de chute

- **Type** : classification binaire, régression logistique scikit-learn (`predict_proba` → probabilité 0-1, affichée en %).
- **Cible** : « le patient est déjà tombé », déduite de la colonne *Historique médical* du CSV (le jeu ne contient aucune étiquette). Le modèle apprend donc le **profil des patients ayant déjà chuté**, pas une prédiction de chute future.
- **Entraînement** : `train_model/exploration.ipynb` (30 patients, validation croisée, AUC ≈ 0.78 ± 0.12 : résultat indicatif seulement).
- **29 variables** : âge, poids, durée de séjour, aidant, mobilité, lieu de vie, dépendance, familles d'antécédents (`ATCD_*`), classes de médicaments (`Med_*`) et nombre de médicaments, motif (`Motif_*`), signaux observés (`Signal_*`).
- **Utilisation dans l'application** : `POST /api/patients` avec un champ `profil` → le backend appelle le modèle en interne et enregistre le risque. Les routes `/api/risque-chute/predict` et `/predict/batch` existent aussi pour des appels externes (header `X-API-Key` exigé si `API_KEY` est définie).

## Règles à respecter

1. **L'encodage existe en plusieurs exemplaires** : partie 4 de `train_model/exploration.ipynb`, `train_model/prediction.ipynb` et `backend/risque_chute/encodage.py`. Toute modification doit être reportée partout, puis le modèle réentraîné et `modele_chutes.joblib` commité.
2. **Les listes de choix du formulaire IA sont fermées** et définies deux fois : `backend/risque_chute/choix.py` (source de vérité, chaque choix rangé sous la variable du modèle qu'il active) et les constantes `ANTECEDENTS`, `TRAITEMENTS`, `MOTIFS`, `SIGNAUX` de `frontend/src/lib/choix.ts`. Ajouter un choix aux deux endroits ; les tests vérifient la cohérence et que chaque choix est reconnu par le modèle.
3. **`scikit-learn` doit rester en 1.9.1** (version d'entraînement), sinon le modèle peut ne plus se charger.
4. **`NEXT_PUBLIC_API_URL` est intégrée au build du frontend** : la changer impose de reconstruire l'image (sur Coolify : Build Variable + redéploiement).
5. **Ne jamais commiter de `.env`** (ignorés par `.gitignore`). Seul `backend/.env.example` est versionné.
6. `frontend/src/app/suivi/page.tsx` est stocké avec des fins de ligne CRLF : les conserver pour garder des diffs lisibles. Les nouveaux fichiers sont en LF.

## Lancer, tester

```bash
docker compose up -d --build          # stack complète : http://localhost:3000 et http://localhost:8000/docs
cd backend && python -m pytest -q     # tests backend (SQLite temporaire, sans PostgreSQL)
```

Avant toute pull request : `bash scripts/check.sh` (ruff, pytest, ESLint, Prettier, TypeScript,
Vitest), le même contrôle que la CI. Les règles des agents IA sont dans `AGENTS.md`,
`frontend/AGENTS.md` et `backend/AGENTS.md`.

## Déploiement (Coolify, sur VPS)

Trois ressources, déployées depuis la branche `main` (redéploiement automatique au push) :

| Ressource | Configuration |
|---|---|
| PostgreSQL | base Coolify, non exposée publiquement |
| Backend | Dockerfile · Base directory `/` · Dockerfile `/backend/Dockerfile` · port 8000 · watch paths `backend/**`, `train_model/modele_chutes.joblib` |
| Frontend | Dockerfile · Base directory `/` · Dockerfile `/frontend/Dockerfile` · port 3000 · watch paths `frontend/**` |

Variables d'environnement :
- Backend : `DATABASE_URL` (URL interne Coolify **avec le préfixe `postgresql+psycopg://`** au lieu de `postgres://`), `FRONTEND_ORIGIN` (URL publique du frontend, pour le CORS), `API_KEY` (optionnelle, protège `/api/risque-chute/*`).
- Frontend : `NEXT_PUBLIC_API_URL` = URL publique du backend, en **Build Variable**.

Les deux Dockerfiles se construisent depuis la **racine du repo** : Coolify utilise la racine comme contexte de build. Les healthchecks sont définis dans les Dockerfiles ; laisser celui de l'interface Coolify désactivé (l'image Python n'a ni curl ni wget).

## Pistes non faites

- Recalculer le risque lors des bilans de suivi (aujourd'hui calculé uniquement à l'ajout du patient).
- Remplir automatiquement les « facteurs de vigilance » à partir du profil IA.
- Réduire le nombre de variables du modèle (29 variables pour 30 patients : sur-apprentissage probable).
- Authentification et protection de `/api/demo/reset` avant toute utilisation hors démonstration.
