import CoreGraphics
import CoreText
import Foundation
import ImageIO

let W = 1920
let H = 1080
let space = CGColorSpace(name: CGColorSpace.sRGB)!
let raw = CGImageAlphaInfo.noneSkipFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue
let ctx = CGContext(
  data: nil, width: W, height: H, bitsPerComponent: 8, bytesPerRow: W * 4, space: space,
  bitmapInfo: raw)!
let dim = CGRect(x: 0, y: 0, width: 1920, height: 1080)
let buffer = ctx.data!
let cyan = 0x25d9fa
let rose = 0xff2878
let white = 0xf6fcff
let navy = 0x070d16
func clamp(_ x: Double) -> Double { max(0, min(1, x)) }
func ease(_ x: Double) -> Double {
  let s = clamp(x)
  return s * s * (3 - 2 * s)
}
func emit(_ start: Double, _ end: Double, _ x: Double) -> Double {
  ease((x - start) / (end - start))
}
func tint(_ col: Int, _ alpha: Double = 1) -> CGColor {
  CGColor(
    red: Double((col >> 16) & 255) / 255, green: Double((col >> 8) & 255) / 255,
    blue: Double(col & 255) / 255, alpha: alpha)
}
func rect(_ x: Double, _ top: Double, _ w: Double, _ h: Double) -> CGRect {
  CGRect(x: x, y: 1080 - top - h, width: w, height: h)
}
func box(_ x: Double, _ top: Double, _ w: Double, _ h: Double, _ col: Int, _ a: Double = 1) {
  ctx.setFillColor(tint(col, a))
  ctx.fill(rect(x, top, w, h))
}
func draw(_ img: CGImage, _ x: Double, _ y: Double, _ w: Double, _ h: Double) {
  ctx.draw(img, in: rect(x, y, w, h))
}
func shade(_ x: Double, _ y: Double, _ u: Double, _ v: Double, _ col: Int, _ a: Double, _ b: Double)
{
  let g = CGGradient(
    colorsSpace: space, colors: [tint(col, a), tint(col, b)] as CFArray, locations: [0, 1])!
  ctx.drawLinearGradient(
    g, start: CGPoint(x: x, y: 1080 - y), end: CGPoint(x: u, y: 1080 - v),
    options: [.drawsBeforeStartLocation, .drawsAfterEndLocation])
}
func line(
  _ x: Double, _ y: Double, _ u: Double, _ v: Double, _ w: Double, _ col: Int, _ a: Double = 1
) {
  ctx.setStrokeColor(tint(col, a))
  ctx.setLineWidth(w)
  ctx.move(to: CGPoint(x: x, y: 1080 - y))
  ctx.addLine(to: CGPoint(x: u, y: 1080 - v))
  ctx.strokePath()
}
let heavy = "AvenirNext-HeavyItalic"
let mono = "Menlo-Bold"
var lines = [String: CTLine]()
func text(
  _ s: String, _ x: Double, _ base: Double, _ pt: Double, _ col: Int, _ family: String = heavy,
  _ space: Double = 0, _ center: Bool = false
) {
  let key = "\(s)/\(pt)/\(family)/\(col)/\(space)"
  if lines[key] == nil {
    let font = CTFontCreateWithName(family as CFString, pt, nil)
    let attrs =
      [
        kCTFontAttributeName: font, kCTForegroundColorAttributeName: tint(col),
        kCTKernAttributeName: space,
      ] as CFDictionary
    let a = CFAttributedStringCreate(nil, s as CFString, attrs)!
    lines[key] = CTLineCreateWithAttributedString(a)
  }
  let l = lines[key]!
  let dx = center ? CTLineGetTypographicBounds(l, nil, nil, nil) / 2 : 0
  ctx.textMatrix = .identity
  ctx.textPosition = CGPoint(x: x - dx, y: 1080 - base)
  CTLineDraw(l, ctx)
}
func image(_ path: String) -> CGImage {
  let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil)!
  return CGImageSourceCreateImageAtIndex(
    src, 0, [kCGImageSourceShouldCacheImmediately: true] as CFDictionary)!
}
// Render at native playback resolution. 1440p stills provide the crop margin.
let root = "build/trailer/"
let brand = image("client/brand/patchpanel-logo.png")
var photos = [String: CGImage]()

