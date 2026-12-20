from dataclasses import dataclass
import librosa
import numpy as np
from scipy.ndimage import gaussian_filter1d


@dataclass(frozen=True)
class AudioFrame:
    time: float
    progress: float       # 0.0 -> 1.0 across the rendered window
    bass: float           # 20–200 Hz envelope
    mid: float            # 200–2000 Hz envelope
    high: float           # 2000–16000 Hz envelope
    onset: float          # Percussive transient envelope
    rms: float            # Instantaneous loudness envelope
    energy_arc: float     # Slow macro loudness (~4s window) for structural builds/valleys
    brightness: float     # Smoothed spectral centroid (0..1)
    travel: float         # Ever-increasing cumulative musical distance (never loops)
    beat_index: int
    beat_phase: float
    spectrum: np.ndarray  # Shape: (n_bins,), values in [0, 1]


def _attack_release_envelope(signal: np.ndarray, attack: float = 0.55, release: float = 0.14) -> np.ndarray:
    """Applies a smooth attack/release envelope follower so visuals breathe rather than jitter."""
    out = np.zeros_like(signal, dtype=np.float32)
    val = 0.0
    for i, x in enumerate(signal):
        coeff = attack if x > val else release
        val += coeff * (float(x) - val)
        out[i] = val
    return out


