from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from polls.models import Subtask, Todo


class TodoModelTests(TestCase):
    def test_str_returns_title(self):
        self.assertEqual(str(Todo(title="Write tests")), "Write tests")

    def test_defaults(self):
        todo = Todo.objects.create(title="Defaults")
        self.assertEqual(todo.priority, "Medium")
        self.assertEqual(todo.recurrence, "none")
        self.assertEqual(todo.order, 0)
        self.assertFalse(todo.completed)
        self.assertEqual(todo.description, "")
        self.assertEqual(todo.category, "")
        self.assertEqual(todo.tags, "")
        self.assertIsNone(todo.user)
        self.assertIsNone(todo.due_date)
        self.assertIsNone(todo.parent)
        self.assertLessEqual(todo.created_at, timezone.now())

    def test_user_related_name_and_cascade_delete(self):
        user = User.objects.create_user("owner", password="pw")
        todo = Todo.objects.create(title="Owned", user=user)
        self.assertEqual(list(user.todos.all()), [todo])
        user.delete()
        self.assertFalse(Todo.objects.filter(pk=todo.pk).exists())

    def test_parent_child_relation_and_cascade_delete(self):
        parent = Todo.objects.create(title="Parent")
        child = Todo.objects.create(title="Child", parent=parent)
        self.assertEqual(list(parent.subtasks.all()), [child])
        parent.delete()
        self.assertFalse(Todo.objects.filter(pk=child.pk).exists())


class SubtaskModelTests(TestCase):
    def setUp(self):
        self.todo = Todo.objects.create(title="Parent task")

    def test_str_returns_title(self):
        self.assertEqual(str(Subtask(title="Step 1")), "Step 1")

    def test_defaults_and_related_name(self):
        subtask = Subtask.objects.create(todo=self.todo, title="Step 1")
        self.assertFalse(subtask.completed)
        self.assertIsNotNone(subtask.created_at)
        self.assertEqual(list(self.todo.subtask_items.all()), [subtask])

    def test_deleting_todo_cascades_to_subtasks(self):
        subtask = Subtask.objects.create(todo=self.todo, title="Step 1")
        self.todo.delete()
        self.assertFalse(Subtask.objects.filter(pk=subtask.pk).exists())
