from typing import Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import uuid
from graph import agent_graph
from langchain_core.messages import AIMessage, HumanMessage

router = APIRouter(prefix="/chat", tags=["Chat"])
# ---- Request Schema ----
class ChatRequest(BaseModel):
    user_query: Optional[str] = Field(default=None)
    session_id: str
    checkpoint_id: Optional[str] = Field(default=None)

# ---- Response Schema ----
class ChatResponse(BaseModel):
    ai_message: str
    checkpoint_id: Optional[str] = Field(default=None)

def serialize_message(msg):
    return {
        "type": msg.__class__.__name__,  # HumanMessage / AIMessage
        "content": msg.content
    }

def serialize_checkpoint(checkpoint):
    state = checkpoint.values

    return {
        "config": checkpoint.config,
        "messages": [
            serialize_message(m) for m in state.get("messages", [])
        ],
        "next": checkpoint.next,
        "interrupts": checkpoint.interrupts,
        "parent_config": checkpoint.parent_config
    }

def serialize_state(state:dict):
    serialized_state = {}
    for key, value in state.items():
        if key == 'messages':
            serialized_state[key] = []
            for msg in value:
                if isinstance(msg, HumanMessage):
                    serialized_state[key].append(
                        {
                            'role':'human',
                            'content': msg.content,
                        }
                    )
                elif isinstance(msg, AIMessage):
                    serialized_state[key].append(
                        {
                            'role':'ai',
                            'content': msg.content,
                        }
                    )
        else:
            serialized_state[key] = value
    return serialized_state

# ---- API Endpoint ----
@router.post("/", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    try:

        print("Chat API Request: ", request)

        result = agent_graph.chat(
            user_query=request.user_query,
            session_id=request.session_id,
            checkpoint_id=request.checkpoint_id,
        )
        print("Chat API Response: ", result)

        return ChatResponse(
            ai_message=result['ai_message'],
            checkpoint_id=result['checkpoint_id']
        )

    except Exception as e:
        print("Error: ", e)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/history")
async def get_history(request:dict):
    session_id = request.get("session_id")
    config = {
        "configurable": {
            "thread_id": session_id
        }
    }
    history = list(agent_graph.graph.get_state_history(config))

    for snap in history:
        print(snap)
        print()

    serialized = [serialize_checkpoint(cp) for cp in history]

    return JSONResponse(status_code=200, content=serialized)


@router.post("/get-state")
async def get_history(request:dict):
    session_id = request.get("session_id")
    config = {
        "configurable": {
            "thread_id": session_id
        }
    }
    state = agent_graph.graph.get_state(config)

    serialized_state = serialize_state(state.values)

    return JSONResponse(status_code=200, content={'state': serialized_state})
