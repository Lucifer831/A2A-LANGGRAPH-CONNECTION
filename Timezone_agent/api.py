from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agent import timezone_agent

app = FastAPI(
    title="Timezone Agent API"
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
        "agent": "Timezone Agent",
        "status": "Running"
    }


@app.post("/chat")
def chat(request: ChatRequest):

    result = timezone_agent.invoke(
        {
            "message": request.message
        }
    )

    return {
        "answer": result["answer"]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=8002, reload=True)
