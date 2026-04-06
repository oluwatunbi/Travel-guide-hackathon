import requests
import sys
import json
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import Duffel_Header
from typing import Annotated
from agent_framework import Agent, tool
from pydantic import Field

BASE_URL = "https://api.duffel.com"


def _extract_error_message(response: requests.Response) -> str:
    """Return a readable API error message from JSON or plain-text responses."""
    try:
        payload = response.json()
        if isinstance(payload, dict):
            errors = payload.get("errors")
            if isinstance(errors, list) and errors:
                first = errors[0]
                if isinstance(first, dict):
                    title = first.get("title", "")
                    message = first.get("message", "")
                    detail = first.get("detail", "")
                    parts = [p for p in [title, message, detail] if p]
                    if parts:
                        return " - ".join(parts)
            message = payload.get("message")
            if isinstance(message, str) and message:
                return message
        return json.dumps(payload)
    except Exception:
        return response.text.strip() or "No error details returned by API"

def get_coordinates(city: str) -> dict | None:
    """Get the coordinates of a city using the OpenStreetMap Nominatim API."""
    try:
        response = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": city, "format": "json","limit": 1},
            headers = {"User-Agent": "TravelGuideApp/1.0"}
        )
        response.raise_for_status()
        data = response.json()

        if data:
            return {"lat": data[0]["lat"], "lon": data[0]["lon"]}
        else:
            return None
    except Exception as e:
        print(f"An error occurred while fetching coordinates: {str(e)}")
        return None

@tool
def search_hotels(
        city: Annotated[str, Field(description = "The city where the hotel is located e.g New York")],
        check_in_date: Annotated[str, Field(description = "The check-in date for the hotel in YYYY-MM-DD format")],
        check_out_date: Annotated[str, Field(description = "The check-out date for the hotel in YYYY-MM-DD format")],
        adults: Annotated[int, Field(description = "The number of adult guests")],
        children_ages: Annotated[list[int], Field(description = "A list of ages of the child guests less than 18", default=list)] ,
        max_budget: Annotated[float, Field(description = "The maximum budget for the hotel stay in USD")],
        free_cancellation_only: Annotated[bool, Field(description = "only show hotels that offer free cancellation")] = False,
        room: Annotated[int, Field(description = "The number of rooms required")] = 1,
   )-> str:
    """Search hotels via duffel API"""
    try:
        auth_header = Duffel_Header.get("Authorization", "")
        if not auth_header or auth_header.strip().lower() in {"bearer", "bearer none"}:
            return "Duffel API token is missing. Set Duffel_Token in your .env file and try again."

        """Convert the city name to coordinates"""
        print(f"Getting coordinates for {city}...")
        coordination = get_coordinates(city)
        if not coordination:
            return f"Could not fetch coordinates for {city}. Please check the city name and try again."
        
        """build a guest list based on the number of adults and rooms required"""
        guests = [{"type": "adult"} for _ in range(adults)]
        for age in children_ages:
            guests.append({"type": "child", "age": age})
        
        # Build payload — only fields accepted by Duffel Stays API.
        # max_budget and free_cancellation are not API fields; they are
        # applied as client-side filters on the results below.
        payload = {
            "data": {
                "rooms": room,
                "check_in_date": check_in_date,
                "check_out_date": check_out_date,
                "guests": guests,
                "location": {
                    "radius": 5,
                    "geographic_coordinates": {
                        "longitude": float(coordination["lon"]),
                        "latitude": float(coordination["lat"])
                    }
                }
            }
        }

        #Call the duffel API to search for hotels
        response = requests.post(f"{BASE_URL}/stays/search", 
                                 headers=Duffel_Header, 
                                 json=payload,
                                 timeout=30)
        
        #parse result
        if response.ok:
            data = response.json()
            hotels = data.get("data", {}).get("results", [])

            # Apply client-side filters
            if max_budget:
                hotels = [
                    h for h in hotels
                    if float(h.get("cheapest_rate_total_amount", max_budget + 1)) <= max_budget
                ]
            if free_cancellation_only:
                hotels = [h for h in hotels if h.get("free_cancellation", False)]

            if not hotels:
                return f"No hotels found in {city} matching your filters."

            lines = [f"Found {len(hotels)} hotels in {city}:", "-" * 40]
            for h in hotels[:5]:
                lines.append(
                    "\n".join([
                        f"Hotel     : {h.get('name', 'N/A')}",
                        f"Rating    : {h.get('rating', 'N/A')}",
                        f"Price     : {h.get('cheapest_rate_total_amount', 'N/A')} {h.get('cheapest_rate_currency', '')}",
                        f"Cancel    : {'Free' if h.get('free_cancellation') else 'Non-refundable'}",
                        "-" * 40,
                    ])
                )
            return "\n".join(lines)
        else:
            api_error = _extract_error_message(response)
            if response.status_code == 401:
                return (
                    "Failed to fetch hotels: unauthorized (401). "
                    "Check that Duffel_Token is valid and matches the correct environment (test vs live). "
                    f"API details: {api_error}"
                )
            if response.status_code == 403:
                return (
                    "Failed to fetch hotels: forbidden (403). "
                    "Your API key is authenticated but does not have permission for this endpoint "
                    "(often missing Stays API access or using the wrong account/environment). "
                    f"API details: {api_error}"
                )
            return (
                f"Failed to fetch hotels for {city}. "
                f"Duffel returned {response.status_code}: {api_error}"
            )
    
    except Exception as e:
        print(f"An error occurred while searching for hotels: {str(e)}")
        return f"An error occurred while searching for hotels: {str(e)}"
    
if __name__ == "__main__":
    result = search_hotels(
        city = "Paris",
        check_in_date = "2024-10-01",
        check_out_date = "2024-10-05",
        adults = 2,
        children_ages = [5, 8],
        max_budget = 500,
        free_cancellation_only = True,
        room = 1
    )
    print(result)







                        

      
