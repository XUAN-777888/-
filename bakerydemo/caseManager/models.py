
import uuid
from pypinyin import lazy_pinyin
from datetime import datetime
import os
import json
import base64
from django.utils.text import get_valid_filename
from django.conf import settings 
from wagtail.models import Page
from bakerydemo.base.models import CustomTag
from mptt.models import MPTTModel
from wagtail.documents.models import Document
from wagtail.images.models import Image as WagtailImage
from django.utils.html import format_html
from django.db import models
from wagtail.admin.panels import HelpPanel
from django import forms
from wagtail.admin.panels import FieldPanel, TabbedInterface, ObjectList, MultiFieldPanel, FieldRowPanel, Panel
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
import tempfile
import shutil



# 创建一个可序列化的函数
def generate_project_id():
    return str(uuid.uuid4())[:50]



class BusinessSection(models.Model):
    """业务模块模型 - 匹配 dev_projectclass 表结构"""
    id = models.CharField(primary_key=True, max_length=50, db_column='Id', verbose_name="主键ID")
    business_name = models.CharField(max_length=100, db_column='className', blank=True, null=True,
                                     verbose_name="分类名称")
    parent_id = models.CharField(max_length=50, db_column='parentId', blank=True, null=True, verbose_name="父级ID")
    sort = models.IntegerField(db_column='sort', default=1, verbose_name="排序")
    short = models.CharField(max_length=20, db_column='Short', blank=True, null=True, verbose_name="缩写")

    def __str__(self):
        return self.business_name or "未命名业务模块"




    class Meta:
        db_table = 'dev_projectclass'
        verbose_name = "业务模块"
        verbose_name_plural = "业务模块"
        ordering = ['sort']




# 操作类型常量定义
ACTION_LOGIN = 0  # 登录
ACTION_VIEW_CASE = 10  # 查看案例
ACTION_FILTER_TAGS = 20  # 筛选标签
ACTION_VIEW_DETAIL = 30  # 查看详情
ACTION_DOWNLOAD = 1  # 下载

class DownloadRecord(models.Model):
    """下载记录模型 - 匹配 dev_download_history 表结构"""
    id = models.CharField(primary_key=True, max_length=50, db_column='Id', verbose_name="主键ID")
    case_id = models.CharField(max_length=50, db_column='caseId', blank=True, null=True, verbose_name="案例ID")
    file_id = models.CharField(max_length=50, db_column='fileId', blank=True, null=True, verbose_name="文件ID")
    downloader = models.CharField(max_length=100, db_column='downloadUser', blank=True, null=True,
                                  verbose_name="下载人")
    download_time = models.CharField(max_length=50, db_column='downloadDate', blank=True, null=True,
                                     verbose_name="下载时间")
    case_name = models.CharField(max_length=300, db_column='caseName', blank=True, null=True, verbose_name="案例名称")
    file_name = models.CharField(max_length=300, db_column='fileName', blank=True, null=True, verbose_name="文件名称")
    file_url = models.CharField(max_length=500, db_column='fileUrl', blank=True, null=True, verbose_name="文件URL")
    action = models.IntegerField(db_column='action', blank=True, null=True, verbose_name="操作动作")

    def __str__(self):
        return f"{self.downloader} - {self.case_name}"
    
    def action_display(self):
        """操作类型中文显示"""
        action_map = {
            ACTION_LOGIN: '登录',
            ACTION_VIEW_CASE: '查看案例',
            ACTION_FILTER_TAGS: '筛选标签',
            ACTION_VIEW_DETAIL: '查看详情',
            ACTION_DOWNLOAD: '下载'
        }
        return action_map.get(self.action, f'未知操作({self.action})') if self.action is not None else '无操作'
    
    action_display.short_description = "操作类型"



    class Meta:
        db_table = 'dev_download_history'
        verbose_name = "下载记录"
        verbose_name_plural = "下载记录"
        ordering = ['-download_time']





class TagManagement(models.Model):
    """标签管理模型 - 匹配 dev_tag 表结构"""
    id = models.CharField(primary_key=True, max_length=50, db_column='Id', verbose_name="主键ID")
    tag_name = models.CharField(max_length=255, db_column='tagName', blank=True, null=True, verbose_name="标签名称")
    parent_id = models.CharField(max_length=50, db_column='parentId', default='0', verbose_name="父级ID")
    tag_level = models.IntegerField(db_column='tagLevel', default=0, verbose_name="标签级别")
    sort = models.IntegerField(db_column='sort', default=1, verbose_name="排序")
    state = models.IntegerField(db_column='state', default=0, verbose_name="状态")
    plate_id = models.CharField(max_length=500, db_column='plateId', blank=True, null=True, verbose_name="板块ID")
    plate = models.CharField(max_length=500, db_column='plate', blank=True, null=True, verbose_name="板块名称")
    display = models.BigIntegerField(db_column='display', default=0, verbose_name="显示")
    naming = models.CharField(max_length=50, db_column='Naming', blank=True, null=True, verbose_name="命名")
    #lft = models.PositiveIntegerField(db_column='lft', default=0, verbose_name="左值")
    #rght = models.PositiveIntegerField(db_column='rght', default=0, verbose_name="右值")
    #tree_id = models.PositiveIntegerField(db_column='tree_id', default=0, verbose_name="树ID")

    def __str__(self):
        return self.tag_name or "未命名标签"

    @property
    def has_children(self):
        """判断是否有子标签"""
        return TagManagement.objects.filter(parent_id=self.id).exists()

    @property
    def level(self):
        """层级属性 - 用于模板中的缩进"""
        return self.tag_level

    def has_children_display(self):
        """在列表中显示是否有子标签"""
        if self.has_children:
            return format_html('<span style="color: green;">✓</span>')
        return format_html('<span style="color: red;">✗</span>')
    has_children_display.short_description = "有子标签"



    panels = [
        FieldPanel('tag_name'),
        FieldPanel('parent_id'),
        FieldPanel('plate'),
        FieldPanel('sort'),
        FieldPanel('display'),
        FieldPanel('naming'),
    ]

    class Meta:
        db_table = 'dev_tag'
        verbose_name = "标签管理"
        verbose_name_plural = "标签管理"
        ordering = ['sort']


class PromptTitle(models.Model):
    """提示标题模型 - 匹配 dev_tips 表结构"""
    id = models.CharField(primary_key=True, max_length=50, db_column='id', verbose_name="主键ID")
    title = models.CharField(max_length=255, db_column='title', blank=True, null=True, verbose_name="提示标题")
    location = models.CharField(max_length=100, db_column='Location', blank=True, null=True, verbose_name="位置")

    class UploadFilePanel(Panel):
        def __init__(self, field_name="upload_file", **kwargs):
            self.field_name = field_name
            super().__init__(**kwargs)

        def clone_kwargs(self):
            kwargs = super().clone_kwargs()
            kwargs["field_name"] = self.field_name
            return kwargs

        def get_form_options(self):
            return {}

        class BoundPanel(Panel.BoundPanel):
            def render_html(self, parent_context=None):
                bound_field = self.form[self.panel.field_name]
                return format_html(
                    '<div class="w-field" id="prompttitle-upload-file-field">'
                    '<label class="w-field__label" for="{}">{}</label>'
                    '<div class="w-field__input">{}</div>'
                    "</div>",
                    bound_field.id_for_label,
                    bound_field.label,
                    bound_field.as_widget(),
                )

    def get_image_url(self):
        """获取图片URL"""
        from django.conf import settings
        
        # 特殊ID处理
        special_paths = {
            "9c69e448-736f-4f72-b9a2-ea54d9ab7b66": "Mobile_logo",
            "475bc4a8-4cac-4306-a966-02a5354f736a": "PC_login_logo",
            "bb6b6c13-3315-4f2a-b088-f2ee9713ca63": "PC_home_logo",
        }

        found_name = None
        found_is_image = False
        is_special = False
        special_dir_name = ""
        found_full_path = None

        candidates = []
        for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.svg']:
            candidates.append((f"{self.id}{ext}", True))
        # 只查找图片
        
        if self.id in special_paths:
            is_special = True
            special_dir_name = special_paths[self.id]
            
            # 寻找项目根目录
            project_root = settings.BASE_DIR
            if not os.path.exists(os.path.join(project_root, "manage.py")):
                parent = os.path.dirname(project_root)
                if os.path.exists(os.path.join(parent, "manage.py")):
                    project_root = parent

            upload_root = os.path.join(project_root, "Upload")
            target_dir = os.path.join(upload_root, special_dir_name)
            
            for filename, is_image in candidates:
                file_path = os.path.join(target_dir, filename)
                if os.path.exists(file_path):
                    found_name = filename
                    found_is_image = is_image
                    found_full_path = file_path
                    break
        
        # 如果不是特殊ID，或者特殊目录下没找到（可能是旧数据），尝试在默认Tag目录下找
        if not found_name:
            tag_dir = os.path.join(os.path.abspath(settings.MEDIA_ROOT), 'Tag')
            for filename, is_image in candidates:
                if os.path.exists(os.path.join(tag_dir, filename)):
                    found_name = filename
                    found_is_image = is_image
                    is_special = False # 在Tag下找到的，不算特殊位置
                    break

        if not found_name:
            return None

        if is_special and found_is_image and found_full_path:
            # 特殊位置的文件，尝试读取并转为Base64显示
            try:
                import base64
                with open(found_full_path, "rb") as f:
                    data = f.read()
                    encoded = base64.b64encode(data).decode('utf-8')
                    
                ext = os.path.splitext(found_name)[1].lower()
                mime_type = "image/jpeg"
                if ext == ".png":
                    mime_type = "image/png"
                elif ext == ".gif":
                    mime_type = "image/gif"
                elif ext == ".svg":
                    mime_type = "image/svg+xml"
                elif ext == ".webp":
                    mime_type = "image/webp"
                
                return f"data:{mime_type};base64,{encoded}"
            except Exception:
                pass

        return settings.MEDIA_URL + f"Tag/{found_name}"

    def cover_image_preview(self):
        from django.conf import settings
        
        # 特殊ID处理
        special_paths = {
            "9c69e448-736f-4f72-b9a2-ea54d9ab7b66": "Mobile_logo",
            "475bc4a8-4cac-4306-a966-02a5354f736a": "PC_login_logo",
            "bb6b6c13-3315-4f2a-b088-f2ee9713ca63": "PC_home_logo",
        }

        found_name = None
        found_is_image = False
        is_special = False
        special_dir_name = ""
        found_full_path = None

        candidates = []
        for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.svg']:
            candidates.append((f"{self.id}{ext}", True))
        for ext in ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.zip', '.rar', '.txt']:
            candidates.append((f"{self.id}{ext}", False))

        if self.id in special_paths:
            is_special = True
            special_dir_name = special_paths[self.id]
            
            # 寻找项目根目录
            project_root = settings.BASE_DIR
            if not os.path.exists(os.path.join(project_root, "manage.py")):
                parent = os.path.dirname(project_root)
                if os.path.exists(os.path.join(parent, "manage.py")):
                    project_root = parent

            upload_root = os.path.join(project_root, "Upload")
            target_dir = os.path.join(upload_root, special_dir_name)
            
            for filename, is_image in candidates:
                file_path = os.path.join(target_dir, filename)
                if os.path.exists(file_path):
                    found_name = filename
                    found_is_image = is_image
                    found_full_path = file_path
                    break
        
        # 如果不是特殊ID，或者特殊目录下没找到（可能是旧数据），尝试在默认Tag目录下找
        if not found_name:
            tag_dir = os.path.join(os.path.abspath(settings.MEDIA_ROOT), 'Tag')
            for filename, is_image in candidates:
                if os.path.exists(os.path.join(tag_dir, filename)):
                    found_name = filename
                    found_is_image = is_image
                    is_special = False # 在Tag下找到的，不算特殊位置
                    break

        if not found_name:
            return format_html(
                '<div style="width: 80px; height: 60px; display: flex; align-items: center; justify-content: center; '
                'background: #f5f5f5; border-radius: 4px; border: 1px solid #ddd; color: #999; font-size: 12px;">'
                '无文件'
                '</div>'
            )

        if is_special and found_is_image and found_full_path:
            # 特殊位置的文件，尝试读取并转为Base64显示
            try:
                import base64
                with open(found_full_path, "rb") as f:
                    data = f.read()
                    encoded = base64.b64encode(data).decode('utf-8')
                    
                ext = os.path.splitext(found_name)[1].lower()
                mime_type = "image/jpeg"
                if ext == ".png":
                    mime_type = "image/png"
                elif ext == ".gif":
                    mime_type = "image/gif"
                elif ext == ".svg":
                    mime_type = "image/svg+xml"
                elif ext == ".webp":
                    mime_type = "image/webp"
                
                src = f"data:{mime_type};base64,{encoded}"
                
                return format_html(
                    '<div style="width: 80px; height: 60px; overflow: hidden; border-radius: 4px; border: 1px solid #ddd;'
                    'display: flex; align-items: center; justify-content: center; position: relative;">'
                    '<img src="{}" style="max-width: 100%; max-height: 100%; object-fit: contain;" loading="lazy" />'
                    '<div style="position: absolute; bottom: 0; left: 0; right: 0; background: rgba(24, 144, 255, 0.8); '
                    'color: white; font-size: 8px; text-align: center; padding: 1px;">{}</div>'
                    '</div>',
                    src,
                    special_dir_name
                )
            except Exception:
                # 如果读取失败，回退到只显示位置文字
                pass

        if is_special:
            # 特殊位置的文件，非图片或读取失败，只显示位置提示
            return format_html(
                '<div style="width: 80px; height: 60px; display: flex; align-items: center; justify-content: center; '
                'background: #e6f7ff; border-radius: 4px; border: 1px solid #91d5ff; color: #1890ff; font-size: 10px; '
                'text-align: center; padding: 2px;">'
                '位于:<br>{}'
                '</div>',
                special_dir_name
            )

        full_url = settings.MEDIA_URL + f"Tag/{found_name}"
        if found_is_image:
            return format_html(
                '<div style="width: 80px; height: 60px; overflow: hidden; border-radius: 4px; border: 1px solid #ddd;'
                'display: flex; align-items: center; justify-content: center;">'
                '<img src="{}" style="max-width: 100%; max-height: 100%; object-fit: contain;" loading="lazy" />'
                '</div>',
                full_url
            )

        file_icons = {
            '.pdf': 'PDF',
            '.doc': 'DOC', '.docx': 'DOC',
            '.xls': 'XLS', '.xlsx': 'XLS',
            '.ppt': 'PPT', '.pptx': 'PPT',
            '.zip': 'ZIP', '.rar': 'RAR',
            '.txt': 'TXT',
        }
        file_ext = os.path.splitext(found_name)[1].lower()
        file_type = file_icons.get(file_ext, 'FILE')
        return format_html(
            '<div style="width: 80px; height: 60px; display: flex; align-items: center; justify-content: center; '
            'background: #f0f0f0; border-radius: 4px; border: 1px solid #ddd; color: #666; font-size: 10px; '
            'font-weight: bold;">{}</div>',
            file_type
        )

    cover_image_preview.short_description = "预览"

    def __str__(self):
        return self.title or "未命名提示"

    class Meta:
        db_table = 'dev_tips'
        verbose_name = "提示标题"
        verbose_name_plural = "提示标题"
        ordering = ['title']


