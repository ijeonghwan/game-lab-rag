import json
import os
import unittest
from unittest.mock import patch
import httpx
from langchain_openai import ChatOpenAI
from rag.model import get_model,text_content

class ResponsesTests(unittest.TestCase):
    def test_actual_wire_format(self):
        requests = []
        def handle(request):
            requests.append((str(request.url),json.loads(request.content)))
            return httpx.Response(200,json={
                'id':'resp_test','object':'response','created_at':0,'status':'completed',
                'model':'gpt-6-luna','output':[{'id':'msg_test','type':'message',
                    'role':'assistant','status':'completed','content':[
                        {'type':'output_text','text':'Hello, World!','annotations':[]}]}],
                'parallel_tool_calls':True,'tool_choice':'auto','tools':[]})
        with httpx.Client(transport=httpx.MockTransport(handle)) as client:
            def factory(**kwargs):
                return ChatOpenAI(**kwargs,http_client=client)
            with patch.dict(os.environ,{'GMS_KEY':'unit-test-key'}),patch('rag.model.ChatOpenAI',side_effect=factory):
                model = get_model()
                for payload in ['Hello, World!',[
                    {'role':'system','content':'한국어로 답하세요.'},
                    {'role':'user','content':'질문'},
                    {'role':'assistant','content':'이전 답변'},
                    {'role':'user','content':'추가 질문'}]]:
                    self.assertEqual(text_content(model.invoke(payload)),'Hello, World!')
        self.assertEqual(len(requests),2)
        for url,body in requests:
            self.assertTrue(url.endswith('/v1/responses'))
            self.assertEqual(body['model'],'gpt-6-luna')
            self.assertIn('input',body)
            self.assertNotIn('messages',body)

if __name__=='__main__':
    unittest.main()
