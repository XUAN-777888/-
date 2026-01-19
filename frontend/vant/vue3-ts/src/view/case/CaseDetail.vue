<template>
  <div class="case-detail-page">
    <!-- 顶部返回按钮 -->
    <div class="header">
      <van-button 
        type="default" 
        @click="goBack" 
        icon="arrow-left" 
        size="small"
        plain
      >
        返回
      </van-button>
    </div>
    
    <!-- 案例详情内容 -->
    <div class="detail-content">
      <!-- 提示标题 -->
      <div v-if="promptTitle2" style="color: red; font-weight: bold; margin-bottom: 10px;">
        {{ promptTitle2 }}
      </div>

      <!-- 案例图片区域 -->
        <div class="image-placeholder">
          <van-image 
            v-if="caseDetail.cover_url"
            :src="getFullImageUrl(caseDetail.watermark_cover_url || caseDetail.cover_url)" 
            fit="cover"
            class="case-image"
            @error="handleImageError"
          />
          <!-- 图片将由API返回的watermark_cover_url填充，如果没有则使用cover_url -->
        </div>
      
      <!-- 右侧信息面板 -->
      <div class="info-panel">

        <!-- 项目名称 -->
        <div class="project-name">
          <span class="label">项目名称:</span>
          <span 
            class="value project-clickable" 
            @click="filterByProjectName"
            :title="'点击筛选该项目下的所有案例'"
          >
            {{ getProjectName() }}
          </span>
        </div>

        <!-- 项目编号-->
        <div class="project-number">
          <span class="label">项目编号:</span>
          <span 
            class="value project-clickable" 
            @click="filterByProjectNumber"
            :title="'点击精确筛选该项目编号的案例'"
          >
            {{ getProjectNumber() }}
          </span>
        </div>
        

        <!-- 业务模块 -->
        <div class="project-type">
          <span class="label">业务模块:</span>
          <span class="value">{{ getProjectType() }}</span>
        </div>
        

        <!-- 标签 -->
        <div class="tag_name">
          <span class="label">标签:</span>
          <div class="value tags-wrapper" v-if="getTagList().length > 0">
            <span 
              v-for="(tag, index) in getTagList()" 
              :key="index" 
              class="simple-tag"
            >
              {{ tag }}
            </span>
          </div>
          <span class="value" v-else>N/A</span>
        </div>


        
        <!-- 下载按钮 -->
        <div class="download-section">
          <van-button 
            color="#ff0000"
            block
            size="large"
            :loading="downloading"
            :disabled="!caseDetail.watermark_cover_url"
            @click="downloadImage"
          >
            {{ downloading ? '下载中...' : '立即下载' }}
          </van-button>
        </div>
      </div>
      
      <!-- 案例描述 -->
      <div class="description-section">
        <h3 class="section-title">案例描述</h3>
        <div class="description-content">
          {{ getDescription() }}
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts" setup>
import { ref, onMounted, computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { showToast } from 'vant';
import { getCaseDetail, API_BASE_URL, downloadCaseImage } from '@/api/index';

// 定义案例详情类型
interface CaseDetail {
  original_id: string;
  name?: string;
  case_code?: string;
  project_info?: any;
  plate_info?: any;
  cover_url?: string;
  watermark_cover_url?: string;
  download_url?: string;
  description?: string;
  detail?: string;
  detail_summary?: string;
  project_number?: string;
  project_name?: string;
  project_type?: string;
  plate?: string;
  plate_name?: string;
  tag_name?: string;
  display_tag?: string;
  tag_names?: string[];
  tags?: Array<{
    id: string;
    name: string;
  }>;
};

// 初始化案例详情数据
const caseDetail = ref<CaseDetail>({
  original_id: '',
  project_info: {},
  cover_url: '',
  description: '',
  tags: []
});

// 下载状态
const downloading = ref(false);

// 提示标题变量
const promptTitle2 = ref('');

// 获取提示标题
const fetchPromptTitles = async () => {
  try {
    const response = await fetch('/api/test/');
    if (response.ok) {
      const data = await response.json();
      if (data.prompt_titles && Array.isArray(data.prompt_titles)) {
        // 查找id为2的标题
        const titleObj = data.prompt_titles.find((item: any) => item.id == 2);
        if (titleObj) {
          promptTitle2.value = titleObj.title;
        }
      }
    }
  } catch (error) {
    console.error('Failed to fetch prompt titles:', error);
  }
};

// 路由相关
const route = useRoute();
const router = useRouter();

// 返回上一页
const goBack = () => {
  router.back();
};

// 点击项目名称筛选该项目的所有案例
const filterByProjectName = () => {
  const projectName = getProjectName();
  const projectNumber = getProjectNumber();
  
  if (projectName === 'N/A' || projectNumber === 'N/A') {
    showToast('项目信息不完整，无法筛选');
    return;
  }

  // 跳转到案例列表页面，并传递项目筛选参数
  router.push({
    name: 'cart',
    query: {
      project: projectNumber,
      projectName: projectName,
      filterType: 'name'
    }
  });
};

// 点击项目编号精确筛选该编号的案例
const filterByProjectNumber = () => {
  const projectName = getProjectName();
  const projectNumber = getProjectNumber();
  
  if (projectName === 'N/A' || projectNumber === 'N/A') {
    showToast('项目信息不完整，无法筛选');
    return;
  }

  // 跳转到案例列表页面，并传递精确项目编号筛选参数
  router.push({
    name: 'cart',
    query: {
      project: projectNumber,
      projectName: projectName,
      filterType: 'number'
    }
  });
};

// 获取案例详情数据
const fetchCaseDetail = async () => {
  const caseId = route.params.id as string;
  if (!caseId) {
    showToast('无效的案例ID');
    router.back();
    return;
  }
  
  try {
    // 使用API函数获取案例详情
    const foundCase = await getCaseDetail(caseId);
    console.log('完整案例数据:', foundCase);
    console.log('可用字段:', Object.keys(foundCase));
    caseDetail.value = foundCase;
  } catch (error: any) {
    console.error('获取案例详情失败:', error);
    showToast(error.message || '网络异常，请检查网络连接');
    router.back();
  }
};

// 解析 project_info 字符串或对象
const parseProjectInfo = () => {
  // 如果 project_info 是字符串，尝试解析
  if (typeof caseDetail.value.project_info === 'string') {
    const projectInfoStr = caseDetail.value.project_info;
    const projectInfo: any = {};
    
    console.log('检测到 project_info 是字符串，尝试解析:', projectInfoStr);
    
    // 尝试多种解析方式
    // 方式1: 匹配 key=value 对
    const matches = projectInfoStr.matchAll(/([a-zA-Z_]+)=([^;]+)/g);
    for (const match of matches) {
      const key = match[1];
      const value = match[2].trim();
      projectInfo[key] = value;
    }
    
    // 方式2: 如果没有找到键值对，尝试解析对象字符串
    if (Object.keys(projectInfo).length === 0 && projectInfoStr.includes('{') && projectInfoStr.includes('}')) {
      try {
        // 简单的对象字符串解析
        const cleanStr = projectInfoStr.replace(/[{}]/g, '').replace(/=/g, ':').replace(/"/g, '');
        const keyValuePairs = cleanStr.split(',').map(kv => kv.trim()).filter(kv => kv);
        
        keyValuePairs.forEach(kv => {
          const [key, ...values] = kv.split(':');
          if (key && values.length > 0) {
            projectInfo[key.trim()] = values.join(':').trim();
          }
        });
      } catch (e) {
        console.error('解析 project_info 字符串失败:', e);
      }
    }
    
    // 方式3: 如果还是解析不到，尝试从原始字符串中提取关键信息
    if (Object.keys(projectInfo).length === 0) {
      // 尝试从字符串中提取项目编号
      const numberMatch = projectInfoStr.match(/project_number[:=]\s*([^\s;,}]+)/i) || projectInfoStr.match(/project_number[:=]\s*"([^"]+)"/i);
      if (numberMatch) {
        projectInfo.project_number = numberMatch[1];
      }
      
      // 尝试从字符串中提取项目名称
      const nameMatch = projectInfoStr.match(/project_name[:=]\s*"([^"]+)"/i) || projectInfoStr.match(/project_name[:=]\s*([^;,}]+)/i);
      if (nameMatch) {
        projectInfo.project_name = nameMatch[1];
      }
      
      // 尝试从字符串中提取项目类型
      const typeMatch = projectInfoStr.match(/project_type[:=]\s*"([^"]+)"/i) || projectInfoStr.match(/project_type[:=]\s*([^;,}]+)/i);
      if (typeMatch) {
        projectInfo.project_type = typeMatch[1];
      }
    }
    
    console.log('解析后的项目信息:', projectInfo);
    return projectInfo;
  }
  
  // 如果已经是对象，直接返回
  if (caseDetail.value.project_info && typeof caseDetail.value.project_info === 'object') {
    console.log('project_info 已经是对象:', caseDetail.value.project_info);
    return caseDetail.value.project_info;
  }
  
  console.log('未找到有效的 project_info');
  return {};
};

