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
TIMEOUT = 120 # Set a longer timeout for hotel search

#build the guest list for the hotel search
def build_guest(adult: int, child: int = None, age: int = None) -> list[dict]:
    """Build a list of guests for the hotel search."""
    guests = []

    for _ in range(adult):
        guests.append({"type": "adult"})

    if child and age:
        for _ in range(child):
            guests.append({"type": "child", "age": age})

    return guests

# Get city coordinate using open street map api
def get_city_coordinates(city: str) -> dict:
    """Get the latitude and longitude of a city using the open street map API"""
    try:
        response = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params = {
                "q": city,
                "format": "json",
                "limit": 1
            },
            headers = {
                "User-Agent": "HotelSearchAgent/1.0"
            },
            timeout = 50
        )

        if response.status_code != 200:
            return None
        results = response.json()
        if not results:
            return None
        
        best_match = results[0]
        return {
            "latitude": float(best_match["lat"]),
            "longitude": float(best_match["lon"]),
            "display_name": best_match["display_name"]
        }
    
    except Exception as e:  
        return None


@tool 
def search_hotels(
    check_in: Annotated[str, Field(description="Check-in date in YYYY-MM-DD format")],
    check_out: Annotated[str, Field(description="Check-out date in YYYY-MM-DD format")],
    adult: Annotated[int, Field(description="Number of adults")],
    child: Annotated[int, Field(description="Number of children")],
    age: Annotated[int, Field(description="Age of the children")],
    room: Annotated[int, Field(description="Number of rooms needed")],
    city: Annotated[str, Field(description="City to search for hotels")],
    max_budget: Annotated[float, Field(description="Maximum budget for the hotel stay")] = None,
    
) -> str:
    
    """
      Search for hotels based on location, check-in/check-out dates, and number of guests.
    """
    try:
        guests = build_guest(
            adult=adult,
            child=child,
            age=age
        )

        #get city coordinates
        coordinates = get_city_coordinates(city)
        if not coordinates:
            return f"Could not find coordinates for city: {city}"
        latitude = coordinates["latitude"]
        longitude = coordinates["longitude"]

        #build payload for the hotel search
        payload = {
            "data": {
                "check_in_date": check_in,
                "check_out_date": check_out,
                "location": {
                    "radius": 1,
                    "geographic_coordinates": {
                        "latitude": latitude,
                        "longitude": longitude
                    }
                },
                "rooms": room,
                "guests": guests
            }
        }

        #Search for hotels using the Duffel API
        response = requests.post(
            f"{BASE_URL}/stays/search",
            headers=Duffel_Header,
            json=payload,
            timeout=TIMEOUT
        )

        #check if the response is successful
        if not response.ok:
            return f"Failed to search for hotels: {response.status_code} - {response.text}"
        
        results = response.json()

        stay = results.get("data", {}).get("results", [])
        if not stay:
            return f"No hotels found for the specified criteria in {city}."
        print(f"Found {len(stay)} hotels in {city} for the specified criteria.")
        
        #create a summary of the hotel search results
        stay_summary = []
        
        #filter hotels based on the maximum budget if provided
        if max_budget is not None:
            stay_within_budget =[
                s for s in stay
                if float(s["cheapest_rate_total_amount"]) <= max_budget
            ] 
        
        if not stay_within_budget:
            return f"No hotels found within  the specified budget"
        
        stay = stay_within_budget

        for index, hotels in enumerate(stay[:5], start = 1):
            stay_summary.append(
                f"hotel_number: {index}, "
                f"\nsearch_id: {hotels['id']}, "
                f"\nHotel_name: {hotels['accommodation']['name']}, "
                f"\ndescription: {hotels['accommodation']['description']}"
            )

        return "\n\n".join(stay_summary)
    
    except Exception as e:
        return f"An error occurred while searching for hotels: {str(e)}"
    
@tool
def get_room_rate(
    hotel_id: Annotated[str, Field(description="The ID of the hotel to get the room rate for")],
)-> str:
    """Get the room rate for a specific hotel using the Duffel API.""" 
    try:
        response = requests.post(
            f"{BASE_URL}/stays/search_results/{hotel_id}/actions/fetch_all_rates",
            headers=Duffel_Header,
            timeout=TIMEOUT            
        )

        if not response.ok:
            return f"Failed to get room rate: {response.status_code} - {response.text}"
        results = response.json()

        accommodation = results.get("data", {}).get("accommodation", {})

        if not accommodation:
            return f"No rates found for hotel ID: {hotel_id}"
        
        rooms = accommodation.get("rooms", [])
        if not rooms:
            return f"No rates found for hotel ID: {hotel_id}"
        
        rates_summary = []

        for index, room in enumerate(rooms, start = 1):
            
           rates_summary.append(
                f"rate_number: {index}, "
                f"\nroom_name: {room['name']}, "           
            )
           rate = room.get("rates", [])
           rates_summary.append(
                f"\nrate_id: {rate[0]['id']}, "
           )


        return "\n\n".join(rates_summary)
    except Exception as e:
        return f"An error occurred while getting room rates: {str(e)}"

