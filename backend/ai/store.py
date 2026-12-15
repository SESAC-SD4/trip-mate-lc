from langchain_postgres import PGEngine, PGVectorStore

from ai.llm import embeddings
from config import settings
import asyncio, sys

from langchain_voyageai import VoyageAIRerank


if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


pg_engine = PGEngine.from_connection_string(url=settings.DB_URL)

# 장소 — places 테이블 그대로
place_store = PGVectorStore.create_sync(
    engine=pg_engine,
    table_name='places',
    embedding_service=embeddings, # voyage AI
    id_column='contentid',
    content_column='overview',
    embedding_column='embedding',
    metadata_columns=['title', 'addr1'],
)

# 글 — documents 테이블 그대로
document_store = PGVectorStore.create_sync(
    engine=pg_engine,
    table_name='documents',
    embedding_service=embeddings,
    id_column='id',
    content_column='text',
    embedding_column='embedding',
    metadata_columns=['title', 'id'],
)

pdf_store = PGVectorStore.create_sync(
    engine=pg_engine,
    table_name='pdf_chunks',
    embedding_service=embeddings,
    id_column='id',
    content_column='text',
    embedding_column='embedding',
    metadata_columns=['trip_id', 'file_name', 'page']
)

reranker = VoyageAIRerank(
    model='rerank-2.5-lite',
    voyage_api_key=settings.VOYAGE_API_KEY,
    top_k=5
)

