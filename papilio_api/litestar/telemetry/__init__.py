try:
    from litestar.plugins.opentelemetry import OpenTelemetryConfig, OpenTelemetryPlugin
except ModuleNotFoundError as error:
    if not error.name or not error.name.startswith("opentelemetry"):
        raise
    raise ModuleNotFoundError(
        "Install papilio-api[litestar-telemetry] to use OpenTelemetry with Litestar.",
        name=error.name,
    ) from error

__all__ = ["OpenTelemetryConfig", "OpenTelemetryPlugin"]