func crop(_ frame: CGImage, _ z: Double, _ x: Double = 0.5, _ y: Double = 0.5) {
  draw(frame, 1920 * (1 - z) * x, 1080 * (1 - z) * y, 1920 * z, 1080 * z)
}
func still(_ name: String, _ z: Double = 1, _ x: Double = 0.5, _ y: Double = 0.5) {
  if photos[name] == nil { photos[name] = image(root + name + ".png") }
  crop(photos[name]!, z, x, y)
}
func take(_ name: String, _ f: Int, _ zoom: Double = 1, _ x: Double = 0.5, _ y: Double = 0.5) {
  let frame = String(format: "%03d.jpg", min(83, max(0, f)))
  crop(image(root + name + "/" + frame), zoom, x, y)
}
func path(_ pts: [(Double, Double)]) {
  for (i, p) in pts.enumerated() {
    let v = CGPoint(x: p.0, y: 1080 - p.1)
    if i == 0 { ctx.move(to: v) } else { ctx.addLine(to: v) }
  }
}
func polygon(_ pts: [(Double, Double)], _ col: Int, _ a: Double = 1) {
  path(pts)
  ctx.closePath()
  ctx.setFillColor(tint(col, a))
  ctx.fillPath()
}
func glow(_ x: Double, _ y: Double, _ r: Double, _ col: Int, _ strength: Double) {
  let g = CGGradient(
    colorsSpace: space, colors: [tint(col, strength), tint(col, 0)] as CFArray, locations: [0, 1])!
  let pt = CGPoint(x: x, y: 1080 - y)
  ctx.drawRadialGradient(
    g, startCenter: pt, startRadius: 0, endCenter: pt, endRadius: r, options: [])
}
func sparks(_ t: Double, _ col: Int, _ strength: Double) {
  for j in 1...58 {
    let n = Double(j)
    let x = (n * 317.3 + t * (30 + Double(j % 7) * 24)).truncatingRemainder(dividingBy: 2090) - 65
    let y = abs(sin(n * 9.137)) * 1100
    let a = strength * (0.6 + 0.4 * sin(t * 4 + n))
    line(x, y, x + 2 + Double(j % 6) * 1.5, y, 1 + Double(j % 3), col, a)
  }
}
// Parallel traces with one packet moving across each length.
func trace(
  _ x: Double, _ y: Double, _ width: Double, _ offset: Double, _ u: Double, _ col: Int,
  _ alpha: Double
) {
  func at(_ f: Double) -> (Double, Double) {
    (x + width * f, y + offset * clamp((f - 0.44) / 0.12))
  }
  let pts = [at(0), at(0.44), at(0.56), at(1)]
  path(pts)
  ctx.setLineWidth(2)
  ctx.setStrokeColor(tint(col, 0.31 * alpha))
  ctx.strokePath()
  for i in 0..<18 {
    let head = u - Double(i) * 0.004
    if head < 0 || head > 1 { continue }
    let a = at(head)
    let b = at(head - 0.004)
    line(a.0, a.1, b.0, b.1, 4, col, alpha * (1 - Double(i) / 18))
  }
  if u > 0 && u < 1 {
    let pt = at(u)
    glow(pt.0, pt.1, 36, col, 0.56 * alpha)
    box(pt.0 - 4, pt.1 - 2, 9, 4, white, alpha)
  }
}
func circuits(_ t: Double, _ col: Int, _ right: Bool, _ a: Double) {
  let dir = right ? -1.0 : 1.0
  for j in 0...6 {
    let n = Double(j)
    let y = right ? 837 - n * 18 : 231 + n * 18
    let p = (t * 0.86 + n * 0.113).truncatingRemainder(dividingBy: 1.55)
    trace(right ? 1940 : -20, y, dir * (1010 + n * 116), -dir * 132, p, col, a)
  }
}
func caption(
  _ s: String, _ sub: String, _ elapsed: Double, _ left: Double, _ color: Int, _ size: Double = 102
) {
  let a = emit(0, 0.30, elapsed) * emit(0, 0.20, left)
  shade(0, 610, 0, 1080, navy, 0, 0.96 * a)
  ctx.saveGState()
  ctx.setAlpha(a)
  let off = (1 - a) * 95
  let x = 101 - off
  box(x, 816, 51 + 32 * emit(0, 0.9, elapsed), 5, color)
  text(sub, x + 103, 827, 23, color, mono, 4)
  text(s, x - 5, 951 + off * 0.4, size, white, heavy, -3)
  ctx.restoreGState()
}
func badge(_ x: Double, _ y: Double, _ progress: Double, _ col: Int) {
  ctx.saveGState()
  ctx.translateBy(x: x, y: 1080 - y)
  ctx.scaleBy(x: progress, y: progress)
  ctx.translateBy(x: -960, y: -540)
  let outline = [
    (877.0, 500.0), (916, 500), (916, 471), (1004, 471), (1004, 500), (1043, 500), (1043, 607),
    (877, 607), (877, 500),
  ]
  path(outline)
  ctx.setStrokeColor(tint(col))
  ctx.setLineWidth(8)
  ctx.strokePath()
  for j in 0...7 { box(901 + Double(j) * 16, 566, 7, 23, white) }
  ctx.restoreGState()
}
func team(_ red: Bool, _ t: Double, _ duration: Double) {
  let c = red ? rose : cyan
  box(0, 0, 1920, 1080, navy)
  let q = emit(0, 0.32, t) * emit(0, 0.22, duration - t)
  let p = t / duration
  glow(960 + 150 * p, 548, 800, c, 0.117)
  sparks(t, c, 0.43)
  circuits(t, c, false, 0.68)
  circuits(t, c, true, 0.68)
  ctx.saveGState()
  ctx.setAlpha(q)
  let z = 1.10 - 0.10 * q + 0.024 * p
  ctx.translateBy(x: 960 * (1 - z), y: 540 * (1 - z))
  ctx.scaleBy(x: z, y: z)
  badge(960, 310, max(0.001, 0.48 * q), c)
  text(red ? "RED TEAM" : "BLUE TEAM", 960, 443, 37, c, mono, 10, true)
  let name = red ? "PHANTOM" : "SENTINEL"
  let shift = 108 * (1 - q)
  for i in 0...2 {
    ctx.saveGState()
    ctx.clip(to: rect(0, 454 + Double(i) * 75, 1920, 75))
    text(name, 960 + (i == 1 ? -shift : shift), 658, 234, white, heavy, -10, true)
    ctx.restoreGState()
  }
  text(
    red ? "BRING THE SEAL HOME" : "KEEP THE NETWORK ALIVE", 960, 770 + shift, 35, c, mono, 5, true)
  ctx.restoreGState()
}
func split(_ t: Double) {
  let q = emit(0, 0.52, t)
  let x = 1950 - 1020 * q + 52 * t
  take("office", Int(t * 30), 1.08)
  ctx.saveGState()
  path([(x + 157, 0), (1920, 0), (1920, 1080), (x - 157, 1080)])
  ctx.closePath()
  ctx.clip()
  take("gallery", Int(t * 30), 1.08)
  box(0, 0, 1920, 1080, rose, 0.105)
  ctx.restoreGState()
  shade(0, 645, 0, 1080, navy, 0, 0.96 * q)
  line(x + 157, 0, x - 157, 1080, 9, cyan)
  line(x + 164, 0, x - 150, 1080, 7, rose)
  ctx.saveGState()
  ctx.setAlpha(q)
  text("SENTINEL", 459, 925, 115, cyan, heavy, -5, true)
  text("PHANTOM", 1425, 925, 115, rose, heavy, -5, true)
  ctx.restoreGState()
}
func logo(_ t: Double) {
  box(0, 0, 1920, 1080, navy)
  circuits(t, cyan, false, 0.47)
  circuits(t, rose, true, 0.47)
  let q = emit(0.0, 0.43, t)
  ctx.saveGState()
  let w = 1520.0 + 180 * (1 - q) + 33 * emit(0.5, 3.8, t)
  ctx.setBlendMode(.lighten)
  ctx.clip(to: rect(0, 220, 1920 * emit(0, 0.63, t), 570))
  draw(brand, (1920 - w) * 0.5, 496 - w / 6, w, w / 3)
  ctx.restoreGState()
  let a = emit(0.38, 1.12, t)
  ctx.saveGState()
  ctx.setAlpha(a)
  text(alternate ? "PLAY NOW ON GITHUB" : "CHOOSE YOUR SHIFT", 960, 834 - 30 * a, 37, white, mono, 9, true)
  ctx.restoreGState()
  if alternate {
    text("github.com/0xBrdn/PatchPanel",960,899,37,cyan,mono,1,true)
  }
  box(0, 0, 1920, 1080, navy, emit(3.55, 4, t))
}
// Wipes stay on the beat. A packet crosses the edit in ten frames.
func wipe(_ d: Double, _ c: Int) {
  if abs(d) > 0.20 { return }
  let x = -410 + 2740 * emit(-0.2, 0.2, d)
  func stripe(_ dx: Double, _ w: Double, _ color: Int, _ a: Double) {
    let v = x + dx
    polygon([(v + 145, 0), (v + w + 145, 0), (v + w - 145, 1080), (v - 145, 1080)], color, a)
  }
  stripe(-170, 340, navy, 0.98)
  stripe(-204, 15, c, 0.95)
  stripe(-260, 29, c, 0.32)
  stripe(168, 4, white, 0.8)
  stripe(177, 64, c, 0.97)
}
// Separate title lane keeps typed output visible in the upper part of the console.
func prompt(_ label: String, _ command: String, _ t: Double, _ timeLeft: Double, _ col: Int) {
  let a = emit(0, 0.22, t) * emit(0, 0.19, timeLeft)
  let n = Int(emit(0.13, 1.10, t) * Double(command.count))
  shade(0, 622, 0, 1080, navy, 0, 0.99 * a)
  ctx.saveGState()
  ctx.setAlpha(a)
  let x = 111.0
  text(label, x, 853, 24, col, mono, 4)
  text("›", x, 962, 82, col, mono)
  text(String(command.prefix(n)), x + 76, 962, 78, white, mono)
  if n < command.count || Int(t * 4) % 2 == 0 {
    box(x + 85 + Double(n) * 47, 899, 9, 73, col)
  }
  ctx.restoreGState()
}
// Keep the full console at native aspect. Mask the simulation clock during time compression.
func station(_ t: Double, _ c: Int, _ z: Double, _ render: () -> Void) {
  box(0, 0, 1920, 1080, navy)
  circuits(t, c, false, 0.5)
  circuits(t, c, true, 0.5)
  let w = 1920 * z
  let h = 1080 * z
  let x = (1920 - w) * 0.5
  let y = (1080 - h) * 0.5 - 32
  ctx.saveGState()
  ctx.translateBy(x: x, y: 1080 - y - h)
  ctx.scaleBy(x: z, y: z)
  ctx.clip(to: rect(0, 69, 1920, 1011))
  render()
  ctx.restoreGState()
  box(x, y + z * 69, w, 2, c, 0.55)
  box(x, y + h, w, 2, c, 0.32)
}
func success(_ name: String, _ t: Double, _ length: Double, _ col: Int, _ title: String) {
  still(name, 1.08 + 0.19 * emit(0, length, t), 0.50, 0.15)
  shade(0, 300, 0, 810, navy, 0, 0.95)
  sparks(t, col, 0.31)
  let a = emit(0, 0.26, t)
  let q = emit(0, 0.65, t)
  ctx.saveGState()
  ctx.setAlpha(a)
  text(title, 960, 677 + (1 - a) * 55, 117, col, heavy, -4, true)
  trace(480, 754, 960, 0, q, col, a)
  ctx.restoreGState()
}
// After Hours uses a continuous mission clock and a schematic of the R06 route.
// The graphics are editorial inserts, separate from the captured game interface.
func opening(_ f: Int, _ t: Double) {
  let amber = 0xff794d
  if f < 60 {
    take("office", f + 12, 1 + 0.11 * t, 0.7)
  } else if f < 90 {
    take("plant", f - 39, 1.12)
  } else {
    take("gallery", f - 85, 1.08)
  }
  shade(0, 0, 1510, 0, navy, 0.98, 0.04)
  text("B06   /   LAST LINE", 106, 215, 32, amber, mono, 5)
  let clock = String(format: "00:%02d.%02d", (450-f)/30, ((450-f)%30)*100/30)
  text(clock, 90, 445, 178, white, mono, -10)
  for i in 0..<60 {
    let high = i % 5 == 0
    box(106 + Double(i) * 13.5, 490, 7, high ? 37 : 21, i < Int(60 - t*4) ? amber : white, i < Int(60-t*4) ? 1 : 0.2)
  }
  let y = 665 + 38 * (1 - emit(0, 0.25, t))
  text("15 SECONDS", 95, y, 104, white, heavy, -3)
  text("OF TOTAL OUTAGE.", 95, y + 108, 104, white, heavy, -3)
  ctx.saveGState()
  ctx.setAlpha(emit(1.65, 1.86, t))
  text("SHIFT OVER.", 95, 916, 114, amber, heavy, -3)
  ctx.restoreGState()
}

