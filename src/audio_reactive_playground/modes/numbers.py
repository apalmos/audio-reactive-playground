import math
import numpy as np
from PIL import ImageDraw, ImageFont

from ..audio import AudioFrame
from ..hud import load_mono_font
from ..themes import Theme
from . import ModeState, Rect, VisualMode

NUMERIC_REGIMES = ["DECIMAL", "BINARY", "COORDINATE", "HARMONIC"]


class NumbersMode(VisualMode):
    """
    Continuous, minimalist numbers-based visual journey.

    Inspired by Swiss editorial typography and mathematical data fields:
    a smoothly drifting, non-repeating matrix of crisp monospace numerals,
    binary strata, coordinate tuples, and harmonic ratios reacting fluidly
    to the track's frequency spectrum, energy arc, and cumulative travel.
    """

    name = "numbers"
    description = "Continuous editorial numeric matrix with rolling mathematical values, inverted accent blocks, and parallax numerals."

    def __init__(self, scale: float = 1.0, seed: int = 17, zoom: float = 1.0, jazz: float = 0.0) -> None:
        super().__init__(scale=scale, seed=seed, zoom=zoom, jazz=jazz)
        rng = np.random.default_rng(seed)

        # Unique mathematical & typographic DNA per seed
        self.regime_phases = rng.uniform(0.0, 2.0 * np.pi, size=4).astype(np.float32)
        self.drift_angle = float(rng.uniform(-0.35, 0.35))
        self.drift_dir = float(rng.choice([-1.0, 1.0]))
        self.wave_fx = float(rng.uniform(0.32, 0.58))
        self.wave_fy = float(rng.uniform(0.28, 0.52))
        self.row_speeds = rng.uniform(0.4, 1.2, size=32).astype(np.float32) * rng.choice([-1.0, 1.0], size=32).astype(np.float32)

        # Seeded jazz flare weights
        self.flare_blocks = float(rng.uniform(0.6, 1.0))
        self.flare_giant = float(rng.uniform(0.6, 1.0)) if rng.random() < 0.85 else 0.0
        self.flare_crosshair = float(rng.uniform(0.6, 1.0)) if rng.random() < 0.85 else 0.0
        self.flare_bars = float(rng.uniform(0.5, 1.0)) if rng.random() < 0.80 else 0.0
        if self.jazz > 0 and (self.flare_giant + self.flare_crosshair) < 0.5:
            self.flare_giant = 0.85
            self.flare_crosshair = 0.85

        # Floating monumental parallax numeral anchors (3 slow-drifting large figures)
        self.giant_x0 = rng.uniform(0.15, 0.85, size=3).astype(np.float32)
        self.giant_y0 = rng.uniform(0.10, 0.90, size=3).astype(np.float32)
        self.giant_speed = rng.uniform(0.025, 0.055, size=3).astype(np.float32)

        self._phi = (1.0 + math.sqrt(5.0)) / 2.0
        self._sqrt2 = math.sqrt(2.0)

        # Scaled fonts (zoom scales the numeric grid up cleanly for macro close-ups)
        eff_scale = self.scale * self.zoom
        self.font_cell = load_mono_font(max(11, int(round(16 * eff_scale))))
        self.font_micro = load_mono_font(max(9, int(round(11 * eff_scale))))
        self.font_giant = load_mono_font(max(36, int(round(118 * eff_scale))))

    def _regime_weights(self, audio: AudioFrame) -> np.ndarray:
        tr = audio.travel * 0.20
        p = self.regime_phases
        scores = np.array([
            math.sin(tr * 0.90 + float(p[0])) + 0.35 * (1.0 - audio.brightness),
            math.sin(tr * 0.90 * self._sqrt2 + float(p[1])) + 0.40 * audio.high,
            math.cos(tr * 0.82 + float(p[2])) + 0.35 * audio.mid,
            math.sin(tr * 0.72 * self._phi + float(p[3])) + 0.40 * audio.energy_arc,
        ], dtype=np.float32)
        temp = 0.45
        shifted = (scores - np.max(scores)) / temp
        exp_s = np.exp(shifted)
        return exp_s / np.sum(exp_s)

    @staticmethod
    def _format_cell(val: float, energy: float, r_idx: int, c_idx: int, dominant: int, tr: float) -> str:
        """Formats a smooth mathematical value according to the active numeric regime."""
        if dominant == 0:
            # Clean rolling 2-digit decimal or 0.xx float
            if (r_idx + c_idx) % 4 == 0 and energy > 0.45:
                return f"{val:0.2f}"
            return f"{int(val * 99):02d}"
        elif dominant == 1:
            # Crisp 4-bit binary stratum derived smoothly from value
            bits = int(round(val * 15)) & 0xF
            return f"{bits:04b}"
        elif dominant == 2:
            # Architectural matrix coordinate / phase pair
            a = int(abs(r_idx + int(tr * 0.8)) % 99)
            b = int(val * 99)
            return f"{a:02d}.{b:02d}"
        else:
            # Harmonic ratio / scientific notation feel
            h_val = 1.0 + val * 8.99
            if energy > 0.60:
                return f"{h_val:04.2f}"
            return f"{int(val * 999):03d}"

    def draw(
        self,
        draw: ImageDraw.ImageDraw,
        rect: Rect,
        audio: AudioFrame,
        theme: Theme,
    ) -> ModeState:
        x0, y0, x1, y1 = rect
        vw, vh = x1 - x0, y1 - y0
        tr = audio.travel
        t = audio.time

        eff_scale = self.scale * self.zoom
        lw_thin = max(1, int(round(1.0 * self.scale)))

        weights = self._regime_weights(audio)
        order = np.argsort(weights)[::-1]
        dominant = int(order[0])

        # 1. Optional Jazz Layer: Monumental Parallax Watermark Numerals in the background
        giant_amt = self.jazz * self.flare_giant
        if giant_amt > 0.12:
            for k in range(3):
                # Smooth vertical drift wrapping seamlessly across viewport
                gy_norm = (float(self.giant_y0[k]) - tr * float(self.giant_speed[k]) * self.drift_dir) % 1.3 - 0.15
                gx = x0 + float(self.giant_x0[k]) * vw * 0.72
                gy = y0 + gy_norm * vh
                # Smooth rolling monumental value
                g_val = (tr * (3.7 + k * 2.3) + audio.energy_arc * 12.0) % 99.9
                g_txt = f"{g_val:04.1f}" if k % 2 == 0 else f"{int(g_val):02d}"
                g_alpha = min(0.14, (0.04 + 0.09 * giant_amt) * (0.6 + 0.4 * audio.energy_arc))
                g_col = theme.accent if k == 0 else theme.fg
                draw.text((gx, gy), g_txt, fill=theme.rgba(g_col, g_alpha), font=self.font_giant)

        # 2. Compute smooth scrolling numeric grid geometry (zoom scales cell pitch!)
        cell_w = max(44.0, 96.0 * eff_scale)
        cell_h = max(32.0, 74.0 * eff_scale)

        cols = int(math.ceil(vw / cell_w)) + 2
        rows = int(math.ceil(vh / cell_h)) + 2

        # Smooth continuous scroll offset (no snapping!)
        scroll_y = (tr * 34.0 * self.drift_dir * eff_scale)
        scroll_x = (tr * 16.0 * math.sin(self.drift_angle) * eff_scale)

        base_row = int(math.floor(scroll_y / cell_h))
        base_col = int(math.floor(scroll_x / cell_w))
        off_y = -(scroll_y - base_row * cell_h)
        off_x = -(scroll_x - base_col * cell_w)

        # Subtle architectural grid hairlines moving smoothly with the cells
        grid_alpha = 0.38 + 0.15 * audio.energy_arc
        grid_col = theme.rgba(theme.grid, grid_alpha)
        for c in range(cols):
            gx = x0 + off_x + c * cell_w
            if x0 <= gx <= x1:
                draw.line([(gx, y0), (gx, y1)], fill=grid_col, width=lw_thin)
        for r in range(rows):
            gy = y0 + off_y + r * cell_h
            if y0 <= gy <= y1:
                draw.line([(x0, gy), (x1, gy)], fill=grid_col, width=lw_thin)

        spec = audio.spectrum
        n_bins = len(spec)

        # Energy-weighted smooth centroid for optional jazz target-lock crosshair (zero frame jumping)
        sum_w = 0.0
        sum_wx = 0.0
        sum_wy = 0.0
        peak_e = 0.0

        fg_rgb = np.array(theme.fg, dtype=np.float32)
        muted_rgb = np.array(theme.fg_muted, dtype=np.float32)
        acc_rgb = np.array(theme.accent, dtype=np.float32)

        # 3. Render every cell in the flowing numeric matrix
        for r in range(rows):
            world_r = base_row + r
            py = y0 + off_y + (r + 0.5) * cell_h
            if py < y0 - cell_h or py > y1 + cell_h:
                continue

            # Subtle per-row horizontal phase drift in binary/harmonic regimes
            row_shift = float(self.row_speeds[world_r % len(self.row_speeds)]) * tr * 0.25

            for c in range(cols):
                world_c = base_col + c
                px = x0 + off_x + (c + 0.5) * cell_w
                if px < x0 - cell_w or px > x1 + cell_w:
                    continue

                # Normalized distance from viewport center for radial spectrum mapping
                nx = (px - (x0 + x1) * 0.5) / (vw * 0.5 + 1e-6)
                ny = (py - (y0 + y1) * 0.5) / (vh * 0.5 + 1e-6)
                dist = math.hypot(nx, ny)

                bin_idx = min(n_bins - 1, int(min(1.0, dist / 1.35) * (n_bins - 1)))
                s_val = float(spec[bin_idx])

                # Smooth standing mathematical field across infinite (world_r, world_c)
                wave1 = 0.5 + 0.5 * math.sin(world_c * self.wave_fx + world_r * self.wave_fy - tr * 1.15 + row_shift)
                wave2 = 0.5 + 0.5 * math.cos(dist * 4.8 - tr * 1.45 + (world_c - world_r) * 0.18)
                field_val = np.clip(0.45 * wave1 + 0.30 * wave2 + 0.25 * s_val, 0.0, 1.0)

                energy = float(np.clip(0.52 * s_val + 0.30 * wave1 + 0.18 * audio.bass + 0.12 * audio.onset * wave2, 0.0, 1.0))

                if energy > peak_e:
                    peak_e = energy
                if energy > 0.52 and x0 < px < x1 and y0 < py < y1:
                    w_c = (energy - 0.52) ** 3
                    sum_w += w_c
                    sum_wx += px * w_c
                    sum_wy += py * w_c

                # Smooth edge vignette so numbers fade gracefully into the margins
                edge_fade = float(np.clip(1.25 - dist * 0.55, 0.18, 1.0))

                # Optional Jazz: micro-bar density glyph on select mid-energy cells
                bar_amt = self.jazz * self.flare_bars
                if bar_amt > 0.25 and (world_r * 7 + world_c * 13) % 11 == 0 and 0.32 < energy < 0.72:
                    n_ticks = 2 + int(energy * 6)
                    bw = cell_w * 0.44
                    bh = cell_h * 0.26
                    bx0 = px - bw * 0.5
                    by0 = py - bh * 0.5
                    step = bw / max(1, n_ticks)
                    bar_col = theme.rgba(theme.accent_soft if energy > 0.55 else theme.fg_muted, (0.35 + 0.45 * energy) * edge_fade)
                    for k in range(n_ticks):
                        tx = bx0 + k * step
                        draw.line([(tx, by0), (tx, by0 + bh)], fill=bar_col, width=lw_thin)
                    continue

                txt = self._format_cell(float(field_val), energy, world_r, world_c, dominant, tr)
                bbox = draw.textbbox((0, 0), txt, font=self.font_cell)
                tw = bbox[2] - bbox[0]
                th = bbox[3] - bbox[1]
                tx = px - tw * 0.5
                ty = py - th * 0.5

                # Inverted Editorial Highlight Block on high-energy crests (stronger with --jazz)
                block_thresh = 0.76 - 0.14 * (self.jazz * self.flare_blocks)
                if energy > block_thresh:
                    pad_x = 8.0 * eff_scale
                    pad_y = 5.0 * eff_scale
                    strength = float(np.clip((energy - block_thresh) / 0.22, 0.0, 1.0))
                    box_alpha = (0.72 + 0.25 * strength) * edge_fade
                    draw.rectangle(
                        [tx - pad_x, ty - pad_y, tx + tw + pad_x, ty + th + pad_y],
                        fill=theme.rgba(theme.accent, box_alpha),
                    )
                    # Crisp inverted numeral inside the terracotta highlight block
                    draw.text((tx, ty), txt, fill=theme.rgba(theme.bg, 0.95 * edge_fade), font=self.font_cell)
                else:
                    # Smooth color interpolation: muted -> fg -> accent
                    if energy > 0.56:
                        mix = float(np.clip((energy - 0.56) / 0.20, 0.0, 1.0))
                        rgb = fg_rgb * (1.0 - mix) + acc_rgb * mix
                    else:
                        mix = float(np.clip(energy / 0.56, 0.0, 1.0))
                        rgb = muted_rgb * (1.0 - mix) + fg_rgb * mix
                    alpha = (0.28 + 0.66 * energy) * edge_fade
                    col = (int(rgb[0]), int(rgb[1]), int(rgb[2]), int(round(alpha * 255)))
                    draw.text((tx, ty), txt, fill=col, font=self.font_cell)

        # 4. Optional Jazz Layer: Architectural Datum Target-Lock Hairlines on Smooth Energy Centroid
        cross_amt = self.jazz * self.flare_crosshair
        if cross_amt > 0.15 and sum_w > 1e-6:
            lock_x = sum_wx / sum_w
            lock_y = sum_wy / sum_w
            line_alpha = min(0.45, 0.16 + 0.28 * cross_amt * peak_e)
            draw.line([(x0, lock_y), (x1, lock_y)], fill=theme.rgba(theme.accent, line_alpha), width=lw_thin)
            draw.line([(lock_x, y0), (lock_x, y1)], fill=theme.rgba(theme.accent, line_alpha), width=lw_thin)
            r_lock = 14.0 * eff_scale
            draw.rectangle(
                [lock_x - r_lock, lock_y - r_lock, lock_x + r_lock, lock_y + r_lock],
                outline=theme.rgba(theme.accent, line_alpha + 0.25),
                width=lw_thin,
            )

        primary = NUMERIC_REGIMES[int(order[0])]
        secondary = NUMERIC_REGIMES[int(order[1])]
        label = f"{primary} → {secondary}" if weights[int(order[1])] > 0.24 else primary
        return ModeState(label=label, travel=float(tr))
