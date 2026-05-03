from typing_extensions import TypedDict
from typing import Annotated
from langchain.messages import AnyMessage
from langgraph.graph.message import add_messages

class State(TypedDict):
    user_query: str
    ai_message: str
    messages: Annotated[list[AnyMessage], add_messages]