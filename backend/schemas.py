from datetime import date

from pydantic import BaseModel, ConfigDict, field_validator, model_validator
from typing import Literal

class PlaceListOut(BaseModel):
    """목록용 — 긴 overview는 뺀다."""

    model_config = ConfigDict(from_attributes=True)

    contentid: str
    contenttypeid: str
    title: str
    addr1: str
    firstimage: str
    cpyrhtDivCd: str
    mapx: str
    mapy: str
    modifiedtime: str


class PlaceOut(PlaceListOut):
    """상세용 — 목록 칸에 overview를 더한다."""

    overview: str


class TripIn(BaseModel):
    """일정 만들기 · 고치기 입력. 검증 실패 문장은 main.py가 detail로 내보낸다."""

    title: str
    start_date: date
    end_date: date

    @field_validator('title')
    @classmethod
    def check_title(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError('제목을 입력해 주세요.')
        if len(v) > 100:
            raise ValueError('제목은 100자 이하로 써 주세요.')
        return v

    @model_validator(mode='after')
    def check_dates(self):
        if self.end_date < self.start_date:
            raise ValueError('종료일은 시작일보다 앞설 수 없습니다.')
        return self


class TripOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    start_date: date
    end_date: date


class TripListOut(TripOut):
    place_count: int


class TripPlaceIn(BaseModel):
    contentid: str
    day: int

    @field_validator('day')
    @classmethod
    def check_day(cls, v: int) -> int:
        if v < 1:
            raise ValueError('일차는 1 이상이어야 합니다.')
        return v


class TripPlaceOut(PlaceListOut):
    """장소 목록용 칸 + 몇 일차인지."""

    day: int


class TripDetailOut(TripOut):
    places: list[TripPlaceOut]


class PackingItemIn(BaseModel):
    """준비물 추가 입력."""

    name: str

    @field_validator('name')
    @classmethod
    def check_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError('준비물 이름을 입력해 주세요.')
        if len(v) > 100:
            raise ValueError('준비물 이름은 100자 이하로 써 주세요.')
        return v


class PackingItemCheckIn(BaseModel):
    """준비물 체크 입력."""

    checked: bool


class PackingItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    checked: bool


class MemoIn(BaseModel):
    """메모 추가 입력."""

    content: str

    @field_validator('content')
    @classmethod
    def check_content(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError('메모 내용을 입력해 주세요.')
        if len(v) > 1000:
            raise ValueError('메모는 1000자 이하로 써 주세요.')
        return v


class MemoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    content: str


class ChatMessage(BaseModel):
    role: Literal['user', 'assistant']
    content: str

class ChatIn(BaseModel):
    # messages: list[ChatMessage]
    message: str
    # thread_id: str

