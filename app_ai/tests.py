import json
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase

from app_admin.models import SysSetting
from app_api.token_auth import generate_token
from app_doc.models import Project


class AIChatTokenProjectScopeTest(TestCase):
    """AI 对话接口对 Token 限定文集范围的回归测试"""

    def setUp(self):
        self.user = User.objects.create_user('aiuser', password='pwd')
        self.project_a = Project.objects.create(name='project-a', intro='', create_user=self.user)
        self.project_b = Project.objects.create(name='project-b', intro='', create_user=self.user)
        SysSetting.objects.create(types='ai', name='ai_status', value='1')
        _, self.raw_token = generate_token(
            self.user, scopes=['doc:read'], project_ids=[self.project_a.id],
        )
        self.headers = {'HTTP_AUTHORIZATION': 'Bearer ' + self.raw_token}

    def _post_chat(self, payload):
        return self.client.post(
            '/api/ai_chat_stream/',
            data=json.dumps(payload),
            content_type='application/json',
            **self.headers,
        )

    def test_rejects_project_outside_token_scope(self):
        """Token 仅授权文集 A 时指定文集 B 必须返回 SSE 错误且不调用检索"""
        with patch('app_ai.util.llm_wiki.ask_ai_stream') as mocked_ask:
            resp = self._post_chat({
                'inputs': {'query': 'hello', 'project_ids': [self.project_b.id]},
            })
            body = b''.join(resp.streaming_content).decode('utf-8')
            mocked_ask.assert_not_called()
        event = json.loads(body.split('data: ', 1)[1])
        self.assertEqual(event.get('event'), 'error')
        self.assertIn('Token 未被授权访问所选文集', event.get('message', ''))

    def test_defaults_to_token_project_scope(self):
        """未指定 project_ids 时检索范围限制在 Token 授权文集内"""
        captured = {}

        def fake_ask(query, user, project_ids, prompt_id=None):
            captured['project_ids'] = project_ids
            yield {'event': 'message_end', 'metadata': {'retriever_resources': []}}

        with patch('app_ai.util.llm_wiki.ask_ai_stream', side_effect=fake_ask):
            resp = self._post_chat({'inputs': {'query': 'hello'}})
            body = b''.join(resp.streaming_content).decode('utf-8')
        self.assertIn('message_end', body)
        self.assertEqual(captured.get('project_ids'), [self.project_a.id])
