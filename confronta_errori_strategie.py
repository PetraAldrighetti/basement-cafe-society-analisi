# confronta_errori_strategie.py
# Verifica se i partecipanti classificati erroneamente nel Blocco C
# (classificazione cieca dello schieramento) usano strategie
# argomentative diverse rispetto a quelli classificati correttamente,
# in particolare la concessione — per trasformare un'osservazione
# fatta leggendo un singolo testo in un dato verificabile su tutto
# il corpus.

import pandas as pd

FILE_CLASSIFICAZIONE = "classificazione_cieca.csv"
FILE_STRATEGIE = "strategie_per_turno.csv"
OUTPUT = "confronto_errori_strategie.csv"


def carica_classificazione():
    """Legge l'esito (corretto/sbagliato) di ciascun partecipante nel Blocco C."""
    df = pd.read_csv(FILE_CLASSIFICAZIONE)
    return df[["episodio", "speaker_reale", "corretto"]].rename(columns={"speaker_reale": "speaker"})


def carica_strategie_esplose():
    """Legge le strategie annotate nel Blocco B, tenendo solo i turni
    classificati, e 'smonta' i turni con più strategie in righe separate
    (stessa logica già usata in collega_analisi.py)."""
    df = pd.read_csv(FILE_STRATEGIE)
    df = df.dropna(subset=["strategie"]).copy()
    df["strategia"] = df["strategie"].str.split("; ")
    df = df.explode("strategia")
    df["strategia"] = df["strategia"].str.strip()
    return df


def calcola_profilo_per_speaker(strategie_esplose):
    """Per ciascun partecipante, calcola quante volte usa ciascuna
    strategia come proporzione dei suoi turni classificati totali
    (non del conteggio assoluto, per non favorire chi ha parlato di più)."""
    turni_totali = (
        strategie_esplose.drop_duplicates(subset=["episodio", "speaker", "segmento"])
        .groupby(["episodio", "speaker"]).size().rename("turni_totali")
    )

    conteggi = (
        strategie_esplose.groupby(["episodio", "speaker", "strategia"])
        .size().rename("occorrenze").reset_index()
    )
    conteggi = conteggi.merge(turni_totali, on=["episodio", "speaker"])
    conteggi["proporzione"] = conteggi["occorrenze"] / conteggi["turni_totali"]
    return conteggi


def main():
    classificazione = carica_classificazione()
    strategie_esplose = carica_strategie_esplose()
    profilo = calcola_profilo_per_speaker(strategie_esplose)

    profilo_con_esito = profilo.merge(classificazione, on=["episodio", "speaker"], how="left")

    # Per ciascuna strategia, confronta la proporzione media d'uso
    # fra partecipanti classificati correttamente e non. Si guardano
    # TUTTE le strategie, non solo la concessione: serve a evitare di
    # confermare l'ipotesi solo perché la si sta cercando apposta.
    confronto = (
        profilo_con_esito.groupby(["strategia", "corretto"])["proporzione"]
        .mean().unstack("corretto").rename(columns={True: "corretti", False: "sbagliati"})
    )
    confronto = confronto.fillna(0).sort_values("sbagliati", ascending=False)
    confronto.to_csv(OUTPUT, encoding="utf-8")

    print("Proporzione media d'uso di ciascuna strategia (per turno), confrontando")
    print("partecipanti classificati correttamente vs erroneamente nel Blocco C:\n")
    print(confronto)

    if "concessione" in confronto.index:
        riga = confronto.loc["concessione"]
        print("\nFocus sulla concessione (ipotesi da verificare):")
        print(f"  Partecipanti classificati correttamente: {riga['corretti']*100:.1f}% dei turni")
        print(f"  Partecipanti classificati erroneamente:  {riga['sbagliati']*100:.1f}% dei turni")


if __name__ == "__main__":
    main()