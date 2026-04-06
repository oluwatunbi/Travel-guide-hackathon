import requests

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
        print(data)
        
        if data:
            return {"lat": data[0]["lat"], "lon": data[0]["lon"]}
        else:
            return None
    except Exception as e:
        print(f"An error occurred while fetching coordinates: {str(e)}")
        return None
    
if __name__ == "__main__":
    city = "Paris"
    coordinates = get_coordinates(city)
    if coordinates:
        print(f"Coordinates of {city}: {coordinates}")
    else:
        print(f"Could not fetch coordinates for {city}.")