'use client';
// Vue simplifiée du capteur de lit pour une application Next.js (App Router).
//
// Toute la logique (indice, seuil, épisodes, alerte, paliers de voix, voix GPT-Live) est dans le service Python
// `capteur_lit`. Ce composant ne fait qu'afficher ce que le service envoie et lui transmettre les réglages.
//
// Utilisation :
//   import CapteurLit from '@/components/CapteurLit';
//   <CapteurLit url="http://localhost:8765" />            // adresse du service Python (ou NEXT_PUBLIC_CAPTEUR_URL)
//
// Aucune dépendance en dehors de React. Les onglets Plan et Caméra de l'interface de référence (servie par le
// service lui-même, à la racine) ne sont pas repris ici : pour les montrer tels quels, un <iframe src={url} /> suffit.
import { useCallback, useEffect, useRef, useState } from 'react';

type Carte = { id: number; indice: number | null; plancher: number | null; lien: number | null; vif: boolean };
type Etat = {
  etat: 'deconnecte' | 'attente' | 'calme' | 'agite' | 'alerte_agitation' | 'alerte_ample';
  t: number; indice: number | null; seuil: number; decide: number | null; auto: boolean;
  cartes: Carte[]; episode: { debut: number; ample: boolean; alerte: number | null; voix: number } | null;
  calibrage_en_cours: number | null; voix_active: boolean;
};
type Reglages = { mode: string; risque: number; auto: boolean; seuil: number; voix_active: boolean; voix: string; voix_possibles: string[]; textes: Record<string, string> };
type Point = { t: number; idx: number | null; seuil: number; ep: boolean; al: boolean };

const LIBELLES: Record<Etat['etat'], [string, string]> = {
  deconnecte: ['CAPTEUR DÉCONNECTÉ', '#262a33'], attente: ['…', '#262a33'], calme: ['CALME', '#2e9e58'], agite: ['AGITÉ', '#c77a1a'],
  alerte_agitation: ['ALERTE : AGITATION', '#a31515'], alerte_ample: ['ALERTE : MOUVEMENT AMPLE', '#a31515'],
};
const GAIN: Record<number, number> = { 1: 0.35, 2: 0.9, 3: 1 };      // le chuchotement est aussi joué moins fort
const fmt = (v: number | null | undefined, d = 1) => (v == null ? '—' : v.toFixed(d).replace('.', ','));

