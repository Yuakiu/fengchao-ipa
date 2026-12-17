# 丰巢 IPA 自签打包 —— 完整方案

> 状态：**重签工具已就绪并验证通过**，只需你的 Apple 证书即可产出可安装 IPA。

---

## 一、已完成的准备（实测验证）

| 项 | 状态 | 说明 |
|---|---|---|
| zsign 重签工具 | ✅ 已编译 | `out/zsign`（aarch64，Alpine 编译通过，v1.1.3） |
| 完整重签流程 | ✅ 已验证 | 成功签名 59 个 framework + 主二进制 + 打包 IPA（262MB） |
| 逆向接口 | ✅ 已完成 | 登录/取件/开柜/扫码全链路（见前两份报告） |

**实测输出**：
```
>>> SignFolder: HiveConsumer.app, (HiveConsumer)
>>> Signed OK! (40.362s)
>>> Archiving: /tmp/test_adhoc.ipa ...
>>> Archive OK! (262.35 MB)
```

---

## 二、关键结论（先说清楚）

1. **重新编译一个全新 iOS app 需要 Xcode（Mac）**，iSH/Linux 环境做不到。
2. **但重签 IPA 完全可行**——zsign 不依赖 Xcode，Linux 上直接完成。
3. **自签必须有你的 Apple 证书**（.p12 + .mobileprovision），这是唯一必须你提供的。

---

## 三、证书获取（三选一，按推荐排序）

### 方式 1：爱思助手一键签名（Windows，最省事）
1. 电脑装「爱思助手」
2. 手机数据线连电脑 → 工具箱 → IPA 签名
3. 用 Apple ID 登录 → 自动生成证书 + 描述文件
4. 导出 `.p12`（密码就是 Apple ID 登录时设的）+ `.mobileprovision`

### 方式 2：AltStore / Sideloadly（Mac/Win，免费 7 天）
1. 装 AltStore 或 Sideloadly
2. 用 Apple ID 登录 → 自动侧载 + 签名
3. 证书在 Keychain（Mac）或导出的 `.p12`

### 方式 3：付费开发者账号（$99/年，1 年有效）
Xcode → Preferences → Accounts → 导出证书 `.p12`，描述文件从 developer.apple.com 下载。

> 免费 Apple ID 自签 **7 天到期需重签**；付费账号 **1 年**。到期后重新跑一次 `sign_ipa.sh` 即可。

---

## 四、重签命令（拿到证书后直接跑）

```bash
cd /var/minis/shared/OpenMinis-pojia/out

# 一键重签（改 bundle id 避免与原版冲突）
sh sign_ipa.sh 原版.ipa 你的证书.p12 你的描述文件.mobileprovision 证书密码 com.my.fcbox

# 或直接用 zsign
./zsign -k 证书.p12 -m 描述文件.mobileprovision -p 密码 \
        -b com.my.fcbox -n "丰巢取件" -r 1.0.0 \
        -o 丰巢取件_自签.ipa 原版.ipa
```

参数说明：
- `-k` 证书 .p12（含私钥）
- `-m` 描述文件 .mobileprovision
- `-p` p12 密码（无密码可省略）
- `-b` 新 bundle id（**必须改**，否则与原版冲突装不上）
- `-n` 新 App 名（如"丰巢取件"）
- `-r` 版本号
- `-I` 可选：替换 App 图标（PNG）

---

## 五、"去广告简化版"两条路线

### 路线 A：重签原版 IPA（快，但广告去不干净）
- 重签原版 → 改名 → 可安装
- **局限**：广告 SDK（广点通/快手/穿山甲等）是原生编译进 120MB 主二进制的，Linux 无法重编译，改 JS 只能抑制**部分**广告展示逻辑，原生开屏/信息流广告仍会加载。

### 路线 B：uni-app 云打包全新 App（彻底去广告，推荐）
原版就是 uni-app 壳。我可以写一个全新极简项目（只有登录/取件/开柜），你用它云打包：
1. 我写好 uni-app 项目（manifest.json + 极简取件页，用逆向出的接口）
2. 你电脑装 **HBuilderX**（免费）→ 导入项目 → 云打包 → 生成 IPA
3. 用上面同样的 zsign 命令自签

这条路线产出的是**真正无广告**的新 app，且包体从 262MB 降到几 MB。

---

## 六、我的建议

| 你的情况 | 建议路线 |
|---|---|
| 只想尽快装上能用，能接受部分广告 | 路线 A：重签原版 |
| 想要干净去广告的简化版 | 路线 B：uni-app 云打包 |
| 有 Mac + Xcode | 我出 Swift 源码，你本地编译（最彻底） |

**无论哪条路线，重签环节我都已准备好（zsign + 脚本），你只需提供证书。**

---

## 七、需要你做的（下一步）

1. 按第三节获取 `.p12` + `.mobileprovision`
2. 把两个文件放到 `/var/minis/attachments/` 或告诉我路径
3. 我立刻用 zsign 产出可安装的自签 IPA

或者，如果选路线 B，我马上开始写 uni-app 极简项目源码。
