import argparse
import os
import random
import numpy as np
import soundfile as sf
from moviepy import AudioFileClip, VideoClip

from audio_reactive_playground.audio import AudioAnalyzer
from audio_reactive_playground.modes import MODE_REGISTRY, list_modes
from audio_reactive_playground.renderer import ASPECT_RESOLUTIONS, Renderer
from audio_reactive_playground.themes import THEMES, get_theme


def generate_test_audio(filename: str = "test_audio.wav", duration: float = 12.0) -> str:
    """Generates a clean minimal electronic pulse track for quick testing."""
    sr = 44100
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    beat = (t * 2.0) % 1.0
    kick_env = np.exp(-beat * 14.0)
    kick = np.sin(2 * np.pi * (48.0 + 45.0 * np.exp(-beat * 28.0)) * t) * kick_env * 0.75
    pad = np.sin(2 * np.pi * 220.0 * t) * 0.14 + np.sin(2 * np.pi * 330.0 * t) * 0.10
    hi = np.sin(2 * np.pi * 4400.0 * t) * np.exp(-((t * 4.0) % 1.0) * 22.0) * 0.12
    audio = np.clip(kick + pad + hi, -0.95, 0.95)
    sf.write(filename, audio, sr)
    return filename


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Audio Reactive Playground — Modular, minimalist audio-reactive video generator."
    )
    parser.add_argument(
        "--mode",
        type=str,
        default="geometric",
        choices=list(MODE_REGISTRY.keys()),
        help="Visual style mode (default: geometric)",
    )
    parser.add_argument("--list-modes", action="store_true", help="List available visual modes and exit")
    parser.add_argument("--audio", type=str, help="Path to input audio file (.wav, .mp3, .flac, etc.)")
    parser.add_argument("--output", type=str, default="output.mp4", help="Output MP4 path (default: output.mp4)")
    parser.add_argument("--start", type=float, default=0.0, help="Start time in seconds (default: 0)")
    parser.add_argument("--end", type=float, default=None, help="End time in seconds (default: full track)")
    parser.add_argument(
        "--theme",
        type=str,
        default="charcoal",
        choices=list(THEMES.keys()),
        help="Editorial color theme (default: charcoal)",
    )
    parser.add_argument(
        "--aspect",
        type=str,
        default="9:16",
        choices=list(ASPECT_RESOLUTIONS.keys()),
        help="Output aspect ratio (default: 9:16)",
    )
    parser.add_argument("--fps", type=int, default=30, help="Frames per second (default: 30)")
    parser.add_argument("--zoom", type=float, default=1.0, help="Camera zoom multiplier (default: 1.0)")
    parser.add_argument("--jazz", type=float, default=0.0, help="Creative flare intensity 0.0 (minimal) to 1.0 (expressive)")
    parser.add_argument("--seed", type=int, default=None, help="Optional seed to reproduce a specific journey (default: random each run)")
    parser.add_argument("--no-hud", action="store_true", help="Hide editorial frame and numeric telemetry")
    parser.add_argument(
        "--quality",
        type=str,
        default="high",
        choices=["high", "draft"],
        help="high = 2x supersampled anti-aliasing (default); draft = 1x fast preview",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.list_modes:
        print("Available visual modes:")
        for name, desc in list_modes():
            print(f"  - {name:14s} {desc}")
        return

    audio_path = args.audio
    if not audio_path or not os.path.exists(audio_path):
        print("No audio provided or file not found. Generating minimal test audio...")
        audio_path = generate_test_audio()

    print(f"Analyzing audio: {audio_path}")
    analyzer = AudioAnalyzer(audio_path, start_time=args.start, end_time=args.end)
    duration = analyzer.duration
    if duration <= 0:
        raise SystemExit("Audio duration is 0s. Check --start and --end values.")

    theme = get_theme(args.theme)
    supersample = 2 if args.quality == "high" else 1
    track_label = os.path.splitext(os.path.basename(audio_path))[0]
    seed = args.seed if args.seed is not None else random.randint(1000, 999999)

    print(
        f"  > Mode: {args.mode} | Duration: {duration:.2f}s | BPM: {analyzer.bpm:.1f} | "
        f"Theme: {theme.name} | Aspect: {args.aspect} | Zoom: {args.zoom:.2f} | Jazz: {args.jazz:.2f} | Seed: {seed} | Quality: {args.quality}"
    )

    renderer = Renderer(
        analyzer=analyzer,
        theme=theme,
        mode=args.mode,
        aspect=args.aspect,
        show_hud=not args.no_hud,
        supersample=supersample,
        track_label=track_label,
        seed=seed,
        zoom=args.zoom,
        jazz=args.jazz,
    )

    out_dir = os.path.dirname(os.path.abspath(args.output))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    print(f"Rendering {args.output} ({args.fps} fps)...")
    clip = VideoClip(renderer.make_frame, duration=duration)
    original_audio = AudioFileClip(audio_path)
    end_t = args.start + duration
    clip = clip.with_audio(original_audio.subclipped(args.start, end_t))
    clip.write_videofile(args.output, fps=args.fps, audio_codec="aac")
    print(f"Done! Saved to {args.output}")


if __name__ == "__main__":
    main()
