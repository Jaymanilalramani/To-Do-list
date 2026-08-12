import json

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Todo


class TodoSecurityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('owner', password='pw-for-tests-1')
        self.other = User.objects.create_user('intruder', password='pw-for-tests-2')
        self.todo = Todo.objects.create(user=self.user, title='mine')

    def test_views_require_login(self):
        for url in [reverse('todo_list'), reverse('calendar_data'), reverse('analytics_data'),
                    reverse('export_tasks')]:
            self.assertEqual(self.client.get(url).status_code, 302)

    def test_state_changing_views_reject_get(self):
        self.client.force_login(self.user)
        for url in [reverse('todo_delete', args=[self.todo.pk]),
                    reverse('toggle_complete', args=[self.todo.pk]),
                    reverse('toggle_theme'),
                    reverse('reorder_tasks'),
                    reverse('batch_action')]:
            self.assertEqual(self.client.get(url).status_code, 405, url)

    def test_voice_add_requires_csrf_token(self):
        self.client.force_login(self.user)
        client = self.client_class(enforce_csrf_checks=True)
        client.force_login(self.user)
        response = client.post(reverse('voice_add'), data=json.dumps({'text': 'buy milk'}),
                               content_type='application/json')
        self.assertEqual(response.status_code, 403)

    def test_voice_add_rejects_invalid_payloads(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(reverse('voice_add'), data='not json',
                                          content_type='application/json').status_code, 400)
        self.assertEqual(self.client.post(reverse('voice_add'), data=json.dumps({'text': '  '}),
                                          content_type='application/json').status_code, 400)
        self.assertEqual(Todo.objects.filter(user=self.user).count(), 1)

    def test_voice_add_creates_task(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('voice_add'), data=json.dumps({'text': 'call bank tomorrow'}),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Todo.objects.filter(user=self.user, title='call bank tomorrow').exists())

    def test_cannot_touch_other_users_task(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(reverse('todo_delete', args=[self.todo.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('toggle_complete', args=[self.todo.pk])).status_code, 404)
        self.assertTrue(Todo.objects.filter(pk=self.todo.pk).exists())

    def test_reorder_and_batch_ignore_non_numeric_ids(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(reverse('reorder_tasks'),
                                          {'task_order': f'abc,{self.todo.pk}'}).status_code, 302)
        self.assertEqual(self.client.post(reverse('batch_action'),
                                          {'action': 'complete', 'task_ids': ['abc']}).status_code, 302)
        self.todo.refresh_from_db()
        self.assertFalse(self.todo.completed)

    def test_toggle_theme_ignores_external_referer(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('toggle_theme'), HTTP_REFERER='https://evil.example/x')
        self.assertEqual(response['Location'], reverse('todo_list'))
