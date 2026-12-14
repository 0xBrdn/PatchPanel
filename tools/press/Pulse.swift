import CoreGraphics
import Foundation

/// 150 BPM at 30 fps. A beat is 12 frames, a bar is 48.
/// All frame numbers are absolute in render(), local to the insert elsewhere.
enum Pulse {
  static let ink = 0x030916
  static let amber = 0xffb32a
  static let mint = 0x55ffcb

  // Crop through a hard diagonal without changing the source's aspect ratio.
  static func panel(_ left: Double, _ right: Double, _ render: () -> Void) {
    ctx.saveGState()
    path([(left + 98, 0), (right + 98, 0), (right - 98, 1080), (left - 98, 1080)])
    ctx.closePath()
    ctx.clip()
    render()
    ctx.restoreGState()
  }

  static func streak(_ x: Double, _ w: Double, _ col: Int, _ a: Double) {
    polygon([(x + 98, 0), (x + 98 + w, 0), (x - 98 + w, 1080), (x - 98, 1080)], col, a)
  }

  static func cut(_ f: Int, _ col: Int) {
    let u = Double(f + 5) / 10
    guard u > 0 && u < 1 else { return }
    let x = -270 + 2520 * u
    streak(x - 164, 174, col, 0.14)
    streak(x, 11, col, 0.93)
    streak(x + 24, 2, white, 0.78)
  }

  static func mark(_ x: Double, _ y: Double, _ w: Double) {
    ctx.saveGState()
    ctx.setBlendMode(.lighten)
    draw(brand, x, y - w / 6, w, w / 3)
    ctx.restoreGState()
  }

  static func showroom(_ f: Int) {
    let i = f / 24
    let beat = Double(f % 24)
    let colors = [cyan, amber, mint, rose]
    let c = colors[i]
    let a = 1 - emit(0, 7, beat)
    let frame = 21 * i + Int(beat * 20 / 23 + 0.5)
    take("looks", max(1, frame))
    shade(0, 0, 785, 0, ink, 0.99, 0)
    shade(1920, 0, 1190, 0, ink, 0.88, 0)
    glow(0, 570, 700, c, 0.15 + 0.1 * a)
    let name = ["SLATE", "RESCUE", "POLAR", "MIDNIGHT"][i]
    let gear = ["RADIO PACK", "UTILITY VEST", "UTILITY VEST", "LIGHT KIT"][i]
    text("OPERATOR", 110, 421, 33, c, mono, 8)
    text(name, 100 - 48 * a, 555, 111, white, heavy, -5)
    for k in 0..<4 {
      let x = 119 + Double(k) * 88
      let h = k == i ? 31.0 : 14.0
      polygon([(x, 639), (x + 66, 639), (x + 66 + h * 0.39, 639 - h), (x + h * 0.39, 639 - h)],
              colors[k], k == i ? 1 : 0.45)
    }
    let x = 1410.0 + a * 38
    text(["FIELD CAP", "HARD HAT", "TECH HOOD", "TECH HOOD"][i], x, 485, 34, white, mono, 2)
    trace(1350, 527, 420, 0, beat / 22, c, 1)
    text(gear, x, 602, 34, white, mono, 2)
    if i > 0 { cut(f % 24, c) }
    if i < 3 { cut(f % 24 - 24, colors[i+1]) }
  }

  static func portrait(_ f: Int, red: Bool) {
    let d = Double(f)
    let c = red ? rose : cyan
    let x = red ? 990.0 : 96.0
    let edge = red ? 1920.0 : 0.0
    let crawl = 1 - emit(0, 9, d)
    let frame = (red ? 42 : 1) + Int(d * 40 / 47)
    take("visor", frame, 1.31 + 0.08 * crawl - 0.06 * d / 47, red ? 1 : 0, 0.46)
    shade(edge, 0, red ? 730 : 1190, 0, ink, 1, 0)
    glow(edge, 572, 810, c, 0.19)
    let start = x + (red ? 1 : -1) * (74 * crawl + 10 * d / 47)
    text(red ? "RED TEAM" : "BLUE TEAM", start + 11, 453, 48, c, mono, 10)
    text(red ? "PHANTOM" : "SENTINEL", start, 622, 159, white, heavy, -7)
    trace(start + 6, 696, 753, -26, d / 40, c, 1)
    sparks(d / 30, c, 0.45)
  }

