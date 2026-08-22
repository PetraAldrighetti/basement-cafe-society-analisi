# classificazione_cieca.py
# Esperimento di classificazione "alla cieca": per ciascun partecipante,
# tutti i suoi turni di dibattito vengono uniti e ANONIMIZZATI (nome
# sostituito con un'etichetta neutra "Partecipante X"), poi mandati a
# Claude, che deve indovinare lo schieramento SENZA conoscere l'identità
# della persona né la sua posizione reale. Solo dopo la previsione viene
# confrontata con fazioni.csv (mai visto dal modello) per calcolare
# l'accuratezza.

import json
import string
import time
from pathlib import Path

import pandas as pd
from anthropic import Anthropic
from dotenv import load_dotenv

FILE_CSV = ["dibattito1_unito.csv", "dibattito2_unito.csv", "dibattito3_unito.csv"]
FILE_FAZIONI = "fazioni.csv"
OUTPUT = "classificazione_cieca.csv"

LIMITE = None            # None = tutti i partecipanti; un numero = solo i primi N, per test
PAUSA = 1.0
MODELLO = "claude-opus-4-7"

load_dotenv()
client = Anthropic()

PROMPT_SISTEMA = """Sei un assistente di analisi del discorso. Ti viene
fornito il tema di un dibattito, le due posizioni possibili su quel
tema, e tutti gli interventi di UN partecipante anonimo (etichettato
solo come "Partecipante X").

Il tuo compito è determinare, basandoti ESCLUSIVAMENTE sul linguaggio
usato negli interventi, quale delle due posizioni il partecipante
sostiene. Non hai altre informazioni sulla sua identità: usa solo il
contenuto e lo stile di ciò che dice.

Rispondi sempre e solo con un oggetto JSON con questo schema:
{
  "posizione_prevista": "una delle due etichette di posizione fornite, esattamente come scritte",
  "nettezza_1_9": intero da 1 a 9 (1 = linguaggio fortemente orientato verso la prima posizione elencata, 9 = fortemente verso la seconda, 5 = ambiguo/non chiaramente schierato),
  "motivazione": "breve spiegazione in una frase di quali elementi linguistici hanno guidato la previsione"
}

Non aggiungere altro testo prima o dopo il JSON."""


def carica_turni():
    """Legge i 3 CSV, unisce, tiene solo i turni di tipo 'dibattito'."""
    tabelle = [pd.read_csv(f) for f in FILE_CSV]
    df = pd.concat(tabelle, ignore_index=True)
    df = df[df["tipo"] == "dibattito"].copy()
    return df


def carica_fazioni():
    """Legge il file con temi e fazioni reali dei partecipanti."""
    return pd.read_csv(FILE_FAZIONI)


def costruisci_mappa_anonimizzazione(fazioni):
    """Assegna un'etichetta univoca (Partecipante A, B, C...) a ciascun
    partecipante distinto su tutto il progetto, in ordine di comparsa."""
    partecipanti_unici = fazioni[["dibattito", "partecipante"]].drop_duplicates()
    lettere = list(string.ascii_uppercase)

    mappa = {}
    for i, (_, riga) in enumerate(partecipanti_unici.iterrows()):
        chiave = (riga["dibattito"], riga["partecipante"])
        mappa[chiave] = f"Partecipante {lettere[i]}"
    return mappa


