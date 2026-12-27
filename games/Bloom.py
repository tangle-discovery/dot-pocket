#!/usr/bin/env python3
# Bloom | Copyright (c) 2026 Bloom contributors | SPDX-License-Identifier: MIT
"""Build a logo-free DMG cartridge. Run with Python 3.9 or later."""
from math import sin, cos, pi
from pathlib import Path

# Tiny pixel tools. Ink goes from paper (0) to black (3).
def paper(w,h):
    return [[0]*w for _ in range(h)]
def dot(x,y,c):
    if 0<=y<len(pic) and 0<=x<len(pic[0]):
        pic[y][x]=c
def block(x,y,w,h,c):
    for j in range(y,y+h):
        for i in range(x,x+w): dot(i,j,c)
def line(x,y,u,v,c):
    n=max(abs(u-x),abs(v-y),1)
    for i in range(n+1): dot(x+round(i*(u-x)/n),y+round(i*(v-y)/n),c)
def oval(x,y,a,b,c):
    for j in range(-b,b+1):
        for i in range(-a,a+1):
            if i*i*b*b+j*j*a*a <= (a+.25)**2*(b+.25)**2: dot(x+i,y+j,c)
def stamp(x,y,s):
    for j,row in enumerate(s.strip('\n').splitlines()):
        for i,p in enumerate(row):
            if p in '0123': dot(x+i,y+j,int(p))
def tile(x,y):
    return bytes(sum(((pic[j][x+i]>>b)&1)<<(7-i) for i in range(8))
                 for j in range(y,y+8) for b in (0,1))

# The mill looks across a valley. Leave the middle tones open behind the jump.
pic=paper(160,112)
block(0,0,160,32,1)
# Wind-combed streaks above banks of cumulus.
for x,y,w in [(10,23,32),(36,21,14),(60,10,13),(64,8,5),(78,10,3),(128,7,19),(121,7,4),(140,5,14)]:
    block(x,y,w,1,0)
for x,y,r in [(0,27,9),(10,30,6),(18,33,5),(24,34,4),(37,36,4),
              (69,32,5),(76,29,6),(87,25,11),(98,27,7),(106,32,4),
              (143,33,8),(153,28,9),(160,21,9)]:
    oval(x,y,r,r,0)
for x,y,w in [(5,35,11),(0,37,6),(18,36,3),(78,34,22),(80,36,9),(148,34,9)]:
    block(x,y,w,1,1)
for x in range(0,160,4):
    dot(x+1,31,0)
    dot(x+3,29,0)
for x,y,w in [(24,29,14),(28,27,4),(87,31,14),(93,29,4),(141,38,7)]:
    block(x,y,w,1,1)
# A distant flock
for x,y in [(56,37),(65,33),(45,41)]:
    stamp(x,y,"22...22\n..2.2..\n...2...")
# Hills, then individual hedges along the crest.
for x in range(160):
    y=round(69+6*sin((x-33)/19)+4*sin(x/38))
    block(x,y,1,112-y,1)
    if x%8==0: oval(x,y,4,3,1)
    if x%5==1: dot(x,y+5+x%3,0)
    if x%4==0: dot(x,y+3,0)
for x in range(160):
    y=round(86+6*sin((x-25)/25))
    block(x,y,1,112-y,2)
    if x%8==0:
        oval(x,y,5,4,2)
        oval(x,y+1,4,3,1)
