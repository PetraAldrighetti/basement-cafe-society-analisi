import csv
import re

file_audio = ["dibattito1", "dibattito2", "dibattito3"]

# Regex per leggere righe tipo: [123.4s -> 125.6s] testo qui
pattern = re.compile(r"\[(\d+\.?\d*)s -> (\d+\.?\d*)s\]\s*(.*)")

for episodio in file_audio:
    nome_file = f"{episodio}.txt"
    with open(nome_file, "r", encoding="utf-8") as f:
        righe = f.readlines()

    righe_csv = []
    numero_segmento = 1
    for riga in righe:
        match = pattern.match(riga.strip())
        if match:
            inizio, fine, testo = match.groups()
            righe_csv.append({
                "episodio": episodio,
                "segmento": numero_segmento,
                "inizio": inizio,
                "fine": fine,
                "speaker": "",   # da compilare a mano
                "tipo": "",      # da compilare a mano
                "testo": testo
            })
            numero_segmento += 1

    nome_csv = f"{episodio}.csv"
    with open(nome_csv, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["episodio", "segmento", "inizio", "fine", "speaker", "tipo", "testo"])
        writer.writeheader()
        writer.writerows(righe_csv)

    print(f"Creato {nome_csv} con {len(righe_csv)} righe.")

print("Tutti i CSV sono stati creati.")