// 获取项目名称
const getProjectName = () => {
  console.log('获取项目名称，当前caseDetail数据:', caseDetail.value);
  console.log('project_info类型:', typeof caseDetail.value.project_info);
  console.log('project_info内容:', caseDetail.value.project_info);
  
  // 优先从project_info对象中获取
  if (caseDetail.value.project_info && typeof caseDetail.value.project_info === 'object') {
    if (caseDetail.value.project_info.project_name) {
      console.log('从project_info对象中获取项目名称:', caseDetail.value.project_info.project_name);
      return caseDetail.value.project_info.project_name;
    }
  }
  
  // 如果project_info是字符串，尝试解析
  if (typeof caseDetail.value.project_info === 'string') {
    console.log('project_info是字符串，尝试解析:', caseDetail.value.project_info);
    const parsedProjectInfo = parseProjectInfo();
    console.log('解析后的项目信息:', parsedProjectInfo);
    
    if (parsedProjectInfo.project_name) {
      console.log('从解析的project_info中获取项目名称:', parsedProjectInfo.project_name);
      return parsedProjectInfo.project_name;
    }
  }
  
  if (caseDetail.value.project_name) {
    console.log('从直接字段获取项目名称:', caseDetail.value.project_name);
    return caseDetail.value.project_name;
  }
  
  // 尝试从name字段中提取项目名称（从名称中解析项目名称）
  if (caseDetail.value.name) {
    console.log('尝试从name字段中提取项目名称:', caseDetail.value.name);
    // 尝试从name中提取项目名称
    const name = caseDetail.value.name;
    // 假设项目名称在引号内
    const nameMatch = name.match(/"([^"]+)"/);
    if (nameMatch && nameMatch[1]) {
      console.log('从名称中解析项目名称:', nameMatch[1]);
      return nameMatch[1];
    }
  }
  
  console.log('项目名称未找到，使用默认值');
  return 'N/A';
};

