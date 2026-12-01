from collections import defaultdict

import numpy as np

from app.models import Complaint


def build_predictive_analytics(complaints: list[Complaint]) -> dict:
    """
    Perform time-series trend regression and emerging spike detection across categories & districts.
    Strictly distinguishes confirmed historical counts from AI-forecasted projections.
    """
    if not complaints:
        return {
            "methodology_note": "No complaints available for forecasting.",
            "monthly_series": [],
            "increasing_categories": [],
            "high_risk_areas": [],
            "trend_alerts": [],
        }

    # Build chronological YYYY-MM buckets
    month_totals: dict[str, int] = defaultdict(int)
    cat_monthly: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    dist_dept_monthly: dict[tuple[str, str], dict[str, int]] = defaultdict(lambda: defaultdict(int))

    for comp in complaints:
        m_key = comp.submitted_at.strftime("%Y-%m")
        month_totals[m_key] += 1
        cat_monthly[comp.category][m_key] += 1
        dist_dept_monthly[(comp.district, comp.department)][m_key] += 1

    months = sorted(month_totals.keys())
    confirmed_counts = [month_totals[m] for m in months]

    # Simple linear trend on confirmed monthly totals
    x = np.arange(len(months), dtype=float)
    y = np.array(confirmed_counts, dtype=float)
    if len(months) >= 2:
        slope, intercept = np.polyfit(x, y, 1)
    else:
        slope, intercept = 0.0, float(y[0])

    monthly_series = [
        {
            "month": m,
            "confirmed_count": int(month_totals[m]),
            "forecast_count": None,
            "data_type": "Confirmed Historical Incident Count",
        }
        for m in months
    ]

    # Forecast next 2 months using linear regression + recent momentum
    last_year, last_month = map(int, months[-1].split("-"))
    for step in range(1, 3):
        next_m = last_month + step
        next_y = last_year + (next_m - 1) // 12
        next_m_norm = ((next_m - 1) % 12) + 1
        label = f"{next_y:04d}-{next_m_norm:02d}"
        pred_val = max(1, int(round(slope * (len(months) - 1 + step) + intercept)))
        monthly_series.append(
            {
                "month": label,
                "confirmed_count": None,
                "forecast_count": pred_val,
                "data_type": "AI Forecast Projection (Unconfirmed)",
            }
        )

    # Identify increasing categories
    increasing_categories = []
    for cat, m_dict in cat_monthly.items():
        series = [m_dict.get(m, 0) for m in months]
        total = sum(series)
        if len(series) >= 3:
            early_avg = float(np.mean(series[: len(series) // 2]))
            recent_avg = float(np.mean(series[len(series) // 2 :]))
            c_slope = float(np.polyfit(np.arange(len(series)), np.array(series, dtype=float), 1)[0])
        else:
            early_avg = float(series[0])
            recent_avg = float(series[-1])
            c_slope = recent_avg - early_avg

        growth_pct = round(((recent_avg - early_avg) / max(0.5, early_avg)) * 100, 1)
        next_month_est = max(0, int(round(series[-1] + max(0.0, c_slope))))
        if c_slope > 0.15 or growth_pct > 10:
            increasing_categories.append(
                {
                    "category": cat,
                    "confirmed_total": total,
                    "recent_monthly_avg": round(recent_avg, 1),
                    "growth_rate_pct": growth_pct,
                    "forecast_next_month": next_month_est,
                    "trend_status": "Accelerating" if growth_pct >= 25 else "Rising",
                    "classification": "Forecasted Trend Signal",
                }
            )
    increasing_categories.sort(key=lambda item: item["growth_rate_pct"], reverse=True)

    # High-risk service areas (district + department)
    high_risk_areas = []
    for (dist, dept), m_dict in dist_dept_monthly.items():
        series = [m_dict.get(m, 0) for m in months]
        recent_two = sum(series[-2:]) if len(series) >= 2 else sum(series)
        earlier_two = sum(series[:2]) if len(series) >= 4 else max(1, sum(series[:-2]))
        total = sum(series)
        repeat_ratio = sum(
            1 for c in complaints if c.district == dist and c.department == dept and c.is_repeat
        ) / max(1, total)

        risk_score = min(
            96,
            int(round(35 + recent_two * 4.5 + repeat_ratio * 35 + max(0, recent_two - earlier_two) * 3)),
        )
        if total >= 4:
            high_risk_areas.append(
                {
                    "district": dist,
                    "department": dept,
                    "confirmed_complaints": total,
                    "recent_2m_confirmed": recent_two,
                    "repeat_rate_pct": round(repeat_ratio * 100, 1),
                    "predicted_risk_score": risk_score,
                    "risk_level": "High Risk (Forecast)" if risk_score >= 70 else "Elevated Watch",
                }
            )
    high_risk_areas.sort(key=lambda item: item["predicted_risk_score"], reverse=True)

    # Trend alerts
    trend_alerts = []
    for item in increasing_categories[:4]:
        trend_alerts.append(
            {
                "alert_id": f"TREND-{len(trend_alerts)+1:02d}",
                "alert_type": "AI Forecast Alert (Not a Confirmed Incident)",
                "severity": "High" if item["growth_rate_pct"] >= 30 else "Medium",
                "title": f"Projected surge in '{item['category']}' grievances (+{item['growth_rate_pct']}%)",
                "summary": (
                    f"Recent confirmed monthly average rose to {item['recent_monthly_avg']} cases. "
                    f"Linear projection estimates ~{item['forecast_next_month']} cases next month if unaddressed."
                ),
            }
        )
    for area in high_risk_areas[:2]:
        trend_alerts.append(
            {
                "alert_id": f"RISK-{len(trend_alerts)+1:02d}",
                "alert_type": "Emerging Risk Area Watch (Forecast)",
                "severity": "High" if area["predicted_risk_score"] >= 75 else "Medium",
                "title": f"{area['district']} — {area['department']} repeat-risk score {area['predicted_risk_score']}/100",
                "summary": (
                    f"{area['recent_2m_confirmed']} confirmed complaints in the last 2 months with "
                    f"{area['repeat_rate_pct']}% repeat ratio indicates elevated near-term recurrence risk."
                ),
            }
        )

    return {
        "methodology_note": (
            "Forecasts use linear trend fitting and recent-window momentum over confirmed historical counts. "
            "All projections are probabilistic estimates and are explicitly separated from confirmed incidents."
        ),
        "monthly_series": monthly_series,
        "increasing_categories": increasing_categories[:8],
        "high_risk_areas": high_risk_areas[:10],
        "trend_alerts": trend_alerts,
    }
