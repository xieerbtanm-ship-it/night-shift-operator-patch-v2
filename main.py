#!/usr/bin/env python3
"""Night Shift Operator: Retro-Futuristic Mission Patch.

Pure-stdlib procedural emblem. Renders at 2048x2048, box-downscales to
1024x1024, writes PNG (zlib+struct) to /output/entry.png.
Lettering is drawn from hand-authored vector stroke definitions.
"""
import math, os, struct, zlib

W = H = 2048
buf = bytearray(W * H * 3)

NAVY   = (11, 29, 51)
NAVY2  = (18, 48, 79)
NAVY3  = (24, 66, 102)
CREAM  = (245, 234, 205)
ORANGE = (242, 107, 33)
RED    = (214, 48, 49)
TEAL   = (23, 168, 160)
TEALD  = (13, 95, 101)
GOLD   = (244, 183, 49)
INK    = (7, 18, 33)

def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i+1], buf[i+2] = c

def fill_all(c):
    row = bytes(c) * W
    for y in range(H):
        buf[y*W*3:(y+1)*W*3] = row

def ellipse(cx, cy, rx, ry, c, clip=None, exclude=None):
    x0, x1 = int(cx-rx), int(cx+rx)
    for y in range(int(cy-ry), int(cy+ry)+1):
        t = (y-cy)/ry
        if abs(t) > 1: continue
        dx = rx * math.sqrt(1-t*t)
        for x in range(int(cx-dx), int(cx+dx)+1):
            if clip and (x-clip[0])**2 + (y-clip[1])**2 > clip[2]**2: continue
            if exclude and (x-exclude[0])**2 + (y-exclude[1])**2 < exclude[2]**2: continue
            put(x, y, c)

def circle(cx, cy, r, c, clip=None, exclude=None):
    ellipse(cx, cy, r, r, c, clip, exclude)

def ring(cx, cy, r, thick, c, clip=None):
    R = r + thick/2
    for y in range(int(cy-R), int(cy+R)+1):
        for x in range(int(cx-R), int(cx+R)+1):
            d = math.hypot(x-cx, y-cy)
            if abs(d-r) <= thick/2:
                if clip and (x-clip[0])**2 + (y-clip[1])**2 > clip[2]**2: continue
                put(x, y, c)

def polygon(pts, c, clip=None):
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys))+1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i+1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y-y1)*(x2-x1)/(y2-y1))
        xs.sort()
        for i in range(0, len(xs)-1, 2):
            for x in range(int(xs[i]), int(xs[i+1])+1):
                if clip and (x-clip[0])**2 + (y-clip[1])**2 > clip[2]**2: continue
                put(x, y, c)

def thick_line(x1, y1, x2, y2, thick, c, clip=None):
    r = thick/2
    minx, maxx = int(min(x1, x2)-r-1), int(max(x1, x2)+r+1)
    miny, maxy = int(min(y1, y2)-r-1), int(max(y1, y2)+r+1)
    dx, dy = x2-x1, y2-y1
    L2 = dx*dx + dy*dy or 1
    for y in range(miny, maxy+1):
        for x in range(minx, maxx+1):
            t = max(0.0, min(1.0, ((x-x1)*dx + (y-y1)*dy)/L2))
            if math.hypot(x-(x1+t*dx), y-(y1+t*dy)) <= r:
                if clip and (x-clip[0])**2 + (y-clip[1])**2 > clip[2]**2: continue
                put(x, y, c)

def polyline(pts, thick, c, clip=None, close=False):
    seq = list(pts) + ([pts[0]] if close else [])
    for a, b in zip(seq, seq[1:]):
        thick_line(a[0], a[1], b[0], b[1], thick, c, clip)
    for p in pts:
        circle(p[0], p[1], thick/2, c, clip)

def rect(x0, y0, x1, y1, c, clip=None):
    for y in range(int(y0), int(y1)+1):
        for x in range(int(x0), int(x1)+1):
            if clip and (x-clip[0])**2 + (y-clip[1])**2 > clip[2]**2: continue
            put(x, y, c)

def sparkle(cx, cy, r, c):
    polygon([(cx, cy-r), (cx+r*0.22, cy-r*0.22), (cx+r, cy), (cx+r*0.22, cy+r*0.22),
             (cx, cy+r), (cx-r*0.22, cy+r*0.22), (cx-r, cy), (cx-r*0.22, cy-r*0.22)], c)

# ---- hand-authored stroke font (unit box, y down) ----
def arc_pts(cx, cy, rx, ry, a0, a1, n=14):
    return [(cx+rx*math.cos(a0+(a1-a0)*i/n), cy+ry*math.sin(a0+(a1-a0)*i/n))
            for i in range(n+1)]

