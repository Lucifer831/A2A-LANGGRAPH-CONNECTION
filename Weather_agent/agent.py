from typing import TypedDict
import os
import re
import requests

from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI

load_dotenv()

llm = ChatOpenAI(
    model="openai/gpt-4o-mini",
    api_key=os.getenv("OPENROUTER_API"),
    base_url="https://openrouter.ai/api/v1",
)


class WeatherState(TypedDict):
    message: str
    answer: str


def extract_city(question: str):

    prompt = f"""
Extract ONLY the city name from the sentence.

Examples

Input:
Weather in Delhi

Output:
Delhi

Input:
My city is Kanpur can you tell today's weather

Output:
Kanpur

Input:
Tell me today's weather in Mumbai

Output:
Mumbai

If no city is present return ONLY NONE.

Sentence:
{question}
"""

    city = llm.invoke(prompt).content.strip()

    city = city.replace('"', "")
    city = city.replace("'", "")

    return city



def get_weather(city):

    geo = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={
            "name": city,
            "count": 1
        }
    )

    geo = geo.json()

    if "results" not in geo:
        return f"❌ City '{city}' not found."

    lat = geo["results"][0]["latitude"]
    lon = geo["results"][0]["longitude"]

    weather = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": lat,
            "longitude": lon,
            "current_weather": True
        }
    )

    weather = weather.json()

    temp = weather["current_weather"]["temperature"]
    wind = weather["current_weather"]["windspeed"]
    code = weather["current_weather"]["weathercode"]

    return f"""
🌍 City : {city}

🌡 Temperature : {temp} °C

💨 Wind Speed : {wind} km/h

Weather Code : {code}
"""



def weather_node(state: WeatherState):

    question = state["message"]

    city = extract_city(question)

    if city.upper() == "NONE":
        return {
            "answer": "Please tell me your city name."
        }

    weather = get_weather(city)

    return {
        "answer": weather
    }



graph = StateGraph(WeatherState)

graph.add_node("weather", weather_node)

graph.add_edge(START, "weather")
graph.add_edge("weather", END)

weather_agent = graph.compile()



if __name__ == "__main__":

    while True:

        user = input("You : ")

        if user.lower() == "exit":
            break

        result = weather_agent.invoke(
            {
                "message": user
            }
        )

        print(result["answer"])