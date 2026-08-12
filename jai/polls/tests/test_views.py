import csv
import json
from datetime import date, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from polls.models import Todo


class AuthRequiredTests(TestCase):
    def test_login_required_views_redirect_anonymous_users(self):
        todo = Todo.objects.create(title="Task")
        urls = [
            reverse("todo_list"),
            reverse("todo_add"),
            reverse("todo_edit", args=[todo.pk]),
            reverse("todo_delete", args=[todo.pk]),
            reverse("toggle_complete", args=[todo.pk]),
            reverse("toggle_theme"),
            reverse("reorder_tasks"),
            reverse("export_tasks"),
            reverse("voice_add"),
            reverse("batch_action"),
            reverse("calendar"),
            reverse("calendar_data"),
            reverse("analytics"),
            reverse("analytics_data"),
        ]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn("/accounts/login/", response["Location"])


class SignupViewTests(TestCase):
    url = reverse("signup")

    def test_get_renders_form(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "registration/signup.html")
        self.assertIn("form", response.context)

    def test_post_creates_user_and_logs_in(self):
        response = self.client.post(
            self.url,
            {"username": "newbie", "password1": "sup3rs3cret!", "password2": "sup3rs3cret!"},
        )
        self.assertRedirects(response, reverse("todo_list"))
        self.assertTrue(User.objects.filter(username="newbie").exists())
        self.assertEqual(int(self.client.session["_auth_user_id"]), User.objects.get(username="newbie").pk)

    def test_post_with_mismatched_passwords_redisplays_form(self):
        response = self.client.post(
            self.url,
            {"username": "newbie", "password1": "sup3rs3cret!", "password2": "different"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="newbie").exists())
        self.assertTrue(response.context["form"].errors)

    def test_authenticated_user_is_redirected(self):
        User.objects.create_user("someone", password="pw")
        self.client.login(username="someone", password="pw")
        self.assertRedirects(self.client.get(self.url), reverse("todo_list"))


class LoggedInViewTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("owner", password="pw", email="owner@example.com")
        self.other = User.objects.create_user("other", password="pw")
        self.client.login(username="owner", password="pw")


class TodoListViewTests(LoggedInViewTestCase):
    def setUp(self):
        super().setUp()
        self.work = Todo.objects.create(
            user=self.user, title="Write report", priority="High", category="Work", tags="urgent"
        )
        self.shopping = Todo.objects.create(
            user=self.user,
            title="Buy milk",
            description="from the corner store",
            priority="Low",
            category="Shopping",
        )
        self.foreign = Todo.objects.create(user=self.other, title="Not mine")

    def get_tasks(self, **params):
        response = self.client.get(reverse("todo_list"), params)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "polls/todo_list.html")
        return response, list(response.context["tasks"])

    def test_lists_only_own_tasks_and_today(self):
        response, tasks = self.get_tasks()
        self.assertCountEqual(tasks, [self.work, self.shopping])
        self.assertEqual(response.context["today"], date.today())

    def test_search_matches_title_description_and_tags(self):
        self.assertEqual(self.get_tasks(q="report")[1], [self.work])
        self.assertEqual(self.get_tasks(q="corner")[1], [self.shopping])
        self.assertEqual(self.get_tasks(q="urgent")[1], [self.work])
        self.assertEqual(self.get_tasks(q="nothing matches")[1], [])

    def test_filter_by_priority_and_category(self):
        self.assertEqual(self.get_tasks(priority="High")[1], [self.work])
        self.assertEqual(self.get_tasks(category="Shopping")[1], [self.shopping])

    def test_filters_combine(self):
        self.assertEqual(self.get_tasks(q="milk", priority="High")[1], [])

    def test_orders_by_order_field(self):
        Todo.objects.filter(pk=self.shopping.pk).update(order=-1)
        self.assertEqual(self.get_tasks()[1][0], self.shopping)


