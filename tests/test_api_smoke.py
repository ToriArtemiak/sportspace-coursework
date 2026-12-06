
from dbm import error
import unittest
from urllib.request import urlopen, Request
from urllib.error import HTTPError


BASE_URL = "http://127.0.0.1:8002"


class TestPublicAPI(unittest.TestCase):

    def check_status(self, path, expected):
        request = Request(BASE_URL + path)

        try:
            with urlopen(request, timeout=5) as response:
                status = response.status
        except HTTPError as error:
            try:
                status = error.code
            finally:
                error.close()

        self.assertEqual(status, expected)

    def test_sections(self):
        self.check_status("/api/sections", 200)

    def test_schedule(self):
        self.check_status("/api/schedule", 200)

    def test_subscription_plans(self):
        self.check_status(
            "/api/subscriptions/plans",
            200
        )

    def test_profile_requires_login(self):
        self.check_status("/api/auth/me", 401)

    def test_notifications_require_login(self):
        self.check_status("/api/notifications", 401)

    def test_admin_requires_login(self):
        self.check_status("/api/admin/stats", 401)


if __name__ == "__main__":
    unittest.main()
