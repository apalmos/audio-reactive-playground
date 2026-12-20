import numpy as np
from PIL import Image, ImageDraw

from .audio import AudioAnalyzer
from .hud import EditorialHUD
from .modes import VisualMode, get_mode
from .themes import Theme


ASPECT_RESOLUTIONS: dict[str, tuple[int, int]] = {
    "9:16": (1080, 1920),
    "16:9": (1920, 1080),
    "1:1": (1080, 1080),
}


class Renderer:
    """
    Anti-aliased minimalist renderer shared by all visual modes.
    - 2x supersampling in high quality mode for crisp hairlines and curves
    - Clean viewport clipping so zoomed-in geometry never overlaps HUD text
    - Subtle tactile paper/film grain on the canvas
    """

    def __init__(
        self,
        analyzer: AudioAnalyzer,
        theme: Theme,
        mode: str | VisualMode = "geometric",
        aspect: str = "9:16",
        show_hud: bool = True,
        supersample: int = 2,
        track_label: str = "",
        seed: int = 17,
        zoom: float = 1.0,
        jazz: float = 0.0,
    ) -> None:
        if aspect not in ASPECT_RESOLUTIONS:
            raise ValueError(f"Unsupported aspect ratio '{aspect}'. Choose from: {', '.join(ASPECT_RESOLUTIONS)}")

        self.analyzer = analyzer
        self.theme = theme
        self.out_w, self.out_h = ASPECT_RESOLUTIONS[aspect]
        self.supersample = max(1, int(supersample))
        self.render_w = self.out_w * self.supersample
        self.render_h = self.out_h * self.supersample
        self.show_hud = show_hud

        self.hud = EditorialHUD(scale=float(self.supersample), track_label=track_label)
        self.viewport = self.hud.get_viewport(self.render_w, self.render_h, show_hud=self.show_hud)

        if isinstance(mode, VisualMode):
            self.mode = mode
        else:
            self.mode = get_mode(mode, scale=float(self.supersample), seed=seed, zoom=zoom, jazz=jazz)

        rng = np.random.default_rng(42)
        self._grain = rng.normal(0.0, self.theme.grain_strength, size=(self.out_h, self.out_w, 1)).astype(np.float32)

    def make_frame(self, t: float) -> np.ndarray:
        audio = self.analyzer.get_frame(t)

        bg_rgba = (*self.theme.bg, 255)
        canvas = Image.new("RGBA", (self.render_w, self.render_h), bg_rgba)

        vx0, vy0, vx1, vy1 = self.viewport
        mode_layer = Image.new("RGBA", (self.render_w, self.render_h), (0, 0, 0, 0))
        mode_draw = ImageDraw.Draw(mode_layer, "RGBA")
        state = self.mode.draw(mode_draw, self.viewport, audio, self.theme)

        cropped = mode_layer.crop((vx0, vy0, vx1, vy1))
        canvas.alpha_composite(cropped, dest=(vx0, vy0))

        draw = ImageDraw.Draw(canvas, "RGBA")
        if self.show_hud:
            self.hud.draw(
                draw,
                self.render_w,
                self.render_h,
                audio=audio,
                bpm=self.analyzer.bpm,
                state_label=state.label,
                travel=state.travel,
                theme=self.theme,
            )

        rgb_img = canvas.convert("RGB")
        if self.supersample > 1:
            rgb_img = rgb_img.resize((self.out_w, self.out_h), resample=Image.Resampling.LANCZOS)

        frame = np.asarray(rgb_img, dtype=np.float32)

        if self.theme.grain_strength > 0:
            shift = int(t * 24) % 97
            grain = np.roll(self._grain, shift=shift, axis=0)
            frame = np.clip(frame + grain, 0.0, 255.0)

        return frame.astype(np.uint8)
