from datetime import date

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from destinations.models import Destination
from itineraries.models import Itinerary

from .models import Budget
from .serializers import ExpenseSerializer

User = get_user_model()


def make_trip(username='u'):
    dest = Destination.objects.create(
        name='Berlin', country='Germany', description='d', category='city',
        climate='continental', best_time_to_visit='Summer', avg_daily_cost=130,
    )
    user = User.objects.create_user(username=username, email=f'{username}@test.local', password='pass12345')
    trip = Itinerary.objects.create(
        title='Berlin', destination=dest, owner=user,
        start_date=date(2026, 5, 1), end_date=date(2026, 5, 5), budget=2000,
    )
    return user, trip


class ExpenseOwnershipTests(APITestCase):
    """You can only log expenses against your own trips."""

    def setUp(self):
        self.user, self.trip = make_trip('owner5')
        # a second user with their own trip (distinct destination name)
        self.other = User.objects.create_user(
            username='intruder', email='intruder@test.local', password='pass12345'
        )
        other_dest = Destination.objects.create(
            name='Munich', country='Germany', description='d', category='city',
            climate='continental', best_time_to_visit='Summer', avg_daily_cost=140,
        )
        self.other_trip = Itinerary.objects.create(
            title='Munich', destination=other_dest, owner=self.other,
            start_date=date(2026, 6, 1), end_date=date(2026, 6, 5), budget=1500,
        )
        self.client.force_authenticate(self.user)

    def test_cannot_add_expense_to_others_trip(self):
        resp = self.client.post('/api/v1/expenses/', {
            'itinerary': self.other_trip.id, 'category': 'food',
            'description': 'x', 'amount': 10, 'date': '2026-06-02',
        }, format='json')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_can_add_expense_to_own_trip(self):
        resp = self.client.post('/api/v1/expenses/', {
            'itinerary': self.trip.id, 'category': 'food',
            'description': 'lunch', 'amount': 10, 'date': '2026-05-02',
        }, format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)


class BudgetModelTests(APITestCase):
    def setUp(self):
        self.user, self.trip = make_trip()

    def test_total_budget_sums_categories(self):
        # the trip already has a budget (auto-created by the post_save signal)
        budget = self.trip.budget_detail
        budget.accommodation_budget = 500
        budget.food_budget = 300
        budget.save()
        self.assertEqual(budget.total_budget, 800)


class ExpenseSerializerTests(APITestCase):
    def setUp(self):
        self.user, self.trip = make_trip()

    def test_amount_must_be_positive(self):
        serializer = ExpenseSerializer(data={
            'itinerary': self.trip.id, 'category': 'food',
            'description': 'lunch', 'amount': -5, 'date': '2026-05-02',
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn('amount', serializer.errors)


class AnalyticsAPITests(APITestCase):
    def setUp(self):
        self.user, self.trip = make_trip()
        self.client.force_authenticate(self.user)

    def test_analytics_list(self):
        resp = self.client.get('/api/v1/analytics/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['trip_count'], 1)

    def test_budget_summary(self):
        resp = self.client.get('/api/v1/analytics/budget_summary/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('per_trip', resp.data)
