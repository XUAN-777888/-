# # 在middleware.py或新建middleware文件
# class MobileDetectionMiddleware:
#     def __init__(self, get_response):
#         self.get_response = get_response
#
#     def __call__(self, request):
#         # 检测是否为移动设备
#         user_agent = request.META.get('HTTP_USER_AGENT', '').lower()
#         mobile_keywords = ['mobile', 'android', 'iphone', 'ipad', 'ipod']
#
#         request.is_mobile = any(keyword in user_agent for keyword in mobile_keywords)
#
#         response = self.get_response(request)
#         return response
