# caseManager/api/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'cases', views.MobileCaseViewSet, basename='mobile-case')
router.register(r'tags', views.TagViewSet, basename='mobile-tag')
router.register(r'projects', views.ProjectViewSet, basename='mobile-project')
router.register(r'business-sections', views.BusinessSectionViewSet, basename='mobile-business-section')



from django.http import JsonResponse

def test_ping(request):
    return JsonResponse({'status': 'success', 'message': 'API路由工作正常！'})


# 添加一个简单的JSON响应路由
def simple_json_view(request):
    from django.http import JsonResponse
    return JsonResponse({'status': 'success', 'message': 'Simple JSON API working!'})

urlpatterns = [

    # 认证相关
    path('auth/csrf/', views.get_csrf_token, name='get_csrf_token'),
    path('auth/login/', views.mobile_login, name='mobile_login'),
    path('auth/logout/', views.mobile_logout, name='mobile_logout'),
    path('auth/status/', views.check_login_status, name='check_login_status'),
    path('debug/', views.debug_routes, name='debug_routes'),

    # 简单测试路由
    path('ping/', test_ping, name='test-ping'),
    path('test/', views.test_api, name='test-api'),
    path('config/logo/', views.get_mobile_logo, name='get_mobile_logo'),
    # 首页数据
    path('home/', views.home_data, name='home_data_fallback'),

    # 包含DRF路由
    path('', include(router.urls)),
]
