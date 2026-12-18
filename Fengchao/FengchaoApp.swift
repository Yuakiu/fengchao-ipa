import SwiftUI
import WebKit
import AVFoundation

@main
struct FengchaoApp: App {
    var body: some Scene {
        WindowGroup { ContentView().ignoresSafeArea(.container, edges: .bottom) }
    }
}

struct ContentView: UIViewRepresentable {
    func makeCoordinator() -> Coordinator { Coordinator() }
    func makeUIView(context: Context) -> WKWebView {
        let config = WKWebViewConfiguration()
        config.setURLSchemeHandler(LocalSchemeHandler(), forURLScheme: "app")
        config.userContentController.add(context.coordinator, name: "nativeRequest")
        config.userContentController.add(context.coordinator, name: "nativeScan")
        let webView = WKWebView(frame: .zero, configuration: config)
        context.coordinator.webView = webView
        webView.scrollView.bounces = false
        // ES module scripts are blocked under file:// (CORS), serve via custom scheme
        webView.load(URLRequest(url: URL(string: "app://local/index.html")!))
        return webView
    }
    func updateUIView(_ uiView: WKWebView, context: Context) {}

    final class Coordinator: NSObject, WKScriptMessageHandler {
        weak var webView: WKWebView?

        func userContentController(_ ucc: WKUserContentController, didReceive message: WKScriptMessage) {
            if message.name == "nativeScan" { presentScanner(); return }
            guard message.name == "nativeRequest",
                  let body = message.body as? [String: Any],
                  let id = body["id"] as? String,
                  let urlString = body["url"] as? String,
                  var components = URLComponents(string: urlString) else { return }
            let method = (body["method"] as? String ?? "GET").uppercased()
            let data = body["data"] as? [String: Any] ?? [:]
            let header = body["header"] as? [String: String] ?? [:]
            if method == "GET", !data.isEmpty {
                components.queryItems = data.map { URLQueryItem(name: $0.key, value: "\($0.value)") }
            }
            guard let url = components.url else { return }
            var request = URLRequest(url: url)
            request.httpMethod = method
            for (k, v) in header { request.setValue(v, forHTTPHeaderField: k) }
            if method != "GET" {
                if let raw = data["_raw"] as? String {
                    request.httpBody = raw.data(using: .utf8)
                } else if true {
                let ct = header["Content-Type"] ?? ""
                if ct.contains("json") {
                    request.httpBody = try? JSONSerialization.data(withJSONObject: data)
                } else {
                    let form = data.map { "\($0.key)=\("\($0.value)".addingPercentEncoding(withAllowedCharacters: .alphanumerics) ?? "")" }
                        .joined(separator: "&")
                    request.httpBody = form.data(using: .utf8)
                }
                }
            }
            URLSession.shared.dataTask(with: request) { [weak self] respData, response, error in
                var payload: [String: Any] = [:]
                if let error = error {
                    payload["error"] = error.localizedDescription
                } else {
                    let http = response as? HTTPURLResponse
                    payload["statusCode"] = http?.statusCode ?? 0
                    var headers: [String: String] = [:]
                    http?.allHeaderFields.forEach { headers["\($0.key)"] = "\($0.value)" }
                    payload["header"] = headers
                    if let respData = respData,
                       let obj = try? JSONSerialization.jsonObject(with: respData) {
                        payload["data"] = obj
                    } else if let respData = respData {
                        payload["data"] = String(data: respData, encoding: .utf8) ?? ""
                    }
                }
                guard let json = try? JSONSerialization.data(withJSONObject: payload),
                      let jsonString = String(data: json, encoding: .utf8) else { return }
                DispatchQueue.main.async {
                    self?.webView?.evaluateJavaScript(
                        "window.__nativeCallbacks && window.__nativeCallbacks['\(id)'] && window.__nativeCallbacks['\(id)'](\(jsonString))")
                }
            }.resume()
        }

