# componi_report.py
# Compone una pagina HTML di sintesi dell'intero progetto: numeri
# riassuntivi, tutti i grafici prodotti nei tre blocchi di analisi, e
# le due verifiche aggiuntive (concessione vs altre strategie negli
# errori; motivazioni del modello vs metriche quantitative reali).

from pathlib import Path

import pandas as pd

OUTPUT = "report.html"

CSS = """
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    max-width: 900px; margin: 2em auto; padding: 0 1em; line-height: 1.6;
    color: #222; }
h1 { color: #4a1a5c; }
h2 { color: #4a1a5c; border-bottom: 2px solid #eee; padding-bottom: 0.3em;
    margin-top: 2.5em; }
h3 { color: #333; margin-top: 1.5em; }
img { max-width: 100%; border: 1px solid #ddd; border-radius: 4px; margin: 1em 0; }
.didascalia { font-size: 0.9em; color: #555; margin-top: -0.5em; margin-bottom: 1.5em; }
table { border-collapse: collapse; width: 100%; margin: 1em 0; }
th, td { border: 1px solid #ddd; padding: 0.6em; text-align: left; }
th { background: #f4f0f7; }
.nota { background: #fff8e1; border-left: 4px solid #f0c33c; padding: 0.8em 1em;
    margin: 1em 0; font-size: 0.92em; }
"""


def numero_disponibile(percorso):
    """Controlla se un file esiste, per includerlo nel report solo se presente."""
    return Path(percorso).exists()


def calcola_numeri():
    """Raccoglie le cifre riassuntive del progetto dai vari file prodotti."""
    numeri = {}

    if numero_disponibile("metriche_per_turno.csv"):
        metriche = pd.read_csv("metriche_per_turno.csv")
        numeri["Turni di dibattito analizzati (Blocco A)"] = len(metriche)
        numeri["Partecipanti distinti coinvolti"] = metriche["speaker"].nunique()

    if numero_disponibile("strategie_per_turno.csv"):
        strategie = pd.read_csv("strategie_per_turno.csv")
        classificati = strategie["strategie"].notna().sum()
        numeri["Turni annotati con strategia argomentativa (Blocco B)"] = classificati

    if numero_disponibile("classificazione_cieca.csv"):
        cieca = pd.read_csv("classificazione_cieca.csv")
        corretti = cieca["corretto"].sum()
        totale = len(cieca)
        numeri["Accuratezza classificazione cieca (Blocco C)"] = f"{corretti}/{totale} ({corretti / totale * 100:.1f}%)"

    if numero_disponibile("confronto_motivazioni_metriche.csv"):
        motivazioni = pd.read_csv("confronto_motivazioni_metriche.csv")
        if len(motivazioni):
            confermate = motivazioni["motivazione_supportata_dai_dati"].sum()
            numeri["Motivazioni con riferimento a una metrica, confermate dai dati"] = (
                f"{confermate}/{len(motivazioni)} ({confermate / len(motivazioni) * 100:.0f}%) — campione esplorativo"
            )

    return numeri


def blocco_immagine(percorso, didascalia):
    """Restituisce l'HTML per un'immagine con didascalia, solo se il file esiste."""
    if not numero_disponibile(percorso):
        return f'<p class="nota">Immagine non trovata: {percorso}</p>'
    return f'<img src="{percorso}" alt="{didascalia}">\n<p class="didascalia">{didascalia}</p>'


def tabella_confronto_strategie():
    """Costruisce la tabella HTML del confronto strategie-errori, se disponibile."""
    if not numero_disponibile("confronto_errori_strategie.csv"):
        return '<p class="nota">File confronto_errori_strategie.csv non trovato.</p>'

    df = pd.read_csv("confronto_errori_strategie.csv")
    righe = "\n".join(
        f"<tr><td>{r['strategia']}</td>"
        f"<td>{r['sbagliati'] * 100:.1f}%</td>"
        f"<td>{r['corretti'] * 100:.1f}%</td></tr>"
        for _, r in df.iterrows()
    )
    return f"""<table>
<tr><th>Strategia argomentativa</th><th>% turni — previsioni sbagliate</th><th>% turni — previsioni corrette</th></tr>
{righe}
</table>"""


