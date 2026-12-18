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


def 주소(trip_id):
    return f'/api/trips/{trip_id}/memo'


def test_메모가_없으면_빈_글이다():
    trip_id = 일정_만들기()
    res = client.get(주소(trip_id))
    assert res.status_code == 200
    assert res.json() == {'content': ''}


def test_저장하고_읽는다():
    trip_id = 일정_만들기()
    res = client.put(주소(trip_id), json={'content': '숙소 체크인 3시'})
    assert res.status_code == 200
    assert res.json() == {'content': '숙소 체크인 3시'}
    assert client.get(주소(trip_id)).json() == {'content': '숙소 체크인 3시'}


def test_두_번_저장하면_덮어쓴다():
    trip_id = 일정_만들기()
    client.put(주소(trip_id), json={'content': '첫째'})
    client.put(주소(trip_id), json={'content': '둘째'})
    assert client.get(주소(trip_id)).json() == {'content': '둘째'}
    with SessionLocal() as db:
        count = db.scalar(
            text('SELECT count(*) FROM trip_memos WHERE trip_id = :i'), {'i': trip_id}
        )
    assert count == 1


def test_앞뒤_공백은_뺀다():
    trip_id = 일정_만들기()
    res = client.put(주소(trip_id), json={'content': '  우산  '})
    assert res.json()['content'] == '우산'


@pytest.mark.parametrize('content', ['', '   ', 'a' * 2001])
def test_내용이_비었거나_길면_422(content):
    trip_id = 일정_만들기()
    res = client.put(주소(trip_id), json={'content': content})
    assert res.status_code == 422
    assert isinstance(res.json()['detail'], str)


def test_2000자는_저장된다():
    trip_id = 일정_만들기()
    res = client.put(주소(trip_id), json={'content': 'a' * 2000})
    assert res.status_code == 200


def test_없는_일정이면_404():
    assert client.get(주소(999999)).status_code == 404
    assert client.put(주소(999999), json={'content': '메모'}).status_code == 404
    assert client.delete(주소(999999)).status_code == 404


def test_다른_일정의_메모는_안_보인다():
    a = 일정_만들기()
    b = 일정_만들기()
    client.put(주소(a), json={'content': 'a의 메모'})
    assert client.get(주소(b)).json() == {'content': ''}


def test_지우면_빈_글이_되고_다시_지우면_404():
    trip_id = 일정_만들기()
    client.put(주소(trip_id), json={'content': '메모'})
    assert client.delete(주소(trip_id)).status_code == 204
    assert client.get(주소(trip_id)).json() == {'content': ''}
    assert client.delete(주소(trip_id)).status_code == 404


def test_일정을_지우면_메모도_사라진다():
    trip_id = 일정_만들기()
    client.put(주소(trip_id), json={'content': '메모'})
    assert client.delete(f'/api/trips/{trip_id}').status_code == 204
    with SessionLocal() as db:
        left = db.scalar(
            text('SELECT count(*) FROM trip_memos WHERE trip_id = :i'), {'i': trip_id}
        )
    assert left == 0


def test_일정_상세에는_메모가_없다():
    trip_id = 일정_만들기()
    client.put(주소(trip_id), json={'content': '메모'})
    body = client.get(f'/api/trips/{trip_id}').json()
    assert 'memo' not in body
