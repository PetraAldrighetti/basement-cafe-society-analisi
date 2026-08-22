# analisi_linguistica.py
# Calcola metriche linguistiche sui turni di dibattito, confrontandole
# per tema, per fazione, e per singolo partecipante.

import re
import pandas as pd
import matplotlib.pyplot as plt

FILE_CSV = ["dibattito1_unito.csv", "dibattito2_unito.csv", "dibattito3_unito.csv"]
FILE_FAZIONI = "fazioni.csv"

NEGAZIONI = ["non", "no", "mai", "nessuno", "niente", "nulla", "neanche", "nemmeno", "né"]
CONNETTIVI_OPPOSITIVI = ["ma", "però", "invece", "tuttavia", "eppure"]
INTENSIFICATORI = ["molto", "moltissimo", "assolutamente", "totalmente", "completamente",
                    "veramente", "davvero", "decisamente", "estremamente"]
CERTEZZA = ["sicuramente", "certamente", "ovviamente", "chiaramente", "indubbiamente"]
INCERTEZZA = ["forse", "probabilmente", "magari", "penso", "credo", "sembra"]

# Etichette e brevi spiegazioni usate nei grafici
INFO_METRICHE = {
    "lunghezza_media_turno": (
        "Parole per turno (media)",
        "Un turno = un intervento continuo di una persona.\nEs. 70 = in media chi parla dice 70 parole prima di fermarsi.",
    ),
    "negazioni_per_100_parole": (
        "Negazioni ogni 100 parole",
        "Quante volte compaiono 'non/no/mai/...' ogni 100 parole pronunciate.",
    ),
    "io_per_100_parole": (
        "\"Io\" ogni 100 parole",
        "Quante volte compare il pronome 'io' ogni 100 parole pronunciate.",
    ),
    "noi_per_100_parole": (
        "\"Noi\" ogni 100 parole",
        "Quante volte compare il pronome 'noi' ogni 100 parole pronunciate.",
    ),
    "connettivi_per_100_parole": (
        "Connettivi oppositivi ogni 100 parole",
        "Quante volte compaiono 'ma/però/invece/...' ogni 100 parole pronunciate.",
    ),
    "intensificatori_per_100_parole": (
        "Intensificatori ogni 100 parole",
        "Quante volte compaiono 'molto/assolutamente/davvero/...' ogni 100 parole pronunciate.",
    ),
    "certezza_per_100_parole": (
        "Marcatori di certezza ogni 100 parole",
        "Quante volte compaiono 'sicuramente/certamente/ovviamente/...' ogni 100 parole pronunciate.",
    ),
    "incertezza_per_100_parole": (
        "Marcatori di incertezza ogni 100 parole",
        "Quante volte compaiono 'forse/probabilmente/penso/...' ogni 100 parole pronunciate.",
    ),
    "parole_totali": (
        "Parole totali pronunciate",
        "Quante parole in totale ha detto questo partecipante nell'intero dibattito.",
    ),
}

# Ordine delle metriche usate nel grafico per singolo partecipante
METRICHE_SPEAKER = [
    "parole_totali", "lunghezza_media_turno", "negazioni_per_100_parole",
    "io_per_100_parole", "noi_per_100_parole", "connettivi_per_100_parole",
    "intensificatori_per_100_parole", "certezza_per_100_parole", "incertezza_per_100_parole",
]


def carica_turni():
    """Legge i 3 CSV dei dibattiti, li unisce, e tiene solo i turni di tipo
    'dibattito'. Esclude inoltre i turni con speaker mancante: non essendo
    attribuibili a nessun partecipante, non è possibile collegarli a una
    fazione né analizzarli per speaker, quindi vengono tenuti fuori da
    ogni aggregazione fin da questo punto (i dati grezzi restano intatti
    nei file originali, solo esclusi da queste analisi)."""
    tabelle = [pd.read_csv(f) for f in FILE_CSV]
    df = pd.concat(tabelle, ignore_index=True)
    df = df[df["tipo"] == "dibattito"].copy()

    senza_speaker = df["speaker"].isna().sum()
    if senza_speaker:
        print(f"Esclusi {senza_speaker} turni con speaker non identificato (non attribuibili a nessuna fazione)")
    df = df[df["speaker"].notna()].copy()

    return df


def carica_fazioni():
    """Legge il file con le fazioni dei partecipanti."""
    return pd.read_csv(FILE_FAZIONI)


def conta_occorrenze(testo, lista_parole):
    """Conta quante volte compaiono, come parole intere, i termini della lista nel testo."""
    testo = testo.lower()
    totale = 0
    for parola in lista_parole:
        totale += len(re.findall(rf"\b{parola}\b", testo))
    return totale


