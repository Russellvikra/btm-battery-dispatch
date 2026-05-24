from django.db import models


class TimeSeriesPoint(models.Model):
    timestamp = models.DateTimeField(unique=True)
    solar_kw = models.FloatField()
    load_kw = models.FloatField()
    grid_price_eur_per_kwh = models.FloatField()

    class Meta:
        ordering = ["timestamp"]

    def __str__(self) -> str:
        return f"{self.timestamp.isoformat()}"
