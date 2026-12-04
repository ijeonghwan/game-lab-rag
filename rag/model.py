import json
import os
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from config import GMS_BASE_URL, LLM_MODEL, EMBEDDING_MODEL

def api_key():
    key = os.getenv('GMS_KEY', '').strip()
    if not key:
        raise ValueError('.env에 GMS_KEY를 넣어 주세요.')
    return key

def get_model():
    return ChatOpenAI(model=LLM_MODEL, api_key=api_key(), base_url=GMS_BASE_URL,
                      use_responses_api=True, timeout=35, max_retries=1)

def get_embeddings():
    return OpenAIEmbeddings(model=EMBEDDING_MODEL, api_key=api_key(), base_url=GMS_BASE_URL,
                            request_timeout=35, max_retries=1, check_embedding_ctx_length=False)

def text_content(reply):
    if isinstance(reply.content, str):
        return reply.content
    return '\n'.join(x.get('text', '') for x in reply.content if isinstance(x, dict))

def json_list(model, prompt, validate, fallback):
    for attempt in range(2):
        try:
            text = text_content(model.invoke(prompt + ('\n유효한 JSON 배열만 출력하세요.' if attempt else ''))).strip()
            if text.startswith('```'):
                text = text.split('\n', 1)[1].rsplit('```', 1)[0]
            data = json.loads(text)
            if isinstance(data, list) and validate(data):
                return data
        except (ValueError, TypeError, KeyError):
            continue
    return fallback
