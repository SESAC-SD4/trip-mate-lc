import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from database import SessionLocal
from main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def 만든_일정_지우기():
    """테스트가 만든 일정은 끝나면 DB에서 직접 지운다(trip_memos는 CASCADE)."""
    with SessionLocal() as db:
        before = set(db.scalars(text('SELECT id FROM trips')))
    yield
    with SessionLocal() as db:
        now = set(db.scalars(text('SELECT id FROM trips')))
        for trip_id in now - before:
            db.execute(text('DELETE FROM trips WHERE id = :i'), {'i': trip_id})
        db.commit()


def 일정_만들기():
    res = client.post(
        '/api/trips',
        json={'title': '메모 테스트', 'start_date': '2026-12-01', 'end_date': '2026-12-02'},
    )
    assert res.status_code == 201, res.text
    return res.json()['id']


def test_메모를_쓴_적_없으면_빈_글():
    trip_id = 일정_만들기()
    res = client.get(f'/api/trips/{trip_id}/memo')
    assert res.status_code == 200
    assert res.json() == {'content': ''}


def test_저장하면_다시_읽을_수_있다():
    trip_id = 일정_만들기()
    url = f'/api/trips/{trip_id}/memo'
    res = client.put(url, json={'content': '첫날 비 예보\n우산 챙기기'})
    assert res.status_code == 200
    assert res.json() == {'content': '첫날 비 예보\n우산 챙기기'}
    assert client.get(url).json() == {'content': '첫날 비 예보\n우산 챙기기'}


def test_다시_저장하면_덮어쓰고_줄은_하나다():
    trip_id = 일정_만들기()
    url = f'/api/trips/{trip_id}/memo'
    client.put(url, json={'content': '처음'})
    client.put(url, json={'content': '고침'})
    assert client.get(url).json() == {'content': '고침'}
    with SessionLocal() as db:
        count = db.scalar(
            text('SELECT count(*) FROM trip_memos WHERE trip_id = :i'), {'i': trip_id}
        )
    assert count == 1


def test_빈_글로_저장하면_지운_것과_같다():
    trip_id = 일정_만들기()
    url = f'/api/trips/{trip_id}/memo'
    client.put(url, json={'content': '지울 메모'})
    assert client.put(url, json={'content': ''}).status_code == 200
    assert client.get(url).json() == {'content': ''}


def test_글은_입력한_그대로_저장한다():
    trip_id = 일정_만들기()
    url = f'/api/trips/{trip_id}/memo'
    client.put(url, json={'content': '  들여쓰기 유지  '})
    assert client.get(url).json() == {'content': '  들여쓰기 유지  '}


def test_2000자까지는_되고_넘으면_422():
    trip_id = 일정_만들기()
    url = f'/api/trips/{trip_id}/memo'
    assert client.put(url, json={'content': 'a' * 2000}).status_code == 200
    res = client.put(url, json={'content': 'a' * 2001})
    assert res.status_code == 422
    assert isinstance(res.json()['detail'], str)
    assert client.get(url).json() == {'content': 'a' * 2000}  # 실패하면 그대로


def test_문자열이_아니거나_빠지면_422():
    trip_id = 일정_만들기()
    url = f'/api/trips/{trip_id}/memo'
    assert client.put(url, json={'content': 123}).status_code == 422
    assert client.put(url, json={}).status_code == 422


def test_없는_일정이면_404():
    assert client.get('/api/trips/999999/memo').status_code == 404
    assert client.put('/api/trips/999999/memo', json={'content': 'x'}).status_code == 404


def test_일정마다_메모가_따로다():
    a = 일정_만들기()
    b = 일정_만들기()
    client.put(f'/api/trips/{a}/memo', json={'content': 'A의 메모'})
    assert client.get(f'/api/trips/{b}/memo').json() == {'content': ''}


def test_일정을_지우면_메모도_사라진다():
    trip_id = 일정_만들기()
    client.put(f'/api/trips/{trip_id}/memo', json={'content': '사라질 메모'})
    assert client.delete(f'/api/trips/{trip_id}').status_code == 204
    with SessionLocal() as db:
        left = db.scalar(
            text('SELECT count(*) FROM trip_memos WHERE trip_id = :i'), {'i': trip_id}
        )
    assert left == 0
