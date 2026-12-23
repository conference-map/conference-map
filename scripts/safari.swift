// Picture a page with Safari's engine, the WebKit that comes with macOS. Prints errors and warnings of
// the page. Chrome alone is not enough: Safari has drawn fonts and thin lines differently before.
//
//   swiftc -O -o /tmp/safari scripts/safari.swift
//   /tmp/safari http://localhost:8766/cs/ /tmp/shot.png 1440 860 4 ["script to run before the picture"]
//
// usage: safari <url> <out.png> <width> <height> <seconds to wait> [script]
import AppKit
import WebKit

let a = CommandLine.arguments
let size = NSSize(width: Double(a[3])!, height: Double(a[4])!), wait = Double(a[5])!, js = a.count > 6 ? a[6] : ""
final class D: NSObject, WKNavigationDelegate, WKScriptMessageHandler {
  func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage) { print("  page:", m.body) }
}
let app = NSApplication.shared; app.setActivationPolicy(.prohibited)
let d = D(), conf = WKWebViewConfiguration()
conf.websiteDataStore = .nonPersistent()
conf.userContentController.add(d, name: "log")
conf.userContentController.addUserScript(WKUserScript(source: "addEventListener('error',e=>webkit.messageHandlers.log.postMessage('ERROR '+e.message+' '+e.filename+':'+e.lineno));addEventListener('unhandledrejection',e=>webkit.messageHandlers.log.postMessage('REJECTED '+(e.reason&&e.reason.stack||e.reason)));for(const k of ['error','warn']){const o=console[k];console[k]=(...x)=>{webkit.messageHandlers.log.postMessage(k+' '+x.map(v=>v&&v.stack||String(v)).join(' ').slice(0,400));o(...x)}}", injectionTime: .atDocumentStart, forMainFrameOnly: true))
let web = WKWebView(frame: NSRect(origin: .zero, size: size), configuration: conf)
web.navigationDelegate = d
let win = NSWindow(contentRect: NSRect(x: 0, y: 0, width: size.width, height: size.height), styleMask: [.borderless], backing: .buffered, defer: false)
if web.responds(to: Selector(("_setWindowOcclusionDetectionEnabled:"))) { web.setValue(false, forKey: "windowOcclusionDetectionEnabled") }
win.contentView = web; win.alphaValue = 0.004; win.ignoresMouseEvents = true; win.level = .init(rawValue: -2000); win.orderBack(nil)
web.load(URLRequest(url: URL(string: a[1])!))
func snap() {
  web.evaluateJavaScript("[document.readyState, !document.getElementById('loading'), document.visibilityState, navigator.userAgent.slice(-40)].join(' | ')") { r, _ in print("  state:", r ?? "?") }
  let c = WKSnapshotConfiguration(); c.afterScreenUpdates = true
  web.takeSnapshot(with: c) { img, err in
    if let img, let t = img.tiffRepresentation, let b = NSBitmapImageRep(data: t) { try? b.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: a[2])); print("ok", a[2]) } else { print("no picture", err ?? "") }
    exit(0)
  }
}
DispatchQueue.main.asyncAfter(deadline: .now() + wait) {
  if js.isEmpty { snap() } else { web.evaluateJavaScript(js) { r, e in if let r { print("  js ->", r) }; if let e { print("  js error", e) }; DispatchQueue.main.asyncAfter(deadline: .now() + 2.4) { snap() } } }
}
DispatchQueue.main.asyncAfter(deadline: .now() + 40) { print("timeout"); exit(1) }
app.run()
