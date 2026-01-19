<template>
  <div class="cart-page">
    <div class="sticky-top-area">
      <div class="cart-header">
        <div class="header-logo">
          <img v-if="headerLogoUrl" :src="headerLogoUrl" class="header-logo-img" alt="Logo" />
        </div>
      </div>

      <div class="search-container">
        <div class="home-search-bar">
          <div class="home-search-input-wrap">
            <van-icon name="search" class="home-search-icon" />
            <input
              v-model="searchQuery"
              class="home-search-input"
              type="search"
              placeholder="搜索案例名称"
              @keyup.enter="handleSearch"
            />
          </div>
        <div class="home-search-actions">
          <van-button class="home-search-btn" size="mini" plain @click="handleSearch">
            确认
          </van-button>
          <van-button class="home-search-btn home-search-btn--filter" size="mini" plain @click="showDrawer = true">
            筛选
          </van-button>
          <van-button class="home-search-btn" size="mini" plain @click="handleCancel">
            清空
          </van-button>
        </div>
      </div>
      <div v-if="promptTitle1 || loading" class="home-search-tip">
        <span v-if="promptTitle1" class="home-search-tip-text">{{ promptTitle1 }}</span>
        <van-loading v-if="loading" class="home-search-tip-loading" size="12px" type="spinner" color="#ff0000" />
      </div>
    </div>
    
    <!-- 业务板块筛选 - 已移至抽屉 -->
    
    <!-- 筛选控制区域：按钮和结果统计在同一行 -->
    <div class="filter-controls">
      <!-- 第二行：已选中的筛选条件展示（业务板块和标签） -->
      <div class="active-filters-container" v-if="selectedPlates.length > 0 || selectedTags.length > 0">
        <!-- 业务板块标签 -->
        <span v-for="plateId in selectedPlates" :key="`plate-${plateId}`" class="active-filter-text">
          <span class="active-filter-text__label">{{ getPlateName(plateId) }}</span>
          <van-icon name="cross" class="active-filter-text__close" @click.stop="togglePlate(plateId)" />
        </span>
        
        <!-- 普通标签 -->
        <span v-for="tagId in selectedTags" :key="`tag-${tagId}`" class="active-filter-text">
          <span class="active-filter-text__label">{{ getTagName(tagId) }}</span>
          <van-icon
            name="cross"
            class="active-filter-text__close"
            @click.stop="toggleTag(tagId, getTagLevel(tagId))"
          />
        </span>
      </div>
    </div>

    <!-- 项目筛选显示标签 -->
    <div v-if="selectedProjectName" class="project-filter-display">
      <div class="project-filter-content">
        <span class="project-filter-label">{{ getFilterTypeLabel() }}:</span>
        <span class="project-filter-name">{{ getFilterDisplayText() }}</span>
        <van-button 
          type="default" 
          @click="clearProjectFilter" 
          size="mini"
          plain
          icon="cross"
        >
          清除
        </van-button>
      </div>
    </div>
    </div>

    <!-- 案例列表 - 响应式网格布局 -->
    <div class="card-goods">
      <div class="card-goods__item" v-for="item in goods" :key="item.id">
        <div class="card-item-wrapper" @click="goToCaseDetail(item.id)">
          <van-image 
            :src="getFullImageUrl(item.watermark_cover_url || item.cover_url || item.thumb)" 
            :fit="'cover'" 
            class="card-item-image"
            :error-icon="'photo-fail'"
            :loading-icon="'photo-o'"
            @error="onImageError(item)"
          />
          <div class="card-item-content">
            <div class="card-item-title">{{ item.title }}</div>
            <div class="card-item-desc">{{ item.desc }}</div>
          </div>
        </div>
      </div>
      
      <!-- 无数据提示 -->
      <div v-if="goods.length === 0" class="no-data">
        <van-empty description="暂无案例数据" />
      </div>
    </div>
    

    
    <!-- 置顶按钮 -->
    <van-back-top 
      right="20px"
      bottom="80px"
      :z-index="100"
      class="custom-back-top"
    >
      <div class="back-top-content">
        <van-icon name="arrow-up" size="20px" color="#ffffff" />
      </div>
    </van-back-top>

    <!-- 标签筛选抽屉 -->
    <van-popup 
      v-model:show="showDrawer" 
      position="bottom" 
      class="drawer-popup"
      @close="handleDrawerClose"
    >
      <div class="popup-wrapper">
        <div class="popup-header">
          <div class="popup-title">标签筛选</div>
          <van-icon name="cross" @click="handleDrawerClose" />
        </div>
        <div class="drawer-content">
        <div class="drawer-section">

        <!-- 业务板块筛选区域 -->
        <div class="drawer-section plate-section">
          <h3 class="section-title">业务板块</h3>
          <div class="plate-buttons">
            <van-button 
              v-for="plate in plateOptions" 
              :key="plate.id"
              :type="selectedPlates.includes(plate.id) ? 'primary' : 'default'"
              @click="togglePlate(plate.id)"
              size="small"
              plain
            >
              {{ plate.business_name }}
            </van-button>
          </div>
        </div>

          <div class="selected-tags-section" :class="{ 'has-selected': selectedTags.length > 0 }">
            <div class="selected-tags-header">
              <van-button 
                v-if="selectedTags.length > 0"
                type="default" 
                @click="clearTags" 
                size="small"
                plain
              >
                清空筛选
              </van-button>
            </div>
            
            <div v-if="selectedTags.length > 0" class="selected-tags-list">
              <div 
                v-for="tagId in selectedTags" 
                :key="tagId"
                class="selected-tag-item"
              >
                <span class="selected-tag-name">{{ getTagName(tagId) }}</span>
                <van-icon 
                  name="cross" 
                  class="tag-close-btn"
                  @click="toggleTag(tagId, getTagLevel(tagId))"
                />
              </div>
            </div>
            <div v-else class="no-selected-tags">
              <p>暂无选中的标签</p>
            </div>
          </div>
          
          <h3 class="section-title">所有标签</h3>
          <div class="tag-list">
            
            <!-- 动态渲染标签树 -->
        <div class="tag-container">
          <!-- 顶级标签循环 -->
          <div class="tag-group-wrapper" v-for="tag in tagOptions" :key="tag.id">
            <!-- 顶级标签行 -->
            <div class="tag-row">
              <!-- 顶级标签 - 点击展开/折叠子标签，点击选中标签 -->
              <van-tag 
                :type="selectedTags.includes(tag.id) ? 'primary' : 'default'"
                @click="handleRootTagClick(tag)"
                size="medium" 
                plain 
                class="drawer-tag root-tag"
              >
                {{ tag.tag_name }}
                <span v-if="tag.children && tag.children.length > 0" class="expand-icon">
                  {{ tag.expanded ? '▾' : '▸' }}
                </span>
              </van-tag>
              
              <!-- 子标签 - 只在顶级标签展开时显示在同一行横向排列 -->
              <div class="child-tags-container" v-if="tag.expanded && tag.children && tag.children.length > 0">
                <van-tag 
                  v-for="child in tag.children" 
                  :key="child.id"
                  :type="selectedTags.includes(child.id) ? 'primary' : 'default'"
                  @click="handleChildTagClick(child); $event.stopPropagation();"
                  size="medium" 
                  plain 
                  class="drawer-tag child-tag"
                >
                  {{ child.tag_name }}
                  <span v-if="child.children && child.children.length > 0" class="expand-icon">
                    {{ child.expanded ? '▾' : '▸' }}
                  </span>
                </van-tag>
              </div>
            </div>
          
            <!-- 孙标签展示区域 - 移到这里，每个顶级标签下面显示自己的孙标签 -->
            <div class="grandchild-area" v-if="tag.expanded">
              <div 
                v-for="child in tag.children" 
                :key="child.id + '-grandchild'"
                class="grandchild-row-wrapper"
              >
                <!-- 只显示已展开且有子标签的子标签的孙标签 -->
                <div v-if="child.expanded && child.children && child.children.length > 0" class="grandchild-row">
                  <!-- 空白占位符，与顶级标签对齐 -->
                  <div class="grandchild-placeholder"></div>
                  
                  <!-- 孙标签 -->
                  <div class="grandchild-tags-container">
                    <van-tag 
                      v-for="grandchild in child.children" 
                      :key="grandchild.id"
                      :type="selectedTags.includes(grandchild.id) ? 'primary' : 'default'"
                      @click="toggleTag(grandchild.id, grandchild.tag_level)"
                      size="medium" 
                      plain 
                      class="drawer-tag grandchild-tag"
                    >
                      {{ grandchild.tag_name }}
                    </van-tag>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
        </div>
          
          <div class="drawer-actions" style="display: none;">
            <van-button type="default" @click="clearTags">清除筛选</van-button>
            <van-button type="primary" @click="applyTagFilter">应用筛选</van-button>
          </div>
        </div>
      </div>
      
      <!-- 底部悬浮确认按钮 - 移出滚动区域 -->
      <div class="floating-confirm-btn" @click="applyTagFilter">
        <van-button 
          type="primary" 
          size="large"
          class="confirm-btn"
        >
          确认筛选 ({{ selectedTags.length }}个标签)
        </van-button>
      </div>
      </div>
    </van-popup>
  </div>
