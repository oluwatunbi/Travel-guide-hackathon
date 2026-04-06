import os 
import logging 
import asyncio
import sys

from openai import OpenAI
from typing import Annotated
from agent_framework import Agent, Message, tool
from agent_framework.openai import OpenAIChatClient
from agent_framework.orchestrations import ConcurrentBuilder
from dotenv import load_dotenv
from rich.logging import RichHandler

# create a logger
log_handler = RichHandler( show_path = False, rich_tracebacks = True, show_level = False)
logging.basicConfig(level = logging.WARNING, handlers = [log_handler], force = True, format = "%(message)s" )
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

load_dotenv()

#Get the env varible
token = os.getenv("GITHUB_TOKEN")
endpoint = "https://models.github.ai/inference"
model_name = "openai/gpt-4o-mini"

#Create a client
Client = OpenAIChatClient(
    base_url = endpoint,
    api_key = token,
    model_id = model_name,
)

@tool 
def get_hotel(
    city: Annotated[str, Field(description = "city name, spelled out in full")],
    date: Annotated[date, ]
):
    

#Create the agents
Hotel_booker = Agent(
    name = "Hotel Booker expert",
    client = Client,
    instructions = (
        """You are a helpful assistant that specializes in booking hotels for users.
            You will get the location information from the user
            and then find the best hotels for them based on  their preferences and budget."""
    )
)

Flight_booker = Agent(
    name = "flight booker expert",
    client = Client,
    instructions = (
        """ You are a helpful assistant that specializes in booking flights for users.
            You can ask user for destinatioin and use the information to book a flight 
            consider the users budget"""
    )
)


#Build the concurrent agent
workflow = ConcurrentBuilder(participants = [Hotel_booker, Flight_booker]).build()

async def main():
    prompt = "i want to book a vacation to paris?"
    logger.info("Prompt: %s", prompt)
    result = await workflow.run(prompt)
    output = result.get_outputs()

    for conversation in output:
        messages: list[Message]  = conversation

        for index, message in enumerate(messages, start = 1):
            author = message.author_name or ("assistant" if message.role == "assistant" else "user")
            logger.info("%02d [%s]\n%s", index, author, message.text )


if __name__ == "__main__":
    if "devui" in sys.argv:
        from agent_framework.devui import serve 

        serve(entities = [workflow], port = 8105, auto_open = True)
    else:
        asyncio.run(main())


