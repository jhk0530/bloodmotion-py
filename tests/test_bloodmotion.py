"""Unit and live CLI integration tests for bloodmotion."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import bloodmotion as bm
from bloodmotion.cli import _serialize_batch


class FakeFigure:
    """Minimal duck-typed matplotlib Figure for zero-dependency testing."""

    def savefig(self, path: Path, **kwargs: object) -> None:
        # 1x1 transparent PNG bytes
        png = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
            b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\x0bIDATx\x9cc\x00\x01"
            b"\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
        )
        Path(path).write_bytes(png)


class FakeDataFrame:
    """Minimal duck-typed pandas DataFrame."""

    def to_dict(self, orient: str = "records") -> list[dict[str, str]]:
        assert orient == "records"
        return [{"name": "a", "title": "Alpha"}, {"name": "b", "title": "Beta"}]


class TestBloodmotion(unittest.TestCase):
    def test_film_scene_chaining(self) -> None:
        film = (
            bm.Film(width=1920, height=1080, fps=60)
            .add_scene("First", duration=3.0)
            .add_scene("Second", subtitle="Details", duration=4.5)
        )
        self.assertEqual(len(film.scenes), 2)
        self.assertEqual(film.scenes[0].start, 0.0)
        self.assertEqual(film.scenes[1].start, 3.0)
        self.assertAlmostEqual(film.duration, 7.5)

    def test_write_film_with_plot_and_audio(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            fake_mp3 = tmp_path / "bgm.mp3"
            fake_mp3.write_bytes(b"ID3")

            film = (
                bm.Film(title="A & B <Demo>")
                .add_scene("Hello & World", eyebrow="01 / TEST", duration=3.0)
                .add_plot(FakeFigure(), title="Chart Scene", duration=4.0)
                .add_audio(fake_mp3, volume=0.5)
            )
            out_dir = film.write(tmp_path / "film")

            self.assertTrue((out_dir / "index.html").is_file())
            self.assertTrue((out_dir / "gsap.min.js").is_file())
            self.assertTrue((out_dir / "assets" / "scene-2.png").is_file())
            self.assertTrue((out_dir / "bgm.mp3").is_file())

            html = (out_dir / "index.html").read_text(encoding="utf-8")
            self.assertIn('data-duration="7"', html)
            self.assertIn("Hello &amp; World", html)
            self.assertIn("assets/scene-2.png", html)
            self.assertIn('data-volume="0.5"', html)
            self.assertIn("window.__hfVariables", html)
            self.assertIn("window.__timelines = { main: tl };", html)

    def test_serialize_batch_dataframe_and_list(self) -> None:
        path_str, tmp_path, records = _serialize_batch(FakeDataFrame())
        try:
            self.assertIsNotNone(tmp_path)
            self.assertEqual(len(records or []), 2)
            data = json.loads(Path(path_str).read_text(encoding="utf-8"))
            self.assertEqual(len(data), 2)
            self.assertEqual(data[0]["title"], "Alpha")
        finally:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)

        path_str2, tmp_path2, _ = _serialize_batch([{"name": "x"}])
        try:
            data2 = json.loads(Path(path_str2).read_text(encoding="utf-8"))
            self.assertEqual(data2, [{"name": "x"}])
        finally:
            if tmp_path2 is not None:
                tmp_path2.unlink(missing_ok=True)

    @unittest.skipUnless(bm.available(), "bloodmotion CLI not installed")
    def test_live_check_snapshot_and_render(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            film = (
                bm.Film(fps=30)
                .add_scene(
                    "Python Live Test",
                    eyebrow="01 / LIVE",
                    subtitle="Verified via bloodmotion CLI",
                    duration=2.0,
                )
            )
            film_dir = film.write(tmp_path / "film")

            chk = bm.check(film_dir)
            self.assertTrue(chk.ok)
            self.assertTrue(chk.supported)
            self.assertEqual(chk.errors, [])
            self.assertEqual(chk.warnings, [])

            snap = bm.snapshot(film_dir, at=[1.0])
            self.assertTrue(snap.ok)
            self.assertGreaterEqual(len(snap.frames), 1)

            out_mp4 = tmp_path / "out.mp4"
            res = bm.render(film_dir, output=out_mp4, quality="draft", fps=30)
            self.assertTrue(res.ok)
            self.assertTrue(out_mp4.is_file())
            self.assertGreater(out_mp4.stat().st_size, 0)

            # Notebook inline HTML rendering helpers
            snap_html = snap._repr_html_()
            self.assertIn("data:image/", snap_html)
            vid_html = res._repr_html_()
            self.assertIn("<video", vid_html)
            self.assertIn("data:video/mp4;base64,", vid_html)

    def test_notebook_helpers_and_embed_limit(self) -> None:
        self.assertFalse(bm.in_colab())
        with tempfile.TemporaryDirectory() as tmp:
            gif = Path(tmp) / "clip.gif"
            gif.write_bytes(b"GIF89a")
            markup = bm.display_video(gif, width=480)
            # Without IPython installed, returns raw HTML string
            html_str = markup.data if hasattr(markup, "data") else str(markup)
            self.assertIn("data:image/gif;base64,", html_str)
            self.assertIn("max-width:480px", html_str)

            # Oversized video falls back to download notice
            from bloodmotion.notebook import video_html

            notice = video_html(gif, max_embed_mb=0.0)
            self.assertIn("Exceeds inline embed limit", notice)

            # Batch template path renders all generated files in the output dir
            out_dir = Path(tmp) / "batch_out"
            out_dir.mkdir()
            (out_dir / "q1.mp4").write_bytes(b"ftypmp42")
            (out_dir / "q2.mp4").write_bytes(b"ftypmp42")
            batch_html = video_html(out_dir / "{name}.mp4")
            self.assertIn("q1.mp4", batch_html)
            self.assertIn("q2.mp4", batch_html)
            self.assertIn("data:video/mp4;base64,", batch_html)


if __name__ == "__main__":
    unittest.main()
