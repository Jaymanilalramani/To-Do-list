from datetime import date, timedelta
from io import StringIO

from django.contrib.auth.models import User
from django.core import mail
from django.core.management import call_command
from django.test import TestCase

from polls.models import Todo


class SendRemindersCommandTests(TestCase):
    def setUp(self):
        self.tomorrow = date.today() + timedelta(days=1)
        self.user = User.objects.create_user("owner", password="pw", email="owner@example.com")

    def run_command(self):
        out = StringIO()
        call_command("send_reminders", stdout=out)
        return out.getvalue()

    def test_sends_email_for_task_due_tomorrow(self):
        task = Todo.objects.create(
            user=self.user,
            title="File taxes",
            description="Bring receipts",
            priority="High",
            due_date=self.tomorrow,
        )

        output = self.run_command()

        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.subject, 'Reminder: Task "File taxes" due tomorrow')
        self.assertEqual(message.recipients(), ["owner@example.com"])
        self.assertEqual(message.from_email, "noreply@todoapp.com")
        self.assertIn("Bring receipts", message.body)
        self.assertIn("High", message.body)
        self.assertIn(f"Sent reminder for task {task.pk}", output)
        self.assertIn("Done sending reminders.", output)

    def test_skips_completed_and_other_due_dates(self):
        Todo.objects.create(
            user=self.user, title="Done", due_date=self.tomorrow, completed=True
        )
        Todo.objects.create(user=self.user, title="Today", due_date=date.today())
        Todo.objects.create(
            user=self.user, title="Later", due_date=self.tomorrow + timedelta(days=1)
        )
        Todo.objects.create(user=self.user, title="No due date")

        self.run_command()

        self.assertEqual(mail.outbox, [])

    def test_skips_users_without_email(self):
        no_email = User.objects.create_user("noemail", password="pw")
        Todo.objects.create(user=no_email, title="Task", due_date=self.tomorrow)

        self.run_command()

        self.assertEqual(mail.outbox, [])

    def test_reports_done_when_nothing_to_send(self):
        self.assertIn("Done sending reminders.", self.run_command())
        self.assertEqual(mail.outbox, [])
