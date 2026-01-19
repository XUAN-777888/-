from wagtail import hooks
from wagtail.admin.menu import MenuItem
from wagtail.snippets.views.snippets import SnippetViewSet
from wagtail.snippets.views.snippets import CreateView, EditView
from wagtail.snippets.views.snippets import IndexView
from wagtail.permissions import ModelPermissionPolicy
from wagtail.admin.panels import FieldPanel, TabbedInterface, ObjectList, HelpPanel
from django.utils.translation import gettext_lazy as _
from .models import (
    CaseManagement, Project, DownloadRecord, FileManagement,
    BusinessSection, TagManagement, PromptTitle, CaseManagementForm
)
from django.utils.html import format_html
from django.db import models
from django.urls import path
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET
from django.contrib.auth.decorators import login_required
from time import timezone
from .models import ProjectForm
from wagtail.snippets.models import register_snippet
from django.utils.html import format_html
from django.template.response import TemplateResponse
from django.core.paginator import Paginator
from django.urls import reverse
from django.utils.text import slugify
import urllib.parse
from django.db.models import Q
import base64
from django.shortcuts import redirect
from django import forms
from datetime import datetime, timedelta
import os
import uuid
from django.conf import settings
from django.utils.text import get_valid_filename


class ProjectCreateRedirectView(CreateView):
    def get_success_url(self):
        case_add_url = reverse("wagtailsnippets_caseManager_casemanagement:add")
        # 传递 project_id，表单初始化时会根据此ID加载项目信息
        query = urllib.parse.urlencode({"project_id": str(self.object.pk)})
        return f"{case_add_url}?{query}"


class CaseManagementFormValidMixin:
    """Mixin to handle form validation and redirect logic for CaseManagement views"""
    def form_invalid(self, form):
        """表单验证失败时调试用"""
        print("表单验证失败:")
        print(form.errors)
        return super().form_invalid(form)

    def form_valid(self, form):
        """处理表单提交，确保使用新的文件保存路径格式"""
        print("\n" + "="*50)
        print("=== 开始处理表单提交 (Mixin) ===")
        print(f"表单实例: {form.instance}")
        
        # 调用父类的form_valid方法保存实例
        print("调用父类 form_valid 方法...")
        response = super().form_valid(form)

        if self.request.POST.get('save_and_copy') == '1':
            try:
                # 尝试使用驼峰命名
                case_add_url = reverse("wagtailsnippets_caseManager_casemanagement:add")
            except Exception:
                try:
                    # 尝试全小写命名
                    case_add_url = reverse("wagtailsnippets_casemanager_casemanagement:add")
                except Exception as e:
                    print(f"获取添加页面URL失败: {e}")
                    # 降级方案：手动构建URL
                    case_add_url = "/admin/snippets/caseManager/casemanagement/add/"
            
            print(f"重定向到: {case_add_url}?source_case_id={self.object.pk}")
            return redirect(f"{case_add_url}?source_case_id={self.object.pk}")

        print("=== 表单处理完成 (Mixin) ===")
        print("="*50 + "\n")
        return response


class CaseManagementCreateView(CaseManagementFormValidMixin, CreateView):
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs


class CaseManagementEditView(CaseManagementFormValidMixin, EditView):
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs


# 为每个模型创建 SnippetViewSet
class CaseManagementViewSet(SnippetViewSet):
    model = CaseManagement
    menu_label = "案例管理"
    icon = "doc-full"
    list_display = ( "cover_image_preview","generated_case_name","tag_name",'plate',"project_name",'case_code' ,'project_number',"case_type", 'create_time')
    list_filter = ("case_type", "tag_name")
    search_fields = ("original_id", "name", "project_number", "plate")
    add_to_settings_menu = False
    list_per_page = 20  # 每页显示数量
    
    # 使用自定义表单类
    form_class = CaseManagementForm
    add_view_class = CaseManagementCreateView
    edit_view_class = CaseManagementEditView

    def get_form_class(self, for_update=False):
        return self.form_class

    panels = [
        FieldPanel('related_project'),
        FieldPanel('project_number'),
        FieldPanel('detail'),
        FieldPanel('plate'),
        HelpPanel(
            content='点击下方的标签即可选中/取消选中，选中的标签将自动填充到"标签ID"和"标签名称"字段。',
            heading='标签选择说明'
        ),
        FieldPanel('tag_ids'),
        FieldPanel('tag_name'),
        FieldPanel('display_tag'),
        FieldPanel('files_url'),
    ]
    
    def get_plates_display(self, obj):
        """在列表中显示业务板块"""
        plates = obj.get_plates_list()
        if not plates:
            return "-"

        # 显示前3个，超过的显示数量
        if len(plates) > 3:
            return f"{plates[0]}, {plates[1]}, {plates[2]}... (+{len(plates) - 3})"

        return ", ".join(plates)

    get_plates_display.short_description = "业务板块"


class ProjectViewSet(SnippetViewSet):
    model = Project
    menu_label = "项目管理"
    icon = "doc-full"
    list_display = ( "project_name",'project_number','project_date','plate','tag_name','case_count', "create_time")
    list_filter = ("project_type", "create_time")
    search_fields = ("id", "project_name")
    add_view_class = ProjectCreateRedirectView

    # 关键：显式指定使用自定义表单
    form_class = ProjectForm

    def get_form_class(self, for_update=False):
        return self.form_class

    panels = [
        FieldPanel('project_name'),
        FieldPanel('project_number'),
        FieldPanel('project_date'),
        FieldPanel('project_type'),
        FieldPanel('plate'),
        HelpPanel(
            content='点击下方的标签即可选中/取消选中，选中的标签将自动填充到"标签ID"和"标签名称"字段。',
            heading='标签选择说明'
        ),
        FieldPanel('tag_ids'),
        FieldPanel('tag_name'),
    ]

# 添加自定义JavaScript到项目管理页面
@hooks.register('insert_global_admin_js')
def add_project_redirect_js():
    """在项目添加页面添加JavaScript，清理旧的跳转逻辑"""
    js_code = """
    <script>
    document.addEventListener('DOMContentLoaded', function() {
        // 清除旧的跳转逻辑可能遗留的localStorage
        const STORAGE_KEY = 'project_save_redirect';
        const PROJECT_ID_KEY = 'last_saved_project_id';
        
        if (localStorage.getItem(STORAGE_KEY)) {
            console.log('清理旧的跳转标志');
            localStorage.removeItem(STORAGE_KEY);
            localStorage.removeItem(PROJECT_ID_KEY);
            localStorage.removeItem('last_project_name');
        }
    });
    </script>
    """
    return js_code


def get_project_detail_api(request):
    """API to get project details for auto-fill (Custom Implementation)"""
    project_id = request.GET.get('id')
    print(f"DEBUG: get_project_detail_api called. GET params: {request.GET}")
    
    if not project_id:
        return JsonResponse({'success': False, 'error': 'Missing project ID (param: id)'})
    
    try:
        # 去除可能的空白字符
        project_id = project_id.strip()
        print(f"DEBUG: Querying Project with pk='{project_id}'")
        project = Project.objects.get(pk=project_id)
        
        return JsonResponse({
            'success': True,
            'project': {
                'project_number': project.project_number,
                'plate': project.plate,
                'tag_ids': project.tag_ids,
                'tag_name': project.tag_name,
            }
        })
    except Project.DoesNotExist:
        print(f"DEBUG: Project not found for id='{project_id}'")
        return JsonResponse({'success': False, 'error': f'Project not found: {project_id}'})
    except Exception as e:
        print(f"DEBUG: Error in get_project_detail_api: {str(e)}")
        return JsonResponse({'success': False, 'error': str(e)})

@login_required
@require_GET
def get_tag_tree_admin_api(request):
    exclude_id = (request.GET.get("exclude_id") or "").strip()

    tags_qs = TagManagement.objects.all().values("id", "tag_name", "parent_id", "sort").order_by("sort")
    tags = list(tags_qs)

    ids = {str(t["id"]) for t in tags}

    exclude_ids = set()
    if exclude_id:
        exclude_ids.add(exclude_id)
        frontier = {exclude_id}
        while frontier:
            children = (
                TagManagement.objects.filter(parent_id__in=list(frontier))
                .values_list("id", flat=True)
            )
            children_ids = {str(cid) for cid in children}
            children_ids -= exclude_ids
            if not children_ids:
                break
            exclude_ids |= children_ids
            frontier = children_ids

    children_map = {}
    for t in tags:
        tid = str(t["id"])
        if tid in exclude_ids:
            continue
        parent_id = t.get("parent_id")
        parent_id = str(parent_id).strip() if parent_id is not None else "0"
        if parent_id == "" or parent_id.lower() == "none":
            parent_id = "0"
        if parent_id != "0" and parent_id not in ids:
            parent_id = "0"
        children_map.setdefault(parent_id, []).append(t)

    def build_tree(parent_id):
        result = []
        for t in children_map.get(parent_id, []):
            tid = str(t["id"])
            result.append(
                {
                    "id": tid,
                    "name": t.get("tag_name") or "",
                    "children": build_tree(tid),
                }
            )
        return result

    return JsonResponse(
        {
            "success": True,
            "results": build_tree("0"),
        }
    )

@hooks.register('register_admin_urls')
def register_custom_project_api_urls():
    return [
        path('snippets/caseManager/api/get_project_detail/', get_project_detail_api, name='get_project_detail_api'),
        path('caseManager/api/tag_tree/', get_tag_tree_admin_api, name='admin_tag_tree_api'),
    ]

@hooks.register('insert_global_admin_js')
def tag_parent_tree_js():
    js_code = """
    <script>
    (function() {
        function isTagManagementEditPage() {
            var path = (window.location.pathname || '').toLowerCase();
            return path.indexOf('/admin/snippets/casemanager/tagmanagement/') !== -1
                && (path.indexOf('/add') !== -1 || path.indexOf('/edit') !== -1);
        }

        function getCurrentTagIdFromPath() {
            var parts = (window.location.pathname || '').split('/').filter(Boolean);
            var editIndex = parts.indexOf('edit');
            if (editIndex !== -1 && parts[editIndex + 1]) {
                try { return decodeURIComponent(parts[editIndex + 1]); } catch (e) { return parts[editIndex + 1]; }
            }
            return '';
        }

        function normalizeParentValue(val) {
            if (val === null || val === undefined) return '0';
            var s = ('' + val).trim();
            if (!s) return '0';
            return s;
        }

        function buildNodeEl(node, selectedId) {
            var li = document.createElement('li');
            li.className = 'tag-parent-tree__item';
            li.setAttribute('data-id', node.id);

            var row = document.createElement('div');
            row.className = 'tag-parent-tree__row';

            var toggle = document.createElement('button');
            toggle.type = 'button';
            toggle.className = 'tag-parent-tree__toggle';
            toggle.textContent = (node.children && node.children.length) ? '▸' : '';
            if (!(node.children && node.children.length)) {
                toggle.disabled = true;
            }

            var label = document.createElement('button');
            label.type = 'button';
            label.className = 'tag-parent-tree__label';
            label.textContent = node.name ? node.name : node.id;
            if (node.id === selectedId) {
                label.classList.add('is-selected');
            }

            row.appendChild(toggle);
            row.appendChild(label);
            li.appendChild(row);

            if (node.children && node.children.length) {
                var ul = document.createElement('ul');
                ul.className = 'tag-parent-tree__children';
                ul.style.display = 'none';
                for (var i = 0; i < node.children.length; i++) {
                    ul.appendChild(buildNodeEl(node.children[i], selectedId));
                }
                li.appendChild(ul);

                toggle.addEventListener('click', function(ev) {
                    ev.preventDefault();
                    ev.stopPropagation();
                    var open = ul.style.display !== 'none';
                    ul.style.display = open ? 'none' : '';
                    toggle.textContent = open ? '▸' : '▾';
                });
            }

            li._labelButton = label;
            return li;
        }

        function init() {
            if (!isTagManagementEditPage()) return;

            var parentInput = document.getElementById('id_parent_id');
            if (!parentInput) return;

            var parentValue = normalizeParentValue(parentInput.value);
            parentInput.value = parentValue;
            parentInput.type = 'hidden';

            var fieldWrap = parentInput.closest('.w-field') || parentInput.parentElement;
            if (!fieldWrap) return;

            if (fieldWrap.querySelector('.tag-parent-tree')) return;

            var inputContainer = parentInput.closest('.w-field__input') || parentInput.parentElement;
            if (!inputContainer) return;

            var inputWrap = document.createElement('div');
            inputWrap.className = 'tag-parent-tree__input-wrap';

            var displayInput = document.createElement('input');
            displayInput.type = 'text';
            displayInput.className = (parentInput.className || '') + ' tag-parent-tree__display';
            displayInput.placeholder = '请选择父级标签';
            displayInput.autocomplete = 'off';
            displayInput.readOnly = true;
            displayInput.value = (parentValue === '0') ? '顶级' : parentValue;

            var dropdownToggle = document.createElement('button');
            dropdownToggle.type = 'button';
            dropdownToggle.className = 'tag-parent-tree__dropdown-toggle';
            dropdownToggle.setAttribute('aria-label', '展开父级标签树');
            dropdownToggle.textContent = '▾';

            inputWrap.appendChild(displayInput);
            inputWrap.appendChild(dropdownToggle);
            inputContainer.appendChild(inputWrap);

            var treeWrap = document.createElement('div');
            treeWrap.className = 'tag-parent-tree tag-parent-tree--dropdown';
            treeWrap.innerHTML = '<div class="tag-parent-tree__container"><ul class="tag-parent-tree__root"></ul></div>';

            inputContainer.appendChild(treeWrap);
            treeWrap.style.display = 'none';

            var rootUl = treeWrap.querySelector('.tag-parent-tree__root');

            var outsideHandler = null;

            function setDropdownOpen(open) {
                treeWrap.style.display = open ? '' : 'none';
                inputWrap.classList.toggle('is-open', !!open);
                if (open) {
                    if (!outsideHandler) {
                        outsideHandler = function(ev) {
                            if (inputWrap.contains(ev.target) || treeWrap.contains(ev.target)) return;
                            setDropdownOpen(false);
                        };
                        document.addEventListener('click', outsideHandler, true);
                    }
                } else {
                    if (outsideHandler) {
                        document.removeEventListener('click', outsideHandler, true);
                        outsideHandler = null;
                    }
                }
            }

            dropdownToggle.addEventListener('click', function(e) {
                e.preventDefault();
                e.stopPropagation();
                var open = treeWrap.style.display === 'none';
                setDropdownOpen(open);
            });

            function setSelected(id, label) {
                parentInput.value = normalizeParentValue(id);
                var shown = (parentInput.value === '0') ? '顶级' : (label || parentInput.value);
                displayInput.value = shown;
            }

            function clearSelectedStyles() {
                var selectedBtns = treeWrap.querySelectorAll('.tag-parent-tree__label.is-selected');
                selectedBtns.forEach(function(btn) { btn.classList.remove('is-selected'); });
            }

            function attachSelectionHandlers(root) {
                root.addEventListener('click', function(e) {
                    var target = e.target;
                    if (!(target && target.classList && target.classList.contains('tag-parent-tree__label'))) return;
                    e.preventDefault();
                    var item = target.closest('.tag-parent-tree__item');
                    if (!item) return;
                    var id = item.getAttribute('data-id');
                    clearSelectedStyles();
                    target.classList.add('is-selected');
                    setSelected(id, target.textContent);
                    setDropdownOpen(false);
                });
            }

            attachSelectionHandlers(treeWrap);
            setSelected(parentValue, '');

            var excludeId = getCurrentTagIdFromPath();
            var apiUrl = '/admin/caseManager/api/tag_tree/';
            if (excludeId) {
                apiUrl += '?exclude_id=' + encodeURIComponent(excludeId);
            }

            fetch(apiUrl, { credentials: 'same-origin' })
                .then(function(r) { return r.json(); })
                .then(function(data) {
                    var raw = (data && data.results) ? data.results : [];
                    var allNodes = raw;

                    var idToName = {};
                    function indexNodes(nodes) {
                        (nodes || []).forEach(function(n) {
                            idToName['' + n.id] = n.name || '';
                            if (n.children && n.children.length) indexNodes(n.children);
                        });
                    }
                    indexNodes(allNodes);

                    function render(nodes) {
                        rootUl.innerHTML = '';
                        var topNode = buildNodeEl({ id: '0', name: '顶级', children: [] }, parentInput.value);
                        rootUl.appendChild(topNode);
                        for (var i = 0; i < nodes.length; i++) {
                            rootUl.appendChild(buildNodeEl(nodes[i], parentInput.value));
                        }
                    }

                    render(allNodes);

                    if (parentInput.value !== '0' && idToName[parentInput.value]) {
                        displayInput.value = idToName[parentInput.value];
                    }
                });
        }

        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', init);
        } else {
            init();
        }
    })();
    </script>
    """
    return js_code

@hooks.register('insert_global_admin_js')
def project_auto_fill_js():
    """项目选择自动填充功能 - 使用 Datalist 实现可搜索下拉框"""
    js_code = """
    <script>
    document.addEventListener('DOMContentLoaded', function() {
        const path = window.location.pathname.toLowerCase();
        if (!path.includes('/admin/snippets/casemanager/casemanagement/')) return;
        
        console.log('Project Auto Fill Script Loaded (Datalist Version)');
        
        const projectSelect = document.getElementById('id_related_project');
        let projectSearchInput = null;
        let lastProjectId = '';
        
        function getCurrentProjectId() {
            const candidates = [
                document.getElementById('id_related_project'),
                document.getElementById('id_project_choice'),
                document.querySelector('input[name="related_project"]'),
                document.querySelector('input[name="project_choice"]'),
            ].filter(Boolean);

            for (let i = 0; i < candidates.length; i++) {
                const el = candidates[i];
                const val = (el && typeof el.value === 'string') ? el.value.trim() : '';
                if (val) return val;
            }
            return '';
        }

        function maybeAutoFill() {
            const currentId = getCurrentProjectId();
            if (!currentId) return;
            if (currentId === lastProjectId) return;
            lastProjectId = currentId;
            fillProjectInfo(currentId);
        }

        function bindProjectEvents() {
            const candidates = [
                document.getElementById('id_related_project'),
                document.getElementById('id_project_choice'),
                document.querySelector('input[name="related_project"]'),
                document.querySelector('input[name="project_choice"]'),
            ].filter(Boolean);

            candidates.forEach(el => {
                el.addEventListener('change', maybeAutoFill);
                el.addEventListener('input', maybeAutoFill);
            });
        }

        function startProjectPolling() {
            let count = 0;
            const timer = setInterval(function() {
                count += 1;
                maybeAutoFill();
                if (count >= 60) {
                    clearInterval(timer);
                }
            }, 500);
        }

        if (projectSelect && projectSelect.tagName && projectSelect.tagName.toLowerCase() === 'select') {
            // 1. 创建 Datalist 和 Input 元素
            const datalistId = 'project_datalist_' + Math.random().toString(36).substr(2, 9);
            const datalist = document.createElement('datalist');
            datalist.id = datalistId;
            
            const input = document.createElement('input');
            input.setAttribute('list', datalistId);
            input.type = 'text';
            input.placeholder = '🔍 输入关键词搜索或点击选择项目...';
            input.className = 'project-combobox-input';
            input.style.width = '150%';
            input.style.minWidth = '520px';
            input.style.maxWidth = '150%';
            input.style.boxSizing = 'border-box';
            input.style.padding = '10px';
            input.style.border = '1px solid #ccc';
            input.style.borderRadius = '4px';
            input.style.fontSize = '14px';
            projectSearchInput = input;
            
            // 2. 填充 Datalist 选项
            const options = Array.from(projectSelect.options);
            let selectedText = '';
            
            options.forEach(opt => {
                if (opt.value) {
                    const option = document.createElement('option');
                    // datalist 的 value 显示在输入框中，label 显示在下拉列表中
                    option.value = opt.text; 
                    option.setAttribute('data-id', opt.value); 
                    datalist.appendChild(option);
                    
                    if (opt.selected) {
                        selectedText = opt.text;
                    }
                }
            });
            
            input.value = selectedText;
            
            // 3. 插入新元素并隐藏原始 Select
            projectSelect.parentNode.insertBefore(input, projectSelect);
            projectSelect.parentNode.insertBefore(datalist, projectSelect);
            projectSelect.style.display = 'none'; // 隐藏原始 select
            
            // 4. 监听输入事件
            input.addEventListener('input', function(e) {
                const val = this.value;
                const opts = datalist.options;
                let foundId = '';
                
                // 尝试匹配用户输入
                for (let i = 0; i < opts.length; i++) {
                    if (opts[i].value === val) {
                        foundId = opts[i].getAttribute('data-id');
                        break;
                    }
                }
                
                if (foundId) {
                    // 找到匹配项：更新原始 select 并触发填充逻辑
                    projectSelect.value = foundId;
                    lastProjectId = foundId;
                    fillProjectInfo(foundId);
                    this.style.borderColor = '#28a745'; // 绿色边框表示有效选择
                } else {
                    // 未找到匹配项：清空原始 select
                    projectSelect.value = '';
                    this.style.borderColor = val ? '#ffc107' : '#ccc'; // 黄色表示输入中/未匹配
                }
            });
            
            input.addEventListener('blur', function() {
                if (projectSelect.value) return;
                const val = (this.value || '').trim();
                if (!val) return;
                const opts = Array.from(datalist.options);
                const matches = opts.filter(o => String(o.value || '').includes(val));
                if (matches.length === 1) {
                    const foundId = matches[0].getAttribute('data-id') || '';
                    if (foundId) {
                        projectSelect.value = foundId;
                        lastProjectId = foundId;
                        fillProjectInfo(foundId);
                        this.value = matches[0].value;
                        this.style.borderColor = '#28a745';
                    }
                }
            });
            
            // 6. 填充项目信息的逻辑
            function fillProjectInfo(projectId) {
                if (!projectId) return;
                
                // 去除可能的前后空格
                projectId = projectId.trim();
                console.log('Fetching info for project:', projectId);
                
                let loadingSpan = document.getElementById('project-loading-indicator');
                if (!loadingSpan) {
                    loadingSpan = document.createElement('span');
                    loadingSpan.id = 'project-loading-indicator';
                    loadingSpan.style.marginLeft = '10px';
                    loadingSpan.style.display = 'block';
                    loadingSpan.style.marginTop = '5px';
                    const parent = (projectSearchInput && projectSearchInput.parentNode)
                        ? projectSearchInput.parentNode
                        : ((projectSelect && projectSelect.parentNode) ? projectSelect.parentNode : document.body);
                    parent.appendChild(loadingSpan);
                }
                loadingSpan.textContent = '⏳ 正在加载项目信息...';
                loadingSpan.style.color = '#666';
                
                // 使用 encodeURIComponent 处理 ID，防止特殊字符
                const apiUrl = `/admin/snippets/caseManager/api/get_project_detail/?id=${encodeURIComponent(projectId)}`;
                console.log('Requesting API:', apiUrl);
                
                fetch(apiUrl)
                    .then(response => {
                        if (!response.ok) {
                            throw new Error(`HTTP error! status: ${response.status}`);
                        }
                        return response.json();
                    })
                    .then(data => {
                        console.log('API Response:', data);
                        if (data.success) {
                            const project = data.project;
                            
                            // 填充项目编号
                            const numberInput = document.getElementById('id_project_number');
                            if (numberInput) {
                                numberInput.value = project.project_number || '';
                                numberInput.dispatchEvent(new Event('input'));
                            }
                            
                            // 填充业务板块 (checkboxes)
                            if (project.plate) {
                                let plates = [];
                                const rawPlate = String(project.plate || '');
                                if (rawPlate.includes('|||')) {
                                    plates = rawPlate.split('|||');
                                } else {
                                    plates = rawPlate.split(/[，,]/);
                                }
                                plates = plates.map(p => String(p || '').trim()).filter(Boolean);

                                const normalize = (val) => String(val || '').replace(/\s+/g, '').trim();
                                const normalizedPlateSet = new Set(plates.map(normalize).filter(Boolean));

                                function syncHiddenPlateField() {
                                    const plateHiddenField = document.getElementById('id_plate');
                                    if (plateHiddenField) {
                                        const joined = plates.join('|||');
                                        if (plateHiddenField.value !== joined) {
                                            plateHiddenField.value = joined;
                                            plateHiddenField.dispatchEvent(new Event('change', { bubbles: true }));
                                        }
                                    }
                                }

                                function applyPlateSelection(attempt) {
                                    const customCheckboxes = document.querySelectorAll('.plate-multiselect .plate-checkbox');
                                    if (customCheckboxes.length) {
                                        customCheckboxes.forEach(cb => {
                                            const checkboxItem = cb.closest('.checkbox-item');
                                            const labelText = checkboxItem ? checkboxItem.querySelector('label')?.textContent : '';
                                            const valueKey = normalize(cb.value);
                                            const labelKey = normalize(labelText);
                                            const shouldCheck = normalizedPlateSet.has(valueKey) || normalizedPlateSet.has(labelKey);
                                            if (cb.checked !== shouldCheck) {
                                                cb.checked = shouldCheck;
                                                cb.dispatchEvent(new Event('change', { bubbles: true }));
                                            }
                                        });
                                        syncHiddenPlateField();
                                        return;
                                    }

                                    const plateInputs = document.querySelectorAll('input[type="checkbox"][name="plate"]');
                                    if (plateInputs.length) {
                                        plateInputs.forEach(input => {
                                            const labelText = document.querySelector(`label[for="${input.id}"]`)?.textContent || '';
                                            const valueKey = normalize(input.value);
                                            const labelKey = normalize(labelText);
                                            const shouldCheck = normalizedPlateSet.has(valueKey) || normalizedPlateSet.has(labelKey);
                                            if (input.checked !== shouldCheck) {
                                                input.checked = shouldCheck;
                                                input.dispatchEvent(new Event('change', { bubbles: true }));
                                            }
                                        });
                                        syncHiddenPlateField();
                                        return;
                                    }

                                    const plateSelect = document.querySelector('#id_plate_choices, select[multiple][name="plate"]');
                                    if (plateSelect) {
                                        Array.from(plateSelect.options).forEach(opt => {
                                            const valueKey = normalize(opt.value);
                                            const labelKey = normalize(opt.textContent);
                                            opt.selected = normalizedPlateSet.has(valueKey) || normalizedPlateSet.has(labelKey);
                                        });
                                        plateSelect.dispatchEvent(new Event('change', { bubbles: true }));
                                        syncHiddenPlateField();
                                        return;
                                    }

                                    const labelMatches = Array.from(document.querySelectorAll('label')).filter(l => {
                                        const txt = normalize(l.textContent || '');
                                        return normalizedPlateSet.has(txt);
                                    });
                                    if (labelMatches.length) {
                                        labelMatches.forEach(l => {
                                            const forId = l.getAttribute('for');
                                            const cb = forId ? document.getElementById(forId) : null;
                                            if (cb && cb.type === 'checkbox') {
                                                if (!cb.checked) {
                                                    cb.checked = true;
                                                    cb.dispatchEvent(new Event('change', { bubbles: true }));
                                                }
                                                try { l.click(); } catch (e) {}
                                            }
                                        });
                                        syncHiddenPlateField();
                                        return;
                                    }

                                    const plateHiddenField = document.getElementById('id_plate');
                                    if (plateHiddenField) {
                                        syncHiddenPlateField();
                                        return;
                                    }

                                    if ((attempt || 0) < 12) {
                                        setTimeout(() => applyPlateSelection((attempt || 0) + 1), 200);
                                    }
                                }

                                applyPlateSelection(0);
                            } else {
                                // 如果项目没有业务板块，清空所有勾选
                                const customCheckboxes = document.querySelectorAll('.plate-multiselect .plate-checkbox');
                                if (customCheckboxes.length) {
                                    customCheckboxes.forEach(cb => {
                                        if (cb.checked) {
                                            cb.checked = false;
                                            cb.dispatchEvent(new Event('change', { bubbles: true }));
                                        }
                                    });
                                } else {
                                    const plateInputs = document.querySelectorAll('input[type="checkbox"][name="plate"]');
                                    plateInputs.forEach(input => {
                                        if (input.checked) {
                                            input.checked = false;
                                            input.dispatchEvent(new Event('change', { bubbles: true }));
                                        }
                                    });

                                    const plateSelect = document.querySelector('#id_plate_choices, select[multiple][name="plate"]');
                                    if (plateSelect) {
                                        Array.from(plateSelect.options).forEach(opt => {
                                            opt.selected = false;
                                        });
                                        plateSelect.dispatchEvent(new Event('change', { bubbles: true }));
                                    }
                                }

                                const plateHiddenField = document.getElementById('id_plate');
                                if (plateHiddenField && plateHiddenField.value) {
                                    plateHiddenField.value = '';
                                    plateHiddenField.dispatchEvent(new Event('change', { bubbles: true }));
                                }
                            }
                            
                            // 填充标签ID
                            const tagIdsInput = document.getElementById('id_tag_ids');
                            if (tagIdsInput) {
                                tagIdsInput.value = project.tag_ids || '';
                                tagIdsInput.dispatchEvent(new Event('input'));
                            }
                            
                            // 填充标签名称
                            const tagNameInput = document.getElementById('id_tag_name');
                            if (tagNameInput) {
                                tagNameInput.value = project.tag_name || '';
                                tagNameInput.dispatchEvent(new Event('input'));
                            }
                            
                            loadingSpan.textContent = '✅ 项目信息已自动填充';
                            loadingSpan.style.color = 'green';
                            setTimeout(() => {
                                if(loadingSpan) loadingSpan.textContent = '';
                            }, 3000);
                        } else {
                            loadingSpan.textContent = '❌ 获取信息失败: ' + (data.error || '未知错误');
                            loadingSpan.style.color = 'red';
                        }
                    })
                    .catch(error => {
                        console.error('Fetch Error:', error);
                        loadingSpan.textContent = '❌ 请求出错: ' + error.message;
                        loadingSpan.style.color = 'red';
                    });
            }

        } else {
            console.warn('Project select element not found: id_related_project');
        }

        bindProjectEvents();
        startProjectPolling();
        setTimeout(maybeAutoFill, 0);
    });
    </script>
    """
    return js_code

