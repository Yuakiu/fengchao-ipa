// 丰巢取件 —— 全局配置
// ⚠️ 登录端点说明：原版 App 登录在原生 Swift 层，发码/验码端点动态构造未落明文。
// 下面两个值为依据 /v1/account/checkUnbindMobileNum 命名规律推断，抓包确认后覆盖：
//   抓包：iPhone 用 Loon/Stream 抓 App 登录时 consumer.fcbox.com 的 POST 请求路径。

export default {
  // 生产网关（测试环境可改 http://consumer-sit1.fcbox.com）
  baseUrl: 'https://consumer.fcbox.com',

  // 短信登录端点（✅ 已抓包确认，2026-12-18）
  loginCheckMobile: '/v1/account/secureCheckMobile',  // GET 检查手机号+下发RSA公钥
  loginSendSms: '/v1/account/secureSendCode',         // POST 发送验证码
  loginVerifySms: '/v1/account/secureLoginByPhone',   // POST 验证码登录

  // 登录成功码
  loginSuccessCode: '150100000',

  // 已确认端点
  waitPick: '/post/mobilePick/queryWaitPick',        // 待取件列表
  waitPay: '/post/mobilePick/queryWaitPay',          // 待支付
  pickCodeByExpress: '/post/express/queryPickCodeByExpressId', // 运单查取件码
  openBox: '/post/clientGet/openBox',                // 一键开柜
  getOpenResult: '/post/clientGet/getOpenResult',    // 开柜结果

  // 自定义 UA（原版同款，降低风控）
  userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 fcbox/6.50.0 HiveConsumer/1'
}
