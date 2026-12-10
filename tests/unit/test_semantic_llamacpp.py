"""Native llama.cpp semantic backend enforcement tests."""

import copy
import hashlib
from types import SimpleNamespace

import pytest

from cics.semantic_llamacpp import (
    JSON_OBJECT_GRAMMAR,
    JSON_GRAMMAR_SHA256,
    LlamaCppClient,
    LlamaCppError,
    LlamaCppInferenceBackend,
    LlamaCppTokenCounter,
    _unique_object,
    _reject_constant,
)

from cics.semantic_token_budget import (
    TokenLimits,
    measure_prompt,
)


class FakeWorker:
    model = "test-model.gguf"

    def __init__(self):
        self.healthy = True
        self.model_valid = True
        self.tokens = tuple(range(32))
        self.calls = []
        self.response = {
            "model": self.model,
            "choices": [{
                "finish_reason": "stop",
                "message": {
                    "role": "assistant",
                    "content": '{"status":"ok"}',
                },
            }],
            "usage": {
                "prompt_tokens": 32,
                "completion_tokens": 8,
                "total_tokens": 40,
            },
        }

    def verify_health(self):
        if not self.healthy:
            raise LlamaCppError("Worker unavailable")

    def verify_model(self):
        if not self.model_valid:
            raise LlamaCppError("Unexpected model")

    def render_prompt(self, prompt):
        return "template:" + prompt

    def tokenize(self, rendered):
        assert rendered.startswith("template:")
        return self.tokens

    def request(self, path, payload=None):
        self.calls.append((path, payload))
        assert path == "/v1/chat/completions"
        return copy.deepcopy(self.response)


@pytest.fixture
def setup():
    worker = FakeWorker()
    backend = LlamaCppInferenceBackend(worker)

    limits = TokenLimits(
        context_tokens=4096,
        output_tokens=128,
        safety_tokens=128,
    )

    prompt = "Return a JSON object."

    measurement = measure_prompt(
        prompt,
        counter=backend.counter,
        limits=limits,
    )

    prepared = SimpleNamespace(
        backend_id=backend.identity,
        budget=SimpleNamespace(
            prompt=prompt,
            measurement=measurement,
        ),
    )

    return worker, backend, prepared


def test_valid_generation(setup):
    worker, backend, prepared = setup

    assert backend.generate(prepared) == '{"status":"ok"}'
    assert len(worker.calls) == 1

    path, payload = worker.calls[0]

    assert payload["grammar"] == JSON_OBJECT_GRAMMAR
    assert payload["max_tokens"] == 128
    assert payload["temperature"] == 0
    assert payload["seed"] == 42
    assert payload["stream"] is False


def test_grammar_identity():
    digest = hashlib.sha256(
        JSON_OBJECT_GRAMMAR.encode("utf-8")
    ).hexdigest()

    assert digest == JSON_GRAMMAR_SHA256

    backend = LlamaCppInferenceBackend(FakeWorker())

    assert digest in backend.identity


@pytest.mark.parametrize("url", [
    "https://127.0.0.1:8080",
    "http://192.168.1.6:8080",
    "http://localhost:8080",
    "http://127.0.0.1",
    "http://127.0.0.1:8080/path",
    "http://127.0.0.1:8080?query=1",
    "http://127.0.0.1:8080#fragment",
    "http://user@127.0.0.1:8080",
])
def test_reject_nonapproved_endpoint(url):
    with pytest.raises(ValueError):
        LlamaCppClient(
            base_url=url,
            model="test-model.gguf",
        )


def test_accept_loopback_endpoint():
    client = LlamaCppClient(
        base_url="http://127.0.0.1:8080",
        model="test-model.gguf",
    )

    assert client.model == "test-model.gguf"


def test_duplicate_json_key():
    with pytest.raises(LlamaCppError):
        _unique_object([("a", 1), ("a", 2)])


@pytest.mark.parametrize("value", [
    "NaN", "Infinity", "-Infinity",
])
def test_invalid_json_constant(value):
    with pytest.raises(LlamaCppError):
        _reject_constant(value)


