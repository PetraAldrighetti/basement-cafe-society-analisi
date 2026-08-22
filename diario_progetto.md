# Diario metodologico del progetto

Progetto: analisi linguistica di 3 episodi di *Basement Café Society* (Raffaele Giuliani)
Corso: Tecnologie dei dati e del linguaggio — Prof. Alfio Ferrara

## Domanda di ricerca

In che modo il tema del dibattito si associa a variazioni nelle caratteristiche
linguistiche e nelle strategie argomentative dei partecipanti, e quanto queste
caratteristiche rendono riconoscibile il loro schieramento? In particolare: lo
schieramento è riconoscibile esclusivamente attraverso il linguaggio, anche
senza conoscerlo in anticipo?

## Selezione del corpus

Scelti 3 episodi dello stesso format, con temi diversi ("Servono più libertà
o più regole?", "Cultura woke: non si può più dire niente?", "Con l'impegno
si ottiene tutto?"), per tenere fissa la variabile "genere mediatico/format"
e far variare il contenuto/tema discusso.

## Raccolta dati

Scaricato solo l'audio (non il video) dei 3 episodi tramite `yt-dlp`, per
ridurre il volume di dati da elaborare.

## Trascrizione

- Prima tentativo: Buzz (interfaccia grafica per Whisper). Abbandonato per
  incompatibilità tecniche (versione Python 3.14 non supportata, compilatore
  C++ mancante per una dipendenza).
- Soluzione adottata: `faster-whisper`, modello "medium", eseguito in locale
  tramite script Python, in un ambiente virtuale dedicato con Python 3.12
  per compatibilità.

## Annotazione manuale

Aggiunte a mano, guardando i video, due colonne per ogni segmento trascritto:
- `speaker`: chi sta parlando
- `tipo`: dibattito / introduzione / moderatore / istruzioni al pubblico

Corretti solo gli errori evidenti di trascrizione (refusi ortografici).
Mantenuti intenzionalmente intercalari e ripetizioni: sono materiale
rilevante per un'eventuale analisi dell'oralità, e rimuoverli avrebbe
comportato una perdita di informazione linguistica.

## Struttura dei dati

- Uniti automaticamente i turni di parola consecutivi dello stesso speaker
  (Whisper tendeva a spezzarli in corrispondenza delle pause).
- Creato `fazioni.csv` come file separato dai CSV linguistici: decisione
  metodologica esplicita, il dataset testuale non contiene mai l'informazione
  sullo schieramento, per rendere possibile un esperimento di classificazione
  "alla cieca" con un LLM.

## Decisione sull'anonimizzazione (esperimento di classificazione cieca)

Nella fase di classificazione via LLM, i nomi dei partecipanti vengono
sostituiti con etichette neutre ("Partecipante A", "Partecipante B"...) prima
di essere forniti al modello. Motivazione: se il partecipante è una persona
riconoscibile, il modello potrebbe attingere a conoscenza pregressa su di
lei/lui invece di basare la classificazione esclusivamente sul linguaggio
usato nel dibattito — il che comprometterebbe la validità dell'esperimento.
La corrispondenza reale (etichetta → nome → fazione) resta solo lato Python,
usata esclusivamente per il confronto finale con `fazioni.csv`.

## Estensione dell'analisi linguistica (Blocco A)

Oltre alle 5 metriche iniziali (lunghezza turno, negazioni, io/noi,
connettivi oppositivi), aggiunte 3 metriche ulteriori: intensificatori,
marcatori di certezza epistemica, marcatori di incertezza epistemica.

Aggiunta una scomposizione per singolo partecipante (oltre a quella per
tema e per fazione), per verificare se le medie di fazione fossero
rappresentative di tutti i membri o trascinate da un singolo speaker
molto loquace o con uno stile linguistico particolare.

## Analisi delle riprese rapide di parola (interruzioni.py)

Aggiunta un'analisi separata che stima la velocità di cambio turno fra
un partecipante e il successivo, usando i timestamp di inizio/fine
disponibili nei CSV.

Limite metodologico dichiarato esplicitamente: Whisper trascrive
l'audio in sequenza e non rileva sovrapposizioni reali fra voci (due
persone che parlano contemporaneamente). Questa metrica è quindi un
proxy della rapidità del cambio turno (gap sotto 1 secondo fra fine di
un turno e inizio del successivo), non una misura certa di
interruzione o sovrapposizione audio reale. Va presentata come stima
approssimata.

## Blocco C — Classificazione cieca dello schieramento

### Metodo

Per ciascuno dei 24 partecipanti (8 per ciascuno dei 3 episodi), tutti i
turni di tipo "dibattito" sono stati uniti in un unico blocco di testo e
anonimizzati (nome sostituito con un'etichetta neutra "Partecipante X",
univoca su tutto il progetto). Il testo anonimizzato, insieme al tema
del dibattito e alle due posizioni possibili, è stato fornito a Claude
via API, con la richiesta di prevedere la posizione del partecipante
basandosi esclusivamente sul linguaggio usato, senza alcuna informazione
sulla sua identità. Per ciascun partecipante è stato inoltre richiesto
un punteggio di "nettezza" su scala 1-9 (1 e 9 = linguaggio fortemente
orientato verso una delle due posizioni, 5 = linguaggio ambiguo) e una
breve motivazione testuale della previsione.