</template>

<script lang="ts" setup>
import { ref, onMounted, watch, onUnmounted, nextTick } from 'vue';
import { useRouter, useRoute } from 'vue-router';
import { showToast } from 'vant'; // 只保留方法的手动导入，组件由unplugin-vue-components自动导入
import { getBusinessPlatesAndTags, getFilteredCases, API_BASE_URL } from '@/api/index';

// 路由实例
const router = useRouter();
const route = useRoute();

// 获取筛选类型标签
const getFilterTypeLabel = () => {
  const filterType = route.query.filterType as string;
  if (filterType === 'number') {
    return '当前精确筛选项目编号';
  } else {
    return '当前筛选项目';
  }
};

// 获取筛选显示文本
const getFilterDisplayText = () => {
  const filterType = route.query.filterType as string;
  if (filterType === 'number') {
    return selectedProject.value; // 显示项目编号
  } else {
    return selectedProjectName.value || selectedProject.value; // 显示项目名称或编号
  }
};

// 获取完整的图片URL
const getFullImageUrl = (coverUrl: string) => {
  if (!coverUrl) return '';
  
  // 如果已经是完整的HTTP URL，直接返回
  if (coverUrl.startsWith('http://') || coverUrl.startsWith('https://')) {
    return coverUrl;
  }
  
  let normalizedUrl = coverUrl;
  
  // 确保路径以 '/' 开头
  if (!normalizedUrl.startsWith('/')) {
    normalizedUrl = '/' + normalizedUrl;
  }
  
  // 从 API_BASE_URL 中提取基础URL（去掉 /api 部分）
  const baseUrl = API_BASE_URL.replace('/api', '');
  return `${baseUrl}${normalizedUrl}`;
};

// 定义购物车商品类型
interface CartItem {
  id: string;
  title: string;
  desc: string;
  price: number;
  num: number;
  thumb: string;
  cover_url?: string;
  watermark_cover_url?: string;
}

// 购物车商品列表
const goods = ref<CartItem[]>([]);

// 搜索相关变量
const searchQuery = ref('');

// 定义业务板块类型
interface BusinessPlate {
  id: string;
  business_name: string;
  sort: number;
  has_children: boolean;
}

// 业务板块筛选相关变量
const selectedPlates = ref<string[]>([]); // 选中的业务板块ID数组，支持多选
const plateOptions = ref<BusinessPlate[]>([]); // 业务板块选项列表

// 项目筛选相关变量
const selectedProject = ref<string>(''); // 选中的项目编号
const selectedProjectName = ref<string>(''); // 选中的项目名称

// 定义标签类型
interface Tag {
  id: string;
  tag_name: string;
  parent_id: string;
  tag_level: number;
  sort: number;
  has_children: boolean;
  children: Tag[];
  expanded: boolean;
  display?: number;
  naming?: string;
  plate?: string;
}

// 标签筛选相关变量
const showDrawer = ref(false); // 控制抽屉显示

const tagOptions = ref<Tag[]>([]); // 标签选项列表

const selectedTags = ref<string[]>([]); // 选中的标签ID数组
const tagMap = ref(new Map<string, Tag>()); // 标签ID到标签完整信息的映射表，用于快速查找

