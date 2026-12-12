#!/usr/bin/env bash
set -euo pipefail

mode=${1:?Expected deck, stage, worker, or linux-worker}
source_dir=${2:?Expected pinned llama.cpp runtime or patched source directory}
output_dir=${3:?Expected build output directory}
mkdir -p "$output_dir"
output_dir=$(realpath "$output_dir")
source_dir=$(realpath "$source_dir")
here=$(cd "$(dirname "$0")" && pwd)
revision=ec2b787ebe975cab1fa592c2505a6d3a9e4ff2e7

if [[ "$mode" == deck || "$mode" == stage || "$mode" == linux-worker ]]; then
    test "$(cat "$source_dir/SOURCE_REVISION")" = "$revision"
fi

build_rpc_library() {
    c++ -O3 -DNDEBUG -std=gnu++17 -fPIC -shared \
        -DGGML_BACKEND_BUILD -DGGML_BACKEND_SHARED -DGGML_SHARED \
        -DGGML_SCHED_MAX_COPIES=4 -D_GNU_SOURCE -D_XOPEN_SOURCE=600 \
        -I"$source_dir/source/ggml/src" -I"$source_dir/source/ggml/include" \
        "$output_dir/ggml-rpc.cpp" -L"$source_dir/install/lib" -lggml-base \
        -Wl,-soname,libggml-rpc.so.0 -o "$output_dir/libggml-rpc.so.0"
}

case "$mode" in
    deck)
        cp "$source_dir/source/ggml/src/ggml-rpc/ggml-rpc.cpp" "$output_dir/ggml-rpc.cpp"
        patch --batch "$output_dir/ggml-rpc.cpp" < "$here/llama-rpc.patch"
        build_rpc_library
        python3 "$here/relink_deck.py" "$source_dir" "$output_dir"
        ;;
    stage)
        mkdir -p "$output_dir/worker-source/source"
        tar -C "$source_dir/source" --exclude=./docs --exclude=./models -cf - . |
            tar -C "$output_dir/worker-source/source" -xf -
        patch --batch "$output_dir/worker-source/source/ggml/src/ggml-rpc/ggml-rpc.cpp" < "$here/llama-rpc.patch"
        cp "$here/build-rpc.sh" "$output_dir/worker-source/"
        tar -C "$output_dir/worker-source" -czf "$output_dir/worker-source.tgz" source build-rpc.sh
        ;;
    worker)
        cmake -S "$source_dir" -B "$output_dir/build" -G Ninja \
            -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF \
            -DGGML_RPC=ON -DGGML_NATIVE=OFF -DGGML_OPENMP=OFF \
            -DGGML_CPU_ARM_ARCH=armv8.2-a+dotprod -DGGML_LLAMAFILE=OFF \
            -DLLAMA_CURL=OFF -DLLAMA_BUILD_TESTS=OFF \
            -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_SERVER=OFF
        cmake --build "$output_dir/build" --target rpc-server --parallel 2
        install -m 700 "$output_dir/build/bin/rpc-server" "$output_dir/rpc-server"
        ;;
    linux-worker)
        (cd "$source_dir/install" && sha256sum --check --quiet ../SHA256SUMS)
        cp "$source_dir/source/ggml/src/ggml-rpc/ggml-rpc.cpp" "$output_dir/ggml-rpc.cpp"
        patch --batch "$output_dir/ggml-rpc.cpp" < "$here/llama-rpc.patch"
        build_rpc_library
        {
            printf '#!/usr/bin/env bash\nset -euo pipefail\nruntime=%q\n' "$source_dir"
            cat <<'WRAPPER'
overlay=$(cd "$(dirname "$0")" && pwd)
export LD_LIBRARY_PATH="$overlay:$runtime/install/lib"
exec "$runtime/install/bin/rpc-server" "$@"
WRAPPER
        } > "$output_dir/rpc-server-audited"
        chmod 700 "$output_dir/rpc-server-audited"
        ;;
    *) printf 'Unknown build mode: %s\n' "$mode" >&2; exit 2 ;;
esac