class PromptTitleForm(forms.ModelForm):
    upload_file = forms.FileField(required=False, label="上传文件")

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request", None)
        super().__init__(*args, **kwargs)

        if "location" in self.fields:
            if not self.instance.location:
                self.fields["location"].initial = "Tag"

            is_superuser = bool(getattr(getattr(self.request, "user", None), "is_superuser", False))
            if not is_superuser:
                self.fields["location"].disabled = True
                self.fields["location"].widget.attrs.update({"readonly": "readonly"})

    class Meta:
        model = PromptTitle
        fields = ["title", "location"]
        labels = {"title": "提示标题", "location": "位置"}

    def save(self, commit=True):
        instance = super().save(commit=False)
        if not instance.pk:
            instance.id = generate_project_id()
        if not instance.location:
            instance.location = "Tag"

        upload_file = self.cleaned_data.get("upload_file")
        if upload_file and hasattr(upload_file, "read"):
            try:
                if hasattr(upload_file, "seek"):
                    upload_file.seek(0)
            except Exception:
                pass

            file_bytes = upload_file.read()
            file_name = getattr(upload_file, "name", "") or "upload.bin"
            safe_name = get_valid_filename(os.path.basename(file_name))
            _, ext = os.path.splitext(safe_name)
            unique_name = f"{instance.id}{ext.lower()}"

            # 特殊ID对应的目录映射
            special_paths = {
                "9c69e448-736f-4f72-b9a2-ea54d9ab7b66": "Mobile_logo",
                "475bc4a8-4cac-4306-a966-02a5354f736a": "PC_login_logo",
                "bb6b6c13-3315-4f2a-b088-f2ee9713ca63": "PC_home_logo",
            }

            if instance.id in special_paths:
                # 如果是特殊ID，保存到项目根目录下的Upload目录中对应的子目录
                # 寻找项目根目录
                project_root = settings.BASE_DIR
                if not os.path.exists(os.path.join(project_root, "manage.py")):
                    parent = os.path.dirname(project_root)
                    if os.path.exists(os.path.join(parent, "manage.py")):
                        project_root = parent

                upload_root = os.path.join(project_root, "Upload")
                target_dir = os.path.join(upload_root, special_paths[instance.id])
                os.makedirs(target_dir, exist_ok=True)
                for _name in os.listdir(target_dir):
                    if _name.startswith(instance.id):
                        try:
                            os.remove(os.path.join(target_dir, _name))
                        except Exception:
                            pass
                file_path = os.path.join(target_dir, unique_name)
                with open(file_path, "wb") as f:
                    f.write(file_bytes)
            else:
                # 默认逻辑：保存到 MEDIA_ROOT/Tag
                tag_dir = os.path.join(os.path.abspath(settings.MEDIA_ROOT), "Tag")
                os.makedirs(tag_dir, exist_ok=True)
                for _name in os.listdir(tag_dir):
                    if _name.startswith(instance.id):
                        try:
                            os.remove(os.path.join(tag_dir, _name))
                        except Exception:
                            pass
                file_path = os.path.join(tag_dir, unique_name)
                with open(file_path, "wb") as f:
                    f.write(file_bytes)

        if commit:
            instance.save()
        return instance


PromptTitle.base_form = PromptTitleForm
PromptTitle.base_panels = [
    FieldPanel("location"),
    FieldPanel("title"),

]
PromptTitle.file_panels = [
    PromptTitle.UploadFilePanel(),
]
PromptTitle.edit_handler = TabbedInterface([
    ObjectList(PromptTitle.base_panels, heading="基本信息"),
  
])


# 导入信号相关模块
from django.db.models.signals import post_save
from django.dispatch import receiver

class Project(models.Model):
    """项目管理模型 - 匹配 dev_project 表结构"""
    id = models.CharField(primary_key=True, max_length=50, db_column='Id', verbose_name="主键ID",default=generate_project_id )
    project_name = models.CharField(max_length=500, db_column='projectName', blank=True, null=True,
                                    verbose_name="项目名称")
    project_number = models.CharField(max_length=50, db_column='projectNumber', blank=True, null=True,
                                      verbose_name="项目编号")
    project_date = models.CharField(max_length=50, db_column='projectDate', blank=True, null=True,
                                    verbose_name="项目日期")
    project_type_id = models.CharField(max_length=50, db_column='projectTypeId', blank=True, null=True,
                                       verbose_name="项目类型ID")
    case_count = models.IntegerField(db_column='caseCount', blank=True, null=True, verbose_name="案例数量")
    project_type = models.CharField(max_length=255, db_column='projectType', blank=True, null=True,
                                    verbose_name="项目类型")
    create_time = models.CharField(max_length=50, db_column='createTime', blank=True, null=True,
                                   verbose_name="创建时间")
    update_time = models.CharField(max_length=50, db_column='updateTime', blank=True, null=True,
                                   verbose_name="更新时间")
    tag_name = models.CharField(max_length=1000, db_column='tagName', blank=True, null=True, verbose_name="标签名称")
    file_id = models.CharField(max_length=50, db_column='fileId', blank=True, null=True, verbose_name="文件ID")
    plate_id = models.CharField(max_length=50, db_column='plateId', blank=True, null=True, verbose_name="板块ID")
    plate = models.CharField(max_length=255, db_column='plate', blank=True, null=True, verbose_name="板块")
    tag_ids = models.CharField(max_length=100, db_column='tagIds', blank=True, null=True, verbose_name="标签ID")

    # 注意：我们不添加外键关联，只使用多选功能
    # 业务板块将通过 plate 字段存储（多个板块用 ||| 分隔）

    def __str__(self):
        return self.project_name or "未命名项目"

    def get_plates_list(self):
        """从plate字段解析出业务板块列表"""
        if not self.plate:
            return []
        # 使用特殊分隔符解析
        return [p.strip() for p in self.plate.split('|||') if p.strip()]

    def plates_preview(self):
        """在管理界面预览业务板块"""
        plates = self.get_plates_list()
        if not plates:
            return "未选择业务板块"

        from django.utils.html import format_html
        html = '<div style="display: flex; flex-wrap: wrap; gap: 5px; max-width: 300px;">'
        for plate in plates[:5]:  # 只显示前5个
            html += f'<span style="background: #007d7e; color: white; padding: 3px 8px; border-radius: 12px; font-size: 12px;">{plate}</span>'

        if len(plates) > 5:
            html += f'<span style="background: #666; color: white; padding: 3px 8px; border-radius: 12px; font-size: 12px;">+{len(plates) - 5}</span>'

        html += '</div>'
        return format_html(html)

    plates_preview.short_description = "业务板块"
    plates_preview.allow_tags = True

    def save(self, *args, **kwargs):
        # 更新创建时间和更新时间
        if not self.create_time:
            self.create_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        self.update_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        super().save(*args, **kwargs)

    # 修改基础信息标签页，移除related_plate字段
    base_panels = [
        FieldPanel('project_name'),
        FieldPanel('project_number'),
        FieldPanel('project_date', widget=forms.SelectDateWidget),
        FieldPanel('project_type'),
        FieldPanel('plate'),
    ]

    # 标签信息标签页
    related_panels = [
        HelpPanel(
            content='点击下方的标签即可选中/取消选中，选中的标签将自动填充到"标签ID"和"标签名称"字段。',
            heading='标签选择说明'
        ),
        FieldPanel('tag_ids'),
        FieldPanel('tag_name'),
    ]

    class Meta:
        db_table = 'dev_project'
        verbose_name = "项目管理"
        verbose_name_plural = "项目管理"
        ordering = ['-create_time']


class FileManagement(models.Model):
    """文件管理模型 - 匹配 dev_files 表结构"""
    id = models.CharField(primary_key=True, max_length=50, db_column='Id', verbose_name="主键ID")
    file_name = models.CharField(max_length=255, db_column='filesName', blank=True, null=True, verbose_name="文件名称")
    file_url = models.CharField(max_length=500, db_column='filesUrl', blank=True, null=True, verbose_name="文件地址")
    file_type = models.CharField(max_length=20, db_column='fileType', blank=True, null=True, verbose_name="文件类型")
    # 移除了 project_id CharField，因为下面外键已经映射到同一列
    file_size = models.CharField(max_length=20, db_column='fileSize', blank=True, null=True, verbose_name="文件大小")
    upload_time = models.CharField(max_length=50, db_column='createTime', blank=True, null=True,
                                   verbose_name="上传时间")
 
    print_type = models.IntegerField(db_column='printType', blank=True, null=True, verbose_name="打印类型")

    # 保留外键关联，使用字符串字段存储ID
    related_project = models.ForeignKey(
        Project,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        to_field='id',  # 指定关联字段
        db_column='projectId',  # 使用相同的数据库列
        verbose_name="关联项目"
    )

    def __str__(self):
        return self.file_name or "未命名文件"

    def get_watermarked_image_url(self):
        """获取水印图片的URL - 调用CaseManagement的方法"""
        if not self.file_url:
            return None
        
        # 创建CaseManagement实例来调用其方法
        case_manager = CaseManagement()
        case_manager.files_url = self.file_url  # 适配字段名差异
        return case_manager.get_watermarked_image_url()

    def get_compressed_image_url(self):
        """获取压缩图片的URL - 调用CaseManagement的方法"""
        if not self.file_url:
            return None
        
        # 创建CaseManagement实例来调用其方法
        case_manager = CaseManagement()
        case_manager.files_url = self.file_url  # 适配字段名差异
        return case_manager.get_compressed_image_url()

    def cover_image_preview(self):
        """在管理列表显示图片预览 - 调用CaseManagement的方法"""
        if not self.file_url:
            return format_html(
                '<div style="width: 80px; height: 60px; display: flex; align-items: center; justify-content: center; '
                'background: #f5f5f5; border-radius: 4px; border: 1px solid #ddd; color: #999; font-size: 12px;">'
                '无文件'
                '</div>'
            )
        
        # 创建CaseManagement实例来调用其方法
        case_manager = CaseManagement()
        case_manager.files_url = self.file_url  # 适配字段名差异
        print(case_manager.files_url)
        return case_manager.cover_image_preview()

    cover_image_preview.short_description = "预览"

    class Meta:
        db_table = 'dev_files'
        verbose_name = "文件管理"
        verbose_name_plural = "文件管理"
        ordering = ['-upload_time']