        func presentScanner() {
            guard let root = UIApplication.shared.connectedScenes
                .compactMap({ ($0 as? UIWindowScene)?.keyWindow?.rootViewController }).first else { return }
            let scanner = ScannerViewController { [weak self] result in
                let escaped = (result ?? "").replacingOccurrences(of: "\\", with: "\\\\")
                    .replacingOccurrences(of: "'", with: "\\'")
                self?.webView?.evaluateJavaScript(
                    "window.__nativeScanCallback && window.__nativeScanCallback('\(escaped)')")
            }
            root.present(scanner, animated: true)
        }
    }
}

final class ScannerViewController: UIViewController, AVCaptureMetadataOutputObjectsDelegate {
    private let completion: (String?) -> Void
    private var session: AVCaptureSession?
    init(completion: @escaping (String?) -> Void) {
        self.completion = completion
        super.init(nibName: nil, bundle: nil)
        modalPresentationStyle = .fullScreen
    }
    required init?(coder: NSCoder) { fatalError() }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .black
        let session = AVCaptureSession()
        self.session = session
        guard let device = AVCaptureDevice.default(for: .video),
              let input = try? AVCaptureDeviceInput(device: device),
              session.canAddInput(input) else { dismiss(animated: true); completion(nil); return }
        session.addInput(input)
        let output = AVCaptureMetadataOutput()
        guard session.canAddOutput(output) else { dismiss(animated: true); completion(nil); return }
        session.addOutput(output)
        output.setMetadataObjectsDelegate(self, queue: .main)
        output.metadataObjectTypes = [.qr, .ean13, .ean8, .code128, .code39]
        let preview = AVCaptureVideoPreviewLayer(session: session)
        preview.videoGravity = .resizeAspectFill
        preview.frame = view.bounds
        view.layer.addSublayer(preview)
        let cancel = UIButton(type: .system)
        cancel.setTitle("取消", for: .normal)
        cancel.setTitleColor(.white, for: .normal)
        cancel.titleLabel?.font = .systemFont(ofSize: 18)
        cancel.frame = CGRect(x: 20, y: 60, width: 70, height: 44)
        cancel.addTarget(self, action: #selector(cancelTapped), for: .touchUpInside)
        view.addSubview(cancel)
        DispatchQueue.global(qos: .userInitiated).async { session.startRunning() }
    }

    @objc func cancelTapped() {
        session?.stopRunning()
        dismiss(animated: true) { self.completion(nil) }
    }

    func metadataOutput(_ output: AVCaptureMetadataOutput,
                        didOutput metadataObjects: [AVMetadataObject],
                        from connection: AVCaptureConnection) {
        guard let obj = metadataObjects.first as? AVMetadataMachineReadableCodeObject,
              let value = obj.stringValue else { return }
        session?.stopRunning()
        dismiss(animated: true) { self.completion(value) }
    }
}


final class LocalSchemeHandler: NSObject, WKURLSchemeHandler {
    func webView(_ webView: WKWebView, start task: WKURLSchemeTask) {
        guard let url = task.request.url else { task.didFailWithError(URLError(.badURL)); return }
        var path = url.path
        if path.isEmpty || path == "/" { path = "/index.html" }
        let resource = "www" + path
        guard let fileURL = Bundle.main.url(forResource: resource, withExtension: nil),
              let data = try? Data(contentsOf: fileURL) else {
            task.didFailWithError(URLError(.fileDoesNotExist)); return
        }
        let mime: String
        switch (path as NSString).pathExtension.lowercased() {
        case "html": mime = "text/html"
        case "js", "mjs": mime = "text/javascript"
        case "css": mime = "text/css"
        case "json": mime = "application/json"
        case "png": mime = "image/png"
        case "jpg", "jpeg": mime = "image/jpeg"
        case "svg": mime = "image/svg+xml"
        case "woff2": mime = "font/woff2"
        case "woff": mime = "font/woff"
        case "ttf": mime = "font/ttf"
        default: mime = "application/octet-stream"
        }
        let response = HTTPURLResponse(url: url, statusCode: 200, httpVersion: "HTTP/1.1",
                                       headerFields: ["Content-Type": mime,
                                                      "Access-Control-Allow-Origin": "*"])!
        task.didReceive(response)
        task.didReceive(data)
        task.didFinish()
    }
    func webView(_ webView: WKWebView, stop task: WKURLSchemeTask) {}
}
