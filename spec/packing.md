# trip-mate 스펙 — 준비물

공통(원칙 · 상태 코드 · 테스트 돌리기)은 `spec/places.md`의 '공통'을 따른다.

## 준비물

| 메서드 · 주소 | 요청 본문 | 성공 | 실패 |
| --- | --- | --- | --- |
| `GET /api/trips/{id}/packing-items` | | 200 · 준비물 배열 | 404(일정) |
| `POST /api/trips/{id}/packing-items` | `{name}` | 201 · 준비물 | 404(일정) · 422 |
| `PATCH /api/trips/{id}/packing-items/{item_id}` | `{checked}` | 200 · 준비물 | 404(일정 · 그 일정의 준비물이 아님) · 422 |

- 준비물: `id`(정수) · `name` · `checked`(true / false)
- 새 준비물의 `checked`는 `false`다
- `name`은 앞뒤 공백을 뺀 뒤 1자 이상 100자 이하. 아니면 422
- `checked`는 true / false만 받는다. 아니면 422
- 다른 일정의 준비물 번호를 넣으면 404다
- 일정을 지우면 준비물도 같이 사라진다
- 목록은 넣은 순서(`id` 순)다. 준비물이 없으면 빈 배열
- 이번에는 읽기 · 추가 · 체크만 만든다. 이름 고치기 · 삭제는 아직 없다
- 체크한 준비물에 삭제선을 긋는 것은 화면이 한다. 서버는 `checked`만 저장한다
