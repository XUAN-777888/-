from django.apps import AppConfig

class CasemanagerConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'caseManager'

    def ready(self):
        # 导入信号处理器
        import caseManager.signals