// 获取项目编号
const getProjectNumber = () => {
  console.log('获取项目编号，当前caseDetail数据:', caseDetail.value);
  console.log('project_info类型:', typeof caseDetail.value.project_info);
  console.log('project_info内容:', caseDetail.value.project_info);
  
  // 优先从project_info对象中获取
  if (caseDetail.value.project_info && typeof caseDetail.value.project_info === 'object') {
    if (caseDetail.value.project_info.project_number) {
      console.log('从project_info对象中获取项目编号:', caseDetail.value.project_info.project_number);
      return caseDetail.value.project_info.project_number;
    }
  }
  
  // 如果project_info是字符串，尝试解析
  if (typeof caseDetail.value.project_info === 'string') {
    console.log('project_info是字符串，尝试解析:', caseDetail.value.project_info);
    const parsedProjectInfo = parseProjectInfo();
    console.log('解析后的项目信息:', parsedProjectInfo);
    
    if (parsedProjectInfo.project_number) {
      console.log('从解析的project_info中获取项目编号:', parsedProjectInfo.project_number);
      return parsedProjectInfo.project_number;
    }
  }
  
  if (caseDetail.value.project_number) {
    console.log('从直接字段获取项目编号:', caseDetail.value.project_number);
    return caseDetail.value.project_number;
  }
  
  // 尝试从case_code中提取项目编号
  if (caseDetail.value.case_code) {
    console.log('尝试从case_code中提取项目编号:', caseDetail.value.case_code);
    const code = caseDetail.value.case_code;
    // 尝试提取类似AX240313这样的项目编号格式
    const codeMatch = code.match(/[A-Z]{2,3}\d{6,}/);
    if (codeMatch && codeMatch[0]) {
      console.log('从case_code中解析项目编号:', codeMatch[0]);
      return codeMatch[0];
    }
  }
  
  console.log('项目编号未找到，使用默认值');
  return 'N/A';
};

