
from django.contrib.auth import authenticate
import os
import time
from django.conf import settings
from rest_framework import serializers  # 这是最重要的，提供基类
from django.contrib.auth.models import User
from ..models import CaseManagement, Project, TagManagement, BusinessSection, DownloadRecord,PromptTitle

class UserLoginSerializer(serializers.Serializer):
    """用户登录序列化器"""
    username = serializers.CharField(required=True)
    password = serializers.CharField(required=True, write_only=True)

    def validate(self, data):
        username = data.get('username')
        password = data.get('password')

        if username and password:
            user = authenticate(username=username, password=password)

            if user:
                if not user.is_active:
                    raise serializers.ValidationError("用户账户已禁用")
                data['user'] = user
            else:
                raise serializers.ValidationError("用户名或密码错误")
        else:
            raise serializers.ValidationError("必须提供用户名和密码")

        return data


class UserProfileSerializer(serializers.ModelSerializer):
    """用户资料序列化器"""
    group_names = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name',
                  'last_name', 'is_staff', 'is_active', 'group_names']
        read_only_fields = fields

    def get_group_names(self, obj):
        return list(obj.groups.values_list('name', flat=True))


class BusinessSectionSerializer(serializers.ModelSerializer):
    """业务模块序列化器"""

    class Meta:
        model = BusinessSection
        fields = ['id', 'business_name', 'short', 'parent_id', 'sort']
        read_only_fields = fields


class TagSerializer(serializers.ModelSerializer):
    """标签序列化器"""
    has_children = serializers.BooleanField(read_only=True)

    class Meta:
        model = TagManagement
        fields = ['id', 'tag_name', 'parent_id', 'tag_level',
                  'sort', 'state', 'plate', 'has_children']
        read_only_fields = fields

class PromptTitleSerializer(serializers.ModelSerializer):
    """提示标题序列化器"""

    class Meta:
        model = PromptTitle
        fields = ['id', 'title', 'location']
        read_only_fields = fields


class SimpleProjectSerializer(serializers.ModelSerializer):
    """简化项目序列化器"""

    class Meta:
        model = Project
        fields = ['id', 'project_name', 'project_number',
                  'project_type', 'create_time']
        read_only_fields = fields


# caseManager/api/serializers.py
# 修改 CaseListSerializer 类如下：

