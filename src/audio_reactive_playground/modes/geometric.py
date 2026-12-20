import math
import numpy as np
from PIL import ImageDraw, ImageFont

from ..audio import AudioFrame
from ..hud import load_mono_font
from ..themes import Theme
from . import ModeState, Rect, VisualMode

TOPOLOGY_NAMES = ["HORIZON", "TORUS", "SPHERE", "HYPERBOLA", "HELIX"]


class GeometricMode(VisualMode):
    """
    Continuous, non-repeating 3D mathematical journey.

    A unified (U x V) parametric manifold glides through an infinite parallax
    coordinate field, smoothly morphing between pure mathematical topologies
    (Wave Horizon, Harmonic Torus, Geodesic Shell, Hyperbolic Fold, Helical
    Ribbon) while reacting to the music's spectrum, transients, and macro arc.
    """

    name = "geometric"
    description = "Continuous morphing 3D mathematical manifold with parallax coordinate space and optional jazz flare."

    def __init__(self, scale: float = 1.0, seed: int = 17, zoom: float = 1.0, jazz: float = 0.0) -> None:
        super().__init__(scale=scale, seed=seed, zoom=zoom, jazz=jazz)
        self.font_micro: ImageFont.FreeTypeFont | ImageFont.ImageFont = load_mono_font(max(9, int(round(10 * scale))))

        # Shared parametric lattice (U x V)
        self.nu = 20
        self.nv = 24
        u = np.linspace(-1.0, 1.0, self.nu, dtype=np.float32)
        v = np.linspace(-1.0, 1.0, self.nv, dtype=np.float32)
        self.U, self.V = np.meshgrid(u, v, indexing="ij")
        self.U_ang = (self.U + 1.0) * np.pi
        self.V_ang = (self.V + 1.0) * np.pi
        self.R_uv = np.hypot(self.U, self.V)

        # Infinite parallax architectural markers in 3D space
        rng = np.random.default_rng(seed)
        n_markers = 85
        self.marker_x = rng.uniform(-2.6, 2.6, size=n_markers).astype(np.float32)
        self.marker_y = rng.uniform(-3.2, 3.2, size=n_markers).astype(np.float32)
        self.marker_z0 = rng.uniform(0.0, 1.0, size=n_markers).astype(np.float32)
        self.marker_kind = rng.integers(0, 3, size=n_markers)

        # Unique mathematical DNA per seed so every run creates a fresh journey
        self.topo_phases = rng.uniform(0.0, 2.0 * np.pi, size=5).astype(np.float32)
        self.cam_phases = rng.uniform(0.0, 2.0 * np.pi, size=5).astype(np.float32)
        self.orbit_dir = float(rng.choice([-1.0, 1.0]))
        self.wave_freq_u = float(rng.uniform(3.4, 5.2))
        self.wave_freq_v = float(rng.uniform(3.0, 4.6))
        self.helix_turns_base = float(rng.uniform(1.9, 3.1))
        self.fold_base = float(rng.uniform(0.60, 0.95))

        # Fixed landmark vertices for stable, non-flickering coordinate callouts
        self.landmarks = [
            (int(rng.integers(3, self.nu - 3)), int(rng.integers(3, self.nv - 3)))
            for _ in range(4)
        ]

        # Seeded creative flare DNA (activated & scaled by self.jazz)
        self.flare_echo = float(rng.uniform(0.55, 1.0)) if rng.random() < 0.85 else 0.0
        self.flare_gyro = float(rng.uniform(0.55, 1.0)) if rng.random() < 0.85 else 0.0
        self.flare_tethers = float(rng.uniform(0.55, 1.0)) if rng.random() < 0.80 else 0.0
        self.flare_filament = float(rng.uniform(0.55, 1.0)) if rng.random() < 0.80 else 0.0
        self.flare_facets = float(rng.uniform(0.55, 1.0)) if rng.random() < 0.85 else 0.0
        if self.jazz > 0 and (self.flare_echo + self.flare_filament + self.flare_facets) < 0.5:
            self.flare_echo = 0.85
            self.flare_filament = 0.85
        self.filament_freq = (int(rng.integers(2, 5)), int(rng.integers(3, 6)), int(rng.integers(2, 5)))
        self.tether_pairs = [
            (
                (int(rng.integers(2, self.nu - 2)), int(rng.integers(2, self.nv - 2))),
                (int(rng.integers(2, self.nu - 2)), int(rng.integers(2, self.nv - 2))),
            )
            for _ in range(10)
        ]

        # Smooth non-repeating irrational phase multipliers
        self._phi = (1.0 + math.sqrt(5.0)) / 2.0
        self._sqrt2 = math.sqrt(2.0)

    def _topology_weights(self, audio: AudioFrame) -> np.ndarray:
        tr = audio.travel * 0.22
        p = self.topo_phases
        scores = np.array([
            math.sin(tr * 0.95 + float(p[0])) + 0.45 * (1.0 - audio.brightness),
            math.sin(tr * 0.95 * self._sqrt2 + float(p[1])) + 0.35 * audio.bass,
            math.sin(tr * 0.95 / self._phi + float(p[2])) + 0.35 * audio.energy_arc,
            math.cos(tr * 0.83 + float(p[3])) + 0.40 * audio.brightness,
            math.sin(tr * 0.71 * self._phi + float(p[4])) + 0.30 * audio.mid,
        ], dtype=np.float32)
        temp = 0.42
        shifted = (scores - np.max(scores)) / temp
        exp_s = np.exp(shifted)
        return exp_s / np.sum(exp_s)

    def _compute_manifold(self, audio: AudioFrame, weights: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        t = audio.time
        tr = audio.travel
        U, V = self.U, self.V
        ua, va = self.U_ang, self.V_ang

        spec = audio.spectrum
        n_bins = len(spec)
        bin_idx = np.clip((self.R_uv / 1.42 * (n_bins - 1)).astype(int), 0, n_bins - 1)
        spec_field = spec[bin_idx]

        # Smooth continuous traveling wave along U (no beat-boundary sawtooth snap)
        wave_phase = tr * 1.15
        beat_wave = (0.5 + 0.5 * np.sin(U * np.pi * 1.5 - wave_phase)) * (0.20 + 0.55 * audio.onset)
        harmonic = (
            np.sin(U * self.wave_freq_u - tr * 0.95) * np.cos(V * self.wave_freq_v + t * 0.45) * (0.50 + 0.40 * audio.mid)
            + np.sin(self.R_uv * 5.0 - tr * 1.25) * (0.28 + 0.42 * audio.bass)
        )
        if self.jazz > 0.0:
            overtone = np.sin((U * 2.0 + V * 1.5) * 3.8 - tr * 1.7) * (0.18 + 0.24 * audio.high)
            harmonic = harmonic + overtone * self.jazz
        mod = harmonic * (0.45 + 0.65 * spec_field) + beat_wave * 0.45

        # 0. HORIZON: Architectural gliding wave plane
        h_x = U * 1.55
        h_y = V * 1.55
        h_z = mod * (0.34 + 0.24 * audio.bass)
        p_horizon = np.stack([h_x, h_y, h_z], axis=-1)

        # 1. TORUS: Harmonic twisting torus / ribbon
        R_maj = 0.92 + 0.16 * audio.bass
        r_min = 0.36 + 0.14 * spec_field + 0.10 * beat_wave
        twist = va + ua * (1.0 + 0.5 * math.sin(tr * 0.35))
        t_x = (R_maj + r_min * np.cos(twist)) * np.cos(ua)
        t_y = (R_maj + r_min * np.cos(twist)) * np.sin(ua)
        t_z = r_min * np.sin(twist) + 0.12 * np.sin(ua * 2.0 - tr)
        p_torus = np.stack([t_x, t_y, t_z], axis=-1)

        # 2. SPHERE: Geodesic harmonic shell
        lat = U * (np.pi * 0.46)
        lon = va + tr * 0.25
        rad = 1.02 + 0.18 * mod + 0.12 * audio.bass
        s_x = rad * np.cos(lat) * np.cos(lon)
        s_y = rad * np.sin(lat)
        s_z = rad * np.cos(lat) * np.sin(lon)
        p_sphere = np.stack([s_x, s_y, s_z], axis=-1)

        # 3. HYPERBOLA: Kinetic hyperbolic saddle / architectural origami fold
        fold_k = self.fold_base + 0.35 * math.sin(tr * 0.45 + float(self.cam_phases[0]))
        k_x = U * 1.38
        k_y = V * 1.38
        k_z = (U * U - V * V) * fold_k + 0.22 * mod
        p_hyper = np.stack([k_x, k_y, k_z], axis=-1)

        # 4. HELIX: Sweeping 3D parametric spiral ribbon
        turns = self.helix_turns_base + 0.6 * math.sin(tr * 0.3 + float(self.cam_phases[1]))
        ang_h = U * np.pi * turns + tr * 0.65
        width_h = V * (0.48 + 0.16 * audio.mid)
        hx = (0.78 + width_h * np.cos(ang_h * 0.5)) * np.cos(ang_h)
        hy = U * 1.48 + 0.12 * mod
        hz = (0.78 + width_h * np.cos(ang_h * 0.5)) * np.sin(ang_h) + width_h * np.sin(ang_h * 0.5) * 0.6
        p_helix = np.stack([hx, hy, hz], axis=-1)

        pts = (
            weights[0] * p_horizon
            + weights[1] * p_torus
            + weights[2] * p_sphere
            + weights[3] * p_hyper
            + weights[4] * p_helix
        )

        crest = np.clip(0.45 * spec_field + 0.55 * beat_wave + 0.25 * np.abs(mod), 0.0, 1.0)
        return pts, crest

    @staticmethod
    def _rotate_3d(pts: np.ndarray, rx: float, ry: float, rz: float) -> np.ndarray:
        cx, sx = math.cos(rx), math.sin(rx)
        cy, sy = math.cos(ry), math.sin(ry)
        cz, sz = math.cos(rz), math.sin(rz)

        mx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], dtype=np.float32)
        my = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float32)
        mz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], dtype=np.float32)
        return pts @ (mx @ my @ mz).T

    def _draw_parallax_field(
        self,
        draw: ImageDraw.ImageDraw,
        rect: Rect,
        audio: AudioFrame,
        theme: Theme,
        cam_pan_x: float,
        cam_pan_y: float,
    ) -> None:
        x0, y0, x1, y1 = rect
        vw, vh = x1 - x0, y1 - y0
        cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
        f_scale = min(vw, vh) * 0.52
        lw = max(1, int(round(1.0 * self.scale)))

        depth_span = 5.0
        z_vals = 0.6 + ((self.marker_z0 - audio.travel * 0.14) % 1.0) * depth_span

        for i in range(len(z_vals)):
            z = float(z_vals[i])
            persp = 1.8 / z
            sx = cx + (float(self.marker_x[i]) - cam_pan_x * 0.6) * f_scale * persp
            sy = cy + (float(self.marker_y[i]) - cam_pan_y * 0.6) * f_scale * persp

            if not (x0 <= sx <= x1 and y0 <= sy <= y1):
                continue

            fade_far = min(1.0, (5.6 - z) / 1.4)
            fade_near = min(1.0, (z - 0.6) / 0.8)
            alpha = max(0.0, min(1.0, fade_far * fade_near)) * (0.28 + 0.22 * audio.energy_arc)
            if alpha < 0.03:
                continue

            col = theme.rgba(theme.fg_muted, alpha)
            kind = int(self.marker_kind[i])
            sz = (2.2 + 2.8 * persp) * self.scale

            if kind == 0:
                draw.line([(sx - sz, sy), (sx + sz, sy)], fill=col, width=lw)
                draw.line([(sx, sy - sz), (sx, sy + sz)], fill=col, width=lw)
            elif kind == 1:
                r = max(1.0, sz * 0.45)
                draw.ellipse([sx - r, sy - r, sx + r, sy + r], fill=col)
            else:
                pts = [(sx, sy - sz), (sx + sz, sy), (sx, sy + sz), (sx - sz, sy)]
                draw.polygon(pts, outline=col, width=lw)

    def _draw_guiding_arcs(
        self,
        draw: ImageDraw.ImageDraw,
        cx: float,
        cy: float,
        f_scale: float,
        audio: AudioFrame,
        theme: Theme,
        rx: float,
        ry: float,
        rz: float,
        cam_dist: float,
    ) -> None:
        lw = max(1, int(round(1.0 * self.scale)))
        n_arc = 96
        ang = np.linspace(0.0, 2.0 * np.pi, n_arc, endpoint=True)
        rad = 1.62 + 0.10 * audio.bass
        ring = np.stack([rad * np.cos(ang), np.zeros_like(ang), rad * np.sin(ang)], axis=-1)
        rot = self._rotate_3d(ring, rx * 0.7, ry * 0.85, rz * 0.5)

        pts_2d = []
        for p in rot:
            z = float(p[2])
            denom = max(0.8, cam_dist - z)
            persp = cam_dist / denom
            pts_2d.append((cx + float(p[0]) * f_scale * persp, cy + float(p[1]) * f_scale * persp))

        draw.line(pts_2d, fill=theme.rgba(theme.grid, 0.75), width=lw)

        # Smooth continuous phase beacon on the orbital meridian
        b_ang = (audio.travel * 0.75) % (2.0 * math.pi)
        b_pt = np.array([[rad * math.cos(b_ang), 0.0, rad * math.sin(b_ang)]], dtype=np.float32)
        b_rot = self._rotate_3d(b_pt, rx * 0.7, ry * 0.85, rz * 0.5)[0]
        b_persp = cam_dist / max(0.8, cam_dist - float(b_rot[2]))
        bx = cx + float(b_rot[0]) * f_scale * b_persp
        by = cy + float(b_rot[1]) * f_scale * b_persp
        br = (3.0 + 1.8 * audio.onset) * self.scale
        draw.ellipse([bx - br, by - br, bx + br, by + br], fill=theme.rgba(theme.accent, 0.88))

        # Jazz flare: secondary tilted gyroscopic rings with degree ticks & orbiting satellite
        gyro_amt = self.jazz * self.flare_gyro
        if gyro_amt > 0.12:
            for r_idx, (rad_mult, tilt_x, tilt_z, speed) in enumerate([(1.28, 1.15, 0.65, -0.55), (1.82, -0.85, 1.05, 0.42)]):
                if r_idx == 1 and gyro_amt < 0.45:
                    continue
                r2 = rad_mult + 0.06 * audio.mid
                ring2 = np.stack([r2 * np.cos(ang), np.zeros_like(ang), r2 * np.sin(ang)], axis=-1)
                rot2 = self._rotate_3d(ring2, rx * tilt_x + 0.5, ry * 0.6 + r_idx, rz * tilt_z)
                pts2 = []
                for p in rot2:
                    p_persp = cam_dist / max(0.8, cam_dist - float(p[2]))
                    pts2.append((cx + float(p[0]) * f_scale * p_persp, cy + float(p[1]) * f_scale * p_persp))
                ring_alpha = min(0.65, 0.25 + 0.35 * gyro_amt)
                draw.line(pts2, fill=theme.rgba(theme.fg_muted if r_idx == 0 else theme.accent_soft, ring_alpha), width=lw)

                for k in range(0, n_arc - 1, 8):
                    p_in = rot2[k] * 0.96
                    p_out = rot2[k] * 1.03
                    pi_p = cam_dist / max(0.8, cam_dist - float(p_in[2]))
                    po_p = cam_dist / max(0.8, cam_dist - float(p_out[2]))
                    draw.line(
                        [
                            (cx + float(p_in[0]) * f_scale * pi_p, cy + float(p_in[1]) * f_scale * pi_p),
                            (cx + float(p_out[0]) * f_scale * po_p, cy + float(p_out[1]) * f_scale * po_p),
                        ],
                        fill=theme.rgba(theme.fg_muted, ring_alpha * 0.9),
                        width=lw,
                    )

                s_ang = (audio.travel * speed + r_idx * 2.1) % (2.0 * math.pi)
                sp = np.array([[r2 * math.cos(s_ang), 0.0, r2 * math.sin(s_ang)]], dtype=np.float32)
                sr = self._rotate_3d(sp, rx * tilt_x + 0.5, ry * 0.6 + r_idx, rz * tilt_z)[0]
                s_persp = cam_dist / max(0.8, cam_dist - float(sr[2]))
                spx = cx + float(sr[0]) * f_scale * s_persp
                spy = cy + float(sr[1]) * f_scale * s_persp
                srad = (2.4 + 1.4 * audio.high) * self.scale
                draw.ellipse([spx - srad, spy - srad, spx + srad, spy + srad], fill=theme.rgba(theme.fg, ring_alpha + 0.2))

    def _draw_jazz_echo(
        self,
        draw: ImageDraw.ImageDraw,
        pts_3d: np.ndarray,
        cx: float,
        cy: float,
        f_scale: float,
        audio: AudioFrame,
        theme: Theme,
        rx: float,
        ry: float,
        rz: float,
        cam_dist: float,
    ) -> None:
        echo_amt = self.jazz * self.flare_echo
        if echo_amt <= 0.10:
            return
        lw = max(1, int(round(1.0 * self.scale)))
        echo_scale = 1.07 + 0.04 * audio.mid
        rot_echo = self._rotate_3d(pts_3d * echo_scale, rx - 0.18, ry - 0.24 * self.orbit_dir, rz + 0.12)
        Z = rot_echo[:, :, 2]
        persp = cam_dist / np.maximum(0.8, cam_dist - Z)
        ex = cx + rot_echo[:, :, 0] * f_scale * persp
        ey = cy + rot_echo[:, :, 1] * f_scale * persp

        alpha = min(0.32, 0.10 + 0.22 * echo_amt)
        col = theme.rgba(theme.accent_soft, alpha)
        for i in range(0, self.nu, 2):
            line_pts = list(zip(ex[i].tolist(), ey[i].tolist()))
            draw.line(line_pts, fill=col, width=lw)

    def _draw_jazz_filament(
        self,
        draw: ImageDraw.ImageDraw,
        cx: float,
        cy: float,
        f_scale: float,
        audio: AudioFrame,
        theme: Theme,
        rx: float,
        ry: float,
        rz: float,
        cam_dist: float,
    ) -> None:
        fil_amt = self.jazz * self.flare_filament
        if fil_amt <= 0.15:
            return
        lw = max(1, int(round(1.35 * self.scale)))
        fx, fy, fz = self.filament_freq
        tr = audio.travel
        s = np.linspace(0.0, 2.0 * np.pi, 220, endpoint=True)
        rad = (1.12 + 0.12 * audio.mid) * (0.85 + 0.25 * fil_amt)
        pts = np.stack([
            rad * np.sin(fx * s + tr * 0.45),
            rad * np.sin(fy * s - tr * 0.35),
            rad * np.cos(fz * s + tr * 0.28),
        ], axis=-1).astype(np.float32)

        rot = self._rotate_3d(pts, rx * 0.85, ry * 0.9, rz * 0.7)
        persp = cam_dist / np.maximum(0.8, cam_dist - rot[:, 2])
        px = cx + rot[:, 0] * f_scale * persp
        py = cy + rot[:, 1] * f_scale * persp

        alpha = min(0.75, 0.25 + 0.45 * fil_amt)
        draw.line(list(zip(px.tolist(), py.tolist())), fill=theme.rgba(theme.accent, alpha), width=lw)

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

        # Fluid, silk-smooth camera orbit driven by travel & energy_arc
        cp = self.cam_phases
        rx = 0.58 + math.sin(tr * 0.22 + float(cp[0])) * 0.58
        ry = self.orbit_dir * tr * 0.26 + math.cos(tr * 0.16 * self._sqrt2 + float(cp[1])) * 0.48 + float(cp[2])
        rz = math.sin(tr * 0.13 * self._phi + float(cp[3])) * 0.36

        cam_pan_x = math.sin(tr * 0.17 + float(cp[3])) * 0.12
        cam_pan_y = math.cos(tr * 0.14 * self._phi + float(cp[4])) * 0.14
        cx = (x0 + x1) * 0.5 + cam_pan_x * vw * 0.28
        cy = (y0 + y1) * 0.5 + cam_pan_y * vh * 0.24

        cam_dist = 3.55 - 0.42 * math.sin(tr * 0.19) - 0.26 * audio.energy_arc
        f_scale = min(vw, vh) * (0.52 + 0.03 * audio.bass) * self.zoom

        # 1. Gliding parallax coordinate markers behind the sculpture
        self._draw_parallax_field(draw, rect, audio, theme, cam_pan_x, cam_pan_y)

        # 2. Subtle 3D orbital meridian & optional jazz gyroscopic rings
        self._draw_guiding_arcs(draw, cx, cy, f_scale, audio, theme, rx, ry, rz, cam_dist)

        # 3. Compute & project the continuously morphing 3D manifold
        weights = self._topology_weights(audio)
        pts_3d, crest = self._compute_manifold(audio, weights)

        self._draw_jazz_echo(draw, pts_3d, cx, cy, f_scale, audio, theme, rx, ry, rz, cam_dist)

        rot_3d = self._rotate_3d(pts_3d, rx, ry, rz)
        Z = rot_3d[:, :, 2]
        denom = np.maximum(0.8, cam_dist - Z)
        persp = cam_dist / denom
        sx = cx + rot_3d[:, :, 0] * f_scale * persp
        sy = cy + rot_3d[:, :, 1] * f_scale * persp

        z_min, z_max = float(np.min(Z)), float(np.max(Z))
        z_norm = (Z - z_min) / (z_max - z_min + 1e-6)

        lw_thin = max(1, int(round(1.0 * self.scale)))
        lw_med = max(1, int(round(1.65 * self.scale)))

        sweep_pos = (audio.travel * 2.8) % self.nu
        segments: list[tuple[float, tuple[float, float], tuple[float, float], float, float]] = []

        for i in range(self.nu):
            d_u = abs(i - sweep_pos)
            d_u = min(d_u, self.nu - d_u)
            sweep_glow = math.exp(-(d_u ** 2) / 2.2)

            for j in range(self.nv):
                p0 = (float(sx[i, j]), float(sy[i, j]))
                z0 = float(z_norm[i, j])
                c0 = float(crest[i, j])

                if j + 1 < self.nv:
                    p1 = (float(sx[i, j + 1]), float(sy[i, j + 1]))
                    zm = 0.5 * (z0 + float(z_norm[i, j + 1]))
                    cm = 0.5 * (c0 + float(crest[i, j + 1]))
                    accent_mix = max(sweep_glow, float(np.clip((cm - 0.52) / 0.28, 0.0, 1.0)))
                    segments.append((zm, p0, p1, cm, accent_mix))

                if i + 1 < self.nu and (j % 2 == 0):
                    p2 = (float(sx[i + 1, j]), float(sy[i + 1, j]))
                    zm = 0.5 * (z0 + float(z_norm[i + 1, j]))
                    cm = 0.5 * (c0 + float(crest[i + 1, j]))
                    accent_mix = float(np.clip((cm - 0.56) / 0.28, 0.0, 1.0))
                    segments.append((zm, p0, p2, cm, accent_mix))

        segments.sort(key=lambda s: s[0])

        facet_amt = self.jazz * self.flare_facets
        if facet_amt > 0.25:
            for i in range(0, self.nu - 1, 2):
                for j in range(0, self.nv - 1, 2):
                    zm = 0.25 * (float(z_norm[i, j]) + float(z_norm[i + 1, j]) + float(z_norm[i + 1, j + 1]) + float(z_norm[i, j + 1]))
                    cm = 0.25 * (float(crest[i, j]) + float(crest[i + 1, j]) + float(crest[i + 1, j + 1]) + float(crest[i, j + 1]))
                    if zm > 0.55 and cm > 0.50:
                        quad = [
                            (float(sx[i, j]), float(sy[i, j])),
                            (float(sx[i + 1, j]), float(sy[i + 1, j])),
                            (float(sx[i + 1, j + 1]), float(sy[i + 1, j + 1])),
                            (float(sx[i, j + 1]), float(sy[i, j + 1])),
                        ]
                        f_alpha = min(0.18, (cm - 0.45) * 0.30 * facet_amt)
                        f_col = theme.accent if cm > 0.62 else theme.fg
                        draw.polygon(quad, fill=theme.rgba(f_col, f_alpha))

        fg_rgb = np.array(theme.fg, dtype=np.float32)
        acc_rgb = np.array(theme.accent, dtype=np.float32)

        for zm, p0, p1, cm, accent_mix in segments:
            alpha = float(np.clip(0.14 + 0.78 * zm, 0.12, 0.94))
            rgb = fg_rgb * (1.0 - accent_mix) + acc_rgb * accent_mix
            col = (int(rgb[0]), int(rgb[1]), int(rgb[2]), int(round(min(0.95, alpha * (0.85 + 0.15 * accent_mix)) * 255)))
            w = lw_med if (zm > 0.72 or (accent_mix > 0.6 and zm > 0.52)) else lw_thin
            draw.line([p0, p1], fill=col, width=w)

        tether_amt = self.jazz * self.flare_tethers
        if tether_amt > 0.18:
            for (i1, j1), (i2, j2) in self.tether_pairs:
                d_avg = 0.5 * (float(z_norm[i1, j1]) + float(z_norm[i2, j2]))
                c_avg = 0.5 * (float(crest[i1, j1]) + float(crest[i2, j2]))
                vis = float(np.clip((d_avg - 0.35) / 0.5, 0.0, 1.0)) * tether_amt
                if vis > 0.05:
                    p1 = (float(sx[i1, j1]), float(sy[i1, j1]))
                    p2 = (float(sx[i2, j2]), float(sy[i2, j2]))
                    t_col = theme.accent if c_avg > 0.58 else theme.fg_muted
                    draw.line([p1, p2], fill=theme.rgba(t_col, 0.42 * vis), width=lw_thin)

        self._draw_jazz_filament(draw, cx, cy, f_scale, audio, theme, rx, ry, rz, cam_dist)

        # 4. Stable landmark nodes & floating coordinate callouts
        for ii, jj in self.landmarks:
            px, py = float(sx[ii, jj]), float(sy[ii, jj])
            d_val = float(z_norm[ii, jj])
            c_val = float(crest[ii, jj])
            vis = float(np.clip((d_val - 0.35) / 0.45, 0.0, 1.0))
            if vis <= 0.02:
                continue
            r_dot = (2.2 + 2.0 * c_val) * self.scale
            halo = r_dot * 2.5
            draw.ellipse(
                [px - halo, py - halo, px + halo, py + halo],
                outline=theme.rgba(theme.accent, 0.55 * vis),
                width=lw_thin,
            )
            draw.ellipse(
                [px - r_dot, py - r_dot, px + r_dot, py + r_dot],
                fill=theme.rgba(theme.accent, 0.90 * vis),
            )
            coord_txt = f"{ii:02d}.{jj:02d}"
            draw.text(
                (px + halo + 4 * self.scale, py - 6 * self.scale),
                coord_txt,
                fill=theme.rgba(theme.fg_muted, 0.80 * vis),
                font=self.font_micro,
            )

        order = np.argsort(weights)[::-1]
        primary = TOPOLOGY_NAMES[int(order[0])]
        secondary = TOPOLOGY_NAMES[int(order[1])]
        label = f"{primary} → {secondary}" if weights[int(order[1])] > 0.22 else primary
        return ModeState(label=label, travel=float(tr))
