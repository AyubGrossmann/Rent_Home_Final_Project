from django.test import TestCase
from apps.accounts.models import User
from apps.history.services.history_service import HistoryService


class HistoryTests(TestCase):
    def test_search_is_saved(self):
        user = User.objects.create_user(
            username="searcher", email="searcher@example.com", password="StudentPass123!"
        )
        HistoryService.save_search(user, "apartment Leipzig")
        self.assertEqual(user.search_history.count(), 1)
