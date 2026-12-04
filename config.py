"""프로젝트 루트 기준 설정. 실행한 터미널 위치에 의존하지 않는다."""
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / '.env')
DATA = ROOT / 'data'
DB_PATH = ROOT / '.chroma'
WIKI_CACHE = DATA / 'wiki_cache'
GMS_BASE_URL = os.getenv('GMS_BASE_URL', 'https://gms.ssafy.io/gmsapi/api.openai.com/v1/')
LLM_MODEL = os.getenv('LLM_MODEL', 'gpt-6-luna')
EMBEDDING_MODEL = os.getenv('EMBEDDING_MODEL', 'text-embedding-3-small')
CHUNK_SIZE = int(os.getenv('CHUNK_SIZE', '1000'))
CHUNK_OVERLAP = int(os.getenv('CHUNK_OVERLAP', '200'))
TOP_K_WIKI = int(os.getenv('TOP_K_WIKI', '5'))
SEARCH_TYPE = os.getenv('SEARCH_TYPE', 'similarity')
MMR_FETCH_K = 20
MMR_LAMBDA = 0.5
MAX_QUERIES = 3
MAX_CANDIDATES = 5
HISTORY_TURNS = 6
if not 0 <= CHUNK_OVERLAP < CHUNK_SIZE:
    raise ValueError('CHUNK_OVERLAP은 0 이상 CHUNK_SIZE 미만이어야 합니다.')
if SEARCH_TYPE not in ('similarity', 'mmr') or TOP_K_WIKI < 1:
    raise ValueError('검색 설정을 확인하세요.')