// 确保 tagMap 正确构建并更新
const updateTagMap = () => {
  console.log('=== 更新 tagMap ===');
  tagMap.value.clear(); // 清空之前的映射
  
  // 遍历所有标签选项，填充映射表
  const allTags = [...tagOptions.value];
  console.log('顶级标签数量:', allTags.length);
  
  // 添加递归函数来获取所有标签（顶级、子级、孙级）
  const addTagAndChildren = (tag, level = 1) => {
    tagMap.value.set(tag.id, tag);
    
    // 递归添加子标签
    if (tag.children && tag.children.length > 0) {
      tag.children.forEach(child => addTagAndChildren(child, level + 1));
    }
  };
  
  // 从所有顶级标签开始添加
  allTags.forEach(tag => addTagAndChildren(tag));
  
  console.log('=== tagMap 更新完成 ===');
  console.log('tagMap 大小:', tagMap.value.size);
  console.log('选中的标签:', selectedTags.value);
};

// 添加watcher监听抽屉显示状态，确保tagMap正确更新
watch(showDrawer, (newVal) => {
  if (newVal) {
    updateTagMap();
  }
});

// 添加watcher监听tagOptions变化，确保tagMap正确更新
watch(tagOptions, (newVal) => {
  if (newVal && newVal.length > 0) {
    updateTagMap();
  }
}, { deep: true });

// 懒加载相关变量
const currentPage = ref(1);
const pageSize = ref(12); // 每页加载12个，显示6行
const hasMore = ref(true); // 是否还有更多数据
const loading = ref(false); // 加载状态
const totalCases = ref(0); // 总案例个数 - 根据用户需求，显示的是总共筛选出来的结果，不是当前加载的

// 简单的防抖函数
const debounce = (fn: Function, delay: number) => {
  let timer: any = null;
  return (...args: any[]) => {
    if (timer) clearTimeout(timer);
    timer = setTimeout(() => {
      fn.apply(null, args);
    }, delay);
  };
};

// 获取业务板块列表和标签数据
const fetchBusinessPlates = async () => {
  try {
    // 尝试从 sessionStorage 获取缓存数据
    const cachedData = sessionStorage.getItem('businessPlatesAndTags');
    let all_business = [];
    let all_tags = [];
    
    if (cachedData) {
      try {
        const parsedData = JSON.parse(cachedData);
        all_business = parsedData.all_business || [];
        all_tags = parsedData.all_tags || [];
        console.log('使用缓存的业务板块和标签数据');
      } catch (e) {
        console.warn('解析缓存数据失败，将重新请求');
        sessionStorage.removeItem('businessPlatesAndTags');
      }
    }
    
    // 如果没有缓存或解析失败，则发起请求
    if (all_business.length === 0 && all_tags.length === 0) {
      // 使用API函数获取业务板块和标签数据
      const data = await getBusinessPlatesAndTags();
      all_business = data.all_business || [];
      all_tags = data.all_tags || [];
      
      // 存入缓存
      sessionStorage.setItem('businessPlatesAndTags', JSON.stringify(data));
    }
    
    // 获取业务板块数据
    plateOptions.value = Array.isArray(all_business) ? all_business : [];
    
    // 获取标签数据
    if (Array.isArray(all_tags)) {
      // 将扁平标签转换为树形结构
      const tagTree = await buildTagTree(all_tags);
      tagOptions.value = tagTree;
    } else {
      tagOptions.value = [];
    }
    
  } catch (error) {
    console.error('获取业务板块和标签数据失败:', error);
    plateOptions.value = [];
    tagOptions.value = [];
  }
};

// 构建标签树结构
const buildTagTree = async (tags: Tag[]): Promise<Tag[]> => {
  // 按标签ID建立映射
  const tagMapLocal: Record<string, Tag> = {};
  tagMap.value.clear(); // 清空全局标签映射表
  
  // 第一步：确保所有标签都添加到映射表中
  for (const tag of tags) {
    const tagCopy: Tag = { ...tag, children: [], expanded: false };
    tagMapLocal[tagCopy.id] = tagCopy;
    
    // 填充全局标签映射表（ID到完整信息的映射）
    tagMap.value.set(tagCopy.id, tagCopy);
  }
  
  // 第二步：构建树结构
  const rootTags: Tag[] = [];
  for (const tag of Object.values(tagMapLocal)) {
    const parentId = tag.parent_id;
    
    // 检查父标签是否存在
    if (tagMapLocal[parentId]) {
      // 子标签，添加到父标签的children列表
      tagMapLocal[parentId].children.push(tag);
    } else if (parentId === "0" && tag.tag_name !== "城市") {
      // 顶级标签，parent_id为"0"且不是城市标签
      rootTags.push(tag);
    } else {
      // 如果父标签不存在，可能是数据不一致，尝试添加为根标签
      rootTags.push(tag);
    }
  }
  
  // 更新has_children字段，确保与实际的children数组一致
  for (const tag of Object.values(tagMapLocal)) {
    tag.has_children = tag.children.length > 0;
  }
  
  // 按sort字段排序
  rootTags.sort((a, b) => a.sort - b.sort);
  
  // 前三个顶级标签的所有子标签内容默认展开
  for (let index = 0; index < rootTags.length; index++) {
    const tag = rootTags[index];
    if (index < 3) {
      // 前三个顶级标签展开，并递归展开所有子标签
      tag.expanded = true;
      recursivelyExpandTags(tag);
    } else {
      // 其他顶级标签的子标签全部折叠
      tag.expanded = false;
    }
  }
  
  // 调试信息：检查标签展开状态
  console.log('=== 标签树构建完成 ===');
  rootTags.forEach((tag, index) => {
    console.log(`顶级标签 ${index + 1}: ${tag.tag_name} (展开: ${tag.expanded}, 子标签数: ${tag.children?.length || 0})`);
    if (tag.children) {
      tag.children.forEach((child, childIndex) => {
        console.log(`  子标签 ${childIndex + 1}: ${child.tag_name} (展开: ${child.expanded}, 子标签数: ${child.children?.length || 0})`);
        if (child.children) {
          child.children.forEach((grandchild, grandchildIndex) => {
            console.log(`    孙标签 ${grandchildIndex + 1}: ${grandchild.tag_name} (展开: ${grandchild.expanded})`);
          });
        }
      });
    }
  });
  
  return rootTags;
};

// 递归展开所有标签
const recursivelyExpandTags = (tag: Tag, depth = 0) => {
  if (depth > 5) return; // 防止无限递归，最多5层
  
  if (tag.children && tag.children.length > 0) {
    for (const child of tag.children) {
      // 强制设置展开状态
      child.expanded = true;
      
      // 递归展开更深层的标签
      recursivelyExpandTags(child, depth + 1);
    }
  }
};