@hooks.register('insert_global_admin_js')
def enable_multiple_file_upload_js():
    """强制启用文件上传框的多选功能"""
    js_code = """
    <script>
    document.addEventListener('DOMContentLoaded', function() {
        const path = window.location.pathname.toLowerCase();
        if (!path.includes('/admin/snippets/casemanager/casemanagement/')) return;
        
        const fileInput = document.getElementById('id_files_url');
        if (fileInput) {
            fileInput.setAttribute('multiple', 'multiple');
            
            if (!fileInput.parentNode.querySelector('.help-multiple-upload')) {
                const helpText = document.createElement('p');
                helpText.className = 'help help-multiple-upload';
                helpText.style.color = '#007d7e';
                helpText.style.marginTop = '5px';
                helpText.textContent = '💡 提示：按住 Ctrl 或 Shift 键可一次选择多个文件。第一个文件将用于当前案例，其余文件将自动生成新案例。';
                if (fileInput.parentNode) {
                    fileInput.parentNode.appendChild(helpText);
                }
            }
        }
    });
    </script>
    """
    return js_code


@hooks.register('insert_global_admin_js')
def add_case_save_copy_js():
    js_code = """
    <script>
    document.addEventListener('DOMContentLoaded', function() {
        const path = (window.location.pathname || '').toLowerCase();
        // 检查路径是否包含 admin/snippets/casemanager/casemanagement/ (忽略大小写)
        if (!path.includes('/admin/snippets/casemanager/casemanagement/')) return;
        if (!(path.includes('/add/') || path.includes('/edit/'))) return;

        const form = document.querySelector('form');
        if (!form) return;

        const actionsContainer =
            document.querySelector('.w-header__actions') ||
            document.querySelector('.w-action-menu') ||
            document.querySelector('.w-footer__actions') ||
            document.querySelector('.footer__container') ||
            document.body;

        const existingSubmit =
            actionsContainer.querySelector('button[type="submit"]') ||
            actionsContainer.querySelector('input[type="submit"]') ||
            form.querySelector('button[type="submit"]') ||
            form.querySelector('input[type="submit"]');

        if (!existingSubmit) return;

        // 避免重复添加
        if (document.getElementById('btn-save-and-copy')) return;

        const copyButton = existingSubmit.cloneNode(true);
        if (copyButton.tagName.toLowerCase() === 'input') {
            copyButton.value = '保存并复制';
        } else {
            copyButton.textContent = '保存并复制';
        }
        
        copyButton.name = 'save_and_copy';
        copyButton.value = '1';
        
        // 添加显著样式以便区分
        copyButton.style.backgroundColor = '#e0a800';
        copyButton.style.borderColor = '#d39e00';

        copyButton.addEventListener('click', function(e) {
            // 不再阻止默认事件，直接让按钮作为submit按钮提交
            // 这样按钮的 name 和 value 会自动提交到后台
            // e.preventDefault();
            
            // 为了双重保险，还是添加hidden input
            let marker = form.querySelector('input[name="save_and_copy"]');
            if (!marker) {
                marker = document.createElement('input');
                marker.type = 'hidden';
                marker.name = 'save_and_copy';
                form.appendChild(marker);
            }
            marker.value = '1';
            
            // 允许表单自然提交
        });

        existingSubmit.insertAdjacentElement('afterend', copyButton);
    });
    </script>
    """
    return js_code


@hooks.register('insert_global_admin_js')
def enable_multiple_file_upload_js():
    """强制启用文件上传框的多选功能"""
    js_code = """
    <script>
    document.addEventListener('DOMContentLoaded', function() {
        // 检查当前页面是否是案例添加或编辑页面
        const path = window.location.pathname.toLowerCase();
        if (!path.includes('/admin/snippets/casemanager/casemanagement/')) return;
        
        // 找到文件上传控件
        const fileInput = document.getElementById('id_files_url');
        if (fileInput) {
            // 强制添加 multiple 属性
            fileInput.setAttribute('multiple', 'multiple');
            // 修改 name 属性以支持多文件提交（虽然Django可能不依赖[]，但有些浏览器或处理逻辑可能需要）
            // 注意：Django的request.FILES.getlist('files_url')可以处理不带[]的name，只要是同一个name传多次
            // 所以这里主要确保 input 元素本身支持多选
            
            // 可选：添加提示文本
            const helpText = document.createElement('p');
            helpText.className = 'help';
            helpText.style.color = '#007d7e';
            helpText.style.marginTop = '5px';

            
            // 插入到 input 后面
            if (fileInput.parentNode) {
                fileInput.parentNode.appendChild(helpText);
            }
        }
    });
    </script>
    """
    return js_code


class DownloadRecordViewSet(SnippetViewSet):
    model = DownloadRecord
    menu_label = "下载记录"
    icon = "download"
    list_display = ('case_name','file_name',"downloader", "download_time","action_display")
    list_filter = ("download_time", "action")
    search_fields = ("id", "downloader", "case_name", "file_name")


@require_GET
@login_required
def download_record_stats_api(request):
    def parse_int(value, default):
        try:
            return int(value)
        except Exception:
            return default

    days = parse_int(request.GET.get("days"), 30)
    if days <= 0:
        days = 30
    if days > 365:
        days = 365

    top_n = parse_int(request.GET.get("top_n"), 10)
    if top_n <= 0:
        top_n = 10
    if top_n > 500:
        top_n = 500

    q = (request.GET.get("q") or "").strip()
    q_lower = q.lower()

    min_count = parse_int(request.GET.get("min_count"), 0)
    if min_count < 0:
        min_count = 0

    sort_key = (request.GET.get("sort") or "count_desc").strip().lower()

    metrics_raw = (request.GET.get("metrics") or request.GET.get("metric") or "").strip()
    metrics = {m.strip() for m in metrics_raw.split(",") if m.strip()}

    limit = parse_int(request.GET.get("limit"), 0)
    if limit < 0:
        limit = 0
    if limit > 5000:
        limit = 5000

    now = datetime.now()
    end_date = now.date()
    start_date = (end_date - timedelta(days=days - 1)) if days > 1 else end_date

    start_dt_str = f"{start_date.isoformat()} 00:00:00"
    end_dt_str = f"{end_date.isoformat()} 23:59:59"

    qs = (
        DownloadRecord.objects.filter(download_time__isnull=False)
        .exclude(download_time="")
        .filter(download_time__gte=start_dt_str, download_time__lte=end_dt_str)
        .only("case_id", "case_name", "downloader", "download_time", "action")
    )

    action_name_map = {
        0: "登录",
        10: "查看案例",
        20: "筛选标签",
        30: "查看详情",
        1: "下载",
    }

    per_day = {}
    action_counts = {}
    sales_counts_download = {}
    company_counts_download = {}
    case_counts_download = {}
    tag_counts_filter = {}
    case_counts_view = {}

    case_ids = set()
    for r in qs:
        if r.case_id:
            case_ids.add(str(r.case_id))

    case_id_to_company = {}
    if case_ids:
        related_cases = (
            CaseManagement.objects.filter(original_id__in=list(case_ids))
            .select_related("related_project")
            .only("original_id", "project_name", "related_project__project_name")
        )
        for c in related_cases:
            company = ""
            rp = getattr(c, "related_project", None)
            if rp and getattr(rp, "project_name", None):
                company = rp.project_name
            elif getattr(c, "project_name", None):
                company = c.project_name
            if company:
                case_id_to_company[str(c.original_id)] = company

    def day_key(download_time_value):
        s = str(download_time_value or "")
        if len(s) >= 10:
            k = s[:10]
            if len(k) == 10 and k[4] == "-" and k[7] == "-":
                return k
        return ""

    def norm_text(value, fallback="-"):
        s = (value or "").strip()
        return s if s else fallback

    def split_tags(text):
        s = (text or "").strip()
        if s.startswith("筛选标签"):
            idx = s.find(":")
            if idx >= 0:
                s = s[idx + 1 :]
        for sep in ["||", "，", ",", "、", ";", " "]:
            s = s.replace(sep, ",")
        parts = [p.strip() for p in s.split(",") if p.strip()]
        return parts

    total_records = 0
    download_records = 0

    for r in qs:
        total_records += 1
        action = r.action if r.action is not None else -1
        action_name = action_name_map.get(action, f"未知({action})")
        action_counts[action_name] = action_counts.get(action_name, 0) + 1

        dkey = day_key(r.download_time)
        if dkey:
            bucket = per_day.get(dkey)
            if bucket is None:
                bucket = {"下载": 0, "查看详情": 0, "筛选标签": 0, "登录": 0, "查看案例": 0, "未知": 0}
                per_day[dkey] = bucket
            if action_name in bucket:
                bucket[action_name] += 1
            elif action_name.startswith("未知"):
                bucket["未知"] += 1
            else:
                bucket[action_name] = bucket.get(action_name, 0) + 1

        if action == 1:
            download_records += 1
            salesperson = norm_text(r.downloader, "未知销售")
            sales_counts_download[salesperson] = sales_counts_download.get(salesperson, 0) + 1

            company = case_id_to_company.get(str(r.case_id)) if r.case_id else ""
            if not company:
                company = norm_text(r.case_name, "未知公司/项目")
            company_counts_download[company] = company_counts_download.get(company, 0) + 1

            case_name = norm_text(r.case_name, "未知案例")
            case_counts_download[case_name] = case_counts_download.get(case_name, 0) + 1
        elif action == 20:
            tags = split_tags(r.file_name or "")
            for t in tags:
                tag_counts_filter[t] = tag_counts_filter.get(t, 0) + 1
        elif action == 30:
            case_name = norm_text(r.case_name, "未知案例")
            case_counts_view[case_name] = case_counts_view.get(case_name, 0) + 1

    day_series = []
    cursor = start_date
    while cursor <= end_date:
        k = cursor.isoformat()
        bucket = per_day.get(k) or {}
        day_series.append(
            {
                "date": k,
                "download": bucket.get("下载", 0),
                "view_detail": bucket.get("查看详情", 0),
                "filter_tags": bucket.get("筛选标签", 0),
            }
        )
        cursor = cursor + timedelta(days=1)

    def top_items(d):
        items = [{"name": k, "count": v} for k, v in d.items()]
        items.sort(key=lambda x: (-x["count"], x["name"]))
        return items[:top_n]

    metric_defs = [
        ("sales_download", "销售下载", sales_counts_download),
        ("case_download", "案例下载", case_counts_download),
        ("case_view", "案例查看", case_counts_view),
        ("tag_filter", "标签筛选", tag_counts_filter),
    ]

    def metric_allowed(metric_id):
        if not metrics:
            return True
        return metric_id in metrics

    rows = []
    for metric_id, metric_label, data_map in metric_defs:
        if not metric_allowed(metric_id):
            continue
        for name, count in data_map.items():
            if count < min_count:
                continue
            name_str = str(name or "").strip()
            if q_lower and q_lower not in name_str.lower():
                continue
            rows.append(
                {
                    "metric": metric_id,
                    "metric_label": metric_label,
                    "name": name_str,
                    "count": int(count or 0),
                }
            )

    if sort_key == "count_asc":
        rows.sort(key=lambda r: (r["count"], r["metric_label"], r["name"]))
    elif sort_key == "name_desc":
        rows.sort(key=lambda r: (r["name"], r["metric_label"], r["count"]), reverse=True)
    elif sort_key == "name_asc":
        rows.sort(key=lambda r: (r["name"], r["metric_label"], -r["count"]))
    else:
        rows.sort(key=lambda r: (-r["count"], r["metric_label"], r["name"]))

    rows_total = len(rows)
    if limit:
        rows = rows[:limit]

    return JsonResponse(
        {
            "range": {"days": days, "start": start_date.isoformat(), "end": end_date.isoformat()},
            "kpis": {"records_total": total_records, "downloads_total": download_records},
            "top_companies_by_download": top_items(company_counts_download),
            "top_sales_by_download": top_items(sales_counts_download),
            "top_cases_by_download": top_items(case_counts_download),
            "top_tags_by_filter": top_items(tag_counts_filter),
            "top_cases_by_view": top_items(case_counts_view),
            "metrics": [{"id": m[0], "label": m[1]} for m in metric_defs],
            "rows_total": rows_total,
            "rows": rows,
        }
    )


@hooks.register("register_admin_urls")
def register_download_record_stats_api_urls():
    return [
        path(
            "snippets/caseManager/api/downloadrecord_stats/",
            download_record_stats_api,
            name="download_record_stats_api",
        ),
    ]


@login_required
def download_record_stats_page(request):
    return TemplateResponse(
        request,
        "case_manager/download_record_stats.html",
        {"page_title": "下载记录统计"},
    )


@hooks.register("register_admin_urls")
def register_download_record_stats_page_urls():
    return [
        path(
            "caseManager/downloadrecord-stats/",
            download_record_stats_page,
            name="download_record_stats_page",
        ),
    ]


@hooks.register("insert_global_admin_js")
def download_record_dashboard_js():
    js_code = """
    <script>
    (function() {
        function isDownloadRecordDashboardPage() {
            const path = (window.location.pathname || '').toLowerCase();
            return path.includes('/admin/casemanager/downloadrecord-stats/');
        }

        function el(tag, attrs, children) {
            const node = document.createElement(tag);
            if (attrs) {
                Object.keys(attrs).forEach(k => {
                    if (k === 'style' && typeof attrs[k] === 'object') {
                        Object.assign(node.style, attrs[k]);
                    } else if (k === 'className') {
                        node.className = attrs[k];
                    } else {
                        node.setAttribute(k, attrs[k]);
                    }
                });
            }
            (children || []).forEach(c => {
                if (c === null || c === undefined) return;
                node.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
            });
            return node;
        }

        function ensureStyles() {
            if (document.getElementById('cm-download-dashboard-style')) return;
            const style = el('style', { id: 'cm-download-dashboard-style' }, [`
                .cm-dashboard { margin-bottom: 18px; }
                .cm-dashboard .cm-grid { display: grid; grid-template-columns: repeat(12, 1fr); gap: 12px; }
                .cm-card { border: 1px solid #e6e6e6; border-radius: 8px; background: #fff; padding: 14px; }
                .cm-card h3 { margin: 0 0 10px 0; font-size: 14px; font-weight: 700; color: #222; }
                .cm-kpis { display: grid; grid-template-columns: repeat(12, 1fr); gap: 12px; margin-bottom: 12px; }
                .cm-kpi { grid-column: span 3; }
                .cm-kpi .cm-kpi-value { font-size: 24px; font-weight: 800; line-height: 1.1; }
                .cm-kpi .cm-kpi-label { color: #666; margin-top: 6px; font-size: 12px; }
                .cm-controls { display: flex; gap: 10px; align-items: center; justify-content: space-between; margin-bottom: 10px; flex-wrap: wrap; }
                .cm-controls .cm-left { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
                .cm-select { padding: 6px 10px; border: 1px solid #ddd; border-radius: 6px; background: #fff; }
                .cm-input { padding: 6px 10px; border: 1px solid #ddd; border-radius: 6px; background: #fff; }
                .cm-input--num { width: 110px; }
                .cm-muted { color: #666; font-size: 12px; }
                .cm-table-wrap { overflow: auto; border: 1px solid #eee; border-radius: 8px; }
                table.cm-table { width: 100%; border-collapse: collapse; min-width: 720px; }
                table.cm-table th, table.cm-table td { padding: 10px 10px; border-bottom: 1px solid #f0f0f0; vertical-align: top; }
                table.cm-table th { text-align: left; font-size: 12px; color: #444; background: #fafafa; position: sticky; top: 0; z-index: 1; }
                table.cm-table td { font-size: 12px; color: #222; }
                .cm-table__metric { white-space: nowrap; color: #555; }
                .cm-table__name { word-break: break-word; }
                .cm-table__count { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
                .cm-table__empty { padding: 18px 10px; color: #666; font-size: 12px; }
                .cm-span-12 { grid-column: span 12; }
                .cm-span-6 { grid-column: span 6; }
                .cm-span-4 { grid-column: span 4; }
                @media (max-width: 1100px) { .cm-kpi { grid-column: span 6; } .cm-span-6 { grid-column: span 12; } .cm-span-4 { grid-column: span 12; } }
            `]);
            document.head.appendChild(style);
        }

        async function loadStats(params) {
            const url = `/admin/snippets/caseManager/api/downloadrecord_stats/?${params.toString()}`;
            const res = await fetch(url, { credentials: 'same-origin' });
            if (!res.ok) throw new Error('HTTP ' + res.status);
            return await res.json();
        }

        function findPaginations(root) {
            const selectors = [
                'nav[aria-label="Pagination"]',
                '.pagination',
                '.w-pagination',
                '.listing__pagination',
            ];
            const seen = new Set();
            const result = [];
            selectors.forEach(sel => {
                Array.from(root.querySelectorAll(sel)).forEach(node => {
                    if (!node || seen.has(node)) return;
                    seen.add(node);
                    if (node.querySelector('a, button')) {
                        result.push(node);
                    }
                });
            });
            return result;
        }

        function placePaginationAndDashboard(root, dashboard) {
            const table = root.querySelector('table.listing');
            const paginations = findPaginations(root);

            if (!table) {
                root.appendChild(dashboard);
                return;
            }

            let anchor = table;
            if (paginations.length) {
                paginations.forEach(p => {
                    anchor.insertAdjacentElement('afterend', p);
                    anchor = p;
                });
            }

            anchor.insertAdjacentElement('afterend', dashboard);
        }

        function mountDashboard(root) {
            ensureStyles();
            if (document.getElementById('cm-download-dashboard')) return;

            const container = el('div', { id: 'cm-download-dashboard', className: 'cm-dashboard' }, []);
            const controls = el('div', { className: 'cm-controls' }, []);
            const left = el('div', { className: 'cm-left' }, []);
            const rangeText = el('div', { className: 'cm-muted' }, ['']);
            const select = el('select', { className: 'cm-select', id: 'cm-days-select' }, [
                el('option', { value: '7' }, ['近 7 天']),
                el('option', { value: '30' }, ['近 30 天']),
                el('option', { value: '90' }, ['近 90 天']),
            ]);
            select.value = '30';

            const topNSelect = el('select', { className: 'cm-select', id: 'cm-topn-select' }, [
                el('option', { value: '10' }, ['每类 TOP 10']),
                el('option', { value: '50' }, ['每类 TOP 50']),
                el('option', { value: '100' }, ['每类 TOP 100']),
                el('option', { value: '200' }, ['每类 TOP 200']),
            ]);
            topNSelect.value = '50';

            const metricSelect = el('select', { className: 'cm-select', id: 'cm-metric-select' }, [
                el('option', { value: 'all' }, ['全部类型']),
                el('option', { value: 'sales_download' }, ['销售下载']),
                el('option', { value: 'case_download' }, ['案例下载']),
                el('option', { value: 'case_view' }, ['案例查看']),
                el('option', { value: 'tag_filter' }, ['标签筛选']),
            ]);

            left.appendChild(el('div', { className: 'cm-muted' }, ['统计范围：']));
            left.appendChild(select);
            left.appendChild(topNSelect);
            left.appendChild(metricSelect);
            controls.appendChild(left);
            controls.appendChild(rangeText);

            const grid = el('div', { className: 'cm-grid' }, []);

            const tableBody = el('tbody', { id: 'cm-rows-body' }, []);
            const table = el('table', { className: 'cm-table' }, [
                el('thead', null, [
                    el('tr', null, [
                        el('th', null, ['类型']),
                        el('th', null, ['名称']),
                        el('th', null, ['次数']),
                    ]),
                ]),
                tableBody,
            ]);
            const tableWrap = el('div', { className: 'cm-table-wrap' }, [table]);
            const tableMeta = el('div', { className: 'cm-muted', id: 'cm-table-meta', style: { marginBottom: '10px' } }, ['']);

            const mergedCard = el('div', { className: 'cm-card cm-span-12' }, [
                el('h3', null, ['统计明细']),
                tableMeta,
                tableWrap,
            ]);
            grid.appendChild(mergedCard);

            container.appendChild(controls);
            container.appendChild(grid);

            placePaginationAndDashboard(root, container);

            function buildRowsFromLegacy(data) {
                const defs = [
                    { metric: 'sales_download', metric_label: '销售下载', items: data.top_sales_by_download || [] },
                    { metric: 'case_download', metric_label: '案例下载', items: data.top_cases_by_download || [] },
                    { metric: 'case_view', metric_label: '案例查看', items: data.top_cases_by_view || [] },
                    { metric: 'tag_filter', metric_label: '标签筛选', items: data.top_tags_by_filter || [] },
                ];
                const rows = [];
                defs.forEach(d => {
                    (d.items || []).forEach(i => {
                        rows.push({ metric: d.metric, metric_label: d.metric_label, name: i.name, count: i.count });
                    });
                });
                return rows;
            }

            function renderRows(rows, total) {
                tableBody.innerHTML = '';
                const frag = document.createDocumentFragment();
                if (!rows || !rows.length) {
                    frag.appendChild(
                        el('tr', null, [
                            el('td', { colspan: '3', className: 'cm-table__empty' }, ['暂无数据']),
                        ])
                    );
                    tableBody.appendChild(frag);
                    tableMeta.textContent = total ? `共 ${total} 条，当前筛选无匹配` : '暂无数据';
                    return;
                }
                rows.forEach(r => {
                    frag.appendChild(
                        el('tr', null, [
                            el('td', { className: 'cm-table__metric' }, [String(r.metric_label || r.metric || '')]),
                            el('td', { className: 'cm-table__name', title: String(r.name || '') }, [String(r.name || '')]),
                            el('td', { className: 'cm-table__count' }, [String(r.count || 0)]),
                        ])
                    );
                });
                tableBody.appendChild(frag);
                tableMeta.textContent = total ? `共 ${total} 条，展示 ${rows.length} 条` : `展示 ${rows.length} 条`;
            }

            async function refresh() {
                const days = select.value || '30';
                rangeText.textContent = '加载中...';
                try {
                    const params = new URLSearchParams();
                    params.set('days', String(days));
                    params.set('top_n', String(topNSelect.value || '50'));

                    const metric = metricSelect.value || 'all';
                    if (metric && metric !== 'all') {
                        params.set('metrics', metric);
                    }

                    const topN = parseInt(topNSelect.value || '50', 10);
                    const est = metric && metric !== 'all' ? topN : (topN * 4);
                    params.set('limit', String(est));

                    const data = await loadStats(params);
                    rangeText.textContent = `${data.range.start} ~ ${data.range.end}`;

                    const rows = data.rows || buildRowsFromLegacy(data);
                    renderRows(rows, data.rows_total || rows.length);
                } catch (e) {
                    rangeText.textContent = '加载失败：' + (e && e.message ? e.message : String(e));
                }
            }

            let refreshTimer = null;
            function scheduleRefresh(delay) {
                if (refreshTimer) clearTimeout(refreshTimer);
                refreshTimer = setTimeout(refresh, typeof delay === 'number' ? delay : 250);
            }

            select.addEventListener('change', () => scheduleRefresh(0));
            topNSelect.addEventListener('change', () => scheduleRefresh(0));
            metricSelect.addEventListener('change', () => scheduleRefresh(0));
            refresh();
        }

        document.addEventListener('DOMContentLoaded', function() {
            if (!isDownloadRecordDashboardPage()) return;
            const root = document.querySelector('.nice-padding') || document.querySelector('#content') || document.body;
            if (!root) return;
            mountDashboard(root);
        });
    })();
    </script>
    """
    return js_code


from django.template.response import TemplateResponse
from django.core.paginator import Paginator
from django.urls import reverse
from django.utils.text import slugify
import urllib.parse


# 在 caseManager/wagtail_hooks.py 中修改 FileManagementViewSet 的 index 方法

# 修改 FileManagementViewSet 的 index 方法

class FileManagementViewSet(SnippetViewSet):
    """文件管理模型 - 标准Wagtail admin界面"""
    model = FileManagement
    menu_label = "文件管理"
    icon = "doc-full"
    list_display = ["cover_image_preview", "file_name", "file_type", "file_size", "upload_time"]
    list_filter = ["file_type"]
    search_fields = ["file_name", "related_project__project_name"]
    list_per_page = 20


