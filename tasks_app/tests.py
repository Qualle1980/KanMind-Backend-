from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from boards_app.models import Board
from tasks_app.models import Comment, Task


class TaskAPITests(APITestCase):
    """Verify task creation, assignments and access permissions."""

    def setUp(self):
        """Prepare users, a board and valid task data."""
        self.owner = User.objects.create_user(username='owner')
        self.member = User.objects.create_user(username='member')
        self.outsider = User.objects.create_user(username='outsider')
        self.board = Board.objects.create(title='Projekt', owner=self.owner)
        self.board.members.add(self.member)
        self.client.force_authenticate(self.member)
        self.payload = {
            'board': self.board.id, 'title': 'API testen',
            'description': 'Task API', 'status': 'to-do',
            'priority': 'high', 'due_date': '2026-12-01',
            'assignee_id': self.member.id, 'reviewer_id': self.member.id,
        }

    def create_task(self):
        """Create a task assigned to the board member."""
        return Task.objects.create(
            board=self.board, creator=self.member, title='Test',
            assignee=self.member, reviewer=self.member, due_date='2026-12-01'
        )

    def test_create_and_list(self):
        """Verify task creation and both assignment lists."""
        response = self.client.post('/api/tasks/', self.payload, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['assignee']['id'], self.member.id)
        self.assertEqual(response.data['comments_count'], 0)
        task = Task.objects.get(pk=response.data['id'])
        self.assertEqual(task.creator, self.member)
        for endpoint in ('assigned-to-me', 'reviewing'):
            response = self.client.get('/api/tasks/' + endpoint + '/')
            self.assertEqual(response.status_code, 200)
            self.assertEqual(len(response.data), 1)

    def test_comment_count(self):
        """Verify comment counts in task and board responses."""
        task = self.create_task()
        Comment.objects.create(task=task, author=self.member, content='Test')
        response = self.client.get('/api/tasks/assigned-to-me/')
        self.assertEqual(response.data[0]['comments_count'], 1)
        response = self.client.get(f'/api/boards/{self.board.id}/')
        self.assertEqual(response.data['tasks'][0]['comments_count'], 1)

    def test_patch_task(self):
        """Allow partial task updates and clearing the assignee."""
        task = self.create_task()
        url = f'/api/tasks/{task.id}/'
        response = self.client.patch(
            url, {'status': 'done', 'assignee_id': None}, format='json'
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertIsNone(response.data['assignee'])
        self.assertEqual(response.data['status'], 'done')

    def test_patch_same_board(self):
        """Allow the original frontend to submit the current board ID."""
        task = self.create_task()
        response = self.client.patch(
            f'/api/tasks/{task.id}/', self.payload, format='json'
        )
        self.assertEqual(response.status_code, 200, response.data)
        task.refresh_from_db()
        self.assertEqual(task.title, self.payload['title'])
        self.assertEqual(task.board_id, self.board.id)

    def test_patch_other_board(self):
        """Reject moving a task to another board, even as a member."""
        task = self.create_task()
        other = Board.objects.create(title='Other', owner=self.owner)
        other.members.add(self.member)
        response = self.client.patch(
            f'/api/tasks/{task.id}/', {'board': other.id}, format='json'
        )
        self.assertEqual(response.status_code, 400, response.data)
        task.refresh_from_db()
        self.assertEqual(task.board_id, self.board.id)

    def test_delete_permissions(self):
        """Restrict task deletion to authorized users."""
        task = self.create_task()
        other = User.objects.create_user(username='other')
        self.board.members.add(other)
        self.client.force_authenticate(other)
        url = f'/api/tasks/{task.id}/'
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.delete(url).status_code, 204)

    def test_delete_invalid_task_id(self):
        """Reject malformed IDs without deleting an existing task."""
        task = self.create_task()
        for value in ('invalid', '-1', f'+{task.id}'):
            response = self.client.delete(f'/api/tasks/{value}/')
            self.assertEqual(response.status_code, 400)
        self.assertTrue(Task.objects.filter(pk=task.pk).exists())

    def test_delete_missing_task(self):
        """Return not found for a valid but nonexistent task ID."""
        response = self.client.delete('/api/tasks/999999/')
        self.assertEqual(response.status_code, 404)

    def test_delete_invalid_task_id_without_token(self):
        """Require authentication before validating a task ID."""
        self.client.force_authenticate(user=None)
        response = self.client.delete('/api/tasks/invalid/')
        self.assertEqual(response.status_code, 401)

    def test_patch_invalid_task_id(self):
        """Keep malformed update IDs from addressing existing tasks."""
        task = self.create_task()
        response = self.client.patch(
            f'/api/tasks/+{task.id}/', {'title': 'Changed'}, format='json'
        )
        self.assertEqual(response.status_code, 404)
        task.refresh_from_db()
        self.assertEqual(task.title, 'Test')

    def test_outsider_denied(self):
        """Deny task access to users outside the board."""
        task = self.create_task()
        self.client.force_authenticate(self.outsider)
        response = self.client.post(
            '/api/tasks/', self.payload, format='json'
        )
        self.assertEqual(response.status_code, 403)
        response = self.client.patch(
            f'/api/tasks/{task.id}/', {'title': 'X'}, format='json'
        )
        self.assertEqual(response.status_code, 403)
        response = self.client.get('/api/tasks/assigned-to-me/')
        self.assertEqual(response.data, [])

    def test_invalid_assignment_and_board(self):
        """Reject invalid assignments and missing boards."""
        payload = {**self.payload, 'assignee_id': self.outsider.id}
        response = self.client.post('/api/tasks/', payload, format='json')
        self.assertEqual(response.status_code, 400)
        payload = {**self.payload, 'board': 999999}
        response = self.client.post('/api/tasks/', payload, format='json')
        self.assertEqual(response.status_code, 404)

    def test_unauthenticated(self):
        """Require authentication for the reviewing endpoint."""
        self.client.force_authenticate(user=None)
        response = self.client.get('/api/tasks/reviewing/')
        self.assertEqual(response.status_code, 401)

    def test_owner_without_membership_cannot_create_task(self):
        """Prevent task creation by owners without membership."""
        self.client.force_authenticate(self.owner)
        self.board.members.clear()
        payload = {
            **self.payload,
            'assignee_id': None,
            'reviewer_id': None
        }
        response = self.client.post(
            '/api/tasks/', payload, format='json'
        )
        self.assertEqual(response.status_code, 403)

    def test_owner_without_membership_cannot_update_task(self):
        """Prevent task updates by owners without membership."""
        task = self.create_task()
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            f'/api/tasks/{task.id}/', {'title': 'Changed'}, format='json'
        )
        self.assertEqual(response.status_code, 403)
        task.refresh_from_db()
        self.assertEqual(task.title, 'Test')


