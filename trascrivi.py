from faster_whisper import WhisperModel

# Carica il modello Whisper (la prima volta lo scarica da internet, ci vuole un po')
model = WhisperModel("medium", device="cpu", compute_type="int8")

file_audio = ["dibattito1.mp3", "dibattito2.mp3", "dibattito3.mp3"]

for nome_file in file_audio:
    print(f"Trascrivo {nome_file}...")
    segments, info = model.transcribe(nome_file, language="it")

    nome_output = nome_file.replace(".mp3", ".txt")
    with open(nome_output, "w", encoding="utf-8") as f:
        for segment in segments:
            riga = f"[{segment.start:.1f}s -> {segment.end:.1f}s] {segment.text.strip()}\n"
            f.write(riga)
            print(riga, end="")

    print(f"  fatto: {nome_output}\n")

print("Tutte le trascrizioni sono completate!")