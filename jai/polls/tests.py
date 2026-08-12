from datetime import date

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Todo


class TodoViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice', password='pw')
        self.other = User.objects.create_user('bob', password='pw')
        self.client.login(username='alice', password='pw')
        self.task = Todo.objects.create(user=self.user, title='Mine', priority='High', due_date=date.today())
        self.foreign = Todo.objects.create(user=self.other, title='Theirs')

    def test_list_shows_only_own_tasks(self):
        response = self.client.get(reverse('todo_list'))
        self.assertContains(response, 'Mine')
        self.assertNotContains(response, 'Theirs')

    def test_list_filters_by_priority(self):
        Todo.objects.create(user=self.user, title='Low one', priority='Low')
        response = self.client.get(reverse('todo_list'), {'priority': 'High'})
        self.assertContains(response, 'Mine')
        self.assertNotContains(response, 'Low one')

    def test_cannot_edit_other_users_task(self):
        response = self.client.get(reverse('todo_edit', args=[self.foreign.pk]))
        self.assertEqual(response.status_code, 404)

    def test_toggle_complete(self):
        self.client.get(reverse('toggle_complete', args=[self.task.pk]))
        self.task.refresh_from_db()
        self.assertTrue(self.task.completed)

    def test_batch_complete(self):
        self.client.post(reverse('batch_action'), {'action': 'complete', 'task_ids': [self.task.pk, self.foreign.pk]})
        self.task.refresh_from_db()
        self.foreign.refresh_from_db()
        self.assertTrue(self.task.completed)
        self.assertFalse(self.foreign.completed)

    def test_export_csv(self):
        response = self.client.get(reverse('export_tasks'))
        body = response.content.decode()
        self.assertIn('Title,Description,Priority,Due Date,Completed,Category,Tags', body)
        self.assertIn('Mine', body)
        self.assertNotIn('Theirs', body)

    def test_analytics_data(self):
        data = self.client.get(reverse('analytics_data')).json()
        self.assertEqual(data['total'], 1)
        self.assertEqual(data['priority'], {'High': 1, 'Medium': 0, 'Low': 0})
        self.assertEqual(data['category'], {'Work': 0, 'Personal': 0, 'Shopping': 0})

    def test_calendar_data(self):
        events = self.client.get(reverse('calendar_data')).json()
        self.assertEqual([event['title'] for event in events], ['Mine'])

    def test_add_task_parses_due_date_from_title(self):
        self.client.post(reverse('todo_add'), {'title': 'Call mum tomorrow', 'priority': 'Medium'})
        todo = Todo.objects.get(title='Call mum tomorrow')
        self.assertIsNotNone(todo.due_date)

    def test_signup_creates_user(self):
        self.client.logout()
        self.client.post(reverse('signup'), {
            'username': 'carol',
            'password1': 'sup3rs3cret!',
            'password2': 'sup3rs3cret!',
        })
        self.assertTrue(User.objects.filter(username='carol').exists())
