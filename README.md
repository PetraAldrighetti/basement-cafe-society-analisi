# Riconoscere lo schieramento dal linguaggio

### Un'analisi linguistica e computazionale di *Basement Café Society*

Progetto finale del corso **Tecnologie dei dati e del linguaggio** (Prof. Alfio Ferrara).
Autrice: Petra Aldrighetti

---

## Domanda di ricerca

In che modo il tema di un dibattito si associa a variazioni linguistiche e argomentative, e quanto lo schieramento di un partecipante è riconoscibile dal solo linguaggio usato, anche senza conoscerlo in anticipo?

## Corpus

Tre episodi del format *Basement Café Society* (Raffaele Giuliani): un macro-tema iniziale, otto partecipanti divisi in due fazioni (4 contro 4), domande secondarie collegate. Il voto del pubblico non è oggetto di analisi.

| Episodio | Tema | Fazioni |
|---|---|---|
| dibattito1 | Servono più libertà o più regole? | più regole / meno regole |
| dibattito2 | Cultura woke: non si può più dire niente? | favorevole / contrario |
| dibattito3 | Con l'impegno si ottiene tutto? | d'accordo / in disaccordo |

## Metodo in sintesi

1. **Preparazione dei dati.** Audio dei tre episodi, trascrizione con `faster-whisper` (modello "medium"), annotazione manuale di `speaker` e `tipo` di intervento (dibattito / introduzione / moderatore / istruzioni al pubblico), unione dei turni consecutivi dello stesso speaker. Intercalari e ripetizioni sono stati mantenuti di proposito.
2. **Due dataset separati.** I CSV linguistici non contengono mai lo schieramento. Lo schieramento reale sta solo in `fazioni.csv`, usato come verità di riferimento e mai fornito al modello.
3. **Blocco A: analisi linguistica quantitativa (solo Python).** Lunghezza dei turni, negazioni, "io"/"noi", connettivi oppositivi, intensificatori, marcatori di certezza e incertezza, normalizzati ogni 100 parole. Confronto per tema, per fazione e per singolo partecipante. In più, una stima delle riprese rapide di parola, da leggere come proxy del cambio turno e non come misura di vera sovrapposizione audio.
4. **Blocco B: strategie argomentative (LLM via API).** Ogni turno di almeno 12 parole è classificato da Claude con una o due strategie scelte da una lista fissa. Python conta e confronta le frequenze.
5. **Blocco C: classificazione cieca dello schieramento (LLM via API).** Per ciascuno dei 24 partecipanti, i turni sono uniti e anonimizzati ("Partecipante A", "B", ...). Claude prevede la posizione dal solo linguaggio e assegna un punteggio di nettezza da 1 a 9, con una breve motivazione. Solo dopo, la previsione è confrontata con `fazioni.csv`.
6. **Verifiche aggiuntive.** Confronto fra strategie argomentative ed errori del Blocco C; confronto esplorativo fra le motivazioni del modello e le metriche del Blocco A.

## Risultati principali

- **Accuratezza della classificazione cieca: 20/24 (83,3%).** Per episodio: dibattito1 5/8 (62,5%), dibattito2 7/8 (87,5%), dibattito3 8/8 (100%).
- Il dibattito3 ha turni più brevi (45,4 parole in media contro 74,8 e 65,5) e più connettivi oppositivi (1,82 ogni 100 parole contro circa 1,1): uno scambio più serrato, anche il più riconoscibile per il modello.
- Tre dei quattro errori sono nel dibattito1 (fazione "meno regole" scambiata per "più regole", nettezza 7 in tutti e tre); il quarto è nel dibattito2 con nettezza massima.
- La quantità di testo non spiega gli errori: la media di parole è più alta nei casi sbagliati (circa 1011) che in quelli corretti (circa 830).
- L'ipotesi iniziale sulla concessione non è confermata in modo netto sull'intero corpus (18,3% dei turni negli errori contro 15,9% nei corretti). I segnali più forti riguardano "esperienza personale" (42,2% contro 16,6%) e "generalizzazione" (28,6% contro 11,7%).

Il campione è piccolo (24 partecipanti, 4 errori): i pattern vanno letti come ipotesi, non come conclusioni statistiche generali.

## Struttura del repository

Tutti i file sono nella cartella principale. Gli script, nell'ordine in cui vanno eseguiti:

