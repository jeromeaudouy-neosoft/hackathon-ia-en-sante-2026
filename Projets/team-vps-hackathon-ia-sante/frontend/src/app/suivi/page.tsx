"use client";

import Image from "next/image";
import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import "./capteur.css";
import pictoChute from "./capteur/chute.png";
import pictoChuteAlerte from "./capteur/chute-alerte.png";
import { request } from "@/lib/api";
import {
  ANTECEDENTS,
  LIEUX_DE_VIE,
  MOBILITES,
  MOTIFS,
  NIVEAUX_ACTIVITE,
  PRESENCES_AIDANT,
  SIGNAUX,
  TRAITEMENTS,
} from "@/lib/choix";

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
}

const ACTIONS = [
  { id: "accompagnement", title: "Accompagnement aux déplacements", detail: "Proposer une présence lors des trajets à risque." },
  { id: "environnement", title: "Sécuriser l’environnement", detail: "Vérifier l’éclairage, les obstacles et l’accès aux objets utiles." },
  { id: "chaussage", title: "Vérifier le chaussage", detail: "S’assurer que les chaussures sont adaptées et bien ajustées." },
  { id: "aides-techniques", title: "Revoir les aides techniques", detail: "Vérifier la disponibilité et l’usage des aides à la mobilité." },
  { id: "transmissions", title: "Transmettre à l’équipe", detail: "Partager les points de vigilance lors des transmissions." },
  { id: "point-famille", title: "Échanger avec le proche", detail: "Faire le point sur les habitudes et les repères du patient." },
];
const ADDITIONAL_TESTS = [
  { id: "unipodal", label: "Appui unipodal", hint: "Temps tenu et/ou observation" },
  { id: "tandem", label: "Position pieds tandem", hint: "Temps tenu et/ou observation" },
  { id: "berg", label: "Berg Balance Scale (BBS)", hint: "Score / observation" },
  { id: "tinetti", label: "Tinetti / POMA", hint: "Équilibre et marche : score / observation" },
  { id: "functional-reach", label: "Functional Reach Test", hint: "Résultat / observation" },
  { id: "chair-stand", label: "Chair Stand Test (lever de chaise)", hint: "Résultat / observation" },
  { id: "mini-bestest", label: "Mini-BESTest", hint: "Score / observation" },
  { id: "dual-task", label: "Marche en double tâche (Dual Task)", hint: "Résultat / observation" },
  { id: "ppa", label: "Physiological Profile Assessment (PPA)", hint: "Résultat / observation" },
  { id: "sppb", label: "Short Physical Performance Battery (SPPB)", hint: "Score / observation" },
];

type AssessmentType = "entree" | "bilan" | "sortie";
const PATIENT_SEX_VALUES = ["femme", "homme", "autre", "non-renseigne"] as const;
type PatientSex = (typeof PATIENT_SEX_VALUES)[number];
type Assessment = {
  id: string;
  type: AssessmentType;
  date: string;
  patientReport: Record<string, string>;
  tests: {
    tug: { status?: string; seconds: number | null };
    gait: { status?: string; speed: number | null; time4m: number | null };
    additional: Record<string, { status: string; result: string }>;
  };
  notes: string;
};
type Episode = {
  admittedAt: string;
  dischargedAt: string | null;
  risk: number;
  riskSource?: "modele-ia";
  profil?: Record<string, string | number>;
  actions: string[];
  assessments: Assessment[];
};
type Patient = {
  id: string;
  name: string;
  room: string;
  age: number;
  status: "active" | "archived";
  activeSince: string;
  statusEvents: { type: string; date: string }[];
  episodes: Episode[];
  factors: string[];
};
type PatientProfile = {
  sex: PatientSex;
  pathology: string;
  comments: string;
  emergencyContactName: string;
  emergencyContactRelation: string;
  emergencyContactPhone: string;
  photoData: string | null;
};
type AppState = { facility: string; patients: Patient[] };
type Modal =
  | { kind: "assessment"; patientId: string; type: AssessmentType }
  | { kind: "details"; patientId: string }
  | { kind: "assessment-details"; patientId: string; assessmentId: string }
  | { kind: "settings" }
  | { kind: "new-patient" }
  | null;

const today = () => {
  const date = new Date();
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
};
const formatDate = (value?: string | null) =>
  value ? new Date(`${value}T12:00:00`).toLocaleDateString("fr-FR", { day: "numeric", month: "short", year: "numeric" }) : "—";
const initials = (name: string) => name.trim().split(/\s+/).slice(0, 2).map((part) => part[0] || "").join("").toUpperCase();
const currentEpisode = (patient: Patient) => patient.episodes[patient.episodes.length - 1];
const currentRisk = (patient: Patient) => Number(currentEpisode(patient)?.risk) || 0;
const riskLevel = (risk: number) => risk >= 50
  ? { className: "high", label: "Priorité élevée" }
  : risk >= 25 ? { className: "moderate", label: "À surveiller" } : { className: "low", label: "Suivi courant" };

function answerLabel(value?: string) {
  const labels: Record<string, string> = {
    oui: "Oui", non: "Non", partiellement: "En partie",
    incertain: "Ne sait pas / ne se souvient pas", "non-evalue": "Non évalué",
  };
  return value ? labels[value] || value : "Non renseigné";
}

function thresholdFlags(assessment: Assessment) {
  const flags: string[] = [];
  if ((!assessment.tests.tug.status || assessment.tests.tug.status === "realise") &&
      assessment.tests.tug.seconds !== null && assessment.tests.tug.seconds > 15) flags.push("TUG supérieur à 15 s");
  if ((!assessment.tests.gait.status || assessment.tests.gait.status === "realise") &&
      assessment.tests.gait.speed !== null && assessment.tests.gait.speed > 0 && assessment.tests.gait.speed < 0.8) flags.push("vitesse de marche inférieure à 0,8 m/s");
  if ((!assessment.tests.gait.status || assessment.tests.gait.status === "realise") &&
      assessment.tests.gait.time4m !== null && assessment.tests.gait.time4m > 5) flags.push("plus de 5 s pour parcourir 4 m");
  return flags;
}

function schedule(patient: Patient) {
  const episode = currentEpisode(patient);
  const assessments = episode.assessments || [];
  const entry = assessments.find((assessment) => assessment.type === "entree");
  if (!entry) return { label: "Évaluation d’entrée à faire", overdue: true };
  const reviews = assessments.filter((assessment) => assessment.type === "bilan").sort((a, b) => b.date.localeCompare(a.date));
  const referenceDate = reviews[0]?.date || entry.date;
  const due = new Date(`${referenceDate}T12:00:00`);
  due.setDate(due.getDate() + 14);
  const dueDate = `${due.getFullYear()}-${String(due.getMonth() + 1).padStart(2, "0")}-${String(due.getDate()).padStart(2, "0")}`;
  return { label: dueDate <= today() ? "Bilan de suivi à faire" : `Prochain bilan le ${formatDate(dueDate)}`, overdue: dueDate <= today() };
}

function ModalFrame({ title, subtitle, wide, close, children }: {
  title: string; subtitle: string; wide?: boolean; close: () => void; children: React.ReactNode;
}) {
  return <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) close(); }}>
    <section className={`modal ${wide ? "modal-wide" : ""}`} role="dialog" aria-modal="true" aria-labelledby="modal-title">
      <header className="modal-header"><div><p className="eyebrow">VEILLE · PRÉVENTION</p><h2 id="modal-title">{title}</h2><p>{subtitle}</p></div><button className="modal-close" onClick={close} aria-label="Fermer">×</button></header>
      {children}
    </section>
  </div>;
}

function Question({ name, title, required = true, onChange }: { name: string; title: string; required?: boolean; onChange?: (value: string) => void }) {
  return <fieldset className="assessment-question"><legend>{title}</legend><div className="choice-list">
    {[["oui", "Oui"], ["non", "Non"], ...(name === "understanding" ? [["partiellement", "En partie"], ["non-evalue", "Non évalué"]] : [["incertain", "Ne sait pas"], ["non-evalue", "Non évalué"]])].map(([value, label]) =>
      <label className="choice-option" key={value}><input type="radio" name={name} value={value} required={required} onChange={() => onChange?.(value)} /><span>{label}</span></label>)}
  </div></fieldset>;
}

