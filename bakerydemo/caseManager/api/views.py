from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Count
import logging
from rest_framework import viewsets, generics, status, views, filters
from rest_framework.response import Response
from rest_framework.decorators import action, api_view, permission_classes, authentication_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.authtoken.models import Token
from rest_framework.pagination import PageNumberPagination
from .serializers import (
    UserLoginSerializer, UserProfileSerializer,
    CaseListSerializer, CaseDetailSerializer,
    TagSerializer, BusinessSectionSerializer,
    SimpleProjectSerializer, PromptTitleSerializer
)
from ..models import CaseManagement, Project, TagManagement, DownloadRecord, BusinessSection,PromptTitle, ACTION_LOGIN, ACTION_VIEW_CASE, ACTION_FILTER_TAGS, ACTION_VIEW_DETAIL, ACTION_DOWNLOAD
from .permissions import MobileTokenAuthentication, IsAuthenticatedOrReadOnlyForMobile
from datetime import datetime
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse
from django.contrib.auth import authenticate, login as django_login, logout as django_logout
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.authentication import SessionAuthentication
import json



logger = logging.getLogger(__name__)


def create_download_record(request, action, case=None, tags=None):
    """
    创建用户操作日志记录
    
    Args:
        request: 请求对象
        action: 操作类型（使用ACTION_*常量）
        case: 案例对象（可选）
        tags: 标签列表（可选，用于筛选标签操作）
    
    Returns:
        DownloadRecord: 创建的日志记录对象
    """
    import uuid
    from datetime import datetime
    import logging
    
    # 调试信息
    logging.debug(f"create_download_record called: action={action}, tags={tags}, path={request.path}, params={request.GET}")
    logging.debug(f"request.user: {request.user}")
    logging.debug(f"request.user.is_authenticated: {request.user.is_authenticated if hasattr(request.user, 'is_authenticated') else 'N/A'}")
    logging.debug(f"Authorization header: {request.META.get('HTTP_AUTHORIZATION', 'N/A')}")
    print(f"create_download_record called: action={action}, tags={tags}, path={request.path}, params={request.GET}")
    print(f"request.user: {request.user}")
    print(f"request.user.is_authenticated: {request.user.is_authenticated if hasattr(request.user, 'is_authenticated') else 'N/A'}")
    print(f"Authorization header: {request.META.get('HTTP_AUTHORIZATION', 'N/A')}")
    
    # 获取用户名
    username = request.user.username if hasattr(request.user, 'is_authenticated') and request.user.is_authenticated else '匿名用户'
    
    # 生成唯一ID
    record_id = str(uuid.uuid4())
    
    # 构建记录数据
    record_data = {
        'id': record_id,
        'downloader': username,
        'download_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'action': action
    }
    
    # 如果有案例信息，添加到记录中
    if case:
        record_data.update({
            'case_id': case.original_id,
            'case_name': case.name,
            'file_id': case.file_id,
            'file_name': case.name,
            'file_url': case.files_url if isinstance(case.files_url, str) else case.files_url.name if hasattr(case.files_url, 'name') else str(case.files_url)
        })
    
    # 如果是筛选标签操作且有标签信息，将标签存储到file_name字段中
    if action == ACTION_FILTER_TAGS and tags:
        # 从标签ID获取标签名称
        from ..models import TagManagement
        tag_names = []
        # 处理不同格式的标签输入
        tag_id_list = []
        if isinstance(tags, list):
            tag_id_list = tags
        elif isinstance(tags, str):
            # 处理多种分隔符：逗号、双竖线、单竖线等
            if '||' in tags:
                tag_id_list = [tid.strip() for tid in tags.split('||') if tid.strip()]
            elif '|' in tags:
                tag_id_list = [tid.strip() for tid in tags.split('|') if tid.strip()]
            elif ',' in tags:
                tag_id_list = [tid.strip() for tid in tags.split(',') if tid.strip()]
            else:
                tag_id_list = [tags.strip()]
        
        # 从标签ID获取标签名称
        for tag_id in tag_id_list:
            try:
                tag = TagManagement.objects.get(id=tag_id)
                tag_names.append(tag.tag_name)
            except TagManagement.DoesNotExist:
                tag_names.append(tag_id)  # 如果标签不存在，使用ID
        
        # 将标签信息存储到file_name字段
        record_data['file_name'] = f'筛选标签: {", ".join(tag_names)}'
    
    # 去重处理：在30秒时间窗口内，对于相同用户的筛选标签操作，只保留最后一次
    if action == ACTION_FILTER_TAGS and tags:
        from datetime import timedelta
        
        # 查找过去30秒内相同用户的筛选标签记录
        recent_records = DownloadRecord.objects.filter(
            downloader=record_data['downloader'],
            action=ACTION_FILTER_TAGS,
            download_time__gte=(datetime.now() - timedelta(seconds=30)).strftime('%Y-%m-%d %H:%M:%S')
        )
        
        # 删除这些旧记录，只保留最新的一次
        if recent_records.exists():
            recent_records.delete()
    
    # 只保留查看案例详情记录，过滤掉查看案例列表记录
    if action == ACTION_VIEW_CASE:
        # 不记录查看案例列表操作
        return None
    
    # 创建记录
    record = DownloadRecord.objects.create(**record_data)
    
    return record


