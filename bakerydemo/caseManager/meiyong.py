# # @login_required
# # @require_GET
# # @csrf_exempt
# # def get_tags_api(request):
# #     """获取标签数据的API接口 - 支持三级标签结构"""
# #     try:
# #         model_type = request.GET.get('model', 'casemanagement')
# #         object_id = request.GET.get('object_id')
# #
# #         print(f"[API] 请求: model={model_type}, object_id={object_id}")
# #
# #         # 获取当前已选中的标签
# #         selected_tags = []
# #         if object_id:
# #             try:
# #                 if model_type == 'casemanagement':
# #                     case = CaseManagement.objects.filter(original_id=object_id).first()
# #                     if case and case.tag_ids:
# #                         selected_tag_ids = [tid.strip() for tid in case.tag_ids.split(',') if tid.strip()]
# #                         print(f"[API] 案例已选标签ID: {selected_tag_ids}")
# #                         if selected_tag_ids:
# #                             selected_tags_queryset = TagManagement.objects.filter(id__in=selected_tag_ids)
# #                             selected_tags = [
# #                                 {'id': str(tag.id), 'name': tag.tag_name}
# #                                 for tag in selected_tags_queryset
# #                             ]
# #                 elif model_type == 'project':
# #                     project = Project.objects.filter(id=object_id).first()
# #                     if project and project.tag_ids:
# #                         selected_tag_ids = [tid.strip() for tid in project.tag_ids.split(',') if tid.strip()]
# #                         print(f"[API] 项目已选标签ID: {selected_tag_ids}")
# #                         if selected_tag_ids:
# #                             selected_tags_queryset = TagManagement.objects.filter(id__in=selected_tag_ids)
# #                             selected_tags = [
# #                                 {'id': str(tag.id), 'name': tag.tag_name}
# #                                 for tag in selected_tags_queryset
# #                             ]
# #             except Exception as e:
# #                 print(f"[API] 获取已选标签时出错: {e}")
# #
# #         # 获取所有启用的标签
# #         all_tags = TagManagement.objects.all()
# #         print(f"[API] 所有启用的标签数量: {all_tags.count()}")
# #
# #         # 构建标签字典
# #         tags_dict = {}
# #         for tag in all_tags:
# #             tags_dict[str(tag.id)] = {
# #                 'id': str(tag.id),
# #                 'name': tag.tag_name,
# #                 'parent_id': tag.parent_id or '',
# #                 'plate': tag.plate or '',
# #                 'sort': tag.sort,
# #                 'has_children': TagManagement.objects.filter(parent_id=tag.id).exists(),
# #                 'tag_level': tag.tag_level,
# #                 'original_tag': tag  # 保留原始对象以便后续使用
# #             }
# #
# #         print(f"[API] 构建的标签字典大小: {len(tags_dict)}")
# #
# #         # 找出所有顶级标签（parent_id为0、空或null）
# #         top_level_tags = []
# #         for tag_id, tag_data in tags_dict.items():
# #             parent_id = tag_data['parent_id']
# #             if parent_id in ['0', '', None]:
# #                 top_level_tags.append(tag_data)
# #
# #         print(f"[API] 顶级标签数量: {len(top_level_tags)}")
# #
# #         # 按三级结构构建分组
# #         groups = []
# #
# #         for top_tag in top_level_tags:
# #             # 获取该顶级标签的直接子标签（二级标签）
# #             level2_tags = []
# #             for tag_id, tag_data in tags_dict.items():
# #                 if tag_data['parent_id'] == top_tag['id']:
# #                     level2_tags.append(tag_data)
# #
# #             # 按sort排序
# #             level2_tags.sort(key=lambda x: x['sort'])
# #
# #             if not level2_tags:
# #                 # 如果没有二级标签，检查顶级标签本身是否有孙子标签（直接三级标签）
# #                 # 这种情况较少见，但为了完整性还是处理
# #                 level3_tags = []
# #                 for tag_id, tag_data in tags_dict.items():
# #                     # 查找parent_id在level2_tags中的标签
# #                     parent_in_level2 = any(tag_data['parent_id'] == level2_tag['id'] for level2_tag in level2_tags)
# #                     if parent_in_level2:
# #                         level3_tags.append(tag_data)
# #
# #                 if level3_tags:
# #                     level3_tags.sort(key=lambda x: x['sort'])
# #                     groups.append({
# #                         'name': top_tag['name'],
# #                         'level': 1,
# #                         'has_children': True,
# #                         'children': [{
# #                             'name': '其他',
# #                             'level': 2,
# #                             'tags': level3_tags
# #                         }]
# #                     })
# #             else:
# #                 # 有二级标签，构建二级和三级结构
# #                 level2_groups = []
# #
# #                 for level2_tag in level2_tags:
# #                     # 获取该二级标签的子标签（三级标签）
# #                     level3_tags = []
# #                     for tag_id, tag_data in tags_dict.items():
# #                         if tag_data['parent_id'] == level2_tag['id']:
# #                             level3_tags.append(tag_data)
# #
# #                     level3_tags.sort(key=lambda x: x['sort'])
# #
# #                     # 检查二级标签是否也有子标签（如果has_children为True但level3_tags为空，可能是有更深的层级）
# #                     if level2_tag['has_children'] and not level3_tags:
# #                         # 查找更深层级的标签
# #                         deeper_tags = []
# #                         for tag_id, tag_data in tags_dict.items():
# #                             # 递归查找所有后代
# #                             current_parent = tag_data['parent_id']
# #                             while current_parent and current_parent != '' and current_parent != '0':
# #                                 if current_parent == level2_tag['id']:
# #                                     deeper_tags.append(tag_data)
# #                                     break
# #                                 if current_parent in tags_dict:
# #                                     current_parent = tags_dict[current_parent]['parent_id']
# #                                 else:
# #                                     break
# #
# #                         if deeper_tags:
# #                             deeper_tags.sort(key=lambda x: x['sort'])
# #                             level3_tags = deeper_tags
# #
# #                     level2_groups.append({
# #                         'name': level2_tag['name'],
# #                         'level': 2,
# #                         'has_children': len(level3_tags) > 0,
# #                         'tags': level3_tags
# #                     })
# #
# #                 groups.append({
# #                     'name': top_tag['name'],
# #                     'level': 1,
# #                     'has_children': True,
# #                     'children': level2_groups
# #                 })
# #
# #         # 处理没有父级的标签（孤儿标签）
# #         orphan_tags = []
# #         for tag_id, tag_data in tags_dict.items():
# #             # 检查是否已经在分组中
# #             found = False
# #             for group in groups:
# #                 # 检查顶级标签
# #                 if tag_data['id'] == group.get('id'):
# #                     found = True
# #                     break
# #                 # 检查二级标签
# #                 for child in group.get('children', []):
# #                     if tag_data['id'] == child.get('id'):
# #                         found = True
# #                         break
# #                     # 检查三级标签
# #                     for tag in child.get('tags', []):
# #                         if tag_data['id'] == tag.get('id'):
# #                             found = True
# #                             break
# #                     if found:
# #                         break
# #                 if found:
# #                     break
# #
# #             if not found:
# #                 orphan_tags.append(tag_data)
# #
# #         if orphan_tags:
# #             orphan_tags.sort(key=lambda x: x['sort'])
# #             groups.append({
# #                 'name': '其他标签',
# #                 'level': 1,
# #                 'has_children': True,
# #                 'children': [{
# #                     'name': '未分类',
# #                     'level': 2,
# #                     'tags': orphan_tags
# #                 }]
# #             })
# #
# #         # 计算总标签数
# #         total_tags = 0
# #         for group in groups:
# #             for child in group.get('children', []):
# #                 total_tags += len(child.get('tags', []))
# #
# #         print(f"[API] 最终分组数: {len(groups)}, 总标签数: {total_tags}")
# #
# #         # 构建响应数据
# #         response_data = {
# #             'success': True,
# #             'model': model_type,
# #             'selected_tags': selected_tags,
# #             'groups': groups,
# #             'total_tags': total_tags
# #         }
# #
# #         return JsonResponse(response_data)
# #
# #     except Exception as e:
# #         print(f"[API] 错误: {str(e)}")
# #         import traceback
# #         traceback.print_exc()
# #
# #         return JsonResponse({
# #             'success': False,
# #             'error': str(e),
# #             'groups': [],
# #             'selected_tags': []
# #         }, status=500)
#
#
#
#
# #好用的没有三级标签的
# @login_required
# @require_GET
# @csrf_exempt
# def get_tags_api(request):
#     """获取标签数据的API接口 - 获取所有标签并正确分组"""
#     try:
#         model_type = request.GET.get('model', 'casemanagement')
#         object_id = request.GET.get('object_id')
#
#         print(f"[API] 请求: model={model_type}, object_id={object_id}")
#
#         # 获取当前已选中的标签（如果是编辑页面）
#         selected_tags = []
#         if object_id:
#             try:
#                 if model_type == 'casemanagement':
#                     case = CaseManagement.objects.filter(original_id=object_id).first()
#                     if case and case.tag_ids:
#                         selected_tag_ids = [tid.strip() for tid in case.tag_ids.split(',') if tid.strip()]
#                         print(f"[API] 案例已选标签ID: {selected_tag_ids}")
#                         if selected_tag_ids:
#                             selected_tags_queryset = TagManagement.objects.filter(
#                                 id__in=selected_tag_ids
#                             )
#                             selected_tags = [
#                                 {'id': str(tag.id), 'name': tag.tag_name}
#                                 for tag in selected_tags_queryset
#                             ]
#                 elif model_type == 'project':
#                     project = Project.objects.filter(id=object_id).first()
#                     if project and project.tag_ids:
#                         selected_tag_ids = [tid.strip() for tid in project.tag_ids.split(',') if tid.strip()]
#                         print(f"[API] 项目已选标签ID: {selected_tag_ids}")
#                         if selected_tag_ids:
#                             selected_tags_queryset = TagManagement.objects.filter(
#                                 id__in=selected_tag_ids
#                             )
#                             selected_tags = [
#                                 {'id': str(tag.id), 'name': tag.tag_name}
#                                 for tag in selected_tags_queryset
#                             ]
#             except Exception as e:
#                 print(f"[API] 获取已选标签时出错: {e}")
#
#         # 获取所有启用的标签
#         all_tags = TagManagement.objects.all()
#         print(f"[API] 所有启用的标签数量: {all_tags.count()}")
#
#         # 调试：查看所有标签
#         print("[API] 所有启用标签:")
#         for tag in all_tags:
#             print(f"  ID: {tag.id}, 名称: {tag.tag_name}, 父级ID: {tag.parent_id}, 板块: {tag.plate}")
#
#         # 方法：创建一个标签字典，便于查找
#         tags_dict = {str(tag.id): tag for tag in all_tags}
#
#         # 找出所有可能的顶级标签（parent_id为0、空或null的）
#         top_level_tag_ids = set()
#
#         for tag in all_tags:
#             parent_id = tag.parent_id
#             # 检查是否为顶级标签
#             if parent_id in ['0', '', None]:
#                 top_level_tag_ids.add(str(tag.id))
#             # 检查父级标签是否存在
#             elif parent_id and str(parent_id) in tags_dict:
#                 # 父级存在，继续检查父级的父级
#                 pass
#             else:
#                 # 父级不存在或不是启用的标签，那么这个标签可能是顶级标签
#                 top_level_tag_ids.add(str(tag.id))
#
#         print(f"[API] 可能的顶级标签ID: {top_level_tag_ids}")
#
#         # 获取这些顶级标签对象
#         top_level_tags = [tags_dict[tag_id] for tag_id in top_level_tag_ids if tag_id in tags_dict]
#         top_level_tags.sort(key=lambda x: (x.sort, x.tag_name))
#
#         print(f"[API] 顶级标签数量: {len(top_level_tags)}")
#         for tag in top_level_tags:
#             print(f"  顶级标签: {tag.tag_name} (ID: {tag.id})")
#
#         groups = []
#
#         # 为每个顶级标签创建分组
#         for top_tag in top_level_tags:
#             # 获取该顶级标签下的所有直接子标签
#             child_tags = []
#             for tag in all_tags:
#                 if tag.parent_id == top_tag.id:
#                     child_tags.append(tag)
#
#             # 按排序字段排序
#             child_tags.sort(key=lambda x: (x.sort, x.tag_name))
#
#             if child_tags:
#                 tag_list = [{
#                     'id': str(tag.id),
#                     'name': tag.tag_name,
#                     'plate': tag.plate or '',
#                     'sort': tag.sort
#                 } for tag in child_tags]
#
#                 groups.append({
#                     'name': top_tag.tag_name,
#                     'plate': top_tag.plate or '',
#                     'tags': tag_list
#                 })
#
#                 print(f"[API] 顶级标签 '{top_tag.tag_name}' 下的子标签数量: {len(tag_list)}")
#                 for child in tag_list[:10]:
#                     print(f"      - {child['name']} (ID: {child['id']})")
#                 if len(tag_list) > 10:
#                     print(f"      ... 还有 {len(tag_list) - 10} 个标签")
#
#         # 如果没有分组，尝试其他分组方式
#         if not groups:
#             print("[API] 没有按顶级标签找到分组，尝试按板块分组")
#
#             # 按板块分组
#             plate_groups = {}
#             for tag in all_tags:
#                 plate = tag.plate or '未分类'
#                 if plate not in plate_groups:
#                     plate_groups[plate] = []
#                 plate_groups[plate].append({
#                     'id': str(tag.id),
#                     'name': tag.tag_name,
#                     'plate': tag.plate or '',
#                     'sort': tag.sort
#                 })
#
#             for plate, tags in plate_groups.items():
#                 if tags:
#                     groups.append({
#                         'name': plate,
#                         'plate': plate,
#                         'tags': tags
#                     })
#                     print(f"[API] 板块 '{plate}' 下的标签数量: {len(tags)}")
#
#         # 如果还是没有分组，将所有标签放在一个分组中
#         if not groups:
#             print("[API] 仍然没有分组，创建'所有标签'分组")
#
#             all_tag_list = [{
#                 'id': str(tag.id),
#                 'name': tag.tag_name,
#                 'plate': tag.plate or '',
#                 'sort': tag.sort
#             } for tag in all_tags]
#
#             all_tag_list.sort(key=lambda x: (x['sort'], x['name']))
#
#             groups.append({
#                 'name': '所有标签',
#                 'plate': '',
#                 'tags': all_tag_list
#             })
#             print(f"[API] '所有标签'分组中的标签数量: {len(all_tag_list)}")
#
#         total_tags = sum(len(group['tags']) for group in groups)
#         print(f"[API] 最终分组数: {len(groups)}, 总标签数: {total_tags}")
#
#         # 验证：确保所有启用的标签都被包含
#         included_ids = set()
#         for group in groups:
#             for tag in group['tags']:
#                 included_ids.add(tag['id'])
#
#         all_tag_ids = set(str(tag.id) for tag in all_tags)
#
#         missing_ids = all_tag_ids - included_ids
#         if missing_ids:
#             print(f"[API] 警告: 有 {len(missing_ids)} 个标签未被包含!")
#             for tag_id in missing_ids:
#                 tag = tags_dict.get(tag_id)
#                 if tag:
#                     print(f"  未包含: ID: {tag.id}, 名称: {tag.tag_name}, 父级: {tag.parent_id}")
#         else:
#             print("[API] 所有标签都已被包含")
#
#         # 构建响应数据
#         response_data = {
#             'success': True,
#             'model': model_type,
#             'selected_tags': selected_tags,
#             'groups': groups,
#             'total_tags': total_tags
#         }
#
#         return JsonResponse(response_data)
#
#     except Exception as e:
#         print(f"[API] 错误: {str(e)}")
#         import traceback
#         traceback.print_exc()
#
#         return JsonResponse({
#             'success': False,
#             'error': str(e),
#             'groups': [],
#             'selected_tags': []
#         }, status=500)
#
#
# @hooks.register('insert_global_admin_css')
# def add_horizontal_tag_css():
#     css = """
#     <style>
#     /* 横向标签过滤器整体样式 */
#     #horizontal-tag-filter {
#         background: #fff;
#         border: 1px solid #e6e6e6;
#         border-radius: 8px;
#         padding: 20px;
#         margin-bottom: 30px;
#         box-shadow: 0 2px 8px rgba(0,0,0,0.05);
#     }
#
#     #horizontal-tag-filter h3 {
#         margin: 0 0 20px 0;
#         font-size: 16px;
#         font-weight: 600;
#         color: #333;
#         padding-bottom: 12px;
#         border-bottom: 1px solid #f0f0f0;
#     }
#
#     /* 已选标签区域样式 */
#     .selected-tags-area {
#         margin-bottom: 25px;
#         padding-bottom: 20px;
#         border-bottom: 1px solid #f0f0f0;
#     }
#
#     .selected-tags-header {
#         display: flex;
#         justify-content: space-between;
#         align-items: center;
#         margin-bottom: 15px;
#     }
#
#     .selected-tags-header h4 {
#         margin: 0;
#         font-size: 14px;
#         font-weight: 600;
#         color: #666;
#     }
#
#     .clear-selected-btn {
#         background: none;
#         border: none;
#         color: #ff4d4f;
#         font-size: 12px;
#         cursor: pointer;
#         padding: 4px 8px;
#         border-radius: 3px;
#         transition: all 0.2s;
#     }
#
#     .clear-selected-btn:hover {
#         background: #fff2f0;
#     }
#
#     .selected-tags-container {
#         display: flex;
#         flex-wrap: wrap;
#         gap: 10px;
#         min-height: 40px;
#         background: #fafafa;
#         padding: 15px;
#         border-radius: 6px;
#         border: 1px solid #f0f0f0;
#     }
#
#     .selected-tag {
#         display: inline-flex;
#         align-items: center;
#         padding: 6px 12px;
#         background: #007d7e;
#         color: white;
#         border-radius: 4px;
#         font-size: 12px;
#         line-height: 1;
#         animation: fadeIn 0.3s;
#     }
#
#     @keyframes fadeIn {
#         from { opacity: 0; transform: translateY(-5px); }
#         to { opacity: 1; transform: translateY(0); }
#     }
#
#     .selected-tag .tag-remove {
#         margin-left: 6px;
#         cursor: pointer;
#         font-size: 14px;
#         line-height: 1;
#         padding: 0 2px;
#         border-radius: 2px;
#         transition: background 0.2s;
#     }
#
#     .selected-tag .tag-remove:hover {
#         background: rgba(255,255,255,0.2);
#     }
#
#     .no-selected-tags {
#         color: #999;
#         font-size: 13px;
#         font-style: italic;
#     }
#
#     /* 三级标签结构样式 */
#     .three-level-tag-group {
#         transition: all 0.3s ease;
#     }
#
#     .three-level-tag-group:hover {
#         box-shadow: 0 4px 12px rgba(0,0,0,0.08);
#     }
#
#     .top-level-header {
#         position: relative;
#         padding-left: 15px;
#     }
#
#     .top-level-header::before {
#         content: '';
#         position: absolute;
#         left: 0;
#         top: 50%;
#         transform: translateY(-50%);
#         width: 4px;
#         height: 16px;
#         background: #007d7e;
#         border-radius: 2px;
#     }
#
#     .level2-header {
#         position: relative;
#         padding-left: 12px;
#         font-weight: 500;
#     }
#
#     .level2-header::before {
#         content: '';
#         position: absolute;
#         left: 0;
#         top: 50%;
#         transform: translateY(-50%);
#         width: 3px;
#         height: 14px;
#         background: #40a9ff;
#         border-radius: 1px;
#     }
#
#     /* 标签按钮样式 */
#     .horizontal-tag {
#         display: inline-flex;
#         align-items: center;
#         justify-content: center;
#         padding: 8px 16px;
#         background: white;
#         border: 1px solid #d9d9d9;
#         border-radius: 4px;
#         cursor: pointer;
#         transition: all 0.3s cubic-bezier(0.645, 0.045, 0.355, 1);
#         font-size: 13px;
#         color: #333;
#         user-select: none;
#         line-height: 1;
#         height: 32px;
#         box-sizing: border-box;
#         white-space: nowrap;
#     }
#
#     .horizontal-tag:hover {
#         color: #007d7e;
#         border-color: #007d7e;
#         transform: translateY(-1px);
#         box-shadow: 0 2px 8px rgba(0, 125, 126, 0.2);
#     }
#
#     .horizontal-tag.selected {
#         background: #007d7e;
#         color: white;
#         border-color: #007d7e;
#         box-shadow: 0 2px 8px rgba(0, 125, 126, 0.3);
#     }
#
#     .horizontal-tag.selected:hover {
#         background: #009999;
#         border-color: #009999;
#         box-shadow: 0 2px 12px rgba(0, 125, 126, 0.4);
#     }
#
#     /* 加载状态 */
#     .loading-indicator {
#         display: inline-block;
#         width: 16px;
#         height: 16px;
#         border: 2px solid #f3f3f3;
#         border-top: 2px solid #007d7e;
#         border-radius: 50%;
#         animation: spin 1s linear infinite;
#         margin-right: 8px;
#     }
#
#     @keyframes spin {
#         0% { transform: rotate(0deg); }
#         100% { transform: rotate(360deg); }
#     }
#
#     /* 空状态 */
#     .no-tags-message {
#         color: #999;
#         font-style: italic;
#         padding: 20px;
#         text-align: center;
#         background: #fafafa;
#         border-radius: 6px;
#         width: 100%;
#     }
#
#     /* 错误状态 */
#     .error-message {
#         background: #fff2f0;
#         border: 1px solid #ffccc7;
#         color: #ff4d4f;
#         padding: 15px;
#         border-radius: 6px;
#         margin: 10px 0;
#     }
#
#     .error-message pre {
#         background: white;
#         padding: 10px;
#         border-radius: 4px;
#         overflow: auto;
#         font-size: 12px;
#         margin-top: 10px;
#     }
#
#     /* 响应式设计 */
#     @media (max-width: 768px) {
#         .level3-tags-container {
#             gap: 8px !important;
#         }
#
#         .horizontal-tag {
#             padding: 6px 12px;
#             font-size: 12px;
#             height: 28px;
#         }
#
#         .three-level-content {
#             padding: 15px !important;
#         }
#     }
#     </style>
#     """
#     return css
#
#
# @hooks.register('insert_global_admin_js')
# def add_horizontal_tag_filter():
#     js_code = """
#     <script>
#     console.log('=== 开始加载横向标签过滤器脚本 ===');
#
#     // 获取 CSRF token
#     function getCookie(name) {
#         let cookieValue = null;
#         if (document.cookie && document.cookie !== '') {
#             const cookies = document.cookie.split(';');
#             for (let i = 0; i < cookies.length; i++) {
#                 const cookie = cookies[i].trim();
#                 if (cookie.substring(0, name.length + 1) === (name + '=')) {
#                     cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
#                     break;
#                 }
#             }
#         }
#         return cookieValue;
#     }
#
#     const csrftoken = getCookie('csrftoken');
#
#     // 定义全局变量和函数
#     window.TagFilter = {
#         tagIdsField: null,
#         tagNameField: null,
#         selectedTags: new Map(), // 使用Map存储已选标签，key为tagId
#
#         // 初始化
#         init: function(tagIdsField, tagNameField) {
#             this.tagIdsField = tagIdsField;
#             this.tagNameField = tagNameField;
#
#             // 从字段值初始化已选标签
#             this.loadSelectedTagsFromFields();
#         },
#
#         // 从字段值加载已选标签
#         loadSelectedTagsFromFields: function() {
#             const tagIds = this.tagIdsField.value ? this.tagIdsField.value.split(',').map(id => id.trim()) : [];
#             const tagNames = this.tagNameField.value ? this.tagNameField.value.split(',').map(name => name.trim()) : [];
#
#             this.selectedTags.clear();
#
#             for (let i = 0; i < tagIds.length; i++) {
#                 if (tagIds[i] && tagNames[i]) {
#                     this.selectedTags.set(tagIds[i], {
#                         id: tagIds[i],
#                         name: tagNames[i]
#                     });
#                 }
#             }
#
#             console.log('从字段加载的已选标签:', Array.from(this.selectedTags.values()));
#         },
#
#         // 添加标签
#         addTag: function(tagId, tagName) {
#             if (!tagId || !tagName) return;
#
#             this.selectedTags.set(tagId, {
#                 id: tagId,
#                 name: tagName
#             });
#
#             this.updateFields();
#             this.updateSelectedTagsUI();
#         },
#
#         // 移除标签
#         removeTag: function(tagId) {
#             this.selectedTags.delete(tagId);
#             this.updateFields();
#             this.updateSelectedTagsUI();
#             this.updateTagButtons();
#         },
#
#         // 清空所有已选标签
#         clearAllTags: function() {
#             this.selectedTags.clear();
#             this.updateFields();
#             this.updateSelectedTagsUI();
#             this.updateTagButtons();
#         },
#
#         // 更新隐藏字段
#         updateFields: function() {
#             const tagIds = Array.from(this.selectedTags.keys());
#             const tagNames = Array.from(this.selectedTags.values()).map(tag => tag.name);
#
#             this.tagIdsField.value = tagIds.join(', ');
#             this.tagNameField.value = tagNames.join(', ');
#
#             // 触发输入事件
#             this.tagIdsField.dispatchEvent(new Event('input', { bubbles: true }));
#             this.tagNameField.dispatchEvent(new Event('input', { bubbles: true }));
#
#             console.log('更新字段 - 标签ID:', tagIds);
#             console.log('更新字段 - 标签名称:', tagNames);
#         },
#
#         // 更新已选标签的UI
#         updateSelectedTagsUI: function() {
#             const container = document.getElementById('selected-tags-container');
#             if (!container) return;
#
#             const tags = Array.from(this.selectedTags.values());
#
#             if (tags.length === 0) {
#                 container.innerHTML = '<div class="no-selected-tags">暂无已选标签，请从下方选择</div>';
#                 return;
#             }
#
#             container.innerHTML = tags.map(tag => `
#                 <div class="selected-tag" data-tag-id="${tag.id}">
#                     ${tag.name}
#                     <span class="tag-remove" onclick="window.TagFilter.removeTag('${tag.id}')">×</span>
#                 </div>
#             `).join('');
#         },
#
#         // 更新标签按钮的选中状态
#         updateTagButtons: function() {
#             const selectedTagIds = Array.from(this.selectedTags.keys());
#
#             // 更新所有标签按钮的选中状态
#             document.querySelectorAll('.horizontal-tag').forEach(btn => {
#                 const tagId = btn.dataset.tagId;
#                 if (selectedTagIds.includes(tagId)) {
#                     btn.classList.add('selected');
#                 } else {
#                     btn.classList.remove('selected');
#                 }
#             });
#         },
#
#         // 检查标签是否已选中
#         isTagSelected: function(tagId) {
#             return this.selectedTags.has(tagId);
#         }
#     };
#
#     // 创建已选标签区域
#     function createSelectedTagsArea(container) {
#         const selectedTagsArea = document.createElement('div');
#         selectedTagsArea.className = 'selected-tags-area';
#         selectedTagsArea.innerHTML = `
#             <div class="selected-tags-header">
#                 <h4>已选标签</h4>
#                 <button type="button" class="clear-selected-btn" id="clear-all-tags-btn">
#                     清空所有
#                 </button>
#             </div>
#             <div id="selected-tags-container" class="selected-tags-container">
#                 <div class="no-selected-tags">暂无已选标签，请从下方选择</div>
#             </div>
#         `;
#
#         container.appendChild(selectedTagsArea);
#
#         // 添加清空按钮事件
#         document.getElementById('clear-all-tags-btn').addEventListener('click', function(e) {
#             e.preventDefault();
#             if (confirm('确定要清空所有已选标签吗？')) {
#                 window.TagFilter.clearAllTags();
#             }
#         });
#     }
#
#     // 创建标签组
#     function createTagGroup(container, group, selectedTagIds) {
#         const groupContainer = document.createElement('div');
#         groupContainer.className = 'tag-group';
#
#         // 添加组标题
#         const groupTitle = document.createElement('h4');
#         groupTitle.className = 'tag-group-title';
#         groupTitle.textContent = group.name;
#         groupContainer.appendChild(groupTitle);
#
#         // 创建标签容器
#         const tagsContainer = document.createElement('div');
#         tagsContainer.className = 'horizontal-tags-container';
#
#         // 如果没有标签，显示提示
#         if (!group.tags || group.tags.length === 0) {
#             const emptyMsg = document.createElement('div');
#             emptyMsg.className = 'no-tags-message';
#             emptyMsg.textContent = '该分组暂无标签';
#             tagsContainer.appendChild(emptyMsg);
#         } else {
#             // 创建标签按钮
#             group.tags.forEach(tag => {
#                 const tagElement = document.createElement('div');
#                 tagElement.className = 'horizontal-tag';
#                 tagElement.textContent = tag.name;
#                 tagElement.dataset.tagId = tag.id;
#                 tagElement.dataset.tagName = tag.name;
#
#                 // 检查是否已选中
#                 if (selectedTagIds.includes(tag.id)) {
#                     tagElement.classList.add('selected');
#                 }
#
#                 // 点击事件
#                 tagElement.addEventListener('click', function() {
#                     const tagId = this.dataset.tagId;
#                     const tagName = this.dataset.tagName;
#
#                     if (window.TagFilter.isTagSelected(tagId)) {
#                         // 已选中，取消选中
#                         window.TagFilter.removeTag(tagId);
#                         this.classList.remove('selected');
#                     } else {
#                         // 未选中，选中
#                         window.TagFilter.addTag(tagId, tagName);
#                         this.classList.add('selected');
#                     }
#
#                     // 添加点击动画
#                     this.style.transform = 'scale(0.95)';
#                     setTimeout(() => {
#                         this.style.transform = '';
#                     }, 150);
#                 });
#
#                 tagsContainer.appendChild(tagElement);
#             });
#         }
#
#         groupContainer.appendChild(tagsContainer);
#         container.appendChild(groupContainer);
#     }
#
#     // 添加标签组到页面
#     function addTagGroups(container, tagIdsField, tagNameField, tagData) {
#         console.log('=== 开始添加标签组 ===');
#         console.log('标签数据:', tagData);
#
#         // 检查是否有标签数据
#         if (!tagData || !tagData.groups || tagData.groups.length === 0) {
#             const noDataElement = document.createElement('div');
#             noDataElement.className = 'no-tags-message';
#             noDataElement.innerHTML = `
#                 <p style="margin: 0 0 10px 0;">暂无标签数据</p>
#                 <p style="margin: 0; font-size: 12px;">请先在"标签管理"中添加标签</p>
#             `;
#             container.appendChild(noDataElement);
#             return;
#         }
#
#         console.log('准备添加', tagData.groups.length, '个标签组');
#
#         // 获取当前选中的标签ID
#         const selectedTagIds = tagData.selected_tags ? tagData.selected_tags.map(tag => tag.id) : [];
#         console.log('已选标签ID:', selectedTagIds);
#
#         // 创建已选标签区域
#         createSelectedTagsArea(container);
#
#         // 创建标签组
#         tagData.groups.forEach(group => {
#             createTagGroup(container, group, selectedTagIds);
#         });
#
#         console.log('标签组添加完成');
#     }
#
#     // 从服务器获取标签数据
#     function fetchTagData(container, tagIdsField, tagNameField) {
#         console.log('开始从服务器获取标签数据');
#
#         // 创建加载指示器
#         const loadingIndicator = document.createElement('div');
#         loadingIndicator.innerHTML = '<div style="display: flex; align-items: center; justify-content: center; padding: 40px;"><div class="loading-indicator"></div> <span style="margin-left: 10px; color: #666;">加载标签数据中...</span></div>';
#         container.appendChild(loadingIndicator);
#
#         // 获取当前页面的模型类型
#         let modelType = 'casemanagement';
#         if (window.location.pathname.includes('/project/')) {
#             modelType = 'project';
#         }
#
#         // 获取当前对象的ID（如果是编辑页面）
#         let objectId = null;
#         const pathParts = window.location.pathname.split('/');
#
#         for (let i = 0; i < pathParts.length; i++) {
#             if (pathParts[i] === 'edit' && i + 1 < pathParts.length) {
#                 objectId = pathParts[i + 1];
#                 break;
#             }
#         }
#
#         console.log('解析到的对象ID:', objectId);
#
#         // 构建API URL
#         let apiUrl = '/admin/api/tags/?model=' + modelType;
#         if (objectId) {
#             apiUrl += '&object_id=' + objectId;
#         }
#
#         console.log('请求API URL:', apiUrl);
#
#         // 从服务器获取标签数据
#         fetch(apiUrl, {
#             method: 'GET',
#             headers: {
#                 'Accept': 'application/json',
#                 'X-Requested-With': 'XMLHttpRequest',
#                 'X-CSRFToken': csrftoken
#             },
#             credentials: 'include'
#         })
#         .then(response => {
#             console.log('API响应状态:', response.status, response.statusText);
#             console.log('API响应URL:', response.url);
#
#             if (!response.ok) {
#                 return response.text().then(text => {
#                     console.error('API响应文本:', text);
#                     throw new Error('网络响应不正常: ' + response.status + ' ' + response.statusText);
#                 });
#             }
#             return response.json();
#         })
#         .then(data => {
#             console.log('标签数据获取成功:', data);
#
#             // 移除加载指示器
#             if (loadingIndicator.parentNode) {
#                 loadingIndicator.remove();
#             }
#
#             // 检查API是否成功
#             if (!data.success) {
#                 throw new Error('API返回错误: ' + (data.error || '未知错误'));
#             }
#
#             // 初始化TagFilter
#             window.TagFilter.init(tagIdsField, tagNameField);
#
#             // 如果服务器返回了已选标签，添加到TagFilter
#             if (data.selected_tags && data.selected_tags.length > 0) {
#                 data.selected_tags.forEach(tag => {
#                     window.TagFilter.addTag(tag.id, tag.name);
#                 });
#             }
#
#             // 添加标签组
#             addTagGroups(container, tagIdsField, tagNameField, data);
#         })
#         .catch(error => {
#             console.error('获取标签数据失败:', error);
#
#             // 移除加载指示器
#             if (loadingIndicator.parentNode) {
#                 loadingIndicator.remove();
#             }
#
#             // 显示错误信息
#             const errorElement = document.createElement('div');
#             errorElement.className = 'error-message';
#             errorElement.innerHTML = `
#                 <strong>加载标签数据失败:</strong> ${error.message}
#                 <pre>${error.stack || '无堆栈信息'}</pre>
#                 <div style="margin-top: 10px;">
#                     <button onclick="window.open('${apiUrl}', '_blank')"
#                             style="margin-right: 10px; padding: 6px 12px; background: #1890ff; color: white; border: none; border-radius: 3px; cursor: pointer;">
#                         在新窗口测试API
#                     </button>
#                     <button onclick="location.reload()"
#                             style="margin-right: 10px; padding: 6px 12px; background: #52c41a; color: white; border: none; border-radius: 3px; cursor: pointer;">
#                         刷新页面
#                     </button>
#                 </div>
#             `;
#             container.appendChild(errorElement);
#         });
#     }
#
#     document.addEventListener('DOMContentLoaded', function() {
#         console.log('=== DOMContentLoaded 事件触发 ===');
#         console.log('当前页面路径:', window.location.pathname);
#
#         // 检查是否在目标页面
#         const isCaseManagementPage = window.location.pathname.includes('/admin/snippets/caseManager/casemanagement/');
#         const isProjectManagementPage = window.location.pathname.includes('/admin/snippets/caseManager/project/');
#         const isTargetPage = isCaseManagementPage || isProjectManagementPage;
#
#         if (!isTargetPage) {
#             console.log('不在目标页面，跳过初始化');
#             return;
#         }
#
#         console.log('在目标页面，开始初始化横向标签过滤器');
#
#         // 初始化函数
#         function initHorizontalTagFilter() {
#             console.log('=== 开始初始化横向标签过滤器 ===');
#
#             // 查找标签字段
#             const tagIdsField = document.querySelector('#id_tag_ids');
#             const tagNameField = document.querySelector('#id_tag_name');
#
#             if (!tagIdsField || !tagNameField) {
#                 console.log('未找到标签字段，初始化失败');
#                 return false;
#             }
#
#             // 查找字段的容器
#             const fieldContainer = tagIdsField.closest('.w-field');
#
#             if (!fieldContainer) {
#                 console.log('未找到字段容器，初始化失败');
#                 return false;
#             }
#
#             // 查找字段的父级容器
#             const parentContainer = fieldContainer.parentNode;
#
#             // 检查是否已经存在横向标签过滤器
#             if (document.getElementById('horizontal-tag-filter')) {
#                 console.log('横向标签过滤器已存在，跳过初始化');
#                 return true;
#             }
#
#             // 创建横向标签过滤器容器
#             const filterContainer = document.createElement('div');
#             filterContainer.id = 'horizontal-tag-filter';
#             filterContainer.innerHTML = '<h3>快速标签选择</h3>';
#
#             // 插入到字段容器之前
#             parentContainer.insertBefore(filterContainer, fieldContainer);
#
#             console.log('横向标签过滤器容器已创建并插入');
#
#             // 从服务器获取标签数据
#             fetchTagData(filterContainer, tagIdsField, tagNameField);
#
#             return true;
#         }
#
#         // 延迟初始化，确保Wagtail的标签页切换完成
#         setTimeout(() => {
#             const success = initHorizontalTagFilter();
#             if (!success) {
#                 console.log('初始化失败，等待Wagtail标签页加载...');
#                 // 监听标签页切换
#                 const tabLinks = document.querySelectorAll('.tab-nav a');
#                 if (tabLinks.length > 0) {
#                     tabLinks.forEach(link => {
#                         link.addEventListener('click', function() {
#                             setTimeout(initHorizontalTagFilter, 300);
#                         });
#                     });
#                 }
#             }
#         }, 500);
#     });
#
#     console.log('=== 横向标签过滤器脚本加载完成 ===');
#     </script>
#     """
#     return js_code
