# Adattarlo a te

Il sistema non sa niente di te finché non glielo dici. Questa guida elenca **cosa cambiare e dove**, dal profilo al mercato, fino agli agenti programmati. Fai i passi in ordine: ognuno funziona anche da solo.

> **Privacy prima di tutto.** Da qui in poi scrivi dati personali in file tracciati da git. Tieni la tua copia di lavoro **privata** (vedi [SETUP.md, sezione 8](../SETUP.md#8-pulling-upstream-updates-into-your-fork)). I file che contengono le tue candidature (`job_search_tracker.csv`, `documents/`, `reports/`, `outbox/`, `recordings/`) sono già in `.gitignore`.

## 1. Il profilo (obbligatorio)

Lancia `/setup` in Claude Code. Legge quello che hai messo in `documents/` (CV, PDF di LinkedIn, note sulle esperienze) e ti fa le domande che mancano. Scrive:

| File | Cosa contiene |
|---|---|
| `CLAUDE.md` | Il tuo profilo: identità, lingue, esperienze, competenze, deal-breaker, sezione `## Giro` |
| `.claude/skills/job-application-assistant/01-candidate-profile.md` | Il profilo esteso che leggono `/apply` e `/rank` |
| `.claude/skills/job-application-assistant/04-job-evaluation.md` | Le aree forti, medie e deboli usate nel punteggio |
| `.claude/skills/job-application-assistant/05-cv-templates.md` | Intestazione del CV e frasi di profilo per i tuoi ruoli |
| `.claude/skills/job-scraper/search-queries.md` | Le ricerche: ruoli, città, parole chiave |

Consigli dall'uso reale:

- **Più materiale dai, meglio scrive.** Una pagina di note per ogni esperienza (numeri, responsabilità, risultati) vale più di qualsiasi prompt.
- **Scrivi le regole che non vuoi vedere violate** nel profilo, in chiaro: come chiamare una tua attività, cosa non dire mai (un voto, un fatturato), titoli da non usare. Gli agenti le rispettano se le trovano scritte.
- **Le lingue contano due volte.** Una lingua che non dichiari è un deal-breaker automatico se l'annuncio la richiede; una lingua dichiarata a un livello più basso viene solo segnalata.

## 2. Il mercato e il `/giro`

Nella sezione `## Giro` di `CLAUDE.md`:

| Impostazione | Esempio | Effetto |
|---|---|---|
| Mercato prioritario | `IT` | Le candidature preparate vanno prima lì |
| Altri mercati | `ES, CH` | Cercati, ma dopo |
| Candidature per giro | `4` | Quante bozze complete per giro |
| Soglia per preparare / per la coda | `60` / `50` | Sotto la seconda, l'annuncio è scartato |
| Foto nel CV | sì per IT, ES, CH; mai per UK e USA | Convenzioni locali |
| Sponsorship UK | richiesta | Un annuncio di Londra senza sponsorship viene segnalato |

**Portali.** LinkedIn e jobs.ch sono pronti. Per un portale nuovo (InfoJobs, Indeed di un paese, una bacheca di settore) usa `/add-portal`: genera la skill e i test. I portali danesi del progetto originale restano nel repo perché i test li leggono, ma puoi togliere i loro permessi da `.claude/settings.json` e da `tools/security_guards.py`.

**Bonus e penalità nel punteggio.** Se vuoi spingere certi ruoli (o certe zone) puoi aggiungere una regola in `.claude/commands/rank.md`, al passo che calcola il punteggio finale. Esempio: `+5` per i ruoli della tua priorità 1 senza obiettivi di vendita, `-10` per i ruoli con quota. Scrivi sempre il bonus accanto al punteggio ("68 +5 P1"), così lo vedi.

## 3. Le aziende target

La parte che ha cambiato di più i risultati. Scegli **15-20 aziende** dove vuoi davvero lavorare e studiale.

1. Copia `examples/target_companies.example.md` in `documents/target_companies.md`. Sopra scrivi le tue note libere su ogni azienda; sotto, nella **Tabella riassuntiva**, una riga per azienda: ruolo da puntare, RAL, selezione, contatti, prossimo passo, priorità (`P1`, `P2`, `P3`). L'Hub legge solo la tabella.
2. Copia `examples/outreach_log.example.md` in `documents/outreach_log.md` e aggiungi una riga ogni volta che contatti qualcuno. L'Hub mostra l'ultimo contatto accanto all'azienda.
3. Copia `examples/target_careers.example.json` in `documents/target_careers.json` e, per ogni azienda, trova la sua bacheca:

| Se la pagina careers è su… | `kind` | `url` |
|---|---|---|
| Ashby (`jobs.ashbyhq.com/<nome>`) | `ashby` | `https://api.ashbyhq.com/posting-api/job-board/<nome>` |
| Greenhouse (`boards.greenhouse.io/<nome>`) | `greenhouse` | `https://boards-api.greenhouse.io/v1/boards/<nome>/jobs` |
| Teamtailor (`<nome>.teamtailor.com`) | `teamtailor_rss` | `https://<nome>.teamtailor.com/jobs.rss` |
| Una pagina con un link per ogni ruolo | `html_links` | l'URL della pagina, più `link_contains` (il pezzo comune dei link, es. `/careers/`) |
| Pagina solo JavaScript, robots.txt che dice no, nessuna pagina | `manual` | la pagina da controllare a mano, più `why` |

   `locations` (facoltativo) tiene solo i ruoli in quelle città. `family` ed `exclude` (facoltativi, in cima al file) sono le espressioni regolari sui titoli: cosa è "nella tua famiglia" e cosa escludere sempre.
4. Prova: `python3 tools/check_targets.py`. Il primo giro segna tutto come già visto; dal secondo vedrai i ruoli **NUOVO**.

## 4. Gli agenti programmati

1. Copia `examples/scheduled-tasks/scout/SKILL.md` e `examples/scheduled-tasks/postino/SKILL.md` in `~/.claude/scheduled-tasks/<nome>/SKILL.md`, oppure crea i task dall'app desktop (**Scheduled → New task**) incollando il testo.
2. Sostituisci i segnaposto `<...>`:
   - `<REPO_PATH>`: il percorso assoluto della tua copia;
   - `<ROLE_FAMILY>` e `<CITIES>`: i ruoli e le città dello Scout;
   - `<GMAIL_PREFIX>`: il prefisso degli strumenti del tuo connettore Gmail (lo vedi nella prima richiesta di permesso, tipo `mcp__<id>__search_threads`);
   - `<HUB_ARTIFACT_SLUG>` e `<DASHBOARD_ARTIFACT_SLUG>`: solo se vuoi l'Hub online. Altrimenti togli i passi "Optional".
3. Orari consigliati: Scout alle 7:30, Postino alle 8:00 e alle 18:00. Modello: Haiku per entrambi; il Valutatore usa comunque Sonnet.
4. Premi **Run now** una volta per ogni task e approva quello che chiede.
5. Se cambi nomi o orari, aggiorna anche la lista `AGENTS` in `tools/build_hub.py`, così l'Hub li mostra giusti.

Vuoi l'Hub sul telefono? Pubblica `reports/hub.html` una volta come Artifact privato su claude.ai, annota lo slug e mettilo nei prompt: ogni giro lo ripubblica. Resta privato finché non lo condividi tu.

## 5. CV e lettere

- I template stock sono moderncv (CV, compilato con `lualatex`) e `cover.cls` (lettera, compilata con `xelatex`). Per usare il tuo template: `/add-template`.
- Le regole di verifica (2 pagine esatte, niente titoli orfani, testo leggibile dall'ATS, lettera di 1 pagina) sono nella "Verification Checklist" di `CLAUDE.md`: tienile, sono quelle che evitano gli errori che non vedi.
- **Foto:** se il tuo mercato la vuole, metti la foto in `cv/photo.jpg` (è in `.gitignore`) e scrivi la regola in `05-cv-templates.md`.
- **Lingua della lettera:** di default è quella dell'annuncio. Se scrivi in una lingua che non è la tua prima, chiedi alla chat di rileggere tono e grammatica prima di inviare.

## 6. Cambiare lingua

L'interfaccia (dashboard, Hub, report del `/giro`, messaggi degli agenti) è in italiano, i prompt e il codice in inglese, come nel progetto originale.

- **Dashboard e Hub:** le etichette sono in cima allo `<script>` di `tools/dashboard_template.html` e `tools/hub_template.html` (oggetti `LABEL`, `TYPE`, `STATUS`) e nel markup.
- **Agenti:** nei prompt dei task programmati cambia "Italian by default" nella lingua che vuoi.
- **Report del `/giro`:** usa la lingua in cui scrivi alla chat.

## 7. Controllare che sia tutto a posto

```bash
python3 tools/make_demo.py                 # le pagine funzionano con dati finti?
python3 tools/security_guards.py           # permessi e .gitignore in regola?
python3 -m unittest discover -s tests -t . # i test passano?
```

Se aggiungi uno script che gli agenti devono lanciare, mettilo sia in `.claude/settings.json` sia in `ALLOWED_PERMISSIONS` dentro `tools/security_guards.py`: è voluto, così ogni nuovo permesso si vede nel diff.
