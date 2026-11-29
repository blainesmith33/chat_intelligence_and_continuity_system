import json
import shutil
from pathlib import Path

import pytest

from cics.schemas import (
    SCHEMA_FILES,
    SchemaValidationError,
    load_validators,
    validate_record,
)


SCHEMA_ROOT = Path(__file__).resolve().parents[2] / "schemas"


def test_load_validators_loads_all_registered_schemas() -> None:
    validators = load_validators()

    assert set(validators) == set(SCHEMA_FILES)
    assert len(validators) == 14


def test_load_validators_supports_custom_schema_root(tmp_path: Path) -> None:
    shutil.copy2(
        SCHEMA_ROOT / SCHEMA_FILES["source"],
        tmp_path / SCHEMA_FILES["source"],
    )

    validators = load_validators(tmp_path, names=("source",))

    assert set(validators) == {"source"}


def test_load_validators_rejects_unknown_schema_names() -> None:
    with pytest.raises(KeyError, match="Unknown CICS schema names"):
        load_validators(names=("not_registered",))


def test_validate_record_enforces_datetime_format() -> None:
    validator = load_validators(names=("artifact_metadata",))[
        "artifact_metadata"
    ]
    record = {
        "schema_id": "cics.artifact_metadata.v1",
        "schema_version": 1,
        "artifact_id": "art_" + "a" * 32,
        "status": "STAGED",
        "content_hash": "a" * 64,
        "created_at_utc": "not-a-date",
        "created_by": "registry-test",
        "current_revision": 1,
    }

    with pytest.raises(SchemaValidationError, match="created_at_utc"):
        validate_record(validator, record, "artifact")
