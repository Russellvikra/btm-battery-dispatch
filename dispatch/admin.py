from django.contrib import admin

from .models import TimeSeriesPoint


@admin.register(TimeSeriesPoint)
class TimeSeriesPointAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "solar_kw", "load_kw", "grid_price_eur_per_kwh")
    ordering = ("timestamp",)
