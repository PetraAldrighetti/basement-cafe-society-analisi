# annota_strategie.py
# Usa l'API di Claude per classificare la strategia (o le strategie)
# argomentativa usata in ciascun turno di parola dei dibattiti. Un turno
# può ricevere più di una strategia quando il testo le combina davvero
# (es. una definizione seguita da un appello a principi). I turni troppo
# brevi (sotto SOGLIA_PAROLE) vengono esclusi dalla classificazione:
# non sono vere argomentazioni, ma scambi di battute rapidi.

import json
import time
from pathlib import Path

import pandas as pd
from anthropic import Anthropic
from dotenv import load_dotenv

FILE_CSV = ["dibattito1_unito.csv", "dibattito2_unito.csv", "dibattito3_unito.csv"]
FILE_FAZIONI = "fazioni.csv"
OUTPUT = "strategie_per_turno.csv"

LIMITE = None            # None = tutti i turni; un numero = solo i primi N, per test
PAUSA = 1.0              # secondi fra una chiamata e la successiva
MODELLO = "claude-opus-4-7"
SOGLIA_PAROLE = 12       # turni con meno parole di questa soglia non vengono classificati
MAX_STRATEGIE = 2        # numero massimo di strategie assegnabili allo stesso turno

load_dotenv()
client = Anthropic()

STRATEGIE_POSSIBILI = [
    "esperienza personale", "dato o fatto", "analogia",
    "appello a valori o principi", "domanda retorica", "generalizzazione",
    "confutazione", "definizione", "concessione", "affermazione personale",
    "altro",
]

PROMPT_SISTEMA = f"""Sei un assistente di analisi del discorso argomentativo.
Ti viene fornito il tema di un dibattito e un singolo turno di parola di
un partecipante. Devi identificare la strategia (o le strategie)
argomentativa usata nel turno, scegliendo esclusivamente fra queste
categorie:
{", ".join(STRATEGIE_POSSIBILI)}.

La maggior parte dei turni usa UNA sola strategia prevalente: in quel
caso restituisci una lista con un solo elemento. Restituisci PIÙ di una
strategia solo quando il turno le combina chiaramente entrambe in modo
sostanziale (non basta una sfumatura marginale). Non restituire mai più
di {MAX_STRATEGIE} strategie.

Basa la tua risposta esclusivamente sul testo fornito, non su
conoscenza pregressa del tema o dei partecipanti.

Rispondi sempre e solo con un oggetto JSON con questo schema:
{{"strategie": ["categoria1", "categoria2 (opzionale)"]}}

Non aggiungere altro testo prima o dopo il JSON."""


def carica_turni():
    """Legge i 3 CSV, unisce, tiene solo i turni di tipo 'dibattito'."""
    tabelle = [pd.read_csv(f) for f in FILE_CSV]
    df = pd.concat(tabelle, ignore_index=True)
    df = df[df["tipo"] == "dibattito"].copy()
    return df.reset_index(drop=True)


def carica_temi():
    """Ricava il tema di ciascun episodio dal file delle fazioni."""
    fazioni = pd.read_csv(FILE_FAZIONI)
    return fazioni.drop_duplicates("dibattito").set_index("dibattito")["tema"].to_dict()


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


def classifica_turno(tema, testo_turno):
    """Chiama l'API e restituisce la lista di strategie identificate, o None in caso di errore."""
    prompt_utente = f"Tema del dibattito: {tema}\n\nTurno di parola:\n{testo_turno}"
    try:
        risposta = client.messages.create(
            model=MODELLO,
            max_tokens=150,
            system=PROMPT_SISTEMA,
            messages=[{"role": "user", "content": prompt_utente}],
        )
        testo_risposta = risposta.content[0].text
        dati = estrai_json_da_risposta(testo_risposta)
        if not dati or "strategie" not in dati:
            return None

        # Tiene solo le strategie effettivamente valide, nell'ordine dato dal modello,
        # ed elimina eventuali doppioni
        valide = []
        for strategia in dati["strategie"]:
            if strategia in STRATEGIE_POSSIBILI and strategia not in valide:
                valide.append(strategia)

        if not valide:
            return None
        return valide[:MAX_STRATEGIE]
    except Exception as errore:
        print(f"  errore: {errore}")
        return None


def main():
    df = carica_turni()
    temi = carica_temi()

    df["n_parole"] = df["testo"].str.split().str.len()

    if LIMITE is not None:
        df = df.head(LIMITE)

    strategie_colonna = []
    esclusi = 0
    for i, riga in df.iterrows():
        if riga["n_parole"] < SOGLIA_PAROLE:
            strategie_colonna.append(None)
            esclusi += 1
            print(f"[{i + 1}/{len(df)}] {riga['episodio']} - {riga['speaker']}: turno troppo breve ({riga['n_parole']} parole), escluso")
            continue

        tema = temi.get(riga["episodio"], "")
        print(f"[{i + 1}/{len(df)}] {riga['episodio']} - {riga['speaker']}...")
        strategie = classifica_turno(tema, riga["testo"])
        # Salviamo la lista come testo separato da "; " (leggibile in un CSV,
        # facilmente rispezzabile dopo con .split("; ") in fase di analisi)
        strategie_colonna.append("; ".join(strategie) if strategie else None)
        time.sleep(PAUSA)

    df["strategie"] = strategie_colonna

    df.to_csv(OUTPUT, index=False, encoding="utf-8")

    classificati = df["strategie"].notna().sum()
    multiple = df["strategie"].dropna().str.contains(";").sum()
    print(f"\nSalvato {OUTPUT}")
    print(f"  {classificati}/{len(df)} turni classificati")
    print(f"  {multiple}/{classificati} classificati con più di una strategia")
    print(f"  {esclusi}/{len(df)} turni esclusi perché troppo brevi (< {SOGLIA_PAROLE} parole)")


if __name__ == "__main__":
    main()