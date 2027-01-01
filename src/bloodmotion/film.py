"""Fluent Python builder for offline HTML/CSS/GSAP/matplotlib bloodmotion films."""

from __future__ import annotations

import html as html_lib
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from .cli import (
    CheckResult,
    OutputFormat,
    Quality,
    RenderResult,
    SnapshotResult,
    check as cli_check,
    render as cli_render,
    snapshot as cli_snapshot,
)

SceneLayout = Literal["center", "left", "plot"]

_BUNDLED_GSAP = Path(__file__).resolve().parent / "assets" / "gsap.min.js"


@dataclass
class Scene:
    """Single scene specification inside a :class:`Film`."""

    id: str
    start: float
    duration: float
    title: str | None = None
    subtitle: str | None = None
    eyebrow: str | None = None
    layout: SceneLayout = "center"
    body_html: str | None = None
    plot: Any = None
    plot_dpi: int = 150
    plot_transparent: bool = True


@dataclass
class AudioTrack:
    """Local audio track attached to a :class:`Film`."""

    src: Path
    start: float = 0.0
    duration: float | None = None
    volume: float = 0.65
    track_index: int = 5


@dataclass
class Film:
    """Fluent builder for deterministic bloodmotion HTML/GSAP films."""

    width: int = 1920
    height: int = 1080
    fps: int = 30
    background: str = "#0B0D12"
    accent: str = "#38BDF8"
    font: str = "Inter"
    title: str = "bloodmotion film"
    composition_id: str = "main"
    scenes: list[Scene] = field(default_factory=list)
    audio: list[AudioTrack] = field(default_factory=list)

    @property
    def duration(self) -> float:
        """Total duration of all scenes in seconds."""
        return float(sum(s.duration for s in self.scenes))

    def add_scene(
        self,
        title: str | None = None,
        *,
        subtitle: str | None = None,
        eyebrow: str | None = None,
        duration: float = 4.0,
        layout: SceneLayout = "center",
        body_html: str | None = None,
        plot: Any = None,
        plot_dpi: int = 150,
        plot_transparent: bool = True,
        id: str | None = None,
    ) -> Film:
        """Append a scene with automatic sequential start timing."""
        if plot is not None and layout == "center":
            layout = "plot"

        idx = len(self.scenes) + 1
        scene_id = id or f"scene-{idx}"
        start = self.duration
        self.scenes.append(
            Scene(
                id=scene_id,
                start=start,
                duration=float(duration),
                title=title,
                subtitle=subtitle,
                eyebrow=eyebrow,
                layout=layout,
                body_html=body_html,
                plot=plot,
                plot_dpi=int(plot_dpi),
                plot_transparent=bool(plot_transparent),
            )
        )
        return self

    def add_plot(
        self,
        plot: Any,
        *,
        title: str | None = None,
        subtitle: str | None = None,
        eyebrow: str | None = None,
        duration: float = 5.0,
        dpi: int = 150,
        transparent: bool = True,
        id: str | None = None,
    ) -> Film:
        """Append a showcase scene embedding a matplotlib Figure or image path."""
        return self.add_scene(
            title=title,
            subtitle=subtitle,
            eyebrow=eyebrow,
            duration=duration,
            layout="plot",
            plot=plot,
            plot_dpi=dpi,
            plot_transparent=transparent,
            id=id,
        )

    def add_audio(
        self,
        src: str | Path,
        *,
        start: float = 0.0,
        duration: float | None = None,
        volume: float = 0.65,
        track_index: int = 5,
    ) -> Film:
        """Attach a local audio file (e.g. ``bgm.mp3``) to the film."""
        src_path = Path(src).expanduser().resolve()
        if not src_path.is_file():
            raise FileNotFoundError(f"Audio file not found: {src_path}")
        self.audio.append(
            AudioTrack(
                src=src_path,
                start=float(start),
                duration=None if duration is None else float(duration),
                volume=float(volume),
                track_index=int(track_index),
            )
        )
        return self

    def write(
        self,
        directory: str | Path | None = None,
        *,
        overwrite: bool = True,
        gsap_path: str | Path | None = None,
    ) -> Path:
        """Write a self-contained offline film directory with ``index.html`` and local GSAP."""
        if not self.scenes:
            raise ValueError(
                "Film has no scenes. Add at least one scene with `add_scene()` or `add_plot()`."
            )

        out_dir = (
            Path(tempfile.mkdtemp(prefix="bm_film_"))
            if directory is None
            else Path(directory).expanduser().resolve()
        )
        out_dir.mkdir(parents=True, exist_ok=True)
        assets_dir = out_dir / "assets"
        assets_dir.mkdir(parents=True, exist_ok=True)

        index_path = out_dir / "index.html"
        if index_path.exists() and not overwrite:
            raise FileExistsError(f"{index_path} already exists and overwrite=False.")

        # Bundle local gsap.min.js
        gsap_src = Path(gsap_path).expanduser().resolve() if gsap_path else _BUNDLED_GSAP
        if not gsap_src.is_file():
            raise FileNotFoundError(f"Local gsap.min.js not found: {gsap_src}")
        shutil.copy2(gsap_src, out_dir / "gsap.min.js")

        # Export plots & render scene blocks
        scene_blocks: list[str] = []
        tl_lines: list[str] = []
        for idx, scene in enumerate(self.scenes):
            plot_rel: str | None = None
            if scene.plot is not None:
                plot_rel = _export_plot(scene, assets_dir)
            scene_blocks.append(_render_scene_html(scene, plot_rel=plot_rel))
            tl_lines.extend(
                _render_scene_js(
                    scene,
                    has_plot=plot_rel is not None,
                    is_last=(idx == len(self.scenes) - 1),
                )
            )

        # Copy audio files & emit <audio> tags
        audio_blocks: list[str] = []
        total_dur = self.duration
        for track in self.audio:
            dest_name = track.src.name
            shutil.copy2(track.src, out_dir / dest_name)
            dur = track.duration if track.duration is not None else max(0.0, total_dur - track.start)
            audio_blocks.append(
                f'  <audio src="{html_lib.escape(dest_name)}" '
                f'data-start="{track.start:g}" data-duration="{dur:g}" '
                f'data-track-index="{track.track_index}" data-volume="{track.volume:g}"></audio>'
            )

        doc = _build_document_html(
            film=self,
            total_duration=total_dur,
            scene_html="\n\n".join(scene_blocks),
            audio_html="\n".join(audio_blocks),
            tl_js="\n".join(tl_lines),
        )
        index_path.write_text(doc, encoding="utf-8")
        return out_dir

    # Convenience methods directly on Film
    def check(self, *, strict: bool = False) -> CheckResult:
        """Write to a temp directory and run :func:`bloodmotion.check`."""
        return cli_check(self, strict=strict)

    def snapshot(
        self, *, review: bool = True, at: list[float] | float | None = None
    ) -> SnapshotResult:
        """Write to a temp directory and run :func:`bloodmotion.snapshot`."""
        return cli_snapshot(self, review=review, at=at)

    def render(
        self,
        output: str | Path = "film.mp4",
        *,
        quality: Quality = "standard",
        fps: float | None = None,
        format: OutputFormat = "mp4",
        **kwargs: Any,
    ) -> RenderResult:
        """Write to a temp directory and run :func:`bloodmotion.render`."""
        return cli_render(
            self,
            output=output,
            quality=quality,
            fps=self.fps if fps is None else fps,
            format=format,
            **kwargs,
        )

    def __str__(self) -> str:
        lines = [
            f"<Film {self.width}x{self.height} @ {self.fps}fps | "
            f"{self.duration:.1f}s | {len(self.scenes)} scene(s) | {len(self.audio)} audio>"
        ]
        for s in self.scenes:
            tag = " [plot]" if s.plot is not None else ""
            lines.append(
                f"  - {s.id} ({s.start:.1f}s -> {s.start + s.duration:.1f}s, "
                f"{s.layout}{tag}): {s.title or '(untitled)'}"
            )
        return "\n".join(lines)


