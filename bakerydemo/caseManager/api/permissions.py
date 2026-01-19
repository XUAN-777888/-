# caseManager/api/permissions.py
from rest_framework import permissions
from rest_framework.authentication import TokenAuthentication, SessionAuthentication
from rest_framework.permissions import BasePermission


class MobileTokenAuthentication(TokenAuthentication):
    """移动端Token认证"""
    keyword = 'Token'  # 使用Token，与前端保持一致


class IsAuthenticatedOrReadOnlyForMobile(BasePermission):
    """
    移动端权限控制：
    - GET请求：无需认证
    - POST/PUT/DELETE：需要认证
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_authenticated


class IsContentAdminForAPI(BasePermission):
    """API端的内容管理员权限"""
    def has_permission(self, request, view):
        if request.user.is_superuser:
            return True
        return request.user.groups.filter(name='内容管理员').exists()