class MobilePagination(PageNumberPagination):
    """移动端分页配置"""
    page_size = 10  # 每页显示数量
    page_size_query_param = 'page_size'
    max_page_size = 50

    def get_paginated_response(self, data):
        return Response({
            'success': True,
            'total': self.page.paginator.count,
            'page': self.page.number,
            'page_size': self.page_size,
            'total_pages': self.page.paginator.num_pages,
            'next': self.get_next_link(),
            'previous': self.get_previous_link(),
            'results': data
        })


class MobileCaseViewSet(viewsets.ReadOnlyModelViewSet):
    """
    移动端案例接口
    支持：列表、详情、搜索、过滤
    """
    
    # 设置查询集
    queryset = CaseManagement.objects.all()
    pagination_class = MobilePagination
    # 使用合适的认证类，包括TokenAuthentication和SessionAuthentication
    authentication_classes = [MobileTokenAuthentication, SessionAuthentication]
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    
    def list(self, request, *args, **kwargs):
        """获取案例列表"""
        return super().list(request, *args, **kwargs)

    # 过滤字段
    filterset_fields = {
        'case_type': ['exact', 'in'],
        'related_project__id': ['exact'],
        'related_plate__id': ['exact'],
    }

    # 搜索字段
    search_fields = ['name', 'case_code', 'detail', 'project_name', 'tag_name']

    # 排序字段
    ordering_fields = ['create_time', 'download_count', 'name']
    ordering = ['-create_time']  # 默认按创建时间倒序

    def get_serializer_class(self):
        """根据动作选择序列化器"""
        if self.action == 'retrieve':
            return CaseDetailSerializer
        return CaseListSerializer
    
    def retrieve(self, request, *args, **kwargs):
        """查看案例详情"""
        case = self.get_object()
        
        # 记录查看详情操作
        create_download_record(request, ACTION_VIEW_DETAIL, case=case)
        
        serializer = self.get_serializer(case)
        return Response(serializer.data)

    def get_queryset(self):
        """获取查询集（可根据需求优化）"""
        queryset = super().get_queryset()

        # 只返回状态正常的数据
        queryset = queryset.filter()

        # 处理标签过滤
        tag_ids = self.request.query_params.get('tag_ids')
        if tag_ids:
            if '||' in tag_ids:
                tag_id_list = [tid.strip() for tid in tag_ids.split('||') if tid.strip()]
            else:
                tag_id_list = [tid.strip() for tid in tag_ids.split(',') if tid.strip()]
            
            if tag_id_list:
                # 使用Q对象进行标签过滤
                q_objects = Q()
                for tag_id in tag_id_list:
                    q_objects |= Q(tag_ids__contains=tag_id)
                queryset = queryset.filter(q_objects)

        # 处理项目过滤 - 支持项目编号筛选
        project_param = self.request.query_params.get('project')
        if project_param:
            # 首先尝试通过 CaseManagement 表的 project_number 字段筛选
            queryset = queryset.filter(project_number__icontains=project_param)
            
            # 如果没有找到结果，尝试通过关联的 Project 表的项目编号筛选
            if not queryset.exists():
                queryset = queryset.filter(related_project__project_number__icontains=project_param)

        # 处理业务板块过滤
        plate_id = self.request.query_params.get('plate')
        if plate_id:
            queryset = queryset.filter(related_plate__id=plate_id)

        # 为每个案例添加处理后的案例名称
        for case in queryset:
            case.generated_case_name = case.generate_case_name()

        return queryset.select_related('related_project', 'related_plate').order_by('-create_time')

    @action(detail=True, methods=['post'], permission_classes=[AllowAny], authentication_classes=[])
    @csrf_exempt
    def download(self, request, pk=None):
        """记录案例下载"""
        case = self.get_object()

        # 获取客户端信息
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        ip_address = request.META.get('REMOTE_ADDR', '')
        device_type = 'mobile'

        if 'Android' in user_agent:
            device_type = 'android'
        elif 'iPhone' in user_agent or 'iPad' in user_agent:
            device_type = 'ios'

        # 获取当前用户的用户名
        username = request.user.username if request.user.is_authenticated else '匿名用户'
        
        # 生成带水印的下载URL
        watermarked_download_url = case.get_download_watermarked_image_url(username)
        # 如果水印URL生成失败，回退到原始URL
        download_url = watermarked_download_url if watermarked_download_url else case.files_url
        
        # 如果是相对URL，需要转换为完整URL
        if download_url and isinstance(download_url, str) and (download_url.startswith('File/') or download_url.startswith('/Upload/File/')):
            download_url = case.get_full_url(download_url)

        # 记录下载
        download_record = DownloadRecord.objects.create(
            case_id=case.original_id,
            case_name=case.name,
            file_id=case.file_id,
            file_name=case.name,
            file_url=download_url,
            downloader=username,
            download_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            action=ACTION_DOWNLOAD  # 下载动作
        )

        # 更新下载计数
        case.download_count = (case.download_count or 0) + 1
        case.save(update_fields=['download_count'])

        # 返回下载信息
        return Response({
            'success': True,
            'download_id': download_record.id,
            'case_name': case.name,
            'download_url': download_url,
            'file_type': case.case_type,
            'download_count': case.download_count,
            'timestamp': download_record.download_time
        })

    @action(detail=False, methods=['get'])
    def recommend(self, request):
        """推荐案例（热门下载）"""
        # 获取下载量前10的案例
        recommended = self.get_queryset().order_by('-download_count')[:10]
        serializer = self.get_serializer(recommended, many=True)
        return Response({
            'success': True,
            'count': len(recommended),
            'results': serializer.data
        })

    @action(detail=False, methods=['get'])
    def recent(self, request):
        """最近添加的案例"""
        # 最近添加的10个案例
        recent_cases = self.get_queryset().order_by('-create_time')[:10]
        serializer = self.get_serializer(recent_cases, many=True)
        return Response({
            'success': True,
            'count': len(recent_cases),
            'results': serializer.data
        })


