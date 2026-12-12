# USB phone inference workers

The Steam Deck owns the GGUF file, model coordination, and the local llama.cpp HTTP API. The Pixel 8a and Galaxy S21+ run CPU RPC workers. Each phone holds its assigned weights and KV cache in its own RAM and computes the corresponding part of the model graph. The Deck and both phones participate in the same completion. CICS can continue to use its existing llama.cpp HTTP client, prompt accounting, grammar, and validation.

The implementation reuses the archived llama.cpp revision `ec2b787ebe975cab1fa592c2505a6d3a9e4ff2e7`. [Coordinator](../tools/distributed_inference/cluster.py) · [RPC changes](../tools/distributed_inference/llama-rpc.patch) · [Build](../tools/distributed_inference/build-rpc.sh)

## Memory and device constraints

| Mechanism | Result on these devices |
|---|---|
| Linux swap or a network block device | The Deck is an unprivileged user. Its kernel ships an NBD module, with no attached `/dev/nbd0`. System-wide swap activation requires `CAP_SYS_ADMIN`. The existing Deck swap is local zram plus a local swapfile. |
| User-space remote paging | The Deck can open `userfaultfd` with `UFFD_USER_MODE_ONLY`. This could service page faults for ranges explicitly registered by an application, with fault handling and recovery implemented by that application. The device node itself is root-only. Stock llama.cpp does not route its allocations through such a pager, and decoding repeatedly touches the same model weights. |
| Android memory | Both phones are ARM64 and run enforcing Android. Both Termux SSH sessions ran with no effective capabilities in the untrusted-app SELinux domain. Android can reclaim or terminate workers under pressure. The phones' swap totals and earlier termination points are excluded from capacity planning. |
| Model-layer offload | The RPC workers keep the model data hot on the devices that compute with it. Layer boundaries pass activations over USB. The phones contribute both memory and compute without requiring kernel changes. |

