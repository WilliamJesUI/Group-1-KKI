from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from plants.models import Plant
from .models import PlantCollection


class EncyclopediaAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="api-gardener", password="test-password-123"
        )
        self.other_user = User.objects.create_user(
            username="other-api-gardener", password="test-password-123"
        )
        self.plant = Plant.objects.create(
            name="API Basil",
            slug="api-basil",
            scientific_name="Ocimum basilicum",
            family="Lamiaceae",
            category=Plant.Category.HERBS,
            difficulty=Plant.Difficulty.EASY,
        )
        self.collection = PlantCollection.objects.create(
            user=self.user, name="Balcony Herbs"
        )
        self.plant_list_url = reverse("encyclopedia:api:plant-list")
        self.plant_detail_url = reverse(
            "encyclopedia:api:plant-detail", args=[self.plant.slug]
        )
        self.collection_list_url = reverse("encyclopedia:api:collection-list")
        self.collection_detail_url = reverse(
            "encyclopedia:api:collection-detail", args=[self.collection.pk]
        )
        self.collection_plant_url = reverse(
            "encyclopedia:api:collection-plant",
            args=[self.collection.pk, self.plant.slug],
        )

    def test_plant_directory_is_public_and_returns_serializer_fields(self):
        response = self.client.get(self.plant_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data[0]["slug"], "api-basil")
        self.assertIn("scientific_name", response.data[0])
        self.assertNotIn("fields", response.data[0])

    def test_plant_search_and_filters(self):
        # Use a distinctive phrase so pre-existing seeded basil plants do not
        # make this test depend on the contents of the plant catalogue.
        response = self.client.get(
            self.plant_list_url, {"q": "API BASIL", "category": "herbs"}
        )
        self.assertEqual([item["slug"] for item in response.data], ["api-basil"])
        self.assertEqual(
            self.client.get(self.plant_list_url, {"q": "not-found"}).data, []
        )

    def test_plant_detail_and_missing_plant(self):
        self.assertEqual(
            self.client.get(self.plant_detail_url).status_code,
            status.HTTP_200_OK,
        )
        missing = reverse("encyclopedia:api:plant-detail", args=["missing-plant"])
        self.assertEqual(
            self.client.get(missing).status_code, status.HTTP_404_NOT_FOUND
        )

    def test_anonymous_user_cannot_list_or_create_collections(self):
        # Token auth is the first authenticator, so DRF answers 401 instead of 403.
        self.assertEqual(
            self.client.get(self.collection_list_url).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        response = self.client.post(
            self.collection_list_url, {"name": "Guest list"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(PlantCollection.objects.count(), 1)

    def test_user_only_sees_own_collections(self):
        PlantCollection.objects.create(user=self.other_user, name="Private list")
        self.client.force_authenticate(user=self.user)
        response = self.client.get(self.collection_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["name"] for item in response.data], ["Balcony Herbs"])

    def test_user_can_create_collection_and_validation_rejects_blank_name(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            self.collection_list_url, {"name": "  Seedlings  "}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["name"], "Seedlings")
        invalid = self.client.post(
            self.collection_list_url, {"name": "   "}, format="json"
        )
        self.assertEqual(invalid.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", invalid.data)

    def test_owner_can_retrieve_patch_put_and_delete_collection(self):
        self.collection.plants.add(self.plant)
        self.client.force_authenticate(user=self.user)
        detail = self.client.get(self.collection_detail_url)
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertEqual(detail.data["plants"][0]["slug"], self.plant.slug)

        patched = self.client.patch(
            self.collection_detail_url, {"name": "Kitchen Herbs"}, format="json"
        )
        self.assertEqual(patched.status_code, status.HTTP_200_OK)
        self.assertEqual(patched.data["name"], "Kitchen Herbs")

        invalid_put = self.client.put(
            self.collection_detail_url, {}, format="json"
        )
        self.assertEqual(invalid_put.status_code, status.HTTP_400_BAD_REQUEST)

        replaced = self.client.put(
            self.collection_detail_url, {"name": "Full Replacement"}, format="json"
        )
        self.assertEqual(replaced.status_code, status.HTTP_200_OK)
        self.assertEqual(replaced.data["name"], "Full Replacement")

        deleted = self.client.delete(self.collection_detail_url)
        self.assertEqual(deleted.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(deleted.content, b"")
        self.assertFalse(PlantCollection.objects.filter(pk=self.collection.pk).exists())

    def test_user_cannot_access_another_users_collection(self):
        other_collection = PlantCollection.objects.create(
            user=self.other_user, name="Private"
        )
        self.client.force_authenticate(user=self.user)
        url = reverse(
            "encyclopedia:api:collection-detail", args=[other_collection.pk]
        )
        self.assertEqual(
            self.client.get(url).status_code, status.HTTP_404_NOT_FOUND
        )
        self.assertEqual(
            self.client.patch(url, {"name": "Changed"}, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.delete(url).status_code, status.HTTP_404_NOT_FOUND
        )
        other_collection.refresh_from_db()
        self.assertEqual(other_collection.name, "Private")

    def test_owner_can_add_and_remove_plant(self):
        self.client.force_authenticate(user=self.user)
        added = self.client.post(self.collection_plant_url)
        self.assertEqual(added.status_code, status.HTTP_200_OK)
        self.assertTrue(self.collection.plants.filter(pk=self.plant.pk).exists())

        removed = self.client.delete(self.collection_plant_url)
        self.assertEqual(removed.status_code, status.HTTP_200_OK)
        self.assertFalse(self.collection.plants.filter(pk=self.plant.pk).exists())

    def test_other_user_cannot_change_collection_plants(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.post(self.collection_plant_url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(self.collection.plants.filter(pk=self.plant.pk).exists())

    def test_unsupported_methods_are_rejected(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.delete(self.collection_list_url)
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_session_authentication_enforces_csrf_for_writes(self):
        client = APIClient(enforce_csrf_checks=True)
        client.login(username="api-gardener", password="test-password-123")
        response = client.post(
            self.collection_list_url, {"name": "No CSRF"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(
            PlantCollection.objects.filter(user=self.user, name="No CSRF").exists()
        )
