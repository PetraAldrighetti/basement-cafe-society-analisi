# riepilogo_classificazione.py
# Riassume i risultati dell'esperimento di classificazione cieca, con
# quattro grafici pensati per non nascondere quanto pochi siano i dati
# (24 partecipanti, 4 errori): niente barre o boxplot che diano
# un'impressione di robustezza statistica superiore a quella reale.
# Ogni punto è un partecipante reale, con la sua sigla anonima (A, B,
# C...) scritta in bianco dentro il pallino, per poter identificare
# chi è chi durante la discussione.

import pandas as pd
import matplotlib.pyplot as plt

FILE_INPUT = "classificazione_cieca.csv"
OUTPUT_RIEPILOGO = "riepilogo_per_episodio_blocco_c.csv"

VERDE = "#2E7D4F"
ROSSO = "#B03A2E"
DIMENSIONE_PALLINO = 320


def carica_dati():
    """Legge i risultati della classificazione cieca e aggiunge la
    colonna 'decisivita': distanza del punteggio 1-9 dal centro
    ambiguo (5), su una scala 0 (ambiguo) - 4 (nettamente schierato)."""
    df = pd.read_csv(FILE_INPUT)
    df["decisivita"] = (df["nettezza_1_9"] - 5).abs()
    return df


def tabella_per_episodio(df):
    """Calcola accuracy e statistiche descrittive per ciascun episodio."""
    righe = []
    for episodio, gruppo in df.groupby("episodio"):
        righe.append({
            "episodio": episodio,
            "tema": gruppo["tema"].iloc[0],
            "n_partecipanti": len(gruppo),
            "n_corretti": gruppo["corretto"].sum(),
            "accuracy": gruppo["corretto"].mean() * 100,
            "parole_medie": gruppo["n_parole"].mean(),
            "decisivita_media": gruppo["decisivita"].mean(),
        })
    return pd.DataFrame(righe).set_index("episodio")


def _sigla(etichetta_anonima):
    """Estrae solo la lettera dalla sigla completa ('Partecipante A' -> 'A')."""
    return etichetta_anonima.replace("Partecipante ", "")


def _stagger_valori_vicini(valori, soglia):
    """Raggruppa i valori troppo vicini fra loro (entro 'soglia') e
    restituisce, per ciascun indice originale, un piccolo scarto
    verticale da applicare, così i punti quasi coincidenti non si
    sovrappongono. Punti isolati ricevono scarto zero."""
    ordine = sorted(range(len(valori)), key=lambda i: valori[i])
    scarti = [0.0] * len(valori)

    gruppo = []
    valore_precedente = None
    for indice in ordine:
        valore = valori[indice]
        if valore_precedente is not None and abs(valore - valore_precedente) <= soglia:
            gruppo.append(indice)
        else:
            _assegna_scarti(gruppo, scarti)
            gruppo = [indice]
        valore_precedente = valore
    _assegna_scarti(gruppo, scarti)

    return scarti


def _assegna_scarti(gruppo, scarti):
    """Assegna scarti verticali simmetrici attorno a zero a un gruppo di
    punti vicini (usata da _stagger_valori_vicini)."""
    n = len(gruppo)
    if n <= 1:
        return
    passo = 0.13
    for posizione, indice in enumerate(gruppo):
        scarti[indice] = (posizione - (n - 1) / 2) * passo


def _pallino_con_lettera(ax, x, y, sigla, colore):
    """Disegna un pallino colorato con la sigla del partecipante scritta
    in bianco al centro. Funzione condivisa da tutti i grafici, per
    uno stile visivo uniforme in tutto il Blocco C."""
    ax.scatter(x, y, color=colore, s=DIMENSIONE_PALLINO, alpha=0.9,
               edgecolors="white", linewidths=1.3, zorder=3)
    ax.text(x, y, sigla, ha="center", va="center", fontsize=9,
            fontweight="bold", color="white", zorder=4)


