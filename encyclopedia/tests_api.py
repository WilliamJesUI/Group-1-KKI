from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from plants.models import Plant
from .models import PlantCollection, SavedPlant


class EncyclopediaAPITest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="gardener", password="test-password")
        self.other_user = User.objects.create_user(username="other", password="test-password")
        self.basil = Plant.objects.create(
            name="Sweet Basil", slug="sweet-basil", scientific_name="Ocimum basilicum",
            category="herbs", difficulty="easy", sunlight="full_sun", watering="average",
        )
        self.tomato = Plant.objects.create(
            name="Tomato", slug="tomato", scientific_name="Solanum lycopersicum",
            category="vegetables", difficulty="medium",
        )
        self.plant_list_url = reverse("encyclopedia_api:plant-list")
        self.collection_list_url = reverse("encyclopedia_api:collection-list")

    def test_public_plant_list_returns_serialized_plants(self):
        response = self.client.get(self.plant_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        basil = next(item for item in response.data if item["slug"] == "sweet-basil")
        self.assertEqual(basil["name"], "Sweet Basil")
        self.assertEqual(basil["category_label"], "Herb")

    def test_plant_list_search_and_filters(self):
        response = self.client.get(self.plant_list_url, {"q": "basil", "category": "herbs"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["slug"] for item in response.data], ["sweet-basil"])

    def test_plant_detail_returns_one_plant(self):
        response = self.client.get(reverse("encyclopedia_api:plant-detail", args=["sweet-basil"]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["slug"], "sweet-basil")

    def test_missing_plant_detail_returns_404(self):
        response = self.client.get(reverse("encyclopedia_api:plant-detail", args=["missing"]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_plant_api_rejects_write_methods(self):
        response = self.client.post(self.plant_list_url, {"name": "Injected"})
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertFalse(Plant.objects.filter(name="Injected").exists())

    def test_collection_list_requires_authentication(self):
        response = self.client.get(self.collection_list_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_authenticated_user_lists_only_own_collections(self):
        own = PlantCollection.objects.create(user=self.user, name="Kitchen herbs")
        PlantCollection.objects.create(user=self.other_user, name="Private")
        self.client.force_authenticate(self.user)
        response = self.client.get(self.collection_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in response.data], [own.id])

    def test_authenticated_user_can_create_collection(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(
            self.collection_list_url,
            {"name": "  Balcony plants  ", "plant_ids": [self.basil.pk]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        collection = PlantCollection.objects.get(user=self.user, name="Balcony plants")
        self.assertTrue(collection.plants.filter(pk=self.basil.pk).exists())
        self.assertTrue(SavedPlant.objects.filter(user=self.user, plant=self.basil).exists())

    def test_collection_create_rejects_blank_name(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(self.collection_list_url, {"name": "   "}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(PlantCollection.objects.count(), 0)

    def test_user_can_patch_own_collection(self):
        collection = PlantCollection.objects.create(user=self.user, name="Old name")
        self.client.force_authenticate(self.user)
        response = self.client.patch(
            reverse("encyclopedia_api:collection-detail", args=[collection.pk]),
            {"name": "New name"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        collection.refresh_from_db()
        self.assertEqual(collection.name, "New name")

    def test_user_cannot_access_another_users_collection(self):
        collection = PlantCollection.objects.create(user=self.other_user, name="Private")
        self.client.force_authenticate(self.user)
        response = self.client.get(
            reverse("encyclopedia_api:collection-detail", args=[collection.pk])
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_user_can_delete_own_collection(self):
        collection = PlantCollection.objects.create(user=self.user, name="Temporary")
        self.client.force_authenticate(self.user)
        response = self.client.delete(
            reverse("encyclopedia_api:collection-detail", args=[collection.pk])
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(PlantCollection.objects.filter(pk=collection.pk).exists())

    def test_user_cannot_delete_another_users_collection(self):
        collection = PlantCollection.objects.create(user=self.other_user, name="Private")
        self.client.force_authenticate(self.user)
        response = self.client.delete(
            reverse("encyclopedia_api:collection-detail", args=[collection.pk])
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(PlantCollection.objects.filter(pk=collection.pk).exists())
    def test_delete_collection_cleans_up_saved_plant_only_when_not_saved_elsewhere(self):
        collection = PlantCollection.objects.create(user=self.user, name="One")
        another = PlantCollection.objects.create(user=self.user, name="Two")
        collection.plants.add(self.basil)
        another.plants.add(self.tomato)
        SavedPlant.objects.create(user=self.user, plant=self.basil)
        SavedPlant.objects.create(user=self.user, plant=self.tomato)
        self.client.force_authenticate(self.user)

        self.client.delete(reverse("encyclopedia_api:collection-detail", args=[collection.pk]))

        self.assertFalse(SavedPlant.objects.filter(user=self.user, plant=self.basil).exists())
        self.assertTrue(SavedPlant.objects.filter(user=self.user, plant=self.tomato).exists())
