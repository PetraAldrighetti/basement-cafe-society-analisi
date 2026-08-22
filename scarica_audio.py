# scarica_audio.py
# Scarica solo la traccia audio dei video, in formato mp3,
# da usare poi come input per Buzz/Whisper.

import yt_dlp

VIDEO = [
    {"url": "https://youtu.be/0wKxf9xTDRQ", "nome": "dibattito1"},
    {"url": "https://youtu.be/smzq6Jq0s2s", "nome": "dibattito2"},
    {"url": "https://youtu.be/Jkw7lEOTfhw", "nome": "dibattito3"},
]


def scarica_audio(url, nome_output):
    """Scarica solo l'audio di un video YouTube in formato mp3."""
    opzioni = {
        "format": "bestaudio/best",
        "outtmpl": f"{nome_output}.%(ext)s",
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }],
    }
    with yt_dlp.YoutubeDL(opzioni) as ydl:
        ydl.download([url])


def main():
    for video in VIDEO:
        print(f"Scarico audio di {video['nome']}...")
        scarica_audio(video["url"], video["nome"])
        print(f"  fatto: {video['nome']}.mp3")


if __name__ == "__main__":
    main()
    