Solo dopo aver ottenuto la previsione, questa è stata confrontata con lo
schieramento reale registrato in fazioni.csv (mai fornito al modello),
per calcolare l'accuratezza complessiva e per episodio.

### Risultati

Accuratezza complessiva: 20/24 (83.3%).

Per episodio:
- dibattito1 ("Servono più libertà o più regole?"): 5/8 (62.5%)
- dibattito2 ("Cultura woke: non si può più dire niente?"): 7/8 (87.5%)
- dibattito3 ("Con l'impegno si ottiene tutto?"): 8/8 (100%)

### Analisi degli errori

I 4 casi di previsione errata mostrano un pattern non casuale. Tre dei
quattro errori, tutti nel dibattito1, condividono la stessa struttura:
partecipanti della fazione reale "meno regole" scambiati per "più
regole", con lo stesso identico punteggio di nettezza (7) in tutti e
tre i casi. L'ispezione del testo di uno di questi partecipanti mostra la presenza di un'argomentazione concessiva (il partecipante riconosce parzialmente ragione alla posizione opposta prima di ribadire la propria) — un'ipotesi plausibile sul meccanismo dell'errore, verificata più sistematicamente sull'intero corpus nella sezione successiva.

Il quarto errore (dibattito2) presenta invece un pattern diverso: la previsione è stata sbagliata con il punteggio di nettezza massimo
possibile (1, cioè massima sicurezza nella direzione errata) — un caso
di errore "sicuro di sé", non riconducibile ad ambiguità del testo.

### Un'ipotesi non confermata: quantità di testo e accuratezza

Prima dell'esperimento si era ipotizzato che una maggiore quantità di
testo disponibile per un partecipante potesse aumentare l'affidabilità
della previsione. I dati non confermano questa ipotesi: la media di
parole disponibili nei casi classificati erroneamente (1011) è
superiore alla media nei casi classificati correttamente (830). La
quantità di testo, da sola, non sembra un fattore predittivo
dell'accuratezza.

### Collegamento con l'analisi linguistica quantitativa (Blocco A)

Il dibattito con accuratezza perfetta (dibattito3) è anche quello con i
turni di parola più brevi in media (45.4 parole contro 74.8 e 65.5
negli altri due episodi) e con il tasso più alto di connettivi
oppositivi (1.82 occorrenze ogni 100 parole, contro circa 1.1 negli
altri episodi) — un dato coerente con uno scambio dialettico più
serrato e posizioni espresse in modo più netto, che riduce l'ambiguità
testuale.

Nel dibattito1, la fazione "meno regole" mostra valori quantitativi
distinti dalla fazione opposta (più negazioni, turni più lunghi),
eppure il modello ha comunque classificato erroneamente 3 dei suoi 4
membri. Questo suggerisce che l'errore non derivi da un'assenza di segnali linguistici misurabili, ma dal fatto che il modello attribuisce più peso al contenuto argomentativo esplicito rispetto ai pattern quantitativi di superficie — un punto di divergenza interessante fra i due metodi di analisi impiegati nel progetto, approfondito nella sezione sulla verifica quantitativa più sotto.

### Limite dichiarato

Il numero di casi analizzati (24 partecipanti, 4 errori) è ridotto:
i pattern individuati vanno interpretati come ipotesi plausibili
supportate dai dati disponibili, non come conclusioni generalizzabili
in senso statistico forte.

## Verifica quantitativa dell'ipotesi sulla concessione

L'osservazione qualitativa fatta leggendo il testo di un singolo
partecipante (Aisha Sarah El Ayoubi, dibattito1) suggeriva che le
argomentazioni concessive potessero confondere sistematicamente il
modello nella classificazione cieca. Questa ipotesi è stata verificata
sull'intero corpus confrontando, per ciascuna strategia argomentativa
annotata nel Blocco B, la proporzione media d'uso fra partecipanti
classificati correttamente e non nel Blocco C.

Il dato non conferma l'ipotesi in modo netto: la differenza sulla
concessione è modesta (18.3% dei turni negli errori, 15.9% nei casi
corretti). Emergono invece segnali più forti su altre strategie:
"esperienza personale" (42.2% negli errori, 16.6% nei corretti) e
"generalizzazione" (28.6% vs 11.7%). Il caso di Aisha resta un esempio
concreto e reale del meccanismo di confusione, ma il pattern
sistematico sul corpus è più ampio di quanto suggerito dal singolo
caso: sembra che il modello fatichi soprattutto quando l'argomentazione
si fonda su un racconto personale o una generalizzazione, non solo
quando concede terreno alla posizione opposta.

## Confronto fra motivazioni testuali e metriche quantitative

È stato condotto un confronto esplorativo fra le motivazioni fornite
dal modello nel Blocco C (perché ha previsto una certa posizione) e le
metriche linguistiche quantitative calcolate nel Blocco A per lo stesso
partecipante, cercando nel testo delle motivazioni riferimenti
espliciti a categorie misurabili (negazioni, intensificatori, ecc.).

Solo 8 delle 24 motivazioni contenevano un riferimento sufficientemente
esplicito da poter essere confrontato con una metrica. Di queste, il
50% risultava confermato dal dato quantitativo. Il campione è troppo
piccolo per trarre conclusioni: il risultato va considerato puramente
esplorativo.