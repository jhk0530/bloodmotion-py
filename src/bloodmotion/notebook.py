"""Google Colab and Jupyter Notebook helpers for bloodmotion."""

from __future__ import annotations

import base64
import html as html_lib
import os
import shutil
import subprocess
import sys
import warnings
from pathlib import Path
from typing import Any

from .binary import DoctorResult, doctor, find_bloodmotion, install

_MIME_BY_SUFFIX = {
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".mov": "video/quicktime",
    ".gif": "image/gif",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}


def in_colab() -> bool:
    """Return ``True`` when running inside Google Colab."""
    return "google.colab" in sys.modules or bool(os.environ.get("COLAB_RELEASE_TAG"))


def in_notebook() -> bool:
    """Return ``True`` when running inside a Jupyter/IPython notebook shell."""
    if in_colab():
        return True
    try:
        from IPython import get_ipython  # type: ignore[import-not-found]

        shell = get_ipython()
        if shell is None:
            return False
        return shell.__class__.__name__ in {"ZMQInteractiveShell", "Shell"}
    except Exception:
        return False


def setup_colab(
    *,
    force: bool = False,
    install_ffmpeg: bool = True,
    quiet: bool = False,
) -> DoctorResult:
    """One-line environment setup for Google Colab / Linux notebooks.

    - Installs the native ``bloodmotion`` CLI binary if missing
    - Adds ``~/.local/bin`` to ``os.environ["PATH"]`` for the current session
    - Ensures ``ffmpeg`` is available (optionally installs via ``apt-get`` on Linux)
    - Runs and returns :func:`bloodmotion.doctor`
    """
    local_bin = str(Path.home() / ".local" / "bin")
    current_path = os.environ.get("PATH", "")
    if local_bin not in current_path.split(os.pathsep):
        os.environ["PATH"] = (
            f"{local_bin}{os.pathsep}{current_path}" if current_path else local_bin
        )

    if force or find_bloodmotion(error=False) is None:
        install(force=force, quiet=quiet)

    if install_ffmpeg and shutil.which("ffmpeg") is None and shutil.which("apt-get") is not None:
        if not quiet:
            print("Installing ffmpeg via apt-get...")
        subprocess.run(
            ["apt-get", "update", "-qq"],
            check=False,
            capture_output=quiet,
        )
        subprocess.run(
            ["apt-get", "install", "-y", "-qq", "ffmpeg"],
            check=False,
            capture_output=quiet,
        )

    diag = doctor()
    if not quiet:
        print(diag)
    return diag


def _extract_path(target: str | Path | Any) -> Path:
    if hasattr(target, "output"):
        target = target.output
    return Path(target).expanduser().resolve()


def _resolve_batch_outputs(template_path: Path) -> list[Path]:
    """Find rendered files produced by a batch output template like out/{name}.mp4."""
    parent = template_path.parent
    if not parent.is_dir():
        return []
    suffix = template_path.suffix.lower() or ".mp4"
    found = sorted(
        p for p in parent.iterdir() if p.is_file() and p.suffix.lower() == suffix
    )
    return found


def video_html(
    target: str | Path | Any,
    *,
    width: int = 720,
    autoplay: bool = False,
    loop: bool = True,
    muted: bool = False,
    max_embed_mb: float = 25.0,
) -> str:
    """Build a self-contained HTML ``<video>`` or ``<img>`` tag using a base64 data URI."""
    path = _extract_path(target)

    # Batch render output template (e.g. out/{name}.mp4): render all generated files
    if "{" in str(path) and not path.is_file():
        batch_files = _resolve_batch_outputs(path)
        if not batch_files:
            return f"<pre>Rendered file not found: {html_lib.escape(str(path))}</pre>"
        blocks: list[str] = []
        for f in batch_files:
            player = video_html(
                f,
                width=width,
                autoplay=autoplay,
                loop=loop,
                muted=muted,
                max_embed_mb=max_embed_mb,
            )
            blocks.append(
                f'<div style="margin:0 0 16px 0;">'
                f'<div style="font-family:monospace;font-size:13px;margin-bottom:6px;color:#94A3B8;">'
                f'{html_lib.escape(f.name)}</div>'
                f"{player}</div>"
            )
        return "<div>" + "".join(blocks) + "</div>"

    if not path.is_file():
        return f"<pre>Rendered file not found: {html_lib.escape(str(path))}</pre>"

    size_mb = path.stat().st_size / (1024 * 1024)
    if size_mb > max_embed_mb:
        return (
            f"<div style='font-family:monospace;padding:12px;border:1px solid #334155;"
            f"border-radius:8px;'>"
            f"Video saved to <b>{html_lib.escape(str(path))}</b> ({size_mb:.1f} MB). "
            f"Exceeds inline embed limit ({max_embed_mb:.0f} MB); call "
            f"<code>bloodmotion.download(result)</code> to download."
            f"</div>"
        )

    mime = _MIME_BY_SUFFIX.get(path.suffix.lower(), "video/mp4")
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    data_uri = f"data:{mime};base64,{b64}"

    if mime.startswith("image/"):
        return (
            f'<img src="{data_uri}" style="max-width:{int(width)}px;width:100%;'
            f'border-radius:10px;border:1px solid #242C3F;" alt="{html_lib.escape(path.name)}">'
        )

    attrs = ["controls", "playsinline"]
    if autoplay:
        attrs.append("autoplay")
    if loop:
        attrs.append("loop")
    if muted:
        attrs.append("muted")

    attr_str = " ".join(attrs)
    return (
        f'<video {attr_str} style="max-width:{int(width)}px;width:100%;'
        f'border-radius:10px;border:1px solid #242C3F;background:#000;">'
        f'<source src="{data_uri}" type="{mime}">'
        f"</video>"
    )