def _export_plot(scene: Scene, assets_dir: Path) -> str:
    plot = scene.plot
    if isinstance(plot, (str, Path)):
        src = Path(plot).expanduser().resolve()
        if not src.is_file():
            raise FileNotFoundError(f"Plot image file not found: {src}")
        dest_name = f"{scene.id}{src.suffix or '.png'}"
        shutil.copy2(src, assets_dir / dest_name)
        return f"assets/{dest_name}"

    # Duck-type matplotlib Figure (or Axes via .figure)
    fig = plot.figure if hasattr(plot, "figure") and not hasattr(plot, "savefig") else plot
    if hasattr(fig, "savefig") and callable(fig.savefig):
        dest_name = f"{scene.id}.png"
        out_file = assets_dir / dest_name
        fig.savefig(
            out_file,
            dpi=scene.plot_dpi,
            bbox_inches="tight",
            transparent=scene.plot_transparent,
        )
        return f"assets/{dest_name}"

    raise TypeError(
        "`plot` must be a matplotlib Figure/Axes or a path to an existing image file."
    )


def _render_scene_html(scene: Scene, *, plot_rel: str | None) -> str:
    parts: list[str] = []
    if scene.eyebrow:
        parts.append(
            f'      <div class="bm-eyebrow" id="{scene.id}-eyebrow">'
            f'<span class="bm-dot"></span><span>{html_lib.escape(scene.eyebrow)}</span></div>'
        )
    if scene.title:
        parts.append(
            f'      <h1 class="bm-title" id="{scene.id}-title">{html_lib.escape(scene.title)}</h1>'
        )
    if scene.subtitle:
        parts.append(
            f'      <p class="bm-subtitle" id="{scene.id}-subtitle">{html_lib.escape(scene.subtitle)}</p>'
        )
    if plot_rel is not None:
        alt = html_lib.escape(scene.title or scene.id)
        parts.append(
            f'      <div class="bm-plot-card" id="{scene.id}-plot">'
            f'<img src="{html_lib.escape(plot_rel)}" alt="{alt}"></div>'
        )
    if scene.body_html:
        parts.append(
            f'      <div class="bm-body" id="{scene.id}-body">{scene.body_html}</div>'
        )

    inner = "\n".join(parts)
    return (
        f'  <div class="clip bm-layout-{scene.layout}" id="{scene.id}" '
        f'data-start="{scene.start:g}" data-duration="{scene.duration:g}" data-track-index="0">\n'
        f'    <div class="bm-frame" id="{scene.id}-frame">\n'
        f"{inner}\n"
        f"    </div>\n"
        f"  </div>"
    )


