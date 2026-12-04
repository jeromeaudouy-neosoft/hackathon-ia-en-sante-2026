"use client";

import type { FicheConseils } from "@/lib/conseils";

import styles from "./capteur.module.css";

export type AlertAdviceProps = {
  /** Patient and bed shown in the header, for example "Jeanne Moreau · lit 201-A". */
  title: string;
  /** Alert code, for example "ALERT-07". */
  code: string;
  fiche: FicheConseils;
  onClose: () => void;
};

/** What to do at the bed for this alert, from the patient's history and last medication intakes. */
export function AlertAdvice({ title, code, fiche, onClose }: AlertAdviceProps) {
  return (
    <div className={styles.voile} onClick={onClose}>
      <div
        className={`${styles.fenetre} ${styles.fiche}`}
        role="dialog"
        aria-modal="true"
        aria-label="Conseils pour cette alerte"
        onClick={(event) => event.stopPropagation()}
      >
        <header className={styles.entete}>
          <div>
            <p className={styles.surtitre}>Conseils pour cette alerte · {code}</p>
            <h2 className={styles.titre}>{title}</h2>
          </div>
          <button type="button" className={styles.fermer} onClick={onClose}>
            Fermer
          </button>
        </header>
        <div className={styles.corps}>
          <section className={styles.bloc}>
            <h3>En arrivant au lit</h3>
            {fiche.conseils.length > 0 ? (
              <ol className={styles.conseils}>
                {fiche.conseils.map((conseil) => (
                  <li key={conseil}>{conseil}</li>
                ))}
              </ol>
            ) : (
              <p className={styles.vide}>Aucune précaution particulière connue pour ce patient.</p>
            )}
          </section>
          <div className={styles.colonnes}>
            <section className={styles.bloc}>
              <h3>Derniers médicaments pris</h3>
              {fiche.prises.length + fiche.traitements.length > 0 ? (
                <ul className={styles.liste}>
                  {fiche.prises.map((prise) => (
                    <li key={prise.medicament}>
                      <strong>{prise.medicament}</strong>
                      <span className={styles.heure}>{prise.heure}</span>
                    </li>
                  ))}
                  {fiche.traitements.map((medicament) => (
                    <li key={medicament}>
                      <strong>{medicament}</strong>
                      <span className={styles.heure}>heure de prise non renseignée</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className={styles.vide}>Aucune prise enregistrée.</p>
              )}
            </section>
            <section className={styles.bloc}>
              <h3>Antécédents</h3>
              {fiche.antecedents.length > 0 ? (
                <ul className={styles.liste}>
                  {fiche.antecedents.map((antecedent) => (
                    <li key={antecedent}>{antecedent}</li>
                  ))}
                </ul>
              ) : (
                <p className={styles.vide}>Aucun antécédent renseigné.</p>
              )}
            </section>
          </div>
          <p className={styles.mention}>
            Données fictives de démonstration. Aide à la décision : ne remplace pas l’avis médical.
          </p>
        </div>
      </div>
    </div>
  );
}