func routeCard(_ t: Double) {
  box(0, 0, 1920, 1080, navy)
  glow(1320, 540, 860, rose, 0.15)
  circuits(t, rose, true, 0.36)
  sparks(t, rose, 0.45)
  text("R06   /   MIDNIGHT PROTOCOL", 114, 195, 36, rose, mono, 5)
  text("TWO RELAYS.", 106, 362, 135, white, heavy, -5)
  text("ONE WAY OUT.", 106, 502, 135, white, heavy, -5)
  let labels = ["PASS", "PUMPS", "DISPATCH", "SEAL", "EXTRACT"]
  let floors = ["G", "B1", "L1", "L1", "G"]
  for i in 0..<5 {
    let x = 225 + Double(i)*365
    let u = (t - 0.16) / 0.53 - Double(i)
    let c = i == 4 ? cyan : rose
    if i < 4 { trace(x + 24, 736, 317, 0, clamp(u), rose, 1) }
    let a = 0.46 + 0.54 * emit(-0.15, 0.04, u)
    text(floors[i], x, 667, 33, c, mono, 3, true)
    polygon([(x,710),(x+26,736),(x,762),(x-26,736)], c, a)
    if u < 0 { box(x-8,728,16,16,navy) }
    glow(x,736,100,c,0.6 * (1 - clamp(abs(u)*2)))
    text(labels[i],x,844,37,white,mono,2,true)
  }
}

