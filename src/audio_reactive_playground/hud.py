import os
from typing import Tuple
from PIL import ImageDraw, ImageFont

from .audio import AudioFrame
from .themes import Theme

Rect = Tuple[int, int, int, int]

FONT_CANDIDATES = [
    "/System/Library/Fonts/SFNSMono.ttf",
    "/System/Library/Fonts/Menlo.ttc",
    "/System/Library/Fonts/Supplemental/Courier New.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
]


def load_mono_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def format_timecode(seconds: float) -> str:
    mins = int(seconds // 60)
    secs = int(seconds % 60)
    hundredths = int((seconds - int(seconds)) * 100)
    return f"{mins:02d}:{secs:02d}.{hundredths:02d}"


class EditorialHUD:
    """
    Quiet, architectural frame and precision telemetry overlay:
    - Outer hairline border & corner registration marks
    - Top header: continuous travel distance & live morphing topology state + timecode & BPM
    - Bottom footer: bar/beat counter, track label, and subtle LO / MD / HI meters
    """

    def __init__(self, scale: float = 1.0, track_label: str = "") -> None:
        self.scale = scale
        self.track_label = track_label.upper()[:32]
        self.font_sm = load_mono_font(max(10, int(round(15 * scale))))
        self.font_xs = load_mono_font(max(9, int(round(13 * scale))))

    def get_viewport(self, w: int, h: int, show_hud: bool = True) -> Rect:
        margin_x = int(round(min(w, h) * 0.065))
        margin_y = int(round(min(w, h) * 0.065))
        if not show_hud:
            return (margin_x, margin_y, w - margin_x, h - margin_y)
        header_h = int(round(46 * self.scale))
        footer_h = int(round(52 * self.scale))
        return (margin_x, margin_y + header_h, w - margin_x, h - margin_y - footer_h)

    def draw(
        self,
        draw: ImageDraw.ImageDraw,
        w: int,
        h: int,
        audio: AudioFrame,
        bpm: float,
        state_label: str,
        travel: float,
        theme: Theme,
    ) -> None:
        s = self.scale
        margin = int(round(min(w, h) * 0.065))
        x0, y0 = margin, margin
        x1, y1 = w - margin, h - margin

        lw = max(1, int(round(1.0 * s)))
        rule_col = theme.rgba(theme.grid, 0.90)
        muted_col = theme.rgba(theme.fg_muted, 0.85)
        fg_col = theme.rgba(theme.fg, 0.92)
        accent_col = theme.rgba(theme.accent, 0.95)

        header_y = y0 + int(round(36 * s))
        footer_y = y1 - int(round(40 * s))

        # 1. Outer architectural hairline rules
        draw.line([(x0, header_y), (x1, header_y)], fill=rule_col, width=lw)
        draw.line([(x0, footer_y), (x1, footer_y)], fill=rule_col, width=lw)

        # Corner registration crosshairs (+)
        arm = int(round(7 * s))
        for cx, cy in [(x0, y0), (x1, y0), (x0, y1), (x1, y1)]:
            draw.line([(cx - arm, cy), (cx + arm, cy)], fill=muted_col, width=lw)
            draw.line([(cx, cy - arm), (cx, cy + arm)], fill=muted_col, width=lw)

        # 2. Top Header: Left = Travel distance & live morphing topology, Right = Timecode & BPM
        text_y_top = y0 + int(round(8 * s))
        travel_str = f"Δ{travel:05.1f}"
        draw.text((x0 + int(round(12 * s)), text_y_top), travel_str, fill=accent_col, font=self.font_sm)
        draw.text((x0 + int(round(82 * s)), text_y_top), f"/  {state_label}", fill=fg_col, font=self.font_sm)

        right_label = f"{format_timecode(audio.time)}   {bpm:05.1f} BPM"
        bbox = draw.textbbox((0, 0), right_label, font=self.font_sm)
        rw = bbox[2] - bbox[0]
        draw.text((x1 - rw - int(round(12 * s)), text_y_top), right_label, fill=muted_col, font=self.font_sm)

        # 3. Bottom Footer: Left = Bar/Beat + Track, Right = Band Telemetry
        text_y_bot = footer_y + int(round(12 * s))
        bar_num = (audio.beat_index // 4) + 1
        beat_in_bar = (audio.beat_index % 4) + 1
        left_footer = f"BAR {bar_num:03d}.{beat_in_bar}"
        if self.track_label:
            left_footer = f"{left_footer}   {self.track_label}"
        draw.text((x0 + int(round(12 * s)), text_y_bot), left_footer, fill=muted_col, font=self.font_xs)

        bands = [("LO", audio.bass), ("MD", audio.mid), ("HI", audio.high)]
        bar_w = int(round(46 * s))
        bar_h = max(2, int(round(3 * s)))
        group_w = int(round(108 * s))
        start_x = x1 - int(round(12 * s)) - len(bands) * group_w

        for idx, (lbl, val) in enumerate(bands):
            gx = start_x + idx * group_w
            draw.text((gx, text_y_bot), lbl, fill=muted_col, font=self.font_xs)
            bx = gx + int(round(26 * s))
            by = text_y_bot + int(round(6 * s))
            draw.rectangle([bx, by, bx + bar_w, by + bar_h], fill=rule_col)
            fill_w = int(round(bar_w * max(0.0, min(1.0, val))))
            if fill_w > 0:
                c = accent_col if val > 0.72 else fg_col
                draw.rectangle([bx, by, bx + fill_w, by + bar_h], fill=c)
            num_x = bx + bar_w + int(round(6 * s))
            draw.text((num_x, text_y_bot), f"{int(round(val * 99)):02d}", fill=muted_col, font=self.font_xs)
