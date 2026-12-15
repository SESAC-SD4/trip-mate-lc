# 여행 서류 올리기 화면

## 자리
- 일정 상세 화면 `frontend/src/routes/TripDetail.jsx`의 오른쪽 열, 채팅 칸 아래에 둔다
- 화면은 `frontend/src/components/TripUploads.jsx` 하나. `TripDetail.jsx`가 `<TripUploads tripId={id} />`로 그린다

## 서버로 보내기
- `frontend/src/api.js`에 함수 둘을 더한다
  - `uploadFile(tripId, file)`은 `POST /api/trips/{tripId}/uploads`로 파일을 보낸다. 요청 본문은 `FormData`로 만든다. 파일을 담는 필드 이름은 `file`이다
  - `getUploads(tripId)`는 `GET /api/trips/{tripId}/uploads`로 목록을 가져온다
- `uploadFile`은 `fetch`로 따로 부른다. `Content-Type`을 직접 넣지 않는다
- 이미 있는 `api()` 함수는 고치지 않는다

## 서버 응답
- 올리기: `{"kind": "예약 확인서" | "안내 문서" | "관련 없음" | "글 없음", "file_name": "…", "pages": 3, "chunks": 6}`
- 목록: `[{"file_name": "…"}, …]`

## 화면
- 제목 "여행 서류"와 [여행 서류 올리기] 버튼. 버튼을 누르면 PDF만 고르는 파일 창이 열린다
- 올리는 동안 "읽는 중…"
- 올린 뒤 결과 문구 하나
  - 안내 문서: "`파일 이름` n쪽을 저장했습니다. 채팅에서 물어보세요"
  - 예약 확인서: "예약 확인서는 아직 일정에 넣지 않습니다"
  - 관련 없음: "여행 서류가 아닙니다"
  - 글 없음: "글을 읽을 수 없는 PDF입니다. 스캔한 파일일 수 있습니다"
- 그 아래 안내 문서 목록(파일 이름). 화면을 열 때와 올린 뒤에 다시 불러온다
- 모양은 지금 화면처럼 Bootstrap 카드

## 바꾸지 않는 것
- `backend/`
- `TripChat.jsx`