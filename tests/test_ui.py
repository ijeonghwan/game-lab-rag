import os
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from config import ROOT

class UITests(unittest.TestCase):
    def test_missing_key_and_navigation(self):
        with patch.dict(os.environ,{'GMS_KEY':''}):
            app = AppTest.from_file(str(ROOT/'app.py')).run(timeout=30)
            self.assertFalse(app.exception)
            self.assertTrue(any('GMS_KEY' in x.value for x in app.info))
            app.radio[0].set_value('게임 찾기').run()
            self.assertFalse(app.exception)
            self.assertTrue(next(b for b in app.button if b.label=='조건으로 검색').disabled)
            app.radio[0].set_value('시리즈 입문 가이드').run()
            self.assertFalse(app.exception)

    def test_game_histories_and_recommendation_callback(self):
        games = [dict(id='Q1',title='첫 게임',year='2020',series=['시리즈'],wiki_url='https://example.com/1'),
                 dict(id='Q2',title='둘째 게임',year='2021',series=['시리즈'],wiki_url='https://example.com/2')]
        with patch.dict(os.environ,{'GMS_KEY':''}),patch('prep.game_text.load_games',return_value=games):
            app = AppTest.from_file(str(ROOT/'app.py')).run()
            next(b for b in app.button if b.label.startswith('첫 게임')).click().run()
            self.assertEqual(app.session_state.game,'Q1')
            app.session_state.chats['Q1'] = [{'role':'user','content':'첫 게임의 질문'}]
            app.run()
            app.selectbox[0].set_value('Q2').run()
            self.assertNotIn('첫 게임의 질문',[x.value for x in app.markdown])
            app.selectbox[0].set_value('Q1').run()
            self.assertIn('첫 게임의 질문',[x.value for x in app.markdown])
            next(b for b in app.button if b.label=='현재 게임 대화 지우기').click().run()
            self.assertEqual(app.session_state.chats['Q1'],[])

if __name__=='__main__':
    unittest.main()
