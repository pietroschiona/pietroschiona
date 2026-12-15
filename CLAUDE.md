# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Cos'e' questo progetto

Genera il README del profilo GitHub (`pietroschiona/pietroschiona`) dai dati dei quattro repo
showcase (hero a glifi animato, striscia di parita/mediane, una card per repository) piu una
sezione statica "Other public projects" con MetaOpenCoach, trading_alpha_tennis e acid-synth.
Nessun numero e' scritto a mano: tutto viene da `bench/PUBLIC.json` e `EXPECTED_CASES` in
`verify.sh` dei repo sorgente. Questo repo contiene il generatore, non il profilo pubblicato.

## Struttura

```
scripts/profile_svg.py     generatore deterministico (solo stdlib) di assets/*.svg e README.md
scripts/build_preview.py   anteprima locale: inlina gli SVG in preview/preview.html
assets/                    output generato: hero.svg, proof.svg, repo-<nome>.svg (non editare)
README.md                  output generato con ?v=<hash> per il cache di camo (non editare)
preview/                   anteprima e screenshot, gitignored
```

## Come funziona

- `profile_svg.py` legge `SHOWCASES` (default `../../data/showcases`), per ogni repo prende
  `median`, `runs`, `metric` da `bench/PUBLIC.json` e il conteggio casi da `EXPECTED_CASES=`
  in `verify.sh`; campi mancanti o path assente → `DataError`, niente fallback.
- SVG con CSS interno e nessuno script: GitHub li serve come `<img>`, dove funzionano le
  animazioni CSS ma non JavaScript. Il movimento parte solo con
  `prefers-reduced-motion: no-preference`; il frame di default è statico.
- `README.md` referenzia gli SVG con `?v=<sha256[:10]>` per invalidare la cache di camo.
- `--check` rigenera in una directory temporanea e confronta i byte: exit 3 se diverge.

## Comandi

```bash
python3 scripts/profile_svg.py            # rigenera assets/ e README.md
python3 scripts/profile_svg.py --check    # verifica byte a byte (exit 3 = drift)
python3 scripts/build_preview.py          # rigenera preview/preview.html
```

Screenshot dell'anteprima (Chromium di Playwright, richiede `--no-sandbox`):

```bash
CHROME=$HOME/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome
"$CHROME" --headless=new --no-sandbox --disable-gpu --hide-scrollbars \
  --window-size=1000,3000 --screenshot=preview/shot-full.png \
  "file://$PWD/preview/preview.html"
```

Il deploy sul profilo (repo `pietroschiona/pietroschiona`, Action di rigenerazione, release)
non è ancora fatto: vedi *Stato*.

## Stato al 2026-12-15

- Generatore e anteprima pronti; review avversariale Codex: APPROVED in 3 round
  (`.adversarial-review/wrrs-pptb-oppa/`). `--check` verde, geometria SVG verificata in Chrome
  headless (nessun testo fuori dal viewBox o sovrapposto).
- Repo pubblico `pietroschiona/pietroschiona` creato e pushato su `main`; `--check` verde. La sezione "Other public projects" elenca MetaOpenCoach, trading_alpha_tennis e acid-synth.
- Release `v1.0.0` dei quattro showcase: script pronto, tag non creati (denied dal classificatore).
- Action oraria che rigenera i grafici: non scritta.

## Regole e rischi

- Non committare `preview/`: è generato e pesante.
- Non editare a mano `README.md` o `assets/*.svg`: il prossimo `profile_svg.py` li sovrascrive.
- Il conteggio casi è `EXPECTED_CASES` (atteso, non un esito misurato): non presentarlo come
  rapporto `n/n` di parità finché non esiste un risultato registrato.
- Se un repo showcase cambia `PUBLIC.json` o `verify.sh`, `--check` fallisce finché non si
  rigenera; è il comportamento voluto.
- Niente JS negli SVG: GitHub non lo esegue.
- Nome utente e URL nei file sono pubblici; nessun segreto qui.

## Dove guardare

- Dati sorgente: `/home/pietro/abstraction-lab/data/showcases/<repo>/bench/PUBLIC.json` e
  `<repo>/verify.sh`.
- Review e delibere: `.adversarial-review/wrrs-pptb-oppa/code_review_v{1,2,3}.md`.
- Mappa del workspace: `/home/pietro/abstraction-lab/CLAUDE.md`.