class FileManagementFolderIndexView(IndexView):
    template_name = "case_manager/filemanagement_tree.html"

    def _parse_year_month(self, project):
        raw = (getattr(project, "create_time", None) or getattr(project, "project_date", None) or "").strip()
        if not raw:
            return None, None

        candidates = [raw]
        if "T" in raw:
            candidates.append(raw.replace("T", " "))
        if " " in raw:
            candidates.append(raw.split(" ")[0])

        for value in candidates:
            value = value.strip()
            if not value:
                continue
            for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y-%m", "%Y/%m"):
                try:
                    dt = datetime.strptime(value[:10], fmt)
                    return str(dt.year), f"{dt.month:02d}"
                except Exception:
                    continue

            try:
                parts = value.replace("/", "-").split("-")
                if len(parts) >= 2 and len(parts[0]) == 4:
                    year = parts[0]
                    month = parts[1].zfill(2)
                    if year.isdigit() and month.isdigit():
                        return year, month
            except Exception:
                continue

        return None, None

    def _get_primary_plate_name(self, project):
        plate_raw = (getattr(project, "plate", None) or "").strip()
        if not plate_raw:
            return "未分类"
        parts = [p.strip() for p in plate_raw.split("|||") if p.strip()]
        return parts[0] if parts else "未分类"

    def _normalize_upload_url(self, url):
        if not url:
            return url
        url = str(url).strip()
        if not url:
            return url
        if url.startswith(("http://", "https://")):
            return url
        if url.startswith("/Upload/File/"):
            return url
        if url.startswith("/Upload/Upload/File/"):
            return url.replace("/Upload/Upload/File/", "/Upload/File/")
        if url.startswith("Upload/File/"):
            return "/" + url
        if url.startswith("File/"):
            return f"{settings.MEDIA_URL}{url}"
        if url.startswith("/"):
            return url
        return f"{settings.MEDIA_URL}{url}"

    def get_base_queryset(self):
        qs = super().get_base_queryset().select_related("related_project")
        project_id = (self.request.GET.get("project_id") or "").strip()
        if not project_id:
            return qs.none()
        qs = qs.filter(related_project_id=project_id)

        search_query = (self.request.GET.get("q") or "").strip()
        if search_query:
            qs = qs.filter(
                Q(file_name__icontains=search_query) | Q(file_type__icontains=search_query)
            )
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        request = self.request

        current_plate = (request.GET.get("plate") or "").strip()
        current_year = (request.GET.get("year") or "").strip()
        current_project_id = (request.GET.get("project_id") or "").strip()
        search_query = (request.GET.get("q") or "").strip()
        project_query = (request.GET.get("project_q") or "").strip()

        sections = list(BusinessSection.objects.all().only("business_name", "sort").order_by("sort"))
        section_order = {s.business_name: (s.sort or 0) for s in sections if s.business_name}

        projects = list(
            Project.objects.all()
            .only("id", "project_name", "project_number", "plate", "create_time", "project_date")
        )

        file_counts = dict(
            FileManagement.objects.values("related_project_id")
            .annotate(c=models.Count("id"))
            .values_list("related_project_id", "c")
        )
        case_counts = dict(
            CaseManagement.objects.values("related_project_id")
            .annotate(c=models.Count("original_id"))
            .values_list("related_project_id", "c")
        )

        tree = {}
        for p in projects:
            plate_name = self._get_primary_plate_name(p)
            year, month = self._parse_year_month(p)
            if not year:
                year = "未知年份"
            tree.setdefault(plate_name, {}).setdefault(year, []).append(p)

        def plate_sort_key(name):
            if name == "未分类":
                return (10**9, name)
            if name == "未知业务板块":
                return (10**9 - 1, name)
            return (section_order.get(name, 10**6), name)

        plate_nodes = []
        for plate_name in sorted(tree.keys(), key=plate_sort_key):
            year_nodes = []
            for year in sorted(tree[plate_name].keys(), reverse=True):
                project_nodes = []
                for p in sorted(
                    tree[plate_name][year],
                    key=lambda x: (x.project_name or "", x.project_number or "", str(x.id)),
                ):
                    pid = str(p.id)
                    project_nodes.append(
                        {
                            "id": pid,
                            "name": p.project_name or "未命名项目",
                            "number": p.project_number or "",
                            "file_count": int(file_counts.get(pid, 0) or 0),
                            "case_count": int(case_counts.get(pid, 0) or 0),
                        }
                    )
                year_nodes.append(
                    {
                        "year": year,
                        "projects": project_nodes,
                        "count": len(project_nodes),
                    }
                )
            plate_nodes.append(
                {
                    "plate": plate_name,
                    "years": year_nodes,
                    "count": sum(y["count"] for y in year_nodes),
                }
            )

        def build_url(**params):
            base = request.path
            query = {k: v for k, v in params.items() if v}
            if not query:
                return base
            return f"{base}?{urllib.parse.urlencode(query)}"

        current_folder_url = build_url(
            plate=current_plate,
            year=current_year,
            project_id=current_project_id,
        )

        parent_url = ""
        if current_project_id:
            parent_url = build_url(plate=current_plate, year=current_year)
        elif current_year:
            parent_url = build_url(plate=current_plate)
        elif current_plate:
            parent_url = build_url()

        query_without_page = request.GET.copy()
        query_without_page.pop("page", None)
        query_without_page.pop("case_page", None)
        query_without_page.pop("folder_page", None)
        querystring_without_page = query_without_page.urlencode()

        breadcrumbs = [{"label": "业务板块", "url": build_url()}]
        if current_plate:
            breadcrumbs.append({"label": current_plate, "url": build_url(plate=current_plate)})
        if current_year:
            breadcrumbs.append(
                {"label": current_year, "url": build_url(plate=current_plate, year=current_year)}
            )

        selected_project = None
        if current_project_id:
            selected_project = (
                Project.objects.filter(id=current_project_id)
                .only("id", "project_name", "project_number", "plate", "create_time", "project_date", "project_type")
                .first()
            )
            if selected_project:
                breadcrumbs.append({"label": selected_project.project_name or "未命名项目"})

        folder_items = []
        if not current_plate:
            for plate in plate_nodes:
                folder_items.append(
                    {
                        "type": "plate",
                        "name": plate["plate"],
                        "count": plate["count"],
                        "url": build_url(plate=plate["plate"]),
                    }
                )
        elif current_plate and not current_year:
            plate_node = next((p for p in plate_nodes if p["plate"] == current_plate), None)
            if plate_node:
                for y in plate_node["years"]:
                    folder_items.append(
                        {
                            "type": "year",
                            "name": y["year"],
                            "count": y["count"],
                            "url": build_url(plate=current_plate, year=y["year"]),
                        }
                    )
        elif current_plate and current_year and not current_project_id:
            plate_node = next((p for p in plate_nodes if p["plate"] == current_plate), None)
            year_node = None
            if plate_node:
                year_node = next((y for y in plate_node["years"] if y["year"] == current_year), None)
            if year_node:
                for proj in year_node["projects"]:
                    folder_items.append(
                        {
                            "type": "project",
                            "name": proj["name"],
                            "number": proj["number"],
                            "file_count": proj["file_count"],
                            "case_count": proj["case_count"],
                            "url": build_url(
                                plate=current_plate,
                                year=current_year,
                                project_id=proj["id"],
                            ),
                        }
                    )

            if project_query:
                lowered = project_query.lower()

                def _match(item):
                    if item.get("type") != "project":
                        return True
                    name = (item.get("name") or "").lower()
                    number = (item.get("number") or "").lower()
                    return lowered in name or lowered in number

                folder_items = [item for item in folder_items if _match(item)]

        folder_page_obj = None
        if not current_project_id:
            folder_paginator = Paginator(folder_items, 24)
            folder_page_number = request.GET.get("folder_page") or "1"
            try:
                folder_page_obj = folder_paginator.get_page(folder_page_number)
            except Exception:
                folder_page_obj = folder_paginator.get_page(1)

        cases_page_obj = None
        if selected_project:
            cases_qs = (
                CaseManagement.objects.filter(related_project_id=str(selected_project.id))
                .only("original_id", "name", "case_code", "case_type", "create_time")
                .order_by("-create_time")
            )
            cases_paginator = Paginator(cases_qs, 20)
            cases_page_number = request.GET.get("case_page") or "1"
            try:
                cases_page_obj = cases_paginator.get_page(cases_page_number)
            except Exception:
                cases_page_obj = cases_paginator.get_page(1)

        context.update(
            {
                "plate_nodes": plate_nodes,
                "folder_items": folder_items,
                "folder_page_obj": folder_page_obj,
                "breadcrumbs": breadcrumbs,
                "current_plate": current_plate,
                "current_year": current_year,
                "current_project_id": current_project_id,
                "search_query": search_query,
                "project_query": project_query,
                "current_folder_url": current_folder_url,
                "parent_url": parent_url,
                "querystring_without_page": querystring_without_page,
                "selected_project": selected_project,
                "cases_page_obj": cases_page_obj,
                "files_count_for_selected_project": int(file_counts.get(str(current_project_id), 0) or 0)
                if current_project_id
                else 0,
                "cases_count_for_selected_project": int(case_counts.get(str(current_project_id), 0) or 0)
                if current_project_id
                else 0,
            }
        )

        if current_project_id and "page_obj" in context and context["page_obj"]:
            for f in context["page_obj"]:
                f.preview_url = self._normalize_upload_url(getattr(f, "file_url", None))
        return context


FileManagementViewSet.index_view_class = FileManagementFolderIndexView
FileManagementViewSet.index_template_name = "case_manager/filemanagement_tree.html"


class BusinessSectionViewSet(SnippetViewSet):
    model = BusinessSection
    menu_label = "业务模块"
    icon = "cog"
    list_display = ( "business_name", "sort", "short")
    list_filter = ("parent_id",)
    search_fields = ("id", "business_name", "short")


# class TagManagementViewSet(SnippetViewSet):
#     model = TagManagement
#     menu_label = "标签管理"
#     icon = "tag"
#     list_display = ("tag_name", "plate", "sort", "state")
#     list_filter = ("tag_level", "state")
#     search_fields = ("tag_name",)
#
#     def get_queryset(self, request):
#         return TagManagement.objects.all().order_by('tree_id', 'lft')


class PromptTitlePermissionPolicy(ModelPermissionPolicy):
    def user_has_permission(self, user, action):
        if action == 'delete':
            return False
        return super().user_has_permission(user, action)

    def user_has_permission_for_instance(self, user, action, instance):
        if action == 'delete':
            return False
        return super().user_has_permission_for_instance(user, action, instance)


class PromptTitleViewSet(SnippetViewSet):
    model = PromptTitle
    menu_label = "提示标题"
    icon = "help"
    list_display = ("cover_image_preview", "location", "title")
    search_fields = ("id", "title", "location")
    form_class = PromptTitle.base_form
    edit_handler = PromptTitle.edit_handler

    @property
    def permission_policy(self):
        return PromptTitlePermissionPolicy(self.model)

    class PromptTitleCreateView(CreateView):
        def get_form_kwargs(self):
            kwargs = super().get_form_kwargs()
            kwargs["request"] = self.request
            return kwargs

    class PromptTitleEditView(EditView):
        def get_form_kwargs(self):
            kwargs = super().get_form_kwargs()
            kwargs["request"] = self.request
            return kwargs

    add_view_class = PromptTitleCreateView
    edit_view_class = PromptTitleEditView

    def get_form_class(self, for_update=False):
        return self.form_class


# 修改 TagManagementViewSet 以支持树形视图
class TreeTagManagementViewSet(SnippetViewSet):
    model = TagManagement
    menu_label = "标签管理"
    icon = "tag"
    list_display = ("tag_name", "plate", "sort", "state")
    list_filter = ("tag_level", "state")
    search_fields = ("tag_name",)




    def has_children_display(self, obj):
        """在列表中显示是否有子标签"""
        if obj.has_children:
            return format_html('<span style="color: green;">✓</span>')
        return format_html('<span style="color: red;">✗</span>')

    has_children_display.short_description = "有子标签"

register_snippet(TreeTagManagementViewSet)



# 注册所有 SnippetViewSet
register_snippet(CaseManagementViewSet)
register_snippet(ProjectViewSet)
register_snippet(DownloadRecordViewSet)
register_snippet(FileManagementViewSet)

register_snippet(BusinessSectionViewSet)
# register_snippet(TagManagementViewSet)
register_snippet(PromptTitleViewSet)


# 创建直接访问的菜单项
@hooks.register('register_admin_menu_item')
def register_case_management_menu_item():
    return MenuItem(_('案例管理'), '/admin/snippets/caseManager/casemanagement/', icon_name='doc-full', order=200)


@hooks.register('register_admin_menu_item')
def register_project_menu_item():
    return MenuItem(_('项目管理'), '/admin/snippets/caseManager/project/', icon_name='doc-full', order=201)


@hooks.register('register_admin_menu_item')
def register_download_record_menu_item():
    return MenuItem(_('下载记录'), '/admin/snippets/caseManager/downloadrecord/', icon_name='download', order=202)


@hooks.register('register_admin_menu_item')
def register_download_record_stats_menu_item():
    return MenuItem(_('下载记录统计'), '/admin/caseManager/downloadrecord-stats/', icon_name='download', order=203)


@hooks.register('register_admin_menu_item')
def register_file_management_menu_item():
    return MenuItem(_('文件管理'), '/admin/snippets/caseManager/filemanagement/', icon_name='doc-full', order=204)


@hooks.register('register_admin_menu_item')
def register_business_section_menu_item():
    return MenuItem(_('业务模块'), '/admin/snippets/caseManager/businesssection/', icon_name='cog', order=205)


@hooks.register('register_admin_menu_item')
def register_tag_management_menu_item():
    return MenuItem(_('标签管理'), '/admin/snippets/caseManager/tagmanagement/', icon_name='tag', order=206)


@hooks.register('register_admin_menu_item')
def register_prompt_title_menu_item():
    return MenuItem(_('提示标题'), '/admin/snippets/caseManager/prompttitle/', icon_name='help', order=207)


# ------------------在 wagtail_hooks.py 中添加菜单过滤方法 # 只有真正的超级用户才能看到所有菜单
@hooks.register('construct_main_menu')
def completely_restrict_menu_items(request, menu_items):
    # 只有真正的超级用户才能看到所有菜单
    if request.user.is_superuser:
        return menu_items

    # 检查用户是否在特定的管理员组中
    if request.user.groups.filter(name='内容管理员').exists():
        # 完全重建菜单项列表
        from wagtail.admin.menu import MenuItem

        custom_menu_items = [
            MenuItem(_('案例管理'), '/admin/snippets/caseManager/casemanagement/', icon_name='doc-full', order=100),
            MenuItem(_('项目管理'), '/admin/snippets/caseManager/project/', icon_name='doc-full', order=101),
            MenuItem(_('下载记录'), '/admin/snippets/caseManager/downloadrecord/', icon_name='download', order=102),
            MenuItem(_('下载记录统计'), '/admin/caseManager/downloadrecord-stats/', icon_name='download', order=103),
            MenuItem(_('文件管理'), '/admin/snippets/caseManager/filemanagement/', icon_name='doc-full', order=104),
            MenuItem(_('业务模块'), '/admin/snippets/caseManager/businesssection/', icon_name='cog', order=105),
            MenuItem(_('标签管理'), '/admin/snippets/caseManager/tagmanagement/', icon_name='tag', order=106),
            MenuItem(_('提示标题'), '/admin/snippets/caseManager/prompttitle/', icon_name='help', order=107),
            MenuItem(_('用户'), '/admin/users/', icon_name='user', order=200),
            MenuItem(_('组'), '/admin/groups/', icon_name='group', order=201),
            MenuItem(_('网站历史'), '/admin/reports/site-history/', icon_name='history', order=300),
        ]

        return custom_menu_items

    # 对于其他用户，返回原始菜单项
    return menu_items



@hooks.register('insert_global_admin_css')
def add_case_material_css():
    css = """
    <style>
    .case-material-tabs-container {
        display: flex;
        border-bottom: 1px solid #e6e6e6;
        background: #f8f8f8;
        padding: 0 10px;
        overflow-x: auto;
        margin-bottom: 20px;
    }

    .case-material-tab {
        display: flex;
        align-items: center;
        padding: 8px 15px;
        background: #fff;
        border: 1px solid #e6e6e6;
        border-bottom: none;
        margin-right: 5px;
        border-radius: 3px 3px 0 0;
        font-weight: 500;
        transition: all 0.2s;
        text-decoration: none;
        color: #333;
        white-space: nowrap;
        position: relative;
        cursor: pointer;
    }

    .case-material-tab:hover {
        background: #f0f0f0;
        color: #007d7e;
    }

    .case-material-tab.active {
        background: #fff;
        border-bottom: 1px solid #fff;
        color: #007d7e;
        margin-bottom: -1px;
    }

    .case-material-tab.active::after {
        content: '';
        position: absolute;
        bottom: -1px;
        left: 0;
        right: 0;
        height: 2px;
        background: #007d7e;
    }

    .tab-close {
        margin-left: 8px;
        cursor: pointer;
        color: #999;
        font-size: 14px;
        line-height: 1;
        padding: 2px;
        border-radius: 2px;
    }

    .tab-close:hover {
        background: #e6e6e6;
        color: #333;
    }
    </style>
    """
    return css
# ------------------------------------------------------



# ------------------------添加菜单项点击处理
@hooks.register('insert_global_admin_js')
def add_menu_click_handler():
    js_code = """
    <script>
    // 处理菜单项点击，添加标签页
    document.addEventListener('DOMContentLoaded', function() {
        // 为左侧菜单项添加点击事件
        const menuLinks = document.querySelectorAll('.nav-main a[href*="/admin/snippets/caseManager/"], .nav-main a[href*="/admin/caseManager/"]');
        menuLinks.forEach(link => {
            link.addEventListener('click', function(e) {
                // 检查是否已存在标签页系统
                const tabsContainer = document.getElementById('case-material-tabs-container');
                if (!tabsContainer) {
                    // 如果没有标签页系统，让浏览器正常跳转
                    return;
                }

                // 获取目标URL和标题
                const url = this.getAttribute('href');
                const title = this.textContent.trim();

                // 检查是否已存在该标签页
                const existingTab = tabsContainer.querySelector(`a[href="${url}"]`);
                if (existingTab) {
                    // 如果已存在，激活它并阻止默认跳转
                    e.preventDefault();

                    // 移除所有标签页的 active 类
                    tabsContainer.querySelectorAll('.case-material-tab').forEach(tab => {
                        tab.classList.remove('active');
                    });

                    // 添加 active 类到目标标签页
                    existingTab.classList.add('active');

                    // 跳转到目标URL
                    window.location.href = url;
                } else {
                    // 如果不存在，创建新标签页
                    e.preventDefault();

                    // 创建新标签页
                    const tabElement = document.createElement('a');
                    tabElement.href = url;
                    tabElement.className = 'case-material-tab active';

                    // 标签页标题
                    const titleSpan = document.createElement('span');
                    titleSpan.textContent = title;
                    titleSpan.className = 'tab-title';

                    // 关闭按钮
                    const closeBtn = document.createElement('span');
                    closeBtn.textContent = '×';
                    closeBtn.className = 'tab-close';
                    closeBtn.addEventListener('click', function(e) {
                        e.preventDefault();
                        e.stopPropagation();

                        // 如果这是最后一个标签页，不关闭
                        if (tabsContainer.children.length <= 1) {
                            return;
                        }

                        // 移除标签页
                        tabElement.remove();

                        // 如果关闭的是当前激活的标签页，激活另一个标签页
                        if (tabElement.classList.contains('active')) {
                            const remainingTabs = tabsContainer.querySelectorAll('.case-material-tab');
                            if (remainingTabs.length > 0) {
                                // 激活最后一个标签页
                                const lastTab = remainingTabs[remainingTabs.length - 1];
                                lastTab.classList.add('active');
                                window.location.href = lastTab.href;
                            }
                        }
                    });

                    tabElement.appendChild(titleSpan);
                    tabElement.appendChild(closeBtn);

                    // 点击标签页事件
                    tabElement.addEventListener('click', function(e) {
                        // 如果点击的是关闭按钮，不处理
                        if (e.target.classList.contains('tab-close')) {
                            return;
                        }

                        // 如果已经是当前标签页，不处理
                        if (this.classList.contains('active')) {
                            e.preventDefault();
                            return;
                        }

                        // 移除所有标签页的 active 类
                        tabsContainer.querySelectorAll('.case-material-tab').forEach(tab => {
                            tab.classList.remove('active');
                        });

                        // 添加 active 类到当前标签页
                        this.classList.add('active');

                        // 让浏览器正常跳转
                        // 不阻止默认行为
                    });

                    // 移除所有标签页的 active 类
                    tabsContainer.querySelectorAll('.case-material-tab').forEach(tab => {
                        tab.classList.remove('active');
                    });

                    // 添加到容器
                    tabsContainer.appendChild(tabElement);

                    // 跳转到目标URL
                    window.location.href = url;
                }
            });
        });
    });
    </script>
    """
    return js_code


# --------------------点击左侧菜单栏出现导航栏
@hooks.register('insert_global_admin_js')
def add_menu_click_handler():
    js_code = """
    <script>
    // 处理菜单项点击，添加标签页
    document.addEventListener('DOMContentLoaded', function() {
        // 为左侧菜单项添加点击事件
        const menuLinks = document.querySelectorAll('.nav-main a[href*="/admin/snippets/caseManager/"], .nav-main a[href*="/admin/caseManager/"]');
        menuLinks.forEach(link => {
            link.addEventListener('click', function(e) {
                // 检查是否已存在标签页系统
                const tabsContainer = document.getElementById('case-material-tabs-container');
                if (!tabsContainer) {
                    // 如果没有标签页系统，让浏览器正常跳转
                    return;
                }

                // 获取目标URL和标题
                const url = this.getAttribute('href');
                const title = this.textContent.trim();

                // 检查是否已存在该标签页
                const existingTab = tabsContainer.querySelector(`a[href="${url}"]`);
                if (existingTab) {
                    // 如果已存在，激活它并阻止默认跳转
                    e.preventDefault();

                    // 移除所有标签页的 active 类
                    tabsContainer.querySelectorAll('.case-material-tab').forEach(tab => {
                        tab.classList.remove('active');
                    });

                    // 添加 active 类到目标标签页
                    existingTab.classList.add('active');

                    // 跳转到目标URL
                    window.location.href = url;
                } else {
                    // 如果不存在，创建新标签页
                    e.preventDefault();

                    // 创建新标签页
                    const tabElement = document.createElement('a');
                    tabElement.href = url;
                    tabElement.className = 'case-material-tab active';
                    tabElement.dataset.url = url;

                    // 标签页标题
                    const titleSpan = document.createElement('span');
                    titleSpan.textContent = title;
                    titleSpan.className = 'tab-title';

                    // 关闭按钮
                    const closeBtn = document.createElement('span');
                    closeBtn.textContent = '×';
                    closeBtn.className = 'tab-close';
                    closeBtn.addEventListener('click', function(e) {
                        e.preventDefault();
                        e.stopPropagation();

                        // 如果这是最后一个标签页，不关闭
                        if (tabsContainer.children.length <= 1) {
                            return;
                        }

                        // 检查是否关闭的是当前激活的标签页
                        const isActiveTab = tabElement.classList.contains('active');

                        // 移除标签页
                        tabElement.remove();

                        // 如果关闭的是当前激活的标签页，激活另一个标签页
                        if (isActiveTab) {
                            const remainingTabs = tabsContainer.querySelectorAll('.case-material-tab');
                            if (remainingTabs.length > 0) {
                                // 尝试找到与当前URL匹配的标签页
                                let targetTab = null;
                                for (let i = 0; i < remainingTabs.length; i++) {
                                    if (remainingTabs[i].dataset.url === window.location.pathname) {
                                        targetTab = remainingTabs[i];
                                        break;
                                    }
                                }

                                // 如果没有找到匹配的，使用最后一个标签页
                                if (!targetTab) {
                                    targetTab = remainingTabs[remainingTabs.length - 1];
                                }

                                // 激活选中的标签页
                                targetTab.classList.add('active');

                                // 只有当目标标签页不是当前页面时才跳转
                                if (targetTab.dataset.url !== window.location.pathname) {
                                    window.location.href = targetTab.dataset.url;
                                }
                            }
                        }
                    });

                    tabElement.appendChild(titleSpan);
                    tabElement.appendChild(closeBtn);

                    // 点击标签页事件
                    tabElement.addEventListener('click', function(e) {
                        // 如果点击的是关闭按钮，不处理
                        if (e.target.classList.contains('tab-close')) {
                            return;
                        }

                        // 如果已经是当前标签页，不处理
                        if (this.classList.contains('active')) {
                            e.preventDefault();
                            return;
                        }

                        // 移除所有标签页的 active 类
                        tabsContainer.querySelectorAll('.case-material-tab').forEach(tab => {
                            tab.classList.remove('active');
                        });

                        // 添加 active 类到当前标签页
                        this.classList.add('active');

                        // 让浏览器正常跳转
                        // 不阻止默认行为
                    });

                    // 移除所有标签页的 active 类
                    tabsContainer.querySelectorAll('.case-material-tab').forEach(tab => {
                        tab.classList.remove('active');
                    });

                    // 添加到容器
                    tabsContainer.appendChild(tabElement);

                    // 跳转到目标URL
                    window.location.href = url;
                }
            });
        });
    });
    </script>
    """
    return js_code

# -------------------替换 add_case_material_tabs 函数中的关闭按钮事件处理部分
@hooks.register('insert_global_admin_js')
def add_case_material_tabs():
    js_code = """
    <script>
    document.addEventListener('DOMContentLoaded', function() {
        // 检查当前页面是否是案例素材管理页面
        if (!window.location.pathname.includes('/admin/snippets/caseManager/') && !window.location.pathname.includes('/admin/caseManager/downloadrecord-stats/')) {
            return;
        }

        // 创建标签页容器
        let tabsContainer = document.getElementById('case-material-tabs-container');
        if (!tabsContainer) {
            tabsContainer = document.createElement('div');
            tabsContainer.id = 'case-material-tabs-container';
            tabsContainer.className = 'case-material-tabs-container';

            const header = document.querySelector('header');
            if (header) {
                header.parentNode.insertBefore(tabsContainer, header.nextSibling);
            }
        }

        // 清空现有标签页，避免重复
        tabsContainer.innerHTML = '';

        // 定义所有可用的标签页
        const availableTabs = [
            { url: '/admin/snippets/caseManager/casemanagement/', title: '案例管理' },
            { url: '/admin/snippets/caseManager/project/', title: '项目管理' },
            { url: '/admin/snippets/caseManager/downloadrecord/', title: '下载记录' },
            { url: '/admin/caseManager/downloadrecord-stats/', title: '下载记录统计' },
            { url: '/admin/snippets/caseManager/filemanagement/', title: '文件管理' },
            { url: '/admin/snippets/caseManager/businesssection/', title: '业务模块' },
            { url: '/admin/snippets/caseManager/tagmanagement/', title: '标签管理' },
            { url: '/admin/snippets/caseManager/prompttitle/', title: '提示标题' }
        ];

        // 获取当前路径
        const currentPath = window.location.pathname;

        // 为每个标签页创建元素
        availableTabs.forEach(tab => {
            const tabElement = document.createElement('a');
            tabElement.href = tab.url;
            tabElement.className = 'case-material-tab';

            // 如果是当前页面，添加 active 类
            if (tab.url === currentPath) {
                tabElement.classList.add('active');
            }

            // 标签页标题
            const titleSpan = document.createElement('span');
            titleSpan.textContent = tab.title;
            titleSpan.className = 'tab-title';

            // 关闭按钮
            const closeBtn = document.createElement('span');
            closeBtn.textContent = '×';
            closeBtn.className = 'tab-close';
            closeBtn.addEventListener('click', function(e) {
                e.preventDefault();
                e.stopPropagation();

                // 检查是否关闭的是当前激活的标签页
                const isActiveTab = tabElement.classList.contains('active');

                // 移除标签页
                tabElement.remove();

                // 检查是否还有剩余的标签页
                const remainingTabs = tabsContainer.querySelectorAll('.case-material-tab');

                if (remainingTabs.length === 0) {
                    // 如果没有标签页了，跳转到管理首页
                    window.location.href = '/admin/';
                } else if (isActiveTab) {
                    // 如果关闭的是当前激活的标签页，激活另一个标签页
                    const lastTab = remainingTabs[remainingTabs.length - 1];
                    lastTab.classList.add('active');
                    // 注意：这里不进行跳转，只是更新激活状态
                }
            });

            tabElement.appendChild(titleSpan);
            tabElement.appendChild(closeBtn);

            // 点击标签页事件
            tabElement.addEventListener('click', function(e) {
                // 如果点击的是关闭按钮，不处理
                if (e.target.classList.contains('tab-close')) {
                    return;
                }

                // 如果已经是当前标签页，不处理
                if (this.classList.contains('active')) {
                    e.preventDefault();
                    return;
                }

                // 让浏览器正常跳转
            });

            // 添加到容器
            tabsContainer.appendChild(tabElement);
        });
    });
    </script>
    """
    return js_code