class TodoAddViewTests(LoggedInViewTestCase):
    url = reverse("todo_add")

    def test_get_renders_form(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "polls/todo_form.html")
        self.assertEqual(response.context["title"], "Add Task")

    def test_post_creates_task_owned_by_current_user(self):
        response = self.client.post(self.url, {"title": "Buy milk", "priority": "Low"})
        self.assertRedirects(response, reverse("todo_list"))
        todo = Todo.objects.get(title="Buy milk")
        self.assertEqual(todo.user, self.user)
        self.assertEqual(todo.priority, "Low")

    def test_post_infers_due_date_from_title(self):
        self.client.post(self.url, {"title": "Call the bank tomorrow", "priority": "Medium"})
        todo = Todo.objects.get(title="Call the bank tomorrow")
        self.assertEqual(todo.due_date, date.today() + timedelta(days=1))

    def test_explicit_due_date_is_not_overridden(self):
        self.client.post(
            self.url,
            {"title": "Call the bank tomorrow", "priority": "Medium", "due_date": "2030-05-06"},
        )
        self.assertEqual(Todo.objects.get(title__startswith="Call").due_date, date(2030, 5, 6))

    def test_due_date_stays_empty_when_title_has_no_hint(self):
        self.client.post(self.url, {"title": "Buy milk", "priority": "Medium"})
        self.assertIsNone(Todo.objects.get(title="Buy milk").due_date)

    def test_invalid_post_does_not_create_task(self):
        response = self.client.post(self.url, {"title": ""})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Todo.objects.exists())
        self.assertTrue(response.context["form"].errors)


