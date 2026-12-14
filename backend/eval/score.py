import json

import sys
sys.path.append('..')
from ai.store import document_store, reranker

# 평가셋 불러오기
with open('doc_eval.json', encoding='utf-8') as f:
    eval_set = json.load(f)

correct = 0
wrong_questions = []

for item in eval_set:
    question = item['question']
    answer_ids = item['answer_ids']

    # 글 유사도 검색
    candidates = document_store.similarity_search(question, k=20)
    documents = reranker.compress_documents(candidates, question)

    rank = 0
    for idx, document in enumerate(documents, start=1):
        if document.metadata['id'] in answer_ids and rank == 0:
            rank = idx

    if rank > 0:
        correct = correct + 1
        print(f'{rank}위 {question}')
    else:
        wrong_questions.append(question)

print(f'{len(eval_set)}개 중에서 {correct}개 맞춤')
print('틀린질문목록')
for q in wrong_questions:
    print(q)



