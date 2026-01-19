import requests
import json

try:
    # 测试 /api/home/ 端点
    response = requests.get('http://127.0.0.1:8000/api/home/')
    print('=== Testing /api/home/ ===')
    print('Status code:', response.status_code)
    print('Content-Type:', response.headers.get('Content-Type'))

    try:
        data = response.json()
        print('JSON response:', json.dumps(data, ensure_ascii=False, indent=2))
    except Exception as e:
        print('Not JSON response:', e)
        print('Response text:', response.text[:500] + '...')

    # 测试 /api/ping/ 端点
    print('\n=== Testing /api/ping/ ===')
    response = requests.get('http://127.0.0.1:8000/api/ping/')
    print('Status code:', response.status_code)
    print('Content-Type:', response.headers.get('Content-Type'))

    try:
        data = response.json()
        print('JSON response:', json.dumps(data, ensure_ascii=False, indent=2))
    except Exception as e:
        print('Not JSON response:', e)
        print('Response text:', response.text[:500] + '...')

    # 测试 /api/test/ 端点
    print('\n=== Testing /api/test/ ===')
    response = requests.get('http://127.0.0.1:8000/api/test/')
    print('Status code:', response.status_code)
    print('Content-Type:', response.headers.get('Content-Type'))

    try:
        data = response.json()
        print('JSON response:', json.dumps(data, ensure_ascii=False, indent=2))
    except Exception as e:
        print('Not JSON response:', e)
        print('Response text:', response.text[:500] + '...')






except Exception as e:
    print('Error during testing:', e)
