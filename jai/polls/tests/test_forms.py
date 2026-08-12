from datetime import date

from django.test import TestCase

from polls.forms import TodoForm


class TodoFormTests(TestCase):
    def test_title_is_required(self):
        form = TodoForm(data={})
        self.assertFalse(form.is_valid())
        self.assertIn("title", form.errors)

    def test_valid_with_title_and_priority(self):
        form = TodoForm(data={"title": "Buy milk", "priority": "Medium"})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertIsNone(form.cleaned_data["due_date"])

    def test_priority_is_required_despite_model_default(self):
        form = TodoForm(data={"title": "Buy milk"})
        self.assertFalse(form.is_valid())
        self.assertIn("priority", form.errors)

    def test_due_date_widget_is_html_date_input(self):
        self.assertEqual(TodoForm().fields["due_date"].widget.input_type, "date")

    def test_invalid_priority_choice_rejected(self):
        form = TodoForm(data={"title": "Task", "priority": "Urgent"})
        self.assertFalse(form.is_valid())
        self.assertIn("priority", form.errors)

    def test_saves_all_editable_fields(self):
        form = TodoForm(
            data={
                "title": "Task",
                "description": "Details",
                "priority": "High",
                "due_date": "2030-01-02",
                "category": "Work",
                "tags": "work,urgent",
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        todo = form.save()
        self.assertEqual(todo.due_date, date(2030, 1, 2))
        self.assertEqual(todo.priority, "High")
        self.assertEqual(todo.category, "Work")
        self.assertEqual(todo.tags, "work,urgent")

    def test_completed_is_not_editable_through_form(self):
        self.assertNotIn("completed", TodoForm().fields)
