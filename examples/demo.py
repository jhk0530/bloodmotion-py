"""Runnable demo for the bloodmotion Python package."""

from pathlib import Path
import tempfile

import bloodmotion as bm


def main() -> None:
    print("bloodmotion available:", bm.available())
    if bm.available():
        print("version:", bm.version())

    film = (
        bm.Film(width=1920, height=1080, fps=60, accent="#38BDF8", title="Python Demo")
        .add_scene(
            eyebrow="01 / PYTHON",
            title="bloodmotion for Python",
            subtitle="Deterministic 1080p60 HTML-to-Video rendering with zero browser.",
            duration=3.5,
        )
        .add_scene(
            eyebrow="02 / FLUENT API",
            title="Write, Check, Snapshot, Render",
            subtitle="Supports matplotlib figures, local audio, and DataFrame batching.",
            duration=3.5,
            layout="left",
        )
    )

    with tempfile.TemporaryDirectory(prefix="bm_py_demo_") as tmp:
        film_dir = film.write(Path(tmp) / "film")
        print(film)

        if bm.available():
            chk = bm.check(film_dir)
            print(chk)
            snap = bm.snapshot(film_dir, at=[1.5, 5.0])
            print(snap)
            out_mp4 = Path(tmp) / "demo.mp4"
            res = bm.render(film_dir, output=out_mp4, quality="draft", fps=30)
            print(res)


if __name__ == "__main__":
    main()
