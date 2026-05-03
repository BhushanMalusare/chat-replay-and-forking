from graph.utils.state import State
from graph.utils.runnables import agent

def agent_node(state: State):
    print('\n### Messages before invocation')
    for msg in state['messages']:
        msg.pretty_print()
    print('\n### AI Message after invocation')
    response = agent.invoke(
        input=state
    )

    response.pretty_print()
    ai_message = response.content
    return {
        "ai_message": ai_message,
        "messages": response
    }

def start_node(state: State):
    return state