from datetime import date, timedelta
from io import StringIO
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.urls import reverse

from .models import Todo
from .utils import smart_parse_due_date


class SmartParseDueDateTests(TestCase):
    def test_non_string_input_returns_none(self):
        self.assertIsNone(smart_parse_due_date(None))

    def test_out_of_range_offset_returns_none(self):
        self.assertIsNone(smart_parse_due_date('do it in 999999999999 days'))

    def test_relative_offset(self):
        self.assertEqual(smart_parse_due_date('in 3 days'), date.today() + timedelta(days=3))


class VoiceAddTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice', password='secret-pass-123')
        self.client.force_login(self.user)

    def test_malformed_json_returns_400(self):
        response = self.client.post(reverse('voice_add'), data='{not json', content_type='application/json')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['status'], 'error')
        self.assertFalse(Todo.objects.exists())

    def test_blank_text_returns_400(self):
        response = self.client.post(reverse('voice_add'), data='{"text": "   "}', content_type='application/json')
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Todo.objects.exists())

    def test_get_is_rejected(self):
        self.assertEqual(self.client.get(reverse('voice_add')).status_code, 405)

    def test_valid_request_creates_task(self):
        response = self.client.post(reverse('voice_add'), data='{"text": "call mom tomorrow"}', content_type='application/json')
        self.assertEqual(response.status_code, 200)
        todo = Todo.objects.get(user=self.user)
        self.assertEqual(todo.due_date, date.today() + timedelta(days=1))


class ReorderAndBatchTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('bob', password='secret-pass-123')
        self.client.force_login(self.user)
        self.todo = Todo.objects.create(user=self.user, title='task')

    def test_invalid_ids_do_not_raise(self):
        response = self.client.post(reverse('reorder_tasks'), {'task_order': 'abc,2'}, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'could not be saved')

    def test_reorder_reports_missing_tasks(self):
        response = self.client.post(reverse('reorder_tasks'), {'task_order': f'{self.todo.id},999'}, follow=True)
        self.assertContains(response, 'could not be reordered')

    def test_unknown_batch_action_reports_error(self):
        response = self.client.post(
            reverse('batch_action'), {'action': 'nuke', 'task_ids': [self.todo.id]}, follow=True
        )
        self.assertContains(response, 'Unknown bulk action')
        self.assertTrue(Todo.objects.filter(pk=self.todo.pk).exists())

    def test_batch_invalid_ids_report_error(self):
        response = self.client.post(
            reverse('batch_action'), {'action': 'delete', 'task_ids': ['x']}, follow=True
        )
        self.assertContains(response, 'submitted data was invalid')
        self.assertTrue(Todo.objects.filter(pk=self.todo.pk).exists())


class SendRemindersTests(TestCase):
    def test_failed_send_does_not_stop_other_reminders(self):
        tomorrow = date.today() + timedelta(days=1)
        for name in ('carol', 'dave'):
            user = User.objects.create_user(name, email=f'{name}@example.com', password='secret-pass-123')
            Todo.objects.create(user=user, title=f'{name} task', due_date=tomorrow)

        recipients = []

        def flaky_send_mail(*args, recipient_list, **kwargs):
            recipients.append(recipient_list)
            if len(recipients) == 1:
                raise OSError('smtp down')

        with patch('polls.management.commands.send_reminders.send_mail', flaky_send_mail):
            with self.assertRaises(CommandError):
                call_command('send_reminders', verbosity=0, stdout=StringIO(), stderr=StringIO())

        self.assertEqual(len(recipients), 2)

    def test_users_without_email_are_skipped(self):
        user = User.objects.create_user('erin', password='secret-pass-123')
        Todo.objects.create(user=user, title='no email', due_date=date.today() + timedelta(days=1))
        with patch('polls.management.commands.send_reminders.send_mail') as send:
            call_command('send_reminders', verbosity=0, stdout=StringIO())
        send.assert_not_called()
