"""High-level CLI wrappers for check, snapshot, and render."""

from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Mapping, Sequence

from .binary import BloodmotionError, _run

Quality = Literal["draft", "looks", "standard", "high", "delivery"]
OutputFormat = Literal["mp4", "webm", "mov", "gif", "png-sequence"]


def _resolve_film_path(path: str | Path | Any) -> Path:
    """Resolve a path or write a ``Film`` object to a temporary directory."""
    if hasattr(path, "write") and hasattr(path, "scenes"):
        return Path(path.write()).resolve()
    p = Path(path).expanduser().resolve()
    if not p.exists():
        raise FileNotFoundError(f"Film path does not exist: {p}")
    return p


@dataclass
class CheckResult:
    """Parsed output of ``bloodmotion check --json``."""

    ok: bool
    supported: bool
    path: Path
    status: int
    errors: list[Any] = field(default_factory=list)
    warnings: list[Any] = field(default_factory=list)
    unsupported: list[dict[str, Any]] = field(default_factory=list)
    layout: dict[str, Any] = field(default_factory=dict)
    contrast: dict[str, Any] = field(default_factory=dict)
    runtime: dict[str, Any] = field(default_factory=dict)
    craft: dict[str, Any] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def harmful_unsupported(self) -> list[dict[str, Any]]:
        """Unsupported entries whose effect is not ``'harmless'``."""
        return [u for u in self.unsupported if u.get("effect") != "harmless"]

    def __str__(self) -> str:
        lines = [
            f"<CheckResult ok={self.ok} supported={self.supported}>",
            f"  errors: {len(self.errors)} | warnings: {len(self.warnings)}",
        ]
        if self.contrast.get("enabled"):
            lines.append(
                f"  contrast: {self.contrast.get('passed', 0)}/{self.contrast.get('checked', 0)} passed"
            )
        if self.layout:
            lines.append(
                f"  layout issues: {self.layout.get('totalIssueCount', 0)} "
                f"(duration: {self.layout.get('duration', '?')}s)"
            )
        if self.unsupported:
            lines.append(
                f"  unsupported: {len(self.unsupported)} total "
                f"({len(self.harmful_unsupported)} non-harmless)"
            )
        return "\n".join(lines)


@dataclass
class SnapshotResult:
    """Parsed output of ``bloodmotion snapshot --json``."""

    ok: bool
    path: Path
    output_dir: Path | None
    frames: list[dict[str, Any]] = field(default_factory=list)
    contact_sheets: list[Path] = field(default_factory=list)
    review: dict[str, Any] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)

    def display(self, *, max_width: int = 960, prefer_sheets: bool = True) -> Any:
        """Render contact sheets or frames inline in Colab / Jupyter."""
        from .notebook import display_snapshots

        return display_snapshots(self, max_width=max_width, prefer_sheets=prefer_sheets)

    def _repr_html_(self) -> str:
        from .notebook import snapshots_html

        return snapshots_html(self)

    def __str__(self) -> str:
        lines = [f"<SnapshotResult ok={self.ok} frames={len(self.frames)}>"]
        if self.output_dir is not None:
            lines.append(f"  output_dir: {self.output_dir}")
        for sheet in self.contact_sheets:
            lines.append(f"  sheet: {sheet}")
        return "\n".join(lines)


@dataclass
class RenderResult:
    """Result of ``bloodmotion render``."""

    ok: bool
    path: Path
    output: Path
    quality: str
    fps: float
    format: str
    stdout: str
    status: int

    def display(
        self,
        *,
        width: int = 720,
        autoplay: bool = False,
        loop: bool = True,
        muted: bool = False,
        max_embed_mb: float = 25.0,
    ) -> Any:
        """Play the rendered video/GIF inline in Colab / Jupyter."""
        from .notebook import display_video

        return display_video(
            self,
            width=width,
            autoplay=autoplay,
            loop=loop,
            muted=muted,
            max_embed_mb=max_embed_mb,
        )

    def download(self) -> Path:
        """Trigger a browser download in Google Colab (or return local path)."""
        from .notebook import download as colab_download

        return colab_download(self)

    def _repr_html_(self) -> str:
        from .notebook import video_html

        return video_html(self)

    def __str__(self) -> str:
        base = f"<RenderResult {self.output} ({self.quality}, {self.fps}fps, {self.format})>"
        if self.stdout:
            return f"{base}\n  {self.stdout}"
        return base


def check(path: str | Path | Any, *, strict: bool = False) -> CheckResult:
    """Validate a film directory, HTML file, or :class:`Film` object."""
    film_path = _resolve_film_path(path)
    args = ["check", str(film_path), "--json"]
    if strict:
        args.append("--strict")

    res = _run(args, check=False)
    try:
        data = json.loads(res.stdout)
    except json.JSONDecodeError as exc:
        raise BloodmotionError(
            f"Failed to parse `bloodmotion check --json` output:\n{res.stderr}\n{res.stdout}"
        ) from exc

    return CheckResult(
        ok=bool(data.get("ok", False)),
        supported=bool(data.get("supported", False)),
        path=film_path,
        status=res.returncode,
        errors=list(data.get("errors", [])),
        warnings=list(data.get("warnings", [])),
        unsupported=list(data.get("unsupported", [])),
        layout=dict(data.get("layout", {})),
        contrast=dict(data.get("contrast", {})),
        runtime=dict(data.get("runtime", {})),
        craft=dict(data.get("craft", {})),
        raw=data,
    )


