"""Resolution Selector node for ComfyUI.

Provides :class:`ResolutionSelector`, which calculates optimal image dimensions
from a pixel budget (constrained to the max side, the min side, or the total
pixel area) and a user-defined set of one or more aspect ratios.

Supports:
* Constraint mode: ``Max Side`` (longest dimension = pixels), ``Min Side``
  (shortest dimension = pixels), or ``Total Pixels`` (width × height ≈ pixels).
* Multi-select aspect ratios — any subset of 12 named presets plus an optional
  custom W:H ratio — with random selection from the active set.
* Two selection modes (mirroring the Wildcard Reader): ``Deterministic (Seed)``
  and ``Random (No Repeat)``.
* Three batch-selection shortcuts (Select All, Portraits, Landscapes) via the
  ``js/resolution_selector.js`` frontend extension.
* Custom W:H ratio via a ``Custom W:H Ratio`` widget.
* Configurable divisibility (nearest multiple of 8/16/32/64/… up to 512).
* Optional scale factor for upscale targets.
* Keyword output for aspect-ratio prompt injection.
* Live output-pin value labels via the ``that_ai_god.stream`` WebSocket extension.
"""

import json
import logging
import math
import random
from fractions import Fraction
from typing import Any

from _utils import (
    DEFAULT_MIN_DIMENSION,
    DEFAULT_MULTIPLE,
    ROUNDING_OPTIONS,
    clamp_dimension,
    compute_aspect_ratio_dimensions,
    min_aligned_dimension,
    round_to_multiple,
    sanitize_multiple,
)

logger: logging.Logger = logging.getLogger("ThatAIGod")

# --- Constants -----------------------------------------------------------

MIN_SCALE_FACTOR: float = 0.1
MAX_SCALE_FACTOR: float = 8.0
DEFAULT_SCALE_FACTOR: float = 1.5
DEFAULT_PIXELS: int = 1024
MIN_PIXELS: int = 1
MAX_PIXELS: int = 16384
DEFAULT_TOTAL_PIXELS: int = 1_000_000
MIN_TOTAL_PIXELS: int = DEFAULT_MIN_DIMENSION * DEFAULT_MIN_DIMENSION
MAX_TOTAL_PIXELS: int = MAX_PIXELS * MAX_PIXELS

# Ratio-selection modes (mirrors the Wildcard Reader node's mode widget).
MODE_DETERMINISTIC: str = "Deterministic (Seed)"
MODE_NO_REPEAT: str = "Random (No Repeat)"
RATIO_MODES: list[str] = [MODE_DETERMINISTIC, MODE_NO_REPEAT]

# Aspect ratio presets (identical to Dynamic_Resolution_Picker).
_PORTRAITS: dict[str, float] = {
    "Portrait 2:3 (Classic)": 2 / 3,
    "Portrait 3:4 (Standard)": 3 / 4,
    "Portrait 4:5 (Social)": 4 / 5,
    "Portrait 9:16 (Mobile)": 9 / 16,
}

_LANDSCAPES: dict[str, float] = {
    "Landscape 3:2 (Classic)": 3 / 2,
    "Landscape 4:3 (Standard)": 4 / 3,
    "Landscape 5:4 (Display)": 5 / 4,
    "Landscape 16:9 (HD)": 16 / 9,
    "Landscape 16:10 (Monitor)": 16 / 10,
    "Landscape 21:9 (Ultrawide)": 21 / 9,
    "Landscape 1.85:1 (Cinema)": 1.85,
}

_SQUARE: dict[str, float] = {"Square 1:1": 1.0}

_ALL_RATIOS: dict[str, float] = {**_PORTRAITS, **_LANDSCAPES, **_SQUARE}

