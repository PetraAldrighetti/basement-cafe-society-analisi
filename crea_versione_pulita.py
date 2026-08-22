import csv

file_dibattiti = ["dibattito1", "dibattito2", "dibattito3"]

for episodio in file_dibattiti:
    nome_input = f"{episodio}_unito.csv"
    with open(nome_input, "r", encoding="utf-8-sig") as f:
        righe = list(csv.DictReader(f))

    nome_output = f"{episodio}_pulito.txt"
    with open(nome_output, "w", encoding="utf-8") as f:
        for riga in righe:
            speaker = riga["speaker"].strip()
            tipo = riga["tipo"].strip()
            testo = riga["testo"].strip()
            f.write(f"[{tipo}] {speaker}: {testo}\n")

    print(f"Creato {nome_output} con {len(righe)} righe.")

print("Fatto!")