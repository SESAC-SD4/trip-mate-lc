from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from deps import SessionDep
from models import TripMemo
from routers.trips import get_trip_or_404
from schemas import MemoIn, MemoOut

router = APIRouter(prefix='/api/trips', tags=['memo'])


def find_memo(db, trip_id: int):
    return db.scalar(select(TripMemo).where(TripMemo.trip_id == trip_id))


@router.get('/{trip_id}/memo', response_model=MemoOut)
def get_memo(trip_id: int, db: SessionDep):
    get_trip_or_404(db, trip_id)
    memo = find_memo(db, trip_id)
    return MemoOut(content=memo.content if memo else '')


@router.put('/{trip_id}/memo', response_model=MemoOut)
def save_memo(trip_id: int, body: MemoIn, db: SessionDep):
    get_trip_or_404(db, trip_id)
    memo = find_memo(db, trip_id)
    if memo is None:
        db.add(TripMemo(trip_id=trip_id, content=body.content))
        try:
            db.commit()
            return MemoOut(content=body.content)
        except IntegrityError:  # 동시에 처음 저장한 경우: 이미 생긴 줄을 덮어쓴다
            db.rollback()
            memo = find_memo(db, trip_id)
    memo.content = body.content
    db.commit()
    return MemoOut(content=body.content)
