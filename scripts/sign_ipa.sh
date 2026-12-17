#!/bin/sh
# 丰巢 IPA 自签脚本（基于 zsign，Linux/iSH 可直接用）
# 用法：
#   sh sign_ipa.sh <输入.ipa或Payload目录> <证书.p12> <描述文件.mobileprovision> [p12密码] [新bundleId]
#
# 例：
#   sh sign_ipa.sh 原版.ipa 我的证书.p12 我的.mobileprovision 123456 com.fcbox.hiveconsumer
#   sh sign_ipa.sh 原版.ipa 我的证书.p12 我的.mobileprovision 123456 com.my.fcbox

set -e

ZSIGN="$(dirname "$0")/zsign"
INPUT="$1"
CERT="$2"
PROV="$3"
PASS="${4:-}"
BUNDLE_ID="${5:-com.fcbox.hiveconsumer}"

if [ ! -x "$ZSIGN" ]; then echo "[!] 找不到 zsign，请与脚本放同目录"; exit 1; fi
if [ -z "$INPUT" ] || [ -z "$CERT" ] || [ -z "$PROV" ]; then
  echo "用法: sh sign_ipa.sh <输入> <证书.p12> <描述.mobileprovision> [密码] [新bundleId]"
  exit 1
fi

OUT="丰巢取件_自签.ipa"

echo "[+] 开始重签..."
echo "    输入: $INPUT"
echo "    证书: $CERT"
echo "    描述: $PROV"
echo "    BundleId: $BUNDLE_ID"

ARGS="-k \"$CERT\" -m \"$PROV\" -b \"$BUNDLE_ID\" -n \"丰巢取件\" -r \"1.0.0\" -o \"$OUT\""
[ -n "$PASS" ] && ARGS="$ARGS -p \"$PASS\""

eval "$ZSIGN $ARGS \"$INPUT\""

echo ""
echo "[+] 完成！输出: $OUT"
echo "    安装方式（三选一）："
echo "    1. 爱思助手/牛蛙助手 导入 IPA 一键签名安装（Windows）"
echo "    2. AltStore / Sideloadly 侧载（Mac/Windows，Apple ID 自签 7 天）"
echo "    3. 越狱机: scp 到设备后用 Filza + ReProvision 安装"
