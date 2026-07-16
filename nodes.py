"""Empty latent, controlled entirely by dropdowns: shape, size, length.

A drop-in for EmptyLatentImage in AnimateDiff / video workflows. Everything you
tweak is a dropdown, nothing buried in a pixel field:
- aspect: 9:16 / 16:9 / 1:1 / 4:5.
- size:   small / medium / large  (short side 320 / 448 / 576).
- duration: 12s / 30s / 60s / custom (type custom_seconds for anything else).
- fps: render frame rate.
- interp_x: set to your downstream RIFE multiplier so the length stays exact
  after interpolation (leave at 1 when not interpolating).

Outputs LATENT / frames / width / height / render_fps / out_fps.
"""
import math
import torch

ASPECTS = {"9:16": (9, 16), "16:9": (16, 9), "1:1": (1, 1),
           "4:5": (4, 5), "2:3": (2, 3), "3:2": (3, 2), "2.39:1": (239, 100)}
SIZES = {"small": 320, "medium": 448, "large": 576}
DURATIONS = {"custom": None, "12s": 12.0, "15s": 15.0, "20s": 20.0,
             "30s": 30.0, "45s": 45.0, "60s": 60.0}


def _round8(x: float) -> int:
    return max(16, int(round(x / 8.0)) * 8)


class AlaboSecondsLatent:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "aspect": (list(ASPECTS.keys()), {"default": "9:16"}),
                "size": (list(SIZES.keys()), {"default": "large"}),
                "duration": (list(DURATIONS.keys()), {"default": "12s"}),
                "custom_seconds": ("FLOAT", {"default": 12.0, "min": 0.1, "max": 600.0, "step": 0.5}),
                "fps": ("INT", {"default": 24, "min": 1, "max": 120}),
                "interp_x": ("INT", {"default": 1, "min": 1, "max": 8}),
            }
        }

    RETURN_TYPES = ("LATENT", "INT", "INT", "INT", "INT", "INT")
    RETURN_NAMES = ("LATENT", "frames", "width", "height", "render_fps", "out_fps")
    FUNCTION = "make"
    CATEGORY = "Alabo/video"

    def make(self, aspect, size, duration, custom_seconds, fps, interp_x):
        short = SIZES.get(size, 576)
        rw, rh = ASPECTS.get(aspect, (9, 16))
        if rw <= rh:
            width, height = _round8(short), _round8(short * rh / rw)
        else:
            height, width = _round8(short), _round8(short * rw / rh)

        seconds = DURATIONS[duration] if DURATIONS.get(duration) is not None else custom_seconds
        interp_x = max(1, int(interp_x))
        out_fps = fps * interp_x
        target_out = round(seconds * out_fps)
        frames = max(1, target_out) if interp_x <= 1 else max(2, math.ceil((target_out - 1) / interp_x) + 1)

        latent = torch.zeros([frames, 4, height // 8, width // 8])
        return ({"samples": latent}, frames, width, height, fps, out_fps)


NODE_CLASS_MAPPINGS = {"AlaboSecondsLatent": AlaboSecondsLatent}
NODE_DISPLAY_NAME_MAPPINGS = {"AlaboSecondsLatent": "Empty Latent (aspect + size + seconds)"}
