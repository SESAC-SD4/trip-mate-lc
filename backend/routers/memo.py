from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import select

from deps import SessionDep
from models import Memo
from routers.trips import get_trip_or_404
from schemas import MemoIn, MemoOut

router = APIRouter(prefix='/api/trips', tags=['memo'])


@router.get('/{trip_id}/memos', response_model=list[MemoOut])
def list_memos(trip_id: int, db: SessionDep):
    get_trip_or_404(db, trip_id)
    return db.scalars(select(Memo).where(Memo.trip_id == trip_id).order_by(Memo.id)).all()


@router.post('/{trip_id}/memos', response_model=MemoOut, status_code=201)
def add_memo(trip_id: int, body: MemoIn, db: SessionDep):
    get_trip_or_404(db, trip_id)
    memo = Memo(trip_id=trip_id, content=body.content)
    db.add(memo)
    db.commit()
    db.refresh(memo)
    return memo


@router.delete('/{trip_id}/memos/{memo_id}', status_code=204)
def delete_memo(trip_id: int, memo_id: int, db: SessionDep):
    get_trip_or_404(db, trip_id)
    memo = db.get(Memo, memo_id)
    if memo is None or memo.trip_id != trip_id:
        raise HTTPException(status_code=404, detail='메모를 찾을 수 없습니다.')
    db.delete(memo)
    db.commit()
    return Response(status_code=204)