class AudioAnalyzer:
    """Extracts instantaneous and macro-arc musical features for continuous generative journeys."""

    def __init__(self, audio_path: str, start_time: float = 0.0, end_time: float | None = None, n_bins: int = 32):
        self.audio_path = audio_path
        self.start_time = max(0.0, float(start_time))
        duration = (float(end_time) - self.start_time) if end_time is not None else None
        if duration is not None and duration <= 0:
            raise ValueError("--end must be greater than --start")

        self.y, self.sr = librosa.load(audio_path, sr=None, offset=self.start_time, duration=duration)
        self.duration = float(len(self.y) / self.sr) if len(self.y) > 0 else 0.0

        self.n_fft = 2048
        self.hop_length = 512
        self.n_bins = n_bins

        stft = np.abs(librosa.stft(self.y, n_fft=self.n_fft, hop_length=self.hop_length))
        self.S_db = librosa.amplitude_to_db(stft, ref=np.max)
        self.freqs = librosa.fft_frequencies(sr=self.sr, n_fft=self.n_fft)
        self.num_frames = self.S_db.shape[1]

        self._compute_bands()
        self._compute_macro_arc()
        self._compute_spectrum(stft)
        self._compute_beats()

    def _normalize_band(self, data: np.ndarray) -> np.ndarray:
        if data.size == 0:
            return np.zeros(self.num_frames, dtype=np.float32)
        mean_db = np.mean(data, axis=0)
        lo = np.percentile(mean_db, 10)
        hi = np.percentile(mean_db, 98)
        norm = (mean_db - lo) / (hi - lo + 1e-6)
        return np.clip(norm, 0.0, 1.0).astype(np.float32)

    def _compute_bands(self) -> None:
        bass_mask = (self.freqs >= 20) & (self.freqs < 200)
        mid_mask = (self.freqs >= 200) & (self.freqs < 2000)
        high_mask = (self.freqs >= 2000) & (self.freqs < 16000)

        raw_bass = self._normalize_band(self.S_db[bass_mask, :])
        raw_mid = self._normalize_band(self.S_db[mid_mask, :])
        raw_high = self._normalize_band(self.S_db[high_mask, :])

        self.bass_track = gaussian_filter1d(
            _attack_release_envelope(gaussian_filter1d(raw_bass, sigma=2.5), attack=0.28, release=0.08),
            sigma=2.0,
        ).astype(np.float32)
        self.mid_track = gaussian_filter1d(
            _attack_release_envelope(gaussian_filter1d(raw_mid, sigma=3.0), attack=0.22, release=0.07),
            sigma=2.5,
        ).astype(np.float32)
        self.high_track = gaussian_filter1d(
            _attack_release_envelope(gaussian_filter1d(raw_high, sigma=2.5), attack=0.26, release=0.09),
            sigma=2.0,
        ).astype(np.float32)

        # Percussive transient / onset envelope (smooth swell rather than harsh twitch)
        onset_env = librosa.onset.onset_strength(y=self.y, sr=self.sr, hop_length=self.hop_length)
        ref_onset = np.percentile(onset_env, 98.5) if onset_env.size > 0 else 1.0
        onset_norm = np.clip(onset_env / (ref_onset + 1e-6), 0.0, 1.0)
        self.onset_track = gaussian_filter1d(
            _attack_release_envelope(onset_norm, attack=0.40, release=0.08),
            sigma=1.8,
        ).astype(np.float32)

        # Overall RMS energy
        rms = librosa.feature.rms(y=self.y, frame_length=self.n_fft, hop_length=self.hop_length)[0]
        p05 = np.percentile(rms, 5) if rms.size > 0 else 0.0
        p95 = np.percentile(rms, 95) if rms.size > 0 else 1.0
        rms_norm = np.clip((rms - p05) / (p95 - p05 + 1e-6), 0.0, 1.0)
        self.rms_track = gaussian_filter1d(
            _attack_release_envelope(rms_norm, attack=0.20, release=0.06),
            sigma=2.5,
        ).astype(np.float32)

    def _compute_macro_arc(self) -> None:
        """Computes slow macro-structure signals so visuals evolve over the whole track."""
        frames_per_sec = self.sr / self.hop_length
        # ~3.5 second Gaussian window for macro energy arc
        self.energy_arc_track = gaussian_filter1d(self.rms_track, sigma=max(1.0, frames_per_sec * 1.8)).astype(np.float32)

        # Smoothed spectral centroid (brightness)
        cent = librosa.feature.spectral_centroid(y=self.y, sr=self.sr, n_fft=self.n_fft, hop_length=self.hop_length)[0]
        p05 = np.percentile(cent, 5) if cent.size > 0 else 0.0
        p95 = np.percentile(cent, 95) if cent.size > 0 else 1.0
        cent_norm = np.clip((cent - p05) / (p95 - p05 + 1e-6), 0.0, 1.0)
        self.brightness_track = gaussian_filter1d(cent_norm, sigma=max(1.0, frames_per_sec * 0.6)).astype(np.float32)

        # Cumulative musical distance traveled (ultra-smooth velocity so camera glides like silk)
        dt = self.hop_length / self.sr
        raw_vel = 0.42 + 0.75 * self.energy_arc_track + 0.35 * self.bass_track
        velocity = gaussian_filter1d(raw_vel, sigma=max(1.0, frames_per_sec * 0.45))
        self.travel_track = np.cumsum(velocity * dt).astype(np.float32)

    def _compute_spectrum(self, stft: np.ndarray) -> None:
        """Computes a smooth log-spaced frequency spectrum (n_bins x num_frames) in [0, 1]."""
        mel = librosa.feature.melspectrogram(
            S=stft ** 2,
            sr=self.sr,
            n_mels=self.n_bins,
            fmin=30.0,
            fmax=min(14000.0, self.sr / 2.0),
        )
        mel_db = librosa.power_to_db(mel, ref=np.max)
        lo = np.percentile(mel_db, 15)
        hi = np.percentile(mel_db, 99)
        norm = np.clip((mel_db - lo) / (hi - lo + 1e-6), 0.0, 1.0).astype(np.float32)

        smoothed = np.zeros_like(norm)
        for b in range(self.n_bins):
            env = _attack_release_envelope(norm[b], attack=0.26, release=0.09)
            smoothed[b] = gaussian_filter1d(env, sigma=2.2)
        self.spectrum = smoothed

    def _compute_beats(self) -> None:
        bpm, beat_frames = librosa.beat.beat_track(y=self.y, sr=self.sr, hop_length=self.hop_length)
        if isinstance(bpm, np.ndarray):
            bpm = float(bpm.item()) if bpm.size > 0 else 120.0
        self.bpm = float(bpm) if bpm and bpm > 20 else 120.0
        self.beat_frames = beat_frames
        self.beat_times = librosa.frames_to_time(beat_frames, sr=self.sr, hop_length=self.hop_length)

    def get_frame(self, t: float) -> AudioFrame:
        progress = float(np.clip(t / max(1e-6, self.duration), 0.0, 1.0))
        if self.num_frames == 0 or t < 0:
            return AudioFrame(t, progress, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0, 0.0, np.zeros(self.n_bins, dtype=np.float32))

        # Continuous sub-frame linear interpolation (eliminates frame-quantization jitter)
        exact_idx = (t * self.sr) / self.hop_length
        i0 = int(np.clip(np.floor(exact_idx), 0, self.num_frames - 1))
        i1 = min(i0 + 1, self.num_frames - 1)
        frac = float(np.clip(exact_idx - i0, 0.0, 1.0))

        def lerp(arr: np.ndarray) -> float:
            return float(arr[i0] * (1.0 - frac) + arr[i1] * frac)

        spec = (self.spectrum[:, i0] * (1.0 - frac) + self.spectrum[:, i1] * frac).astype(np.float32)
        beat_idx, beat_phase = self._beat_state(t)
        return AudioFrame(
            time=t,
            progress=progress,
            bass=lerp(self.bass_track),
            mid=lerp(self.mid_track),
            high=lerp(self.high_track),
            onset=lerp(self.onset_track),
            rms=lerp(self.rms_track),
            energy_arc=lerp(self.energy_arc_track),
            brightness=lerp(self.brightness_track),
            travel=lerp(self.travel_track),
            beat_index=beat_idx,
            beat_phase=beat_phase,
            spectrum=spec,
        )

    def _beat_state(self, t: float) -> tuple[int, float]:
        if len(self.beat_times) < 2:
            beats_per_sec = self.bpm / 60.0
            exact = t * beats_per_sec
            return int(exact), float(exact % 1.0)

        idx = int(np.searchsorted(self.beat_times, t, side="right")) - 1
        if idx < 0:
            period = max(1e-3, float(self.beat_times[1] - self.beat_times[0]))
            phase = (t - float(self.beat_times[0])) / period
            return 0, float(phase % 1.0)
        if idx >= len(self.beat_times) - 1:
            period = max(1e-3, float(self.beat_times[-1] - self.beat_times[-2]))
            extra = (t - float(self.beat_times[-1])) / period
            return idx + int(extra), float(extra % 1.0)

        t0 = float(self.beat_times[idx])
        t1 = float(self.beat_times[idx + 1])
        phase = (t - t0) / max(1e-3, t1 - t0)
        return idx, float(np.clip(phase, 0.0, 1.0))