// 切换标签选择状态（支持多选）
const toggleTag = (tagId: string, tagLevel: number) => {
  if (!tagId) return;
  
  console.log('=== 切换标签选择 ===');
  console.log('标签ID:', tagId, '标签级别:', tagLevel);
  
  // 确保tagMap已更新
  if (tagMap.value.size === 0) {
    console.log('tagMap 为空，正在更新...');
    updateTagMap();
  }
  
  // 找到选中索引
  const index = selectedTags.value.indexOf(tagId);
  
  if (index > -1) {
    // 如果已选中，则取消选择
    selectedTags.value = selectedTags.value.filter((id, i) => i !== index);
    console.log('取消选择标签:', tagId);
  } else {
    // 如果未选中，则添加选择
    selectedTags.value = [...selectedTags.value, tagId];
    console.log('添加选择标签:', tagId);
  }
  
  console.log('当前选中的标签数组:', selectedTags.value);
  console.log('选中标签数量:', selectedTags.value.length);
  
  // 验证标签信息是否在 tagMap 中存在
  const tagInfo = tagMap.value.get(tagId);
  if (tagInfo) {
    console.log('标签信息存在:', tagInfo.tag_name);
  } else {
    console.warn('标签信息不存在于 tagMap 中，标签ID:', tagId);
  }
  
  // 如果不在抽屉模式下（即直接点击外部标签删除），需要立即刷新数据
  if (!showDrawer.value) {
    currentPage.value = 1;
    hasMore.value = true;
    fetchCaseData();
  }
};

// 切换标签展开/折叠
const toggleTagExpand = (tag: Tag) => {
  const originalTag = tagMap.value.get(tag.id);
  if (originalTag) {
    originalTag.expanded = !originalTag.expanded;
  }
};

// 处理顶级标签点击事件 - 展开/折叠子标签并选中标签
const handleRootTagClick = (tag: Tag) => {
  const originalTag = tagMap.value.get(tag.id);
  if (!originalTag) return;

  console.log('=== 处理顶级标签点击 ===');
  console.log('点击的标签:', originalTag.tag_name, 'ID:', originalTag.id);
  
  // 如果有子标签，则切换展开状态
  if (originalTag.children && originalTag.children.length > 0) {
    originalTag.expanded = !originalTag.expanded;
    console.log('切换展开状态:', originalTag.expanded);
  } else {
    console.log('该标签没有子标签');
  }
  
  // 无论是否有子标签，都选中该标签
  console.log('调用 toggleTag 函数...');
  toggleTag(originalTag.id, originalTag.tag_level);
};

// 处理二级标签点击事件 - 展开/折叠子标签并选中标签
const handleChildTagClick = (tag: Tag) => {
  const originalTag = tagMap.value.get(tag.id);
  if (!originalTag) return;

  console.log('=== 处理二级标签点击 ===');
  console.log('点击的标签:', originalTag.tag_name, 'ID:', originalTag.id);
  
  // 如果有子标签，则处理展开/折叠逻辑
  if (originalTag.children && originalTag.children.length > 0) {
    // 如果当前是折叠状态，准备展开，则先收起同级其他标签
    if (!originalTag.expanded) {
      // 找到父标签
      const parentTag = tagMap.value.get(originalTag.parent_id);
      if (parentTag && parentTag.children) {
        parentTag.children.forEach(sibling => {
          // 如果是同级兄弟标签（不是自己），且当前已展开，则收起
          if (sibling.id !== originalTag.id && sibling.expanded) {
            sibling.expanded = false;
            console.log(`自动收起同级标签: ${sibling.tag_name}`);
          }
        });
      }
    }
    
    originalTag.expanded = !originalTag.expanded;
    console.log('切换展开状态:', originalTag.expanded);
  }
  
  // 无论是否有子标签，都选中该标签
  toggleTag(originalTag.id, originalTag.tag_level);
};

// 清除所有标签选择
const clearTags = () => {
  selectedTags.value = [];
};

// 清除所有筛选条件
const clearAllFilters = () => {
  selectedTags.value = [];
  selectedPlates.value = [];
  selectedProject.value = '';
  selectedProjectName.value = '';
  searchQuery.value = '';
  // 重置懒加载状态
  // 修正：clearAllFilters 是外部按钮，应该立即刷新
  currentPage.value = 1;
  hasMore.value = true;
  fetchCaseData();
};

// 获取标签名称的辅助函数
const getTagName = (tagId: string) => {
  const tagInfo = tagMap.value.get(tagId);
  return tagInfo?.tag_name || `标签ID: ${tagId}`;
};

// 获取标签级别的辅助函数
const getTagLevel = (tagId: string) => {
  const tagInfo = tagMap.value.get(tagId);
  return tagInfo?.tag_level || 1;
};

// 获取业务板块名称的辅助函数
const getPlateName = (plateId: string) => {
  const plate = plateOptions.value.find(p => p.id === plateId);
  return plate?.business_name || `板块ID: ${plateId}`;
};

// 清除项目筛选
const clearProjectFilter = () => {
  selectedProject.value = '';
  selectedProjectName.value = '';
  // 重置懒加载状态
  currentPage.value = 1;
  hasMore.value = true;
  fetchCaseData();
  // 清除URL参数
  router.replace({ name: 'cart' });
};

// 应用标签筛选
const applyTagFilter = () => {
  showDrawer.value = false;
  // 重置懒加载状态
  currentPage.value = 1;
  hasMore.value = true;
  fetchCaseData();
};

// 跳转到案例详情页
const goToCaseDetail = (caseId: string) => {
  // router.push({ name: 'login', query: { redirect: '/cart' } }); // 原来的代码，错误地跳转到了登录页
  router.push({ name: 'caseDetail', params: { id: caseId } });
};

// 图片加载错误处理
const onImageError = (item: CartItem) => {
  console.warn(`图片加载失败: ${item.thumb}`);
  // 可以设置一个默认图片或者记录错误
};

// 抽屉关闭事件处理
const handleDrawerClose = () => {
  showDrawer.value = false; // 关闭抽屉
};

// 切换业务板块选择状态（支持多选）
const togglePlate = (plateId: string) => {
  const index = selectedPlates.value.indexOf(plateId);
  if (index > -1) {
    // 如果已选中，则取消选择
    selectedPlates.value.splice(index, 1);
  } else {
    // 如果未选中，则添加选择
    selectedPlates.value.push(plateId);
  }
  
  // 如果不在抽屉模式下（即直接点击外部标签删除），需要立即刷新数据
  if (!showDrawer.value) {
    currentPage.value = 1;
    hasMore.value = true;
    fetchCaseData();
  }
};