#------------横向标签过滤器-----------------------
# 然后修改横向标签过滤器的CSS和JavaScript
@hooks.register('insert_global_admin_css')
def add_horizontal_tag_css():
    css = """
    <style>
    /* 横向标签过滤器整体样式 */
    #horizontal-tag-filter {
        background: #fff;
        border: 1px solid #e6e6e6;
        border-radius: 8px;
        padding: 20px;
        margin-bottom: 30px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
    }

    #horizontal-tag-filter h3 {
        margin: 0 0 20px 0;
        font-size: 16px;
        font-weight: 600;
        color: #333;
        padding-bottom: 12px;
        border-bottom: 1px solid #f0f0f0;
    }

    /* 已选标签区域样式 */
    .selected-tags-area {
        margin-bottom: 25px;
        padding-bottom: 20px;
        border-bottom: 1px solid #f0f0f0;
    }

    .selected-tags-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 15px;
    }

    .selected-tags-header h4 {
        margin: 0;
        font-size: 14px;
        font-weight: 600;
        color: #666;
    }

    .clear-selected-btn {
        background: none;
        border: none;
        color: #ff4d4f;
        font-size: 12px;
        cursor: pointer;
        padding: 4px 8px;
        border-radius: 3px;
        transition: all 0.2s;
    }

    .clear-selected-btn:hover {
        background: #fff2f0;
    }

    .selected-tags-container {
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
        min-height: 40px;
        background: #fafafa;
        padding: 15px;
        border-radius: 6px;
        border: 1px solid #f0f0f0;
    }

    .selected-tag {
        display: inline-flex;
        align-items: center;
        padding: 6px 12px;
        background: #007d7e;
        color: white;
        border-radius: 4px;
        font-size: 12px;
        line-height: 1;
        animation: fadeIn 0.3s;
    }

    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(-5px); }
        to { opacity: 1; transform: translateY(0); }
    }

    .selected-tag .tag-remove {
        margin-left: 6px;
        cursor: pointer;
        font-size: 14px;
        line-height: 1;
        padding: 0 2px;
        border-radius: 2px;
        transition: background 0.2s;
    }

    .selected-tag .tag-remove:hover {
        background: rgba(255,255,255,0.2);
    }

    .no-selected-tags {
        color: #999;
        font-size: 13px;
        font-style: italic;
    }

    /* 三级标签结构样式 */
    .three-level-tag-group {
        transition: all 0.3s ease;
    }

    .three-level-tag-group:hover {
        box-shadow: 0 4px 12px rgba(0,0,0,0.08);
    }

    .top-level-header {
        position: relative;
        padding-left: 15px;
        margin-bottom: 10px;
    }

    .top-level-header::before {
        content: '';
        position: absolute;
        left: 0;
        top: 50%;
        transform: translateY(-50%);
        width: 4px;
        height: 16px;
        background: #007d7e;
        border-radius: 2px;
    }

    .level2-header {
        position: relative;
        padding-left: 30px;
        font-weight: 500;
        margin-bottom: 8px;
    }

    .level2-header::before {
        content: '';
        position: absolute;
        left: 15px;
        top: 50%;
        transform: translateY(-50%);
        width: 3px;
        height: 14px;
        background: #40a9ff;
        border-radius: 1px;
    }

    .level3-tags-container {
        padding-left: 45px;
        margin-bottom: 15px;
    }

    /* 三级标签下拉框样式 */
    .level3-dropdown {
        position: absolute;
        z-index: 1000;
        background: white;
        border: 1px solid #e6e6e6;
        border-radius: 6px;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.1);
        padding: 10px;
        min-width: 200px;
        max-width: 400px;
        opacity: 0;
        visibility: hidden;
        transition: opacity 0.2s ease-out, visibility 0.2s ease-out;
        animation: dropdownFadeIn 0.2s ease-out;
    }
    
    .level3-dropdown.visible {
        opacity: 1;
        visibility: visible;
    }

    .tag-hover-indicator {
        font-size: 12px;
        color: #007d7e;
    }

    .level3-tag {
        position: relative;
        z-index: 1001;
    }

    @keyframes dropdownFadeIn {
        from { opacity: 0; transform: translateY(-5px); }
        to { opacity: 1; transform: translateY(0); }
    }

    .level3-dropdown::after {
        content: '';
        position: absolute;
        top: -8px;
        left: 30px;
        width: 0;
        height: 0;
        border-left: 8px solid transparent;
        border-right: 8px solid transparent;
        border-bottom: 8px solid white;
    }

    .level3-dropdown::before {
        content: '';
        position: absolute;
        top: -9px;
        left: 29px;
        width: 0;
        height: 0;
        border-left: 9px solid transparent;
        border-right: 9px solid transparent;
        border-bottom: 9px solid #e6e6e6;
    }

    .level3-dropdown-content {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
    }

    .level3-dropdown-title {
        font-size: 12px;
        color: #666;
        margin-bottom: 8px;
        padding-bottom: 5px;
        border-bottom: 1px solid #f0f0f0;
    }

    /* 标签按钮样式 */
    .horizontal-tag {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        padding: 8px 16px;
        background: white;
        border: 1px solid #d9d9d9;
        border-radius: 4px;
        cursor: pointer;
        transition: all 0.3s cubic-bezier(0.645, 0.045, 0.355, 1);
        font-size: 13px;
        color: #333;
        user-select: none;
        line-height: 1;
        height: 32px;
        box-sizing: border-box;
        white-space: nowrap;
    }

    .horizontal-tag:hover {
        color: #007d7e;
        border-color: #007d7e;
        transform: translateY(-1px);
        box-shadow: 0 2px 8px rgba(0, 125, 126, 0.2);
    }

    .horizontal-tag.selected {
        background: #007d7e;
        color: white;
        border-color: #007d7e;
        box-shadow: 0 2px 8px rgba(0, 125, 126, 0.3);
    }

    .horizontal-tag.selected:hover {
        background: #009999;
        border-color: #009999;
        box-shadow: 0 2px 12px rgba(0, 125, 126, 0.4);
    }

    /* 加载状态 */
    .loading-indicator {
        display: inline-block;
        width: 16px;
        height: 16px;
        border: 2px solid #f3f3f3;
        border-top: 2px solid #007d7e;
        border-radius: 50%;
        animation: spin 1s linear infinite;
        margin-right: 8px;
    }

    @keyframes spin {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }

    /* 空状态 */
    .no-tags-message {
        color: #999;
        font-style: italic;
        padding: 20px;
        text-align: center;
        background: #fafafa;
        border-radius: 6px;
        width: 100%;
    }

    /* 错误状态 */
    .error-message {
        background: #fff2f0;
        border: 1px solid #ffccc7;
        color: #ff4d4f;
        padding: 15px;
        border-radius: 6px;
        margin: 10px 0;
    }

    .error-message pre {
        background: white;
        padding: 10px;
        border-radius: 4px;
        overflow: auto;
        font-size: 12px;
        margin-top: 10px;
    }

    /* 响应式设计 */
    @media (max-width: 768px) {
        .level3-tags-container {
            gap: 8px !important;
        }

        .horizontal-tag {
            padding: 6px 12px;
            font-size: 12px;
            height: 28px;
        }

        .three-level-content {
            padding: 15px !important;
        }
    }
    </style>
    """
    return css


@hooks.register('insert_global_admin_js')
def add_horizontal_tag_filter():
    js_code = """
    <script>
    (function() {
        console.log('=== 开始加载横向标签过滤器脚本 ===');

        // 获取 CSRF token
        function getCookie(name) {
            let cookieValue = null;
            if (document.cookie && document.cookie !== '') {
                const cookies = document.cookie.split(';');
                for (let i = 0; i < cookies.length; i++) {
                    const cookie = cookies[i].trim();
                    if (cookie.substring(0, name.length + 1) === (name + '=')) {
                        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                        break;
                    }
                }
            }
            return cookieValue;
        }

        const tagFilterCsrfToken = getCookie('csrftoken');

        // 定义全局变量和函数
        window.TagFilter = {
        tagIdsField: null,
        tagNameField: null,
        selectedTags: new Map(), // 使用Map存储已选标签，key为tagId
        tagHierarchy: new Map(), // 存储标签层级关系

        // 初始化
        init: function(tagIdsField, tagNameField) {
            this.tagIdsField = tagIdsField;
            this.tagNameField = tagNameField;

            // 从字段值初始化已选标签
            this.loadSelectedTagsFromFields();
            
            // 构建标签层级关系
            this.buildTagHierarchy();
        },

        // 构建标签层级关系
        buildTagHierarchy: function() {
            this.tagHierarchy.clear();
            
            // 从DOM中收集标签信息
            document.querySelectorAll('.horizontal-tag').forEach(tagElement => {
                const tagId = tagElement.dataset.tagId;
                const tagName = tagElement.dataset.tagName;
                const parentId = tagElement.dataset.parentId || '0';
                const tagLevel = parseInt(tagElement.dataset.tagLevel) || 1;
                
                this.tagHierarchy.set(tagId, {
                    id: tagId,
                    name: tagName,
                    parentId: parentId,
                    level: tagLevel,
                    element: tagElement,
                    children: []
                });
            });
            
            // 构建父子关系
            this.tagHierarchy.forEach((tagInfo, tagId) => {
                if (tagInfo.parentId && tagInfo.parentId !== '0' && this.tagHierarchy.has(tagInfo.parentId)) {
                    const parent = this.tagHierarchy.get(tagInfo.parentId);
                    parent.children.push(tagInfo);
                }
            });
            
            console.log('构建标签层级关系完成:', this.tagHierarchy);
        },

        // 从字段值加载已选标签
        loadSelectedTagsFromFields: function() {
            const tagIds = this.tagIdsField.value ? this.tagIdsField.value.split(',').map(id => id.trim()) : [];
            const tagNames = this.tagNameField.value ? this.tagNameField.value.split(',').map(name => name.trim()) : [];

            this.selectedTags.clear();

            for (let i = 0; i < tagIds.length; i++) {
                if (tagIds[i] && tagNames[i]) {
                    this.selectedTags.set(tagIds[i], {
                        id: tagIds[i],
                        name: tagNames[i]
                    });
                }
            }

            console.log('从字段加载的已选标签:', Array.from(this.selectedTags.values()));
        },

        // 添加标签（基础方法）
        addTag: function(tagId, tagName) {
            if (!tagId || !tagName) return;

            this.selectedTags.set(tagId, {
                id: tagId,
                name: tagName
            });

            this.updateFields();
            this.updateSelectedTagsUI();
            this.updateTagButtons();
        },

        // 移除标签（基础方法）
        removeTag: function(tagId) {
            this.selectedTags.delete(tagId);
            this.updateFields();
            this.updateSelectedTagsUI();
            this.updateTagButtons();
        },

        // 处理标签选择（带递归逻辑）
        toggleTag: function(tagId, tagName) {
            if (this.isTagSelected(tagId)) {
                // 移除标签及其所有子标签
                this.removeTagRecursive(tagId);
            } else {
                // 添加标签及其所有子标签，同时添加所有父标签
                this.addTagRecursive(tagId, tagName);
            }
        },

        // 递归添加标签（包括所有子级和孙级标签）
        addTagRecursive: function(tagId, tagName) {
            this.addTag(tagId, tagName);
            
            // 自动添加所有子标签（包括孙子标签）
            const parentTag = this.tagHierarchy.get(tagId);
            if (parentTag && parentTag.children) {
                parentTag.children.forEach(childTag => {
                    this.addTagRecursive(childTag.id, childTag.name);
                });
            }
            
            // 自动添加所有父标签
            this.addParentTagsRecursive(tagId);
        },

        // 递归移除标签
        removeTagRecursive: function(tagId) {
            // 移除当前标签
            this.removeTag(tagId);
            
            // 递归移除所有子标签
            const parentTag = this.tagHierarchy.get(tagId);
            if (parentTag && parentTag.children) {
                parentTag.children.forEach(childTag => {
                    this.removeTagRecursive(childTag.id);
                });
            }
        },

        // 递归添加父标签
        addParentTagsRecursive: function(tagId) {
            const currentTag = this.tagHierarchy.get(tagId);
            if (!currentTag) return;
            
            // 如果有父标签，递归添加
            if (currentTag.parentId && currentTag.parentId !== '0') {
                const parentTag = this.tagHierarchy.get(currentTag.parentId);
                if (parentTag && !this.isTagSelected(parentTag.id)) {
                    this.addTag(parentTag.id, parentTag.name);
                    this.addParentTagsRecursive(parentTag.id);
                }
            }
        },

        // 清空所有已选标签
        clearAllTags: function() {
            this.selectedTags.clear();
            this.updateFields();
            this.updateSelectedTagsUI();
            this.updateTagButtons();
        },

        // 更新隐藏字段
        updateFields: function() {
            const tagIds = Array.from(this.selectedTags.keys());
            const tagNames = Array.from(this.selectedTags.values()).map(tag => tag.name);

            this.tagIdsField.value = tagIds.join(', ');
            this.tagNameField.value = tagNames.join(', ');

            // 触发输入事件
            this.tagIdsField.dispatchEvent(new Event('input', { bubbles: true }));
            this.tagNameField.dispatchEvent(new Event('input', { bubbles: true }));

            console.log('更新字段 - 标签ID:', tagIds);
            console.log('更新字段 - 标签名称:', tagNames);
        },

        // 更新已选标签的UI
        updateSelectedTagsUI: function() {
            const container = document.getElementById('selected-tags-container');
            if (!container) return;

            const tags = Array.from(this.selectedTags.values());

            if (tags.length === 0) {
                container.innerHTML = '<div class="no-selected-tags">暂无已选标签，请从下方选择</div>';
                return;
            }

            container.innerHTML = tags.map(tag => `
                <div class="selected-tag" data-tag-id="${tag.id}">
                    ${tag.name}
                    <span class="tag-remove" onclick="window.TagFilter.removeTagRecursive('${tag.id}')">×</span>
                </div>
            `).join('');
        },

        // 更新标签按钮的选中状态
        updateTagButtons: function() {
            const selectedTagIds = Array.from(this.selectedTags.keys());

            // 更新所有标签按钮的选中状态
            document.querySelectorAll('.horizontal-tag').forEach(btn => {
                const tagId = btn.dataset.tagId;
                if (selectedTagIds.includes(tagId)) {
                    btn.classList.add('selected');
                    btn.style.background = '#007d7e';
                    btn.style.borderColor = '#007d7e';
                    btn.style.color = 'white';
                } else {
                    btn.classList.remove('selected');
                    btn.style.background = 'white';
                    btn.style.borderColor = '#d9d9d9';
                    btn.style.color = '#333';
                }
            });
        },

        // 检查标签是否已选中
        isTagSelected: function(tagId) {
            return this.selectedTags.has(tagId);
        }
    };

    // 创建已选标签区域
    function createSelectedTagsArea(container) {
        const selectedTagsArea = document.createElement('div');
        selectedTagsArea.className = 'selected-tags-area';
        selectedTagsArea.innerHTML = `
            <div class="selected-tags-header">
                <h4>已选标签</h4>
                <button type="button" class="clear-selected-btn" id="clear-all-tags-btn">
                    清空所有
                </button>
            </div>
            <div id="selected-tags-container" class="selected-tags-container">
                <div class="no-selected-tags">暂无已选标签，请从下方选择</div>
            </div>
        `;

        container.appendChild(selectedTagsArea);

        // 添加清空按钮事件
        document.getElementById('clear-all-tags-btn').addEventListener('click', function(e) {
            e.preventDefault();
            if (confirm('确定要清空所有已选标签吗？')) {
                window.TagFilter.clearAllTags();
            }
        });
    }

    // 创建标签组 - 支持三级标签结构
    function createTagGroup(container, group, selectedTagIds) {
        const groupContainer = document.createElement('div');
        groupContainer.className = 'tag-group';

        // 添加组标题
        const groupTitle = document.createElement('h4');
        groupTitle.className = 'tag-group-title';
        groupTitle.textContent = group.name;
        groupContainer.appendChild(groupTitle);

        // 如果没有标签，显示提示
        if (!group.tags || group.tags.length === 0) {
            const emptyMsg = document.createElement('div');
            emptyMsg.className = 'no-tags-message';
            emptyMsg.textContent = '该分组暂无标签';
            groupContainer.appendChild(emptyMsg);
            container.appendChild(groupContainer);
            return;
        }

        // 创建三级标签结构
        createHierarchicalTags(groupContainer, group.tags, selectedTagIds, 1);

        container.appendChild(groupContainer);
    }

    // 创建层级标签结构
    function createHierarchicalTags(container, tags, selectedTagIds, level) {
        console.log('创建层级标签结构, 级别:', level, '标签数量:', tags.length);
        
        // 创建层级容器
        const levelContainer = document.createElement('div');
        levelContainer.className = `level${level}-container`;

        // 根据层级添加不同的样式类
        if (level === 1) {
            levelContainer.classList.add('top-level-header');
        } else if (level === 2) {
            levelContainer.classList.add('level2-header');
        } else if (level === 3) {
            levelContainer.classList.add('level3-tags-container');
        }

        // 创建标签容器
        const tagsContainer = document.createElement('div');
        tagsContainer.className = 'horizontal-tags-container';
        
        // 为三级标签添加特殊样式
        if (level === 3) {
            tagsContainer.classList.add('level3-tags-container');
        }

        // 递归创建每个标签
        console.log('处理标签数组:', tags);
        tags.forEach(tag => {
            console.log('处理标签:', tag);
            
            // 处理不同数据格式：检查是否有tag_name或name属性
            const tagName = tag.tag_name || tag.name || '';
            const tagId = tag.id || '';
            const tagParentId = tag.parent_id || tag.parentId || '0';
            
            const tagElement = document.createElement('div');
            tagElement.className = 'horizontal-tag';
            tagElement.textContent = tagName;
            tagElement.dataset.tagId = tagId;
            tagElement.dataset.tagName = tagName;
            tagElement.dataset.tagLevel = level;
            tagElement.dataset.parentId = tagParentId;

            // 检查是否已选中
            if (selectedTagIds.includes(tag.id)) {
                tagElement.classList.add('selected');
            }

            // 点击事件 - 支持三级标签点击选择
            tagElement.addEventListener('click', function(e) {
                e.preventDefault();
                
                const tagId = this.dataset.tagId;
                const tagName = this.dataset.tagName;
                const tagLevel = parseInt(this.dataset.tagLevel) || 1;

                console.log(`点击标签: ${tagName} (ID: ${tagId}, 级别: ${tagLevel})`);

                // 使用递归选择逻辑
                window.TagFilter.toggleTag(tagId, tagName);

                // 添加点击动画
                this.style.transform = 'scale(0.95)';
                this.style.transition = 'transform 0.1s ease';
                setTimeout(() => {
                    this.style.transform = '';
                }, 100);
            });

            // 如果是二级标签且有子标签（三级标签），添加悬停事件
            console.log('检查标签:', tag.tag_name || tag.name, '级别:', level, 'children:', tag.children, 'children数量:', tag.children ? tag.children.length : 0);
            if (level === 2 && tag.children && tag.children.length > 0) {
                console.log('添加悬停指示器和下拉框事件');
                // 添加悬停指示器，表示可以悬停查看三级标签
                const indicator = document.createElement('span');
                indicator.className = 'tag-hover-indicator';
                indicator.innerHTML = '▾';
                indicator.style.marginLeft = '4px';
                tagElement.appendChild(indicator);
                
                // 添加悬停事件
                tagElement.addEventListener('mouseenter', function() {
                    console.log('触发悬停事件，标签:', tagName, '三级标签数量:', tag.children ? tag.children.length : 0);
                    
                    // 清除其他下拉框
                    hideAllLevel3Dropdowns();
                    
                    // 创建并显示三级标签下拉框
                    console.log('准备创建三级标签下拉框');
                    const dropdown = createLevel3Dropdown(tag.children, selectedTagIds);
                    console.log('三级标签下拉框已创建:', dropdown);
                    
                    console.log('准备定位下拉框');
                    positionDropdown(dropdown, this);
                    console.log('下拉框已定位');
                    
                    // 添加下拉框事件
                    dropdown.addEventListener('mouseenter', function() {
                        this.classList.add('visible');
                    });
                    
                    dropdown.addEventListener('mouseleave', function() {
                        this.classList.remove('visible');
                    });
                    
                    // 添加到页面并显示
                    document.body.appendChild(dropdown);
                    console.log('下拉框已添加到页面');
                    dropdown.classList.add('visible');
                    console.log('下拉框样式已设置为显示');
                    
                    // 添加悬停时的视觉反馈
                    this.style.background = '#f0f5f5';
                    this.style.borderColor = '#007d7e';
                    console.log('已添加悬停视觉反馈');
                });
                
                // 添加二级标签点击事件
                tagElement.addEventListener('click', function(e) {
                    e.preventDefault();
                    
                    const tagId = this.dataset.tagId;
                    const tagName = this.dataset.tagName;
                    const tagLevel = parseInt(this.dataset.tagLevel) || 1;

                    console.log(`点击二级标签: ${tagName} (ID: ${tagId}, 级别: ${tagLevel})`);

                    // 使用递归选择逻辑
                    window.TagFilter.toggleTag(tagId, tagName);

                    // 添加点击动画
                    this.style.transform = 'scale(0.95)';
                    this.style.transition = 'transform 0.1s ease';
                    setTimeout(() => {
                        this.style.transform = '';
                    }, 100);
                    
                    // 点击后隐藏三级标签下拉框
                    hideAllLevel3Dropdowns();
                });
                
                tagElement.addEventListener('mouseleave', function() {
                    // 延迟隐藏下拉框，防止鼠标快速移动时闪烁
                    setTimeout(() => {
                        const dropdown = document.querySelector('.level3-dropdown');
                        if (dropdown && !dropdown.matches(':hover')) {
                            console.log('鼠标离开标签，隐藏下拉框');
                            hideAllLevel3Dropdowns();
                        }
                    }, 100);
                    
                    // 移除悬停时的视觉反馈
                    this.style.background = '';
                    this.style.borderColor = '';
                });
            }

            tagsContainer.appendChild(tagElement);

            // 如果标签有子标签，递归创建子标签结构
            if (tag.children && tag.children.length > 0) {
                console.log('递归处理子标签:', tagName, '的', tag.children.length, '个子标签');
                createHierarchicalTags(levelContainer, tag.children, selectedTagIds, level + 1);
            }
        });

        levelContainer.appendChild(tagsContainer);
        container.appendChild(levelContainer);
    }

    // 创建三级标签下拉框
    function createLevel3Dropdown(level3Tags, selectedTagIds) {
        // 创建下拉框元素
        const dropdown = document.createElement('div');
        dropdown.className = 'level3-dropdown';
        dropdown.id = 'level3-dropdown-' + Date.now();
        
        // 创建下拉框标题
        const title = document.createElement('div');
        title.className = 'level3-dropdown-title';
        title.textContent = '选择三级标签';
        dropdown.appendChild(title);
        
        // 创建三级标签容器
        const content = document.createElement('div');
        content.className = 'level3-dropdown-content';
        
        // 添加三级标签
        level3Tags.forEach(tag => {
            // 处理不同数据格式：检查是否有tag_name或name属性
            const tagName = tag.tag_name || tag.name || '';
            const tagId = tag.id || '';
            const tagParentId = tag.parent_id || tag.parentId || '0';
            
            const tagElement = document.createElement('div');
            tagElement.className = 'horizontal-tag level3-tag';
            tagElement.textContent = tagName;
            tagElement.dataset.tagId = tagId;
            tagElement.dataset.tagName = tagName;
            tagElement.dataset.tagLevel = 3;
            tagElement.dataset.parentId = tagParentId;

            // 检查是否已选中
            if (selectedTagIds.includes(tag.id)) {
                tagElement.classList.add('selected');
            }

            // 点击事件
            tagElement.addEventListener('click', function(e) {
                e.preventDefault();
                
                const tagId = this.dataset.tagId;
                const tagName = this.dataset.tagName;

                console.log(`点击三级标签: ${tagName} (ID: ${tagId})`);

                // 使用递归选择逻辑
                window.TagFilter.toggleTag(tagId, tagName);

                // 添加点击动画
                this.style.transform = 'scale(0.95)';
                this.style.transition = 'transform 0.1s ease';
                setTimeout(() => {
                    this.style.transform = '';
                }, 100);
                
                // 点击后隐藏下拉框
                dropdown.remove();
            });

            content.appendChild(tagElement);
        });
        
        dropdown.appendChild(content);
        
        return dropdown;
    }
    
    // 定位下拉框
    function positionDropdown(dropdown, parentElement) {
        const parentRect = parentElement.getBoundingClientRect();
        
        // 获取滚动位置
        const scrollTop = window.pageYOffset || document.documentElement.scrollTop;
        const scrollLeft = window.pageXOffset || document.documentElement.scrollLeft;
        
        // 计算下拉框宽度和高度
        dropdown.style.visibility = 'hidden';
        dropdown.style.display = 'block';
        const dropdownWidth = dropdown.offsetWidth;
        const dropdownHeight = dropdown.offsetHeight;
        dropdown.style.display = 'none';
        dropdown.style.visibility = '';
        
        // 默认位置在父元素下方
        let left = parentRect.left + (parentRect.width / 2) - (dropdownWidth / 2);
        let top = parentRect.bottom + 10;
        
        // 转换为绝对位置（考虑滚动）
        left += scrollLeft;
        top += scrollTop;
        
        // 检查是否超出右边界
        if (left + dropdownWidth > window.innerWidth + scrollLeft) {
            left = window.innerWidth + scrollLeft - dropdownWidth - 10;
        }
        
        // 检查是否超出左边界
        if (left < scrollLeft + 10) {
            left = scrollLeft + 10;
        }
        
        // 检查是否超出底部
        if (top + dropdownHeight > window.innerHeight + scrollTop) {
            // 如果超出底部，尝试显示在父元素上方
            top = parentRect.top - dropdownHeight - 10;
        }
        
        dropdown.style.position = 'absolute';
        dropdown.style.left = left + 'px';
        dropdown.style.top = top + 'px';
    }
    
    // 隐藏所有三级标签下拉框
    function hideAllLevel3Dropdowns() {
        const dropdowns = document.querySelectorAll('.level3-dropdown');
        console.log('找到', dropdowns.length, '个下拉框，将全部隐藏');
        dropdowns.forEach(dropdown => {
            // 移除visible类
            dropdown.classList.remove('visible');
            // 延迟移除元素，等待过渡动画完成
            setTimeout(() => {
                dropdown.remove();
                console.log('下拉框已移除');
            }, 200);
        });
    }
    
    // 添加全局点击事件，隐藏下拉框
    document.addEventListener('click', function(event) {
        if (!event.target.closest('.level3-dropdown') && 
            !event.target.closest('.horizontal-tag')) {
            hideAllLevel3Dropdowns();
        }
    });
    
    // 添加全局滚动事件，隐藏下拉框
    window.addEventListener('scroll', function() {
        hideAllLevel3Dropdowns();
    });
    
    // 添加窗口大小变化事件，重新定位下拉框
    window.addEventListener('resize', function() {
        hideAllLevel3Dropdowns();
    });

    // 添加标签组到页面
    function addTagGroups(container, tagIdsField, tagNameField, tagData) {
        console.log('=== 开始添加标签组 ===');
        console.log('标签数据:', tagData);

        // 检查是否有标签数据
        if (!tagData || !tagData.groups || tagData.groups.length === 0) {
            const noDataElement = document.createElement('div');
            noDataElement.className = 'no-tags-message';
            noDataElement.innerHTML = `
                <p style="margin: 0 0 10px 0;">暂无标签数据</p>
                <p style="margin: 0; font-size: 12px;">请先在"标签管理"中添加标签</p>
            `;
            container.appendChild(noDataElement);
            return;
        }

        console.log('准备添加', tagData.groups.length, '个标签组');

        // 获取当前选中的标签ID
        const selectedTagIds = tagData.selected_tags ? tagData.selected_tags.map(tag => tag.id) : [];
        console.log('已选标签ID:', selectedTagIds);

        // 创建已选标签区域
        createSelectedTagsArea(container);

        // 创建标签组
        tagData.groups.forEach(group => {
            createTagGroup(container, group, selectedTagIds);
        });

        console.log('标签组添加完成');
    }

    // 从服务器获取标签数据
    function fetchTagData(container, tagIdsField, tagNameField) {
        console.log('开始从服务器获取标签数据');

        // 创建加载指示器
        const loadingIndicator = document.createElement('div');
        loadingIndicator.innerHTML = '<div style="display: flex; align-items: center; justify-content: center; padding: 40px;"><div class="loading-indicator"></div> <span style="margin-left: 10px; color: #666;">加载标签数据中...</span></div>';
        container.appendChild(loadingIndicator);

        // 获取当前页面的模型类型
        let modelType = 'casemanagement';
        if (window.location.pathname.includes('/project/')) {
            modelType = 'project';
        }

        // 获取当前对象的ID（如果是编辑页面）
        let objectId = null;
        const pathParts = window.location.pathname.split('/');

        for (let i = 0; i < pathParts.length; i++) {
            if (pathParts[i] === 'edit' && i + 1 < pathParts.length) {
                objectId = pathParts[i + 1];
                break;
            }
        }

        console.log('解析到的对象ID:', objectId);

        // 构建API URL
        let apiUrl = '/admin/api/tags/?model=' + modelType;
        if (objectId) {
            apiUrl += '&object_id=' + objectId;
        }

        console.log('请求API URL:', apiUrl);

        // 从服务器获取标签数据
        fetch(apiUrl, {
            method: 'GET',
            headers: {
                'Accept': 'application/json',
                'X-Requested-With': 'XMLHttpRequest',
                'X-CSRFToken': tagFilterCsrfToken
            },
            credentials: 'include'
        })
        .then(response => {
            console.log('API响应状态:', response.status, response.statusText);
            console.log('API响应URL:', response.url);

            if (!response.ok) {
                return response.text().then(text => {
                    console.error('API响应文本:', text);
                    throw new Error('网络响应不正常: ' + response.status + ' ' + response.statusText);
                });
            }
            return response.json();
        })
        .then(data => {
            console.log('标签数据获取成功:', data);

            // 移除加载指示器
            if (loadingIndicator.parentNode) {
                loadingIndicator.remove();
            }

            // 检查API是否成功
            if (!data.success) {
                throw new Error('API返回错误: ' + (data.error || '未知错误'));
            }

            // 初始化TagFilter
            window.TagFilter.init(tagIdsField, tagNameField);

            // 如果服务器返回了已选标签，添加到TagFilter
            if (data.selected_tags && data.selected_tags.length > 0) {
                data.selected_tags.forEach(tag => {
                    window.TagFilter.addTag(tag.id, tag.name);
                });
            }

            // 添加标签组
            addTagGroups(container, tagIdsField, tagNameField, data);
        })
        .catch(error => {
            console.error('获取标签数据失败:', error);

            // 移除加载指示器
            if (loadingIndicator.parentNode) {
                loadingIndicator.remove();
            }

            // 显示错误信息
            const errorElement = document.createElement('div');
            errorElement.className = 'error-message';
            errorElement.innerHTML = `
                <strong>加载标签数据失败:</strong> ${error.message}
                <pre>${error.stack || '无堆栈信息'}</pre>
                <div style="margin-top: 10px;">
                    <button onclick="window.open('${apiUrl}', '_blank')"
                            style="margin-right: 10px; padding: 6px 12px; background: #1890ff; color: white; border: none; border-radius: 3px; cursor: pointer;">
                        在新窗口测试API
                    </button>
                    <button onclick="location.reload()"
                            style="margin-right: 10px; padding: 6px 12px; background: #52c41a; color: white; border: none; border-radius: 3px; cursor: pointer;">
                        刷新页面
                    </button>
                </div>
            `;
            container.appendChild(errorElement);
        });
    }

    document.addEventListener('DOMContentLoaded', function() {
        console.log('=== DOMContentLoaded 事件触发 ===');
        console.log('当前页面路径:', window.location.pathname);

        // 检查是否在目标页面
        const isCaseManagementPage = window.location.pathname.includes('/admin/snippets/caseManager/casemanagement/');
        const isProjectManagementPage = window.location.pathname.includes('/admin/snippets/caseManager/project/');
        const isTargetPage = isCaseManagementPage || isProjectManagementPage;

        if (!isTargetPage) {
            console.log('不在目标页面，跳过初始化');
            return;
        }

        console.log('在目标页面，开始初始化横向标签过滤器');

        // 初始化函数
        function initHorizontalTagFilter() {
            console.log('=== 开始初始化横向标签过滤器 ===');

            // 查找标签字段
            const tagIdsField = document.querySelector('#id_tag_ids');
            const tagNameField = document.querySelector('#id_tag_name');

            if (!tagIdsField || !tagNameField) {
                console.log('未找到标签字段，初始化失败');
                return false;
            }

            // 查找字段的容器
            const fieldContainer = tagIdsField.closest('.w-field');

            if (!fieldContainer) {
                console.log('未找到字段容器，初始化失败');
                return false;
            }

            // 查找字段的父级容器
            const parentContainer = fieldContainer.parentNode;

            // 检查是否已经存在横向标签过滤器
            if (document.getElementById('horizontal-tag-filter')) {
                console.log('横向标签过滤器已存在，跳过初始化');
                return true;
            }

            // 创建横向标签过滤器容器
            const filterContainer = document.createElement('div');
            filterContainer.id = 'horizontal-tag-filter';
            filterContainer.innerHTML = '<h3>快速标签选择</h3>';

            // 插入到字段容器之前
            parentContainer.insertBefore(filterContainer, fieldContainer);

            console.log('横向标签过滤器容器已创建并插入');

            // 从服务器获取标签数据
            fetchTagData(filterContainer, tagIdsField, tagNameField);

            return true;
        }

        // 延迟初始化，确保Wagtail的标签页切换完成
        setTimeout(() => {
            const success = initHorizontalTagFilter();
            if (!success) {
                console.log('初始化失败，等待Wagtail标签页加载...');
                // 监听标签页切换
                const tabLinks = document.querySelectorAll('.tab-nav a');
                if (tabLinks.length > 0) {
                    tabLinks.forEach(link => {
                        link.addEventListener('click', function() {
                            setTimeout(initHorizontalTagFilter, 300);
                        });
                    });
                }
            }
        }, 500);
    });

        console.log('=== 横向标签过滤器脚本加载完成 ===');
    })();
    </script>
    """
    return js_code

