import os 
from dotenv import load_dotenv
from agent_framework.openai import OpenAIChatClient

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

Duffel_Header = {
    "Authorization": f"Bearer {os.getenv('Duffel_Token')}",
    "Duffel-Version": "v2",
    "Content-Type": "application/json",
    "Accept": "application/json",
    "Accept-Encoding": "gzip",
}