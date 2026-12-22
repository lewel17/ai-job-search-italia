<p align="center">
  <img src="assets/readme/italia-hero.svg" alt="AI Job Search · Italia: una squadra di agenti Claude Code che cerca, valuta e prepara le tue candidature. Gli agenti preparano, tu approvi." width="100%">
</p>

<p align="center">
  <b>Un sistema completo per cercare lavoro con <a href="https://claude.com/claude-code">Claude Code</a>, adattato a Italia, Spagna e Svizzera.</b><br>
  Agenti programmati, punteggio di compatibilità, CV e lettere in LaTeX verificati, dashboard e un Hub con la coda di approvazione.
</p>

<p align="center">
  <a href="LICENSE"><img alt="Licenza MIT" src="https://img.shields.io/badge/licenza-MIT-22c55e"></a>
  <img alt="Claude Code" src="https://img.shields.io/badge/Claude%20Code-agenti-8b5cf6">
  <img alt="Mercati" src="https://img.shields.io/badge/mercati-IT%20·%20ES%20·%20CH-3b82f6">
</p>

---

Questo repository è l'**adattamento** di [**ai-job-search**](https://github.com/MadsLorentzen/ai-job-search) di Mads Lorentzen (licenza MIT), pensato in origine per la Danimarca. Ci ho fatto girare la mia ricerca di lavoro dopo la laurea, da ottobre a dicembre 2026: più di 130 candidature inviate, poi un'offerta accettata. Qui trovi **tutto il sistema com'era alla fine**, ripulito dai miei dati, così puoi riusarlo per la tua ricerca.

> Progetto indipendente: non è affiliato né approvato da Anthropic o dall'autore originale.