class CaseManagement(models.Model):
    """案例管理模型 - 匹配 dev_case 表结构"""
    # 将 original_id 作为主键，使用 CharField
    original_id = models.CharField(
        primary_key=True,
        max_length=50,
        db_column='Id',
        verbose_name="原始ID",
        default=generate_project_id
    )

    name = models.CharField(max_length=1000, db_column='name', blank=True, null=True, verbose_name="案例名称")
    case_type = models.CharField(max_length=60, db_column='caseType', blank=True, null=True, verbose_name="案例类型")
    case_code = models.CharField(max_length=500, db_column='caseCode', blank=True, null=True, verbose_name="案例编号")
    tag_ids = models.CharField(max_length=2000, db_column='tagIds', blank=True, null=True, verbose_name="标签ID")
    tag_name = models.CharField(max_length=2000, db_column='tagName', blank=True, null=True, verbose_name="标签名称")
    file_id = models.CharField(max_length=50, db_column='fileId', blank=True, null=True, verbose_name="文件ID")
   # files_url = models.CharField(max_length=500, db_column='filesUrl', blank=True, null=True, verbose_name="文件地址")
    files_url = models.FileField(upload_to='File/', db_column='filesUrl', blank=True, null=True, verbose_name="文件地址")
    # 在 CaseManagement 模型中，将 cover_file 改回 CharField
    cover_file = models.CharField(max_length=500, db_column='coverFile', blank=True, null=True, verbose_name="封面图")
    # project_id = models.CharField(max_length=50, db_column='projectId', blank=True, null=True, verbose_name="项目ID")
    project_name = models.CharField(max_length=100, db_column='projectName', blank=True, null=True,
                                    verbose_name="项目名称")
    download_count = models.IntegerField(db_column='downloadCount', blank=True, null=True, verbose_name="下载次数")
    detail = models.CharField(max_length=5000, db_column='detail', blank=True, null=True, verbose_name="描述")
    create_time = models.CharField(max_length=50, db_column='createTime', blank=True, null=True,
                                   verbose_name="创建时间")
    update_time = models.CharField(max_length=50, db_column='updateTime', blank=True, null=True,
                                   verbose_name="更新时间")
    project_number = models.CharField(max_length=50, db_column='projectNumber', blank=True, null=True,
                                      verbose_name="项目编号")
    # plate_id = models.CharField(max_length=50, db_column='plateId', blank=True, null=True, verbose_name="板块ID")
    plate = models.CharField(max_length=255, db_column='plate', blank=True, null=True, verbose_name="板块")
    display_tag = models.CharField(max_length=1000, db_column='displayTag', blank=True, null=True,
                                   verbose_name="显示标签")
    # 外键关联到 Project 模型
    related_project = models.ForeignKey(
        Project,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='cases',
        verbose_name="关联项目",
        to_field='id',  # 指定关联到 Project 的 id 字段
        db_column='projectId'  # 添加这行，指定数据库列名
    )

    # 外键关联到 BusinessSection 模型
    related_plate = models.ForeignKey(
        BusinessSection,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='cases',
        verbose_name="关联业务板块",
        to_field='id',
        db_column='plateId'  # 使用 plateId 列，确保数据库中有这个列
    )



    def process_image_with_watermark(self, image_url):
        """为图片添加水印并生成压缩版本 - 支持生成两种格式"""
        try:


            # 获取物理路径
            if image_url.startswith('/Upload/File/'):
                relative_path = image_url.replace('/Upload/File/', '')
                original_path = os.path.join(settings.MEDIA_ROOT, 'File', relative_path)
            elif image_url.startswith('File/'):
                relative_path = image_url.replace('File/', '')
                original_path = os.path.join(settings.MEDIA_ROOT, 'File', relative_path)
            else:
                filename = os.path.basename(image_url)
                original_path = os.path.join(settings.MEDIA_ROOT, 'File', filename)

            if not os.path.exists(original_path):
                print(f"原始图片不存在: {original_path}")
                return

            print(f"开始处理图片: {original_path}")

            # 打开原始图片
            original_image = Image.open(original_path)
            print(f"原始图片信息: 模式={original_image.mode}, 尺寸={original_image.size}, 格式={original_image.format}")

            # 获取基础名称和扩展名
            base_name, ext = os.path.splitext(original_path)

            # 1. 生成原有格式的水印图（print后缀）
            print_path = f"{base_name}print{ext}"
            print(f"生成原有格式水印图: {print_path}")

            if os.path.exists(print_path):
                print(f"原有格式水印图已存在，跳过生成")
            else:
                self.add_watermark_to_image(original_image.copy(), print_path)

            # 2. 生成新格式的水印图（_watermark后缀）
            watermarked_path = f"{base_name}_watermark{ext}"
            print(f"生成新格式水印图: {watermarked_path}")

            if os.path.exists(watermarked_path):
                print(f"新格式水印图已存在，跳过生成")
            else:
                # 重新打开图片
                with Image.open(original_path) as img_for_watermark:
                    self.add_watermark_to_image(img_for_watermark.copy(), watermarked_path)

            # 3. 生成压缩图片
            compressed_path = f"{base_name}_compressed{ext}"
            print(f"生成压缩图片: {compressed_path}")

            if os.path.exists(compressed_path):
                print(f"压缩图片已存在，跳过生成")
            else:
                # 重新打开图片
                with Image.open(original_path) as img_for_compress:
                    self.create_compressed_image(img_for_compress.copy(), compressed_path)

            # 验证文件
            # print(f"图片处理完成:")
            # print(f"原图: {original_path} (存在: {os.path.exists(original_path)})")
            # print(f"旧水印图: {print_path} (存在: {os.path.exists(print_path)})")
            # print(f"新水印图: {watermarked_path} (存在: {os.path.exists(watermarked_path)})")
            # print(f"压缩图: {compressed_path} (存在: {os.path.exists(compressed_path)})")

        except Exception as e:
            print(f"处理图片水印和压缩时出错: {e}")
            import traceback
            traceback.print_exc()


    def get_screen_construction_tags(self):
        """获取屏体构造标签（顶级标签为"屏体构造"的子标签）"""
        try:
            # 首先找到"屏体构造"顶级标签
            screen_parent = TagManagement.objects.filter(
                tag_name="屏体构造",
                parent_id__in=['0', '', None]  # 顶级标签
            ).first()

            if not screen_parent:
                return []

            # 获取当前案例的标签ID列表
            if not self.tag_ids:
                return []

            tag_id_list = [tid.strip() for tid in self.tag_ids.split(',') if tid.strip()]

            # 找到属于"屏体构造"的子标签
            screen_tags = []
            for tag_id in tag_id_list:
                try:
                    tag = TagManagement.objects.get(id=tag_id)
                    # 检查是否是屏体构造的子标签
                    if tag.parent_id == screen_parent.id:
                        screen_tags.append(tag)
                except TagManagement.DoesNotExist:
                    continue

            return screen_tags
        except Exception as e:
            print(f"获取屏体构造标签时出错: {e}")
            return []

    def generate_case_code(self):
        """生成案例编号：业务板块拼音首字母_项目编号_案例名称_创建日期_序号"""
        parts = []

        # 1. 业务板块拼音首字母（如果有多个业务板块，则多个之间以_拼接）
        plate_initials = self.get_plate_initials()
        if plate_initials:
            parts.append(plate_initials)

        # 2. 项目编号
        project_number = ''
        if self.related_project and self.related_project.project_number:
            project_number = self.related_project.project_number.strip()
        elif self.project_number:
            project_number = self.project_number.strip()

        if project_number:
            parts.append(project_number)

        # 3. 案例名称（去掉特殊字符，保留字母数字和下划线）
        case_name = self.name or self.generate_case_name()
        import re
        # 替换空格和特殊字符为下划线，只保留中文、字母、数字和下划线
        safe_case_name = re.sub(r'[^\w\u4e00-\u9fa5]', '_', case_name)
        parts.append(safe_case_name)

        # 4. 创建时间（精确到日）
        if self.create_time:
            try:
                create_time_str = self.create_time.strip()
                if ' ' in create_time_str:
                    create_date = create_time_str.split(' ')[0]
                else:
                    create_date = create_time_str

                from datetime import datetime
                dt = datetime.strptime(create_date, '%Y-%m-%d')
                parts.append(dt.strftime('%Y%m%d'))
            except:
                from datetime import datetime
                parts.append(datetime.now().strftime('%Y%m%d'))
        else:
            from datetime import datetime
            parts.append(datetime.now().strftime('%Y%m%d'))

        # 构建基础前缀
        base_prefix = '_'.join(parts)
        
        # 5. 计算序号
        # 查找数据库中所有以该前缀开头的案例编号
        query = CaseManagement.objects.filter(case_code__startswith=base_prefix)
        if self.pk:
            query = query.exclude(pk=self.pk)
            
        existing_codes = query.values_list('case_code', flat=True)
        
        max_seq = 0
        has_base = False # 是否存在不带序号的基础编号（理论上按照新规则应该都有序号）
        
        for code in existing_codes:
            if not code:
                continue
            
            if code == base_prefix:
                has_base = True
            elif code.startswith(base_prefix + '_'):
                suffix = code[len(base_prefix) + 1:]
                if suffix.isdigit():
                    seq = int(suffix)
                    if seq > max_seq:
                        max_seq = seq
        
        # 生成最终编号：前缀_序号
        # 即使是第一个，也加上_1，保持格式统一
        return f"{base_prefix}_{max_seq + 1}"

    def get_specific_tags(self):
        """获取特定标签信息：文旅项目类别、屏体构造和屏体面积范围"""
        result = {
            'cultural_tourism_category': None,  # 文旅项目类别
            'screen_structure': None,  # 屏体构造
            'screen_area_range': None  # 屏体面积范围
        }
        
        if not self.tag_name:
            return result
        
        try:
            # 解析标签，可能使用特定分隔符（如|||）
            tags = [tag.strip() for tag in self.tag_name.split('|||') if tag.strip()]
            
            # 获取所有一级标签
            level1_tags = TagManagement.objects.filter(
                models.Q(parent_id='0') | models.Q(parent_id='') | models.Q(parent_id__isnull=True)
            )
            
            # 查找文旅项目类别和屏体构造的顶级标签
            cultural_tourism_parent = level1_tags.filter(tag_name="文旅项目类别").first()
            screen_structure_parent = level1_tags.filter(tag_name="屏体构造").first()
            
            # 提取文旅项目类别
            if cultural_tourism_parent:
                # 获取当前案例选择的文旅项目类别ID列表
                cultural_tag_ids = []
                if self.tag_ids:
                    cultural_tag_ids = [tid.strip() for tid in self.tag_ids.split(',') if tid.strip()]
                
                # 查找匹配的文旅项目类别标签
                cultural_tags = TagManagement.objects.filter(parent_id=cultural_tourism_parent.id)
                for tag in cultural_tags:
                    if tag.id in cultural_tag_ids:
                        result['cultural_tourism_category'] = tag.tag_name
                        break
                
                # 如果没有找到匹配但有选择标签，可能直接存储在tag_name中
                if not result['cultural_tourism_category'] and cultural_tags:
                    # 检查tag_name中是否包含文旅项目类别的标签
                    for tag in cultural_tags:
                        if tag.tag_name in self.tag_name:
                            result['cultural_tourism_category'] = tag.tag_name
                            break
            
            # 提取屏体构造
            if screen_structure_parent:
                # 获取当前案例选择的屏体构造ID列表
                screen_tag_ids = []
                if self.tag_ids:
                    screen_tag_ids = [tid.strip() for tid in self.tag_ids.split(',') if tid.strip()]
                
                # 查找匹配的屏体构造标签
                screen_tags = TagManagement.objects.filter(parent_id=screen_structure_parent.id)
                for tag in screen_tags:
                    if tag.id in screen_tag_ids:
                        result['screen_structure'] = tag.tag_name
                        break
                
                # 如果没有找到匹配但有选择标签，可能直接存储在tag_name中
                if not result['screen_structure'] and screen_tags:
                    # 检查tag_name中是否包含屏体构造的标签
                    for tag in screen_tags:
                        if tag.tag_name in self.tag_name:
                            result['screen_structure'] = tag.tag_name
                            break
            
            # 查找屏体面积范围的顶级标签
            screen_area_parent = level1_tags.filter(tag_name="屏体面积范围").first()
            
            # 提取屏体面积范围
            if screen_area_parent:
                # 获取当前案例选择的屏体面积范围ID列表
                screen_area_tag_ids = []
                if self.tag_ids:
                    screen_area_tag_ids = [tid.strip() for tid in self.tag_ids.split(',') if tid.strip()]
                
                # 查找匹配的屏体面积范围标签
                screen_area_tags = TagManagement.objects.filter(parent_id=screen_area_parent.id)
                for tag in screen_area_tags:
                    if tag.id in screen_area_tag_ids:
                        result['screen_area_range'] = tag.tag_name
                        break
                
                # 如果没有找到匹配但有选择标签，可能直接存储在tag_name中
                if not result['screen_area_range'] and screen_area_tags:
                    # 检查tag_name中是否包含屏体面积范围的标签
                    for tag in screen_area_tags:
                        if tag.tag_name in self.tag_name:
                            result['screen_area_range'] = tag.tag_name
                            break
            
        except Exception as e:
            print(f"获取特定标签信息时出错: {e}")
            
        return result

    def generate_case_name(self):
        """生成案例名称：项目名称 + 文旅项目类别(三级标签) + 屏体构造"""
        name_parts = []
        
        # 1. 项目名称
        if self.related_project and self.related_project.project_name:
            name_parts.append(self.related_project.project_name)
        elif self.project_name:
            name_parts.append(self.project_name)
        
        # 2. 获取文旅项目类别的三级标签
        cultural_tourism_category_level3 = self.get_cultural_tourism_category_level3()
        if cultural_tourism_category_level3:
            name_parts.append(f"_{cultural_tourism_category_level3}")
        
        # 3. 获取屏体构造
        screen_structure = self.get_screen_structure()
        if screen_structure:
            name_parts.append(f"_{screen_structure}")
        
        # 4. 如果没有项目名称和标签信息，使用默认值
        if not name_parts:
            return "未命名案例"
        
        return '_'.join(name_parts)
    
    def generated_case_name(self):
        """在管理界面中显示生成的案例名称"""
        return self.generate_case_name()
    
    def get_cultural_tourism_category_level3(self):
        """获取文旅项目类别的三级标签"""
        if not self.tag_ids and not self.tag_name:
            return None
        
        try:
            # 获取文旅项目类别的一级标签
            level1_tag = TagManagement.objects.filter(
                models.Q(parent_id='0') | models.Q(parent_id='') | models.Q(parent_id__isnull=True),
                tag_name="文旅项目类别"
            ).first()
            
            if not level1_tag:
                return None
            
            # 获取当前案例选择的标签ID列表
            tag_id_list = []
            if self.tag_ids:
                tag_id_list = [tid.strip() for tid in self.tag_ids.split(',') if tid.strip()]
            
            # 获取文旅项目类别的二级标签
            level2_tags = TagManagement.objects.filter(parent_id=level1_tag.id)
            
            # 如果有二级标签，查找三级标签
            for level2_tag in level2_tags:
                level3_tags = TagManagement.objects.filter(parent_id=level2_tag.id)
                
                # 检查三级标签是否被选中
                for level3_tag in level3_tags:
                    # 方法1：通过ID匹配
                    level3_tag_id_str = str(level3_tag.id)
                    if level3_tag_id_str in tag_id_list:
                        return level3_tag.tag_name
                
                # 方法2：通过tag_name匹配
                if self.tag_name and level3_tags:
                    for level3_tag in level3_tags:
                        if level3_tag.tag_name in self.tag_name:
                            return level3_tag.tag_name
            
            # 如果没有找到三级标签，回退到二级标签
            for level2_tag in level2_tags:
                # 方法1：通过ID匹配
                level2_tag_id_str = str(level2_tag.id)
                if level2_tag_id_str in tag_id_list:
                    return level2_tag.tag_name
                
                # 方法2：通过tag_name匹配
                if self.tag_name and level2_tag.tag_name in self.tag_name:
                    return level2_tag.tag_name
            
            # 方法3：从tag_name中直接提取文旅项目类别
            if self.tag_name:
                import re
                # 匹配格式：文旅项目类别：xxx 或 文旅项目类别(xxx)
                patterns = [
                    r'文旅项目类别[：:]\s*([^，,|、;；\n\r]*)',
                    r'文旅项目类别\(([^)]*)\)'
                ]
                
                for pattern in patterns:
                    match = re.search(pattern, self.tag_name)
                    if match:
                        return match.group(1).strip()
            
        except Exception as e:
            print(f"获取文旅项目类别三级标签时出错: {e}")
        
        return None
    
    def get_screen_structure(self):
        """获取屏体构造标签"""
        if not self.tag_ids and not self.tag_name:
            return None
        
        try:
            # 获取屏体构造的一级标签
            level1_tag = TagManagement.objects.filter(
                models.Q(parent_id='0') | models.Q(parent_id='') | models.Q(parent_id__isnull=True),
                tag_name="屏体构造"
            ).first()
            
            if not level1_tag:
                return None
            
            # 获取当前案例选择的标签ID列表
            tag_id_list = []
            if self.tag_ids:
                tag_id_list = [tid.strip() for tid in self.tag_ids.split(',') if tid.strip()]
            
            # 获取屏体构造的二级标签
            level2_tags = TagManagement.objects.filter(parent_id=level1_tag.id)
            
            # 查找匹配的屏体构造标签
            for level2_tag in level2_tags:
                # 方法1：通过ID匹配
                level2_tag_id_str = str(level2_tag.id)
                if level2_tag_id_str in tag_id_list:
                    return level2_tag.tag_name
                
                # 方法2：通过tag_name匹配
                if self.tag_name and level2_tag.tag_name in self.tag_name:
                    return level2_tag.tag_name
            
            # 方法3：从tag_name中直接提取屏体构造
            if self.tag_name:
                import re
                # 匹配格式：屏体构造：xxx 或 屏体构造(xxx)
                patterns = [
                    r'屏体构造[：:]\s*([^，,|、;；\n\r]*)',
                    r'屏体构造\(([^)]*)\)'
                ]
                
                for pattern in patterns:
                    match = re.search(pattern, self.tag_name)
                    if match:
                        return match.group(1).strip()
            
        except Exception as e:
            print(f"获取屏体构造标签时出错: {e}")
        
        return None

    def get_plate_initials(self):
        """获取业务板块名称的前两个汉字的拼音首字母大写"""
        if not self.plate:
            return ''

        # 分割多个板块
        plates = [p.strip() for p in self.plate.split('|||') if p.strip()]
        if not plates:
            return ''
        
        initials_list = []
        
        for plate in plates:
            # 取前两个汉字
            if len(plate) >= 2:
                chinese_chars = plate[:2]
            else:
                chinese_chars = plate
            
            try:
                # 获取拼音首字母
                pinyin_list = lazy_pinyin(chinese_chars, style=0)  # 默认风格，返回拼音
                plate_initials = ''.join([p[0].upper() for p in pinyin_list if p])
                initials_list.append(plate_initials)
            except:
                # 如果转拼音失败，返回原始字符的大写
                initials_list.append(chinese_chars.upper())
                
        # 多个板块之间以_拼接
        return '_'.join(initials_list)

    def get_image_extension(self):
        """从文件URL中获取图片扩展名对应的类型"""
        if not self.files_url:
            return '其他'
        
        image_url = self.files_url.url
        
        # 获取文件扩展名
        file_ext = os.path.splitext(image_url)[1].lower()
        
        # 图片类型映射
        type_mapping = {
            '.jpg': 'JPG图片',
            '.jpeg': 'JPEG图片', 
            '.png': 'PNG图片',
            '.gif': 'GIF图片',
            '.webp': 'WebP图片',
            '.bmp': 'BMP图片',
            '.svg': 'SVG图片',
            '.tiff': 'TIFF图片',
            '.ico': 'ICO图标'
        }
        
        return type_mapping.get(file_ext, '其他文件')

    @property
    def watermarked_url(self):
        """获取水印图片的URL - 优先检查 _watermark，其次检查 print 结尾"""
        try:
            # 获取原始URL
            original_url = None
            if self.files_url:
                try:
                    original_url = self.files_url.url
                except Exception:
                    # 如果files_url只是一个字符串而不是FieldFile对象
                    original_url = str(self.files_url)
            elif self.cover_file:
                path = self.cover_file
                if path:
                    if path.startswith('/Upload/'):
                        original_url = path
                    else:
                        name, ext = os.path.splitext(path)
                        original_url = f"/Upload/{name}{ext}"
            
            if not original_url:
                return None

            # 构造基础路径
            # 假设 MEDIA_URL 是 /Upload/
            media_url = getattr(settings, 'MEDIA_URL', '/Upload/')
            
            relative_path = None
            if original_url.startswith(media_url):
                relative_path = original_url[len(media_url):]
            elif original_url.startswith('/'):
                 # 处理其他可能的绝对路径情况，或者直接视为相对路径
                 relative_path = original_url.lstrip('/')
            else:
                relative_path = original_url
            
            # 修复可能出现的重复 Upload 路径问题
            # 如果数据库中存储的路径已经包含 Upload/，结合 MEDIA_URL 可能导致双重 Upload
            if relative_path.startswith('Upload/') or relative_path.startswith('Upload\\'):
                relative_path = relative_path[7:]
            
            # 获取物理路径
            base_path = os.path.join(settings.MEDIA_ROOT, relative_path)
            
            base_dir = os.path.dirname(base_path)
            filename = os.path.basename(base_path)
            name, ext = os.path.splitext(filename)

            # 构造正确的返回 URL 基础
            # 使用 relative_path (已经去除了重复的 Upload/) 并加上 MEDIA_URL
            # 注意：MEDIA_URL 通常以 / 结尾，relative_path 不以 / 开头
            if media_url.endswith('/'):
                correct_base_url = f"{media_url}{relative_path}"
            else:
                correct_base_url = f"{media_url}/{relative_path}"
            
            # 去掉扩展名，以便后面拼接
            correct_base_url_no_ext, _ = os.path.splitext(correct_base_url)

            # Debug logging
            # with open(r'C:\Users\Administrator\Desktop\demo\bakerydemo\debug_log.txt', 'a') as f:
            #     f.write(f"Checking: {original_url}\n")
            #     f.write(f"Base Path: {base_path}\n")

            # 1. 检查 _watermark
            watermark_name = f"{name}_watermark{ext}"
            watermark_path = os.path.join(base_dir, watermark_name)
            if os.path.exists(watermark_path):
                 return f"{correct_base_url_no_ext}_watermark{ext}"

            # 2. 检查 print (旧版水印)
            # 2.1 检查 _print (带下划线)
            print_underscore_name = f"{name}_print{ext}"
            print_underscore_path = os.path.join(base_dir, print_underscore_name)
            if os.path.exists(print_underscore_path):
                 return f"{correct_base_url_no_ext}_print{ext}"

            # 2.2 检查 print (无下划线)
            print_name = f"{name}print{ext}"
            print_path = os.path.join(base_dir, print_name)
            
            # with open(r'C:\Users\Administrator\Desktop\demo\bakerydemo\debug_log.txt', 'a') as f:
            #     f.write(f"Checking print: {print_path}\n")
            #     f.write(f"Exists: {os.path.exists(print_path)}\n")

            if os.path.exists(print_path):
                 return f"{correct_base_url_no_ext}print{ext}"
                
        except Exception as e:
            print(f"获取水印URL出错: {e}")
            pass
            
        return None

    def save(self, *args, **kwargs):

        # 同步项目信息
        if self.related_project:
            self.project_name = self.related_project.project_name
            self.project_number = self.related_project.project_number
        
        # 同步业务板块信息
        if self.related_plate:
            self.plate = self.related_plate.business_name
            
        # 生成创建时间（如果为空）
        if not self.create_time:
            self.create_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # 更新时间
        self.update_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # 如果 original_id 为空，生成一个唯一的 ID
        if not self.original_id:
            self.original_id = str(uuid.uuid4())[:50]

        # 生成案例类型（从图片后缀获取）
        self.case_type = self.get_image_extension()
        # 生成案例名称（项目名称 + 屏体构造标签）
        self.name = self.generate_case_name()
        # 生成案例编号
        self.case_code = self.generate_case_code()

        # 处理文件上传（如果有临时文件）
        self._handle_uploaded_file()
        
        # 正常保存逻辑
        super().save(*args, **kwargs)
        
        # 保存后处理图片水印
        try:
            if hasattr(self, 'files_url') and self.files_url:
                # 处理self.files_url可能是字符串或FileField对象的情况
                if hasattr(self.files_url, 'url'):
                    image_url = self.files_url.url
                else:
                    image_url = self.files_url
                
                file_ext = os.path.splitext(image_url)[1].lower()
                img_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp']
                if file_ext in img_extensions:
                    if image_url.startswith('/Upload/File/'):
                        filename = image_url.replace('/Upload/File/', '')
                        file_path = os.path.join(settings.MEDIA_ROOT, 'File', filename)
                    else:
                        file_path = os.path.join(settings.MEDIA_ROOT, 'File', os.path.basename(image_url))
                    
                    if not os.path.exists(file_path):
                        print(f"文件尚未保存，跳过水印处理: {file_path}")
                        return
                    
                    print(f"文件已存在，开始水印处理: {file_path}")
                    import threading
                    thread = threading.Thread(
                        target=self.process_image_with_watermark,
                        args=(image_url,)
                    )
                    thread.daemon = True
                    thread.start()
        except Exception as e:
            print(f"处理水印时出错: {e}")

    def _handle_uploaded_file(self):
        """处理上传的文件，如果有临时文件则保存到指定目录"""
        try:
            
            if hasattr(self, 'files_url'):
                file_data = self.files_url
                
                # 处理Django FileField上传的UploadedFile对象
                if hasattr(file_data, 'file') and hasattr(file_data, 'name'):
                    
                    # 读取文件内容
                    file_data.file.seek(0)  # 确保文件指针在开头
                    file_content = file_data.file.read()
                    
                    # 构建file_data字典，符合save_uploaded_file方法的预期格式
                    uploaded_file_dict = {
                        'name': file_data.name,
                        'content': file_content
                    }
                    
                    # 保存文件数据到实例变量，供后续处理使用
                    self._uploaded_file_data = uploaded_file_dict
                    
                    # 调用save_uploaded_file保存文件
                    file_url = self.save_uploaded_file(uploaded_file_dict)
                    if file_url:
                        self.files_url = file_url
                        self.cover_file = file_url
                        # 保存完成后清除数据
                        self._uploaded_file_data = None
                elif isinstance(file_data, dict):
                    # 保存文件数据到实例变量，供后续处理使用
                    self._uploaded_file_data = file_data
                    
                    # 调用save_uploaded_file保存文件
                    file_url = self.save_uploaded_file(file_data)
                    if file_url:
                        self.files_url = file_url
                        self.cover_file = file_url
                        # 保存完成后清除数据
                        self._uploaded_file_data = None
                elif isinstance(file_data, str):
                    if file_data.startswith('/Upload/File/') or file_data.startswith('http'):
                        return
                    else:
                        # 检查是否有上传的文件数据
                        file_content = None
                        if hasattr(self, '_uploaded_file_data') and self._uploaded_file_data:
                            file_content = self._uploaded_file_data
                        else:
                            return
                        # 传递文件内容给_process_filename_url方法
                        processed_url = self._process_filename_url(file_data, file_content)
                        self.files_url = processed_url
                        return
        except Exception as e:
            print(f"处理上传文件时出错: {e}")
            import traceback
            traceback.print_exc()
    
    def _process_filename_url(self, filename, file_content=None):
        """处理只包含文件名的URL，直接创建文件到固定目录"""
        import uuid
        from datetime import datetime
        import base64
        
        # 生成新的UUID作为时间戳文件夹
        timestamp_uuid = str(uuid.uuid4())
        
        file_ext = os.path.splitext(filename)[1].lower()
        
        # 生成文件UUID作为文件名
        file_uuid = str(uuid.uuid4())
        if file_ext:
            unique_filename = f"{file_uuid}{file_ext}"
        else:
            unique_filename = f"{file_uuid}.png"
            file_ext = '.png'
        
        # 确保使用绝对路径
        media_root_abs = os.path.abspath(settings.MEDIA_ROOT)
        target_folder_dir = os.path.join(media_root_abs, 'File', timestamp_uuid)
        
        # 直接创建目录，不检查是否存在
        os.makedirs(target_folder_dir, exist_ok=True)
        
        target_file_path = os.path.join(target_folder_dir, unique_filename)
        
        # 如果files_url已经是完整的URL格式，直接返回
        if filename.startswith('/Upload/File/'):
            self.cover_file = filename
            return filename
        
        # 如果filename是http开头的URL，直接返回
        if filename.startswith('http://') or filename.startswith('https://'):
            self.cover_file = filename
            return filename
        
        # 如果有文件内容，保存文件
        if file_content:
            try:
                # 解码文件内容
                file_binary = None
                if isinstance(file_content, dict):
                    # 如果是字典类型，按照save_uploaded_file的方式处理
                    if isinstance(file_content['content'], bytes):
                        file_binary = file_content['content']
                    else:
                        if file_content['content'].startswith('data:'):
                            base64_content = file_content['content'].split(',')[1]
                            file_binary = base64.b64decode(base64_content)
                        else:
                            file_binary = None
                
                if file_binary:
                    # 保存文件内容
                    with open(target_file_path, 'wb') as f:
                        f.write(file_binary)
                    # 保存后清除数据
                    if hasattr(self, '_uploaded_file_data'):
                        self._uploaded_file_data = None
            except Exception as e:
                import traceback
                traceback.print_exc()
        
        # 构建完整的文件URL并返回
        file_url = f"File/{timestamp_uuid}/{unique_filename}"
        self.cover_file = file_url
        return file_url

    def save_uploaded_file(self, file_data):
        """保存上传的文件到指定目录"""
        try:
            
            # 解码Base64内容
            file_binary = None
            
            # 先检查内容类型
            if isinstance(file_data['content'], bytes):
                # 如果是字节类型，直接使用
                file_binary = file_data['content']
            else:
                # 如果是字符串类型，检查是否为Base64格式
                if file_data['content'].startswith('data:'):
                    file_content = file_data['content'].split(',')[1]
                    file_binary = base64.b64decode(file_content)
                else:
                    return None
            
            # 检查文件内容是否为空
            if not file_binary:
                return None
            
            # 生成动态UUID作为时间戳文件夹
            timestamp_uuid = str(uuid.uuid4())
            
            # 生成文件名（保持原始扩展名）
            filename = get_valid_filename(file_data['name'])
            file_ext = os.path.splitext(filename)[1].lower()
            
            # 使用UUID生成唯一文件名
            file_uuid = str(uuid.uuid4())
            unique_filename = f"{file_uuid}{file_ext}"
            
            # 构建目录路径：settings.MEDIA_ROOT/File/timestamp_uuid/
            # 确保使用绝对路径
            media_root_abs = os.path.abspath(settings.MEDIA_ROOT)
            
            base_upload_dir = os.path.join(media_root_abs, 'File')
            folder_dir = os.path.join(base_upload_dir, timestamp_uuid)
            #  folder_dir = “/Upload/File” 
            
            # 确保目录存在 - os.makedirs的exist_ok=True参数会自动创建不存在的目录
            try:
                os.makedirs(folder_dir, exist_ok=True)
            except Exception as e:
                import traceback
                traceback.print_exc()
                return None
            
            # 保存文件到子目录
            file_path = os.path.join(folder_dir, unique_filename)
            
            with open(file_path, 'wb') as f:
                f.write(file_binary)
            
            
            # 构建URL格式：File/timestamp_uuid/unique_filename
            file_url = f"File/{timestamp_uuid}/{unique_filename}"
            
            return file_url
            
        except Exception as e:
            print(f"保存文件时出错: {e}")
            import traceback
            traceback.print_exc()
            return None

    def is_image_file(self, filename):
        """检查文件是否为图片"""
        image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.svg']
        ext = os.path.splitext(filename)[1].lower()
        return ext in image_extensions

    def process_image_with_watermark(self, image_url):
      """为图片添加水印并生成压缩版本 - 支持生成两种格式（print后缀和_watermark后缀）"""
      try:


          # 获取物理路径
          if image_url.startswith('/Upload/File/'):
              filename = image_url.replace('/Upload/File/', '')
              original_path = os.path.join(settings.MEDIA_ROOT, 'File', filename)
          elif image_url.startswith('/Upload/Upload/File/'):
              filename = image_url.replace('/Upload/Upload/File/', '')
              original_path = os.path.join(settings.MEDIA_ROOT, 'File', filename)
          elif image_url.startswith('File/'):
              filename = image_url.replace('File/', '')
              original_path = os.path.join(settings.MEDIA_ROOT, 'File', filename)
          else:
              # 尝试从完整URL提取文件名
              filename = os.path.basename(image_url)
              original_path = os.path.join(settings.MEDIA_ROOT, 'File', filename)

          if not os.path.exists(original_path):
              print(f"原始图片不存在: {original_path}")
              return

          # 打开原始图片
          original_image = Image.open(original_path)

          # 1. 保存原图（确保格式正确）
          base_name, ext = os.path.splitext(original_path)

          # 2. 创建带水印的图片 - 支持两种格式
          # 原有格式：print后缀（兼容旧格式）
          print_path = f"{base_name}print{ext}"
          self.add_watermark_to_image(original_image.copy(), print_path)
          
          # 改进的原有格式：_print后缀（带下划线，保持命名一致性）
          print_underscore_path = f"{base_name}_print{ext}"
          self.add_watermark_to_image(original_image.copy(), print_underscore_path)
          
          # 新格式：_watermark后缀
          watermarked_path = f"{base_name}_watermark{ext}"
          self.add_watermark_to_image(original_image.copy(), watermarked_path)

          # 3. 创建压缩图片
          compressed_path = f"{base_name}_compressed{ext}"
          self.create_compressed_image(original_image.copy(), compressed_path)

          print(f"图片处理完成:")
          print(f"原图: {original_path}")
          print(f"原有格式水印图: {print_path}")
          print(f"新格式水印图: {watermarked_path}")
          print(f"压缩图: {compressed_path}")

      except Exception as e:
          print(f"处理图片水印和压缩时出错: {e}")
          import traceback
          traceback.print_exc()

    def add_watermark_to_image(self, image, output_path, center_position=True, extra_text=None):
        try:
            base = image.convert('RGBA')
            overlay = Image.new('RGBA', base.size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)

            font_size = max(16, min(image.size) // 14)
            try:
                font_paths = [
                    # Linux fonts
                    '/usr/share/fonts/wqy-microhei/wqy-microhei.ttc', # CentOS/RHEL default path
                    '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc', # Ubuntu/Debian default path
                    '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
                    '/usr/share/fonts/wqy-zenhei/wqy-zenhei.ttc',
                    '/usr/share/fonts/truetype/arphic/uming.ttc',
                    '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
                    '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                    '/usr/share/fonts/dejavu/DejaVuSans.ttf',
                    # Windows fonts
                    'C:/Windows/Fonts/simhei.ttf',
                    'C:/Windows/Fonts/simsun.ttc',
                    'C:/Windows/Fonts/arial.ttf',
                ]

                font = None
                for font_path in font_paths:
                    if os.path.exists(font_path):
                        try:
                            font = ImageFont.truetype(font_path, font_size)
                            break
                        except:
                            continue

                if font is None:
                    font = ImageFont.load_default()
            except:
                font = ImageFont.load_default()

            main_watermark = "利亚德集团"

            try:
                if hasattr(font, 'getsize'):
                    text_width, text_height = font.getsize(main_watermark)
                else:
                    left, top, right, bottom = font.getbbox(main_watermark)
                    text_width = right - left
                    text_height = bottom - top
            except:
                text_width, text_height = 100, 20

            if center_position:
                position = ((image.width - text_width) // 2, (image.height - text_height) // 2)
            else:
                margin = 20
                position = (image.width - text_width - margin, image.height - text_height - margin)

            draw.text(position, main_watermark, font=font, fill=(160, 160, 160, 96))

            if extra_text:
                extra_font_size = max(12, min(image.size) // 32)
                extra_font = None
                try:
                    for font_path in font_paths:
                        if os.path.exists(font_path):
                            try:
                                extra_font = ImageFont.truetype(font_path, extra_font_size)
                                break
                            except:
                                continue
                    if extra_font is None:
                        extra_font = ImageFont.load_default()
                except:
                    extra_font = ImageFont.load_default()

                try:
                    if hasattr(extra_font, 'getsize'):
                        extra_width, extra_height = extra_font.getsize(extra_text)
                    else:
                        left, top, right, bottom = extra_font.getbbox(extra_text)
                        extra_width = right - left
                        extra_height = bottom - top
                except:
                    extra_width, extra_height = 100, 15

                extra_margin = 10
                extra_position = (extra_margin, image.height - extra_height - extra_margin)

                draw.text(extra_position, extra_text, font=extra_font, fill=(150, 150, 150, 160))

            composed = Image.alpha_composite(base, overlay).convert('RGB')

            if output_path.lower().endswith('.png'):
                composed.save(output_path, 'PNG', quality=95)
            elif output_path.lower().endswith('.webp'):
                composed.save(output_path, 'WEBP', quality=90)
            else:
                composed.save(output_path, 'JPEG', quality=90, optimize=True)

            print(f"水印图片已保存: {output_path}")

        except Exception as e:
            print(f"添加水印时出错: {e}")
            image.save(output_path, 'JPEG', quality=90)

    def create_compressed_image(self, image, output_path, max_size=(1200, 1200), quality=60):
        """创建压缩版本的图片"""
        try:
            # 计算缩放比例
            width, height = image.size
            if width > max_size[0] or height > max_size[1]:
                ratio = min(max_size[0] / width, max_size[1] / height)
                new_size = (int(width * ratio), int(height * ratio))
                image = image.resize(new_size, Image.Resampling.LANCZOS)

            # 确保是RGB模式
            if image.mode != 'RGB':
                image = image.convert('RGB')

            # 根据格式保存
            if output_path.lower().endswith('.png'):
                image.save(output_path, 'PNG', optimize=True)
            elif output_path.lower().endswith('.webp'):
                image.save(output_path, 'WEBP', quality=quality)
            else:
                image.save(output_path, 'JPEG', quality=quality, optimize=True)

            print(f"压缩图片已保存: {output_path}")

        except Exception as e:
            print(f"创建压缩图片时出错: {e}")
            # 如果压缩失败，至少保存原始图片
            image.save(output_path, 'JPEG', quality=quality)

    def get_compressed_path(self, original_path):
        """获取压缩图片路径"""
        if original_path.startswith('/Upload/File/'):
            filename = original_path.replace('/Upload/File/', '')
            base_name, ext = os.path.splitext(filename)
            return f"File/{base_name}_compressed{ext}"
        elif original_path.startswith('File/'):
            filename = original_path.replace('File/', '')
            base_name, ext = os.path.splitext(filename)
            return f"File/{base_name}_compressed{ext}"
        return None



    def get_plates_list(self):
        """从plate字段解析出业务板块列表"""
        if not self.plate:
            return []

        # 使用特殊分隔符解析
        return [p.strip() for p in self.plate.split('|||') if p.strip()]

    def plates_preview(self):
        """在管理界面预览业务板块"""
        plates = self.get_plates_list()
        if not plates:
            return "未选择业务板块"

        html = '<div style="display: flex; flex-wrap: wrap; gap: 5px; max-width: 300px;">'
        for plate in plates[:5]:  # 只显示前5个
            html += f'<span style="background: #007d7e; color: white; padding: 3px 8px; border-radius: 12px; font-size: 12px;">{plate}</span>'

        if len(plates) > 5:
            html += f'<span style="background: #666; color: white; padding: 3px 8px; border-radius: 12px; font-size: 12px;">+{len(plates) - 5}</span>'

        html += '</div>'

        # 标记为安全HTML
        from django.utils.html import format_html
        return format_html(html)

    plates_preview.short_description = "业务板块"
    plates_preview.allow_tags = True


    base_form = None
    # 修改基础信息标签页
    base_panels = [
        FieldPanel('related_project',widget=forms.Select),
        FieldPanel('project_number'),
        FieldPanel('detail'),
        FieldPanel('plate'),
    ]

    # 修改标签信息标签页
    # 标签信息标签页 - 确保每个字段单独一行
    tag_panels = [
        HelpPanel(
            content='点击下方的标签即可选中/取消选中，选中的标签将自动填充到"标签ID"和"标签名称"字段。',
            heading='标签选择说明'
        ),
        FieldPanel('tag_ids'),
        FieldPanel('tag_name'),
        FieldPanel('display_tag'),
    ]

    # 文件信息标签页

    file_panels = [
        FieldPanel('files_url', widget=forms.ClearableFileInput)
    ]
     




    class Meta:
        db_table = 'dev_case'
        verbose_name = "案例管理"
        verbose_name_plural = "案例管理"

    def __str__(self):
        return self.name or "未命名案例"

    def get_watermarked_image_url(self):
        """获取水印图片的URL - 支持两层目录结构，同时检查print和_watermark后缀"""
        if not self.files_url:
            return None
        
        # 处理self.files_url可能是字符串或FileField对象的情况
        if hasattr(self.files_url, 'url'):
            image_url = self.files_url.url
        else:
            image_url = self.files_url

        normalized_url = self.get_full_url(image_url)
        
        try:
            # 从URL中提取文件名
            if normalized_url.startswith('/Upload/File/'):
                # 提取完整路径（包括子目录）
                relative_path = normalized_url.replace('/Upload/File/', '')
                # 获取文件名部分
                filename = os.path.basename(relative_path)
                # 获取目录部分
                dir_path = os.path.dirname(relative_path)
            elif normalized_url.startswith('File/'):
                # 提取完整路径（包括子目录）
                relative_path = normalized_url.replace('File/', '')
                # 获取文件名部分
                filename = os.path.basename(relative_path)
                # 获取目录部分
                dir_path = os.path.dirname(relative_path)
            else:
                # 尝试从完整URL提取文件名
                filename = os.path.basename(normalized_url)
                if not filename:
                    return None
                # 默认目录为空
                dir_path = ''
            
            file_base, ext = os.path.splitext(filename)
            ext_lower = ext.lower()
            if ext_lower not in ['.jpg', '.jpeg', '.png', '.webp', '.bmp', '.gif']:
                return None

            original_base = file_base
            for suffix in ['_watermark_v2', '_watermark', '_print', 'print']:
                if original_base.endswith(suffix):
                    original_base = original_base[: -len(suffix)]
                    break

            original_filename = f"{original_base}{ext}"
            display_v2_filename = f"{original_base}_watermark_v2{ext}"
            if dir_path:
                original_path = os.path.join(settings.MEDIA_ROOT, 'File', dir_path, original_filename)
                display_v2_path = os.path.join(settings.MEDIA_ROOT, 'File', dir_path, display_v2_filename)
                display_v2_url = f"/Upload/File/{dir_path}/{display_v2_filename}"
            else:
                original_path = os.path.join(settings.MEDIA_ROOT, 'File', original_filename)
                display_v2_path = os.path.join(settings.MEDIA_ROOT, 'File', display_v2_filename)
                display_v2_url = f"/Upload/File/{display_v2_filename}"

            if os.path.exists(display_v2_path):
                return display_v2_url
            if os.path.exists(original_path):
                try:
                    os.makedirs(os.path.dirname(display_v2_path), exist_ok=True)
                    with Image.open(original_path) as original_image:
                        self.add_watermark_to_image(original_image.copy(), display_v2_path)
                    if os.path.exists(display_v2_path):
                        return display_v2_url
                except Exception:
                    pass

            # 如果当前文件名本身已经是 print / _print 结尾的水印图，直接返回它
            if file_base.endswith('_print') or file_base.endswith('print'):
                if dir_path:
                    watermark_path = os.path.join(settings.MEDIA_ROOT, 'File', dir_path, filename)
                    watermark_url = f"/Upload/File/{dir_path}/{filename}"
                else:
                    watermark_path = os.path.join(settings.MEDIA_ROOT, 'File', filename)
                    watermark_url = f"/Upload/File/{filename}"

                if os.path.exists(watermark_path):
                    return watermark_url
            
            # 检查多种格式的水印图文件名
            watermark_filenames = [
                f"{file_base}_print{ext}",  # 原有格式 - 添加下划线以保持一致
                f"{file_base}print{ext}",    # 兼容旧的无下划线格式
                f"{file_base}_watermark{ext}"  # 新格式
            ]
            
            for watermark_filename in watermark_filenames:
                # 根据目录部分构建完整路径
                if dir_path:
                    watermark_path = os.path.join(settings.MEDIA_ROOT, 'File', dir_path, watermark_filename)
                    watermark_url = f"/Upload/File/{dir_path}/{watermark_filename}"
                else:
                    watermark_path = os.path.join(settings.MEDIA_ROOT, 'File', watermark_filename)
                    watermark_url = f"/Upload/File/{watermark_filename}"
                
                # 检查水印文件是否存在
                if os.path.exists(watermark_path):
                    return watermark_url
            
            # 如果两种格式的水印文件都不存在，尝试生成
            # 注意：在 Linux 环境下，可能因为权限或路径问题导致生成失败
            # 这里强制同步执行一次水印生成（非线程方式），以确保首次请求能返回图片
            try:
                self.process_image_with_watermark(image_url)
            except Exception as e:
                print(f"同步生成水印图片失败: {e}")

            # 再次检查三种格式的水印文件
            for watermark_filename in watermark_filenames:
                if dir_path:
                    watermark_path = os.path.join(settings.MEDIA_ROOT, 'File', dir_path, watermark_filename)
                    watermark_url = f"/Upload/File/{dir_path}/{watermark_filename}"
                else:
                    watermark_path = os.path.join(settings.MEDIA_ROOT, 'File', watermark_filename)
                    watermark_url = f"/Upload/File/{watermark_filename}"
                
                if os.path.exists(watermark_path):
                    return watermark_url
        except Exception as e:
            print(f"获取水印图片URL时出错: {e}")
            import traceback
            traceback.print_exc()
            
        return None

    def get_download_watermarked_image_url(self, username):
        """获取包含用户名和时间的下载水印图片URL"""
        if not self.files_url:
            return None
        
        # 处理self.files_url可能是字符串或FileField对象的情况
        if hasattr(self.files_url, 'url'):
            image_url = self.files_url.url
        else:
            image_url = self.files_url

        normalized_url = self.get_full_url(image_url)
        
        try:
            # 从URL中提取文件名
            if normalized_url.startswith('/Upload/File/'):
                # 提取完整路径（包括子目录）
                relative_path = normalized_url.replace('/Upload/File/', '')
                # 获取文件名部分
                filename = os.path.basename(relative_path)
                # 获取目录部分
                dir_path = os.path.dirname(relative_path)
            elif normalized_url.startswith('File/'):
                # 提取完整路径（包括子目录）
                relative_path = normalized_url.replace('File/', '')
                # 获取文件名部分
                filename = os.path.basename(relative_path)
                # 获取目录部分
                dir_path = os.path.dirname(relative_path)
            else:
                # 尝试从完整URL提取文件名
                filename = os.path.basename(normalized_url)
                if not filename:
                    return None
                # 默认目录为空
                dir_path = ''
            
            file_base, ext = os.path.splitext(filename)
            
            # 生成带用户信息的水印图文件名
            current_time = datetime.now().strftime('%Y%m%d%H%M%S')
            watermark_filename = f"{file_base}_download_{username}_{current_time}{ext}"
            
            # 根据目录部分构建完整路径
            if dir_path:
                watermark_path = os.path.join(settings.MEDIA_ROOT, 'File', dir_path, watermark_filename)
                watermark_url = f"File/{dir_path}/{watermark_filename}"
            else:
                watermark_path = os.path.join(settings.MEDIA_ROOT, 'File', watermark_filename)
                watermark_url = f"File/{watermark_filename}"
            
            # 检查水印文件是否存在
            if os.path.exists(watermark_path):
                return watermark_url
            else:
                # 如果水印文件不存在，生成包含用户信息的水印图
                # 先获取物理路径
                if normalized_url.startswith('/Upload/File/'):
                    relative_path = normalized_url.replace('/Upload/File/', '')
                    original_path = os.path.join(settings.MEDIA_ROOT, 'File', relative_path)
                elif normalized_url.startswith('File/'):
                    relative_path = normalized_url.replace('File/', '')
                    original_path = os.path.join(settings.MEDIA_ROOT, 'File', relative_path)
                else:
                    # 尝试从完整URL提取文件名
                    filename = os.path.basename(normalized_url)
                    original_path = os.path.join(settings.MEDIA_ROOT, 'File', filename)

                if os.path.exists(original_path):
                    # 打开原始图片
                    original_image = Image.open(original_path)
                    # 生成包含用户信息的水印文本
                    download_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    extra_text = f"用户名: {username} | 下载时间: {download_time}"
                    # 添加水印
                    self.add_watermark_to_image(original_image.copy(), watermark_path, extra_text=extra_text)
                    # 再次检查水印文件是否存在
                    if os.path.exists(watermark_path):
                        return watermark_url
        except Exception as e:
            pass
            
        return None

    def get_compressed_image_url(self):
        """获取压缩图片的URL - 支持两层目录结构"""
        if not self.files_url:
            return None
        
        # 处理self.files_url可能是字符串或FileField对象的情况
        if hasattr(self.files_url, 'url'):
            image_url = self.files_url.url
        else:
            image_url = self.files_url
        
        try:
            # 从URL中提取文件名
            if image_url.startswith('/Upload/File/'):
                # 提取完整路径（包括子目录）
                relative_path = image_url.replace('/Upload/File/', '')
                # 获取文件名部分
                filename = os.path.basename(relative_path)
                # 获取目录部分
                dir_path = os.path.dirname(relative_path)
            elif image_url.startswith('File/'):
                # 提取完整路径（包括子目录）
                relative_path = image_url.replace('File/', '')
                # 获取文件名部分
                filename = os.path.basename(relative_path)
                # 获取目录部分
                dir_path = os.path.dirname(relative_path)
            else:
                # 尝试从完整URL提取文件名
                filename = os.path.basename(image_url)
                if not filename:
                    return None
                # 默认目录为空
                dir_path = ''
            
            file_base, ext = os.path.splitext(filename)
            
            # 生成_compressed后缀的压缩图文件名
            compressed_filename = f"{file_base}_compressed{ext}"
            
            # 根据目录部分构建完整路径
            if dir_path:
                compressed_path = os.path.join(settings.MEDIA_ROOT, 'File', dir_path, compressed_filename)
                compressed_url = f"File/{dir_path}/{compressed_filename}"
            else:
                compressed_path = os.path.join(settings.MEDIA_ROOT, 'File', compressed_filename)
                compressed_url = f"File/{compressed_filename}"
            
            # 检查压缩文件是否存在
            if os.path.exists(compressed_path):
                return compressed_url
            else:
                # 如果压缩文件不存在，尝试生成
                # 调用处理方法生成压缩图
                self.process_image_with_watermark(image_url)
                # 再次检查压缩文件是否存在
                if os.path.exists(compressed_path):
                    compressed_url = f"File/{dir_path}/{compressed_filename}"
                    return compressed_url
        except Exception as e:
            pass
            
        return None

    def get_full_url(self, url):
        """处理不同格式的URL，确保指向正确的文件路径
        
        支持以下格式：
        - 完整的HTTP/HTTPS URL
        - 以 /Upload/File/ 开头的正确URL
        - 以 /Upload/Upload/File/ 开头的重复路径URL
        - 以 File/ 开头的相对路径
        - 其他格式的URL
        """
        if not url:
            return url
        if url.startswith(('http://', 'https://')):
            return url
        
        from django.conf import settings
        
        # 处理不同格式的URL，确保指向Upload/File目录
        # 首先检查是否已经是完整的URL格式（包含/Upload/File/）
        if url.startswith('/Upload/File/'):
            return url
        # 检查是否已经包含重复的/Upload/
        elif url.startswith('/Upload/Upload/File/'):
            # 移除重复的/Upload/前缀
            return url.replace('/Upload/Upload/File/', '/Upload/File/')
        elif url.startswith('Upload/File/'):
            # 没有开头的斜杠，添加斜杠
            return '/' + url
        elif url.startswith('File/'):
            # 缺少Upload前缀，添加MEDIA_URL
            return settings.MEDIA_URL + url
        elif url.startswith('/'):
            # 其他以斜杠开头的URL，保持不变
            return url
        else:
            # 相对路径，添加MEDIA_URL
            return settings.MEDIA_URL + url

    def cover_image_preview(self):
        """在管理列表显示图片预览 - 支持多种水印图格式"""
        # 首先处理self.files_url可能是字符串或FileField对象的情况
        try:
            if hasattr(self.files_url, 'url'):
                image_url = self.files_url.url
            else:
                image_url = self.files_url
        except ValueError:
            # 处理 "The 'files_url' attribute has no file associated with it." 错误
            image_url = None

        if not image_url:
            return format_html(
                '<div style="width: 80px; height: 60px; display: flex; align-items: center; justify-content: center; '
                'background: #f5f5f5; border-radius: 4px; border: 1px solid #ddd; color: #999; font-size: 12px;">'
                '无文件'
                '</div>'
            )
        
        # 判断文件类型
        img_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.svg']
        video_extensions = ['.mp4', '.webm', '.ogg', '.mov', '.avi', '.mkv']
        
        file_ext = os.path.splitext(image_url)[1].lower() if image_url else ''
        is_image = file_ext in img_extensions
        is_video = file_ext in video_extensions
        
        if is_image:
            # 直接使用原图URL，不再使用水印图或压缩图
            preview_url = image_url
            thumbnail_url = image_url
            is_watermarked = False
            # 构建HTML
            title_text = "点击预览"
            
            # 获取完整URL
            full_preview_url = self.get_full_url(preview_url)
            full_original_url = self.get_full_url(image_url)
            full_thumbnail_url = self.get_full_url(thumbnail_url)
            
            return format_html(
                '<div style="width: 80px; height: 60px; overflow: hidden; border-radius: 4px; border: 1px solid #ddd;'
                'display: flex; align-items: center; justify-content: center; cursor: pointer;" '
                'class="case-image-preview" data-image-url="{}" '
                'data-original-url="{}" data-thumbnail-url="{}" data-watermarked="{}">'
                '<img src="{}" style="max-width: 100%; max-height: 100%; object-fit: contain;" '
                'alt="案例预览图" loading="lazy" title="{}">'
                '</div>',
                full_preview_url, full_original_url, full_thumbnail_url, str(is_watermarked).lower(), 
                full_thumbnail_url, title_text
            )
        elif is_video:
            # 视频文件预览
            full_preview_url = self.get_full_url(image_url)
            return format_html(
                '<div style="width: 80px; height: 60px; overflow: hidden; border-radius: 4px; border: 1px solid #ddd;'
                'display: flex; align-items: center; justify-content: center; background: #000;">'
                '<video src="{}" style="max-width: 100%; max-height: 100%;" muted loop onmouseover="this.play()" onmouseout="this.pause()"></video>'
                '</div>',
                full_preview_url
            )
        else:
            # 非图片/视频文件处理，直接显示后缀
            if file_ext:
                file_type = file_ext[1:].upper() # 去掉点并转大写
            else:
                file_type = "FILE"
                
            return format_html(
                '<div style="width: 80px; height: 60px; display: flex; align-items: center; justify-content: center; '
                'background: #f0f0f0; border-radius: 4px; border: 1px solid #ddd; color: #666; font-size: 10px; '
                'font-weight: bold;">{}</div>',
                file_type
            )

    



class CaseManagementForm(forms.ModelForm):
    """案例管理的自定义表单，包含横向标签选择器"""
    plate = forms.MultipleChoiceField(
        choices=[],
        required=False,
        label="业务板块",
        widget=forms.CheckboxSelectMultiple(attrs={
            'class': 'plate-multiselect',
            'id': 'id_case_plate'
        })
    )

    class Meta:
        model = CaseManagement
        fields = [
            'related_project',
            'project_number',
            'detail',
            'plate',
            'tag_ids',
            'tag_name',
            'display_tag',
            'files_url',
        ]

    def __init__(self, *args, **kwargs):
        # 从kwargs中获取request参数
        request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)

        # 动态添加 multiple 属性，绕过 ClearableFileInput 的构造函数检查
        if 'files_url' in self.fields:
            self.fields['files_url'].widget.attrs['multiple'] = True

        # 将标签字段设置为非必填
        self.fields['tag_ids'].required = False
        self.fields['tag_name'].required = False
        # 设置项目编号字段为只读并添加帮助文本
        self.fields['project_number'].widget.attrs.update({
            'readonly': 'readonly',
            'class': 'project-number-field'
        })
        self.fields['project_number'].help_text = '此字段将根据选择的项目自动填充'
        
        # 初始化项目编号字段的值
        if self.instance.related_project and self.instance.related_project.project_number:
            self.fields['project_number'].initial = self.instance.related_project.project_number

        self.fields['plate'].choices = list(
            BusinessSection.objects.all()
            .order_by('sort', 'business_name')
            .values_list('business_name', 'business_name')
        )
        
        # 如果已经有关联项目，设置初始值
        if self.instance.related_project:
            # 继承项目的标签
            self.fields['tag_ids'].initial = self.instance.related_project.tag_ids
            self.fields['tag_name'].initial = self.instance.related_project.tag_name
        elif request:
            # 处理保存并复制逻辑
            source_case_id = request.GET.get('source_case_id')
            if source_case_id:
                try:
                    source_case = CaseManagement.objects.get(pk=source_case_id)
                    
                    # 复制字段并设置为只读
                    if 'related_project' in self.fields:
                        self.fields['related_project'].initial = source_case.related_project
                        # 使用 pointer-events: none 禁止鼠标交互，模拟只读效果，同时保证数据能提交
                        self.fields['related_project'].widget.attrs.update({
                            'style': 'pointer-events: none; opacity: 0.6; background-color: #eee;',
                            'readonly': 'readonly'
                        })
                    
                    if 'project_number' in self.fields:
                        self.fields['project_number'].initial = source_case.project_number
                        # project_number 已经通过 widget attrs 设置为 readonly
                    
                    if 'detail' in self.fields:
                        self.fields['detail'].initial = source_case.detail
                        self.fields['detail'].widget.attrs.update({
                            'readonly': 'readonly',
                            'style': 'background-color: #eee;'
                        })
                    
                    if 'display_tag' in self.fields:
                        self.fields['display_tag'].initial = source_case.display_tag
                        self.fields['display_tag'].widget.attrs.update({
                            'readonly': 'readonly',
                            'style': 'background-color: #eee;'
                        })
                    
                    if 'tag_ids' in self.fields:
                        self.fields['tag_ids'].initial = source_case.tag_ids
                        self.fields['tag_ids'].widget.attrs.update({
                            'readonly': 'readonly',
                            'style': 'background-color: #eee;'
                        })
                    
                    if 'tag_name' in self.fields:
                        self.fields['tag_name'].initial = source_case.tag_name
                        self.fields['tag_name'].widget.attrs.update({
                            'readonly': 'readonly',
                            'style': 'background-color: #eee;'
                        })
                    
                    if 'plate' in self.fields:
                        if source_case.plate:
                            self.fields['plate'].initial = [name.strip() for name in source_case.plate.split('|||') if name.strip()]
                    # 处理 case_code 自动生成
                    if 'case_code' in self.fields:
                        # 对于复制操作，我们直接使用模型的方法生成新编号
                        # 这里我们利用 source_case 的 project_number 来生成
                        if source_case.project_number:
                            # 创建一个临时实例来调用生成方法
                            temp_instance = CaseManagement(
                                related_project=source_case.related_project,
                                project_number=source_case.project_number
                            )
                            new_case_code = temp_instance.generate_case_code()
                            if new_case_code:
                                self.fields['case_code'].initial = new_case_code
                        
                except Exception as e:
                    print(f"复制案例数据失败: {e}")

            project_id = request.GET.get('project_id')
            if project_id:
                try:
                    from django.shortcuts import get_object_or_404
                    project = get_object_or_404(Project, id=project_id)

                    if 'related_project' in self.fields:
                        self.fields['related_project'].initial = project
                    self.fields['project_number'].initial = project.project_number

                    self.fields['tag_ids'].initial = project.tag_ids
                    self.fields['tag_name'].initial = project.tag_name

                    if project.plate:
                        self.fields['plate'].initial = project.get_plates_list()

                    # 处理从项目创建时的 case_code 自动生成
                    if 'case_code' in self.fields and project.project_number:
                        # 创建一个临时实例来调用生成方法
                        temp_instance = CaseManagement(
                            related_project=project,
                            project_number=project.project_number
                        )
                        new_case_code = temp_instance.generate_case_code()
                        if new_case_code:
                            self.fields['case_code'].initial = new_case_code

                except Exception as e:
                    print(f"=== 获取项目信息失败: {e} ===")

            plate_param = request.GET.get('plate')
            if plate_param:
                plate_names = [name.strip() for name in plate_param.split('|||') if name.strip()]
                if plate_names:
                    self.fields['plate'].initial = plate_names

            for key in ['detail', 'display_tag', 'case_code', 'case_type', 'tag_ids', 'tag_name', 'project_number']:
                value = request.GET.get(key)
                if value and key in self.fields and not self.fields[key].initial:
                    self.fields[key].initial = value

        if self.instance.plate:
            self.fields['plate'].initial = [name.strip() for name in self.instance.plate.split('|||') if name.strip()]

    def clean_plate(self):
        plate_values = self.cleaned_data.get('plate', [])
        if isinstance(plate_values, list):
            plate_names = [v.strip() for v in plate_values if str(v).strip()]
            return '|||'.join(plate_names)
        return plate_values or ''

    def clean(self):
        cleaned_data = super().clean()

        # 处理项目选择
        project_choice = cleaned_data.get('project_choice')
        if project_choice:
            cleaned_data['related_project'] = project_choice
            cleaned_data['project_id'] = project_choice.id
            cleaned_data['project_name'] = project_choice.project_name

        plate_value = cleaned_data.get('plate') or ''
        if isinstance(plate_value, str) and plate_value.strip():
            first_plate_name = plate_value.split('|||')[0].strip()
            if first_plate_name:
                cleaned_data['related_plate'] = BusinessSection.objects.filter(business_name=first_plate_name).first()

        return cleaned_data

    # 重写save方法，直接处理文件上传，并支持批量创建
    def save(self, commit=True, *args, **kwargs):
        instance = super().save(commit=False)
        
        print("\n" + "="*50)
        print("=== CaseManagementForm save 方法开始 ===")
        
        # 收集额外的文件，用于创建额外的案例
        extra_files_to_process = []
        
        # 1. 尝试获取标准多文件上传的文件列表
        files_list = []
        if self.files:
            files_list = self.files.getlist('files_url')
        
        # 2. 获取文件夹上传的数据
        uploaded_files_data = self.data.get('uploaded_files_data')
        is_folder_upload = self.data.get('is_folder_upload')
        
        print(f"标准上传文件数量: {len(files_list)}")
        print(f"uploaded_files_data: {uploaded_files_data is not None}")
        print(f"is_folder_upload: {is_folder_upload}")
        
        # 处理文件夹上传 (JSON数据)
        if uploaded_files_data and is_folder_upload == 'true':
            try:
                import json
                files_data = json.loads(uploaded_files_data)
                print(f"解析到 {len(files_data)} 个文件夹上传文件数据")
                
                if files_data:
                    # 第一个文件用于当前实例
                    first_file_data = files_data[0]
                    print(f"处理第一个文件 (文件夹上传): {first_file_data.get('name')}")
                    
                    file_url = instance.save_uploaded_file(first_file_data)
                    if file_url:
                        instance.files_url = file_url
                        instance.cover_file = file_url
                    
                    # 剩余文件用于创建新案例
                    extra_files_to_process.extend(files_data[1:])
                    
            except Exception as e:
                print(f"处理上传文件数据出错: {e}")
                import traceback
                traceback.print_exc()
        
        # 处理标准多文件上传
        elif files_list:
            # 第一个文件用于当前实例
            print(f"处理第一个文件 (标准上传): {files_list[0].name}")
            instance.files_url = files_list[0]
            
            # 剩余文件用于创建新案例
            extra_files_to_process.extend(files_list[1:])
        
        # 如果没有新上传文件，但可能是编辑已有记录，instance.files_url 保持不变
        
        if commit:
            instance.save()
            print(f"主案例已保存: {instance.case_code}")
            
            # 批量创建剩余案例
            if extra_files_to_process:
                print(f"开始处理额外的 {len(extra_files_to_process)} 个文件...")
                self.create_extra_cases(instance, extra_files_to_process)
        
        print("=== CaseManagementForm save 方法结束 ===")
        print("="*50 + "\n")
        
        return instance

    def create_extra_cases(self, source_instance, files_list):
        """
        根据源案例和文件列表创建额外的案例
        files_list 可以包含 UploadedFile 对象或字典(文件夹上传数据)
        """
        try:
            for i, file_item in enumerate(files_list):
                print(f"正在创建第 {i+1}/{len(files_list)} 个额外案例...")
                
                # 创建新实例
                new_case = CaseManagement()
                
                # 复制基础信息
                new_case.related_project = source_instance.related_project
                new_case.project_number = source_instance.project_number
                new_case.detail = source_instance.detail
                new_case.plate = source_instance.plate
                new_case.tag_ids = source_instance.tag_ids
                new_case.tag_name = source_instance.tag_name
                new_case.display_tag = source_instance.display_tag
                
                # 设置文件
                if isinstance(file_item, dict):
                    # 文件夹上传的数据字典
                    file_url = new_case.save_uploaded_file(file_item)
                    new_case.files_url = file_url
                    new_case.cover_file = file_url
                else:
                    # 标准 UploadedFile 对象
                    # 对于 UploadedFile，我们需要读取内容并保存
                    # 或者直接赋值给 files_url (FileField)，Django 会处理保存
                    # 但为了统一路径格式 (save_uploaded_file 的逻辑)，最好手动处理
                    file_content = file_item.read()
                    file_item.seek(0) # Reset pointer
                    
                    file_data = {
                        'name': file_item.name,
                        'content': file_content
                    }
                    file_url = new_case.save_uploaded_file(file_data)
                    new_case.files_url = file_url
                    new_case.cover_file = file_url
                
                # 保存 (会自动生成新的 case_code, create_time 等)
                new_case.save()
                print(f"额外案例已创建: {new_case.case_code}")
                
        except Exception as e:
            print(f"批量创建案例时出错: {e}")
            import traceback
            traceback.print_exc()

    class Meta:
        model = CaseManagement
        fields = [
            'related_project',
            'project_number',
            'detail',
            'plate',
            'tag_ids',
            'tag_name',
            'display_tag',
            'files_url',
        ]
        widgets = {
            'original_id': forms.HiddenInput(),
            'project_number': forms.TextInput(attrs={
                'readonly': 'readonly',
                'class': 'project-number-field',
                'id': 'id_project_number'
            }),
            'files_url': forms.ClearableFileInput(attrs={
                'class': 'file-upload-input',
                'id': 'id_files_url'
            }),
        }
    
    # 确保表单使用正确的enctype
    @property
    def enctype(self):
        return 'multipart/form-data'

    def get_tag_groups(self):
        """获取标签分组数据（支持多级标签包括孙级）"""
        try:
            tag_groups = []

            # 获取所有顶级标签
            top_level_tags = TagManagement.objects.filter(
                models.Q(parent_id='0') | models.Q(parent_id='') | models.Q(parent_id__isnull=True)
            ).order_by('sort')

            # 获取当前选中的标签
            current_tag_ids = []
            if self.instance and self.instance.tag_ids:
                current_tag_ids = [tid.strip() for tid in self.instance.tag_ids.split(',') if tid.strip()]
            
            # 如果实例没有标签但表单有初始值（例如从项目继承），则使用初始值
            if not current_tag_ids and 'tag_ids' in self.initial:
                initial_tag_ids = self.initial.get('tag_ids')
                if initial_tag_ids:
                    current_tag_ids = [tid.strip() for tid in initial_tag_ids.split(',') if tid.strip()]

            def get_all_tags_recursive(parent_id, level=1):
                """递归获取指定父级ID的所有子标签（包括多级）"""
                tags = TagManagement.objects.filter(parent_id=parent_id).order_by('sort')
                result = []
                
                for tag in tags:
                    tag_data = {
                        'id': str(tag.id),
                        'tag_name': tag.tag_name,
                        'parent_id': str(tag.parent_id),
                        'tag_level': level,
                        'has_children': TagManagement.objects.filter(parent_id=tag.id).exists(),
                        'children': []
                    }
                    
                    # 递归获取子标签
                    if tag_data['has_children']:
                        tag_data['children'] = get_all_tags_recursive(tag.id, level + 1)
                    
                    result.append(tag_data)
                
                return result

            for top_tag in top_level_tags:
                # 获取该顶级标签下的所有子标签（包括孙级）
                all_child_tags = get_all_tags_recursive(top_tag.id, 1)
                
                # 只有当有子标签时才创建组
                if all_child_tags:
                    tag_groups.append({
                        'top_tag': top_tag,
                        'child_tags': all_child_tags,  # 现在包含所有级别的标签
                        'current_tag_ids': current_tag_ids,
                    })

            return tag_groups
        except Exception as e:
            print(f"获取标签分组时出错: {e}")
            return []

# 设置 base_form
CaseManagement.base_form = CaseManagementForm
TagManagement.base_form = CaseManagementForm


# 创建简单的编辑处理器
CaseManagement.edit_handler = TabbedInterface([
    ObjectList(CaseManagement.base_panels, heading='基本信息'),
    ObjectList(CaseManagement.tag_panels, heading='标签'),
    ObjectList(CaseManagement.file_panels, heading='文件信息'),
])

# 在models.py的Project模型附近添加
from django import forms
from django.utils.html import format_html


# 在 models.py 的 ProjectForm 类中添加多选业务板块功能

class ProjectForm(forms.ModelForm):
    """项目管理的自定义表单"""
    plate = forms.MultipleChoiceField(
        choices=[],
        required=False,
        label="关联业务板块",
        widget=forms.CheckboxSelectMultiple(attrs={
            'class': 'plate-multiselect',
            'id': 'id_project_plate'
        })
    )

    class Meta:
        model = Project
        fields = [
            'project_name',
            'project_number',
            'project_date',
            'project_type',
            'plate',
            'tag_ids',
            'tag_name',
        ]

        # 自定义字段控件
        widgets = {
            'project_name': forms.TextInput(attrs={
                'placeholder': '请输入项目名称',
                'class': 'project-name-input',
                'style': 'width: 100%; padding: 8px; border: 1px solid #ccc; border-radius: 4px;'
            }),
            'project_number': forms.TextInput(attrs={
                'placeholder': '请输入项目编号',
                'class': 'project-number-input',
                'style': 'width: 100%; padding: 8px; border: 1px solid #ccc; border-radius: 4px;'
            }),
            'project_date': forms.TextInput(attrs={
                'placeholder': '格式：YYYY-MM-DD',
                'class': 'project-date-input',
                'type': 'date'  # 使用HTML5日期选择器
            }),
            'project_type': forms.Select(attrs={
                'class': 'project-type-select',
                'style': 'width: 100%; padding: 8px; border: 1px solid #ccc; border-radius: 4px;'
            }),
        }

        # 字段标签自定义
        labels = {
            'project_name': '项目名称 *',
            'project_number': '项目编号 *',
            'project_date': '项目日期',
        }

        # 字段帮助文本
        help_texts = {
            'project_name': '请输入项目的完整名称',
            'project_number': '项目的唯一编号，建议使用公司内部编码规则',
            'project_date': '项目的开始或完成日期',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        instance = kwargs.get('instance')
        self.fields['plate'].choices = list(
            BusinessSection.objects.all()
            .order_by('sort', 'business_name')
            .values_list('business_name', 'business_name')
        )

        if instance and getattr(instance, 'plate', None):
            self.fields['plate'].initial = [name.strip() for name in instance.plate.split('|||') if name.strip()]

        # 设置字段为必填
        self.fields['project_name'].required = True
        self.fields['project_number'].required = True

        # 为选择字段添加空选项
        self.fields['project_type'].empty_label = '请选择项目类型'

    def clean(self):
        """表单验证"""
        cleaned_data = super().clean()

        # 验证项目名称不能为空
        project_name = cleaned_data.get('project_name')
        if not project_name or not project_name.strip():
            self.add_error('project_name', '项目名称不能为空')

        # 验证项目编号不能为空
        project_number = cleaned_data.get('project_number')
        if not project_number or not project_number.strip():
            self.add_error('project_number', '项目编号不能为空')

        # 验证项目日期格式（如果提供）
        project_date = cleaned_data.get('project_date')
        if project_date and len(project_date) > 50:
            self.add_error('project_date', '项目日期格式不正确')



        return cleaned_data

    def clean_plate(self):
        plate_values = self.cleaned_data.get('plate', [])
        if isinstance(plate_values, list):
            plate_names = [v.strip() for v in plate_values if str(v).strip()]
            return '|||'.join(plate_names)
        return plate_values or ''

    def save(self, commit=True):
        instance = super().save(commit=False)
        plate_value = getattr(instance, 'plate', '') or ''
        first_plate_name = plate_value.split('|||')[0].strip() if plate_value else ''
        if first_plate_name:
            first_plate = BusinessSection.objects.filter(business_name=first_plate_name).first()
            instance.plate_id = str(first_plate.id) if first_plate else None
        else:
            instance.plate_id = None

        if commit:
            instance.save()
        return instance





Project.edit_handler = TabbedInterface([
    ObjectList(Project.base_panels, heading='基本信息'),
    ObjectList(Project.related_panels, heading='标签'),

])

# 将表单关联到模型
Project.base_form = ProjectForm


# 添加信号接收器，在项目保存后设置会话变量
@receiver(post_save, sender=Project)
def project_saved(sender, instance, created, **kwargs):
    """项目保存后触发的信号处理器"""
    if created:
        print(f"\n" + "="*50)
        print(f"=== 项目 {instance.project_name} 已保存，ID: {instance.id} ===")
        print("=== post_save 信号被触发 ===")
        print("="*50 + "\n")
        
        # 这里我们可以设置一个全局变量来记录刚保存的项目ID
        # 注意：在实际生产环境中，不应该使用全局变量，而应该使用会话或缓存
        # 但为了演示目的，我们暂时使用全局变量
        import sys
        if 'django.core.management' not in sys.modules:
            from django.conf import settings
            if settings.DEBUG:
                # 只有在开发环境中才使用全局变量
                globals()['last_saved_project_id'] = instance.id

