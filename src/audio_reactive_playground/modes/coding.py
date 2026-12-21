import math
import numpy as np
from PIL import Image, ImageDraw

from ..audio import AudioFrame
from ..hud import load_mono_font
from ..themes import Theme
from . import ModeState, Rect, VisualMode

CODING_REGIMES = ["KERNEL", "SHADER", "MATRIX", "TELEMETRY"]
Token = tuple[str, str]


def _build_line_tokens(line_idx: int, regime: int, val: float, spec_val: float, energy: float, tr: float) -> tuple[int, list[Token], bool]:
    """
    Deterministically generates a minimalist mathematical/DSP code line
    for infinite line index `line_idx` with live audio-reactive literals.
    Returns: (indent_level, tokens, has_sparkline)
    """
    v_str = f"{val:0.3f}"
    s_str = f"{spec_val:0.2f}"
    e_str = f"{energy:0.2f}"
    rad_str = f"{(tr * 0.6 + (line_idx % 17) * 0.13) % 6.283:0.2f}"
    hz_val = int(40 + spec_val * 11800)
    hex_addr = f"0x{(line_idx * 0x1A4 + 0x4000) & 0xFFFF:04X}"
    reg_id = line_idx % 12

    if regime == 0:  # KERNEL
        patterns: list[tuple[int, list[Token], bool]] = [
            (0, [("kw", "fn "), ("id", "synthesize"), ("op", "("), ("id", "buf"), ("op", ": &mut ["), ("kw", "f32"), ("op", "], "), ("id", "dt"), ("op", ": "), ("kw", "f32"), ("op", ") {")], False),
            (1, [("kw", "let "), ("id", "omega"), ("op", " = "), ("num", rad_str), ("op", " * "), ("id", "TAU"), ("op", ";")], False),
            (1, [("kw", "let "), ("id", "env"), ("op", " = "), ("id", "follow"), ("op", "("), ("num", e_str), ("op", ", "), ("num", "0.14"), ("op", ");")], False),
            (1, [("kw", "for "), ("id", "k"), ("kw", " in "), ("num", "0"), ("op", ".."), ("num", "32"), ("op", " {")], False),
            (2, [("id", "fft"), ("op", "["), ("id", "k"), ("op", "] *= "), ("num", v_str), ("op", "; "), ("cm", f"// {hz_val} Hz")], True),
            (2, [("id", "phase"), ("op", " += "), ("id", "omega"), ("op", " * "), ("id", "dt"), ("op", " + "), ("num", s_str), ("op", ";")], False),
            (2, [("id", "buf"), ("op", "["), ("id", "k"), ("op", "] = "), ("id", "sin"), ("op", "("), ("id", "phase"), ("op", ") * "), ("id", "env"), ("op", ";")], False),
            (1, [("op", "}")], False),
            (1, [("kw", "return "), ("id", "norm"), ("op", "("), ("id", "buf"), ("op", ", "), ("num", v_str), ("op", ");")], False),
            (0, [("op", "}")], False),
            (0, [("cm", f"// sync {hex_addr}  rms={e_str}")], True),
            (0, [("kw", "emit"), ("op", "("), ("num", s_str), ("op", ", "), ("num", e_str), ("op", ");")], False),
        ]
    elif regime == 1:  # SHADER
        patterns = [
            (0, [("kw", "vec3 "), ("id", "manifold"), ("op", "("), ("kw", "vec2 "), ("id", "uv"), ("op", ", "), ("kw", "float "), ("id", "t"), ("op", ") {")], False),
            (1, [("kw", "float "), ("id", "r"), ("op", " = "), ("id", "length"), ("op", "("), ("id", "uv"), ("op", ");")], False),
            (1, [("kw", "float "), ("id", "w"), ("op", " = "), ("id", "sin"), ("op", "("), ("id", "r"), ("op", " * "), ("num", "5.2"), ("op", " - "), ("id", "t"), ("op", ") * "), ("num", v_str), ("op", ";")], False),
            (1, [("kw", "vec3 "), ("id", "p"), ("op", " = "), ("kw", "vec3"), ("op", "("), ("id", "uv"), ("op", ", "), ("id", "w"), ("op", " * "), ("num", s_str), ("op", ");")], False),
            (1, [("id", "p.xz"), ("op", " *= "), ("id", "rot2d"), ("op", "("), ("num", rad_str), ("op", ");")], False),
            (1, [("kw", "float "), ("id", "d"), ("op", " = "), ("id", "sd_torus"), ("op", "("), ("id", "p"), ("op", ", "), ("num", s_str), ("op", ");")], False),
            (1, [("cm", f"// sdf  flux={v_str}  gain={e_str}")], True),
            (1, [("kw", "return "), ("id", "mix"), ("op", "("), ("id", "BONE"), ("op", ", "), ("id", "SIENNA"), ("op", ", "), ("num", e_str), ("op", ");")], False),
            (0, [("op", "}")], False),
            (0, [("kw", "const "), ("id", "EPS"), ("op", ": "), ("kw", "f32"), ("op", " = "), ("num", "1e-4"), ("op", ";")], False),
            (0, [("cm", f"// pass {hex_addr}  spec={s_str}")], True),
            (0, [("id", "dispatch"), ("op", "("), ("num", rad_str), ("op", ");")], False),
        ]
    elif regime == 2:  # MATRIX
        patterns = [
            (0, [("kw", "struct "), ("id", "Projection"), ("op", " {")], False),
            (1, [("id", "basis"), ("op", ": "), ("kw", "mat4"), ("op", ","), ("cm", f" // det={v_str}")], False),
            (1, [("id", "eigen"), ("op", ": ["), ("kw", "f32"), ("op", "; "), ("num", "4"), ("op", "],")], False),
            (0, [("op", "}")], False),
            (0, [("kw", "impl "), ("id", "Projection"), ("op", " {")], False),
            (1, [("kw", "fn "), ("id", "step"), ("op", "(&mut "), ("kw", "self"), ("op", ", "), ("id", "flux"), ("op", ": "), ("kw", "f32"), ("op", ") {")], False),
            (2, [("kw", "self"), ("op", ".basis = "), ("id", "rot_y"), ("op", "("), ("num", rad_str), ("op", ") * "), ("id", "M"), ("op", ";")], False),
            (2, [("kw", "let "), ("id", "n"), ("op", " = "), ("id", "frobenius"), ("op", "("), ("num", v_str), ("op", ", "), ("num", s_str), ("op", ");")], False),
            (2, [("cm", f"// trace={e_str}  addr={hex_addr}")], True),
            (1, [("op", "}")], False),
            (0, [("op", "}")], False),
            (0, [("id", "commit"), ("op", "("), ("num", v_str), ("op", ");")], False),
        ]
    else:  # TELEMETRY
        patterns = [
            (0, [("kw", "assert!"), ("op", "("), ("id", "coherence"), ("op", " >= "), ("num", e_str), ("op", ");")], False),
            (0, [("kw", "yield "), ("id", "Frame"), ("op", " { "), ("id", "ptr"), ("op", ": "), ("num", hex_addr), ("op", ", "), ("id", "f"), ("op", ": "), ("num", v_str), ("op", " };")], False),
            (1, [("id", "stream"), ("op", "::"), ("id", "emit"), ("op", "("), ("num", s_str), ("op", "); "), ("cm", f"// {hz_val} Hz")], True),
            (1, [("kw", "let "), ("id", "delta"), ("op", " = "), ("id", "integrate"), ("op", "("), ("num", v_str), ("op", ");")], False),
            (1, [("kw", "if "), ("id", "delta"), ("op", " > "), ("num", "0.62"), ("op", " {")], False),
            (2, [("id", "lock_phase"), ("op", "("), ("num", rad_str), ("op", ");")], False),
            (2, [("cm", f"// peak  gain={e_str}  bin={reg_id:02d}")], True),
            (1, [("op", "}")], False),
            (0, [("kw", "const "), ("id", "GAIN"), ("op", " = ["), ("num", e_str), ("op", ", "), ("num", s_str), ("op", ", "), ("num", v_str), ("op", "];")], False),
            (0, [("cm", f"// ok  ptr={hex_addr}")], False),
            (0, [("id", "flush"), ("op", "("), ("num", v_str), ("op", ");")], False),
            (0, [("id", "sync_clock"), ("op", "("), ("num", rad_str), ("op", ");")], False),
        ]

    return patterns[reg_id]


