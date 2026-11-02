"""Prospective launch allowance, funded by the existing central Credit hold.

This never extends an issued grant or supplies return/fence evidence.
"""

from gpu_platform.domain.models import Problem

DEFAULT_START_WINDOW_MS = 30000
MAX_START_WINDOW_MS = 600000
MAX_SERVING_WINDOW_MS = 900000


def start_window(binding):
    value = binding.get("start_window_ms", DEFAULT_START_WINDOW_MS)
    if type(value) is not int or not DEFAULT_START_WINDOW_MS <= value <= MAX_START_WINDOW_MS:
        raise Problem("InvalidStartWindow", 422, "시작 창은 30초 이상 600초 이하여야 합니다.")
    return value


def serving_window_fits(kind, remaining_ms, window_ms):
    return kind not in {"serving-lws", "user-lws"} or (
        remaining_ms + window_ms <= MAX_SERVING_WINDOW_MS
    )


def require_serving_window(kind, remaining_ms, window_ms):
    if not serving_window_fits(kind, remaining_ms, window_ms):
        raise Problem(
            "TimeLimitExceeded", 422, "LWS 시작 창과 실행 상한의 합은 900초 이하여야 합니다."
        )


def funded_duration(binding, remaining_ms):
    return start_window(binding) + remaining_ms + binding["cleanup_margin_ms"]
