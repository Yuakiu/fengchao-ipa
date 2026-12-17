<script>
export default {
  onLaunch() {
    // 启动时检查登录态，决定进入登录页还是首页
    const token = uni.getStorageSync('fcToken')
    if (token) {
      uni.reLaunch({ url: '/pages/index/index' })
    }
  }
}
</script>

<style>
/* 全局样式 */
page {
  background-color: #f5f6f8;
  font-family: -apple-system, 'PingFang SC', sans-serif;
}
</style>
