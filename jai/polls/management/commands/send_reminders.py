from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.contrib.auth.models import User
from polls.models import Todo
from datetime import date, timedelta

class Command(BaseCommand):
    help = 'Send email reminders for tasks due tomorrow'

    def handle(self, *args, **options):
        tomorrow = date.today() + timedelta(days=1)
        tasks = Todo.objects.filter(due_date=tomorrow, completed=False)
        for task in tasks:
            user = task.user
            if user.email:
                send_mail(
                    subject=f'Reminder: Task "{task.title}" due tomorrow',
                    message=f'Your task "{task.title}" is due tomorrow ({task.due_date}).\n\nDescription: {task.description}\nPriority: {task.priority}',
                    from_email='noreply@todoapp.com',
                    recipient_list=[user.email],
                    fail_silently=False,
                )
                self.stdout.write(f'Sent reminder for task {task.id} to {user.email}')
        self.stdout.write('Done sending reminders.')