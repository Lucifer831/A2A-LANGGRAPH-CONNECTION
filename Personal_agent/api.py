from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agent import personal_agent

app = FastAPI(
    title="Personal Agent API"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str


@app.get("/")
def home():
    return {
        "agent": "Personal Agent",
        "status": "Running"
    }


@app.post("/chat")
def chat(request: ChatRequest):

    result = personal_agent.invoke(
        {
            "message": request.message
        }
    )

    return {
        "answer": result["answer"],
        "intent": result.get("intent", "general")
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
