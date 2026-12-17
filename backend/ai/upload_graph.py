from typing import Literal, TypedDict

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langgraph.graph import StateGraph, START, END
from pydantic import BaseModel, Field

from ai.llm import model
from ai.store import pdf_store
from models import Booking


class Kind(BaseModel):
    kind: Literal['예약 확인서', '안내 문서', '관련 없음'] = Field(description='여행 서류 종류. 예약 확인서는 기차 · 숙소 · 입장권 예약, 안내 문서는 이용 안내 · 약관처럼 물어볼 내용이 있는 글')


class BookingInfo(BaseModel):
    kind: Literal['기차', '숙소', '입장권'] = Field(description='예약종류')
    title: str = Field(description='예약 이름')
    start: str = Field(description='이용 시작 일시 YYYY-MM-DD HH:MM')
    end: str = Field(description='이용이 끝나는 일시 YYYY-MM-DD HH:MM. 없으면 빈 문자열')
    location: str = Field(description='주소가 있으면 주소. 없으면 장소이름. 빈분자열도 가능')


extractor = model.with_structured_output(BookingInfo)
classifier = model.with_structured_output(Kind)
splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)


class State(TypedDict):
    trip_id: int
    file_name: str
    pages: list[str]
    kind: str
    chunk_count: int
    trip_start: str
    trip_end: str
    booking: dict
    in_trip: bool
    data: str
    mime_type: str
    scanned: bool


def file_message(state: State, text: str):
    if state['mime_type'] == 'application/pdf':
        block = {'type': 'file', 'base64': state['data'], 'mime_type': 'application/pdf'}
    else:
        block = {'type': 'image', 'base64': state['data'], 'mime_type': 'image/jpeg'}

    return {
        'role': 'user',
        'content': [
            {'type': 'text', 'text': text},
            block
        ]
    }

def look(state: State):
    result = classifier.invoke([file_message(state, '이 여행 서류의 종류를 골라줘')])
    print('분류결과 : ', result.kind)
    return {'kind': result.kind, 'scanned': True}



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


from deps import SessionLocal

def save_booking(trip_id: int, booking: dict):
    with SessionLocal() as db:
        db.add(Booking(trip_id=trip_id, **booking))
        db.commit()

def extract(state: State):
    # 스캔한경우 => 글이 없었을때 => 이미지 or 글없는pdf
    if state.get('scanned'):
        booking = extractor.invoke([file_message(state, '이 예약 서류에서 데이터 추출해줘')])
    # 텍스트가 있는경우 
    else:
        booking = extractor.invoke('\n'.join(state['pages']))
    print('추출', booking.kind, booking.title)
    return {'booking': booking.model_dump()}

def check_dates(state: State):
    day = state['booking']['start'][:10]
    in_trip = state['trip_start'] <= day <= state['trip_end']
    return {'in_trip': in_trip}

def save(state: State):
    save_booking(state['trip_id'], state['booking'])
    print('예약 저장', state['booking']['title'])
    return {}



def route_by_kind(state: State):
    if state['kind'] == '안내 문서':
        return '안내'
    if state['kind'] == '예약 확인서':
        return '예약'
    if state['kind'] == '글 없음':
        return '보기'
    return '끝'

def route_by_dates(state: State):
    if state['in_trip']:
        return '저장'
    return '끝'


builder = StateGraph(State)
builder.add_node('classify', classify)
builder.add_node('split_guide', split_guide)
builder.add_node('extract', extract)
builder.add_node('check_dates', check_dates)
builder.add_node('save', save)
builder.add_node('look', look)

builder.add_edge(START, 'classify')
builder.add_conditional_edges(
    'classify', 
    route_by_kind, {'보기': 'look', '안내': 'split_guide', '예약': 'extract', '끝': END}
)
builder.add_conditional_edges(
    'look',
    route_by_kind, {'보기': END, '안내': END, '예약': 'extract', '끝': END}
)
builder.add_edge('split_guide', END)
builder.add_edge('extract', 'check_dates')
builder.add_conditional_edges('check_dates', route_by_dates, {'저장': 'save', '끝': END})
builder.add_edge('save', END)

graph = builder.compile()



# builder = StateGraph(State)
# builder.add_node('classify', classify)
# builder.add_node('split_guide', split_guide)

# builder.add_edge(START, 'classify')
# builder.add_conditional_edges('classify', route_by_kind, {'안내': 'split_guide', '끝': END})
# builder.add_edge('split_guide', END)

# graph = builder.compile()