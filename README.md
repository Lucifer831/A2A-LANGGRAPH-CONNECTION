# MultiAgent A2A

Chaar agents ka local A2A (agent-to-agent) network:

- **Personal Agent** (port `8000`) — orchestrator. Har message ko LLM se classify karta hai (`WEATHER`, `TIMEZONE`, `NEWS`, ya `GENERAL`), phir khud jawab deta hai ya sahi agent ko HTTP call karke uska jawab forward karta hai.
- **Weather Agent** (port `8001`) — city ka naam nikalta hai aur Open-Meteo (free, no API key) se live weather laata hai.
- **Timezone Agent** (port `8002`) — city ka naam nikalta hai, Open-Meteo geocoding se uski IANA timezone nikalta hai, phir timeapi.io (free, no key; worldtimeapi.org fallback) se current date/time/day laata hai.
- **News Agent** (port `8003`) — message se topic nikalta hai (company, person, event, etc.) aur Google News RSS (free, no key) se us topic ki ya top headlines laata hai.
- **Frontend** (`frontend/index.html`) — chaaro agents se chat karne ka simple dark-themed UI, jisme dikhta hai ki message kis agent ne handle kiya (network map animate hota hai, ab 4 nodes ke saath).

Sab kuch free hai — sirf ek hi paid-ish cheez hai: **OpenRouter API key** (already `.env` files me daali hui hai, `openai/gpt-4o-mini` model use ho raha hai jo OpenRouter par sasta hai).

## Kya fix/complete kiya

1. **Bug fix**: pehle weather-routing sirf CLI ke `input()` loop me thi (`if "weather" in user.lower()`), API ke andar kabhi trigger hi nahi hoti thi — matlab `/chat` endpoint call karne par Weather Agent kabhi call hi nahi hota tha. Ab routing khud LangGraph ke andar ek `classify` node me hai (LLM decide karta hai), isliye CLI aur API dono same tarike se kaam karte hain.
2. **CORS** add kiya `Personal_agent/api.py` me, taaki browser se seedha `fetch()` call ho sake.
3. Dono agents ke `api.py` me `uvicorn.run(...)` add kiya, taaki `python api.py` se bhi direct chala sako.
4. Naya **frontend** bana diya — koi paid service nahi, sirf plain HTML/CSS/JS.
5. **News Agent wire kiya**: `News_agent` folder pehle se tha (agent.py + api.py complete tha, port 8003), lekin `Personal_agent/agent.py` ke LangGraph me sirf `classify_intent` NEWS intent detect karta tha — koi `news` node ya edge graph me add hi nahi tha, isliye NEWS route hote hi crash ho jaata (`KeyError`/routing error). Ab `answer_news` node add kiya, `graph.add_node("news", ...)`, conditional edge me `"news": "news"` mapping, aur `graph.add_edge("news", END)` — News Agent ab poori tarah orchestrator se connected hai.
6. **Frontend me 4th node** (`NEWS`, pink/rose color) add kiya — network map, wires, chat bubble tagging sab News Agent ke liye bhi kaam karte hain ab.

## Run kaise kare

Paanch terminal chahiye (4 agents + frontend). Pehli baar dependencies install karo:

```bash
cd /Users/adityapandit/Desktop/MultiAgent-A2A
source venv/bin/activate   # existing venv use karo
pip install -r Weather_agent/requirement.txt
pip install -r Timezone_agent/requirement.txt
pip install -r News_agent/requirement.txt
pip install -r Personal_agent/requirment.txt
```

**Terminal 1 — Weather Agent (pehle isse start karo):**
```bash
cd Weather_agent
uvicorn api:app --reload --port 8001
```

**Terminal 2 — Timezone Agent:**
```bash
cd Timezone_agent
uvicorn api:app --reload --port 8002
```

**Terminal 3 — News Agent:**
```bash
cd News_agent
uvicorn api:app --reload --port 8003
```

**Terminal 4 — Personal Agent (orchestrator, isse sabse aakhir me start karo):**
```bash
cd Personal_agent
uvicorn api:app --reload --port 8000
```

**Terminal 5 — Frontend:**
```bash
cd frontend
python3 -m http.server 5500
```
Phir browser me kholo: `http://localhost:5500`

(Ya `frontend/index.html` ko seedha double-click karke bhi khol sakte ho — CORS already allow hai.)

## Test karne ke liye

- `"aaj Delhi ka weather kaisa hai"` → Weather Agent handle karega (map me cyan path glow hoga)
- `"Tokyo mein abhi kitne baje hai"` → Timezone Agent handle karega (map me purple path glow hoga)
- `"Tesla ki latest news kya hai"` → News Agent handle karega (map me pink path glow hoga)
- `"mujhe ek python function likh do"` → Personal Agent handle karega (amber path glow hoga)

## Aage badhane ke liye ideas (optional)

- Weather_agent ke `requirement.txt` me `a2a-sdk` already listed hai — abhi custom HTTP call use ho raha hai jo functionally A2A hi hai, lekin agar Google ka official [A2A protocol](https://github.com/google/A2A) (agent cards, `/tasks` endpoint, etc.) chahiye to bata dena, wo bhi wire kar dunga.
- Aur agents add karne ho (e.g. Notes Agent, Search Agent) to bas `classify_intent` ke prompt me ek naya category add karo aur ek naya node/edge — pattern same rahega (jaise News Agent abhi add kiya).
- Chat history (multi-turn memory) abhi nahi hai — har message independent request hai. Chahiye to LangGraph checkpointer se add ho sakta hai.
