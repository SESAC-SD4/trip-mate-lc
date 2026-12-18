from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from deps import SessionDep
from models import PackingItem
from routers.trips import get_trip_or_404
from schemas import PackingItemCheckIn, PackingItemIn, PackingItemOut

router = APIRouter(prefix='/api/trips', tags=['packing'])


@router.get('/{trip_id}/packing-items', response_model=list[PackingItemOut])
def list_packing_items(trip_id: int, db: SessionDep):
    get_trip_or_404(db, trip_id)
    return db.scalars(
        select(PackingItem).where(PackingItem.trip_id == trip_id).order_by(PackingItem.id)
    ).all()


@router.post('/{trip_id}/packing-items', response_model=PackingItemOut, status_code=201)
def add_packing_item(trip_id: int, body: PackingItemIn, db: SessionDep):
    get_trip_or_404(db, trip_id)
    item = PackingItem(trip_id=trip_id, name=body.name, checked=False)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch('/{trip_id}/packing-items/{item_id}', response_model=PackingItemOut)
def check_packing_item(trip_id: int, item_id: int, body: PackingItemCheckIn, db: SessionDep):
    get_trip_or_404(db, trip_id)
    item = db.get(PackingItem, item_id)
    if item is None or item.trip_id != trip_id:
        raise HTTPException(status_code=404, detail='준비물을 찾을 수 없습니다.')
    item.checked = body.checked
    db.commit()
    db.refresh(item)
    return item