  // An enlarged echo of the in-game input for small-screen playback.
  static func terminal(_ f: Int, desk: Bool) {
    let d = Double(f)
    let cmd = desk ? "soc restore desk-pc" : "show interfaces status"
    let prefix = desk ? "desk-pc:~$" : "SW1#"
    let t = desk ? d / 26 : (d - 14) / 19
    let count = Int(clamp(t) * Double(cmd.count))
    let color = desk ? mint : cyan
    let aspect = 1.49 + 0.06 * emit(3, 64, d)
    // Match-cut the 3D equipment bay into a wider terminal crop. Keep
    // transient messages, the objective widget and the clock out of view.
    let source = desk ? imageForStill("05-restore") : image(root + String(format: "rack/%03d.jpg", max(f+2, 12)))
    let scale = 1.69 + d/520
    let left = 770 - 750 * scale
    let top = 140 - 124 * scale
    draw(source, left, top, 1920*scale, 1080*scale)
    if desk && f < 29 {
      box(left + 744*scale, top + 270*scale, 615*scale, 61*scale, 0x090b0e)
    }
    shade(0, 0, 0, 68, ink, 1, 0)
    shade(0, 572, 0, 740, ink, 0, 1)
    panel(-180, 636) {
      draw(source, 326 - 358*aspect, 471 - 367*aspect, 1920*aspect, 1080*aspect)
      shade(0, 261, 0, 189, ink, 0, 1)
      shade(65, 0, 191, 0, ink, 1, 0)
      shade(0, 787, 0, 860, ink, 0, 1)
      glow(335, 536, 508, color, 0.10)
      text(desk ? "DESK-PC" : "SW1", 326, 148, 42, color, mono, 6, true)
      text(desk ? "WORKSTATION" : "SWITCH", 314, 941, 34, white, mono, 5, true)
    }
    streak(631, 12, ink, 1)
    streak(636, 2, color, 0.69)
    let base = 877.0 + 29 * (1 - emit(0, 7, d))
    let pt = 56.0
    let cell = 0.602 * pt
    let x = 720.0
    let start = x + cell * Double(prefix.count + 1)
    text(prefix, x, base, pt, desk ? mint : cyan, mono)
    text(String(cmd.prefix(count)), start, base, pt, white, mono)
    if t < 1 || (f / 7) % 2 == 0 { box(start + Double(count) * cell + 7, base-51, 8, 61, cyan) }
    trace(720, 968, 1060, 0, t * 0.98, color, 0.82)
  }

  static func monitor(_ f: Int) {
    let t = Double(f)
    if f < 72 {
      take("sweep", f + 2)
      if f < 60 { return }
    } else {
      still("cone", 1.65 + 0.22 * emit(72, 101, t), 0.58, 0.54)
      shade(1105, 0, 1320, 0, ink, 0, 1)
      let pan = 12 * (t - 72)
      for k in 0..<4 {
        let row = Double(k)
        let x = 1700.0 + row*18
        box(x, 236, 10, 572, white, 0.22)
        let level = 280 + 174*cos(row + pan/42)
        box(x, 808 - level, 10, level, mint, 0.86)
      }
    }
    let a = emit(60, 74, t)
    box(0, 0, 1920, 1080, 0x12ecd2, 0.096*a)
    ctx.saveGState()
    ctx.setAlpha(a)
    for y in stride(from: 0, to: 1080, by: 6) { box(0, Double(y), 1920, 2, ink, 0.24) }
    for x in [80.0, 1840.0] {
      for y in [70.0, 1010.0] {
        line(x, y, x + (x < 100 ? 82 : -82), y, 4, white, 0.89)
        line(x, y, x, y + (y < 100 ? 82 : -82), 4, white, 0.89)
      }
    }
    box(122, 108, 341, 84, ink, 0.88)
    box(151, 137, 25, 25, 0xff314c)
    text("CCTV 01", 202, 166, 42, white, mono, 4)
    ctx.restoreGState()
  }

  static func suspicion(_ f: Int) {
    let i = f / 24
    let d = Double(f % 24)
    let color = [0xffc248, 0xff782b, 0xff324d][i]
    let levels = [0, 25, 50, 98]
    let value = levels[i+1]
    let width = Double(levels[i]) + Double(value-levels[i]) * emit(0, 9, d)
    // Keep the operator visible between the warning state and the corridor.
    let z = 1.44 + 0.13 * Double(i) + d * 0.004
    still(["watch","alert","critical"][i], z, i == 0 ? 0.15 : 0.25, 0.45)
    shade(50, 0, 1130, 0, ink, 1, 0)
    glow(0, 540, 770, color, 0.24 + 0.13 * cos(Double(f) * .pi / 6))
    text("SUSPICION", 119, 331, 42, color, mono, 7)
    text("\(value)%", 92, 557, 242, white, heavy, -10)
    for k in 0..<30 {
      let x = 119.0 + Double(k) * 19
      let active = Double(k) < 0.3 * width
      box(x, 616, 14, 33, active ? color : white, active ? 1 : 0.18)
    }
    text(["WATCH", "ALERT", "CRITICAL"][i], 119, 747, 59, color, mono, 5)
    shade(1920, 0, 1490, 0, color, (0.25 + 0.07 * Double(i)) * (1 - emit(0, 12, d)), 0)
  }

  static func floors(_ f: Int) {
    // Open two side apertures over the plant, then let all three drift.
    let d = Double(f)
    let w = 614 * emit(0, 10, d) + d
    let x = 1920 - w
    take("plant", 81 - f, 1.17, 0.53, 0.33)
    panel(-180, w) {
      ctx.translateBy(x: w/2 - 960, y: 0)
      take("office", f+1, 1.1)
    }
    panel(x, 2100) {
      ctx.translateBy(x: 960 - w/2, y: 0)
      take("gallery", f+33, 1.1)
    }
    for (p, col) in [(w, cyan), (x, rose)] {
      streak(p-6, 12, ink, 1)
      streak(p-2, 4, col, 0.87)
    }
  }

