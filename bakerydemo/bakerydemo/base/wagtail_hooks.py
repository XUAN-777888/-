from wagtail import hooks
from wagtail.admin.filters import WagtailFilterSet
from wagtail.admin.userbar import AccessibilityItem
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet, SnippetViewSetGroup

from bakerydemo.base.filters import RevisionFilterSetMixin
from bakerydemo.base.models import FooterText, Person

"""
N.B. To see what icons are available for use in Wagtail menus and StreamField block types,
enable the styleguide in settings:

INSTALLED_APPS = (
   ...
   'wagtail.contrib.styleguide',
   ...
)

or see https://thegrouchy.dev/general/2015/12/06/wagtail-streamfield-icons.html

This demo project also includes the wagtail-font-awesome-svg package, allowing further icons to be
installed as detailed here: https://github.com/allcaps/wagtail-font-awesome-svg#usage
"""


# @hooks.register("register_icons")
# def register_icons(icons):
#     return icons + [
#         "wagtail_font_awesome_svg/solid/suitcase.svg",
#         "wagtail_font_awesome_svg/solid/utensils.svg",
#     ]


class CustomAccessibilityItem(AccessibilityItem):
    axe_run_only = None


@hooks.register("construct_wagtail_userbar")
def replace_userbar_accessibility_item(request, items, page):
    items[:] = [
        CustomAccessibilityItem() if isinstance(item, AccessibilityItem) else item
        for item in items
    ]


class PersonFilterSet(RevisionFilterSetMixin, WagtailFilterSet):
    class Meta:
        model = Person
        fields = {
            "job_title": ["icontains"],
            "live": ["exact"],
            "locked": ["exact"],
        }


class PersonViewSet(SnippetViewSet):
    # Instead of decorating the Person model class definition in models.py with
    # @register_snippet - which has Wagtail automatically generate an admin interface for this model - we can also provide our own
    # SnippetViewSet class which allows us to customize the admin interface for this snippet.
    # See the documentation for SnippetViewSet for more details
    # https://docs.wagtail.org/en/stable/reference/viewsets.html#snippetviewset
    model = Person
    menu_label = "People"  # ditch this to use verbose_name_plural from model
    icon = "group"  # change as required
    list_display = ("first_name", "last_name", "job_title", "thumb_image")
    list_export = ("first_name", "last_name", "job_title")
    filterset_class = PersonFilterSet


class FooterTextFilterSet(RevisionFilterSetMixin, WagtailFilterSet):
    class Meta:
        model = FooterText
        fields = {
            "live": ["exact"],
        }


class FooterTextViewSet(SnippetViewSet):
    model = FooterText
    search_fields = ("body",)
    filterset_class = FooterTextFilterSet


# class BakerySnippetViewSetGroup(SnippetViewSetGroup):
#     menu_label = "Bakery Misc"
#     menu_icon = "utensils"  # change as required
#     menu_order = 300  # will put in 4th place (000 being 1st, 100 2nd)
#     items = (PersonViewSet, FooterTextViewSet)
#
#
# # When using a SnippetViewSetGroup class to group several SnippetViewSet classes together,
# # you only need to register the SnippetViewSetGroup class with Wagtail:
# register_snippet(BakerySnippetViewSetGroup)

from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet
from .models import CustomTag


class CustomTagViewSet(SnippetViewSet):
    model = CustomTag
    icon = 'tag'
    menu_label = '标签管理'
    menu_name = 'custom-tags'
    add_to_settings_menu = False
    list_display = ['name', 'display_business_modules', 'sort_order']
    list_filter = ['parent']
    search_fields = ['name']
    ordering = ['sort_order', 'name']

    # 在列表视图中显示层级
    def get_queryset(self, request):
        return CustomTag.objects.all()


# 注册片段
register_snippet(CustomTagViewSet)

from django.utils.safestring import mark_safe
from django.templatetags.static import static

@hooks.register('insert_global_admin_css')
def global_admin_css():
    return mark_safe(f'<link rel="stylesheet" href="{static("css/admin-custom.css")}">')