func afterHours(_ f: Int) {
  let t = Double(f)/30
  ctx.setBlendMode(.normal)
  box(0,0,1920,1080,navy)
  switch f {
  case 0..<120:
    opening(f,t)
  case 120..<180:
    team(false,t-4,2)
  case 180..<240:
    take("plant",f-180,1.02 + 0.08*(t-6))
    caption("SAVE ALL THREE FLOORS.", "LAST LINE   /   COOLING PLANT", t-6,8-t,cyan,89)
  case 240..<300:
    station(t,cyan,0.90 + 0.09*emit(8,10,t)) { still("04-dispatch") }
    caption("WHICH ALERT IS REAL?", "SENTINEL   /   TRIAGE", t-8,10-t,cyan,90)
  case 300..<360:
    take("walk",f-288,1 + 0.15*emit(10,12,t),0.66)
    caption("TRACE THE CABLE.", "CLASSICS   /   SMALL OFFICE", t-10,12-t,cyan,88)
  case 360..<390:
    station(t,cyan,0.94 + 0.05*emit(12,13,t)) { still("02-link") }
  case 390..<465:
    station(t,cyan,0.98) { take("rack",f-381) }
    caption("BRING THE LINK UP.", "SW1   /   ACCESS PORT", t-13,15.5-t,cyan,84)
  case 465..<540:
    station(t,cyan,0.93 + 0.06*emit(15.5,18,t)) { still("05-restore") }
    prompt("FIRST SHIFT   /   RECOVERY", "soc restore desk-pc",t-15.5,18-t,cyan)
  case 540..<585:
    success("06-sentinel",t-18,1.5,cyan,"BACK ONLINE.")
  case 585..<645:
    team(true,t-19.5,2)
  case 645..<720:
    take("lift",f-640)
  case 720..<780:
    take("gallery",f-720,1.09 - 0.09*emit(24,26,t))
    caption("BEAT THE LOCKDOWN.", "PHANTOM   /   OPERATIONS GALLERY",t-24,26-t,rose,94)
  case 780..<870:
    routeCard(t-26)
  case 870..<930:
    station(t,rose,0.90 + 0.09*emit(29,31,t)) { still("09-seal") }
    prompt("VISITOR   /   DISPATCH","op collect",t-29,31-t,rose)
  case 930..<975:
    take("office",f-920,1.17 - 0.16*emit(31,32.5,t))
    caption("GET BACK TO RECEPTION.", "PHANTOM   /   EXTRACTION", t-31,32.5-t,rose,86)
  case 975..<1020:
    success("10-phantom",t-32.5,1.5,rose,"SEAL DELIVERED.")
  case 1020..<1080:
    split(t-34)
  default:
    logo(t-36)
  }
  for cut in [4.0,6,10,13,15.5,19.5,21.5,26,29,31,34,36] {
    wipe(t-cut,cut < 19.5 ? cyan : rose)
  }
}

