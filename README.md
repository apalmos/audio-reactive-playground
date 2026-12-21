# Audio Reactive Playground

A modular, minimalist audio-reactive video generator with a warm editorial aesthetic. Feed it an audio file and pick a visual `--mode` to render crisp, anti-aliased visuals synced to your track's rhythm, spectrum, transients, and macro energy arc.

## Visual Modes (`src/audio_reactive_playground/modes/`)

List all installed modes anytime with `uv run arp --list-modes`:

- **`geometric`** *(default)*: A continuous, non-repeating 3D mathematical journey. A unified `(U × V)` parametric manifold smoothly morphs between **Wave Horizon**, **Harmonic Torus**, **Geodesic Shell**, **Hyperbolic Fold**, and **Helical Ribbon** inside an infinite parallax coordinate field. Supports `--zoom` (macro close-up into the geometry without changing the background) and `--jazz` (seeded ghost echoes, multi-plane gyroscopic rings, constellation tethers, 3D Lissajous filaments, and translucent facets).
- **`numbers`**: A continuous Swiss-editorial numeric field. Crisp monospace decimals, binary strata, coordinate pairs, and harmonic ratios scroll smoothly across an architectural grid with inverted terracotta highlight blocks on crests. `--zoom` scales up into monumental typography; `--jazz` adds parallax watermark numerals, target-lock datum hairlines, and micro-barcode glyphs.
- **`coding`**: A continuous scrolling minimalist code stream (DSP kernels, SDF shaders, matrix projections, telemetry invariants) with a line-number gutter, hairline indentation guides, warm editorial syntax hierarchy, live audio values injected inline, and inverted terracotta token pills. `--zoom` scales into macro typography; `--jazz` adds parallax code glyphs, inline micro-spectrum bar graphs, and active scope bars.

> Adding a new visual style is as simple as creating a new `VisualMode` subclass inside `src/audio_reactive_playground/modes/` and registering it in `MODE_REGISTRY`.

## Warm Editorial Palettes

- `charcoal` *(default)*: Warm charcoal canvas, bone hairlines, terracotta accents.
- `paper`: Archival off-white paper canvas, charcoal ink, burnt sienna accents.
- `amber`: Deep espresso canvas, warm ivory hairlines, ochre gold accents.

## Installation

```bash
uv sync
```

## Usage

```bash
uv run arp --mode geometric --audio "path/to/track.wav" --output "visuals.mp4"
```

### Options
- `--mode <name>`: Visual style mode (default: `geometric`). Run `--list-modes` to see all available modes.
- `--audio <path>`: Input audio file (`.wav`, `.mp3`, `.flac`, etc.). Generates a minimal pulse track if omitted.
- `--output <path>`: Output MP4 path (default: `output.mp4`).
- `--start <sec>` / `--end <sec>`: Trim window in seconds (defaults to full track).
- `--theme <charcoal|paper|amber>`: Editorial color palette (default: `charcoal`).
- `--aspect <9:16|16:9|1:1>`: Output aspect ratio (default: `9:16`).
- `--fps <int>`: Frame rate (default: `30`).
- `--zoom <float>`: Zoom into the foreground visual while keeping the background unchanged (default: `1.0`).
- `--jazz <0.0-1.0>`: Creative flare intensity from `0.0` (minimal) to `1.0` (expressive) (default: `0.0`).
- `--seed <int>`: Optional seed to reproduce a specific render (randomizes every run by default).
- `--no-hud`: Pure visual only, hiding the architectural frame and telemetry.
- `--quality <high|draft>`: `high` = 2× supersampled anti-aliasing (default); `draft` = 1× fast preview.

### Example
```bash
uv run arp \
  --mode geometric \
  --audio "test/input/Palmos - inotrope.wav" \
  --start 245 \
  --end 260 \
  --theme charcoal \
  --aspect 9:16 \
  --zoom 2.2 \
  --jazz 0.8 \
  --output "test/output/inotrope_geometric.mp4"
```