FONT = {
 'N': [[(0,1),(0,0),(1,1),(1,0)]],
 'I': [[(0.15,0),(0.85,0)],[(0.5,0),(0.5,1)],[(0.15,1),(0.85,1)]],
 'G': [arc_pts(0.52,0.5,0.48,0.5,-0.55,-5.73,22)+[(0.98,0.56),(0.55,0.56)]],
 'H': [[(0,0),(0,1)],[(1,0),(1,1)],[(0,0.5),(1,0.5)]],
 'T': [[(0,0),(1,0)],[(0.5,0),(0.5,1)]],
 'S': [[(0.92,0.18),(0.7,0.02),(0.32,0.0),(0.08,0.16),(0.06,0.36),
        (0.3,0.5),(0.7,0.56),(0.94,0.68),(0.92,0.86),(0.66,1.0),(0.28,1.0),(0.06,0.84)]],
 'F': [[(1,0),(0,0),(0,1)],[(0,0.48),(0.8,0.48)]],
 'A': [[(0,1),(0.5,0),(1,1)],[(0.2,0.68),(0.8,0.68)]],
 'O': [arc_pts(0.5,0.5,0.48,0.5,0,2*math.pi,24)],
 'P': [[(0,1),(0,0),(0.68,0)]+arc_pts(0.68,0.24,0.3,0.24,-math.pi/2,math.pi/2,10)+[(0,0.48)]],
 'E': [[(1,0),(0,0),(0,1),(1,1)],[(0,0.5),(0.72,0.5)]],
 'R': [[(0,1),(0,0),(0.68,0)]+arc_pts(0.68,0.24,0.3,0.24,-math.pi/2,math.pi/2,10)+[(0,0.48)],
       [(0.45,0.48),(1,1)]],
 '.': [[(0.5,0.94),(0.5,0.96)]],
 '2': [[(0.1,0.2),(0.3,0.02),(0.68,0.0),(0.94,0.16),(0.92,0.4),(0.1,0.98),(0.98,0.98)]],
 '0': [arc_pts(0.5,0.5,0.42,0.5,0,2*math.pi,24)],
 '6': [[(0.9,0.14),(0.55,0.0),(0.22,0.18),(0.05,0.55)]+
       arc_pts(0.5,0.72,0.45,0.28,math.pi,3*math.pi,18)],
 ' ': [],
}

def draw_letter(ch, cx, cy, w, h, rot, thick, c):
    co, si = math.cos(rot), math.sin(rot)
    for stroke in FONT[ch]:
        pts = []
        for (lx, ly) in stroke:
            px, py = (lx-0.5)*w, (ly-0.5)*h
            pts.append((cx + px*co - py*si, cy + px*si + py*co))
        polyline(pts, thick, c)

def arc_text(text, cx, cy, radius, w, h, thick, c, top=True):
    step = (w*1.22) / radius
    span = step * (len(text)-1)
    for i, ch in enumerate(text):
        if top:
            a = -math.pi/2 - span/2 + i*step
            rot = a + math.pi/2
        else:
            a = math.pi/2 + span/2 - i*step
            rot = a - math.pi/2
        draw_letter(ch, cx+radius*math.cos(a), cy+radius*math.sin(a),
                    w, h, rot, thick, c)

def straight_text(text, cx, cy, w, h, thick, c):
    total = len(text)*w*1.28 - w*0.28
    x = cx - total/2 + w/2
    for ch in text:
        draw_letter(ch, x, cy, w, h, 0, thick, c)
        x += w*1.28

