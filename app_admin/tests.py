from django.contrib.auth.models import User
from django.test import TestCase


class AdminUserProfileAuthTest(TestCase):
    """后台用户资料页仅允许超级管理员访问的回归测试"""

    def test_anonymous_denied(self):
        resp = self.client.get('/admin/user_profile/')
        self.assertEqual(resp.status_code, 403)

    def test_normal_user_denied(self):
        user = User.objects.create_user('normal', password='pwd')
        self.client.force_login(user)
        resp = self.client.get('/admin/user_profile/')
        self.assertEqual(resp.status_code, 403)

    def test_superuser_allowed(self):
        admin = User.objects.create_superuser('admin', 'admin@example.com', 'pwd')
        self.client.force_login(admin)
        resp = self.client.get('/admin/user_profile/')
        self.assertEqual(resp.status_code, 200)
