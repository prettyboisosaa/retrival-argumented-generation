# Knowledge base del Gestionale Anitia — per un chatbot RAG

Questo file contiene i contenuti della knowledge base aziendale sul
**Gestionale Anitia**, scritti per essere spezzati in chunk e caricati in un
database vettoriale (RAG). Ogni sezione `###` è pensata come un chunk a sé:
è autosufficiente, ripete il contesto necessario e non dipende dal testo
prima o dopo. Non contiene codice né istruzioni di implementazione: solo
conoscenza sul funzionamento dell'applicazione, il suo dominio e il suo
schema dati.

*Scritto il 2026-12-09, sul ramo `develop`. Dove questo file non concorda con
`docs/CONTEXT.md` (che è fermo al 2026-11-25), questo file è più recente e
riflette lo stato attuale del codice: in particolare il modello delle task
(sezioni ed esito, non più quattro stati fissi), il carico del team e il
registro delle azioni, non ancora descritti in CONTEXT.md.*

---

## 1. Panoramica generale

### 1.1 Cos'è il Gestionale Anitia

Il Gestionale Anitia è il gestionale **interno** dell'azienda Anitia. Serve
ad assegnare lavori (commesse/progetti) e le loro task ai dipendenti,
governare il monte ore di ogni lavoro (un budget di ore da distribuire fra
le task, con un percorso tracciato per chiederne altre), misurare il tempo
lavorato con un timer, gestire ferie, permessi e smart working, produrre
consuntivi per persona, tenere una sezione Economia (costo del personale,
costi, ricavi, ripartizione dei costi generali, lettura automatica delle
fatture PDF), e offrire una bacheca di messaggi fra colleghi con le relative
notifiche.

### 1.2 Stack tecnologico e architettura generale

Il Gestionale Anitia è diviso in due repository: `gestionale-aziendale-be`
(il backend, API REST in Java 25 con Spring Boot 4.1, Spring Security con
autenticazione a sessione, JPA/Hibernate, Flyway per lo schema, MySQL 8.4,
Swagger/springdoc per la documentazione delle API, PDFBox per leggere le
fatture) e `gestionale-aziendale-fe` (il frontend, React 19 con TypeScript,
Vite, React Router, Tailwind CSS, servito da nginx in produzione).
L'instradamento tra frontend e backend sta al bordo (Vite in sviluppo,
Traefik in produzione), così il browser vede una sola origine e non servono
CORS.

### 1.3 Utenti tipo e ruoli

Nel Gestionale Anitia i ruoli tipo (dal seed di sviluppo) sono tre:
**Amministratore** (vede e fa tutto, tranne gli stipendi se non gli sono
stati concessi esplicitamente), **Project Manager** (gestisce i propri
lavori, le loro task e ore, e vede il tempo del proprio team, cioè delle
persone che hanno task nei suoi lavori), **Dipendente** (ha solo i permessi
di base: le proprie task, il proprio tempo, le proprie assenze e l'uso
della bacheca). Un ruolo è solo un modo comodo per raggruppare permessi: chi
decide davvero cosa un utente può fare sono i suoi permessi effettivi, non
l'etichetta del ruolo.

---

## 2. Permessi e sicurezza

### 2.1 I permessi decidono, non i ruoli

Nel Gestionale Anitia cosa può fare un utente dipende **solo** dai suoi
permessi effettivi, calcolati da una vista del database chiamata
`permesso_effettivo`: permessi di base (il "pavimento", che hanno tutti gli
utenti attivi) + permessi dei ruoli assegnati + permessi aggiunti o tolti a
quella singola persona. Un utente disattivato non ha nessun permesso, a
prescindere dai ruoli. I permessi vengono riletti a **ogni richiesta**
HTTP: se un permesso viene revocato, l'effetto è immediato, senza bisogno
che l'utente rifaccia il login.

### 2.2 Da dove viene un permesso

Nel Gestionale Anitia l'origine di un permesso effettivo può essere: `BASE`
(il pavimento, dato a chiunque sia attivo), `RUOLO` (arriva da uno dei ruoli
assegnati alla persona), `AGGIUNTO` (concesso a quella singola persona, in
aggiunta a quanto le darebbe già il ruolo), `TOLTO` (il ruolo lo darebbe, ma
è stato esplicitamente revocato a quella persona), `NESSUNO` (non lo ha per
nessuna via). Questo permette, ad esempio, di dare a un singolo dipendente
un permesso in più senza cambiargli ruolo, o di togliere a un Project
Manager un permesso che il suo ruolo darebbe normalmente.

### 2.3 Il ruolo protetto (Amministratore)

Nel Gestionale Anitia il ruolo "Amministratore" è marcato come **ruolo
protetto**: riceve automaticamente **tutti** i permessi esistenti, inclusi
quelli creati in futuro con nuove funzionalità, con una sola eccezione:
`STIPENDI_GESTISCI` (vedere contratti e costo del personale per singola
persona) non viene mai dato automaticamente ai ruoli protetti. Chi deve
vedere gli stipendi riceve questo permesso come concessione individuale.
Inoltre nessun utente può modificare i propri permessi né il proprio
contratto: per concedere `STIPENDI_GESTISCI` servono sempre due persone
diverse.

### 2.4 Come funziona l'autenticazione

Nel Gestionale Anitia il login avviene con `POST /api/autenticazione/login`
e usa l'**autenticazione a sessione**, non a token JWT: il browser riceve un
cookie `SESSION` (http-only, `SameSite=Strict`, e in produzione anche
`secure`), e le sessioni sono salvate nel database (non in memoria), così un
riavvio del backend non disconnette nessuno. Il timeout di inattività è di
30 minuti. Il CSRF è disabilitato perché coperto dal cookie `SameSite=Strict`
insieme all'origine unica (il browser parla sempre con un solo indirizzo,
grazie all'instradamento al bordo). Le uniche rotte raggiungibili senza
login sono il login stesso, `/error`, Swagger (solo in sviluppo) e
`/actuator/health` con i suoi sotto-percorsi di stato.

### 2.5 Il pavimento dei permessi (i permessi di base)

Nel Gestionale Anitia alcuni permessi sono "di base": li ha automaticamente
ogni utente attivo, qualunque sia il suo ruolo, e non si possono revocare a
livello di ruolo (si possono solo togliere alla singola persona). I permessi
di base sono: `LAVORI_VISUALIZZA_PROPRI` (vedere i lavori in cui si ha una
task), `TASK_VISUALIZZA_ASSEGNATE` (vedere le proprie task assegnate),
`TASK_AGGIORNA_STATO` (registrare il proprio tempo sulle task a cui si è
assegnati, cioè usare il timer), `ASSENZE_RICHIEDI` (chiedere ferie e
permessi) e `BACHECA_USA` (leggere e scrivere messaggi ai colleghi).