def snapshot(
    path: str | Path | Any,
    *,
    review: bool = True,
    at: Sequence[float] | float | None = None,
) -> SnapshotResult:
    """Extract review contact sheets or single-moment snapshots from a film."""
    film_path = _resolve_film_path(path)
    args = ["snapshot", str(film_path)]

    if at is not None:
        times = [at] if isinstance(at, (int, float)) else list(at)
        args.extend(["--at", ",".join(str(float(t)) for t in times)])
    elif review:
        args.append("--review")

    args.append("--json")
    res = _run(args, check=True)
    data = json.loads(res.stdout)

    out_dir = Path(data["outputDir"]) if data.get("outputDir") else None
    sheets = [Path(p) for p in data.get("contactSheets", [])]
    return SnapshotResult(
        ok=bool(data.get("ok", False)),
        path=film_path,
        output_dir=out_dir,
        frames=list(data.get("frames", [])),
        contact_sheets=sheets,
        review=dict(data.get("review", {})),
        raw=data,
    )


def _serialize_batch(batch: Any) -> tuple[str, Path | None, list[dict[str, Any]] | None]:
    """Accept a JSON file path, list of dicts, or pandas DataFrame."""
    if isinstance(batch, (str, Path)):
        p = Path(batch).expanduser().resolve()
        if not p.is_file():
            raise FileNotFoundError(f"Batch JSON file not found: {p}")
        return str(p), None, None

    # Duck-type pandas DataFrame without requiring pandas at import time
    if hasattr(batch, "to_dict") and callable(batch.to_dict):
        records = batch.to_dict(orient="records")
    elif isinstance(batch, Sequence):
        records = list(batch)
    else:
        raise TypeError(
            "`batch` must be a JSON file path, a sequence of dicts, or a pandas DataFrame."
        )

    tmp = tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        prefix="bloodmotion_batch_",
        suffix=".json",
        delete=False,
    )
    try:
        json.dump(records, tmp, ensure_ascii=False)
    finally:
        tmp.close()
    tmp_path = Path(tmp.name)
    return str(tmp_path), tmp_path, records


def render(
    path: str | Path | Any,
    output: str | Path = "film.mp4",
    *,
    quality: Quality = "standard",
    fps: float = 30,
    format: OutputFormat = "mp4",
    resolution: str | None = None,
    start: float | None = None,
    end: float | None = None,
    variables: Mapping[str, Any] | None = None,
    batch: str | Path | Sequence[Mapping[str, Any]] | Any | None = None,
    workers: int | None = None,
    no_cache: bool = False,
    strict: bool = False,
    progress: bool = False,
    quiet: bool = False,
) -> RenderResult:
    """Render a bloodmotion film to MP4, WebM, MOV, GIF, or PNG sequence."""
    film_path = _resolve_film_path(path)
    out_str = str(output)

    tmp_batch: Path | None = None
    batch_arg: str | None = None
    batch_records: list[dict[str, Any]] | None = None
    if batch is not None:
        batch_arg, tmp_batch, batch_records = _serialize_batch(batch)
        if out_str == "film.mp4":
            out_str = "out"
        # Allow passing a plain directory like output="out" without "{name}.mp4"
        if "{" not in out_str and not Path(out_str).suffix:
            ext = "png" if format == "png-sequence" else format
            key = "name"
            if batch_records and isinstance(batch_records[0], Mapping) and "name" not in batch_records[0]:
                key = str(next(iter(batch_records[0].keys()), "name"))
            out_str = f"{out_str.rstrip('/')}/{{{key}}}.{ext}"

    parent_dir = Path(out_str).parent
    if str(parent_dir) not in ("", ".") and "{" not in str(parent_dir):
        parent_dir.mkdir(parents=True, exist_ok=True)

    args = [
        "render",
        str(film_path),
        "-o",
        out_str,
        "--quality",
        quality,
        "--fps",
        str(fps),
    ]

    if format != "mp4":
        args.extend(["--format", format])
    if resolution is not None:
        args.extend(["--resolution", str(resolution)])
    if start is not None:
        args.extend(["--start", str(start)])
    if end is not None:
        args.extend(["--end", str(end)])
    if variables is not None:
        args.extend(["--variables", json.dumps(dict(variables), ensure_ascii=False)])
    if batch_arg is not None:
        args.extend(["--batch", batch_arg])

    if workers is not None:
        args.extend(["-w", str(int(workers))])
    if no_cache:
        args.append("--no-cache")
    if strict:
        args.append("--strict")
    if progress:
        args.append("--progress")
    if quiet:
        args.append("--quiet")

    try:
        res = _run(args, stream=progress, check=True)
    finally:
        if tmp_batch is not None:
            tmp_batch.unlink(missing_ok=True)

    out_path = Path(out_str).expanduser()
    if out_path.exists():
        out_path = out_path.resolve()

    return RenderResult(
        ok=res.returncode == 0,
        path=film_path,
        output=out_path,
        quality=quality,
        fps=fps,
        format=format,
        stdout=res.stdout.strip(),
        status=res.returncode,
    )