class TagViewSet(viewsets.ReadOnlyModelViewSet):
    """标签接口"""
    queryset = TagManagement.objects.all()
    serializer_class = TagSerializer
    authentication_classes = [MobileTokenAuthentication]
    permission_classes = [IsAuthenticatedOrReadOnlyForMobile]
    pagination_class = MobilePagination

    def get_queryset(self):
        queryset = super().get_queryset()

        # 按板块过滤
        plate = self.request.query_params.get('plate')
        if plate:
            queryset = queryset.filter(plate__icontains=plate)

        # 按层级过滤
        level = self.request.query_params.get('level')
        if level:
            queryset = queryset.filter(tag_level=level)

        return queryset.order_by('tree_id', 'lft')

    @action(detail=False, methods=['get'])
    def tree(self, request):
        """获取树形标签结构"""
        # 获取顶级标签
        top_tags = self.get_queryset().filter(
            Q(parent_id='0') | Q(parent_id='') | Q(parent_id__isnull=True)
        ).order_by('sort')

        def build_tree(tag):
            """递归构建树形结构"""
            children = TagManagement.objects.filter(parent_id=tag.id).order_by('sort')
            return {
                'id': tag.id,
                'name': tag.tag_name,
                'plate': tag.plate or '',
                'level': tag.tag_level,
                'sort': tag.sort,
                'children': [build_tree(child) for child in children]
            }

        tree_data = [build_tree(tag) for tag in top_tags]

        return Response({
            'success': True,
            'count': len(tree_data),
            'results': tree_data
        })


class ProjectViewSet(viewsets.ReadOnlyModelViewSet):
    """项目接口"""
    queryset = Project.objects.all()
    serializer_class = SimpleProjectSerializer
    authentication_classes = [MobileTokenAuthentication]
    permission_classes = [IsAuthenticatedOrReadOnlyForMobile]
    pagination_class = MobilePagination

    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['project_type', 'plate']
    search_fields = ['project_name', 'project_number']


class BusinessSectionViewSet(viewsets.ReadOnlyModelViewSet):
    """业务模块接口"""
    queryset = BusinessSection.objects.all()
    serializer_class = BusinessSectionSerializer
    authentication_classes = [MobileTokenAuthentication]
    permission_classes = [IsAuthenticatedOrReadOnlyForMobile]

    def get_queryset(self):
        return super().get_queryset().order_by('sort')


