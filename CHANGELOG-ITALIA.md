# Changelog dell'adattamento italiano

Le modifiche di questo fork rispetto al progetto originale. Il changelog del framework originale resta in [CHANGELOG.md](CHANGELOG.md).

## [2.0.0] - 2026-12-04 · Il sistema completo (versione finale, archiviata)

Tutto quello che è stato costruito durante una ricerca di lavoro vera, da fine ottobre a dicembre 2026, ripulito dai dati personali.

### Aggiunto

- **Squadra di agenti** con un modello per ogni lavoro: Direttore (Opus, la chat principale), Scout e Postino (Haiku, task programmati), Valutatore e Revisore (Sonnet, subagent). Guida in [docs/agenti.md](docs/agenti.md).
- **Modelli per i task programmati** Scout e Postino, con `allowed-tools` esplicite e regole per non bloccarsi sui permessi: [`examples/scheduled-tasks/`](examples/scheduled-tasks/).
- **Hub agenti** (`tools/build_hub.py`, `tools/hub_template.html`): coda "Da approvare", segnalazioni, stato di ogni agente con avviso "in ritardo", aziende target con contatti, ultimi giri. Chiaro e scuro, leggibile da telefono.
- **Diario dei giri** (`tools/agent_log.py`): ogni agente registra cosa ha fatto e cosa aspetta il tuo OK; `--dismiss` toglie una voce già gestita.
- **Dashboard a 0 token** (`tools/refresh_dashboard.py`): rigenera la dashboard dal tracker senza chiamare un modello. Nuovo template con processi aperti, funnel, attività settimanale, punteggi di fit e una lista "Da candidare" con cui segnare cosa hai inviato.
- **Strategia aziende target**: `tools/check_targets.py` legge gratis le bacheche Ashby, Greenhouse, Teamtailor e le pagine careers, rispetta `robots.txt` e segna i ruoli nuovi. Esempi di configurazione in `examples/`.
- **Note delle call in locale** con Whisper su Apple Silicon: `tools/call_record.sh`, `tools/mic_test.sh`, `tools/call_notes.py`.
- **Demo con dati inventati** (`tools/make_demo.py`) per provare dashboard e Hub senza dati personali; gli screenshot del README vengono da qui.
- **Documentazione**: nuovo README con diagramma della squadra, giornata tipo e lezioni imparate; [docs/agenti.md](docs/agenti.md) e [docs/personalizzazione.md](docs/personalizzazione.md).
- **Test** per i nuovi script (`tests/test_agent_hub.py`).

### Cambiato

- I subagent dichiarano il loro modello: `posting-scorer` e `application-reviewer` su Sonnet, `posting-fetcher` su Haiku.
- `/html-report`: lo stato `withdrawn` ha un suo gruppo, "Archiviate (mai inviate)", fuori dai conti delle inviate, dal grafico settimanale e dai tassi di colloquio e rifiuto. Prima gonfiava i rifiuti.
- `/html-report` indica `tools/refresh_dashboard.py` come scorciatoia a 0 token per gli aggiornamenti di routine.
- `.claude/settings.json` e `tools/security_guards.py`: permessi per i quattro nuovi script (dashboard, Hub, diario, bacheche).
- `.gitignore`: esclusi anche aziende target, outreach log, registrazioni e trascrizioni delle call, e la cartella `demo/`.

### Corretto

- **Task programmati fermi sui permessi.** Ogni prompt ora elenca solo strumenti già concessi, usa un comando per chiamata Bash (niente `cd`, `&&`, pipe o heredoc) e non usa mai il browser. Un giro bloccato bloccava anche i successivi.
- **Segnalazioni ripetute.** Il Postino controlla il diario prima di segnalare, così la stessa mail non torna in cima all'Hub a ogni giro.
- **Trascrizioni tradotte invece che trascritte.** `call_notes.py` taglia il silenzio iniziale e non forza la lingua, così le call miste italiano/inglese restano nella lingua parlata.
- I due test che la prima versione del README in italiano faceva fallire (immagine locale nel README, avviso sul fork pubblico) ora passano.

## [1.0.0] - 2026-10-27 · Prima versione pubblica

- **`/giro`**: il giro quotidiano ricerca → filtro → punteggio → candidature pronte → report, con filtri per visto e sponsorship, lingue, finestre di laurea, attese obbligatorie per ricandidarsi e ruoli riservati alle categorie protette.
- **jobs.ch**: portale per Svizzera e Ticino, con permessi e test.
- **Convenzioni del CV** per mercato: foto, consenso GDPR, lettera nella lingua dell'annuncio.
- **`outbox/`**: una cartella per giro e per azienda con i PDF pronti da allegare.
- **Dashboard HTML** delle candidature (`tools/dashboard_template.html`).
- README in italiano; il README originale in `README.en.md`.
