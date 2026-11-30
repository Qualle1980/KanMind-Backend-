"""Tests for the board API."""

from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from boards_app.models import Board
from tasks_app.models import Task


class BoardListCreateAPITests(APITestCase):
    """Verify board creation and access to board lists."""

    def setUp(self):
        """Prepare users for the board permission tests."""
        self.url = '/api/boards/'
        self.owner = User.objects.create_user(username='owner')
        self.member = User.objects.create_user(username='member')
        self.outsider = User.objects.create_user(username='outsider')
        self.client.force_authenticate(self.owner)

    def test_create_board(self):
        """Create a board and return the documented response fields."""
        payload = {'title': 'Project', 'members': [self.member.pk]}
        response = self.client.post(self.url, payload, format='json')
        self.assertEqual(response.status_code, 201)
        board = Board.objects.get(pk=response.data['id'])
        self.assertEqual(response.data, {
            'id': board.pk, 'title': 'Project', 'owner_id': self.owner.pk,
            'member_count': 1, 'ticket_count': 0,
            'tasks_to_do_count': 0, 'tasks_high_prio_count': 0,
        })
        self.assertEqual(list(board.members.all()), [self.member])

    def test_owner_can_join_own_board(self):
        """Allow the creator to include themselves as a member."""
        payload = {'title': 'Project', 'members': [self.owner.pk]}
        response = self.client.post(self.url, payload, format='json')
        self.assertEqual(response.status_code, 201)
        board = Board.objects.get(pk=response.data['id'])
        self.assertTrue(board.members.filter(pk=self.owner.pk).exists())

    def test_create_invalid_member(self):
        """Reject references to users who do not exist."""
        payload = {'title': 'Project', 'members': [999999]}
        response = self.client.post(self.url, payload, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Board.objects.exists())

    def test_create_missing_title(self):
        """Require a title when creating a board."""
        response = self.client.post(self.url, {'members': []}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_list_owned_and_shared_boards(self):
        """List owned and shared boards without duplicates or outsiders."""
        owned = Board.objects.create(title='Owned', owner=self.owner)
        owned.members.add(self.owner)
        shared = Board.objects.create(title='Shared', owner=self.member)
        shared.members.add(self.owner)
        Board.objects.create(title='Private', owner=self.outsider)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        ids = [board['id'] for board in response.data]
        self.assertCountEqual(ids, [owned.pk, shared.pk])

    def test_list_task_counts(self):
        """Return the correct task and priority counts for each board."""
        board = Board.objects.create(title='Project', owner=self.owner)
        Task.objects.create(board=board, title='Open', status='to-do',
                            priority='high', due_date='2026-12-01')
        Task.objects.create(board=board, title='Closed', status='done',
                            priority='low', due_date='2026-12-01')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        data = response.data[0]
        self.assertEqual(data['ticket_count'], 2)
        self.assertEqual(data['tasks_to_do_count'], 1)
        self.assertEqual(data['tasks_high_prio_count'], 1)

    def test_list_requires_authentication(self):
        """Reject unauthenticated board list requests."""
        self.client.force_authenticate(user=None)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 401)

    def test_create_requires_authentication(self):
        """Reject unauthenticated board creation requests."""
        self.client.force_authenticate(user=None)
        response = self.client.post(
            self.url, {'title': 'Project'}, format='json'
        )
        self.assertEqual(response.status_code, 401)
