# 1. 기본 모듈 2. 설치한 라이브러리 3. 내가만든것
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from langchain_anthropic import ChatAnthropic

import json
from config import settings

from sqlalchemy import select
from database import SessionLocal
from deps import vo

from langchain.tools import tool
from langchain.agents import create_agent

from langgraph.checkpoint.memory import InMemorySaver
import psycopg
from langgraph.checkpoint.postgres import PostgresSaver

from routers import trips
from models import Place, Document, TripPlace
from schemas import ChatIn, TripIn, TripPlaceIn

import datetime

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

@tool
def save_plan(title: str, date: str, contentids: list[str]):
    """
    하루 일정을 내 일정에 저장한다. date는 YYYY-MM-DD, 
    contentids는 search_places로 찾은 장소의 contentid를 방문순서로 저장. 
    """
    with SessionLocal() as db:
        # 일정생성
        trip = trips.create_trip(TripIn(title=title, start_date=date, end_date=date), db)
        trip_id = trip.id

        # 하나의 일정에 장소들을 추가
        for contentid in contentids:
            trips.add_place(trip_id, TripPlaceIn(contentid=contentid, day=1), db)

        return f'{trip_id} 일정 저장완료'

@tool
def change_place(trip_id: int, old_contentid: str, new_contentid: str):
    """
    내 일정에서 장소 하나를 다른 장소로 바꾼다. 순서는 그대로 유지
    """
    with SessionLocal() as db:
        # 기존정보 찾기
        stmt = select(TripPlace).where(TripPlace.trip_id == trip_id, TripPlace.contentid == old_contentid)
        trip_place = db.scalar(stmt)

        # 새로운 정보로 변경하기
        trip_place.contentid = new_contentid
        db.commit()
    return '일정변경완료'







# fastAPI => sqlalcemy(psycopg) => DB
# langchain => DB

conn = psycopg.connect(settings.DB_URL.replace('+psycopg', ''), autocommit=True)
checkpointer = PostgresSaver(conn)
checkpointer.setup()

agent = create_agent(
   model,
   tools=[search_places, search_documents, save_plan, change_place],
   system_prompt = f'오늘은 {datetime.date.today()}이다.' + '''
   너는 경주 여행 도우미야. 장소는 search_places로 찾은곳만 대답해.
   쉬는날, 영업시간, 메뉴, 주차같은 이용정보는 search_documents로 찾는다.
   일정을 짜달라고 하면 save_plan으로 저장한다.
   고쳐달라고 하면 change_place로 바꾼다.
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
