from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from deps import SessionDep
from models import TripMemo
from routers.trips import get_trip_or_404
from schemas import TripMemoIn, TripMemoOut

router = APIRouter(prefix='/api/trips', tags=['memo'])


def find_memo(db: Session, trip_id: int):
    return db.scalar(select(TripMemo).where(TripMemo.trip_id == trip_id))


@router.get('/{trip_id}/memo', response_model=TripMemoOut)
def get_memo(trip_id: int, db: SessionDep):
    get_trip_or_404(db, trip_id)
    memo = find_memo(db, trip_id)
    return TripMemoOut(content=memo.content if memo else '')


@router.put('/{trip_id}/memo', response_model=TripMemoOut)
def put_memo(trip_id: int, body: TripMemoIn, db: SessionDep):
    get_trip_or_404(db, trip_id)
    memo = find_memo(db, trip_id)
    if memo is None:
        memo = TripMemo(trip_id=trip_id, content=body.content)
        db.add(memo)
    else:
        memo.content = body.content
    db.commit()
    db.refresh(memo)
    return memo


@router.delete('/{trip_id}/memo', status_code=204)
def delete_memo(trip_id: int, db: SessionDep):
    get_trip_or_404(db, trip_id)
    memo = find_memo(db, trip_id)
    if memo is None:
        raise HTTPException(status_code=404, detail='메모를 찾을 수 없습니다.')
    db.delete(memo)
    db.commit()