class TodoEditViewTests(LoggedInViewTestCase):
    def setUp(self):
        super().setUp()
        self.todo = Todo.objects.create(user=self.user, title="Old title")

    def test_get_renders_prefilled_form(self):
        response = self.client.get(reverse("todo_edit", args=[self.todo.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["title"], "Edit Task")
        self.assertEqual(response.context["form"].instance, self.todo)

    def test_post_updates_task(self):
        response = self.client.post(
            reverse("todo_edit", args=[self.todo.pk]), {"title": "New title", "priority": "High"}
        )
        self.assertRedirects(response, reverse("todo_list"))
        self.todo.refresh_from_db()
        self.assertEqual(self.todo.title, "New title")
        self.assertEqual(self.todo.priority, "High")

    def test_invalid_post_keeps_original_values(self):
        response = self.client.post(reverse("todo_edit", args=[self.todo.pk]), {"title": ""})
        self.assertEqual(response.status_code, 200)
        self.todo.refresh_from_db()
        self.assertEqual(self.todo.title, "Old title")

    def test_cannot_edit_another_users_task(self):
        foreign = Todo.objects.create(user=self.other, title="Not mine")
        response = self.client.post(reverse("todo_edit", args=[foreign.pk]), {"title": "Hacked"})
        self.assertEqual(response.status_code, 404)
        foreign.refresh_from_db()
        self.assertEqual(foreign.title, "Not mine")


class TodoDeleteViewTests(LoggedInViewTestCase):
    def test_deletes_own_task(self):
        todo = Todo.objects.create(user=self.user, title="Task")
        response = self.client.get(reverse("todo_delete", args=[todo.pk]))
        self.assertRedirects(response, reverse("todo_list"))
        self.assertFalse(Todo.objects.filter(pk=todo.pk).exists())

    def test_cannot_delete_another_users_task(self):
        foreign = Todo.objects.create(user=self.other, title="Not mine")
        response = self.client.get(reverse("todo_delete", args=[foreign.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Todo.objects.filter(pk=foreign.pk).exists())

    def test_missing_task_returns_404(self):
        self.assertEqual(self.client.get(reverse("todo_delete", args=[9999])).status_code, 404)


class ToggleCompleteViewTests(LoggedInViewTestCase):
    def test_toggles_completion_flag_both_ways(self):
        todo = Todo.objects.create(user=self.user, title="Task")
        url = reverse("toggle_complete", args=[todo.pk])

        self.assertRedirects(self.client.get(url), reverse("todo_list"))
        todo.refresh_from_db()
        self.assertTrue(todo.completed)

        self.client.get(url)
        todo.refresh_from_db()
        self.assertFalse(todo.completed)

    def test_cannot_toggle_another_users_task(self):
        foreign = Todo.objects.create(user=self.other, title="Not mine")
        self.assertEqual(
            self.client.get(reverse("toggle_complete", args=[foreign.pk])).status_code, 404
        )


class ToggleThemeViewTests(LoggedInViewTestCase):
    url = reverse("toggle_theme")

    def test_toggles_between_light_and_dark(self):
        self.client.get(self.url)
        self.assertEqual(self.client.session["theme"], "dark")
        self.client.get(self.url)
        self.assertEqual(self.client.session["theme"], "light")

    def test_redirects_back_to_referer(self):
        response = self.client.get(self.url, HTTP_REFERER="/polls/analytics/")
        self.assertEqual(response["Location"], "/polls/analytics/")

    def test_redirects_to_todo_list_without_referer(self):
        self.assertRedirects(self.client.get(self.url), reverse("todo_list"))


class ReorderTasksViewTests(LoggedInViewTestCase):
    url = reverse("reorder_tasks")

    def test_assigns_order_following_submitted_ids(self):
        first = Todo.objects.create(user=self.user, title="First")
        second = Todo.objects.create(user=self.user, title="Second")
        response = self.client.post(self.url, {"task_order": f"{second.pk},{first.pk}"})
        self.assertRedirects(response, reverse("todo_list"))
        second.refresh_from_db()
        first.refresh_from_db()
        self.assertEqual((second.order, first.order), (0, 1))

    def test_ignores_tasks_owned_by_other_users(self):
        foreign = Todo.objects.create(user=self.other, title="Not mine", order=7)
        self.client.post(self.url, {"task_order": str(foreign.pk)})
        foreign.refresh_from_db()
        self.assertEqual(foreign.order, 7)

    def test_get_is_not_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)


class ExportTasksViewTests(LoggedInViewTestCase):
    def test_returns_csv_attachment_with_own_tasks(self):
        Todo.objects.create(
            user=self.user,
            title="Task A",
            description="desc",
            priority="High",
            due_date=date(2030, 1, 2),
            category="Work",
            tags="a,b",
        )
        Todo.objects.create(user=self.other, title="Not mine")

        response = self.client.get(reverse("export_tasks"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")
        self.assertEqual(response["Content-Disposition"], 'attachment; filename="my_tasks.csv"')
        rows = list(csv.reader(response.content.decode().splitlines()))
        self.assertEqual(
            rows[0],
            ["Title", "Description", "Priority", "Due Date", "Completed", "Category", "Tags"],
        )
        self.assertEqual(len(rows), 2)
        self.assertEqual(
            rows[1], ["Task A", "desc", "High", "2030-01-02", "False", "Work", "a,b"]
        )


class VoiceAddViewTests(LoggedInViewTestCase):
    url = reverse("voice_add")

    def post_json(self, payload):
        return self.client.post(self.url, json.dumps(payload), content_type="application/json")

    def test_creates_task_for_current_user(self):
        response = self.post_json({"text": "Water the plants"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
        todo = Todo.objects.get()
        self.assertEqual((todo.title, todo.user), ("Water the plants", self.user))
        self.assertIsNone(todo.due_date)

    def test_parses_due_date_from_spoken_text(self):
        self.post_json({"text": "Dentist appointment tomorrow"})
        self.assertEqual(Todo.objects.get().due_date, date.today() + timedelta(days=1))

    def test_title_is_truncated_to_field_length(self):
        self.post_json({"text": "x" * 250})
        self.assertEqual(len(Todo.objects.get().title), 200)

    def test_missing_text_creates_empty_titled_task(self):
        self.post_json({})
        self.assertEqual(Todo.objects.get().title, "")

    def test_get_returns_error_payload(self):
        response = self.client.get(self.url)
        self.assertEqual(response.json()["status"], "error")
        self.assertFalse(Todo.objects.exists())


class BatchActionViewTests(LoggedInViewTestCase):
    url = reverse("batch_action")

    def setUp(self):
        super().setUp()
        self.pending = Todo.objects.create(user=self.user, title="Pending")
        self.done = Todo.objects.create(user=self.user, title="Done", completed=True)
        self.foreign = Todo.objects.create(user=self.other, title="Not mine")

    def test_delete_removes_selected_own_tasks_only(self):
        response = self.client.post(
            self.url,
            {"action": "delete", "task_ids": [self.pending.pk, self.foreign.pk]},
        )
        self.assertRedirects(response, reverse("todo_list"))
        self.assertFalse(Todo.objects.filter(pk=self.pending.pk).exists())
        self.assertTrue(Todo.objects.filter(pk=self.foreign.pk).exists())

    def test_complete_marks_selected_tasks_complete(self):
        self.client.post(self.url, {"action": "complete", "task_ids": [self.pending.pk]})
        self.pending.refresh_from_db()
        self.assertTrue(self.pending.completed)

    def test_incomplete_marks_selected_tasks_incomplete(self):
        self.client.post(self.url, {"action": "incomplete", "task_ids": [self.done.pk]})
        self.done.refresh_from_db()
        self.assertFalse(self.done.completed)

    def test_no_selection_warns_and_changes_nothing(self):
        response = self.client.post(self.url, {"action": "delete"})
        self.assertRedirects(response, reverse("todo_list"))
        self.assertEqual(Todo.objects.count(), 3)

    def test_unknown_action_changes_nothing(self):
        self.client.post(self.url, {"action": "archive", "task_ids": [self.pending.pk]})
        self.pending.refresh_from_db()
        self.assertEqual(Todo.objects.count(), 3)
        self.assertFalse(self.pending.completed)

    def test_get_is_not_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)


class CalendarViewTests(LoggedInViewTestCase):
    def test_calendar_page_renders(self):
        response = self.client.get(reverse("calendar"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "polls/calendar.html")

    def test_calendar_data_returns_only_dated_own_tasks(self):
        dated = Todo.objects.create(user=self.user, title="Dated", due_date=date(2030, 3, 4))
        Todo.objects.create(user=self.user, title="No due date")
        Todo.objects.create(user=self.other, title="Not mine", due_date=date(2030, 3, 4))

        events = self.client.get(reverse("calendar_data")).json()

        self.assertEqual(
            events,
            [
                {
                    "id": dated.pk,
                    "title": "Dated",
                    "start": "2030-03-04",
                    "url": f"/polls/edit/{dated.pk}/",
                    "backgroundColor": "#6a4eff",
                }
            ],
        )

    def test_completed_tasks_use_green_background(self):
        Todo.objects.create(
            user=self.user, title="Dated", due_date=date(2030, 3, 4), completed=True
        )
        events = self.client.get(reverse("calendar_data")).json()
        self.assertEqual(events[0]["backgroundColor"], "#28a745")


class AnalyticsViewTests(LoggedInViewTestCase):
    def test_analytics_page_renders(self):
        response = self.client.get(reverse("analytics"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "polls/analytics.html")

    def test_analytics_data_counts_own_tasks(self):
        Todo.objects.create(user=self.user, title="A", priority="High", category="Work")
        Todo.objects.create(
            user=self.user, title="B", priority="Low", category="Shopping", completed=True
        )
        Todo.objects.create(user=self.user, title="C", priority="Medium", category="Personal")
        Todo.objects.create(user=self.other, title="Not mine", priority="High", category="Work")

        self.assertEqual(
            self.client.get(reverse("analytics_data")).json(),
            {
                "total": 3,
                "completed": 1,
                "pending": 2,
                "priority": {"High": 1, "Medium": 1, "Low": 1},
                "category": {"Work": 1, "Personal": 1, "Shopping": 1},
            },
        )

    def test_analytics_data_with_no_tasks(self):
        self.assertEqual(
            self.client.get(reverse("analytics_data")).json(),
            {
                "total": 0,
                "completed": 0,
                "pending": 0,
                "priority": {"High": 0, "Medium": 0, "Low": 0},
                "category": {"Work": 0, "Personal": 0, "Shopping": 0},
            },
        )
