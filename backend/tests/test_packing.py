import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from database import SessionLocal
from main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def 만든_일정_지우기():
    """테스트가 만든 일정은 끝나면 DB에서 직접 지운다(packing_items는 CASCADE)."""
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
        json={'title': '준비물 테스트', 'start_date': '2026-12-01', 'end_date': '2026-12-02'},
    )
    assert res.status_code == 201, res.text
    return res.json()['id']


def 추가하기(trip_id, name='충전기'):
    return client.post(f'/api/trips/{trip_id}/packing-items', json={'name': name})


def test_추가하면_체크_안_된_상태다():
    trip_id = 일정_만들기()
    res = 추가하기(trip_id)
    assert res.status_code == 201
    body = res.json()
    assert body['name'] == '충전기'
    assert body['checked'] is False
    assert isinstance(body['id'], int)


def test_이름_앞뒤_공백은_뺀다():
    trip_id = 일정_만들기()
    assert 추가하기(trip_id, '  우산  ').json()['name'] == '우산'


@pytest.mark.parametrize('name', ['', '   ', 'a' * 101])
def test_이름이_비었거나_길면_422(name):
    trip_id = 일정_만들기()
    res = 추가하기(trip_id, name)
    assert res.status_code == 422
    assert isinstance(res.json()['detail'], str)


def test_없는_일정에_추가하면_404():
    assert 추가하기(999999).status_code == 404


def test_체크하고_다시_풀_수_있다():
    trip_id = 일정_만들기()
    item_id = 추가하기(trip_id).json()['id']
    url = f'/api/trips/{trip_id}/packing-items/{item_id}'

    res = client.patch(url, json={'checked': True})
    assert res.status_code == 200
    assert res.json() == {'id': item_id, 'name': '충전기', 'checked': True}

    res = client.patch(url, json={'checked': False})
    assert res.json()['checked'] is False


def test_checked가_true_false가_아니면_422():
    trip_id = 일정_만들기()
    item_id = 추가하기(trip_id).json()['id']
    url = f'/api/trips/{trip_id}/packing-items/{item_id}'
    assert client.patch(url, json={'checked': 'abc'}).status_code == 422
    assert client.patch(url, json={}).status_code == 422


def test_없는_준비물이면_404():
    trip_id = 일정_만들기()
    res = client.patch(f'/api/trips/{trip_id}/packing-items/999999', json={'checked': True})
    assert res.status_code == 404


def test_다른_일정의_준비물이면_404():
    a = 일정_만들기()
    b = 일정_만들기()
    item_id = 추가하기(a).json()['id']
    res = client.patch(f'/api/trips/{b}/packing-items/{item_id}', json={'checked': True})
    assert res.status_code == 404


def test_목록은_넣은_순서이고_없으면_빈_배열():
    trip_id = 일정_만들기()
    url = f'/api/trips/{trip_id}/packing-items'
    assert client.get(url).json() == []

    첫째 = 추가하기(trip_id, '충전기').json()['id']
    둘째 = 추가하기(trip_id, '우산').json()['id']
    client.patch(f'{url}/{첫째}', json={'checked': True})

    res = client.get(url)
    assert res.status_code == 200
    assert res.json() == [
        {'id': 첫째, 'name': '충전기', 'checked': True},
        {'id': 둘째, 'name': '우산', 'checked': False},
    ]


def test_다른_일정의_준비물은_목록에_안_나온다():
    a = 일정_만들기()
    b = 일정_만들기()
    추가하기(a)
    assert client.get(f'/api/trips/{b}/packing-items').json() == []


def test_없는_일정의_목록은_404():
    assert client.get('/api/trips/999999/packing-items').status_code == 404


def test_일정을_지우면_준비물도_사라진다():
    trip_id = 일정_만들기()
    item_id = 추가하기(trip_id).json()['id']
    assert client.delete(f'/api/trips/{trip_id}').status_code == 204
    with SessionLocal() as db:
        left = db.scalar(text('SELECT count(*) FROM packing_items WHERE id = :i'), {'i': item_id})
    assert left == 0