@api_view(['POST'])
@permission_classes([AllowAny])
@csrf_exempt  # 关键！为API登录禁用Django的CSRF验证
def mobile_login(request):
    """移动端登录接口"""
    serializer = UserLoginSerializer(data=request.data)

    if serializer.is_valid():
        user = serializer.validated_data['user']

        # 创建或获取Token
        token, created = Token.objects.get_or_create(user=user)

        # 手动设置request.user为已认证用户，以便记录登录操作
        request.user = user
        
        # 记录登录操作
        create_download_record(request, ACTION_LOGIN)

        # 返回用户信息和Token
        user_data = UserProfileSerializer(user).data

        return Response({
            'success': True,
            'token': token.key,
            'user': user_data,
            'message': '登录成功'
        })

    return Response({
        'success': False,
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mobile_logout(request):
    """移动端注销接口"""
    try:
        # 删除Token
        request.user.auth_token.delete()
        return Response({
            'success': True,
            'message': '注销成功'
        })
    except Exception as e:
        logger.error(f"Logout error: {e}")
        return Response({
            'success': False,
            'message': '注销失败'
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_profile(request):
    """获取用户资料"""
    serializer = UserProfileSerializer(request.user)
    return Response({
        'success': True,
        'data': serializer.data
    })


@csrf_exempt  # 禁用CSRF验证
def home_data(request):
    """
    首页数据接口
    """
    # 确保只接受GET请求
    if request.method != 'GET':
        return JsonResponse({
            'success': False,
            'error': '只支持GET请求'
        }, status=405)

    try:
        
        total_cases = CaseManagement.objects.count()

        # 所有标签
        all_tags = TagManagement.objects.order_by('tree_id', 'lft')

        # 业务板块
        business_sections = BusinessSection.objects.all().order_by('sort')

        # 处理分页参数
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 10))

        # 获取完整案例列表（带分页）
        start = (page - 1) * page_size
        end = start + page_size
        all_cases = TagManagement.objects.all()
        total_pages = (total_cases + page_size - 1) // page_size

        response_data = {
            'success': True,
            # 'all_tags': TagSerializer(all_tags, many=True).data,
            'all_tags': all_tags,
            'stats': {
                'total_cases': total_cases,
                'total_projects': Project.objects.count(),
                'total_tags': TagManagement.objects.count(),
            },
            'business_sections': BusinessSectionSerializer(business_sections, many=True).data,
            'banner': [],  # 可以添加轮播图数据
            'results': CaseListSerializer(all_cases, many=True).data,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total': total_cases,
                'total_pages': total_pages
            }
        }

        return JsonResponse(response_data, json_dumps_params={'ensure_ascii': False})

    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)



@api_view(['GET'])
@authentication_classes([])  # 禁用认证，允许所有用户访问
@permission_classes([AllowAny])
def get_mobile_logo(request):
    """获取移动端Logo (Base64)"""
    from ..models import PromptTitle
    import os
    import base64
    from django.conf import settings
    from rest_framework.response import Response # 确保Response被引入

    # 指定 Mobile Logo ID
    target_id = "9c69e448-736f-4f72-b9a2-ea54d9ab7b66"
    
    # 查找路径逻辑
    # 1. 优先找 Upload/Mobile_logo 下的新文件
    project_root = settings.BASE_DIR
    if not os.path.exists(os.path.join(project_root, "manage.py")):
        parent = os.path.dirname(project_root)
        if os.path.exists(os.path.join(parent, "manage.py")):
            project_root = parent
            
    upload_dir = os.path.join(project_root, "Upload", "Mobile_logo")
    
    found_path = None
    if os.path.exists(upload_dir):
        for ext in ['.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg']:
            p = os.path.join(upload_dir, f"{target_id}{ext}")
            if os.path.exists(p):
                found_path = p
                break
    
    # 2. 如果没找到，回退到 Tag 目录
    if not found_path:
        tag_dir = os.path.join(settings.MEDIA_ROOT, 'Tag')
        for ext in ['.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg']:
            p = os.path.join(tag_dir, f"{target_id}{ext}")
            if os.path.exists(p):
                found_path = p
                break
                
    if found_path:
        try:
            from PIL import Image
            from io import BytesIO
            
            # 使用 Pillow 处理图片
            with open(found_path, "rb") as f:
                img_data = f.read()
            
            # 尝试调整图片大小
            try:
                img = Image.open(BytesIO(img_data))
                # 如果图片高度超过 100px，则进行缩放
                if img.height > 100:
                    aspect_ratio = img.width / img.height
                    new_height = 100
                    new_width = int(new_height * aspect_ratio)
                    img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                
                # 保存为 BytesIO 对象
                buffered = BytesIO()
                # 保持原格式，如果是 JPEG 则需要转换模式
                save_format = img.format if img.format else 'PNG'
                if save_format == 'JPEG' and img.mode == 'RGBA':
                    img = img.convert('RGB')
                img.save(buffered, format=save_format)
                encoded = base64.b64encode(buffered.getvalue()).decode('utf-8')
                
                # 确定 MIME 类型
                mime_type = f"image/{save_format.lower()}"
                if save_format == 'SVG':
                    mime_type = "image/svg+xml"
            except Exception as resize_error:
                # 如果缩放失败（例如 SVG 无法用 PIL 打开），回退到原始数据
                print(f"Resize failed, using original: {resize_error}")
                encoded = base64.b64encode(img_data).decode('utf-8')
                
                ext = os.path.splitext(found_path)[1].lower()
                mime_type = "image/jpeg"
                if ext == ".png":
                    mime_type = "image/png"
                elif ext == ".gif":
                    mime_type = "image/gif"
                elif ext == ".svg":
                    mime_type = "image/svg+xml"
                elif ext == ".webp":
                    mime_type = "image/webp"
                
            base64_src = f"data:{mime_type};base64,{encoded}"
            
            return Response({
                'success': True,
                'logo_url': base64_src,
                'type': 'base64'
            })
        except Exception as e:
            import traceback
            error_msg = f"Error in get_mobile_logo: {str(e)}\n{traceback.format_exc()}"
            print(error_msg)
            # 尝试写入错误日志到文件以便调试
            try:
                log_path = os.path.join(settings.BASE_DIR, 'logo_error.log')
                with open(log_path, 'w') as log_file:
                    log_file.write(error_msg)
            except:
                pass
            return Response({'success': False, 'error': str(e)}, status=500)
            
    return Response({'success': False, 'error': 'Logo not found'}, status=404)


