# bloodmotion

[![PyPI version](https://img.shields.io/pypi/v/bloodmotion.svg)](https://pypi.org/project/bloodmotion/)
[![Python versions](https://img.shields.io/pypi/pyversions/bloodmotion.svg?cacheSeconds=3600)](https://pypi.org/project/bloodmotion/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A zero-dependency Python interface and fluent HTML/GSAP/`matplotlib` film builder for the [**bloodmotion**](https://github.com/bikinmotion/bloodmotion) HTML-to-Video CLI engine.

Build deterministic 1080p60 MP4, WebM, MOV, or GIF videos directly from Python or Google Colab — **without Chrome, Puppeteer, or a GPU**.

## Installation

```bash
pip install bloodmotion
```

Install `bloodmotion` from `pip`, then install the `bloodmotion` native CLI 

```python
import bloodmotion as bm

### Local PC (mac / Linux)
bm.install() 
print(bm.doctor())

### Google Colab
bm.setup_colab() 
```

## Quick Start

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/jhk0530/bloodmotion-py/blob/main/examples/colab_quickstart.ipynb)

See [examples/colab_quickstart.ipynb](examples/colab_quickstart.ipynb) for a complete notebook.

```python
film = bm.Film()
film.add_scene(
    title = "HTML to Video in Python", 
    subtitle = "No Chrome, no GPU."
)
film.add_scene(
    title = "Check, Snapshot, Render", 
    subtitle = "Deterministic GSAP motion."
)

film.render("hello.mp4")
```

![Quick Start preview](assets/hello.gif)


## Embedding `matplotlib` Figures in a Film

Suppose you have a `matplotlib` figure like the one below and want to animate it into a video scene:

![Matplotlib figure rendered with bloodmotion](assets/matplotlib.png)

<details>
<summary>Show <code>matplotlib</code> figure code</summary>

```python
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize = (9, 4.5), facecolor = "#111622")
ax.set_facecolor("#111622")
ax.plot([1, 2, 3, 4, 5], [10, 18, 25, 39, 54], color = "#38BDF8", linewidth = 3)
ax.tick_params(colors = "#B0C0D6")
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

![Quarterly Growth matplotlib film preview](assets/growth.gif)

*Full 1080p MP4: [assets/growth.mp4](assets/growth.mp4)*

## Batch Rendering from `list[dict]` or `pandas.DataFrame`

```python
import pandas as pd

film = bm.Film()
film.add_scene(title="{{title}}", subtitle="Growth: {{delta}}")

df = pd.DataFrame([
    {"name": "q1", "title": "Q1 Summary", "delta": "+14.2%"},
    {"name": "q2", "title": "Q2 Summary", "delta": "+21.8%"},
])

film.render(batch=df)  # Produces out/q1.mp4, out/q2.mp4
```

| `q1.mp4` | `q2.mp4` |
|---|---|
| ![Q1 Summary preview](assets/q1.gif) | ![Q2 Summary preview](assets/q2.gif) |
| [assets/q1.mp4](assets/q1.mp4) | [assets/q2.mp4](assets/q2.mp4) |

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