# @hooks.register('insert_global_admin_css')
# def add_mobile_responsive_css():
#     css = """
#     <style>
#     /* 移动端响应式样式 */
#     @media (max-width: 768px) {
#         /* 调整整体布局 */
#         .content-wrapper {
#             margin-left: 0 !important;
#         }
#
#         /* 调整菜单栏 */
#         .nav-main {
#             position: fixed;
#             left: -250px;
#             top: 0;
#             bottom: 0;
#             width: 250px;
#             transition: left 0.3s ease;
#             z-index: 1000;
#             background: #333;
#         }
#
#         .nav-main.open {
#             left: 0;
#         }
#
#         /* 添加菜单切换按钮 */
#         .mobile-menu-toggle {
#             display: block;
#             position: fixed;
#             top: 15px;
#             left: 15px;
#             z-index: 1001;
#             background: #007d7e;
#             color: white;
#             border: none;
#             border-radius: 4px;
#             padding: 8px 12px;
#             font-size: 14px;
#         }
#
#         /* 调整内容区域 */
#         .content {
#             padding: 10px !important;
#             margin-top: 60px !important;
#         }
#
#         /* 调整表格显示 */
#         .listing {
#             overflow-x: auto;
#             -webkit-overflow-scrolling: touch;
#         }
#
#         .listing table {
#             min-width: 600px;
#         }
#
#         /* 调整表单元素 */
#         .w-field__input,
#         .w-field__textarea {
#             width: 100% !important;
#             max-width: 100% !important;
#         }
#
#         /* 调整按钮 */
#         .button {
#             padding: 10px 15px;
#             font-size: 14px;
#             margin-bottom: 8px;
#         }
#
#         /* 调整导航标签 */
#         .case-material-tabs-container {
#             overflow-x: auto;
#             white-space: nowrap;
#             -webkit-overflow-scrolling: touch;
#         }
#
#         .case-material-tab {
#             min-width: 100px;
#             padding: 8px 12px;
#             font-size: 12px;
#         }
#
#         /* 调整模态框 */
#         .modal-content {
#             width: 95% !important;
#             margin: 10px auto !important;
#         }
#     }
#
#     /* 平板设备 */
#     @media (min-width: 769px) and (max-width: 1024px) {
#         .content-wrapper {
#             margin-left: 200px !important;
#         }
#
#         .nav-main {
#             width: 200px !important;
#         }
#
#         .listing table {
#             font-size: 13px;
#         }
#     }
#
#     /* 默认隐藏移动菜单按钮 */
#     .mobile-menu-toggle {
#         display: none;
#     }
#
#     /* 移动端触摸优化 */
#     @media (hover: none) and (pointer: coarse) {
#         .button,
#         .case-material-tab,
#         .w-tabs__tab,
#         input[type="checkbox"],
#         input[type="radio"] {
#             min-height: 44px;
#             min-width: 44px;
#         }
#
#         .w-field__input,
#         .w-field__textarea {
#             font-size: 16px; /* 防止iOS自动缩放 */
#         }
#     }
#     </style>
#     """
#     return css
#
#
# @hooks.register('insert_global_admin_js')
# def add_mobile_responsive_js():
#     js = """
#     <script>
#     document.addEventListener('DOMContentLoaded', function() {
#         // 创建移动端菜单切换按钮
#         const menuToggle = document.createElement('button');
#         menuToggle.className = 'mobile-menu-toggle';
#         menuToggle.innerHTML = '☰ 菜单';
#         document.body.appendChild(menuToggle);
#
#         // 获取左侧菜单
#         const navMain = document.querySelector('.nav-main');
#
#         // 点击按钮切换菜单
#         menuToggle.addEventListener('click', function() {
#             navMain.classList.toggle('open');
#         });
#
#         // 点击外部关闭菜单
#         document.addEventListener('click', function(event) {
#             if (!navMain.contains(event.target) &&
#                 !menuToggle.contains(event.target) &&
#                 window.innerWidth <= 768) {
#                 navMain.classList.remove('open');
#             }
#         });
#
#         // 窗口大小变化时调整
#         function handleResize() {
#             if (window.innerWidth > 768) {
#                 navMain.classList.remove('open');
#                 menuToggle.style.display = 'none';
#             } else {
#                 menuToggle.style.display = 'block';
#             }
#         }
#
#         window.addEventListener('resize', handleResize);
#         handleResize(); // 初始调用
#
#         // 触摸优化：为链接添加点击延迟处理
#         if ('ontouchstart' in window) {
#             const links = document.querySelectorAll('a');
#             links.forEach(link => {
#                 link.addEventListener('touchstart', function() {
#                     this.classList.add('active');
#                 });
#                 link.addEventListener('touchend', function() {
#                     setTimeout(() => {
#                         this.classList.remove('active');
#                     }, 150);
#                 });
#             });
#         }
#
#         // 优化表格在移动端的体验
#         const tables = document.querySelectorAll('.listing table');
#         tables.forEach(table => {
#             if (window.innerWidth <= 768) {
#                 table.parentElement.style.overflowX = 'auto';
#                 table.parentElement.style.webkitOverflowScrolling = 'touch';
#             }
#         });
#     });
#     </script>
#     """
#     return js
#
#
# @hooks.register('insert_global_admin_css')
# def add_touch_feedback_css():
#     css = """
#     <style>
#     /* 触摸反馈效果 */
#     a.active,
#     button.active,
#     .case-material-tab.active {
#         background-color: rgba(0, 125, 126, 0.1) !important;
#         transition: background-color 0.1s;
#     }
#
#     /* 移动端优化输入框 */
#     @media (max-width: 768px) {
#         select,
#         input[type="text"],
#         input[type="email"],
#         input[type="password"],
#         input[type="number"],
#         textarea {
#             font-size: 16px !important;
#             padding: 12px !important;
#         }
#
#         /* 防止iOS表单元素缩放 */
#         input[type="text"],
#         input[type="email"],
#         input[type="password"],
#         input[type="number"],
#         textarea {
#             -webkit-appearance: none;
#             border-radius: 0;
#         }
#     }
#
#     /* 移动端优化按钮 */
#     .button {
#         touch-action: manipulation;
#     }
#
#     /* 移动端隐藏不需要的元素 */
#     @media (max-width: 480px) {
#         .desktop-only {
#             display: none !important;
#         }
#
#         /* 简化表格显示 */
#         .listing td:nth-child(4),
#         .listing td:nth-child(5),
#         .listing td:nth-child(6) {
#             display: none;
#         }
#
#         .listing th:nth-child(4),
#         .listing th:nth-child(5),
#         .listing th:nth-child(6) {
#             display: none;
#         }
#     }
#     </style>
#     """
#     return css
