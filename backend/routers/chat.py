from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from langchain_anthropic import ChatAnthropic
from schemas import ChatIn
import json
from config import settings

router = APIRouter(prefix='/api/chat', tags=['chat'])
model = ChatAnthropic(model='claude-haiku-5-5', api_key=settings.ANTHROPIC_API_KEY)
# api_key = settings.ANTHROPIC_API_KEY

def sse(data, event=None):
  text = json.dumps(data, ensure_ascii=False)

  # 스트리밍 끝났다는 표시
  if event:
    return f'event: {event}\ndata: {text}\n\n'

  # 스트리밍 진행중일때 앞에 data넣기
  return f'data: {text}\n\n'

@router.post('')
def chat(body: ChatIn):
  messages = body.model_dump()['messages']

  def events():
    for chunk in model.stream(messages):
      if chunk.text:
        yield sse({'text': chunk.text})

    yield sse({}, event='done')

  return StreamingResponse(events(), media_type='text/event-stream')
