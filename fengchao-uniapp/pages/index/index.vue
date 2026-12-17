<template>
  <view class="page">
    <!-- 顶部 -->
    <view class="header">
      <text class="header-title">待取快递</text>
      <text class="header-count" v-if="total > 0">共 {{ total }} 件</text>
    </view>

    <!-- 扫码按钮 -->
    <view class="scan-bar" @click="scanPick">
      <text class="scan-icon">▣</text>
      <text class="scan-text">扫码取件</text>
    </view>

    <!-- 加载中 -->
    <view v-if="loading" class="empty">加载中…</view>

    <!-- 空状态 -->
    <view v-else-if="cabinets.length === 0" class="empty">暂无待取快递 🎉</view>

    <!-- 柜机列表 -->
    <view v-else>
      <view class="cabinet" v-for="cb in cabinets" :key="cb.cabinetCode">
        <view class="cabinet-head">
          <text class="cabinet-name">柜机 {{ cb.cabinetCode }}</text>
          <text class="cabinet-addr">{{ cb.address || cb.buildingName || '' }}</text>
        </view>
        <view class="pkg" v-for="p in (cb.waitPickExpressList || cb.children || [])" :key="p.expressId + p.postId">
          <view class="pkg-info">
            <text class="pkg-express">运单 {{ p.expressId }}</text>
            <text class="pkg-code">{{ p.pickCode || '扫码可见' }}</text>
            <text class="pkg-meta" v-if="p.expressCompany || p.pickTm">{{ p.expressCompany || '' }} {{ p.pickTm || '' }}</text>
          </view>
          <button class="open-btn" @click="openBox(cb, p)">一键开柜</button>
        </view>
      </view>
    </view>

    <!-- 退出 -->
    <view class="logout" @click="logout">退出登录</view>
  </view>
</template>

<script>
import request from '../../common/request.js'
import config from '../../common/config.js'

export default {
  data() {
    return { cabinets: [], total: 0, loading: false }
  },
  onShow() {
    this.loadPick()
  },
  onPullDownRefresh() {
    this.loadPick(() => uni.stopPullDownRefresh())
  },
  methods: {
    async loadPick(done) {
      this.loading = true
      try {
        const r = await request.get(config.waitPick, {}, { 'FC-GATEWAY-LANGUAGE': 'zh' })
        const data = (r && r.data) || {}
        this.cabinets = data.cabinets || []
        this.total = data.total || 0
      } catch (e) {
        uni.showToast({ title: '加载失败', icon: 'none' })
      } finally {
        this.loading = false
        done && done()
      }
    },

    // 扫码取件：调起相机扫二维码 → 得到运单号 → 查取件码
    scanPick() {
      uni.scanCode({
        scanType: ['qrCode'],
        success: (res) => {
          const expressId = this.parseExpressId(res.result)
          if (expressId) {
            this.queryPickCode(expressId)
          } else {
            uni.showModal({
              title: '扫码结果',
              content: res.result,
              confirmText: '查询取件码',
              success: (m) => m.confirm && this.queryPickCode(res.result)
            })
          }
        }
      })
    },

    // 从二维码内容提取运单号（柜机二维码通常是运单号/链接）
    parseExpressId(str) {
      if (!str) return ''
      // 纯数字或 SF/ZTO 等开头的运单号
      if (/^[A-Za-z0-9]{6,20}$/.test(str)) return str
      // URL 里提取运单号参数
      const m = str.match(/expressId=([^&]+)/) || str.match(/[A-Z]{2}\d{8,}/)
      return m ? m[1] : ''
    },

    async queryPickCode(expressId) {
      try {
        const r = await request.post(config.pickCodeByExpress,
          { appClient: 1, expressId },
          { 'Content-Type': 'application/json' })
        const data = (r && r.data) || {}
        if (data.pickCode) {
          uni.showModal({
            title: '取件码',
            content: expressId + '\n取件码: ' + data.pickCode,
            showCancel: false
          })
        } else {
          uni.showToast({ title: (r && r.msg) || '未查到取件码', icon: 'none' })
        }
      } catch (e) {
        uni.showToast({ title: '查询失败', icon: 'none' })
      }
    },

    // 一键开柜
    async openBox(cb, mainPkg) {
      const childrens = ((cb.waitPickExpressList || cb.children || []))
        .filter(e => e.postId !== mainPkg.postId)
        .map(e => ({ expressId: e.expressId, postId: e.postId }))

      uni.showLoading({ title: '正在开柜…', mask: true })
      try {
        const r = await request.post(config.openBox, {
          cabinetCode: cb.cabinetCode,
          childrens,
          postId: mainPkg.postId,
          expressId: mainPkg.expressId,
          cmdkType: 1,
          pickType: 'HARMONY_ONKEY_PICK_MULTI',
          mobilePickType: 'APP-HARMONY'
        }, { 'Content-Type': 'application/json;charset=UTF-8' })

        const code = r && r.code
        if (code === '030100000') {
          uni.showToast({ title: '✅ 开柜成功，请取件', icon: 'none', duration: 3000 })
        } else if (code === '200600001') {
          uni.showToast({ title: '快递已取出', icon: 'none' })
        } else if (code === '200600005') {
          uni.showToast({ title: '柜机繁忙，请稍后重试', icon: 'none' })
        } else {
          uni.showToast({ title: (r && r.msg) || '开柜失败', icon: 'none' })
        }
      } catch (e) {
        uni.showToast({ title: '开柜失败', icon: 'none' })
      } finally {
        uni.hideLoading()
      }
    },

    logout() {
      uni.removeStorageSync('fcToken')
      uni.removeStorageSync('fcUserInfo')
      uni.reLaunch({ url: '/pages/login/login' })
    }
  }
}
</script>

