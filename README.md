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

### Installing the Native CLI 

```python
import bloodmotion as bm

### Local PC (mac / Linux)
bm.install() 
print(bm.doctor())

### Google Colab
bm.setup_colab() 
```


## Quick Start

```python
import bloodmotion as bm

film = bm.Film()
film.add_scene(title="HTML to Video in Python", subtitle="No Chrome, no GPU.")
film.add_scene(title="Check, Snapshot, Render", subtitle="Deterministic GSAP motion.")

film.render("hello.mp4")
```

<details>
<summary>Defaults & optional QA workflow (<code>check</code>, <code>snapshot</code>)</summary>

- `bm.Film()` defaults to `1920×1080`, `30fps`, dark background (`#0B0D12`), accent (`#38BDF8`), and `4.0s` per scene.
- `film.render()` automatically writes to a temporary folder and encodes `"film.mp4"` at `quality="standard"`.
- To save the HTML folder and inspect before rendering:

```python
film_dir = film.write("my_film")
print(bm.check(film_dir))                 # Check layout & WCAG contrast
print(bm.snapshot(film_dir, review=True)) # Extract beat/seam contact sheets
bm.render(film_dir, output="hello.mp4", quality="high", fps=60)
```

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
import pandas as pd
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

# 2. Render one MP4 per row directly into "out/" (auto-creates folder & uses `name` column)
df = pd.DataFrame(
    [
        ("q1", "Q1 Summary", "+14.2%"),
        ("q2", "Q2 Summary", "+21.8%"),
    ],
    columns=["name", "title", "delta"],
)

bm.render(template_dir, output="out", batch=df, quality="high")
# Produces: out/q1.mp4, out/q2.mp4, out/manifest.json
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
