#!/usr/bin/env python3
"""Night Shift Operator — retro-futuristic mission patch.
Stdlib only. Renders 1024x1024 PNG to /output/entry.png.
Design: a headset-wearing owl operator (the night-shift emblem) in front of a
banded mustard moon, inside a stitched circular sleeve patch. Flat
mid-century screen-print palette, bold silhouettes, block lettering drawn
from a hand-made 5x7 grid. Rendered at 2x and box-downsampled for clean edges.
"""
import math, os, struct, zlib

SS = 2
W = H = 1024
SW = W * SS
buf = bytearray(SW * SW * 3)

NAVY   = (10, 18, 43)
NAVY2  = (16, 32, 71)
INK    = (6, 10, 26)
CREAM  = (246, 233, 201)
ORANGE = (255, 92, 40)
MUST   = (255, 197, 61)
TEAL   = (18, 178, 169)
TEALD  = (8, 122, 125)
RED    = (214, 48, 49)

def _span(y, x0, x1, c):
    if y < 0 or y >= SW: return
    x0 = max(0, int(x0)); x1 = min(SW - 1, int(x1))
    if x1 < x0: return
    i = (y * SW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)

def rect(x, y, w, h, c):
    for yy in range(int(y*SS), int((y+h)*SS)):
        _span(yy, x*SS, (x+w)*SS - 1, c)

def ellipse(cx, cy, rx, ry, c, clip=None):
    y0, y1 = int((cy-ry)*SS), int((cy+ry)*SS)
    for yy in range(y0, y1+1):
        dy = (yy/SS - cy) / ry
        if abs(dy) >= 1: continue
        dx = rx * math.sqrt(1 - dy*dy)
        x0, x1 = (cx-dx)*SS, (cx+dx)*SS
        if clip:
            ccx, ccy, cr = clip
            ddy = yy/SS - ccy
            if abs(ddy) >= cr: continue
            cdx = math.sqrt(cr*cr - ddy*ddy)
            x0 = max(x0, (ccx-cdx)*SS); x1 = min(x1, (ccx+cdx)*SS)
        _span(yy, x0, x1, c)

def circle(cx, cy, r, c, clip=None):
    ellipse(cx, cy, r, r, c, clip)

def ring(cx, cy, r_out, r_in, c, clip=None):
    y0, y1 = int((cy-r_out)*SS), int((cy+r_out)*SS)
    for yy in range(y0, y1+1):
        dy = yy/SS - cy
        if abs(dy) >= r_out: continue
        dxo = math.sqrt(r_out*r_out - dy*dy)
        spans = [((cx-dxo)*SS, (cx+dxo)*SS)]
        if abs(dy) < r_in:
            dxi = math.sqrt(r_in*r_in - dy*dy)
            spans = [((cx-dxo)*SS, (cx-dxi)*SS), ((cx+dxi)*SS, (cx+dxo)*SS)]
        for x0, x1 in spans:
            if clip:
                ccx, ccy, cr = clip
                ddy = yy/SS - ccy
                if abs(ddy) >= cr: continue
                cdx = math.sqrt(cr*cr - ddy*ddy)
                x0 = max(x0, (ccx-cdx)*SS); x1 = min(x1, (ccx+cdx)*SS)
            _span(yy, x0, x1, c)

