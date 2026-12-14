import json
import sys

sys.path.append('..')  # backend 폴더에서 ai를 찾게

from ai.llm import model
from ai.store import document_store

# 평가셋: 질문과 정답 글 id
with open('doc_eval.json', encoding='utf-8') as f:
    eval_set = json.load(f)

correct = 0
wrong_questions = []

for item in eval_set:
    question = item['question']
    answer_ids = item['answer_ids']

    # 질문으로 소개 글을 먼저 쓴다
    prompt = f'다음 질문에 답하는 경주 장소 소개 글을 세 문장으로 써 줘. 글만 써.\n질문: {question}'
    response = model.invoke(prompt)

    # 쓴 글로 글 검색 다섯 개
    documents = document_store.similarity_search(response.text, k=5)

    rank = 0
    for position, document in enumerate(documents, start=1):
        if document.id in answer_ids and rank == 0:
            rank = position

    if rank > 0:
        correct = correct + 1
        print(f'{rank}위  {question}')
    else:
        wrong_questions.append(question)
        print(f'없음  {question}')
        print('  쓴 글:', response.text)

print(f'{len(eval_set)}개 중 {correct}개')
print('틀린 질문:')
for question in wrong_questions:
    print('-', question)