@api_view(['GET', 'POST'])
@csrf_exempt
@authentication_classes([MobileTokenAuthentication, SessionAuthentication])
@permission_classes([AllowAny])
def test_api(request):
    """综合API接口，支持多种操作：案例列表、下载记录、下载功能等"""
    try:
        # 导入必要的模型和序列化器
        from ..models import CaseManagement, TagManagement, BusinessSection, DownloadRecord, ACTION_LOGIN, ACTION_VIEW_CASE, ACTION_FILTER_TAGS, ACTION_VIEW_DETAIL, ACTION_DOWNLOAD
        from .serializers import CaseListSerializer, TagSerializer, BusinessSectionSerializer
        from django.db.models import Q
        
        # 获取操作类型参数
        action = request.GET.get('action', 'cases')
        print(f"获取到的action参数: {action}")
        
        # 处理下载记录列表请求
        if action == 'download_records':
            if request.method != 'GET':
                return Response({
                    'success': False,
                    'error': '只支持GET请求'
                }, status=405)
            
            # 获取分页参数
            page = int(request.GET.get('page', 1))
            page_size = int(request.GET.get('page_size', 10))
            
            # 构建查询集
            queryset = DownloadRecord.objects.order_by('-download_time')
            
            # 计算总数
            total_records = queryset.count()
            
            # 计算要跳过的记录数
            offset = (page - 1) * page_size
            
            # 获取分页数据
            records = list(queryset[offset:offset + page_size])
            
            # 构造响应数据
            records_data = []
            for record in records:
                records_data.append({
                    'id': record.id,
                    'case_id': record.case_id,
                    'case_name': record.case_name,
                    'file_id': record.file_id,
                    'file_name': record.file_name,
                    'file_url': record.file_url,
                    'downloader': record.downloader,
                    'download_time': record.download_time,
                    'action': record.action
                })
            
            response_data = {
                'success': True,
                'total_records': total_records,
                'page': page,
                'page_size': page_size,
                'download_records': records_data,
                'message': f'获取下载记录成功，共 {total_records} 条记录'
            }
            
            return Response(response_data)
        
        # 处理查看案例详情请求
        elif action == 'detail':
            if request.method != 'GET':
                return Response({
                    'success': False,
                    'error': '只支持GET请求'
                }, status=405)
            
            case_id = request.GET.get('case_id')
            if not case_id:
                return Response({
                    'success': False,
                    'error': '缺少案例ID参数'
                }, status=400)
            
            try:
                case = CaseManagement.objects.get(original_id=case_id)
            except CaseManagement.DoesNotExist:
                return Response({
                    'success': False,
                    'error': '案例不存在'
                }, status=404)
            
            # 记录查看详情操作
            create_download_record(request, ACTION_VIEW_DETAIL, case=case)
            
            serializer = CaseDetailSerializer(case)
            return Response({
                'success': True,
                'case': serializer.data
            })
        
        # 处理下载功能请求
        elif action == 'download':
            # 同时支持GET和POST请求，优先从POST获取，其次从GET获取
            # 检查是否是JSON请求
            case_id = None
            
            # 记录请求信息用于调试
            print(f"download请求方法: {request.method}")
            print(f"request.GET: {request.GET}")
            
            # 在DRF中，使用request.data代替request.POST和request.body
            # 这样可以避免数据流被重复读取的问题
            print(f"request.data: {request.data}")
            
            # 从request.data获取case_id（自动处理表单和JSON数据）
            case_id = request.data.get('case_id')
            if case_id:
                print(f"从request.data获取case_id: {case_id}")
            
            # 不再单独处理JSON请求体和POST表单，因为request.data已经包含了这些数据
            # 如果需要兼容旧代码，可以从request.data中获取
            
            # 最后尝试从GET参数获取
            if not case_id:
                case_id = request.GET.get('case_id')
                print(f"从GET参数获取case_id: {case_id}")
            
            print(f"最终获取到的case_id: {case_id}")
            
            if not case_id:
                return Response({
                    'success': False,
                    'error': '缺少案例ID参数'
                }, status=400)
            
            # 查找案例
            try:
                case = CaseManagement.objects.get(original_id=case_id)
            except CaseManagement.DoesNotExist:
                return Response({
                    'success': False,
                    'error': '案例不存在'
                }, status=404)
            
            # 获取客户端信息
            user_agent = request.META.get('HTTP_USER_AGENT', '')
            ip_address = request.META.get('REMOTE_ADDR', '')
            
            # 添加日志，调试用户认证状态
            print(f"用户认证状态: {request.user.is_authenticated}")
            print(f"用户对象: {request.user}")
            print(f"用户用户名: {request.user.username}")
            print(f"认证后端: {request.auth}")
            print(f"请求头Authorization: {request.META.get('HTTP_AUTHORIZATION', '')}")
            
            # 临时解决方案：优先从请求参数或请求体获取用户名
            # 这样可以验证水印功能是否正常工作
            temp_username = request.GET.get('username') or request.data.get('username')
            if temp_username:
                username = temp_username
            else:
                # 获取当前用户的用户名
                username = request.user.username if request.user.is_authenticated else '匿名用户'
            
            print(f"最终使用的用户名: {username}")
            
            # 生成带水印的下载URL
            try:
                watermarked_download_url = case.get_download_watermarked_image_url(username)
            except Exception as e:
                watermarked_download_url = None
                
            # 检查案例是否有文件
            if not case.files_url:
                return Response({
                    'success': False,
                    'error': '该案例没有可下载的文件'
                }, status=400)
            
            # 如果水印URL生成失败，回退到原始URL
            if watermarked_download_url:
                download_url = watermarked_download_url
            else:
                # 确保获取的是URL字符串
                if hasattr(case.files_url, 'url'):
                    download_url = case.files_url.url
                elif hasattr(case.files_url, 'name'):
                    download_url = case.files_url.name
                else:
                    download_url = case.files_url
            
            # 如果是相对URL，需要转换为完整URL
            if download_url and isinstance(download_url, str):
                try:
                    if download_url.startswith('File/') or download_url.startswith('/Upload/File/'):
                        download_url = case.get_full_url(download_url)
                except Exception as e:
                    # 如果转换失败，尝试直接获取文件URL
                    if hasattr(case.files_url, 'url'):
                        download_url = case.files_url.url
                    elif hasattr(case.files_url, 'name'):
                        download_url = case.files_url.name
                    else:
                        download_url = case.files_url
            
            # 验证下载URL是否有效
            if not download_url:
                return Response({
                    'success': False,
                    'error': '无法生成有效的下载URL'
                }, status=500)
            
            # 确保返回的是字符串
            if not isinstance(download_url, str):
                download_url = str(download_url)
            
            # 记录下载
            # 生成唯一主键ID
            import uuid
            download_record_id = str(uuid.uuid4())
            
            download_record = DownloadRecord.objects.create(
                id=download_record_id,
                case_id=case.original_id,
                case_name=case.name,
                file_id=case.file_id,
                file_name=case.name,
                file_url=download_url,
                downloader=username,
                download_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                action=ACTION_DOWNLOAD  # 下载动作
            )
            
            # 更新下载计数
            case.download_count = (case.download_count or 0) + 1
            case.save(update_fields=['download_count'])
            
            # 返回下载信息
            return Response({
                'success': True,
                'download_id': download_record.id,
                'case_name': case.name,
                'download_url': download_url,
                'file_type': case.case_type,
                'download_count': case.download_count,
                'timestamp': download_record.download_time,
                'message': '下载成功'
            })
        
        # 默认处理案例列表请求
        elif action == 'cases':
            if request.method != 'GET':
                return Response({
                    'success': False,
                    'error': '只支持GET请求'
                }, status=405)
            
            # 获取分页参数
            page = int(request.GET.get('page', 1))
            page_size = int(request.GET.get('page_size', 6))

            # 获取搜索参数
            search_query = request.GET.get('search', '')

            # 获取业务板块筛选参数
            plate_param = request.GET.get('plate', '')

            # 获取标签筛选参数
            tags_param = request.GET.get('tags', '')

            # 获取项目筛选参数
            project_param = request.GET.get('project', '')
            

            
            # 记录标签筛选操作
            if tags_param:
                create_download_record(request, ACTION_FILTER_TAGS, tags=tags_param)

            # 构建查询集
            queryset = CaseManagement.objects.order_by('-create_time')

            # 如果有搜索关键词，添加模糊搜索条件
            if search_query:
                queryset = queryset.filter(name__icontains=search_query)

            # 如果有业务板块筛选条件，添加筛选
            if plate_param:
                # 支持多个业务板块ID筛选，用逗号分隔
                plate_ids = [pid.strip() for pid in plate_param.split(',') if pid.strip()]
                if plate_ids:
                    queryset = queryset.filter(related_plate__id__in=plate_ids)

            # 如果有标签筛选条件，添加筛选
            if tags_param:
                # 支持多个标签ID筛选，支持逗号和双竖线分隔
                if '||' in tags_param:
                    tag_ids = [tid.strip() for tid in tags_param.split('||') if tid.strip()]
                else:
                    tag_ids = [tid.strip() for tid in tags_param.split(',') if tid.strip()]
                
                if tag_ids:
                    # 标签存储在tag_ids字段中，用逗号分隔，所以需要使用contains查询
                    # 构建OR条件，包含任何一个标签ID即可
                    tag_query = Q()
                    for tag_id in tag_ids:
                        # 使用模糊匹配确保匹配整个标签ID（避免部分匹配）
                        tag_query |= Q(tag_ids__icontains=f',{tag_id},') | Q(tag_ids__startswith=f'{tag_id},') | Q(
                            tag_ids__endswith=f',{tag_id}') | Q(tag_ids=tag_id)
                    queryset = queryset.filter(tag_query)

            # 如果有项目筛选条件，添加筛选
            if project_param:
                # 支持项目编号筛选
                # 首先尝试通过 CaseManagement 表的 project_number 字段筛选
                queryset = queryset.filter(project_number__icontains=project_param)
                
                # 如果没有找到结果，尝试通过关联的 Project 表的项目编号筛选
                if not queryset.exists():
                    queryset = queryset.filter(related_project__project_number__icontains=project_param)

            # 计算总数
            total_cases = queryset.count()

            # 计算要跳过的记录数
            offset = (page - 1) * page_size

            # 获取分页数据
            recent_cases = list(queryset[offset:offset + page_size])

            # 为每个案例添加处理后的案例名称
            for case in recent_cases:
                case.generated_case_name = case.generate_case_name()

            case_serializer = CaseListSerializer(recent_cases, many=True)

            all_tags = TagManagement.objects.all()
            all_business = BusinessSection.objects.all()
            tag_serializer = TagSerializer(all_tags, many=True)
            business_serializer = BusinessSectionSerializer(all_business, many=True)
            prompt_title_serializer = PromptTitleSerializer(PromptTitle.objects.all(), many=True)


            response_data = {
                'success': True,
                'total_cases': total_cases,
                'all_business': business_serializer.data,
                'all_tags': tag_serializer.data,
                'message': f'API工作正常，共 {total_cases} 个案例',
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'returned_cases': len(case_serializer.data),
                'page': page,
                'page_size': page_size,
                'tags_param': tags_param,
                'cases': case_serializer.data,
                'prompt_titles': prompt_title_serializer.data
            }

            return Response(response_data)
        
        # 处理未知操作
        else:
            return Response({
                'success': False,
                'error': '未知的操作类型',
                'message': f'不支持的操作类型：{action}'
            }, status=400)

    except Exception as e:
        import traceback
        traceback.print_exc()
        # 即使出错，也返回一个基本响应，但包含错误信息
        return Response({
            'success': False,
            'error': str(e),
            'message': '操作失败',
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }, status=500)


