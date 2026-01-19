// 测试购物车页面的API调用
const fetch = require('node-fetch');

async function testCartApi() {
  try {
    console.log('测试购物车页面API调用...');
    
    // 模拟前端调用的API
    const page = 1;
    const pageSize = 10;
    const url = `http://127.0.0.1:8000/api/home/?page=${page}&page_size=${pageSize}`;
    
    console.log(`请求URL: ${url}`);
    const response = await fetch(url);
    console.log(`响应状态: ${response.status} ${response.statusText}`);
    
    const data = await response.json();
    console.log('\nAPI响应数据:');
    console.log(JSON.stringify(data, null, 2));
    
    // 检查响应结构
    console.log('\n=== 响应结构检查 ===');
    console.log(`success: ${data.success}`);
    console.log(`results存在: ${'results' in data}`);
    console.log(`results类型: ${Array.isArray(data.results) ? 'Array' : typeof data.results}`);
    console.log(`results长度: ${data.results ? data.results.length : 0}`);
    
    if (data.results && data.results.length > 0) {
      console.log('\n=== 第一个案例数据结构 ===');
      console.log(JSON.stringify(data.results[0], null, 2));
      
      // 检查前端需要的字段
      const caseItem = data.results[0];
      console.log('\n=== 前端需要的字段检查 ===');
      console.log(`original_id: ${caseItem.original_id}`);
      console.log(`name: ${caseItem.name}`);
      console.log(`detail_summary: ${caseItem.detail_summary}`);
      console.log(`cover_url: ${caseItem.cover_url}`);
    }
    
    // 检查分页信息
    if (data.pagination) {
      console.log('\n=== 分页信息 ===');
      console.log(JSON.stringify(data.pagination, null, 2));
    }
    
  } catch (error) {
    console.error('测试失败:', error);
    console.error(error.stack);
  }
}

testCartApi();