export default function Home() {
  const [data, setData] = useState<AppState | null>(null);
  const [view, setView] = useState<"dashboard" | "plan" | "patients" | "meeting" | "archives">("dashboard");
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
  }, []);
  const [modal, setModal] = useState<Modal>(null);
  const [meetingIndex, setMeetingIndex] = useState(0);
  const [query, setQuery] = useState("");
  const [patientNameFilter, setPatientNameFilter] = useState("");
  const [patientRiskFilter, setPatientRiskFilter] = useState("all");
  const [patientRoomFilter, setPatientRoomFilter] = useState("");
  const [toast, setToast] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [fallReported, setFallReported] = useState(false);

  const refresh = useCallback(async () => {
    const result = await request<AppState>("/api/state");
    setData(result);
    setError("");
    return result;
  }, []);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const result = await request<AppState>("/api/state");
        if (!cancelled) {
          setData(result);
          setError("");
        }
      } catch (reason) {
        if (!cancelled) setError(reason instanceof Error ? reason.message : "Impossible de charger les données.");
      }
    };
    void load();
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    if (!toast) return;
    const timeout = window.setTimeout(() => setToast(""), 3000);
    return () => window.clearTimeout(timeout);
  }, [toast]);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => { if (event.key === "Escape") setModal(null); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const active = useMemo(() => (data?.patients || []).filter((patient) => patient.status === "active")
    .sort((a, b) => currentRisk(b) - currentRisk(a) || a.name.localeCompare(b.name, "fr")), [data]);
  const archived = useMemo(() => (data?.patients || []).filter((patient) => patient.status === "archived")
    .sort((a, b) => a.name.localeCompare(b.name, "fr")), [data]);
  const filteredPatients = useMemo(() => {
    const name = patientNameFilter.trim().toLocaleLowerCase("fr");
    const room = patientRoomFilter.trim().toLocaleLowerCase("fr");
    return active.filter((patient) => {
      const risk = currentRisk(patient);
      const matchesRisk = patientRiskFilter === "all" ||
        (patientRiskFilter === "high" && risk >= 50) ||
        (patientRiskFilter === "moderate" && risk >= 25 && risk < 50) ||
        (patientRiskFilter === "low" && risk < 25);
      return patient.name.toLocaleLowerCase("fr").includes(name) &&
        patient.room.toLocaleLowerCase("fr").includes(room) &&
        matchesRisk;
    });
  }, [active, patientNameFilter, patientRiskFilter, patientRoomFilter]);
  const meetingPatient = active[Math.min(meetingIndex, Math.max(active.length - 1, 0))];
  const pageTitle = { dashboard: "Vue d’ensemble", plan: "Plan de l’étage", patients: "Liste des patients", meeting: "Réunion prévention", archives: "Patients sortis" }[view];

  const perform = async (operation: () => Promise<void>, success?: string) => {
    setBusy(true);
    try {
      await operation();
      if (success) setToast(success);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Une erreur inattendue est survenue.");
    } finally {
      setBusy(false);
    }
  };

  const openNewPatient = () => { chargeLitsLibres(); setModal({ kind: "new-patient" }); };
  const openAssessment = (patientId: string, type: AssessmentType) => {
    setFallReported(false);
    setModal({ kind: "assessment", patientId, type });
  };
  const openDetails = (patientId: string) => setModal({ kind: "details", patientId });

  const createPatient = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    await perform(async () => {
      const patient = await request<Patient>("/api/patients", {
        method: "POST",
        body: JSON.stringify({
          name: String(form.get("name")).trim(),
          room: "Sans chambre", // remplacé par la chambre du lit choisi, le cas échéant
          age: Number(form.get("age")),
          factors: String(form.get("factors") || "").split(",").map((factor) => factor.trim()).filter(Boolean),
          // Profil envoyé au backend, qui calcule le risque avec le modèle IA
          profil: {
            poids: Number(form.get("poids")),
            antecedents: form.getAll("antecedents").map(String),
            mode_de_vie: `${form.get("lieu-de-vie")}; ${form.get("activite")}`,
            traitements: form.getAll("traitements").map(String),
            presence_aidant: String(form.get("presence-aidant")),
            motif: String(form.get("motif")),
            mobilite: String(form.get("mobilite")),
            situation: form.getAll("situation").map(String),
          },
        }),
      });
      const lit = String(form.get("bed") || "");
      if (lit) await request(`/api/lits/${encodeURIComponent(lit)}/affectation`, { method: "POST", body: JSON.stringify({ patientId: patient.id }) });
      await refresh();
      setModal({ kind: "assessment", patientId: patient.id, type: "entree" });
      setToast(`Risque de chute estimé par le modèle IA : ${currentRisk(patient)} %.`);
    });
  };

  const saveAssessment = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (modal?.kind !== "assessment") return;
    const form = new FormData(event.currentTarget);
    const numberOrNull = (name: string) => String(form.get(name) || "").trim() ? Number(form.get(name)) : null;
    const additional: Assessment["tests"]["additional"] = {};
    ADDITIONAL_TESTS.forEach((test) => {
      additional[test.id] = {
        status: String(form.get(`test-${test.id}-status`) || "non-realise"),
        result: String(form.get(`test-${test.id}-result`) || "").trim(),
      };
    });
    const assessment: Assessment = {
      id: crypto.randomUUID(),
      type: modal.type,
      date: String(form.get("date")),
      patientReport: {
        understanding: String(form.get("understanding")),
        hasFallen: String(form.get("has-fallen")),
        fallDate: String(form.get("fall-date") || ""),
        fallNumber: String(form.get("fall-number") || ""),
        fallConsequences: String(form.get("fall-consequences") || ""),
        fear: String(form.get("fear")),
        instabilityStanding: String(form.get("instability-standing")),
        instabilityWalking: String(form.get("instability-walking")),
      },
      tests: {
        tug: { status: String(form.get("tug-status")), seconds: numberOrNull("tug-seconds") },
        gait: { status: String(form.get("gait-status")), speed: numberOrNull("gait-speed"), time4m: numberOrNull("gait-time") },
        additional,
      },
      notes: String(form.get("notes") || "").trim(),
    };
    await perform(async () => {
      await request<Patient>(`/api/patients/${modal.patientId}/assessments`, { method: "POST", body: JSON.stringify({ assessment }) });
      await refresh();
      setModal(null);
      const flags = thresholdFlags(assessment);
      setToast(flags.length ? `Évaluation enregistrée. À revoir avec l’équipe : ${flags.join(" ; ")}.` : modal.type === "sortie" ? "Évaluation de sortie enregistrée. Le séjour est clôturé." : "Évaluation enregistrée dans le dossier du patient.");
    });
  };

  const restorePatient = (patient: Patient) => perform(async () => {
    const restored = await request<Patient>(`/api/patients/${patient.id}/restore`, { method: "POST" });
    await refresh();
    setModal({ kind: "assessment", patientId: restored.id, type: "entree" });
  }, `${patient.name} est de retour. Complétez l’évaluation d’entrée du nouvel épisode.`);

  const saveActions = (patientId: string, actions: string[]) => perform(async () => {
    await request<Patient>(`/api/patients/${patientId}/actions`, { method: "PUT", body: JSON.stringify({ actions }) });
    await refresh();
  }, "Plan d’actions enregistré.");

  const savePatientProfile = async (patientId: string, profile: PatientProfile) => {
    const updated = await request<PatientProfile>(`/api/patients/${patientId}/profile`, {
      method: "PUT",
      body: JSON.stringify(profile),
    });
    setToast("Fiche patient enregistrée.");
    return updated;
  };

  const resetDemo = () => {
    if (!window.confirm("Réinitialiser la démonstration ? Toutes les modifications seront remplacées par les données fictives de départ.")) return;
    void perform(async () => {
      await request<AppState>("/api/demo/reset", { method: "POST" });
      await refresh();
      setMeetingIndex(0);
    }, "La démonstration a été réinitialisée.");
  };

  const saveFacility = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    void perform(async () => {
      await request<AppState>("/api/facility", { method: "PATCH", body: JSON.stringify({ facility: String(form.get("facility")).trim() }) });
      await refresh();
      setModal(null);
    }, "Le nom de l’établissement a été enregistré.");
  };

  const renderAssessmentForm = (patient: Patient, type: AssessmentType) => {
    const meta = {
      entree: ["Évaluation à l’entrée", "Entrée", "À réaliser lors de l’admission ou du retour dans l’établissement."],
      bilan: ["Bilan de suivi", "Bilan 2 semaines", "Bilan périodique à réaliser toutes les deux semaines."],
      sortie: ["Évaluation de sortie", "Sortie", "Réalisez le bilan avant de clôturer le séjour."],
    }[type];
    return <ModalFrame title={meta[0]} subtitle={meta[2]} wide close={() => setModal(null)}>
      <form onSubmit={saveAssessment}>
        <div className="assessment-intro"><span className="assessment-type-pill">{meta[1]}</span><span>{patient.name} · {patient.room} · {patient.age} ans</span></div>
        <div className="form-field"><label htmlFor="assessment-date">Date de l’évaluation</label><input id="assessment-date" name="date" type="date" required defaultValue={today()} /></div>
        <div className="fall-explainer"><strong>Parlons d’abord de ce qu’est une chute</strong><p>« Une chute, c’est lorsque vous vous retrouvez involontairement au sol ou à un niveau plus bas, même si vous ne vous êtes pas blessé(e). »</p></div>
        <Question name="understanding" title="Cette explication est-elle claire pour le patient ?" />
        <Question name="has-fallen" title="Le patient indique-t-il avoir déjà fait une chute ?" onChange={(value) => setFallReported(value === "oui")} />
        <div className={`form-grid ${fallReported ? "" : "hidden"}`} id="fall-details">
          <div className="form-field"><label htmlFor="fall-date">Date ou période (si connue)</label><input id="fall-date" name="fall-date" maxLength={80} placeholder="Ex. le mois dernier" /></div>
          <div className="form-field"><label htmlFor="fall-number">Nombre de chutes (si connu)</label><input id="fall-number" name="fall-number" type="number" min="0" max="999" placeholder="Ex. 1" /></div>
          <div className="form-field full"><label htmlFor="fall-consequences">Blessure, circonstances ou précisions rapportées</label><textarea id="fall-consequences" name="fall-consequences" maxLength={400} placeholder="Éléments rapportés par le patient ou l’équipe" /></div>
        </div>
        <p className="factor-heading">RESSENTI ET MARCHE</p>
        <Question name="fear" title="Peur de tomber" />
        <Question name="instability-standing" title="Sensation d’instabilité à la verticalisation" />
        <Question name="instability-walking" title="Sensation d’instabilité à la marche" />
        <div className="form-section-heading"><p className="eyebrow">TESTS DE MARCHE ET D’ÉQUILIBRE</p><p>Renseignez uniquement les tests réalisés. Les résultats restent visibles dans le dossier, sans calcul automatique d’un score de risque.</p></div>
        <div className="primary-test">
          <label htmlFor="tug-seconds">Timed Up and Go (TUG)</label>
          <div className="test-input-line"><label htmlFor="tug-status">État</label><select id="tug-status" name="tug-status"><option value="non-realise">Non réalisé</option><option value="realise">Réalisé</option><option value="refuse">Refusé</option><option value="impossible">Impossible aujourd’hui</option></select><label htmlFor="tug-seconds">Temps</label><input id="tug-seconds" name="tug-seconds" type="number" min="0" max="600" step="0.1" placeholder="—" /><span>secondes</span></div>
          <span className="form-help">Repère indiqué dans l’extrait fourni : résultat supérieur à 15 secondes.</span>
        </div>
        <div className="primary-test">
          <label>Vitesse de marche sur 4 mètres</label>
          <div className="test-dual-input"><label htmlFor="gait-status">État <select id="gait-status" name="gait-status"><option value="non-realise">Non réalisé</option><option value="realise">Réalisé</option><option value="refuse">Refusé</option><option value="impossible">Impossible aujourd’hui</option></select></label><label htmlFor="gait-speed">Vitesse <input id="gait-speed" name="gait-speed" type="number" min="0" max="10" step="0.01" placeholder="m/s" /></label><span>ou</span><label htmlFor="gait-time">Temps sur 4 m <input id="gait-time" name="gait-time" type="number" min="0" max="600" step="0.1" placeholder="secondes" /></label></div>
          <span className="form-help">Repères indiqués : vitesse inférieure à 0,8 m/s ou plus de 5 secondes pour parcourir 4 mètres.</span>
        </div>
        <details className="additional-tests"><summary>Autres tests possibles <span>Appui unipodal, tandem, Berg, Tinetti/POMA, Functional Reach, Chair Stand, Mini-BESTest, Dual Task, PPA et SPPB</span></summary>
          <div className="optional-test-list">{ADDITIONAL_TESTS.map((test) => <div className="optional-test" key={test.id}>
            <label className="optional-test-name" htmlFor={`test-${test.id}-status`}>{test.label}</label>
            <select id={`test-${test.id}-status`} name={`test-${test.id}-status`}><option value="non-realise">Non réalisé</option><option value="realise">Réalisé</option><option value="refuse">Refusé</option><option value="impossible">Impossible aujourd’hui</option></select>
            <input name={`test-${test.id}-result`} maxLength={160} placeholder={test.hint} aria-label={`Résultat ou observation : ${test.label}`} />
          </div>)}</div>
        </details>
        <div className="form-field"><label htmlFor="assessment-notes">Observations complémentaires</label><textarea id="assessment-notes" name="notes" maxLength={800} placeholder="Observations utiles, contexte ou éléments à transmettre" /></div>
        <p className="assessment-disclaimer">Les seuils sont repris de l’extrait fourni (HAS, mars 2024). Les tests et réponses sont consignés pour l’équipe : aucun diagnostic ni score automatique n’est produit. À adapter à l’évaluation clinique et aux procédures de l’établissement.</p>
        <div className="form-actions"><button type="button" className="button button-outline" onClick={() => setModal(null)}>Annuler</button><button type="submit" className="button button-primary" disabled={busy}>{busy ? "Enregistrement…" : type === "sortie" ? "Enregistrer et confirmer la sortie" : "Enregistrer l’évaluation"}</button></div>
      </form>
    </ModalFrame>;
  };

  const renderAssessmentDetails = (patient: Patient, assessment: Assessment) => {
    const labels = { entree: "Évaluation d’entrée", bilan: "Bilan de suivi (2 semaines)", sortie: "Évaluation de sortie" };
    const extras = assessment.tests.additional || {};
    const statuses: Record<string, string> = { "non-realise": "Non réalisé", realise: "Réalisé", refuse: "Refusé", impossible: "Impossible aujourd’hui" };
    const flags = thresholdFlags(assessment);
    const testRows = [
      `Timed Up and Go (TUG) : ${statuses[assessment.tests.tug.status || ""] || "Non renseigné"}${assessment.tests.tug.seconds == null ? "" : ` — ${assessment.tests.tug.seconds} s`}`,
      `Vitesse de marche sur 4 m : ${statuses[assessment.tests.gait.status || ""] || "Non renseigné"}${assessment.tests.gait.speed == null ? "" : ` — ${assessment.tests.gait.speed} m/s`}`,
      `Temps sur 4 m : ${statuses[assessment.tests.gait.status || ""] || "Non renseigné"}${assessment.tests.gait.time4m == null ? "" : ` — ${assessment.tests.gait.time4m} s`}`,
      ...ADDITIONAL_TESTS.map((test) => `${test.label} : ${extras[test.id] ? `${statuses[extras[test.id].status] || extras[test.id].status}${extras[test.id].result ? ` — ${extras[test.id].result}` : ""}` : "Non renseigné"}`),
    ];
    const report = assessment.patientReport;
    return <ModalFrame title={labels[assessment.type]} subtitle={`${patient.name} · ${formatDate(assessment.date)}`} wide close={() => setModal({ kind: "details", patientId: patient.id })}>
      <p className="factor-heading">ÉCHANGE AVEC LE PATIENT</p>
      <div className="history-list">
        <History label="Compréhension de la définition" value={answerLabel(report.understanding)} />
        <History label="Chute déjà rapportée" value={`${answerLabel(report.hasFallen)}${report.fallDate ? ` · Date/période : ${report.fallDate}` : ""}${report.fallNumber ? ` · Nombre : ${report.fallNumber}` : ""}${report.fallConsequences ? ` · ${report.fallConsequences}` : ""}`} />
        <History label="Peur de tomber" value={answerLabel(report.fear)} />
        <History label="Instabilité à la verticalisation / à la marche" value={`Verticalisation : ${answerLabel(report.instabilityStanding)} · Marche : ${answerLabel(report.instabilityWalking)}`} />
      </div>
      <p className="factor-heading">TESTS ET RÉSULTATS</p><div className="history-list">{testRows.map((row) => <History key={row} value={row} />)}</div>
      <div className="threshold-summary">{flags.length ? <><strong>Repères à revoir avec l’équipe</strong><p>{flags.join(" · ")}</p></> : <><strong>Aucun résultat numérique au-delà des repères n’est renseigné.</strong><p>Un test non réalisé ou un résultat manquant ne permet pas d’écarter un risque de chute.</p></>}</div>
      {assessment.notes && <><p className="factor-heading">OBSERVATIONS</p><p className="assessment-notes">{assessment.notes}</p></>}
      <p className="assessment-disclaimer">Résultats consignés pour le suivi. Ils ne constituent pas un diagnostic ni un score de risque automatique.</p>
      <div className="form-actions"><button className="button button-outline" onClick={() => setModal({ kind: "details", patientId: patient.id })}>Retour à la fiche</button></div>
    </ModalFrame>;
  };

  if (!data) return <main className="screen-loading">{error ? <div className="api-error"><div><strong>API indisponible</strong><p>{error}</p></div><button onClick={() => refresh().catch((reason: Error) => setError(reason.message))}>Réessayer</button></div> : "Connexion à l’API…"}</main>;

  const PatientRow = ({ patient, isArchived = false }: { patient: Patient; isArchived?: boolean }) => {
    const risk = currentRisk(patient);
    const level = riskLevel(risk);
    if (isArchived) {
      const exit = [...patient.statusEvents].reverse().find((event) => event.type === "Sortie");
      return <article className="patient-row archive-row">
        <div className="person-cell"><button type="button" className="patient-person-button" onClick={() => openDetails(patient.id)} aria-label={`Ouvrir la fiche de ${patient.name}`}><span className="patient-avatar">{initials(patient.name)}</span><span><span className="patient-name">{patient.name}</span><span className="patient-meta">{patient.age} ans · {patient.room}</span></span></button></div>
        <div className="stay-cell"><span className="cell-label">Sortie</span>{formatDate(exit?.date)}</div>
        <div className="risk-cell"><span className="cell-label">Dernier indicateur fictif</span><span className="risk-number">{risk} %</span><span className={`risk-tag ${level.className}`}>{level.label}</span></div>
        <div className="row-actions"><button className="row-action" onClick={() => openDetails(patient.id)}>Historique</button><button className="row-action restore" onClick={() => void restorePatient(patient)} disabled={busy}>↩ Retour du patient</button></div>
      </article>;
    }
    const due = schedule(patient);
    const episode = currentEpisode(patient);
    const missingEntry = !(episode.assessments || []).some((assessment) => assessment.type === "entree");
    const surveille = patient.id === CAPTEUR_PATIENT_ID;
    const enAlerte = alertesPatients.includes(patient.id) || (surveille && capteur.startsWith("alerte"));
    return <article className={`patient-row${enAlerte ? " capteur-ligne-alerte" : ""}`}>
      <div className="person-cell"><button type="button" className="patient-person-button" onClick={() => openDetails(patient.id)} aria-label={`Ouvrir la fiche de ${patient.name}`}><span className="patient-avatar">{initials(patient.name)}</span><span><span className="patient-name">{patient.name}</span><span className="patient-meta">{patient.age} ans · Entré(e) le {formatDate(episode.admittedAt)}</span><span className={`assessment-badge ${due.overdue ? "due" : ""}`}>{due.overdue ? "● " : "◷ "}{due.label}</span></span></button></div>
      <div className="room-cell"><span className="cell-label">Chambre</span>{patient.room}</div>
      <div className="stay-cell"><span className="cell-label">Facteurs de vigilance</span>{patient.factors.slice(0, 2).join(" · ") || "À compléter"}</div>
      <div className="risk-cell"><span className="cell-label">{episode.riskSource === "modele-ia" ? "Risque estimé (IA)" : "Indicateur fictif"}</span><span className="risk-number">{risk} %</span><span className="risk-track"><span className={`risk-fill ${level.className}`} style={{ display: "block", width: `${Math.min(100, Math.max(0, risk))}%` }} /></span><span className={`risk-tag ${level.className}`}>{level.label}</span>{level.className === "high" && <button type="button" className={`capteur-icone ${enAlerte ? "alerte_ample" : surveille ? capteur : "sans-capteur"}`} onClick={() => { if (surveille) setCapteurOuvert(true); }} title={surveille ? `Capteur de lit : ${CAPTEUR_LIBELLES[capteur]}. Cliquer pour ouvrir la veille de nuit.` : "Capteur de lit : calme (état simulé pour la démonstration)"} aria-label={`Capteur de lit de ${patient.name}`}><Image src={enAlerte ? pictoChuteAlerte : pictoChute} alt="" width={20} height={20} unoptimized /></button>}</div>
      <div className="row-actions"><button className="row-action" onClick={() => openDetails(patient.id)}>Fiche</button><button className="row-action evaluate" onClick={() => openAssessment(patient.id, missingEntry ? "entree" : "bilan")}>Évaluer</button><button className="row-action archive" onClick={() => openAssessment(patient.id, "sortie")}>Sortie</button></div>
    </article>;
  };

  const detailPatient = modal && "patientId" in modal ? data.patients.find((patient) => patient.id === modal.patientId) : undefined;
  const modalAssessment = modal?.kind === "assessment-details" ? detailPatient?.episodes.flatMap((episode) => episode.assessments || []).find((assessment) => assessment.id === modal.assessmentId) : undefined;

  const patientCapteur = data.patients.find((patient) => patient.id === CAPTEUR_PATIENT_ID);

  return <div className="app-shell">
    <aside className="sidebar">
      <a className="brand" href="#" aria-label="Veille, accueil"><span className="brand-mark" aria-hidden="true">v.</span><span className="brand-name">veille<span className="brand-period">.</span><small>PRÉVENTION &amp; SOIN</small></span></a>
      <div className="facility-card"><span className="facility-icon" aria-hidden="true">⌂</span><div className="facility-copy"><span className="eyebrow">MON ÉTABLISSEMENT</span><strong>{data.facility}</strong></div><button className="icon-button facility-edit" onClick={() => setModal({ kind: "settings" })} aria-label="Modifier le nom de l’établissement" title="Modifier le nom">✎</button></div>
      <span className="eyebrow nav-heading">ESPACE DE TRAVAIL</span>
      <nav className="main-nav" aria-label="Navigation principale">
        <button className={`nav-link ${view === "dashboard" ? "active" : ""}`} onClick={() => setView("dashboard")}><span aria-hidden="true">▦</span> Vue d’ensemble</button>
        <button className={`nav-link ${view === "plan" ? "active" : ""}`} onClick={() => setView("plan")}><span aria-hidden="true">▣</span> Plan de l’étage</button>
        <button className={`nav-link ${view === "patients" ? "active" : ""}`} onClick={() => setView("patients")}><span aria-hidden="true">☷</span> Liste des patients</button>
        <button className={`nav-link ${view === "meeting" ? "active" : ""}`} onClick={() => { setMeetingIndex(0); setView("meeting"); }}><span aria-hidden="true">◷</span> Réunion prévention <span className="nav-count">{active.length}</span></button>
        <button className={`nav-link ${view === "archives" ? "active" : ""}`} onClick={() => setView("archives")}><span aria-hidden="true">▤</span> Patients sortis</button>
      </nav>
      <div className="sidebar-bottom"><div className="privacy-note"><span aria-hidden="true">⌑</span><p>Prototype de démonstration<br /><strong>Données fictives, stockées sur le serveur local.</strong></p></div><button className="reset-button" onClick={resetDemo}>Réinitialiser la démo</button><div className="profile"><span className="avatar">SC</span><span className="profile-copy"><strong>Équipe soignante</strong><small>Accès établissement</small></span><span className="profile-dots" aria-hidden="true">···</span></div></div>
    </aside>
    <main className="main-content">
      <header className="topbar"><div className="breadcrumb"><span>ESPACE SOIGNANT</span><span className="crumb-separator">/</span><strong>{pageTitle}</strong></div><div className="topbar-actions"><span className="today-label">{new Date().toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" })}</span><span className="topbar-avatar">SC</span></div></header>
      {capteurOuvert && <div className="capteur-voile" onClick={() => setCapteurOuvert(false)}><div className="capteur-fenetre" onClick={(event) => event.stopPropagation()} role="dialog" aria-label="Veille de nuit, capteur de lit"><header><div><p className="eyebrow">VEILLE DE NUIT · CAPTEUR DE LIT</p><h2>{patientCapteur ? `${patientCapteur.name} · ${patientCapteur.room}` : "Capteur de lit"}</h2></div><button type="button" className="button button-outline" onClick={() => setCapteurOuvert(false)}>Fermer</button></header><iframe src={CAPTEUR_URL} title="Veille de nuit, capteur de lit" allow="autoplay; camera" /></div></div>}
      {error && <div className="api-error"><div><strong>Erreur de communication avec l’API</strong><p>{error}</p></div><button onClick={() => refresh().catch((reason: Error) => setError(reason.message))}>Réessayer</button></div>}

      {view === "plan" && <section className="view active capteur-plan"><iframe src="/plan" title="Plan de l’étage" /></section>}

      {view === "dashboard" && <section className="view active capteur-vue-ensemble">
        <div className="page-heading"><div><p className="eyebrow">{new Date().toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" }).toUpperCase()} <span className="live-dot" /> AUJOURD’HUI</p><h1>Bonjour, l’équipe <span className="heading-sparkle">✳</span></h1><p className="page-subtitle">Gardons un œil attentif sur le bien-être de chacun.</p></div><button className="button button-primary" onClick={openNewPatient}><span className="button-plus">＋</span> Enregistrer un nouveau patient</button></div>
        <div className="notice-banner"><span className="notice-icon" aria-hidden="true">✳</span><div><strong>Un regard attentif, chaque jour.</strong><p>Les indicateurs ci-dessous sont fictifs et ne remplacent pas une évaluation clinique.</p></div></div>
        <div className="stats-grid">
          <Stat icon="♧" label="Patients présents" value={active.length} detail="dans l’établissement" />
          <Stat icon="△" label="Priorité élevée" value={active.filter((patient) => currentRisk(patient) >= 50).length} detail="indicateur fictif ≥ 50 %" className="warn" />
          <Stat icon="✓" label="Plans de prévention" value={active.filter((patient) => currentEpisode(patient).actions.length > 0).length} detail="avec au moins une action" className="plan" />
          <Stat icon="↗" label="Patients sortis" value={archived.length} detail="dossiers conservés" />
        </div>
        <div className="capteur-apercu">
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
        <section className="panel patient-panel"><div className="panel-heading"><div><p className="eyebrow">SUIVI QUOTIDIEN</p><h2>Patients actifs</h2><p className="panel-subtitle">Une vue claire pour prendre soin de chacun.</p></div><div className="list-tools"><label className="search-box"><span aria-hidden="true">⌕</span><input type="search" placeholder="Rechercher un patient…" aria-label="Rechercher un patient" value={query} onChange={(event) => setQuery(event.target.value)} /></label><button className="button button-soft" onClick={() => { setMeetingIndex(0); setView("meeting"); }}><span aria-hidden="true">◷</span> Lancer la réunion</button></div></div>
          <div className="risk-legend"><span><i className="legend-dot high" /> Priorité élevée <b>≥ 50 %</b></span><span><i className="legend-dot moderate" /> À surveiller</span><span><i className="legend-dot low" /> Suivi courant</span><span className="sorted-label">Triés par niveau de risque <span aria-hidden="true">↓</span></span></div>
          <div className="patient-list">{active.filter((patient) => `${patient.name} ${patient.room}`.toLocaleLowerCase("fr").includes(query.trim().toLocaleLowerCase("fr"))).map((patient) => <PatientRow key={patient.id} patient={patient} />)}</div>
          {!active.some((patient) => `${patient.name} ${patient.room}`.toLocaleLowerCase("fr").includes(query.trim().toLocaleLowerCase("fr"))) && <div className="empty-state"><span aria-hidden="true">⌕</span><strong>Aucun patient trouvé</strong><p>Essayez un autre nom ou ajoutez un patient.</p></div>}
        </section><p className="disclaimer">Les scores présentés sont des exemples de démonstration. Ils ne constituent ni un diagnostic ni une recommandation médicale.</p>
      </section>}

      {view === "patients" && <section className="view active">
        <div className="page-heading"><div><p className="eyebrow">ESPACE DE TRAVAIL · SUIVI QUOTIDIEN</p><h1>Liste des patients <span className="heading-sparkle">✳</span></h1><p className="page-subtitle">Retrouvez les patients présents avec les filtres par nom, indicateur et chambre.</p></div><button className="button button-primary" onClick={openNewPatient}><span className="button-plus">＋</span> Enregistrer un nouveau patient</button></div>
        <section className="panel patient-panel">
          <div className="panel-heading"><div><p className="eyebrow">PATIENTS PRÉSENTS</p><h2>Patients actifs</h2><p className="panel-subtitle">{filteredPatients.length} résultat{filteredPatients.length > 1 ? "s" : ""} sur {active.length}</p></div></div>
          <div className="patient-filters">
            <label className="patient-filter-field">Nom du patient<input type="search" placeholder="Ex. Jeanne Moreau" value={patientNameFilter} onChange={(event) => setPatientNameFilter(event.target.value)} /></label>
            <label className="patient-filter-field">Niveau de risque (indicateur fictif)<select value={patientRiskFilter} onChange={(event) => setPatientRiskFilter(event.target.value)}><option value="all">Tous les niveaux</option><option value="high">Priorité élevée · 50 % et plus</option><option value="moderate">À surveiller · 25 à 49 %</option><option value="low">Suivi courant · moins de 25 %</option></select></label>
            <label className="patient-filter-field">Numéro de chambre<input type="search" inputMode="numeric" placeholder="Ex. 12" value={patientRoomFilter} onChange={(event) => setPatientRoomFilter(event.target.value)} /></label>
          </div>
          <div className="risk-legend"><span><i className="legend-dot high" /> Priorité élevée <b>≥ 50 %</b></span><span><i className="legend-dot moderate" /> À surveiller</span><span><i className="legend-dot low" /> Suivi courant</span><span className="sorted-label">Triés par niveau de risque <span aria-hidden="true">↓</span></span></div>
          <div className="patient-list">{filteredPatients.map((patient) => <PatientRow key={patient.id} patient={patient} />)}</div>
          {!filteredPatients.length && <div className="empty-state"><span aria-hidden="true">⌕</span><strong>Aucun patient trouvé</strong><p>Modifiez ou effacez un ou plusieurs filtres pour afficher des patients.</p></div>}
        </section><p className="disclaimer">Les indicateurs sont fictifs et ne remplacent pas une évaluation clinique. Les patients sortis sont consultables dans « Patients sortis ».</p>
      </section>}

      {view === "meeting" && <section className="view active"><div className="page-heading meeting-heading"><div><p className="eyebrow">TEMPS D’ÉQUIPE · PRÉVENTION</p><h1>Réunion prévention <span className="heading-sparkle">✳</span></h1><p className="page-subtitle">Prenons un moment pour chaque patient, du plus à risque au moins à risque.</p></div><button className="button button-outline" onClick={() => setView("dashboard")}>← Retour au tableau</button></div>
        <div className="meeting-progress-card"><span className="progress-icon" aria-hidden="true">◷</span><div className="progress-copy"><strong>{meetingPatient ? `Patient ${meetingIndex + 1} sur ${active.length}` : "Aucun patient actif"}</strong><span>{meetingPatient ? `${active.length - meetingIndex - 1} patient${active.length - meetingIndex - 1 === 1 ? "" : "s"} restant${active.length - meetingIndex - 1 === 1 ? "" : "s"}` : "Ajoutez un patient pour commencer"}</span></div><div className="progress-track"><div className="progress-fill" style={{ width: `${active.length ? ((meetingIndex + 1) / active.length) * 100 : 0}%` }} /></div><button onClick={() => setMeetingIndex(0)}>Recommencer</button></div>
        <div className="meeting-layout">{meetingPatient ? <>
          <article className="meeting-patient-card"><div className="meeting-card-top"><span className="meeting-step">PATIENT {String(meetingIndex + 1).padStart(2, "0")} / {String(active.length).padStart(2, "0")}</span><span className={`risk-tag ${riskLevel(currentRisk(meetingPatient)).className}`}>● {currentRisk(meetingPatient)} % · {riskLevel(currentRisk(meetingPatient)).label}</span></div>
            <div className="meeting-person"><span className="patient-avatar meeting-avatar">{initials(meetingPatient.name)}</span><div><button type="button" className="meeting-patient-link" onClick={() => openDetails(meetingPatient.id)}>{meetingPatient.name}</button><p>{meetingPatient.room} · {meetingPatient.age} ans · Entrée le {formatDate(currentEpisode(meetingPatient).admittedAt)}</p></div></div>
            <div className="meeting-details"><div className="detail-tile"><span>ÉPISODE EN COURS</span><strong>Depuis le {formatDate(currentEpisode(meetingPatient).admittedAt)}</strong></div><div className="detail-tile"><span>PLAN D’ACTIONS ACTUEL</span><strong>{currentEpisode(meetingPatient).actions.length} action{currentEpisode(meetingPatient).actions.length > 1 ? "s" : ""} enregistrée{currentEpisode(meetingPatient).actions.length > 1 ? "s" : ""}</strong></div></div>
            <p className="factor-heading">FACTEURS DE VIGILANCE</p><div className="factor-list">{meetingPatient.factors.length ? meetingPatient.factors.map((factor) => <span className="factor-chip" key={factor}>{factor}</span>) : <span className="factor-chip">À compléter avec l’équipe</span>}</div>
            <div className="meeting-card-actions"><div><button className="button button-outline" disabled={meetingIndex === 0} onClick={() => setMeetingIndex((index) => Math.max(0, index - 1))}>← Précédent</button><button className="button button-outline" onClick={() => openDetails(meetingPatient.id)}>Fiche patient</button></div><button className="button button-soft" onClick={() => meetingIndex < active.length - 1 ? setMeetingIndex((index) => index + 1) : (setView("dashboard"), setToast("Revue terminée : tous les patients actifs ont été présentés."))}>{meetingIndex === active.length - 1 ? "Terminer la revue ✓" : "Patient suivant →"}</button></div>
          </article>
          <MeetingActions key={meetingPatient.id} patient={meetingPatient} busy={busy} onSave={saveActions} />
        </> : <div className="meeting-empty"><strong>La réunion peut commencer dès qu’un patient est présent.</strong><p>Ajoutez un patient ou restaurez un dossier depuis « Patients sortis ».</p><button className="button button-primary" onClick={openNewPatient}>＋ Ajouter un patient</button></div>}</div>
        <p className="disclaimer">Tous les patients actifs sont présentés. Choisissez des actions de prévention adaptées à la situation, quel que soit l’indicateur fictif.</p>
      </section>}

      {view === "archives" && <section className="view active"><div className="page-heading"><div><p className="eyebrow">HISTORIQUE DES SÉJOURS</p><h1>Patients sortis <span className="heading-sparkle">✳</span></h1><p className="page-subtitle">Les dossiers sont conservés. Un retour ouvre un nouvel épisode de séjour.</p></div></div>
        <div className="archive-info"><span aria-hidden="true">↗</span><p><strong>Une sortie n’efface pas le parcours.</strong> L’historique des séjours et des plans d’actions reste associé au dossier.</p></div>
        <section className="panel patient-panel"><div className="panel-heading archive-panel-heading"><div><p className="eyebrow">DOSSIERS CONSERVÉS</p><h2>Patients archivés</h2></div><span className="archive-total">{archived.length} patient{archived.length > 1 ? "s" : ""}</span></div>
          <div className="patient-list">{archived.map((patient) => <PatientRow key={patient.id} patient={patient} isArchived />)}</div>
          {!archived.length && <div className="empty-state"><span aria-hidden="true">⌂</span><strong>Aucun patient archivé</strong><p>Les patients sortis de l’établissement apparaîtront ici.</p></div>}
        </section><p className="disclaimer">Données de démonstration stockées sur le serveur local.</p>
      </section>}
    </main>
    {modal?.kind === "new-patient" && <ModalFrame title="Ajouter un patient" subtitle="Une nouvelle fiche et un premier épisode seront créés." close={() => setModal(null)}>
      <form onSubmit={createPatient}><div className="form-grid">
        <div className="form-field full"><label htmlFor="patient-name">Nom et prénom</label><input id="patient-name" name="name" required maxLength={80} placeholder="Ex. Camille Martin" /></div>
        <div className="form-field"><label htmlFor="patient-room">Chambre</label><select id="patient-room" name="bed" defaultValue=""><option value="">Sans chambre pour l’instant</option>{litsLibres.map((lit) => <option key={lit.id} value={lit.id}>{lit.nom}</option>)}</select></div>
        <div className="form-field"><label htmlFor="patient-age">Âge</label><input id="patient-age" name="age" type="number" min="18" max="120" required placeholder="Ex. 84" /></div>
        <div className="form-field full"><label htmlFor="patient-factors">Facteurs de vigilance</label><textarea id="patient-factors" name="factors" maxLength={300} placeholder="Séparez les facteurs par une virgule" /></div>
      </div>
      <div className="form-section-heading"><p className="eyebrow">PROFIL POUR LE MODÈLE IA</p><p>Ces informations servent à estimer le risque de chute. Modèle de démonstration entraîné sur des données fictives, sans valeur clinique.</p></div>
      <div className="form-grid">
        <div className="form-field"><label htmlFor="patient-poids">Poids (kg)</label><input id="patient-poids" name="poids" type="number" min="1" max="300" step="0.1" required placeholder="Ex. 62" /></div>
        <div className="form-field"><label htmlFor="patient-mobilite">Mobilité actuelle</label><select id="patient-mobilite" name="mobilite" required defaultValue=""><option value="" disabled>Choisir…</option>{MOBILITES.map((value) => <option key={value} value={value}>{value}</option>)}</select></div>
        <div className="form-field"><label htmlFor="patient-lieu">Lieu de vie</label><select id="patient-lieu" name="lieu-de-vie" required defaultValue=""><option value="" disabled>Choisir…</option>{LIEUX_DE_VIE.map((value) => <option key={value} value={value}>{value}</option>)}</select></div>
        <div className="form-field"><label htmlFor="patient-activite">Activité / dépendance</label><select id="patient-activite" name="activite" required defaultValue=""><option value="" disabled>Choisir…</option>{NIVEAUX_ACTIVITE.map((value) => <option key={value} value={value}>{value}</option>)}</select></div>
        <div className="form-field full"><label htmlFor="patient-aidant">Présence d’un aidant</label><select id="patient-aidant" name="presence-aidant" required defaultValue=""><option value="" disabled>Choisir…</option>{PRESENCES_AIDANT.map((value) => <option key={value} value={value}>{value}</option>)}</select></div>
        <div className="form-field full"><label htmlFor="patient-motif">Motif d’hospitalisation</label><select id="patient-motif" name="motif" required defaultValue=""><option value="" disabled>Choisir…</option>{MOTIFS.map(({ famille, choix }) => <optgroup label={famille} key={famille}>{choix.map((value) => <option key={value} value={value}>{value}</option>)}</optgroup>)}</select></div>
        <ChoixMultiples titre="Antécédents médicaux" aide="Cochez tous ceux qui s’appliquent. Aucun coché = aucun antécédent notable." name="antecedents" groupes={ANTECEDENTS} />
        <ChoixMultiples titre="Traitements en cours" aide="Cochez tous les traitements. Aucun coché = aucun traitement." name="traitements" groupes={TRAITEMENTS} />
        <ChoixMultiples titre="Situation observée" aide="Cochez les signaux observés. Aucun coché = patient au repos, calme." name="situation" groupes={SIGNAUX} />
      </div><div className="form-actions"><button type="button" className="button button-outline" onClick={() => setModal(null)}>Annuler</button><button className="button button-primary" disabled={busy}>Ajouter au suivi</button></div></form>
    </ModalFrame>}
    {modal?.kind === "settings" && <ModalFrame title="Mon établissement" subtitle="Personnalisez le nom affiché dans l’espace de travail." close={() => setModal(null)}>
      <form onSubmit={saveFacility}><div className="form-field"><label htmlFor="facility-input">Nom de l’EHPAD / établissement</label><input id="facility-input" name="facility" maxLength={120} required defaultValue={data.facility} /><span className="form-help">Enregistré dans PostgreSQL sur ce serveur de démonstration.</span></div><div className="form-actions"><button type="button" className="button button-outline" onClick={() => setModal(null)}>Annuler</button><button className="button button-primary" disabled={busy}>Enregistrer</button></div></form>
    </ModalFrame>}
    {modal?.kind === "assessment" && detailPatient && renderAssessmentForm(detailPatient, modal.type)}
    {modal?.kind === "details" && detailPatient && <PatientDetails key={detailPatient.id} patient={detailPatient} setModal={setModal} onClose={() => setModal(null)} onAssess={(type) => openAssessment(detailPatient.id, type)} onSaveProfile={savePatientProfile} />}
    {modal?.kind === "assessment-details" && detailPatient && modalAssessment && renderAssessmentDetails(detailPatient, modalAssessment)}
    <div className={`toast ${toast ? "visible" : ""}`} role="status" aria-live="polite">{toast}</div>
  </div>;
}

function Stat({ icon, label, value, detail, className = "" }: { icon: string; label: string; value: number; detail: string; className?: string }) {
  return <article className="stat-card"><span className={`stat-icon ${className}`} aria-hidden="true">{icon}</span><div><p className="stat-label">{label}</p><div className="stat-value">{value}</div><div className="stat-detail">{detail}</div></div></article>;
}

function ChoixMultiples({ titre, aide, name, groupes }: { titre: string; aide: string; name: string; groupes: { famille: string; choix: string[] }[] }) {
  return <div className="form-field full"><label>{titre}</label><span className="form-help">{aide}</span>
    {groupes.map(({ famille, choix }) => <fieldset className="assessment-question" key={famille}><legend>{famille}</legend><div className="choice-list">
      {choix.map((value) => <label className="choice-option" key={value}><input type="checkbox" name={name} value={value} /><span>{value}</span></label>)}
    </div></fieldset>)}
  </div>;
}

function History({ label, value }: { label?: string; value: string }) {
  return <div className="history-item">{label && <strong>{label}</strong>}<p>{value}</p></div>;
}

function MeetingActions({ patient, busy, onSave }: { patient: Patient; busy: boolean; onSave: (id: string, actions: string[]) => void }) {
  const [selected, setSelected] = useState<string[]>(currentEpisode(patient).actions);
  return <aside className="action-card"><h3>Actions de prévention</h3><p>Choisissez une ou plusieurs pistes à discuter et à enregistrer pour cet épisode.</p><div className="action-options">{ACTIONS.map((action) => <label className={`action-option ${selected.includes(action.id) ? "selected" : ""}`} key={action.id}>
    <input type="checkbox" name="meeting-action" value={action.id} checked={selected.includes(action.id)} onChange={(event) => setSelected((items) => event.target.checked ? [...items, action.id] : items.filter((id) => id !== action.id))} /><span><strong>{action.title}</strong><small>{action.detail}</small></span>
  </label>)}</div><button className="button button-primary save-plan" onClick={() => onSave(patient.id, selected)} disabled={busy}>{busy ? "Enregistrement…" : "Enregistrer le plan d’actions"}</button><div className="saved-label">{currentEpisode(patient).actions.length ? "✓ Un plan est déjà enregistré pour cet épisode" : "Aucun plan enregistré pour le moment"}</div></aside>;
}

function PatientDetails({ patient, setModal, onClose, onAssess, onSaveProfile }: {
  patient: Patient;
  setModal: (modal: Modal) => void;
  onClose: () => void;
  onAssess: (type: AssessmentType) => void;
  onSaveProfile: (patientId: string, profile: PatientProfile) => Promise<PatientProfile>;
}) {
  const [profile, setProfile] = useState<PatientProfile | null>(null);
  const [profileLoading, setProfileLoading] = useState(true);
  const [profileError, setProfileError] = useState("");
  const [profileSaving, setProfileSaving] = useState(false);
  const [profileSaved, setProfileSaved] = useState(false);
  const active = patient.status === "active";
  const episode = currentEpisode(patient);
  const due = active ? schedule(patient) : null;
  const entryMissing = !(episode.assessments || []).some((assessment) => assessment.type === "entree");
  const events = [...patient.statusEvents].reverse();
  const assessmentRows = patient.episodes.flatMap((item, episodeIndex) => (item.assessments || []).map((assessment) => ({ assessment, episodeNumber: episodeIndex + 1 }))).sort((a, b) => b.assessment.date.localeCompare(a.assessment.date));

  useEffect(() => {
    let cancelled = false;
    request<PatientProfile>(`/api/patients/${patient.id}/profile`)
      .then((result) => { if (!cancelled) setProfile(result); })
      .catch((reason: unknown) => { if (!cancelled) setProfileError(reason instanceof Error ? reason.message : "Impossible de charger la fiche patient."); })
      .finally(() => { if (!cancelled) setProfileLoading(false); });
    return () => { cancelled = true; };
  }, [patient.id]);

  const saveProfile = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!profile) return;
    setProfileSaving(true);
    setProfileError("");
    setProfileSaved(false);
    try {
      setProfile(await onSaveProfile(patient.id, profile));
      setProfileSaved(true);
    } catch (reason) {
      setProfileError(reason instanceof Error ? reason.message : "Impossible d’enregistrer la fiche patient.");
    } finally {
      setProfileSaving(false);
    }
  };

  const selectPhoto = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const input = event.currentTarget;
    const file = input.files?.[0];
    if (!file || !profile) return;
    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
      setProfileError("Choisis une image au format JPEG, PNG ou WebP.");
      input.value = "";
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setProfileError("La photo ne doit pas dépasser 5 Mo.");
      input.value = "";
      return;
    }
    try {
      const photoData = await new Promise<string>((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => typeof reader.result === "string" ? resolve(reader.result) : reject(new Error("Impossible de lire la photo."));
        reader.onerror = () => reject(new Error("Impossible de lire la photo."));
        reader.readAsDataURL(file);
      });
      setProfile((current) => current ? { ...current, photoData } : current);
      setProfileSaved(false);
      setProfileError("");
    } catch (reason) {
      setProfileError(reason instanceof Error ? reason.message : "Impossible de lire la photo.");
    }
    input.value = "";
  };

  return <ModalFrame title={patient.name} subtitle={`${patient.age} ans · ${active ? "Patient actif" : "Patient sorti"}`} wide close={onClose}>
    {profileLoading ? <p className="form-help">Chargement de la fiche patient…</p> : profile ? <form onSubmit={saveProfile}>
      <div className="patient-profile-photo">
        {profile.photoData ? <Image className="patient-profile-image" src={profile.photoData} alt={`Photo de ${patient.name}`} width={82} height={82} unoptimized /> : <span className="patient-profile-image patient-profile-placeholder">{initials(patient.name)}</span>}
        <div><strong>Photo du patient</strong><p>JPEG, PNG ou WebP · 5 Mo maximum</p><label className="button button-outline photo-upload-button">Choisir une photo<input type="file" accept="image/jpeg,image/png,image/webp" onChange={selectPhoto} disabled={profileSaving} /></label>{profile.photoData && <button type="button" className="row-action photo-remove-button" onClick={() => { setProfile({ ...profile, photoData: null }); setProfileSaved(false); }} disabled={profileSaving}>Supprimer la photo</button>}</div>
      </div>
      <div className="form-grid patient-profile-fields">
        <div className="form-field"><label htmlFor="profile-age">Âge</label><input id="profile-age" value={`${patient.age} ans`} disabled /></div>
        <div className="form-field"><label htmlFor="profile-room">Numéro de chambre</label><input id="profile-room" value={patient.room} disabled /></div>
        <div className="form-field"><label htmlFor="profile-sex">Sexe</label><select id="profile-sex" value={profile.sex} onChange={(event) => { const sex = PATIENT_SEX_VALUES.find((value) => value === event.target.value); if (sex) { setProfile({ ...profile, sex }); setProfileSaved(false); } }}><option value="non-renseigne">Préfère ne pas préciser</option><option value="femme">Femme</option><option value="homme">Homme</option><option value="autre">Autre</option></select></div>
        <div className="form-field"><label>Risque de chute · indicateur fictif</label><div className="profile-risk"><strong>{currentRisk(patient)} %</strong><span className={`risk-tag ${riskLevel(currentRisk(patient)).className}`}>{riskLevel(currentRisk(patient)).label}</span></div></div>
        <div className="form-field full"><label htmlFor="profile-pathology">Pathologie(s)</label><textarea id="profile-pathology" maxLength={1000} value={profile.pathology} onChange={(event) => { setProfile({ ...profile, pathology: event.target.value }); setProfileSaved(false); }} placeholder="Non renseigné" /></div>
        <div className="form-field full"><label htmlFor="profile-comments">Commentaires</label><textarea id="profile-comments" maxLength={3000} value={profile.comments} onChange={(event) => { setProfile({ ...profile, comments: event.target.value }); setProfileSaved(false); }} placeholder="Ajouter un commentaire à la fiche" /></div>
      </div>
      <p className="factor-heading">CONTACT D’URGENCE</p>
      <div className="form-grid">
        <div className="form-field"><label htmlFor="profile-contact-name">Nom</label><input id="profile-contact-name" maxLength={120} value={profile.emergencyContactName} onChange={(event) => { setProfile({ ...profile, emergencyContactName: event.target.value }); setProfileSaved(false); }} placeholder="Non renseigné" /></div>
        <div className="form-field"><label htmlFor="profile-contact-relation">Lien avec le patient</label><input id="profile-contact-relation" maxLength={80} value={profile.emergencyContactRelation} onChange={(event) => { setProfile({ ...profile, emergencyContactRelation: event.target.value }); setProfileSaved(false); }} placeholder="Ex. fille, conjoint…" /></div>
        <div className="form-field full"><label htmlFor="profile-contact-phone">Téléphone</label><input id="profile-contact-phone" type="tel" maxLength={40} value={profile.emergencyContactPhone} onChange={(event) => { setProfile({ ...profile, emergencyContactPhone: event.target.value }); setProfileSaved(false); }} placeholder="Non renseigné" /></div>
      </div>
      {profileError && <p className="profile-form-error" role="alert">{profileError}</p>}
      {profileSaved && <p className="profile-form-saved" role="status">Fiche patient enregistrée.</p>}
      <div className="form-actions"><button className="button button-primary" disabled={profileSaving}>{profileSaving ? "Enregistrement…" : "Enregistrer la fiche"}</button></div>
    </form> : <div className="profile-form-error" role="alert">{profileError || "Impossible de charger la fiche patient."}</div>}
    {profileLoading || !profile ? null : <>
      {active && <><div className={`detail-schedule ${due?.overdue ? "due" : ""}`}><strong>{due?.overdue ? "Évaluation à réaliser" : "Suivi programmé"}</strong><span>{due?.label}</span></div><div className="form-actions detail-assessment-actions"><button className="button button-primary" onClick={() => onAssess(entryMissing ? "entree" : "bilan")}>{entryMissing ? "Faire l’évaluation d’entrée" : "Faire le bilan"}</button><button className="button button-outline" onClick={() => onAssess("sortie")}>Évaluation de sortie</button></div></>}
    <p className="factor-heading">PARCOURS DU PATIENT</p><div className="history-list">{events.map((event, index) => <History key={`${event.type}-${event.date}-${index}`} label={`${event.type} · ${formatDate(event.date)}`} value={event.type === "Sortie" ? "Séjour clôturé. Les actions et évaluations de l’épisode sont conservées." : event.type === "Retour" ? "Retour dans l’établissement, nouvel épisode créé." : "Nouvel épisode de séjour enregistré."} />)}</div>
    <p className="factor-heading">HISTORIQUE DES ÉVALUATIONS</p><div className="history-list">{assessmentRows.length ? assessmentRows.map(({ assessment, episodeNumber }) => {
      const typeLabels = { entree: "Évaluation d’entrée", bilan: "Bilan de suivi (2 semaines)", sortie: "Évaluation de sortie" };
      const flags = thresholdFlags(assessment);
      return <div className="history-item" key={assessment.id}><strong>{typeLabels[assessment.type]} · {formatDate(assessment.date)} · séjour {episodeNumber}</strong><p>Chute déjà rapportée : {answerLabel(assessment.patientReport.hasFallen)}{flags.length ? ` · Repères à revoir : ${flags.join(" ; ")}` : ""}{assessment.notes ? ` · ${assessment.notes}` : ""}</p><button className="row-action" onClick={() => setModal({ kind: "assessment-details", patientId: patient.id, assessmentId: assessment.id })}>Consulter le détail</button></div>;
    }) : <p className="form-help">Aucune évaluation enregistrée pour le moment.</p>}</div>
    <p className="factor-heading">HISTORIQUE DES SÉJOURS ET DES ACTIONS</p><div className="history-list">{[...patient.episodes].reverse().map((item, index) => <History key={`${item.admittedAt}-${index}`} label={`Séjour ${patient.episodes.length - index} · ${formatDate(item.admittedAt)}${item.dischargedAt ? ` — ${formatDate(item.dischargedAt)}` : " — en cours"}`} value={`${item.riskSource === "modele-ia" ? "Risque estimé par le modèle IA (démonstration)" : "Indicateur fictif de démonstration"} : ${item.risk} %${item.actions.length ? ` · Actions : ${item.actions.map((id) => ACTIONS.find((action) => action.id === id)?.title).filter(Boolean).join(" · ")}` : " · Aucune action enregistrée."}`} />)}</div>
    <div className="form-actions" style={{ marginTop: 16 }}><button className="button button-outline" onClick={onClose}>Fermer</button></div>
    </>}
  </ModalFrame>;
}