// 搜索处理
const handleSearch = () => {
  // 重置懒加载状态
  currentPage.value = 1;
  hasMore.value = true;
  fetchCaseData();
};

// 取消搜索
const handleCancel = () => {
  clearAllFilters();
};

// Logo 状态
const headerLogoUrl = ref('/logo.png');

// 提示标题变量
const promptTitle1 = ref('');

// 获取提示标题
const fetchPromptTitles = async () => {
  try {
    const response = await fetch(`${API_BASE_URL}/test/`);
    if (response.ok) {
      const data = await response.json();
      if (data.prompt_titles && Array.isArray(data.prompt_titles)) {
        // 查找id为1的标题
        const titleObj = data.prompt_titles.find((item: any) => item.id == 1);
        if (titleObj) {
          promptTitle1.value = titleObj.title;
        }
      }
    }
  } catch (error) {
    console.error('Failed to fetch prompt titles:', error);
  }
};

// 获取移动端 Logo
const fetchMobileLogo = async () => {
  try {
    // 使用 API_BASE_URL
    const apiUrl = `${API_BASE_URL}/config/logo/`;
    
    const response = await fetch(apiUrl);

    
    if (response.ok) {
      const data = await response.json();
      
      if (data.success && data.logo_url) {
        // 移除可能存在的换行符，确保 CSS URL 有效
        headerLogoUrl.value = data.logo_url.replace(/[\r\n]+/g, '');
      }
    }
  } catch (error) {
    console.error('Failed to fetch mobile logo:', error);
  }
};

// 原始的获取数据函数
const _fetchCaseData = async () => {
  // 如果正在加载或没有更多数据，直接返回
  if (loading.value || !hasMore.value) return;
  
  loading.value = true;
  
  try {
    // 使用集中化的API函数获取案例数据
    const data = await getFilteredCases({
      page: currentPage.value,
      pageSize: pageSize.value,
      search: searchQuery.value,
      plates: selectedPlates.value,
      tags: selectedTags.value,
      project: selectedProject.value
    });
      
      // 获取总案例个数
      if (data.total_cases !== undefined && data.total_cases !== null && typeof data.total_cases === 'number') {
        totalCases.value = data.total_cases;
      } else {
        // 如果API没有提供total_cases字段，暂时设置为0
        // 但根据用户需求，这里应该显示"总共筛选出来的结果"
        totalCases.value = 0;
      }
      
      // 从API响应中获取案例数据，根据实际响应格式调整
      let caseData = [];
      if (data.cases && Array.isArray(data.cases)) {
        caseData = data.cases;
      } else {
        console.warn('API响应格式与预期不符，没有cases数组');
        caseData = [];
      }
      
      // 转换案例数据格式
        const formattedData = caseData.map((item: any, index: number) => {
          // 获取display字段对应的标签名称，只有当标签的display字段为1时才显示
          const displayTagId = String(item.display || ''); // 确保是字符串类型
          const displayTag = tagMap.value.get(displayTagId);
          let displayTagName = '';
          if (displayTag && displayTag.display === 1) {
            displayTagName = displayTag.tag_name;
          }

          
          // 步骤1: 提取案例的tag_ids
          const caseTagIds = item.tag_ids || [];
          const matchingTagNames: string[] = [];
          
          if (Array.isArray(caseTagIds)) {
            // 步骤2: 在all_tags中匹配tag_ids
            for (const tagId of caseTagIds) {
              const tag = tagMap.value.get(String(tagId));
              // 步骤3: 只添加naming有值的标签名称
              if (tag && tag.naming) {
                matchingTagNames.push(tag.tag_name);
              }
            }
          }
          
          // 构建新的标题：项目名称 + (tag_ids中naming有值的标签名称)
          const projectName = item.project_info?.project_name || item.name || `案例 ${item.original_id || index + 1}`;
          let newTitle = projectName;
          
          // 如果找到naming有值的标签，将其名称拼接到标题后面
          if (matchingTagNames.length > 0) {
            // 去重并拼接所有匹配的标签名称
            const uniqueTags = [...new Set(matchingTagNames)];
            newTitle += `_${uniqueTags.join('_')}`;
          }
          
          // 只使用original_id作为id
          const caseId = String(item.original_id);
          
          // 使用与CaseDetail.vue相同的图片处理逻辑，优先使用水印图
          const imageUrl = getFullImageUrl(item.watermark_cover_url || item.cover_url || '');
          
          // 优先使用处理后的案例名称，如果没有则使用原案例名称，最后才使用标签名称
          const caseName = item.generated_case_name || item.name || item.title || displayTagName || '';
          
          // 获取屏体面积范围和屏体构造标签
          const screenAreaRange = item.screen_area_range || '';
          const screenStructure = item.screen_structure || '';
          
          // 在描述部分显示屏体面积范围和屏体构造标签
          let descParts: string[] = [];
          if (screenAreaRange) descParts.push(`${screenAreaRange}`);
          if (screenStructure) descParts.push(`${screenStructure}`);
          const tagInfoDesc = descParts.join(' | ');
          
          return {
            id: item.original_id || item.id,
            title: caseName, // 使用处理后的案例名称作为标题
            desc: tagInfoDesc, // 仅显示标签信息（屏体构造和屏体面积范围）
            thumb: imageUrl,
            num: 1,
            price: 0
          };
        });
      
      // 如果是第一页，替换数据；否则追加数据
      if (currentPage.value === 1) {
        goods.value = formattedData;
      } else {
        goods.value = [...goods.value, ...formattedData];
      }
      
      // 检查是否还有更多数据
      if (caseData.length < pageSize.value) {
        hasMore.value = false;
        showToast('已加载全部数据');
      } else {
        currentPage.value++;
        showToast(`已加载${goods.value.length}条数据，共${totalCases.value}条`);
      }
  } catch (error) {
    console.error('获取案例数据失败:', error);
    showToast('网络异常，请检查网络连接');
  } finally {
    loading.value = false;
  }
};

// 使用防抖包装获取数据函数，延迟500ms执行
const fetchCaseData = debounce(_fetchCaseData, 500);

// 立即获取数据（用于页面初始化或用户强制操作）
const fetchCaseDataImmediate = _fetchCaseData;

// 监听标签选择变化，实时筛选案例
// watch(selectedTags, (newTags) => {
//   // 重置懒加载状态
//   currentPage.value = 1;
//   hasMore.value = true;
//   fetchCaseData();
// });

