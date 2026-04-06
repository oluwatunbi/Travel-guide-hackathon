
import requests
import sys
from pathlib import Path
from typing import Annotated

from agent_framework import tool
from pydantic import Field

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import Duffel_Header

BASE_URL = "https://api.duffel.com"
TIMEOUT = 130  # Duffel recommends at least 130 seconds for offer requests.

#build the passager details for the booking request
def build_passenger(
        adult: int,
        children_ages: list[int] = None
) -> list[dict]:
    """Build passenger list fit into Duffel doc"""
    children_ages = children_ages or []

    passengers = []
    # Add adults
    for _ in range(adult):
        passengers.append({"type": "adult"})

    #Add children
    for age in children_ages: 
        passengers.append({"age": age})
        
    return passengers

def build_slice(
        origin: str,
        destination: str,
        departure_date: str,
        return_date: str = None
)-> list[dict]:
    """Build slice one way or round trip"""
    slices = [
        {
            "origin": origin, 
            "destination": destination,
            "departure_date": departure_date 
        }
    ]

    if return_date:
        slices.append(
            {
                "origin": destination, 
                "destination": origin,
                "departure_date": return_date
            }
        )

    return slices
    
@tool
def search_flights(
    origin: Annotated[str, Field(description="IATA code of origin airport e.g LHR")],
    destination: Annotated[str, Field(description="IATA code of destination airport e.g JFK")],
    departure_date: Annotated[str, Field(description="Departure date YYYY-MM-DD e.g 2026-06-01")],
    adults: Annotated[int, Field(description="Number of adult passengers")],
    max_budget: Annotated[float, Field(description="Maximum budget in USD")],
    return_date: Annotated[str, Field(description="Return date YYYY-MM-DD e.g 2026-06-10")] = None,\
    children_ages: Annotated[list[int], Field(description="A list of ages of the child passengers less than 18", default=list)] = None,
    cabin_class: Annotated[str, Field(description="The cabin class for the flight e.g economy, business, first")] = "economy",
) -> str:
    """Step 1 Create offer request and get available flights """
    try:
        # build the payload 
        slices = build_slice(
            origin=origin,
            destination=destination,
            departure_date=departure_date,
            return_date=return_date
        )

        passengers = build_passenger(
            adult=adults,
            children_ages=children_ages
        )

        payload = {
            "data": {
                "slices": slices,
                "passengers": passengers,
                "cabin_class": cabin_class
            }
        }

        #post the offer request
        response = requests.post(
            f"{BASE_URL}/air/offer_requests?return_offers=true",
            headers=Duffel_Header,
            json=payload,
            timeout=TIMEOUT
        )
        #check if request was successful
        if not response.ok:
            return f"Search failed ({response.status_code}): {response.text}"
        
        body = response.json()
        
        offer = body.get("data", {}).get("offers", [])

        if not offer:
            return "No offers found for the given search criteria."
        
        #create a list of offers
        offer_list = []

        # filter for max budget 
        if max_budget:
            offer = [
                o for o in offer
                if float(o["total_amount"]) <= max_budget    
            ]

        if not offer:
            return f"No offer found within the budget range"
        # format the offer for output
        trip_type = "Round Trip" if return_date else "One Way"
        
    
        # get first 3 offer details for output
        for i, offer in enumerate(offer[:3], 1):
            filter = offer["slices"][0]["segments"][0]
            # get the passengers id  and other info for booking
            for pass_index, passenger in enumerate(offer.get("passengers", []), 1):
                    
                offer_list.append(
                    
                        f"passenger_index: {pass_index},"
                        f"\npassenger_id: {passenger['id']},"
                        f"\ntype: {passenger['type']},"
                        f"\nage: {passenger.get('age', 'N/A')}"
                    
                )
                
            offer_list.append(
                f"offer {i} : {trip_type}"
                f"\noffer_id: {offer['id']}"
                f"\nAirline: {filter['operating_carrier']['name']}"
                f"\nDate: {filter['departing_at'][:10]}"
                f"\nAirport: {filter['origin']['iata_code']}"
                f"\nDeparture: {filter['departing_at']}"
                f"\nAirport: {filter['destination']['iata_code']}"
                f"\nDate: {filter['arriving_at'][:10]}"
                f"\nArrival: {filter['arriving_at']}"
                f"\nflight duration: {filter['duration']} minutes"
                f"\ncabin class: {offer['slices'][0]['segments'][0]['passengers'][0]['cabin_class']}"
                f"\nTotal amount: {offer['total_amount']} {offer['total_currency']}"
            )
 
        if return_date:
            seg = offer["slices"][1]["segments"][0]
            offer_list.append(
                f"\nReturn flight details"
                f"\nAirline: {seg['operating_carrier']['name']}"
                f"\nDate: {seg['departing_at'][:10]}"
                f"\nAirport: {seg['origin']['iata_code']}"
                f"\nDeparture: {seg['departing_at']}"
                f"\nAirport: {seg['destination']['iata_code']}"
                f"\nDate: {seg['arriving_at'][:10]}"
                f"\nArrival: {seg['arriving_at']}"
                f"\nflight duration: {seg['duration']} minutes"
                f"\ncabin class: {offer['slices'][1]['segments'][0]['passengers'][0]['cabin_class']}"
            )

        return "\n\n".join(offer_list)
    except Exception as e:
        return f"An error occurred while searching for flights: {str(e)}"
    


