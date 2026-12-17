// 丰巢 App 登录端点抓取脚本（Frida）
// 用法: frida -U -f com.fcbox.hiveconsumer -l frida_capture_login.js
// 目标: 抓取短信登录发码/验码的真实端点 + 请求/响应 + fcToken
//
// 原理: 登录端点在原生 Swift 动态构造，静态逆向拿不到明文，
//       运行时 hook URLSession/Alamofire 层直接拿最终 URL。

// ---- 1. Hook NSURLSession 请求（覆盖 Alamofire/Moya 全链路）----
function hookNSURLSession() {
  var NSURLSession = ObjC.classes.NSURLSession;
  // dataTaskWithRequest
  var methods = [
    '- dataTaskWithRequest:completionHandler:',
    '- dataTaskWithRequest:',
    '- downloadTaskWithRequest:completionHandler:',
    '- uploadTaskWithRequest:fromData:completionHandler:'
  ];
  methods.forEach(function (sel) {
    try {
      var orig = NSURLSession[sel];
      Interceptor.attach(orig.implementation, {
        onEnter: function (args) {
          var req = new ObjC.Object(args[2]);
          var url = req.URL().absoluteString().toString();
          var method = req.HTTPMethod().toString();
          var body = req.HTTPBody();
          var bodyStr = body ? new ObjC.Object(body).toString() : '';
          var headers = req.allHTTPHeaderFields().toString();
          // 只打印业务相关请求
          if (/fcbox|myqcloud|qcloud/.test(url)) {
            send({
              tag: 'REQ',
              method: method,
              url: url,
              headers: headers,
              body: bodyStr.substring(0, 1000)
            });
          }
        }
      });
    } catch (e) {}
  });

  // Hook NSURLConnection 老接口（兜底）
  try {
    var conn = ObjC.classes.NSURLConnection;
    Interceptor.attach(conn['- initWithRequest:delegate:'].implementation, {
      onEnter: function (args) {
        var req = new ObjC.Object(args[2]);
        var url = req.URL().absoluteString().toString();
        if (/fcbox/.test(url)) {
          send({ tag: 'REQ(conn)', url: url });
        }
      }
    });
  } catch (e) {}
}

// ---- 2. Hook 响应头（抓 Authorization = fcToken）----
function hookResponse() {
  try {
    var NSHTTPURLResponse = ObjC.classes.NSHTTPURLResponse;
    // 通过 hook NSURLSession 的 data task delegate 太复杂，改用直接 hook
    // completionHandler 捕获 response
  } catch (e) {}
}

// ---- 3. Hook Keychain 读取（fcToken 存储点）----
function hookKeychain() {
  try {
    // fcToken 存 uni Storage（实际是 NSUserDefaults 或文件），非 Keychain
    // 直接 hook NSUserDefaults
    var NSUserDefaults = ObjC.classes.NSUserDefaults;
    var orig = NSUserDefaults['- objectForKey:'];
    Interceptor.attach(orig.implementation, {
      onEnter: function (args) {
        var key = new ObjC.Object(args[2]).toString();
        if (/fcToken|apiNo|userAgent|fcUserInfo/.test(key)) {
          this.key = key;
        }
      },
      onLeave: function (retval) {
        if (this.key && retval && !retval.isNull()) {
          var val = new ObjC.Object(retval).toString();
          send({ tag: 'STORAGE_READ', key: this.key, value: val.substring(0, 200) });
        }
      }
    });
  } catch (e) {}
}

// ---- 4. Hook 登录成功原生事件 fcUniLoginToken ----
function hookLoginEvent() {
  try {
    // sendNativeEvent 是 uni-app 桥，Swift 侧可能调用某 OC 方法
    // 搜索含 fcUniLoginToken 的调用
    var classes = ['DCUniMPInstance', 'WXSDKInstance', 'DCUniBasePlugin'];
    classes.forEach(function (cn) {
      var cls = ObjC.classes[cn];
      if (!cls) return;
      var methods = cls.$ownMethods || [];
      methods.forEach(function (m) {
        try {
          var impl = cls[m];
          Interceptor.attach(impl.implementation, {
            onEnter: function (args) {
              for (var i = 2; i < 6; i++) {
                try {
                  var o = new ObjC.Object(args[i]);
                  var s = o.toString();
                  if (s && s.indexOf('fcUniLoginToken') !== -1) {
                    send({ tag: 'LOGIN_EVENT', arg: s.substring(0, 500) });
                  }
                } catch (e) {}
              }
            }
          });
        } catch (e) {}
      });
    });
  } catch (e) {}
}

// ---- 5. Hook FCRSA 加密（看登录参数是否 RSA 加密）----
function hookRSA() {
  var syms = ['SecKeyEncrypt'];
  syms.forEach(function (s) {
    var p = Module.findExportByName('Security', s);
    if (p) {
      Interceptor.attach(p, {
        onEnter: function (args) {
          send({ tag: 'RSA_ENCRYPT', plainLen: args[2].toInt32() });
        }
      });
    }
  });
}

hookNSURLSession();
hookKeychain();
hookLoginEvent();
hookRSA();
send({ tag: 'READY', msg: '丰巢登录端点抓取已就绪，开始操作 App 登录流程' });
