# Required Install Packages:
# pip install requests

import os
import requests
import json
import logging
import time
from pathlib import Path
from typing import Optional, Dict


# Configure basic logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


class WeatherAPI:
    """Handles all weather API interactions with caching and error handling"""

    def __init__(
        self,
        api_key: str = "8d324dfc2ef8b871228947a22a03144d",
        base_url: str = "https://api.openweathermap.org/data/2.5",
        cache_duration: int = 600  # 10 minutes
    ):
        self.api_key = api_key or os.getenv("OPENWEATHER_API_KEY")

        if not self.api_key:
            raise ValueError("API key must be provided or set as OPENWEATHER_API_KEY")

        self.base_url = base_url
        self.cache_duration = cache_duration
        self.cache_dir = Path("data/cache")
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    # ---------------------------
    # Cache Handling
    # ---------------------------

    def _get_cached_data(self, cache_key: str) -> Optional[Dict]:
        """Retrieve cached data if valid"""
        cache_file = self.cache_dir / f"{cache_key}.json"

        if cache_file.exists():
            cache_time = cache_file.stat().st_mtime
            if time.time() - cache_time < self.cache_duration:
                try:
                    with cache_file.open("r") as f:
                        logging.info("Returning cached data")
                        return json.load(f)
                except Exception as e:
                    logging.warning(f"Cache read error: {e}")

        return None

    def _save_to_cache(self, cache_key: str, data: Dict) -> None:
        """Save data to cache"""
        cache_file = self.cache_dir / f"{cache_key}.json"
        try:
            with cache_file.open("w") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logging.warning(f"Cache save error: {e}")

    # ---------------------------
    # API Request Handling
    # ---------------------------

    def _make_request(self, endpoint: str, params: Dict) -> Optional[Dict]:
        """Make API request with proper error handling"""

        request_params = {
            **params,
            "appid": self.api_key,
            "units": "metric"
        }

        try:
            response = requests.get(
                f"{self.base_url}/{endpoint}",
                params=request_params,
                timeout=10
            )

            response.raise_for_status()
            return response.json()

        except requests.exceptions.HTTPError as e:
            if response.status_code == 401:
                logging.error("Invalid API key")
            elif response.status_code == 404:
                logging.error("City not found")
            elif response.status_code == 429:
                logging.error("API rate limit exceeded")
            else:
                logging.error(f"HTTP error: {e}")

        except requests.exceptions.Timeout:
            logging.error("Request timed out")

        except requests.exceptions.ConnectionError:
            logging.error("Network connection error")

        except Exception as e:
            logging.error(f"Unexpected error: {e}")

        return None

    # ---------------------------
    # Public Methods
    # ---------------------------

    def get_current_weather(self, city: str) -> Optional[Dict]:
        """Get current weather for a city"""

        cache_key = f"current_{city.lower()}"

        # Check cache first
        cached_data = self._get_cached_data(cache_key)
        if cached_data:
            return cached_data

        # Fetch from API
        data = self._make_request("weather", {"q": city})

        if data:
            self._save_to_cache(cache_key, data)

        return data