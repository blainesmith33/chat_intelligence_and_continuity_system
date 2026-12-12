"""Recompile the edited files and reuse the remaining pinned Deck objects."""

from pathlib import Path
import shlex
import subprocess
import sys


def relink(runtime, output, target, build_path, source_path, patch_path, soname):
    directory = runtime / "build" / build_path
    metadata = directory / "CMakeFiles" / f"{target}.dir"
    original = runtime / "source" / source_path
    patched = output / original.name
    patched.write_bytes(original.read_bytes())
    with patch_path.open("rb") as patch:
        subprocess.run(["patch", "--batch", str(patched)], stdin=patch, check=True)

    flags = []
    for line in (metadata / "flags.make").read_text().splitlines():
        name, _, value = line.partition(" = ")
        if name in {"CXX_DEFINES", "CXX_INCLUDES", "CXX_FLAGS"}:
            flags.extend(shlex.split(value))
    command = shlex.split((metadata / "link.txt").read_text())
    replacement = output / f"{original.name}.o"
    subprocess.run([command[0], *flags, "-c", str(patched), "-o", str(replacement)], check=True)

    previous = [arg for arg in command if arg.endswith(f"/{original.name}.o")]
    if len(previous) != 1:
        raise RuntimeError(f"expected one original object for {original.name}")
    command[command.index(previous[0])] = str(replacement)
    command[command.index("-o") + 1] = str(output / soname)
    command = [arg for arg in command if not arg.startswith("-Wl,--dependency-file=")]
    subprocess.run(command, cwd=directory, check=True)


if __name__ == "__main__":
    runtime, output = (Path(value).resolve() for value in sys.argv[1:])
    patches = Path(__file__).resolve().parent
    relink(runtime, output, "ggml-cpu", "ggml/src", "ggml/src/ggml-cpu/ggml-cpu.cpp",
           patches / "deck-cpu.patch", "libggml-cpu.so.0")
    relink(runtime, output, "llama", "src", "src/llama-model-loader.cpp",
           patches / "deck-loader.patch", "libllama.so.0")
