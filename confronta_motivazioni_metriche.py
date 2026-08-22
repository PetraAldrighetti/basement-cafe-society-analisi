# confronta_motivazioni_metriche.py
# Verifica se le motivazioni testuali fornite dall'LLM nel Blocco C
# (perché ha previsto una certa posizione) sono coerenti con le
# metriche linguistiche quantitative calcolate nel Blocco A per lo
# stesso partecipante. Es. se il modello scrive "usa molte negazioni",
# quel partecipante ha davvero un tasso di negazioni sopra la media
# del corpus?

import re
import pandas as pd

FILE_CLASSIFICAZIONE = "classificazione_cieca.csv"
FILE_METRICHE_TURNO = "metriche_per_turno.csv"
OUTPUT = "confronto_motivazioni_metriche.csv"

# Parole chiave cercate nella motivazione -> metrica quantitativa
# corrispondente calcolata nel Blocco A. Non esaustivo: cattura i
# riferimenti più diretti ed espliciti, non ogni sfumatura possibile.
MAPPA_PAROLE_CHIAVE = {
    "negazion": "negazioni",
    r"\bnon\b|\bno\b": "negazioni",
    "certezz": "certezza",
    "sicur": "certezza",
    "incertezz": "incertezza",
    "dubbi": "incertezza",
    r"\bforse\b": "incertezza",
    r"\bio\b": "io",
    r"\bnoi\b": "noi",
    "connettiv": "connettivi_oppositivi",
    "opposizion": "connettivi_oppositivi",
    "contrast": "connettivi_oppositivi",
    "intensific": "intensificatori",
    "enfa": "intensificatori",
}


def carica_classificazione():
    """Legge i risultati del Blocco C, incluse le motivazioni testuali."""
    return pd.read_csv(FILE_CLASSIFICAZIONE)


def carica_metriche_per_speaker():
    """Aggrega le metriche del Blocco A per singolo partecipante,
    normalizzate ogni 100 parole, e calcola la media dell'intero
    corpus per ciascuna metrica, da usare come termine di paragone."""
    df = pd.read_csv(FILE_METRICHE_TURNO)

    def riepilogo(g):
        return pd.Series({
            "negazioni": g["negazioni"].sum() / g["n_parole"].sum() * 100,
            "io": g["io"].sum() / g["n_parole"].sum() * 100,
            "noi": g["noi"].sum() / g["n_parole"].sum() * 100,
            "connettivi_oppositivi": g["connettivi_oppositivi"].sum() / g["n_parole"].sum() * 100,
            "intensificatori": g["intensificatori"].sum() / g["n_parole"].sum() * 100,
            "certezza": g["certezza"].sum() / g["n_parole"].sum() * 100,
            "incertezza": g["incertezza"].sum() / g["n_parole"].sum() * 100,
        })

    per_speaker = df.groupby(["episodio", "speaker"]).apply(riepilogo, include_groups=False).reset_index()
    medie_corpus = riepilogo(df).to_dict()

    return per_speaker, medie_corpus


def estrai_metriche_menzionate(motivazione):
    """Cerca nel testo della motivazione le parole chiave che rimandano
    a una metrica quantitativa, restituendo l'insieme delle metriche
    citate (senza duplicati)."""
    if not isinstance(motivazione, str):
        return set()
    testo = motivazione.lower()
    trovate = set()
    for pattern, metrica in MAPPA_PAROLE_CHIAVE.items():
        if re.search(pattern, testo):
            trovate.add(metrica)
    return trovate


def main():
    classificazione = carica_classificazione()
    per_speaker, medie_corpus = carica_metriche_per_speaker()

    righe = []
    for _, riga in classificazione.iterrows():
        metriche_menzionate = estrai_metriche_menzionate(riga["motivazione"])
        if not metriche_menzionate:
            continue

        dati_speaker = per_speaker[
            (per_speaker["episodio"] == riga["episodio"]) &
            (per_speaker["speaker"] == riga["speaker_reale"])
        ]
        if dati_speaker.empty:
            continue
        dati_speaker = dati_speaker.iloc[0]

        for metrica in metriche_menzionate:
            valore_speaker = dati_speaker[metrica]
            valore_medio = medie_corpus[metrica]
            righe.append({
                "episodio": riga["episodio"],
                "speaker": riga["speaker_reale"],
                "corretto": riga["corretto"],
                "metrica_menzionata": metrica,
                "valore_partecipante": round(valore_speaker, 2),
                "media_corpus": round(valore_medio, 2),
                "motivazione_supportata_dai_dati": valore_speaker > valore_medio,
            })

    risultato = pd.DataFrame(righe)
    risultato.to_csv(OUTPUT, index=False, encoding="utf-8")

    print(f"Salvato {OUTPUT} ({len(risultato)} confronti motivazione-metrica trovati)\n")

    if len(risultato):
        tasso_supporto = risultato["motivazione_supportata_dai_dati"].mean() * 100
        print(f"Le motivazioni del modello sono confermate dai dati quantitativi nel "
              f"{tasso_supporto:.1f}% dei casi in cui menzionano esplicitamente una metrica.")
        print("\nDettaglio per metrica menzionata:")
        print(risultato.groupby("metrica_menzionata")["motivazione_supportata_dai_dati"].agg(["mean", "count"]))
    else:
        print("Nessuna motivazione conteneva riferimenti espliciti alle metriche cercate.")


if __name__ == "__main__":
    main()