let alternate = ProcessInfo.processInfo.environment["PATCHPANEL_CUT"] == "after-hours"

func compose(_ f: Int) {
  if alternate { afterHours(f); return }
  let t = Double(f) / 30
  ctx.setBlendMode(.normal)
  box(0, 0, 1920, 1080, navy)
  switch f {
  case 0..<81:
    take("office", f)
    box(0, 0, 1920, 1080, navy, 1 - emit(0, 0.28, t))
    caption("ONE TOWER.", "PATCHPANEL   /   GROUND FLOOR", t - 0.18, 2.7 - t, cyan, 115)
  case 81..<156:
    take("walk", f - 81, 1 + 0.048 * emit(2.7, 5.2, t))
    caption("A DEAD LINK.", "SMALL OFFICE   /   JACK J1", t - 2.7, 5.2 - t, cyan)
  case 156..<210:
    station(t, cyan, 0.89 + 0.10 * emit(5.2, 6.95, t)) { still("02-link") }
  case 210..<294:
    station(t, cyan, 0.99 - 0.04 * emit(7, 9.8, t)) { take("rack", f - 210) }
  case 294..<360:
    team(false, t - 9.8, 2.2)
  case 360..<438:
    take("plant", f - 360)
    caption("FIND THE FAULT.", "B1   /   COOLING PLANT", t - 12, 14.6 - t, cyan)
  case 438..<495:
    station(t, cyan, 0.89 + 0.10 * emit(14.6, 16.58, t)) { still("04-dispatch") }
  case 495..<564:
    station(t, cyan, 0.99 - 0.06 * emit(16.5, 18.9, t)) { still("05-restore") }
    prompt("SENTINEL   /   RECOVERY", "soc restore desk-pc", t - 16.5, 18.8 - t, cyan)
  case 564..<600:
    success("06-sentinel", t - 18.8, 1.2, cyan, "SERVICE RESTORED.")
  case 600..<660:
    team(true, t - 20, 2)
  case 660..<744:
    take("lift", f - 660)
  case 744..<825:
    take("gallery", f - 744)
    caption("REACH DISPATCH.", "L1   /   GALLERY", t - 24.8, 27.5 - t, rose)
  case 825..<900:
    station(t, rose, 0.91 + 0.08 * emit(27.5, 30.05, t)) { still("09-seal") }
    prompt("PHANTOM   /   SEALED ASSIGNMENT", "op collect", t - 27.5, 30 - t, rose)
  case 900..<960:
    station(t, rose, 0.99 - 0.08 * emit(30, 32, t)) { still("08b-skyline") }
    caption("GET BACK.", "RETURN TO RECEPTION", t - 30, 32 - t, rose)
  case 960..<1005:
    success("10-phantom", t - 32, 1.5, rose, "SEAL DELIVERED.")
  case 1005..<1080:
    split(t - 33.5)
    box(0, 0, 1920, 1080, navy, emit(35.58, 36, t))
  default:
    logo(t - 36)
  }
  for cut in [5.2, 9.8, 12.0, 16.5, 20.0, 22.0, 27.5, 30.0, 33.5] {
    wipe(t - cut, cut < 20 ? cyan : rose)
  }
}
ctx.interpolationQuality = .high
if CommandLine.arguments.count > 1 {
  for s in CommandLine.arguments.dropFirst() {
    compose(Int((Double(s)! * 30).rounded()))
    let url = URL(fileURLWithPath: root + "preview-" + s + ".png")
    let dst = CGImageDestinationCreateWithURL(url as CFURL, "public.png" as CFString, 1, nil)!
    CGImageDestinationAddImage(dst, ctx.makeImage()!, nil)
    CGImageDestinationFinalize(dst)
  }
} else {
  for f in 0..<1200 {
    autoreleasepool {
      compose(f)
      ctx.flush()
      fwrite(buffer, 1, W * H * 4, stdout)
    }
  }
}
