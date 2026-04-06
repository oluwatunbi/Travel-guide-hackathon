import os 
import logging 
import asyncio
import sys

from typing import Annotated
from agent_framework import  Message, WorkflowEvent
from agent_framework.orchestrations import HandoffBuilder, HandoffAgentUserRequest
from agents.coordinator import Coordinator
from agents.flight_agent import Flight_booker
from agents.hotel_agent import Hotel_booker
from agents.activities_agent import Activities_agent
from rich.logging import RichHandler

# create a logger
log_handler = RichHandler( show_path = False, rich_tracebacks = True, show_level = False)
logging.basicConfig(level = logging.WARNING, handlers = [log_handler], force = True, format = "%(message)s" )
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

## Using the handoff builder work flow
workflow =(
    HandoffBuilder(
        name = "Travel planning flow",
        participants=[Coordinator, Flight_booker, Hotel_booker, Activities_agent],
        
        # Termination condition
        termination_condition=lambda conversation: (
            len(conversation) > 0 and 
            any(phase in conversation[-1].text.lower() for phase in [
                "safe travels", "have a great trip",
                "good bye", "all booked"    
            ])
        )    
    )
    .with_start_agent(Coordinator)
    #Define who can handoff to who
    .add_handoff(Coordinator, [Flight_booker, Hotel_booker, Activities_agent])
    .add_handoff(Flight_booker, [Coordinator])
    .add_handoff(Hotel_booker, [Coordinator])
    .add_handoff(Activities_agent, [Coordinator])
    # HITL in default, agent wait for human between turns
    .build()
)


async def main():
    print("   ✈️  AI Travel Booking Agent")

    #start workflow with initial user message 
    events = [event async for event in workflow.run("I want to book a trip to Paris.", stream = True)]

    #process event and collect pending user requests
    pending_requests = []
    for event in events:
        print(event)
        if event.type == "request_info" and isinstance(event.data, HandoffAgentUserRequest):
            pending_requests.append(event)
            logger.info(f"Collected pending user request: {event.data}")
            request_data = event.data
            print(f"Agent {event.executor_id} is waiting for user input")
            # print agent request info and message
            for msg in request_data.agent_response.messages[-3:]:
                print(f"{msg.author_name}: {msg.text}")
    
    # interactive loop respond to requests
    while pending_requests:
        user_input = input("you: ")

        #send response to all pending requests
        responses = {req.request_id: HandoffAgentUserRequest.create_response(user_input) for req in pending_requests}
        events = [event async for event in workflow.run( stream = True, responses = responses)]

        #process new event clear old event 
        pending_requests = []
        for event in events:
            if event.type == "request_info" and isinstance(event.data, HandoffAgentUserRequest):
                pending_requests.append(event)
                logger.info(f"Collected pending user request: {event.data}")
                request_data = event.data
                # print(f"Agent {event.executor_id} is waiting for user input")
                # print agent request info and message
                for msg in request_data.agent_response.messages[-3:]:
                    print(f"Agent {msg.author_name} is waiting for user input")
                    print(f"{msg.author_name}: {msg.text}")
    

if __name__ == "__main__":
    argv = {arg.lower() for arg in sys.argv[1:]}
    use_devui = (
        "devui" in argv
        or "--devui" in argv
        or ({"dev", "ui"} <= argv)
        or ("dev-ui" in argv)
    )

    if use_devui:
        from agent_framework.devui import serve 

        serve(entities = [ workflow], port = 8105, auto_open = True)
    else:
        asyncio.run(main())