#!/bin/bash
# Run from repository root: ./test/run_test.sh
set -e

INPUT_FILE="test/input/Palmos - inotrope.wav"
OUTPUT_FILE="test/output/inotrope_geometric.mp4"

uv run arp \
    --mode geometric \
    --audio "$INPUT_FILE" \
    --start 245 \
    --end 260 \
    --theme charcoal \
    --aspect 9:16 \
    --zoom 2.2 \
    --jazz 0.8 \
    --output "$OUTPUT_FILE"

echo "Done! Output saved to $OUTPUT_FILE"