// 页面加载时获取数据
onMounted(async () => {
  // 添加滚动监听事件，实现懒加载
  const handleScroll = () => {
    const scrollTop = window.scrollY || document.documentElement.scrollTop;
    const scrollHeight = document.documentElement.scrollHeight;
    const clientHeight = document.documentElement.clientHeight;
    
    // 当滚动到底部100px以内时，加载更多数据
    if (scrollTop + clientHeight >= scrollHeight - 100 && hasMore.value && !loading.value) {
      fetchCaseData();
    }
  };
  
  window.addEventListener('scroll', handleScroll);
  
  // 组件卸载时移除事件监听
  onUnmounted(() => {
    window.removeEventListener('scroll', handleScroll);
  });

  try {
    await fetchBusinessPlates();
    if (tagOptions.value.length > 0) {
      updateTagMap();
    }
  } catch (error) {
    console.error('页面初始化失败:', error);
  }
  
  // 检查路由参数，查看是否有项目筛选
  const routeProject = route.query.project as string;
  const routeProjectName = route.query.projectName as string;
  const routeFilterType = route.query.filterType as string;
  
  if (routeProject) {
    selectedProject.value = routeProject;
    selectedProjectName.value = routeProjectName || '';
    
    // 根据筛选类型显示不同的提示信息
    if (routeFilterType === 'number') {
      showToast(`正在精确筛选项目编号: ${routeProject}`);
    } else {
      showToast(`正在筛选项目: ${selectedProjectName.value || routeProject}`);
    }
  }
  
  // 获取案例数据
  fetchCaseDataImmediate(); // 页面初始化时立即获取案例数据
  
  // 获取提示标题
  fetchPromptTitles();
});

// 将 fetchMobileLogo 移出 onMounted
fetchMobileLogo(); 
</script>

<style lang="scss">
/* 全局红白配色 */
:root {
  --primary-color: #ff0000;
  --white-color: #ffffff;
  --text-color: #333333;
}

/* 筛选结果统计样式 */
.filter-result-info {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: var(--primary-color);
  font-weight: 500;
  margin: 0;
  padding: 0;
  box-shadow: none;
  background-color: transparent;
}

.cart-page {
  min-height: 100vh;
  background-color: var(--white-color);
  padding: 0 0 20px;
  color: var(--text-color);
}

.sticky-top-area {
  position: sticky;
  top: 0;
  z-index: 200;
  background-color: #ffffff;
}

/* 页头样式 */
.cart-header {
  /* 移除背景图绑定，只使用img标签 */
  padding: 6px 12px 0;
  position: relative;
  background-color: var(--white-color);
}

.cart-header::before {
  /* 移除遮罩 */
  display: none;
}

.header-logo {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  position: relative;
  z-index: 2;
  font-size: 0; /* 消除img底部间隙 */
}

.header-logo-img {
  width: auto;
  height: 48px;
  max-width: 78vw;
  display: block;
  border-radius: 0;
  object-fit: contain;
  box-shadow: none;
}

.header-title {
  display: none;
}

/* 移动端响应式优化 */
@media (max-width: 375px) {
  .cart-header {
    padding: 6px 12px 0;
  }
  
  .header-logo-img {
    height: 44px;
  }
  
  .header-title {
    font-size: 18px;
  }
}

@media (max-width: 320px) {
  .cart-header {
    padding: 6px 10px 0;
  }
  
  .header-logo-img {
    height: 40px;
  }
  
  .header-title {
    font-size: 16px;
  }
}

.card-goods {
  display: grid;
  grid-template-columns: 1fr;
  gap: 10px;
  padding: 0 8px;
  background-color: var(--white-color);

  &__item {
    background-color: transparent;
  }

  .card-item-wrapper {
    background-color: var(--white-color);
    border-radius: 8px;
    box-shadow: 0 2px 4px rgba(255, 0, 0, 0.1);
    overflow: hidden;
    transition: transform 0.2s ease;

    &:hover {
      transform: translateY(-2px);
      box-shadow: 0 4px 8px rgba(255, 0, 0, 0.15);
    }
  }

  .card-item-image {
    width: 100%;
    height: 180px;
    object-fit: cover;
    border-bottom: 1px solid rgba(255, 0, 0, 0.1);
    background-color: #f5f5f5;
    border-radius: 8px 8px 0 0;
  }
  
  /* van-image组件样式覆盖 */
  :deep(.van-image) {
    border-radius: 8px 8px 0 0 !important;
  }

  :deep(.card-item-image .van-image__img),
  :deep(.card-item-image .van-image__error),
  :deep(.card-item-image .van-image__loading) {
    height: 100% !important;
  }
  
  :deep(.van-image__error) {
    background-color: #f5f5f5 !important;
    color: #999 !important;
    border-radius: 8px 8px 0 0 !important;
  }
  
  :deep(.van-image__loading) {
    background-color: #f5f5f5 !important;
    color: #999 !important;
    border-radius: 8px 8px 0 0 !important;
  }

  .card-item-content {
    padding: 10px;
  }

  .card-item-title {
    font-size: 12px;
    color: var(--text-color);
    line-height: 1.4;
    overflow: hidden;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    line-clamp: 2;
    margin-bottom: 6px;
  }

  .card-item-desc {
    font-size: 11px;
    color: #666;
    line-height: 1.3;
    overflow: hidden;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    line-clamp: 2;
    margin-bottom: 8px;
  }

  .card-item-tag {
    font-size: 10px;
    background-color: rgba(255, 0, 0, 0.1);
    color: var(--primary-color);
    border-color: var(--primary-color);
  }
}



/* 搜索框样式 */
.search-container {
  margin: 0;
  padding: 8px 12px 6px;
  background-color: #ffffff;
}

.home-search-bar {
  display: flex;
  align-items: center;
  gap: 6px;
  width: 100%;
}

.home-search-tip {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin-top: 6px;
  padding: 0 2px;
  font-size: 11px;
  line-height: 16px;
  color: var(--primary-color);
}

.home-search-tip-text {
  flex: 1;
  min-width: 0;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: normal;
  line-clamp: 2;
}

.home-search-tip-loading {
  flex: 0 0 auto;
  margin-top: 1px;
}

.home-search-input-wrap {
  flex: 3 1 0;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 6px;
  border: 1px solid #ebedf0;
  border-radius: 999px;
  padding: 5px 10px;
  background-color: #f7f8fa;
  transition: background-color 0.15s ease, border-color 0.15s ease;
}