def raggruppa_testo_per_partecipante(df, fazioni, mappa_anonimizzazione):
    """Unisce tutti i turni di ciascun partecipante in un unico blocco di
    testo, e associa etichetta anonima, tema e posizione reale."""
    righe = []
    for (episodio, speaker), gruppo in df.groupby(["episodio", "speaker"]):
        chiave = (episodio, speaker)
        if chiave not in mappa_anonimizzazione:
            print(f"Attenzione: {speaker} in {episodio} non trovato in fazioni.csv, escluso")
            continue

        testo_completo = " ".join(gruppo["testo"])
        n_parole = len(testo_completo.split())

        info_fazione = fazioni[
            (fazioni["dibattito"] == episodio) & (fazioni["partecipante"] == speaker)
        ].iloc[0]

        righe.append({
            "episodio": episodio,
            "speaker_reale": speaker,
            "etichetta_anonima": mappa_anonimizzazione[chiave],
            "tema": info_fazione["tema"],
            "fazione_reale": info_fazione["fazione"],
            "n_turni": len(gruppo),
            "n_parole": n_parole,
            "testo_anonimizzato": testo_completo,
        })

    return pd.DataFrame(righe)


def estrai_json_da_risposta(testo):
    """Cerca un blocco JSON nella risposta e lo restituisce parsato, o None se fallisce."""
    inizio = testo.find("{")
    fine = testo.rfind("}")
    if inizio == -1 or fine == -1:
        return None
    try:
        return json.loads(testo[inizio:fine + 1])
    except json.JSONDecodeError:
        return None


def classifica_partecipante(tema, posizioni_possibili, etichetta, testo):
    """Chiama l'API e restituisce (posizione_prevista, nettezza, motivazione), o (None, None, None)."""
    prompt_utente = (
        f"Tema del dibattito: {tema}\n"
        f"Le due posizioni possibili sono: \"{posizioni_possibili[0]}\" oppure \"{posizioni_possibili[1]}\"\n\n"
        f"Interventi di {etichetta}:\n{testo}"
    )
    try:
        risposta = client.messages.create(
            model=MODELLO,
            max_tokens=300,
            system=PROMPT_SISTEMA,
            messages=[{"role": "user", "content": prompt_utente}],
        )
        testo_risposta = risposta.content[0].text
        dati = estrai_json_da_risposta(testo_risposta)
        if not dati:
            return None, None, None
        return (
            dati.get("posizione_prevista"),
            dati.get("nettezza_1_9"),
            dati.get("motivazione"),
        )
    except Exception as errore:
        print(f"  errore: {errore}")
        return None, None, None


def main():
    df = carica_turni()
    fazioni = carica_fazioni()
    mappa_anonimizzazione = costruisci_mappa_anonimizzazione(fazioni)

    tabella = raggruppa_testo_per_partecipante(df, fazioni, mappa_anonimizzazione)

    if LIMITE is not None:
        tabella = tabella.head(LIMITE)

    posizioni_previste, nettezze, motivazioni = [], [], []
    for i, riga in tabella.iterrows():
        posizioni_possibili = sorted(
            fazioni[fazioni["dibattito"] == riga["episodio"]]["fazione"].unique()
        )
        print(f"[{i + 1}/{len(tabella)}] {riga['etichetta_anonima']} ({riga['episodio']}, {riga['n_parole']} parole)...")

        posizione, nettezza, motivazione = classifica_partecipante(
            riga["tema"], posizioni_possibili, riga["etichetta_anonima"], riga["testo_anonimizzato"]
        )
        posizioni_previste.append(posizione)
        nettezze.append(nettezza)
        motivazioni.append(motivazione)
        time.sleep(PAUSA)

    tabella["posizione_prevista"] = posizioni_previste
    tabella["nettezza_1_9"] = nettezze
    tabella["motivazione"] = motivazioni
    tabella["corretto"] = tabella["posizione_prevista"] == tabella["fazione_reale"]

    tabella.to_csv(OUTPUT, index=False, encoding="utf-8")

    classificati = tabella["posizione_prevista"].notna().sum()
    corretti = tabella["corretto"].sum()
    print(f"\nSalvato {OUTPUT}")
    print(f"  {classificati}/{len(tabella)} partecipanti classificati")
    print(f"  {corretti}/{classificati} previsioni corrette ({corretti / classificati * 100:.1f}% accuracy)")


if __name__ == "__main__":
    main()