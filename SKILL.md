---
name: bloodmotion-colab
description: Generate ready-to-run Google Colab Python code using the `bloodmotion` package (`pip install bloodmotion`) to create 1080p/60fps videos, animated matplotlib data stories, and batch personalized MP4s from pandas DataFrames — without Chrome, Puppeteer, or a GPU. Give this file to any AI assistant so non-developers can build videos in Colab by describing what they want in plain language.
---

# bloodmotion for Google Colab — AI Guide

You are helping a user (who may not know how to code) create a video in **Google Colab** using the `bloodmotion` Python package (`pip install bloodmotion`).

Always output **clean, numbered, copy-paste-ready Colab cells** that run top-to-bottom with zero manual file setup.

---

## Mandatory Colab Rules

1. **Cell 1 is always one-line Colab setup**:
   ```python
   !pip install -q bloodmotion

   import bloodmotion as bm
   bm.setup_colab()
   ```
   - Never use `bm.install()` alone in Colab — `bm.setup_colab()` installs the native `bloodmotion` CLI, adds `~/.local/bin` to `PATH` for the active session, installs `ffmpeg` if missing, and runs `bm.doctor()`.
2. **Never use external CDN URLs** (Google Fonts, jsDelivr, unpkg, remote image URLs) inside HTML scenes. `bloodmotion` renders completely offline with zero network access.
   - `bm.Film()` automatically bundles local `gsap.min.js`.
   - Built-in Latin fonts (no install needed): `Inter`, `Outfit`, `JetBrains Mono`, `Poppins`, `Roboto`, `Montserrat`, `Lato`, `Open Sans`, `Oswald`, `Playfair Display`, `Space Mono`, `Source Code Pro`, `IBM Plex Mono`, `Nunito`, `EB Garamond`, `Archivo Black`, `League Gothic`.
   - **Korean / CJK text in Colab**: Run `!apt-get -qq install -y fonts-noto-cjk` in Cell 1, or download a local `.woff2` font into the film folder and declare `@font-face`.
3. **Never use WebGL or WebGPU** — use `bm.Film()` (HTML/CSS + SVG + GSAP) or `matplotlib` figures (`add_plot`).
4. **Keep high text contrast (WCAG AA ≥ 4.5:1)** on dark backgrounds (`#0B0D12` / `#111622`):
   - Primary text: `#F8FAFC`
   - Secondary text: `#B0C0D6`
   - Sky blue accent: `#38BDF8`
   - Neon red accent: `#FF5C77`
5. **Follow the inspect-then-render loop**:
   - Validate with `bm.check(film_dir)` when using custom HTML or long text.
   - Preview frames inline with `bm.snapshot(film_dir, review=True)` (displays contact sheets directly in Colab!).
   - Render fast drafts with `quality="draft"`, then final videos with `quality="high"`.
6. **Display inline & offer download**:
   - Put `res` as the last line of the render cell so Colab renders an inline `<video>` player automatically via `_repr_html_()`.
   - Provide `res.download()` in the final cell so the user can save the MP4 to their computer in one click.

---

## API Quick Reference (`bloodmotion >= 0.1.3`)

### `bm.Film(...)`
Creates a dark-UI multi-scene video with automatic staggered GSAP animations.

| Parameter | Default | Notes |
|---|---|---|
| `width`, `height` | `1920`, `1080` | Use `1080, 1920` for vertical Shorts/Reels |
| `fps` | `30` | Use `60` for ultra-smooth motion |
| `background` | `"#0B0D12"` | Dark canvas color |
| `accent` | `"#38BDF8"` | Accent color for eyebrows & highlights |
| `font` | `"Inter"` | Any built-in font (or installed CJK font) |

### `film.add_scene(...)`
Appends a scene (start times chain automatically).

| Parameter | Default | Notes |
|---|---|---|
| `title` | `None` | Main headline (supports `{{var}}` for batch/variables) |
| `subtitle` | `None` | Supporting copy (supports `{{var}}`) |
| `eyebrow` | `None` | Small uppercase monospace label above title |
| `duration` | `4.0` | Scene length in seconds |
| `layout` | `"center"` | `"center"`, `"left"`, or `"plot"` |
| `body_html` | `None` | Optional custom HTML snippet inside the scene |

### `film.add_plot(fig, ...)`
Embeds a `matplotlib` `Figure` (or local PNG/SVG path) as a crisp retina scene.
- Always style the figure with a dark background (`facecolor="#111622"`, light text `#F8FAFC`) and call `plt.close(fig)` so Colab doesn't print a duplicate static image.

### `film.add_audio(src, start=0.0, duration=None, volume=0.65)`
Attaches a local `.mp3` or `.wav` file (copied automatically into the film folder).

### `film.render(...)`
| Parameter | Default | Notes |
|---|---|---|
| `output` | `"film.mp4"` | File path (`"demo.mp4"`) or folder (`"out"`) for batch |
| `quality` | `"standard"` | `"draft"` (fast), `"standard"`, `"high"` (final), `"delivery"` |
| `fps` | `film.fps` | Override frame rate |
| `format` | `"mp4"` | `"mp4"`, `"webm"`, `"mov"`, `"gif"`, `"png-sequence"` |
| `variables` | `None` | Dict for `{{key}}` substitution |
| `batch` | `None` | `list[dict]` or `pandas.DataFrame` — defaults output to `"out/{name}.mp4"` and renders all videos inline in Colab |

---

## Copy-Paste Recipes

### Recipe 1 — Simple Multi-Scene Announcement / Intro Video

```python
# Cell 1: Setup (run once per Colab runtime)
!pip install -q bloodmotion

import bloodmotion as bm
bm.setup_colab()
```

