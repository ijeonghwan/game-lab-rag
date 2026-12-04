import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject
from prep.pdf_documents import extract_pdf_pages
from services.documents import import_pdf
from services.research import compare_search,run_comparison,comparison_markdown
from services.export import conversation_markdown
from rag.collect import collect_documents
from store.vector_store import Store
from tests.test_core import TestEmbeddings,GAME,PAGE,FakeModel
import config

def pdf_fixture():
    writer = PdfWriter()
    for text in ['Game manual: Released in 2020.','The game supports two players.']:
        page = writer.add_blank_page(width=612,height=792)
        font = DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
        page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):font})})
        stream = DecodedStreamObject()
        stream.set_data(f'BT /F1 12 Tf 72 720 Td ({text}) Tj ET'.encode())
        page[NameObject('/Contents')] = writer._add_object(stream)
    data = io.BytesIO()
    writer.write(data)
    return data.getvalue()

class ImprovementTests(unittest.TestCase):
    def test_own_page_survives_related_fetch_failure(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
            store = Store(TestEmbeddings(),Path(temp)/'db')
            store.index_games([GAME])
            with patch.object(config,'WIKI_CACHE',Path(temp)/'cache'),patch('rag.collect.wiki_client.fetch_page',side_effect=[PAGE,RuntimeError('network')]),patch('rag.collect.wiki_client.search',return_value=[{'page_id':99,'title':'관련 문서','snippet':'요약'}]):
                result = collect_documents(GAME,'출시',FakeModel(['[]','[1]']),store)
                self.assertIn(GAME['title'],result['titles'])
                self.assertGreater(store.counts()['wiki'],0)

    def test_pdf_extraction_and_validation(self):
        fingerprint,pages = extract_pdf_pages(pdf_fixture(),'../../manual.pdf','https://example.com/manual.pdf','공개 매뉴얼')
        self.assertEqual(len(pages),2)
        self.assertEqual(pages[0]['file_name'],'manual.pdf')
        self.assertEqual(pages[1]['page_number'],2)
        self.assertIn('two players',pages[1]['text'])
        for invalid in [b'not a pdf',b'%PDF-'+b'0'*(10*1024*1024)]:
            with self.assertRaises(ValueError):
                extract_pdf_pages(invalid,'bad.pdf')
        with self.assertRaises(ValueError):
            extract_pdf_pages(pdf_fixture(),'manual.pdf','file:///private.pdf')
        writer = PdfWriter()
        writer.add_blank_page(100,100)
        writer.encrypt('secret')
        data = io.BytesIO()
        writer.write(data)
        with self.assertRaisesRegex(ValueError,'암호화'):
            extract_pdf_pages(data.getvalue(),'encrypted.pdf')

    def test_pdf_mixed_sources_idempotency_and_game_scope(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
            store = Store(TestEmbeddings(),Path(temp)/'db')
            other = {**GAME,'id':'Q201','title':'다른 게임'}
            store.index_games([GAME,other])
            store.index_page(GAME,PAGE,'위키')
            with patch.object(config,'DATA',Path(temp)/'data'):
                first = import_pdf(GAME,pdf_fixture(),'manual.pdf',store,license_note='테스트용')
                count = store.counts()['wiki']
                second = import_pdf(GAME,pdf_fixture(),'manual.pdf',store,license_note='테스트용')
                self.assertFalse(first['cached'])
                self.assertTrue(second['cached'])
                self.assertEqual(store.counts()['wiki'],count)
                import_pdf(other,pdf_fixture(),'manual.pdf',store,license_note='테스트용')
            sources = store.retrieve(GAME,'players',k=20)
            self.assertEqual(sources[0]['source_type'],'게임 메타데이터')
            self.assertTrue(all(s['game_id']==GAME['id'] for s in sources))
            pdf = next(s for s in sources if s['source_type']=='PDF')
            self.assertIn(pdf['page_number'],(1,2))
            self.assertEqual(pdf['file_name'],'manual.pdf')
            types = {row['출처'] for row in store.document_inventory(GAME['id'])}
            self.assertEqual(types,{'PDF','위키백과'})

    def test_research_controls_and_report(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
            store = Store(TestEmbeddings(),Path(temp)/'db')
            store.index_games([GAME])
            store.index_page(GAME,PAGE,'테스트')
            comparison = compare_search(store,GAME,'출시',k=3)
            self.assertIn('mmr',comparison)
            with self.assertRaises(ValueError):
                store.retrieve(GAME,'출시',search_type='unknown')
            with patch('rag.graph.collect_documents',return_value={'titles':[GAME['title']],'audit':[]}):
                result = run_comparison(store,FakeModel(['기본 답변','2020년입니다. [근거 1]']),GAME,'출시',search_type='mmr',k=3)
            self.assertEqual(result['search_type'],'mmr')
            self.assertEqual(result['top_k'],3)
            self.assertEqual(result['cited_count'],1)
            report = comparison_markdown(result)
            self.assertIn('기본 답변',report)
            self.assertIn('사실 정확성: 미평가',report)
            exported = conversation_markdown(GAME,[{'role':'assistant','content':result['answer'],'sources':result['sources']}])
            self.assertIn('https://www.wikidata.org',exported)

    def test_new_views_without_key(self):
        from streamlit.testing.v1 import AppTest
        with patch.dict(os.environ,{'GMS_KEY':''}):
            app = AppTest.from_file(str(config.ROOT/'app.py')).run()
            from prep.game_text import load_games
            app.selectbox[0].set_value(load_games()[0]['id']).run()
            for name in ['검색·답변 비교','내 게임 자료 추가']:
                app.radio[0].set_value(name).run()
                self.assertFalse(app.exception)

if __name__=='__main__':
    unittest.main()
