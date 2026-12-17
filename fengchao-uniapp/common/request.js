// 请求封装：处理 fcToken 鉴权 + 响应头 token 续期 + 401 登出
import config from './config.js'

function request(method, path, data = {}, extraHeader = {}) {
  const token = uni.getStorageSync('fcToken') || ''
  const header = {
    'Content-Type': 'application/x-www-form-urlencoded',
    'User-Agent': config.userAgent,
    ...extraHeader
  }
  if (token) {
    header.Authorization = token
  }
  const url = /^https?:\/\//.test(path) ? path : config.baseUrl + path

  return new Promise((resolve, reject) => {
    uni.request({
      url,
      method,
      data,
      header,
      success: (res) => {
        // token 续期：响应头带新 Authorization 时覆盖本地
        const newToken = res.header && (res.header.Authorization || res.header.authorization)
        if (newToken && newToken !== token) {
          uni.setStorageSync('fcToken', newToken)
        }
        // 401 登出
        if (res.statusCode === 401) {
          uni.removeStorageSync('fcToken')
          uni.reLaunch({ url: '/pages/login/login' })
          reject(res.data)
          return
        }
        resolve(res.data)
      },
      fail: (err) => reject(err)
    })
  })
}

export default {
  get: (path, data, header) => request('GET', path, data, header),
  post: (path, data, header) => request('POST', path, data, header)
}