class CommentAPITests(APITestCase):
    """Verify comment operations and author permissions."""

    def setUp(self):
        """Prepare the comment API test environment."""
        self.create_test_users()
        self.create_test_board()
        self.create_test_task()
        self.url = f'/api/tasks/{self.task.id}/comments/'
        self.client.force_authenticate(self.author)

    def create_test_users(self):
        """Create the users needed for permission tests."""
        self.author = User.objects.create_user(
            username='author',
            first_name='Max',
            last_name='Mustermann'
        )
        self.owner = User.objects.create_user(username='owner')
        self.outsider = User.objects.create_user(username='outsider')

    def create_test_board(self):
        """Create a board with the comment author as a member."""
        self.board = Board.objects.create(
            title='Test Board',
            owner=self.owner
        )
        self.board.members.add(self.author)

    def create_test_task(self):
        """Create a task for the comment tests."""
        self.task = Task.objects.create(
            board=self.board,
            creator=self.author,
            title='Test Task',
            due_date='2026-12-01'
        )

    def test_create_comment(self):
        """Create a comment with the authenticated author."""
        response = self.client.post(
            self.url,
            {'content': 'Test comment'},
            format='json'
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.data['author'],
            'Max Mustermann'
        )

    def test_list_comments(self):
        """Return comments belonging to the requested task."""
        Comment.objects.create(
            task=self.task,
            author=self.author,
            content='First comment'
        )
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

    def test_empty_comment(self):
        """Reject comments with empty content."""
        response = self.client.post(
            self.url,
            {'content': ''},
            format='json'
        )
        self.assertEqual(response.status_code, 400)

    def test_outsider_denied(self):
        """Prevent outsiders from reading or creating comments."""
        self.client.force_authenticate(self.outsider)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

        response = self.client.post(
            self.url,
            {'content': 'Test'},
            format='json'
        )
        self.assertEqual(response.status_code, 403)

    def test_delete_comment(self):
        """Allow authors to delete their own comments."""
        comment = Comment.objects.create(
            task=self.task,
            author=self.author,
            content='Delete me'
        )
        response = self.client.delete(
            f'{self.url}{comment.id}/'
        )
        self.assertEqual(response.status_code, 204)

    def test_delete_invalid_comment_ids(self):
        """Reject malformed task or comment IDs during deletion."""
        comment = Comment.objects.create(
            task=self.task, author=self.author, content='Keep me'
        )
        urls = (
            f'{self.url}invalid/',
            f'/api/tasks/invalid/comments/{comment.id}/',
        )
        for url in urls:
            self.assertEqual(self.client.delete(url).status_code, 400)
        self.assertTrue(Comment.objects.filter(pk=comment.pk).exists())

    def test_delete_missing_comment(self):
        """Return not found for a valid but nonexistent comment ID."""
        response = self.client.delete(f'{self.url}999999/')
        self.assertEqual(response.status_code, 404)

    def test_delete_invalid_comment_id_without_token(self):
        """Require authentication before validating comment IDs."""
        self.client.force_authenticate(user=None)
        response = self.client.delete(f'{self.url}invalid/')
        self.assertEqual(response.status_code, 401)

    def test_owner_cannot_delete_comment(self):
        """Prevent owners from deleting comments by other users."""
        comment = Comment.objects.create(
            task=self.task,
            author=self.author,
            content='Protected comment'
        )
        self.client.force_authenticate(self.owner)
        response = self.client.delete(
            f'{self.url}{comment.id}/'
        )
        self.assertEqual(response.status_code, 403)

    def test_unauthenticated(self):
        """Require authentication for comment requests."""
        self.client.force_authenticate(user=None)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 401)

    def test_task_not_found(self):
        """Return not found when the task does not exist."""
        response = self.client.get(
            '/api/tasks/999999/comments/'
        )
        self.assertEqual(response.status_code, 404)
