"""Shared utility functions and constants for ComfyUI_Pack_Of_ThatAIGod.

This module is intentionally named ``_utils`` (underscore prefix) rather than
``utils`` to avoid shadowing ComfyUI's own ``utils`` package.  See DECISIONS.md D11.

Exports:
    configure_logging: Initialize structlog-based structured logging once at startup.
    get_logger: Return the shared ``ThatAIGod`` logger instance.
    handle_exceptions: Decorator wrapping a function in a try/except with structured logging.
    clamp_dimension: Clamp an integer dimension to [min, max].
    sanitize_multiple: Coerce a divisibility value to the nearest allowed option.
    min_aligned_dimension: Smallest dimension >= the floor that is a multiple of N.
    round_to_multiple: Round an integer to the nearest multiple (banker's rounding).
    round_down_to_multiple: Round an integer down to the nearest multiple.
    compute_aspect_ratio_dimensions: Compute (width, height) from a max-side and ratio.
    safe_import: Import a module by name, returning None on ImportError.
"""

from __future__ import annotations

import functools
import importlib
import logging
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, TypeVar

if TYPE_CHECKING:
    import structlog

F = TypeVar("F", bound=Callable[..., Any])

# Minimum pixel dimension used throughout the pack (e.g. placeholder images, clamping).
DEFAULT_MIN_DIMENSION: int = 64
# Maximum pixel dimension — matches the practical upper limit of ComfyUI workflows.
DEFAULT_MAX_DIMENSION: int = 16384
# ComfyUI requires image dimensions to be multiples of 8 for most model architectures.
DEFAULT_MULTIPLE: int = 8
# Divisibility options for nodes that generate target dimensions (powers of two,
# 1 to 512).  8 is the universal baseline; 64 covers SDXL buckets and many video
# models; larger values are headroom.  Must stay a power-of-two set so that the
# aligned minimum dimension remains a valid multiple.
ROUNDING_OPTIONS: tuple[int, ...] = (1, 2, 4, 8, 16, 32, 64, 128, 256, 512)

# ---------------------------------------------------------------------------
# Structured logging configuration (structlog)
# ---------------------------------------------------------------------------

_LOG_CONFIGURED: bool = False