  static func duo(_ f: Int, cover: Bool = false) {
    let move = 1 - emit(0, 12, Double(f))
    let i = min(40, Int(Double(f) * 0.87))
    panel(-180, 960) {
      ctx.translateBy(x: cover ? -397 : -554 + 111 * move, y: cover ? -36 : 0)
      take("visor", 41 - i, 1.07)
    }
    panel(960, 2100) {
      ctx.translateBy(x: 496 - 111 * move, y: 0)
      take("visor", 42 + i, 1.24, 0.48, 0.25)
    }
    streak(947, 26, ink, 1)
    streak(947, 4, cyan, 1)
    streak(969, 4, rose, 1)
    glow(0, 356, 890, cyan, 0.21)
    glow(1920, 356, 890, rose, 0.19)
  }

  // Standalone thumbnail using the same two shots as the final split.
  static func cover() {
    ctx.saveGState()
    defer { ctx.restoreGState() }
    box(0, 0, 1920, 1080, ink)
    duo(16, cover: true)
    shade(0, 407, 0, 802, ink, 0, 0.99)
    sparks(0.39, cyan, 0.34)
    glow(220, 796, 540, cyan, 0.14)
    glow(1770, 752, 580, rose, 0.13)
    mark(249, 782, 1422)
    trace(0, 964, 695, 27, 0.25, cyan, 0.9)
    trace(1920, 964, -695, 27, 0.31, rose, 0.9)
    text("GAMEPLAY TRAILER", 960, 1003, 35, white, mono, 8, true)
  }

  static func signature(_ f: Int) {
    let d = Double(f)
    let t = d / 30
    let open = emit(0, 10, d)
    let settle = emit(8, 24, d)
    glow(250, 362, 840, cyan, 0.11)
    glow(1710, 686, 970, rose, 0.12)
    circuits(t, cyan, false, 0.53)
    circuits(t, rose, true, 0.53)
    sparks(t, white, 0.21)
    let w = 1440 + 162 * (1-open) + 35 * t
    let half = open * 932
    panel(960 - half, 960 + half) {
      mark(960 - w/2, 452, w)
    }
    for (side, color) in [(-1.0, cyan), (1.0, rose)] {
      streak(960 + side*half, 11, color, 1 - settle)
      glow(960 + side*half, 462, 340, color, 0.39 * (1-settle))
    }
    ctx.saveGState()
    ctx.setAlpha(settle)
    text("28 MISSIONS   /   3 SANDBOXES", 960, 790 - 30 * settle, 40, white, mono, 6, true)
    text("github.com/0xBrdn/PatchPanel", 960, 883 - 30 * settle, 39, cyan, mono, 1, true)
    ctx.restoreGState()
  }

  static func render(_ f: Int) {
    ctx.saveGState()
    defer { ctx.restoreGState() }
    ctx.setBlendMode(.normal)
    box(0, 0, 1920, 1080, ink)
    switch f {
    case 0..<48:
      take("plug", f+3)
    case 48..<96:
      let u = Double(f-48) / 47
      take("fabric", 2 + Int(80 * (u * 0.62 + ease(u) * 0.38)))
    case 96..<168:
      let d = Double(f-96)
      take("office", f-94)
      let a = emit(0, 9, d) * (1 - emit(60, 72, d))
      shade(0, 1080, 550, 418, ink, a * 0.91, 0)
      ctx.setAlpha(a)
      mark(85 - 124 * (1-a), 868, 723)
    case 168..<192:
      take("rotors", 2 + (f-168) * 2)
    case 192..<288:
      showroom(f-192)
    case 288..<336:
      portrait(f-288, red: false)
    case 336..<408:
      take("walk", f-331, 1.21 - 0.15 * emit(336, 407, Double(f)), 0.63)
    case 408..<432:
      let d = Double(f-408)
      still(f < 421 ? "socket" : "connected", 1.68 + d*0.006, 0.071, 0.42)
      shade(260, 210, 389, 341, ink, 1, 0)
      if f >= 421 { glow(850, 368, 343, cyan, 0.43 * (1-emit(13, 23, d))) }
    case 432..<504:
      terminal(f-432, desk: false)
    case 504..<540:
      take("rotors", f-457, 1.17, 0.58, 0)
    case 540..<576:
      take("console", 2 + (f-540)*2)
    case 576..<624:
      terminal(f-576, desk: true)
    case 624..<672:
      take("plant", f-610, 1.11, 0.52, 0.26)
    case 672..<720:
      portrait(f-672, red: true)
    case 720..<816:
      monitor(f-720)
    case 816..<888:
      suspicion(f-816)
    case 888..<960:
      take("lift", f-882)
    case 960..<1008:
      take("gallery", f-958)
    case 1008..<1056:
      floors(f-1008)
    case 1056..<1104:
      duo(f-1056)
    default:
      signature(f-1104)
    }
    for transition in [192, 288, 432, 672, 816, 1056] {
      cut(f-transition, transition < 672 ? cyan : rose)
    }
  }
}
