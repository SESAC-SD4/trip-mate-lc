from langchain_anthropic import ChatAnthropic
from langchain_voyageai import VoyageAIEmbeddings

from config import settings

# uv add langchain-ollama
from langchain_ollama import OllamaEmbeddings

# 채팅 모델
model = ChatAnthropic(model='claude-haiku-5-5', api_key=settings.ANTHROPIC_API_KEY)

# 임베딩
embeddings = VoyageAIEmbeddings(model='voyage-4-lite', voyage_api_key=settings.VOYAGE_API_KEY)
# embeddings = OllamaEmbeddings(model='bge-m3')