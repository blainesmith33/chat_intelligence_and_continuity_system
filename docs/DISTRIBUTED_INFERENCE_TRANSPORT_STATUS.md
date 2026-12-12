# CICS distributed-inference transport status

## Preserved experiments

The successful Qwen3-32B-Q4_K_M experiment remains under `cics-audited-cluster-2026-12-11/qwen32-four/attempt-1/`. The artifact bundle and its 19 internal SHA-256 entries verified. The new verifier reproduced request `a9163b60c8ca4ca19c12517cc01b9996`, sampled tokens `12095`, `13`, and `1096`, and the response ` Paris. This` at approximately 0.00712 tokens/s. The Deck's matrix operations and the three native worker graph sequences matched each sampled token. Two samples followed single-token decode batches. Native worker wall-clock timestamps were unavailable.

The later dossier-only attempt has its own archive under `cics-32b-dossier-baseline-2026-12-11/`. It loaded the same 32B GGUF using all four devices, submitted an 845-token prompt within a 2,048-token context, and ended during prompt processing. No response text or sampled tokens were recorded. The verifier classified it `UNVERIFIED`. Its SHA-256 manifest, the paused 14B manifest covering 89 files, and both optimization journal hashes verified.

Each inference attempt has its own directory and manifest. A later result never replaces a prior attempt. The dossier experiment used selected repository material and conversation exports. Its `governed-retrieval-follow-up.md` describes a matched comparison using the same model and split, with authorized historical retrieval, source provenance, and citation checks.

## XPS transport findings

The inference tunnel logged `Timeout, server 10.230.63.241 not responding`. The Deck aborted while receiving an RPC `GET_TENSOR` response. Its OpenSSH configuration used `ServerAliveInterval=5` and `ServerAliveCountMax=2`. The evidence identifies a client-side SSH keepalive failure and the associated RPC receive failure. The underlying cause of the lost SSH replies remains unknown. The short diagnostic found correctable PCIe `BadDLLP` events near the failure window, with no evidence tying them to the tunnel timeout. The audited XPS process survived and its trace recorded a connection close and `live=0`. An idle policy closure, an independent RPC deadline, and XPS resource exhaustion remain unsubstantiated.

The 90-second check passed all three native RPC readiness probes. The same XPS tunnel served 19 periodic probes over 90.706 seconds. Maximum XPS RPC probe latency was 1.464 seconds. All three workers reported zero live allocations before and after. Their PIDs remained Pixel `7467`, XPS `1874900`, and S21+ `13098`. The XPS `rpc-server` at PID `1874900` owned `127.0.0.1:50054`.

## 15-minute idle stability result

The observed interval was 900.431 seconds. The final `summary.json` reports `all_workers_clean`, `all_tunnels_continuously_stable`, and `xps_stable_in_idle_rpc_test` as true. All 181 rounds, including the endpoints, were reconciled against `probes.jsonl`. Each worker used the original SSH master throughout. The diagnostic recorded zero failed or missed probes, zero reconnections, and no live allocations in any sample. Its SHA-256 manifest verified.

| Worker | PID | Successful probes | Failed or missed | Delayed | Maximum RPC latency | Maximum live allocation |
|---|---:|---:|---:|---:|---:|---:|
| Pixel 8a | 7467 | 181 | 0 | 0 | 0.084 s | 0 B |
| Dell XPS 13 | 1874900 | 181 | 0 | 16 | 2.102 s | 0 B |
| Galaxy S21+ | 13098 | 181 | 0 | 0 | 0.155 s | 0 B |

The delay threshold was an RPC round trip above one second or a start more than half a second late. XPS `MemAvailable` ranged from 5,474.1 to 5,493.1 MiB, starting at 5,485.5 MiB and ending at 5,477.9 MiB. Its worker RSS stayed at 26,680 KiB. The XPS network journal showed the original accepted SSH session, with no recorded network errors. The kernel recorded 45 correctable PCIe `BadDLLP` events and one AppArmor denial for the firmware notifier. The clean-kernel criterion was therefore unmet, although no probe failed. Sustained inference traffic remains a separate experiment.

## Tests and outstanding work

The 20 verifier tests passed. The complete host suite passed 1,036 tests with zero failures and zero skips. Two existing socket-pair tests failed in the restricted environment and passed in the host run. The verifier tests cover missing acknowledgments, mismatched counters, missing or duplicate sampled ordinals, conflicting or zero token counts, missing SSE completion, and a completed answer with no corroborated tokens. `git diff --check` and the whitespace checks for the untracked verifier, tests, and documentation passed.

No model reload, inference request, worker restart, or device configuration change was made during the transport diagnostics. These repository changes remain uncommitted. A sustained traffic test and another dossier inference attempt remain pending. A commit requires explicit authorization.

## Evidence locations

All paths below are relative to `/run/media/deck/WD5T/data_archive/project_data/`.

| Evidence | Location |
|---|---|
| Successful 32B experiment and hashes | `cics-audited-cluster-2026-12-11/qwen32-four/attempt-1/` and `cics-audited-cluster-2026-12-11/qwen32-baseline-evidence-seal/` |
| Failed dossier attempt, request, result, placement and native traces | `cics-32b-dossier-baseline-2026-12-11/` |
| XPS SSH timeout | `cics-32b-dossier-baseline-2026-12-11/xps.tunnel.log` |
| Paused 14B comparison | `cics-four-device-14b-2026-12-11/PAUSED-SHA256SUMS` |
| 90-second diagnostic and hashes | `cics-32b-dossier-transport-diagnostics-2026-12-11/` |
| 15-minute diagnostic | `cics-rpc-idle-stability-15min-2026-12-11/` |
