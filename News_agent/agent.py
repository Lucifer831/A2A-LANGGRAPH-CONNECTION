from typing import TypedDict
import os
import requests
import xml.etree.ElementTree as ET

from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI

load_dotenv()

llm = ChatOpenAI(
    model="openai/gpt-4o-mini",
    api_key=os.getenv("OPENROUTER_API"),
    base_url="https://openrouter.ai/api/v1",
)


class NewsState(TypedDict):
    message: str
    answer: str



def extract_topic(question: str):

    prompt = f"""
Extract ONLY the news topic/subject from the sentence below (a company, person,
country, sport, technology, event, etc.) that the user wants news about.

Examples

Input:
What's the latest news on Tesla

Output:
Tesla

Input:
Cricket se juda koi news hai aaj

Output:
Cricket

Input:
What's happening in the news today

Output:
NONE

Input:
Any AI news this week

Output:
AI

If no specific topic is present return ONLY NONE.

Sentence:
{question}
"""

    topic = llm.invoke(prompt).content.strip()
    topic = topic.replace('"', "").replace("'", "")
    return topic



def fetch_news(topic: str, limit: int = 5):

    if topic.upper() == "NONE":
        url = "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en"
    else:
        url = f"https://news.google.com/rss/search?q={requests.utils.quote(topic)}&hl=en-IN&gl=IN&ceid=IN:en"

    res = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
    res.raise_for_status()

    root = ET.fromstring(res.content)
    items = root.findall(".//item")[:limit]

    headlines = []
    for item in items:
        title = item.findtext("title", default="").strip()
        link = item.findtext("link", default="").strip()
        source_el = item.find("source")
        source = source_el.text.strip() if source_el is not None and source_el.text else ""

        headlines.append({
            "title": title,
            "link": link,
            "source": source
        })

    return headlines


def news_node(state: NewsState):

    question = state["message"]
    topic = extract_topic(question)

    try:
        headlines = fetch_news(topic)
    except Exception as e:
        return {
            "answer": f"⚠️ Couldn't fetch news right now ({e})."
        }

    if not headlines:
        subject = "today" if topic.upper() == "NONE" else f"'{topic}'"
        return {
            "answer": f"❌ No news found for {subject}."
        }

    heading = "📰 Top headlines" if topic.upper() == "NONE" else f"📰 News on {topic}"
    lines = [heading, ""]

    for i, h in enumerate(headlines, start=1):
        src = f" ({h['source']})" if h["source"] else ""
        lines.append(f"{i}. {h['title']}{src}\n   {h['link']}")

    return {"answer": "\n".join(lines)}


graph = StateGraph(NewsState)

graph.add_node("news", news_node)
graph.add_edge(START, "news")
graph.add_edge("news", END)

news_agent = graph.compile()


if __name__ == "__main__":

    print("📰 News Agent — type 'exit' to quit\n")

    while True:
        user = input("You : ")
        if user.lower() == "exit":
            break

        result = news_agent.invoke({"message": user})
        print(result["answer"])