### 2.6 Catalogo dei permessi: utenti, ruoli e lavori

Nel Gestionale Anitia i permessi dell'area UTENTI sono:
`UTENTI_VISUALIZZA`, `UTENTI_CREA`, `UTENTI_MODIFICA`, `UTENTI_DISATTIVA`,
`UTENTI_RESET_PASSWORD`. I permessi dell'area RUOLI sono `RUOLI_GESTISCI`
e `RUOLI_ASSEGNA` (quest'ultimo serve anche per gestire i permessi
individuali di una persona). I permessi dell'area LAVORI sono
`LAVORI_VISUALIZZA_TUTTI`, `LAVORI_VISUALIZZA_PROPRI` (di base),
`LAVORI_CREA`, `LAVORI_MODIFICA_TUTTI`, `LAVORI_MODIFICA_PROPRI`,
`LAVORI_ASSEGNA_RESPONSABILE`.

### 2.7 Catalogo dei permessi: task, tempo e ore

Nel Gestionale Anitia i permessi dell'area TASK sono: `TASK_GESTISCI_TUTTI`
(gestire le task di qualsiasi lavoro), `TASK_GESTISCI_PROPRI` (gestire le
task dei lavori di cui si è responsabile), `TASK_VISUALIZZA_ASSEGNATE` (di
base), `TASK_AGGIORNA_STATO` (di base, registrare il proprio tempo),
`TASK_VISUALIZZA_LAVORO` (vedere tutte le task di un lavoro) e
`TASK_SPOSTA_SEZIONE` (spostare le proprie task tra le colonne della
bacheca del lavoro, e creare/rinominare/riordinare/eliminare quelle colonne;
non è di base, ma oggi è concesso a tutti). I permessi dell'area TEMPO sono
`TEMPO_VISUALIZZA_LAVORO` e `TEMPO_VISUALIZZA_TUTTI`. I permessi dell'area
ORE sono `ORE_MONTE_GESTISCI`, `ORE_ALLOCA_TUTTI`, `ORE_ALLOCA_PROPRI`,
`ORE_RICHIEDI`, `ORE_RICHIESTE_GESTISCI`.

### 2.8 Catalogo dei permessi: assenze, sistema, economia e bacheca

