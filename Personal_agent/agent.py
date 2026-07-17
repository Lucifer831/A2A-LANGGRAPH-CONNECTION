from typing import TypedDict
import os
import requests

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END



load_dotenv()

link = os.getenv("OPENROUTER_API")

WEATHER_AGENT_URL = os.getenv("WEATHER_AGENT_URL", "http://localhost:8001/chat")
TIMEZONE_AGENT_URL = os.getenv("TIMEZONE_AGENT_URL", "http://localhost:8002/chat")
NEWS_AGENT_URL = os.getenv("NEWS_AGENT_URL", "http://localhost:8003/chat")



llm = ChatOpenAI(
    model="openai/gpt-4o-mini",
    api_key=link,
    base_url="https://openrouter.ai/api/v1",
)



class AgentState(TypedDict):
    message: str
    intent: str
    answer: str


def classify_intent(state: AgentState):

    prompt = f"""You are a router for a multi-agent system.
Decide which agent should handle this message.

Reply with EXACTLY one word: WEATHER, TIMEZONE, NEWS, or GENERAL

WEATHER -> the message is about weather, temperature, rain, forecast, wind, climate, or a city's conditions.
TIMEZONE -> the message asks what time/date/day it is somewhere (a city, country, or timezone).
NEWS -> the message asks for news, headlines, current events, or what's happening about some topic.
GENERAL -> anything else (chit-chat, questions, coding, tasks, etc.)

Message:
{state["message"]}

Answer:"""

    result = llm.invoke(prompt).content.strip().upper()

    if "WEATHER" in result:
        intent = "weather"
    elif "TIMEZONE" in result or "TIME" in result:
        intent = "timezone"
    elif "NEWS" in result:
        intent = "news"
    else:
        intent = "general"

    return {"intent": intent}


def route_intent(state: AgentState):
    return state["intent"]



def answer_general(state: AgentState):

    response = llm.invoke(state["message"])

    return {
        "answer": response.content
    }


def answer_weather(state: AgentState):

    try:
        response = requests.post(
            WEATHER_AGENT_URL,
            json={"message": state["message"]},
            timeout=15
        )
        response.raise_for_status()
        data = response.json()

        return {
            "answer": data["answer"]
        }

    except Exception as e:
        return {
            "answer": f"⚠️ Weather Agent is not reachable ({e}). "
                       f"Make sure it's running on port 8001."
        }



def answer_timezone(state: AgentState):

    try:
        response = requests.post(
            TIMEZONE_AGENT_URL,
            json={"message": state["message"]},
            timeout=15
        )
        response.raise_for_status()
        data = response.json()

        return {
            "answer": data["answer"]
        }

    except Exception as e:
        return {
            "answer": f"⚠️ Timezone Agent is not reachable ({e}). "
                       f"Make sure it's running on port 8002."
        }


def answer_news(state: AgentState):

    try:
        response = requests.post(
            NEWS_AGENT_URL,
            json={"message": state["message"]},
            timeout=15
        )
        response.raise_for_status()
        data = response.json()

        return {
            "answer": data["answer"]
        }

    except Exception as e:
        return {
            "answer": f"⚠️ News Agent is not reachable ({e}). "
                       f"Make sure it's running on port 8003."
        }

graph = StateGraph(AgentState)

graph.add_node("classify", classify_intent)
graph.add_node("general", answer_general)
graph.add_node("weather", answer_weather)
graph.add_node("timezone", answer_timezone)
graph.add_node("news", answer_news)

graph.add_edge(START, "classify")

graph.add_conditional_edges(
    "classify",
    route_intent,
    {
        "general": "general",
        "weather": "weather",
        "timezone": "timezone",
        "news": "news",
    },
)

graph.add_edge("general", END)
graph.add_edge("weather", END)
graph.add_edge("timezone", END)
graph.add_edge("news", END)

personal_agent = graph.compile()



if __name__ == "__main__":

    print("🤖 Personal Agent (A2A orchestrator) — type 'exit' to quit\n")

    while True:

        user = input("You : ")

        if user.lower() == "exit":
            break

        result = personal_agent.invoke(
            {
                "message": user
            }
        )

        print(f"[{result['intent'].upper()}] :", result["answer"], "\n")