def grafico_accuracy_per_episodio(df):
    """Dot plot per episodio: ogni partecipante è un pallino etichettato,
    impilato in due colonne (corretto/sbagliato) dentro ciascun episodio."""
    episodi = sorted(df["episodio"].unique())
    x_episodio = {ep: i * 1.9 for i, ep in enumerate(episodi)}
    offset_colonna = 0.32

    fig, ax = plt.subplots(figsize=(10, 7))

    for ep in episodi:
        gruppo = df[df["episodio"] == ep]
        corretti = gruppo[gruppo["corretto"]].reset_index(drop=True)
        sbagliati = gruppo[~gruppo["corretto"]].reset_index(drop=True)
        x0 = x_episodio[ep]

        for i, riga in corretti.iterrows():
            _pallino_con_lettera(ax, x0 - offset_colonna, i + 1, _sigla(riga["etichetta_anonima"]), VERDE)
        for i, riga in sbagliati.iterrows():
            _pallino_con_lettera(ax, x0 + offset_colonna, i + 1, _sigla(riga["etichetta_anonima"]), ROSSO)

        ax.text(x0 - offset_colonna, len(corretti) + 0.8, str(len(corretti)),
                ha="center", fontsize=11, fontweight="bold", color=VERDE)
        ax.text(x0 + offset_colonna, len(sbagliati) + 0.8, str(len(sbagliati)),
                ha="center", fontsize=11, fontweight="bold", color=ROSSO)

    ax.set_xticks(list(x_episodio.values()))
    ax.set_xticklabels(episodi, fontsize=11)
    ax.set_xlim(-0.95, max(x_episodio.values()) + 0.95)
    ax.set_ylim(0, 9.4)
    ax.set_ylabel("Numero di partecipanti (impilati)", fontsize=10, fontweight="bold")
    ax.set_title("Classificazione cieca: esito per episodio, partecipante per partecipante",
                 fontsize=13, fontweight="bold", pad=14)

    ax.scatter([], [], color=VERDE, s=200, label="Corretto")
    ax.scatter([], [], color=ROSSO, s=200, label="Sbagliato")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.10), ncol=2, fontsize=9.5, frameon=False)

    fig.subplots_adjust(bottom=0.18, top=0.90)
    fig.savefig("grafico_accuracy_per_episodio.png", dpi=150)


def _strip_plot(df, colonna_valore, etichetta_asse_x, titolo, sottotitolo, nome_file,
                 linea_riferimento=None, etichetta_riferimento=None, soglia_stagger=None):
    """Grafico a punti su due righe (Corretta/Errata), con la sigla
    anonima scritta in bianco dentro ciascun pallino. Quando più
    partecipanti hanno un valore molto simile, vengono dispersi
    leggermente in verticale per restare leggibili."""
    corretti = df[df["corretto"]].reset_index(drop=True)
    sbagliati = df[~df["corretto"]].reset_index(drop=True)

    if soglia_stagger is None:
        intervallo = df[colonna_valore].max() - df[colonna_valore].min()
        soglia_stagger = intervallo * 0.03 if intervallo > 0 else 0.1

    fig, ax = plt.subplots(figsize=(11, 6.5))

    for gruppo, y_base, colore in [(corretti, 1, VERDE), (sbagliati, 0, ROSSO)]:
        valori = gruppo[colonna_valore].tolist()
        scarti = _stagger_valori_vicini(valori, soglia_stagger)
        for (_, riga), scarto in zip(gruppo.iterrows(), scarti):
            _pallino_con_lettera(ax, riga[colonna_valore], y_base + scarto,
                                  _sigla(riga["etichetta_anonima"]), colore)

    media_corretti = corretti[colonna_valore].mean()
    media_sbagliati = sbagliati[colonna_valore].mean()
    ax.axvline(media_corretti, color=VERDE, linestyle="--", linewidth=1.3, alpha=0.6, zorder=2)
    ax.axvline(media_sbagliati, color=ROSSO, linestyle="--", linewidth=1.3, alpha=0.6, zorder=2)

    if linea_riferimento is not None:
        ax.axvline(linea_riferimento, color="gray", linestyle=":", linewidth=1.2, zorder=1)
        ax.text(linea_riferimento, 1.5, etichetta_riferimento, ha="center", fontsize=8.5, color="dimgray")

    ax.set_yticks([0, 1])
    ax.set_yticklabels(["Errata", "Corretta"], fontsize=11)
    ax.set_ylim(-0.6, 1.75)
    ax.set_xlabel(etichetta_asse_x, fontsize=10.5, fontweight="bold")
    ax.set_title(titolo, fontsize=13.5, fontweight="bold", pad=14)

    ax.scatter([], [], color=VERDE, s=150, label=f"Corrette (n={len(corretti)}, media {media_corretti:.1f})")
    ax.scatter([], [], color=ROSSO, s=150, label=f"Sbagliate (n={len(sbagliati)}, media {media_sbagliati:.1f})")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=2, fontsize=9, frameon=False)

    fig.subplots_adjust(bottom=0.32, top=0.87, left=0.12, right=0.96)
    fig.text(0.5, 0.03, sottotitolo, ha="center", fontsize=8.5, color="dimgray", wrap=True)
    fig.savefig(nome_file, dpi=150)