_KEYWORD_MAP: dict[str, str] = {
    "Square 1:1": "square orientation, 1:1 aspect ratio, centered symmetrical composition",
    "Portrait 2:3 (Classic)": "portrait orientation, 2:3 aspect ratio, classic vertical composition",
    "Portrait 3:4 (Standard)": "portrait orientation, 3:4 aspect ratio, standard vertical composition",
    "Portrait 4:5 (Social)": "portrait orientation, 4:5 aspect ratio, tight vertical composition",
    "Portrait 9:16 (Mobile)": "portrait orientation, 9:16 aspect ratio, tall vertical composition",
    "Landscape 3:2 (Classic)": "landscape orientation, 3:2 aspect ratio, classic horizontal composition",
    "Landscape 4:3 (Standard)": "landscape orientation, 4:3 aspect ratio, standard horizontal composition",
    "Landscape 5:4 (Display)": "landscape orientation, 5:4 aspect ratio, balanced horizontal composition",
    "Landscape 16:9 (HD)": "landscape orientation, 16:9 aspect ratio, widescreen composition",
    "Landscape 16:10 (Monitor)": "landscape orientation, 16:10 aspect ratio, wide panoramic composition",
    "Landscape 21:9 (Ultrawide)": "landscape orientation, 21:9 aspect ratio, ultrawide panoramic composition",
    "Landscape 1.85:1 (Cinema)": "landscape orientation, 1.85:1 aspect ratio, theatrical widescreen composition",
}

_ALL_LABELS: list[str] = list(_ALL_RATIOS.keys())
_PORTRAIT_LABELS: list[str] = list(_PORTRAITS.keys())
_LANDSCAPE_LABELS: list[str] = list(_LANDSCAPES.keys())

# Per-mode Pixels memory keys stored in the Aspect Ratio Config JSON.
# The frontend (js/resolution_selector.js) remembers the last Pixels value used
# for each Limit By mode here and recalls it when the mode is switched, so each
# mode keeps its own budget. Must stay in sync with MODE_PIXEL_KEYS in the JS.
_PIXELS_MEMORY_KEYS: dict[str, str] = {
    "Max Side": "pixels_max",
    "Min Side": "pixels_min",
    "Total Pixels": "pixels_total",
}

# Default config — portraits selected by default, custom disabled.
_DEFAULT_CONFIG_JSON: str = json.dumps(
    {
        "ratios": _PORTRAIT_LABELS,
        "custom_ratio": 1.0,
        "custom_enabled": False,
        "pixels_max": DEFAULT_PIXELS,
        "pixels_min": DEFAULT_PIXELS,
        "pixels_total": DEFAULT_TOTAL_PIXELS,
    }
)


def _compute_dimensions_from_min_side(min_side: int, ratio: float, multiple: int = DEFAULT_MULTIPLE) -> tuple[int, int]:
    """Compute width and height from a *min_side* pixel budget and aspect *ratio*.

    Args:
        min_side: Target pixel count for the *shorter* side of the image.
        ratio: Width-to-height ratio (e.g. ``16/9 ≈ 1.778``). Non-positive or
            NaN ratios fall back to square.
        multiple: Divisibility granularity (default: :data:`DEFAULT_MULTIPLE` = 8).

    Returns:
        A ``(width, height)`` tuple, both rounded to *multiple* and clamped to an
        aligned minimum that is itself a multiple.
    """
    if not (ratio > 0):
        ratio = 1.0

    step = max(1, int(multiple))
    floor_dim = min_aligned_dimension(step)

    if ratio >= 1.0:
        h = float(min_side)
        w = min_side * ratio
    else:
        w = float(min_side)
        h = min_side / ratio

    width_int = max(round_to_multiple(int(round(w)), step), floor_dim)
    height_int = max(round_to_multiple(int(round(h)), step), floor_dim)
    return width_int, height_int


def _compute_dimensions_from_total_pixels(
    total_pixels: int, ratio: float, multiple: int = DEFAULT_MULTIPLE
) -> tuple[int, int]:
    """Compute width and height from a total pixel-area budget and aspect *ratio*.

    Solves ``w × h ≈ total_pixels`` with ``w / h = ratio``, i.e.
    ``w = sqrt(total × ratio)`` and ``h = sqrt(total / ratio)``.

    Args:
        total_pixels: Target pixel count for the whole image area.
        ratio: Width-to-height ratio (e.g. ``16/9 ≈ 1.778``). Non-positive or
            NaN ratios fall back to square.
        multiple: Divisibility granularity (default: :data:`DEFAULT_MULTIPLE` = 8).

    Returns:
        A ``(width, height)`` tuple, both rounded to *multiple* and clamped to an
        aligned minimum that is itself a multiple.
    """
    if not (ratio > 0):
        ratio = 1.0

    step = max(1, int(multiple))
    floor_dim = min_aligned_dimension(step)

    w = math.sqrt(total_pixels * ratio)
    h = math.sqrt(total_pixels / ratio)

    width_int = max(round_to_multiple(int(round(w)), step), floor_dim)
    height_int = max(round_to_multiple(int(round(h)), step), floor_dim)
    return width_int, height_int