.home-search-input-wrap:focus-within {
  border-color: var(--primary-color);
  background-color: #ffffff;
}

.home-search-icon {
  flex: 0 0 auto;
  color: #969799;
  font-size: 16px;
}

.home-search-input {
  flex: 1;
  width: 100%;
  border: none;
  outline: none;
  background: transparent;
  font-size: 14px;
  line-height: 18px;
  color: #000000;
}

.home-search-input::placeholder {
  color: rgba(0, 0, 0, 0.4);
}

.home-search-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 2px;
  flex: 2 1 0;
  min-width: 0;
}

.home-search-btn {
  height: 30px;
  padding: 0;
  flex: 1 1 0;
  min-width: 0;
  font-size: 12px;
  white-space: nowrap;
  border-radius: 12px !important;
  border: 1px solid #ebedf0 !important;
  border-color: #ebedf0 !important;
  color: #323233 !important;
  background-color: #ffffff !important;
}

.home-search-btn--filter {
  border-color: var(--primary-color) !important;
  color: var(--primary-color) !important;
}

:deep(.home-search-btn .van-button__text) {
  white-space: nowrap;
}

.home-search-btn:active {
  opacity: 0.8;
}

/* 移动端搜索框优化 */
@media (max-width: 375px) {
  .search-container {
    padding: 8px 10px;
  }
  .home-search-btn {
    font-size: 11px;
  }
}

@media (max-width: 320px) {
  .search-container {
    padding: 8px 10px;
  }
  .home-search-bar {
    gap: 4px;
  }
  .home-search-actions {
    gap: 2px;
  }
}

/* 筛选标签按钮 */
.filter-tag-btn {
  margin-left: auto;
  display: flex;
  align-items: center;
}

/* 筛选控制区域 */
.filter-controls {
  background-color: #ffffff;
  padding: 4px 12px 6px;
  margin: 0 0 6px;
  border-bottom: 1px solid #f2f3f5;
}

.filter-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
}

.active-filters-container {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 10px;
  padding: 4px 0 2px;
}

.active-filter-text {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  line-height: 18px;
  color: #323233;
  flex: 0 0 auto;
}

.active-filter-text__label {
  max-width: 140px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.active-filter-text__close {
  color: #969799;
  font-size: 8px;
}

/* 筛选操作按钮组 */
.filter-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

/* 抽屉样式 */
.drawer-popup {
  width: 100vw;
  height: 100vh;
  border-radius: 0;
  display: flex;
  flex-direction: column;
  background-color: #f7f8fa;
  box-shadow: none !important;
}

.popup-wrapper {
  position: relative;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden; /* 防止整体滚动 */
}

.drawer-popup *,
.drawer-popup *::before,
.drawer-popup *::after {
  border: none !important;
  box-shadow: none !important;
}

.drawer-popup .van-tag::before,
.drawer-popup .van-tag::after,
.drawer-popup .van-button::before,
.drawer-popup .van-button::after {
  border: none !important;
  box-shadow: none !important;
}

.popup-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 12px;
  height: 52px;
  border-bottom: none;
  background-color: #ffffff;
  color: #323233;
  flex-shrink: 0; /* 头部不压缩 */
  box-shadow: none;
}

.popup-title {
  font-size: 16px;
  font-weight: 600;
}

.drawer-popup .van-button--primary {
  background-color: var(--primary-color);
  border-color: var(--primary-color);
}

.drawer-popup .van-button--primary:hover,
.drawer-popup .van-button--primary:focus {
  background-color: #e60000;
  border-color: #e60000;
}

.drawer-popup .van-button--plain {
  background-color: var(--white-color);
}

.drawer-popup .van-search__action {
  color: var(--primary-color);
}

.drawer-popup .van-loading--spinner {
  color: var(--primary-color);
}



/* .drawer-content 样式定义移动到上方统一管理 */

.drawer-section {
  margin-bottom: 12px;
}

.section-title {
  font-size: 14px;
  font-weight: 600;
  margin: 0 0 10px;
  color: #323233;
}

.plate-section {
  background-color: #ffffff;
  border-radius: 12px;
  padding: 12px;
}

.plate-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

/* 已选中标签区域样式 */
.selected-tags-section {
  background-color: #ffffff;
  border: none;
  padding: 12px;
  margin-bottom: 12px;
  border-radius: 12px;
  position: relative;
}

.selected-tags-section::after {
  content: "";
  display: block;
  clear: both;
}

.selected-tags-section.has-selected {
  background-color: #ffffff;
}

.selected-tags-header {
  float: right;
  margin: 0 0 6px 8px;
}

.selected-tags-list {
  display: block;
}

.no-selected-tags {
  text-align: center;
  color: #999;
  font-size: 14px;
  padding: 10px;
}

.no-selected-tags p {
  margin: 0;
  color: #666;
}

/* .tag-close-btn 样式定义移动到下方统一管理 */

/* 底部悬浮确认按钮 */
.floating-confirm-btn {
  flex-shrink: 0;
  background-color: #ffffff;
  padding: 10px 12px calc(10px + env(safe-area-inset-bottom));
  border-top: none;
  box-shadow: none;
}

/* 确认按钮样式 */
.confirm-btn {
  background-color: var(--primary-color) !important;
  border-color: var(--primary-color) !important;
  color: #ffffff !important;
  border-radius: 12px !important;
  box-shadow: none !important;
  width: 100% !important;
  height: 46px !important;
  font-size: 16px !important;
  font-weight: bold !important;
}

.selected-tag-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background-color: transparent;
  border: none;
  color: var(--primary-color);
  padding: 0 8px;
  border-radius: 14px;
  font-size: 12px;
  height: 24px;
  white-space: nowrap;
  margin: 0 6px 6px 0;
}

.selected-tag-name {
  color: var(--primary-color);
  font-weight: 500;
}

.tag-close-btn {
  font-size: 12px;
  cursor: pointer;
  color: rgba(255, 0, 0, 0.7);
  line-height: 1;
}

.plate-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.plate-buttons .van-button {
  margin: 0;
}



.no-data {
  grid-column: 1 / -1;
  padding: 40px 20px;
  text-align: center;
}

