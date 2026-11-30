from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from boards_app.models import Board
from tasks_app.models import Comment, Task


class TaskAPITests(APITestCase):
    def setUp(self):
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
        return Task.objects.create(
            board=self.board, creator=self.member, title='Test',
            assignee=self.member, reviewer=self.member, due_date='2026-12-01'
        )

    def test_create_and_list(self):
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
        task = self.create_task()
        Comment.objects.create(task=task, author=self.member, content='Test')
        response = self.client.get('/api/tasks/assigned-to-me/')
        self.assertEqual(response.data[0]['comments_count'], 1)
        response = self.client.get(f'/api/boards/{self.board.id}/')
        self.assertEqual(response.data['tasks'][0]['comments_count'], 1)

    def test_patch_and_board_change(self):
        task = self.create_task()
        url = f'/api/tasks/{task.id}/'
        response = self.client.patch(
            url, {'status': 'done', 'assignee_id': None}, format='json'
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertIsNone(response.data['assignee'])
        self.assertEqual(response.data['status'], 'done')
        response = self.client.patch(
            url, {'board': self.board.id}, format='json'
        )
        self.assertEqual(response.status_code, 400, response.data)

    def test_delete_permissions(self):
        task = self.create_task()
        other = User.objects.create_user(username='other')
        self.board.members.add(other)
        self.client.force_authenticate(other)
        url = f'/api/tasks/{task.id}/'
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.delete(url).status_code, 204)

    def test_outsider_denied(self):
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
        payload = {**self.payload, 'assignee_id': self.outsider.id}
        response = self.client.post('/api/tasks/', payload, format='json')
        self.assertEqual(response.status_code, 400)
        payload = {**self.payload, 'board': 999999}
        response = self.client.post('/api/tasks/', payload, format='json')
        self.assertEqual(response.status_code, 404)

    def test_unauthenticated(self):
        self.client.force_authenticate(user=None)
        response = self.client.get('/api/tasks/reviewing/')
        self.assertEqual(response.status_code, 401)

    def test_owner_without_membership_cannot_create_task(self):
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
        task = self.create_task()
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            f'/api/tasks/{task.id}/', {'title': 'Changed'}, format='json'
        )
        self.assertEqual(response.status_code, 403)
        task.refresh_from_db()
        self.assertEqual(task.title, 'Test')


class CommentAPITests(APITestCase):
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
        Comment.objects.create(
            task=self.task,
            author=self.author,
            content='First comment'
        )
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

    def test_empty_comment(self):
        response = self.client.post(
            self.url,
            {'content': ''},
            format='json'
        )
        self.assertEqual(response.status_code, 400)

    def test_outsider_denied(self):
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
        comment = Comment.objects.create(
            task=self.task,
            author=self.author,
            content='Delete me'
        )
        response = self.client.delete(
            f'{self.url}{comment.id}/'
        )
        self.assertEqual(response.status_code, 204)

    def test_owner_cannot_delete_comment(self):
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
        self.client.force_authenticate(user=None)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 401)

    def test_task_not_found(self):
        response = self.client.get(
            '/api/tasks/999999/comments/'
        )
        self.assertEqual(response.status_code, 404)