def calcola_metriche_turno(testo):
    """Calcola le metriche di conteggio per un singolo turno di parola."""
    n_parole = len(testo.split())
    if n_parole == 0:
        n_parole = 1

    return pd.Series({
        "n_parole": n_parole,
        "negazioni": conta_occorrenze(testo, NEGAZIONI),
        "io": conta_occorrenze(testo, ["io"]),
        "noi": conta_occorrenze(testo, ["noi"]),
        "connettivi_oppositivi": conta_occorrenze(testo, CONNETTIVI_OPPOSITIVI),
        "intensificatori": conta_occorrenze(testo, INTENSIFICATORI),
        "certezza": conta_occorrenze(testo, CERTEZZA),
        "incertezza": conta_occorrenze(testo, INCERTEZZA),
    })


def _riepilogo_gruppo(g):
    """Calcola tutte le metriche normalizzate ogni 100 parole per un gruppo di turni."""
    return pd.Series({
        "lunghezza_media_turno": g["n_parole"].mean(),
        "negazioni_per_100_parole": g["negazioni"].sum() / g["n_parole"].sum() * 100,
        "io_per_100_parole": g["io"].sum() / g["n_parole"].sum() * 100,
        "noi_per_100_parole": g["noi"].sum() / g["n_parole"].sum() * 100,
        "connettivi_per_100_parole": g["connettivi_oppositivi"].sum() / g["n_parole"].sum() * 100,
        "intensificatori_per_100_parole": g["intensificatori"].sum() / g["n_parole"].sum() * 100,
        "certezza_per_100_parole": g["certezza"].sum() / g["n_parole"].sum() * 100,
        "incertezza_per_100_parole": g["incertezza"].sum() / g["n_parole"].sum() * 100,
    })


def aggrega_per_tema(df):
    """Aggrega le metriche per episodio (dibattito1/2/3)."""
    gruppi = df.groupby("episodio")
    return gruppi.apply(_riepilogo_gruppo, include_groups=False)


def aggrega_per_fazione(df, fazioni):
    """Aggrega le metriche per episodio e fazione."""
    df_con_fazione = df.merge(
        fazioni,
        left_on=["episodio", "speaker"],
        right_on=["dibattito", "partecipante"],
        how="left",
    )
    mancanti = df_con_fazione["fazione"].isna().sum()
    if mancanti:
        print(f"Attenzione: {mancanti} turni senza fazione corrispondente (controlla i nomi in fazioni.csv)")

    gruppi = df_con_fazione.groupby(["episodio", "fazione"])
    return gruppi.apply(_riepilogo_gruppo, include_groups=False)


def aggrega_per_speaker(df, fazioni):
    """Aggrega le metriche per singolo partecipante, dentro ciascun episodio.
    Serve per capire se la media di una fazione è rappresentativa di tutti
    i suoi membri, oppure trascinata da un solo speaker molto loquace o con
    uno stile particolare."""
    df_con_fazione = df.merge(
        fazioni,
        left_on=["episodio", "speaker"],
        right_on=["dibattito", "partecipante"],
        how="left",
    )
    gruppi = df_con_fazione.groupby(["episodio", "fazione", "speaker"])

    def riepilogo_speaker(g):
        base = _riepilogo_gruppo(g)
        base["n_turni"] = len(g)
        base["parole_totali"] = g["n_parole"].sum()
        return base

    return gruppi.apply(riepilogo_speaker, include_groups=False)


