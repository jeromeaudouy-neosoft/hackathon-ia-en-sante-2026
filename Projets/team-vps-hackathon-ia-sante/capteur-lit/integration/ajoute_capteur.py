# -*- coding: utf-8 -*-
"""Ajoute le capteur de lit à la liste des patients de l'équipe (`frontend/src/app/suivi/page.tsx`, ou
`frontend/src/app/page.tsx` avant le déménagement du 4 déc. 2026), sans rien retirer.

Ce que la retouche ajoute :
  - une icône « chute » à droite de la priorité, sur les lignes des patients en priorité élevée ;
  - le capteur est relié à un patient (pour la démonstration : Jeanne Moreau, identifiant `p-001`) ; son icône
    suit l'état du capteur, et s'ouvre au clic sur l'écran de veille de nuit ;
  - en alerte : la ligne du patient et son icône qui clignotent (le bandeau est commun à toutes les pages) ;
  - une page « Plan de l'étage » dans le menu, qui affiche le plan de l'équipe (page /plan) ;
  - une vraie vue d'ensemble : mini-plan en direct, camembert de répartition, réunion prévention sur un patient choisi ;
  - à l'enregistrement d'un patient, la chambre se choisit parmi les lits libres, ou reste vide.

Le fichier de l'équipe change souvent : cette retouche est donc un script, rejouable après chaque mise à jour de
`main`. Il s'arrête sans rien écrire si un repère a disparu, et ne fait rien si la retouche est déjà en place.
Les fins de ligne Windows (CRLF) de `page.tsx` sont conservées, comme le demande `CONTEXTE.md`.

Usage : python ajoute_capteur.py <dossier du dépôt>
"""
import io
import os
import sys

depot = sys.argv[1] if len(sys.argv) > 1 else '.'
chemin = os.path.join(depot, 'frontend', 'src', 'app', 'suivi', 'page.tsx')
if not os.path.isfile(chemin):
    chemin = os.path.join(depot, 'frontend', 'src', 'app', 'page.tsx')
source = io.open(chemin, encoding='utf-8', newline='').read()
if 'CAPTEUR_URL' in source:
    print('Retouche déjà en place : rien à faire.')
    sys.exit(0)
CRLF = '\r\n' in source

