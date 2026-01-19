from django.shortcuts import render
from django.views.generic import TemplateView


class CaseCenterView(TemplateView):
    """案例中心页面"""
    template_name = 'case_center.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # 可以在这里添加额外的上下文数据
        return context
