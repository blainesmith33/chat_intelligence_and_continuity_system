"""Private, content-addressed semantic evaluation records.

Records preserve experimental evidence and interpretation.
They do not establish semantic correctness or grant authority.
"""

from __future__ import annotations

import json
import os
import re
import stat
import tempfile
from dataclasses import asdict, dataclass, is_dataclass
from pathlib import Path

from cics.semantic_candidates import canonical_digest
from cics.semantic_codec import recover_recorded_batch
from cics.semantic_shadow import (
    RecordedSemanticAdapter,
    ShadowResult,
    serialize_shadow_record,
)

from cics.semantic_record_integrity import verify_nested_identities


RECORD_VERSION = "cics.semantic-record.v1"
MAX_RECORD_BYTES = 8388608

_DIGEST = re.compile(r"^[0-9a-f]{64}$")


class RecordIntegrityError(ValueError):
    """A stored evaluation record failed integrity validation."""


@dataclass(frozen=True)
class StoredRecord:
    digest: str
    path: Path
    size: int


def _unique_object(pairs):
    result = {}

    for key, value in pairs:
        if key in result:
            raise RecordIntegrityError(
                "Duplicate record property"
            )
        result[key] = value

    return result


def _reject_constant(value):
    raise RecordIntegrityError(
        "Non-finite record constant"
    )


