# collega_analisi.py
# Unisce i risultati del Blocco A (metriche linguistiche quantitative)
# e del Blocco B (strategie argomentative annotate dall'LLM), per
# verificare se le due analisi si confermano a vicenda: i turni con
# una certa strategia argomentativa hanno anche un profilo linguistico
# quantitativamente distinguibile?

import pandas as pd
import matplotlib.pyplot as plt

FILE_METRICHE = "metriche_per_turno.csv"
FILE_STRATEGIE = "strategie_per_turno.csv"
OUTPUT_UNITO = "collegato_per_turno.csv"
OUTPUT_RIEPILOGO = "riepilogo_per_strategia.csv"

CHIAVI_UNIONE = ["episodio", "segmento", "speaker"]

METRICHE_DA_CONFRONTARE = [
    "n_parole", "negazioni", "io", "noi",
    "connettivi_oppositivi", "intensificatori", "certezza", "incertezza",
]

INFO_METRICHE = {
    "n_parole": ("Lunghezza del turno (parole)", "Numero di parole del turno."),
    "negazioni": ("Negazioni ogni 100 parole", "'non/no/mai/...' ogni 100 parole del turno."),
    "io": ("\"Io\" ogni 100 parole", "Occorrenze di 'io' ogni 100 parole del turno."),
    "noi": ("\"Noi\" ogni 100 parole", "Occorrenze di 'noi' ogni 100 parole del turno."),
    "connettivi_oppositivi": ("Connettivi oppositivi ogni 100 parole", "'ma/però/invece/...' ogni 100 parole."),
    "intensificatori": ("Intensificatori ogni 100 parole", "'molto/assolutamente/...' ogni 100 parole."),
    "certezza": ("Marcatori di certezza ogni 100 parole", "'sicuramente/certamente/...' ogni 100 parole."),
    "incertezza": ("Marcatori di incertezza ogni 100 parole", "'forse/probabilmente/...' ogni 100 parole."),
}


def carica_e_unisci():
    """Carica i due CSV di Blocco A e B e li unisce turno per turno."""
    metriche = pd.read_csv(FILE_METRICHE)
    strategie = pd.read_csv(FILE_STRATEGIE)[CHIAVI_UNIONE + ["strategie"]]

    df = metriche.merge(strategie, on=CHIAVI_UNIONE, how="inner")
    # Tiene solo i turni che sono stati effettivamente classificati
    df = df.dropna(subset=["strategie"]).copy()
    return df


def esplodi_strategie(df):
    """Trasforma i turni con più strategie (es. 'X; Y') in righe separate,
    una per strategia, così un turno può contribuire a più categorie."""
    df = df.copy()
    df["strategia"] = df["strategie"].str.split("; ")
    df = df.explode("strategia")
    df["strategia"] = df["strategia"].str.strip()
    return df


def calcola_riepilogo(df_esploso):
    """Per ciascuna strategia, calcola la lunghezza media dei turni e la
    frequenza delle altre metriche, normalizzata ogni 100 parole."""
    righe = []
    for strategia, gruppo in df_esploso.groupby("strategia"):
        riga = {"strategia": strategia, "n_turni": len(gruppo)}
        totale_parole = gruppo["n_parole"].sum()
        for metrica in METRICHE_DA_CONFRONTARE:
            if metrica == "n_parole":
                riga[metrica] = gruppo["n_parole"].mean()
            else:
                riga[metrica] = gruppo[metrica].sum() / totale_parole * 100
        righe.append(riga)

    riepilogo = pd.DataFrame(righe).set_index("strategia")
    return riepilogo.sort_values("n_turni", ascending=False)


def grafico_per_strategia(riepilogo):
    """Un riquadro per metrica: barre orizzontali, una per strategia,
    ordinate dal valore più alto al più basso. Il numero di turni dietro
    ciascuna strategia è in etichetta, per valutare quanto è affidabile
    ciascuna media (poche osservazioni = media meno robusta)."""
    n_metriche = len(METRICHE_DA_CONFRONTARE)
    n_colonne = 2
    n_righe = -(-n_metriche // n_colonne)
    fig, assi = plt.subplots(n_righe, n_colonne, figsize=(14, 4.5 * n_righe))
    assi = assi.flatten()

    for ax, metrica in zip(assi, METRICHE_DA_CONFRONTARE):
        serie = riepilogo[metrica].sort_values(ascending=True)
        etichette = [
            f"{strategia} (n={int(riepilogo.loc[strategia, 'n_turni'])})"
            for strategia in serie.index
        ]

        barre = ax.barh(etichette, serie.values, color="steelblue")
        titolo, spiegazione = INFO_METRICHE.get(metrica, (metrica, ""))
        ax.set_title(titolo, fontsize=11, fontweight="bold")
        ax.set_xlabel(titolo, fontsize=8)
        ax.tick_params(axis="y", labelsize=8)

        for barra, valore in zip(barre, serie.values):
            ax.text(valore, barra.get_y() + barra.get_height() / 2,
                    f" {valore:.1f}", va="center", fontsize=7.5)

        ax.text(
            0.5, -0.22, spiegazione,
            transform=ax.transAxes, ha="center", va="top",
            fontsize=7, color="dimgray", wrap=True,
        )

    for ax_vuoto in assi[len(METRICHE_DA_CONFRONTARE):]:
        ax_vuoto.set_visible(False)

    fig.suptitle(
        "Metriche linguistiche per strategia argomentativa\n"
        "(n = numero di turni su cui si basa la media: valori con n basso sono meno affidabili)",
        fontsize=13, fontweight="bold", y=0.995,
    )
    fig.subplots_adjust(hspace=0.9, wspace=0.5, top=0.90, bottom=0.06)
    fig.savefig("grafico_per_strategia.png", dpi=150, bbox_inches="tight")


def main():
    df = carica_e_unisci()
    print(f"Turni con sia metriche che strategie disponibili: {len(df)}")

    df_esploso = esplodi_strategie(df)
    df_esploso.to_csv(OUTPUT_UNITO, index=False, encoding="utf-8")
    print(f"Salvato {OUTPUT_UNITO}")

    riepilogo = calcola_riepilogo(df_esploso)
    riepilogo.to_csv(OUTPUT_RIEPILOGO, encoding="utf-8")
    print(f"Salvato {OUTPUT_RIEPILOGO}")
    print(riepilogo)

    grafico_per_strategia(riepilogo)
    print("\nGrafico salvato: grafico_per_strategia.png")


if __name__ == "__main__":
    main()