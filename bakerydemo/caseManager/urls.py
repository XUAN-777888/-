# caseManager/urls.py
from django.urls import path
from .views import CaseCenterView

app_name = 'caseManager'

urlpatterns = [
    # 标签数据API
    # path('api/tags/', views.get_tags_api, name='get_tags_api'),
    # 测试API
    # path('api/test-tags/', views.test_tags_api, name='test_tags_api'),
    # 案例中心页面
    path('case-center/', CaseCenterView.as_view(), name='case_center'),
]
