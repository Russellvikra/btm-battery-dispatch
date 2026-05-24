# BTM Battery Dispatch (Cyprus Hotel)

Small Django service for a behind-the-meter battery dispatch pilot. It models one representative week at 15-minute resolution, runs a greedy dispatch policy, and reports weekly savings and battery behavior.

## Quick start

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_weekly_data
python manage.py runserver
```

Open the weekly report at /reports/weekly/.

## Data sources

- Solar: renewables.ninja PV model (Limassol lat/lon, 200 kW system). Hourly output is resampled to 15-minute steps by linear interpolation, then clipped to non-negative values.
- Load: synthetic hotel demand shaped by daily cooling peaks and weekend uplift. Built to peak around 200 kW.
- Grid tariff: stylized 2-rate TOU (day 09:00-23:00 at 0.30 EUR/kWh, night 23:00-09:00 at 0.15 EUR/kWh).

## Assumptions

- Battery: 400 kWh capacity, 200 kW charge/discharge cap.
- SoC limits: 10% min, 95% max.
- Round-trip efficiency: 88%, split evenly across charge/discharge.
- No grid export; surplus PV is curtailed.
- Greedy dispatch: use PV surplus first; discharge only during day-rate hours; charge from grid overnight to reach 80% SoC if below that target.
- Time zone: timestamps are treated as local (Asia/Nicosia) without daylight adjustments for simplicity.

## What I would build next

- A configurable what-if form (battery size, PV size, TOU rates) with a cached results layer.
- A proper data ingest pipeline with validation and scenario tagging.
- A calendar-aware tariff model and holiday schedule for Cyprus.

## AI usage

- Drafted the initial dispatch policy and data generator structure.
- Helped with Django boilerplate and report layout.
- Manual review for energy balance and constraints.

If you enjoyed this task, great. If it felt dull, that is also useful signal.
