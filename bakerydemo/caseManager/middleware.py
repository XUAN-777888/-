from django.http import HttpResponseRedirect, HttpResponseForbidden
from django.utils.deprecation import MiddlewareMixin
from django.urls import reverse


class ContentAdminPermissionMiddleware(MiddlewareMixin):
    """
    内容管理员权限控制中间件
    """

    # 允许内容管理员访问的URL模式
    ALLOWED_URLS = [
        # 自定义模型URL
        '/admin/snippets/caseManager/casemanagement/',
        '/admin/snippets/caseManager/project/',
        '/admin/snippets/caseManager/downloadrecord/',
        '/admin/snippets/caseManager/filemanagement/',
        '/admin/snippets/caseManager/businesssection/',
        '/admin/snippets/caseManager/tagmanagement/',
        '/admin/snippets/caseManager/prompttitle/',

        # 用户和组管理
        '/admin/users/',
        '/admin/groups/',

        # 网站历史
        '/admin/reports/site-history/',

        # 必要的管理界面URL
        '/admin/',
        '/admin/login/',
        '/admin/logout/',
        '/admin/password_change/',
        '/admin/password_change/done/',
        '/admin/jsi18n/',
    ]

    def process_request(self, request):
        current_path = request.path

        # 允许所有用户访问根URL和登录相关页面
        if current_path == '/' or current_path.startswith('/admin/login'):
            return None

        # 对于未认证用户，允许访问管理登录页面
        if not request.user.is_authenticated and current_path.startswith('/admin/'):
            # 如果是管理界面但未登录，重定向到登录页面
            if current_path != '/admin/login/' and not current_path.startswith('/admin/login/'):
                return HttpResponseRedirect(reverse('wagtailadmin_login'))
            return None

        # 跳过超级用户
        if request.user.is_superuser:
            return None

        # 检查用户是否有工作人员状态
        if not request.user.is_staff:
            # 如果没有工作人员状态，不允许访问管理界面
            if current_path.startswith('/admin/'):
                return HttpResponseForbidden("您没有权限访问管理界面")
            return None

        # 检查用户是否在内容管理员组中
        if request.user.groups.filter(name='内容管理员').exists():
            # 检查当前路径是否在允许的URL列表中
            allowed = any(current_path.startswith(url) for url in self.ALLOWED_URLS)

            # 如果不在允许列表中，返回403禁止访问
            if not allowed and current_path.startswith('/admin/'):
                return HttpResponseForbidden("您没有权限访问此页面")

        return None


from django.utils.deprecation import MiddlewareMixin


class CaseMaterialTabsMiddleware(MiddlewareMixin):
    def process_template_response(self, request, response):
        # 检查是否是案例素材管理的相关页面
        if hasattr(response, 'context_data') and response.context_data is not None:
            if '/admin/snippets/caseManager/' in request.path or '/admin/caseManager/' in request.path:
                # 添加标签页数据到上下文
                tabs = [
                    {'name': '案例管理', 'url': '/admin/snippets/caseManager/casemanagement/', 'is_active': False},
                    {'name': '项目管理', 'url': '/admin/snippets/caseManager/project/', 'is_active': False},
                    {'name': '下载记录', 'url': '/admin/snippets/caseManager/downloadrecord/', 'is_active': False},
                    {'name': '下载记录统计', 'url': '/admin/caseManager/downloadrecord-stats/', 'is_active': False},
                    {'name': '文件管理', 'url': '/admin/snippets/caseManager/filemanagement/', 'is_active': False},
                    {'name': '业务模块', 'url': '/admin/snippets/caseManager/businesssection/', 'is_active': False},
                    {'name': '标签管理', 'url': '/admin/snippets/caseManager/tagmanagement/', 'is_active': False},
                    {'name': '提示标题', 'url': '/admin/snippets/caseManager/prompttitle/', 'is_active': False},
                ]

                # 设置当前激活的标签页
                current_path = request.path
                for tab in tabs:
                    if tab['url'] in current_path:
                        tab['is_active'] = True
                        break

                response.context_data['tabs'] = tabs
                response.context_data['page_title'] = '案例素材管理'

        return response


# caseManager/middleware.py (在现有内容基础上添加)

import json
from django.http import JsonResponse
from django.core.exceptions import PermissionDenied
from rest_framework import status


class APIExceptionMiddleware:
    """确保API错误返回JSON而不是HTML"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        return response

    def process_exception(self, request, exception):
        # 只处理API路径的异常
        if request.path.startswith('/api/'):
            import traceback
            error_detail = str(exception)

            # 记录错误日志
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"API Error at {request.path}: {error_detail}")
            logger.error(traceback.format_exc())

            # 根据异常类型返回不同的状态码
            if isinstance(exception, PermissionDenied):
                status_code = status.HTTP_403_FORBIDDEN
            else:
                status_code = status.HTTP_500_INTERNAL_SERVER_ERROR

            return JsonResponse({
                'success': False,
                'error': error_detail,
                'path': request.path,
                'method': request.method
            }, status=status_code)

        return None


class ViteClientRedirectMiddleware:
    """
    处理Vite客户端请求的中间件，将/@vite/client重定向到Vite开发服务器
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        # Vite开发服务器地址
        self.vite_server_url = 'http://localhost:5173'
    
    def __call__(self, request):
        # 检查是否是Vite客户端请求
        if request.path.startswith('/@vite/client') or request.path.startswith('/@vite/'):
            # 构建重定向URL
            redirect_url = f"{self.vite_server_url}{request.path}"
            return HttpResponseRedirect(redirect_url)
        
        # 正常处理其他请求
        return self.get_response(request)