def _preset_gap() -> float:
    """Return the largest multiplicative gap between adjacent preset ratios.

    Presets are sorted by ratio and the ratio of each adjacent pair is taken; the
    largest is returned.  This is the scale used to step past the described range
    so the cutoff grows with the preset set instead of using a magic number.
    """
    ratios: list[float] = sorted(_ALL_RATIOS.values())
    gap_factors: list[float] = [b / a for a, b in zip(ratios, ratios[1:])]
    return max(gap_factors) if gap_factors else 1.0


def _custom_ratio_bounds() -> tuple[float, float]:
    """Return the ``(tall, wide)`` ratio range the named presets describe.

    The bounds sit one gap (see :func:`_preset_gap`) past the tallest and widest
    presets, so the "beyond the described keywords" cutoff feels clearly past the
    set's extremes in both directions.

    Returns:
        ``(tall, wide)`` where ``tall`` is the smallest ratio still considered
        described and ``wide`` is the largest.
    """
    ratios: list[float] = sorted(_ALL_RATIOS.values())
    margin: float = _preset_gap()
    return ratios[0] / margin, ratios[-1] * margin


def _format_ratio(ratio: float) -> str:
    """Format a width-to-height *ratio* as a compact ``W:H`` string.

    Uses a bounded-denominator fraction so entries such as ``2.0`` render as
    ``2:1`` and ``3.5`` as ``7:2`` while staying readable for awkward values.

    Args:
        ratio: Width-to-height ratio (must be positive).

    Returns:
        The ratio as ``"{numerator}:{denominator}"``.
    """
    frac: Fraction = Fraction(ratio).limit_denominator(100)
    return f"{frac.numerator}:{frac.denominator}"


def _custom_intensity(ratio: float, tall: float, wide: float, margin: float) -> str:
    """Return the composition phrase for a custom ratio beyond the described range.

    Escalates one gap (see :func:`_preset_gap`) per tier.  Portrait ratios (below
    *tall*) get three tiers — ``tall`` / ``very tall`` / ``super tall`` — while
    landscape ratios (above *wide*) get two: ``ultrawide`` / ``super ultrawide``.

    Args:
        ratio: Width-to-height ratio, already known to be outside ``[tall, wide]``.
        tall: Lower bound of the described range.
        wide: Upper bound of the described range.
        margin: Gap factor used to size each tier.

    Returns:
        A composition phrase such as ``"tall"`` or ``"super ultrawide"``.
    """
    if ratio < tall:
        if ratio >= tall / margin:
            return "tall"
        if ratio >= tall / (margin * margin):
            return "very tall"
        return "super tall"
    if ratio <= wide * margin:
        return "ultrawide"
    return "super ultrawide"


def _keywords_for_custom_ratio(ratio: float) -> str:
    """Return keywords for a custom *ratio*, or a generated custom phrase off-map.

    Inside the described range (see :func:`_custom_ratio_bounds`) the ratio reuses
    the nearest named preset's keywords by log-ratio distance.  Beyond the range it
    builds a subject-agnostic string::

        "{orientation} orientation, {W:H} aspect ratio, custom {intensity} composition"

    Args:
        ratio: Width-to-height ratio of the custom entry.

    Returns:
        The matched preset keyword string, or a generated ``custom ...`` phrase.
    """
    if ratio <= 0:
        return "custom composition"

    tall, wide = _custom_ratio_bounds()
    if tall <= ratio <= wide:
        nearest_name: str = min(_ALL_RATIOS, key=lambda n: abs(math.log(_ALL_RATIOS[n] / ratio)))
        return _KEYWORD_MAP[nearest_name]

    orientation: str = "portrait" if ratio < 1.0 else "landscape"
    intensity: str = _custom_intensity(ratio, tall, wide, _preset_gap())
    return f"{orientation} orientation, {_format_ratio(ratio)} aspect ratio, custom {intensity} composition"


