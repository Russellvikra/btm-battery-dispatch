import datetime as dt
import os

from django.core.management.base import BaseCommand, CommandError

from dispatch.models import TimeSeriesPoint
from dispatch.services.data import (
    SolarRequest,
    fetch_solar_hourly,
    make_synthetic_load,
    make_time_index,
    make_tou_price,
    resample_hourly_to_15min,
    make_synthetic_solar,
)


class Command(BaseCommand):
    help = "Seed one week of 15-minute time series data."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--start", type=str, default="2023-07-01")
        parser.add_argument("--lat", type=float, default=34.7071)
        parser.add_argument("--lon", type=float, default=33.0226)
        parser.add_argument("--capacity", type=float, default=200.0)
        parser.add_argument(
            "--synthetic-solar",
            action="store_true",
            help="Use a synthetic solar profile instead of calling renewables.ninja.",
        )

    def handle(self, *args, **options) -> None:
        token = os.environ.get("RENEWABLES_NINJA_TOKEN")
        if not options["synthetic_solar"] and not token:
            raise CommandError("Set RENEWABLES_NINJA_TOKEN in your environment.")

        start_date = dt.datetime.fromisoformat(options["start"]).date()
        end_date = start_date + dt.timedelta(days=6)
        index_15 = make_time_index(
            dt.datetime.combine(start_date, dt.time(0, 0)),
            periods=7 * 24 * 4,
        )

        solar_15 = None
        if not options["synthetic_solar"]:
            request = SolarRequest(
                lat=options["lat"],
                lon=options["lon"],
                capacity_kw=options["capacity"],
                start_date=start_date,
                end_date=end_date,
                token=token,
            )
            try:
                solar_hourly = fetch_solar_hourly(request)
                solar_15 = resample_hourly_to_15min(solar_hourly, index_15)
            except Exception:
                self.stdout.write(
                    self.style.WARNING(
                        "Renewables.ninja fetch failed; falling back to synthetic solar."
                    )
                )

        if solar_15 is None:
            solar_15 = make_synthetic_solar(index_15, peak_kw=options["capacity"])
        load_15 = make_synthetic_load(index_15, peak_kw=200.0)
        price_15 = make_tou_price(index_15)

        TimeSeriesPoint.objects.all().delete()
        TimeSeriesPoint.objects.bulk_create(
            [
                TimeSeriesPoint(
                    timestamp=ts,
                    solar_kw=float(solar_15.loc[ts]),
                    load_kw=float(load_15.loc[ts]),
                    grid_price_eur_per_kwh=float(price_15.loc[ts]),
                )
                for ts in index_15
            ]
        )

        self.stdout.write(self.style.SUCCESS("Seeded weekly data."))
