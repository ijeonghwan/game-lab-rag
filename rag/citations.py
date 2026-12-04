"""step7의 cited_sources를 분리. 모델이 존재하지 않는 번호를 만들면 답변을 거절한다."""
import re
CITE_PATTERN = re.compile(r'\[근거\s*([\d,\s]+)\]')

def citation_numbers(answer):
    return {int(n) for group in CITE_PATTERN.findall(answer) for n in group.split(',') if n.strip().isdigit()}

def cited_sources(answer, sources):
    numbers = citation_numbers(answer)
    return [(i,s) for i,s in enumerate(sources, 1) if i in numbers]

def validate_citations(answer, sources):
    if any(n < 1 or n > len(sources) for n in citation_numbers(answer)):
        return '근거 번호를 검증하지 못했습니다. 문서에서 확인되지 않습니다.'
    return answer
