"""Dynamic Resolution Picker node for ComfyUI.

Provides :class:`DynamicResolution`, which calculates optimal image dimensions
(width × height) from a maximum-side pixel budget and an aspect ratio preset.

Supports:
* 12 named aspect-ratio presets (portrait, landscape, square)
* 3 random-selection modes (any, portrait-only, landscape-only)
* Configurable divisibility (nearest multiple of 8/16/32/64/… up to 512)
* Optional scale factor for upscale targets
* Keyword output for aspect-ratio prompt injection
* Live output-pin value labels via the ``that_ai_god.stream`` WebSocket extension
"""

import random
from typing import Any

from _utils import (
    DEFAULT_MAX_DIMENSION,
    DEFAULT_MIN_DIMENSION,
    DEFAULT_MULTIPLE,
    ROUNDING_OPTIONS,
    clamp_dimension,
    compute_aspect_ratio_dimensions,
    min_aligned_dimension,
    round_to_multiple,
    sanitize_multiple,
)

MIN_SCALE_FACTOR: float = 0.1
MAX_SCALE_FACTOR: float = 8.0
DEFAULT_SCALE_FACTOR: float = 1.5
DEFAULT_MAX_SIDE_PIXELS: int = 1024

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

# Pre-sorted lists used by rng.choice() so that random selection is deterministic
# for a given seed regardless of dict insertion order.
_SORTED_PORTRAIT_ITEMS: list[tuple[str, float]] = sorted(_PORTRAITS.items())
_SORTED_LANDSCAPE_ITEMS: list[tuple[str, float]] = sorted(_LANDSCAPES.items())
_SORTED_ALL_ITEMS: list[tuple[str, float]] = sorted(_ALL_RATIOS.items())