/* 项目筛选显示标签样式 */
.project-filter-display {
  background: linear-gradient(135deg, #ff6b6b, #ff8e8e);
  border-radius: 8px;
  padding: 12px 16px;
  margin: 0 8px 15px 8px;
  box-shadow: 0 2px 8px rgba(255, 107, 107, 0.2);
}

.project-filter-content {
  display: flex;
  align-items: center;
  gap: 10px;
  color: white;
}

.project-filter-label {
  font-size: 14px;
  font-weight: 500;
  opacity: 0.9;
}

.project-filter-name {
  font-size: 15px;
  font-weight: 600;
  background: rgba(255, 255, 255, 0.2);
  padding: 4px 12px;
  border-radius: 12px;
  flex: 1;
  text-align: center;
}

.project-filter-display .van-button--default {
  background: rgba(255, 255, 255, 0.15) !important;
  color: white !important;
  border: 1px solid rgba(255, 255, 255, 0.3) !important;
  border-radius: 12px !important;
  padding: 4px 8px !important;
  font-size: 12px !important;
}

.project-filter-display .van-button--default:hover {
  background: rgba(255, 255, 255, 0.25) !important;
  border-color: rgba(255, 255, 255, 0.5) !important;
}

/* 适配小屏幕 */
@media screen and (max-width: 375px) {
  .card-goods {
    grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
    gap: 8px;
    padding: 0 6px;

    .card-item-wrapper {
      border-radius: 6px;
    }

    .card-item-image {
      height: 100px;
    }

    .card-item-content {
      padding: 8px;
    }

    .card-item-title {
      font-size: 13px;
      margin-bottom: 4px;
    }

    .card-item-desc {
      font-size: 10px;
      margin-bottom: 6px;
    }
  }
}

/* 适配大屏幕 */
@media screen and (min-width: 768px) {
  .card-goods {
    grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
    gap: 15px;
    padding: 0 15px;

    .card-item-image {
      height: 150px;
    }

    .card-item-title {
      font-size: 15px;
    }

    .card-item-desc {
      font-size: 12px;
    }
  }
}
/* 标签筛选抽屉样式 */
.drawer-content {
  flex: 1; /* 占据剩余空间 */
  overflow-y: auto; /* 允许垂直滚动 */
  /* 隐藏滚动条但保留滑动功能 */
  -webkit-overflow-scrolling: touch; /* iOS流畅滚动 */
  padding: 12px;
  background-color: #f7f8fa;
}

.drawer-content::-webkit-scrollbar {
  display: none; /* Chrome, Safari, Edge */
}

.tag-list {
  padding: 0;
}

.tag-container {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.tag-row {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  padding: 0;
}

.child-tags-container {
  display: flex;
  gap: 6px;
  padding: 0;
  flex-wrap: wrap;
}

.grandchild-container {
  display: flex;
  flex-direction: column;
  gap: 5px;
  margin-left: 0;
}

.grandchild-row {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-left: 0;
  width: 100%;
  overflow: visible;
  flex-wrap: wrap;
  padding: 8px 0 0 12px;
}

.grandchild-placeholder {
  width: 80px; /* 与顶级标签宽度大致相同，确保对齐 */
  flex-shrink: 0;
}

.grandchild-tags-container {
  display: flex;
  gap: 6px;
  padding: 0;
  flex-wrap: wrap;
  flex: 1;
  min-width: 0;
}

/* 标签样式调整 */
.drawer-popup .drawer-tag {
  white-space: nowrap;
  cursor: pointer;
}

.drawer-popup .drawer-tag.van-tag {
  display: inline-flex;
  align-items: center;
  height: 24px;
  line-height: 24px;
  padding: 0 10px;
  border-radius: 12px;
  font-size: 12px;
  border: none;
}

.drawer-popup .drawer-tag.van-tag--default {
  background-color: transparent;
  color: #323233;
}

.drawer-popup .drawer-tag.van-tag--primary {
  background-color: transparent;
  color: var(--primary-color);
  font-weight: 600;
}

.drawer-popup .root-tag.van-tag {
  height: 26px;
  line-height: 26px;
  font-size: 13px;
  font-weight: 600;
}

.drawer-popup .root-tag.van-tag--default {
  background-color: transparent;
}

.drawer-popup .grandchild-tag.van-tag--default {
  color: #646566;
}

.drawer-popup .expand-icon {
  margin-left: 4px;
  font-size: 10px;
  line-height: 1;
  opacity: 0.65;
}

/* 标签组间距 */
.tag-group {
  margin-bottom: 10px;
}

/* 抽屉操作按钮 */
.drawer-actions {
  display: flex;
  justify-content: space-between;
  padding: 10px;
  margin-top: 20px;
  border-top: 1px solid #eee;
}

/* 置顶按钮样式 */
.custom-back-top {
  /* 使用自定义的红色背景 */
}

.back-top-content {
  width: 48px;
  height: 48px;
  background-color: #ff0000;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 8px rgba(255, 0, 0, 0.3);
  transition: all 0.3s ease;
}

.back-top-content:hover {
  background-color: #e60000;
  box-shadow: 0 4px 12px rgba(255, 0, 0, 0.4);
  transform: translateY(-2px);
}

.back-top-content:active {
  transform: translateY(0);
  box-shadow: 0 2px 4px rgba(255, 0, 0, 0.3);
}

/* 确保置顶按钮在最上层 */
:deep(.custom-back-top) {
  z-index: 9999 !important;
}

:deep(.custom-back-top .van-back-top__content) {
  background-color: transparent !important;
  border: none !important;
}


/* 新增样式支持三级标签展开 */
.tag-group-wrapper {
  background-color: #ffffff;
  border: none;
  border-radius: 12px;
  padding: 12px;
  margin-bottom: 12px;
  box-shadow: none;
}

.tag-group-wrapper:last-child {
  margin-bottom: 0;
}

.grandchild-area {
  padding-left: 0;
  width: 100%;
}

.grandchild-row-wrapper {
  width: 100%;
}

.grandchild-placeholder {
  display: none;
}

.drawer-popup .van-button,
.drawer-popup .van-button::before,
.drawer-popup .van-button::after,
.drawer-popup .van-button__content {
  border: none !important;
  box-shadow: none !important;
}

.drawer-popup .van-button--default,
.drawer-popup .van-button--plain {
  background-color: #f2f3f5 !important;
  color: #323233 !important;
}

.drawer-popup .plate-buttons .van-button--default,
.drawer-popup .plate-buttons .van-button--plain {
  background-color: transparent !important;
  color: #323233 !important;
}

.drawer-popup .plate-buttons .van-button--primary,
.drawer-popup .plate-buttons .van-button--primary.van-button--plain {
  background-color: transparent !important;
  color: var(--primary-color) !important;
  font-weight: 600;
}

</style>
