"""Weather Application — Day 9 of a 99-projects series.

An original, dependency-free Python implementation. Record weather
observations for places, convert units, estimate feels-like temperature,
classify conditions, summarise a forecast, and save/load as JSON.
No network or API key needed: observations are supplied by the caller,
so the logic is fully testable offline.
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path

CONDITIONS = (
    "clear", "cloudy", "rain", "drizzle", "thunderstorm",
    "snow", "fog", "windy",
)


def celsius_to_fahrenheit(celsius: float) -> float:
    return celsius * 9 / 5 + 32


def fahrenheit_to_celsius(fahrenheit: float) -> float:
    return (fahrenheit - 32) * 5 / 9


def kmh_to_mph(kmh: float) -> float:
    return kmh * 0.621371


@dataclass
class Observation:
    city: str
    temp_c: float
    condition: str = "clear"
    humidity: int = 50
    wind_kmh: float = 0.0
    precipitation_mm: float = 0.0
    day: str = field(default_factory=lambda: date.today().isoformat())

    def __post_init__(self) -> None:
        self.city = self.city.strip()
        if not self.city:
            raise ValueError("city must not be empty")
        self.condition = self.condition.strip().lower()
        if self.condition not in CONDITIONS:
            raise ValueError(f"unknown condition: {self.condition}")
        if not -90 <= self.temp_c <= 60:
            raise ValueError("temp_c out of plausible range")
        if not 0 <= self.humidity <= 100:
            raise ValueError("humidity must be 0-100")
        if self.wind_kmh < 0 or self.precipitation_mm < 0:
            raise ValueError("wind and precipitation must not be negative")
        date.fromisoformat(self.day)  # validate

    @property
    def temp_f(self) -> float:
        return round(celsius_to_fahrenheit(self.temp_c), 1)

    def feels_like_c(self) -> float:
        """Wind chill in the cold, a simple heat adjustment when hot/humid."""
        if self.temp_c <= 10 and self.wind_kmh > 4.8:
            v = self.wind_kmh ** 0.16
            chill = 13.12 + 0.6215 * self.temp_c - 11.37 * v + 0.3965 * self.temp_c * v
            return round(chill, 1)
        if self.temp_c >= 27 and self.humidity >= 40:
            extra = (self.humidity - 40) / 10 * 0.8
            return round(self.temp_c + extra, 1)
        return round(self.temp_c, 1)

    def describe(self) -> str:
        return (
            f"{self.city}: {self.temp_c:.1f}°C ({self.temp_f:.1f}°F), "
            f"{self.condition}, feels like {self.feels_like_c():.1f}°C, "
            f"humidity {self.humidity}%, wind {self.wind_kmh:.0f} km/h"
        )


class WeatherApp:
    def __init__(self) -> None:
        self.observations: list[Observation] = []

    def add(self, observation: Observation) -> Observation:
        self.observations.append(observation)
        return observation

    def record(self, city: str, temp_c: float, **kwargs) -> Observation:
        return self.add(Observation(city=city, temp_c=temp_c, **kwargs))

    def for_city(self, city: str) -> list[Observation]:
        key = city.strip().lower()
        return [o for o in self.observations if o.city.lower() == key]

    def latest(self, city: str) -> Observation | None:
        rows = self.for_city(city)
        return max(rows, key=lambda o: o.day) if rows else None

    def cities(self) -> list[str]:
        seen: dict[str, str] = {}
        for obs in self.observations:
            seen.setdefault(obs.city.lower(), obs.city)
        return sorted(seen.values())

    def forecast_summary(self, city: str) -> dict:
        rows = sorted(self.for_city(city), key=lambda o: o.day)
        if not rows:
            return {"city": city, "days": 0}
        temps = [o.temp_c for o in rows]
        rainy = sum(1 for o in rows if o.precipitation_mm > 0)
        return {
            "city": rows[0].city,
            "days": len(rows),
            "min_c": min(temps),
            "max_c": max(temps),
            "avg_c": round(sum(temps) / len(temps), 1),
            "total_precipitation_mm": round(
                sum(o.precipitation_mm for o in rows), 1
            ),
            "rainy_days": rainy,
            "warmest_day": max(rows, key=lambda o: o.temp_c).day,
            "coldest_day": min(rows, key=lambda o: o.temp_c).day,
        }

    def alerts(self) -> list[str]:
        """Flag extreme observations: heat, freezing, heavy rain,
        thunderstorms and high wind."""
        found: list[str] = []
        for obs in sorted(self.observations, key=lambda o: (o.day, o.city)):
            reasons = []
            if obs.temp_c >= 40:
                reasons.append(f"heat {obs.temp_c:.1f}°C")
            if obs.temp_c <= 0:
                reasons.append(f"freezing {obs.temp_c:.1f}°C")
            if obs.precipitation_mm >= 50:
                reasons.append(f"heavy rain {obs.precipitation_mm:.1f} mm")
            if obs.condition == "thunderstorm":
                reasons.append("thunderstorm")
            if obs.wind_kmh >= 60:
                reasons.append(f"high wind {obs.wind_kmh:.0f} km/h")
            for reason in reasons:
                found.append(f"ALERT {obs.city} {obs.day}: {reason}")
        return found

    def warmest_city(self) -> Observation | None:
        if not self.observations:
            return None
        return max(self.observations, key=lambda o: o.temp_c)

    def save(self, path: str | Path) -> None:
        data = [asdict(o) for o in self.observations]
        Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "WeatherApp":
        app = cls()
        for row in json.loads(Path(path).read_text(encoding="utf-8")):
            app.add(Observation(**row))
        return app


def dew_point_c(temp_c: float, humidity: int) -> float:
    """Magnus-formula dew point; humidity must be above zero."""
    if not 0 < humidity <= 100:
        raise ValueError("humidity must be 1-100 for dew point")
    a, b = 17.27, 237.7
    alpha = (a * temp_c) / (b + temp_c) + math.log(humidity / 100)
    return round((b * alpha) / (a - alpha), 1)


def demo() -> None:
    app = WeatherApp()
    app.record("Jaipur", 34.0, condition="clear", humidity=38,
               wind_kmh=12, day="2026-12-30")
    app.record("Jaipur", 31.5, condition="cloudy", humidity=52,
               wind_kmh=18, precipitation_mm=2.4, day="2026-12-31")
    app.record("Jaipur", 29.0, condition="rain", humidity=78,
               wind_kmh=22, precipitation_mm=11.0, day="2027-01-01")
    app.record("Delhi", 42.0, condition="clear", humidity=30,
               wind_kmh=15, day="2026-12-30")
    app.record("Noida", 18.0, condition="fog", humidity=88,
               wind_kmh=6, day="2026-12-30")
    for city in app.cities():
        print(app.latest(city).describe())
    summary = app.forecast_summary("Jaipur")
    print(
        f"Jaipur {summary['days']}-day: {summary['min_c']:.1f}-"
        f"{summary['max_c']:.1f}°C, avg {summary['avg_c']:.1f}°C, "
        f"{summary['total_precipitation_mm']:.1f} mm rain"
    )
    for alert in app.alerts():
        print(alert)


if __name__ == "__main__":
    demo()