@require_http_methods(["GET"])
def home_data_fallback(request):
    """备用首页API（不使用DRF）"""

    # 获取数据
    total_cases = CaseManagement.objects.count()
    # ... 其他数据获取逻辑

    data = {
        'success': True,
        'stats': {
            'total_cases': total_cases,
            'total_projects': Project.objects.count(),
            'total_tags': TagManagement.objects.count(),
        },
        # ... 其他数据
    }

    # 手动创建JSON响应
    from django.http import HttpResponse
    response = HttpResponse(
        json.dumps(data, ensure_ascii=False, default=str),
        content_type='application/json; charset=utf-8'
    )

    # 添加CORS头
    response['Access-Control-Allow-Origin'] = '*'
    response['Access-Control-Allow-Methods'] = 'GET, OPTIONS'
    response['Access-Control-Allow-Headers'] = 'Content-Type'

    return response


class SearchView(generics.ListAPIView):
    """搜索接口"""
    serializer_class = CaseListSerializer
    pagination_class = MobilePagination
    authentication_classes = [MobileTokenAuthentication]
    permission_classes = [IsAuthenticatedOrReadOnlyForMobile]

    def get_queryset(self):
        queryset = CaseManagement.objects.all()

        keyword = self.request.query_params.get('q', '')
        if keyword:
            # 多字段搜索
            queryset = queryset.filter(
                Q(name__icontains=keyword) |
                Q(detail__icontains=keyword) |
                Q(tag_name__icontains=keyword) |
                Q(project_name__icontains=keyword)
            )

        # 可选：按标签过滤
        tag_ids = self.request.query_params.get('tag_ids')
        if tag_ids:
            tag_id_list = [tid.strip() for tid in tag_ids.split(',') if tid.strip()]
            if tag_id_list:
                q_objects = Q()
                for tag_id in tag_id_list:
                    q_objects |= Q(tag_ids__contains=tag_id)
                queryset = queryset.filter(q_objects)

        return queryset.order_by('-create_time')

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())

        # 添加处理后的案例名称
        for case in queryset:
            case.generated_case_name = case.generate_case_name()

        # 获取标签建议
        keyword = request.query_params.get('q', '')
        tag_suggestions = []
        if keyword:
            tag_suggestions = TagManagement.objects.filter(
                tag_name__icontains=keyword
            ).values('id', 'tag_name')[:5]

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response({
                'results': serializer.data,
                'tag_suggestions': tag_suggestions,
                'keyword': keyword
            })

        serializer = self.get_serializer(queryset, many=True)
        return Response({
            'success': True,
            'results': serializer.data,
            'tag_suggestions': tag_suggestions,
            'keyword': keyword
        })


