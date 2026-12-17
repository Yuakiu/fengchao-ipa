#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
丰巢简化版 App 本地服务 —— 同时充当：
  1. H5 页面服务器（打开手机浏览器即可用）
  2. API 反向代理（解决浏览器 CORS，自动透传 fcToken）
  3. 登录端点适配（抓包后填真实端点）

用法：
  python3 fengchao_server.py            # 默认 0.0.0.0:8899
  FC_PORT=8899 python3 fengchao_server.py

手机访问：http://<本机IP>:8899/  （iSH 内可用 apple-open 或局域网访问）
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE_URL = os.environ.get("FC_BASE_URL", "https://consumer.fcbox.com")
PORT = int(os.environ.get("FC_PORT", "8899"))

# 登录端点（原生动态构造，抓包后覆盖；FC_LOGIN_SEND_SMS / FC_LOGIN_VERIFY_SMS 环境变量）
LOGIN_SEND_SMS = os.environ.get("FC_LOGIN_SEND_SMS", "/v1/account/sendSmsCode")
LOGIN_VERIFY_SMS = os.environ.get("FC_LOGIN_VERIFY_SMS", "/v1/account/loginBySmsCode")

UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
      "AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 "
      "fcbox/6.50.0 HiveConsumer/1")

# 读同目录下的 H5 页面
HERE = os.path.dirname(os.path.abspath(__file__))
HTML_PATH = os.path.join(HERE, "fengchao_app.html")


def proxy_request(method, path, body, auth, content_type):
    """转发到丰巢后端，返回 (status, headers_dict, body_bytes)"""
    url = BASE_URL + path
    headers = {"User-Agent": UA}
    if auth:
        headers["Authorization"] = auth
    if body:
        headers["Content-Type"] = content_type or "application/json"
    data = body.encode() if body else None
    req = Request(url, data=data, headers=headers, method=method)
    try:
        resp = urlopen(req, timeout=20)
        out_headers = dict(resp.headers)
        return resp.status, out_headers, resp.read()
    except HTTPError as e:
        return e.code, dict(e.headers), e.read()
    except URLError as e:
        return 502, {}, json.dumps({"msg": f"代理错误: {e.reason}"}).encode()


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, ctype="application/json", extra_headers=None):
        self.send_response(status)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "*")
        if extra_headers:
            for k, v in extra_headers.items():
                if k.lower() not in ("content-type", "connection", "transfer-encoding"):
                    self.send_header(k, v)
        self.end_headers()
        if isinstance(body, str):
            body = body.encode()
        self.wfile.write(body)

    def _proxy(self, method):
        parsed = urlparse(self.path)
        api_path = parsed.path
        body = None
        auth = self.headers.get("Authorization", "")
        ctype = self.headers.get("Content-Type", "")

        # 登录端点映射（/api/login/* → 真实端点）
        if api_path == "/api/login/sendSms":
            api_path = LOGIN_SEND_SMS
        elif api_path == "/api/login/verifySms":
            api_path = LOGIN_VERIFY_SMS
        else:
            api_path = api_path.replace("/api/", "/", 1)

        # 读取 body
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            raw = self.rfile.read(length).decode()
            body = raw

        status, hdrs, resp_body = proxy_request(method, api_path, body, auth, ctype)

        # 透传 Authorization（token 续期）
        extra = {}
        if hdrs.get("Authorization"):
            extra["Authorization"] = hdrs["Authorization"]
        # 登录成功后从 body 提取 token 也放到响应头（供前端续期）
        try:
            j = json.loads(resp_body)
            tok = (j.get("data") or {}).get("fcToken") or j.get("fcToken")
            if tok:
                extra["Authorization"] = tok
        except Exception:
            pass

        self._send(status, resp_body, "application/json", extra)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            return self._serve_html()
        if parsed.path.startswith("/api/"):
            return self._proxy("GET")
        self._send(404, json.dumps({"msg": "not found"}))

    def do_POST(self):
        self._proxy("POST")

    def do_OPTIONS(self):
        self._send(204, "")

    def _serve_html(self):
        if os.path.exists(HTML_PATH):
            with open(HTML_PATH, "rb") as f:
                self._send(200, f.read(), "text/html")
        else:
            self._send(200, "<h3>缺少 fengchao_app.html，请放同目录</h3>", "text/html")

    def log_message(self, fmt, *args):
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))


if __name__ == "__main__":
    srv = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"[+] 丰巢简化版已启动:")
    print(f"    H5 页面:  http://<本机IP>:{PORT}/")
    print(f"    API 代理: -> {BASE_URL}")
    print(f"    登录端点: {LOGIN_SEND_SMS} / {LOGIN_VERIFY_SMS}")
    print(f"    (登录端点未抓包确认前可能 404，抓包后用 FC_LOGIN_SEND_SMS 覆盖)")
    srv.serve_forever()
