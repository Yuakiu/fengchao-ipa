#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
丰巢简化版客户端（去广告）—— 核心逻辑，可直接运行
功能：短信登录 → 取件列表 → 扫码取件 → 一键开柜

用法：
  python3 fengchao_client.py login            # 短信验证码登录
  python3 fengchao_client.py pick             # 查看待取件
  python3 fengchao_client.py open <柜机编码>   # 一键开柜
  python3 fengchao_client.py code <运单号>     # 扫码/运单号查取件码

依赖：pip install requests（纯 Python 包，Alpine 下可用）
"""
import json
import os
import sys
import time

import requests

# ============ 配置 ============
BASE_URL = os.environ.get("FC_BASE_URL", "https://consumer.fcbox.com")
# 测试环境（原包后门）：FC_API_NO=1 → http://consumer-sit1.fcbox.com
_api_no = os.environ.get("FC_API_NO", "")
if _api_no:
    BASE_URL = f"http://consumer-sit{_api_no}.fcbox.com"

TOKEN_FILE = os.path.expanduser("~/.fcbox_token.json")

# 登录端点（原生 Swift 动态构造，静态逆向未落明文，抓包后填这里）
# 依据 /v1/account/checkUnbindMobileNum 的命名规律推断，抓包确认后覆盖：
LOGIN_SEND_SMS = os.environ.get("FC_LOGIN_SEND_SMS", "/v1/account/sendSmsCode")
LOGIN_VERIFY_SMS = os.environ.get("FC_LOGIN_VERIFY_SMS", "/v1/account/loginBySmsCode")

UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
      "AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 "
      "fcbox/6.50.0 HiveConsumer/1")


# ============ 会话/鉴权 ============
def _headers(token=None, extra=None):
    h = {
        "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": UA,
    }
    if token:
        h["Authorization"] = token
    if extra:
        h.update(extra)
    return h


def _save_token(token, user_info=None):
    with open(TOKEN_FILE, "w") as f:
        json.dump({"fcToken": token, "fcUserInfo": user_info,
                   "ts": int(time.time())}, f)


def _load_token():
    if not os.path.exists(TOKEN_FILE):
        return None
    with open(TOKEN_FILE) as f:
        d = json.load(f)
    return d.get("fcToken")


def get_token():
    """取 token：文件里没有就提示登录"""
    t = _load_token()
    if not t:
        print("[!] 未登录，先执行: python3 fengchao_client.py login")
        sys.exit(1)
    return t


def _do(method, path, token=None, data=None, json_body=None, extra_headers=None):
    """统一请求：处理 token 自动续期（响应头 Authorization）"""
    url = BASE_URL + path
    h = _headers(token, extra_headers)
    r = requests.request(method, url, data=data, json=json_body,
                         headers=h, timeout=15)
    # 响应头 token 续期
    new_token = r.headers.get("Authorization")
    if new_token and new_token != token:
        _save_token(new_token)
    return r


# ============ 登录 ============
def send_sms(phone):
    """发送验证码。端点需抓包确认（见 LOGIN_SEND_SMS）"""
    r = _do("POST", LOGIN_SEND_SMS, data={"mobile": phone})
    return _resp_json(r)


def login_by_sms(phone, code):
    """验证码登录。端点需抓包确认（见 LOGIN_VERIFY_SMS）"""
    r = _do("POST", LOGIN_VERIFY_SMS, data={"mobile": phone, "smsCode": code})
    j = _resp_json(r)
    # 登录成功：token 可能在 body 或 header
    token = r.headers.get("Authorization") or (j.get("data") or {}).get("fcToken")
    if token:
        _save_token(token, (j.get("data") or {}).get("fcUserInfo"))
        print(f"[+] 登录成功，token 已保存 ({token[:16]}...)")
    return j


def cmd_login():
    phone = input("手机号: ").strip()
    r = send_sms(phone)
    print("[i] 发码响应:", json.dumps(r, ensure_ascii=False))
    code = input("验证码: ").strip()
    login_by_sms(phone, code)


# ============ 取件列表 ============
def wait_pick_list():
    """待取件列表"""
    token = get_token()
    r = _do("GET", "/post/mobilePick/queryWaitPick", token=token,
            extra_headers={"FC-GATEWAY-LANGUAGE": "zh"})
    return _resp_json(r)


def cmd_pick():
    j = wait_pick_list()
    data = j.get("data") or {}
    cabinets = data.get("cabinets") or []
    print(f"[+] 共 {data.get('total', 0)} 件待取，分布在 {len(cabinets)} 个柜机\n")
    for cb in cabinets:
        print(f"柜机: {cb.get('cabinetCode')}  地址: {cb.get('address', cb.get('buildingName', ''))}")
        for exp in cb.get("waitPickExpressList") or cb.get("children") or []:
            print(f"    运单: {exp.get('expressId')}  postId: {exp.get('postId')}  "
                  f"取件码: {exp.get('pickCode', '扫码可见')}")
    return cabinets


# ============ 扫码 / 运单号查取件码 ============
def pick_code_by_express(express_id, app_client=1):
    token = get_token()
    r = _do("POST", "/post/express/queryPickCodeByExpressId", token=token,
            json_body={"appClient": app_client, "expressId": express_id},
            extra_headers={"Content-Type": "application/json"})
    return _resp_json(r)


def cmd_code(express_id):
    j = pick_code_by_express(express_id)
    data = j.get("data") or {}
    if data:
        print(f"[+] 运单 {express_id} 取件码: {data.get('pickCode', '见详情')}")
        print("    详情:", json.dumps(data, ensure_ascii=False)[:300])
    else:
        print("[!] 未查到:", j.get("msg", j))


# ============ 一键开柜 ============
def open_box(cabinet_code, childrens, post_id, express_id,
             cmdk_type=1, pick_type="HARMONY_ONKEY_PICK_MULTI",
             mobile_pick_type="APP-HARMONY"):
    token = get_token()
    body = {
        "cabinetCode": cabinet_code,
        "childrens": childrens,          # [{expressId, postId}, ...]
        "postId": post_id,
        "expressId": express_id,
        "cmdkType": cmdk_type,
        "pickType": pick_type,
        "mobilePickType": mobile_pick_type,
    }
    r = _do("POST", "/post/clientGet/openBox", token=token,
            json_body=body, extra_headers={"Content-Type": "application/json;charset=UTF-8"})
    j = _resp_json(r)
    code = j.get("code")
    if code == "030100000":
        print("[+] 开柜成功，正在等待柜门…")
        return True
    elif code == "200600001":
        print("[i] 快递已取出:", j.get("data", {}).get("pickTm"))
    elif code == "200600005":
        print("[!] 柜机繁忙中，请稍后重试")
    else:
        print("[!] 开柜失败:", j.get("msg", j))
    return False


def cmd_open(cabinet_code):
    # 先从待取列表里找该柜机的包裹
    cabinets = wait_pick_list().get("data", {}).get("cabinets") or []
    cb = next((c for c in cabinets if c.get("cabinetCode") == cabinet_code), None)
    if not cb:
        print(f"[!] 柜机 {cabinet_code} 不在待取列表")
        return
    exps = cb.get("waitPickExpressList") or cb.get("children") or []
    if not exps:
        print("[!] 该柜机无待取包裹")
        return
    main = exps[0]
    childrens = [{"expressId": e["expressId"], "postId": e["postId"]}
                 for e in exps[1:]]
    print(f"[i] 开柜 {cabinet_code}: 主包裹 {main['expressId']}，附带 {len(childrens)} 个")
    open_box(cabinet_code, childrens, main["postId"], main["expressId"])


# ============ 工具 ============
def _resp_json(r):
    try:
        return r.json()
    except Exception:
        return {"code": str(r.status_code), "msg": r.text[:200]}


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd = sys.argv[1]
    if cmd == "login":
        cmd_login()
    elif cmd == "pick":
        cmd_pick()
    elif cmd == "code" and len(sys.argv) > 2:
        cmd_code(sys.argv[2])
    elif cmd == "open" and len(sys.argv) > 2:
        cmd_open(sys.argv[2])
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