class DynamicResolution:
    """Calculates image dimensions from a max side pixel value and aspect ratio.

    Supports 12 preset aspect ratios, random selection (portrait/landscape/all),
    optional scaling, and outputs keywords for prompt injection.
    """

    DESCRIPTION = (
        "Calculates width and height from a max side pixel value and aspect ratio, with configurable "
        "divisibility, optional random selection and scaling."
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
        """Return the ComfyUI input schema for this node."""
        ratio_options: list[str] = [
            "Random (Any)",
            "Random (Portrait)",
            "Random (Landscape)",
            "Square 1:1",
            "Portrait 2:3 (Classic)",
            "Portrait 3:4 (Standard)",
            "Portrait 4:5 (Social)",
            "Portrait 9:16 (Mobile)",
            "Landscape 3:2 (Classic)",
            "Landscape 4:3 (Standard)",
            "Landscape 5:4 (Display)",
            "Landscape 16:9 (HD)",
            "Landscape 16:10 (Monitor)",
            "Landscape 21:9 (Ultrawide)",
            "Landscape 1.85:1 (Cinema)",
        ]

        return {
            "required": {
                "Max Side Pixels": (
                    "INT",
                    {
                        "default": DEFAULT_MAX_SIDE_PIXELS,
                        "min": DEFAULT_MIN_DIMENSION,
                        "max": DEFAULT_MAX_DIMENSION,
                        "step": 8,
                        "tooltip": "Target pixel count for the longest side of the base (unscaled) image.",
                    },
                ),
                "Aspect Ratio": (
                    ratio_options,
                    {
                        "default": "Square 1:1",
                        "tooltip": "Aspect ratio preset. Random modes use the seed for reproducible selection.",
                    },
                ),
                "Scale Factor": (
                    "FLOAT",
                    {
                        "default": DEFAULT_SCALE_FACTOR,
                        "min": MIN_SCALE_FACTOR,
                        "max": MAX_SCALE_FACTOR,
                        "step": 0.05,
                        "tooltip": "Multiplier applied to base dimensions to produce Scaled Width/Height outputs.",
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
                "seed": (
                    "INT",
                    {
                        "default": 0,
                        "min": 0,
                        "max": 0xFFFFFFFFFFFFFFFF,
                        "tooltip": "Seed for Random aspect ratio modes. Same seed always produces the same ratio.",
                    },
                ),
            },
        }

    def _resolve_ratio(self, aspect_ratio_label: str, rng: random.Random) -> tuple[str, float]:
        """Resolve the aspect ratio label to a ``(label, ratio_float)`` pair.

        For fixed presets the ratio is looked up in :data:`_ALL_RATIOS`.  For the
        three ``Random (...)`` options, :meth:`random.Random.choice` is called on the
        appropriate pre-sorted items list so that the result is deterministic for a
        given *rng* state.

        Args:
            aspect_ratio_label: The string selected in the Aspect Ratio dropdown.
            rng: Seeded :class:`random.Random` instance.

        Returns:
            A ``(label, ratio_float)`` tuple where ``ratio_float`` is the
            width-to-height ratio (e.g. ``16/9 ≈ 1.778``).
        """
        if "Random" in aspect_ratio_label:
            if aspect_ratio_label == "Random (Portrait)":
                return rng.choice(_SORTED_PORTRAIT_ITEMS)
            elif aspect_ratio_label == "Random (Landscape)":
                return rng.choice(_SORTED_LANDSCAPE_ITEMS)
            else:
                return rng.choice(_SORTED_ALL_ITEMS)
        elif aspect_ratio_label in _ALL_RATIOS:
            return aspect_ratio_label, _ALL_RATIOS[aspect_ratio_label]
        return "Square 1:1", 1.0

    def calculate(self, **kwargs: Any) -> dict[str, Any]:
        """Calculate image dimensions and return results for both the UI and downstream nodes.

        Computes base dimensions (rounded to the nearest *Divisibility* multiple),
        scaled dimensions, and supporting metadata for the chosen aspect ratio.
        Results are returned in a ComfyUI ``{"ui": {...}, "result": (...)}`` dict so
        that the frontend extension can update the output-pin labels in real time.

        Args:
            **kwargs: ComfyUI widget values.  Expected keys: ``"Max Side Pixels"``,
                ``"Aspect Ratio"``, ``"Scale Factor"``, ``"Divisibility"``,
                ``"seed"``.

        Returns:
            A dict with:

            * ``"ui"`` — values consumed by ``js/dynamic_display.js`` to update
              the node's output labels and info text widget.
            * ``"result"`` — an 8-tuple ``(width, height, scaled_width,
              scaled_height, scale_factor, keywords, guide_size, max_size)``
              forwarded to connected downstream nodes.
        """
        max_side: int = kwargs.get("Max Side Pixels", 1024)
        aspect_ratio_label: str = kwargs.get("Aspect Ratio", "Square 1:1")
        scale_factor: float = kwargs.get("Scale Factor", 1.5)
        divisibility: int = sanitize_multiple(kwargs.get("Divisibility", DEFAULT_MULTIPLE))
        seed: int = kwargs.get("seed", 0)

        max_side = clamp_dimension(max_side, DEFAULT_MIN_DIMENSION, DEFAULT_MAX_DIMENSION)
        scale_factor = max(MIN_SCALE_FACTOR, min(scale_factor, MAX_SCALE_FACTOR))

        rng: random.Random = random.Random(seed)
        target_label, ratio_float = self._resolve_ratio(aspect_ratio_label, rng)

        keywords: str = _KEYWORD_MAP.get(target_label, f"{target_label}, Aspect Ratio")
        width_int, height_int = compute_aspect_ratio_dimensions(max_side, ratio_float, divisibility)

        guide_size: int = min(width_int, height_int)
        max_size_val: int = max(width_int, height_int)

        floor_dim: int = min_aligned_dimension(divisibility)
        scaled_width: int = max(round_to_multiple(int(round(width_int * scale_factor)), divisibility), floor_dim)
        scaled_height: int = max(round_to_multiple(int(round(height_int * scale_factor)), divisibility), floor_dim)

        # Megapixel count for the info display widget only; not a node output.
        actual_mp: float = (width_int * height_int) / 1000000

        info_string: str = (
            f"Mode:   {target_label}\n"
            f"Base:   {width_int}x{height_int} ({actual_mp:.2f} MP, /{divisibility})\n"
            f"Scaled: {scaled_width}x{scaled_height} (x{scale_factor})\n"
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
    "DynamicResolution": DynamicResolution,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "DynamicResolution": "Dynamic Resolution Picker",
}

__all__: list[str] = ["DynamicResolution", "NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
