from fastapi import FastAPI
from api.chat import router as chat_router
import uvicorn

app = FastAPI(title="AI Chat API")

app.include_router(chat_router)


# 👇 Add this block
if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=False
    )