def main():
    numeri = calcola_numeri()
    righe_numeri = "\n".join(
        f"<tr><th>{chiave}</th><td>{valore}</td></tr>" for chiave, valore in numeri.items()
    )

    grafici_blocco_a = [
        ("grafico_per_tema.png", "Metriche linguistiche a confronto fra i 3 temi del dibattito."),
        ("grafico_per_fazione.png", "Metriche linguistiche a confronto fra le fazioni, dentro ciascun dibattito."),
        ("grafico_per_speaker_dibattito1.png", "Metriche per singolo partecipante — dibattito 1."),
        ("grafico_per_speaker_dibattito2.png", "Metriche per singolo partecipante — dibattito 2."),
        ("grafico_per_speaker_dibattito3.png", "Metriche per singolo partecipante — dibattito 3."),
        ("grafico_riprese_per_fazione.png", "Riprese rapide di parola per fazione (proxy di botta-e-risposta/interruzione)."),
    ]

    grafici_blocco_b = [
        ("grafico_per_strategia.png", "Metriche linguistiche associate a ciascuna strategia argomentativa annotata dall'LLM."),
    ]

    grafici_blocco_c = [
        ("grafico_accuracy_per_episodio.png", "Accuratezza della classificazione cieca dello schieramento, per episodio (ogni pallino è un partecipante)."),
        ("grafico_decisivita_vs_correttezza.png", "Decisività del linguaggio nelle previsioni corrette rispetto a quelle sbagliate."),
        ("grafico_parole_vs_correttezza.png", "Quantità di testo disponibile per partecipante, nelle previsioni corrette rispetto a quelle sbagliate."),
        ("grafico_esplorativo_decisivita_parole.png", "Grafico esplorativo: decisività e quantità di testo osservate insieme."),
    ]

    sezione_a = "\n".join(blocco_immagine(p, d) for p, d in grafici_blocco_a)
    sezione_b = "\n".join(blocco_immagine(p, d) for p, d in grafici_blocco_b)
    sezione_c = "\n".join(blocco_immagine(p, d) for p, d in grafici_blocco_c)
    tabella_strategie = tabella_confronto_strategie()

    html = f"""<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="utf-8">
<title>Basement Café Society — Analisi linguistica dei dibattiti</title>
<style>{CSS}</style>
</head>
<body>

<h1>Basement Café Society — Analisi linguistica dei dibattiti</h1>
<p>Studio su 3 episodi del format, con l'obiettivo di analizzare il rapporto
fra tema del dibattito, caratteristiche linguistiche e riconoscibilità
dello schieramento argomentativo dei partecipanti. I dati sono stati
raccolti tramite trascrizione automatica dell'audio, annotati manualmente
per speaker e tipo di intervento, e analizzati con metodi sia puramente
quantitativi sia assistiti da un modello linguistico (Claude, via API).</p>

<h2>Numeri principali</h2>
<table>
{righe_numeri}
</table>

<h2>Blocco A — Analisi linguistica quantitativa</h2>
<p>Metriche calcolate direttamente sul testo (lunghezza dei turni,
negazioni, pronomi, connettivi oppositivi, intensificatori, marcatori
di certezza/incertezza), confrontate per tema, per fazione e per singolo
partecipante.</p>
{sezione_a}

<h2>Blocco B — Strategie argomentative (annotazione via LLM)</h2>
<p>Ogni turno di parola sostanzioso è stato classificato secondo la
strategia argomentativa prevalente (esperienza personale, dato/fatto,
analogia, appello a valori, domanda retorica, confutazione, ecc.),
consentendo fino a due strategie per turno quando il testo le combina
davvero.</p>
{sezione_b}

<h2>Blocco C — Classificazione cieca dello schieramento</h2>
<p>Per ciascun partecipante, tutti i suoi interventi sono stati uniti,
anonimizzati (nome sostituito da un'etichetta neutra), e forniti al
modello, a cui è stato chiesto di prevedere lo schieramento
esclusivamente dal linguaggio, senza conoscere l'identità della persona
né la sua posizione reale. Solo dopo la previsione, il risultato è stato
confrontato con lo schieramento reale.</p>
{sezione_c}

<h2>Verifica aggiuntiva — strategie argomentative negli errori</h2>
<p>Ipotesi iniziale, nata dalla lettura di un singolo caso: i partecipanti
classificati erroneamente usano più spesso argomentazioni concessive.
Verificata sull'intero corpus, l'ipotesi non è confermata in modo netto:
il segnale più forte riguarda invece "esperienza personale" e
"generalizzazione", non la concessione presa da sola.</p>
{tabella_strategie}

<div class="nota">
<strong>Nota metodologica.</strong> I pattern individuati negli errori
di classificazione (Blocco C) sono basati su un numero contenuto di casi
(24 partecipanti, 4 errori) e vanno considerati come ipotesi plausibili
supportate dai dati, non come conclusioni statisticamente generalizzabili.
Il confronto fra motivazioni testuali del modello e metriche quantitative
è esplorativo (solo 8 casi confrontabili) e non conclusivo.
</div>

<hr>
<p style="font-size: 0.85em; color: #777;">
Report generato automaticamente da <code>componi_report.py</code>.
Progetto per il corso Tecnologie dei dati e del linguaggio.
</p>

</body>
</html>"""

    Path(OUTPUT).write_text(html, encoding="utf-8")
    print(f"Report salvato in {OUTPUT}")
    print(f"Apri il file con doppio clic o trascinandolo nel browser.")


if __name__ == "__main__":
    main()