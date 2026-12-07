"""Read-only Credit estimate shared by serving and general user submissions."""

from datetime import timedelta

from gpu_platform.domain.credits import price_usage, rounded, selected_rates, utc_month
from gpu_platform.domain.execution_window import funded_duration, serving_window_fits, start_window


def credit_preview(u, actor, project, resources, count, seconds, kind, now, *, serving=False):
    enabled = u.credit_execution.mode(actor.tenant_id)["enabled"]
    result = {
        "fits": False,
        "enforced": enabled,
        "binding": False,
        "estimated_hold_microcredits": None,
        "reason": "Unpriced",
    }
    binding = u.credit_management.binding(actor, project, kind)
    if binding is None:
        return result
    header, rates = u.credits.rates(actor.tenant_id, binding["version_id"])
    if header["effective_at"] > now:
        return result
    window = start_window(binding)
    duration = funded_duration(binding, seconds * 1000)
    quantities = {
        "gpu": count * resources["gpu_per_node"],
        "cpu": count * resources["cpu_millicores_per_node"],
        "memory": count * resources["memory_bytes_per_node"],
    }
    needed = rounded(
        price_usage(
            selected_rates(rates, binding["tier"], binding["classes"]),
            {m: q * duration for m, q in quantities.items()},
        )
    )
    start, end = utc_month(now)
    capacity = u.credit_management.capacity(actor, project, needed, start, serving=serving)
    within = now + timedelta(milliseconds=duration) < end
    reasons = []
    if not enabled:
        reasons.append("CreditEnforcementDisabled")
    if not serving_window_fits(kind, seconds * 1000, window):
        reasons.append("TimeLimitExceeded")
    if not within:
        reasons.append("PeriodBoundary")
    if capacity["exposure_blocked"]:
        reasons.append("CreditExposureUncertain")
    if not capacity["account_fits"]:
        reasons.append("CreditInsufficient")
    if any(not s["configured"] for s in capacity["scopes"]):
        reasons.append("CreditConfigurationMissing")
    if any(s["fits"] is False for s in capacity["scopes"]):
        reasons.append("BudgetExceeded")
    return {
        **result,
        **capacity,
        "fits": not reasons,
        "reason": reasons[0] if reasons else "AdmissionRevalidationRequired",
        "reasons": reasons,
        "estimated_hold_microcredits": str(needed),
        "version_id": str(binding["version_id"]),
        "binding_revision": binding["revision"],
        "cleanup_margin_ms": binding["cleanup_margin_ms"],
        "start_window_ms": window,
        "period_start": start,
        "period_end": end,
        "fits_current_period": within,
        "expires_at": min(now + timedelta(seconds=30), end),
    }
