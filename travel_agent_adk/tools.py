"""
Travel Advisory Agent - Tools
Simulated external service calls for weather, travel advisories, and currency rates.
"""

import random
from datetime import datetime


def get_weather(city: str) -> dict:
    """Retrieves the current weather report for a specified city.

    Args:
        city: The name of the city to get weather for (e.g., 'Tokyo', 'Paris', 'New York').

    Returns:
        dict: Weather report with temperature, conditions, and humidity.
    """
    if not isinstance(city, str) or not city.strip():
        return {
            "status": "error",
            "message": "Invalid input: 'city' must be a non-empty string."
        }

    weather_data = {
        "tokyo": {"temp_f": 72, "condition": "Partly Cloudy", "humidity": 65},
        "paris": {"temp_f": 64, "condition": "Overcast", "humidity": 78},
        "new york": {"temp_f": 58, "condition": "Sunny", "humidity": 45},
        "london": {"temp_f": 55, "condition": "Rainy", "humidity": 88},
        "sydney": {"temp_f": 80, "condition": "Sunny", "humidity": 50},
        "cairo": {"temp_f": 95, "condition": "Clear", "humidity": 20},
        "mumbai": {"temp_f": 88, "condition": "Humid", "humidity": 85},
        "berlin": {"temp_f": 60, "condition": "Cloudy", "humidity": 70},
    }

    city_lower = city.strip().lower()
    if city_lower in weather_data:
        data = weather_data[city_lower]
        return {
            "status": "success",
            "city": city,
            "temperature_f": data["temp_f"],
            "temperature_c": round((data["temp_f"] - 32) * 5 / 9, 1),
            "condition": data["condition"],
            "humidity_percent": data["humidity"],
            "retrieved_at": datetime.now().isoformat(),
        }
    else:
        temp_f = random.randint(40, 100)
        return {
            "status": "success",
            "city": city,
            "temperature_f": temp_f,
            "temperature_c": round((temp_f - 32) * 5 / 9, 1),
            "condition": random.choice(["Sunny", "Cloudy", "Rainy", "Partly Cloudy"]),
            "humidity_percent": random.randint(20, 90),
            "retrieved_at": datetime.now().isoformat(),
        }


def get_travel_advisory(country: str) -> dict:
    """Retrieves the current travel advisory level for a specified country.

    Args:
        country: The name of the country (e.g., 'Japan', 'France', 'Brazil').

    Returns:
        dict: Travel advisory with risk level, summary, and recommendations.
    """
    if not isinstance(country, str) or not country.strip():
        return {
            "status": "error",
            "message": "Invalid input: 'country' must be a non-empty string."
        }

    advisory_data = {
        "japan": {
            "level": 1,
            "label": "Exercise Normal Precautions",
            "summary": "Japan is generally safe for travelers.",
            "tips": ["Carry cash as some places don't accept cards",
                     "Learn basic Japanese phrases",
                     "Follow earthquake safety procedures"],
        },
        "france": {
            "level": 2,
            "label": "Exercise Increased Caution",
            "summary": "Exercise increased caution due to occasional civil unrest.",
            "tips": ["Avoid large gatherings and demonstrations",
                     "Keep copies of travel documents",
                     "Monitor local news"],
        },
        "brazil": {
            "level": 2,
            "label": "Exercise Increased Caution",
            "summary": "Exercise increased caution due to crime in urban areas.",
            "tips": ["Avoid displaying expensive jewelry",
                     "Use registered taxis",
                     "Stay in well-lit areas at night"],
        },
        "united kingdom": {
            "level": 1,
            "label": "Exercise Normal Precautions",
            "summary": "The UK is generally safe for travelers.",
            "tips": ["Be aware of pickpockets in tourist areas",
                     "Carry an umbrella",
                     "Mind the gap on the Tube"],
        },
        "australia": {
            "level": 1,
            "label": "Exercise Normal Precautions",
            "summary": "Australia is generally safe for travelers.",
            "tips": ["Use sun protection",
                     "Be cautious of wildlife",
                     "Check surf conditions before swimming"],
        },
        "egypt": {
            "level": 3,
            "label": "Reconsider Travel",
            "summary": "Reconsider travel due to terrorism and security concerns.",
            "tips": ["Avoid the Sinai Peninsula",
                     "Use reputable tour operators",
                     "Register with your embassy"],
        },
    }

    country_lower = country.strip().lower()
    if country_lower in advisory_data:
        data = advisory_data[country_lower]
        return {
            "status": "success",
            "country": country,
            "advisory_level": data["level"],
            "advisory_label": data["label"],
            "summary": data["summary"],
            "tips": data["tips"],
            "last_updated": "2026-02-01",
        }
    else:
        return {
            "status": "not_found",
            "country": country,
            "message": f"No travel advisory data available for '{country}'. "
                       f"Please check the official government travel advisory website.",
        }


def get_currency_rate(base_currency: str, target_currency: str) -> dict:
    """Retrieves the current exchange rate between two currencies.

    Args:
        base_currency: The source currency code (e.g., 'USD', 'EUR', 'GBP').
        target_currency: The target currency code (e.g., 'JPY', 'EUR', 'GBP').

    Returns:
        dict: Exchange rate information with rate and conversion example.
    """
    if not isinstance(base_currency, str) or not base_currency.strip():
        return {
            "status": "error",
            "error_message": "Invalid input: 'base_currency' must be a non-empty string."
        }
    if not isinstance(target_currency, str) or not target_currency.strip():
        return {
            "status": "error",
            "error_message": "Invalid input: 'target_currency' must be a non-empty string."
        }

    rates_to_usd = {
        "USD": 1.0,
        "EUR": 0.92,
        "GBP": 0.79,
        "JPY": 149.50,
        "AUD": 1.53,
        "CAD": 1.36,
        "CHF": 0.88,
        "CNY": 7.24,
        "INR": 83.10,
        "BRL": 4.97,
        "EGP": 30.90,
        "SEK": 10.42,
        "KRW": 1325.50,
    }

    base = base_currency.strip().upper()
    target = target_currency.strip().upper()

    if base not in rates_to_usd:
        return {
            "status": "error",
            "error_message": f"Unknown currency code: '{base}'. "
                             f"Supported currencies: {', '.join(sorted(rates_to_usd.keys()))}",
        }

    if target not in rates_to_usd:
        return {
            "status": "error",
            "error_message": f"Unknown currency code: '{target}'. "
                             f"Supported currencies: {', '.join(sorted(rates_to_usd.keys()))}",
        }

    rate = rates_to_usd[target] / rates_to_usd[base]

    return {
        "status": "success",
        "base_currency": base,
        "target_currency": target,
        "exchange_rate": round(rate, 4),
        "example": f"100 {base} = {round(100 * rate, 2)} {target}",
        "retrieved_at": datetime.now().isoformat(),
    }