class CodingMode(VisualMode):
    """
    Audio-reactive live-typing & fragmenting minimalist code mode.

    - Code is actively typed character-by-character to the music's energy and
      rhythm (quiet passages type deliberately; energetic drops stream rapidly).
    - Bass & onset hits physically fragment/separate tokens horizontally with
      delicate architectural hairline bridges before gliding back into alignment.
    - Supports --zoom for monumental macro code and --jazz for parallax glyphs,
      inline spectrum bar graphs, and heightened spatial fragmentation.
    """

    name = "coding"
    description = "Audio-driven live-typing code stream with rhythmic token fragmentation, syntax hierarchy, and inline telemetry."

    def __init__(self, scale: float = 1.0, seed: int = 17, zoom: float = 1.0, jazz: float = 0.0) -> None:
        super().__init__(scale=scale, seed=seed, zoom=zoom, jazz=jazz)
        rng = np.random.default_rng(seed)

        self.regime_phases = rng.uniform(0.0, 2.0 * np.pi, size=4).astype(np.float32)
        self.line_offset = int(rng.integers(100, 900))
        self.frag_dirs = rng.uniform(-1.0, 1.0, size=64).astype(np.float32)

        # Seeded jazz flare DNA
        self.flare_glyphs = float(rng.uniform(0.6, 1.0)) if rng.random() < 0.85 else 0.0
        self.flare_spark = float(rng.uniform(0.65, 1.0))
        self.flare_frag = float(rng.uniform(0.7, 1.0))
        if self.jazz > 0 and self.flare_glyphs < 0.3:
            self.flare_glyphs = 0.85

        self.glyph_pool = ["{ }", "λ", "Σ", "//", "0x", "->", "[]"]
        self.bg_glyphs = [self.glyph_pool[int(i)] for i in rng.integers(0, len(self.glyph_pool), size=3)]
        self.glyph_x0 = rng.uniform(0.18, 0.78, size=3).astype(np.float32)
        self.glyph_y0 = rng.uniform(0.08, 0.92, size=3).astype(np.float32)
        self.glyph_speed = rng.uniform(0.02, 0.05, size=3).astype(np.float32)

        self._phi = (1.0 + math.sqrt(5.0)) / 2.0
        self._sqrt2 = math.sqrt(2.0)

        eff_scale = self.scale * self.zoom
        self.font_code = load_mono_font(max(10, int(round(14 * eff_scale))))
        self.font_gutter = load_mono_font(max(9, int(round(12 * eff_scale))))
        self.font_glyph = load_mono_font(max(44, int(round(132 * eff_scale))))

        # Precompute monospace character advance width & height once (3-4x faster rendering)
        dummy_draw = ImageDraw.Draw(Image.new("RGBA", (16, 16)))
        bbox = dummy_draw.textbbox((0, 0), "MMMMMMMMMM", font=self.font_code)
        self.char_w = (bbox[2] - bbox[0]) / 10.0
        self.char_h = max(10.0, float(bbox[3] - bbox[1]))

    def _regime_weights(self, audio: AudioFrame) -> np.ndarray:
        tr = audio.travel * 0.18
        p = self.regime_phases
        scores = np.array([
            math.sin(tr * 0.92 + float(p[0])) + 0.35 * audio.bass,
            math.sin(tr * 0.92 * self._sqrt2 + float(p[1])) + 0.35 * audio.mid,
            math.cos(tr * 0.84 + float(p[2])) + 0.35 * audio.brightness,
            math.sin(tr * 0.74 * self._phi + float(p[3])) + 0.35 * audio.energy_arc,
        ], dtype=np.float32)
        temp = 0.45
        shifted = (scores - np.max(scores)) / temp
        exp_s = np.exp(shifted)
        return exp_s / np.sum(exp_s)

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

        eff_scale = self.scale * self.zoom
        lw_thin = max(1, int(round(1.0 * self.scale)))
        lw_med = max(2, int(round(2.0 * self.scale)))

        weights = self._regime_weights(audio)
        order = np.argsort(weights)[::-1]
        dominant = int(order[0])

        # 1. Optional Jazz Layer: Monumental Parallax Code Glyphs
        glyph_amt = self.jazz * self.flare_glyphs
        if glyph_amt > 0.12:
            for k in range(3):
                gy_norm = (float(self.glyph_y0[k]) - tr * float(self.glyph_speed[k])) % 1.3 - 0.15
                gx = x0 + float(self.glyph_x0[k]) * vw * 0.70
                gy = y0 + gy_norm * vh
                g_alpha = min(0.12, (0.03 + 0.09 * glyph_amt) * (0.60 + 0.40 * audio.energy_arc))
                g_col = theme.accent if k == 0 else theme.fg
                draw.text((gx, gy), self.bg_glyphs[k], fill=theme.rgba(g_col, g_alpha), font=self.font_glyph)

        # 2. Layout: Gutter + Live Typing Terminal Geometry
        gutter_w = int(round(56 * eff_scale))
        code_x0 = x0 + gutter_w + int(round(18 * eff_scale))
        indent_px = int(round(24 * eff_scale))
        line_h = max(22.0, 35.0 * eff_scale)

        # Vertical gutter hairline pulses softly with bass
        draw.line(
            [(x0 + gutter_w, y0), (x0 + gutter_w, y1)],
            fill=theme.rgba(theme.accent_soft if audio.bass > 0.65 else theme.grid, 0.55 + 0.35 * audio.bass),
            width=lw_thin,
        )

        # Audio-driven typing head:
        # `line_cursor` advances strictly with cumulative musical travel (faster on beats/drops!)
        lines_per_travel = 1.65 + 0.35 * self.jazz
        line_cursor = tr * lines_per_travel
        active_line_idx = int(math.floor(line_cursor))
        typing_progress = line_cursor - active_line_idx  # 0.0 -> 1.0 as current line types out

        # Anchor the active typing line at ~72% down the viewport; completed lines scroll smoothly up
        cursor_anchor_y = y0 + vh * 0.72
        visible_above = int(math.ceil((cursor_anchor_y - y0) / line_h)) + 2

        # Smoothly highlight the active typing band
        active_y = cursor_anchor_y - typing_progress * line_h
        band_alpha = 0.05 + 0.08 * audio.bass + 0.06 * audio.onset
        draw.rectangle(
            [x0, active_y - 3 * eff_scale, x1, active_y + line_h - 3 * eff_scale],
            fill=theme.rgba(theme.accent, min(0.20, band_alpha)),
        )
        # Crisp active-line horizontal trace on strong onset/bass
        if audio.onset > 0.35 or audio.bass > 0.55:
            trace_a = min(0.55, 0.15 + 0.40 * max(audio.onset, audio.bass))
            draw.line([(x0, active_y + line_h - 3 * eff_scale), (x1, active_y + line_h - 3 * eff_scale)], fill=theme.rgba(theme.accent, trace_a), width=lw_thin)

        spec = audio.spectrum
        n_bins = len(spec)

        # Global rhythmic fragmentation impulse (bass + onset push tokens apart cleanly, then glide back)
        frag_impulse = max(0.0, (audio.bass * 0.65 + audio.onset * 0.55) - 0.32)
        frag_strength = frag_impulse * (1.0 + 1.35 * self.jazz * self.flare_frag)

        # 3. Render completed lines above + the actively typing line at the cursor
        for offset in range(visible_above, -1, -1):
            line_num = active_line_idx - offset
            if line_num < 0:
                continue
            world_line = self.line_offset + line_num
            # Smooth continuous upward scroll as typing_progress advances
            ly = cursor_anchor_y - (offset + typing_progress) * line_h
            if ly < y0 - line_h or ly > y1 + line_h:
                continue

            is_typing_line = (offset == 0)
            age_fade = float(np.clip(1.0 - (offset / max(1.0, visible_above)) * 0.72, 0.18, 1.0))

            # Map line to spectrum bin
            bin_idx = abs(world_line) % n_bins
            s_val = float(spec[bin_idx])
            wave_val = 0.5 + 0.5 * math.sin(world_line * 0.45 - tr * 1.1)
            energy = float(np.clip(0.50 * s_val + 0.25 * wave_val + 0.30 * audio.bass, 0.0, 1.0))

            # Gutter line number
            line_num_txt = f"{abs(world_line) % 10000:04d}"
            num_col = theme.accent if is_typing_line else theme.fg_muted
            num_a = 0.92 if is_typing_line else (0.45 + 0.30 * s_val) * age_fade
            draw.text((x0 + int(round(6 * eff_scale)), ly + int(round(4 * eff_scale))), line_num_txt, fill=theme.rgba(num_col, num_a), font=self.font_gutter)

            # Gutter audio-reactive energy bar per line
            if is_typing_line or s_val > 0.55:
                bar_h = (line_h - 8 * eff_scale) * (1.0 if is_typing_line else s_val)
                bar_y0 = ly + (line_h - bar_h) * 0.5
                draw.rectangle(
                    [x0 + gutter_w - lw_med * 2, bar_y0, x0 + gutter_w, bar_y0 + bar_h],
                    fill=theme.rgba(theme.accent, (0.95 if is_typing_line else 0.55 * s_val) * age_fade),
                )

            indent, tokens, has_spark = _build_line_tokens(world_line, dominant, wave_val, s_val, energy, tr)

            # Indentation hairlines
            for ind in range(indent):
                gx = code_x0 + ind * indent_px + int(round(4 * eff_scale))
                draw.line([(gx, ly), (gx, ly + line_h)], fill=theme.rgba(theme.grid, 0.60 * age_fade), width=lw_thin)

            # Total characters on this line (used to slice cleanly when actively typing!)
            full_len = sum(len(tok_txt) for _, tok_txt in tokens)
            if is_typing_line:
                # Smooth ease-out character reveal across the typing line
                reveal_frac = min(1.0, typing_progress * 1.18)
                chars_to_show = int(round(full_len * reveal_frac))
            else:
                chars_to_show = full_len

            # Subtle horizontal shift on high energy (fragmentation drift per line)
            line_frag_dir = float(self.frag_dirs[abs(world_line) % len(self.frag_dirs)])
            line_shift_x = line_frag_dir * frag_strength * 26.0 * eff_scale * (0.25 if is_typing_line else s_val)

            cx = code_x0 + indent * indent_px + line_shift_x
            ty = ly + int(round(3 * eff_scale))
            base_alpha = (0.95 if is_typing_line else (0.38 + 0.56 * energy)) * age_fade

            chars_drawn = 0
            for t_idx, (kind, text) in enumerate(tokens):
                if chars_drawn >= chars_to_show:
                    break
                remaining = chars_to_show - chars_drawn
                visible_text = text[:remaining]
                chars_drawn += len(visible_text)

                if not visible_text:
                    continue

                # Rhythmic token fragmentation gap between tokens on strong hits!
                if t_idx > 0 and frag_strength > 0.08 and not is_typing_line:
                    gap = frag_strength * (8.0 + 18.0 * s_val) * eff_scale
                    if gap > 2.5 * eff_scale and cx < x1 - 12:
                        # Delicate architectural connector hairline across the fragmented gap
                        mid_y = ty + self.char_h * 0.55
                        draw.line(
                            [(cx + 2, mid_y), (cx + gap - 2, mid_y)],
                            fill=theme.rgba(theme.accent_soft, min(0.55, frag_strength * 0.7) * age_fade),
                            width=lw_thin,
                        )
                    cx += gap

                if cx > x1 - 8:
                    break

                tw = len(visible_text) * self.char_w

                # Inverted terracotta highlight pills on live numbers (stronger on bass/onset)
                if kind == "num" and (is_typing_line or energy > 0.62 or (frag_strength > 0.25 and s_val > 0.52)):
                    pad_x = 3.5 * eff_scale
                    pad_y = 2.0 * eff_scale
                    pill_a = min(0.95, (0.72 + 0.25 * energy) * age_fade)
                    draw.rectangle(
                        [cx - pad_x, ty - pad_y, cx + tw + pad_x, ty + self.char_h + pad_y],
                        fill=theme.rgba(theme.accent, pill_a),
                    )
                    draw.text((cx, ty), visible_text, fill=theme.rgba(theme.bg, 0.96 * age_fade), font=self.font_code)
                else:
                    if kind == "kw":
                        col = theme.rgba(theme.accent_soft, min(0.96, base_alpha * 1.05))
                    elif kind == "num":
                        col = theme.rgba(theme.accent, min(0.96, base_alpha * 1.05))
                    elif kind == "cm" or kind == "op":
                        col = theme.rgba(theme.fg_muted, base_alpha * 0.85)
                    else:
                        col = theme.rgba(theme.fg, min(0.96, base_alpha))
                    draw.text((cx, ty), visible_text, fill=col, font=self.font_code)

                cx += tw

            # Live terracotta typing block cursor (█) at the exact typing head!
            if is_typing_line and cx < x1 - 10:
                cur_w = max(6.0, self.char_w * (0.95 + 0.35 * audio.onset))
                cur_h = self.char_h + 4 * eff_scale
                cur_alpha = 0.78 + 0.22 * audio.bass
                draw.rectangle(
                    [cx + 2 * eff_scale, ty - 2 * eff_scale, cx + 2 * eff_scale + cur_w, ty - 2 * eff_scale + cur_h],
                    fill=theme.rgba(theme.accent, cur_alpha),
                )

            # Live Inline Micro-Spectrum Bar Graph on comment lines (always active, enhanced by --jazz)
            spark_amt = 0.55 + 0.45 * self.jazz * self.flare_spark
            if has_spark and not is_typing_line and cx + 52 * eff_scale < x1:
                sx = cx + int(round(12 * eff_scale))
                bar_max_h = line_h * 0.56
                bar_y_base = ly + line_h * 0.76
                n_bars = 12
                bar_w = max(2, int(round(3.0 * eff_scale)))
                bar_gap = int(round(5.0 * eff_scale))
                for b in range(n_bars):
                    b_val = float(spec[(bin_idx + b * 2) % n_bins])
                    bh = max(2.0, bar_max_h * b_val)
                    bx = sx + b * bar_gap
                    if bx + bar_w > x1 - 8:
                        break
                    b_col = theme.accent if b_val > 0.58 else theme.fg_muted
                    draw.rectangle(
                        [bx, bar_y_base - bh, bx + bar_w, bar_y_base],
                        fill=theme.rgba(b_col, (0.35 + 0.60 * b_val) * age_fade * spark_amt),
                    )

        # 4. Quiet architectural live-status footer line right below the typing head
        status_y = cursor_anchor_y + line_h * 1.15
        if status_y + line_h < y1:
            frag_pct = int(min(99, round(frag_strength * 65)))
            status_txt = f"▸ TYPING  LINE {abs(self.line_offset + active_line_idx) % 10000:04d}   FRAG {frag_pct:02d}%   FLUX {int(audio.rms * 99):02d}"
            draw.text(
                (code_x0, status_y),
                status_txt,
                fill=theme.rgba(theme.fg_muted, 0.55 + 0.30 * audio.energy_arc),
                font=self.font_gutter,
            )

        primary = CODING_REGIMES[int(order[0])]
        secondary = CODING_REGIMES[int(order[1])]
        label = f"{primary} → {secondary}" if weights[int(order[1])] > 0.24 else primary
        return ModeState(label=label, travel=float(tr))
