export const API_BASE_URL = 'http://127.0.0.1:8000/api';
//export const API_BASE_URL = 'http://172.17.100.47:8000/api';
// 获取CSRF Token
export const getCsrfToken = async () => {
  const response = await fetch(`${API_BASE_URL}/auth/csrf/`, {
    method: 'GET',
    credentials: 'include',
  });
  return response.json();
};

// 登录接口
export const login = async (username: string, password: string) => {
  const response = await fetch(`${API_BASE_URL}/auth/login/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    credentials: 'include',
    body: JSON.stringify({ username, password }),
  });
  return response.json();
};

// 登出接口
export const logout = async () => {
  const response = await fetch(`${API_BASE_URL}/auth/logout/`, {
    method: 'POST',
    credentials: 'include',
  });
  return response.json();
};

// 检查登录状态
export const checkLoginStatus = async () => {
  const response = await fetch(`${API_BASE_URL}/auth/status/`, {
    method: 'GET',
    credentials: 'include',
  });
  return response.json();
};

// 获取首页数据
export const getHomeData = async () => {
  const response = await fetch(`${API_BASE_URL}/home/`);
  return response.json();
};

// 获取完整的案例列表（使用test接口，该接口返回实际案例数据）
export const getCasesList = async (page: number = 1, pageSize: number = 10) => {
  const response = await fetch(`${API_BASE_URL}/test/?page=${page}&page_size=${pageSize}`);
  return response.json();
};

// 测试接口
export const testApi = async () => {
  const response = await fetch(`${API_BASE_URL}/test/`);
  return response.json();
};

// 获取业务板块和标签数据
export const getBusinessPlatesAndTags = async () => {
  const response = await fetch(`${API_BASE_URL}/test/`);      
  if (response.ok) {
    return response.json();
  } else {
    throw new Error(`获取业务板块和标签数据失败: ${response.status}`);
  }
};

// 获取案例列表（支持搜索、筛选）
export const getFilteredCases = async (params: {
  page: number;
  pageSize: number;
  search?: string;
  plates?: string[];
  tags?: string[];
  project?: string;
}) => {
  let url = `${API_BASE_URL}/test/?page=${params.page}&page_size=${params.pageSize}`;               
  
  if (params.search) {
    url += `&search=${encodeURIComponent(params.search)}`;
  }
  
  if (params.plates && params.plates.length > 0) {
    url += `&plate=${params.plates.join(',')}`;
  }
  
  if (params.tags && params.tags.length > 0) {
    url += `&tags=${params.tags.join('||')}`;
  }
  
  if (params.project) {
    url += `&project=${encodeURIComponent(params.project)}`;
  }
  
  const response = await fetch(url);
  if (response.ok) {
    return response.json();
  } else {
    throw new Error(`获取案例列表失败: ${response.status}`);
  }
};

// 获取案例详情
export const getCaseDetail = async (caseId: string) => {
  const url = `${API_BASE_URL}/test/?action=detail&case_id=${encodeURIComponent(caseId)}`;
  const response = await fetch(url);

  if (!response.ok) {
    throw new Error(`获取案例详情失败: ${response.status}`);
  }

  const data = await response.json();
  if (!data || data.success !== true || !data.case) {
    throw new Error(data?.error || '获取案例详情失败');
  }

  return data.case;
};

// 测试API连接
export const testApiConnection = async () => {
  const url = `${API_BASE_URL}/test/`;
  const response = await fetch(url, {
    mode: 'cors',
    headers: {
      'Accept': 'application/json'
    }
  });
  
  if (!response.ok) {
    const text = await response.text();
    throw new Error(`HTTP错误: ${response.status} - ${text.substring(0, 50)}`);
  }
  
  const contentType = response.headers.get('content-type');
  if (!contentType || !contentType.includes('application/json')) {
    throw new Error(`API返回的不是JSON数据，实际内容类型: ${contentType}`);
  }
  
  return response.json();
};

// 导入依赖
import { showToast } from 'vant';
import router from '@/router';

// 通用请求函数
export const request = async (url: string, options?: RequestInit) => {
  console.log('进入request函数，URL:', url);
  console.log('请求选项:', options);
  
  const token = localStorage.getItem('token');
  const headers = {
    'Content-Type': 'application/json',
    ...options?.headers,
  };
  
  console.log('构建的请求头:', headers);

  // 检查token是否已过期（前端检查）
  if (token) {
    const tokenExpiry = localStorage.getItem('tokenExpiry');
    if (tokenExpiry && Date.now() > parseInt(tokenExpiry)) {
      // token已过期
      localStorage.removeItem('token');
      localStorage.removeItem('tokenExpiry');
      localStorage.removeItem('user');
      showToast('登录已过期，请重新登录');
      router.push('/login');
      throw new Error('登录已过期，请重新登录');
    }
    // 如果token未过期，添加到请求头
    (headers as Record<string, string>)['Authorization'] = `Token ${token}`;
  }

  const response = await fetch(url, {
    ...options,
    headers,
    credentials: 'include',
  });

  // HTTP状态码检查
  if (!response.ok) {
    // 401 Unauthorized - token过期或无效
    if (response.status === 401) {
      // 清除本地存储的用户信息和token
      localStorage.removeItem('token');
      localStorage.removeItem('tokenExpiry');
      localStorage.removeItem('user');
      // 显示错误提示
      showToast('登录已过期，请重新登录');
      // 重定向到登录页
      router.push('/login');
      // 抛出错误以便调用者处理
      throw new Error('登录已过期，请重新登录');
    }
    // 304 Not Modified - 资源未修改
    else if (response.status === 304) {
      // 对于304状态，通常返回空对象或已缓存的数据
      // 这里根据实际需求处理，可以返回空对象或其他默认值
      return {};
    }
    // 其他错误状态码
    else {
      // 显示通用错误提示
      showToast(`请求失败: ${response.status}`);
      // 抛出错误以便调用者处理
      throw new Error(`HTTP错误: ${response.status}`);
    }
  }

  // 状态码正常，返回JSON数据
  return response.json();
};

// 下载案例图片接口
export const downloadCaseImage = async (caseId: string) => {
  const url = `${API_BASE_URL}/test/?action=download`;
  console.log('调用downloadCaseImage，caseId:', caseId, 'URL:', url);
  console.log('请求体:', JSON.stringify({ case_id: caseId }));
  
  const response = await request(url, {
    method: 'POST',
    credentials: 'include',
    body: JSON.stringify({ case_id: caseId })
  });
  
  console.log('下载接口响应:', response);
  return response;
};
