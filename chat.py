import os
from openai import OpenAI

token = os.getenv("GITHUB_TOKEN")
endpoint = "https://models.github.ai/inference"
model_name = "openai/gpt-4o-mini"

client = OpenAI(
    base_url=endpoint,
    api_key=token,
)

response = client.chat.completions.create(
    messages=[
        {
            "role": "system",
            "content": "You are a helpful assistant.",
        },
        {
            "role": "user",
            "content": "What is the capital of France?",
        }
    ],
    temperature=1.0,
    top_p=1.0,
    max_tokens=1000,
    model=model_name
)

print(response.choices[0].message.content)

orders = book_flight(
        offer_id= selected_offer,
        amount=amount_offer,
        currency=currency_offer,
        first_name="John",
        last_name="Doe",
        gender="m",
        phone_number="+442079460958",
        email="john.doe@example.com",
        date_of_birth="1980-01-01",
        passport_number="123456789",
        expires_on="2030-01-01",
        issuing_country_code="GB",
        identifier=passenger_id,
        title="Mr"
    )


print(orders)

result = search_flights(
        origin="LHR",
        destination="JFK",
        departure_date="2026-06-01",
        return_date="2026-06-10",
        adults=1,
        cabin_class="economy",
        max_budget=4000.00
    )
result_list = []
result_list.append(result.split("\n"))

selected_offer = result_list[0][1].split(": ")[1]
amount_offer = result_list[0][12].split(": ")[1].split(" ")[0]
currency_offer = result_list[0][12].split(": ")[1].split(" ")[1]
passenger_id = result_list[0][10].split(": ")[1]