def configure_logging() -> None:
    """Initialise structlog-based structured logging for the ``ThatAIGod`` logger.

    Call this once at application startup (it is idempotent).  Uses
    ``structlog.stdlib`` processors to integrate with standard library logging
    so that existing ``logging.getLogger("ThatAIGod")`` calls continue to work
    while benefiting from structured context and JSON-friendly formatting.

    In ComfyUI, log output is typically captured by the main ComfyUI console;
    this configuration adds structured timestamps, logger names, and level
    information to every log record without requiring a separate log file.
    """
    global _LOG_CONFIGURED
    if _LOG_CONFIGURED:
        return

    import structlog

    structlog.configure(
        processors=[
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.dev.ConsoleRenderer(sort_keys=False),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Ensure the ThatAIGod logger propagates to the root ComfyUI logger
    root = logging.getLogger()
    that_logger = logging.getLogger("ThatAIGod")
    that_logger.setLevel(logging.DEBUG)
    that_logger.handlers.clear()
    if root.handlers:
        that_logger.propagate = True

    _LOG_CONFIGURED = True


def get_logger() -> Any:
    """Return the shared ThatAIGod logger.

    Returns the structlog ``BoundLogger`` when structlog is available, or a
    plain :class:`logging.Logger` fallback when it is not, so a missing
    optional install can never take node loading down with it.

    All nodes in the pack use a single named logger so that log output can be
    filtered or captured by name in tests.

    Returns:
        A structlog ``BoundLogger``, or a stdlib logger fallback.
    """
    try:
        configure_logging()
        import structlog
    except ImportError:
        return logging.getLogger("ThatAIGod")

    return structlog.get_logger("ThatAIGod")


# ---------------------------------------------------------------------------
# Centralised error handling
# ---------------------------------------------------------------------------


class NodeError(Exception):
    """Base exception for all pack-specific runtime errors.

    All custom exceptions raised by nodes in this pack should inherit from
    this class so that :func:`handle_exceptions` can distinguish expected
    errors from unexpected crashes.
    """


class ConfigurationError(NodeError):
    """Raised when required configuration is missing or invalid (e.g. no API key)."""


class InputValidationError(NodeError):
    """Raised when a user-provided input fails validation."""


class ExternalServiceError(NodeError):
    """Raised when an external service (LLM API, file system) returns an error."""


def _log_func_exception(logger: Any, event: str, func_name: str) -> None:
    """Log *event* with *func_name*, supporting structlog and stdlib loggers.

    structlog BoundLoggers take structured keyword arguments; stdlib loggers
    reject unknown kwargs, so fall back to printf-style formatting there.

    Args:
        logger: A structlog BoundLogger or stdlib Logger.
        event: The log event name/message.
        func_name: The wrapped function's name (structured context).
    """
    try:
        logger.exception(event, func_name=func_name)
    except TypeError:
        logger.exception("%s: func_name=%s", event, func_name)


def handle_exceptions(
    logger: structlog.stdlib.BoundLogger | logging.Logger | None = None,
    fallback_return: Any = None,
    reraise: tuple[type[Exception], ...] | None = None,
) -> Callable[[F], F]:
    """Decorator that wraps a callable in centralised try/except logging.

    Every exception is logged at ERROR level via the structured logger.
    ``NodeError`` subclasses are treated as expected failures and return
    *fallback_return*.  Unexpected exceptions (``Exception``) are also caught
    and return *fallback_return* unless their type appears in *reraise*.

    Args:
        logger: Logger instance to use.  Defaults to ``get_logger()``.
        fallback_return: Value returned when the wrapped function raises
            (default ``None``).
        reraise: Tuple of exception types that should **not** be caught but
            instead re-raised (e.g. ``(KeyboardInterrupt,)``).

    Example::

        @handle_exceptions(fallback_return="fallback", reraise=(KeyboardInterrupt,))
        def risky_operation(x: int) -> str:
            if x < 0:
                raise ConfigurationError("x must be non-negative")
            return str(x)
    """
    _logger = logger or get_logger()
    _reraise = reraise or ()

    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            try:
                return func(*args, **kwargs)
            except _reraise:
                raise
            except NodeError:
                _log_func_exception(_logger, "expected_error", func.__name__)
                return fallback_return
            except Exception:
                _log_func_exception(_logger, "unexpected_error", func.__name__)
                return fallback_return

        return wrapper  # type: ignore[return-value]

    return decorator


def clamp_dimension(value: int, min_val: int = DEFAULT_MIN_DIMENSION, max_val: int = DEFAULT_MAX_DIMENSION) -> int:
    """Clamp a dimension value between *min_val* and *max_val* (inclusive).

    Args:
        value: The integer to clamp.
        min_val: Lower bound (default: :data:`DEFAULT_MIN_DIMENSION`).
        max_val: Upper bound (default: :data:`DEFAULT_MAX_DIMENSION`).

    Returns:
        The clamped value.
    """
    return max(min_val, min(value, max_val))


def sanitize_multiple(value: Any, options: tuple[int, ...] = ROUNDING_OPTIONS) -> int:
    """Coerce *value* to the nearest allowed rounding multiple.

    Widget dropdowns constrain the UI, but linked inputs and hand-edited workflow
    JSON can pass arbitrary values.  This snaps any non-option value to the
    closest allowed option (falling back to :data:`DEFAULT_MULTIPLE` on a
    non-numeric value), so dimension math always gets a valid power of two.

    Args:
        value: The raw divisibility value (int, numeric string, etc.).
        options: Allowed divisibility options.

    Returns:
        One of *options*.
    """
    try:
        number = int(value)
    except (TypeError, ValueError):
        logging.getLogger("ThatAIGod").warning("Invalid divisibility %r; using %d", value, DEFAULT_MULTIPLE)
        return DEFAULT_MULTIPLE
    if number in options:
        return number
    nearest = min(options, key=lambda option: (abs(option - number), option))
    logging.getLogger("ThatAIGod").warning("Divisibility %d is not an allowed option; using nearest %d", number, nearest)
    return nearest


def min_aligned_dimension(multiple: int = DEFAULT_MULTIPLE) -> int:
    """Return the smallest dimension >= :data:`DEFAULT_MIN_DIMENSION` divisible by *multiple*.

    Guards the minimum-size floor so it is itself a valid multiple of *multiple*
    (e.g. ``multiple=48`` yields 96, not 64).
    """
    step = max(1, int(multiple))
    return ((DEFAULT_MIN_DIMENSION + step - 1) // step) * step


def round_to_multiple(value: int, multiple: int = DEFAULT_MULTIPLE) -> int:
    """Round *value* to the nearest *multiple* using banker's rounding (round-half-to-even).

    Args:
        value: The integer to round.
        multiple: The rounding granularity (default: :data:`DEFAULT_MULTIPLE` = 8).

    Returns:
        The rounded value.
    """
    return int(round(value / multiple) * multiple)


def round_down_to_multiple(value: int, multiple: int = DEFAULT_MULTIPLE) -> int:
    """Round *value* down to the nearest *multiple* (floor division).

    Args:
        value: The integer to round down.
        multiple: The rounding granularity (default: :data:`DEFAULT_MULTIPLE` = 8).

    Returns:
        The largest multiple of *multiple* that is ≤ *value*.
    """
    return (value // multiple) * multiple


def compute_aspect_ratio_dimensions(max_side: int, ratio: float, multiple: int = DEFAULT_MULTIPLE) -> tuple[int, int]:
    """Compute width and height from a max-side length and a width-to-height ratio.

    The longer side is set to *max_side*; the shorter side is derived from
    *ratio*.  Both dimensions are rounded to the nearest *multiple* using
    banker's rounding and clamped to at least the aligned minimum dimension
    (:func:`min_aligned_dimension`), so the result is always a valid multiple.

    Args:
        max_side: The target pixel count for the longest side.
        ratio: Width-to-height ratio (e.g. ``16/9`` for landscape, ``2/3`` for portrait).
            A ratio of exactly ``1.0`` produces a square image.
        multiple: Divisibility granularity (default: :data:`DEFAULT_MULTIPLE` = 8).

    Returns:
        A ``(width, height)`` tuple rounded to *multiple* and clamped to a
        minimum that is itself a multiple of *multiple*.
    """
    step = max(1, int(multiple))
    floor_dim = min_aligned_dimension(step)

    if ratio > 1.0:
        w = float(max_side)
        h = max_side / ratio
    elif ratio < 1.0:
        h = float(max_side)
        w = max_side * ratio
    else:
        w = float(max_side)
        h = float(max_side)

    width_int = max(round_to_multiple(int(round(w)), step), floor_dim)
    height_int = max(round_to_multiple(int(round(h)), step), floor_dim)
    return width_int, height_int


def safe_import(module_name: str) -> Any | None:
    """Import *module_name* by name, returning ``None`` on any failure.

    On failure a WARNING is logged via the ``ThatAIGod`` stdlib logger so
    that the caller can continue loading other modules without crashing.
    The stdlib logger (rather than :func:`get_logger`) keeps this failure
    path free of the optional structlog dependency and formats the message
    with normal printf-style interpolation.

    Args:
        module_name: Fully-qualified module name (e.g. ``"LLM_Node"``).

    Returns:
        The imported module object, or ``None`` if the import failed.
    """
    try:
        return importlib.import_module(module_name)
    except Exception as e:
        logging.getLogger("ThatAIGod").warning(
            "ComfyUI_Pack_Of_ThatAIGod: failed to import %s: %s",
            module_name,
            e,
        )
        return None


__all__: list[str] = [
    "configure_logging",
    "get_logger",
    "NodeError",
    "ConfigurationError",
    "InputValidationError",
    "ExternalServiceError",
    "handle_exceptions",
    "clamp_dimension",
    "sanitize_multiple",
    "min_aligned_dimension",
    "round_to_multiple",
    "round_down_to_multiple",
    "compute_aspect_ratio_dimensions",
    "safe_import",
]
