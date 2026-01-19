#!/usr/bin/env python
import os
import sys
import locale

# 设置默认编码为 UTF-8
if sys.stdout.encoding != 'UTF-8':
    sys.stdout.reconfigure(encoding='utf-8')
if sys.stderr.encoding != 'UTF-8':
    sys.stderr.reconfigure(encoding='utf-8')

# 设置本地化
try:
    locale.setlocale(locale.LC_ALL, 'en_US.UTF-8')
except:
    try:
        locale.setlocale(locale.LC_ALL, 'C.UTF-8')
    except:
        pass

import dotenv

if __name__ == "__main__":
    dotenv.load_dotenv()
    
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bakerydemo.settings.dev")
    
    from django.core.management import execute_from_command_line
    
    execute_from_command_line(sys.argv)
    










    execute_from_command_line(sys.argv)
