from collections.abc import Mapping, Sequence
from typing import TypeGuard

from ...errors import ValidationIssue
from ...responses._internal.problem import ValidationIssueDetails


def _is_mapping(value: object) -> TypeGuard[Mapping[object, object]]:
    return isinstance(value, Mapping)


def validation_issues(entries: Sequence[object]) -> list[ValidationIssueDetails]:
    issues: list[ValidationIssueDetails] = []
    for fields in entries:
        if not _is_mapping(fields):
            continue
        message = fields.get("message")
        if isinstance(message, str):
            location = tuple(
                part for part in (fields.get("source"), fields.get("key")) if isinstance(part, str)
            )
            issue = ValidationIssue(location=location, detail=message)
            details = issue.to_details()
            issues.append(details)
    return issues
