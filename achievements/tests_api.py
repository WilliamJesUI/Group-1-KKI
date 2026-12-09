from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from achievements.models import Goal
from achievements.services import get_metric
from plants.models import Plant


class GoalAPITest(APITestCase):
    def setUp(self):
        # TODO: if Plant has other required fields, add them here.
        self.plant, _ = Plant.objects.get_or_create(slug="tomato", defaults={"name": "Tomato"},)
        self.rina = User.objects.create_user(username="rina", password="test-password")
        self.budi = User.objects.create_user(username="budi", password="test-password")

        self.goal = Goal.objects.create(
            user=self.rina, title="Harvest tomatoes", plant=self.plant, target=5,
        )
        self.budi_goal = Goal.objects.create(
            user=self.budi, title="Budi's goal", plant=self.plant, target=3,
        )

        # The API URLs are included inside achievements.urls, so they use
        # both the app namespace and the API namespace.
        api_namespace = "achievements:achievements_api:"
        self.list_url = reverse(f"{api_namespace}goal-list")
        self.detail_url = reverse(f"{api_namespace}goal-detail", args=[self.goal.id])
        self.log_url = reverse(f"{api_namespace}goal-log", args=[self.goal.id])
        self.budi_detail_url = reverse(f"{api_namespace}goal-detail", args=[self.budi_goal.id])
        self.budi_log_url = reverse(f"{api_namespace}goal-log", args=[self.budi_goal.id])

        self.payload = {
            "title": "Grow basil", "plant": self.plant.id, "target": 4,
            "finish_by": "2027-01-31", "reason": "Fresh pesto",
        }

    # ---- login required ----

    def test_anonymous_is_rejected(self):
        # Token login is the first authenticator, so DRF answers 401 (not 403)
        self.assertEqual(self.client.get(self.list_url).status_code, 401)
        self.assertEqual(self.client.post(self.list_url, self.payload, format="json").status_code, 401)
        self.assertEqual(self.client.get(self.detail_url).status_code, 401)
        self.assertEqual(self.client.post(self.log_url, {"amount": 1}, format="json").status_code, 401)

    # ---- only my own goals ----

    def test_list_shows_only_own_goals(self):
        self.client.force_authenticate(user=self.rina)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([g["id"] for g in response.data], [self.goal.id])
        self.assertEqual(response.data[0]["done"], 0)
        self.assertNotIn("user", response.data[0])

    def test_search_and_filter(self):
        self.client.force_authenticate(user=self.rina)
        self.assertEqual(len(self.client.get(self.list_url, {"title": "HARVEST"}).data), 1)
        self.assertEqual(self.client.get(self.list_url, {"title": "nope"}).data, [])
        self.assertEqual(len(self.client.get(self.list_url, {"plant": "tomato"}).data), 1)
        self.assertEqual(self.client.get(self.list_url, {"plant": "other"}).data, [])

    def test_cannot_touch_someone_elses_goal(self):
        self.client.force_authenticate(user=self.rina)
        self.assertEqual(self.client.get(self.budi_detail_url).status_code, 404)
        self.assertEqual(self.client.patch(self.budi_detail_url, {"title": "Hacked"}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(self.budi_detail_url).status_code, 404)
        self.assertEqual(self.client.post(self.budi_log_url, {"amount": 1}, format="json").status_code, 404)
        self.budi_goal.refresh_from_db()
        self.assertEqual(self.budi_goal.title, "Budi's goal")
        self.assertEqual(self.budi_goal.logs.count(), 0)

    # ---- create ----

    def test_create_uses_logged_in_user(self):
        self.client.force_authenticate(user=self.rina)
        response = self.client.post(
            self.list_url, {**self.payload, "user": self.budi.id}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Goal.objects.get(pk=response.data["id"]).user, self.rina)
        self.assertEqual(response.data["done"], 0)

    def test_validation(self):
        self.client.force_authenticate(user=self.rina)
        cases = [
            ({"title": " "}, "title"),
            ({"title": "<b></b>"}, "title"),
            ({"target": 0}, "target"),
            ({"target": 1001}, "target"),
            ({"plant": 999999}, "plant"),
            ({"finish_by": "not-a-date"}, "finish_by"),
        ]
        for changes, field in cases:
            response = self.client.post(self.list_url, {**self.payload, **changes}, format="json")
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, changes)
            self.assertIn(field, response.data)
        self.assertEqual(Goal.objects.filter(user=self.rina).count(), 1)

    def test_computed_fields_are_read_only(self):
        self.client.force_authenticate(user=self.rina)
        response = self.client.post(
            self.list_url,
            {**self.payload, "done": 99, "percent": 100, "is_complete": True},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["done"], 0)
        self.assertEqual(response.data["percent"], 0)
        self.assertFalse(response.data["is_complete"])

    # ---- update / delete ----

    def test_patch_put_and_delete(self):
        self.client.force_authenticate(user=self.rina)

        response = self.client.patch(self.detail_url, {"title": "Changed"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.goal.refresh_from_db()
        self.assertEqual(self.goal.title, "Changed")
        self.assertEqual(self.goal.target, 5)  # untouched by PATCH

        response = self.client.put(self.detail_url, {"title": "Incomplete"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.put(self.detail_url, self.payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(response.content, b"")
        self.assertFalse(Goal.objects.filter(pk=self.goal.id).exists())

    def test_wrong_method(self):
        self.client.force_authenticate(user=self.rina)
        self.assertEqual(self.client.delete(self.list_url).status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(self.client.get(self.log_url).status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    # ---- log progress ----

    def test_log_progress_updates_goal_and_metrics(self):
        self.client.force_authenticate(user=self.rina)
        response = self.client.post(self.log_url, {"amount": 2, "note": "<i>two</i>"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["goal"]["done"], 2)
        self.assertEqual(response.data["goal"]["percent"], 40)
        self.assertFalse(response.data["goal"]["is_complete"])
        self.assertEqual(response.data["log"]["note"], "two")
        self.assertEqual(get_metric(self.rina, "harvests_logged"), 2)

    def test_log_validation(self):
        self.client.force_authenticate(user=self.rina)
        for amount in (0, 1001, "abc"):
            response = self.client.post(self.log_url, {"amount": amount}, format="json")
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, amount)
            self.assertIn("amount", response.data)
        self.assertEqual(self.goal.logs.count(), 0)

    def test_cannot_log_on_completed_goal(self):
        self.client.force_authenticate(user=self.rina)
        response = self.client.post(self.log_url, {"amount": 5}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data["goal"]["is_complete"])
        self.assertEqual(response.data["goal"]["percent"], 100)

        response = self.client.post(self.log_url, {"amount": 1}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.goal.logs.count(), 1)

    # ---- session + CSRF ----

    def test_session_write_without_csrf_is_rejected(self):
        client = APIClient(enforce_csrf_checks=True)
        self.assertTrue(client.login(username="rina", password="test-password"))
        response = client.post(self.list_url, self.payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Goal.objects.filter(user=self.rina).count(), 1)

    def test_session_write_with_csrf_succeeds(self):
        client = APIClient(enforce_csrf_checks=True)
        client.login(username="rina", password="test-password")
        # The Browsable API page sets the csrftoken cookie.
        page = client.get(self.list_url, HTTP_ACCEPT="text/html")
        self.assertEqual(page.status_code, status.HTTP_200_OK)
        token = client.cookies["csrftoken"].value
        response = client.post(
            self.list_url, self.payload, format="json", HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