# 添加获取子标签的 API 端点
@hooks.register('register_admin_urls')
def register_tag_children_api():
    return [
        path('caseManager/tagmanagement/get-children/<str:parent_id>/',
             get_tag_children,
             name='tag_children_api'),
    ]


def get_tag_children(request, parent_id):
    """获取指定父标签的子标签"""
    try:
        children = TagManagement.objects.filter(parent_id=parent_id).order_by('sort', 'tag_name')

        children_data = []
        for child in children:
            children_data.append({
                'id': child.id,
                'tag_name': child.tag_name,
                'plate': child.plate or '',
                'sort': child.sort,
                'state': child.state,
                'has_children': child.has_children,
                'level': child.tag_level,
            })

        return JsonResponse({'success': True, 'children': children_data})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})



# 更新树形标签管理的 JavaScript-----------------------------------
@hooks.register('insert_global_admin_js')
def add_tag_tree_js():
    js_code = """
    <script>
    document.addEventListener('DOMContentLoaded', function() {
        // 检查是否在标签管理页面
        if (!window.location.pathname.includes('/admin/snippets/caseManager/tagmanagement/')) {
            return;
        }

        console.log('初始化标签树形列表');

        // 等待表格加载完成
        setTimeout(initTagTree, 1000);

        function initTagTree() {
            const resultsTable = document.querySelector('table.listing');
            if (!resultsTable) {
                console.log('未找到结果表格，重试中...');
                setTimeout(initTagTree, 1000);
                return;
            }

            console.log('找到结果表格，开始构建树形结构');

            // 获取原始表格的列结构
            const originalThead = resultsTable.querySelector('thead');
            const originalThCells = originalThead.querySelectorAll('th');
            console.log('原始表格列数:', originalThCells.length);

            // 创建树形容器
            const treeContainer = document.createElement('div');
            treeContainer.className = 'tag-tree-container';

            // 复制表格结构
            const treeTable = resultsTable.cloneNode(true);
            treeTable.className = 'tag-tree-table';

            // 清空表格内容（保留表头）
            const tbody = treeTable.querySelector('tbody');
            if (tbody) {
                tbody.innerHTML = '';
            }

            treeContainer.appendChild(treeTable);

            // 替换原始表格
            resultsTable.parentNode.replaceChild(treeContainer, resultsTable);

            // 加载顶级标签
            loadTopLevelTags(treeTable);
        }

        function loadTopLevelTags(table) {
            const tbody = table.querySelector('tbody');
            if (!tbody) return;

            // 显示加载指示器
            tbody.innerHTML = '<tr><td colspan="6" style="text-align: center; padding: 20px;"><div class="loading-indicator"></div>加载中...</td></tr>';

            // 获取顶级标签（parent_id 为 0 或空）
            fetch('/admin/caseManager/tagmanagement/get-children/0/')
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        renderTags(tbody, data.children, 0);
                    } else {
                        showError('加载标签失败: ' + data.error);
                    }
                })
                .catch(error => {
                    console.error('加载标签失败:', error);
                    showError('加载标签失败: ' + error.message);
                });
        }

        function renderTags(container, tags, level) {
            container.innerHTML = '';

            if (tags.length === 0) {
                container.innerHTML = '<tr><td colspan="6" style="text-align: center; padding: 20px;">暂无标签</td></tr>';
                return;
            }

            tags.forEach(tag => {
                const row = createTagRow(tag, level);
                container.appendChild(row);
            });
        }

        function createTagRow(tag, level) {
            const row = document.createElement('tr');
            row.className = 'tag-tree-row';
            row.dataset.tagId = tag.id;
            row.dataset.level = level;
            row.dataset.hasChildren = tag.has_children;

            if (level > 0) {
                row.classList.add('child-row');
            }

            // 获取原始表格结构来创建正确的列
            const originalTable = document.querySelector('.tag-tree-table');
            const headerCells = originalTable.querySelectorAll('thead th');
            const columnCount = headerCells.length;

            console.log('创建标签行，列数:', columnCount, '层级:', level);

            // 创建选择框列（第一列）
            const selectCell = document.createElement('td');
            selectCell.className = 'select';
            selectCell.innerHTML = '<input type="checkbox" name="selected_titles" value="' + tag.id + '" class="action-select">';
            row.appendChild(selectCell);

            // 标签名称列（第二列）
            const nameCell = document.createElement('td');
            nameCell.className = 'title';

            // 创建名称容器
            const nameWrapper = document.createElement('div');
            nameWrapper.className = 'title-wrapper';
            nameWrapper.style.display = 'flex';
            nameWrapper.style.alignItems = 'center';

            // 缩进
            const indent = document.createElement('div');
            indent.className = 'level-indent';
            indent.style.width = (level * 25) + 'px';
            indent.style.minWidth = (level * 25) + 'px';
            indent.style.flexShrink = '0';
            nameWrapper.appendChild(indent);

            // 只有有子标签的标签才显示展开/折叠按钮
            if (tag.has_children) {
                const expandBtn = document.createElement('button');
                expandBtn.type = 'button';
                expandBtn.className = 'expand-toggle';
                expandBtn.textContent = '+';
                expandBtn.title = '展开子标签';
                expandBtn.style.cssText = `
                    width: 20px;
                    height: 20px;
                    border: 1px solid #ddd;
                    border-radius: 3px;
                    background: white;
                    cursor: pointer;
                    margin-right: 8px;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    font-size: 12px;
                    font-weight: bold;
                    flex-shrink: 0;
                `;

                expandBtn.addEventListener('click', function(e) {
                    e.stopPropagation();
                    toggleChildren(row, tag);
                });

                nameWrapper.appendChild(expandBtn);
            } else {
                // 没有子标签，添加一个占位符保持对齐
                const placeholder = document.createElement('div');
                placeholder.style.width = '20px';
                placeholder.style.marginRight = '8px';
                placeholder.style.flexShrink = '0';
                nameWrapper.appendChild(placeholder);
            }

            // 标签名称
            const nameLink = document.createElement('a');
            nameLink.href = '/admin/snippets/caseManager/tagmanagement/edit/' + tag.id + '/';
            nameLink.textContent = tag.tag_name;
            nameLink.style.flexGrow = '1';

            if (tag.has_children) {
                const indicator = document.createElement('span');
                indicator.className = 'has-children-indicator';
                indicator.textContent = ' (有子标签)';
                indicator.style.cssText = `
                    color: #007d7e;
                    margin-left: 5px;
                    font-size: 12px;
                    font-weight: normal;
                `;
                nameLink.appendChild(indicator);
            }

            nameWrapper.appendChild(nameLink);
            nameCell.appendChild(nameWrapper);
            row.appendChild(nameCell);

            // 其他列 - 根据原始表格的列顺序创建
            // 第三列：板块
            const plateCell = document.createElement('td');
            plateCell.textContent = tag.plate || '-';
            row.appendChild(plateCell);

            // 第四列：排序
            const sortCell = document.createElement('td');
            sortCell.textContent = tag.sort;
            row.appendChild(sortCell);

            // 第五列：状态
            const stateCell = document.createElement('td');
            stateCell.textContent = tag.state === 1 ? '激活' : '未激活';
            stateCell.className = tag.state === 1 ? 'state-active' : 'state-inactive';
            row.appendChild(stateCell);

            // 第六列：有子标签
            const childrenCell = document.createElement('td');
            childrenCell.innerHTML = tag.has_children ?
                '<span style="color: green;">✓</span>' :
                '<span style="color: red;">✗</span>';
            row.appendChild(childrenCell);

            // 操作列（最后一列）
            const actionsCell = document.createElement('td');
            actionsCell.innerHTML = `
                <ul class="actions">
                    <li><a href="/admin/snippets/caseManager/tagmanagement/edit/${tag.id}/" class="button button-small button-secondary">编辑</a></li>
                    <li><a href="/admin/snippets/caseManager/tagmanagement/delete/${tag.id}/" class="button button-small button-secondary no">删除</a></li>
                </ul>
            `;
            row.appendChild(actionsCell);

            return row;
        }

        function toggleChildren(parentRow, tag) {
            const expandBtn = parentRow.querySelector('.expand-toggle');
            const tagId = tag.id;

            // 检查是否已经展开
            const isExpanded = expandBtn.classList.contains('expanded');

            if (isExpanded) {
                // 折叠
                expandBtn.textContent = '+';
                expandBtn.classList.remove('expanded');
                expandBtn.title = '展开子标签';

                // 移除所有子标签行
                const childRows = document.querySelectorAll(`tr[data-parent-id="${tagId}"]`);
                childRows.forEach(row => row.remove());
            } else {
                // 展开
                expandBtn.textContent = '-';
                expandBtn.classList.add('expanded');
                expandBtn.title = '折叠子标签';

                // 显示加载指示器
                const originalText = expandBtn.textContent;
                expandBtn.textContent = '⋯';

                // 获取子标签
                fetch('/admin/caseManager/tagmanagement/get-children/' + tagId + '/')
                    .then(response => response.json())
                    .then(data => {
                        expandBtn.textContent = '-';

                        if (data.success && data.children.length > 0) {
                            // 渲染子标签
                            data.children.forEach(childTag => {
                                const childRow = createTagRow(childTag, parseInt(parentRow.dataset.level) + 1);
                                childRow.dataset.parentId = tagId;

                                // 插入到父行后面
                                parentRow.parentNode.insertBefore(childRow, parentRow.nextSibling);
                            });
                        } else {
                            // 没有子标签，但理论上不会发生，因为has_children为true
                            expandBtn.textContent = '+';
                            expandBtn.classList.remove('expanded');
                        }
                    })
                    .catch(error => {
                        console.error('加载子标签失败:', error);
                        expandBtn.textContent = '+';
                        expandBtn.classList.remove('expanded');
                        showError('加载子标签失败: ' + error.message);
                    });
            }
        }

        function showError(message) {
            // 在页面顶部显示错误消息
            const header = document.querySelector('header');
            if (header) {
                const errorDiv = document.createElement('div');
                errorDiv.style.cssText = `
                    background: #f8d7da;
                    color: #721c24;
                    padding: 12px 15px;
                    border: 1px solid #f5c6cb;
                    border-radius: 4px;
                    margin: 10px 0;
                    font-size: 14px;
                `;
                errorDiv.textContent = message;
                header.parentNode.insertBefore(errorDiv, header.nextSibling);

                // 5秒后自动移除错误消息
                setTimeout(() => {
                    errorDiv.remove();
                }, 5000);
            }
        }
    });
    </script>
    """
    return js_code


# 更新树形标签管理的 CSS 样式
@hooks.register('insert_global_admin_css')
def add_tag_tree_css():
    css = """
    <style>
    .tag-tree-container {
        margin: 20px 0;
    }

    .tag-tree-table {
        width: 100%;
        border-collapse: collapse;
        background: #fff;
        border: 1px solid #e6e6e6;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }

    .tag-tree-table th {
        background: #f8f8f8;
        padding: 12px 15px;
        text-align: left;
        border-bottom: 2px solid #e6e6e6;
        font-weight: 600;
        color: #333;
        font-size: 14px;
    }

    .tag-tree-table td {
        padding: 12px 15px;
        border-bottom: 1px solid #e6e6e6;
        vertical-align: middle;
        font-size: 14px;
    }

    .tag-tree-row {
        background: #fff;
        transition: background-color 0.2s;
    }

    .tag-tree-row:hover {
        background: #f9f9f9;
    }

    .tag-tree-row.child-row {
        background: #fafafa;
    }

    .tag-tree-row.child-row:hover {
        background: #f0f0f0;
    }

    .expand-toggle {
        transition: all 0.2s;
    }

    .expand-toggle:hover {
        background: #f0f0f0 !important;
        border-color: #ccc !important;
    }

    .expand-toggle.expanded {
        background: #007d7e !important;
        color: #fff !important;
        border-color: #007d7e !important;
    }

    .state-active {
        color: #007d7e;
        font-weight: 500;
    }

    .state-inactive {
        color: #999;
    }

    /* 确保操作按钮样式正确 */
    .tag-tree-table .actions {
        margin: 0;
        padding: 0;
        list-style: none;
        display: flex;
        gap: 5px;
    }

    .tag-tree-table .actions li {
        margin: 0;
    }

    .tag-tree-table .button {
        font-size: 12px;
        padding: 4px 8px;
    }

    /* 子标签行的缩进效果 */
    .child-row .level-indent {
        border-left: 2px solid #e6e6e6;
        margin-left: 5px;
    }
    </style>
    """
    return css




@hooks.register('insert_global_admin_css')
def add_readonly_field_styles():
    css = """
    <style>
    /* 只读字段样式 */
    .project-number-field[readonly] {
        background-color: #f8f9fa;
        border-color: #e9ecef;
        color: #6c757d;
        cursor: not-allowed;
    }

    .project-number-field[readonly]:focus {
        border-color: #e9ecef;
        box-shadow: none;
    }

    /* 项目编号字段的提示样式 */
    .project-number-field + .help {
        font-size: 12px;
        color: #007d7e;
        margin-top: 5px;
    }

    /* 关联项目选择器的样式 */
    select[name="related_project"] {
        width: 100%;
        padding: 8px 12px;
        border: 1px solid #d9d9d9;
        border-radius: 4px;
        background-color: #fff;
    }

    select[name="related_project"]:focus {
        border-color: #007d7e;
        box-shadow: 0 0 0 2px rgba(0, 125, 126, 0.1);
    }
    </style>
    """
    return css


@hooks.register('insert_global_admin_css')
def add_project_autofill_css():
    css = """
    <style>
    /* 项目编号字段加载状态样式 */
    #id_project_number[value="加载中..."] {
        background-color: #fff8e1;
        color: #ff8f00;
        font-style: italic;
    }

    /* 关联项目字段选中状态 */
    #id_related_project:focus {
        border-color: #007d7e;
        box-shadow: 0 0 0 2px rgba(0, 125, 126, 0.2);
    }

    /* 调试信息样式 */
    .project-autofill-debug {
        position: fixed;
        bottom: 10px;
        left: 10px;
        background: rgba(0, 125, 126, 0.9);
        color: white;
        padding: 5px 10px;
        border-radius: 3px;
        font-size: 11px;
        z-index: 9998;
        max-width: 300px;
    }
    </style>
    """
    return css


@hooks.register('insert_global_admin_css')
def add_autofill_animations():
    css = """
    <style>
    /* 加载动画 */
    @keyframes pulse {
        0% { opacity: 0.6; }
        50% { opacity: 1; }
        100% { opacity: 0.6; }
    }

    @keyframes fadeInOut {
        0% { opacity: 0; transform: translateY(-10px); }
        10% { opacity: 1; transform: translateY(0); }
        90% { opacity: 1; transform: translateY(0); }
        100% { opacity: 0; transform: translateY(-10px); }
    }

    /* 项目编号字段加载状态 */
    #id_project_number.loading {
        background-color: #fff8e1 !important;
        animation: pulse 1.5s infinite ease-in-out;
        color: #ff8f00 !important;
        font-style: italic;
    }

    /* 关联项目字段焦点样式 */
    #id_related_project:focus {
        border-color: #007d7e !important;
        box-shadow: 0 0 0 2px rgba(0, 125, 126, 0.2) !important;
        outline: none;
    }

    /* 成功消息样式 */
    .project-autofill-message.success {
        background: #4caf50 !important;
        border-left: 4px solid #388e3c !important;
    }

    /* 错误消息样式 */
    .project-autofill-message.error {
        background: #f44336 !important;
        border-left: 4px solid #d32f2f !important;
    }
    </style>
    """
    return css


@login_required
@require_GET
@csrf_exempt
def get_project_info(request):
    """获取项目信息的API接口"""
    try:
        project_id = request.GET.get('project_id')

        print(f"[API] 收到请求，项目ID: {project_id}")

        if not project_id:
            print("[API] 错误: 缺少项目ID")
            return JsonResponse({
                'success': False,
                'error': '缺少项目ID'
            })

        # 获取项目信息
        project = Project.objects.filter(id=project_id).first()

        if not project:
            print(f"[API] 错误: 项目不存在，ID: {project_id}")

            # 返回前10个项目供调试
            projects = Project.objects.all()[:10]
            project_list = [{"id": str(p.id), "name": p.project_name, "number": p.project_number} for p in projects]

            return JsonResponse({
                'success': False,
                'error': f'项目不存在，ID: {project_id}',
                'debug': {
                    'available_projects': project_list
                }
            })

        print(f"[API] 成功找到项目: {project.project_name}, 编号: {project.project_number}")

        return JsonResponse({
            'success': True,
            'project_id': project.id,
            'project_name': project.project_name,
            'project_number': project.project_number,
            'project_type': project.project_type
        })

    except Exception as e:
        print(f"[API] 异常错误: {str(e)}")
        import traceback
        traceback.print_exc()

        return JsonResponse({
            'success': False,
            'error': f'服务器错误: {str(e)}'
        }, status=500)


#更新项目编号的关键
@hooks.register('insert_global_admin_js')
def add_project_autofill_last_resort():
    js_code = """
    <script>
    // 最后手段：直接修改select元素的onchange属性
    document.addEventListener('DOMContentLoaded', function() {
        console.log('=== 最后手段：直接绑定onchange ===');

        function setupDirectBinding() {
            const projectField = document.getElementById('id_related_project');
            const numberField = document.getElementById('id_project_number');

            if (!projectField || !numberField) {
                console.log('字段未找到，将在500ms后重试');
                setTimeout(setupDirectBinding, 500);
                return;
            }

            console.log('找到字段，设置直接绑定');

            // 保存原始onchange（如果有）
            const originalOnChange = projectField.onchange;

            // 设置新的onchange处理函数
            projectField.onchange = function(e) {
                console.log('直接onchange处理函数触发');

                // 调用原始处理函数（如果有）
                if (typeof originalOnChange === 'function') {
                    originalOnChange.call(this, e);
                }

                // 处理项目编号自动填充
                const projectId = this.value;
                if (!projectId) {
                    numberField.value = '';
                    return;
                }

                // 显示加载状态
                numberField.value = '加载中...';

                // 获取CSRF token
                function getCsrfToken() {
                    return document.cookie.match(/csrftoken=([^;]+)/)?.[1] || '';
                }

                // 发送请求
                fetch(`/admin/api/project-info/?project_id=${projectId}`, {
                    headers: {
                        'X-CSRFToken': getCsrfToken(),
                        'X-Requested-With': 'XMLHttpRequest'
                    }
                })
                .then(r => r.json())
                .then(data => {
                    if (data.success && data.project_number) {
                        numberField.value = data.project_number;
                    }
                })
                .catch(err => {
                    console.error('获取项目信息失败:', err);
                });
            };

            console.log('直接绑定设置完成');

            // 初始触发
            if (projectField.value) {
                setTimeout(() => {
                    projectField.onchange();
                }, 300);
            }
        }

        // 立即执行
        setupDirectBinding();
    });
    </script>
    """
    return js_code

@login_required
@require_GET
@csrf_exempt
def debug_api_test(request):
    """调试API测试端点"""
    return JsonResponse({
        'success': True,
        'message': 'API测试成功',
        'debug_info': {
            'request_method': request.method,
            'request_path': request.path,
            'get_params': dict(request.GET),
            'user': request.user.username if request.user.is_authenticated else 'anonymous',
            'server_time': timezone.now().isoformat()
        }
    })

@hooks.register('register_admin_urls')
def register_admin_urls():
    return [
        path('api/tags/', get_tags_api, name='get_tags_api'),
        path('api/project-info/', get_project_info, name='get_project_info'),
        path('api/debug-test/', debug_api_test, name='debug_api_test'),
    ]
#------------------------------------------------------



