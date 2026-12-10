"""Native llama.cpp transport for semantic inference."""

import json
import urllib.request
from urllib.parse import urlsplit


class LlamaCppError(RuntimeError):
    """Native inference transport or protocol failure."""


class LlamaCppClient:
    """Bounded HTTP transport to a local inference worker."""

    def __init__(
        self,
        *,
        base_url,
        model,
        timeout=120,
        max_response_bytes=8388608,
    ):
        url = urlsplit(base_url)

        if (
            url.scheme != "http"
            or url.hostname != "127.0.0.1"
            or url.username is not None
            or url.password is not None
            or url.port is None
            or url.path not in ("", "/")
            or url.query
            or url.fragment
        ):
            raise ValueError("A loopback HTTP endpoint is required")

        if not isinstance(model, str) or not model.strip():
            raise ValueError("Model identity is required")

        if timeout <= 0 or max_response_bytes <= 0:
            raise ValueError("Invalid transport limits")

        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.max_response_bytes = max_response_bytes

        self._opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            _RejectRedirects(),
        )

    def request(self, path, payload=None):
        if path not in {
            "/health",
            "/v1/models",
            "/apply-template",
            "/tokenize",
            "/v1/chat/completions",
        }:
            raise LlamaCppError("Unsupported endpoint")

        data = None

        if payload is not None:
            data = json.dumps(
                payload,
                ensure_ascii=False,
                allow_nan=False,
            ).encode("utf-8")

        req = urllib.request.Request(
            self.base_url + path,
            data=data,
            headers={"Content-Type": "application/json"},
        )

        try:
            with self._opener.open(
                req, timeout=self.timeout
            ) as response:
                raw = response.read(
                    self.max_response_bytes + 1
                )

            if len(raw) > self.max_response_bytes:
                raise LlamaCppError(
                    "Response exceeds byte limit"
                )

            result = json.loads(
                raw.decode("utf-8"),
                object_pairs_hook=_unique_object,
                parse_constant=_reject_constant,
            )

        except LlamaCppError:
            raise
        except (OSError, ValueError) as exc:
            raise LlamaCppError(
                "Native worker request failed"
            ) from exc

        if not isinstance(result, dict):
            raise LlamaCppError("Expected JSON object")

        if "error" in result:
            raise LlamaCppError("Worker returned an error")

        return result

    def verify_model(self):
        result = self.request("/v1/models")
        models = result.get("data")

        if (
            not isinstance(models, list)
            or len(models) != 1
            or not isinstance(models[0], dict)
            or models[0].get("id") != self.model
        ):
            raise LlamaCppError("Unexpected worker model")

    def verify_health(self):
        if self.request("/health").get("status") != "ok":
            raise LlamaCppError("Worker is not ready")

    def render_prompt(self, prompt):
        if not isinstance(prompt, str):
            raise TypeError("Prompt must be text")

        result = self.request("/apply-template", {
            "messages": [
                {"role": "user", "content": prompt}
            ],
        })

        rendered = result.get("prompt")

        if not isinstance(rendered, str) or not rendered:
            raise LlamaCppError("Invalid rendered prompt")

        return rendered

    def tokenize(self, rendered):
        result = self.request("/tokenize", {
            "content": rendered,
            "add_special": True,
            "parse_special": True,
        })

        tokens = result.get("tokens")

        if (
            not isinstance(tokens, list)
            or not tokens
            or any(
                type(token) is not int or token < 0
                for token in tokens
            )
        ):
            raise LlamaCppError("Invalid tokenizer response")

        return tuple(tokens)


class _RejectRedirects(
    urllib.request.HTTPRedirectHandler
):
    def redirect_request(self, *args, **kwargs):
        raise LlamaCppError("HTTP redirects are prohibited")


def _unique_object(pairs):
    result = {}

    for key, value in pairs:
        if key in result:
            raise LlamaCppError("Duplicate JSON key")
        result[key] = value

    return result


def _reject_constant(value):
    raise LlamaCppError("Invalid JSON constant")


class LlamaCppTokenCounter:
    """Count complete model-specific chat prompts."""

    def __init__(self, client):
        self.client = client

    @property
    def identity(self):
        return (
            "llamacpp-chat-tokenizer.v1:"
            + self.client.model
            + ":add-special:parse-special"
        )

    def count(self, prompt):
        self.client.verify_model()
        rendered = self.client.render_prompt(prompt)
        return len(self.client.tokenize(rendered))


JSON_OBJECT_GRAMMAR = 'root ::= object ws\nvalue ::= object | array | string | number | boolean | null\nobject ::= "{" ws (string ws ":" ws value ws ("," ws string ws ":" ws value ws)*)? "}"\narray ::= "[" ws (value ws ("," ws value ws)*)? "]"\nstring ::= "\\"" char* "\\""\nchar ::= [^"\\\\\\x00-\\x1F] | "\\\\" (["\\\\/bfnrt] | "u" [0-9a-fA-F] [0-9a-fA-F] [0-9a-fA-F] [0-9a-fA-F])\nnumber ::= "-"? ("0" | [1-9] [0-9]*) ("." [0-9]+)? ([eE] [-+]? [0-9]+)?\nboolean ::= "true" | "false"\nnull ::= "null"\nws ::= [ \\t\\n\\r]*'

