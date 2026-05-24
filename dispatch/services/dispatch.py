from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from typing import Any, Dict, List

import pandas as pd


@dataclass(frozen=True)
class BatteryParams:
    capacity_kwh: float = 400.0
    power_kw: float = 200.0
    soc_min: float = 0.10
    soc_max: float = 0.95
    round_trip_eff: float = 0.88
    night_charge_target: float = 0.80
    day_rate_eur_per_kwh: float = 0.30


def run_dispatch(df: pd.DataFrame, params: BatteryParams | None = None) -> Dict[str, Any]:
    if params is None:
        params = BatteryParams()

    eff = sqrt(params.round_trip_eff)
    timestep_hours = 0.25

    soc = params.night_charge_target
    rows: List[Dict[str, Any]] = []

    charged_kwh = 0.0
    discharged_kwh = 0.0
    solar_used_kwh = 0.0
    solar_curtailed_kwh = 0.0
    grid_cost_eur = 0.0
    grid_import_kwh = 0.0

    for ts, row in df.iterrows():
        solar_kw = float(row["solar_kw"])
        load_kw = float(row["load_kw"])
        price = float(row["grid_price_eur_per_kwh"])

        solar_to_load_kw = min(solar_kw, load_kw)
        net_load_kw = load_kw - solar_to_load_kw
        solar_surplus_kw = max(0.0, solar_kw - solar_to_load_kw)

        max_charge_kw = min(
            params.power_kw,
            (params.soc_max - soc) * params.capacity_kwh / (timestep_hours * eff),
        )
        charge_from_solar_kw = min(solar_surplus_kw, max_charge_kw)

        soc += (charge_from_solar_kw * timestep_hours * eff) / params.capacity_kwh
        charged_kwh += charge_from_solar_kw * timestep_hours
        solar_used_kwh += (solar_to_load_kw + charge_from_solar_kw) * timestep_hours

        solar_surplus_kw -= charge_from_solar_kw
        solar_curtailed_kwh += solar_surplus_kw * timestep_hours

        discharge_kw = 0.0
        if net_load_kw > 0.0 and price >= params.day_rate_eur_per_kwh:
            max_discharge_kw = min(
                params.power_kw,
                (soc - params.soc_min) * params.capacity_kwh * eff / timestep_hours,
            )
            discharge_kw = min(net_load_kw, max_discharge_kw)
            soc -= (discharge_kw * timestep_hours) / (params.capacity_kwh * eff)
            discharged_kwh += discharge_kw * timestep_hours
            net_load_kw -= discharge_kw

        grid_charge_kw = 0.0
        if price < params.day_rate_eur_per_kwh and soc < params.night_charge_target:
            max_grid_charge_kw = min(
                params.power_kw,
                (params.night_charge_target - soc)
                * params.capacity_kwh
                / (timestep_hours * eff),
            )
            grid_charge_kw = max_grid_charge_kw
            soc += (grid_charge_kw * timestep_hours * eff) / params.capacity_kwh
            charged_kwh += grid_charge_kw * timestep_hours

        grid_import_kw = net_load_kw + grid_charge_kw
        grid_import_kwh += grid_import_kw * timestep_hours
        grid_cost_eur += grid_import_kw * timestep_hours * price

        action = "idle"
        if charge_from_solar_kw > 0.0 or grid_charge_kw > 0.0:
            action = "charge"
        if discharge_kw > 0.0:
            action = "discharge"

        rows.append(
            {
                "timestamp": ts,
                "soc": soc,
                "action": action,
                "solar_kw": solar_kw,
                "load_kw": load_kw,
                "price": price,
                "charge_kw": charge_from_solar_kw + grid_charge_kw,
                "discharge_kw": discharge_kw,
                "grid_kw": grid_import_kw,
                "solar_curtailed_kw": solar_surplus_kw,
            }
        )

    return {
        "rows": rows,
        "charged_kwh": charged_kwh,
        "discharged_kwh": discharged_kwh,
        "solar_used_kwh": solar_used_kwh,
        "solar_curtailed_kwh": solar_curtailed_kwh,
        "grid_cost_eur": grid_cost_eur,
        "grid_import_kwh": grid_import_kwh,
    }


def run_no_battery(df: pd.DataFrame) -> Dict[str, float]:
    timestep_hours = 0.25
    grid_cost_eur = 0.0
    grid_import_kwh = 0.0
    solar_used_kwh = 0.0
    solar_curtailed_kwh = 0.0

    for _, row in df.iterrows():
        solar_kw = float(row["solar_kw"])
        load_kw = float(row["load_kw"])
        price = float(row["grid_price_eur_per_kwh"])

        solar_to_load_kw = min(solar_kw, load_kw)
        grid_kw = max(0.0, load_kw - solar_to_load_kw)
        solar_surplus_kw = max(0.0, solar_kw - solar_to_load_kw)

        grid_import_kwh += grid_kw * timestep_hours
        grid_cost_eur += grid_kw * timestep_hours * price
        solar_used_kwh += solar_to_load_kw * timestep_hours
        solar_curtailed_kwh += solar_surplus_kw * timestep_hours

    return {
        "grid_cost_eur": grid_cost_eur,
        "grid_import_kwh": grid_import_kwh,
        "solar_used_kwh": solar_used_kwh,
        "solar_curtailed_kwh": solar_curtailed_kwh,
    }