def _render_scene_js(scene: Scene, *, has_plot: bool, is_last: bool) -> list[str]:
    t0 = scene.start
    offset = 0.15
    lines: list[str] = []

    if scene.eyebrow:
        lines.append(
            f"tl.from('#{scene.id}-eyebrow', {{ y: 20, opacity: 0, duration: 0.4, ease: 'power3.out' }}, {t0 + offset:.3f});"
        )
        offset += 0.25
    if scene.title:
        lines.append(
            f"tl.from('#{scene.id}-title', {{ y: 44, opacity: 0, duration: 0.55, ease: 'power3.out' }}, {t0 + offset:.3f});"
        )
        offset += 0.35
    if scene.subtitle:
        lines.append(
            f"tl.from('#{scene.id}-subtitle', {{ y: 28, opacity: 0, duration: 0.5, ease: 'power3.out' }}, {t0 + offset:.3f});"
        )
        offset += 0.30
    if has_plot:
        lines.append(
            f"tl.from('#{scene.id}-plot', {{ y: 36, scale: 0.96, opacity: 0, duration: 0.6, ease: 'power3.out' }}, {t0 + offset:.3f});"
        )
        offset += 0.30
    if scene.body_html:
        lines.append(
            f"tl.from('#{scene.id}-body', {{ y: 28, opacity: 0, duration: 0.5, ease: 'power3.out' }}, {t0 + offset:.3f});"
        )

    if not is_last and scene.duration >= 1.2:
        exit_at = t0 + scene.duration - 0.45
        lines.append(
            f"tl.to('#{scene.id}-frame', {{ y: -22, opacity: 0, duration: 0.4, ease: 'power2.in' }}, {exit_at:.3f});"
        )
    return lines


