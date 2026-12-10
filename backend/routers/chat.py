# 1. 기본 모듈 2. 설치한 라이브러리 3. 내가만든것
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from langchain_anthropic import ChatAnthropic
from schemas import ChatIn
import json
from config import settings

from sqlalchemy import select
from database import SessionLocal
from deps import vo
from models import Place, Document
from langchain.tools import tool
from langchain.agents import create_agent

from langgraph.checkpoint.memory import InMemorySaver
import psycopg
from langgraph.checkpoint.postgres import PostgresSaver


router = APIRouter(prefix='/api/chat', tags=['chat'])
model = ChatAnthropic(model='claude-haiku-5-5', api_key=settings.ANTHROPIC_API_KEY)
# api_key = settings.ANTHROPIC_API_KEY

def sse(data, event=None):
  text = json.dumps(data, ensure_ascii=False)

  # 스트리밍 끝났다는 표시
  if event:
    return f'event: {event}\ndata: {text}\n\n'

  # 스트리밍 진행중일때 앞에 data넣기
  return f'data: {text}\n\n'


@tool
def search_places(query: str):
    """
    경주 장소 638곳에서 질문과 뜻이 가까운 곳 5개 찾는 기능. 장소마다 contentid, 이름, 주소, 소개 주는기능.
    """
    print('검색:', query)
    result = vo.embed([query], model='voyage-4-lite', input_type='query')
    query_vector = result.embeddings[0]

    with SessionLocal() as db:
        stmt = select(Place).order_by(Place.embedding.cosine_distance(query_vector)).limit(5)
        places = db.scalars(stmt).all()

        results = []
        for place in places:
            results.append({
                'contentid': place.contentid,
                'title': place.title,
                'addr1': place.addr1,
                'overview': place.overview
            })
    return results

@tool
def search_documents(query: str):
    """
    경주 장소 638곳의 글에서 질문과 뜻이 가까운 글을 5개 찾는다. 글에는 소개와, 쉬는날, 영업시간, 주차 같은 이용정보가 있음.
    """
    print('글 검색:', query)
    result = vo.embed([query], model='voyage-4-lite', input_type='query')
    query_vector = result.embeddings[0]

    with SessionLocal() as db:
        stmt = select(Document).order_by(Document.embedding.cosine_distance(query_vector)).limit(5)
        documents = db.scalars(stmt).all()

        results = []
        for document in documents:
            results.append({
                'type': 'search_result',
                'source': document.id,
                'title': document.title,
                'content': [{'type': 'text', 'text': document.text}],
                'citations': {'enabled': True}
            })
    return results

# fastAPI => sqlalcemy(psycopg) => DB
# langchain => DB

conn = psycopg.connect(settings.DB_URL.replace('+psycopg', ''), autocommit=True)
checkpointer = PostgresSaver(conn)
checkpointer.setup()

agent = create_agent(
   model,
   tools=[search_places, search_documents],
   system_prompt = '''
   너는 경주 여행 도우미야. 장소는 search_places로 찾은곳만 대답해.
   쉬는날, 영업시간, 메뉴, 주차같은 이용정보는 search_documents로 찾는다.
   다섯문장 이내로 대답. 모르는건 모른다고 말해 
   ''',
   checkpointer=checkpointer
#    checkpointer=InMemorySaver()
)

@router.post('')
def chat(body: ChatIn):
#   messages = body.model_dump()['messages']
  question = {'role': 'user', 'content': body.message}  
  thread_config = {'configurable': {'thread_id': body.thread_id}}

  # model.stream 코드
  # def events():
  #   for chunk in model.stream(messages):
  #     if chunk.text:
  #       yield sse({'text': chunk.text})

  #   yield sse({}, event='done')

  def events():
    sources = []
    for token, metadata in agent.stream({'messages': [question]}, thread_config, stream_mode='messages'):
        if metadata['langgraph_node'] == 'model':
            if token.text:
                yield sse({'text': token.text})

            # 인용데이터만 있는경우
            for block in token.content:
               if 'citations' in block:
                    for citation in block['citations']:
                        if citation['title'] not in sources:
                            sources.append(citation['title'])
                           
    yield sse({'sources': sources})
    yield sse({}, event='done')
          
  return StreamingResponse(events(), media_type='text/event-stream')