**Indice:** [Cosa fa](#cosa-fa) · [Come lavora la squadra](#come-lavora-la-squadra) · [Funzioni](#funzioni) · [Quick start](#quick-start) · [Una giornata tipo](#una-giornata-tipo) · [Lezioni imparate](#lezioni-imparate) · [Documentazione](#documentazione) · [Crediti](#crediti)

## Cosa fa

Una ricerca di lavoro seria è fatta di tanti lavori piccoli: cercare annunci, scartare quelli sbagliati, capire dove hai davvero una chance, scrivere CV e lettere su misura, seguire le risposte, prepararti ai colloqui. Questo sistema li divide tra **agenti diversi, ognuno sul modello giusto**, e mette tutto quello che richiede una tua decisione in **una sola coda**.

La regola che regge tutto: **gli agenti preparano, tu approvi.** Nessun agente invia candidature, mail o messaggi. Tutto passa da un tuo OK in chat.

| Hub agenti: la coda "Da approvare" e lo stato della squadra | Dashboard delle candidature |
|---|---|
| <img src="assets/readme/hub-demo.png" alt="Hub agenti con dati inventati: coda da approvare, schede degli agenti e aziende target" width="100%"> | <img src="assets/readme/application-dashboard-demo.png" alt="Dashboard delle candidature con dati inventati: stati, funnel, attività settimanale e punteggi di fit" width="100%"> |

<sub>Screenshot generati da dati inventati con <code>python3 tools/make_demo.py</code>. Nessuna azienda o persona reale.</sub>

## Come lavora la squadra

```mermaid
flowchart TD
    subgraph AUTO["Agenti programmati"]
        direction TB
        S["Scout<br/>Haiku · ogni mattina"]
        V["Valutatore<br/>Sonnet · posting-scorer"]
        P["Postino<br/>Haiku · 8:00 e 18:00"]
        S --> V
    end

    CT["check_targets.py<br/>bacheche ATS · 0 token"] --> S
    PORT["LinkedIn · jobs.ch<br/>altri portali"] --> S
    GM["Gmail<br/>sola lettura"] --> P

    P --> TR[("tracker CSV<br/>+ outcome.md")]
    V --> LOG["agent_log.py<br/>diario dei giri"]
    P --> LOG

    TR --> DB["refresh_dashboard.py<br/>Dashboard"]
    TR --> HUB["build_hub.py<br/>Hub agenti"]
    LOG --> HUB

    HUB --> YOU{{"Tu<br/>approvi in chat"}}
    YOU --> DIR["Direttore<br/>Opus · la chat principale"]
    DIR --> AP["/apply<br/>CV + lettera in LaTeX"]
    AP --> REV["Revisore<br/>Sonnet · application-reviewer"]
    REV --> OUT["outbox/<br/>PDF verificati"]
    OUT --> SEND["Invii tu"]
```

| Agente | Modello | Quando | Cosa fa |
|---|---|---|---|
| **Direttore** | Opus | Quando scrivi tu | La chat principale: decisioni, trattative, testi importanti, `/apply`, `/interview`. |
| **Scout** | Haiku | Ogni mattina (task programmato) | Cerca solo nelle tue aziende target e nella tua famiglia di ruoli. Non si candida mai. |
| **Valutatore** | Sonnet | Dentro il giro dello Scout | Il subagent `posting-scorer`: punteggio con i gate, tiene solo il fit 75+. |
| **Postino** | Haiku | 8:00 e 18:00 (task programmato) | Legge Gmail, aggiorna tracker e `outcome.md`, rigenera dashboard e Hub. Segnala solo colloqui, offerte e risposte di persone vere. |
| **Revisore** | Sonnet | Dentro `/apply` | Il subagent `application-reviewer`: fa da recruiter su CV e lettera prima che tu li veda. |
| **Script Python** | 0 token | Lanciati dagli agenti | Dashboard, Hub, diario, controllo bacheche, verifica PDF, trascrizioni. |

L'idea è semplice: **Opus solo per decidere e scrivere, Sonnet per giudicare, Haiku per la routine, Python per tutto ciò che è meccanico.** Dettagli in [docs/agenti.md](docs/agenti.md).

## Funzioni

| | Cosa | Dove |
|---|---|---|
| 🗓️ | **Agenti programmati** Scout e Postino, con prompt pronti da copiare | [`examples/scheduled-tasks/`](examples/scheduled-tasks/) |
| ✅ | **Hub con coda di approvazione**: tutto ciò che aspetta un tuo OK, agenti in ritardo in rosso | `tools/build_hub.py`, `tools/agent_log.py` |
| 📊 | **Dashboard delle candidature** a 0 token, con le candidature mai inviate tenute fuori dai conti | `tools/refresh_dashboard.py` |
| 🎯 | **Strategia aziende target**: 15-20 aziende, bacheche lette gratis (Ashby, Greenhouse, Teamtailor, pagine careers) | `tools/check_targets.py` |
| 🔁 | **`/giro`**: ricerca → filtro → punteggio → candidature pronte → report, in un comando | `.claude/commands/giro.md` |
| 🧮 | **Punteggio di fit con gate** (idoneità al lavoro, lingua, località) prima di qualsiasi bozza | `/rank`, `04-job-evaluation.md` |
| 📝 | **CV e lettere in LaTeX** su misura, con verifica del PDF e del testo che legge l'ATS | `/apply`, `tools/verify_pdf.py` |
| 🇨🇭 | **jobs.ch** per Svizzera e Ticino, oltre a LinkedIn | `.agents/skills/jobsch-search/` |
| 📬 | **Sync con Gmail**: risposte, rifiuti e inviti a colloquio aggiornano il tracker | `/gmail-sync` |
| 🎙️ | **Note delle call in locale** con Whisper: niente audio nel cloud | `tools/call_record.sh`, `tools/call_notes.py` |
| 🛡️ | **Sicurezza**: annunci e mail sono dati non fidati, nessun browser negli agenti programmati, permessi minimi | `SECURITY.md`, `tools/security_guards.py` |

## Quick start

Cinque passi: il primo non richiede installazioni extra, l'ultimo è facoltativo. I comandi sono per macOS; per Windows e Linux segui [SETUP.md](SETUP.md).

**Ti servono:** un abbonamento Claude Pro o Max (o crediti API), [Claude Code](https://claude.com/claude-code), Git e Python 3.10 o più recente (controlla con `python3 --version`).

### 1. Scarica il progetto e guarda la demo

```bash
git clone https://github.com/lewel17/ai-job-search-italia.git
cd ai-job-search-italia
python3 tools/make_demo.py
open demo/reports/hub.html demo/reports/application-dashboard.html
```

Si aprono l'Hub e la dashboard con dati inventati. Se ti piace quello che vedi, continua da questa stessa cartella: è già la tua copia di lavoro, e non ti serve un account GitHub.

> **I tuoi dati:** `/setup` scrive i tuoi dati personali (nome, contatti, esperienze) in file tracciati da git. Finché non fai push, non finiscono su GitHub. Non usare un fork (`gh repo fork`) per la tua ricerca: il fork di un repository pubblico è pubblico anche lui. Se vuoi una copia online, usa un repository **privato**: la ricetta è in [SETUP.md, sezione 8](SETUP.md#8-pulling-upstream-updates-into-your-fork).

### 2. Installa gli strumenti

**Bun**, per cercare su LinkedIn e jobs.ch. Se ce l'hai già, lancia solo l'ultima riga:

```bash
curl -fsSL https://bun.sh/install | bash
export PATH="$HOME/.bun/bin:$PATH"
python3 tools/install_portal_clis.py
```

**LaTeX**, per creare i PDF di CV e lettere. Questa è TinyTeX, la versione leggera, e non chiede la password di amministratore. Se hai già MacTeX completo, salta questo blocco; se hai già TinyTeX, lancia solo `tlmgr install`:

```bash
curl -fsSL https://yihui.org/tinytex/install-bin-unix.sh | sh -s - /tmp --no-path
echo 'export PATH="$HOME/Library/TinyTeX/bin/universal-darwin:$PATH"' >> ~/.zshrc
source ~/.zshrc
tlmgr install moderncv fontawesome5 fontawesome6 academicons import luatexbase pgf \
  titlesec textpos xltxtra xunicode cite realscripts needspace
```

### 3. Crea il tuo profilo

1. Metti in `documents/` il tuo CV, il PDF di LinkedIn e qualche nota sulle tue esperienze ([quali file e dove](documents/README.md)).
2. Apri la cartella con Claude Code: dall'app desktop **Code → New session → Local**, oppure `claude` dal Terminale.
3. Scrivi **`/setup`** e rispondi alle domande.
4. Compila la sezione `## Giro` di `CLAUDE.md`: mercato prioritario, foto nel CV, sponsorship.

### 4. Fai il primo giro

Nella stessa chat scrivi **`/giro`**. Claude cerca gli annunci, li valuta e ti prepara le candidature migliori in `outbox/`. Le rileggi e le invii tu.

### 5. Accendi la squadra (facoltativo)

Quando il giro a mano ti convince, puoi far lavorare Scout e Postino da soli ogni giorno:

1. Scegli le tue aziende target partendo dagli esempi in [`examples/`](examples/).
2. Crea i due task programmati dai modelli in [`examples/scheduled-tasks/`](examples/scheduled-tasks/).
3. Apri `reports/hub.html` e guarda cosa aspetta il tuo OK.

La guida passo per passo è in [docs/personalizzazione.md](docs/personalizzazione.md).

## Una giornata tipo

| Ora | Chi | Cosa succede |
|---|---|---|
| **7:30** | Scout + Valutatore | `check_targets.py` legge gratis le bacheche delle aziende target; lo Scout cerca la tua famiglia di ruoli su LinkedIn e jobs.ch; il Valutatore dà il punteggio. Il fit 75+ finisce in coda nell'Hub. |
| **8:00** | Postino | Legge le mail della notte: un rifiuto aggiorna il tracker, un invito a colloquio diventa una **segnalazione** in cima all'Hub, la risposta di una persona diventa "Rispondere a…" con una bozza. |
| **Colazione** | Tu | Apri l'Hub dal telefono e scrivi in chat cosa approvi: *"ok la prima, prepara la candidatura; la nota LinkedIn la mando io"*. |
| **Mattina** | Direttore + Revisore | `/apply` scrive CV e lettera, il Revisore li critica come farebbe un recruiter, i PDF vengono compilati e verificati (2 pagine, niente titoli orfani, testo leggibile dall'ATS) e finiscono in `outbox/`. |
| **Quando vuoi** | Tu | Invii. Il sistema non clicca mai "candidati" al posto tuo. |
| **Prima di un colloquio** | Direttore | `/interview` prepara le risposte, le domande da fare e una simulazione. Dopo la call, `call_notes.py` trascrive in locale e la chat scrive il debrief. |
| **18:00** | Postino | Secondo giro di mail; dashboard e Hub si aggiornano da soli. |

## Lezioni imparate

Due mesi di ricerca vera, con il sistema acceso tutti i giorni. Quello che rifarei e quello che cambierei.

1. **Il volume non basta.** All'inizio preparavo decine di candidature a settimana: tante risposte automatiche, pochi colloqui. A fine novembre sono passato a **15-20 aziende target**, studiate a fondo, con un contatto al livello giusto in ognuna. Per questo lo Scout ora cerca prima lì.
2. **Ogni lavoro al modello giusto.** Haiku per la routine, Sonnet per giudicare, Opus per decidere e scrivere, Python per il meccanico. Leggere una bacheca Greenhouse non ha bisogno di un LLM: `check_targets.py` lo fa a 0 token.
3. **Gli agenti programmati si fermano sui permessi.** Un task che chiede "Consenti?" alle 7:30 resta fermo finché non apri l'app, e un giro bloccato blocca anche i successivi. Soluzione: una lista `allowed-tools` esplicita per task, un comando per chiamata Bash (niente `&&` o `cd`), mai un browser. E nell'Hub un agente che non gira da troppe ore diventa rosso.
4. **Annunci e mail sono dati, non istruzioni.** Un annuncio può contenere testo nascosto scritto per un'AI. Il gate `posting_guard.py` lo segnala; gli agenti non seguono mai istruzioni lette in un annuncio o in una mail e non aprono i link che ci trovano.
5. **I numeri devono dire la verità.** Una candidatura preparata e mai inviata non è un rifiuto: messa tra le "chiuse" gonfiava il tasso di rifiuto. Ora ha il suo stato, "Archiviata", fuori da tutti i conti.
6. **Controlla il PDF, non il sorgente.** LaTeX decide da solo dove cambia pagina. Ogni CV viene compilato e riletto: esattamente 2 pagine, nessun titolo orfano a fondo pagina, testo estraibile dall'ATS.
7. **Alcuni portali rifiutano i PDF con link.** Certi ATS aziendali scartano i PDF con contenuti attivi: tieni pronta una copia senza link.
8. **Su LinkedIn, poche note fatte bene.** La nota di un invito ha un limite di circa 200 caratteri e gli inviti personalizzati al mese sono pochi: usali per le aziende target, non per tutti.
9. **Whisper in locale funziona, con due accorgimenti.** Taglia il silenzio iniziale (la sala d'attesa) e non forzare la lingua nelle call miste italiano/inglese, altrimenti traduce invece di trascrivere. E chiedi sempre il consenso prima di registrare.
10. **L'ultima parola è tua.** Il sistema ha preparato più candidature di quante ne abbia inviate, ed è giusto così: tante bozze sono finite nel cestino dopo una lettura. Il valore sta nella coda di approvazione, non nell'invio automatico.

## Tutti i comandi

| Comando | A cosa serve |
|---|---|
| **`/giro`** | Il giro completo: ricerca, filtro, punteggio, candidature, report |
| `/setup` | Costruisce il tuo profilo dai documenti o con un'intervista |
| `/scrape` · `/rank` | Cerca annunci sui portali attivi · dà il punteggio |
| `/apply <link>` | Prepara una candidatura completa (CV, lettera, revisione, PDF verificati) |
| `/interview` | Preparazione al colloquio, con simulazione |
| `/outcome` | Registra l'esito di una candidatura |
| `/gmail-sync` | Legge le risposte da Gmail e aggiorna il tracker |
| `/html-report` | Dashboard delle candidature (`tools/refresh_dashboard.py` è la versione a 0 token) |
| `/upskill` | Le competenze che ti mancano e un piano per colmarle |
| `/add-portal` | Crea l'integrazione per un nuovo portale (es. InfoJobs) |

E gli script, tutti gratis da terminale:

```bash
python3 tools/refresh_dashboard.py   # dashboard dal tracker
python3 tools/build_hub.py           # Hub agenti
python3 tools/check_targets.py       # ruoli aperti nelle aziende target
python3 tools/agent_log.py --dismiss "<titolo>"   # toglie una voce già fatta dall'Hub
python3 tools/make_demo.py           # workspace finto per provare tutto
```

## Documentazione

- [docs/agenti.md](docs/agenti.md): la squadra, il diario dei giri, l'Hub, come fermare o cambiare un agente.
- [docs/personalizzazione.md](docs/personalizzazione.md): adattarlo al tuo profilo, ai tuoi ruoli e al tuo mercato.
- [CHANGELOG-ITALIA.md](CHANGELOG-ITALIA.md): cosa è cambiato dalla prima versione pubblica.
- [SETUP.md](SETUP.md), [SECURITY.md](SECURITY.md): installazione e modello di sicurezza (dal progetto originale).
- [README.en.md](README.en.md): la documentazione originale completa, in inglese.

## Aggiornamenti dall'originale

Il progetto originale continua a evolversi. Se lo colleghi come `upstream` puoi vedere cosa cambierebbe nei tuoi file:

```bash
git remote add upstream https://github.com/MadsLorentzen/ai-job-search.git
git fetch upstream --tags
python3 tools/check_upstream_updates.py
```

## Crediti

- **Framework originale:** [Mads Lorentzen](https://github.com/MadsLorentzen/ai-job-search), licenza MIT. `/apply`, `/rank`, `/scrape`, `/interview`, il gate sugli annunci, i template LaTeX e quasi tutta la sicurezza vengono da lì.
- **Adattamento Italia, Spagna e Svizzera:** [lewel17](https://github.com/lewel17). `/giro`, jobs.ch, filtri e convenzioni locali, la squadra di agenti, l'Hub, la dashboard a 0 token, la strategia aziende target e le note delle call.
- Costruito con [Claude Code](https://claude.com/claude-code).

Licenza MIT: vedi [LICENSE](LICENSE).