def _build_document_html(
    *,
    film: Film,
    total_duration: float,
    scene_html: str,
    audio_html: str,
    tl_js: str,
) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html_lib.escape(film.title)}</title>
<style>
* {{ box-sizing: border-box; }}
html, body {{
  margin: 0;
  padding: 0;
  background: {film.background};
  overflow: hidden;
}}
#root {{
  position: relative;
  width: {film.width}px;
  height: {film.height}px;
  overflow: hidden;
  background: {film.background};
  font-family: "{film.font}", "Inter", sans-serif;
  color: #F8FAFC;
}}
.clip {{
  position: absolute;
  inset: 0;
  overflow: hidden;
  background: radial-gradient(circle at 75% 25%, rgba(56, 189, 248, 0.10) 0%, {film.background} 65%);
}}
.bm-frame {{
  position: absolute;
  left: 120px;
  right: 120px;
  top: 84px;
  bottom: 84px;
  display: flex;
  flex-direction: column;
  justify-content: center;
}}
.bm-layout-center .bm-frame,
.bm-layout-plot .bm-frame {{
  align-items: center;
  text-align: center;
}}
.bm-layout-left .bm-frame {{
  align-items: flex-start;
  text-align: left;
}}
.bm-eyebrow {{
  display: inline-flex;
  align-items: center;
  gap: 12px;
  font-family: "JetBrains Mono", monospace;
  font-size: 22px;
  font-weight: 600;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: {film.accent};
  margin-bottom: 24px;
}}
.bm-dot {{
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: {film.accent};
}}
.bm-title {{
  margin: 0 0 22px 0;
  font-size: 82px;
  font-weight: 700;
  line-height: 1.12;
  letter-spacing: -0.025em;
  color: #F8FAFC;
}}
.bm-layout-plot .bm-title {{
  font-size: 54px;
  margin-bottom: 12px;
}}
.bm-subtitle {{
  margin: 0 0 28px 0;
  max-width: 1200px;
  font-size: 32px;
  line-height: 1.45;
  color: #B0C0D6;
}}
.bm-layout-plot .bm-subtitle {{
  font-size: 24px;
  margin-bottom: 24px;
}}
.bm-plot-card {{
  width: 100%;
  max-width: 1440px;
  max-height: 700px;
  background: #111622;
  border: 1px solid #242E42;
  border-radius: 20px;
  padding: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
}}
.bm-plot-card img {{
  max-width: 100%;
  max-height: 640px;
  object-fit: contain;
  display: block;
}}
.bm-body {{
  width: 100%;
}}
</style>
</head>
<body>
<div id="root" data-composition-id="{film.composition_id}" data-start="0" data-width="{film.width}" data-height="{film.height}" data-duration="{total_duration:g}" data-fps="{film.fps}">
{scene_html}
{audio_html}
</div>
<script src="gsap.min.js"></script>
<script>
(function() {{
  const vars = window.__hfVariables || window.__vars || {{}};
  const keys = Object.keys(vars);
  if (!keys.length) return;
  const root = document.getElementById('root');
  if (!root) return;
  root.querySelectorAll('.bm-eyebrow span:last-child, .bm-title, .bm-subtitle, .bm-body').forEach(function(el) {{
    let text = el.innerHTML;
    if (text.indexOf('{{{{') === -1) return;
    for (let i = 0; i < keys.length; i++) {{
      const k = keys[i];
      text = text.split('{{{{' + k + '}}}}').join(String(vars[k]));
    }}
    el.innerHTML = text;
  }});
}})();
const tl = gsap.timeline({{ paused: true }});
{tl_js}
window.__timelines = {{ {film.composition_id}: tl }};
</script>
</body>
</html>
"""