Nel Gestionale Anitia i permessi dell'area ASSENZE sono `ASSENZE_RICHIEDI`
(di base) e `ASSENZE_GESTISCI` (approvare o rifiutare le richieste di
ferie, permessi e smart working di altri). L'area SISTEMA ha
`IMPOSTAZIONI_GESTISCI` e `REGISTRO_VISUALIZZA` (vedere il registro delle
azioni di tutti gli utenti). L'area ECONOMIA ha `STIPENDI_GESTISCI`
(contratti e costo del personale per singola persona; chi non lo ha vede il
personale solo in forma aggregata), `ECONOMIA_LEGGI` e `ECONOMIA_SCRIVI`.
L'area BACHECA ha `BACHECA_USA` (di base, leggere e scrivere a colleghi) e
`BACHECA_BROADCAST` (scrivere un messaggio a tutta l'azienda).

---

## 3. Lavori (commesse) e monte ore

### 3.1 Cos'è un lavoro e come nasce

Nel Gestionale Anitia un "lavoro" è una commessa o un progetto. Nasce sempre
nello stato `ATTIVO` (da una certa versione dello schema, i lavori non
passano più per stati come "bozza" o "completato": possono solo essere
`ATTIVO` oppure `ANNULLATO`), ha un codice univoco, un responsabile
obbligatorio (il Project Manager), delle date, e un "monte ore" iniziale:
il budget di ore assegnato a quel progetto. Solo chi ha il permesso
`LAVORI_CREA` può creare un lavoro, e chi ha `ORE_MONTE_GESTISCI` può
fissarne o modificarne il monte ore.

### 3.2 Il monte ore e come si calcola

Nel Gestionale Anitia il monte ore di un lavoro è il budget totale di ore
concesso a quel progetto. Le ore libere del lavoro si calcolano come
`monte_ore − somma delle ore allocate alle sue task`: questo numero non è
salvato in nessuna colonna, si ricalcola ogni volta che viene letto, così
resta sempre coerente. Analogamente, le ore consumate da una task sono la
somma dei minuti delle sue sessioni di lavoro diviso 60, e una task è "in
sforamento" quando le ore consumate superano quelle allocate: anche questo
si capisce al momento della lettura, nessun codice deve "marcare" una task
come sforata.

### 3.3 La storia delle ore: il movimento ore

Nel Gestionale Anitia, anche se i totali delle ore non si salvano mai (si
calcolano al volo), la **storia** di ogni variazione del monte ore di un
lavoro viene registrata permanentemente in una tabella chiamata
`movimento_ore`: ogni riga ha un tipo (`MONTE_INIZIALE` quando il lavoro
nasce, `MODIFICA_MONTE` quando l'amministratore cambia il budget,
`ALLOCAZIONE` quando si spostano ore dal monte a una task, `RILASCIO`
quando ore allocate tornano libere), un autore, una data e un motivo.
Nessuna riga di `movimento_ore` si cancella o si modifica mai: è un log
permanente.

### 3.4 Come si allocano le ore a una task

Nel Gestionale Anitia allocare ore significa spostare ore dal monte ore
libero di un lavoro a una sua task specifica, dandole un budget proprio
(`ore_allocate`). Lo fa il responsabile del lavoro (permesso
`ORE_ALLOCA_PROPRI`) o chi ha `ORE_ALLOCA_TUTTI` per qualsiasi lavoro,
tramite `POST /api/lavori/{id}/task/{idTask}/ore`. Se le ore allocate a una
task non bastano rispetto al lavoro effettivamente necessario, si apre una
richiesta di ore aggiuntive invece di allocare direttamente di più, quando
il monte libero del lavoro non è sufficiente.

### 3.5 Il flusso completo di una richiesta di ore

Nel Gestionale Anitia, quando le ore allocate a una task non bastano, il
Project Manager (permesso `ORE_RICHIEDI`) apre una "richiesta di ore" per
quel lavoro, specificando quante ore servono in più e il motivo. La
richiesta nasce nello stato `IN_ATTESA`. Chi ha `ORE_RICHIESTE_GESTISCI`
(tipicamente l'amministratore) la esamina con tutti i numeri del lavoro
davanti e decide: `APPROVATA` (concede tutte le ore richieste),
`APPROVATA_PARZIALE` (ne concede solo una parte), oppure `RIFIUTATA`. La
decisione, con chi l'ha presa, viene registrata. Le rotte per vedere le
richieste in attesa e deciderle sono `GET /api/richieste-ore/in-attesa` e
`POST /api/richieste-ore/{id}/gestisci`.

---

## 4. Task e bacheca a sezioni (stile Trello)

### 4.1 Cos'è una task

Nel Gestionale Anitia una task è un'unità di lavoro che appartiene a un
lavoro (commessa) e può essere assegnata a una o più persone
(`assegnazione_task`). Ogni task ha un budget di ore allocate, può avere
una stima di ore, una scadenza, e un livello di urgenza/importanza fra
`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`. Le task si creano sulla pagina di un
lavoro (chi ha `TASK_GESTISCI_TUTTI` o `TASK_GESTISCI_PROPRI` sul proprio
lavoro) e si vedono anche riunite per persona nella pagina "Le mie task".

### 4.2 Lo stato di una task: sezioni ed esito, non più quattro stati fissi

Nel Gestionale Anitia una task **non ha più** uno dei quattro stati fissi
che aveva in passato (Attiva, In corso, Completata, Annullata). Oggi lo
stato di una task è determinato da due cose indipendenti: in quale
**sezione** (colonna della bacheca del lavoro) si trova — `NULL` significa
"Nessuna sezione", lo stato di partenza di ogni task nuova — e il suo
**esito**, un campo che può essere vuoto (task ancora aperta),
`COMPLETATO` o `ANNULLATO`. L'esito si scrive una sola volta e non cambia
più: è lui, non il nome della colonna in cui si trova la task, a dire al
resto del sistema (calcolo delle ore, dashboard, Gantt del carico, report,
notifiche) se una task è chiusa.

### 4.3 La colonna "Completata" e come si chiude una task

Nel Gestionale Anitia ogni lavoro ha, fra le sue colonne (sezioni), una
colonna fissa chiamata "Completata": è l'**unica** colonna che chiude una
task. Quando una task viene spostata in "Completata", le sue ore non usate
tornano al monte ore libero del lavoro, e il suo esito diventa
`COMPLETATO`. La colonna "Completata" non si può eliminare né rinominare
(si può solo spostarne la posizione), e una task completata **non può
uscirne**: se bisogna rifare quel lavoro, si crea una task nuova. Le altre
colonne di un lavoro si creano a mano e non hanno alcun "tipo" prestabilito:
sono solo contenitori, lo stato vero dipende dall'esito.

### 4.4 Come si annulla una task

Nel Gestionale Anitia annullare una task è un'azione separata dallo
spostarla fra le colonne: si usa `POST /api/lavori/{id}/task/{idTask}/annulla`
(riservata a chi gestisce le task del lavoro). Una task annullata ottiene
l'esito `ANNULLATO`, esce dalla bacheca (il suo `sezione_id` torna `NULL`) e
non è più spostabile. Anche annullare l'intero lavoro chiude
automaticamente, con esito Annullata, tutte le sue task ancora aperte. Una
task già chiusa (completata o annullata) risponde con l'errore `409
TASK_CHIUSA` se si tenta di scriverci sopra o di spostarla.

### 4.5 Chi può spostare e organizzare le colonne della bacheca

Nel Gestionale Anitia il permesso che serve per spostare una propria task
fra le colonne della bacheca di un lavoro, e per creare, rinominare,
riordinare o eliminare quelle colonne, è `TASK_SPOSTA_SEZIONE`. Chi gestisce
le task del lavoro (`TASK_GESTISCI_TUTTI`, o `TASK_GESTISCI_PROPRI` sui
lavori di cui è responsabile) può fare tutto questo anche senza quel
permesso specifico. Una sezione eliminata non porta con sé le sue task: le
task che vi erano tornano in "Nessuna sezione" (comportamento `ON DELETE
SET NULL` nel database). Il nome di una sezione deve essere unico
all'interno del suo lavoro.

### 4.6 Visibilità di un lavoro annullato e della sua bacheca

Nel Gestionale Anitia, se un lavoro viene annullato, la sua bacheca delle
task resta visibile in lettura ma non si può più modificare: qualsiasi
tentativo di spostare o cambiare una task di un lavoro annullato risponde
con l'errore `409 LAVORO_CHIUSO`.

### 4.7 I messaggi (chat) dentro una task

Nel Gestionale Anitia ogni task ha una piccola conversazione dedicata
(tabella `messaggio_task`): può leggerla e scriverci chiunque veda quella
task (gli assegnati, il responsabile del lavoro, o chi ha un permesso che
dà visibilità sul lavoro), senza bisogno di un permesso apposito diverso da
quello che dà visibilità alla task stessa. Su una task chiusa (completata o
annullata) si può solo leggere, non scrivere nuovi messaggi (risposta `409
TASK_CHIUSA`). Chi scrive un messaggio lo può eliminare in seguito (la riga
resta nel database ma marcata come eliminata). Per ogni persona e task si
tiene traccia di "fino a quale messaggio" l'ha letto, usato per il contatore
dei messaggi non letti.

### 4.8 Icona e descrizione delle task

Nel Gestionale Anitia una task può avere un'icona assegnata (per
riconoscerla visivamente in bacheca) e una descrizione scritta in formato
Markdown (GitHub-Flavored Markdown), così si possono inserire elenchi,
grassetti, link e altra formattazione nel testo che spiega cosa va fatto.

### 4.9 Assegnazione multipla di una task

Nel Gestionale Anitia una task può avere **più di un assegnatario**
contemporaneamente (tabella `assegnazione_task`): non è vincolata a una
sola persona. Chi gestisce le task del lavoro assegna e rimuove assegnatari
tramite le rotte di assegnazione, e vede l'elenco delle persone assegnabili
a quella task.

---

## 5. Tempo: il timer e le sessioni di lavoro

### 5.1 Come funziona il timer

Nel Gestionale Anitia il tempo lavorato **si misura**, non si dichiara: non
esistono più le vecchie dichiarazioni giornaliere manuali, sostituite dal
timer. Il dipendente preme "avvia" su una task, può metterlo "in pausa" e
poi "completa", e il tempo si registra da sé in una sessione
(`sessione_task`). Il database garantisce che ogni persona possa avere **al
massimo una sessione aperta alla volta**: avviare il timer su un'altra task
chiude automaticamente quella in corso. La durata di una sessione (il campo
`minuti`) è calcolata automaticamente dal database come differenza fra
l'orario di avvio e quello di chiusura, non viene scritta a mano.

### 5.2 La sessione "da attribuire"

Nel Gestionale Anitia il timer può essere avviato anche **senza scegliere
una task** (origine `DA_ATTRIBUIRE`): il tempo inizia a essere misurato
comunque, e si può assegnare il lavoro corretto in un secondo momento con
l'azione "attribuisci". Finché una sessione non è attribuita a una task,
conta nel totale di ore della persona, ma non compare nel consuntivo di
nessun lavoro specifico.

### 5.3 Il timer dimenticato

Nel Gestionale Anitia, se una sessione resta aperta per più delle ore
massime configurate (impostazione `tempo.ore_massime_sessione`, 8 ore di
default), la sessione viene chiusa automaticamente in modo "pigro": non
esiste un job notturno dedicato, la chiusura avviene la prima volta che
qualcuno guarda il tempo di quella persona dopo che il limite è stato
superato. Una sessione chiusa in questo modo resta segnata come "da
confermare", e la persona (o chi gestisce il suo tempo) deve confermarla o
correggerla.

### 5.4 Cosa sono le "ore vere" nei report

Nel Gestionale Anitia, quando si calcolano i totali di ore per i report o
per l'Economia, si usano solo le "ore vere": si escludono le sessioni
annullate e quelle ancora aperte; le sessioni non confermate (ad esempio
dopo un timer dimenticato) **contano comunque** nel totale, ma vengono
segnalate a parte come da verificare. Il lavoro a cui attribuire una
sessione, quando serve, si ricava con `COALESCE(task.lavoro_id,
sessione.lavoro_id)`: prima si guarda il lavoro della task collegata, e solo
se manca si usa il lavoro attribuito direttamente alla sessione.

---

## 6. Assenze, ferie e smart working

### 6.1 I tipi di assenza

Nel Gestionale Anitia un dipendente può chiedere diversi tipi di assenza:
`FERIE`, `PERMESSO_ORARIO` (permesso a ore, non a giornata intera),
`PERMESSO_RETRIBUITO` (con un motivo come lutto o matrimonio), e
`SMART_WORKING` (lavoro da remoto, a giornate intere). Ogni richiesta passa
per lo stato `IN_ATTESA` e poi diventa `APPROVATA`, `RIFIUTATA`, oppure
`RITIRATA` se il dipendente stesso la annulla prima che venga decisa.

### 6.2 Come si richiede e si decide un'assenza

Nel Gestionale Anitia un dipendente (permesso `ASSENZE_RICHIEDI`, di base
per tutti) crea una richiesta di assenza con `POST /api/mie-assenze`,
indicando il tipo e il periodo, e può ritirarla finché non è stata decisa
con `POST /api/mie-assenze/{id}/ritira`. Chi ha il permesso
`ASSENZE_GESTISCI` (tipicamente l'amministratore) vede tutte le richieste
in attesa (`GET /api/assenze`), consulta il calendario delle assenze
(`GET /api/assenze/calendario`) e approva o rifiuta con `POST
/api/assenze/{id}/approva` o `/rifiuta`.

### 6.3 Lo smart working non è un'assenza

Nel Gestionale Anitia lo smart working segue lo stesso percorso di
richiesta e approvazione delle altre assenze, ma **non viene considerato
un'assenza vera e propria** nei conflitti con le scadenze: una giornata di
smart working non fa scattare i segnali della dashboard che avvisano di
assenze in conflitto con task in scadenza, perché la persona lavora
comunque, solo da un altro posto.

### 6.4 Festività e calendario lavorativo

Nel Gestionale Anitia le festività nazionali sono registrate in una tabella
dedicata (`festivita`) e vengono usate per calcolare correttamente i
periodi lavorativi (ad esempio quante ore un lavoro "dovrebbe" assorbire in
un mese). I giorni lavorativi della settimana sono configurabili tramite
l'impostazione `calendario.giorni_lavorativi` (di default dal lunedì al
venerdì, cioè 1–5).

---

## 7. Dashboard, calendario personale e report

### 7.1 La dashboard personale

Nel Gestionale Anitia ogni utente ha una dashboard personale
(`GET /api/mia-dashboard`) che mostra contatori rilevanti per lui (ad
esempio il numero di task ancora aperte) e un calendario personale
(`GET /api/mio-calendario`) con le proprie scadenze e assenze. Il permesso
richiesto è `TASK_VISUALIZZA_ASSEGNATE`, che è di base per tutti.

### 7.2 "Il mio report"

Nel Gestionale Anitia ogni utente può consultare il proprio report
personale (`GET /api/mio-report?da&a`), che riassume le ore lavorate, le
assenze e le task proprie in un periodo scelto. È una rotta aperta a
chiunque sia autenticato: ognuno vede solo i propri dati.

### 7.3 Il report delle persone ed esportazioni

Nel Gestionale Anitia chi ha il permesso `TEMPO_VISUALIZZA_TUTTI` (tipico
di un amministratore) può vedere il report di tutte le persone
(`GET /api/report/persone`) o di una persona specifica
(`GET /api/report/{utenteId}`), ed esportarlo in formato CSV o PDF
(`GET /api/report/esportazione.csv` o `.pdf`). Questi consuntivi usano
sempre le "ore vere" (escludendo sessioni annullate o ancora aperte).

---

## 8. Il carico del team (vista Gantt)

### 8.1 Cos'è il carico del team e chi lo può vedere

Nel Gestionale Anitia esiste una vista del "carico del team": mostra, in
stile diagramma di Gantt, chi sta lavorando a che cosa su **tutti** i
lavori dell'azienda in un intervallo di date scelto, con la possibilità di
filtrare per un singolo lavoro. La rotta è `GET /api/carico-team?da=...&
a=...&lavoroId=...` (gli estremi delle date sono compresi). Richiede il
permesso `LAVORI_VISUALIZZA_TUTTI`, perché mostra task di lavori di
chiunque: chi ha solo `LAVORI_VISUALIZZA_PROPRI` (ad esempio un Project
Manager) non può vedere task di lavori altrui tramite questa vista. Il
carico si basa sullo stesso concetto di task "aperta" usato ovunque
nell'applicazione (una task con esito ancora vuoto).

---

## 9. Comunicazione: bacheca e notifiche

### 9.1 La bacheca dei messaggi (comunicati aziendali)

Nel Gestionale Anitia esiste una bacheca di messaggi fra colleghi, pensata
come comunicati aziendali: ogni messaggio ha un titolo obbligatorio, può
essere segnato come urgente, e può essere "fissato" in alto. Un messaggio
può essere indirizzato a tutta l'azienda oppure a uno o più destinatari
specifici. L'autore di un messaggio lo può eliminare (la riga resta nel
database, solo marcata come eliminata); non esiste uno stato "letto" per
questi messaggi. Il permesso per leggere e scrivere messaggi è
`BACHECA_USA` (di base per tutti); per scrivere un messaggio a **tutta**
l'azienda serve in più `BACHECA_BROADCAST`, che oggi ha solo il ruolo
protetto (l'Amministratore).

### 9.2 Le notifiche

Nel Gestionale Anitia le notifiche **non hanno una tabella propria** nel
database: vengono ricostruite al momento dalla lettura di fatti già
esistenti e datati (task appena assegnate, assenze decise o richieste, ore
decise, nuovi messaggi in bacheca o in una task), limitandosi agli ultimi
30 giorni e a un massimo di 30 notifiche. Per ogni persona si salva solo
"fino a dove" ha letto le notifiche e quali ha eliminato dalla propria lista
(la "X" su una notifica non cancella il fatto che l'ha generata, solo la
nasconde a quella persona; "Elimina tutte" le nasconde tutte in un colpo).
Se lo stesso tipo di fatto si ripete con la stessa identità, la notifica
può tornare a comparire.

---

## 10. Il registro delle azioni (audit log)

### 10.1 Cos'è il registro delle azioni

Nel Gestionale Anitia esiste un registro delle azioni (audit log) che
tiene traccia di chi ha fatto che cosa, su chi, e quando: ad esempio
completare una task, eliminare o aggiornare qualcosa, fare una richiesta,
approvarla o rifiutarla, entrare nel gestionale, cambiare una password o un
permesso. Le ore registrate col timer o nel calendario **non** entrano nel
registro: sono considerate il lavoro quotidiano, non un evento eccezionale
da ricostruire in seguito. Il registro è **in sola lettura**: non esiste, e
non deve esistere, nessuna rotta che lo modifichi o lo svuoti; a livello di
database, togliere i privilegi di UPDATE e DELETE sulle sue tabelle
all'utenza dell'applicazione è una scelta lasciata al DBA aziendale.

### 10.2 I nomi nel registro sono fotografati nel tempo

Nel Gestionale Anitia, quando un'azione viene registrata nel registro delle
azioni, il nome di chi l'ha compiuta e i nomi delle persone coinvolte
vengono scritti come testo semplice al momento dell'azione, non come un
semplice collegamento all'utente: se in seguito qualcuno cambia nome o viene
disattivato, lo storico del registro resta quello di allora, con i nomi
corretti per quel momento.

### 10.3 Come si consulta e si filtra il registro

Nel Gestionale Anitia il registro delle azioni si legge con
`GET /api/registro`, paginato (parametro `pagina`, a partire da 0, e
`per_pagina`, di default 50), sempre con le voci più recenti prima. Si può
filtrare per intervallo di date (`dal`, `al`), per chi ha compiuto l'azione
(`autore_id`), per chi ne è coinvolto (`persona_id`), per area
(`area`, ad esempio TASK, ASSENZE, ECONOMIA) e per il tipo preciso di azione
(`azione`). Le aree e i tipi di azione disponibili, con le loro etichette
leggibili, si ottengono da `GET /api/registro/tipi`; l'elenco delle persone
fra cui scegliere nei filtri (compresi gli utenti disattivati, che possono
comunque aver compiuto azioni in passato) si ottiene da
`GET /api/registro/persone`, una rotta separata da `/api/utenti` apposta
per non richiedere il permesso di gestione utenti a chi legge solo il
registro. Il registro si può esportare in CSV con
`GET /api/registro/esportazione.csv`. Il permesso richiesto per tutte queste
rotte è `REGISTRO_VISUALIZZA`.

---

## 11. Economia

### 11.1 Panoramica e formula del costo di un progetto

Nel Gestionale Anitia la sezione Economia calcola, per ogni lavoro, quanto
è costato realizzarlo e quanto ha fatto incassare. La formula è: costo del
progetto = costo del personale (ricavato dalle ore lavorate su quel
progetto) + costi diretti (fatture o costi assegnati a quel progetto
specifico) + una quota dei costi generali dell'azienda, ripartita in
proporzione; il risultato del progetto è i suoi ricavi meno questo costo
totale. Tutti i calcoli usano l'**imponibile**, non il totale con IVA
(l'IVA non è considerata né un costo né un ricavo dell'azienda), lavorano
in `BigDecimal` a precisione piena, e arrotondano a 2 decimali solo in
uscita, quando il numero viene mostrato. I numeri economici si calcolano al
momento della lettura: una correzione successiva di ore o di costi si
riflette subito, senza bisogno di ricalcoli manuali.

### 11.2 Il costo del personale: i contratti dei dipendenti

Nel Gestionale Anitia il costo del personale si basa sui "contratti
dipendente": per ogni dipendente si registra il tipo di contratto
(`INDETERMINATO`, `DETERMINATO`, `APPRENDISTATO`, `STAGE`,
`COLLABORAZIONE`), la RAL (retribuzione annua lorda), il numero di
mensilità (12, 13 o 14), il costo aziendale annuo (RAL più contributi, TFR
e INAIL, fornito dal consulente del lavoro), le ore settimanali contrattuali
(per gestire anche i part-time) e la data da cui questi dati sono validi.
Un aumento o un cambio di contratto non modifica la riga esistente: ne crea
una **nuova**, così i mesi passati restano calcolati con i dati di allora.
Solo chi ha il permesso `STIPENDI_GESTISCI` può vedere questi dati per la
singola persona; senza quel permesso, il costo del personale si vede solo
in forma aggregata.

### 11.3 Come si calcola il costo orario di un dipendente

Nel Gestionale Anitia il costo orario di un dipendente si ricava così: il
costo aziendale annuo diviso 12 dà il costo mensile (le mensilità
aggiuntive, 13ª e 14ª, sono già spalmate sull'anno in questo numero); le ore
settimanali contrattuali moltiplicate per 52 e divise per 12 danno le ore
mensili teoriche; il costo mensile diviso le ore mensili dà il costo
orario. Il costo di quel dipendente su un progetto specifico è la somma
delle ore che ha lavorato su quel progetto, ciascuna moltiplicata per il
costo orario valido in quel giorno (preso dal contratto con la data di
validità più recente non successiva al giorno della sessione di lavoro). Se
per un dipendente non esiste ancora un contratto registrato, il suo costo
del personale su un progetto **manca** del tutto: non viene calcolato come
zero, perché zero sarebbe un dato sbagliato, non un dato assente.

### 11.4 I costi: ricorrenze, rate e competenza

Nel Gestionale Anitia un "costo" (bolletta, abbonamento, fattura di un
fornitore, affitto…) ha una ricorrenza: `NESSUNA` (una tantum), `MENSILE`,
`TRIMESTRALE` o `ANNUALE`. L'importo salvato è quello di **una singola
rata**: le rate successive di un costo ricorrente non sono righe separate
nel database, si calcolano al momento della lettura in base alla
ricorrenza. Un costo ricorrente non si modifica: se deve cambiare, si
**interrompe** da una certa data in avanti (campo `ricorrente_fino_al`) e se
ne registra uno nuovo. Ogni costo ha anche una "competenza", cioè il
periodo a cui si riferisce economicamente: può essere diversa dalla data in
cui arriva il documento (ad esempio una licenza annuale pagata a gennaio
vale su tutto l'anno; una bolletta di novembre-gennaio che arriva il 20
gennaio vale su quei tre mesi). Se la competenza non viene specificata, il
costo vale per intero sul giorno in cui è stato registrato. La competenza
si può usare solo per i costi una tantum: un costo ricorrente ha già il suo
periodo definito da ogni singola rata.

### 11.5 I ricavi

Nel Gestionale Anitia un "ricavo" è sempre legato a un lavoro specifico ed
è di uno di questi tipi: `FATTURA` (un incasso), `NOTA_CREDITO` (conta in
negativo, cioè riduce i ricavi di quel lavoro), `ALTRO`. Ogni ricavo ha un
imponibile e un'IVA registrati separatamente, e facoltativamente una data di
incasso effettivo (diversa dalla data della fattura).

### 11.6 Le etichette: cosa distingue un costo generale da un costo di progetto

Nel Gestionale Anitia ogni costo e ogni ricavo deve avere almeno una
"etichetta". Le etichette hanno un ambito: `COSTO`, `RICAVO` o `ENTRAMBI`.
Sono le etichette a decidere se un costo è legato a un lavoro specifico
(in tal caso entra nel conto di quel progetto) oppure se è un **costo
generale** dell'azienda (utenze, affitto, software condiviso…), cioè un
costo senza nessuna etichetta che lo colleghi a un lavoro: questi costi
generali entrano invece nella ripartizione fra tutti i progetti. Ogni
lavoro ha automaticamente una propria etichetta creata insieme a lui (e
disattivata se il lavoro viene annullato), più esistono etichette "di
servizio" condivise, come quella per il costo del personale.

### 11.7 Come funziona la ripartizione dei costi generali

Nel Gestionale Anitia i costi generali (quelli senza un'etichetta che li
lega a un lavoro specifico) formano un fondo comune che viene ripartito fra
tutti i lavori in proporzione alle loro **ore teoriche** del mese, non alle
ore effettivamente registrate: le ore teoriche di un lavoro in un mese sono
il suo monte ore distribuito in proporzione ai giorni che quel lavoro
occupa in quel mese rispetto alla sua durata totale. Questo rende la
ripartizione un preventivo valido da subito, anche prima che il lavoro
venga effettivamente svolto, invece di dipendere da quanto tempo è stato
registrato finora.

### 11.8 La lettura automatica delle fatture PDF

Nel Gestionale Anitia, quando si registra un nuovo costo, è possibile
caricare il PDF di una fattura fornitore (massimo 10 MB) con
`POST /api/economia/costi/lettura-pdf`: il sistema estrae automaticamente
numero, data, partita IVA del fornitore, imponibile, IVA, totale e una
descrizione (presa dalla riga "Oggetto"/"Causale"/"Subject" della fattura,
o altrimenti generata come "Fattura n. …"), riconoscendo sia fatture
italiane che inglesi tramite un dizionario di parole chiave (una scelta
deliberata, al posto di un modello linguistico/LLM, per avere un
comportamento prevedibile e verificabile). **Questa lettura non salva
nulla** nel database: restituisce solo una proposta con i campi trovati,
mancanti o calcolati, e un controllo di coerenza sui totali; è la persona
che carica il file a verificare i campi proposti nel modulo "Nuova voce" e a
registrare il costo con la normale creazione. La partita IVA
dell'azienda stessa viene scartata automaticamente dal riconoscimento del
fornitore, se configurata.

### 11.9 I permessi della sezione Economia

Nel Gestionale Anitia, per leggere i dati di Economia (ricavi, costi, conto
di un lavoro, ripartizione) serve `ECONOMIA_LEGGI` oppure, se si deve anche
scrivere, `ECONOMIA_SCRIVI` (che implica anche la lettura). Per vedere o
gestire i contratti dei dipendenti e il costo del personale per singola
persona serve, in aggiunta, `STIPENDI_GESTISCI`: senza questo permesso, chi
ha solo `ECONOMIA_LEGGI` o `ECONOMIA_SCRIVI` vede comunque il costo del
personale, ma solo in forma aggregata, senza il dettaglio per singolo
dipendente.

---

## 12. Il modello dei dati (schema del database)

### 12.1 Panoramica dello schema

Nel Gestionale Anitia il database è MySQL 8.4, con lo schema gestito
**esclusivamente** da Flyway (ogni cambiamento è una migrazione numerata e
versionata: a inizio dicembre 2026 si arriva alla V51); Hibernate è
configurato in modalità `validate`, cioè controlla che le entità Java
corrispondano allo schema ma non lo crea né lo modifica mai da solo. Le
convenzioni dello schema sono: nomi di tabelle e colonne in italiano, al
singolare; colonne `creato_il` e `aggiornato_il` per la tracciabilità
temporale; una colonna `versione` per il blocco ottimistico delle
modifiche concorrenti; gli errori si annullano (con colonne come
`annullato_il`) invece di cancellare le righe; gli importi sono sempre
`DECIMAL`, mai tipi in virgola mobile.

### 12.2 Le tabelle di utenti, ruoli e permessi

Nel Gestionale Anitia l'area di utenti e permessi del database comprende le
tabelle `utente`, `ruolo`, `permesso`, `ruolo_permesso` (quali permessi ha
ogni ruolo), `utente_ruolo` (quali ruoli ha ogni utente), `utente_permesso`
(permessi aggiunti o tolti alla singola persona), e la vista
`permesso_effettivo` (una vista SQL con sicurezza SQL SECURITY INVOKER) che
calcola, combinando tutte queste tabelle, l'elenco finale dei permessi che
un utente ha davvero in questo momento.

### 12.3 Le tabelle di lavoro e task

Nel Gestionale Anitia l'area di lavoro e task del database comprende le
tabelle `lavoro`, `task`, `assegnazione_task` (quali persone sono assegnate
a ogni task) e `sezione_task` (le colonne della bacheca di un lavoro, con
una colonna `completata` che marca quella fissa che chiude le task). La
tabella `task` ha un campo `sezione_id` (che punta a `sezione_task`, o è
`NULL` per "Nessuna sezione") e un campo `esito` (vuoto, `COMPLETATO` o
`ANNULLATO`): questi due campi insieme sostituiscono il vecchio campo
`stato`, che non esiste più nello schema attuale.

### 12.4 Le tabelle di ore e tempo

Nel Gestionale Anitia l'area di ore e tempo del database comprende
`movimento_ore` (la storia di ogni variazione del monte ore di un lavoro,
solo inserimenti, mai modifiche), `richiesta_ore` (le richieste di ore
aggiuntive, con il loro stato e chi le ha gestite) e `sessione_task` (ogni
intervallo di tempo misurato dal timer, con una colonna generata `minuti`
calcolata automaticamente dal database come differenza fra avvio e
chiusura, e una colonna generata `in_corso` usata per garantire, con un
indice univoco, che ogni persona abbia al massimo una sessione aperta alla
volta).

### 12.5 Le tabelle di assenze e calendario

Nel Gestionale Anitia l'area di assenze e calendario del database comprende
`richiesta_assenza` (ferie, permessi e smart working, con tipo e stato),
`festivita` (le festività nazionali) e `impostazione` (una tabella
chiave-valore con le impostazioni configurabili dell'azienda, come il nome
dell'azienda, i giorni lavorativi della settimana, il timeout di sessione,
le ore massime di una sessione del timer e l'orario di invio dei report).

### 12.6 Le tabelle di Economia

Nel Gestionale Anitia l'area Economia del database comprende
`contratto_dipendente` (i dati contrattuali storici di ogni dipendente),
`ricavo` (le entrate di ogni lavoro), `costo` (le uscite, con ricorrenza e
competenza), `etichetta` (le etichette che classificano costi e ricavi), e
le tabelle di collegamento `ricavo_etichetta` e `costo_etichetta` (un costo
o un ricavo può avere più etichette). Le righe di costo del personale
(derivate dalle sessioni di lavoro) sono righe della stessa tabella
`costo`, collegate a una sessione specifica tramite una colonna
`sessione_id`, e sono un dato **derivato**: vengono mantenute allineate da
un servizio dedicato che le ricalcola, non si inseriscono a mano.

### 12.7 Le tabelle di comunicazione e del registro delle azioni

Nel Gestionale Anitia l'area di comunicazione del database comprende
`messaggio_bacheca` e `messaggio_destinatario` (i comunicati e i loro
destinatari), `notifiche_lette` e `notifica_nascosta` (fino a dove ogni
persona ha letto le notifiche, e quali ha nascosto), `messaggio_task` e
`lettura_task` (la chat di ogni task, e fino a dove ogni persona l'ha
letta). Il registro delle azioni usa due tabelle separate:
`registro_azione` (una riga per ogni azione rilevante, con autore, area,
tipo di azione, l'eventuale oggetto toccato e, per gli aggiornamenti, i
campi cambiati salvati come JSON) e `registro_azione_persona` (le persone
coinvolte in un'azione, diverse dall'autore, ad esempio chi ha ricevuto
l'approvazione di una ferie).

### 12.8 Perché alcuni dati non si cancellano mai

Nel Gestionale Anitia una scelta di fondo dello schema è che gli errori si
**annullano**, non si cancellano: un lavoro, una task, un costo o
un'assenza sbagliati restano nel database ma marcati come annullati (con
una colonna come `annullato_il` o `annullata_il`), così la storia resta
sempre ricostruibile e niente sparisce davvero. Le eccezioni dove una
cancellazione vera è ammessa sono i casi puramente di impaginazione, come
una sezione (colonna) della bacheca di un lavoro: cancellarla non perde
storia, perché non è mai stata uno stato delle sue task, solo un modo di
organizzarle sullo schermo.

---

## 13. Domande frequenti (guida rapida per ruolo)

### 13.1 Come un dipendente richiede le ferie

Nel Gestionale Anitia un dipendente richiede le ferie (o un altro tipo di
assenza) dalla pagina delle proprie assenze, creando una nuova richiesta
con il tipo di assenza e il periodo desiderato (`POST /api/mie-assenze`).
La richiesta resta "in attesa" finché chi ha il permesso
`ASSENZE_GESTISCI` non la approva o la rifiuta. Il dipendente può ritirare
la propria richiesta in qualunque momento prima che venga decisa.

### 13.2 Come un dipendente usa il timer per registrare le ore

Nel Gestionale Anitia un dipendente registra le ore lavorate avviando il
timer su una task assegnata (pulsante "avvia"): può metterlo in pausa e
riprenderlo, e quando il lavoro è finito preme "completa". Non serve
scrivere manualmente quante ore ha lavorato: il sistema calcola da solo la
durata dall'orario di avvio a quello di chiusura. Si può avere al massimo
una sessione di timer aperta per volta: avviare il timer su un'altra task
chiude automaticamente quella precedente.

### 13.3 Come si sposta una task fra le colonne della bacheca

Nel Gestionale Anitia, nella pagina "Le mie task" di un lavoro, le task si
vedono organizzate in colonne (sezioni) e si spostano trascinandole da una
colonna all'altra, oppure con un menu "Sposta in…" pensato per tastiera e
telefono. Serve il permesso `TASK_SPOSTA_SEZIONE` (concesso oggi a tutti) o
la gestione delle task di quel lavoro. Spostare una task nella colonna
fissa "Completata" la chiude definitivamente e ne restituisce le ore non
usate al monte ore del lavoro; da lì la task non si può più spostare altrove.

### 13.4 Come un Project Manager crea una task e le allocca delle ore

Nel Gestionale Anitia un Project Manager (o chiunque abbia
`TASK_GESTISCI_PROPRI` su quel lavoro) crea una nuova task dalla pagina del
lavoro, la assegna a una o più persone, e poi le allocca una quota di ore
dal monte ore libero del lavoro, usando il proprio permesso
`ORE_ALLOCA_PROPRI`. Se il monte ore libero non basta per tutte le task
necessarie, la via corretta non è forzare un'allocazione eccessiva, ma
apire una richiesta di ore aggiuntive per il lavoro.

### 13.5 Come un Project Manager chiede più ore per un lavoro

Nel Gestionale Anitia, quando il monte ore di un lavoro non basta più, il
Project Manager (permesso `ORE_RICHIEDI`) apre una richiesta di ore
indicando quante ne servono in più e perché. La richiesta resta "in
attesa" finché chi ha `ORE_RICHIESTE_GESTISCI` (di norma l'amministratore)
non la esamina e decide se concederla tutta, in parte, o rifiutarla.

### 13.6 Come un amministratore decide una richiesta di ore

Nel Gestionale Anitia un amministratore (permesso `ORE_RICHIESTE_GESTISCI`)
consulta l'elenco delle richieste di ore in attesa, apre il contesto di
ciascuna (che mostra tutti i numeri rilevanti del lavoro: monte ore, ore
già allocate, ore libere) e decide se approvarla per intero, approvarla
solo in parte (specificando quante ore concedere), oppure rifiutarla,
sempre con un motivo registrato.

### 13.7 Come si crea un nuovo lavoro (commessa)

Nel Gestionale Anitia un nuovo lavoro si crea con il permesso
`LAVORI_CREA`: bisogna indicare un codice univoco, le date, assegnare un
responsabile (Project Manager) tramite il permesso
`LAVORI_ASSEGNA_RESPONSABILE`, e fissare il monte ore iniziale (permesso
`ORE_MONTE_GESTISCI`). Il lavoro nasce sempre nello stato `ATTIVO`.

### 13.8 Come si registra un costo partendo da una fattura PDF

Nel Gestionale Anitia, per registrare un costo partendo da una fattura
fornitore, si carica il file PDF nella pagina "Nuova voce" dei costi di
Economia (permesso `ECONOMIA_SCRIVI`): il sistema legge automaticamente il
PDF e precompila il modulo con i dati trovati (numero, data, partita IVA,
imponibile, IVA, totale, descrizione). Chi carica il file controlla che i
campi proposti siano corretti, li corregge se serve, e solo a quel punto
conferma la registrazione: il caricamento del PDF da solo non salva nulla.

### 13.9 Chi può vedere gli stipendi dei dipendenti

Nel Gestionale Anitia gli stipendi e i dati contrattuali delle singole
persone sono visibili solo a chi ha il permesso `STIPENDI_GESTISCI`, che
**non** viene dato automaticamente nemmeno al ruolo Amministratore (è
l'unica eccezione alla regola per cui i ruoli protetti hanno sempre tutti i
permessi): va concesso esplicitamente a una persona specifica, e nessuno
può concederlo a sé stesso. Chi ha accesso a Economia ma non a
`STIPENDI_GESTISCI` vede comunque il costo del personale, ma solo in forma
aggregata su tutta l'azienda o su un progetto, senza il dettaglio per
singolo dipendente.

### 13.10 Come si consulta "chi ha fatto cosa" nel gestionale

Nel Gestionale Anitia, per sapere chi ha compiuto una certa azione (ad
esempio chi ha approvato una certa assenza, o chi ha cambiato un permesso),
si usa il registro delle azioni (permesso `REGISTRO_VISUALIZZA`),
filtrabile per intervallo di date, per autore, per persona coinvolta, per
area (TASK, ASSENZE, ECONOMIA…) o per tipo preciso di azione, ed esportabile
in CSV. Le ore registrate con il timer **non** compaiono in questo
registro: per quelle si usano i report (Il mio report, o il report delle
persone per chi ha `TEMPO_VISUALIZZA_TUTTI`).

---

## 14. Glossario

### 14.1 Termini del dominio lavoro e ore

Nel Gestionale Anitia, "lavoro" indica una commessa o un progetto; "monte
ore" è il budget di ore totale di un lavoro; "allocare" significa spostare
ore dal monte ore libero di un lavoro a una sua task specifica; "ore
libere" di un lavoro sono il monte ore meno le ore già allocate alle sue
task; "responsabile" è il Project Manager di un lavoro, il cui "team" è
semplicemente l'insieme delle persone che hanno almeno una task in quel
lavoro (non esiste più una tabella "team" separata).

### 14.2 Termini del dominio task e tempo

Nel Gestionale Anitia, "sessione" è un intervallo di tempo misurato dal
timer su una task (o senza task, "da attribuire"); "ore vere" sono le ore
che contano nei report e in Economia, cioè né annullate né ancora aperte;
"esito" di una task è il suo stato definitivo (vuoto, Completato o
Annullato); "sezione" è una colonna della bacheca di un lavoro, usata oggi
anche come rappresentazione visiva dello stato di avanzamento di una task.

### 14.3 Termini del dominio permessi

Nel Gestionale Anitia, "pavimento" (o "permessi di base") indica i permessi
che ha automaticamente chiunque sia un utente attivo; "ruolo protetto"
indica l'Amministratore, che ha sempre tutti i permessi esistenti, anche
quelli introdotti in futuro, tranne `STIPENDI_GESTISCI`; "annullare" (in
generale, su qualsiasi entità) significa rendere una riga inefficace senza
cancellarla dal database, mantenendo la storia.

### 14.4 Termini del dominio Economia

Nel Gestionale Anitia, "imponibile" è l'importo di un costo o ricavo senza
l'IVA: è il numero che conta davvero nei calcoli di Economia; "costo
generale" è un costo non legato a nessun lavoro specifico tramite
etichetta (utenze, affitto, software condiviso…), che viene ripartito su
tutti i progetti; "ore teoriche" sono le ore che un lavoro dovrebbe
assorbire in un dato mese, calcolate dal suo monte ore distribuito sulla
sua durata, usate per pesare la ripartizione dei costi generali; "rata" è
una singola scadenza di pagamento di un costo ricorrente: non è una riga
salvata nel database, si calcola al momento della lettura.
