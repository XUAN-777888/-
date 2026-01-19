# caseManager/management/commands/create_test_data.py
import os
import sys
import django
from django.core.management.base import BaseCommand
from caseManager.models import Project, FileManagement, BusinessSection
import uuid
from datetime import datetime


class Command(BaseCommand):
    help = '创建测试数据用于文件管理页面'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('开始创建测试数据...'))

        # 检查是否已有项目
        project_count = Project.objects.count()
        if project_count > 0:
            self.stdout.write(self.style.WARNING(f'数据库中已有 {project_count} 个项目，跳过创建。'))
            return

        # 创建业务板块
        business_section, created = BusinessSection.objects.get_or_create(
            id="test_business_001",
            defaults={
                'business_name': '测试业务板块',
                'parent_id': '',
                'sort': 1,
                'short': '测试'
            }
        )

        # 创建测试项目
        projects_data = [
            {
                'id': str(uuid.uuid4())[:20],
                'project_name': '大型LED显示屏项目',
                'project_number': 'PROJ-2023-001',
                'project_type': 'LED显示屏',
                'plate': '户外显示'
            },
            {
                'id': str(uuid.uuid4())[:20],
                'project_name': '室内会议室改造',
                'project_number': 'PROJ-2023-002',
                'project_type': '会议室系统',
                'plate': '室内显示'
            },
            {
                'id': str(uuid.uuid4())[:20],
                'project_name': '智慧城市展示项目',
                'project_number': 'PROJ-2023-003',
                'project_type': '智慧城市',
                'plate': '综合解决方案'
            },
            {
                'id': str(uuid.uuid4())[:20],
                'project_name': '学校多媒体教室',
                'project_number': 'PROJ-2023-004',
                'project_type': '教育设备',
                'plate': '教育行业'
            },
            {
                'id': str(uuid.uuid4())[:20],
                'project_name': '医院信息发布系统',
                'project_number': 'PROJ-2023-005',
                'project_type': '医疗系统',
                'plate': '医疗行业'
            }
        ]

        created_projects = []
        for project_data in projects_data:
            project = Project.objects.create(
                id=project_data['id'],
                project_name=project_data['project_name'],
                project_number=project_data['project_number'],
                project_type=project_data['project_type'],
                plate=project_data['plate'],
                project_date=datetime.now().strftime('%Y-%m-%d'),
                create_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                update_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                case_count=0
            )
            created_projects.append(project)
            self.stdout.write(f"创建项目: {project.project_name}")

        # 创建测试文件
        file_types = ['jpg', 'png', 'pdf', 'docx', 'zip']
        file_sizes = ['1.2MB', '2.5MB', '3.8MB', '0.8MB', '5.2MB']

        for i in range(15):
            project = created_projects[i % len(created_projects)]
            file_type = file_types[i % len(file_types)]

            file = FileManagement.objects.create(
                id=str(uuid.uuid4())[:20],
                file_name=f'项目文件_{project.project_name}_{i + 1}.{file_type}',
                file_url=f'/media/files/project_{project.id}/file_{i + 1}.{file_type}',
                file_type=file_type.upper(),
                file_size=file_sizes[i % len(file_sizes)],
                upload_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                print_type=1,
                related_project=project
            )
            self.stdout.write(f"创建文件: {file.file_name}")

        self.stdout.write(self.style.SUCCESS(f'测试数据创建完成！'))
        self.stdout.write(self.style.SUCCESS(f'创建了 {len(created_projects)} 个项目'))
        self.stdout.write(self.style.SUCCESS(f'创建了 15 个文件'))
