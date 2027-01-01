"""Python interface and fluent film builder for the bloodmotion CLI engine."""

from .binary import (
    BloodmotionError,
    DoctorResult,
    available,
    doctor,
    find_bloodmotion,
    install,
    version,
)
from .cli import (
    CheckResult,
    RenderResult,
    SnapshotResult,
    check,
    render,
    snapshot,
)
from .film import AudioTrack, Film, Scene
from .notebook import (
    display_snapshots,
    display_video,
    download,
    in_colab,
    in_notebook,
    setup_colab,
)

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "BloodmotionError",
    "DoctorResult",
    "CheckResult",
    "SnapshotResult",
    "RenderResult",
    "Film",
    "Scene",
    "AudioTrack",
    "find_bloodmotion",
    "available",
    "version",
    "doctor",
    "install",
    "check",
    "snapshot",
    "render",
    "in_colab",
    "in_notebook",
    "setup_colab",
    "display_video",
    "display_snapshots",
    "download",
]