RETOUCHES = [
    # 1. styles et pictogrammes
    ('import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";',
     '''import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import "./capteur.css";
import pictoChute from "./capteur/chute.png";
import pictoChuteAlerte from "./capteur/chute-alerte.png";'''),

    # 2. réglages du capteur
    ('} from "@/lib/choix";',
     '''} from "@/lib/choix";

// Capteur de lit par Wi-Fi (veille de nuit) : le service `capteur_lit` tourne à part, voir capteur-lit/LISEZMOI.md.
// Pour la démonstration, un seul capteur est réel ; les autres icônes ont l'apparence d'un capteur actif et calme.
const CAPTEUR_URL = process.env.NEXT_PUBLIC_CAPTEUR_URL || "http://localhost:8765";
const CAPTEUR_PATIENT_ID = "p-001";
type EtatCapteur = "deconnecte" | "attente" | "calme" | "agite" | "alerte_agitation" | "alerte_ample";
const CAPTEUR_LIBELLES: Record<EtatCapteur, string> = {
  deconnecte: "capteur déconnecté", attente: "en attente de mesures", calme: "calme", agite: "agité",
  alerte_agitation: "ALERTE, agitation prolongée", alerte_ample: "ALERTE, mouvement ample",
};

// Camembert de la vue d'ensemble : répartition des patients présents par niveau de priorité.
// Couleurs vérifiées (daltonisme, contraste) ; chaque part est aussi nommée et chiffrée dans la légende.
const PRIORITES = [
  { cle: "high", nom: "Priorité élevée", couleur: "#c2493f" },
  { cle: "moderate", nom: "À surveiller", couleur: "#dba23a" },
  { cle: "low", nom: "Suivi courant", couleur: "#2e8b62" },
] as const;

function CamembertPriorites({ risques }: { risques: number[] }) {
  const total = risques.length;
  const parts = PRIORITES.map((priorite) => ({ ...priorite, nombre: risques.filter((risque) => riskLevel(risque).className === priorite.cle).length }));
  const visibles = parts.filter((part) => part.nombre > 0);
  const espace = visibles.length > 1 ? 1.4 : 0; // petit blanc entre deux parts
  const arcs = visibles.map((part, rang) => ({ ...part, taille: (part.nombre / total) * 100, depart: visibles.slice(0, rang).reduce((somme, avant) => somme + (avant.nombre / total) * 100, 0) }));
  return <div className="capteur-camembert">
    <svg viewBox="0 0 42 42" role="img" aria-label={`Répartition des ${total} patients présents : ${parts.map((part) => `${part.nombre} en ${part.nom.toLowerCase()}`).join(", ")}`}>
      <circle cx="21" cy="21" r="15.915" fill="none" stroke="#eef2ee" strokeWidth="6" />
      {arcs.map((arc) => <circle key={arc.cle} cx="21" cy="21" r="15.915" fill="none" stroke={arc.couleur} strokeWidth="6" strokeDasharray={`${Math.max(arc.taille - espace, 0.5)} ${100 - Math.max(arc.taille - espace, 0.5)}`} strokeDashoffset={25 - arc.depart - espace / 2}><title>{`${arc.nom} : ${arc.nombre} patient${arc.nombre > 1 ? "s" : ""} (${Math.round(arc.taille)} %)`}</title></circle>)}
      <text x="21" y="21.5" textAnchor="middle" className="capteur-camembert-total">{total}</text>
      <text x="21" y="26" textAnchor="middle" className="capteur-camembert-unite">{total > 1 ? "patients" : "patient"}</text>
    </svg>
    <ul>{parts.map((part) => <li key={part.cle}><i style={{ background: part.couleur }} aria-hidden="true" /><span>{part.nom}</span><b>{part.nombre}</b><em>{total ? Math.round((part.nombre / total) * 100) : 0} %</em></li>)}</ul>
  </div>;
}'''),

    # 3. état du capteur, lu en direct auprès du service
    ('  const [view, setView] = useState<"dashboard" | "patients" | "meeting" | "archives">("dashboard");',
     '''  const [view, setView] = useState<"dashboard" | "plan" | "patients" | "meeting" | "archives">("dashboard");
  const [capteur, setCapteur] = useState<EtatCapteur>("deconnecte");
  const [capteurOuvert, setCapteurOuvert] = useState(false);
  // Lits libres du plan, proposés à l'enregistrement d'un patient (on peut aussi ne choisir aucune chambre).
  const [litsLibres, setLitsLibres] = useState<{ id: string; nom: string }[]>([]);
  const chargeLitsLibres = () => {
    request<{ floor: { layout: { rooms: { number: string; beds: { id: string }[] }[] } }; patients: { bedId: string | null }[] }>("/api/service")
      .then((service) => {
        const occupes = new Set(service.patients.map((patient) => patient.bedId));
        setLitsLibres(service.floor.layout.rooms
          .flatMap((room) => room.beds.map((bed, rang) => ({ id: bed.id, nom: `Chambre ${room.number} · lit ${String.fromCharCode(65 + rang)}` })))
          .filter((lit) => !occupes.has(lit.id))
          .sort((a, b) => a.nom.localeCompare(b.nom, "fr")));
      })
      .catch(() => setLitsLibres([]));
  };
  // Patients en alerte, d'après le serveur : le bandeau commun (AlertBanner) les annonce à cette page,
  // pour que la liste, le plan et le bandeau montrent toujours les mêmes alertes.
  const [alertesPatients, setAlertesPatients] = useState<string[]>([]);
  const [reunionPatient, setReunionPatient] = useState("");   // patient choisi pour la réunion prévention, sur la vue d'ensemble
  useEffect(() => {
    const ecoute = (event: Event) => setAlertesPatients((event as CustomEvent<string[]>).detail ?? []);
    window.addEventListener("veille:alertes", ecoute);
    setAlertesPatients((window as unknown as { __veilleAlertes?: string[] }).__veilleAlertes ?? []);
    chargeLitsLibres();
    return () => window.removeEventListener("veille:alertes", ecoute);
  }, []);
  // Le plan (page /plan, affichée dans un cadre) demande à cette page d'ouvrir l'écran du capteur, ou de relire ses patients.
  useEffect(() => {
    const ecoute = (event: MessageEvent) => {
      if (event.origin !== window.location.origin) return;
      if (event.data?.type === "capteur.ouvrir") setCapteurOuvert(true);
      if (event.data?.type === "patient.ouvrir" && typeof event.data.patientId === "string") openDetails(event.data.patientId);
      if (event.data?.type === "service.modifie") { chargeLitsLibres(); refresh().catch(() => { /* l'erreur s'affichera au prochain chargement */ }); }
    };
    window.addEventListener("message", ecoute);
    return () => window.removeEventListener("message", ecoute);
    // `refresh` est déclaré plus bas dans le composant : il n'est lu qu'à la réception d'un message.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  useEffect(() => {
    let ws: WebSocket | null = null;
    let ferme = false;
    let relance: ReturnType<typeof setTimeout> | undefined;
    let silence: ReturnType<typeof setTimeout> | undefined;
    const ouvre = () => {
      ws = new WebSocket(`${CAPTEUR_URL.replace(/^http/, "ws")}/ws`);
      ws.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data);
          if (message.type !== "etat") return;
          setCapteur(message.etat);
          clearTimeout(silence);
          silence = setTimeout(() => setCapteur("deconnecte"), 3000);
        } catch { /* message illisible : ignoré */ }
      };
      ws.onclose = () => { setCapteur("deconnecte"); if (!ferme) relance = setTimeout(ouvre, 2000); };
      ws.onerror = () => { try { ws?.close(); } catch { /* déjà fermée */ } };
    };
    ouvre();
    return () => { ferme = true; clearTimeout(relance); clearTimeout(silence); try { ws?.close(); } catch { /* déjà fermée */ } };
  }, []);'''),

    # 4. ligne du patient : elle clignote quand son capteur est en alerte
    ('    return <article className="patient-row">',
     '''    const surveille = patient.id === CAPTEUR_PATIENT_ID;
    const enAlerte = alertesPatients.includes(patient.id) || (surveille && capteur.startsWith("alerte"));
    return <article className={`patient-row${enAlerte ? " capteur-ligne-alerte" : ""}`}>'''),

    # 5. icône « chute », à droite de la priorité, pour les priorités élevées
    ('<span className={`risk-tag ${level.className}`}>{level.label}</span></div>\n      <div className="row-actions"><button className="row-action" onClick={() => openDetails(patient.id)}>Fiche</button>',
     '<span className={`risk-tag ${level.className}`}>{level.label}</span>{level.className === "high" && <button type="button" className={`capteur-icone ${enAlerte ? "alerte_ample" : surveille ? capteur : "sans-capteur"}`} onClick={() => { if (surveille) setCapteurOuvert(true); }} title={surveille ? `Capteur de lit : ${CAPTEUR_LIBELLES[capteur]}. Cliquer pour ouvrir la veille de nuit.` : "Capteur de lit : calme (état simulé pour la démonstration)"} aria-label={`Capteur de lit de ${patient.name}`}><Image src={enAlerte ? pictoChuteAlerte : pictoChute} alt="" width={20} height={20} unoptimized /></button>}</div>\n      <div className="row-actions"><button className="row-action" onClick={() => openDetails(patient.id)}>Fiche</button>'),

    # 6. patient relié au capteur
    ('  return <div className="app-shell">',
     '''  const patientCapteur = data.patients.find((patient) => patient.id === CAPTEUR_PATIENT_ID);

  return <div className="app-shell">'''),

    # 8. page « Plan de l'étage » : entrée de menu, titre et vue (le plan de l'équipe, dans un cadre)
    ('<span aria-hidden="true">▦</span> Vue d’ensemble</button>',
     '<span aria-hidden="true">▦</span> Vue d’ensemble</button>\n        <button className={`nav-link ${view === "plan" ? "active" : ""}`} onClick={() => setView("plan")}><span aria-hidden="true">▣</span> Plan de l’étage</button>'),
    ('const pageTitle = { dashboard: "Vue d’ensemble", patients:', 'const pageTitle = { dashboard: "Vue d’ensemble", plan: "Plan de l’étage", patients:'),
    ('      {view === "dashboard" && <section className="view active">',
     '''      {view === "plan" && <section className="view active capteur-plan"><iframe src="/plan" title="Plan de l’étage" /></section>}

      {view === "dashboard" && <section className="view active capteur-vue-ensemble">'''),

    # 9. vue d'ensemble : mini-plan en direct, camembert de répartition, réunion prévention sur un patient choisi
    #    (la liste complète reste sur sa page : elle est masquée ici par capteur.css)
    ('        <section className="panel patient-panel"><div className="panel-heading"><div><p className="eyebrow">SUIVI QUOTIDIEN</p>',
     '''        <div className="capteur-apercu">
          <section className="panel capteur-carte"><div className="panel-heading"><div><p className="eyebrow">EN DIRECT <span className="live-dot" /></p><h2>Plan de l’étage</h2><p className="panel-subtitle">Lits occupés, lits libres et alertes en cours.</p></div><button className="button button-soft" onClick={() => setView("plan")}>Ouvrir le plan</button></div>
            <div className="capteur-mini"><iframe src="/plan" title="Plan de l’étage en miniature" tabIndex={-1} /><button type="button" className="capteur-mini-voile" onClick={() => setView("plan")} aria-label="Ouvrir le plan de l’étage" /></div>
          </section>
          <div className="capteur-colonne">
            <section className="panel capteur-carte"><div className="panel-heading"><div><p className="eyebrow">SYNTHÈSE</p><h2>Répartition des patients</h2><p className="panel-subtitle">Patients présents, par niveau de priorité.</p></div><button className="button button-soft" onClick={() => setView("patients")}>Toute la liste</button></div>
              <CamembertPriorites risques={active.map((patient) => currentRisk(patient))} />
              <div className="capteur-chiffres"><div><b>{litsLibres.length}</b><span>lits libres</span></div><div><b>{active.filter((patient) => currentEpisode(patient).actions.length > 0).length}</b><span>plans de prévention</span></div><div><b>{archived.length}</b><span>patients sortis</span></div></div>
            </section>
            <section className="panel capteur-carte"><div className="panel-heading"><div><p className="eyebrow">RÉUNION PRÉVENTION</p><h2>Faire le point sur un patient</h2><p className="panel-subtitle">Choisissez le patient à présenter à l’équipe.</p></div></div>
              <div className="capteur-reunion"><select aria-label="Patient de la réunion prévention" value={reunionPatient} onChange={(event) => setReunionPatient(event.target.value)}><option value="">Choisir un patient…</option>{active.map((patient) => <option key={patient.id} value={patient.id}>{patient.name} · {patient.room} · {currentRisk(patient)} %</option>)}</select><button className="button button-primary" disabled={!reunionPatient} onClick={() => { setMeetingIndex(Math.max(0, active.findIndex((patient) => patient.id === reunionPatient))); setView("meeting"); }}><span aria-hidden="true">◷</span> Démarrer la réunion</button></div>
            </section>
          </div>
        </div>
        <section className="panel patient-panel"><div className="panel-heading"><div><p className="eyebrow">SUIVI QUOTIDIEN</p>'''),

    # 10. enregistrement d'un patient : la chambre se choisit dans la liste des lits libres, ou pas du tout
    ('const openNewPatient = () => setModal({ kind: "new-patient" })', 'const openNewPatient = () => { chargeLitsLibres(); setModal({ kind: "new-patient" }); }'),
    ('<label htmlFor="patient-room">Chambre</label><input id="patient-room" name="room" required maxLength={40} placeholder="Ex. Chambre 09" />',
     '<label htmlFor="patient-room">Chambre</label><select id="patient-room" name="bed" defaultValue=""><option value="">Sans chambre pour l’instant</option>{litsLibres.map((lit) => <option key={lit.id} value={lit.id}>{lit.nom}</option>)}</select>'),
    ('          room: String(form.get("room")).trim(),', '          room: "Sans chambre", // remplacé par la chambre du lit choisi, le cas échéant'),
    ("""      await refresh();
      setModal({ kind: "assessment", patientId: patient.id, type: "entree" });""",
     """      const lit = String(form.get("bed") || "");
      if (lit) await request(`/api/lits/${encodeURIComponent(lit)}/affectation`, { method: "POST", body: JSON.stringify({ patientId: patient.id }) });
      await refresh();
      setModal({ kind: "assessment", patientId: patient.id, type: "entree" });"""),

    # 7. fenêtre du capteur (le bandeau d'alerte est commun à toutes les pages : components/capteur/AlertBanner.tsx)
    ('      {error && <div className="api-error"><div><strong>Erreur de communication avec l’API</strong>',
     '''      {capteurOuvert && <div className="capteur-voile" onClick={() => setCapteurOuvert(false)}><div className="capteur-fenetre" onClick={(event) => event.stopPropagation()} role="dialog" aria-label="Veille de nuit, capteur de lit"><header><div><p className="eyebrow">VEILLE DE NUIT · CAPTEUR DE LIT</p><h2>{patientCapteur ? `${patientCapteur.name} · ${patientCapteur.room}` : "Capteur de lit"}</h2></div><button type="button" className="button button-outline" onClick={() => setCapteurOuvert(false)}>Fermer</button></header><iframe src={CAPTEUR_URL} title="Veille de nuit, capteur de lit" allow="autoplay; camera" /></div></div>}
      {error && <div className="api-error"><div><strong>Erreur de communication avec l’API</strong>'''),
]

resultat = source.replace('<span className="button-plus">＋</span> Ajouter un patient</button>', '<span className="button-plus">＋</span> Enregistrer un nouveau patient</button>')
for repere, remplacement in RETOUCHES:
    if CRLF:
        repere, remplacement = repere.replace('\n', '\r\n'), remplacement.replace('\n', '\r\n')
    if resultat.count(repere) != 1:
        print('ARRÊT, rien n\'est écrit : repère introuvable ou en double (%d fois) :\n  %s' % (resultat.count(repere), repere[:110]))
        sys.exit(1)
    resultat = resultat.replace(repere, remplacement, 1)

io.open(chemin, 'w', encoding='utf-8', newline='').write(resultat)
print('Retouche appliquée : %d ajouts dans %s (fins de ligne %s conservées).' % (len(RETOUCHES), chemin, 'CRLF' if CRLF else 'LF'))
