---
type: proposal-requirements
date: 2026-12-04
tags: [proposal, user-stories]
ai-first: true
proposal: "[[Proposals/floor-plan-dashboard-proposal/description|floor-plan-dashboard-proposal]]"
---
# Exigences : user stories du plan d'étage interactif

## For future agent
This note is the requirements spec of the floor-plan-dashboard proposal, saved on
2026-12-04: the team's user stories (in French, kept as written) for the interactive
floor-plan dashboard, split into Phase 1 (POC, epics 1-5), Phase 2 (MVP, epics 6-8) and
Phase 3 (post-hackathon vision, epics 9-10). The specs are developer-defined and not yet
reviewed against the codebase.

User stories définies par l'équipe, rangées par phase et par épique. Chaque story porte
ses critères d'acceptation (définition du « terminé »).

- **Phase 1 : Preuve de concept (POC)** : épiques 1 à 5
- **Phase 2 : MVP / fonctionnalités souhaitables** : épiques 6 à 8
- **Phase 3 : Post-hackathon / vision future** : épiques 9 et 10

---

## Phase 1 : Preuve de Concept (POC)

> **Note globale POC :** Le contrôle d'accès basé sur les rôles (RBAC) est désactivé pour
> le POC. Tous les utilisateurs connectés disposent à la fois des droits Personnel Médical
> et Administrateur.

### Épique 1 : Configuration du système et du plan d'étage visuel (Admin)

#### US 1.1 : Accéder aux paramètres d'administration et au mode d'édition visuelle du plan

En tant qu'**Administrateur**, je veux accéder aux paramètres système/IA via une icône
d'engrenage et activer l'édition visuelle du plan via une icône de crayon à côté de la
barre de recherche, afin que la modification de l'agencement s'effectue directement sur le
canevas plutôt que via des champs dans le panneau d'administration.

Critères d'acceptation :

- Cliquer sur l'icône d'engrenage ouvre le panneau d'administration réservé uniquement aux
  réglages système (simulateur d'alerte en Phase 1, clé API Mistral et documents RAG en
  Phase 2).
- Cliquer sur l'icône crayon bascule le canevas 2D principal en Mode Édition visuelle
  (sans aucun champ de saisie numérique d'agencement dans la vue d'administration).

#### US 1.2 : Éditer visuellement le plan d'étage sur le canevas

En tant qu'**Administrateur**, je veux modifier visuellement et enrichir le plan d'étage
prédéfini par défaut directement sur le canevas 2D lorsque le mode édition est actif, afin
de personnaliser l'agencement du service intuitivement sans saisir manuellement des
coordonnées ou des dimensions.

Critères d'acceptation :

- L'activation du Mode Édition via l'icône crayon affiche une grille d'alignement ainsi
  que les boutons Enregistrer / Annuler par-dessus le plan existant (US 2.1).
- **Redimensionner l'espace de l'étage :** Faire glisser les bords ou les coins extérieurs
  du périmètre redimensionne la surface globale de l'étage.
- **Ajouter et modifier des chambres :** Cliquer sur une icône + ajoute une nouvelle
  chambre sur le canevas ; les chambres peuvent être déplacées par glisser-déposer et
  redimensionnées en tirant leurs bords/coins (avec magnétisme sur la grille).
- **Configurer les sections de lits des chambres :** L'administrateur peut ajouter ou
  supprimer des subdivisions de lits à l'intérieur d'une chambre (1, 2 ou 3+ sections
  pleine hauteur par chambre, numérotées automatiquement ex. : 201-A, 201-B) plutôt que de
  placer des icônes de mobilier détaillées.