def main():
    fill_all(INK)
    # faint background stars outside patch
    seed = 42
    for _ in range(140):
        seed = (seed*1103515245 + 12345) % (2**31)
        x = seed % W; seed = (seed*1103515245 + 12345) % (2**31); y = seed % H
        if math.hypot(x-1024, y-1024) > 965:
            circle(x, y, 4, (90, 120, 150))

    CX = CY = 1024
    # patch body
    circle(CX, CY, 950, CREAM)
    circle(CX, CY, 918, ORANGE)
    circle(CX, CY, 884, NAVY)
    inner = (CX, CY, 884)
    # stitched dashed ring on the cream border
    for i in range(72):
        a0 = i * 2*math.pi/72
        a1 = a0 + 2*math.pi/72 * 0.55
        thick_line(CX+934*math.cos(a0), CY+934*math.sin(a0),
                   CX+934*math.cos(a1), CY+934*math.sin(a1), 13, NAVY)
    ring(CX, CY, 862, 7, TEAL)

    # retro sunburst rays from behind the sun disc
    for i in range(24):
        if i % 2: continue
        a0 = i * 2*math.pi/24; a1 = a0 + 2*math.pi/24
        polygon([(CX, 1030),
                 (CX+900*math.cos(a0), 1030+900*math.sin(a0)),
                 (CX+900*math.cos(a1), 1030+900*math.sin(a1))], NAVY2, clip=inner)

    # horizon stripes low in the patch
    for j, (yy, cc) in enumerate([(1596, RED), (1648, ORANGE), (1700, TEAL)]):
        rect(180, yy, 1868, yy+30, cc, clip=inner)

    # big retro sun disc
    circle(CX, 1010, 452, GOLD)
    circle(CX, 1010, 452, ORANGE, exclude=None) if False else None
    ring(CX, 1010, 452, 16, CREAM)
    # sun stripe cuts (retro)
    for yy in (1246, 1310, 1382):
        rect(CX-452, yy, CX+452, yy+16, NAVY, clip=(CX, 1010, 444))

    # crescent moon, upper right inside patch
    circle(1024, 486, 78, GOLD, exclude=(1066, 458, 66))
    sparkle(1596, 540, 30, GOLD)
    sparkle(428, 500, 26, CREAM)
    sparkle(430, 700, 22, TEAL)
    sparkle(1640, 760, 24, CREAM)
    sparkle(1500, 1300, 20, GOLD)
    sparkle(520, 1330, 20, CREAM)

    # ---- owl sentinel silhouette ----
    # ear tufts
    polygon([(716, 740), (652, 508), (896, 624)], NAVY)
    polygon([(1332, 740), (1396, 508), (1152, 624)], NAVY)
    polygon([(730, 706), (692, 566), (838, 636)], ORANGE)
    polygon([(1318, 706), (1356, 566), (1210, 636)], ORANGE)
    # body + head
    ellipse(CX, 1330, 318, 330, NAVY)
    ellipse(CX, 940, 372, 352, NAVY)
    # face mask (cream twin-disc)
    ellipse(884, 920, 168, 196, CREAM)
    ellipse(1164, 920, 168, 196, CREAM)
    ellipse(CX, 1030, 150, 150, CREAM)
    # eyes: teal iris, ink pupil, cream glint
    for ex in (884, 1164):
        circle(ex, 920, 92, TEALD)
        circle(ex, 920, 66, TEAL)
        circle(ex, 920, 34, INK)
        circle(ex-24, 892, 15, CREAM)
    # brow chevrons (operator visor feel)
    polyline([(758, 764), (884, 810), (1024, 764)], 28, ORANGE)
    polyline([(1024, 764), (1164, 810), (1290, 764)], 28, ORANGE)
    # beak
    polygon([(964, 1024), (1084, 1024), (1024, 1128)], ORANGE)
    # chest signal arcs + core
    for r in (78, 132, 186):
        pts = arc_pts(CX, 1416, r, r*0.82, math.pi*1.16, math.pi*1.84, 24)
        polyline(pts, 20, TEAL)
    circle(CX, 1416, 32, GOLD)
    ring(CX, 1416, 32, 8, CREAM)

    # orbit ring tilted around the head, satellite dot
    pts = []
    tilt = -0.34
    for i in range(97):
        a = i/96 * 2*math.pi
        px, py = 560*math.cos(a), 205*math.sin(a)
        pts.append((CX + px*math.cos(tilt) - py*math.sin(tilt),
                    980 + px*math.sin(tilt) + py*math.cos(tilt)))
    # front (lower) arc over the body plus short side stubs; the back arc
    # would cross the face, so it is omitted (reads as passing behind).
    polyline(pts[4:45], 15, TEAL)
    polyline(pts[52:65], 15, TEAL)
    polyline(pts[84:97], 15, TEAL)
    sx, sy = pts[8]
    circle(sx, sy, 34, ORANGE)
    ring(sx, sy, 34, 8, CREAM)
    sparkle(pts[58][0], pts[58][1], 26, GOLD)

    # side divider stars
    sparkle(268, 1024, 36, ORANGE)
    sparkle(1780, 1024, 36, ORANGE)

    # ---- lettering ----
    arc_text("NIGHT SHIFT", CX, CY, 738, 90, 130, 26, CREAM, top=True)
    arc_text("AI OPERATOR", CX, CY, 738, 90, 130, 26, CREAM, top=False)
    straight_text("EST. 2026", CX, 1536, 42, 56, 13, GOLD)

    # downscale 2048 -> 1024
    out = bytearray(1024*1024*3)
    for y in range(1024):
        for x in range(1024):
            for ch in range(3):
                s = (buf[((2*y)*W+2*x)*3+ch] + buf[((2*y)*W+2*x+1)*3+ch] +
                     buf[((2*y+1)*W+2*x)*3+ch] + buf[((2*y+1)*W+2*x+1)*3+ch])
                out[(y*1024+x)*3+ch] = s//4
    raw = b"".join(b"\x00" + bytes(out[y*1024*3:(y+1)*1024*3]) for y in range(1024))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag+data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as f:
        f.write(png)
    os.chmod("/output/entry.png", 0o644)
    print("wrote /output/entry.png", len(png), "bytes")

if __name__ == "__main__":
    main()
