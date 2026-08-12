from datetime import date, timedelta

from django.test import SimpleTestCase

from polls.utils import smart_parse_due_date


class SmartParseDueDateTests(SimpleTestCase):
    def test_returns_today_for_today_keyword(self):
        self.assertEqual(smart_parse_due_date("Pay bills today"), date.today())

    def test_is_case_insensitive(self):
        self.assertEqual(smart_parse_due_date("Pay bills TODAY"), date.today())

    def test_returns_tomorrow_for_tomorrow_keyword(self):
        self.assertEqual(
            smart_parse_due_date("Call mom tomorrow"), date.today() + timedelta(days=1)
        )

    def test_today_takes_precedence_over_tomorrow(self):
        self.assertEqual(smart_parse_due_date("today or tomorrow"), date.today())

    def test_next_weekday_returns_upcoming_matching_weekday(self):
        for offset in range(7):
            target = date.today() + timedelta(days=offset or 7)
            day_name = target.strftime("%A").lower()
            with self.subTest(day=day_name):
                self.assertEqual(
                    smart_parse_due_date(f"Standup next {day_name}"), target
                )

    def test_next_weekday_never_returns_today(self):
        today_name = date.today().strftime("%A").lower()
        parsed = smart_parse_due_date(f"Groceries next {today_name}")
        self.assertEqual(parsed, date.today() + timedelta(days=7))

    def test_bare_weekday_without_next_is_not_parsed(self):
        self.assertIsNone(smart_parse_due_date("Standup on monday"))

    def test_in_n_days(self):
        self.assertEqual(
            smart_parse_due_date("Renew passport in 10 days"),
            date.today() + timedelta(days=10),
        )

    def test_in_one_day_singular(self):
        self.assertEqual(
            smart_parse_due_date("Ship it in 1 day"), date.today() + timedelta(days=1)
        )

    def test_returns_none_when_no_date_hint(self):
        self.assertIsNone(smart_parse_due_date("Buy milk"))

    def test_returns_none_for_empty_text(self):
        self.assertIsNone(smart_parse_due_date(""))