def _canonical_bytes(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _baseline_value(baseline):
    return (
        asdict(baseline)
        if is_dataclass(baseline)
        else baseline
    )


def build_record(result: ShadowResult):
    """Preserve the baseline as well as experimental output."""

    return {
        "schema_version": RECORD_VERSION,
        "baseline": _baseline_value(result.baseline),
        "shadow": json.loads(
            serialize_shadow_record(result)
        ),
    }


def verify_record(record, expected_digest=None):
    """Verify record identity and component digest consistency."""

    try:
        if type(record) is not dict or set(record) != {
            "schema_version", "baseline", "shadow",
        }:
            raise RecordIntegrityError(
                "Invalid record properties"
            )

        if record["schema_version"] != RECORD_VERSION:
            raise RecordIntegrityError(
                "Unsupported record version"
            )

        digest = canonical_digest(record)

        if (
            expected_digest is not None
            and digest != expected_digest
        ):
            raise RecordIntegrityError(
                "Record identity mismatch"
            )

        shadow = record["shadow"]

        if set(shadow) != {
            "schema_version",
            "receipt",
            "receipt_digest",
            "context",
            "request",
            "batch",
            "validation",
        }:
            raise RecordIntegrityError(
                "Invalid shadow properties"
            )

        if (
            shadow["schema_version"]
            != "cics.semantic-shadow.v1"
        ):
            raise RecordIntegrityError(
                "Unsupported shadow version"
            )

        receipt = shadow["receipt"]

        if canonical_digest(receipt) != shadow["receipt_digest"]:
            raise RecordIntegrityError(
                "Receipt identity mismatch"
            )

        if (
            canonical_digest(record["baseline"])
            != receipt["baseline_digest"]
        ):
            raise RecordIntegrityError(
                "Baseline identity mismatch"
            )

        for component, field in (
            ("context", "expansion_digest"),
            ("validation", "validation_digest"),
        ):
            value = shadow[component]

            actual = (
                canonical_digest(value)
                if value is not None else None
            )

            if actual != receipt[field]:
                raise RecordIntegrityError(
                    f"{component} identity mismatch"
                )

        context = shadow["context"]

        if context is not None:
            if (
                context["envelope"]["digest"]
                != receipt["evidence_digest"]
            ):
                raise RecordIntegrityError(
                    "Evidence identity mismatch"
                )

        elif receipt["evidence_digest"] is not None:
            raise RecordIntegrityError(
                "Missing evidence context"
            )

        if shadow["batch"] is not None:
            batch = recover_recorded_batch(
                _canonical_bytes(shadow),
                expected_request_digest=receipt[
                    "request_digest"
                ],
                max_bytes=MAX_RECORD_BYTES,
            )

            if batch.backend_id != receipt["backend_id"]:
                raise RecordIntegrityError(
                    "Backend identity mismatch"
                )

        elif (
            receipt["batch_digest"] is not None
            or receipt["backend_id"] is not None
        ):
            raise RecordIntegrityError(
                "Missing candidate batch"
            )

        verify_nested_identities(record)

        return digest

    except RecordIntegrityError:
        raise

    except (
        KeyError,
        TypeError,
        ValueError,
        UnicodeError,
        RecursionError,
    ) as exc:
        raise RecordIntegrityError(
            "Invalid evaluation record"
        ) from exc


class EvaluationRecordStore:
    """Private append-only content-addressed record storage.

    The storage directory must be controlled by the local user.
    """

    _build_record = staticmethod(build_record)
    _verify_record = staticmethod(verify_record)


    def __init__(
        self,
        root,
        *,
        max_bytes=MAX_RECORD_BYTES,
    ):
        if type(max_bytes) is not int or max_bytes < 1:
            raise ValueError("Invalid record byte limit")

        self.root = Path(root)
        self.max_bytes = max_bytes

        self.root.mkdir(
            mode=0o700,
            parents=True,
            exist_ok=True,
        )

        info = self.root.lstat()

        if not stat.S_ISDIR(info.st_mode):
            raise RecordIntegrityError(
                "Record root must be a real directory"
            )

        if info.st_uid != os.getuid():
            raise RecordIntegrityError(
                "Record directory ownership mismatch"
            )

        if stat.S_IMODE(info.st_mode) & 0o077:
            raise RecordIntegrityError(
                "Record directory is not private"
            )

    def _path(self, digest):
        if (
            type(digest) is not str
            or not _DIGEST.fullmatch(digest)
        ):
            raise RecordIntegrityError(
                "Invalid record identifier"
            )

        return self.root / f"{digest}.json"

    def load(self, digest):
        path = self._path(digest)

        fd = os.open(
            path,
            os.O_RDONLY
            | os.O_NOFOLLOW
            | os.O_NONBLOCK,
        )

        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())

            if not stat.S_ISREG(info.st_mode):
                raise RecordIntegrityError(
                    "Record must be a regular file"
                )

            if info.st_uid != os.getuid():
                raise RecordIntegrityError(
                    "Record ownership mismatch"
                )

            if stat.S_IMODE(info.st_mode) & 0o077:
                raise RecordIntegrityError(
                    "Record file is not private"
                )

            raw = stream.read(self.max_bytes + 1)

        if len(raw) > self.max_bytes:
            raise RecordIntegrityError(
                "Stored record exceeds byte limit"
            )

        try:
            record = json.loads(
                raw.decode("utf-8", errors="strict"),
                object_pairs_hook=_unique_object,
                parse_constant=_reject_constant,
            )

        except (
            ValueError,
            UnicodeError,
            RecursionError,
        ) as exc:
            raise RecordIntegrityError(
                "Invalid stored JSON"
            ) from exc

        self._verify_record(
            record,
            expected_digest=digest,
        )

        if raw != _canonical_bytes(record):
            raise RecordIntegrityError(
                "Noncanonical stored record"
            )

        return record

    def save(self, result):
        record = self._build_record(result)
        digest = self._verify_record(record)
        raw = _canonical_bytes(record)

        if len(raw) > self.max_bytes:
            raise RecordIntegrityError(
                "Record exceeds byte limit"
            )

        destination = self._path(digest)

        fd, temporary = tempfile.mkstemp(
            prefix=".pending-",
            dir=self.root,
        )

        try:
            with os.fdopen(fd, "wb") as stream:
                os.fchmod(stream.fileno(), 0o600)
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())

            try:
                # Publish without replacing an existing record.
                os.link(
                    temporary,
                    destination,
                    follow_symlinks=False,
                )

            except FileExistsError:
                self.load(digest)

            directory_fd = os.open(
                self.root,
                os.O_RDONLY | os.O_DIRECTORY,
            )

            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)

        finally:
            os.unlink(temporary)

        return StoredRecord(
            digest=digest,
            path=destination,
            size=len(raw),
        )

    def recorded_adapter(
        self,
        digest,
        *,
        expected_request_digest,
    ):
        record = self.load(digest)

        batch = recover_recorded_batch(
            _canonical_bytes(record["shadow"]),
            expected_request_digest=expected_request_digest,
            max_bytes=self.max_bytes,
        )

        return RecordedSemanticAdapter(batch)


def verify_replay(record, result):
    """Compare a replay with the complete recorded result."""

    verify_record(record)

    if canonical_digest(record) != canonical_digest(
        build_record(result)
    ):
        raise RecordIntegrityError(
            "Replay differs from recorded execution"
        )

    return True
