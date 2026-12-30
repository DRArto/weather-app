# Weather Application

Day 9 of a 99-projects series — an original, dependency-free Python
implementation of a weather application. No code copied from any reference
repository; the project list was inspiration only. Observations are supplied
by the caller, so everything runs and is tested offline with no API key.

## Features

- Record observations per city: temperature, condition, humidity, wind, rainfall
- Unit conversion (°C ↔ °F, km/h → mph) and Magnus-formula dew point
- Feels-like temperature: wind chill in the cold, heat adjustment when hot/humid
- Latest observation and city list (case-insensitive)
- Forecast summary per city: min/max/average, total rainfall, rainy days,
  warmest and coldest day
- Weather alerts for heat, freezing, heavy rain, thunderstorms and high wind
- Save/load the whole dataset as JSON

## Run

```bash
python3 weather.py
python3 -m unittest discover -s tests -v
```

Example output:

```text
Jaipur: 29.0°C (84.2°F), rain, feels like 32.0°C, humidity 78%, wind 22 km/h
Noida: 18.0°C (64.4°F), fog, feels like 18.0°C, humidity 88%, wind 6 km/h
Jaipur 3-day: 29.0-34.0°C, avg 31.5°C, 13.4 mm rain
ALERT Delhi 2026-12-30: heat 42.0°C
```

See `examples/sample_weather.json` for the JSON format.
