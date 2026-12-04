"""MediaWiki와 Wikidata 호출: 전역 호출 간격, 429 Retry-After, 제한된 재시도."""
import html
import os
import re
import threading
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import requests
import config  # .env 로딩

_lock = threading.Lock()
_last_call = 0.0
API = 'https://ko.wikipedia.org/w/api.php'

def user_agent():
    contact = os.getenv('WIKI_CONTACT', '').strip()
    if contact and (not contact.isascii() or '\n' in contact or '\r' in contact):
        raise ValueError('WIKI_CONTACT는 영문 이메일 또는 URL이어야 합니다.')
    return f'GameLab/0.1 ({contact}) python-requests' if contact else 'GameLab/0.1 python-requests'

def retry_seconds(value, default):
    if not value:
        return default
    try:
        return max(0, float(value))
    except ValueError:
        try:
            return max(0, (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds())
        except (ValueError, TypeError):
            return default

def request_json(url, params):
    global _last_call
    headers = {'User-Agent': user_agent(), 'Accept': 'application/json'}
    # 한 프로세스의 모든 사용자 세션에서 호출 간격을 공유한다.
    for attempt in range(5):
        with _lock:
            interval = 0.5 if os.getenv('WIKI_CONTACT') else 6.1
            time.sleep(max(0, interval - (time.monotonic() - _last_call)))
            _last_call = time.monotonic()
            try:
                response = requests.get(url, params=params, headers=headers, timeout=25)
            except (requests.Timeout, requests.ConnectionError):
                if attempt == 4:
                    raise
                continue
        if response.status_code in (429, 502, 503, 504) and attempt < 4:
            time.sleep(retry_seconds(response.headers.get('Retry-After'), 2 ** (attempt + 1)))
            continue
        response.raise_for_status()
        result = response.json()
        if 'error' in result:
            raise RuntimeError('외부 API가 오류를 반환했습니다.')
        return result
    raise RuntimeError('외부 API 재시도 한도를 초과했습니다.')

def search(query, limit=5):
    result = request_json(API, {'action': 'query', 'list': 'search', 'srsearch': query,
                               'srlimit': limit, 'format': 'json', 'formatversion': 2})
    return [{'page_id': x['pageid'], 'title': x['title'],
             'snippet': html.unescape(re.sub('<[^>]+>', '', x.get('snippet', '')))}
            for x in result.get('query', {}).get('search', [])]

def fetch_page(title):
    result = request_json(API, {'action': 'query', 'prop': 'extracts|info|pageprops',
                               'titles': title, 'explaintext': 1, 'inprop': 'url',
                               'redirects': 1, 'format': 'json', 'formatversion': 2})
    pages = result.get('query', {}).get('pages', [])
    if not pages or pages[0].get('missing') or not pages[0].get('extract', '').strip():
        return None
    p = pages[0]
    return {'page_id': p['pageid'], 'title': p['title'], 'url': p['fullurl'],
            'text': p['extract'], 'disambiguation': 'disambiguation' in p.get('pageprops', {})}
