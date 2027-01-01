# bloodmotion <img src="assets/logo.png" align="right" width="110" alt="bloodmotion logo" />

A zero-dependency Python interface and fluent HTML/GSAP/`matplotlib` film builder for the [**bloodmotion**](https://github.com/bikinmotion/bloodmotion) HTML-to-Video CLI engine.

Build deterministic 1080p60 MP4, WebM, MOV, or GIF videos directly from Python or Google Colab — **without Chrome, Puppeteer, or a GPU**.

![bloodmotion-py intro](assets/bloodmotion_py_intro.gif)

*Full 1080p60 MP4 with audio: [assets/bloodmotion_py_intro.mp4](assets/bloodmotion_py_intro.mp4)*

## Installation

```bash
pip install bloodmotion
```

### Local macOS / Linux

```python
import bloodmotion as bm

bm.install()
print(bm.doctor())
```

### Google Colab

```python
import bloodmotion as bm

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

![Quick Start preview](assets/hello.gif)

## Embedding `matplotlib` Figures

```python
import matplotlib.pyplot as plt
import bloodmotion as bm

fig, ax = plt.subplots(figsize=(9, 4.5), facecolor="#111622")
ax.set_facecolor("#111622")
ax.plot([1, 2, 3, 4, 5], [10, 18, 25, 39, 54], color="#38BDF8", linewidth=3)
ax.tick_params(colors="#B0C0D6")

(
    bm.Film(fps=60)
    .add_plot(fig, eyebrow="01 / METRICS", title="Quarterly Growth", duration=5.0)
    .render("growth.mp4", quality="high")
)
```

![Quarterly Growth matplotlib film preview](assets/growth.gif)

## Batch Rendering from `pandas.DataFrame`

```python
import pandas as pd
import bloodmotion as bm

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
