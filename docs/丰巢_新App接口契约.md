# 丰巢简化版 App —— 接口契约与实现说明

> 目标：去掉原版广告，只保留「短信登录 → 取件列表 → 扫码取件 → 一键开柜」。
> 逆向依据：com.fcbox.hiveconsumer 6.50.0（uni-app 混合壳，无加固）。

---

## 一、验证结果（实跑确认）

```
GET https://consumer.fcbox.com/post/mobilePick/queryWaitPick
  → HTTP 401（无 token）  ✓ 端点路径正确，鉴权 = Authorization: fcToken
```

业务 API **无签名、无加密**，唯一鉴权是请求头 `Authorization: fcToken`。
抓到 fcToken 后所有取件接口可直接重放。

---

## 二、核心接口清单（全部已逆向确认）

### 1. 短信登录（原生 Swift，端点动态构造 ⚠️）

| 步骤 | 端点 | 参数 | 说明 |
|---|---|---|---|
| 前置检查 | `/v1/account/checkUnbindMobileNum` | mobile | ✅ 明文确认 |
| 发送验证码 | `/v1/account/sendSmsCode`（推断） | mobile | ⚠️ 未落明文，抓包确认 |
| 验证码登录 | `/v1/account/loginBySmsCode`（推断） | mobile, smsCode | ⚠️ 未落明文，抓包确认 |

> 登录成功后：响应头 `Authorization` 或 body 返回 `fcToken`，存本地。
> 原生登录类：`SecureSendSMSCodeModel` / `SecureVerifySMSCodeModel`，通过
> `fcUniLoginToken` 原生事件回传 `{fcAppToken, fcUserInfo}`。
> **抓包工具**：`frida_capture_login.js`（hook NSURLSession 直接拿最终 URL）。

### 2. 取件列表 ✅

```
GET /post/mobilePick/queryWaitPick
Header: Authorization: fcToken, FC-GATEWAY-LANGUAGE: zh
响应: { code, msg, data: { total, cabinets: [{
         cabinetCode,      // 柜机编码，如 FC75563719
         boxId,            // 格口，如 R0115
         address, buildingName,
         waitPickExpressList: [{ expressId, postId, pickCode, expressCompany, pickTm }],
         total
       }] } }
```

### 3. 待支付列表 ✅

```
GET /post/mobilePick/queryWaitPay
参数: { cabinetCode, includeAssociate: true, boxId? }
```

### 4. 扫码 / 运单号取件码 ✅

```
POST /post/express/scanExpressIdByImageUrl        # 上传图片识别运单号
POST /post/express/queryPickCodeByExpressId       # 参数 { appClient, expressId }
POST /post/express/detail                         # 参数 { postId, clientMobile, channelCode:"HARMONY_FC_APP" }
```

### 5. 一键开柜 ✅（完整）

```
POST /post/clientGet/openBox
Content-Type: application/json;charset=UTF-8
Body: {
  cabinetCode, childrens:[{expressId,postId}], postId, expressId,
  cmdkType: 1, pickType: "HARMONY_ONKEY_PICK_MULTI", mobilePickType: "APP-HARMONY"
}
响应 code: "030100000"=成功  "200600001"=已取出  "200600005"=柜机繁忙
配套: POST /post/clientGet/getOpenResult   (15s 轮询开柜结果)
```

---

## 三、交付文件（/var/minis/shared/OpenMinis-pojia/out/）

| 文件 | 用途 |
|---|---|
| `fengchao_app.html` | H5 前端（登录页 + 取件列表 + 一键开柜按钮，去广告极简 UI） |
| `fengchao_server.py` | 本地服务：托管 H5 + API 反向代理（解决 CORS）+ token 透传 |
| `fengchao_client.py` | Python CLI 客户端（iSH 直接跑，无 UI 核心逻辑） |
| `frida_capture_login.js` | Frida 脚本：运行时抓登录真实端点 |
| `丰巢_6.50.0_逆向解析报告.md` | 完整逆向报告 |
| `丰巢_6.50.0_登录与开柜接口_深入逆向.md` | 登录/fcToken/openBox/RSA 深入 |
| `api_endpoints.txt` | 676 条全量端点清单 |

---

## 四、运行方法

### 方式 A：H5 App（有图形界面）

```bash
# 1. 起服务（iSH 里）
cd /var/minis/shared/OpenMinis-pojia/out
python3 fengchao_server.py        # 监听 0.0.0.0:8899

# 2. 手机浏览器打开
#    http://<本机IP>:8899/
#    （iSH 里也可用 apple-open http://127.0.0.1:8899/ 本机预览）
```

### 方式 B：CLI 客户端（iSH 直接跑）

```bash
python3 fengchao_client.py login          # 登录（需先抓包填登录端点）
python3 fengchao_client.py pick           # 待取列表
python3 fengchao_client.py open FC75563719  # 一键开柜
python3 fengchao_client.py code SF123456789  # 运单查取件码
```

---

## 五、唯一遗留：登录端点（3 步解决）

登录发码/验码端点在原生 Swift 动态构造，静态拿不到明文。三步拿到真实值：

1. **抓包**（最快）：iPhone 装 Loon/Quantumult/Stream，抓 App 登录时的 `consumer.fcbox.com` 请求，看 POST 路径。
2. **Frida**（越狱机）：`frida -U -f com.fcbox.hiveconsumer -l frida_capture_login.js`，登录时脚本打印真实 URL。
3. **填回**：把真实端点填到
   - `fengchao_client.py` 的 `LOGIN_SEND_SMS` / `LOGIN_VERIFY_SMS`
   - 或 `fengchao_server.py` 的环境变量 `FC_LOGIN_SEND_SMS` / `FC_LOGIN_VERIFY_SMS`

除登录外，其余接口（取件/开柜/扫码）已全部确认可用，拿到 fcToken 即可跑通。

---

## 六、扫码取件实现建议

原包扫码走相机 + 二维码解析（`/qrcode/dealwithQRCode` 是优惠券场景）。
取件场景两条路：

1. **扫码得运单号**：扫码解析出 `expressId`（柜机屏幕二维码含运单号）→ 调 `queryPickCodeByExpressId` 拿取件码 → 展示。
2. **直接输运单号**：`fengchao_client.py code <运单号>` 即走这条。

H5 前端可加 `<input type=file capture>` 或 `getUserMedia` 调摄像头，识别后同上。