def _sanitize_custom_ratio(value: Any) -> float:
    """Return *value* as a positive finite ratio, or 1.0 with a warning.

    Guards the hand-edited Aspect Ratio Config JSON: non-numeric values,
    ``NaN``/``Infinity`` (both accepted by ``json.loads``), and non-positive
    ratios all fall back to square instead of crashing the dimension math.

    Args:
        value: The raw ``custom_ratio`` value from the config JSON.

    Returns:
        A usable width-to-height ratio (positive and finite).
    """
    try:
        ratio: float = float(value)
    except (TypeError, ValueError):
        ratio = 0.0
    if not math.isfinite(ratio) or ratio <= 0:
        logger.warning("Invalid custom_ratio %r in Aspect Ratio Config; falling back to 1.0", value)
        return 1.0
    return ratio


# No-repeat decks keyed by the active ratio set.  Module-level so the deck
# survives across executions; it resets when ComfyUI restarts.
_RATIO_DECKS: dict[tuple[tuple[str, float], ...], list[tuple[str, float]]] = {}


def _deck_choice(
    key: tuple[tuple[str, float], ...],
    items: list[tuple[str, float]],
    rng: random.Random,
) -> tuple[str, float]:
    """Draw the next ratio from a no-repeat deck, refilling when exhausted.

    Mirrors the Wildcard Reader's ``Random (No Repeat)`` mode: the active set is
    shuffled into a deck and drawn without replacement; once empty it is
    reshuffled on the next call.

    Args:
        key: Signature of the active ratio set (its sorted items) used to keep a
            separate deck per selection.
        items: The active ``(label, ratio)`` pairs to draw from.
        rng: Unseeded RNG used to shuffle a fresh deck.

    Returns:
        The next ``(label, ratio)`` pair.
    """
    deck: list[tuple[str, float]] | None = _RATIO_DECKS.get(key)
    if not deck:
        deck = list(items)
        rng.shuffle(deck)

    choice: tuple[str, float] = deck.pop(0)
    if deck:
        _RATIO_DECKS[key] = deck
    else:
        _RATIO_DECKS.pop(key, None)
    return choice


# ---------------------------------------------------------------------------
# Node
# ---------------------------------------------------------------------------


