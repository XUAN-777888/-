// 测试API是否返回all_tags数据
fetch('http://127.0.0.1:8000/api/home/')
  .then(response => response.json())
  .then(data => {
    console.log('API响应:', data);
    if (data.all_tags) {
      console.log('all_tags存在，数量:', data.all_tags.length);
      console.log('标签示例:', data.all_tags.slice(0, 3));
    } else {
      console.log('ERROR: all_tags不存在');
      console.log('API响应中的可用字段:', Object.keys(data));
    }
  })
  .catch(error => {
    console.error('API请求失败:', error);
  });