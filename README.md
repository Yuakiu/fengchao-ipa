# 丰巢取件 IPA（未签名）

uni-app 源码编译为 H5 后嵌入 Swift WKWebView 壳，网络请求与扫码走原生桥。
GitHub Actions macOS 构建未签名 IPA，自行用 AltStore/SideStore/TrollStore 签名安装。
Bundle ID: com.my.fcbox

## 目录结构

```
Fengchao.xcodeproj/       # Xcode 工程（Swift WKWebView 壳）
Fengchao/
  FengchaoApp.swift       # WKWebView + 原生桥（nativeRequest / nativeScan）+ 扫码
  Info.plist              # App 配置（相机权限等）
  www/                    # uni-app 编译产物（H5，登录/取件/扫码/开柜）
fengchao-uniapp/          # uni-app 源码（去广告极简版）
docs/                     # 逆向文档（登录接口、接口契约、解析报告、打包方案）
scripts/                  # 配套脚本（frida hook、客户端/服务端、IPA 自签）
.github/workflows/        # GitHub Actions 构建未签名 IPA
```

## 构建 IPA

```bash
# 推送 main 分支自动触发，或手动：
gh workflow run build-ipa.yml
# 产物：Actions → Build unsigned IPA → Fengchao-unsigned-ipa.zip
```

## 接口状态

| 功能 | 接口 | 状态 |
|---|---|---|
| 短信登录 | `/v1/account/secureCheckMobile` → `secureSendCode` → `secureLoginByPhone` | ✅ 已逆向（RSA sign） |
| 待取件列表 | `/post/mobilePick/queryWaitPick` | ✅ 已确认 |
| 扫码取件 | `/post/express/queryPickCodeByExpressId` | ✅ 已确认 |
| 一键开柜 | `/post/clientGet/openBox` | ✅ 已确认 |

详见 `docs/`。
