from fastapi import APIRouter, UploadFile
from deps import SessionDep
from routers.trips import get_trip_or_404
from pypdf import PdfReader
from io import BytesIO
from ai.upload_graph import graph
from sqlalchemy import select
from models import PdfChunk

router = APIRouter(prefix='/api/trips', tags=['uploads'])

@router.post('/{trip_id}/uploads')
async def upload(trip_id: int, file: UploadFile, db: SessionDep):
    get_trip_or_404(db, trip_id)

    data = await file.read()
    reader = PdfReader(BytesIO(data))
    pages = []

    for page in reader.pages:
        pages.append(page.extract_text())

    result = graph.invoke({'trip_id': trip_id, 'file_name': file.filename, 'pages': pages})
    return {
        'kind': result['kind'],
        'file_name': file.filename,
        'pages': len(pages),
        'chunks': result['chunk_count']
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





