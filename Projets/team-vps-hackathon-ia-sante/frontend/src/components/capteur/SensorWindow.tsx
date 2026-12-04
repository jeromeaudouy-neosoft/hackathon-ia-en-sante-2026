"use client";

import { CAPTEUR_URL } from "@/lib/capteur";

import styles from "./capteur.module.css";

export type SensorWindowProps = {
  /** Patient and bed shown in the header, for example "Jeanne Moreau · lit 201-A". */
  title: string;
  onClose: () => void;
};

/** The bed sensor's own screen (night watch: detection, voice), in a window over the page. */
export function SensorWindow({ title, onClose }: SensorWindowProps) {
  return (
    <div className={styles.voile} onClick={onClose}>
      <div
        className={styles.fenetre}
        role="dialog"
        aria-modal="true"
        aria-label="Veille de nuit, capteur de lit"
        onClick={(event) => event.stopPropagation()}
      >
        <header className={styles.entete}>
          <div>
            <p className={styles.surtitre}>Veille de nuit · capteur de lit</p>
            <h2 className={styles.titre}>{title}</h2>
          </div>
          <button type="button" className={styles.fermer} onClick={onClose}>
            Fermer
          </button>
        </header>
        <iframe
          className={styles.cadre}
          src={CAPTEUR_URL}
          title="Veille de nuit, capteur de lit"
          allow="autoplay; camera"
        />
      </div>
    </div>
  );
}