def grafico_per_tema(riepilogo):
    """Un riquadro per metrica, confrontando i 3 temi."""
    metriche = riepilogo.columns
    n_metriche = len(metriche)
    n_colonne = 3
    n_righe = -(-n_metriche // n_colonne)  # arrotonda per eccesso
    fig, assi = plt.subplots(n_righe, n_colonne, figsize=(16, 5.2 * n_righe))
    assi = assi.flatten()

    for ax, metrica in zip(assi, metriche):
        riepilogo[metrica].plot(kind="bar", ax=ax, color="steelblue")
        titolo, spiegazione = INFO_METRICHE.get(metrica, (metrica, ""))

        ax.set_title(titolo, fontsize=11, fontweight="bold")
        ax.set_xlabel("EPISODIO", fontsize=8, fontweight="bold")
        ax.set_ylabel(titolo.upper(), fontsize=8, fontweight="bold")
        ax.tick_params(axis="x", rotation=0)

        valore_massimo = riepilogo[metrica].max()
        ax.set_ylim(0, valore_massimo * 1.30)

        for contenitore in ax.containers:
            ax.bar_label(contenitore, fmt="%.1f", fontsize=9, padding=4)

        ax.text(
            0.5, -0.32, spiegazione,
            transform=ax.transAxes, ha="center", va="top",
            fontsize=7.5, color="dimgray", wrap=True,
        )

    for ax_vuoto in assi[len(metriche):]:
        ax_vuoto.set_visible(False)

    fig.suptitle(
        "Metriche linguistiche a confronto fra i 3 temi del dibattito",
        fontsize=15, fontweight="bold", y=0.995,
    )
    fig.subplots_adjust(hspace=0.85, wspace=0.4, top=0.94, bottom=0.06)
    fig.savefig("grafico_per_tema.png", dpi=150, bbox_inches="tight")


def grafico_per_fazione(riepilogo):
    """Un riquadro per metrica: per ciascun episodio mostra solo le 2 fazioni
    effettivamente presenti in quel dibattito."""
    metriche = riepilogo.columns
    episodi = riepilogo.index.get_level_values("episodio").unique()
    colori = ["steelblue", "darkorange"]

    n_metriche = len(metriche)
    n_colonne = 3
    n_righe = -(-n_metriche // n_colonne)
    fig, assi = plt.subplots(n_righe, n_colonne, figsize=(17, 6.5 * n_righe))
    assi = assi.flatten()

    for ax, metrica in zip(assi, metriche):
        posizione_x = 0
        posizioni_barre, etichette_barre = [], []
        centri_gruppi, etichette_gruppi = [], []
        valore_massimo = riepilogo[metrica].max()

        for episodio in episodi:
            sotto_serie = riepilogo.loc[episodio, metrica]
            inizio_gruppo = posizione_x

            for i, (fazione, valore) in enumerate(sotto_serie.items()):
                ax.bar(posizione_x, valore, color=colori[i % 2], width=0.8)
                ax.text(posizione_x, valore + valore_massimo * 0.03, f"{valore:.1f}",
                        ha="center", va="bottom", fontsize=8)
                posizioni_barre.append(posizione_x)
                etichette_barre.append(fazione)
                posizione_x += 1

            centri_gruppi.append((inizio_gruppo + posizione_x - 1) / 2)
            etichette_gruppi.append(episodio)
            posizione_x += 1

        titolo, spiegazione = INFO_METRICHE.get(metrica, (metrica, ""))
        ax.set_title(titolo, fontsize=11, fontweight="bold")
        ax.set_ylabel(titolo.upper(), fontsize=8, fontweight="bold")
        ax.set_ylim(0, valore_massimo * 1.30)
        ax.set_xlim(-0.7, posizione_x - 0.3)

        ax.set_xticks(posizioni_barre)
        ax.set_xticklabels(etichette_barre, fontsize=7, rotation=25, ha="right", rotation_mode="anchor")
        ax.tick_params(axis="x", length=0)

        asse_episodi = ax.secondary_xaxis(-0.28)
        asse_episodi.set_xticks(centri_gruppi)
        asse_episodi.set_xticklabels(etichette_gruppi, fontsize=9, fontweight="bold")
        asse_episodi.tick_params(length=0)
        asse_episodi.spines["bottom"].set_visible(False)

        ax.text(
            0.5, -0.48, spiegazione,
            transform=ax.transAxes, ha="center", va="top",
            fontsize=7.5, color="dimgray", wrap=True,
        )

    for ax_vuoto in assi[len(metriche):]:
        ax_vuoto.set_visible(False)

    fig.suptitle(
        "Metriche linguistiche a confronto fra le fazioni, dentro ciascun dibattito",
        fontsize=15, fontweight="bold", y=0.995,
    )
    fig.subplots_adjust(hspace=1.15, wspace=0.4, top=0.94, bottom=0.06)
    fig.savefig("grafico_per_fazione.png", dpi=150, bbox_inches="tight")


def grafico_per_speaker(riepilogo_speaker):
    """Un file per episodio, con un riquadro per metrica: mostra ogni singolo
    partecipante (colorato per fazione), con una linea tratteggiata che
    indica la media semplice della sua fazione, per capire chi trascina
    la media verso l'alto o verso il basso."""
    palette = ["steelblue", "darkorange", "seagreen", "firebrick"]
    episodi = riepilogo_speaker.index.get_level_values("episodio").unique()

    n_metriche = len(METRICHE_SPEAKER)
    n_colonne = 3
    n_righe = -(-n_metriche // n_colonne)

    for episodio in episodi:
        sotto_episodio = riepilogo_speaker.loc[episodio]  # indice: fazione, speaker
        fazioni_presenti = sotto_episodio.index.get_level_values("fazione").unique()
        mappa_colori = {faz: palette[i % len(palette)] for i, faz in enumerate(fazioni_presenti)}

        fig, assi = plt.subplots(n_righe, n_colonne, figsize=(18, 6.5 * n_righe))
        assi = assi.flatten()

        for ax, metrica in zip(assi, METRICHE_SPEAKER):
            posizione_x = 0
            posizioni_barre, etichette_barre, valori_barre, colori_barre = [], [], [], []
            centri_gruppi, etichette_gruppi = [], []
            valore_massimo = sotto_episodio[metrica].max()

            for fazione in fazioni_presenti:
                sotto_fazione = sotto_episodio.xs(fazione, level="fazione")
                inizio_gruppo = posizione_x
                valori_fazione = []

                for speaker, valore in sotto_fazione[metrica].items():
                    posizioni_barre.append(posizione_x)
                    etichette_barre.append(speaker)
                    valori_barre.append(valore)
                    colori_barre.append(mappa_colori[fazione])
                    valori_fazione.append(valore)
                    posizione_x += 1

                # media semplice (non pesata) dei partecipanti di questa fazione
                media_fazione = sum(valori_fazione) / len(valori_fazione)
                ax.hlines(media_fazione, inizio_gruppo - 0.4, posizione_x - 1 + 0.4,
                           colors=mappa_colori[fazione], linestyles="dashed", linewidth=1.3)

                centri_gruppi.append((inizio_gruppo + posizione_x - 1) / 2)
                etichette_gruppi.append(fazione)
                posizione_x += 1

            ax.bar(posizioni_barre, valori_barre, color=colori_barre, width=0.8)
            for x, v in zip(posizioni_barre, valori_barre):
                ax.text(x, v + valore_massimo * 0.03, f"{v:.1f}", ha="center", fontsize=7)

            titolo, spiegazione = INFO_METRICHE.get(metrica, (metrica, ""))
            ax.set_title(titolo, fontsize=10, fontweight="bold")
            ax.set_ylabel(titolo.upper(), fontsize=7.5, fontweight="bold")
            ax.set_ylim(0, valore_massimo * 1.30)
            ax.set_xlim(-0.7, posizione_x - 0.3)

            ax.set_xticks(posizioni_barre)
            ax.set_xticklabels(etichette_barre, fontsize=6.5, rotation=35, ha="right", rotation_mode="anchor")
            ax.tick_params(axis="x", length=0)

            asse_fazioni = ax.secondary_xaxis(-0.32)
            asse_fazioni.set_xticks(centri_gruppi)
            asse_fazioni.set_xticklabels(etichette_gruppi, fontsize=8, fontweight="bold")
            asse_fazioni.tick_params(length=0)
            asse_fazioni.spines["bottom"].set_visible(False)

            ax.text(
                0.5, -0.52, spiegazione,
                transform=ax.transAxes, ha="center", va="top",
                fontsize=6.5, color="dimgray", wrap=True,
            )

        for ax_vuoto in assi[len(METRICHE_SPEAKER):]:
            ax_vuoto.set_visible(False)

        fig.suptitle(
            f"Metriche per singolo partecipante — {episodio}\n(linea tratteggiata = media semplice della fazione)",
            fontsize=14, fontweight="bold", y=0.995,
        )
        fig.subplots_adjust(hspace=1.2, wspace=0.4, top=0.90, bottom=0.06)
        fig.savefig(f"grafico_per_speaker_{episodio}.png", dpi=150, bbox_inches="tight")


def main():
    df = carica_turni()
    fazioni = carica_fazioni()

    metriche_turno = df["testo"].apply(calcola_metriche_turno)
    df = pd.concat([df, metriche_turno], axis=1)

    df.to_csv("metriche_per_turno.csv", index=False, encoding="utf-8")
    print(f"Salvato metriche_per_turno.csv ({len(df)} turni analizzati)")

    riepilogo_tema = aggrega_per_tema(df)
    riepilogo_tema.to_csv("riepilogo_per_tema.csv", encoding="utf-8")
    print("Salvato riepilogo_per_tema.csv")

    riepilogo_fazione = aggrega_per_fazione(df, fazioni)
    riepilogo_fazione.to_csv("riepilogo_per_fazione.csv", encoding="utf-8")
    print("Salvato riepilogo_per_fazione.csv")

    riepilogo_speaker = aggrega_per_speaker(df, fazioni)
    riepilogo_speaker.to_csv("riepilogo_per_speaker.csv", encoding="utf-8")
    print("Salvato riepilogo_per_speaker.csv")
    print(riepilogo_speaker)

    grafico_per_tema(riepilogo_tema)
    grafico_per_fazione(riepilogo_fazione)
    grafico_per_speaker(riepilogo_speaker)
    print("\nGrafici salvati: grafico_per_tema.png, grafico_per_fazione.png, "
          "grafico_per_speaker_dibattito1.png, _dibattito2.png, _dibattito3.png")


if __name__ == "__main__":
    main()