# -----------专门的登录-----------
# 添加CSRF保护的Session认证
class CsrfExemptSessionAuthentication(SessionAuthentication):
    def enforce_csrf(self, request):
        return  # 禁用CSRF检查


@api_view(['GET'])
@permission_classes([AllowAny])
@authentication_classes([CsrfExemptSessionAuthentication])
@ensure_csrf_cookie
def get_csrf_token(request):
    """获取CSRF Token（用于前端登录）"""
    return Response({
        'success': True,
        'csrfToken': get_token(request)
    })


@api_view(['POST'])
@permission_classes([AllowAny])
@authentication_classes([CsrfExemptSessionAuthentication])
def wagtail_login(request):
    """Wagtail后台登录接口（使用Session认证）"""
    try:
        data = json.loads(request.body) if request.body else {}
    except:
        data = request.POST

    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return Response({
            'success': False,
            'error': '用户名和密码不能为空'
        }, status=400)

    # 验证用户
    user = authenticate(request, username=username, password=password)

    if user is not None:
        if user.is_active:
            # Django登录
            django_login(request, user)

            # 检查是否有Wagtail管理员权限
            is_admin = user.is_staff or user.is_superuser

            return Response({
                'success': True,
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'firstName': user.first_name,
                    'lastName': user.last_name,
                    'isAdmin': is_admin,
                    'isSuperuser': user.is_superuser,
                    'isStaff': user.is_staff,
                },
                'message': '登录成功',
                'redirectUrl': '/admin/'  # 登录后重定向到管理后台
            })
        else:
            return Response({
                'success': False,
                'error': '用户账户已禁用'
            }, status=403)
    else:
        return Response({
            'success': False,
            'error': '用户名或密码错误'
        }, status=401)


