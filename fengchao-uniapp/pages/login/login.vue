<template>
  <view class="login-page">
    <view class="logo">
      <text class="logo-title">丰巢取件</text>
      <text class="logo-sub">极简版 · 无广告</text>
    </view>

    <view class="form">
      <input class="input" v-model="phone" type="number" maxlength="11" placeholder="请输入手机号" />
      <view class="code-row">
        <input class="input code-input" v-model="code" type="number" maxlength="6" placeholder="验证码" />
        <button class="code-btn" :disabled="counting > 0" @click="sendSms">
          {{ counting > 0 ? counting + 's' : '获取验证码' }}
        </button>
      </view>
      <button class="login-btn" @click="login">登录</button>
    </view>

    <view class="tip">登录即代表同意丰巢相关服务协议</view>
  </view>
</template>

<script>
import request from '../../common/request.js'
import config from '../../common/config.js'

export default {
  data() {
    return { phone: '', code: '', counting: 0, timer: null }
  },
  methods: {
    async sendSms() {
      if (!/^1\d{10}$/.test(this.phone)) {
        return uni.showToast({ title: '手机号格式错误', icon: 'none' })
      }
      try {
        const r = await request.post(config.loginSendSms, { mobile: this.phone })
        uni.showToast({ title: (r && r.msg) || '验证码已发送', icon: 'none' })
        this.startCountdown()
      } catch (e) {
        uni.showToast({ title: '发送失败: ' + e.message, icon: 'none' })
      }
    },
    startCountdown() {
      this.counting = 60
      this.timer = setInterval(() => {
        if (--this.counting <= 0) clearInterval(this.timer)
      }, 1000)
    },
    async login() {
      if (!this.code) return uni.showToast({ title: '请输入验证码', icon: 'none' })
      try {
        const r = await request.post(config.loginVerifySms, {
          mobile: this.phone,
          smsCode: this.code
        })
        const token = (r && r.data && (r.data.fcToken || r.data.token)) || (r && r.fcToken)
        if (token) {
          uni.setStorageSync('fcToken', token)
          if (r.data && r.data.fcUserInfo) {
            uni.setStorageSync('fcUserInfo', r.data.fcUserInfo)
          }
          uni.reLaunch({ url: '/pages/index/index' })
        } else {
          uni.showToast({ title: (r && r.msg) || '登录失败', icon: 'none' })
        }
      } catch (e) {
        uni.showToast({ title: '登录失败: ' + e.message, icon: 'none' })
      }
    }
  },
  onUnload() {
    if (this.timer) clearInterval(this.timer)
  }
}
</script>

<style>
.login-page {
  min-height: 100vh;
  padding: 80rpx 60rpx;
  background: #fff;
}
.logo { text-align: center; margin: 80rpx 0 60rpx; }
.logo-title { display: block; font-size: 52rpx; font-weight: 700; color: #ff7a1a; }
.logo-sub { display: block; font-size: 26rpx; color: #999; margin-top: 16rpx; }
.form { margin-top: 40rpx; }
.input {
  width: 100%; padding: 26rpx; border: 1px solid #e5e5e5; border-radius: 16rpx;
  font-size: 30rpx; margin-bottom: 24rpx; box-sizing: border-box;
}
.code-row { display: flex; gap: 20rpx; }
.code-input { flex: 1; }
.code-btn {
  width: 220rpx; height: 88rpx; line-height: 88rpx; padding: 0; font-size: 28rpx;
  border-radius: 16rpx; border: 1px solid #ff7a1a; color: #ff7a1a; background: #fff;
}
.code-btn[disabled] { color: #bbb; border-color: #ddd; }
.login-btn {
  margin-top: 20rpx; background: #ff7a1a; color: #fff; border-radius: 16rpx;
  font-size: 32rpx; font-weight: 600; border: none;
}
.login-btn::after { border: none; }
.tip { text-align: center; font-size: 22rpx; color: #bbb; margin-top: 40rpx; }
</style>
