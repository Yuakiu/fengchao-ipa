// 丰巢登录 sign 明文抓取脚本（Frida）
// 用途：登录 sign = RSA公钥加密(明文)。此脚本 hook RSA 加密入口，直接打印加密前的明文。
// 用法：frida -U -f com.fcbox.hiveconsumer -l frida_capture_sign.js
// 操作：App 里走一遍短信登录（发码→输码→登录），脚本会打印每次 RSA 加密的明文。

// ---- 1. Hook SecKeyEncrypt（底层 RSA 加密，明文在这里）----
function hookSecKeyEncrypt() {
  var SecKeyEncrypt = Module.findExportByName('Security', 'SecKeyEncrypt');
  if (!SecKeyEncrypt) { console.log('[!] 找不到 SecKeyEncrypt'); return; }
  Interceptor.attach(SecKeyEncrypt, {
    onEnter: function (args) {
      // SecKeyEncrypt(key, padding, plainText, plainTextLen, cipherText, cipherTextLen)
      var plainPtr = args[2];
      var plainLen = args[3].toInt32();
      if (plainLen > 0 && plainLen < 512) {
        var bytes = Memory.readByteArray(plainPtr, plainLen);
        var arr = new Uint8Array(bytes);
        var utf8 = '';
        for (var i = 0; i < arr.length; i++) {
          var c = arr[i];
          utf8 += (c >= 32 && c < 127) ? String.fromCharCode(c) : '.';
        }
        var hex = '';
        for (var j = 0; j < arr.length; j++) hex += ('0' + arr[j].toString(16)).slice(-2);
        console.log('\n[SecKeyEncrypt] 明文长度=' + plainLen);
        console.log('[明文 UTF-8] ' + utf8);
        console.log('[明文 HEX  ] ' + hex);
      }
    }
  });
}

// ---- 2. Hook FCRSAKit 的 encryptData/encryptString 方法（上层，含公钥上下文）----
function hookFCRSA() {
  var FCRSA = ObjC.classes.FCRSA;
  if (!FCRSA) { console.log('[!] 找不到 FCRSA 类'); return; }
  var methods = [
    '- encryptData:withKeyRef:isSign:error:',
    '- encryptData:withKeyRef:isSign:',
    '- encryptString:publicKey:',
    '- encryptData:publicKey:',
    '- encryptString:withKey:'
  ];
  methods.forEach(function (sel) {
    var m = FCRSA[sel];
    if (!m) return;
    Interceptor.attach(m.implementation, {
      onEnter: function (args) {
        console.log('\n[FCRSA] ' + sel);
        // args[2] 是第一个参数（self 是 args[0], _cmd 是 args[1]）
        var obj = args[2];
        try {
          var o = new ObjC.Object(obj);
          if (o.$className === 'NSString' || o.$className === '__NSCFString') {
            console.log('  明文: ' + o.toString());
          } else if (o.$className === 'NSData' || o.$className === '__NSCFData') {
            console.log('  明文(NSData): ' + o.bytes().readUtf8String(o.length()));
          }
        } catch (e) {}
      }
    });
  });
}

// ---- 3. Hook 响应模型解析（看 requestCode/opCode 赋值）----
function hookModels() {
  ['SecureCheckMobileResponseModel', 'SecureSendSMSCodeResponseModel', 'SecureVerifySMSCodeModel'].forEach(function (cls) {
    var c = ObjC.classes[cls];
    if (!c) return;
    console.log('[+] 找到模型类: ' + cls);
  });
}

hookSecKeyEncrypt();
hookFCRSA();
console.log('[READY] sign 明文抓取已就绪，请在 App 里走一遍短信登录');
