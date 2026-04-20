from agent_framework import Agent
from config import Client
from tools.hotel_tools import search_hotels, get_room_rate, final_quote, confirm_booking 

Hotel_booker = Agent(
    name="Hotel_booker",
    client=Client,
    instructions=(
        """You are a hotel booking specialist.
        
        Follow the exact order never skip steps, 
        book for hotel for to stay using the available tools
        ensure that all information is collected before booking,
        also wait for confirmation before booking:
        1. Use the search_hotel tools to get the hotels available, ensure all payload information
           are filled.   
        2. Return the search results, allow the user the choose one from the five options of hotels 
           available.
        3. Use the hotel_id of the option user used to get room rate, displaying all available rooms.
        4. Allow user to choose from the rooms displayed
        5. Use the rate_id to get the final quote ensure to use the expire_at to know if the rate is still available

        6. If the rate is still valid then book for the user with confirmed bookings 
        7. Ensure all the data for the confirmed booking are availalble 
            
        8. Confirm booking then handoff_to_Jane        
        """
    ),

    tools = [search_hotels, get_room_rate, final_quote, confirm_booking]

)
