#!/usr/bin/env python3
"""Read acquired GGUF metadata and estimate the pinned runtime's layer placement."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys


def inspect(model, reader, layers, pixel_layers, s21_layers=None, order=None):
    architecture = reader.fields["general.architecture"].contents()
    blocks = reader.fields[f"{architecture}.block_count"].contents()
    if not 1 <= pixel_layers < layers <= blocks + 1:
        raise ValueError("placement must assign at least one valid layer to each phone")
    bytes_by_block = defaultdict(int)
    tensors_by_type = Counter()
    for tensor in reader.tensors:
        match = re.match(r"blk\.(\d+)\.", tensor.name)
        block = int(match[1]) if match else blocks if tensor.name.startswith("output") else "input"
        bytes_by_block[block] += int(tensor.n_bytes)
        tensors_by_type[tensor.tensor_type.name] += 1
    tail = list(range(blocks + 1 - layers, blocks + 1))
    counts = {"pixel": pixel_layers, "s21": layers - pixel_layers}
    if s21_layers is not None:
        if not 1 <= s21_layers < layers - pixel_layers:
            raise ValueError("placement must also assign at least one layer to the XPS")
        counts["s21"] = s21_layers
        counts["xps"] = layers - pixel_layers - s21_layers
    order = order or list(counts)
    if len(order) != len(counts) or set(order) != set(counts):
        raise ValueError("order must list every worker once")
    groups = {}
    offset = 0
    for name in order:
        end = offset + counts[name]
        groups[name] = tail[offset:end]
        offset = end
    placements = {
        name: {"blocks": selected, "weights_bytes": sum(bytes_by_block[block] for block in selected)}
        for name, selected in groups.items()
    }
    total = sum(bytes_by_block.values())
    return {
        "model": model.name, "architecture": architecture, "repeating_blocks": blocks,
        "file_bytes": model.stat().st_size, "tensor_types": tensors_by_type,
        "deck_tensor_bytes": total - sum(item["weights_bytes"] for item in placements.values()),
        "placement_estimate": placements, "output_block_index": blocks,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", required=True, type=Path)
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--layers", required=True, type=int)
    parser.add_argument("--pixel-layers", required=True, type=int)
    parser.add_argument("--s21-layers", type=int, help="Assign remaining layers to XPS after this many S21+ layers.")
    parser.add_argument("--worker-order", type=lambda value: value.split(","))
    args = parser.parse_args()
    sys.path.insert(0, str(args.runtime / "source/gguf-py"))
    from gguf import GGUFReader

    result = inspect(
        args.model, GGUFReader(args.model), args.layers, args.pixel_layers, args.s21_layers, args.worker_order,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