for x,y,h in [(101,76,10),(108,75,17),(144,72,15),(151,74,10),(14,80,13),(20,81,8)]:
    oval(x,y-h//2,3,h//2,2)
    line(x-2,y-h+4,x-2,y-4,1)
    line(x,y-3,x,y+6,2)
for j in range(38):
    w=7+j//7
    block(125-w,40+j,2*w+1,1,2)
    block(126-w,40+j,2*w-5,1,0)
    if j%8==3: block(129-w,40+j,3,1,1)
    if j%8==5: block(126-w,40+j,2,1,1)
for j in range(13):
    block(125-j,31+j,2*j+1,1,2)
    if 4<=j<=10: line(125-j+2,31+j,124,31+j,1)
block(113,44,25,2,2)
block(115,46,19,2,1)
for y in (52,66):
    oval(124,y,2,2,2)
    block(122,y,5,6 if y==52 else 11,2)
    dot(123,y,0)
block(110,61,30,2,2)
for x in range(111,141,4): block(x,58,1,4,2)
line(110,58,139,58,2)
for x in range(160):
    y=round(86+8*cos((x-40)/29))
    block(x,y-1,1,113-y,1)
    dot(x,y-1,2)
    if x%6==0: block(x,y+2,3,1,0)
# A pale lane separates dark thorns from the trellis.
block(0,96,160,16,1)
for x in (24,68,84):
    stamp(x,78,"..0..0.\n.0.00..\n..0..0.\n.......")
for x in range(0,160,16):
    block(x,90,16,4,2)
    block(x,91,16,2,1)
    block(x+4,85,6,12,2)
    block(x+5,84,4,1,2)
    block(x+6,83,2,1,2)
    block(x+5,86,4,9,0)
    block(x+6,85,2,1,0)
    block(x+8,86,1,9,1)
    dot(x+6,91,2)
    oval(x,97,6,3,1)
    oval(x+8,98,6,3,1)
    stamp(x,106,".2.......2...2..\n..2.....2.2.2...\n...2..2....2..2.\n2...22....2.22..\n.222222222222222\n2222222222222222")
for x in (0,144):
    stamp(x,73,"""
......2222......
..222200002222..
.20002000020002.
.20000200200002.
..200222222002..
.22221121122222.
2000212121220002
2000211212120002
.22222211222222.
..200222222002..
.20000200200002.
.20002000020002.
..222202202222..
......2222......
.......22.......
..222..22.......
..2122.22.2222..
...2122222212...
....22222222....
.......22.......
.......22.......
""")
# Inlaid score counter
block(6,2,45,19,3)
block(3,5,51,13,3)
block(4,4,49,15,3)
block(5,3,47,17,3)
block(16,5,33,13,0)
block(16,6,34,11,0)
stamp(4,6,"""
..00...00..
.0000.0000.
..000.000..
00.02220.00
00021212000
00022222000
00.02220.00
..000.000..
.0000.0000.
..00...00..
""")
base=pic
tiles=[]
def intern(t):
    if t not in tiles: tiles.append(t)
    return tiles.index(t)
def maprow(a):
    return bytes(a).ljust(32,b'\0')
rows=[]
for y in range(0,112,8):
    rows.append(maprow([(0 if 104<=x<144 and 16<=y<56 else intern(tile(x,y))) for x in range(0,160,8)]))

digits=len(tiles)
for glyph in ['7555557','2622227','7117447','7117117','5557111','7447117','7447557','7112222','7557557','7557117']:
    pic=paper(8,8)
    for j,n in enumerate(glyph):
        for i in range(3):
            if int(n)&(4>>i): block(1+2*i,j,2,1,3)
    tiles.append(tile(0,0))
# Alternate two sets of sail tiles so the windmill always changes as one piece.
mill=[]
for step in range(16):
    pic=[r[:] for r in base]
    for k in range(4):
        a=pi*(.25+k/2+step/32)
        for i in range(-20,21):
            for j in range(-20,21):
                u=round(i*cos(a)+j*sin(a))
                v=round(-i*sin(a)+j*cos(a))
                if 3<=u<=19 and -4<=v<=0:
                    dot(124+i,36+j,2 if v in (-4,0) or u in (3,8,13,19) else 0)
                if v==0 and 0<=u<=19: dot(124+i,36+j,3)
    oval(124,36,3,3,3)
    oval(124,36,2,2,0)
    dot(124,36,3)
    mill.append([tile(x,y) for y in range(16,56,8) for x in range(104,144,8)])
sails=len(tiles)
tiles+=mill[0]*2
for j in range(5):
    rows[2+j]=rows[2+j][:13]+bytes(range(sails+j*5,sails+j*5+5))+rows[2+j][18:]
# Cutaway of the raised bed. A fringe of turf, leaf pairs, dangling roots,
# irregular chunks of rock and little buried seeds.
pic=paper(128,32)
block(0,0,128,32,3)
for x in range(128):
    d=[6,7,7,6,5,5,4,4,4,5,6,9,9,7,6,6][x%16]
    block(x,0,1,d,0)
    block(x,d-2,1,2,1)
    dot(x,d,2)
    if x%8 in (1,2,5): dot(x,2+x%2,1)
    dot(x,0,3)
for x,y,a,b in [(1,14,4,3),(13,23,6,4),(24,13,5,3),(34,19,3,3),(44,25,5,5),
                (50,13,4,3),(59,21,6,4),(68,30,5,3),(75,15,4,3),(91,18,7,5),
                (101,26,4,3),(115,15,4,3),(122,24,5,4)]:
    oval(x,y,a,b,2)
    block(x-a+2,y-b+1,a,1,1)
    dot(x-a+1,y-b+2,1)
for x in range(6,125,32):
    stamp(x-4,6,"""
......23........
..3333323..3333.
.31112332331113.
.31011232310113.
..311112231113..
...3333323333...
.......323......
.....332233333..
....31112311123.
...311012331113.
...3121233.3333.
...32233.23.....
...333....2.....
.........2......
........2.......
........2.......
""")
    stamp(x+12,22,"..2..1.\n.21.12.\n..22...\n...2...")
    stamp(x+13,19,".2...22....\n..2......2.")
    stamp(x-2,28,"2..22...\n.....2..")
for y in range(0,32,8):
    rows.append(bytes([intern(tile(x,y)) for x in range(0,128,8)]*2))
assert 128<=sails and sails+50<=256
assert len(tiles)<=256,len(tiles)
print('background',len(tiles))
# OBJ ink 1 is white, 2 is the light shadow, 3 is the outline.
objects=[]
def sprite():
    n=len(objects)
    for y in range(0,len(pic),16):
        for x in range(0,len(pic[0]),8):
            objects.extend([tile(x,y),tile(x,y+8)])
    return n
def ink(x,y,s):
    stamp(x,y,s.replace('#','3').replace('o','1').replace('+','2'))
def bunny(pose):
    global pic
    pic=paper(24,32)
    lift=[1,0,1,2,0,3,2,0][pose]
    head=12-lift
    ink(0,head+7,"""
.###....########
#ooo####++++++++##
.##ooo###########o##
...###oooooooooo#ooo#
..###ooooooooooo#oo+#
.#ooo#oooooooooo####
#oooo#oooooo+ooo#
#ooo+#oooooo+oo+#
.####+ooooo+++o+#
.....#++++++##+#
......#########
""")
    feet=["""
..#######.####
.#oooooo+#oooo#
.#+++++++#++++#
..#######.####
""","""
...#####.####
..#ooooo#oooo#
..#++++++#+++#
...##########
""","""
..######..######
.#oooooo##oooooo#
.#++++++##++++++#
..######..######
""","""
..#####...####
.#oooo+#.#oooo#
..#####..#ooo+#
..........####
""","""
...#####..#####
..#ooooo##ooooo#
..#++++++#+++++#
...############
""","""
..####....####
.#oooo#..#oooo#
..####....####
""","""
.#######...######
#oooooo+###oooooo#
.#######..#++++++#
...........######
""","""
...#####.#####
..#ooooo#ooooo#
..#+++++#+++++#
...#####.#####
"""][pose]
    ink(3,head+16,feet)
    if pose in (2,5,6):
        ink(0,head-7,"""
.#####..######
#ooooo##oooooo##
#o+++ooo#oo++ooo#
.##++++oo#oo++oo#
...###++++#oooo#
.....##++oooo##
......###ooo###
........#####
""")
    elif pose in (0,7):
        ink(2,head-9,"""
.###....####
#ooo#..#oooo#
#o++o#.#o++o#
.#o++o#.#o++o#
..#o++o##o++o#
...#o++o##o+o#
....#ooo#oooo#
.....#oooooo#
......#oooo#
.......####
""")
    else:
        ink(3,head-10,"""
.####....####
#oooo#..#oooo#
#o++oo#.#o++o#
.#o++o#.#o++o#
.#o++oo##o++o#
..#o++o##o++o#
..#o++o##o++o#
..#oooo##oooo#
..#ooooo#oooo#
...#ooooooo+#
....####ooo#
""")
    ink(6,head-1,"""
.....########
...##oooooooo##
..#oooooooooooo#
.#ooooooooooooo#
.#oooooooooooooo#
#ooooooooooooooo#
#ooooooooooooooo##
#+ooooooooooooooo#
.#++oooooooooooo+#
..#+++oooooooo++#
...###++++++++##
.....#########
""")
    ink(14,head+2,"###\n#o#\n###\n###" if pose!=5 else "#o#\no#o\n#o#")
    ink(11,head+6,"+++")
    ink(19,head+5,"oo##\no#oo#\n#ooo#\no++#")
    if pose==4: ink(14,head+2,"ooo\nooo\n###\nooo")
    return sprite()
poses=[bunny(p) for p in range(8)]
def small(s):
    global pic
    pic=paper(16,16)
    ink(0,0,s)
    return sprite()
flower=small("""
...###....###...
..#ooo#..#ooo#..
..#oooo##oooo#..
..#oooo##oooo#..
...#ooo##ooo#...
.###oo####oo###.
#oooo#++++#oooo#
#ooo##+oo+##ooo#
#ooo##+o++##ooo#
#oooo#++++#oooo#
.###oo####oo###.
...#ooo##ooo#...
..#oooo##oooo#..
..#oooo##oooo#..
..#ooo#..#ooo#..
...###....###...
""")
burr=small("""
......##........
..#..####...#...
..###########...
..###########...
.#############..
###############.
.###oo####oo###.
.###ooo##ooo##..
.###ooo##ooo###.
#####+####+#####
.#############..
..###########...
..###########...
..##..####..##..
..#....##....#..
................
""")
fly=small("""
.##.........##..
#oo##.....##oo#.
#oooo#...#oooo#.
.#oo+##### +oo#.
.#++#######++#..
..###########...
.#############..
.##oo####oo###..
.##ooo##ooo###..
.##ooo##ooo###..
..###########...
...#########....
....#######.....
.......##.......
.......#........
""".replace(' ','#'))
flit=small("""
................
................
.......#........
.....#####......
....#######.....
.#############..
#o############o#
#o##oo####oo##o#
#o##ooo##ooo##o#
#o##ooo##ooo##o#
.#o##########o#.
..##.######.##..
.......##.......
.......#........
""")
play=small("""
....########....
..##oooooooo##..
.#oooooooooooo#.
.#ooo##ooooooo#.
#oooo###ooooooo#
#oooo#####ooooo#
#oooo#######ooo#
#oooo#####ooooo#
.#ooo###oooooo#.
.#ooo##ooooooo#.
..##oooooooo##..
....###oo###....
......#oo#......
.......##.......
""")
pic=paper(8,16)
ink(0,0,"...#...\n..#o#..\n.#ooo#.\n#ooooo#\n.#ooo#.\n..#o#..\n...#...")
star=sprite()
pic=paper(8,16)
ink(0,0,".oooo...\noo++oo..\n.oooo...")
dust=sprite()
pic=paper(8,16)
ink(0,0,"..++++..\n########")
shade=sprite()
print('objects',len(objects))
assert len(objects)<=128

# SM83 emitter. Strings are absolute addresses resolved at link time.
rom=bytearray(32768)
labels={}
refs=[]
pc=0x100
def emit(*seq):
    global pc
    for b in seq:
        if isinstance(b,str):
            refs.append((pc,b))
            pc+=2
        elif isinstance(b,(bytes,bytearray)):
            rom[pc:pc+len(b)]=b
            pc+=len(b)
        else:
            rom[pc]=b
            pc+=1
def mark(s):
    assert s not in labels
    labels[s]=pc
def word(x):
    return x.to_bytes(2,'little') if isinstance(x,int) else x
def jp(s,cc=''): emit({'':0xc3,'z':0xca,'nz':0xc2,'c':0xda,'nc':0xd2}[cc],word(s))
def call(s): emit(0xcd,word(s))
def a(n): emit(0x3e,n)
def rd(n): emit(0xf0,n)
def wr(n): emit(0xe0,n)
def setv(n,k): a(k); wr(n)
def cp(k): emit(0xfe,k)
def add(k): emit(0xc6,k&255)
def mask(k): emit(0xe6,k)
def hl(k): emit(0x21,word(k))
def de(k): emit(0x11,word(k))
def put(addr): emit(0xea,word(addr))
def copy(src,dst,count):
    hl(src); de(dst)
    if count%16==0:
        emit(1,word(count//16)); call('tilecopy')
    else:
        emit(1,word(count)); call('copy')
def lookup(name):
    emit(0x5f,0x16,0); hl(name); emit(0x19,0x7e)  # DE=A, HL=table+DE
def inc(n):
    hl(0xff00+n); emit(0x34)
def tone(freq,envelope,sweep,duty=0x80):
    for n,value in enumerate([sweep,duty,envelope,freq&255,128+(freq>>8)]):
        setv(0x10+n,value)
def noise(env,pitch):
    setv(0x21,env); setv(0x22,pitch); setv(0x23,128)

(MODE,TICK,X,Y,AIR,KEY,EDGE,STEP,SPEED,SCROLL,STREAM,LEFT,
 TOTAL,COOL,POSE,FX,FY,LIFE,WIND,STRIP,_RESERVED,AGE,BUFFER)=range(0x80,0x97)
SCORE=0xa0
SLOTS=0xb0     # Eight records of center X, center Y, tile, padding
DMA=0xffe0
OAM=0xc100
emit(0); jp('boot')
rom[0x134:0x139]=b'BLOOM'
rom[0x147:0x14d]=bytes([0,0,0,1,0,0])
pc=0x150
mark('boot')
emit(0xf3,0x31,0xfe,0xff,0xaf); wr(0xff)
rd(0x40); mask(128); jp('off','z')
mark('safe'); rd(0x44); cp(144); jp('safe','c')
mark('off')
emit(0xaf); wr(0x40); wr(0x42); wr(0x43)
hl(0xff80); emit(6,96)
mark('zero'); emit(0x22,5); jp('zero','nz')
copy('dma',DMA,10)
copy('graphics',0x8000,16*len(objects))
copy('lower',0x9000,128*16)
copy('upper',0x8800,(len(tiles)-128)*16)
copy('garden',0x9800,len(rows)*32)
setv(0x47,0xe4); setv(0x48,0xd0)
setv(0x26,128); setv(0x24,0x77); setv(0x25,0xff)
call('reset'); setv(TICK,8); call('paint'); call(DMA); call('digits')
setv(0x40,0x87)
jp('logic')
mark('tilecopy')
emit(bytes([0x2a,0x12,0x13]*16))
emit(0x0b,0x78,0xb1); jp('tilecopy','nz'); emit(0xc9)
mark('copy')
emit(0x2a,0x12,0x13,0x0b,0x78,0xb1); jp('copy','nz'); emit(0xc9)
# Execute completely in HRAM while the OAM bus is busy.
mark('dma')
emit(0x3e,0xc1,0xe0,0x46,0x3e,40,0x3d,0x20,0xfd,0xc9)
# The frame starts at VBlank. Commit the completed sprite list and score.
mark('vblank')
rd(0x44); cp(144); jp('vblank','c')
emit(0xaf); wr(0x43)
call(DMA); call('digits'); call('mill')
mark('logic')
inc(TICK); call('keys'); call('game'); call('paint')
# Scroll only the soil. Latch SCX during HBlank just above it.
mark('split')
rd(0x44); cp(111); jp('split','nz')
mark('hblank')
rd(0x41); mask(3); jp('hblank','nz')
rd(SCROLL); wr(0x43)
jp('vblank')
mark('digits')
hl(0x9822)
for i in range(4):
    rd(SCORE+i); add(digits); emit(0x22)
emit(0xc9)
mark('mill')
# One strip per second frame. Swap after the fifth strip.
rd(TICK); mask(1); emit(0xc0)
rd(STRIP); cp(5); jp('swap','z')
# Pointer pairs for each of the 80 strips
rd(WIND); emit(0x47,0x87,0x87,0x80,0x47); rd(STRIP)
emit(0x80,0x87,0x87,0x5f,0x16,0,0x30,1,0x14)
# If the index wrapped, carry survives LD E,A and LD D,0.
hl('pointers'); emit(0x19,0x2a,0x5f,0x2a,0x57,0x2a,0x66,0x6f)
emit(bytes([0x2a,0x12,0x13]*80))
inc(STRIP); emit(0xc9)
mark('swap')
rd(WIND); mask(1); emit(0x47,0x3e,sails,0x28,2,0xc6,25)
for i in range(5):
    hl(0x984d+32*i)
    emit(bytes([0x22,0x3c]*5))
rd(WIND); emit(0x3c); mask(15); wr(WIND)
setv(STRIP,0); emit(0xc9)

mark('reset')
setv(X,40); setv(Y,112)
for n in (AIR,TOTAL,COOL,LIFE,STREAM,AGE,BUFFER,*range(SCORE,SCORE+4)):
    setv(n,0)
setv(SPEED,3); setv(LEFT,64)
copy('first',0xff00+SLOTS,32)
emit(0xc9)
mark('keys')
setv(0,0x20)
for _ in range(4): rd(0)
emit(0x2f); mask(3); emit(0xcb,0x37,0x47)
setv(0,0x10)
for _ in range(4): rd(0)
emit(0x2f); mask(9); emit(0xb0,0x47)
rd(KEY); emit(0x2f,0xa0); wr(EDGE); emit(0x78); wr(KEY)
setv(0,0x30); emit(0xc9)
mark('game')
rd(LIFE); emit(0xb7,0x28,3,0x3d); wr(LIFE)
rd(MODE); cp(1); jp('run','z')
rd(COOL); emit(0xb7); jp('ready','z')
emit(0x3d); wr(COOL); emit(0xc9)
mark('ready')
rd(EDGE); mask(9); emit(0xc8)
call('reset'); setv(MODE,1); setv(BUFFER,1)
mark('run')
rd(AGE); emit(0xb7,0x28,3,0x3d); wr(AGE)
rd(KEY); mask(0x10); jp('left','z')
rd(X); cp(146); jp('left','nc'); add(2); wr(X)
mark('left')
rd(KEY); mask(0x20); jp('moved','z')
rd(X); cp(15); jp('moved','c'); add(-2); wr(X)
mark('moved')
rd(EDGE); mask(1); jp('buffered','z')
setv(BUFFER,7)
mark('buffered')
rd(TICK); mask(1); emit(0x47); rd(SPEED); emit(0x80,0xcb,0x3f); wr(STEP)
emit(0x47); rd(SCROLL); emit(0x80); wr(SCROLL)
rd(AIR); emit(0xb7); jp('up','nz')
rd(KEY); emit(0x47); rd(BUFFER); emit(0xb0); mask(7); jp('ground','z')
tone(1280,0x82,0x24,0x40)
setv(AIR,1)
mark('up')
rd(STEP); emit(0x47); rd(AIR); emit(0x80); cp(80); jp('land','nc')
wr(AIR); lookup('arc'); wr(Y); jp('ground')
mark('land')
setv(AIR,0); setv(Y,112); setv(AGE,9); noise(0x41,0x43)
mark('ground')
rd(BUFFER); emit(0xb7,0x28,3,0x3d); wr(BUFFER)
call('move')
rd(MODE); cp(1); emit(0xc0)
rd(STEP); emit(0x47); rd(LEFT); emit(0x90); wr(LEFT)
cp(128); emit(0xd8)
# Events use a delta from the preceding event, including simultaneous arrivals.
mark('spawn')
rd(STREAM); emit(0x5f,0x16,0); hl('events'); emit(0x19,0x2a,0x47,0x2a,0x4f,0x7e,0x57)
rd(LEFT); emit(0x82); wr(LEFT)
rd(STREAM); add(3); cp(3*64); jp('more','c')
a(0)
mark('more')
wr(STREAM)
hl(0xff00+SLOTS)
mark('free')
emit(0x7e,0xb7); jp('found','z')
emit(0x23,0x23,0x23,0x23,0x7d); cp(SLOTS+32); jp('next','nc'); jp('free')
mark('found')
emit(0x3e,168,0x22,0x78,0x22,0x71)
mark('next')
rd(LEFT); cp(128); jp('spawn','nc')
emit(0xc9)
mark('move')
hl(0xff00+SLOTS)
mark('slot')
rd(STEP); emit(0x47,0x7e,0xb7); jp('skip','z')
emit(0x90); jp('gone','c'); cp(5); jp('gone','c')
emit(0x77,0x47,0x23,0x2a,0x4f,0x7e,0x2b,0x2b)
cp(flower); jp('danger','nz')
rd(X); emit(0x90); add(14); cp(29); jp('skip','nc')
rd(Y); emit(0x91); add(3); cp(30); jp('skip','nc')
emit(0x78); wr(FX); emit(0x79); wr(FY); setv(LIFE,13)
emit(0xe5); call('point'); emit(0xe1)
mark('gone')
emit(0x36,0); jp('skip')
mark('danger')
rd(X); emit(0x90); add(11); cp(23); jp('skip','nc')
rd(Y); emit(0x91); add(3); cp(27); jp('skip','nc')
setv(MODE,2); setv(COOL,24)
tone(1550,0xb3,0x39); noise(0x93,0x36)
emit(0xc9)
mark('skip')
emit(0x23,0x23,0x23,0x23,0x7d); cp(SLOTS+32); jp('slot','c')
emit(0xc9)

mark('point')
inc(TOTAL)
# The low count can wrap. Only raise the speed, once per threshold.
rd(SPEED); cp(5); jp('slow','z')
rd(TOTAL); cp(12); jp('ramp','z'); cp(30); jp('slow','nz')
mark('ramp')
inc(SPEED)
mark('slow')
setv(0x16,0x80); setv(0x17,0x92)
rd(TOTAL); mask(3); lookup('chirps'); wr(0x18); setv(0x19,0x87)
hl(0xff00+SCORE+3)
mark('carry')
emit(0x34,0x7e); cp(10); emit(0xd8,0x36,0,0x2b,0x7d); cp(SCORE); jp('carry','nc')
emit(0xc9)
mark('paint')
hl(OAM); emit(0x06,160,0xaf)
mark('wipe')
emit(0x22,5,0x20,0xfc)
rd(MODE); cp(2); jp('ouch','z'); cp(0); jp('idle','z')
rd(AIR); emit(0xb7); jp('hop','nz')
rd(TICK); mask(0x1c); emit(0xcb,0x3f,0xcb,0x3f)
lookup('stridecycle'); jp('pose')
mark('stride')
a(poses[1]); jp('pose')
mark('idle')
rd(TICK); mask(0x7c); cp(68); jp('blink','nz')
a(poses[7]); jp('pose')
mark('blink')
rd(TICK); mask(0x7c); jp('stride','nz')
a(poses[4]); jp('pose')
mark('hop')
cp(41); jp('drop','nc')
a(poses[2]); jp('pose')
mark('drop')
a(poses[3]); jp('pose')
mark('ouch')
a(poses[5])
mark('pose')
wr(POSE); hl(OAM)
for j in range(2):
    for i in range(3):
        rd(Y); add(-16+j*16); emit(0x22)
        rd(X); add(-4+i*8); emit(0x22)
        rd(POSE); add(6*j+2*i); emit(0x22,0x23)
for i in range(8):
    n=SLOTS+4*i
    rd(n); emit(0xb7); jp('empty'+str(i),'z')
    emit(0x47); rd(n+1); add(8); emit(0x4f); rd(n+2); call('animate'); call('pair')
    jp('drawn'+str(i))
    mark('empty'+str(i)); de(8); emit(0x19)
    mark('drawn'+str(i))
rd(MODE); cp(1); jp('sparkle','z')
rd(COOL); emit(0xb7,0xc0)
rd(X); emit(0x47); rd(TICK); mask(16); emit(0xcb,0x37,0x4f)
rd(Y); emit(0x91); add(-38); emit(0x4f)
a(play); call('pair'); emit(0xc9)
mark('animate')
cp(fly); emit(0xc0)
rd(TICK); mask(4); add(fly); emit(0xc9)
mark('sparkle')
rd(AIR); emit(0xb7); jp('dust','z')
for x in (-4,4):
    a(124); emit(0x22); rd(X); add(x+4); emit(0x22)
    a(shade); emit(0x22,0x23)
jp('glint')
mark('dust')
rd(AGE); emit(0xb7); jp('glint','z')
emit(0x47)
for side in (-1,1):
    a(115); emit(0x80,0x22)
    rd(X); emit(0x80 if side<0 else 0x90); add(4+side*23)
    emit(0x22,0x3e,dust,0x22,0x23)
mark('glint')
rd(LIFE); emit(0xb7,0xc8,0x47)
for side in (-1,1):
    rd(FY); emit(0x80); add(0 if side<0 else 5); emit(0x22)
    rd(FX); emit(0x80 if side<0 else 0x90); add(4+side*19); emit(0x22,0x3e,star,0x22,0x23)
emit(0xc9)
mark('pair') # B = x, C = y + 8, A = first tile
emit(0x57,0x79,0x22,0x78,0x22,0x7a,0x22,0x23,0x79,0x22,0x78,0xc6,8,0x22,
     0x7a,0xc6,2,0x22,0x23,0xc9)
mark('stridecycle')
emit(*(poses[n] for n in (1,7,0,6,6,0,7,1)))
mark('arc')
emit(bytes(112-round(48*i*(80-i)/1600) for i in range(80)))
mark('chirps'); emit(113,134,150,173)
mark('first')
emit(56,71,flower,0,80,53,flower,0,80,104,burr,0,104,71,flower,0,bytes(16))
# Pattern letters describe the route through a group.
# A jump, B low under wings, C late rise, D two brambles, E low then up.
groups={
 'A': [(-24,71,flower),(0,53,flower),(0,104,burr),(24,71,flower)],
 'B': [(-24,100,flower),(0,100,flower),(0,65,fly),(24,100,flower)],
 'C': [(-36,99,flower),(-12,58,flower),(0,104,burr),(12,58,flower)],
 'D': [(-16,62,flower),(-10,104,burr),(10,104,burr),(16,62,flower)],
 'E': [(-32,100,flower),(-32,63,fly),(0,99,flower),(32,100,flower)]}
seq=[]
loc=192
for g,space in zip('AACBADBECDABAEDC',[144,140,154,150,132,162,138,132,116,152,128,130,141,122,124,150]):
    seq.extend((loc+x,y,t) for x,y,t in groups[g])
    loc+=space
assert len(seq)==64
mark('events')
for (_,y,t),dist in zip(seq,[q[0]-p[0] for p,q in zip(seq,seq[1:])]+[loc-24-seq[-1][0]]):
    assert dist<128
    emit(y,t,dist)
mark('graphics'); emit(b''.join(objects))
mark('lower'); emit(b''.join(tiles[:128]))
mark('upper'); emit(b''.join(tiles[128:]))
mark('garden'); emit(b''.join(rows))
mark('pointers')
for i in range(16):
    for j in range(5):
        emit(word(0x8000+16*(sails+25*(i%2)+5*j)),word('strip%d.%d'%(i,j)))
for i in range(16):
    for j in range(5):
        mark('strip%d.%d'%(i,j)); emit(b''.join(mill[i][j*5:j*5+5]))
assert pc<=32768
for address,symbol in refs:
    rom[address:address+2]=word(labels[symbol])
rom[0x14d]=(-sum(rom[0x134:0x14d])-25)&255
rom[0x14e:0x150]=(sum(rom)&65535).to_bytes(2,'big')
Path('Bloom.gb').write_bytes(rom)
print('Bloom.gb',len(rom),'bytes')
