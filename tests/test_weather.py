import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from weather import (  # noqa: E402
    Observation,
    WeatherApp,
    celsius_to_fahrenheit,
    dew_point_c,
    fahrenheit_to_celsius,
)


class TestWeather(unittest.TestCase):
    def setUp(self):
        self.app = WeatherApp()
        self.app.record("Jaipur", 34.0, condition="clear", humidity=38,
                        wind_kmh=12, day="2026-12-30")
        self.app.record("Jaipur", 29.0, condition="rain", humidity=78,
                        wind_kmh=22, precipitation_mm=11.0, day="2027-01-01")
        self.app.record("Noida", 18.0, condition="fog", humidity=88,
                        wind_kmh=6, day="2026-12-30")

    def test_unit_conversion(self):
        self.assertEqual(celsius_to_fahrenheit(0), 32)
        self.assertEqual(celsius_to_fahrenheit(100), 212)
        self.assertAlmostEqual(fahrenheit_to_celsius(98.6), 37.0, places=1)

    def test_validation(self):
        with self.assertRaises(ValueError):
            Observation(city=" ", temp_c=20)
        with self.assertRaises(ValueError):
            Observation(city="X", temp_c=20, condition="hail")
        with self.assertRaises(ValueError):
            Observation(city="X", temp_c=20, humidity=101)
        with self.assertRaises(ValueError):
            Observation(city="X", temp_c=20, wind_kmh=-1)

    def test_temp_f(self):
        obs = Observation(city="X", temp_c=25)
        self.assertEqual(obs.temp_f, 77.0)

    def test_feels_like_wind_chill(self):
        obs = Observation(city="X", temp_c=0, wind_kmh=30)
        self.assertLess(obs.feels_like_c(), 0)

    def test_feels_like_heat(self):
        obs = Observation(city="X", temp_c=34, humidity=80)
        self.assertGreater(obs.feels_like_c(), 34)

    def test_latest_and_cities(self):
        self.assertEqual(self.app.cities(), ["Jaipur", "Noida"])
        self.assertEqual(self.app.latest("jaipur").day, "2027-01-01")
        self.assertIsNone(self.app.latest("Pune"))

    def test_forecast_summary(self):
        summary = self.app.forecast_summary("Jaipur")
        self.assertEqual(summary["days"], 2)
        self.assertEqual(summary["min_c"], 29.0)
        self.assertEqual(summary["max_c"], 34.0)
        self.assertEqual(summary["rainy_days"], 1)
        self.assertEqual(summary["total_precipitation_mm"], 11.0)

    def test_empty_summary(self):
        self.assertEqual(self.app.forecast_summary("Pune")["days"], 0)

    def test_warmest_city(self):
        self.assertEqual(self.app.warmest_city().city, "Jaipur")

    def test_dew_point(self):
        self.assertAlmostEqual(dew_point_c(30, 100), 30.0, places=0)
        with self.assertRaises(ValueError):
            dew_point_c(30, 0)

    def test_alerts(self):
        app = WeatherApp()
        app.record("Delhi", 42.0, day="2026-12-30")
        app.record("Shimla", -2.0, condition="snow", day="2026-12-30")
        app.record("Mumbai", 28.0, condition="thunderstorm",
                   precipitation_mm=80.0, wind_kmh=70, day="2026-12-30")
        alerts = app.alerts()
        self.assertEqual(len(alerts), 5)
        self.assertTrue(any("heat" in a for a in alerts))
        self.assertTrue(any("freezing" in a for a in alerts))
        self.assertTrue(any("heavy rain" in a for a in alerts))

    def test_no_alerts_for_mild_weather(self):
        self.assertEqual(self.app.alerts(), [])

    def test_save_load_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "weather.json"
            self.app.save(path)
            loaded = WeatherApp.load(path)
        self.assertEqual(len(loaded.observations), 3)
        self.assertEqual(loaded.latest("Jaipur").condition, "rain")


if __name__ == "__main__":
    unittest.main()
