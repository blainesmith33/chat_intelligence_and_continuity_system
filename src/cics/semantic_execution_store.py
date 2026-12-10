"""Private content-addressed prepared execution storage."""

from cics.semantic_execution_records import (
    ExecutionRecordError,
    build_execution_record,
    verify_execution_record,
)
from cics.semantic_records import (
    EvaluationRecordStore,
    RecordIntegrityError,
)


class ExecutionRecordStore(EvaluationRecordStore):
    """Reuse the established private atomic storage boundary.

    Prepared execution records have a distinct schema and
    must not be interpreted as legacy shadow records.
    """

    @staticmethod
    def _build_record(value):
        original_request, result = value

        return build_execution_record(
            original_request,
            result,
        )

    @staticmethod
    def _verify_record(record, expected_digest=None):
        try:
            return verify_execution_record(
                record,
                expected_digest,
            )
        except ExecutionRecordError as exc:
            raise RecordIntegrityError(
                "Invalid prepared execution record"
            ) from exc

    def save(self, original_request, result):
        return super().save(
            (original_request, result)
        )

    def recorded_adapter(self, *args, **kwargs):
        raise NotImplementedError(
            "Use replay_execution_record for prepared executions"
        )
