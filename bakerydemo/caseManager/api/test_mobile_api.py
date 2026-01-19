# test_mobile_api.py
import requests
import json
import sys

# API基础URL
BASE_URL = "http://127.0.0.1:8000/api/"


# 如果你使用了不同的端口或路径，请修改此处

def test_api(endpoint, method='GET', data=None, token=None):
    """测试API的通用函数"""
    url = BASE_URL + endpoint
    headers = {'Content-Type': 'application/json'}

    if token:
        headers['Authorization'] = f'Bearer {token}'

    try:
        if method == 'GET':
            response = requests.get(url, headers=headers, params=data)
        elif method == 'POST':
            response = requests.post(url, headers=headers, json=data)
        elif method == 'PUT':
            response = requests.put(url, headers=headers, json=data)
        elif method == 'DELETE':
            response = requests.delete(url, headers=headers)
        else:
            print(f"不支持的HTTP方法: {method}")
            return None

        return response
    except requests.exceptions.ConnectionError:
        print(f"无法连接到服务器，请确保Django服务器正在运行")
        return None
    except Exception as e:
        print(f"请求出错: {e}")
        return None


# 在 test_mobile_api.py 中找到 print_response 函数，修改如下
def print_response(response, title):
    print(f"\n{'='*50}")
    print(f"测试: {title}")
    print(f"{'='*50}")

    if response is None:
        print("请求失败，没有响应")
        return None  # 明确返回None

    print(f"状态码: {response.status_code}")
    # 只打印关键的响应头
    print(f"Content-Type: {response.headers.get('Content-Type')}")

    data = None  # 初始化data变量
    try:
        # 尝试解析JSON
        if 'application/json' in response.headers.get('Content-Type', ''):
            data = response.json()
            print("响应体 (JSON):")
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            # 如果不是JSON，可能是HTML错误页面，只打印前500字符
            print(f"响应体 (非JSON，前500字符):")
            print(response.text[:500])
    except Exception as e:
        print(f"解析响应体时出错: {e}")
        print(f"原始文本片段: {response.text[:200]}")

    return data  # 现在无论是否解析成功，data都已定义


def test_all_apis():
    """测试所有API接口"""

    # 1. 测试首页数据（无需认证）
    print("正在测试首页数据...")
    response = test_api('home/')
    print_response(response, "首页数据")

    # 2. 测试案例列表
    print("\n正在测试案例列表...")
    response = test_api('cases/')
    print_response(response, "案例列表")

    # 3. 测试搜索功能
    print("\n正在测试搜索功能...")
    response = test_api('search/', 'GET', {'q': '测试'})
    print_response(response, "搜索案例")

    # 4. 测试热门案例
    print("\n正在测试热门案例...")
    response = test_api('cases/recommend/')
    print_response(response, "热门案例")

    # 5. 测试标签列表
    print("\n正在测试标签列表...")
    response = test_api('tags/')
    print_response(response, "标签列表")

    # 6. 测试标签树形结构
    print("\n正在测试标签树形结构...")
    response = test_api('tags/tree/')
    print_response(response, "标签树形结构")

    # 7. 测试项目列表
    print("\n正在测试项目列表...")
    response = test_api('projects/')
    print_response(response, "项目列表")

    # 8. 测试登录（需要有效用户）
    print("\n正在测试登录...")
    # 请修改为你的测试用户
    login_data = {
        'username': 'testuser',  # 修改为实际用户名
        'password': 'testpass'  # 修改为实际密码
    }
    response = test_api('auth/login/', 'POST', login_data)
    result = print_response(response, "用户登录")

    # 保存token供后续测试使用
    token = None
    if result and result.get('success'):
        token = result.get('token')
        print(f"\n获取到Token: {token[:20]}...")

        # 9. 测试用户资料（需要认证）
        print("\n正在测试用户资料...")
        response = test_api('auth/profile/', 'GET', token=token)
        print_response(response, "用户资料")

        # 10. 测试案例下载（需要认证）
        print("\n正在测试案例下载...")
        # 首先获取一个案例ID
        cases_response = test_api('cases/')
        if cases_response and cases_response.status_code == 200:
            cases_data = cases_response.json()
            if cases_data.get('results') and len(cases_data['results']) > 0:
                case_id = cases_data['results'][0]['original_id']
                response = test_api(f'cases/{case_id}/download/', 'POST', token=token)
                print_response(response, "案例下载")

    # 11. 测试登出（需要认证）
    if token:
        print("\n正在测试登出...")
        response = test_api('auth/logout/', 'POST', token=token)
        print_response(response, "用户登出")

    # 12. 测试带参数的案例过滤
    print("\n正在测试案例过滤...")
    filter_params = {
        'page': 2,
        'page_size': 5,
        'ordering': '-download_count',
        'search': '项目'  # 搜索关键词
    }
    response = test_api('cases/', 'GET', filter_params)
    print_response(response, "案例过滤")


if __name__ == "__main__":
    print("开始测试移动端API接口...")
    print(f"API基础URL: {BASE_URL}")
    print("注意：请确保Django开发服务器正在运行")
    print("按Enter键开始测试...")
    input()

    test_all_apis()



    print("\n测试完成！")
    print("\nAPI文档汇总:")
    print(f"1. 首页数据: {BASE_URL}home/")
    print(f"2. 案例列表: {BASE_URL}cases/")
    print(f"3. 案例详情: {BASE_URL}cases/<id>/")
    print(f"4. 案例搜索: {BASE_URL}search/?q=<关键词>")
    print(f"5. 用户登录: {BASE_URL}auth/login/")
    print(f"6. 用户资料: {BASE_URL}auth/profile/")
    print(f"7. 标签列表: {BASE_URL}tags/")
    print(f"8. 项目列表: {BASE_URL}projects/")
    print(f"9. 业务模块: {BASE_URL}business-sections/")
