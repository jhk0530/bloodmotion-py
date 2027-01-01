# bloodmotion

[![PyPI version](https://img.shields.io/pypi/v/bloodmotion.svg)](https://pypi.org/project/bloodmotion/)
[![Python versions](https://img.shields.io/pypi/pyversions/bloodmotion.svg)](https://pypi.org/project/bloodmotion/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A zero-dependency Python interface and fluent HTML/GSAP/`matplotlib` film builder for the [**bloodmotion**](https://github.com/bikinmotion/bloodmotion) HTML-to-Video CLI engine.

Build deterministic 1080p60 MP4, WebM, MOV, or GIF videos directly from Python or Google Colab — **without Chrome, Puppeteer, or a GPU**.

## Installation

```bash
pip install bloodmotion
```

### Installing the Native CLI (`install()` vs. `setup_colab()`)

Choose the setup helper that matches your environment:

**Local macOS / Linux** 

```python
import bloodmotion as bm

bm.install()
print(bm.doctor())
```

- installs the `bloodmotion` CLI binary only (assumes `ffmpeg` is installed separately, e.g. `brew install ffmpeg`)

**Google Colab** 

```python
import bloodmotion as bm

bm.setup_colab()
```

- wraps `bm.install()` and `bm.doctor()`, automatically adds `~/.local/bin` to the active session `PATH`, and installs `ffmpeg` via `apt-get` if missing.


## Quick Start

```python
import bloodmotion as bm

film = (
    bm.Film(width=1920, height=1080, fps=60, accent="#FF5C70")
    .add_scene(
        eyebrow="01 / INTRO",
        title="HTML to Video in Python",
        subtitle="Zero browser, zero Puppeteer — deterministic 60fps rendering.",
        duration=4.0,
    )
    .add_scene(
        eyebrow="02 / WORKFLOW",
        title="Check, Snapshot, Render",
        subtitle="Validate layout & WCAG contrast before encoding.",
        duration=4.0,
        layout="left",
    )
)

film_dir = film.write("my_film")
print(bm.check(film_dir))
print(bm.snapshot(film_dir, review=True))
print(bm.render(film_dir, output="hello_py.mp4", quality="high", fps=60))
```

<details>
<summary>How this works (step-by-step)</summary>

1. **Compose the film (`bm.Film`, `.add_scene`)**: Defines a `1920×1080`, `60fps` dark canvas with accent color `#FF5C70`, then chains two 4-second scenes (`0–4s` centered, `4–8s` left-aligned). Each `eyebrow`, `title`, and `subtitle` gets automatic staggered GSAP entrance and exit animations.

2. **Generate an offline folder (`film.write("my_film")`)**: Writes `my_film/index.html` (with a paused deterministic `window.__timelines = { main: tl }`) and copies the bundled local `gsap.min.js` so zero network requests are needed.

3. **Validate & inspect (`bm.check`, `bm.snapshot`)**: Runs `bloodmotion check --json` to verify syntax, layout overflow, and WCAG contrast, then extracts beat/seam review contact sheets (`review-beats.jpg`, `review-seam-*.jpg`) before encoding.

4. **Render (`bm.render`)**: Encodes `my_film/` to an 8-second `1080p60` MP4 (`hello_py.mp4`). Switch to `quality="draft"` for faster iteration while editing.

</details>

## Google Colab Quick Start 

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/jhk0530/bloodmotion-py/blob/main/examples/colab_quickstart.ipynb)

### 1. Install
Run `!pip install -q bloodmotion` to install `bloodmotion` module. 

```bash
!pip install -q bloodmotion # Quietly install
```

After install bloodmotion, run `bm.setup_colab()` once per Colab runtime to install the native `bloodmotion` CLI, configure `PATH`, and ensure `ffmpeg` is available.

```python
import bloodmotion as bm

bm.setup_colab()
```

### 2. Make film

```python
film_dir = (
    bm.Film(fps=60, accent="#FF5C70")
    .add_scene(
        "Hello Colab",
        eyebrow="01 / DEMO",
        subtitle="Rendered natively without Chrome or a GPU.",
        duration=4.0,
    )
    .write("/content/my_film")
)

bm.snapshot(film_dir, review=True)  # Displays contact sheets inline
```

### 3. Render

```python
res = bm.render(film_dir, output="/content/demo.mp4", quality="high", fps=60)
res            # Plays MP4 inline via base64 <video>
res.download() # Triggers browser download in Colab
```

See [examples/colab_quickstart.ipynb](examples/colab_quickstart.ipynb) for a complete notebook.

## Embedding `matplotlib` Figures in a Film

Suppose you have a `matplotlib` figure like the one below and want to animate it into a video scene:

![Matplotlib figure rendered with bloodmotion](matplotlib.png)

<details>
<summary>Show <code>matplotlib</code> figure code</summary>

```python
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(9, 4.5), facecolor="#111622")
ax.set_facecolor("#111622")
ax.plot([1, 2, 3, 4, 5], [10, 18, 25, 39, 54], color="#38BDF8", linewidth=3)
ax.tick_params(colors="#B0C0D6")
```

</details>

</br>

Pass the `Figure` directly to `Film.add_plot()` — `bloodmotion` automatically exports it as a crisp retina PNG and animates it into the scene:

```python
(
    bm.Film(fps=60)
    .add_plot(fig, eyebrow="01 / METRICS", title="Quarterly Growth", duration=5.0)
    .render("growth.mp4", quality="high")
)
```


## Batch Rendering from `list[dict]` or `pandas.DataFrame`

```python
from pathlib import Path
import bloodmotion as bm

# 1. Create a reusable template film with {{variable}} placeholders
template_dir = (
    bm.Film(fps=60)
    .add_scene(
        eyebrow="QUARTERLY REPORT",
        title="{{title}}",
        subtitle="Growth: {{delta}}",
        duration=3.0,
    )
    .write("template_film")
)

# 2. Render one MP4 per row from a list[dict] ...
rows = [
    {"name": "q1", "title": "Q1 Summary", "delta": "+14.2%"},
    {"name": "q2", "title": "Q2 Summary", "delta": "+21.8%"},
]

Path("out").mkdir(exist_ok=True)
bm.render(template_dir, output="out/{name}.mp4", batch=rows, quality="high")

# ... or directly from a pandas DataFrame
import pandas as pd

df = pd.DataFrame(rows)
bm.render(template_dir, output="out/{name}.mp4", batch=df, quality="high")
```

## API Overview

| Category | Functions / Classes |
|---|---|
| **Binary & Setup** | `find_bloodmotion()`, `available()`, `version()`, `doctor()`, `install()` |
| **CLI Wrappers** | `check()`, `snapshot()`, `render()` |
| **Film Builder** | `Film`, `Film.add_scene()`, `Film.add_plot()`, `Film.add_audio()`, `Film.write()` |
| **Colab & Jupyter** | `setup_colab()`, `in_colab()`, `in_notebook()`, `display_video()`, `display_snapshots()`, `download()` |

## License

MIT License — see [LICENSE](LICENSE).

*(Note: Bundled `gsap.min.js` is distributed under the [GSAP Standard License](https://gsap.com/licensing/).)*