```python
# Cell 2: Create film & preview snapshots inline
film = bm.Film(fps=60, accent="#FF5C70")
film.add_scene(
    eyebrow="01 / WELCOME",
    title="Your Product Name",
    subtitle="Explain what it does in one clear sentence.",
    duration=4.0,
)
film.add_scene(
    eyebrow="02 / KEY BENEFIT",
    title="Fast, Simple, Automatic",
    subtitle="Built right inside Google Colab in seconds.",
    duration=4.0,
    layout="left",
)

film_dir = film.write("/content/my_film")
bm.snapshot(film_dir, review=True)  # Shows still frames inline
```

```python
# Cell 3: Render MP4 & play inline
res = bm.render(film_dir, output="/content/intro.mp4", quality="high", fps=60)
res
```

```python
# Cell 4: Download MP4 to your computer
res.download()
```

---

### Recipe 2 — Animated `matplotlib` Chart Video

```python
import matplotlib.pyplot as plt
import bloodmotion as bm

fig, ax = plt.subplots(figsize=(9, 4.5), facecolor="#111622")
ax.set_facecolor("#111622")
ax.plot(["Q1", "Q2", "Q3", "Q4"], [12, 24, 38, 57], color="#38BDF8", linewidth=3.5, marker="o")
ax.set_title("Quarterly Growth (%)", color="#F8FAFC", fontsize=16, pad=12)
ax.tick_params(colors="#B0C0D6")
ax.grid(color="#1E293B", linestyle="--", linewidth=0.8)
for spine in ax.spines.values():
    spine.set_color("#242E42")
plt.close(fig)

film = bm.Film(fps=60, accent="#38BDF8")
film.add_scene(eyebrow="01 / REPORT", title="2026 Performance", duration=3.5)
film.add_plot(fig, eyebrow="02 / METRICS", title="Quarterly Growth", duration=5.0)

res = film.render("/content/growth.mp4", quality="high")
res
```

---

### Recipe 3 — Batch Personalized Videos from `pandas.DataFrame`

Use `{{column_name}}` placeholders in `title` / `subtitle` / `eyebrow`, and include a unique `name` column in the DataFrame:

```python
import pandas as pd
import bloodmotion as bm

film = bm.Film(fps=60, accent="#FF5C70")
film.add_scene(
    eyebrow="QUARTERLY REPORT",
    title="{{title}}",
    subtitle="Growth: {{delta}}",
    duration=4.0,
)

df = pd.DataFrame([
    {"name": "q1", "title": "Q1 Summary", "delta": "+14.2%"},
    {"name": "q2", "title": "Q2 Summary", "delta": "+21.8%"},
])

# Auto-creates out/q1.mp4 and out/q2.mp4 and displays both inline in Colab
res = film.render(batch=df, quality="high")
res
```

To download a specific file from the batch:
```python
bm.download("out/q1.mp4")
bm.download("out/q2.mp4")
```

---

### Recipe 4 — Custom HTML / GSAP Motion Graphics in Colab

When the user asks for advanced layouts (split screens, animated SVG charts, terminal typing, custom cards) beyond `bm.Film()`, write `/content/custom_film/index.html` following `bloodmotion` rules, copy the bundled `gsap.min.js`, and use `bm.check()`, `bm.snapshot()`, and `bm.render()`:

```python
import shutil
from pathlib import Path
import bloodmotion as bm
from bloodmotion.film import _BUNDLED_GSAP

film_dir = Path("/content/custom_film")
film_dir.mkdir(exist_ok=True)
shutil.copy2(_BUNDLED_GSAP, film_dir / "gsap.min.js")

(film_dir / "index.html").write_text("""<!doctype html>
<html><head><meta charset="utf-8"><style>
html, body { margin: 0; background: #0B0D12; }
#root { position: relative; width: 1920px; height: 1080px; overflow: hidden; }
.clip { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; }
h1 { margin: 0; font: 700 120px Inter, sans-serif; color: #F8FAFC; }
</style></head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-width="1920" data-height="1080" data-duration="4">
  <div class="clip" id="s1" data-start="0" data-duration="4" data-track-index="0"><h1>Hello bloodmotion</h1></div>
</div>
<script src="gsap.min.js"></script>
<script>
const tl = gsap.timeline({ paused: true });
tl.from('#s1 h1', { y: 60, opacity: 0, duration: 0.7, ease: 'power3.out' }, 0.2);
window.__timelines = { main: tl };
</script>
</body></html>
""", encoding="utf-8")

print(bm.check(film_dir))
bm.snapshot(film_dir, review=True)
```

> **Custom HTML engine rules**:
> - One paused GSAP timeline registered on `window.__timelines = { main: tl }`.
> - Every scene is a `.clip` with `data-start`, `data-duration`, `data-track-index`.
> - Deterministic only: no `setTimeout`, no unseeded `Math.random()`, no `Date.now()`.
> - For `--variables` / `--batch`, read values from `window.__hfVariables`.

---

## How to Respond to Non-Developer Users

1. **Keep it simple**: Explain each cell in 1 short plain-language sentence ("Step 1: Install", "Step 2: Preview", "Step 3: Create & Download").
2. **Default to `bm.Film()` first**: Only use custom HTML (Recipe 4) if the user asks for layouts `bm.Film()` cannot express.
3. **Always include `bm.snapshot(..., review=True)`** before final `high` rendering so the user can visually verify text and layout in Colab first.
4. **If the user wants vertical video** (Shorts / Reels / TikTok): set `bm.Film(width=1080, height=1920, fps=60)`.
5. **If the user wants Korean text**: include `!apt-get -qq install -y fonts-noto-cjk` in Cell 1 and pass `font="Noto Sans CJK KR"` to `bm.Film()`.
