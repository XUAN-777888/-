from django.db.models.signals import post_save, m2m_changed
from django.dispatch import receiver
from django.contrib.auth.models import User, Group


@receiver(m2m_changed, sender=User.groups.through)
def ensure_content_admin_staff_status(sender, instance, action, **kwargs):
    """
    当用户被添加到内容管理员组时，自动设置 is_staff = True
    当用户从内容管理员组移除时，自动设置 is_staff = False（如果不是其他管理员组的成员）
    """
    if action in ['post_add', 'post_remove']:
        content_admin_group = Group.objects.filter(name='内容管理员').first()
        if content_admin_group:
            # 检查用户是否在内容管理员组中
            in_content_admin = instance.groups.filter(name='内容管理员').exists()

            # 检查用户是否在其他管理员组中
            in_other_admin_groups = instance.groups.exclude(name='内容管理员').exists()

            if in_content_admin and not instance.is_staff:
                # 用户被添加到内容管理员组但 is_staff 为 False，需要设置
                instance.is_staff = True
                instance.save()
            elif not in_content_admin and not in_other_admin_groups and instance.is_staff:
                # 用户从所有管理员组移除，但 is_staff 仍为 True，需要重置
                instance.is_staff = False
                instance.save()