[Linux swap privileges](https://man7.org/linux/man-pages/man2/swapoff.2.html) · [Linux userfaultfd](https://docs.kernel.org/admin-guide/mm/userfaultfd.html) · [Android low-memory killer](https://source.android.com/docs/core/perf/lmkd)

## Buffer lifecycle and transport

- The coordinator starts each worker through the existing USB-forwarded SSH endpoints at `127.0.0.1:18022` and `127.0.0.1:18023`. SSH local forwards carry the separate GGML RPC protocol. The worker sockets and Deck HTTP service bind to loopback. An explicit ADB-shell launch is available on a trusted attached phone when its Termux daemon is stopped. That route forwards RPC separately over USB.
- The RPC backend transfers tensor data in chunks of at most 2 MiB. The Deck reads back and byte-compares every chunk of each tensor write of at least 64 KiB. The worker limits variable-size RPC frames to 32 MiB. The coordinator disables the upstream disk cache by leaving it off.
- The worker tracks live GGML buffers, caps their total, and preserves a reserve based on Linux `MemAvailable`. It rechecks that reserve during uploads and graph execution. A clean release frees the individual buffers. The worker frees the remaining buffers when the RPC client disconnects.
- The coordinator requires the requested workers to report capacity and verifies that the model placed weights on each one. If a worker drops, a fresh attempt recreates the workers, connections, and model state. A served endpoint returns on its original port. An interrupted HTTP request loses its in-flight KV state and must be submitted again.

## Running the cluster

The Deck needs Python 3, the pinned llama.cpp runtime, and a built RPC overlay. The worker build uses Termux clang, CMake, and Ninja and produces an Android ARM64 RPC executable. The same ARMv8.2-A plus dot-product binary runs on both phones. Install it under the Termux user's `~/.local/share/cics-inference/rpc-server`. It uses Termux's `libc++_shared.so`. When using the explicit ADB route, place the executable and that library in `/data/local/tmp/cics-inference` through the authorized USB connection.

The tested Deck overlay and ARM64 worker bundle are preserved under `/run/media/deck/WD5T/data_archive/project_data/cics-usb-inference-2026-12-11/`. For a source rebuild, build the Deck overlay and stage the pinned worker source from the repository root. Extract the staged tarball in Termux and run `bash build-rpc.sh worker source "$HOME/.local/share/cics-inference"` to build and install the worker. The staged tarball contains the patched source and build command. The GGUF stays on the Deck.

```bash
archive=/run/media/deck/WD5T/data_archive
runtime="$archive/runtimes/llama.cpp/ec2b787ebe975cab1fa592c2505a6d3a9e4ff2e7"
tools/distributed_inference/build-rpc.sh deck "$runtime" /tmp/cics-rpc-deck
tools/distributed_inference/build-rpc.sh stage "$runtime" /tmp/cics-rpc-source
```

The coordinator defaults to both phones over USB-forwarded SSH, six offloaded layers, a 768 MiB buffer budget per phone, and a 768 MiB available-memory reserve. The larger Qwen model uses a 1,024 MiB budget and a 2:1 layer split because the output layer is larger than a repeating layer. Run without `--prompt` and with a fixed HTTP port for the existing CICS client.

```bash
python3 tools/distributed_inference/cluster.py \
  --runtime "$runtime" --deck-overlay "$archive/project_data/cics-usb-inference-2026-12-11/deck" \
  --model "$archive/models/gguf/Qwen3-14B-Q4_K_M.gguf" \
  --worker-mib 1024 --split 2,1 --no-mmap --port 18090 \
  --log-dir "$(mktemp -d /tmp/cics-rpc-logs.XXXXXX)/run"
```

## Live results on December 11, 2026

The 14B comparison used the same Qwen3 Q4_K_M GGUF, a 512-token context, `--no-mmap`, and an 8,704 MiB Deck address-space limit in both runs. The Deck-only load failed to allocate its CPU weight buffer. The distributed load placed five repeating layers and the output layer across the phones, then generated eight tokens beginning with `Paris`.

| Device | Model weights | KV cache | Compute buffer |
|---|---:|---:|---:|
| Steam Deck | 6,968.32 MiB | 70.00 MiB | 17.94 MiB |
| Pixel 8a | 801.72 MiB | 8.00 MiB | 15.31 MiB |
| Galaxy S21+ | 809.02 MiB | 2.00 MiB | 38.34 MiB |

The phones supplied 1,610.74 MiB of model weight storage and 63.65 MiB for KV and compute. Load took 177.93 seconds with tensor read-back enabled. The completion generated 1.93 tokens/s. An earlier distributed run at an 8,192 MiB Deck limit exhausted Deck-side loader memory.

SmolLM2 1.7B generated the same eight tokens both locally and with both phones. Its measured generation rate was 19.61 tokens/s locally and 7.09 tokens/s with both phones. The live buffer checks exercised cap rejection, tracking, explicit release and disconnect reclamation on both phones with only 1 MiB test allocations. A configured reserve above available RAM returned zero capacity. The existing CICS client rendered, tokenized, and generated a chat completion before and after a deliberate Pixel worker termination. The restarted endpoint used the same port. The CICS regression suite passed 1,001 tests.

The initial comparison used Termux SSH through port 18023 for the S21+. The Pixel's Termux daemon was stopped while the phone was locked, so that run used its authorized ADB shell and a dedicated USB data forward. After the phone was unlocked, its existing SSH daemon was resumed and the tested ARM64 worker was installed in Termux through port 18022. Both installed worker digests matched the sealed build.

The repeat run used USB-forwarded SSH for both phones. Under the same 8,704 MiB Deck address-space limit, it placed the same model, KV, and compute buffers on both phones and generated the same eight tokens. It loaded in 164.92 seconds and generated at 2.07 tokens/s. The follow-up logs and checksums are in the checkpoint's `validation-ssh/` directory.

## Verifying four-device token generation

The [token correlation verifier](../tools/distributed_inference/verify_token_correlation.py) reads a captured attempt without contacting the devices. It uses `request.json`, `deck.log`, `result.json`, and the Pixel, XPS, and S21+ native trace logs. For the assessment runner it also reads the endpoint map in `launch.json`, the visible `assessment.txt`, and the stream terminator in `response.sse` when those files exist. Live trace snapshots support inspection while a run is still in progress.

The verifier matches the request ID, coordinator decode batch, sample ordinal, and sampled token ID. It checks the Deck's matrix operations and CPU time, then matches each worker's RPC acknowledgment to a native graph event from the expected PID. It requires positive matrix-operation, CPU-time, and RPC traffic deltas beyond the startup baseline. It checks that sample ordinals cover the entire sequence from 1 through the actual response's reported token count. When more than one response count is recorded, all counts must agree. Request UTC and native graph sequences are available. The native events lack wall-clock timestamps.

```bash
archive=/run/media/deck/WD5T/data_archive/project_data/cics-audited-cluster-2026-12-11
python3 tools/distributed_inference/verify_token_correlation.py "$archive/qwen32-four/attempt-1"
```

The archived Qwen3 32B run verifies three sampled tokens with IDs `12095`, `13`, and `1096`, and contains the text ` Paris. This`. The first sample follows prompt prefill. The next two follow single-token decode steps. The verifier provides separate counts for these steps.

| JSON `verification` | Meaning | Exit code |
|---|---|---|
| `VERIFIED_COMPLETE` | A complete response with corroborated four-device evidence for every sampled token | 0 |
| `PARTIALLY_VERIFIED` | Some sampled tokens have corroborated evidence. The response or its computational evidence is incomplete | 1 |
| `UNVERIFIED` | The available evidence does not establish four-device contribution to the response | 1 |

Use the JSON classification to distinguish the two nonzero verification outcomes. The independent `response_complete` field and preserved `visible_text_observed` let a valid answer remain usable when worker evidence is missing. An unreadable or malformed input exits with code 2. The verifier leaves source logs and inference results untouched.

## Limits

The per-phone cap covers GGML buffers. Process overhead, Android-managed memory, and short-lived serialization allocations are separate. Available memory and thermal behavior can change with other apps. The 8,704 MiB comparison measures capacity under a controlled process limit. The 14B test used a short context and a single completion, so sustained throughput and longer contexts still need measurement. Use the [experimental RPC protocol](https://github.com/ggml-org/llama.cpp/blob/master/tools/rpc/README.md) over the trusted local USB setup with loopback listeners. Worker recovery reloads the model and loses the interrupted request. XPS continues as a separate worker from the two-device semantic pilot.
