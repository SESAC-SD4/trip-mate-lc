import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from database import SessionLocal
from main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def 만든_일정_지우기():
    """테스트가 만든 일정은 끝나면 DB에서 직접 지운다(memos는 CASCADE)."""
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


def 쓰기(trip_id, content='첫째 날 일찍 출발'):
    return client.post(f'/api/trips/{trip_id}/memos', json={'content': content})


def test_추가하면_메모가_돌아온다():
    trip_id = 일정_만들기()
    res = 쓰기(trip_id)
    assert res.status_code == 201
    body = res.json()
    assert body['content'] == '첫째 날 일찍 출발'
    assert isinstance(body['id'], int)


def test_앞뒤_공백은_뺀다():
    trip_id = 일정_만들기()
    assert 쓰기(trip_id, '  공백  ').json()['content'] == '공백'


def test_메모가_없으면_빈_배열이다():
    trip_id = 일정_만들기()
    res = client.get(f'/api/trips/{trip_id}/memos')
    assert res.status_code == 200
    assert res.json() == []


def test_목록은_쓴_순서다():
    trip_id = 일정_만들기()
    쓰기(trip_id, '하나')
    쓰기(trip_id, '둘')
    res = client.get(f'/api/trips/{trip_id}/memos')
    assert [m['content'] for m in res.json()] == ['하나', '둘']


@pytest.mark.parametrize('content', ['', '   ', 'a' * 1001])
def test_내용이_잘못되면_422다(content):
    trip_id = 일정_만들기()
    res = 쓰기(trip_id, content)
    assert res.status_code == 422
    assert isinstance(res.json()['detail'], str)


def test_1000자는_받는다():
    trip_id = 일정_만들기()
    assert 쓰기(trip_id, 'a' * 1000).status_code == 201


def test_내용이_없으면_422다():
    trip_id = 일정_만들기()
    assert client.post(f'/api/trips/{trip_id}/memos', json={}).status_code == 422


def test_없는_일정이면_404다():
    assert client.get('/api/trips/99999999/memos').status_code == 404
    assert 쓰기(99999999).status_code == 404
    assert client.delete('/api/trips/99999999/memos/1').status_code == 404


def test_지우면_목록에서_사라진다():
    trip_id = 일정_만들기()
    memo_id = 쓰기(trip_id).json()['id']
    res = client.delete(f'/api/trips/{trip_id}/memos/{memo_id}')
    assert res.status_code == 204
    assert client.get(f'/api/trips/{trip_id}/memos').json() == []


def test_없는_메모를_지우면_404다():
    trip_id = 일정_만들기()
    assert client.delete(f'/api/trips/{trip_id}/memos/99999999').status_code == 404


def test_다른_일정의_메모는_지울_수_없다():
    a = 일정_만들기()
    b = 일정_만들기()
    memo_id = 쓰기(a).json()['id']
    assert client.delete(f'/api/trips/{b}/memos/{memo_id}').status_code == 404
    assert len(client.get(f'/api/trips/{a}/memos').json()) == 1


def test_일정마다_메모가_따로다():
    a = 일정_만들기()
    b = 일정_만들기()
    쓰기(a, 'A 메모')
    assert client.get(f'/api/trips/{b}/memos').json() == []


def test_일정을_지우면_메모도_사라진다():
    trip_id = 일정_만들기()
    쓰기(trip_id)
    assert client.delete(f'/api/trips/{trip_id}').status_code == 204
    with SessionLocal() as db:
        n = db.scalar(text('SELECT count(*) FROM memos WHERE trip_id = :i'), {'i': trip_id})
    assert n == 0
