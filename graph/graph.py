import uuid
from graph.utils.node import agent_node, start_node
from graph.utils.state import State
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.mongodb import MongoDBSaver
from langchain_core.messages import HumanMessage
from pymongo import MongoClient

class Graph:

    def __init__(self):
        builder = StateGraph(State)
        builder.add_node(agent_node)
        builder.add_node(start_node)
        builder.add_edge(START, "start_node")
        builder.add_edge("start_node", "agent_node")
        builder.add_edge("agent_node", END)

        MONGODB_URI = "mongodb://localhost:27017"

        client = MongoClient(MONGODB_URI)
        checkpointer = MongoDBSaver(client)
        graph = builder.compile(checkpointer=checkpointer)

        self.graph = graph

    def process_checkpoint(
            self,
            user_query: str,
            session_id: str,
            checkpoint_id: str
    ):

        # This condition means user has only asked to re-execute the flow from the checkpoint
        if not user_query:
            replay_config = {
                "configurable": {
                    "thread_id": session_id,
                    "checkpoint_id": checkpoint_id
                }
            }

            return replay_config

        # This condition means user has asked to re-execute the flow from the checkpoint with updated human prompt
        else:
            update_config = {
                "configurable": {
                    "thread_id": session_id,
                    "checkpoint_id": checkpoint_id
                }
            }

            current_state = self.graph.get_state(update_config)
            existing_messages = current_state.values.get("messages", [])

            last_human_id = None
            for msg in reversed(existing_messages):
                if isinstance(msg, HumanMessage):
                    last_human_id = msg.id
                    break

            new_human_message = HumanMessage(content=user_query, id=last_human_id)

            fork_config = self.graph.update_state(
                update_config,
                values={
                    "user_query": user_query,
                    "messages": [new_human_message]
                }
            )

            return fork_config

    def chat(
            self,
            user_query: str,
            session_id: str,
            checkpoint_id: str = None,
    ):

        config = {
            "configurable": {
                "thread_id": session_id
            }
        }

        # This condition means user wants to re-execute flow from a certain point
        if checkpoint_id:
            config = self.process_checkpoint(
                user_query,
                session_id,
                checkpoint_id
            )
            input_state = None
        else:
            input_state = {
                "user_query": user_query,
                "messages": [HumanMessage(user_query)]
            }

        graph_response = self.graph.invoke(
            input=input_state,
            config=config
        )

        state_history = list(self.graph.get_state_history(config=config))
        checkpoint_id = None

        # This loop will find the checkpoint id of the node from where the invocation stared
        for s in state_history:
            if s.metadata.get("source") == "update" and s.next and s.next[0] == 'start_node':
                checkpoint_id = s.config.get("configurable", {}).get("checkpoint_id")
                break
            if s.metadata.get("source") == "loop" and s.next and s.next[0] == 'start_node':
                checkpoint_id = s.config.get("configurable", {}).get("checkpoint_id")
                break

        response_payload = {
            'ai_message': graph_response['ai_message'],
            'checkpoint_id': checkpoint_id
        }

        return response_payload

    def run_test_chat(self):
        session_id = str(uuid.uuid4())

        while True:
            user_query = input('HUMAN: ')
            if user_query == 'e':
                break
            self.chat(user_query, session_id)
