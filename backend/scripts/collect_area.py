import sys
from urllib.parse import unquote

import httpx
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

sys.path.append('..')  # backend 폴더에서 ai · config · database · models를 찾게

from ai.llm import embeddings
from config import settings
from database import SessionLocal
from models import Document, Place

BASE = 'https://apis.data.go.kr/B551011/KorService2/'

# 받을 지역 — 법정동 코드(서울 11 · 서대문구 410)
AREA = {'lDongRegnCd': '11', 'lDongSignguCd': '110'}
# 받을 분류 — 관광지 12 · 음식점 39
CONTENT_TYPES = ['12', '39']

# 분류 번호마다 응답의 영어 컬럼 이름 → 글에 붙일 한국어 이름표
LABELS = {
    '12': {'usetime': '이용 시간', 'restdate': '쉬는 날', 'parking': '주차'},
    '39': {'firstmenu': '대표 메뉴', 'treatmenu': '메뉴', 'opentimefood': '영업시간', 'restdatefood': '쉬는 날', 'parkingfood': '주차'},
}

PLACE_COLUMNS = ['contentid', 'contenttypeid', 'title', 'addr1', 'firstimage', 'cpyrhtDivCd', 'mapx', 'mapy', 'modifiedtime', 'overview']


def call(operation, **params):
    params['serviceKey'] = unquote(settings.DATA_GO_KR_KEY)
    params['MobileOS'] = 'ETC'
    params['MobileApp'] = 'trip-mate'
    params['_type'] = 'json'
    response = httpx.get(BASE + operation, params=params, timeout=30)
    body = response.json()['response']['body']
    if not body['items']:
        return []
    return body['items']['item']


def clean_text(text):
    return text.replace('<br>', '\n').replace('<br />', '\n').strip()


# 받기 — 지역의 장소 목록(100개씩 쪽을 넘기며)
def fetch_list():
    items = []
    for content_type in CONTENT_TYPES:
        page = 1
        while True:
            rows = call('areaBasedList2', **AREA, contentTypeId=content_type, numOfRows=100, pageNo=page)
            items.extend(rows)
            if len(rows) < 100:
                break
            page += 1
    return items


# 받기 — 장소 하나의 공통 정보(소개 포함) · 이용 정보
def fetch_detail(item):
    common = call('detailCommon2', contentId=item['contentid'])[0]
    intros = call('detailIntro2', contentId=item['contentid'], contentTypeId=item['contenttypeid'])
    intro = intros[0] if intros else {}
    return common, intro


# 다듬기 — places 행 하나 · documents 행 하나
def to_place(common):
    place = {}
    for column in PLACE_COLUMNS:
        place[column] = common.get(column, '')
    place['overview'] = clean_text(place['overview'])
    return place


def to_document(common, intro):
    lines = [common['title'], clean_text(common.get('overview', ''))]
    for key, label in LABELS[common['contenttypeid']].items():
        value = clean_text(intro.get(key, ''))
        if value:
            lines.append(label + ': ' + value)
    return {'id': common['contentid'], 'source': 'tourapi', 'title': common['title'][:100], 'text': '\n'.join(lines)}


# 넣기
def save(place, document):
    place['embedding'] = None
    document['embedding'] = None

    with SessionLocal() as db:
        stmt = insert(Place).values(place)
        stmt = stmt.on_conflict_do_update(index_elements=['contentid'], set_=place)
        db.execute(stmt)

        stmt = insert(Document).values(document)
        stmt = stmt.on_conflict_do_update(index_elements=['id'], set_=document)
        db.execute(stmt)
        db.commit()


# 임베딩 — 이번에 받은 장소만
def embed():
    with SessionLocal() as db:
        places = db.scalars(select(Place).where(Place.embedding.is_(None))).all()
        texts = []
        for place in places:
            texts.append(place.title + '\n' + place.overview)
        vectors = embeddings.embed_documents(texts)
        for place, vector in zip(places, vectors):
            place.embedding = vector

        documents = db.scalars(select(Document).where(Document.embedding.is_(None))).all()
        texts = []
        for document in documents:
            texts.append(document.text)
        vectors = embeddings.embed_documents(texts)
        for document, vector in zip(documents, vectors):
            document.embedding = vector

        db.commit()
    print('임베딩 장소', len(places), '· 글', len(documents))


if __name__ == '__main__':
    items = fetch_list()
    print('목록', len(items))

    with SessionLocal() as db:
        saved = {}
        for place in db.scalars(select(Place)).all():
            saved[place.contentid] = place.modifiedtime


    # contentids = []
    for item in items:
        # DB의 마지막 수정시간과 새로운 데이터의 수정시간 비교
        if saved.get(item['contentid']) == item['modifiedtime']:
            continue

        common, intro = fetch_detail(item)
        save(to_place(common), to_document(common, intro))
        print('넣음', item['contentid'], item['title'])
    embed()