class ResolutionSelector:
    """Calculates image dimensions with flexible constraint and multi-select aspect ratios.

    Choose whether the *Pixels* input constrains the **max** side (longest edge),
    the **min** side (shortest edge), or the **total** pixel area
    (width × height).  The frontend remembers the last *Pixels* value per mode
    and recalls it when switching modes.  Select any number of aspect ratio
    presets (portrait, landscape, square) plus an optional custom W:H ratio.
    One ratio is chosen at random from the active set on each execution.
    """

    DESCRIPTION = (
        "Calculates width and height from a pixel budget constrained to the max side, "
        "the min side, or the total pixel area, with multi-select aspect ratios, "
        "configurable divisibility and optional scaling."
    )

    RETURN_TYPES: tuple[str, ...] = (
        "INT",
        "INT",
        "INT",
        "INT",
        "FLOAT",
        "STRING",
        "INT",
        "INT",
    )
    RETURN_NAMES: tuple[str, ...] = (
        "Width",
        "Height",
        "Scaled Width",
        "Scaled Height",
        "Scale Factor",
        "Keywords",
        "Guide Size",
        "Max Size",
    )
    FUNCTION: str = "calculate"
    CATEGORY: str = "ThatAIGod/Image Utils"

    @classmethod
    def INPUT_TYPES(cls) -> dict[str, Any]:
        return {
            "required": {
                "Limit By": (
                    ["Max Side", "Min Side", "Total Pixels"],
                    {
                        "tooltip": (
                            "What the Pixels value constrains: the longest side (Max), "
                            "the shortest side (Min), or the total image area (Total)."
                        )
                    },
                ),
                "mode": (
                    RATIO_MODES,
                    {
                        "default": MODE_DETERMINISTIC,
                        "tooltip": (
                            "Deterministic: same seed always picks the same ratio. "
                            "Random (No Repeat): cycles through every selected ratio before repeating."
                        ),
                    },
                ),
                "Pixels": (
                    "INT",
                    {
                        "default": DEFAULT_PIXELS,
                        "min": MIN_PIXELS,
                        "max": MAX_TOTAL_PIXELS,
                        "step": 1,
                        "tooltip": (
                            "Pixel budget: side length (1-16384 px) for Max/Min Side modes, "
                            "or total image area (4096-268435456 px^2, e.g. 1000000 = 1MP) for "
                            "Total Pixels mode. Values are clamped to each mode's range. "
                            "The last value per mode is remembered and recalled on switch."
                        ),
                    },
                ),
                "Scale Factor": (
                    "FLOAT",
                    {
                        "default": DEFAULT_SCALE_FACTOR,
                        "min": MIN_SCALE_FACTOR,
                        "max": MAX_SCALE_FACTOR,
                        "step": 0.05,
                        "tooltip": "Multiplier applied to base dimensions for Scaled Width/Height outputs.",
                    },
                ),
                "Divisibility": (
                    list(ROUNDING_OPTIONS),
                    {
                        "default": DEFAULT_MULTIPLE,
                        "tooltip": (
                            "Round Width/Height (and Scaled Width/Height) to the nearest multiple of "
                            "this value. Use 8 for most diffusion models, 64 for SDXL buckets or some "
                            "video models."
                        ),
                    },
                ),
                "Aspect Ratio Config": (
                    "STRING",
                    {
                        "multiline": True,
                        "default": _DEFAULT_CONFIG_JSON,
                        "tooltip": (
                            "JSON config managed by the frontend. "
                            'Format: {"ratios": [...], "custom_ratio": 1.0, "custom_enabled": false}'
                        ),
                    },
                ),
                "seed": (
                    "INT",
                    {
                        "default": 0,
                        "min": 0,
                        "max": 0xFFFFFFFFFFFFFFFF,
                        "tooltip": "Seed for Deterministic mode. Ignored in Random (No Repeat).",
                    },
                ),
            },
        }

    @staticmethod
    def _resolve_active_ratios(
        config_json: str,
    ) -> list[tuple[str, float]]:
        """Parse the JSON config and return the list of active ``(label, ratio)`` pairs.

        Args:
            config_json: JSON string from the Aspect Ratio Config widget.

        Returns:
            List of ``(label, ratio_float)`` tuples for all active ratios.
            Falls back to all named presets if parsing fails or the list is empty.
        """
        try:
            cfg: Any = json.loads(config_json)
        except (json.JSONDecodeError, TypeError):
            cfg = {}
        if not isinstance(cfg, dict):
            logger.warning("Aspect Ratio Config is not a JSON object; falling back to all presets")
            cfg = {}

        chosen: Any = cfg.get("ratios", [])
        if not isinstance(chosen, list):
            logger.warning("Aspect Ratio Config 'ratios' is not a list; ignoring it")
            chosen = []
        custom_enabled: bool = bool(cfg.get("custom_enabled", False))

        active: list[tuple[str, float]] = []
        for name in chosen:
            if isinstance(name, str) and name in _ALL_RATIOS:
                active.append((name, _ALL_RATIOS[name]))

        if custom_enabled:
            active.append(("Custom W:H", _sanitize_custom_ratio(cfg.get("custom_ratio", 1.0))))

        if not active:
            active = list(_ALL_RATIOS.items())

        return active

    @classmethod
    def IS_CHANGED(cls, mode: str = MODE_DETERMINISTIC, seed: int = 0, **kwargs: Any) -> float | int:
        """Tell ComfyUI when to re-execute this node.

        Returns the *seed* for Deterministic mode (re-runs only when it changes)
        and ``float("nan")`` for Random (No Repeat) so ComfyUI always re-executes
        and can draw the next ratio from the deck each run.
        """
        if mode != MODE_DETERMINISTIC:
            return float("nan")
        return seed

    def calculate(self, **kwargs: Any) -> dict[str, Any]:
        """Calculate dimensions and return results for UI and downstream nodes.

        Args:
            **kwargs: ComfyUI widget values. Expected keys: ``"Limit By"``,
                ``"Pixels"``, ``"Scale Factor"``, ``"Divisibility"``,
                ``"Aspect Ratio Config"``, ``"mode"``, ``"seed"``.

        Returns:
            A dict with ``"ui"`` values (consumed by ``js/resolution_selector.js``)
            and an 8-tuple ``"result"`` matching the same shape as
            :class:`DynamicResolution`.
        """
        limit_by: str = kwargs.get("Limit By", "Max Side")
        pixels: int = kwargs.get("Pixels", DEFAULT_PIXELS)
        scale_factor: float = kwargs.get("Scale Factor", DEFAULT_SCALE_FACTOR)
        divisibility: int = sanitize_multiple(kwargs.get("Divisibility", DEFAULT_MULTIPLE))
        config_json: str = kwargs.get("Aspect Ratio Config", _DEFAULT_CONFIG_JSON)
        mode: str = kwargs.get("mode", MODE_DETERMINISTIC)
        seed: int = kwargs.get("seed", 0)

        if limit_by == "Total Pixels":
            pixels = clamp_dimension(pixels, MIN_TOTAL_PIXELS, MAX_TOTAL_PIXELS)
        else:
            pixels = clamp_dimension(pixels, MIN_PIXELS, MAX_PIXELS)
        scale_factor = max(MIN_SCALE_FACTOR, min(scale_factor, MAX_SCALE_FACTOR))

        active_ratios: list[tuple[str, float]] = self._resolve_active_ratios(config_json)

        if mode == MODE_NO_REPEAT:
            sorted_ratios: list[tuple[str, float]] = sorted(active_ratios)
            target_label, ratio_float = _deck_choice(tuple(sorted_ratios), sorted_ratios, random.Random())
        else:
            target_label, ratio_float = random.Random(seed).choice(sorted(active_ratios))

        if limit_by == "Min Side":
            width_int, height_int = _compute_dimensions_from_min_side(pixels, ratio_float, divisibility)
        elif limit_by == "Total Pixels":
            width_int, height_int = _compute_dimensions_from_total_pixels(pixels, ratio_float, divisibility)
        else:
            width_int, height_int = compute_aspect_ratio_dimensions(pixels, ratio_float, divisibility)

        if target_label in _KEYWORD_MAP:
            keywords: str = _KEYWORD_MAP[target_label]
        else:
            keywords = _keywords_for_custom_ratio(ratio_float)

        guide_size: int = min(width_int, height_int)
        max_size_val: int = max(width_int, height_int)

        floor_dim: int = min_aligned_dimension(divisibility)
        s_width: float = width_int * scale_factor
        s_height: float = height_int * scale_factor
        scaled_width: int = max(round_to_multiple(int(round(s_width)), divisibility), floor_dim)
        scaled_height: int = max(round_to_multiple(int(round(s_height)), divisibility), floor_dim)

        actual_mp: float = (width_int * height_int) / 1_000_000

        info_string: str = (
            f"Limit By: {limit_by} ({pixels}px)\n"
            f"Ratio:    {target_label} ({ratio_float:.4f})\n"
            f"Base:     {width_int}x{height_int} ({actual_mp:.2f} MP, /{divisibility})\n"
            f"Scaled:   {scaled_width}x{scaled_height} (x{scale_factor})\n"
            f"Keywords: {keywords}"
        )

        return {
            "ui": {
                "text": [info_string],
                "width": [width_int],
                "height": [height_int],
                "scaled_width": [scaled_width],
                "scaled_height": [scaled_height],
                "scale_factor": [scale_factor],
                "guide_size": [guide_size],
                "max_size": [max_size_val],
            },
            "result": (
                width_int,
                height_int,
                scaled_width,
                scaled_height,
                scale_factor,
                keywords,
                guide_size,
                max_size_val,
            ),
        }


NODE_CLASS_MAPPINGS = {
    "DynamicResolutionSelector": ResolutionSelector,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "DynamicResolutionSelector": "Dynamic Resolution Selector",
}

__all__: list[str] = ["ResolutionSelector", "NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