def grafico_decisivita_vs_correttezza(df):
    _strip_plot(
        df, colonna_valore="decisivita",
        etichetta_asse_x="Distanza dal punto neutro (0 = ambiguo, 4 = nettamente schierato)",
        titolo="Nettezza del linguaggio: previsioni corrette vs sbagliate",
        sottotitolo="Ogni pallino è un partecipante (lettera = sigla anonima usata nell'esperimento). "
                     "Le linee tratteggiate indicano la media di ciascun gruppo.",
        nome_file="grafico_decisivita_vs_correttezza.png",
        linea_riferimento=0, etichetta_riferimento="0 = ambiguo",
        soglia_stagger=0.4,
    )


def grafico_parole_vs_correttezza(df):
    _strip_plot(
        df, colonna_valore="n_parole",
        etichetta_asse_x="Numero di parole pronunciate",
        titolo="Quantità di testo disponibile: previsioni corrette vs sbagliate",
        sottotitolo="Ogni pallino è un partecipante (lettera = sigla anonima usata nell'esperimento). "
                     "Le linee tratteggiate indicano la media di ciascun gruppo.",
        nome_file="grafico_parole_vs_correttezza.png",
    )


def grafico_esplorativo_combinato(df):
    """Grafico esplorativo finale: incrocia decisività e quantità di
    testo in un solo scatter, con la sigla dentro ciascun pallino, per
    vedere se l'accuratezza dipende più dall'una, dall'altra, o dalla
    loro combinazione."""
    fig, ax = plt.subplots(figsize=(10, 8))

    for corretto, colore in [(True, VERDE), (False, ROSSO)]:
        gruppo = df[df["corretto"] == corretto]
        for _, riga in gruppo.iterrows():
            _pallino_con_lettera(ax, riga["decisivita"], riga["n_parole"],
                                  _sigla(riga["etichetta_anonima"]), colore)

    ax.set_xlabel("Decisività del linguaggio (0 = ambiguo, 4 = nettamente schierato)",
                  fontsize=10.5, fontweight="bold")
    ax.set_ylabel("Numero di parole pronunciate", fontsize=10.5, fontweight="bold")
    ax.set_title("Grafico esplorativo: decisività e quantità di testo insieme",
                 fontsize=13.5, fontweight="bold", pad=14)

    ax.scatter([], [], color=VERDE, s=200, label="Corretto")
    ax.scatter([], [], color=ROSSO, s=200, label="Sbagliato")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, fontsize=9.5, frameon=False)

    fig.subplots_adjust(bottom=0.22, top=0.90, left=0.12, right=0.95)
    fig.text(
        0.5, 0.03,
        "Ogni pallino è un partecipante (lettera = sigla anonima). Permette di vedere se l'accuratezza dipende "
        "dalla nettezza del linguaggio, dalla quantità di testo, o dalla loro combinazione.",
        ha="center", fontsize=8.5, color="dimgray", wrap=True,
    )
    fig.savefig("grafico_esplorativo_decisivita_parole.png", dpi=150)


def main():
    df = carica_dati()

    riepilogo = tabella_per_episodio(df)
    riepilogo.to_csv(OUTPUT_RIEPILOGO, encoding="utf-8")
    print("Riepilogo per episodio:")
    print(riepilogo[["n_partecipanti", "n_corretti", "accuracy", "parole_medie", "decisivita_media"]])

    accuracy_totale = df["corretto"].mean() * 100
    print(f"\nAccuracy complessiva: {df['corretto'].sum()}/{len(df)} ({accuracy_totale:.1f}%)")

    grafico_accuracy_per_episodio(df)
    grafico_decisivita_vs_correttezza(df)
    grafico_parole_vs_correttezza(df)
    grafico_esplorativo_combinato(df)
    print("\nGrafici salvati: grafico_accuracy_per_episodio.png, "
          "grafico_decisivita_vs_correttezza.png, grafico_parole_vs_correttezza.png, "
          "grafico_esplorativo_decisivita_parole.png")


if __name__ == "__main__":
    main()