def snapshots_html(
    snapshot_result: Any,
    *,
    max_width: int = 960,
    prefer_sheets: bool = True,
) -> str:
    """Build an inline HTML gallery for a :class:`SnapshotResult`."""
    paths: list[tuple[str, Path]] = []

    if prefer_sheets and getattr(snapshot_result, "contact_sheets", None):
        for p in snapshot_result.contact_sheets:
            path = Path(p)
            if path.is_file():
                paths.append((path.name, path))

    if not paths and getattr(snapshot_result, "frames", None):
        for fr in snapshot_result.frames:
            raw_p = fr.get("path") if isinstance(fr, dict) else None
            if raw_p:
                path = Path(raw_p)
                if path.is_file():
                    label = fr.get("label") or path.name
                    paths.append((str(label), path))

    if not paths:
        return "<pre>No snapshot images available to display.</pre>"

    cards: list[str] = []
    for label, path in paths:
        mime = _MIME_BY_SUFFIX.get(path.suffix.lower(), "image/png")
        b64 = base64.b64encode(path.read_bytes()).decode("ascii")
        cards.append(
            f'<figure style="margin:0 0 16px 0;">'
            f'<figcaption style="font-family:monospace;font-size:13px;margin-bottom:6px;color:#94A3B8;">'
            f'{html_lib.escape(label)}</figcaption>'
            f'<img src="data:{mime};base64,{b64}" '
            f'style="max-width:{int(max_width)}px;width:100%;border-radius:8px;border:1px solid #242C3F;">'
            f"</figure>"
        )

    return "<div>" + "".join(cards) + "</div>"


def display_video(
    target: str | Path | Any,
    *,
    width: int = 720,
    autoplay: bool = False,
    loop: bool = True,
    muted: bool = False,
    max_embed_mb: float = 25.0,
) -> Any:
    """Display a rendered MP4/WebM/GIF inline inside Google Colab or Jupyter."""
    markup = video_html(
        target,
        width=width,
        autoplay=autoplay,
        loop=loop,
        muted=muted,
        max_embed_mb=max_embed_mb,
    )
    try:
        from IPython.display import HTML, display  # type: ignore[import-not-found]

        obj = HTML(markup)
        display(obj)
        return obj
    except ImportError:
        return markup


def display_snapshots(
    snapshot_result: Any,
    *,
    max_width: int = 960,
    prefer_sheets: bool = True,
) -> Any:
    """Display review contact sheets or frames inline inside Colab / Jupyter."""
    markup = snapshots_html(
        snapshot_result,
        max_width=max_width,
        prefer_sheets=prefer_sheets,
    )
    try:
        from IPython.display import HTML, display  # type: ignore[import-not-found]

        obj = HTML(markup)
        display(obj)
        return obj
    except ImportError:
        return markup


def download(target: str | Path | Any) -> Path:
    """Trigger a browser download in Google Colab (or return the path locally)."""
    path = _extract_path(target)
    if not path.is_file():
        raise FileNotFoundError(f"File not found for download: {path}")

    if in_colab():
        from google.colab import files  # type: ignore[import-not-found]

        files.download(str(path))
    else:
        warnings.warn(
            f"Not running in Google Colab; file is available locally at: {path}",
            stacklevel=2,
        )
    return path
