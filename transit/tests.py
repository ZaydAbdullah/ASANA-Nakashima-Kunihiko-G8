from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

from .models import Route, Stop, RouteStop, FavoriteRoute, Timetable

User = get_user_model()


def create_test_route(code='TEST-01', name='Test Route', is_active=True):
    """Helper to create a route with 2 stops."""
    route = Route.objects.create(
        route_code=code,
        route_name=name,
        is_active=is_active,
    )
    stop1 = Stop.objects.create(
        stop_name=f'{code} Stop 1',
        latitude='10.3000',
        longitude='123.9000',
    )
    stop2 = Stop.objects.create(
        stop_name=f'{code} Stop 2',
        latitude='10.3100',
        longitude='123.9100',
    )
    RouteStop.objects.create(route=route, stop=stop1, sequence_no=1)
    RouteStop.objects.create(route=route, stop=stop2, sequence_no=2)
    return route


class TransitSearchTests(TestCase):
    """Tests for search_routes view."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='commuter1',
            email='commuter1@example.com',
            password='testpass123',
            role='COMMUTER',
        )
        self.route1 = create_test_route('CEB-01', 'Ayala - Colon')
        self.route2 = create_test_route('CEB-02', 'SM City - IT Park')
        self.inactive = create_test_route('CEB-99', 'Inactive Route', is_active=False)
        self.client.login(username='commuter1', password='testpass123')

    def test_search_valid_query_returns_match(self):
        """Valid input: search returns matching routes."""
        response = self.client.get(reverse('transit:search'), {'q': 'CEB-01'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'CEB-01')
        self.assertNotContains(response, 'CEB-02')

    def test_search_empty_query_returns_all_active(self):
        """Valid input: empty query returns all active routes, hides inactive."""
        response = self.client.get(reverse('transit:search'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'CEB-01')
        self.assertContains(response, 'CEB-02')
        self.assertNotContains(response, 'CEB-99')

    def test_search_case_insensitive_stop_name(self):
        """Invalid/normal input: lowercase stop name should match (ISS-03 fix)."""
        response = self.client.get(reverse('transit:search'), {'q': 'ayala'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'CEB-01')

    def test_search_no_match_returns_empty(self):
        """Invalid input: search with no match returns empty results."""
        response = self.client.get(reverse('transit:search'), {'q': 'ZZZZZZ'})
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'CEB-01')
        self.assertNotContains(response, 'CEB-02')
        self.assertEqual(response.context['result_count'], 0)


class TransitAccessControlTests(TestCase):
    """Tests for login required and invalid IDs."""

    def setUp(self):
        self.client = Client()
        self.route = create_test_route()

    def test_search_requires_login(self):
        """Login required: anonymous user redirected from search."""
        response = self.client.get(reverse('transit:search'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/?next=', response.url)

    def test_route_detail_requires_login(self):
        """Login required: anonymous user redirected from route detail."""
        response = self.client.get(
            reverse('transit:route_detail', args=[self.route.id])
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn('/?next=', response.url)

    def test_favorites_list_requires_login(self):
        """Login required: anonymous user redirected from favorites list."""
        response = self.client.get(reverse('transit:favorites'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/?next=', response.url)

    def test_invalid_route_id_returns_404(self):
        """Invalid input: nonexistent route ID returns 404, not crash."""
        user = User.objects.create_user(
            username='u1', email='u1@example.com',
            password='testpass123', role='COMMUTER'
        )
        self.client.login(username='u1', password='testpass123')
        response = self.client.get(reverse('transit:route_detail', args=[99999]))
        self.assertEqual(response.status_code, 404)


class FavoriteTests(TestCase):
    """Tests for favorite toggle and limit."""

    def setUp(self):
        self.client = Client()
        self.user_a = User.objects.create_user(
            username='user_a', email='a@example.com',
            password='testpass123', role='COMMUTER'
        )
        self.user_b = User.objects.create_user(
            username='user_b', email='b@example.com',
            password='testpass123', role='COMMUTER'
        )
        self.route = create_test_route('CEB-01', 'Test Route A')

    def test_add_favorite(self):
        """Valid input: user can add favorite."""
        self.client.login(username='user_a', password='testpass123')
        response = self.client.post(
            reverse('transit:favorite_toggle', args=[self.route.id])
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            FavoriteRoute.objects.filter(user=self.user_a, route=self.route).exists()
        )

    def test_remove_favorite(self):
        """Valid input: user can remove favorite."""
        FavoriteRoute.objects.create(user=self.user_a, route=self.route)
        self.client.login(username='user_a', password='testpass123')
        response = self.client.post(
            reverse('transit:favorite_toggle', args=[self.route.id])
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            FavoriteRoute.objects.filter(user=self.user_a, route=self.route).exists()
        )

    def test_favorite_limit_enforced(self):
        """Business rule (BR-06): max 10 favorites enforced."""
        self.client.login(username='user_a', password='testpass123')
        # Create 10 routes and favorite them all
        for i in range(10):
            r = create_test_route(f'LIMIT-{i:02d}', f'Limit Route {i}')
            FavoriteRoute.objects.create(user=self.user_a, route=r)
        self.assertEqual(
            FavoriteRoute.objects.filter(user=self.user_a).count(), 10
        )
        # Try to add an 11th
        self.client.post(
            reverse('transit:favorite_toggle', args=[self.route.id])
        )
        # Still 10
        self.assertEqual(
            FavoriteRoute.objects.filter(user=self.user_a).count(), 10
        )

    def test_user_cannot_see_other_users_favorites(self):
        """Blocked access: User A cannot see User B's favorites."""
        FavoriteRoute.objects.create(user=self.user_b, route=self.route)
        self.client.login(username='user_a', password='testpass123')
        response = self.client.get(reverse('transit:favorites'))
        self.assertEqual(response.status_code, 200)
        # User A's favorites should not include User B's
        self.assertEqual(
            FavoriteRoute.objects.filter(user=self.user_a).count(), 0
        )
        self.assertNotContains(response, 'CEB-01')

    def test_favorite_toggle_get_redirects(self):
        """POST-only: GET to favorite toggle redirects without modifying data."""
        self.client.login(username='user_a', password='testpass123')
        response = self.client.get(
            reverse('transit:favorite_toggle', args=[self.route.id])
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            FavoriteRoute.objects.filter(user=self.user_a, route=self.route).exists()
        )