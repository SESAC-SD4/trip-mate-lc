# 채팅 화면

## 자리
- 채팅은 일정 상세 화면 안에 둔다. `frontend/src/routes/TripDetail.jsx`가 `<TripChat tripId={id} onDone={…} />`로 그린다
- 채팅 칸은 `frontend/src/components/TripChat.jsx` 하나
- 메뉴의 "채팅" · `/chat` 주소 · `frontend/src/routes/Chat.jsx`를 지운다

## 말풍선
- `TripChat.jsx`의 말풍선 목록은 `const [messages, setMessages] = useState([])` 하나에 둔다
- 줄마다 `{ role: 'user' | 'assistant', content: '…' }` 모양으로 담는다

## 서버로 보내기
- `frontend/src/api.js` — `chatStream(message, tripId, onText, onSources)`. 인자는 이 넷만 둔다
- `TripChat.jsx` — 방금 친 질문 하나와 `tripId`로 `chatStream`을 부른다
- 엔드포인트는 `POST /api/trips/{tripId}/chat`
- 요청 본문은 `{"message": …}`

## 서버에서 받기
- 글 조각 `data: {"text": "…"}` → `onText(text)`
- 답 끝 `data: {"sources": ["글 이름", …]}` → `onSources(sources)` 한 번

## 답이 끝난 뒤
- `TripChat.jsx`는 `await chatStream(…)` 다음 줄에서 `onDone()`을 부른다
- `TripDetail.jsx`의 `onDone`은 일정을 다시 불러온다

## 바꾸지 않는 것
- `backend/`