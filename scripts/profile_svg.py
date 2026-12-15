#!/usr/bin/env python3
"""Generate the profile SVGs and README from the four showcase repositories.

Every number comes from the repositories themselves:
- bench/PUBLIC.json: median, runs, metric
- verify.sh: EXPECTED_CASES

Writes assets/hero.svg, assets/proof.svg, assets/repo-<name>.svg and README.md.
With --check, renders into a temporary directory and compares byte-for-byte.

Animation is CSS inside the SVG (GitHub serves these as images, which run CSS
but not scripts). Motion starts only under `prefers-reduced-motion: no-preference`;
the default frame is static.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHOWCASES = Path(os.environ.get("SHOWCASES") or ROOT.parent.parent / "data/showcases")

REPOS = [
    ("unofficial-jsoup-go", "jhy/jsoup"),
    ("unofficial-calcom-slots-go", "calcom/cal.com"),
    ("unofficial-zulip-markdown-go", "zulip/zulip"),
    ("unofficial-appwrite-query-go", "appwrite/sdk-for-php"),
]

INK = "#191919"
MUTED = "#666666"
GRID = "#e8e8e8"
AXIS = "#cccccc"
BLUE = "#257de0"
BG = "#ffffff"
SANS = "system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

MEDIA = """<style>
@media (prefers-reduced-motion: no-preference) {
  .w { animation: wave 4s ease-in-out infinite; }
  @keyframes wave { 0%, 100% { opacity: .14 } 50% { opacity: .92 } }
  .b { animation: breathe 4s ease-in-out infinite; }
  @keyframes breathe { 0%, 100% { transform: scaleX(1) } 50% { transform: scaleX(.982) } }
}
</style>"""


class DataError(RuntimeError):
    pass


def esc(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def load_repo(name: str, upstream: str) -> dict:
    repo = SHOWCASES / name
    if not repo.is_dir():
        raise DataError(f"{name}: not found under {SHOWCASES} "
                        "(set SHOWCASES to the showcase checkout)")
    public = json.loads((repo / "bench/PUBLIC.json").read_text())
    verify = (repo / "verify.sh").read_text()
    m = re.search(r"^EXPECTED_CASES=(\d+)$", verify, re.M)
    if not m:
        raise DataError(f"{name}: EXPECTED_CASES not found in verify.sh")
    cases = int(m.group(1))
    median = public["median"]
    if not isinstance(median, (int, float)) or median <= 0:
        raise DataError(f"{name}: invalid median in PUBLIC.json")
    return {
        "name": name,
        "short": name.removeprefix("unofficial-").removesuffix("-go"),
        "upstream": upstream,
        "cases": cases,
        "median": float(median),
        "runs": int(public["runs"]),
        "metric": public["metric"],
        "date": public["date"],
    }


def glyph(row: int, col: int) -> tuple[str, bool]:
    h = hashlib.sha256(f"{row}:{col}".encode()).digest()
    kind = h[0] % 100
    blue = h[1] % 7 == 0
    if kind < 35:
        return "v", blue
    if kind < 65:
        return "h", blue
    if kind < 85:
        return "d", blue
    return "o", blue


def mark(kind: str, cx: float, cy: float, colour: str) -> str:
    if kind == "v":
        return (f'<line x1="{cx}" y1="{cy - 5}" x2="{cx}" y2="{cy + 5}" '
                f'stroke="{colour}" stroke-width="2" stroke-linecap="round"/>')
    if kind == "h":
        return (f'<line x1="{cx - 5}" y1="{cy}" x2="{cx + 5}" y2="{cy}" '
                f'stroke="{colour}" stroke-width="2" stroke-linecap="round"/>')
    if kind == "d":
        return (f'<line x1="{cx - 4}" y1="{cy + 4}" x2="{cx + 4}" y2="{cy - 4}" '
                f'stroke="{colour}" stroke-width="2" stroke-linecap="round"/>')
    return f'<circle cx="{cx}" cy="{cy}" r="1.8" fill="{colour}"/>'


def field(cols: int, rows: int, x0: float, y0: float, dx: float, dy: float,
          step: float) -> str:
    out = []
    for r in range(rows):
        for c in range(cols):
            kind, blue = glyph(r, c)
            colour = BLUE if blue else INK
            delay = -((c + r * 3) * step)
            out.append(f'<g class="w" style="animation-delay:{delay:.2f}s">'
                       f'{mark(kind, x0 + c * dx, y0 + r * dy, colour)}</g>')
    return "\n".join(out)


def hero_svg() -> str:
    body = field(44, 5, 41, 42, 26, 26, 0.045)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 180" width="1200" height="180" role="img" aria-label="Animated glyph field">
{MEDIA}
<rect width="1200" height="180" fill="{BG}"/>
{body}
</svg>
"""


