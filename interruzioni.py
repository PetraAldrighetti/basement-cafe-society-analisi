# interruzioni.py
# Stima le "riprese rapide di parola": quanto velocemente un partecipante
# prende la parola dopo che un altro speaker ha finito il proprio turno.
#
# ATTENZIONE METODOLOGICA: Whisper trascrive l'audio in sequenza e non
# rileva sovrapposizioni reali fra voci (due persone che parlano insieme).
# Quindi questa NON è una misura di vera interruzione audio, ma un proxy:
# la velocità con cui cambia il turno di parola. Un gap molto breve fra la
# fine di un turno e l'inizio del successivo è un indizio plausibile di
# botta e risposta serrato o interruzione, ma va presentato come stima
# approssimata, non come dato certo.

import pandas as pd
import matplotlib.pyplot as plt

FILE_CSV = ["dibattito1_unito.csv", "dibattito2_unito.csv", "dibattito3_unito.csv"]
FILE_FAZIONI = "fazioni.csv"
SOGLIA_SECONDI = 1.0  # sotto questa soglia, consideriamo la ripresa "rapida"


def carica_dati():
    """Legge i 3 CSV uniti, tiene solo i turni di tipo 'dibattito', converte i timestamp in numeri."""
    tabelle = [pd.read_csv(f) for f in FILE_CSV]
    df = pd.concat(tabelle, ignore_index=True)
    df = df[df["tipo"] == "dibattito"].copy()
    df["inizio"] = df["inizio"].astype(float)
    df["fine"] = df["fine"].astype(float)
    return df


def carica_fazioni():
    """Legge il file con le fazioni dei partecipanti."""
    return pd.read_csv(FILE_FAZIONI)


def trova_riprese_rapide(df, fazioni, soglia_secondi=SOGLIA_SECONDI):
    """Per ciascun episodio, scorre i turni in ordine cronologico e segna
    ogni cambio di speaker in cui il nuovo turno inizia entro `soglia_secondi`
    dalla fine del turno precedente."""
    df = df.merge(
        fazioni,
        left_on=["episodio", "speaker"],
        right_on=["dibattito", "partecipante"],
        how="left",
    )

    righe = []
    for episodio, gruppo in df.groupby("episodio"):
        gruppo = gruppo.sort_values("inizio").reset_index(drop=True)
        for i in range(1, len(gruppo)):
            prec = gruppo.loc[i - 1]
            att = gruppo.loc[i]
            if att["speaker"] == prec["speaker"]:
                continue  # stesso speaker, non è un cambio di turno
            gap = att["inizio"] - prec["fine"]
            if gap <= soglia_secondi:
                righe.append({
                    "episodio": episodio,
                    "speaker_precedente": prec["speaker"],
                    "speaker_che_riprende": att["speaker"],
                    "fazione_che_riprende": att["fazione"],
                    "gap_secondi": round(gap, 2),
                })
    return pd.DataFrame(righe)


def grafico_riprese_per_fazione(tabella):
    """Grafico a barre: numero di riprese rapide per fazione, dentro ciascun episodio."""
    episodi = tabella["episodio"].unique()
    colori = ["steelblue", "darkorange"]

    fig, ax = plt.subplots(figsize=(9, 6))
    posizione_x = 0
    posizioni_barre, etichette_barre, valori_barre, colori_barre = [], [], [], []
    centri_gruppi, etichette_gruppi = [], []

    for episodio in episodi:
        sotto = tabella[tabella["episodio"] == episodio]
        inizio_gruppo = posizione_x
        for i, (_, riga) in enumerate(sotto.iterrows()):
            posizioni_barre.append(posizione_x)
            etichette_barre.append(riga["fazione"])
            valori_barre.append(riga["numero_riprese_rapide"])
            colori_barre.append(colori[i % 2])
            posizione_x += 1
        centri_gruppi.append((inizio_gruppo + posizione_x - 1) / 2)
        etichette_gruppi.append(episodio)
        posizione_x += 1

    ax.bar(posizioni_barre, valori_barre, color=colori_barre, width=0.8)
    valore_massimo = max(valori_barre) if valori_barre else 1
    for x, v in zip(posizioni_barre, valori_barre):
        ax.text(x, v + valore_massimo * 0.03, str(v), ha="center", fontsize=9)

    ax.set_ylim(0, valore_massimo * 1.30)
    ax.set_xticks(posizioni_barre)
    ax.set_xticklabels(etichette_barre, fontsize=8, rotation=20, ha="right", rotation_mode="anchor")
    ax.tick_params(axis="x", length=0)

    asse_episodi = ax.secondary_xaxis(-0.22)
    asse_episodi.set_xticks(centri_gruppi)
    asse_episodi.set_xticklabels(etichette_gruppi, fontsize=10, fontweight="bold")
    asse_episodi.tick_params(length=0)
    asse_episodi.spines["bottom"].set_visible(False)

    ax.set_ylabel("NUMERO RIPRESE RAPIDE DI PAROLA", fontsize=9, fontweight="bold")
    ax.set_title(f"Riprese rapide di parola (< {SOGLIA_SECONDI}s), per fazione", fontsize=13, fontweight="bold")
    fig.text(0.5, 0.01,
              "Proxy della rapidità del cambio turno, non di una vera sovrapposizione audio.",
              ha="center", fontsize=8, color="dimgray")
    fig.subplots_adjust(bottom=0.28)
    fig.savefig("grafico_riprese_per_fazione.png", dpi=150, bbox_inches="tight")


def main():
    df = carica_dati()
    fazioni = carica_fazioni()

    riprese = trova_riprese_rapide(df, fazioni)
    riprese.to_csv("riprese_rapide.csv", index=False, encoding="utf-8")
    print(f"Salvato riprese_rapide.csv ({len(riprese)} riprese rapide trovate, soglia {SOGLIA_SECONDI}s)")

    per_episodio = riprese.groupby("episodio").size().rename("numero_riprese_rapide").reset_index()
    per_episodio.to_csv("riprese_per_episodio.csv", index=False, encoding="utf-8")
    print("\nRiprese rapide per episodio:")
    print(per_episodio)

    per_fazione = (riprese.groupby(["episodio", "fazione_che_riprende"]).size()
                   .rename("numero_riprese_rapide").reset_index()
                   .rename(columns={"fazione_che_riprende": "fazione"}))
    per_fazione.to_csv("riprese_per_fazione.csv", index=False, encoding="utf-8")
    print("\nRiprese rapide per fazione:")
    print(per_fazione)

    per_speaker = (riprese.groupby(["episodio", "fazione_che_riprende", "speaker_che_riprende"]).size()
                   .rename("numero_riprese_rapide").reset_index()
                   .rename(columns={"fazione_che_riprende": "fazione", "speaker_che_riprende": "speaker"}))
    per_speaker.to_csv("riprese_per_speaker.csv", index=False, encoding="utf-8")
    print("\nRiprese rapide per singolo partecipante:")
    print(per_speaker)

    grafico_riprese_per_fazione(per_fazione)
    print("\nGrafico salvato: grafico_riprese_per_fazione.png")


if __name__ == "__main__":
    main()