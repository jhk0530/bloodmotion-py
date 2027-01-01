# Google Colab Guide

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/jhk0530/bloodmotion-py/blob/main/examples/colab_quickstart.ipynb)

## 1. Install & One-Line Setup

```python
!pip install -q bloodmotion

import bloodmotion as bm
bm.setup_colab()
```

`bm.setup_colab()` installs the native `bloodmotion` CLI binary, adds `~/.local/bin` to the active session `PATH`, ensures `ffmpeg` is available via `apt-get`, and prints `bm.doctor()`.

## 2. Create, Inspect, and Play Inline

Both `SnapshotResult` and `RenderResult` implement `_repr_html_()` so review sheets and rendered MP4/GIF players appear directly inside Colab cells:

```python
film = bm.Film(fps=60, accent="#FF5C70")
film.add_scene(
    eyebrow="01 / COLAB",
    title="Hello Colab",
    subtitle="Rendered natively without Chrome or a GPU.",
    duration=4.0,
)

film_dir = film.write("/content/my_film")
bm.snapshot(film_dir, review=True)  # Displays contact sheets inline
```

```python
res = bm.render(film_dir, output="/content/demo.mp4", quality="high", fps=60)
res            # Plays MP4 inline via base64 <video>
res.download() # Downloads MP4 to your browser
```
