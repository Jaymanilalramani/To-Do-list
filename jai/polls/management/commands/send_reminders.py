from django.core.management.base import BaseCommand, CommandError
from django.core.mail import send_mail
from polls.models import Todo
from datetime import date, timedelta
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Send email reminders for tasks due tomorrow'

    def handle(self, *args, **options):
        tomorrow = date.today() + timedelta(days=1)
        tasks = Todo.objects.filter(due_date=tomorrow, completed=False).select_related('user').exclude(user__email='')
        sent = 0
        failures = []
        for task in tasks:
            user = task.user
            if not user or not user.email:
                continue
            try:
                send_mail(
                    subject=f'Reminder: Task "{task.title}" due tomorrow',
                    message=f'Your task "{task.title}" is due tomorrow ({task.due_date}).\n\nDescription: {task.description}\nPriority: {task.priority}',
                    from_email='noreply@todoapp.com',
                    recipient_list=[user.email],
                    fail_silently=False,
                )
            except Exception:
                logger.exception("Failed to send reminder for task %s", task.id)
                failures.append(task.id)
                self.stderr.write(f'Failed to send reminder for task {task.id}')
                continue
            sent += 1
            self.stdout.write(f'Sent reminder for task {task.id} to {user.email}')
        self.stdout.write(f'Done sending reminders: {sent} sent, {len(failures)} failed.')
        if failures:
            raise CommandError(f'Could not send reminders for tasks: {failures}')
