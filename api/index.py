"""Vercel Python Serverless Function 入口。

Vercel 自动识别 api/ 目录下的 .py 文件作为 Serverless Function，
导出的 ASGI app 对象会被 @vercel/python runtime 接管。
"""

from app.main import app  # noqa: F401  re-export for Vercel
