import base64
from io import BytesIO
from typing import Any, Dict

import matplotlib
import pandas as pd
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from .models import TimeSeriesPoint
from .services.dispatch import run_dispatch, run_no_battery

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def _soc_plot_base64(timestamps: pd.Series, soc_values: pd.Series) -> str:
    fig, ax = plt.subplots(figsize=(10, 3))
    ax.plot(timestamps, soc_values, color="#1f77b4", linewidth=1.5)
    ax.set_ylabel("SoC")
    ax.set_ylim(0, 1)
    ax.grid(True, linestyle="--", alpha=0.3)
    fig.autofmt_xdate()

    buffer = BytesIO()
    fig.tight_layout()
    fig.savefig(buffer, format="png", dpi=150)
    plt.close(fig)
    buffer.seek(0)
    encoded = base64.b64encode(buffer.read()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def weekly_report(request: HttpRequest) -> HttpResponse:
    points = TimeSeriesPoint.objects.all().order_by("timestamp")
    if not points.exists():
        return HttpResponse("No data found. Run the seed_weekly_data command.")

    df = pd.DataFrame(
        [
            {
                "timestamp": p.timestamp,
                "solar_kw": p.solar_kw,
                "load_kw": p.load_kw,
                "grid_price_eur_per_kwh": p.grid_price_eur_per_kwh,
            }
            for p in points
        ]
    ).set_index("timestamp")

    with_battery = run_dispatch(df)
    no_battery = run_no_battery(df)

    savings = no_battery["grid_cost_eur"] - with_battery["grid_cost_eur"]
    solar_total = with_battery["solar_used_kwh"] + with_battery["solar_curtailed_kwh"]
    solar_self_consumption = 0.0
    if solar_total > 0:
        solar_self_consumption = 100.0 * with_battery["solar_used_kwh"] / solar_total

    rows = with_battery["rows"]
    row_df = pd.DataFrame(rows)

    context: Dict[str, Any] = {
        "grid_cost_with_battery": with_battery["grid_cost_eur"],
        "grid_cost_no_battery": no_battery["grid_cost_eur"],
        "savings": savings,
        "charged_kwh": with_battery["charged_kwh"],
        "discharged_kwh": with_battery["discharged_kwh"],
        "solar_self_consumption": solar_self_consumption,
        "soc_plot": _soc_plot_base64(row_df["timestamp"], row_df["soc"]),
        "rows": rows,
    }

    return render(request, "dispatch/weekly_report.html", context)