@api_view(['POST'])
@authentication_classes([CsrfExemptSessionAuthentication])
def wagtail_logout(request):
    """Wagtail后台注销接口"""
    django_logout(request)
    return Response({
        'success': True,
        'message': '已成功注销'
    })


@api_view(['GET'])
@authentication_classes([MobileTokenAuthentication, SessionAuthentication])
@permission_classes([AllowAny])
def check_login_status(request):
    """检查登录状态"""
    if request.user.is_authenticated:
        user = request.user
        return Response({
            'success': True,
            'isLoggedIn': True,
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'firstName': user.first_name,
                'lastName': user.last_name,
                'isSuperuser': user.is_superuser,
                'isStaff': user.is_staff,
            }
        })
    else:
        return Response({
            'success': True,
            'isLoggedIn': False,
            'user': None
        })
    # -----------------------------------------------


# caseManager/api/views.py 中添加

from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.contrib.auth.decorators import login_required

@require_GET
def test_session(request):
    """测试会话是否正常工作"""
    session_id = request.session.session_key
    user_authenticated = request.user.is_authenticated
    username = request.user.username if user_authenticated else '匿名用户'
    
    return JsonResponse({
        'session_id': session_id,
        'user_authenticated': user_authenticated,
        'username': username,
        'cookies': dict(request.COOKIES)
    })

@login_required
@require_GET
def test_login_required(request):
    """测试登录要求的视图是否正常工作"""
    return JsonResponse({
        'success': True,
        'username': request.user.username,
        'message': '登录成功，会话正常'
    })


@require_GET
def debug_routes(request):
    """显示所有可用的API路由"""
    from django.urls import get_resolver

    routes = []
    resolver = get_resolver()

    # 遍历所有URL模式
    for pattern in resolver.url_patterns:
        if hasattr(pattern, 'pattern'):
            routes.append({
                'pattern': str(pattern.pattern),
                'name': getattr(pattern, 'name', 'No Name'),
                'callback': str(pattern.callback) if hasattr(pattern, 'callback') else 'Unknown'
            })

    return JsonResponse({
        'success': True,
        'routes': routes,
        'current_path': request.path,
        'available_endpoints': [
            '/api/csrf/',
            '/api/login/',
            '/api/logout/',
            '/api/status/',
            '/api/home/',
            '/api/test/',
        ]
    })