| Fase | Script | Cosa fa | Output principali |
|---|---|---|---|
| Dati | `scarica_audio.py` | Scarica l'audio dei 3 episodi (`yt-dlp`) | file `.mp3` (non inclusi) |
| Dati | `trascrivi.py` | Trascrive l'audio con `faster-whisper` | `dibattito1.txt`, `dibattito2.txt`, `dibattito3.txt` |
| Dati | `crea_csv.py` | Converte le trascrizioni in CSV con timestamp | CSV da annotare a mano |
| Dati | *(manuale)* | Annotazione di `speaker` e `tipo` | `dibattito1.csv`, `dibattito2.csv`, `dibattito3.csv` |
| Dati | `unisci_turni.py` | Unisce i turni consecutivi dello stesso speaker | `dibattitoN_unito.csv` |
| Dati | `crea_versione_pulita.py` | Versione leggibile "[tipo] Speaker: testo" | `dibattitoN_pulito.txt` |
| A | `analisi_linguistica.py` | Metriche per turno, tema, fazione, speaker | `metriche_per_turno.csv`, `riepilogo_per_*.csv`, `grafico_per_tema.png`, `grafico_per_fazione.png`, `grafico_per_speaker_dibattitoN.png` |
| A | `interruzioni.py` | Riprese rapide di parola (proxy) | `riprese_*.csv`, `grafico_riprese_per_fazione.png` |
| B | `annota_strategie.py` | Annota le strategie argomentative (API) | `strategie_per_turno.csv` |
| B | `collega_analisi.py` | Collega strategie e metriche del Blocco A | `collegato_per_turno.csv`, `riepilogo_per_strategia.csv`, `grafico_per_strategia.png` |
| C | `classificazione_cieca.py` | Classificazione cieca dello schieramento (API) | `classificazione_cieca.csv` |
| C | `riepilogo_classificazione.py` | Riepilogo ed esiti per episodio | `riepilogo_per_episodio_blocco_c.csv`, `grafico_accuracy_per_episodio.png`, `grafico_decisivita_vs_correttezza.png`, `grafico_parole_vs_correttezza.png`, `grafico_esplorativo_decisivita_parole.png` |
| Verifiche | `confronta_errori_strategie.py` | Strategie argomentative negli errori del Blocco C | `confronto_errori_strategie.csv` |
| Verifiche | `confronta_motivazioni_metriche.py` | Motivazioni del modello contro metriche reali (esplorativo) | `confronto_motivazioni_metriche.csv` |
| Report | `componi_report.py` | Compone il report finale | `report.html` |

Altri file: `fazioni.csv` (schieramento reale dei partecipanti), `diario_progetto.md` (diario metodologico completo), `report.html` (report di sintesi con tutti i grafici).

## Come riprodurre l'analisi

**Requisiti.** Python 3.12 o successivo (per la trascrizione è stata usata Python 3.12), `ffmpeg` installato, una chiave API di Anthropic.

```
pip install pandas matplotlib anthropic python-dotenv yt-dlp faster-whisper
```

**Chiave API.** Crea nella cartella del progetto un file `.env` con una sola riga:

```
ANTHROPIC_API_KEY=la-tua-chiave
```

Il file `.env` non è incluso nel repository e non va mai caricato online. Il costo complessivo delle chiamate API per il progetto è contenuto (ordine di grandezza: meno di un euro). Il modello usato è indicato nella costante `MODELLO` in cima a `annota_strategie.py` e `classificazione_cieca.py`.

**Note sulla riproduzione.**

- I file audio non sono inclusi (troppo pesanti). `scarica_audio.py` contiene gli indirizzi degli episodi e li riscarica.
- L'annotazione di `speaker` e `tipo` è stata fatta a mano guardando i video e non è automatizzabile. I CSV annotati (`dibattito1.csv`, `dibattito2.csv`, `dibattito3.csv`) sono nel repository: si può quindi ripartire direttamente da `unisci_turni.py`.
- Le risposte di un modello linguistico possono variare leggermente da un'esecuzione all'altra: rilanciando i Blocchi B e C i numeri potrebbero non coincidere esattamente con quelli riportati.

**Ordine di esecuzione:** quello della tabella sopra, dall'alto verso il basso. Ogni script legge i file prodotti dai precedenti.

## Documentazione

- `diario_progetto.md`: decisioni metodologiche, risultati, limiti, verifiche.
- `report.html`: sintesi con tutti i grafici (si apre con doppio clic nel browser).

## Limiti dichiarati

- Campione ridotto (24 partecipanti, 4 errori di classificazione).
- Whisper non rileva sovrapposizioni audio reali: le metriche sulle riprese di parola sono un proxy, non una misura certa di interruzione.
- Il modello ha una propria interpretazione del linguaggio, non un accesso diretto all'intenzione di chi parla.
- Il confronto fra motivazioni del modello e metriche quantitative è esplorativo (8 casi confrontabili su 24).

## Dichiarazione sull'uso dell'IA

Parti di questo progetto sono state sviluppate con l'assistenza di Claude (Anthropic). L'IA è stata utilizzata per la scrittura assistita del codice Python, per l'estrazione qualitativa via API (annotazione delle strategie argomentative e classificazione cieca dello schieramento) e per il supporto nella strutturazione dell'analisi. Tutti gli script sono stati eseguiti e il loro output ispezionato criticamente; le decisioni metodologiche (separazione dei dataset, soglie di filtro, criteri di anonimizzazione) sono state prese e motivate dall'autrice, che si assume la piena responsabilità per il contenuto finale, la sua accuratezza e la sua integrità.
