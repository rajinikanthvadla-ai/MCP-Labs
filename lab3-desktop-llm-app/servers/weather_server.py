import os
import json
import httpx
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()

API_KEY = os.getenv("WEATHER_API_KEY")
BASE_URL = "https://api.openweathermap.org/data/2.5"

mcp = FastMCP("weather-server")


@mcp.tool()
async def get_weather(city: str) -> str:
    """Get current weather for a city.

    Args:
        city: City name (e.g., 'London', 'New York', 'Mumbai')
    """
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{BASE_URL}/weather", params={
            "q": city, "appid": API_KEY, "units": "metric"
        })
        if resp.status_code == 404:
            return json.dumps({"error": f"City '{city}' not found"})
        resp.raise_for_status()
        data = resp.json()

    return json.dumps({
        "city": data["name"],
        "country": data["sys"]["country"],
        "temperature": f"{data['main']['temp']}\u00b0C",
        "feels_like": f"{data['main']['feels_like']}\u00b0C",
        "humidity": f"{data['main']['humidity']}%",
        "description": data["weather"][0]["description"],
        "wind_speed": f"{data['wind']['speed']} m/s"
    }, indent=2)


@mcp.tool()
async def get_forecast(city: str, days: int = 3) -> str:
    """Get weather forecast for a city.

    Args:
        city: City name
        days: Number of days (1-5, default: 3)
    """
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{BASE_URL}/forecast", params={
            "q": city, "appid": API_KEY, "units": "metric", "cnt": days * 8
        })
        resp.raise_for_status()
        data = resp.json()

    forecasts = []
    seen_dates = set()
    for item in data["list"]:
        date = item["dt_txt"].split(" ")[0]
        if date not in seen_dates and "12:00:00" in item["dt_txt"]:
            seen_dates.add(date)
            forecasts.append({
                "date": date,
                "temp": f"{item['main']['temp']}\u00b0C",
                "description": item["weather"][0]["description"]
            })

    return json.dumps({"city": city, "forecast": forecasts}, indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")
