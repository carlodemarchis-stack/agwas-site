// Outline a line of text with CoreText (kerning included) and print it as JSON:
//   swift textpath.swift <PostScript font name> <size> <text>
// {"d": SVG path with the baseline at y 0, "width": advance, "bbox": [x0, y0, x1, y1] of the ink}
import Foundation
import CoreText
import CoreGraphics

let a = CommandLine.arguments
let font = CTFontCreateWithName(a[1] as CFString, CGFloat(Double(a[2])!), nil)
let attr = NSAttributedString(string: a[3], attributes: [NSAttributedString.Key(kCTFontAttributeName as String): font])
let line = CTLineCreateWithAttributedString(attr)
let path = CGMutablePath()
for run in CTLineGetGlyphRuns(line) as! [CTRun] {
    let n = CTRunGetGlyphCount(run)
    var glyphs = [CGGlyph](repeating: 0, count: n)
    var pos = [CGPoint](repeating: .zero, count: n)
    CTRunGetGlyphs(run, CFRange(location: 0, length: 0), &glyphs)
    CTRunGetPositions(run, CFRange(location: 0, length: 0), &pos)
    let rf = (CTRunGetAttributes(run) as NSDictionary)[kCTFontAttributeName as String] as! CTFont
    for i in 0..<n {
        if let g = CTFontCreatePathForGlyph(rf, glyphs[i], nil) {
            path.addPath(g, transform: CGAffineTransform(translationX: pos[i].x, y: pos[i].y))
        }
    }
}
func f(_ v: CGFloat) -> String { String(format: "%.3f", Double(v)) }
var d = ""
path.applyWithBlock { e in
    let p = e.pointee.points
    switch e.pointee.type {
    case .moveToPoint: d += "M\(f(p[0].x)) \(f(-p[0].y))"
    case .addLineToPoint: d += "L\(f(p[0].x)) \(f(-p[0].y))"
    case .addQuadCurveToPoint: d += "Q\(f(p[0].x)) \(f(-p[0].y)) \(f(p[1].x)) \(f(-p[1].y))"
    case .addCurveToPoint: d += "C\(f(p[0].x)) \(f(-p[0].y)) \(f(p[1].x)) \(f(-p[1].y)) \(f(p[2].x)) \(f(-p[2].y))"
    case .closeSubpath: d += "Z"
    @unknown default: break
    }
}
let b = path.boundingBoxOfPath
let width = CTLineGetTypographicBounds(line, nil, nil, nil)
print("{\"d\":\"\(d)\",\"width\":\(width),\"bbox\":[\(f(b.minX)),\(f(-b.maxY)),\(f(b.maxX)),\(f(-b.minY))],\"font\":\"\(CTFontCopyPostScriptName(font) as String)\"}")