def nice_axis(maximum: float) -> tuple[float, list[float]]:
    for limit, step in ((5, 1), (10, 2), (20, 5), (25, 5), (30, 5), (40, 10),
                        (50, 10), (60, 10), (100, 20), (150, 25), (200, 50),
                        (300, 50), (500, 100)):
        if limit >= maximum:
            return float(limit), [float(t) for t in range(0, limit + 1, step)]
    raise DataError(f"no axis for {maximum}")


def runs_note(repos: list[dict]) -> str:
    counts = {r["runs"] for r in repos}
    if len(counts) == 1:
        return f"over {counts.pop()} runs after warmup"
    return f"over {min(counts)}-{max(counts)} runs after warmup"


def num(value: float) -> str:
    return f"{value:g}"


def proof_svg(repos: list[dict]) -> str:
    width, height = 1200, 352
    maximum, ticks = nice_axis(max(r["median"] for r in repos))
    plot_x, plot_w = 250, 866
    label_x = 28
    top = 108
    row_h = 48
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Case count and median speedup for the four ports">',
        MEDIA,
        f'<rect width="{width}" height="{height}" fill="{BG}"/>',
        f'<text x="{label_x}" y="40" font-family="{SANS}" font-size="20" font-weight="600" fill="{INK}">Four upstreams, frozen corpora</text>',
        f'<text x="{label_x}" y="62" font-family="{SANS}" font-size="12" fill="{MUTED}">Cases pinned in verify.sh · median speedup {runs_note(repos)} from bench/PUBLIC.json</text>',
    ]
    for i, t in enumerate(ticks):
        x = plot_x + plot_w * t / maximum
        parts.append(f'<line x1="{x:.1f}" y1="{top - 18}" x2="{x:.1f}" y2="{top + row_h * len(repos) - 14}" stroke="{GRID}" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{top + row_h * len(repos) + 6}" font-family="{MONO}" font-size="11" fill="{MUTED}" text-anchor="middle">{num(t)}×</text>')
    for i, repo in enumerate(repos):
        y = top + i * row_h
        bw = plot_w * repo["median"] / maximum
        metric = "wall" if repo["metric"] == "wall" else "loop"
        parts.append(f'<text x="{label_x}" y="{y + 8}" font-family="{MONO}" font-size="14" fill="{INK}">{esc(repo["short"])}</text>')
        parts.append(f'<text x="{label_x}" y="{y + 26}" font-family="{SANS}" font-size="11" fill="{MUTED}">{esc(repo["upstream"])} · {metric}</text>')
        parts.append(f'<g class="b" style="transform-origin:{plot_x}px 0">')
        parts.append(f'<rect x="{plot_x}" y="{y - 4}" width="{bw:.1f}" height="16" rx="4" fill="{BLUE}"/>')
        parts.append("</g>")
        parts.append(f'<text x="{plot_x + bw + 10:.1f}" y="{y + 8}" font-family="{MONO}" font-size="14" font-weight="600" fill="{INK}">{num(repo["median"])}×</text>')
        parts.append(f'<text x="{width - label_x}" y="{y + 8}" font-family="{MONO}" font-size="13" fill="{INK}" text-anchor="end">{repo["cases"]} cases</text>')
    parts.append(f'<line x1="{plot_x}" y1="{top + row_h * len(repos) - 14}" x2="{plot_x + plot_w}" y2="{top + row_h * len(repos) - 14}" stroke="{AXIS}" stroke-width="1"/>')
    parts.append(f'<text x="{label_x}" y="{height - 14}" font-family="{SANS}" font-size="11" fill="{MUTED}">Source: bench/PUBLIC.json and verify.sh in each repository · every figure is generated, never hand-edited</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def card_svg(repo: dict) -> str:
    width, height = 560, 150
    body = field(8, 3, 452, 34, 13, 18, 0.06)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{esc(repo["name"])}: {repo["cases"]} corpus cases, {num(repo["median"])}x median">
{MEDIA}
<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" fill="{BG}" stroke="{GRID}"/>
<text x="24" y="40" font-family="{MONO}" font-size="17" font-weight="600" fill="{INK}">{esc(repo["name"])}</text>
<text x="24" y="62" font-family="{SANS}" font-size="12" fill="{MUTED}">{esc(repo["upstream"])}</text>
<text x="24" y="92" font-family="{SANS}" font-size="11" fill="{MUTED}">corpus cases</text>
<text x="24" y="122" font-family="{MONO}" font-size="28" font-weight="600" fill="{INK}">{repo["cases"]}</text>
<text x="220" y="92" font-family="{SANS}" font-size="11" fill="{MUTED}">median speedup</text>
<text x="220" y="122" font-family="{MONO}" font-size="28" font-weight="600" fill="{BLUE}">{num(repo["median"])}×</text>
{body}
</svg>
"""


def version(svg: str) -> str:
    return hashlib.sha256(svg.encode()).hexdigest()[:10]


def readme(repos: list[dict], svgs: dict[str, str]) -> str:
    total = sum(r["cases"] for r in repos)
    cards = "\n".join(
        f'<a href="https://github.com/pietroschiona/{r["name"]}">'
        f'<img src="assets/repo-{r["short"]}.svg?v={version(svgs["repo-" + r["short"]])}" '
        f'width="560" alt="{esc(r["name"])}: {r["cases"]} corpus cases, {num(r["median"])}x median"></a>'
        for r in repos
    )
    return f"""# Pietro Schiona

Independent Go ports of production libraries, verified byte-for-byte against the upstream at a pinned commit: {total} corpus cases across four upstreams. Every number on this page is generated from recorded evidence, and every chart can be regenerated and checked.

<img src="assets/hero.svg?v={version(svgs["hero"])}" width="1200" alt="Animated glyph field">

<img src="assets/proof.svg?v={version(svgs["proof"])}" width="1200" alt="Case count and median speedup for the four ports">

{cards}

## Other public projects

- [MetaOpenCoach](https://github.com/pietroschiona/MetaOpenCoach) — turns a methodology document into a local-first coaching web app (Python builder, Node.js/Express template, encrypted local database). README in English and Italian.
- [trading_alpha_tennis](https://github.com/pietroschiona/trading_alpha_tennis) — Siamese + XGBoost ATP match model, published with an honest negative walk-forward result.
- [acid-synth](https://github.com/pietroschiona/acid-synth) — acid synthesizer: pure-C DSP kernel, C++ VST3 wrapper and standalone builds, 31 unit tests.
"""


def build() -> dict[str, str]:
    repos = [load_repo(name, upstream) for name, upstream in REPOS]
    svgs = {"hero": hero_svg(), "proof": proof_svg(repos)}
    for repo in repos:
        svgs[f"repo-{repo['short']}"] = card_svg(repo)
    files = {f"assets/{key}.svg": svg for key, svg in svgs.items()}
    files["README.md"] = readme(repos, svgs)
    return files


def main(argv: list[str]) -> int:
    files = build()
    if "--check" in argv:
        bad = []
        with tempfile.TemporaryDirectory() as tmp:
            for rel, text in files.items():
                tmp_path = Path(tmp) / rel
                tmp_path.parent.mkdir(parents=True, exist_ok=True)
                tmp_path.write_text(text)
                target = ROOT / rel
                if not target.exists() or target.read_text() != text:
                    bad.append(rel)
        for rel in bad:
            print(f"profile: FAIL {rel} (run: python3 scripts/profile_svg.py)")
        if bad:
            return 3
        print("profile: ok")
        return 0
    for rel, text in files.items():
        target = ROOT / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    print(f"profile: wrote {len(files)} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
