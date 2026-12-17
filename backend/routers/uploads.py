from fastapi import APIRouter, UploadFile
from deps import SessionDep
from routers.trips import get_trip_or_404
from pypdf import PdfReader
from io import BytesIO
from ai.upload_graph import graph
from sqlalchemy import select
from models import PdfChunk
import re
# from langchain.agents.middleware import PIIMiddleware
import base64

PHONE = re.compile(r'010-?\d{4}-?\d{4}') # 01012341234 / 010-1234-1234

router = APIRouter(prefix='/api/trips', tags=['uploads'])

@router.post('/{trip_id}/uploads')
async def upload(trip_id: int, file: UploadFile, db: SessionDep):
    trip = get_trip_or_404(db, trip_id)

    data = await file.read()
    # reader = PdfReader(BytesIO(data))
    pages = []

    if file.content_type == 'application/pdf':
        reader = PdfReader(BytesIO(data))
        for page in reader.pages:
            text = page.extract_text()
            pages.append(PHONE.sub('010-****-****', text))
    else:
        pages.append('')

    result = graph.invoke({
        'trip_id': trip_id, 
        'file_name': file.filename, 
        'pages': pages,
        'trip_start': str(trip.start_date),
        'trip_end': str(trip.end_date),
        'data': base64.b64encode(data).decode(),
        'mime_type': file.content_type
    })
    return {
        'kind': result['kind'],
        'file_name': file.filename,
        'pages': len(pages),
        'chunks': result['chunk_count'],
        'booking': result.get('booking'),
        'in_trip': result.get('in_trip')
    }

@router.get('/{trip_id}/uploads')
def list_uploads(trip_id: int, db: SessionDep):
    get_trip_or_404(db, trip_id)
    stmt = select(PdfChunk.file_name).where(PdfChunk.trip_id == trip_id).distinct()
    file_names = db.scalars(stmt).all()

    results = []
    for file_name in file_names:
        results.append({'file_name': file_name})
    return results

from pydantic import BaseModel
from ai.upload_graph import graph, save_booking
from models import Booking
class BookingIn(BaseModel):
    kind: str
    title: str
    start: str
    end: str
    location: str

@router.post('/{trip_id}/bookings')
def confirm_booking(trip_id: int, body: BookingIn, db: SessionDep):
    get_trip_or_404(db, trip_id)
    save_booking(trip_id, body.model_dump())
    return {'saved': True}


@router.get('/{trip_id}/bookings')
def list_bookings(trip_id: int, db: SessionDep):
    get_trip_or_404(db, trip_id)
    stmt = select(Booking).where(Booking.trip_id == trip_id).order_by(Booking.start)
    bookings = db.scalars(stmt).all()

    results = []
    for booking in bookings:
        results.append({
            'kind': booking.kind,
            'title': booking.title,
            'start': booking.start,
            'end': booking.end,
            'location': booking.location
        })
    return results

