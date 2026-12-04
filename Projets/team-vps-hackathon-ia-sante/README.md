# VPS - VEILLE PRÉVENTION & SOIN

Application de prévention des chutes réalisée par l'**équipe VPS**.

Application de démonstration avec une interface **Next.js**, une API **FastAPI** et une base **PostgreSQL**. Les données persistantes résident dans PostgreSQL ; le navigateur ne les conserve pas.

## Équipe VPS

| Membre | Rôle | Contact |
|---|---|---|
| Cédric Govaerts | Développeur Fullstack IA | [govaertscedric@gmail.com](mailto:govaertscedric@gmail.com) · [LinkedIn](https://www.linkedin.com/in/c%C3%A9dric-govaerts-503036b7/) |
| Cédric Le Varlet | Architecte TechLead | [cedric@levarlet.fr](mailto:cedric@levarlet.fr) · [LinkedIn](https://www.linkedin.com/in/cedric-le-varlet/) |
| Chakirou Koudoro | Ingénieur Digitalisation Industrielle | [chakiroukoudoro@gmail.com](mailto:chakiroukoudoro@gmail.com) · [LinkedIn](https://www.linkedin.com/in/chakirou-s%C3%A8tondji-mathusalem-koudoro-897104367/) |
| Leonardo Morandini | Médecin | [leonardo.morandini4@gmail.com](mailto:leonardo.morandini4@gmail.com) · [LinkedIn](https://www.linkedin.com/in/leonardo-morandini-56b27239a/) |
| Julien Le Clezio | Conseil en stratégie digitale / Télépilote drone professionnel | [julien.xzit@gmail.com](mailto:julien.xzit@gmail.com) · [LinkedIn](https://www.linkedin.com/in/julien-le-clezio-4339863a/) |
| Thomas Lavier-Maizonnasse | Entrepreneur Data Scientist | [thomas.lm@ahiru-t3ch.com](mailto:thomas.lm@ahiru-t3ch.com) · [LinkedIn](https://www.linkedin.com/in/thomaslavier/) |

## Prérequis

- Docker Desktop.

## Démarrer en une commande

À la racine du repo :

```bash
docker compose up -d --build
```

Docker Compose démarre PostgreSQL, l’API FastAPI (`http://localhost:8000`, documentation sur `/docs`) et l’interface Next.js (`http://localhost:3000`). Le volume PostgreSQL reste en place entre les lancements.

```bash
docker compose logs -f backend   # suivre les logs d’un service
docker compose down              # tout arrêter (données conservées)
docker compose down -v           # tout arrêter et effacer la base
```

La configuration d’exemple du backend se trouve dans `backend/.env.example`.

## Organisation

- `frontend/src/app/` : interface Next.js, routes App Router.
- `frontend/styles.css` : styles visuels réutilisés du prototype.
- `frontend/Dockerfile`, `backend/Dockerfile` : images utilisées en local et sur Coolify (contexte de build : racine du repo).
- `backend/main.py` : API FastAPI et accès PostgreSQL.
- `compose.yaml` : stack locale complète (PostgreSQL, backend, frontend).
- `backend/risque_chute/` : routes du modèle IA de risque de chute, branchées dans `main.py`.
- `train_model/` : entraînement du modèle (notebooks, données fictives, `modele_chutes.joblib`).

## Modèle IA de risque de chute

Un modèle de classification (régression logistique) estime le risque de chute d'un patient à partir de son profil : âge, mobilité, dépendance, traitements, antécédents, situation observée.

- **Entraînement** : `train_model/exploration.ipynb`, sur les 30 patients fictifs de `Hackathon_Chutes_30_patients.csv`. La cible « déjà tombé » est déduite de l'historique médical.
- **Essais** : `train_model/prediction.ipynb`.
- **API** : `POST /api/risque-chute/predict` (un patient) et `POST /api/risque-chute/predict/batch` (plusieurs patients, triés du plus au moins à risque). Réponse : `{"id_patient": "N001", "risque": 0.84, "niveau": "élevé"}`. Exemple de requête dans `http://localhost:8000/docs`.
- **Clé API optionnelle** : si `API_KEY` est définie dans `backend/.env`, ces routes exigent le header `X-API-Key`.

- **Dans l'application** : à l'ajout d'un patient, la section « Profil pour le modèle IA » (listes fermées, aucune saisie libre) est envoyée au backend, qui calcule le risque et l'enregistre dans l'épisode. Le dashboard l'affiche comme « Risque estimé (IA) ». Les listes de choix sont définies dans `backend/risque_chute/choix.py` et reprises dans `frontend/src/lib/choix.ts` ; les tests vérifient que les deux sont identiques et que chaque choix est reconnu par le modèle.

Si l'encodage des variables change dans le notebook, il faut reporter la modification dans `backend/risque_chute/encodage.py` et réentraîner le modèle. `scikit-learn` doit rester à la version utilisée pour l'entraînement (1.9.1).

Le modèle est une **démonstration** : 30 patients fictifs, aucune validation clinique, et il apprend le profil des patients déjà tombés, pas les chutes futures.

## Fonctions

- Tableau de bord, recherche, patients actifs et archivés.
- Ajout de patients, sorties, retours et historique des épisodes.
- Évaluations d’entrée, de sortie et bilans de suivi programmés tous les 14 jours.
- Recueil de la peur de tomber, de l’instabilité, des chutes rapportées et des tests de marche/équilibre cités.
- Réunion de prévention, actions fictives multiples par patient et par épisode.
- Personnalisation du nom de l’établissement.

## Limites importantes

Cette version est **sans authentification** et destinée aux seules données fictives de démonstration. Ne saisissez aucune information réelle de santé. Les évaluations et résultats sont enregistrés sans diagnostic ni score automatique ; seul le risque estimé à l’ajout d’un patient provient d’un modèle IA de démonstration, entraîné sur des données fictives et sans validation clinique. Ils ne remplacent pas une évaluation clinique ou les procédures de l’établissement. Avant tout usage réel, il faudra notamment mettre en place une authentification, des rôles et permissions, des sauvegardes, une journalisation appropriée, le chiffrement et un hébergement conforme aux obligations applicables aux données de santé. Les identifiants PostgreSQL présents dans `compose.yaml` sont réservés au poste de démonstration local.

## Development environment

This repository runs in a JetBrains Gateway dev container, created from
[project-template](https://github.com/idemidentity/project-template). The full guide
(creating, credentials, template updates, renaming) is in that repository's README.

**Open it**: Gateway → Remote Development → the dev VM → Dev Containers → New →
*Path to devcontainer.json*: `<this folder>/.devcontainer/devcontainer.json`.

**Headless browser**: Chromium is installed in the image (`/usr/bin/chromium`, also in
`CHROME_PATH`) with its system libraries, for Playwright checks and screenshots of the
frontend. Rebuild the container after pulling this change.

**Once per developer and project**, in the container terminal:

| What | Where |
|---|---|
| Claude Code login | `claude`, then `/login` |
| Mistral Vibe key | `MISTRAL_API_KEY=…` in `~/.ai/vibe/.env` (or log in through Air) |
| obsidian-second-brain research keys (optional) | `~/.ai/common/obsidian-second-brain/.env` |
| GitHub CLI | `gh auth login` |

Everything under `~/.ai` is this project's gitignored `.ai/` folder: it survives rebuilds
and stays on this machine.

**Template updates**: `uvx copier update --trust --defaults` (keeps the recorded answers;
add `--data key=value` to change one), then rebuild the container if
`.devcontainer/` or `compose.yaml` changed.

**After a change to `.devcontainer/Dockerfile`**, Gateway's rebuild alone is not
enough. Gateway derives an image from the project's image to set the container user's
UID (`jb-<hash>-uid`) and keeps reusing it while it exists, so the rebuilt container
silently starts from the old Dockerfile. On the dev VM, with the dev container stopped:

```bash
docker compose -p hackathon-ia-sante build dev
docker rm -f hackathon-ia-sante-dev-1
docker rmi -f $(docker images -q 'jb-*-uid') $(docker images -q 'jb-devcontainer-*')
```

then start the dev container again from Gateway. The pattern also matches other
projects' Gateway images on the VM; Gateway rebuilds them the next time they start.
`docker buildx history ls` and `docker buildx history inspect <id>` show which base
image a Gateway build started from (its "Materials").

| Service | Role |
|---|---|
| `dev` | The container Gateway attaches to (`/app/hackathon-ia-sante`) |
| `dockerproxy` | Read-only Docker access plus start/stop of existing containers |
| `db` | The application's Postgres 17 (`veille`), started with `dev` |
| `backend`, `frontend` | The containerised app; not started by the dev container (on the dev VM: `docker compose up -d --build backend frontend`) |

**Inside the container**, `.devcontainer/project_setup.sh` (run at creation; rerun it
after a dependency change) creates `backend/.venv` and `frontend/node_modules`.
`DATABASE_URL` already points at `db`:

```bash
cd backend && .venv/bin/uvicorn main:app --reload --host 0.0.0.0   # API on :8000
cd backend && .venv/bin/pytest                                     # tests
cd frontend && npm run dev                                         # UI on :3000
bash scripts/check.sh                                              # quality gate (as CI)
```

The dev container cannot create or exec into containers (`dockerproxy`), so
`docker compose up` for the app stack runs on the dev VM, not in the container.
