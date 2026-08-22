import csv

file_dibattiti = ["dibattito1", "dibattito2", "dibattito3"]

for episodio in file_dibattiti:
    nome_input = f"{episodio}.csv"
    with open(nome_input, "r", encoding="utf-8-sig") as f:
        contenuto = f.read()

    # capisce da solo se il separatore è virgola o punto e virgola
    separatore = ";" if contenuto.count(";") > contenuto.count(",") else ","

    with open(nome_input, "r", encoding="utf-8-sig") as f:
        righe = list(csv.DictReader(f, delimiter=separatore))

    righe_unite = []
    for riga in righe:
        if (righe_unite
            and righe_unite[-1]["speaker"] == riga["speaker"]
            and righe_unite[-1]["tipo"] == riga["tipo"]):
            righe_unite[-1]["fine"] = riga["fine"]
            righe_unite[-1]["testo"] += " " + riga["testo"]
        else:
            righe_unite.append(dict(riga))

    for i, riga in enumerate(righe_unite, start=1):
        riga["segmento"] = i

    nome_output = f"{episodio}_unito.csv"
    with open(nome_output, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["episodio", "segmento", "inizio", "fine", "speaker", "tipo", "testo"], extrasaction="ignore")
        writer.writeheader()
        writer.writerows(righe_unite)

    print(f"Creato {nome_output}: {len(righe)} segmenti originali -> {len(righe_unite)} turni uniti")

print("Fatto!")