# CICS-INFERENCE-MAX

CICS-INFERENCE-MAX is a reversible device profile for distributed inference. It captures the original process, package, power, and resource state. The controller journals each action and its rollback before running the action. Android applications are force-stopped only when a launcher activity provides a way to restore the original package state. Packages keep their original enabled setting. The profile skips applications with no verified relaunch path.

On Linux the profile stops selected background services and Chrome, and can pause the legacy Phi inference server on the XPS. Before sending a signal to Phi, it pins the recorded process with a Linux pidfd, finds the listener owned by that PID, checks Recv-Q and TCP clients twice, then revalidates the process start time. The audited RPC services keep running throughout profile activation and restoration.

## First physical activation

The original Android journal was preserved byte for byte. The Linux continuation retained its Android entries and rollback commands, and added the remaining groups in the same experiment directory. Four Pixel packages had already returned to their original stopped state before Linux activation resumed. No Android shutdown was repeated.

| Device | MemAvailable before | MemAvailable after | Net change |
|---|---:|---:|---:|
| Steam Deck | 11,586.94 MiB | 11,541.95 MiB | −44.98 MiB |
| Dell XPS 13 | 1,280.54 MiB | 5,493.18 MiB | +4,212.64 MiB |
| Pixel 8a | 3,515.53 MiB | 3,488.89 MiB | −26.64 MiB |
| Galaxy S21+ | 2,418.96 MiB | 2,533.91 MiB | +114.95 MiB |

These are physical-device snapshots at the original activation and after the Linux continuation. MemAvailable includes reclaimable cache and can vary between samples. The Deck gained 696.90 MiB after stopping Chrome and 164.34 MiB after stopping Baloo and the Discover notifier in the immediate group measurements. Its final snapshot showed no sustained net gain. The XPS gained 4,213.34 MiB immediately after stopping the idle Phi process on port 8081 and Chrome. Stopping Tracker and Evolution services added 24.73 MiB in their group measurement. The Pixel showed no sustained gain. The S21+ gained 114.95 MiB in the final snapshot despite a lower immediate group sample. The profile receipts identify which app processes actually stopped and which packages remained or returned.

| Device | CPU policy before and after | Physical temperature before and after |
|---|---|---|
| Deck | AMD powersave governor with balance-performance EPP | 53.6 → 52.9 °C CPU sensor |
| XPS | Intel performance EPP already active | 45 → 51 °C CPU package |
| Pixel 8a | sched_pixel | 24.8 → 24.0 °C battery |
| S21+ | schedutil | 33.5 → 31.1 °C battery |

The two phones were already exempting Termux from Android idle restrictions. Both kept their battery policy settings. XPS was already on its performance profile. The Deck lacked a usable noninteractive governor control, so its CPU policy stayed at the measured setting. The activation left the original three remote RPC worker PIDs in place. All three responded to SSH and a native RPC capacity probe afterward.

## Switching profiles

Run these commands from the CICS repository root. Each fresh activation uses a new empty directory. An interrupted activation resumes only after the previous action group has a recorded result. The continuation journal retains completed groups, while the original journal remains available for audit and rollback.

```bash
python3 tools/distributed_inference/profile.py apply \
  --xps-host 10.230.63.241 --directory "$experiment"
python3 tools/distributed_inference/profile.py resume \
  --xps-host 10.230.63.241 --directory "$experiment"
python3 tools/distributed_inference/profile.py restore \
  --xps-host 10.230.63.241 --directory "$experiment"
```

The configuration is [CICS-INFERENCE-MAX.json](../tools/distributed_inference/CICS-INFERENCE-MAX.json). The controller records shell commands, enabled and stopped states, service and PID evidence, and per-group memory snapshots. Chrome rollback checks the original PID and start time to avoid a duplicate launch. Android rollback verifies the saved package state after relaunch. A process restart restores the launch configuration and cannot recreate unsaved in-memory state. [Four-device inference audit](DISTRIBUTED_INFERENCE_AUDIT.md)