@tool    
def final_quote(
        rate_id: Annotated[str, Field(description="The ID of the rate to get the final quote for")],
) -> str:
    """Get the final quote to confirm if the hotel rate is still available,
      and the price is the same as the initial search."""
    try:
        response = requests.post(
            f"{BASE_URL}/stays/quotes",
            headers = Duffel_Header,
            json = {
                "data": {
                    "rate_id": rate_id
                }
            },
            timeout=TIMEOUT
        )

        if not response.ok:
            return f"Failed to get final quote: {response.status_code} - {response.text}"
        
        results = response.json()
        get_quote_id = results.get("data", {})
        quote = results.get("data", {}).get("accommodation", {})
        
        if not quote:
            return f"No quote found for rate ID: {rate_id}"

        quote_summary = []
        
        #Get quote id use in the bookings
        quote_summary.append(
            f"quote_id: {get_quote_id['id']}, "
        )
        
        #Get the quote details and return a summary
        for index, room in enumerate(quote.get("rooms", []), start = 1):
            quote_summary.append(
                f"\nquote_number: {index},"
                f"\nroom_name: {room['name']}, "
            )

            rate = room.get("rates", [])
            quote_summary.append(
                f"\nrate_id: {rate[0]['id']},"
                f"\n expire_at: {rate[0]['expires_at']},"
                f"\nrate_amount: {rate[0]['total_amount']},"
                f"\nrate_currency: {rate[0]['total_currency']}"
            )

        return "\n\n".join(quote_summary)      

    except Exception as e:
        return f"An error occurred while getting the final quote: {str(e)}"

@tool
def confirm_booking(
        qoute_id: Annotated[str, Field(description="The ID of the quote to confirm the booking for")],
        given_name: Annotated[str, Field(description="The given name of the guest")],
        family_name: Annotated[str, Field(description="The family name of the guest")],
        email: Annotated[str, Field(description="The email address of the guest")],
        phone_number: Annotated[str, Field(description="The phone number of the guest")],
        born_on: Annotated[str, Field(description="The date of birth of the guest in YYYY-MM-DD format")]  
    ) -> str:
    """Confirm the booking for a specific quota in duffel API"""
    try:
        response = requests.post(
            f"{BASE_URL}/stays/bookings",
            headers = Duffel_Header,
            json = {
                "data": {
                    "quote_id": qoute_id,
                    "guests": [
                        {
                            "given_name": given_name,
                            "family_name": family_name,
                            "born_on": born_on
                        }
                    ],
                    "email": email,
                    "stay_special_requests": "2pm early check-in required",
                    "phone_number": phone_number               
                }
            },
            timeout=TIMEOUT
        )

        if not response.ok:
            return f"Failed to confirm booking: {response.status_code} - {response.text}"
        
        results = response.json()
        booking = results.get("data", {})

        if not booking:
            return f"No booking details found for quote ID: {qoute_id}"
        
        booking_details = booking.get("accommodation", {}).get("location", {})

        if not booking_details:
            return f"No booking details found for quote ID: {qoute_id}"

        # get the booking details and return a summary
        booking_summary = []
        booking_summary.append(
            f"Here are summary"
            f"\n reference_number: {booking['reference']},"
            f"\n status: {booking['status']},"
            f"\n confirmed_at: {booking['confirmed_at']},"
            f"\n check_in_date: {booking['check_in_date']},"
            f"\n email: {booking['email']},"
            )

        return "\n\n".join(booking_summary)
        

    except Exception as e:
        return f"An error occurred while making the final booking: {str(e)}"


if __name__ == "__main__":
    print("Testing hotel search tool...")

    result = search_hotels(
        check_in="2026-05-01",
        check_out="2026-05-05",
        adult=1,
        child=0,
        age=0,
        room="1",
        city="london",
        max_budget=5000
    ) 
    print(result) 
    hotel_id = result.split("search_id: ")[1].split(",")[0].strip()
    print(f"Extracted hotel ID: {hotel_id}")

    rate_result = get_room_rate(hotel_id=hotel_id)
    print(rate_result)

    rate_id = rate_result.split("rate_id: ")[1].split(",")[0].strip()
    print(f"Extracted rate ID: {rate_id}")

    final_quote_result = final_quote(rate_id=rate_id)
    print(final_quote_result)

    quote_id = final_quote_result.split("quote_id: ")[1].split(",")[0].strip()
    print(f"Extracted quote ID: {quote_id}")

    booking_result = confirm_booking(
        qoute_id=quote_id,
        given_name="John",
        family_name="Doe",
        email="john@gmail.com",
        phone_number="+447471234567",
        born_on="1990-01-01"
    )
    print(booking_result)




    


    


    

