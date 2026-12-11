from http import HTTPStatus

from ..responses import ErrorDetail, Failure

_STATUSES = {status.value: status for status in HTTPStatus}
# These HTTPStatus members were renamed in Python 3.13.
_CODES = {
    413: "content_too_large",
    414: "uri_too_long",
    416: "range_not_satisfiable",
    422: "unprocessable_content",
}


def status_code_name(status: HTTPStatus) -> str:
    return _CODES.get(status) or status.name.lower()


def native_failure(status: int, detail: object = None) -> Failure:
    label = _STATUSES.get(status)
    error: ErrorDetail = {
        "code": status_code_name(label) if label is not None else "http_error",
        "detail": label.phrase if label is not None else "HTTP error.",
    }
    if status < 500:
        if isinstance(detail, str):
            error["detail"] = detail
        elif detail is not None:
            error["meta"] = {"detail": detail}
    return {"success": False, "error": error}
