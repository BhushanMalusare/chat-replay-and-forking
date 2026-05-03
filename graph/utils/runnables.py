import os
from dotenv import load_dotenv

from langchain_openai import AzureChatOpenAI
from langchain_core.prompts.chat import ChatPromptTemplate, SystemMessage, MessagesPlaceholder
from graph.utils.prompt import PROMPT
load_dotenv()

llm = AzureChatOpenAI(
    azure_deployment=os.getenv("AZURE_LLM_DEPLOYMENT_41"),  # or your deployment
    api_version=os.getenv("AZURE_LLM_API_VERSION"),  # or your api version
    api_key=os.getenv("AZURE_OPENAI_LLM_KEY"),
    azure_endpoint=os.getenv("AZURE_LLM_ENDPOINT"),
    temperature=1.0
)

def get_agent():
    template = ChatPromptTemplate(
        [
            SystemMessage(content=PROMPT),
            MessagesPlaceholder("messages")
        ]
    )

    agent = template | llm

    return agent

agent = get_agent()