import debug_toolbar
from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from wagtail import urls as wagtail_urls
from wagtail.admin import urls as wagtailadmin_urls
from wagtail.contrib.sitemaps.views import sitemap
from wagtail.documents import urls as wagtaildocs_urls
from wagtail.images.views.serve import ServeView
from caseManager import views as caseManagerViews
from bakerydemo.search import views as search_views
from caseManager.views import CaseCenterView
from caseManager.wagtail_hooks import get_tags_api
from .api import api_router
# 导入DRF的认证视图，用于API的登录登出
from rest_framework.authtoken.views import obtain_auth_token
# 直接在主URL配置中添加一个简单的JSON API路由
def direct_json_api(request):
    from django.http import JsonResponse
    return JsonResponse({'status': 'success', 'message': 'Direct JSON API working!'})

# 导入caseManager的API视图函数
from caseManager.api.views import home_data, test_api,get_csrf_token,wagtail_login,wagtail_logout,mobile_login,mobile_logout,check_login_status,debug_routes,test_session,test_login_required, get_mobile_logo
from caseManager.api.urls import test_ping, urlpatterns as mobile_api_urls
# 导入调试视图


urlpatterns = [
    # 案例中心作为首页
    # path('', include('caseManager.urls')),
    path("django-admin/", admin.site.urls),
    # 调试视图
  
  
    # 直接添加一个简单的JSON API路由
    path('direct-api/', direct_json_api, name='direct-json-api'),
    # 直接在主URL配置中添加API路由
    path('api/ping/', test_ping, name='api-ping'),
    path('api/test/', test_api, name='api-test'),
    path('api/home/', home_data, name='api-home'),
    path('api/auth/csrf/', get_csrf_token, name='api-get_csrf_token'),
    path('api/auth/login/', mobile_login, name='api-mobile_login'),
    path('api/auth/logout/', mobile_logout, name='api-mobile_logout'),
    path('api/auth/status/', check_login_status, name='api-check_login_status'),
    path('api/debug/', debug_routes, name='api-debug_routes'),
    path('api/test-session/', test_session, name='api-test-session'),
    path('api/test-login-required/', test_login_required, name='api-test-login-required'),
    path('api/config/logo/', get_mobile_logo, name='get_mobile_logo'),
    # 包含DRF案例管理API路由
    path('api/', include(mobile_api_urls)),

    path("admin/", include(wagtailadmin_urls)),
    path('admin/caseManager/', include('caseManager.urls')),
    path("documents/", include(wagtaildocs_urls)),
    re_path(
        r"^images/([^/]*)/(\d*)/([^/]*)/[^/]*$",
        ServeView.as_view(),
        name="wagtailimages_serve",
    ),
    path("search/", search_views.search, name="search"),
    path("sitemap.xml", sitemap),
    path("api/v2/", api_router.urls),
    path("__debug__/", include(debug_toolbar.urls)),
    # path('admin/api/tags/tree/', caseManagerViews.get_tag_tree, name='get_tag_tree'),
    # 添加我们的API路由 - 放在wagtailadmin_urls之前
    # path('admin/api/tags/', caseManagerViews.get_tags_api, name='get_tags_api'),  # 新增
    # path('admin/api/test-tags/', caseManagerViews.test_tags_api, name='test_tags_api'),  # 新增
    # API 路由
    path('admin/api/tags/', get_tags_api, name='get_tags_api'),

    path(r'', include(wagtail_urls)),

]


if settings.DEBUG:
    from django.conf.urls.static import static
    from django.contrib.staticfiles.urls import staticfiles_urlpatterns
    from django.views.generic import TemplateView
    from django.views.generic.base import RedirectView

    # Serve static and media files from development server
    urlpatterns += staticfiles_urlpatterns()
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += [
        path(
            "favicon.ico",
            RedirectView.as_view(url=settings.STATIC_URL + "img/bread-favicon.ico"),
        )
    ]

    # Add views for testing 404 and 500 templates
    urlpatterns += [
        path("test404/", TemplateView.as_view(template_name="404.html")),
        path("test500/", TemplateView.as_view(template_name="500.html")),
    ]

urlpatterns += [
    path("", include(wagtail_urls)),
]
# 静态文件服务
urlpatterns += staticfiles_urlpatterns()
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
