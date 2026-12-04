import json
import unittest
from config import DATA
from prep.game_text import load_games,game_text

class DataTests(unittest.TestCase):
    def test_real_dataset_and_schema(self):
        games = load_games()
        self.assertGreaterEqual(len(games),100)
        self.assertEqual(len(games),len({g['id'] for g in games}))
        for game in games:
            self.assertTrue(game['id'].startswith('Q'))
            self.assertTrue(game['wiki_url'].startswith('https://ko.wikipedia.org/'))
            self.assertTrue(game['wiki_title'])
            self.assertIsInstance(game['series'],list)
        for label in ['제목','원제','출시','개발','배급','장르','플랫폼','모드','시리즈','소개']:
            self.assertIn(label+':',game_text(games[0]))

    def test_public_seed_documents(self):
        files = list((DATA/'wiki_seed').glob('*.json'))
        self.assertEqual(len(files),5)
        for path in files:
            cache = json.loads(path.read_text(encoding='utf-8'))
            self.assertEqual(cache['origin'],'public_wikipedia_seed')
            for page in cache['pages']:
                self.assertTrue(page['text'].strip())
                self.assertTrue(page['url'].startswith('https://ko.wikipedia.org/'))

if __name__=='__main__':
    unittest.main()