#--------------------------可选择多个业务板块--------没实现-------------------



#——————————————————————————————--------——-------------
#----------登陆页面加特定字--------------------------
@hooks.register('insert_global_admin_css')
def add_login_page_styles():
    css = """
    <style>
        /* 登录页面特定样式 */
        .login-page .w-form-wrapper {
            max-width: 400px;
            margin: 60px auto;
        }

        .login-page .w-field__input {
            padding: 10px 12px;
            border-radius: 4px;
        }

        .login-page .button {
            padding: 12px;
            font-weight: 600;
        }

        /* 添加利亚德品牌水印 */
        body.login-page:before {
            content: "利亚德案例素材管理平台";
            position: fixed;
            bottom: 20px;
            right: 20px;
            color: rgba(0, 125, 126, 0.1);
            font-size: 24px;
            font-weight: bold;
            z-index: -1;
            transform: rotate(-15deg);
        }
    </style>
    """
    return css


#--------------------------------------------------------

# 首先修改API返回正确的数据格式
@login_required
@require_GET
@csrf_exempt
def get_tags_api(request):
    """获取标签数据的API接口 - 获取所有标签并正确分组"""
    try:
        model_type = request.GET.get('model', 'casemanagement')
        object_id = request.GET.get('object_id')

        # print(f"[API] 请求: model={model_type}, object_id={object_id}")

        # 获取当前已选中的标签（如果是编辑页面）
        selected_tags = []
        if object_id:
            try:
                if model_type == 'casemanagement':
                    case = CaseManagement.objects.filter(original_id=object_id).first()
                    if case and case.tag_ids:
                        selected_tag_ids = [tid.strip() for tid in case.tag_ids.split(',') if tid.strip()]
                        # print(f"[API] 案例已选标签ID: {selected_tag_ids}")
                        if selected_tag_ids:
                            selected_tags_queryset = TagManagement.objects.filter(
                                id__in=selected_tag_ids
                            )
                            selected_tags = [
                                {'id': str(tag.id), 'name': tag.tag_name}
                                for tag in selected_tags_queryset
                            ]
                elif model_type == 'project':
                    project = Project.objects.filter(id=object_id).first()
                    if project and project.tag_ids:
                        selected_tag_ids = [tid.strip() for tid in project.tag_ids.split(',') if tid.strip()]
                        # print(f"[API] 项目已选标签ID: {selected_tag_ids}")
                        if selected_tag_ids:
                            selected_tags_queryset = TagManagement.objects.filter(
                                id__in=selected_tag_ids
                            )
                            selected_tags = [
                                {'id': str(tag.id), 'name': tag.tag_name}
                                for tag in selected_tags_queryset
                            ]
            except Exception as e:
                print(f"[API] 获取已选标签时出错: {e}")

        # 获取所有启用的标签
        all_tags = TagManagement.objects.all()
        # print(f"[API] 所有启用的标签数量: {all_tags.count()}")

        # 调试：查看所有标签
        # print("[API] 所有启用标签:")
        # for tag in all_tags:
        #     print(f"  ID: {tag.id}, 名称: {tag.tag_name}, 父级ID: {tag.parent_id}, 板块: {tag.plate}")

        # 方法：创建一个标签字典，便于查找
        tags_dict = {str(tag.id): tag for tag in all_tags}

        # 找出所有可能的顶级标签（parent_id为0、空或null的）
        top_level_tag_ids = set()

        for tag in all_tags:
            parent_id = tag.parent_id
            # 检查是否为顶级标签
            if parent_id in ['0', '', None]:
                top_level_tag_ids.add(str(tag.id))
            # 检查父级标签是否存在
            elif parent_id and str(parent_id) in tags_dict:
                # 父级存在，继续检查父级的父级
                pass
            else:
                # 父级不存在或不是启用的标签，那么这个标签可能是顶级标签
                top_level_tag_ids.add(str(tag.id))
        #
        # print(f"[API] 可能的顶级标签ID: {top_level_tag_ids}")

        # 获取这些顶级标签对象
        top_level_tags = [tags_dict[tag_id] for tag_id in top_level_tag_ids if tag_id in tags_dict]
        top_level_tags.sort(key=lambda x: (x.sort, x.tag_name))

        # print(f"[API] 顶级标签数量: {len(top_level_tags)}")
        # for tag in top_level_tags:
        #     print(f"  顶级标签: {tag.tag_name} (ID: {tag.id})")

        groups = []

        # 为每个顶级标签创建分组
        for top_tag in top_level_tags:
            # 获取该顶级标签下的所有直接子标签
            child_tags = []
            for tag in all_tags:
                if tag.parent_id == top_tag.id:
                    child_tags.append(tag)

            # 按排序字段排序
            child_tags.sort(key=lambda x: (x.sort, x.tag_name))

            if child_tags:
                # 创建递归的多级标签结构
                def build_tag_hierarchy(parent_tag, all_tags):
                    """递归构建标签层级结构"""
                    tag_data = {
                        'id': str(parent_tag.id),
                        'name': parent_tag.tag_name,
                        'plate': parent_tag.plate or '',
                        'sort': parent_tag.sort,
                        'level': parent_tag.tag_level,
                        'parentId': str(parent_tag.parent_id) if parent_tag.parent_id and parent_tag.parent_id != '0' else '0',
                        'has_children': parent_tag.has_children,
                        'children': []
                    }
                    
                    # 查找并添加直接子标签
                    direct_children = [tag for tag in all_tags if str(tag.parent_id) == str(parent_tag.id)]
                    direct_children.sort(key=lambda x: (x.sort, x.tag_name))
                    
                    for child in direct_children:
                        child_data = build_tag_hierarchy(child, all_tags)
                        tag_data['children'].append(child_data)
                    
                    return tag_data
                
                # 为每个子标签构建层级结构
                tag_list = []
                for child_tag in child_tags:
                    tag_data = build_tag_hierarchy(child_tag, all_tags)
                    tag_list.append(tag_data)

                groups.append({
                    'name': top_tag.tag_name,
                    'plate': top_tag.plate or '',
                    'tags': tag_list
                })

                # print(f"[API] 顶级标签 '{top_tag.tag_name}' 下的子标签数量: {len(tag_list)}")
                # for child in tag_list[:10]:
                #     print(f"      - {child['name']} (ID: {child['id']})")
                # if len(tag_list) > 10:
                #     print(f"      ... 还有 {len(tag_list) - 10} 个标签")

        # 如果没有分组，尝试其他分组方式
        if not groups:
            # print("[API] 没有按顶级标签找到分组，尝试按板块分组")

            # 按板块分组
            plate_groups = {}
            for tag in all_tags:
                plate = tag.plate or '未分类'
                if plate not in plate_groups:
                    plate_groups[plate] = []
                plate_groups[plate].append({
                    'id': str(tag.id),
                    'name': tag.tag_name,
                    'plate': tag.plate or '',
                    'sort': tag.sort
                })

            for plate, tags in plate_groups.items():
                if tags:
                    groups.append({
                        'name': plate,
                        'plate': plate,
                        'tags': tags
                    })
                    # print(f"[API] 板块 '{plate}' 下的标签数量: {len(tags)}")

        # 如果还是没有分组，将所有标签放在一个分组中
        if not groups:
            # print("[API] 仍然没有分组，创建'所有标签'分组")

            all_tag_list = [{
                'id': str(tag.id),
                'name': tag.tag_name,
                'plate': tag.plate or '',
                'sort': tag.sort
            } for tag in all_tags]

            all_tag_list.sort(key=lambda x: (x['sort'], x['name']))

            groups.append({
                'name': '所有标签',
                'plate': '',
                'tags': all_tag_list
            })
            # print(f"[API] '所有标签'分组中的标签数量: {len(all_tag_list)}")

        total_tags = sum(len(group['tags']) for group in groups)
        # print(f"[API] 最终分组数: {len(groups)}, 总标签数: {total_tags}")

        # 验证：确保所有启用的标签都被包含
        included_ids = set()
        for group in groups:
            for tag in group['tags']:
                included_ids.add(tag['id'])

        all_tag_ids = set(str(tag.id) for tag in all_tags)

        missing_ids = all_tag_ids - included_ids
        # if missing_ids:
        #     print(f"[API] 警告: 有 {len(missing_ids)} 个标签未被包含!")
        #     for tag_id in missing_ids:
        #         tag = tags_dict.get(tag_id)
        #         if tag:
        #             # print(f"  未包含: ID: {tag.id}, 名称: {tag.tag_name}, 父级: {tag.parent_id}")
        # else:
        #     # print("[API] 所有标签都已被包含")

        # 构建响应数据
        response_data = {
            'success': True,
            'model': model_type,
            'selected_tags': selected_tags,
            'groups': groups,
            'total_tags': total_tags
        }

        return JsonResponse(response_data)

    except Exception as e:
        print(f"[API] 错误: {str(e)}")
        import traceback
        traceback.print_exc()

        return JsonResponse({
            'success': False,
            'error': str(e),
            'groups': [],
            'selected_tags': []
        }, status=500)



# 在 register_admin_urls 函数中添加调试API

# 注册API路由到Wagtail管理后台
@hooks.register('register_admin_urls')
def register_admin_urls():
    return [
        path('api/tags/', get_tags_api, name='get_tags_api'),
        # path('api/test-tags/', test_tags_api, name='test_tags_api'),
    ]



def add_project_plate_multiselect_js():
    js_code = """
    <script>
    document.addEventListener('DOMContentLoaded', function() {
        // 检查是否在项目管理编辑页面
        const isProjectEditPage = window.location.pathname.includes('/admin/snippets/caseManager/project/') &&
                                 (window.location.pathname.includes('/edit/') || window.location.pathname.includes('/create/'));

        if (!isProjectEditPage) {
            return;
        }

        console.log('在项目管理编辑页面，开始初始化多选业务板块');

        // 初始化函数
        function initProjectPlateMultiselect() {
            console.log('=== 开始初始化项目管理多选业务板块 ===');

            // 查找字段
            const plateIdsHiddenField = document.querySelector('#plate_ids_hidden');
            const plateHiddenField = document.querySelector('#id_plate_hidden');
            const plateIdHiddenField = document.querySelector('#id_plate_id_hidden');
            const dummySelect = document.querySelector('.plate-multiselect-dummy');

            if (!plateIdsHiddenField || !dummySelect) {
                console.log('未找到多选业务板块字段，重试中...');
                setTimeout(initProjectPlateMultiselect, 500);
                return;
            }

            console.log('找到多选业务板块字段');

            // 检查是否已经存在多选容器
            if (document.getElementById('project-plate-multiselect-container')) {
                console.log('多选容器已存在，跳过初始化');
                return;
            }

            // 创建多选业务板块容器
            const multiselectContainer = document.createElement('div');
            multiselectContainer.id = 'project-plate-multiselect-container';
            multiselectContainer.className = 'project-plate-multiselect-container';

            // 创建标题
            const title = document.createElement('h4');
            title.textContent = '选择业务板块（可多选）';
            multiselectContainer.appendChild(title);

            // 创建已选板块区域
            const selectedArea = document.createElement('div');
            selectedArea.className = 'project-plate-selected-area';

            const selectedHeader = document.createElement('div');
            selectedHeader.className = 'project-plate-selected-header';

            const selectedTitle = document.createElement('h5');
            selectedTitle.textContent = '已选业务板块';
            selectedHeader.appendChild(selectedTitle);

            const clearBtn = document.createElement('button');
            clearBtn.type = 'button';
            clearBtn.className = 'project-clear-plates-btn';
            clearBtn.textContent = '清空所有';
            clearBtn.addEventListener('click', function() {
                if (confirm('确定要清空所有已选业务板块吗？')) {
                    window.ProjectPlateMultiselect.clearAllPlates();
                }
            });
            selectedHeader.appendChild(clearBtn);

            selectedArea.appendChild(selectedHeader);

            const selectedContainer = document.createElement('div');
            selectedContainer.id = 'project-plate-selected-container';
            selectedContainer.className = 'project-plate-selected-container';
            selectedContainer.innerHTML = '<div class="project-no-selected-plates">暂无已选业务板块</div>';
            selectedArea.appendChild(selectedContainer);

            multiselectContainer.appendChild(selectedArea);

            // 创建选项容器
            const optionsContainer = document.createElement('div');
            optionsContainer.id = 'project-plate-options-container';
            optionsContainer.className = 'project-plate-options-container';

            // 从虚拟选择框中获取选项
            const dummySelectOptions = Array.from(dummySelect.options);
            const options = dummySelectOptions.filter(option => option.value); // 过滤掉空值选项

            console.log('找到的选项数据:', options.map(opt => ({value: opt.value, text: opt.textContent})));

            // 获取当前已选中的板块ID
            const selectedPlateIds = plateIdsHiddenField.value ?
                plateIdsHiddenField.value.split(',').map(id => id.trim()).filter(id => id) : [];

            console.log('当前已选板块ID:', selectedPlateIds);

            // 为每个选项创建按钮
            options.forEach(option => {
                const plateOption = document.createElement('div');
                plateOption.className = 'project-plate-option';
                plateOption.textContent = option.textContent;
                plateOption.dataset.plateId = option.value;
                plateOption.dataset.plateName = option.textContent;

                // 检查是否已选中
                if (selectedPlateIds.includes(option.value)) {
                    plateOption.classList.add('selected');
                }

                // 点击事件
                plateOption.addEventListener('click', function() {
                    const plateId = this.dataset.plateId;
                    const plateName = this.dataset.plateName;

                    console.log('点击板块:', plateId, plateName);

                    if (window.ProjectPlateMultiselect.isPlateSelected(plateId)) {
                        // 已选中，取消选中
                        window.ProjectPlateMultiselect.removePlate(plateId);
                        this.classList.remove('selected');
                    } else {
                        // 未选中，选中
                        window.ProjectPlateMultiselect.addPlate(plateId, plateName);
                        this.classList.add('selected');
                    }

                    // 添加点击动画
                    this.style.transform = 'scale(0.95)';
                    setTimeout(() => {
                        this.style.transform = '';
                    }, 150);
                });

                optionsContainer.appendChild(plateOption);
            });

            multiselectContainer.appendChild(optionsContainer);

            // 将容器插入到表单中合适的位置
            const form = document.querySelector('form');
            if (form) {
                // 查找项目类型字段之后插入
                const projectTypeField = form.querySelector('.field-project_type');
                if (projectTypeField) {
                    projectTypeField.parentNode.insertBefore(multiselectContainer, projectTypeField.nextSibling);
                } else {
                    // 如果没有找到项目类型字段，插入到表单开始
                    form.insertBefore(multiselectContainer, form.firstChild);
                }

                // 隐藏虚拟选择框
                dummySelect.style.display = 'none';

                console.log('多选业务板块容器已插入');
            }

            // 初始化 ProjectPlateMultiselect 对象
            window.ProjectPlateMultiselect = {
                plateIdsHiddenField: plateIdsHiddenField,
                plateHiddenField: plateHiddenField,
                plateIdHiddenField: plateIdHiddenField,
                selectedPlates: new Map(),

                // 从隐藏字段加载已选板块
                loadSelectedPlatesFromField: function() {
                    const plateIds = this.plateIdsHiddenField.value ?
                        this.plateIdsHiddenField.value.split(',').map(id => id.trim()).filter(id => id) : [];

                    this.selectedPlates.clear();

                    // 根据ID获取板块名称
                    plateIds.forEach(plateId => {
                        // 从选项中找到对应的板块名称
                        const option = options.find(opt => opt.value === plateId);
                        if (option) {
                            this.selectedPlates.set(plateId, {
                                id: plateId,
                                name: option.textContent
                            });
                        }
                    });

                    console.log('从字段加载的已选板块:', Array.from(this.selectedPlates.values()));
                    this.updateSelectedPlatesUI();
                },

                // 添加板块
                addPlate: function(plateId, plateName) {
                    if (!plateId || !plateName) return;

                    this.selectedPlates.set(plateId, {
                        id: plateId,
                        name: plateName
                    });

                    this.updateFields();
                    this.updateSelectedPlatesUI();
                },

                // 移除板块
                removePlate: function(plateId) {
                    this.selectedPlates.delete(plateId);
                    this.updateFields();
                    this.updateSelectedPlatesUI();
                },

                // 清空所有板块
                clearAllPlates: function() {
                    this.selectedPlates.clear();
                    this.updateFields();
                    this.updateSelectedPlatesUI();

                    // 更新选项按钮的选中状态
                    document.querySelectorAll('.project-plate-option').forEach(btn => {
                        btn.classList.remove('selected');
                    });
                },

                // 更新字段
                updateFields: function() {
                    const plateIds = Array.from(this.selectedPlates.keys());
                    const plateNames = Array.from(this.selectedPlates.values()).map(plate => plate.name);

                    // 更新隐藏字段
                    this.plateIdsHiddenField.value = plateIds.join(', ');
                    this.plateHiddenField.value = plateNames.join('|||');
                    this.plateIdHiddenField.value = plateIds.join(',');

                    // 触发输入事件
                    this.plateIdsHiddenField.dispatchEvent(new Event('input', { bubbles: true }));
                    this.plateHiddenField.dispatchEvent(new Event('input', { bubbles: true }));
                    this.plateIdHiddenField.dispatchEvent(new Event('input', { bubbles: true }));

                    console.log('更新字段 - 板块ID:', plateIds);
                    console.log('更新字段 - 板块名称:', plateNames);
                },

                // 更新已选板块的UI
                updateSelectedPlatesUI: function() {
                    const container = document.getElementById('project-plate-selected-container');
                    if (!container) return;

                    const plates = Array.from(this.selectedPlates.values());

                    if (plates.length === 0) {
                        container.innerHTML = '<div class="project-no-selected-plates">暂无已选业务板块</div>';
                        return;
                    }

                    container.innerHTML = plates.map(plate => `
                        <div class="project-plate-selected-tag" data-plate-id="${plate.id}">
                            ${plate.name}
                            <span class="plate-remove" onclick="window.ProjectPlateMultiselect.removePlate('${plate.id}')">×</span>
                        </div>
                    `).join('');
                },

                // 检查板块是否已选中
                isPlateSelected: function(plateId) {
                    return this.selectedPlates.has(plateId);
                }
            };

            // 初始化加载已选板块
            window.ProjectPlateMultiselect.loadSelectedPlatesFromField();

            console.log('项目管理多选业务板块初始化完成');
        }

        // 延迟初始化，确保页面完全加载
        setTimeout(initProjectPlateMultiselect, 1000);
    });

    console.log('=== 项目管理多选业务板块脚本加载完成 ===');
    </script>
    """
    return js_code

#-------------------------------------------------
# 案例管理页面的业务板块选择功能（单选下拉框）
@hooks.register('insert_global_admin_css')
def add_case_management_plate_select_css():
    """案例管理页面的业务板块选择CSS样式"""
    css = """
    <style>
    .case-plate-select-container {
        margin: 20px 0;
        padding: 20px;
        background: #f9f9f9;
        border: 1px solid #e0e0e0;
        border-radius: 8px;
    }

    .case-plate-select-container h4 {
        margin: 0 0 15px 0;
        color: #333;
        font-size: 16px;
        font-weight: 600;
    }

    .case-plate-select-area {
        margin-bottom: 20px;
    }

    .case-plate-select-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 15px;
    }

    .case-plate-select-header h5 {
        margin: 0;
        color: #555;
        font-size: 14px;
        font-weight: 600;
    }

    .case-plate-select {
        width: 100%;
        padding: 8px 12px;
        border: 1px solid #ccc;
        border-radius: 4px;
        background-color: white;
        font-size: 14px;
        color: #333;
        cursor: pointer;
        outline: none;
        transition: border-color 0.3s;
    }

    .case-plate-select:focus {
        border-color: #007cba;
        box-shadow: 0 0 0 2px rgba(0, 124, 186, 0.2);
    }

    .case-plate-select option {
        padding: 8px;
        background-color: white;
        color: #333;
    }

    .case-plate-current {
        margin-top: 10px;
        padding: 10px;
        background: #f0f8ff;
        border: 1px solid #cce7ff;
        border-radius: 4px;
        color: #0066cc;
        font-size: 13px;
    }

    .case-plate-current strong {
        color: #004499;
    }

    .case-plate-no-selection {
        padding: 10px;
        background: #f9f9f9;
        border: 1px solid #e0e0e0;
        border-radius: 4px;
        color: #666;
        font-size: 13px;
        text-align: center;
    }

    .case-plate-selected-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 10px;
    }

    .case-plate-selected-header h5 {
        margin: 0;
        color: #555;
        font-size: 14px;
        font-weight: 500;
    }

    .case-clear-plates-btn {
        background: #dc3545;
        color: white;
        border: none;
        padding: 5px 12px;
        border-radius: 4px;
        font-size: 12px;
        cursor: pointer;
        transition: background 0.3s;
    }

    .case-clear-plates-btn:hover {
        background: #c82333;
    }

    /* 项目搜索下拉框样式 */
    .searchable-select {
        position: relative;
        width: 150%;
        max-width: 400px;
    }

    .searchable-select input {
        width: 150%;
        padding: 8px 12px;
        border: 1px solid #ccc;
        border-radius: 4px;
        font-size: 14px;
        outline: none;
        transition: border-color 0.3s;
    }

    .searchable-select input:focus {
        border-color: #007cba;
        box-shadow: 0 0 0 2px rgba(0, 124, 186, 0.2);
    }

    .searchable-select .dropdown {
        position: absolute;
        top: 150%;
        left: 0;
        right: 0;
        background: white;
        border: 1px solid #ccc;
        border-top: none;
        border-radius: 0 0 4px 4px;
        max-height: 200px;
        overflow-y: auto;
        z-index: 1000;
        display: none;
    }

    .searchable-select .dropdown.show {
        display: block;
    }

    .searchable-select .dropdown-item {
        padding: 8px 12px;
        cursor: pointer;
        font-size: 14px;
        border-bottom: 1px solid #f0f0f0;
    }

    .searchable-select .dropdown-item:hover,
    .searchable-select .dropdown-item.highlighted {
        background: #f0f8ff;
        color: #007cba;
    }

    .searchable-select .dropdown-item:last-child {
        border-bottom: none;
    }

    .searchable-select .no-results {
        padding: 12px;
        text-align: center;
        color: #999;
        font-style: italic;
    }

    /* 业务板块多选下拉框样式 */
    .plate-multiselect {
        display: block;
    }

    .plate-multiselect .checkbox-group {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
        gap: 8px;
        margin-top: 10px;
    }

    .plate-multiselect .checkbox-item {
        display: flex;
        align-items: center;
        padding: 8px 12px;
        background: #f9f9f9;
        border: 1px solid #e0e0e0;
        border-radius: 4px;
        cursor: pointer;
        transition: all 0.2s;
    }

    .plate-multiselect .checkbox-item:hover {
        background: #f0f8ff;
        border-color: #007cba;
    }

    .plate-multiselect .checkbox-item input[type="checkbox"] {
        margin-right: 8px;
        transform: scale(1.2);
    }

    .plate-multiselect .checkbox-item label {
        margin: 0;
        cursor: pointer;
        font-size: 14px;
        color: #333;
    }

    .plate-multiselect .checkbox-item.selected {
        background: #007cba;
        border-color: #007cba;
        color: white;
    }

    .plate-multiselect .checkbox-item.selected label {
        color: white;
    }

    .plate-multiselect .selected-count {
        margin-top: 10px;
        padding: 8px 12px;
        background: #f0f8ff;
        border: 1px solid #cce7ff;
        border-radius: 4px;
        color: #0066cc;
        font-size: 13px;
    }
    </style>
    """
    return css


# 案例管理页面的文件夹上传功能
@hooks.register('insert_global_admin_js')
def add_case_management_folder_upload_js():
    """案例管理页面的文件夹上传JavaScript"""
    js_code = """
    <script>
    document.addEventListener('DOMContentLoaded', function() {
        // 检查是否在案例管理编辑页面
        const isCaseManagementEditPage = window.location.pathname.includes('/admin/snippets/caseManager/casemanagement/') &&
                                        (window.location.pathname.includes('/edit/') || window.location.pathname.includes('/create/'));

        if (!isCaseManagementEditPage) {
            return;
        }

        console.log('在案例管理编辑页面，开始初始化文件夹上传功能');

        // 延迟初始化，确保页面完全加载
        setTimeout(function() {
            // 查找文件上传区域 - 尝试多种可能的选择器
            let filePanel = document.querySelector('.file-upload-section');
            
            if (!filePanel) {
                // 尝试查找包含表单的区域
                const forms = document.querySelectorAll('form');
                for (let form of forms) {
                    // 检查是否是案例管理表单
                    if (form.action && form.action.includes('casemanagement')) {
                        filePanel = form;
                        break;
                    }
                }
            }
            
            if (!filePanel) {
                console.log('未找到文件上传区域，重试中...');
                return;
            }

            // 检查是否已经存在文件夹上传按钮
            if (document.getElementById('folder-upload-btn')) {
                console.log('文件夹上传按钮已存在，跳过初始化');
                return;
            }

            // 创建文件夹上传按钮
            const folderUploadBtn = document.createElement('button');
            folderUploadBtn.type = 'button';
            folderUploadBtn.id = 'folder-upload-btn';
            folderUploadBtn.textContent = '选择文件夹上传';
            folderUploadBtn.style.cssText = 'background: #52c41a; color: white; padding: 8px 16px; border: none; border-radius: 4px; margin-left: 10px; cursor: pointer;';
            
            // 创建进度指示器
            const progressContainer = document.createElement('div');
            progressContainer.id = 'folder-upload-progress';
            progressContainer.style.cssText = 'margin-top: 10px; display: none;';
            progressContainer.innerHTML = `
                <div style="height: 20px; background: #f0f0f0; border-radius: 4px; overflow: hidden;">
                    <div id="folder-upload-progress-bar" style="height: 100%; width: 0%; background: #52c41a; transition: width 0.3s;"></div>
                </div>
                <div id="folder-upload-status" style="margin-top: 5px; font-size: 12px;"></div>
            `;

            // 添加按钮到文件上传区域
            const fileUploadActions = filePanel.querySelector('.folder-upload-actions');
            if (fileUploadActions) {
                fileUploadActions.appendChild(folderUploadBtn);
                fileUploadActions.appendChild(progressContainer);
            } else {
                // 如果找不到特定区域，查找合适的位置
                const form = filePanel.tagName === 'FORM' ? filePanel : filePanel.querySelector('form');
                if (form) {
                    // 在表单顶部添加
                    const firstField = form.querySelector('.field, .form-group, .w-field__wrapper');
                    if (firstField) {
                        firstField.parentNode.insertBefore(folderUploadBtn, firstField);
                        firstField.parentNode.insertBefore(progressContainer, firstField);
                    } else {
                        form.appendChild(folderUploadBtn);
                        form.appendChild(progressContainer);
                    }
                } else {
                    // 直接添加到文件面板
                    filePanel.appendChild(folderUploadBtn);
                    filePanel.appendChild(progressContainer);
                }
            }

            // 绑定按钮点击事件
            folderUploadBtn.addEventListener('click', function() {
                triggerFolderUpload();
            });

            // 文件夹上传处理函数
            function triggerFolderUpload() {
                const input = document.createElement('input');
                input.type = 'file';
                input.webkitdirectory = true;
                input.multiple = true;
                input.style.display = 'none';
                document.body.appendChild(input);
                
                input.onchange = function(e) {
                    const files = e.target.files;
                    console.log('选择了', files.length, '个文件');
                    
                    if (files.length === 0) {
                        document.body.removeChild(input);
                        return;
                    }
                    
                    processFolderFiles(files);
                };
                
                input.click();
            }

            // 处理文件夹中的文件
            function processFolderFiles(files) {
                const form = document.querySelector('form');
                if (!form) {
                    console.error('未找到表单，无法上传文件');
                    return;
                }

                // 显示进度条
                const progressBar = document.getElementById('folder-upload-progress-bar');
                const progressStatus = document.getElementById('folder-upload-status');
                const progressContainer = document.getElementById('folder-upload-progress');
                progressContainer.style.display = 'block';
                
                // 创建隐藏字段存储文件数据
                let hiddenField = document.getElementById('uploaded_files_data');
                if (!hiddenField) {
                    hiddenField = document.createElement('input');
                    hiddenField.type = 'hidden';
                    hiddenField.name = 'uploaded_files_data';
                    hiddenField.id = 'uploaded_files_data';
                    form.appendChild(hiddenField);
                }
                
                // 添加文件夹上传标识字段
                let folderUploadFlag = document.getElementById('is_folder_upload');
                if (!folderUploadFlag) {
                    folderUploadFlag = document.createElement('input');
                    folderUploadFlag.type = 'hidden';
                    folderUploadFlag.name = 'is_folder_upload';
                    folderUploadFlag.id = 'is_folder_upload';
                    folderUploadFlag.value = 'true';
                    form.appendChild(folderUploadFlag);
                }
                
                // 读取所有文件
                let processed = 0;
                const fileData = [];
                const totalFiles = files.length;
                
                updateProgress(0, `准备读取 ${totalFiles} 个文件...`);
                
                Array.from(files).forEach((file, index) => {
                    const reader = new FileReader();
                    reader.onload = function(e) {
                        fileData[index] = {
                            name: file.name,
                            type: file.type,
                            size: file.size,
                            content: e.target.result
                        };
                        
                        processed++;
                        const progressPercent = Math.round((processed / totalFiles) * 100);
                        updateProgress(progressPercent, `已处理 ${processed}/${totalFiles} 个文件`);
                        
                        if (processed === totalFiles) {
                            hiddenField.value = JSON.stringify(fileData);
                            updateProgress(100, '文件准备完成，将创建 ' + totalFiles + ' 个独立案例');
                            alert('文件夹上传准备完成，共 ' + totalFiles + ' 个文件，将创建 ' + totalFiles + ' 个独立案例');
                            
                            // 自动提交表单
                            setTimeout(function() {
                                form.submit();
                            }, 500);
                        }
                    };
                    
                    reader.onerror = function() {
                        processed++;
                        console.error(`读取文件 "${file.name}" 失败`);
                    };
                    
                    reader.readAsDataURL(file);
                });
            }
            
            // 更新进度条
            function updateProgress(percent, text) {
                const progressBar = document.getElementById('folder-upload-progress-bar');
                const progressStatus = document.getElementById('folder-upload-status');
                
                if (progressBar) {
                    progressBar.style.width = percent + '%';
                }
                if (progressStatus) {
                    progressStatus.textContent = text;
                }
            }

            console.log('案例管理文件夹上传功能初始化完成');
        }, 1000);
    });
    </script>
    """
    return js_code