- Les modifications sont sauvegardées sur le plan au clic sur Enregistrer (l'attribution
  des patients reste gérée séparément sur le tableau de bord principal via l'US 3.1).

### Épique 2 : Plan d'étage interactif et navigation (Personnel Médical)

#### US 2.1 : Initialiser un plan d'étage prédéfini par défaut

En tant que membre du **Personnel Médical**, je veux que la plateforme démarre avec un plan
d'étage prédéfini par défaut contenant un minimum de 6 chambres avec des capacités
variables (1, 2 et 3 lits), afin que le tableau de bord, l'admission des patients et les
alertes soient immédiatement opérationnels avant même le développement de l'éditeur visuel
d'administration.

Critères d'acceptation :

- Au chargement initial (avant toute modification personnalisée via l'US 1.2), le système
  affiche un plan prédéfini par défaut comportant un minimum de 6 chambres (ex. : ROOM 201
  à ROOM 206).
- Les chambres prédéfinies incluent une répartition variée de configurations à 1, 2 et
  3 lits (ex. : deux chambres à 1 lit, deux chambres à 2 lits et deux chambres à 3 lits),
  chaque section de lit étant automatiquement libellée (201-A, 202-A, 202-B, 203-A, 203-B,
  203-C, etc.).
- Chaque section de lit prédéfinie est immédiatement interactive pour l'admission des
  patients (US 3.1), la consultation des dossiers (US 4.1) et le déclenchement d'alertes
  capteurs (US 5.1).

#### US 2.2 : Visualiser le tableau de bord du plan en 2D

En tant que membre du **Personnel Médical**, je veux que la page d'accueil affiche un plan
en vue de dessus (2D) abstrait et lisible à distance du service, afin de voir l'état en
temps réel d'occupation et de risque de chute de toutes les chambres et sections de lits
depuis le poste de soins.

Critères d'acceptation :

- **Agencement abstrait par sections de chambre :** Les lits sont représentés sous forme
  de sections de chambre pleine hauteur et codées par couleur (1, 2 ou 3+ sections par
  chambre selon le nombre de lits), séparées par des lignes de séparation verticales en
  pointillés/hachurées - sans illustrations détaillées de lit, d'oreiller ou de bouton
  d'ajout de mobilier.
- **Code couleur d'occupation :** Les sections de lits occupées sont colorées de manière
  distincte ; les sections de lits vides sont grisées.
- **Typographie lisible à distance :** Affiche des titres de chambre de grande taille
  (ex. : ROOM 201, ROOM 202) et des numéros de lit grands et en gras (ex. : 201-A, 201-B)
  positionnés en haut à gauche de chaque section de lit.
- **Badges circulaires de risque de chute à fort contraste :** Les sections de lits
  occupées par un patient identifié à risque de chute Élevé (High) ou Modéré (Moderate)
  affichent un grand badge d'avertissement circulaire à fort contraste, visible à travers
  la pièce (distinct des alarmes actives clignotant en rouge).
- **Sélecteur d'étage simulé (maquette) :** Affiche un élément d'interface simulé (ex. :
  menu déroulant « Étage 1 » avec des options désactivées/fictives) pour illustrer la
  gestion multi-étages prévue en Phase 3.

#### US 2.3 : Déplacer, zoomer et réinitialiser automatiquement la carte

En tant que membre du **Personnel Médical**, je veux pouvoir me déplacer (pan) et zoomer
sur le plan à l'aide de gestes tactiles ou de la souris, afin d'inspecter des chambres
spécifiques de près sur ordinateur ou tablette.

Critères d'acceptation :

- Le cliquer-glisser (souris) ou le glissement tactile permet de déplacer la vue.
- La molette de la souris ou le pincement tactile (pinch-to-zoom) ajuste le niveau de zoom.
- Après une période d'inactivité définie, la vue se réinitialise automatiquement sur la vue
  d'ensemble dézoomée par défaut.

#### US 2.4 : Rechercher et accéder directement à un patient

En tant que membre du **Personnel Médical**, je veux rechercher un patient via une barre de
recherche en haut à droite (visible lorsque le panneau latéral de détails est fermé) et le
sélectionner dans une liste déroulante, afin d'accéder directement à sa section de lit et
à son dossier.

Critères d'acceptation :

- La saisie dans la barre de recherche affiche une boîte de résultats directement en
  dessous avec une liste filtrée des patients correspondants.
- Cliquer sur un patient dans la liste centre automatiquement le plan sur sa section de lit
  et ouvre son panneau de vue détaillée.

### Épique 3 : Admission des patients, évaluation des risques et sortie (Personnel Médical)

#### US 3.1 : Admettre et attribuer un patient à une section de lit vide

En tant que membre du **Personnel Médical**, je veux cliquer sur une section de lit vide
(grisée) pour ouvrir le formulaire d'admission, afin d'enregistrer un nouveau patient avec
l'ensemble de ses données démographiques, cliniques et environnementales de base et de
l'attribuer à ce lit.

Critères d'acceptation :

- Pré-remplit automatiquement le Numéro de lit (Numéro de lit fictif, ex. : 201-A), le
  Secteur d'hospitalisation et le Lieu de prise en charge (Hospitalisation / Domicile) en
  fonction de la section de lit sélectionnée.
- Recueille les **Données démographiques et de séjour** : Identifiant patient (ID patient),
  Sexe (Femme / Homme), Âge (ans), Poids (kg), Motif d'hospitalisation et Durée
  d'hospitalisation écoulée (j).
- Recueille les **Données cliniques et facteurs de risque** : Mobilité actuelle (Autonome,
  Canne, Déambulateur, Béquilles, Aide humaine), Chutes sur 12 mois, Antécédents médicaux
  et Historique médical (> 12 mois). (La saisie des traitements en cours est reportée en
  Phase 2 via l'US 8.1).
- Recueille le **Contexte de vie et d'accompagnement** : Mode de vie, Présence aidant (Non,
  Visites occasionnelles, Visites quotidiennes) et Environnement domicile (Escaliers,
  Tapis, Éclairage nocturne insuffisant, Barres d'appui, Téléassistance, etc.).

> Note (2026-12-04, Q2 of `open-questions.md`): the developer agreed that Phase 1 already
> collects current medications, picked from the model's closed list; US 8.1 adds free
> entries in Phase 2 (`decisions.md`, D8).

#### US 3.2 : Évaluer la métrique de risque de chute calculée par modèle lors de l'admission

En tant que membre du **Personnel Médical**, je veux qu'un modèle prédictif calcule une
métrique de risque de chute une fois le profil du patient complété, afin de savoir
immédiatement si le patient nécessite une surveillance de sortie de lit.

Critères d'acceptation :

- Évalue le risque de chute via un modèle de score/prédiction à partir des données
  structurées du profil (Âge, Sexe, Chutes sur 12 mois, Mobilité actuelle, Antécédents
  médicaux et Motif hospitalisation).
- Produit une Métrique de risque de chute chiffrée (ex. : score de risque / pourcentage de
  probabilité et niveau de risque : Faible, Modéré, Élevé).
- Signale automatiquement les patients à risque Modéré ou Élevé comme nécessitant une
  surveillance de lever et affiche le grand badge circulaire d'avertissement de risque de
  chute à fort contraste dans leur section de lit sur le plan (US 2.2).

> Note (2026-12-04, Q1 of `open-questions.md`): the model scores the profile fields it was
> trained on; Sex and Falls in 12 months are recorded but not scored, and are exported for
> a later retraining spike (`decisions.md`, D8). Who is monitored follows the staff-set
> mobility protocol, defaulted from this risk level (D16).

#### US 3.3 : Enregistrer la sortie d'un patient et libérer la section de lit

En tant que membre du **Personnel Médical**, je veux pouvoir enregistrer la sortie d'un
patient depuis sa vue de profil, afin que la section de lit soit libérée et redevienne vide
(grisée) sur le plan.

Critères d'acceptation :

- L'action est accessible depuis l'onglet Données du profil du panneau détaillé du patient.
- La confirmation de la sortie désaffecte le patient, efface les alertes actives ainsi que
  le badge circulaire de risque de chute liés à ce séjour, et réinitialise la section de
  lit à l'état vide grisé.

### Épique 4 : Panneau de gestion du patient (Personnel Médical)

#### US 4.1 : Ouvrir la vue détaillée du patient en écran partagé

En tant que membre du **Personnel Médical**, je veux cliquer sur une section de lit occupée
pour ouvrir un panneau latéral coulissant depuis la droite occupant 80 % de l'écran, afin
de gérer le dossier du patient tout en conservant 20 % du plan visibles à gauche pour
passer facilement à un autre patient.

#### US 4.2 : Naviguer et modifier les onglets du dossier patient (incluant la métrique de risque de chute)

En tant que membre du **Personnel Médical**, je veux que le panneau détaillé contienne des
onglets distincts - Données du profil, Documents et Alertes - avec un affichage clair de la
métrique de risque de chute calculée par le modèle, afin d'évaluer la gravité du risque et
de mettre à jour le dossier du patient.

Critères d'acceptation :

- **Données du profil :**
  - Affiche de manière visible la Métrique de risque de chute calculée par le modèle (ex. :
    score numérique / probabilité en % et badge de niveau de risque) en haut du profil du
    patient.
  - Permet de consulter et modifier toutes les données renseignées à l'admission -
    Identité & biométrie (ID patient, Sexe, Âge, Poids), Séjour (Lieu de prise en charge,
    Secteur d'hospitalisation, Numéro de lit, Motif hospitalisation, Durée écoulée), Profil
    clinique (Mobilité actuelle, Chutes sur 12 mois, Antécédents médicaux, Historique
    médical) et Cadre de vie (Mode de vie, Présence aidant, Environnement domicile) - ainsi
    que des notes cliniques libres.
  - La modification des facteurs cliniques recalcule dynamiquement la Métrique de risque de
    chute et met à jour l'affichage/niveau du grand badge circulaire de risque de chute dans
    la section de lit sur le plan.
- **Documents :** Importer et consulter les fichiers propres au patient.
- **Alertes :** Consulter les alertes actives et l'historique des alertes du patient.

### Épique 5 : Alertes de chute en temps réel et résolution (Personnel Médical)

#### US 5.1 : Détection en temps réel des sorties de lit via l'API du capteur Wi-Fi

En tant que membre du **Personnel Médical**, je veux que la plateforme reçoive les
événements en temps réel d'un capteur de mouvement Wi-Fi placé sous le lit et déclenche
immédiatement une alerte sur le tableau de bord sans rechargement de page lorsqu'un patient
sous restriction tente de quitter son lit sans surveillance, afin d'intervenir avant
qu'une chute ne survienne.

Critères d'acceptation :

- Expose un point de terminaison API (endpoint) qui accepte les requêtes de mouvement /
  sortie de lit liées à l'identifiant d'un lit spécifique.
- Envoie des mises à jour d'alerte en temps réel aux clients connectés (via WebSocket/SSE)
  sans rafraîchissement manuel lorsque le patient assigné a pour consigne de ne se lever
  que sous surveillance.

#### US 5.2 : Notifications d'alerte visuelles unifiées, codes séquentiels et signal sonore

En tant que membre du **Personnel Médical**, je veux recevoir des signaux visuels unifiés
lisibles à distance, un code d'alerte séquentiel centré et un bip sonore lorsqu'une alerte
se déclenche, afin qu'aucune situation urgente ne passe inaperçue dans le service.

Critères d'acceptation :

- **Badge circulaire d'alerte unifié :** Affiche un grand badge circulaire à fort contraste
  avec une icône de cloche (style conteneur d'erreur), harmonisé en taille et en style avec
  le badge de risque de chute (US 2.2).
- **Pastille de code d'alerte séquentiel centrée :** Affiche au centre de la section de lit
  en alerte une pastille (pill) bien visible indiquant un code séquentiel (ex. : ALERT-01,
  ALERT-02, incrémenté à chaque nouvelle alerte), remplaçant le petit texte d'alerte en
  ligne.
- **Clignotement continu :** L'ensemble de la section de lit clignote en rouge en continu
  jusqu'à ce que l'alerte soit résolue.
- **Signal sonore :** Un bip sonore se déclenche à l'arrivée de l'alerte.

#### US 5.3 : Tri et acquittement des alertes

En tant que membre du **Personnel Médical**, je veux que le clic sur une section de lit en
état d'alerte ouvre automatiquement l'onglet Alertes, afin de pouvoir acquitter l'alarme une
fois la situation résolue.

Critères d'acceptation :

- Cliquer sur une section de lit ayant une alerte active ouvre le panneau latéral (80 %)
  directement sur l'onglet Alertes (prioritaire sur l'onglet par défaut) et affiche le code
  d'alerte séquentiel correspondant (ex. : ALERT-01).
- Inclut une action « Ignorer / Résoudre l'alerte » qui arrête le clignotement rouge de la
  section de lit et retire le badge circulaire cloche ainsi que la pastille de code
  d'alerte de la carte.

#### US 5.4 : Simuler une alerte de sortie de lit (Démo / Déclencheur de secours)

En tant qu'**Administrateur** ou **Présentateur**, je veux disposer d'un bouton dans le
panneau d'administration permettant de simuler l'envoi d'une alerte capteur pour une section
de lit occupée sélectionnée, afin de tester et démontrer de manière fiable le flux d'alerte
de bout en bout même si le capteur Wi-Fi physique est hors ligne.

Critères d'acceptation :

- Appelle exactement le même pipeline de déclenchement d'alerte que le point de terminaison
  API matériel (US 5.1), en attribuant le code séquentiel ALERT-XX suivant.

---

## Phase 2 : MVP / Fonctionnalités souhaitables (Nice to Haves)

### Épique 6 : Base de connaissances IA et recommandations cliniques (Admin & Personnel Médical)

#### US 6.1 : Configurer le LLM et la base de connaissances (RAG)

En tant qu'**Administrateur**, je veux saisir la clé API Mistral et importer des documents
de protocoles médicaux dans le panneau d'administration, afin que l'IA puisse fournir des
recommandations contextualisées et fondées sur les protocoles.

Critères d'acceptation :

- Champ de saisie sécurisé pour enregistrer/mettre à jour la clé API Mistral.
- Module d'importation de fichiers pour intégrer les documents de référence dans le
  pipeline RAG.

#### US 6.2 : Générer des suggestions IA de prévention des chutes

En tant que membre du **Personnel Médical**, je veux que le LLM suggère des protocoles de
prise en charge pendant et après l'admission lorsqu'un patient est identifié comme
présentant un risque de chute, afin de prendre immédiatement des mesures préventives
conformes aux directives de l'hôpital.

Critères d'acceptation :

- Se déclenche automatiquement lorsqu'un profil patient est signalé à risque de chute lors
  de l'admission.
- Le LLM interroge la base de connaissances RAG (configurée dans l'US 6.1) pour afficher des
  recommandations de prévention adaptées.

#### US 6.3 : Discussion IA contextuelle, ajout de fichiers et mise à jour du profil assistée par IA (Chat LLM)

En tant que membre du **Personnel Médical**, je veux disposer d'un onglet Chat LLM dans le
panneau détaillé du patient permettant de discuter avec l'IA, de joindre des fichiers
directement dans la conversation et de laisser l'IA mettre à jour le profil du patient pour
moi, afin d'extraire rapidement les évolutions cliniques depuis des comptes rendus ou
ordonnances sans saisie manuelle fastidieuse.

Critères d'acceptation :

- Propose une interface de discussion contextuelle s'appuyant sur les données du profil
  patient, ses documents importés et les protocoles RAG de l'hôpital.
- Intègre un bouton de pièce jointe dans la zone de saisie du chat permettant d'importer
  des fichiers (ex. : PDF, notes cliniques, comptes rendus, ordonnances) directement dans
  la discussion.
- Peut extraire des données structurées à partir des échanges ou des fichiers joints (ex. :
  évolution de la mobilité, nouveaux antécédents médicaux, chutes récentes ou traitements
  en cours de l'US 8.1) et proposer/appliquer les modifications dans l'onglet Données du
  profil (US 4.2).
- Affiche un récapitulatif clair des modifications proposées pour validation en un clic par
  le soignant avant enregistrement, et recalcule automatiquement la Métrique de risque de
  chute (US 3.2, US 4.2) après confirmation.

#### US 6.4 : Résolution d'alerte assistée par IA

En tant que membre du **Personnel Médical**, je veux que l'onglet Alertes affiche
immédiatement une recommandation générée par le LLM lorsqu'une alerte est active, afin de
disposer d'étapes claires et basées sur les protocoles pour résoudre rapidement la
situation.

Critères d'acceptation :

- Génère ou affiche automatiquement les étapes de résolution dans l'onglet Alertes en
  fonction du contexte du patient et des documents RAG.

### Épique 7 : Vue liste des patients du service (Personnel Médical)

#### US 7.1 : Ouvrir le panneau latéral de la liste des patients avec tableau prioritaire des alertes actives

En tant que membre du **Personnel Médical**, je veux cliquer sur une icône de liste depuis la
vue du plan pour ouvrir le répertoire des patients dans le panneau latéral coulissant, avec
les patients en état d'alerte affichés dans un tableau séparé et mis en évidence tout en
haut, afin que les situations urgentes soient immédiatement visibles avant le reste de la
liste.

Critères d'acceptation :

- Une icône de liste cliquable est accessible depuis la vue principale du plan d'étage.
- Cliquer sur l'icône ouvre le panneau latéral droit (occupant 80 % de l'écran, reprenant le
  même style de conteneur que la vue détaillée du patient de l'US 4.1).
- **Tableau prioritaire des alertes actives :** Affiche un tableau distinct et mis en
  évidence au-dessus de la liste principale regroupant tous les patients ayant une alerte
  active (avec leur code d'alerte séquentiel ALERT-XX, ID/Nom du patient, Chambre & Lit
  201-A, et Métrique/Niveau de risque de chute). Lorsqu'aucune alerte n'est active, cette
  section se réduit ou indique « Aucune alerte active ».
- **Tableau principal des patients admis :** Affiche en dessous l'ensemble des patients
  admis avec les colonnes clés (ID/Nom du patient, Numéro de chambre, Numéro de lit,
  Mobilité, Métrique/Niveau de risque de chute, et Statut).
- Cliquer sur la ligne d'un patient (dans le tableau des alertes actives ou dans la liste
  principale) bascule directement le contenu du panneau vers sa vue détaillée (US 4.1 - en
  ouvrant directement l'onglet Alertes si une alerte est active) et centre sa section de lit
  sur la portion visible du plan.

#### US 7.2 : Filtrer et trier la vue tabulaire des patients

En tant que membre du **Personnel Médical**, je veux pouvoir filtrer et trier le tableau des
patients selon plusieurs critères cliniques et de localisation, afin de retrouver
rapidement une chambre, un lit ou les patients à risque lors des tournées de soins.

Critères d'acceptation :

- **Filtrage multicritère :** Propose des contrôles au-dessus du tableau principal
  permettant de filtrer par :
  - Nom / ID du patient (recherche textuelle)
  - Numéro de chambre (ex. : ROOM 201, ROOM 202)
  - Numéro de lit (ex. : 201-A, 201-B)
  - Statut de risque de chute (ex. : Tous, Risque élevé, Risque modéré, Risque faible /
    Filtre « À risque »)
- **Tri dynamique par colonne :** Permet de trier le tableau principal par ordre croissant
  ou décroissant selon l'Ordre alphabétique (Nom/ID patient), le Niveau / Métrique de risque
  de chute (risque le plus élevé en premier), le Numéro de chambre / lit, et la Durée de
  séjour.

### Épique 8 : Gestion des traitements médicamenteux des patients (Personnel Médical)

#### US 8.1 : Définir et modifier les médicaments pris par les patients

En tant que membre du **Personnel Médical**, je veux enregistrer et mettre à jour la liste
des traitements en cours d'un patient lors de son admission et depuis sa vue de profil, afin
que les risques de chute d'origine médicamenteuse (ex. : sédatifs, antihypertenseurs,
insuline) soient pris en compte dans le modèle de risque de chute et les recommandations de
l'IA.

Critères d'acceptation :

- Ajoute un champ de saisie multiple Traitements en cours au formulaire d'admission
  (US 3.1) ainsi qu'à l'onglet Données du profil (US 4.2).
- Permet d'ajouter, supprimer ou modifier les médicaments actifs (ex. :
  hydrochlorothiazide, métoprolol, fentanyl, insuline, donépézil).
- Intègre automatiquement les traitements à risque dans le calcul de la métrique de risque
  de chute (US 3.2, US 4.2) et transmet la liste des traitements actifs comme contexte au
  LLM (US 6.2, US 6.3, US 6.4).

---

## Phase 3 : Post-Hackathon / Vision future

### Épique 9 : Gouvernance multi-utilisateurs, opérations multi-étages et intervention à distance

#### US 9.1 : Gestion des utilisateurs et contrôle d'accès (RBAC)

En tant qu'**Administrateur**, je veux créer de nouveaux comptes utilisateurs et leur
attribuer des rôles spécifiques (Administrateur vs Personnel Médical), afin que la
configuration du système soit restreinte au personnel autorisé.

#### US 9.2 : Affectation du personnel médical aux chambres

En tant qu'**Administrateur**, je veux assigner les membres du Personnel Médical à des
chambres dédiées, afin que les soignants aient une responsabilité ciblée et reçoivent des
alertes filtrées pour les patients dont ils ont la charge.

#### US 9.3 : Gestion des plans multi-étages (Admin)

En tant qu'**Administrateur**, je veux créer, nommer et sélectionner plusieurs étages
d'hôpital afin de modifier visuellement l'agencement de chaque étage directement sur le
canevas, afin que la plateforme s'étende à tout le bâtiment sans champs de saisie manuels.

Critères d'acceptation :

- Ajouter, renommer ou supprimer des étages depuis les contrôles de gestion des étages.
- Sélectionner un étage spécifique et utiliser l'éditeur visuel sur canevas (US 1.2) pour
  façonner ses chambres et ses sections de lits indépendamment.

#### US 9.4 : Changement d'étage actif et alertes inter-étages (Personnel Médical)

En tant que membre du **Personnel Médical**, je veux basculer entre les différents étages de
l'hôpital à l'aide du sélecteur d'étage sur le tableau de bord principal, afin de surveiller
les chambres sur plusieurs étages et répondre aux alertes partout dans l'établissement.

Critères d'acceptation :

- Remplace le sélecteur d'étage simulé (US 2.2) par un basculement réel entre les étages
  configurés.
- Affiche un badge d'alerte sur le sélecteur d'étage si une alerte active de sortie de lit
  survient sur un étage qui n'est pas affiché à l'écran.

#### US 9.5 : Canal de communication audio en direct avec le patient (Interphone)

En tant que membre du **Personnel Médical**, je veux ouvrir un canal de communication audio
en direct depuis la vue d'alerte ou le dossier du patient et parler dans mon microphone vers
sa chambre, afin de rassurer verbalement le patient et lui demander de rester au lit en
attendant qu'un soignant arrive sur place.

Critères d'acceptation :

- Un bouton Appuyer pour parler / Ouvrir le micro est accessible dans l'onglet Alertes du
  patient (ainsi que sur la bannière d'alerte active) lorsqu'une alerte de sortie de lit se
  déclenche.
- L'activation du microphone diffuse la voix du soignant en temps réel vers le haut-parleur
  de la chambre du patient.
- Affiche un indicateur visuel clair (« Diffusion audio en direct ») tant que le canal est
  ouvert, permettant de couper le micro ou de terminer la communication en un clic dès
  l'arrivée du personnel auprès du patient.

#### US 9.6 : Résumé IA de la situation du service et briefing de relève d'équipe

En tant que membre du **Personnel Médical**, je veux pouvoir interroger un assistant LLM
global directement depuis la vue principale du plan d'étage pour obtenir un résumé instantané
de la situation actuelle du service et poser des questions opérationnelles, afin de
faciliter les relèves d'équipe et permettre aux nouveaux arrivants de prendre connaissance
rapidement des risques actifs et des alertes récentes.

Critères d'acceptation :

- Accessible via une icône IA / Briefing directement depuis la barre d'outils principale du
  plan d'étage (distincte du chat individuel par patient de l'US 6.3).
- Génère en un clic un Résumé de relève d'équipe synthétisant le taux d'occupation, les
  patients à haut risque de chute, les alertes en cours et les incidents récemment résolus
  sur l'étage.
- Permet de poser des questions conversationnelles complémentaires sur l'état global du
  service (ex. : « Quelles chambres ont déclenché une alerte au cours des 4 dernières
  heures ? » ou « Quels patients nécessitent une assistance à la mobilité ce matin ? »).

### Épique 10 : Soins à domicile et supervision à l'échelle de la ville (Professionnels de santé libéraux / HAD)

#### US 10.1 : Visualiser la carte globale des patients à domicile à l'échelle de la ville

En tant que **Professionnel de santé à domicile**, je veux accéder à un tableau de bord dédié
affichant une carte géographique de la ville avec l'ensemble des domiciles des patients
suivis, afin de superviser mes patients répartis sur un territoire depuis un écran unique.

Critères d'acceptation :

- Affiche une carte géographique interactive avec un marqueur (épingle) pour chaque
  domicile patient enregistré.
- Les marqueurs de domicile indiquent l'état en temps réel (ex. : couleur standard en suivi
  normal, clignotement rouge avec badge d'alerte lorsqu'une alerte de sortie de lit se
  déclenche).
- Les alertes en temps réel mettent à jour l'état des marqueurs et déclenchent les
  notifications visuelles/sonores sans rechargement de page.

#### US 10.2 : Accéder au plan simplifié du domicile depuis la carte de la ville

En tant que **Professionnel de santé à domicile**, je veux cliquer sur un domicile sur la
carte de la ville pour ouvrir un plan d'étage simplifié centré sur la chambre du patient,
afin d'utiliser les mêmes outils de suivi de lit, de dossier patient et de résolution
d'alerte qu'en milieu hospitalier.

Critères d'acceptation :

- Cliquer sur un marqueur de maison bascule la vue vers le plan simplifié à pièce unique de
  ce domicile (affichant la section de lit du patient, le grand badge circulaire de risque de
  chute le cas échéant, et l'état d'alerte du capteur).
- Prend en charge le même panneau latéral de détails patient à 80 % (US 4.1), le traitement
  des alertes (US 5.3) et l'interphone audio en direct (US 9.5) pour parler au patient à
  distance avant l'arrivée d'un intervenant.
- Inclut un bouton de navigation clair « Retour à la carte de la ville » pour revenir à la
  vue géographique globale.
