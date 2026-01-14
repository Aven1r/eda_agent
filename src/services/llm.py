from base64 import b64encode

from langchain_core.messages import HumanMessage
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI

from src.configurations.settings import settings


llm = ChatOpenAI(
    model="gpt-oss:20b",
    openai_api_key=settings.OLLAMA_API_KEY,  # type: ignore
    openai_api_base="https://ollama.com/v1",  # type: ignore
    request_timeout=30,  # type: ignore
    temperature=0,
    extra_body={
        "think": "low",
    },
    default_headers={"Authorization": "Bearer " + settings.OLLAMA_API_KEY},
)

# llm = ChatOpenAI(
#     model=settings.LOCAL_LLM_NAME,
#     validate_model_on_init=True,
#     temperature=0,
# )