def test_token_counter():
    worker = FakeWorker()
    counter = LlamaCppTokenCounter(worker)

    assert counter.count("test") == 32
    assert worker.model in counter.identity


def test_backend_identity_mismatch(setup):
    worker, backend, prepared = setup
    prepared.backend_id = "wrong-backend"

    with pytest.raises(LlamaCppError):
        backend.generate(prepared)

    assert not worker.calls


def test_unhealthy_worker(setup):
    worker, backend, prepared = setup
    worker.healthy = False

    with pytest.raises(LlamaCppError):
        backend.generate(prepared)

    assert not worker.calls


def test_wrong_worker_model(setup):
    worker, backend, prepared = setup
    worker.model_valid = False

    with pytest.raises(LlamaCppError):
        backend.generate(prepared)

    assert not worker.calls


def test_changed_token_count(setup):
    worker, backend, prepared = setup
    worker.tokens = tuple(range(33))

    with pytest.raises(LlamaCppError):
        backend.generate(prepared)

    assert not worker.calls


def test_context_capacity(setup):
    worker, backend, prepared = setup
    backend.context_tokens = 2048
    prepared.backend_id = backend.identity

    with pytest.raises(LlamaCppError):
        backend.generate(prepared)

    assert not worker.calls


@pytest.mark.parametrize("finish", [
    "length", "error", "tool_calls", None,
])
def test_reject_incomplete_generation(setup, finish):
    worker, backend, prepared = setup
    worker.response["choices"][0]["finish_reason"] = finish

    with pytest.raises(LlamaCppError):
        backend.generate(prepared)


@pytest.mark.parametrize("content", [
    "",
    " ",
    None,
    123,
    "not JSON",
    '```json\n{"status":"ok"}\n```',
    '{"status":',
    '{"a":1,"a":2}',
    '{"a":NaN}',
    '{"a":Infinity}',
    '["not","an","object"]',
    '"string"',
    "null",
])
def test_reject_invalid_output(setup, content):
    worker, backend, prepared = setup

    worker.response["choices"][0]["message"]["content"] = content

    with pytest.raises(LlamaCppError):
        backend.generate(prepared)


def test_response_model_mismatch(setup):
    worker, backend, prepared = setup
    worker.response["model"] = "different-model"

    with pytest.raises(LlamaCppError):
        backend.generate(prepared)


@pytest.mark.parametrize("choices", [
    None, [], [None], [{}, {}],
])
def test_invalid_choices(setup, choices):
    worker, backend, prepared = setup
    worker.response["choices"] = choices

    with pytest.raises(LlamaCppError):
        backend.generate(prepared)


def test_wrong_response_role(setup):
    worker, backend, prepared = setup

    worker.response["choices"][0]["message"]["role"] = "user"

    with pytest.raises(LlamaCppError):
        backend.generate(prepared)


@pytest.mark.parametrize("usage", [
    None,
    {},
    {
        "prompt_tokens": 33,
        "completion_tokens": 8,
        "total_tokens": 41,
    },
    {
        "prompt_tokens": 32,
        "completion_tokens": 129,
        "total_tokens": 161,
    },
    {
        "prompt_tokens": 32,
        "completion_tokens": 0,
        "total_tokens": 32,
    },
    {
        "prompt_tokens": 32,
        "completion_tokens": 8,
        "total_tokens": 999,
    },
    {
        "prompt_tokens": 32,
        "completion_tokens": True,
        "total_tokens": 33,
    },
])
def test_invalid_token_usage(setup, usage):
    worker, backend, prepared = setup
    worker.response["usage"] = usage

    with pytest.raises(LlamaCppError):
        backend.generate(prepared)


def test_output_byte_limit(setup):
    worker, backend, prepared = setup
    backend.max_output_bytes = 4

    with pytest.raises(LlamaCppError):
        backend.generate(prepared)


def test_model_changed_during_generation(setup):
    worker, backend, prepared = setup
    original_request = worker.request

    def request(path, payload=None):
        response = original_request(path, payload)
        worker.model_valid = False
        return response

    worker.request = request

    with pytest.raises(LlamaCppError):
        backend.generate(prepared)
