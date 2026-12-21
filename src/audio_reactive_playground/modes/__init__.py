from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Tuple
from PIL import ImageDraw

from ..audio import AudioFrame
from ..themes import Theme

Rect = Tuple[int, int, int, int]


@dataclass(frozen=True)
class ModeState:
    """Telemetry returned by a visual mode each frame for the editorial HUD."""
    label: str
    travel: float


class VisualMode(ABC):
    """Base interface for all visual styles in Audio Reactive Playground."""

    name: str = "base"
    description: str = ""

    def __init__(self, scale: float = 1.0, seed: int = 17, zoom: float = 1.0, jazz: float = 0.0) -> None:
        self.scale = scale
        self.seed = seed
        self.zoom = max(0.3, float(zoom))
        self.jazz = max(0.0, min(1.0, float(jazz)))

    @abstractmethod
    def draw(
        self,
        draw: ImageDraw.ImageDraw,
        rect: Rect,
        audio: AudioFrame,
        theme: Theme,
    ) -> ModeState:
        pass


from .coding import CodingMode  # noqa: E402
from .geometric import GeometricMode  # noqa: E402
from .numbers import NumbersMode  # noqa: E402

MODE_REGISTRY: dict[str, type[VisualMode]] = {
    GeometricMode.name: GeometricMode,
    NumbersMode.name: NumbersMode,
    CodingMode.name: CodingMode,
}


def get_mode(name: str, *, scale: float = 1.0, seed: int = 17, zoom: float = 1.0, jazz: float = 0.0) -> VisualMode:
    key = name.lower().strip()
    if key not in MODE_REGISTRY:
        available = ", ".join(MODE_REGISTRY.keys())
        raise ValueError(f"Unknown mode '{name}'. Available modes: {available}")
    return MODE_REGISTRY[key](scale=scale, seed=seed, zoom=zoom, jazz=jazz)


def list_modes() -> list[tuple[str, str]]:
    return [(cls.name, cls.description) for cls in MODE_REGISTRY.values()]