JSON_GRAMMAR_SHA256 = 'a05585919d29af23084c74e8a5541c63e61b58e39517cda930672f2d9dba9e00'


class LlamaCppInferenceBackend:
    """Native inference using a prepared semantic request."""

    def __init__(
        self,
        client,
        *,
        context_tokens=4096,
        seed=42,
        max_output_bytes=262144,
    ):
        if type(context_tokens) is not int or context_tokens <= 0:
            raise ValueError("Invalid context capacity")

        if type(seed) is not int or seed < 0:
            raise ValueError("Invalid seed")

        if (
            type(max_output_bytes) is not int
            or max_output_bytes <= 0
        ):
            raise ValueError("Invalid output byte limit")

        self.client = client
        self.counter = LlamaCppTokenCounter(client)
        self.context_tokens = context_tokens
        self.seed = seed
        self.max_output_bytes = max_output_bytes

    @property
    def identity(self):
        return (
            "llamacpp-semantic.v1:"
            + self.client.model
            + ":ctx="
            + str(self.context_tokens)
            + ":seed="
            + str(self.seed)
            + ":temperature=0:grammar-sha256="
            + JSON_GRAMMAR_SHA256
        )

    def generation_grammar(self, prepared):
        return JSON_OBJECT_GRAMMAR

    def generate(self, prepared):
        if prepared.backend_id != self.identity:
            raise LlamaCppError("Prepared backend mismatch")

        budget = prepared.budget
        measurement = budget.measurement
        limits = measurement.limits

        if measurement.counter_identity != self.counter.identity:
            raise LlamaCppError("Tokenizer identity mismatch")

        if limits.context_tokens > self.context_tokens:
            raise LlamaCppError("Context capacity exceeded")

        self.client.verify_health()
        self.client.verify_model()

        actual = self.counter.count(budget.prompt)

        if actual != measurement.prompt_tokens:
            raise LlamaCppError("Prompt token count changed")

        if actual > limits.input_tokens:
            raise LlamaCppError("Input token budget exceeded")

        result = self.client.request(
            "/v1/chat/completions",
            {
                "model": self.client.model,
                "messages": [{
                    "role": "user",
                    "content": budget.prompt,
                }],
                "temperature": 0,
                "seed": self.seed,
                "max_tokens": limits.output_tokens,
                "stream": False,
                "grammar": self.generation_grammar(prepared),
            },
        )

        if result.get("model") != self.client.model:
            raise LlamaCppError("Response model mismatch")

        choices = result.get("choices")

        if (
            not isinstance(choices, list)
            or len(choices) != 1
            or not isinstance(choices[0], dict)
        ):
            raise LlamaCppError("Invalid inference choices")

        choice = choices[0]

        if choice.get("finish_reason") != "stop":
            raise LlamaCppError(
                "Inference did not complete naturally"
            )

        message = choice.get("message")

        if (
            not isinstance(message, dict)
            or message.get("role") != "assistant"
        ):
            raise LlamaCppError("Invalid response message")

        content = message.get("content")

        if not isinstance(content, str) or not content.strip():
            raise LlamaCppError("Empty or invalid output")

        try:
            encoded = content.encode("utf-8")
        except UnicodeError as exc:
            raise LlamaCppError("Invalid output encoding") from exc

        if len(encoded) > self.max_output_bytes:
            raise LlamaCppError("Output byte budget exceeded")

        usage = result.get("usage")

        if not isinstance(usage, dict):
            raise LlamaCppError("Missing token usage")

        prompt_tokens = usage.get("prompt_tokens")
        completion_tokens = usage.get("completion_tokens")
        total_tokens = usage.get("total_tokens")

        if (
            type(prompt_tokens) is not int
            or prompt_tokens != actual
        ):
            raise LlamaCppError("Actual prompt usage mismatch")

        if (
            type(completion_tokens) is not int
            or not 0 < completion_tokens <= limits.output_tokens
        ):
            raise LlamaCppError("Invalid completion token usage")

        if (
            type(total_tokens) is not int
            or total_tokens != prompt_tokens + completion_tokens
        ):
            raise LlamaCppError("Inconsistent total token usage")

        try:
            parsed = json.loads(
                content,
                object_pairs_hook=_unique_object,
                parse_constant=_reject_constant,
            )
        except (ValueError, UnicodeError) as exc:
            raise LlamaCppError(
                "Invalid generated JSON"
            ) from exc

        if not isinstance(parsed, dict):
            raise LlamaCppError(
                "Generated JSON must be an object"
            )

        self.client.verify_model()

        return content