@hooks.register('insert_global_admin_js')
def add_case_management_folder_upload_js_hook():
    """案例管理页面的文件夹上传JavaScript Hook"""
    return add_case_management_folder_upload_js()


# 案例管理页面的业务板块选择功能（单选下拉框）
@hooks.register('insert_global_admin_js')
def add_case_management_plate_select_js():
    """案例管理页面的业务板块选择JavaScript"""
    js_code = """
    <script>
    document.addEventListener('DOMContentLoaded', function() {
        // 检查是否在案例管理编辑页面
        const isCaseManagementEditPage = window.location.pathname.includes('/admin/snippets/caseManager/casemanagement/') &&
                                        (window.location.pathname.includes('/edit/') || window.location.pathname.includes('/create/'));

        if (!isCaseManagementEditPage) {
            return;
        }

        console.log('在案例管理编辑页面，开始初始化业务板块下拉选择');

        // 初始化函数
        function initCaseManagementPlateSelect() {
            console.log('=== 开始初始化案例管理业务板块下拉选择 ===');

            // 查找表单字段
            const plateChoiceField = document.querySelector('.plate-select');
            const plateHiddenField = document.querySelector('#id_plate');
            const relatedPlateField = document.querySelector('#id_related_plate');

            if (!plateChoiceField || !plateHiddenField || !relatedPlateField) {
                console.log('未找到业务板块字段，重试中...');
                setTimeout(initCaseManagementPlateSelect, 500);
                return;
            }

            console.log('找到业务板块下拉字段');

            // 检查是否已经初始化过
            if (document.getElementById('case-plate-select-container')) {
                console.log('业务板块下拉容器已存在，跳过初始化');
                return;
            }

            // 创建业务板块选择容器
            const selectContainer = document.createElement('div');
            selectContainer.id = 'case-plate-select-container';
            selectContainer.className = 'case-plate-select-container';

            // 创建标题
            const title = document.createElement('h4');
            title.textContent = '选择业务板块';
            selectContainer.appendChild(title);

            // 创建选择区域
            const selectArea = document.createElement('div');
            selectArea.className = 'case-plate-select-area';

            const selectHeader = document.createElement('div');
            selectHeader.className = 'case-plate-select-header';

            const selectTitle = document.createElement('h5');
            selectTitle.textContent = '当前选择的业务板块';
            selectHeader.appendChild(selectTitle);

            selectArea.appendChild(selectHeader);

            // 创建下拉选择框（替换原来的字段）
            const selectBox = plateChoiceField.cloneNode(true);
            selectBox.className = 'case-plate-select';
            selectArea.appendChild(selectBox);

            // 创建当前选择显示区域
            const currentDisplay = document.createElement('div');
            currentDisplay.className = 'case-plate-current';
            currentDisplay.innerHTML = '<strong>未选择</strong>';
            selectArea.appendChild(currentDisplay);

            selectContainer.appendChild(selectArea);

            // 将容器插入到页面上（在原始字段之前）
            plateChoiceField.parentNode.insertBefore(selectContainer, plateChoiceField);

            // 隐藏原始字段
            plateChoiceField.style.display = 'none';

            // 更新当前显示
            function updateCurrentDisplay() {
                const selectedOption = selectBox.options[selectBox.selectedIndex];
                if (selectedOption && selectedOption.value) {
                    currentDisplay.innerHTML = '<strong>已选择：</strong> ' + selectedOption.text;
                } else {
                    currentDisplay.innerHTML = '<strong>未选择</strong>';
                }
            }

            // 初始化显示
            updateCurrentDisplay();

            // 绑定变化事件
            selectBox.addEventListener('change', function() {
                console.log('业务板块选择变化:', this.value);
                updateCurrentDisplay();

                // 更新隐藏字段
                if (this.value) {
                    // 获取选中选项的文本
                    const selectedOption = this.options[this.selectedIndex];
                    plateHiddenField.value = selectedOption.text;

                    // 设置 related_plate 字段
                    relatedPlateField.value = this.value;
                    console.log('设置 related_plate 字段:', this.value);
                } else {
                    plateHiddenField.value = '';
                    relatedPlateField.value = '';
                }
            });

            console.log('案例管理业务板块下拉选择功能初始化完成');
        }

        // 延迟初始化，确保DOM完全加载
        setTimeout(initCaseManagementPlateSelect, 500);
    });
    </script>
    """
    return js_code


#-------------------------------------------------


#------------------合并所有CSS和JS------------------


# 确保以下函数被调用
@hooks.register('insert_global_admin_css')
def add_global_admin_css():
    # 合并所有CSS
    css = ""
    css += add_case_material_css()
    css += add_horizontal_tag_css()
    css += add_tag_tree_css()
    css += add_case_management_plate_select_css()  # 案例管理
    css += add_login_page_styles()
    return css


# 案例管理页面的项目搜索下拉框JavaScript
@hooks.register('insert_global_admin_js')
def add_case_management_project_search_js():
    """案例管理页面的项目搜索下拉框JavaScript"""
    js_code = """
    <script>
    document.addEventListener('DOMContentLoaded', function() {
        // 检查是否在案例管理编辑页面
        const isCaseManagementEditPage = window.location.pathname.includes('/admin/snippets/caseManager/casemanagement/') &&
                                        (window.location.pathname.includes('/edit/') || window.location.pathname.includes('/create/'));

        if (!isCaseManagementEditPage) {
            return;
        }

        console.log('在案例管理编辑页面，开始初始化项目搜索下拉框');

        // 初始化函数
        function initProjectSearch() {
            console.log('=== 开始初始化项目搜索下拉框 ===');

            // 查找项目选择字段
            const projectField = document.querySelector('#id_project_choice');
            const relatedProjectField = document.querySelector('#id_related_project');
            const projectIdField = document.querySelector('#id_project_id');
            const projectNameField = document.querySelector('#id_project_name');

            if (!projectField) {
                console.log('未找到项目选择字段，重试中...');
                setTimeout(initProjectSearch, 500);
                return;
            }

            console.log('找到项目选择字段');

            // 检查是否已经初始化过
            if (projectField.parentElement.classList.contains('searchable-select-initialized')) {
                console.log('项目搜索下拉框已初始化，跳过');
                return;
            }

            // 标记已初始化
            projectField.parentElement.classList.add('searchable-select-initialized');

            // 替换原始select为可搜索的下拉框
            const originalSelect = projectField;
            const selectContainer = document.createElement('div');
            selectContainer.className = 'searchable-select';

            // 创建搜索输入框
            const searchInput = document.createElement('input');
            searchInput.type = 'text';
            searchInput.placeholder = originalSelect.getAttribute('data-placeholder') || '请输入项目名称搜索';
            searchInput.className = 'search-input';
            selectContainer.appendChild(searchInput);

            // 创建下拉结果容器
            const dropdown = document.createElement('div');
            dropdown.className = 'dropdown';
            selectContainer.appendChild(dropdown);

            // 创建隐藏字段来保存选择的值
            const hiddenField = document.createElement('input');
            hiddenField.type = 'hidden';
            hiddenField.name = originalSelect.name;
            hiddenField.id = originalSelect.id;
            hiddenField.value = originalSelect.value || '';
            selectContainer.appendChild(hiddenField);

            // 替换原始字段
            originalSelect.parentNode.replaceChild(selectContainer, originalSelect);

            // 获取所有选项数据
            const allOptions = Array.from(originalSelect.options)
                .filter(option => option.value)
                .map(option => ({
                    value: option.value,
                    text: option.textContent,
                    selected: option.selected
                }));

            console.log('获取到项目选项:', allOptions);

            // 过滤和显示选项
            function filterOptions(searchTerm) {
                dropdown.innerHTML = '';

                if (!searchTerm) {
                    // 显示所有选项（限制数量）
                    const limitedOptions = allOptions.slice(0, 20);
                    showOptions(limitedOptions);
                    return;
                }

                const filteredOptions = allOptions.filter(option =>
                    option.text.toLowerCase().includes(searchTerm.toLowerCase())
                );

                showOptions(filteredOptions);

                if (filteredOptions.length === 0) {
                    dropdown.innerHTML = '<div class="no-results">未找到匹配的项目</div>';
                }
            }

            // 显示选项
            function showOptions(options) {
                options.forEach(option => {
                    const optionDiv = document.createElement('div');
                    optionDiv.className = 'option-item';
                    optionDiv.textContent = option.text;
                    optionDiv.dataset.value = option.value;

                    if (option.selected) {
                        optionDiv.classList.add('selected');
                        searchInput.value = option.text;
                    }

                    optionDiv.addEventListener('click', function() {
                        selectOption(option);
                        hideDropdown();
                    });

                    dropdown.appendChild(optionDiv);
                });
            }

            // 选择选项
                    function selectOption(option) {
                        hiddenField.value = option.value;
                        searchInput.value = option.text;

                        // 更新相关字段
                        if (relatedProjectField) {
                            relatedProjectField.value = option.value;
                        }
                        if (projectIdField) {
                            projectIdField.value = option.value;
                        }
                        if (projectNameField) {
                            projectNameField.value = option.text;
                        }

                        // 触发change事件
                        hiddenField.dispatchEvent(new Event('change', { bubbles: true }));
                        console.log('选择项目:', option.text, '(ID:', option.value, ')');

                        const apiUrl = `/admin/snippets/caseManager/api/get_project_detail/?id=${encodeURIComponent(option.value)}`;
                        fetch(apiUrl)
                            .then(response => {
                                if (!response.ok) {
                                    throw new Error(`HTTP error! status: ${response.status}`);
                                }
                                return response.json();
                            })
                            .then(data => {
                                if (!data || !data.success || !data.project) return;
                                const project = data.project;
                                if (!project.plate) {
                                    const customCheckboxes = document.querySelectorAll('.plate-multiselect .plate-checkbox');
                                    if (customCheckboxes.length) {
                                        customCheckboxes.forEach(cb => {
                                            if (cb.checked) {
                                                cb.checked = false;
                                                cb.dispatchEvent(new Event('change', { bubbles: true }));
                                            }
                                        });
                                    } else {
                                        const plateInputs = document.querySelectorAll('input[type="checkbox"][name="plate"]');
                                        plateInputs.forEach(input => {
                                            if (input.checked) {
                                                input.checked = false;
                                                input.dispatchEvent(new Event('change', { bubbles: true }));
                                            }
                                        });
                                        const plateSelect = document.querySelector('#id_plate_choices, select[multiple][name="plate"]');
                                        if (plateSelect) {
                                            Array.from(plateSelect.options).forEach(opt => {
                                                opt.selected = false;
                                            });
                                            plateSelect.dispatchEvent(new Event('change', { bubbles: true }));
                                        }
                                    }
                                    const plateHiddenField = document.getElementById('id_plate');
                                    if (plateHiddenField && plateHiddenField.value) {
                                        plateHiddenField.value = '';
                                        plateHiddenField.dispatchEvent(new Event('change', { bubbles: true }));
                                    }
                                    return;
                                }

                                let plates = [];
                                const rawPlate = String(project.plate || '');
                                if (rawPlate.includes('|||')) {
                                    plates = rawPlate.split('|||');
                                } else {
                                    plates = rawPlate.split(/[，,]/);
                                }
                                plates = plates.map(p => String(p || '').trim()).filter(Boolean);
                                const normalize = (val) => String(val || '').replace(/\s+/g, '').trim();
                                const normalizedPlateSet = new Set(plates.map(normalize).filter(Boolean));

                                function syncHiddenPlateField() {
                                    const plateHiddenField = document.getElementById('id_plate');
                                    if (plateHiddenField) {
                                        const joined = plates.join('|||');
                                        if (plateHiddenField.value !== joined) {
                                            plateHiddenField.value = joined;
                                            plateHiddenField.dispatchEvent(new Event('change', { bubbles: true }));
                                        }
                                    }
                                }

                                function applyPlateSelection(attempt) {
                                    const customCheckboxes = document.querySelectorAll('.plate-multiselect .plate-checkbox');
                                    if (customCheckboxes.length) {
                                        customCheckboxes.forEach(cb => {
                                            const checkboxItem = cb.closest('.checkbox-item');
                                            const labelText = checkboxItem ? checkboxItem.querySelector('label')?.textContent : '';
                                            const valueKey = normalize(cb.value);
                                            const labelKey = normalize(labelText);
                                            const shouldCheck = normalizedPlateSet.has(valueKey) || normalizedPlateSet.has(labelKey);
                                            if (cb.checked !== shouldCheck) {
                                                cb.checked = shouldCheck;
                                                cb.dispatchEvent(new Event('change', { bubbles: true }));
                                            }
                                        });
                                        syncHiddenPlateField();
                                        return;
                                    }

                                    const plateInputs = document.querySelectorAll('input[type="checkbox"][name="plate"]');
                                    if (plateInputs.length) {
                                        plateInputs.forEach(input => {
                                            const labelText = document.querySelector(`label[for="${input.id}"]`)?.textContent || '';
                                            const valueKey = normalize(input.value);
                                            const labelKey = normalize(labelText);
                                            const shouldCheck = normalizedPlateSet.has(valueKey) || normalizedPlateSet.has(labelKey);
                                            if (input.checked !== shouldCheck) {
                                                input.checked = shouldCheck;
                                                input.dispatchEvent(new Event('change', { bubbles: true }));
                                            }
                                        });
                                        syncHiddenPlateField();
                                        return;
                                    }

                                    const plateSelect = document.querySelector('#id_plate_choices, select[multiple][name="plate"]');
                                    if (plateSelect) {
                                        Array.from(plateSelect.options).forEach(opt => {
                                            const valueKey = normalize(opt.value);
                                            const labelKey = normalize(opt.textContent);
                                            opt.selected = normalizedPlateSet.has(valueKey) || normalizedPlateSet.has(labelKey);
                                        });
                                        plateSelect.dispatchEvent(new Event('change', { bubbles: true }));
                                        syncHiddenPlateField();
                                        return;
                                    }

                                    const labelMatches = Array.from(document.querySelectorAll('label')).filter(l => {
                                        const txt = normalize(l.textContent || '');
                                        return normalizedPlateSet.has(txt);
                                    });
                                    if (labelMatches.length) {
                                        labelMatches.forEach(l => {
                                            const forId = l.getAttribute('for');
                                            const cb = forId ? document.getElementById(forId) : null;
                                            if (cb && cb.type === 'checkbox') {
                                                if (!cb.checked) {
                                                    cb.checked = true;
                                                    cb.dispatchEvent(new Event('change', { bubbles: true }));
                                                }
                                                try { l.click(); } catch (e) {}
                                            }
                                        });
                                        syncHiddenPlateField();
                                        return;
                                    }

                                    const plateHiddenField = document.getElementById('id_plate');
                                    if (plateHiddenField) {
                                        syncHiddenPlateField();
                                        return;
                                    }

                                    if ((attempt || 0) < 12) {
                                        setTimeout(() => applyPlateSelection((attempt || 0) + 1), 200);
                                    }
                                }

                                applyPlateSelection(0);
                            })
                            .catch(() => {});
                    }

            // 隐藏下拉框
            function hideDropdown() {
                dropdown.style.display = 'none';
            }

            // 显示下拉框
            function showDropdown() {
                dropdown.style.display = 'block';
                filterOptions(searchInput.value);
            }

            // 搜索输入事件
            searchInput.addEventListener('input', function() {
                const value = this.value;
                if (value === '') {
                    // 清空选择
                    hiddenField.value = '';
                    if (relatedProjectField) relatedProjectField.value = '';
                    if (projectIdField) projectIdField.value = '';
                    if (projectNameField) projectNameField.value = '';
                }
                showDropdown();
            });

            // 聚焦事件
            searchInput.addEventListener('focus', showDropdown);

            // 失焦事件（延迟隐藏，允许点击选项）
            searchInput.addEventListener('blur', function() {
                setTimeout(hideDropdown, 200);
            });

            // 点击外部隐藏
            document.addEventListener('click', function(e) {
                if (!selectContainer.contains(e.target)) {
                    hideDropdown();
                }
            });

            // 键盘导航
            searchInput.addEventListener('keydown', function(e) {
                const options = dropdown.querySelectorAll('.option-item');
                const currentSelected = dropdown.querySelector('.option-item.selected');

                if (e.key === 'ArrowDown') {
                    e.preventDefault();
                    if (currentSelected) {
                        currentSelected.classList.remove('selected');
                        const next = currentSelected.nextElementSibling || options[0];
                        next.classList.add('selected');
                        next.scrollIntoView({ block: 'nearest' });
                    } else if (options[0]) {
                        options[0].classList.add('selected');
                    }
                } else if (e.key === 'ArrowUp') {
                    e.preventDefault();
                    if (currentSelected) {
                        currentSelected.classList.remove('selected');
                        const prev = currentSelected.previousElementSibling || options[options.length - 1];
                        prev.classList.add('selected');
                        prev.scrollIntoView({ block: 'nearest' });
                    } else if (options[options.length - 1]) {
                        options[options.length - 1].classList.add('selected');
                    }
                } else if (e.key === 'Enter') {
                    e.preventDefault();
                    if (currentSelected) {
                        const optionData = allOptions.find(opt => opt.value === currentSelected.dataset.value);
                        if (optionData) {
                            selectOption(optionData);
                            hideDropdown();
                        }
                    }
                } else if (e.key === 'Escape') {
                    hideDropdown();
                }
            });

            console.log('项目搜索下拉框初始化完成');
        }

        // 延迟初始化，确保页面完全加载
        setTimeout(initProjectSearch, 800);
    });
    </script>
    """
    return js_code


# 案例管理页面的业务板块多选下拉框JavaScript
@hooks.register('insert_global_admin_js')
def add_case_management_plate_multiselect_js():
    """案例管理页面的业务板块多选下拉框JavaScript"""
    js_code = """
    <script>
    document.addEventListener('DOMContentLoaded', function() {
        // 检查是否在案例管理编辑页面
        const isCaseManagementEditPage = window.location.pathname.includes('/admin/snippets/caseManager/casemanagement/') &&
                                        (window.location.pathname.includes('/edit/') || window.location.pathname.includes('/create/'));

        if (!isCaseManagementEditPage) {
            return;
        }

        console.log('在案例管理编辑页面，开始初始化业务板块多选下拉框');

        // 初始化函数
        function initPlateMultiselect() {
            console.log('=== 开始初始化业务板块多选下拉框 ===');

            // 查找业务板块字段
            const plateField = document.querySelector('#id_plate_choices');
            const plateHiddenField = document.querySelector('#id_plate');
            const relatedPlateField = document.querySelector('#id_related_plate');

            if (!plateField) {
                console.log('未找到业务板块字段，重试中...');
                setTimeout(initPlateMultiselect, 500);
                return;
            }

            console.log('找到业务板块字段');

            // 检查是否已经初始化过
            if (plateField.parentElement.classList.contains('plate-multiselect-initialized')) {
                console.log('业务板块多选下拉框已初始化，跳过');
                return;
            }

            // 标记已初始化
            plateField.parentElement.classList.add('plate-multiselect-initialized');

            // 获取所有选项数据
            const allOptions = Array.from(plateField.options)
                .filter(option => option.value)
                .map(option => ({
                    value: option.value,
                    text: option.textContent,
                    checked: option.selected
                }));

            console.log('获取到业务板块选项:', allOptions);

            // 替换原始字段为多选下拉框
            const originalField = plateField;
            const container = document.createElement('div');
            container.className = 'plate-multiselect';

            // 创建容器结构
            container.innerHTML = `
                <div class="multiselect-container">
                    <div class="multiselect-header">
                        <span class="multiselect-title">选择业务板块（可多选）</span>
                        <span class="selected-count">已选择 0 个</span>
                    </div>
                    <div class="multiselect-selected">
                        <div class="selected-items"></div>
                    </div>
                    <div class="multiselect-dropdown">
                        <input type="text" class="multiselect-search" placeholder="请输入业务板块名称搜索">
                        <div class="checkbox-group"></div>
                    </div>
                </div>
            `;

            // 替换原始字段
            originalField.parentNode.replaceChild(container, originalField);

            // 隐藏原始字段，但保留在DOM中
            originalField.style.display = 'none';

            // 获取元素引用
            const selectedCountSpan = container.querySelector('.selected-count');
            const selectedItemsDiv = container.querySelector('.selected-items');
            const searchInput = container.querySelector('.multiselect-search');
            const checkboxGroup = container.querySelector('.checkbox-group');

            // 当前选择的选项
            let selectedOptions = new Set();
            let allCheckboxes = [];

            // 创建复选框选项
            function createCheckboxes(options = allOptions) {
                checkboxGroup.innerHTML = '';
                allCheckboxes = [];

                options.forEach(option => {
                    const checkboxItem = document.createElement('div');
                    checkboxItem.className = 'checkbox-item';

                    const checkbox = document.createElement('input');
                    checkbox.type = 'checkbox';
                    checkbox.value = option.value;
                    checkbox.id = `plate_${option.value}`;
                    checkbox.className = 'plate-checkbox';

                    const label = document.createElement('label');
                    label.setAttribute('for', `plate_${option.value}`);
                    label.textContent = option.text;

                    checkboxItem.appendChild(checkbox);
                    checkboxItem.appendChild(label);
                    checkboxGroup.appendChild(checkboxItem);
                    allCheckboxes.push({ checkbox, label, option });

                    // 复选框变化事件
                    checkbox.addEventListener('change', function() {
                        if (this.checked) {
                            selectedOptions.add(option);
                        } else {
                            selectedOptions.delete(option);
                        }
                        updateSelectedItems();
                        updateHiddenFields();
                        updateSelectedCount();
                    });

                    // 如果是已选中的，初始化状态
                    if (option.checked) {
                        selectedOptions.add(option);
                        checkbox.checked = true;
                    }
                });
            }

            // 更新已选项目显示
            function updateSelectedItems() {
                if (selectedOptions.size === 0) {
                    selectedItemsDiv.innerHTML = '<div class="no-selection">未选择任何业务板块</div>';
                    return;
                }

                selectedItemsDiv.innerHTML = Array.from(selectedOptions).map(option => `
                    <span class="selected-item" data-value="${option.value}">
                        ${option.text}
                        <span class="remove-item" data-value="${option.value}">×</span>
                    </span>
                `).join('');

                // 添加移除事件
                selectedItemsDiv.querySelectorAll('.remove-item').forEach(removeBtn => {
                    removeBtn.addEventListener('click', function() {
                        const value = this.dataset.value;
                        const option = Array.from(selectedOptions).find(opt => opt.value === value);
                        if (option) {
                            selectedOptions.delete(option);
                            // 更新对应的复选框
                            const checkbox = allCheckboxes.find(cb => cb.option.value === value)?.checkbox;
                            if (checkbox) {
                                checkbox.checked = false;
                            }
                            updateSelectedItems();
                            updateHiddenFields();
                            updateSelectedCount();
                        }
                    });
                });
            }

            // 更新隐藏字段
            function updateHiddenFields() {
                const selectedValues = Array.from(selectedOptions).map(opt => opt.value);
                const selectedTexts = Array.from(selectedOptions).map(opt => opt.text);

                // 更新原始字段的选中状态
                Array.from(originalField.options).forEach(option => {
                    option.selected = selectedValues.includes(option.value);
                });

                // 更新隐藏字段
                if (plateHiddenField) {
                    plateHiddenField.value = selectedTexts.join('|||');
                }
                if (relatedPlateField && selectedValues.length > 0) {
                    relatedPlateField.value = selectedValues[0]; // 设置第一个选中的作为主关联
                }

                // 触发change事件
                originalField.dispatchEvent(new Event('change', { bubbles: true }));
                if (plateHiddenField) {
                    plateHiddenField.dispatchEvent(new Event('change', { bubbles: true }));
                }
                if (relatedPlateField) {
                    relatedPlateField.dispatchEvent(new Event('change', { bubbles: true }));
                }

                console.log('更新字段 - 选中的业务板块:', selectedTexts);
            }

            // 更新选择计数
            function updateSelectedCount() {
                const count = selectedOptions.size;
                selectedCountSpan.textContent = `已选择 ${count} 个`;
            }

            // 搜索过滤
            function filterOptions(searchTerm) {
                if (!searchTerm) {
                    createCheckboxes(allOptions);
                    return;
                }

                const filteredOptions = allOptions.filter(option =>
                    option.text.toLowerCase().includes(searchTerm.toLowerCase())
                );

                createCheckboxes(filteredOptions);

                // 恢复选中状态
                selectedOptions.forEach(selectedOption => {
                    const checkbox = allCheckboxes.find(cb => cb.option.value === selectedOption.value)?.checkbox;
                    if (checkbox) {
                        checkbox.checked = true;
                    }
                });
            }

            // 搜索输入事件
            searchInput.addEventListener('input', function() {
                filterOptions(this.value);
            });

            // 初始化
            createCheckboxes();
            updateSelectedItems();
            updateSelectedCount();

            console.log('业务板块多选下拉框初始化完成');
        }

        // 延迟初始化，确保页面完全加载
        setTimeout(initPlateMultiselect, 1000);
    });
    </script>
    """
    return js_code