@tool
def book_flight(
        offer_id: Annotated[str, Field(description="The ID of the offer to book")],
        identifier: Annotated[str, Field(description="A unique identifier for the booking gotten from the search results in the offer_list dict e.g passenger_id")],
        amount: Annotated[float, Field(description="The total amount to be paid for the booking")],
        currency: Annotated[str, Field(description="The currency of the amount e.g USD")],
        first_name: Annotated[str, Field(description="Passenger's first name")],
        last_name: Annotated[str, Field(description="Passenger's last name")],
        title: Annotated[str, Field(description="Passenger's title e.g Mr, Mrs, Miss")],
        gender: Annotated[str, Field(description="Passenger's gender")],
        email: Annotated[str, Field(description="Passenger's email address")],
        phone_number: Annotated[str, Field(description="Passenger's phone number in E.164 format e.g +442079460958")],
        date_of_birth: Annotated[str, Field(description="Passenger's date of birth YYYY-MM-DD")],
        passport_number: Annotated[str, Field(description="Passenger's passport number")],
        expires_on: Annotated[str, Field(description="Passenger's passport expiry date YYYY-MM-DD")],
        issuing_country_code: Annotated[str, Field(description="Passenger's passport issuing country (2-letter ISO code) e.g GB")],
        adult: Annotated[int, Field(description="Number of adult passengers")],
        children: Annotated[int, Field(description="Number of child passengers")],
    ):
        try:
            #If more than one passenger, booking will need all their details
            passenger = []
            for _ in range(adult):
                passenger.append(
                    {
                        "given_name": first_name,
                        "family_name": last_name,
                        "title": title,
                        "gender": gender,
                        "email": email,
                        "phone_number": phone_number,
                        "born_on": date_of_birth,
                        "id": identifier,
                        "identity_documents": [
                            {
                                "type": "passport",
                                "unique_identifier": passport_number,
                                "expires_on": expires_on,
                                "issuing_country_code": issuing_country_code
                            }
                        ]
                    }
                ) 

            for _ in range(children):
                passenger.append(
                    {
                        "given_name": first_name,
                        "family_name": last_name,
                        "title": title,
                        "gender": gender,
                        "identifier": identifier,
                        "born_on": date_of_birth,
                    }
                )

            #build the booking payload
            payload = {
                "data": {
                    "selected_offers": [offer_id],
                    "type": "instant",
                    "payments": [
                        {
                            "type": "balance",
                            "amount": amount,
                            "currency": currency
                        }
                    ],
                    "passengers": passenger
                }
            }

            #post the booking request
            response = requests.post(
                f"{BASE_URL}/air/orders",
                headers=Duffel_Header,
                json=payload,
                timeout=TIMEOUT
            )

            #check if booking was successful
            if not response.ok:
                return f"Booking failed ({response.status_code}): {response.text}"
            
            body = response.json()
            order = body.get("data", {})
        
            if not order:
                return "Booking failed: No order data returned from API."
        
            # format the booking details for output
            def extract_details(order: Annotated[dict, Field(description="Order details")])-> dict:
                """Extract relevant details from the order for output"""
                passengers = []
                flight = []

                for slice_index, slice in enumerate(order.get("slices", []), start=1):
                    for segment_index, segments in enumerate(slice.get("segments", []), start=1):

                        flight.append({
                            "Slice": slice_index,
                            "Segment": segment_index,

                            "Route": f"{segments['origin']['city_name']} to {segments['destination']['city_name']}",
                            "Airport": segments["origin"]["name"],
                            "Arrival": segments["arriving_at"],
                            "Departure": segments["departing_at"],
                            "Airline": segments["operating_carrier"]["name"],
                            "Flight duration": segments["duration"],
                            "Cabin class": segments["passengers"][0]["cabin_class"],
                            "Checked baggage": segments["passengers"][0].get("checked_baggage", "N/A"),
                            "Origin_terminal": segments["origin_terminal"],
                            "Destination_terminal": segments["destination_terminal"] 
                        })

                for passenger_index, passenger in enumerate(order.get("passengers", []), start=1):
                    passengers.append({
                        "Passenger": passenger_index,
                        "Family name": passenger["family_name"],
                        "Given name": passenger["given_name"],
                        "Gender": passenger["gender"],
                        "Title": passenger["title"],
                        "Email": passenger["email"],
                        "Phone number": passenger.get("phone_number", "N/A"),
                        "Date of birth": passenger["born_on"],
                        })
                    

                return {
                    "booking message":f"✅ Flight Booked Successfully!\n",
                    "Order ID": order.get("id"),
                    "Total amount": f"{order.get('total_amount')} {order.get('total_currency')}",
                    "Status": order.get("status"),
                    "Passengers": passengers,
                    "Flights": flight
                }
            
            extract = extract_details(order)
            return extract

            # Your booking logic here
        
        except Exception as e:
            return f"An error occurred while booking the flight: {str(e)}"
    
if __name__ == "__main__":
    print("Testing flight search tool...")

result = search_flights(
        origin="LHR",
        destination="JFK",
        departure_date="2026-06-01",
        return_date="2026-06-10",
        adults=2,
        children_ages=[1, 6],
        cabin_class="economy",
        max_budget=4000.00
    )
print(result)