def poly(pts, c, clip=None):
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)*SS), int(max(ys)*SS)
    n = len(pts)
    for yy in range(y0, y1+1):
        y = yy/SS + 0.25
        xs = []
        for i in range(n):
            x1, y1p = pts[i]; x2, y2p = pts[(i+1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                xs.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
        xs.sort()
        for i in range(0, len(xs)-1, 2):
            x0, x1 = xs[i]*SS, xs[i+1]*SS
            if clip:
                ccx, ccy, cr = clip
                ddy = yy/SS - ccy
                if abs(ddy) >= cr: continue
                cdx = math.sqrt(cr*cr - ddy*ddy)
                x0 = max(x0, (ccx-cdx)*SS); x1 = min(x1, (ccx+cdx)*SS)
            _span(yy, x0, x1, c)

def line(x1, y1, x2, y2, w, c, clip=None):
    steps = max(2, int(math.hypot(x2-x1, y2-y1) * 2))
    for i in range(steps+1):
        t = i/steps
        circle(x1+(x2-x1)*t, y1+(y2-y1)*t, w/2, c, clip)

def rrect(x, y, w, h, r, c, clip=None):
    rect(x+r, y, w-2*r, h, c) if not clip else None
    # clip-safe version via spans
    for yy in range(int(y*SS), int((y+h)*SS)):
        ly = yy/SS - y
        if ly < r: dx = r - math.sqrt(max(0, r*r-(r-ly)**2))
        elif ly > h-r: dx = r - math.sqrt(max(0, r*r-(ly-(h-r))**2))
        else: dx = 0
        x0, x1 = (x+dx)*SS, (x+w-dx)*SS
        if clip:
            ccx, ccy, cr = clip
            ddy = yy/SS - ccy
            if abs(ddy) >= cr: continue
            cdx = math.sqrt(cr*cr - ddy*ddy)
            x0 = max(x0, (ccx-cdx)*SS); x1 = min(x1, (ccx+cdx)*SS)
        _span(yy, x0, x1, c)

def sparkle(cx, cy, r, c, clip=None):
    poly([(cx, cy-r), (cx+r*0.22, cy-r*0.22), (cx+r, cy), (cx+r*0.22, cy+r*0.22),
          (cx, cy+r), (cx-r*0.22, cy+r*0.22), (cx-r, cy), (cx-r*0.22, cy-r*0.22)], c, clip)

# 5x7 block font
FONT = {
 'A':(".###.","#...#","#...#","#####","#...#","#...#","#...#"),
 'C':(".####","#....","#....","#....","#....","#....",".####"),
 'E':("#####","#....","#....","####.","#....","#....","#####"),
 'F':("#####","#....","#....","####.","#....","#....","#...."),
 'G':(".####","#....","#....","#.###","#...#","#...#",".###."),
 'H':("#...#","#...#","#...#","#####","#...#","#...#","#...#"),
 'I':("#####","..#..","..#..","..#..","..#..","..#..","#####"),
 'N':("#...#","##..#","##..#","#.#.#","#..##","#..##","#...#"),
 'O':(".###.","#...#","#...#","#...#","#...#","#...#",".###."),
 'P':("####.","#...#","#...#","####.","#....","#....","#...."),
 'R':("####.","#...#","#...#","####.","#.#..","#..#.","#...#"),
 'S':(".####","#....","#....",".###.","....#","....#","####."),
 'T':("#####","..#..","..#..","..#..","..#..","..#..","..#.."),
 'W':("#...#","#...#","#...#","#.#.#","#.#.#","##.##","#...#"),
 '0':(".###.","#..##","#.#.#","##..#","#...#","#...#",".###."),
 '6':(".###.","#....","#....","####.","#...#","#...#",".###."),
 '-':(".....",".....",".....","#####",".....",".....","....."),
 ':':(".....",".##..",".##..",".....",".##..",".##..","....."),
 ' ':(".....",)*7,
 '.':(".....",".....",".....",".....",".....",".##..",".##.."),
}
def text(s, cx, y, scale, c, tracking=1):
    cw = (5+tracking)*scale
    total = cw*len(s) - tracking*scale
    x = cx - total/2
    for ch in s:
        g = FONT.get(ch, FONT[' '])
        for row in range(7):
            for col in range(5):
                if g[row][col] == '#':
                    rect(x+col*scale, y+row*scale, scale+0.6, scale+0.6, c)
        x += cw
    return total

def draw():
    # background
    rect(0, 0, W, H, INK)
    # faint stars outside patch
    seed = 1234567
    def rnd():
        nonlocal seed
        seed = (seed*1103515245 + 12345) & 0x7fffffff
        return seed/0x7fffffff
    for _ in range(140):
        x, y = rnd()*1024, rnd()*1024
        if math.hypot(x-512, y-512) < 485: continue
        circle(x, y, 1.6+rnd()*2.2, (90,110,160))
    CX, CY = 512, 512
    # patch rings
    circle(CX, CY, 476, CREAM)
    circle(CX, CY, 452, ORANGE)
    circle(CX, CY, 434, NAVY2)
    CLIP = (CX, CY, 434)
    # inner sky: deeper top band + stars
    for _ in range(90):
        x, y = 90+rnd()*844, 90+rnd()*700
        if math.hypot(x-CX, y-CY) > 420: continue
        circle(x, y, 1.5+rnd()*2.6, CREAM if rnd() > .4 else TEAL, CLIP)
    sparkle(215, 330, 22, MUST, CLIP)
    sparkle(812, 300, 17, CREAM, CLIP)
    sparkle(770, 640, 14, TEAL, CLIP)
    sparkle(238, 625, 13, CREAM, CLIP)

    # banded moon behind owl
    circle(CX, 500, 298, MUST, CLIP)
    for i, (yy, hh) in enumerate([(618,9),(648,13),(682,17),(720,22),(762,28)]):
        rect(180, yy, 664, hh, NAVY2)  # stripes (clipped next by re-ring)
    # re-clip stripes outside moon: repaint navy outside moon but inside patch on stripe rows is
    # already navy2, so only need to restore ring area
    ring(CX, CY, 476, 434, CREAM)
    circle(CX, CY, 452, ORANGE) if False else None
    ring(CX, CY, 452, 434, ORANGE)
    # moon craters on the exposed disc: shadowed rim, recessed floor,
    # and a top-left rim highlight so they read as dents, not flat discs
    for (mx, my, mr) in [(292,368,27),(748,348,20),(262,520,17),(762,560,24),
                         (338,452,11),(706,446,9)]:
        circle(mx+3, my+4, mr, (206,130,28), CLIP)          # cast shadow, lower-right
        circle(mx, my, mr, (238,168,44), CLIP)              # crater wall
        circle(mx+2, my+3, mr*0.72, (224,150,36), CLIP)     # recessed floor
        circle(mx-mr*0.38, my-mr*0.42, mr*0.30, (255,216,110), CLIP)  # rim highlight
    # control-room skyline silhouettes, lit windows
    for (bx, bw, bh) in [(104,54,120),(162,44,176),(210,58,96),(756,58,96),(818,44,176),(866,54,120)]:
        rect(bx, 800-bh, bw, bh, (7,20,48))
        for wy in range(800-bh+16, 786, 26):
            for wx in range(bx+10, bx+bw-8, 18):
                if (wx*7+wy*13) % 3: rect(wx, wy, 7, 9, MUST)
    ring(CX, CY, 476, 434, CREAM); ring(CX, CY, 452, 434, ORANGE)
    # crescent shadow top-right of moon for depth
    # (skip: flat print look)

    # orbit ring behind owl
    for i in range(720):
        a = i/720*2*math.pi
        x = CX + 345*math.cos(a); y = 520 + 118*math.sin(a)
        # rotate -14 deg
        dx, dy = x-CX, y-520
        ca, sa = math.cos(-0.24), math.sin(-0.24)
        xr, yr = CX+dx*ca-dy*sa, 520+dx*sa+dy*ca
        if math.sin(a) < 0.15:  # back half only
            circle(xr, yr, 3.6, TEAL, CLIP)
    circle(838, 408, 17, ORANGE, CLIP)   # satellite dot on orbit
    circle(838, 408, 8, CREAM, CLIP)

    # ---- OWL OPERATOR ----
    # ear tufts
    poly([(345,360),(300,262),(412,318)], TEALD, CLIP)
    poly([(679,360),(724,262),(612,318)], TEALD, CLIP)
    # body/head unified silhouette with ink outline (draw larger ink first)
    ellipse(CX, 540, 222, 242, INK, CLIP)
    ellipse(CX, 540, 210, 230, TEAL, CLIP)
    # wings
    ellipse(322, 600, 52, 130, TEALD, CLIP)
    ellipse(702, 600, 52, 130, TEALD, CLIP)
    for wx in (322, 702):
        line(wx-18, 540, wx-8, 660, 7, TEAL, CLIP)
        line(wx+14, 540, wx+20, 640, 7, TEAL, CLIP)
    # belly
    ellipse(CX, 645, 138, 150, CREAM, CLIP)
    for wx in (322, 702):
        line(wx-18, 540, wx-8, 660, 7, TEAL, CLIP)
        line(wx+14, 540, wx+20, 640, 7, TEAL, CLIP)
    # belly chevrons
    for i, yy in enumerate([585, 620, 655]):
        line(452, yy, 512, yy+26, 9, TEALD, CLIP)
        line(512, yy+26, 572, yy, 9, TEALD, CLIP)
    # eyes: orange rims, cream discs, ink pupils, highlights
    for ex in (430, 594):
        circle(ex, 465, 94, ORANGE, CLIP)
        circle(ex, 465, 80, CREAM, CLIP)
        circle(ex+9, 466, 40, INK, CLIP)
        circle(ex-5, 446, 13, CREAM, CLIP)
        circle(ex+25, 482, 6, TEAL, CLIP)
    # beak
    poly([(512,606),(458,528),(566,528)], ORANGE, CLIP)
    poly([(512,606),(458,528),(512,550)], RED, CLIP)
    # headset band over head
    pts = []
    for i in range(41):
        a = math.pi + i/40*math.pi  # left -> top -> right
        pts.append((CX+228*math.cos(a), 520+248*math.sin(a)))
    for i in range(len(pts)-1):
        line(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], 30, ORANGE, CLIP)
    # headlamp on band
    circle(CX, 272, 30, INK, CLIP); circle(CX, 272, 21, MUST, CLIP); circle(CX, 272, 9, CREAM, CLIP)
    # ear cups
    for ex in (284, 740):
        rrect(ex-38, 462, 76, 128, 30, ORANGE, CLIP)
        rrect(ex-24, 484, 48, 84, 20, INK, CLIP)
        circle(ex, 526, 13, MUST, CLIP)
    # mic boom from right cup to beak
    line(724, 578, 640, 622, 15, INK, CLIP)
    line(640, 622, 578, 600, 15, INK, CLIP)
    circle(568, 598, 19, INK, CLIP); circle(568, 598, 10, MUST, CLIP)
    # chest console badge on belly
    rrect(432, 688, 160, 76, 16, NAVY, CLIP)
    wave = [(448,726),(472,726),(486,706),(502,742),(516,714),(530,726),(576,726)]
    # lit-display glow: wide dark-teal halo under a bright core trace
    for i in range(len(wave)-1):
        line(wave[i][0], wave[i][1], wave[i+1][0], wave[i+1][1], 15, (10,84,88), CLIP)
    for i in range(len(wave)-1):
        line(wave[i][0], wave[i][1], wave[i+1][0], wave[i+1][1], 7, TEAL, CLIP)
    for i in range(len(wave)-1):
        line(wave[i][0], wave[i][1], wave[i+1][0], wave[i+1][1], 2.6, (170,246,238), CLIP)
    for bx, bc in [(456,ORANGE),(486,MUST),(516,CREAM)]:
        circle(bx, 750, 7, bc, CLIP)

    # front orbit arc (over belly bottom)
    for i in range(720):
        a = i/720*2*math.pi
        if math.sin(a) <= 0.55: continue
        x = CX + 345*math.cos(a); y = 520 + 118*math.sin(a)
        dx, dy = x-CX, y-520
        ca, sa = math.cos(-0.24), math.sin(-0.24)
        circle(CX+dx*ca-dy*sa, 520+dx*sa+dy*ca, 3.6, TEAL, CLIP)

    # ---- LETTERING ----
    text("NIGHT SHIFT", CX, 146, 8.4, CREAM)
    # small stars flanking title
    # ribbon banner
    poly([(196,798),(828,798),(868,846),(828,894),(196,894),(156,846)], INK, CLIP)
    poly([(206,808),(818,808),(852,846),(818,884),(206,884),(172,846)], ORANGE, CLIP)
    text("OPERATOR", CX, 820, 7.6, CREAM)
    text("ON WATCH 00-06", CX, 902, 3.4, MUST)

    # stitching on cream ring
    for i in range(72):
        a = i/72*2*math.pi
        x1, y1 = CX+464*math.cos(a), CY+464*math.sin(a)
        a2 = a + 0.045
        x2, y2 = CX+464*math.cos(a2), CY+464*math.sin(a2)
        line(x1, y1, x2, y2, 5, NAVY)

def encode_png():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0 = (2*y)*SW*3; r1 = (2*y+1)*SW*3
        row = bytearray(W*3)
        for x in range(W):
            i0 = r0 + 2*x*3; i1 = r1 + 2*x*3
            for ch in range(3):
                row[x*3+ch] = (buf[i0+ch]+buf[i0+3+ch]+buf[i1+ch]+buf[i1+3+ch]+2)//4
        raw += row
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag+data) & 0xffffffff)
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))

def main():
    draw()
    data = encode_png()
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        with open(path, "wb") as f: f.write(data)
    except OSError:
        os.makedirs("output", exist_ok=True)
        path = "output/entry.png"
        with open(path, "wb") as f: f.write(data)
    print(path, len(data))

if __name__ == "__main__":
    main()
