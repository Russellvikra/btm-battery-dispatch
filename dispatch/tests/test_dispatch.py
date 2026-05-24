import unittest

import pandas as pd

from dispatch.services.dispatch import run_dispatch


class DispatchTests(unittest.TestCase):
    def test_soc_bounds_and_no_export(self) -> None:
        index = pd.date_range("2024-07-01", periods=12, freq="15min")
        df = pd.DataFrame(
            {
                "solar_kw": [0, 0, 50, 50, 0, 0, 0, 0, 30, 30, 0, 0],
                "load_kw": [20] * 12,
                "grid_price_eur_per_kwh": [0.30] * 12,
            },
            index=index,
        )

        result = run_dispatch(df)
        soc_values = [row["soc"] for row in result["rows"]]
        grid_values = [row["grid_kw"] for row in result["rows"]]

        self.assertTrue(all(0.10 <= soc <= 0.95 for soc in soc_values))
        self.assertTrue(all(grid_kw >= 0.0 for grid_kw in grid_values))
