"""텍스트 PDF를 쪽별로 추출. 파일 경로와 문서 속 지시를 실행하지 않는다."""
from hashlib import sha256
from io import BytesIO
from pathlib import PureWindowsPath
from urllib.parse import urlparse
from pypdf import PdfReader

MAX_BYTES = 10*1024*1024
MAX_PAGES = 100
MAX_TEXT = 1_000_000

def extract_pdf_pages(data,filename,source_url='',license_note=''):
    if not data or len(data)>MAX_BYTES or not data.startswith(b'%PDF-'):
        raise ValueError('10MB 이하의 PDF 파일을 선택해 주세요.')
    if source_url:
        url = urlparse(source_url)
        if url.scheme not in ('https','http') or not url.netloc or url.username or url.password:
            raise ValueError('원문 주소는 http 또는 https 웹 주소로 입력해 주세요.')
    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted:
            raise ValueError('암호화되지 않은 PDF를 사용해 주세요.')
        if len(reader.pages)>MAX_PAGES:
            raise ValueError('PDF는 100쪽 이하로 나누어 올려 주세요.')
        name = PureWindowsPath(filename).name.replace('\n',' ').replace('\r',' ')[:150]
        fingerprint = sha256(data).hexdigest()
        pages,characters = [],0
        for number,page in enumerate(reader.pages,1):
            text = (page.extract_text() or '').strip()
            if not text:
                continue
            characters += len(text)
            if characters>MAX_TEXT:
                raise ValueError('추출한 본문이 너무 큽니다. PDF를 나누어 주세요.')
            pages.append({'page_id':f'pdf-{fingerprint}-p{number}', 'title':f'{name} p.{number}',
                'url':source_url,'text':text,'source_type':'PDF','file_name':name,
                'page_number':number,'license':license_note.strip()[:300]})
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError('PDF를 읽지 못했습니다. 텍스트가 포함된 PDF인지 확인해 주세요.') from exc
    if not pages:
        raise ValueError('추출할 텍스트가 없습니다. 스캔본 대신 텍스트 PDF를 사용해 주세요.')
    return fingerprint,pages
