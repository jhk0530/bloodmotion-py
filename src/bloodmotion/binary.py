"""Binary discovery, diagnostics, and installation helpers for bloodmotion."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import tempfile
import urllib.request
import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

INSTALLER_URL = (
    "https://github.com/bikinmotion/bloodmotion/releases/latest/download/install.sh"
)


class BloodmotionError(RuntimeError):
    """Raised when a bloodmotion CLI invocation fails or binary is missing."""


@dataclass(frozen=True)
class DoctorResult:
    """Result returned by :func:`doctor`."""

    ok: bool
    status: int
    lines: list[str]
    stderr: str = ""

    def __str__(self) -> str:
        return "\n".join(self.lines)


def find_bloodmotion(*, error: bool = False) -> Path | None:
    """Locate the ``bloodmotion`` CLI executable.

    Search order:
    1. ``BLOODMOTION_BIN`` environment variable
    2. ``PATH`` (:func:`shutil.which`)
    3. Common user locations (``~/.local/bin/bloodmotion``,
       ``~/.bloodmotion/bin/bloodmotion``)
    """
    candidates: list[str] = []
    env_bin = os.environ.get("BLOODMOTION_BIN", "").strip()
    if env_bin:
        candidates.append(env_bin)

    which_bin = shutil.which("bloodmotion")
    if which_bin:
        candidates.append(which_bin)

    home = Path.home()
    candidates.extend(
        [
            str(home / ".local" / "bin" / "bloodmotion"),
            str(home / ".bloodmotion" / "bin" / "bloodmotion"),
        ]
    )

    seen: set[str] = set()
    for raw in candidates:
        if raw in seen:
            continue
        seen.add(raw)
        p = Path(raw).expanduser()
        if p.is_file():
            return p.resolve()

    if error:
        raise BloodmotionError(
            "Could not find the `bloodmotion` CLI binary. "
            "Install it via `bloodmotion.install()` or set BLOODMOTION_BIN."
        )
    return None


def available() -> bool:
    """Return ``True`` if the ``bloodmotion`` CLI binary is installed."""
    return find_bloodmotion(error=False) is not None


def _run(
    args: Sequence[str],
    *,
    cwd: str | Path | None = None,
    stream: bool = False,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    binary = find_bloodmotion(error=True)
    assert binary is not None
    cmd = [str(binary), *(str(a) for a in args)]

    if stream:
        proc = subprocess.run(cmd, cwd=cwd, text=True, check=False)
        res = subprocess.CompletedProcess(
            args=cmd, returncode=proc.returncode, stdout="", stderr=""
        )
    else:
        res = subprocess.run(
            cmd,
            cwd=cwd,
            text=True,
            capture_output=True,
            check=False,
        )

    if check and res.returncode != 0:
        detail = "\n".join(s for s in (res.stderr.strip(), res.stdout.strip()) if s)
        raise BloodmotionError(
            f"`bloodmotion {' '.join(map(str, args))}` failed (exit {res.returncode}):\n{detail}"
        )
    return res


def version() -> str:
    """Return the installed ``bloodmotion`` CLI version string."""
    res = _run(["--version"])
    return res.stdout.strip()


def doctor() -> DoctorResult:
    """Run ``bloodmotion doctor`` and return environment diagnostics."""
    res = _run(["doctor"], check=False)
    lines = res.stdout.splitlines()
    return DoctorResult(
        ok=res.returncode == 0,
        status=res.returncode,
        lines=lines,
        stderr=res.stderr,
    )


def install(*, force: bool = False, quiet: bool = False) -> Path:
    """Install the native ``bloodmotion`` CLI binary (macOS / Linux)."""
    if not force:
        existing = find_bloodmotion(error=False)
        if existing is not None:
            if not quiet:
                print(f"bloodmotion is already installed at: {existing}")
            return existing

    if platform.system() == "Windows":
        raise BloodmotionError(
            "On Windows, `bloodmotion` runs inside WSL2. Run in your WSL2 shell:\n"
            f"  curl -fsSL {INSTALLER_URL} | sh"
        )

    with tempfile.NamedTemporaryFile(
        prefix="install_bloodmotion_", suffix=".sh", delete=False
    ) as tmp:
        script_path = Path(tmp.name)

    try:
        if not quiet:
            print("Downloading bloodmotion installer from GitHub Releases...")
        urllib.request.urlretrieve(INSTALLER_URL, script_path)
        proc = subprocess.run(
            ["sh", str(script_path)],
            text=True,
            capture_output=quiet,
            check=False,
        )
        if proc.returncode != 0:
            raise BloodmotionError(
                f"bloodmotion installation failed (exit {proc.returncode}):\n"
                f"{proc.stderr or ''}"
            )
    finally:
        script_path.unlink(missing_ok=True)

    binary = find_bloodmotion(error=True)
    assert binary is not None
    if not quiet:
        print(f"Installed: {version()} ({binary})")
        if shutil.which("ffmpeg") is None:
            warnings.warn(
                "`ffmpeg` was not found on PATH. Install ffmpeg before rendering.",
                stacklevel=2,
            )
    return binary
