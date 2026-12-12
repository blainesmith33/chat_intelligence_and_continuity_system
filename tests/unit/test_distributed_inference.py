from argparse import Namespace
from pathlib import Path
import socket
import struct

import pytest

from tools.distributed_inference import cluster


def test_rpc_frames_and_rejects_wrong_response_size():
    client, peer = socket.socketpair()
    with client, peer:
        peer.sendall(struct.pack("<QBBB", 3, 3, 0, 0))
        assert cluster.rpc_call(client, 14, b"", 3) == bytes((3, 0, 0))
        assert cluster.read_exact(peer, 9) == struct.pack("<BQ", 14, 0)
        peer.sendall(struct.pack("<Q", 1 << 40))
        with pytest.raises(cluster.ClusterError, match="expected 3"):
            cluster.rpc_call(client, 14, b"", 3)


def test_rpc_eof_after_partial_frame():
    client, peer = socket.socketpair()
    with client, peer:
        peer.sendall(b"\x01")
        peer.shutdown(socket.SHUT_WR)
        with pytest.raises(cluster.ClusterError, match="closed"):
            cluster.read_exact(client, 8)


def test_observed_phone_buffers_are_matched_by_endpoint(tmp_path):
    log = tmp_path / "deck.log"
    log.write_text(
        "load_tensors: RPC0[127.0.0.1:42424] model buffer size =   118.36 MiB\n"
        "load_tensors: RPC0[127.0.0.1:43434] model buffer size =   150.79 MiB\n"
        "llama_kv_cache: RPC0[127.0.0.1:42424] KV buffer size =  12.00 MiB\n"
        "sched_reserve: CPU compute buffer size =  8.19 MiB\n"
    )
    assert cluster.observe_buffers(log, {"pixel": (42424, None), "s21": (43434, None)}) == {
        "pixel": {"model": 118.36, "KV": 12.0}, "s21": {"model": 150.79},
    }


def test_model_placement_and_identical_process_limits():
    args = Namespace(
        runtime=Path("/runtime"), model=Path("/model.gguf"), context=512, threads=4,
        layers=6, split=None, no_mmap=True, deck_limit_mib=8192,
    )
    control = cluster.server_command(args, 8080, {})
    distributed = cluster.server_command(args, 8080, {"pixel": (50001, None), "s21": (50002, None)})
    assert control[:5] == distributed[:5] == [
        "prlimit", "--core=0:0", "--as=8589934592:8589934592", "--", "/runtime/install/bin/llama-server",
    ]
    assert control[-3:] == ["--n-gpu-layers", "0", "--no-mmap"]
    assert distributed[-9:] == [
        "--rpc", "127.0.0.1:50001,127.0.0.1:50002", "--split-mode", "layer",
        "--tensor-split", "1,1", "--n-gpu-layers", "6", "--no-mmap",
    ]
    args.split = "2,1"
    assert cluster.server_command(args, 8080, {"pixel": (50001, None), "s21": (50002, None)})[-4] == "2,1"


def test_compute_requires_matching_native_matrix_operations(tmp_path, monkeypatch):
    request_id = "a" * 32
    endpoint = "127.0.0.1:50001"
    values = dict.fromkeys(cluster.COUNTERS, 300)
    values.update(pid=21, graphs=1, matmuls=5)

    def line(event, port, counts):
        fields = " ".join(f"{name}={value}" for name, value in counts.items())
        return f"CICS_TRACE event={event} id={request_id} endpoint={port} {fields}"

    second = dict(values, graphs=2, matmuls=10)
    deck = tmp_path / "deck.log"
    deck.write_text("\n".join(line("graph_ack", endpoint, counts) for counts in (values, second)))
    native = "\n".join(line("computed", "-", counts) for counts in (values, second))
    monkeypatch.setattr(cluster, "worker_control", lambda *_: native)
    workers = {"pixel": (50001, None)}
    result = cluster.verify_graphs(deck, workers, request_id)["pixel"]
    assert result["graphs"] == 2
    assert result["generation"]["matmuls"] == 10

    third = dict(values, graphs=3, matmuls=15, cpu_us=400)
    advanced = dict(second, cpu_us=350)
    deck.write_text("\n".join(line("graph_ack", endpoint, counts) for counts in (values, advanced, third)))
    native = "\n".join(line("computed", "-", counts) for counts in (values, advanced, third))
    result = cluster.verify_graphs(deck, workers, request_id, baseline={"pixel": values})["pixel"]
    assert result["generation"]["graphs"] == 2
    assert result["generation"]["matmuls"] == 10

    native = native.replace("matmuls=15", "matmuls=14")
    with pytest.raises(cluster.ClusterError, match="did not match native compute"):
        cluster.verify_graphs(deck, workers, request_id, baseline={"pixel": values})


def test_stream_injection_records_that_the_first_token_did_not_complete(tmp_path, monkeypatch):
    dropped = []
    monkeypatch.setattr(cluster, "stop", dropped.append)
    with pytest.raises(cluster.ClusterError, match="incomplete request"):
        cluster.disconnect_generation(iter([b'data: {"content":"Paris","stop":false}\n']), ("pixel", 123), tmp_path)
    assert dropped == [123]
    assert '"completed": false' in (tmp_path / "disconnect.json").read_text()
