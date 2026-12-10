#!/usr/bin/env python3
"""Build preview/preview.html from README.md and assets/*.svg.

The README images are replaced by the SVG source inline, so the preview shows
the same markup GitHub renders, animation included.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

TEMPLATE = """<title>Anteprima profilo GitHub</title>
<meta name="claude:viewport-fit-sides" content="cover">
<meta name="claude:search" content="Anteprima del profilo GitHub di Pietro Schiona: un campo di glifi animato, una striscia con parità di corpus e mediane di velocità per quattro port Go, e quattro card di repository. Serve a vedere il README prima di pubblicarlo. Palette bianca, inchiostro scuro e blu, tipografia tecnica, movimento lento a quattro secondi.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap">
<style>
  /* plan: neutrals biased to the page blue; the README mock stays a fixed light sheet */
  :root {
    --bg: #f6f8fb;
    --surface: #ffffff;
    --ink: #15181c;
    --muted: #5f6b78;
    --line: #e1e6ec;
    --blue: #257de0;
    --blue-ink: #175caa;
    --display: "Space Grotesk", ui-sans-serif, system-ui, sans-serif;
    --body: "Inter", ui-sans-serif, system-ui, -apple-system, sans-serif;
    --mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
    color-scheme: light;
  }
  @media (prefers-color-scheme: dark) {
    :root:not([data-theme="light"]) {
      --bg: #0e1116;
      --surface: #161b22;
      --ink: #e9eef5;
      --muted: #9aa7b5;
      --line: #252c36;
      --blue: #6fb0f8;
      --blue-ink: #a9cdfa;
      color-scheme: dark;
    }
  }
  :root[data-theme="dark"] {
    --bg: #0e1116;
    --surface: #161b22;
    --ink: #e9eef5;
    --muted: #9aa7b5;
    --line: #252c36;
    --blue: #6fb0f8;
    --blue-ink: #a9cdfa;
    color-scheme: dark;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    background: var(--bg);
    color: var(--ink);
    font-family: var(--body);
    line-height: 1.55;
    -webkit-font-smoothing: antialiased;
    padding-left: max(16px, env(safe-area-inset-left, 0px));
    padding-right: max(16px, env(safe-area-inset-right, 0px));
    padding-block: 0 64px;
  }
  .shell { max-width: 980px; margin: 0 auto; }
  .mast { padding-block: 48px 32px; display: grid; gap: 18px; }
  .eyebrow {
    font-family: var(--mono); font-size: 12px; letter-spacing: .12em;
    text-transform: uppercase; color: var(--muted);
  }
  h1 {
    font-family: var(--display); font-weight: 600; font-size: clamp(30px, 5vw, 46px);
    letter-spacing: -0.01em; line-height: 1.08; margin: 0; text-wrap: balance;
  }
  .lede { margin: 0; max-width: 62ch; color: var(--muted); font-size: 17px; }
  .lede strong { color: var(--ink); font-weight: 600; }
  .bar { display: flex; flex-wrap: wrap; gap: 10px 16px; align-items: center; }
  button {
    font: 500 14px/1 var(--body); color: var(--ink);
    background: var(--surface); border: 1px solid var(--line); border-radius: 999px;
    padding: 10px 16px; cursor: pointer; min-height: 40px;
  }
  button:hover { border-color: var(--blue); }
  button:focus-visible { outline: 2px solid var(--blue); outline-offset: 2px; }
  button[aria-pressed="false"] { color: var(--muted); }
  .hint { font-family: var(--mono); font-size: 12px; color: var(--muted); }
  section { margin-top: 28px; }
  h2 {
    font-family: var(--display); font-weight: 600; font-size: 15px;
    letter-spacing: .1em; text-transform: uppercase; color: var(--muted);
    margin: 0 0 14px;
  }
  .gh {
    background: #ffffff; border: 1px solid var(--line); border-radius: 12px;
    overflow: hidden; box-shadow: 0 1px 2px rgba(16, 24, 40, .05);
  }
  .gh-head {
    display: flex; align-items: center; gap: 8px;
    font-family: var(--mono); font-size: 12px; color: #5f6b78;
    background: #f6f8fa; border-bottom: 1px solid #e1e6ec; padding: 10px 14px;
  }
  .gh-head .dot { width: 8px; height: 8px; border-radius: 50%; background: #c9d2dc; }
  .gh-body { padding: 28px 24px 32px; color: #191919; }
  .gh-body h3 {
    font-family: var(--body); font-weight: 600; font-size: 26px; margin: 0 0 14px;
    color: #191919;
  }
  .gh-body p { margin: 0 0 18px; max-width: 92ch; font-size: 15.5px; }
  .gh-body svg { display: block; width: 100%; height: auto; }
  .gh-body > svg, .gh-body > a > svg { margin-bottom: 14px; }
  .gh-body a { display: inline-block; max-width: 100%; }
  .grid {
    display: grid; gap: 14px; margin-top: 12px;
    grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  }
  .card {
    background: var(--surface); border: 1px solid var(--line); border-radius: 10px;
    padding: 16px 18px; display: grid; gap: 6px; align-content: start;
  }
  .card h3 { font-family: var(--mono); font-size: 13px; margin: 0; letter-spacing: .02em; }
  .card p { margin: 0; color: var(--muted); font-size: 14px; }
  .card .val { font-family: var(--mono); font-size: 13px; color: var(--blue-ink); }
  ul.open { margin: 0; padding-left: 18px; color: var(--muted); font-size: 14.5px; }
  ul.open li { margin-bottom: 6px; }
  ul.open b { color: var(--ink); font-weight: 600; }
  footer {
    margin-top: 44px; padding-top: 16px; border-top: 1px solid var(--line);
    font-family: var(--mono); font-size: 12px; color: var(--muted);
    display: grid; gap: 4px;
  }
  .static .gh-body svg * { animation: none !important; }
  @media (max-width: 560px) {
    .gh-body { padding: 20px 14px 24px; }
    .gh-body h3 { font-size: 21px; }
    .mast { padding-block: 36px 24px; }
  }
</style>
<div class="shell">
  <header class="mast">
    <div class="eyebrow">anteprima · 2026-12-10</div>
    <h1>Il profilo GitHub, come verrebbe</h1>
    <p class="lede">Quattro port Go verificati byte per byte contro l'upstream a un commit fissato: <strong>206 casi di corpus</strong>. Ogni numero viene da <span class="eyebrow">bench/PUBLIC.json</span> e <span class="eyebrow">verify.sh</span>; niente è scritto a mano nel disegno.</p>
    <div class="bar">
      <button id="motion" type="button" aria-pressed="true">Movimento attivo</button>
      <span class="hint">onda di 4 s · parte da fermo con "riduci movimento" attivo</span>
    </div>
  </header>

  <section aria-labelledby="readme-h">
    <h2 id="readme-h">README del profilo · colonna da 863 px</h2>
    <div class="gh" id="gh">
      <div class="gh-head"><span class="dot"></span>pietroschiona/pietroschiona · README.md</div>
      <div class="gh-body">
        {readme}
      </div>
    </div>
  </section>

  <section aria-labelledby="parts-h">
    <h2 id="parts-h">I tre pezzi</h2>
    <div class="grid">
      <div class="card">
        <h3>hero.svg</h3>
        <p>Campo di 44×5 glifi, nessun nome scritto. Onda di opacità sfalsata, ciclo unico di 4 s.</p>
        <span class="val">{hero_size}</span>
      </div>
      <div class="card">
        <h3>proof.svg</h3>
        <p>Quattro righe: casi di corpus e mediana di velocità, con la stessa scala per tutti.</p>
        <span class="val">{proof_size} · dati dai repo</span>
      </div>
      <div class="card">
        <h3>repo-*.svg</h3>
        <p>Una card per repository: casi, mediana, upstream. Link alla repo.</p>
        <span class="val">{card_size} × {card_count}</span>
      </div>
    </div>
  </section>

  <section aria-labelledby="open-h">
    <h2 id="open-h">Cosa non è ancora live</h2>
    <ul class="open">
      <li><b>README non pubblicato</b>: questo è il file generato, non ancora pushato sul repo del profilo.</li>
      <li><b>Release v1.0.0</b>: script pronto, tag non creato.</li>
      <li><b>Rigenerazione oraria</b>: l'Action che ricostruisce i grafici dai dati non è attiva.</li>
      <li><b>Verifica</b>: <span class="eyebrow">python3 scripts/profile_svg.py --check</span> confronta i byte, exit 3 se diverge.</li>
    </ul>
  </section>

  <footer>
    <span>generato da scripts/profile_svg.py · SVG con CSS interno, niente script</span>
    <span>sorgente: abstraction-lab/projects/github-profile</span>
  </footer>
</div>
<script>
  (function () {
    var gh = document.getElementById("gh");
    var btn = document.getElementById("motion");
    var stored = null;
    try { stored = localStorage.getItem("profile-motion"); } catch (e) {}
    var preferReduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var on = stored === null ? !preferReduce : stored === "on";
    function render() {
      btn.setAttribute("aria-pressed", on ? "true" : "false");
      btn.textContent = on ? "Movimento attivo" : "Movimento fermo";
      gh.classList.toggle("static", !on);
    }
    btn.addEventListener("click", function () {
      on = !on;
      try { localStorage.setItem("profile-motion", on ? "on" : "off"); } catch (e) {}
      render();
    });
    render();
  })();
</script>
"""


def svg_inline(match: re.Match[str]) -> str:
    name = match.group(1)
    svg = (ASSETS / f"{name}.svg").read_text()
    return svg.strip()


def readme_html() -> str:
    readme = (ROOT / "README.md").read_text()
    readme = re.sub(r'<img src="assets/([a-z0-9-]+)\.svg[^"]*"[^>]*>', svg_inline, readme)
    blocks = [b.strip() for b in readme.split("\n\n") if b.strip()]
    out = []
    for block in blocks:
        if block.startswith("# "):
            out.append(f"<h3>{html.escape(block[2:].strip())}</h3>")
        elif block.startswith("<"):
            out.append(block)
        else:
            out.append(f"<p>{html.escape(block)}</p>")
    return "\n        ".join(out)


def dims(name: str) -> str:
    svg = (ASSETS / f"{name}.svg").read_text()
    m = re.search(r'viewBox="0 0 (\d+) (\d+)"', svg)
    if not m:
        raise SystemExit(f"{name}.svg: no integer viewBox found")
    return f"{m.group(1)} × {m.group(2)}"


def main() -> None:
    cards = sorted(ASSETS.glob("repo-*.svg"))
    page = (TEMPLATE.replace("{readme}", readme_html())
            .replace("{hero_size}", dims("hero"))
            .replace("{proof_size}", dims("proof"))
            .replace("{card_size}", dims(cards[0].stem))
            .replace("{card_count}", str(len(cards))))
    target = ROOT / "preview/preview.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page)
    print(f"wrote {target.relative_to(ROOT)} ({len(page)} bytes)")


if __name__ == "__main__":
    main()
