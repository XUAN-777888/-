# create_test_user.py - 创建一个测试用户

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bakerydemo.settings.dev')
django.setup()

from django.contrib.auth.models import User


# 创建测试用户
def create_test_user():
    username = 'testuser'
    password = 'testpassword123'

    # 检查用户是否存在
    if User.objects.filter(username=username).exists():
        user = User.objects.get(username=username)
        user.set_password(password)
        user.save()
        print(f'用户 {username} 已存在，密码已重置为: {password}')
    else:
        user = User.objects.create_user(
            username=username,
            password=password,
            email='test@example.com',
            is_staff=True,  # 确保有后台访问权限
            is_active=True
        )
        print(f'用户 {username} 已创建，密码: {password}')

    print(f'登录信息:')
    print(f'用户名: {username}')
    print(f'密码: {password}')
    print(f'可用于测试的登录API: POST http://127.0.0.1:8000/api/auth/login/')


if __name__ == '__main__':
    create_test_user()