// 获取项目类型/业务模块
const getProjectType = () => {
  console.log('获取项目类型/业务模块，当前caseDetail数据:', caseDetail.value);
  
  // 1. 优先使用 plate_name 字段（多选业务板块，后端已处理为逗号分隔字符串）
  if (caseDetail.value.plate_name) {
    console.log('从plate_name字段获取业务板块:', caseDetail.value.plate_name);
    return caseDetail.value.plate_name;
  }
  
  // 2. 其次尝试使用 plate 字段（如果后端未返回 plate_name 但返回了原始 plate 字段）
  if (caseDetail.value.plate) {
    // 如果是 ||| 分隔的字符串，替换为逗号
    const plateVal = caseDetail.value.plate;
    if (plateVal.includes('|||')) {
       return plateVal.split('|||').filter(p => p.trim()).join(',');
    }
    console.log('从直接字段获取业务板块:', plateVal);
    return plateVal;
  }

  // 3. 尝试从project_info对象中获取（旧逻辑）
  if (caseDetail.value.project_info && typeof caseDetail.value.project_info === 'object') {
    if (caseDetail.value.project_info.project_type) {
      console.log('从project_info对象中获取项目类型:', caseDetail.value.project_info.project_type);
      return caseDetail.value.project_info.project_type;
    }
  }
  
  // 4. 尝试解析 project_info 字符串（以防万一）
  const parsedProjectInfo = parseProjectInfo();
  console.log('解析后的项目信息:', parsedProjectInfo);
  
  if (parsedProjectInfo.project_type) {
    console.log('从解析的project_info中获取项目类型:', parsedProjectInfo.project_type);
    return parsedProjectInfo.project_type;
  }
  
  // 5. 最后尝试从 plate_info 获取（仅单选时有效）
  if (caseDetail.value.plate_info?.business_name) {
    console.log('从plate_info获取业务名称:', caseDetail.value.plate_info.business_name);
    return caseDetail.value.plate_info.business_name;
  }
  
  console.log('业务模块未找到，使用默认值');
  return 'N/A';
};

// 获取标签列表
const getTagList = () => {
  // 1. 优先使用后端返回的 tag_names 数组
  if (caseDetail.value.tag_names && Array.isArray(caseDetail.value.tag_names) && caseDetail.value.tag_names.length > 0) {
    return caseDetail.value.tag_names;
  }
  
  // 2. 尝试使用 display_tag
  if (caseDetail.value.display_tag) {
    return [caseDetail.value.display_tag];
  }
  
  // 3. 尝试使用 tag_name
  if (caseDetail.value.tag_name) {
    return [caseDetail.value.tag_name];
  }
  
  // 4. 尝试使用 tags 数组
  if (caseDetail.value.tags && Array.isArray(caseDetail.value.tags) && caseDetail.value.tags.length > 0) {
    return caseDetail.value.tags.map(t => t.name).filter(n => n);
  }
  
  return [];
};

// 获取标签名称
const getTagName = () => {
  console.log('获取标签名称，当前caseDetail数据:', caseDetail.value);
  console.log('检查tag_name字段:', caseDetail.value.tag_name);
  console.log('检查display_tag字段:', caseDetail.value.display_tag);
  console.log('检查tags字段:', caseDetail.value.tags);
  console.log('检查case_code字段:', caseDetail.value.case_code);
  
  // 优先使用标签名称字段
  if (caseDetail.value.tag_name) {
    console.log('从tag_name字段获取标签:', caseDetail.value.tag_name);
    return caseDetail.value.tag_name;
  }
  
  if (caseDetail.value.display_tag) {
    console.log('从display_tag字段获取标签:', caseDetail.value.display_tag);
    return caseDetail.value.display_tag;
  }
  
  // 尝试从标签数组中提取第一个标签
  if (caseDetail.value.tags && Array.isArray(caseDetail.value.tags) && caseDetail.value.tags.length > 0) {
    const firstTag = caseDetail.value.tags[0];
    if (firstTag.name) {
      console.log('从tags数组中获取第一个标签名称:', firstTag.name);
      return firstTag.name;
    }
  }
  
  // 不再尝试从case_code中提取标签，因为这可能导致错误数字显示
  // 如果没有明确的标签信息，返回空值而不是数字
  
  console.log('标签信息未找到，使用默认值');
  return 'N/A';
};