class CaseListSerializer(serializers.ModelSerializer):
    # 1. 将所有动态字段明确定义为 SerializerMethodField
    cover_url = serializers.SerializerMethodField()
    watermark_cover_url = serializers.SerializerMethodField()  # 新增：水印图片URL
    project_info = SimpleProjectSerializer(source='related_project', read_only=True)
    plate_info = BusinessSectionSerializer(source='related_plate', read_only=True)
    plate_name = serializers.SerializerMethodField()
    case_type_icon = serializers.SerializerMethodField()
    download_url = serializers.SerializerMethodField()
    detail_summary = serializers.SerializerMethodField()  # 新增
    generated_case_name = serializers.SerializerMethodField()  # 新增：处理后的案例名称
    screen_area_range = serializers.SerializerMethodField()  # 新增：屏体面积范围
    screen_structure = serializers.SerializerMethodField()  # 新增：屏体构造
    tag_names = serializers.SerializerMethodField()  # 新增：标签名称


    class Meta:
        model = CaseManagement
            # 2. Meta.fields 中只保留模型字段和上面明确定义的字段
        fields = [
                'original_id', 'name', 'case_type', 'case_code',
                'cover_url', 'watermark_cover_url', 'project_info', 'plate_info', 'case_type_icon',
                'download_count', 'detail_summary',  # 使用这里定义的 detail_summary
                'generated_case_name',  # 新增：处理后的案例名称
                'screen_area_range',  # 新增：屏体面积范围
                'screen_structure',  # 新增：屏体构造
                'create_time', 'download_url',
                'tag_names','plate_name'
            ]
        read_only_fields = fields
    def get_tag_names(self, obj):
        """获取案例关联的标签名称"""
        if obj.tag_ids:
            # tag_ids 是逗号分隔的字符串，例如 "1,2,3"
            tag_ids = [tid.strip() for tid in obj.tag_ids.split(',') if tid.strip()]
            # 查询 TagManagement 获取对应的标签名称
            return list(TagManagement.objects.filter(id__in=tag_ids).values_list('tag_name', flat=True))
        return []

    def get_plate_name(self, obj):
        """获取案例关联的业务模块名称，多个以逗号分隔"""
        if obj.plate:
            # plate 字段存储的是业务板块名称，使用 ||| 分隔
            # 我们将其转换为逗号分隔的字符串返回
            return ','.join([p.strip() for p in obj.plate.split('|||') if p.strip()])
        return ''



    # 3. 为每个 SerializerMethodField 定义对应的 get_xxx 方法
    def get_cover_url(self, obj):
        # 优先返回files_url（实际的文件URL），其次返回cover_file的URL，最后返回空字符串
        if obj.files_url:
            # 处理files_url可能是字符串或FileField对象的情况
            if hasattr(obj.files_url, 'url'):
                return obj.get_full_url(obj.files_url.url)
            elif hasattr(obj.files_url, 'name'):
                return obj.get_full_url(obj.files_url.name)
            else:
                return obj.get_full_url(obj.files_url)
        elif obj.cover_file:
            # 处理FieldFile对象，获取其URL或路径
            if hasattr(obj.cover_file, 'url'):
                return obj.get_full_url(obj.cover_file.url)
            elif hasattr(obj.cover_file, 'name'):
                return obj.get_full_url(obj.cover_file.name)
            else:
                return obj.get_full_url(obj.cover_file)
        return ''

    def get_case_type_icon(self, obj):
        # 你原有的 case_type_icon 逻辑...
        file_type = obj.case_type.lower() if obj.case_type else ''
        icon_map = {
            'jpg': 'image', 'jpeg': 'image', 'png': 'image', 'gif': 'image',
            'pdf': 'pdf', 'doc': 'word', 'docx': 'word',
            'xls': 'excel', 'xlsx': 'excel', 'ppt': 'ppt', 'pptx': 'ppt',
            'zip': 'archive', 'rar': 'archive'
        }
        return icon_map.get(file_type, 'file')

    def get_download_url(self, obj):
        if obj.files_url:
            # 确保obj.files_url不是FieldFile对象
            if hasattr(obj.files_url, 'url') or hasattr(obj.files_url, 'name'):
                return f"/api/test/?action=download&case_id={obj.original_id}"
            return f"/api/test/?action=download&case_id={obj.original_id}"
        return None

    def get_detail_summary(self, obj):
        """detail_summary 的专属计算方法"""
        if obj.detail:
            return obj.detail[:100] + '...' if len(obj.detail) > 100 else obj.detail
        return ''
    
    def get_generated_case_name(self, obj):
        """获取处理后的案例名称"""
        return obj.generate_case_name()
    
    def get_screen_area_range(self, obj):
        """获取屏体面积范围"""
        tag_info = obj.get_specific_tags()
        return tag_info.get('screen_area_range')
    
    def get_screen_structure(self, obj):
        """获取屏体构造"""
        tag_info = obj.get_specific_tags()
        return tag_info.get('screen_structure')

    def get_watermark_cover_url(self, obj):
        watermark_url = obj.get_watermarked_image_url()
        if watermark_url:
            full_url = obj.get_full_url(watermark_url)
            version = int(time.time())
            try:
                if full_url.startswith('/Upload/File/'):
                    relative_path = full_url.replace('/Upload/File/', '')
                    phys = os.path.join(settings.MEDIA_ROOT, 'File', relative_path)
                    if os.path.exists(phys):
                        version = int(os.path.getmtime(phys))
            except Exception:
                pass
            if '?' in full_url:
                return f"{full_url}&v={version}"
            return f"{full_url}?v={version}"
        return self.get_cover_url(obj)

    # 4. 【重要】删除或注释掉旧的 to_representation 方法，因为逻辑已拆分到上面的方法中
    # def to_representation(self, instance):
    #     ... 这个方法可以删除了 ...


class CaseDetailSerializer(CaseListSerializer):
    """案例详情序列化器（完整字段）"""
    tag_list = serializers.SerializerMethodField()
    project_details = serializers.SerializerMethodField()
    related_cases = serializers.SerializerMethodField()
    file_size = serializers.SerializerMethodField()

    class Meta:
        model = CaseManagement
        fields = CaseListSerializer.Meta.fields + [
            'tag_list', 'project_details', 'related_cases',
            'file_size', 'update_time', 'display_tag'
        ]

    def get_tag_list(self, obj):
        """获取标签列表"""
        if obj.tag_ids:
            tag_ids = [tid.strip() for tid in obj.tag_ids.split(',') if tid.strip()]
            tags = TagManagement.objects.filter(id__in=tag_ids)
            return TagSerializer(tags, many=True).data
        return []

    def get_project_details(self, obj):
        """获取项目详情"""
        if obj.related_project:
            return SimpleProjectSerializer(obj.related_project).data
        return None

    def get_related_cases(self, obj):
        """获取相关案例"""
        # 获取同一项目下的其他案例
        if obj.related_project:
            related = CaseManagement.objects.filter(
                related_project=obj.related_project
            ).exclude(original_id=obj.original_id)[:6]  # 最多返回6个

            return CaseListSerializer(related, many=True).data
        return []

    def get_file_size(self, obj):
        """获取文件大小信息"""
        # 这里可以集成文件大小计算逻辑
        return "N/A"