<style>
.page { padding: 24rpx; min-height: 100vh; }
.header { display: flex; align-items: center; justify-content: space-between; padding: 20rpx 8rpx; }
.header-title { font-size: 36rpx; font-weight: 700; }
.header-count { font-size: 26rpx; color: #ff7a1a; }
.scan-bar {
  display: flex; align-items: center; gap: 16rpx; background: #ff7a1a; color: #fff;
  padding: 24rpx; border-radius: 16rpx; margin-bottom: 24rpx; font-size: 30rpx; font-weight: 600;
}
.scan-icon { font-size: 36rpx; }
.cabinet { background: #fff; border-radius: 16rpx; padding: 24rpx; margin-bottom: 24rpx; }
.cabinet-head { display: flex; align-items: baseline; gap: 16rpx; padding-bottom: 16rpx; border-bottom: 1px solid #f0f0f0; }
.cabinet-name { font-size: 30rpx; font-weight: 600; }
.cabinet-addr { font-size: 22rpx; color: #999; }
.pkg { display: flex; align-items: center; justify-content: space-between; padding: 20rpx 0; }
.pkg:not(:last-child) { border-bottom: 1px solid #f7f7f7; }
.pkg-info { flex: 1; display: flex; flex-direction: column; gap: 6rpx; }
.pkg-express { font-size: 26rpx; color: #666; }
.pkg-code { font-size: 44rpx; font-weight: 700; color: #ff7a1a; letter-spacing: 6rpx; }
.pkg-meta { font-size: 22rpx; color: #bbb; }
.open-btn {
  background: #ff7a1a; color: #fff; border-radius: 40rpx; font-size: 26rpx;
  padding: 0 28rpx; height: 64rpx; line-height: 64rpx; border: none; margin: 0;
}
.open-btn::after { border: none; }
.empty { text-align: center; color: #999; padding: 100rpx 0; font-size: 28rpx; }
.logout { text-align: center; color: #bbb; font-size: 26rpx; padding: 40rpx 0; }
</style>