// 清理HTML标签
const stripHtml = (html) => {
  if (!html) return '';
  
  // 创建临时元素来解析HTML
  const tempDiv = document.createElement('div');
  tempDiv.innerHTML = html;
  
  // 获取纯文本内容
  const text = tempDiv.textContent || tempDiv.innerText || '';
  
  // 清理多余空格
  return text.replace(/\s+/g, ' ').trim();
};

// 获取案例描述
const getDescription = () => {
  console.log('获取案例描述，当前caseDetail数据:', caseDetail.value);
  
  if (caseDetail.value.detail) {
    const description = stripHtml(caseDetail.value.detail);
    console.log('从detail字段获取描述:', description);
    return description;
  }
  
  if (caseDetail.value.description) {
    const description = stripHtml(caseDetail.value.description);
    console.log('从description字段获取描述:', description);
    return description;
  }
  
  if (caseDetail.value.detail_summary && caseDetail.value.detail_summary.trim()) {
    const description = stripHtml(caseDetail.value.detail_summary);
    console.log('从detail_summary字段获取描述:', description);
    return description;
  }
  
  // 如果detail_summary为空，尝试从case_code中提取描述信息
  if (caseDetail.value.case_code) {
    const code = caseDetail.value.case_code;
    // 从case_code中提取有意义的描述部分
    // 例如从"ZN_AX240313_天津港综保区管委会_码头建设__港航中心区综合采购_项目_设计_2025-12-10"提取描述
    const parts = code.split('_');
    if (parts.length > 3) {
      // 尝试构造描述：取第3个部分到最后一部分（排除日期部分）
      let description = '';
      for (let i = 2; i < parts.length - 1; i++) {
        description += parts[i];
        if (i < parts.length - 2) {
          description += '_';
        }
      }
      
      // 清理描述文本
      description = description.replace(/__/g, ' ');
      console.log('从case_code中解析案例描述:', description);
      return description;
    }
  }
  
  // 如果无法从其他字段获取描述，尝试从name字段提取
  if (caseDetail.value.name) {
    // 尝试从name中提取描述信息（去除项目名称）
    const name = caseDetail.value.name;
    // 假设描述在项目名称之后
    const nameParts = name.split('"');
    if (nameParts.length > 2) {
      const description = nameParts[nameParts.length - 1].trim();
      console.log('从name中解析案例描述:', description);
      return description;
    }
  }
  
  console.log('案例描述未找到，使用默认值');
  return '暂无描述信息';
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

// 处理图片加载错误
const handleImageError = (error: any) => {
  console.error('图片加载失败:', error);
  showToast('图片加载失败');
};

// 下载图片到本地
const downloadImage = async () => {
  console.log('进入downloadImage函数，caseDetail数据:', caseDetail.value);
  console.log('检查original_id:', caseDetail.value.original_id);
  console.log('检查cover_url:', caseDetail.value.cover_url);
  
  if (!caseDetail.value.cover_url || !caseDetail.value.original_id) {
    showToast('没有可下载的图片');
    return;
  }

  downloading.value = true;
  
  try {
    console.log('开始调用下载接口，传递的original_id:', caseDetail.value.original_id);
    // 调用后端下载接口获取带水印的图片URL
    const response = await downloadCaseImage(caseDetail.value.original_id);
    
    if (response.success && response.download_url) {
      console.log('获取到带水印的图片URL:', response.download_url);
      
      // 使用获取到的带水印URL进行下载
      downloadImageDirect(response.download_url);
    } else {
      // 接口调用失败，尝试使用原始URL下载
      console.error('下载接口调用失败，使用原始URL下载:', response);
      const imageUrl = getFullImageUrl(caseDetail.value.download_url || caseDetail.value.cover_url);
      downloadImageDirect(imageUrl);
    }
    
  } catch (error) {
    console.error('下载图片失败:', error);
    showToast('下载失败，请重试');
  } finally {
    downloading.value = false;
  }
};
// 备用下载方法：直接通过URL下载
const downloadImageDirect = (imageUrl: string) => {
  try {
    const link = document.createElement('a');
    link.href = imageUrl;
    link.target = '_blank';
    link.rel = 'noopener';
    
    // 生成文件名
    const projectName = getProjectName();
    const timestamp = new Date().getTime();
    link.download = `${projectName}_${timestamp}.jpg`;
    
    // 触发下载
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    // 下载操作已触发，让用户等待浏览器的下载结果
    showToast('下载成功');
    // 不自动显示下载成功提示，因为浏览器会显示最终的下载结果
  } catch (error) {
    console.error('直接下载失败:', error);
    showToast('下载失败，请重试');
  } finally {
    downloading.value = false;
  }
};

// 页面加载时获取数据
onMounted(() => {
  fetchCaseDetail();
  fetchPromptTitles();
});
</script>

<style lang="scss">
/* 全局红白配色 */
:root {
  --primary-color: #ff0000;
  --white-color: #ffffff;
  --text-color: #333333;
  --border-color: #ebedf0;
}

.case-detail-page {
  min-height: 100vh;
  background-color: var(--white-color);
  padding: 10px 15px 20px;
  color: var(--text-color);
}

/* 顶部返回按钮 */
.header {
  margin-bottom: 20px;
}

/* 详情内容区域 */
.detail-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* 图片占位区域 */
.image-placeholder {
  width: 100%;
  height: 200px;
  background-color: #f5f5f5;
  border-radius: 8px;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
}

/* 案例图片样式 */
.case-image {
  width: 100%;
  height: 100%;
}

/* 信息面板 */
.info-panel {
  background-color: var(--white-color);
  padding: 15px;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

/* 项目ID、名称、业务模块样式 */

.project-name,
.project_number,
.project_type {
  display: flex;
  margin-bottom: 12px;
  align-items: flex-start;
}

.label {
  font-weight: 500;
  margin-right: 8px;
  min-width: 80px;
  flex-shrink: 0;
}

.value {
  flex: 1;
  word-break: break-word;
}

/* 项目名称特殊样式 */
.project-name .value {
  font-size: 16px;
  font-weight: 500;
  color: var(--primary-color);
}

/* 可点击的项目名称样式 */
.project-clickable {
  cursor: pointer;
  padding: 2px 4px;
  border-radius: 4px;
  transition: all 0.2s ease;
  text-decoration: underline;
  text-decoration-color: var(--primary-color);
  text-decoration-thickness: 1px;
}

.project-clickable:hover {
  background-color: rgba(255, 0, 0, 0.1);
  text-decoration-thickness: 2px;
  transform: translateY(-1px);
}

.project-clickable:active {
  transform: translateY(0);
  background-color: rgba(255, 0, 0, 0.15);
}

/* 标签部分 */
.tag_name {
  margin: 20px 0;
}

.tags-wrapper {
  display: flex;
  flex-wrap: wrap;
  gap: 8px; /* 增加间距 */
}

.simple-tag {
  color: #666; /* 深灰色文字 */
  font-size: 14px;
  padding: 0; /* 移除内边距 */
  background: transparent; /* 无背景 */
  border: none; /* 无边框 */
}

.tags-label {
  font-weight: 500;
  margin-bottom: 10px;
}

.tags-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

/* 下载按钮 */
.download-section {
  margin-top: 20px;
}

/* 案例描述 */
.description-section {
  background-color: var(--white-color);
  padding: 15px;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.section-title {
  font-size: 16px;
  font-weight: 500;
  margin-bottom: 10px;
  color: var(--text-color);
}

.description-content {
  font-size: 14px;
  line-height: 1.6;
  color: #666;
}

/* Vant组件样式覆盖 */
:deep(.van-tag--primary.van-tag--plain) {
  background-color: var(--primary-color);
  border-color: var(--primary-color);
  color: var(--white-color);
  border-radius: 12px;
}

/* 移动端适配 */
@media (max-width: 768px) {
  .case-detail-page {
    padding: 10px;
  }
  
  .image-placeholder {
    height: 180px;
  }
  
  .info-panel {
    padding: 12px;
  }
  
  .project-name .value {
    font-size: 14px;
  }
  
  .label {
    min-width: 70px;
    font-size: 13px;
  }
  
  .value {
    font-size: 13px;
  }
  
  /* 进一步优化移动端显示 */
  .tags-list {
    gap: 6px;
  }
  
  .tags-list .van-tag {
    padding: 4px 8px;
    font-size: 12px;
  }
  
  .download-section .van-button {
    font-size: 14px;
    padding: 10px 0;
  }
  
  .description-content {
    font-size: 13px;
  }
}
</style>
