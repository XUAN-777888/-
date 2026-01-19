def case_material_tabs(request):
    """为所有案例素材管理页面添加标签页数据"""
    tabs = [
        {'name': '案例管理', 'url': '/admin/snippets/caseManager/casemanagement/', 'is_active': False},
        {'name': '项目管理', 'url': '/admin/snippets/caseManager/project/', 'is_active': False},
        {'name': '下载记录', 'url': '/admin/snippets/caseManager/downloadrecord/', 'is_active': False},
        {'name': '下载记录统计', 'url': '/admin/caseManager/downloadrecord-stats/', 'is_active': False},
        {'name': '文件管理', 'url': '/admin/snippets/caseManager/filemanagement/', 'is_active': False},
        {'name': '业务模块', 'url': '/admin/snippets/caseManager/businesssection/', 'is_active': False},
        {'name': '标签管理', 'url': '/admin/snippets/caseManager/tagmanagement/', 'is_active': False},
        {'name': '提示标题', 'url': '/admin/snippets/caseManager/prompttitle/', 'is_active': False},
    ]

    # 设置当前激活的标签页
    current_path = request.path
    for tab in tabs:
        if tab['url'] in current_path:
            tab['is_active'] = True
            break

    return {'case_material_tabs': tabs}