@hooks.register('insert_global_admin_js')
def add_global_admin_js():
    # 合并所有JavaScript
    js = ""
    js += add_menu_click_handler()
    js += add_case_material_tabs()
    js += add_horizontal_tag_filter()
    js += add_tag_tree_js()
    js += add_case_management_plate_select_js()  # 案例管理
    js += add_case_management_project_search_js()  # 项目搜索
    js += add_case_management_plate_multiselect_js()  # 业务板块多选
    return js


#-------------------------------------------------
#---------------调试----------------------
# 在 wagtail_hooks.py 中添加调试函数
@hooks.register('before_edit_page')
def debug_project_form(request, page):
    print(f"Request path: {request.path}")
    print(f"Page model: {page.__class__.__name__}")
    return None

@hooks.register('before_create_snippet')
def debug_snippet_form(request, model):
    print(f"Request path: {request.path}")
    print(f"Model: {model.__name__}")
    if hasattr(model, 'base_form'):
        print(f"Model base_form: {model.base_form}")
    return None


#----------------------------------------
#--------------注册移动端API路由------------

# 修改 caseManager/wagtail_hooks.py
# 在文件末尾添加以下代码

@hooks.register('register_admin_urls')
def register_api_urls():
    """注册移动端API路由"""
    from django.urls import path, include

    return [
        path('api/mobile/v1/', include('caseManager.api.urls')),
    ]


@hooks.register('insert_global_admin_css')
def add_api_docs_css():
    """API文档CSS"""
    css = """
    <style>
    .api-docs {
        background: #f8f9fa;
        padding: 20px;
        border-radius: 8px;
        margin: 20px 0;
    }
    .api-endpoint {
        background: white;
        border: 1px solid #ddd;
        border-radius: 4px;
        padding: 15px;
        margin-bottom: 10px;
    }
    .api-method {
        display: inline-block;
        padding: 3px 8px;
        border-radius: 3px;
        font-weight: bold;
        margin-right: 10px;
    }
    .method-get { background: #61affe; color: white; }
    .method-post { background: #49cc90; color: white; }
    .method-put { background: #fca130; color: white; }
    .method-delete { background: #f93e3e; color: white; }
    </style>
    """
    return css



#-----------------------------------------


@hooks.register('insert_global_admin_css')
def add_case_image_preview_css():
    css = """
    <style>
    /* 案例列表图片预览样式 */
    td.field-cover_image_preview {
        vertical-align: middle;
        text-align: center;
        padding: 5px !important;
    }

    /* 图片容器样式 */
    td.field-cover_image_preview div {
        margin: 0 auto;
    }

    /* 调整表格列宽 */
    th.field-cover_image_preview {
        width: 100px;
        min-width: 100px;
        max-width: 100px;
        text-align: center;
    }

    /* 图片加载失败样式 */
    td.field-cover_image_preview span {
        display: block;
        padding: 10px 0;
    }

    /* 鼠标悬停显示完整文件名 */
    td.field-cover_image_preview div[title] {
        cursor: help;
    }
    </style>
    """
    return css

#-------------------------
#-----------------------------------------
@hooks.register('insert_global_admin_css')
def add_image_preview_css():
    """添加图片预览的CSS样式 - 安全版本"""
    css = """
    <style>
    .image-preview-modal {
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(0, 0, 0, 0.9);
        z-index: 9999;
        display: none;
        justify-content: center;
        align-items: center;
        opacity: 0;
        transition: opacity 0.3s ease;
    }

    .image-preview-modal.active {
        display: flex;
        opacity: 1;
    }

    .image-preview-container {
        max-width: 90%;
        max-height: 90%;
        position: relative;
        background: #000;
        border-radius: 8px;
        overflow: hidden;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5);
        animation: modalIn 0.3s ease;
    }

    @keyframes modalIn {
        from {
            transform: scale(0.8);
            opacity: 0;
        }
        to {
            transform: scale(1);
            opacity: 1;
        }
    }

    .preview-image {
        display: block;
        max-width: 100%;
        max-height: calc(90vh - 60px);
        margin: 0 auto;
        cursor: zoom-in;
        transition: transform 0.3s ease;
    }

    .preview-image.zoomed {
        cursor: zoom-out;
        transform: scale(1.5);
    }

    .preview-toolbar {
        position: absolute;
        bottom: 0;
        left: 0;
        right: 0;
        background: rgba(0, 0, 0, 0.8);
        padding: 12px 20px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }

    .preview-actions {
        display: flex;
        gap: 10px;
    }

    .preview-btn {
        background: rgba(255, 255, 255, 0.1);
        border: none;
        color: white;
        padding: 6px 12px;
        border-radius: 4px;
        cursor: pointer;
        font-size: 12px;
        display: flex;
        align-items: center;
        gap: 5px;
        transition: background 0.2s;
    }

    .preview-btn:hover {
        background: rgba(255, 255, 255, 0.2);
    }

    .preview-close {
        position: absolute;
        top: 15px;
        right: 15px;
        background: rgba(0, 0, 0, 0.5);
        border: none;
        color: white;
        width: 36px;
        height: 36px;
        border-radius: 50%;
        cursor: pointer;
        font-size: 20px;
        display: flex;
        align-items: center;
        justify-content: center;
        transition: background 0.2s;
        z-index: 10;
    }

    .preview-close:hover {
        background: rgba(0, 0, 0, 0.8);
    }

    .preview-nav {
        position: absolute;
        top: 50%;
        transform: translateY(-50%);
        background: rgba(0, 0, 0, 0.5);
        border: none;
        color: white;
        width: 40px;
        height: 40px;
        border-radius: 50%;
        cursor: pointer;
        font-size: 20px;
        display: flex;
        align-items: center;
        justify-content: center;
        transition: background 0.2s;
        z-index: 10;
    }

    .preview-nav:hover {
        background: rgba(0, 0, 0, 0.8);
    }

    .preview-prev {
        left: 20px;
    }

    .preview-next {
        right: 20px;
    }

    .preview-info {
        color: white;
        font-size: 14px;
        opacity: 0.9;
        max-width: 50%;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }

    .preview-counter {
        color: rgba(255, 255, 255, 0.7);
        font-size: 12px;
    }

    .case-image-preview:hover {
        border-color: #007d7e;
        box-shadow: 0 2px 8px rgba(0, 125, 126, 0.2);
    }

    .preview-loading {
        position: absolute;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        width: 40px;
        height: 40px;
        border: 3px solid rgba(255, 255, 255, 0.3);
        border-radius: 50%;
        border-top-color: white;
        animation: spin 1s linear infinite;
    }

    @keyframes spin {
        to { transform: translate(-50%, -50%) rotate(360deg); }
    }

    @media (max-width: 768px) {
        .image-preview-container {
            max-width: 95%;
            max-height: 95%;
        }

        .preview-toolbar {
            padding: 8px 15px;
        }

        .preview-btn {
            padding: 4px 8px;
            font-size: 11px;
        }

        .preview-nav {
            width: 35px;
            height: 35px;
            font-size: 18px;
        }

        .preview-close {
            width: 32px;
            height: 32px;
            font-size: 18px;
        }
    }
    </style>
    """
    return css


@hooks.register('insert_global_admin_js')
def add_image_preview_js():
    """添加图片预览的JavaScript功能 - 安全版本"""
    js = """
    <script>
    document.addEventListener('DOMContentLoaded', function() {
        if (!window.location.pathname.includes('/admin/snippets/caseManager/casemanagement/')) {
            return;
        }

        console.log('初始化案例图片预览功能');

        // 创建图片预览模态框
        function createImagePreviewModal() {
            const modal = document.createElement('div');
            modal.className = 'image-preview-modal';
            modal.innerHTML = '<div class="image-preview-container">' +
                '<button class="preview-close" title="Close (ESC)">X</button>' +
                '<button class="preview-nav preview-prev" title="Previous (Left)"><</button>' +
                '<button class="preview-nav preview-next" title="Next (Right)">></button>' +
                '<div class="preview-loading" style="display: none;"></div>' +
                '<img class="preview-image" src="" alt="Preview Image">' +
                '<div class="preview-toolbar">' +
                '<div class="preview-info"></div>' +
                '<div class="preview-counter"></div>' +
                '<div class="preview-actions">' +
                '<button class="preview-btn" title="Zoom (Z)" id="preview-zoom">Zoom</button>' +
                '<button class="preview-btn" title="Download (D)" id="preview-download">Download</button>' +
                '<button class="preview-btn" title="Rotate (R)" id="preview-rotate">Rotate</button>' +
                '</div></div></div>';
            document.body.appendChild(modal);
            return modal;
        }

        // 初始化图片预览系统
        function initImagePreview() {
            const modal = createImagePreviewModal();
            const previewImage = modal.querySelector('.preview-image');
            const previewClose = modal.querySelector('.preview-close');
            const previewPrev = modal.querySelector('.preview-prev');
            const previewNext = modal.querySelector('.preview-next');
            const previewZoom = document.getElementById('preview-zoom');
            const previewDownload = document.getElementById('preview-download');
            const previewRotate = document.getElementById('preview-rotate');
            const previewInfo = modal.querySelector('.preview-info');
            const previewCounter = modal.querySelector('.preview-counter');
            const previewLoading = modal.querySelector('.preview-loading');

            let currentIndex = 0;
            let imageList = [];
            let isZoomed = false;
            let rotation = 0;

            // 收集页面中的所有图片
            function collectImages() {
                const imageElements = document.querySelectorAll('.case-image-preview img[src]');
                imageList = [];

                imageElements.forEach((img, index) => {
                    const container = img.closest('.case-image-preview');
                    const imageUrl = container.getAttribute('data-image-url') || img.src;
                    const row = container.closest('tr');
                    let caseInfo = '';

                    if (row) {
                        const nameCell = row.querySelector('td.title a');
                        if (nameCell) {
                            caseInfo = nameCell.textContent.trim();
                        }
                    }

                    imageList.push({
                        url: imageUrl,
                        element: img,
                        container: container,
                        info: caseInfo,
                        index: index
                    });
                });

                console.log('Found ' + imageList.length + ' images');
            }

            // 显示图片
            function showImage(index) {
                if (imageList.length === 0) return;

                if (index < 0) index = imageList.length - 1;
                if (index >= imageList.length) index = 0;

                currentIndex = index;
                const imageData = imageList[currentIndex];

                // 显示加载动画
                previewLoading.style.display = 'block';
                previewImage.style.display = 'none';

                // 重置缩放和旋转
                isZoomed = false;
                rotation = 0;
                previewImage.classList.remove('zoomed');
                previewImage.style.transform = 'rotate(0deg)';

                // 加载图片
                const img = new Image();
                img.onload = function() {
                    previewImage.src = imageData.url;
                    previewImage.alt = imageData.info || 'Case Image';
                    previewImage.style.display = 'block';
                    previewLoading.style.display = 'none';

                    // 更新信息
                    previewInfo.textContent = imageData.info || 'Case Image';
                    previewCounter.textContent = (currentIndex + 1) + ' / ' + imageList.length;

                    // 高亮当前图片
                    imageList.forEach(item => {
                        item.container.style.border = '1px solid #ddd';
                    });
                    imageData.container.style.border = '2px solid #007d7e';
                };

                img.onerror = function() {
                    previewLoading.style.display = 'none';
                    previewImage.src = '';
                    previewImage.alt = 'Image load failed';
                    previewInfo.textContent = 'Image load failed';
                    console.error('Image load failed:', imageData.url);
                };

                img.src = imageData.url;
            }

            // 打开模态框
            function openModal(index) {
                collectImages();
                if (imageList.length === 0) {
                    alert('No images found to preview');
                    return;
                }

                modal.classList.add('active');
                showImage(index);

                // 阻止背景滚动
                document.body.style.overflow = 'hidden';
            }

            // 关闭模态框
            function closeModal() {
                modal.classList.remove('active');

                // 恢复背景滚动
                document.body.style.overflow = '';

                // 移除图片高亮
                imageList.forEach(item => {
                    item.container.style.border = '1px solid #ddd';
                });
            }

            // 缩放图片
            function toggleZoom() {
                isZoomed = !isZoomed;
                previewImage.classList.toggle('zoomed', isZoomed);
            }

            // 旋转图片
            function rotateImage() {
                rotation = (rotation + 90) % 360;
                previewImage.style.transform = 'rotate(' + rotation + 'deg)';
            }

            // 下载图片
            function downloadImage() {
                const imageData = imageList[currentIndex];
                const link = document.createElement('a');
                link.href = imageData.url;
                link.download = 'case-image-' + (currentIndex + 1) + '.' + imageData.url.split('.').pop();
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
            }

            // 事件监听器
            previewClose.addEventListener('click', closeModal);
            previewPrev.addEventListener('click', function() { showImage(currentIndex - 1); });
            previewNext.addEventListener('click', function() { showImage(currentIndex + 1); });
            previewZoom.addEventListener('click', toggleZoom);
            previewDownload.addEventListener('click', downloadImage);
            previewRotate.addEventListener('click', rotateImage);

            // 键盘快捷键
            document.addEventListener('keydown', function(e) {
                if (!modal.classList.contains('active')) return;

                switch(e.key) {
                    case 'Escape':
                        closeModal();
                        break;
                    case 'ArrowLeft':
                        showImage(currentIndex - 1);
                        break;
                    case 'ArrowRight':
                        showImage(currentIndex + 1);
                        break;
                    case 'z':
                    case 'Z':
                        toggleZoom();
                        break;
                    case 'r':
                    case 'R':
                        rotateImage();
                        break;
                    case 'd':
                    case 'D':
                        downloadImage();
                        break;
                }

                // 阻止默认行为
                if (['Escape', 'ArrowLeft', 'ArrowRight', 'z', 'Z', 'r', 'R', 'd', 'D'].includes(e.key)) {
                    e.preventDefault();
                }
            });

            // 点击模态框背景关闭
            modal.addEventListener('click', function(e) {
                if (e.target === modal) {
                    closeModal();
                }
            });

            // 阻止图片点击事件冒泡
            previewImage.addEventListener('click', function(e) {
                e.stopPropagation();
            });

            // 返回打开模态框的函数
            return function(index) {
                openModal(index);
            };
        }

        // 等待页面加载完成，然后绑定点击事件
        setTimeout(function() {
            const openPreview = initImagePreview();

            // 为所有案例图片绑定点击事件
            const imageContainers = document.querySelectorAll('.case-image-preview');

            imageContainers.forEach((container, index) => {
                // 移除旧的点击事件（如果有）
                container.onclick = null;

                // 添加新的点击事件
                container.addEventListener('click', function(e) {
                    e.preventDefault();
                    e.stopPropagation();

                    // 获取图片URL
                    const img = this.querySelector('img');
                    if (img && img.src) {
                        openPreview(index);
                    }
                });

                // 添加鼠标悬停提示
                container.title = 'Click to preview image';
            });

            console.log('Bound ' + imageContainers.length + ' image preview events');
        }, 1000);
    });
    </script>
    """
    return js

#-------------------------
#-----------------------------------------

# 添加文件上传 CSS


# 在 wagtail_hooks.py 中添加文件上传CSS

#----------------------------------------
@hooks.register('insert_global_admin_js')
def global_admin_js():
    """添加图片预览的JavaScript - 重新编写的版本"""
    js_code = """
    <script>
    (function() {
        'use strict';

        // 初始化图片预览功能
        function initImagePreview() {
            console.log('初始化图片预览功能...');

            // 绑定点击事件到所有图片预览容器
            bindImagePreviewEvents();

            // 监听DOM变化，以便在动态加载内容时重新绑定事件
            setupMutationObserver();
        }

        // 绑定图片预览点击事件
        function bindImagePreviewEvents() {
            // 移除旧的点击事件，避免重复绑定
            document.removeEventListener('click', handleImageClick);

            // 添加新的点击事件
            document.addEventListener('click', handleImageClick);

            console.log('图片预览事件绑定完成');
        }

        // 处理图片点击事件
        function handleImageClick(event) {
            var target = event.target;

            // 检查点击的是否是图片预览容器或其子元素
            var previewContainer = target.closest('.case-image-preview');
            if (!previewContainer) return;

            event.preventDefault();
            event.stopPropagation();

            // 获取图片信息
            var imageUrl = previewContainer.getAttribute('data-image-url');
            var originalUrl = previewContainer.getAttribute('data-original-url');
            var thumbnailUrl = previewContainer.getAttribute('data-thumbnail-url');
            var isWatermarked = previewContainer.getAttribute('data-watermarked') === 'true';

            console.log('点击图片预览:', {
                imageUrl: imageUrl,
                originalUrl: originalUrl,
                thumbnailUrl: thumbnailUrl,
                isWatermarked: isWatermarked
            });

            // 显示图片模态框
            showImageModal(imageUrl, originalUrl, isWatermarked);
        }

        // 显示图片模态框
        function showImageModal(imageUrl, originalUrl, isWatermarked) {
            // 检查是否已经存在模态框，如果存在则移除
            var existingModal = document.getElementById('image-preview-modal');
            if (existingModal) {
                document.body.removeChild(existingModal);
            }

            // 创建模态框容器
            var modal = document.createElement('div');
            modal.id = 'image-preview-modal';
            modal.style.cssText = `
                position: fixed;
                top: 0;
                left: 0;
                width: 100%;
                height: 100%;
                background: rgba(0, 0, 0, 0.95);
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
                z-index: 999999;
                padding: 20px;
                box-sizing: border-box;
            `;

            // 创建图片容器
            var imageContainer = document.createElement('div');
            imageContainer.style.cssText = `
                max-width: 90%;
                max-height: 80%;
                display: flex;
                align-items: center;
                justify-content: center;
                position: relative;
                flex: 1;
                margin-bottom: 20px;
            `;

            // 创建图片元素
            var img = document.createElement('img');
            img.id = 'preview-image';
            img.src = imageUrl;
            img.style.cssText = `
                max-width: 100%;
                max-height: 100%;
                object-fit: contain;
                border-radius: 8px;
                box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5);
                background: #f5f5f5;
            `;
            img.alt = '图片预览';

            // 创建水印标签（如果是水印图）
            if (isWatermarked) {
                var watermarkLabel = document.createElement('div');
                watermarkLabel.style.cssText = `
                    position: absolute;
                    bottom: 15px;
                    right: 15px;
                    background: rgba(0, 125, 126, 0.95);
                    color: white;
                    padding: 6px 12px;
                    border-radius: 4px;
                    font-size: 13px;
                    font-weight: bold;
                    z-index: 100001;
                    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.3);
                `;
                watermarkLabel.textContent = '带水印预览';
                watermarkLabel.id = 'watermark-label';
                imageContainer.appendChild(watermarkLabel);
            }

            // 创建控制栏
            var controls = document.createElement('div');
            controls.style.cssText = `
                display: flex;
                gap: 12px;
                align-items: center;
                background: rgba(255, 255, 255, 0.1);
                padding: 15px;
                border-radius: 8px;
                backdrop-filter: blur(5px);
            `;

            // 创建查看原图按钮（如果是水印图且有原图）
            if (isWatermarked && originalUrl && originalUrl !== imageUrl) {
                var viewOriginalBtn = document.createElement('button');
                viewOriginalBtn.id = 'view-original-btn';
                viewOriginalBtn.style.cssText = `
                    padding: 10px 18px;
                    background: #007d7e;
                    color: white;
                    border: none;
                    border-radius: 4px;
                    cursor: pointer;
                    font-size: 14px;
                    font-weight: 500;
                    transition: all 0.2s ease;
                `;
                viewOriginalBtn.textContent = '查看原图';
                viewOriginalBtn.title = '切换到未加水印的原图';

                viewOriginalBtn.onmouseover = function() {
                    this.style.background = '#009fa0';
                    this.style.transform = 'translateY(-2px)';
                };
                viewOriginalBtn.onmouseout = function() {
                    this.style.background = '#007d7e';
                    this.style.transform = 'translateY(0)';
                };

                viewOriginalBtn.onclick = function() {
                    // 切换到原图
                    img.src = originalUrl;

                    // 隐藏水印标签
                    var watermarkLabel = document.getElementById('watermark-label');
                    if (watermarkLabel) {
                        watermarkLabel.style.display = 'none';
                    }

                    // 禁用查看原图按钮
                    this.disabled = true;
                    this.style.opacity = '0.5';
                    this.style.cursor = 'not-allowed';

                    // 显示切换回水印图的按钮
                    showViewWatermarkBtn();
                };

                controls.appendChild(viewOriginalBtn);
            }

            // 创建关闭按钮
            var closeBtn = document.createElement('button');
            closeBtn.style.cssText = `
                padding: 10px 18px;
                background: #666;
                color: white;
                border: none;
                border-radius: 4px;
                cursor: pointer;
                font-size: 14px;
                font-weight: 500;
                transition: all 0.2s ease;
            `;
            closeBtn.textContent = '关闭';
            closeBtn.title = '关闭预览';

            closeBtn.onmouseover = function() {
                this.style.background = '#888';
                this.style.transform = 'translateY(-2px)';
            };
            closeBtn.onmouseout = function() {
                this.style.background = '#666';
                this.style.transform = 'translateY(0)';
            };

            closeBtn.onclick = function() {
                document.body.removeChild(modal);
            };

            controls.appendChild(closeBtn);

            // 图片加载错误处理
            img.onerror = function() {
                console.error('图片加载失败:', this.src);

                // 如果是水印图加载失败，尝试加载原图
                if (isWatermarked && originalUrl && this.src !== originalUrl) {
                    console.log('尝试加载原图...');
                    this.src = originalUrl;

                    // 隐藏水印标签
                    var watermarkLabel = document.getElementById('watermark-label');
                    if (watermarkLabel) {
                        watermarkLabel.style.display = 'none';
                    }
                } else {
                    // 显示错误信息
                    this.style.display = 'none';
                    var errorDiv = document.createElement('div');
                    errorDiv.style.cssText = `
                        color: white;
                        text-align: center;
                        padding: 20px;
                        font-size: 16px;
                    `;
                    errorDiv.innerHTML = `
                        <div style="margin-bottom: 10px;">⚠️ 图片加载失败</div>
                        <div style="font-size: 12px; color: #ccc;">URL: ${this.src}</div>
                    `;
                    imageContainer.appendChild(errorDiv);
                }
            };

            // 图片加载成功处理
            img.onload = function() {
                console.log('图片加载成功:', this.src);

                // 如果是原图，隐藏水印标签
                if (this.src === originalUrl && this.src !== imageUrl) {
                    var watermarkLabel = document.getElementById('watermark-label');
                    if (watermarkLabel) {
                        watermarkLabel.style.display = 'none';
                    }
                }
            };

            // 组装模态框
            imageContainer.appendChild(img);
            modal.appendChild(imageContainer);
            modal.appendChild(controls);

            // 点击模态框背景关闭（但不点击内容区域）
            modal.addEventListener('click', function(event) {
                if (event.target === modal) {
                    document.body.removeChild(modal);
                }
            });

            // ESC键关闭
            document.addEventListener('keydown', function handleEsc(event) {
                if (event.key === 'Escape' || event.keyCode === 27) {
                    var modal = document.getElementById('image-preview-modal');
                    if (modal) {
                        document.body.removeChild(modal);
                        document.removeEventListener('keydown', handleEsc);
                    }
                }
            });

            // 添加到页面
            document.body.appendChild(modal);

            // 聚焦到模态框
            modal.focus();
        }

        // 显示切换回水印图的按钮
        function showViewWatermarkBtn() {
            var controls = document.querySelector('#image-preview-modal > div:last-child');
            if (!controls) return;

            var existingBtn = document.getElementById('view-watermark-btn');
            if (existingBtn) return;

            var viewWatermarkBtn = document.createElement('button');
            viewWatermarkBtn.id = 'view-watermark-btn';
            viewWatermarkBtn.style.cssText = `
                padding: 10px 18px;
                background: #40a9ff;
                color: white;
                border: none;
                border-radius: 4px;
                cursor: pointer;
                font-size: 14px;
                font-weight: 500;
                transition: all 0.2s ease;
            `;
            viewWatermarkBtn.textContent = '查看水印图';
            viewWatermarkBtn.title = '切换回带水印的图片';

            viewWatermarkBtn.onmouseover = function() {
                this.style.background = '#69c0ff';
                this.style.transform = 'translateY(-2px)';
            };
            viewWatermarkBtn.onmouseout = function() {
                this.style.background = '#40a9ff';
                this.style.transform = 'translateY(0)';
            };

            viewWatermarkBtn.onclick = function() {
                var previewContainer = document.querySelector('.case-image-preview');
                if (!previewContainer) return;

                var imageUrl = previewContainer.getAttribute('data-image-url');
                var img = document.getElementById('preview-image');

                if (img && imageUrl) {
                    img.src = imageUrl;

                    // 显示水印标签
                    var watermarkLabel = document.getElementById('watermark-label');
                    if (watermarkLabel) {
                        watermarkLabel.style.display = 'block';
                    }

                    // 重新启用查看原图按钮
                    var viewOriginalBtn = document.getElementById('view-original-btn');
                    if (viewOriginalBtn) {
                        viewOriginalBtn.disabled = false;
                        viewOriginalBtn.style.opacity = '1';
                        viewOriginalBtn.style.cursor = 'pointer';
                    }

                    // 移除这个按钮
                    controls.removeChild(this);
                }
            };

            // 添加到控制栏的第一个位置
            controls.insertBefore(viewWatermarkBtn, controls.firstChild);
        }

        // 设置MutationObserver监听DOM变化
        function setupMutationObserver() {
            var observer = new MutationObserver(function(mutations) {
                var shouldRebind = false;

                for (var i = 0; i < mutations.length; i++) {
                    var mutation = mutations[i];

                    if (mutation.type === 'childList' && mutation.addedNodes.length > 0) {
                        // 检查新增的节点中是否有图片预览容器
                        for (var j = 0; j < mutation.addedNodes.length; j++) {
                            var node = mutation.addedNodes[j];
                            if (node.nodeType === 1) { // 元素节点
                                if (node.classList && node.classList.contains('case-image-preview')) {
                                    shouldRebind = true;
                                } else if (node.querySelector && node.querySelector('.case-image-preview')) {
                                    shouldRebind = true;
                                }
                            }
                        }
                    }
                }

                if (shouldRebind) {
                    console.log('检测到新的图片预览容器，重新绑定事件...');
                    setTimeout(bindImagePreviewEvents, 100);
                }
            });

            observer.observe(document.body, {
                childList: true,
                subtree: true
            });

            console.log('MutationObserver已启动');
        }

        // 页面加载完成后初始化
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', initImagePreview);
        } else {
            initImagePreview();
        }

        // 导出函数到全局作用域，方便调试
        window.imagePreview = {
            init: initImagePreview,
            bindEvents: bindImagePreviewEvents,
            showModal: showImageModal
        };

        console.log('图片预览模块加载完成');
    })();
    </script>
    """

    from django.utils.safestring import mark_safe
    return mark_safe(js_code)
