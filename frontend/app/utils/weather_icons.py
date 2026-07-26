from typing import Set

VALID_ICONS: Set[str] = {
    "01d", "01n", "02d", "02n", "03d", "03n", "04d", "04n",
    "09d", "09n", "10d", "10n", "11d", "11n", "13d", "13n", "50d", "50n"
}

def get_weather_icon_url(icon_code: str) -> str:
    """
    Builds the official OpenWeather icon URL from a given code.
    Validates the icon code and falls back to a default placeholder ('01d') if invalid.
    """
    # Clean code input
    clean_code = str(icon_code).strip().lower()
    
    if clean_code not in VALID_ICONS:
        clean_code = "01d"
        
    return f"https://openweathermap.org/img/wn/{clean_code}@2x.png"