export default function CapteurLit({ url = process.env.NEXT_PUBLIC_CAPTEUR_URL || 'http://localhost:8765' }: { url?: string }) {
  const base = url.replace(/\/$/, '');
  const [etat, setEtat] = useState<Etat | null>(null);
  const [reglages, setReglages] = useState<Reglages | null>(null);
  const [onglet, setOnglet] = useState<'detection' | 'voix'>('detection');
  const [voixJournal, setVoixJournal] = useState<string[]>([]);
  const [sonBloque, setSonBloque] = useState(false);
  const histo = useRef<Point[]>([]);
  const toile = useRef<HTMLCanvasElement>(null);
  const son = useRef<{ ctx: AudioContext | null; prochain: number; sources: AudioBufferSourceNode[]; flux: { flux: string; palier: number; texte: string; recus: number } | null }>({ ctx: null, prochain: 0, sources: [], flux: null });

  const api = useCallback((chemin: string, corps?: unknown) =>
    fetch(`${base}/${chemin}`, corps === undefined ? { cache: 'no-store' } : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corps) }), [base]);
  const regle = (changement: Partial<Reglages> & { textes?: Record<string, string> }) => api('api/reglages', changement);

  // Si OpenAI ne répond pas, l'ordinateur parle avec sa propre voix : le patient entend toujours quelque chose.
  const voixPC = (palier: number, texte: string) => {
    try { speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(texte); u.lang = 'fr-FR';
      Object.assign(u, ({ 1: { volume: 0.18, rate: 0.8, pitch: 0.7 }, 2: { volume: 0.7, rate: 0.9, pitch: 1 }, 3: { volume: 1, rate: 0.95, pitch: 1 } } as Record<number, object>)[palier]);
      speechSynthesis.speak(u); } catch { /* pas de voix sur ce navigateur */ }
  };
  // Le service envoie la voix GPT-Live morceau par morceau (PCM 16 bits, 24 kHz) : on les joue bout à bout.
  const audio = () => { const s = son.current; if (!s.ctx) s.ctx = new AudioContext({ sampleRate: 24000 }); if (s.ctx.state === 'suspended') s.ctx.resume().catch(() => {});
    setTimeout(() => setSonBloque(s.ctx?.state !== 'running'), 300); return s.ctx; };
  const tais = () => { const s = son.current; for (const x of s.sources) { try { x.stop(); } catch { /* déjà finie */ } } s.sources = []; s.prochain = 0; };
  const morceau = (pcm: string) => { const s = son.current; if (!s.flux) return; s.flux.recus++; const ctx = audio(), bin = atob(pcm), n = bin.length >> 1;
    const tampon = ctx.createBuffer(1, n, 24000), voie = tampon.getChannelData(0);
    for (let i = 0; i < n; i++) { let v = bin.charCodeAt(2 * i) | (bin.charCodeAt(2 * i + 1) << 8); if (v >= 32768) v -= 65536; voie[i] = v / 32768; }
    const src = ctx.createBufferSource(), gain = ctx.createGain(); src.buffer = tampon; gain.gain.value = GAIN[s.flux.palier] ?? 1; src.connect(gain); gain.connect(ctx.destination);
    const t = Math.max(ctx.currentTime + 0.06, s.prochain); src.start(t); s.prochain = t + tampon.duration; s.sources.push(src); if (s.sources.length > 400) s.sources.shift(); };

  // Flux du service : l'état 4 fois par seconde, et les événements.
  useEffect(() => {
    let ws: WebSocket | null = null, ferme = false, relance: ReturnType<typeof setTimeout>;
    const ouvre = () => {
      ws = new WebSocket(base.replace(/^http/, 'ws') + '/ws');
      ws.onmessage = (e) => { const m = JSON.parse(e.data);
        if (m.type === 'etat') { const h = histo.current; h.push({ t: m.t, idx: m.indice, seuil: m.seuil, ep: !!m.episode, al: m.etat.startsWith('alerte') });
          while (h.length && m.t - h[0].t > 60) h.shift(); setEtat(m); }
        else if (m.type === 'reglages') setReglages(m);
        else if (m.type === 'voix') { tais(); try { speechSynthesis.cancel(); } catch { /* sans voix */ } son.current.flux = { flux: m.flux, palier: m.palier, texte: m.texte, recus: 0 }; audio();
          setVoixJournal((j) => [`${new Date().toLocaleTimeString('fr-FR')} — palier ${m.palier}, voix GPT-Live « ${m.voix} »`, ...j].slice(0, 5)); }
        else if (m.type === 'son' && m.flux === son.current.flux?.flux) morceau(m.pcm);
        else if (m.type === 'son_fin' && m.flux === son.current.flux?.flux && !m.ok && !son.current.flux?.recus) voixPC(son.current.flux!.palier, son.current.flux!.texte); };
      ws.onclose = () => { if (!ferme) relance = setTimeout(ouvre, 1000); };
      ws.onerror = () => { try { ws?.close(); } catch { /* déjà fermée */ } };
    };
    ouvre();
    return () => { ferme = true; clearTimeout(relance); try { ws?.close(); } catch { /* déjà fermée */ } };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [base]);

  // Courbe des 60 dernières secondes : indice du capteur qui décide, seuil en pointillés, agitation en rouge.
  useEffect(() => {
    const c = toile.current; if (!c || onglet !== 'detection') return;
    const k = window.devicePixelRatio || 1, r = c.getBoundingClientRect(); c.width = Math.round(r.width * k); c.height = Math.round(r.height * k);
    const g = c.getContext('2d'); if (!g) return; const W = c.width, H = c.height, h = histo.current; g.clearRect(0, 0, W, H); if (!h.length) return;
    const fin = h[h.length - 1].t, x = (t: number) => W - ((fin - t) / 60) * W, seuil = h[h.length - 1].seuil;
    const haut = Math.max(...h.map((p) => p.idx ?? 0), seuil * 2) * 1.1 || 1, y = (v: number) => H - (v / haut) * (H - 14 * k) - 6 * k;
    for (const p of h) if (p.ep) { g.fillStyle = p.al ? 'rgba(217,67,58,0.30)' : 'rgba(217,67,58,0.14)'; g.fillRect(x(p.t) - W / 240, 0, W / 240 + 1, H); }
    g.setLineDash([8 * k, 6 * k]); g.strokeStyle = '#fbbc04'; g.lineWidth = 2 * k; g.beginPath(); g.moveTo(0, y(seuil)); g.lineTo(W, y(seuil)); g.stroke(); g.setLineDash([]);
    g.strokeStyle = '#e28ad0'; g.lineWidth = 2.6 * k; g.beginPath(); let trace = false;
    for (const p of h) { if (p.idx == null) { trace = false; continue; } if (trace) g.lineTo(x(p.t), y(p.idx)); else g.moveTo(x(p.t), y(p.idx)); trace = true; } g.stroke();
  }, [etat, onglet]);

  const [texte, fond] = etat ? LIBELLES[etat.etat] : ['connexion…', '#262a33'];
  const champ: React.CSSProperties = { width: '100%', padding: 8, borderRadius: 8, background: '#12141a', color: '#e8eaed', border: '1px solid #262a33', font: 'inherit', fontSize: 14 };
  const carte: React.CSSProperties = { background: '#181b22', borderRadius: 14, padding: 14, minHeight: 0, display: 'flex', flexDirection: 'column' };
  const etiquette: React.CSSProperties = { display: 'block', color: '#9aa0a6', fontSize: 13, margin: '12px 0 5px' };
  const ecoute = (n: number) => { audio(); api('api/voix/essai', { palier: n, texte: reglages?.textes[String(n)] ?? '', voix: reglages?.voix }); };      // le son arrive par le flux

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', minHeight: 420, background: '#0f1115', color: '#e8eaed', fontFamily: 'system-ui, "Segoe UI", sans-serif', borderRadius: 14, overflow: 'hidden' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 14, padding: '10px 16px', borderBottom: '1px solid #262a33' }}>
        <b style={{ fontSize: 16 }}>Capteur de lit</b>
        <span style={{ padding: '6px 18px', borderRadius: 999, fontWeight: 700, background: fond }}>{texte}</span>
        {sonBloque && <button onClick={() => audio()} style={{ background: '#6b4a12', color: '#ffe9a8', border: 0, borderRadius: 999, padding: '6px 14px', cursor: 'pointer' }}>Clique ici pour autoriser le son de la voix</button>}
        <span style={{ marginLeft: 'auto', display: 'flex', gap: 6 }}>
          {(['detection', 'voix'] as const).map((o) => (
            <button key={o} onClick={() => setOnglet(o)} style={{ padding: '8px 16px', border: 0, borderRadius: 10, fontWeight: 600, cursor: 'pointer', background: onglet === o ? '#2d5bd7' : 'transparent', color: onglet === o ? '#fff' : '#9aa0a6' }}>
              {o === 'detection' ? 'Détection' : 'IA (voix)'}
            </button>))}
        </span>
      </div>

      {onglet === 'detection' && (
        <div style={{ flex: 1, minHeight: 0, display: 'grid', gridTemplateColumns: '300px 1fr', gap: 14, padding: 14 }}>
          <div style={carte}>
            {(etat?.cartes ?? []).map((c) => (
              <div key={c.id} style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 0', borderBottom: '1px solid #262a33', fontSize: 14 }}>
                <span style={{ color: '#9aa0a6' }}>ESP {c.id}{etat?.decide === c.id ? ' (décide)' : ''}</span>
                <b>{c.vif ? `${fmt(c.indice)} % · lien ${c.lien ?? '—'} dBm` : 'muet'}</b>
              </div>))}
            <label style={etiquette}>Profil de risque du patient</label>
            <select style={champ} value={reglages?.risque ?? 8} onChange={(e) => regle({ risque: Number(e.target.value) })}>
              <option value={3}>Élevé : alerte après 3 s d&apos;agitation</option><option value={8}>Modéré : alerte après 8 s</option><option value={15}>Faible : alerte après 15 s</option>
            </select>
            <label style={etiquette}>Seuil « agité » : <b style={{ color: '#e8eaed' }}>{fmt(etat?.seuil)} %</b> {etat?.auto ? '(automatique)' : '(fixé)'}</label>
            <button disabled={etat?.calibrage_en_cours != null} onClick={() => api('api/calibrer', {})} style={{ padding: '10px 14px', border: 0, borderRadius: 10, fontWeight: 600, cursor: 'pointer', background: '#1f8a4c', color: '#fff', opacity: etat?.calibrage_en_cours != null ? 0.5 : 1 }}>
              {etat?.calibrage_en_cours != null ? `Calibrage : reste immobile encore ${etat.calibrage_en_cours} s` : 'Calibrer : patient en place et calme (20 s)'}
            </button>
          </div>
          <div style={carte}>
            <canvas ref={toile} style={{ width: '100%', flex: 1, minHeight: 0 }} />
            <div style={{ color: '#9aa0a6', fontSize: 13, marginTop: 6 }}>Agitation sur 60 s · pointillés : seuil · zones rouges : agitation, plus foncé : alerte</div>
          </div>
        </div>)}

      {onglet === 'voix' && reglages && (
        <div style={{ flex: 1, minHeight: 0, display: 'grid', gridTemplateColumns: '300px 1fr', gap: 14, padding: 14 }}>
          <div style={carte}>
            <label style={{ display: 'flex', gap: 8, alignItems: 'center', fontWeight: 600 }}>
              <input type="checkbox" checked={reglages.voix_active} onChange={(e) => { audio(); regle({ voix_active: e.target.checked }); }} /> Voix pour le patient activée
            </label>
            <label style={etiquette}>Voix (à choisir à l&apos;oreille)</label>
            <select style={champ} value={reglages.voix} onChange={(e) => regle({ voix: e.target.value })}>{reglages.voix_possibles.map((v) => <option key={v}>{v}</option>)}</select>
            <div style={{ color: '#9aa0a6', fontSize: 13, marginTop: 14 }}>Dernières voix diffusées</div>
            <ol style={{ fontSize: 13, lineHeight: 1.6, paddingLeft: 20, margin: '6px 0 0' }}>{voixJournal.map((l) => <li key={l}>{l}</li>)}</ol>
          </div>
          <div style={carte}>
            {[[1, 'Chuchoté, quand l\'agitation dure quelques secondes'], [2, 'Voix normale, quand l\'alerte part'], [3, 'Voix ferme, mouvement ample ou lever']].map(([n, titre]) => (
              <div key={n}>
                <label style={etiquette}>{n} · {titre}</label>
                <div style={{ display: 'flex', gap: 10 }}>
                  <textarea style={{ ...champ, resize: 'none' }} rows={2} defaultValue={reglages.textes[String(n)]} onBlur={(e) => regle({ textes: { [String(n)]: e.target.value } })} />
                  <button onClick={() => ecoute(Number(n))} style={{ border: 0, borderRadius: 8, padding: '7px 12px', background: '#30343f', color: '#e8eaed', cursor: 'pointer' }}>Écouter</button>
                </div>
              </div>))}
          </div>
        </div>)}
    </div>
  );
}
