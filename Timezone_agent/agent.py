from typing import TypedDict
import os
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


class TimezoneState(TypedDict):
    message: str
    answer: str


def extract_city(question: str):

    prompt = f"""
Extract ONLY the city or place name from the sentence below.
The user is asking about the current time / date / day there.

Examples

Input:
What time is it in Tokyo right now

Output:
Tokyo

Input:
Mera dost New York mein hai, wahan abhi kitne baje hai

Output:
New York

Input:
current time please

Output:
NONE

If no city/place is present return ONLY NONE.

Sentence:
{question}
"""

    city = llm.invoke(prompt).content.strip()
    city = city.replace('"', "").replace("'", "")
    return city



def get_timezone_for_city(city: str):

    geo = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 1},
        timeout=8
    )
    geo = geo.json()

    if "results" not in geo:
        return None, None

    result = geo["results"][0]
    tz = result.get("timezone")
    full_name = result.get("name")
    country = result.get("country")

    if country:
        full_name = f"{full_name}, {country}"

    return tz, full_name



def get_current_time(tz: str):

    try:
        res = requests.get(
            "https://timeapi.io/api/Time/current/zone",
            params={"timeZone": tz},
            timeout=8
        )
        res.raise_for_status()
        data = res.json()

        return {
            "datetime": f"{data['date']} {data['time']}",
            "day": data.get("dayOfWeek"),
            "utc_offset": None
        }

    except Exception:
        res = requests.get(
            f"https://worldtimeapi.org/api/timezone/{tz}",
            timeout=8
        )
        res.raise_for_status()
        data = res.json()

        return {
            "datetime": data.get("datetime", "")[:19].replace("T", " "),
            "day": None,
            "utc_offset": data.get("utc_offset")
        }


def timezone_node(state: TimezoneState):

    question = state["message"]
    city = extract_city(question)

    if city.upper() == "NONE":
        return {
            "answer": "Which city do you want the current time for?"
        }

    tz, full_name = get_timezone_for_city(city)

    if not tz:
        return {
            "answer": f"❌ Couldn't find timezone info for '{city}'."
        }

    try:
        info = get_current_time(tz)
    except Exception as e:
        return {
            "answer": f"⚠️ Couldn't fetch the current time for {full_name} ({e})."
        }

    lines = [
        f"🕒 City : {full_name}",
        f"🌐 Timezone : {tz}",
        f"📅 Current time : {info['datetime']}",
    ]
    if info.get("day"):
        lines.append(f"📆 Day : {info['day']}")
    if info.get("utc_offset"):
        lines.append(f"⏱ UTC offset : {info['utc_offset']}")

    return {"answer": "\n".join(lines)}


graph = StateGraph(TimezoneState)

graph.add_node("timezone", timezone_node)
graph.add_edge(START, "timezone")
graph.add_edge("timezone", END)

timezone_agent = graph.compile()


if __name__ == "__main__":

    print("🕒 Timezone Agent — type 'exit' to quit\n")

    while True:
        user = input("You : ")
        if user.lower() == "exit":
            break

        result = timezone_agent.invoke({"message": user})
        print(result["answer"])
