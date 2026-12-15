from typing import Literal, TypedDict

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langgraph.graph import StateGraph, START, END
from pydantic import BaseModel, Field

from ai.llm import model
from ai.store import pdf_store


class Kind(BaseModel):
    kind: Literal['예약 확인서', '안내 문서', '관련 없음'] = Field(description='여행 서류 종류. 예약 확인서는 기차 · 숙소 · 입장권 예약, 안내 문서는 이용 안내 · 약관처럼 물어볼 내용이 있는 글')


classifier = model.with_structured_output(Kind)
splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)


class State(TypedDict):
    trip_id: int
    file_name: str
    pages: list[str]
    kind: str
    chunk_count: int


def classify(state: State):
    if state['pages'][0] == '':
        print('분류:', state['file_name'], '글 없음')
        return {'kind': '글 없음', 'chunk_count': 0}
    result = classifier.invoke(state['pages'][0])
    print('분류:', state['file_name'], result.kind)
    return {'kind': result.kind, 'chunk_count': 0}


def split_guide(state: State):
    pages = []
    for number, text in enumerate(state['pages'], start=1):
        pages.append(Document(page_content=text, metadata={'trip_id': state['trip_id'], 'file_name': state['file_name'], 'page': number}))
    chunks = splitter.split_documents(pages)

    ids = []
    for number, chunk in enumerate(chunks, start=1):
        ids.append(f"{state['trip_id']}-{state['file_name']}-{number}")
    pdf_store.add_documents(chunks, ids=ids)
    print('안내 저장:', len(pages), '쪽', len(chunks), '조각')
    return {'chunk_count': len(chunks)}


def route_by_kind(state: State):
    if state['kind'] == '안내 문서':
        return '안내'
    return '끝'


builder = StateGraph(State)
builder.add_node('classify', classify)
builder.add_node('split_guide', split_guide)

builder.add_edge(START, 'classify')
builder.add_conditional_edges('classify', route_by_kind, {'안내': 'split_guide', '끝': END})
builder.add_edge('split_guide', END)

graph = builder.compile()