#!/usr/bin/env python3
# Drift | SPDX-License-Identifier: MIT
"""Build Drift.gb with Python 3. No packages or asset files required."""
from pathlib import Path
from random import Random
r = Random(771)
def color(s):
    return tuple(int(s[i:i+2],16) for i in (0,2,4))
def palette(s):
    return [color(t) for t in s.split()]

# Painted in screen coordinates. Each 8x8 patch gets its closest CGB ink set.
bgp = [palette(s) for s in (
    '1963be 148edf 2dc8f1 95efff',
    '2dc8f1 95efff fffcec ffc18e',
    '95efff fffcec ffc18e 877bd4',
    'fffcec ffb68e 877bd4 474fa6',
    'fffcec c1eaff 789bde 474fa6',
    'c1eaff 539bd7 245594 143161',
    'fcffff c1eaff 83d8ff 539bd7',
    'fcffff c1eaff 245594 143161')]
deep,blue,sky,mist=bgp[0]
sun,peach,violet=bgp[2][1:]
pink,indigo=bgp[3][1],bgp[3][3]
ice,periwinkle=bgp[4][1:3]
sea,pine,night=bgp[5][1:]
white,_,aqua,_=bgp[6]
im=[[deep]*160 for _ in range(144)]
def dot(x,y,c):
    if 0<=x<160 and 0<=y<144: im[y][x]=c
def rect(x,y,w,h,c):
    for j in range(y,y+h):
        for i in range(x,x+w):dot(i,j,c)
def poly(c,*p):
    edges=list(zip(p,p[1:]+p[:1]))
    for y in range(max(0,min(v for u,v in p)),min(144,max(v for u,v in p))):
        xs=sorted(round(a+(y+.5-b)*(d-a)/(e-b)) for (a,b),(d,e) in edges if min(b,e)<=y<max(b,e))
        for x,X in zip(xs[::2],xs[1::2]): rect(x,y,X-x,1,c)
def line(x,y,X,Y,c):
    n=max(1,abs(X-x),abs(Y-y))
    for i in range(n+1):dot(round(x+(X-x)*i/n),round(y+(Y-y)*i/n),c)
def disk(x,y,rad,c):
    for j in range(-rad,rad+1):
        w=int((rad**2-j**2)**.5)
        rect(x-w,y+j,w*2+1,1,c)

for y in range(60):
    rect(0,y,160,1,deep if y<5 else blue if y<16 else sky if y<30 else mist)
for y,c in [(5,deep),(16,blue),(30,sky)]:
    for x in range(0,160,2): dot(x,y,c)
# Wisps above the pass
for x,y,w in [(12,19,24),(39,17,11),(118,22,35),(131,19,25),(82,27,13),(0,23,22),(49,30,18)]:
    rect(x,y,w,1,mist)
    rect(x+w//3,y-1,w//2,1,mist)
    rect(x+w+2,y,3,1,mist)
disk(98,32,12,mist)
disk(98,32,10,sun)
rect(80,36,39,1,peach)
rect(74,38,42,2,peach)
rect(77,41,33,1,sun)
for x,y in [(60,9),(73,18),(116,9),(106,14),(42,12),(12,27)]:
    dot(x,y,mist)
    if x in (73,116):
        rect(x-1,y,3,1,mist)
        rect(x,y-1,1,3,mist)
        dot(x,y,sun)
# Far ridge, then two carved faces with sunlit spurs
poly(violet,(0,53),(43,29),(61,39),(72,30),(79,37),(82,35),(93,46),(104,39),(108,41),(114,33),(160,47),(160,70),(0,70))
poly(sun,(57,45),(72,30),(71,35),(72,36),(69,37),(68,41),(67,38))
poly(peach,(72,30),(79,37),(75,35),(75,38))
poly(peach,(82,35),(83,40),(76,43))
poly(peach,(104,39),(102,44),(97,45))
poly(indigo,(-2,28),(8,31),(16,23),(20,27),(24,26),(27,23),(30,23),(38,13),(40,13),(46,20),(48,20),(54,28),(57,28),(65,38),(77,46),(86,52),(0,63))
poly(violet,(0,30),(8,32),(16,23),(11,35),(14,34),(4,44),(7,38),(0,42))
poly(sun,(16,23),(21,28),(16,33),(17,29),(14,31))
poly(violet,(10,44),(27,23),(30,23),(39,13),(34,26),(31,28),(29,35),(26,34),(19,45),(21,37),(16,42),(18,36))
poly(sun,(21,31),(27,23),(30,23),(38,13),(40,13),(46,20),(48,20),(54,28),(57,28),(65,38),(76,46),(61,40),(56,36),(51,35),(44,29),(46,34),(42,30),(38,19),(36,23),(35,21),(30,28),(29,26),(25,31),(26,28))
poly(pink,(40,17),(46,24),(45,20),(56,33),(54,32),(63,39),(51,33),(45,27))
poly(pink,(39,21),(43,31),(40,28),(38,35))
poly(violet,(35,29),(39,22),(36,36),(28,43),(32,35))
poly(violet,(44,31),(54,41),(63,44),(50,43))
poly(indigo,(89,53),(102,46),(114,32),(119,33),(128,22),(131,23),(137,16),(139,16),(150,30),(156,24),(161,28),(161,60))
poly(sun,(91,53),(114,32),(119,33),(128,22),(131,23),(137,16),(139,16),(145,24),(142,23),(138,20),(136,27),(133,28),(129,36),(129,31),(125,36),(123,35),(113,45),(117,38),(110,41))
poly(pink,(99,49),(114,32),(112,38),(120,34),(111,41))
poly(pink,(119,33),(128,22),(127,27),(136,20),(129,29),(129,26))
poly(violet,(142,23),(150,30),(156,24),(161,28),(161,41),(153,35),(155,30),(144,39),(146,33),(140,39),(144,30))
poly(violet,(137,24),(136,35),(132,37),(132,41),(125,45),(131,34))
poly(sun,(150,30),(156,24),(154,29),(159,27),(150,36),(152,31))
# The valley recedes between ranks of spruce
for y,c in [(48,periwinkle),(54,sea),(61,pine),(69,night)]:
    for x in range(160):
        h=y-int(abs(x-83)*(.12 if y<60 else .21))+r.randrange(-2,2)
        if y==69 and 45<x<122:continue
        if y==61: h+=max(0,6-abs(83-x)//4)
        rect(x,h,1,78-h,c)
        if r.randrange(3)==1: rect(x,h-r.randint(1,4),1,5,c)
rect(0,65,160,79,white)
poly(ice,(0,62),(73,66),(59,69),(73,69),(0,113))
poly(ice,(160,61),(93,66),(108,69),(86,71),(160,110))
for s in (1,-1):
    def drift(c,*points):poly(c,*[(80+s*x,y) for x,y in points])
    drift(aqua,(81,64),(41,71),(48,71),(9,86),(59,72),(81,71))
    drift(sea,(80,67),(52,70),(71,71),(24,88),(80,74))
    drift(ice,(80,78),(32,90),(62,85),(37,97),(80,84))
    drift(aqua,(80,80),(49,91),(79,85),(42,109),(80,94))
    drift(ice,(80,89),(43,117),(75,97),(67,105),(80,99))
    drift(ice,(80,111),(50,144),(67,144),(80,128))
    drift(aqua,(80,114),(63,137),(80,123))
    drift(ice,(13,79),(36,113),(34,106))
    drift(ice,(8,78),(14,99),(13,90))
    drift(ice,(28,101),(47,144),(43,139))
def fir(x,y,h):
    rect(x-1,y-h,2,h,night)
    for t in (.29,.49,.72,.9):
        w=int(t*h*.26)+1
        Y=y-h+int(h*t)
        for j in range(-w,w+1):
            a=abs(j)
            low=Y-a//3+r.randint(-1,1)
            hi=Y-w*2+a
            rect(x+j,hi,1,low-hi+1,night if j<0 else pine)
            if a<w-1:rect(x+j,hi,1,1+(w-a)//3+r.randrange(2),ice if j>=-1 else sea)
for x,y,h in [(38,65,10),(123,65,12),(46,66,7),(110,65,6),(28,67,18),(131,66,19),(19,69,24),(146,70,31),(4,75,39),(158,76,42),(13,77,20),(137,73,15)]:
    fir(x,y,h)
# Chimney and warm chalet near the bend
rect(33,53,2,6,indigo)
rect(31,59,16,8,indigo)
poly(violet,(38,59),(47,59),(47,67),(38,67))
poly(indigo,(27,61),(34,55),(44,55),(50,61))
poly(sun,(26,60),(33,54),(44,54),(50,60),(48,60),(43,56),(38,60))
for x in (32,36,42):
    rect(x,62,2,3,peach)
    rect(x,62,2,1,sun)
rect(29,67,21,1,white)
rect(25,68,18,1,sea)
for _ in range(100):
    x,y=r.randrange(160),r.randrange(70,144)
    if abs(x-80)>14:rect(x,y,r.choice([1,1,2,3]),1,ice if im[y][x]==white else white)
# Cup


def paint(x,y,rows,inks):
    for j,row in enumerate(rows):
        for i,ch in enumerate(row):
            if ch in inks:dot(x+i,y+j,inks[ch])
paint(5,4,[
'..######..',
'###****###',
'#.#****#.#',
'.##****##.',
'..##**##..',
'...####...',
'....##....',
'...####...'],{'#':mist,'*':sky})

def pack(px):
    out=[]
    for k in range(0,len(px),8):
        for b in (0,1):out.append(sum(((v>>b)&1)<<(7-i) for i,v in enumerate(px[k:k+8])))
    return bytes(out)
def dist(a,b):return sum((x-y)**2 for x,y in zip(a,b))
lookup={c:[min((dist(c,p),i) for i,p in enumerate(pal)) for pal in bgp] for c in set(sum(im,[]))}
tiles=[]
ids,attrs=bytearray(576),bytearray(576)
for y in range(18):
    for x in range(20):
        px=[lookup[im[y*8+j][x*8+i]] for j in range(8) for i in range(8)]
        n=min(range(8),key=lambda k:sum(q[k][0] for q in px))
        tile=pack([q[n][1] for q in px])
        if tile not in tiles:tiles.append(tile)
        t=511-tiles.index(tile)
        ids[y*32+x]=t&255
        attrs[y*32+x]=n+(8 if t>=256 else 0)

# Objects. Zero is transparent. Each strip occupies an even/odd tile pair.
obp=[palette('000000 '+s) for s in (
    '141e49 ff343c ffd535', # jacket
    '141e49 226ac1 82ceff', # skis
    '141e49 ff3152 ffffff', # red
    '141e49 00c99c ffffff', # mint
    '103361 12749e e6ffff', # trees
    '84cafa 51a5ee ffffff', # powder
    '143161 ffffff ffd64a', # instrument
    '142859 ffd352 e74168')]
objects=bytearray()
def obj(rows,w=8,h=16):
    assert max(map(len,rows))<=w and len(rows)<=h,(w,h,max(map(len,rows)))
    i=len(objects)//16
    src=[row.ljust(w,'.') for row in rows]+['.'*w]*(h-len(rows))
    for y in range(0,h,16):
        for x in range(0,w,8):
            objects.extend(pack(['.#xo'.index(s) for row in src[y:y+16] for s in row[x:x+8]]))
    return i
for bits in ['75557','26227','71747','71717','55711','74717','74757','71122','75757','75717']:
    rows=[''.join('xx' if int(a)&b else '..' for b in [4,2,1]) for a in bits for _ in range(2)]
    obj([''.join('x' if 0<=i<6 and 0<=j<10 and rows[j][i]=='x' else
                 '#' if any(rows[y][x]=='x' for y in range(max(0,j-1),min(10,j+2)) for x in range(max(0,i-1),min(6,i+2))) else '.'
                 for i in range(-1,7)) for j in range(-1,11)])
heart=obj(['.##..##.','#xo##xo#','#oooooo#','#oooooo#','.#oooo#.','..#oo#..','...##...'])
empty=obj(['.##..##.','#..##..#','#......#','#......#','.#....#.','..#..#..','...##...'])
# Skier seen from uphill, right turn drawn first, mirrored for left.
coat=[
'.......###.......',
'......#ooo#......',
'......#oox#......',
'.....######......',
'....#ooxxxx#.....',
'...#ooxxxxxx#....',
'...#xxxxxxxx#....',
'...##########....',
'...#oo#xx#oo#....',
'....########.....',
'....#oooooo#.....',
'...##xxxxxx##....',
'..#ox#xxxx#xo#...',
'.#oxx#xxxx#xxo#..',
'##xx#xxxxxx#xx##.',
'#xx##oooooo##xx#.']
def skier(lean,wave=False):
    grid=[['.']*32 for _ in range(32)]
    def stamp(x,y,s):
        for i,ch in enumerate(s):
            if ch!='.' and 0<=i+x<32:grid[y][i+x]=ch
    for y in range(22,28):
        k=abs(25-y)*2
        stamp(1+k,y,'o'*(30-2*k))
    for y in range(16,32):
        for side in (-1,1):
            x=16+side*(8+(y-16)//2)-(y-16)*lean//7
            if y<=26: stamp(x,y,'#' if y<25 else '###')
            x=16+side*(4+max(0,(y-22)//4))-(y-20)*lean//2
            if 20<=y:stamp(x-2,y,'#xx#' if y<30 else '.##.')
            if y<24:stamp(x-2,y,'#ox##' if y<21 else '####')
            if y in (16,17):stamp(15+side*7+lean,y,'###')
    stamp(11+lean,16,'##########')
    stamp(11+lean,17,'#xxxxxxxx#')
    stamp(11+lean,18,'#xxx##xxx#')
    stamp(12+lean,19,'########')
    for y,row in enumerate(coat):
        stamp(8+lean*(20-y)//4,y,row)
    tail=['ooox','..oxxx','...xxooxxxxx','......xxxx'] if wave else ['.......xxxxx','...xxooooox','..xooxxxx','ooxxx']
    for j,row in enumerate(tail):
        stamp(1+lean*3,(8 if wave else 10)+j,row)
    return obj([''.join(a) for a in grid],32,32)
straight,turn,flutter,carving=skier(0),skier(1),skier(0,True),skier(1,True)
tumble=obj([
'....##........#.',
'...#xx#......#x#',
'....#xx#....#x#.',
'..#..#xx####x#..',
'...#..######....',
'....###xxxx##...',
'....#oxxxxxx##..',
'...#xx######xx#.',
'..#ox#oooooo#xx#',
'..###xxxxxxxx##.',
'....#xxxxxxxx#..',
'....##########..',
'.....#ooxxxx#...',
'..ooo.######.ooo',
'.ooo...#oo#...oo',
'.......####.....'],16)
flags=[]
for h,w in [(8,4),(12,6),(16,8),(20,8),(25,8),(30,8)]:
    # Inward chevrons on the near pair. Flip the whole pennant on the left.
    if w==8:
        rows=['########','#xxxxxx#','#xxxoo##','#xxooxx#','#xooxxx#','#xxooxx#','#xxxoo##','#xxxxxx#','########']
    elif w==6:
        rows=['#####.','#xxxx#','#xoo#.', '#xxoo#','#xxxx#','#####.']
    else:
        rows=['####','#xx#','#xx#','####']
    while len(rows)<h-2:
        rows.append('#x#' if h>=20 else '##')
    rows.extend(['###','####'] if h>=16 else ['##','##'])
    flags.append(obj(rows,8,16 if h<=16 else 32))
spruces=[]
for h in (13,22,32):
    rows=[]
    for y in range(h):
        w=max(0,int((y/h)*7+(y%(h//4))/(h//4)*3-1))
        if y>=h-3:w=1
        rows.append(''.join('.' if abs(i)>w else 'o' if y<h-3 and (y<2 or (y-abs(i))%(h//4)<2) else 'x' if i>0 and y<h-3 else '#' for i in range(-8,8)))
    spruces.append(obj(rows,16,16 if h<=16 else 32))
plume=obj(['......#.','...oo..o','..#..oo.','.o..ooo.','..#ooo#o','...o##xx','ooo##x..','.oox....','.x...#..','...#....','.#......'])
streak=obj(['#','#','.#','.#','..#','..#','...#','...##','....#','....##','.....#','.....##','......#','......##','.......#'])
glint=obj(['...o','...o','..ooo','ooo#ooo','..ooo','...o','...o'])
# Paired ski grooves recede away from the direction of the turn.
groove=obj(['..#x....' if k%6!=4 else '..#.....' for k in range(16)])
diagonal=obj(['.'*min(6,k*7//16)+'#x' for k in range(16)])
arrow=obj(['...##...','..#oo#..','.#oooo#.','#oo##oo#','.##..##.'])
play=obj([
'.....######.....',
'...##xxxxxx##...',
'..#xx######xx#..',
'.#xx##o#####xx#.',
'.#x###ooo####x#.',
'#xx###ooooo##xx#',
'#xx###oooooo#xx#',
'#xx###ooooo##xx#',
'.#x###ooo####x#.',
'.#xx##o#####xx#.',
'..#xx######xx#..',
'...##xxxxxx##...',
'.....######.....'],16)
retry=obj([
'.....######.....',
'...##oooooo##.#.',
'..#ooo####ooo#o#',
'.#oo##....#oooo#',
'.#o#.....#ooooo#',
'#oo#.....#######',
'#o#.............',
'#o#..........#o#',
'#oo#........#oo#',
'.#oo#......#oo#.',
'..#oo######oo#..',
'...##oooooo##...',
'.....######.....'],16)
assert len(objects)//16<=512-len(tiles)

# Cartridge geometry and projection tables
rom=bytearray(32768)
def put(at,data):
    assert at+len(data)<=len(rom)
    rom[at:at+len(data)]=bytes(data)
def inks(pals):
    return b''.join(sum((v>>3)<<(i*5) for i,v in enumerate(col)).to_bytes(2,'little')
                    for pal in pals for col in pal)
def depth(p):
    return round(8*p/208+44*(p/208)**3) if p<=208 else 52+round(.70*(p-208)+.014*(p-208)**2)
def size(p):
    return min(5,depth(p)//11)
for p in range(256):
    z=depth(p)
    k=size(p)
    h=[8,12,16,20,25,30][k]
    put(0x5200+p,[min(180,64+z-h+16)])
    put(0x5300+p,[flags[k]])
    put(0x5600+p,[min(170,64+z+16-6) if p<200 else 0])
    for n in range(9):
        for side in (-1,1):
            x=80+round(((n-4)*10+side*23)*(.08+.92*z/52))
            # Anchor on inner edge. Keep the poles from wrapping.
            put(0x4000+n*512+256*(side>0)+p,[max(0,min(168,x+4+side*4))])
# A run of sweeping turns, then slaloms with a few rests.
course=[4,1,4,7,4,1,3,6,8,5,2,4,7,3,0,5]
while len(course)<256:
    new=r.randrange(9)
    if 2<=abs(new-course[-1])<=5:course.append(new)
put(0x5400,[64+2*n for n in course])
put(0x5500,[80+10*(n-4) for n in course])
# Frames of passing trees and ice flecks. Reserve 64 bytes per phase.
for p in range(128):
    buf=[]
    for s,offset in [(-1,0),(1,49)]:
        z=depth(2*((p+offset)%128))
        n=0 if z<13 else 1 if z<29 else 2
        y=65+z-[13,22,32][n]
        x=80+s*(19+round(z*1.07))
        for i in range(4):
            visible=i<2 or n>0
            buf.extend([16+y+16*(i//2) if visible else 0,max(0,min(168,x+8*(i%2))),spruces[n]+i*2,4])
    for i in range(7):
        z=depth(2*((p+i*17)%128))
        s=1 if i%2 else -1
        x=80+round(s*(4+z*[.42,.86,.71,.3,1.2,1.04,.14][i]))
        buf.extend([min(175,73+z) if z>8 else 0,max(0,min(168,x+4)),streak if z>26 else glint,5+(32 if s<0 else 0)])
    put(0x5800+64*p,buf)
# Stream 64 cells from ROM each vblank. The slope widens below the pass.
# Only use bank zero for these cells so changing a tile number is enough.
cells=[(x,y) for y,w in enumerate((2,2,3,3,4,4,4,5,5),9) for x in range(10-w,10+w)]
assert len(cells)==64
powder=[]
for x,y in cells:
    attrs[y*32+x]=6
for f in range(64):
    frame={}
    for i in range(36):
        z=depth(4*((f+i*13)%64))
        u=(i*17%37-18)/26
        x=80+round((16+z)*u)
        y=70+z
        a,b=x//8,y//8
        if (a,b) not in cells:continue
        # Quantize the direction, length and origin within each tile.
        side=1 if x>=80 else -1
        j=0 if y%8<4 else 3
        k=(1 if x%8<4 else 4)+(1 if side<0 else 0)
        pix=[0]*64
        for t in range(2+(z>20)+(z>40)+(z>56)):
            ix=k+side*(t//2 if abs(u)>.29 else 0)
            pix[8*(j+t)+ix]=1
            if t==3:pix[8*(j+t)+ix+side]=1
        frame[a,b]=pack(pix)
    for i,cell in enumerate(cells):
        tile=frame.get(cell,bytes(16))
        if tile not in powder:powder.append(tile)
        put(0x3000+f*64+i,[len(objects)//16+powder.index(tile)])
objects.extend(b''.join(powder))
assert len(objects)//16<=512-len(tiles)

# SM83 emitter. Address fixups are absolute, all code runs in bank 0.
pc=0x150
labels={}
fixups=[]
def emit(*data):
    global pc
    put(pc,data)
    pc+=len(data)
def mark(label):
    assert label not in labels
    labels[label]=pc
def ref(op,dest):
    if isinstance(dest,str):
        fixups.append((pc+1,dest))
        dest=0
    emit(op,dest&255,dest>>8)
def jp(dest,when=0xc3):ref(when,dest)
NZ,Z,NC,C=0xc2,0xca,0xd2,0xda
def call(dest):ref(0xcd,dest)
def lda(addr):ref(0xfa,addr)
def sta(addr):ref(0xea,addr)
def imm(a):emit(0x3e,a&255)
def setval(addr,a):imm(a);sta(addr)
def io(reg,a):imm(a);emit(0xe0,reg)
def add(n):emit(0xc6,n&255)
def cmp(n):emit(0xfe,n)
def hl(addr):ref(0x21,addr)
def copy(src,dst,count):
    hl(src);ref(0x11,dst)
    if count%16==0:
        ref(1,count//16);call('bulk')
    else:
        ref(1,count);call('copy')
def tick(addr):hl(addr);emit(0x34,0x7e)
def blob(name,data):
    global pc
    mark(name)
    put(pc,data)
    pc+=len(data)

# Work RAM. C000 is the shadow OAM page.
O=0xc000
MODE,TIME,P,X,V,G,LIFE,SPEED,HIT,KEYS,PREV,DIR,PULSE,D0,D1,D2,D3,INK,Y,T,L,R,FX=range(0xc100,0xc117)
mark('boot')
emit(0xf3,0x31,0xfe,0xff,0xaf,0xe0,0x0f,0xe0,0xff)
emit(0xf0,0x40,0xcb,0x7f);jp('lcdOff',Z)
mark('lcdWait')
emit(0xf0,0x44);cmp(144);jp('lcdWait',C)
mark('lcdOff')
io(0x40,0);io(0x42,0);io(0x43,0);io(0x4f,0)
hl(O);ref(1,512)
mark('clear')
emit(0xaf,0x22,0x0b,0x78,0xb1);jp('clear',NZ)
copy('dma',0xff80,10)
copy('sprites',0x8000,len(objects))
nt=len(tiles)-256
copy('land',0x9000-nt*16,nt*16)
copy('map',0x9800,len(ids))
io(0x4f,1)
copy('land1',0x8000,4096)
copy('attr',0x9800,len(attrs))
io(0x4f,0)
for reg,name in [(0x68,'bg'),(0x6a,'obj')]:
    io(reg,128);hl(name);emit(6,64);mark('pal'+name)
    emit(0x2a,0xe0,reg+1,5);jp('pal'+name,NZ)
io(0x26,128);io(0x24,0x77);io(0x25,0xff)
call('reset');setval(MODE,0);call('draw')
call('ice');call(0xff80)
io(0x40,0x97)
mark('frame')
emit(0xf0,0x44);cmp(144);jp('frame',NC)
mark('sync')
emit(0xf0,0x44);cmp(144);jp('sync',C)
call(0xff80);call('ice')
tick(TIME)
lda(KEYS);sta(PREV)
for select,target in [(0x20,DIR),(0x10,KEYS)]:
    io(0,select)
    for _ in range(4):emit(0xf0,0)
    emit(0x2f,0xe6,15);sta(target)
io(0,0x30)
for timer in [HIT,PULSE]:
    hl(timer);emit(0x7e,0xb7,0x28,1,0x35)
lda(MODE);cmp(1);jp('run',Z)
lda(PREV);emit(0x2f,0x47);lda(KEYS);emit(0xa0,0xe6,9);jp('show',Z)
call('reset')
call('launch')
jp('show')
mark('run')
call('steer')
lda(SPEED);emit(0x47);lda(P);emit(0x80);sta(P)
cmp(128);jp('same',C)
add(-128);sta(P);tick(G)
cmp(9);jp('faster',Z)
cmp(25);jp('fastest',Z)
jp('show')
mark('faster');setval(SPEED,3);jp('show')
mark('fastest');setval(SPEED,4);jp('show')
mark('same')
cmp(80);jp('show',C)
emit(0x90);cmp(80);jp('show',NC)
lda(G);emit(0x6f,0x26,0x55,0x46);lda(X);emit(0x90)
add(23);cmp(47);jp('miss',NC)
setval(PULSE,14);call('chime')
for addr in [D3,D2,D1,D0]:
    tick(addr);cmp(10);jp('show',C);emit(0x36,0)
jp('show')
mark('miss')
setval(HIT,24);call('thud')
hl(LIFE);emit(0x35);jp('show',NZ)
setval(MODE,2);call('fall')
mark('show')
call('draw');jp('frame')
mark('reset')
emit(0xaf)
for addr in [G,HIT,PULSE,D0,D1,D2,D3,V]:sta(addr)
setval(P,24);setval(MODE,1);setval(SPEED,2);setval(LIFE,3);setval(X,80)
emit(0xc9)
# Ease towards two pixels per frame. Brake through zero on reversal.
mark('steer')
lda(DIR);emit(0xe6,3);cmp(1);jp('east',Z);cmp(2);jp('west',Z)
lda(V);emit(0xb7,0xc8);cmp(128);jp('drag',C)
emit(0x3c);jp('move')
mark('drag');emit(0x3d);jp('move')
mark('east')
lda(V);cmp(10);jp('move',Z);cmp(128);jp('accel',C);add(2)
mark('accel');emit(0x3c);jp('move')
mark('west')
lda(V);cmp(246);jp('move',Z);cmp(128);jp('decel',NC);add(-2)
mark('decel');emit(0x3d)
mark('move')
sta(V);emit(0x47,0xcb,0x7f);jp('positive',Z)
add(3)
mark('positive')
emit(0xcb,0x2f,0xcb,0x2f,0x47);lda(X);emit(0x80)
cmp(32);jp('low',C);cmp(129);jp('ok',C)
imm(128);jp('limit')
mark('low');imm(32)
mark('limit');emit(0x47,0xaf);sta(V);emit(0x78)
mark('ok');sta(X);emit(0xc9)
# Short APU gestures
for name,freq,envelope,sweep in [('launch',1550,0x93,0x26),('chime',1810,0xa2,0x16),('fall',1200,0xe3,0x2b)]:
    mark(name)
    for reg,val in enumerate([sweep,0x80,envelope,freq&255,128+(freq>>8)],16):io(reg,val)
    emit(0xc9)
for name,decay,pitch in [('thud',0xd3,0x45),('carve',0x41,0x23)]:
    mark(name);io(0x21,decay);io(0x22,pitch);io(0x23,128);emit(0xc9)
def sprite(i,y,x,t,pal):
    hl(O+i*4)
    for field in (y,x,t,pal):
        if isinstance(field,tuple):
            lda(field[0])
            if field[1]:add(field[1])
        else:imm(field)
        emit(0x22)
mark('draw')
# HUD. Flash the digits in gold on each clear.
lda(PULSE);emit(0xb7);imm(6);emit(0x28,2);imm(7);sta(INK)
for i in range(4):
    lda(D0+i);emit(0x87);sta(T)
    sprite(14+i,18,25+i*8,(T,0),(INK,0))
for i in range(3):
    lda(LIFE);cmp(i+1);imm(empty);emit(0x38,2);imm(heart);sta(T)
    sprite(18+i,21,134+i*10,(T,0),7)
# Project the two gates. OAM priority keeps the skier in front.
for i in [0,1]:
    lda(P);add(128*(1-i));emit(0x6f,0x26,0x52,0x7e);sta(Y)
    emit(0x24,0x7e);sta(T)
    lda(G);add(i);emit(0x5f,0x16,0x54,0xe6,1);add(2);sta(INK)
    emit(0x1a,0x67,0x7e);sta(L);emit(0x24,0x7e);sta(R)
    for j in range(2):
        sprite(8+i*4+j,(Y,0),(R if j else L,0),(T,0),(INK,0 if j else 32))
    if not i:
        lda(T);cmp(flags[3]);jp('short',C)
        for j in range(2):
            sprite(10+j,(Y,16),(R if j else L,0),(T,2),(INK,0 if j else 32))
        jp('far')
        mark('short');emit(0xaf);sta(O+40);sta(O+44)
        mark('far')
        # The average needs the carry bit at the right edge.
        lda(L);hl(R);emit(0x86,0x1f);sta(0xc119)
        lda(P);add(128);emit(0x6f,0x26,0x56,0x7e);sta(0xc118)
# Trees and spray
lda(P);emit(0x6f,0x26,0)
for _ in range(6):emit(0x29)
ref(0x11,0x5800);emit(0x19);ref(0x11,O+25*4);ref(1,60);call('copy')
sprite(21,(0xc118,0),(0xc119,0),arrow,6)
emit(0xaf)
for i in [33,22,23,24]:sta(O+i*4)
lda(MODE);cmp(2);jp('down',Z);emit(0xb7);jp('active',NZ)
lda(TIME);emit(0xe6,0x10,0xcb,0x3f,0xcb,0x3f,0xcb,0x3f);sta(FX)
for i in range(2):sprite(23+i,(FX,143),80+i*8,play+i*2,6)
jp('upright')
mark('active')
lda(V);add(4);cmp(9);jp('straightSnow',C)
lda(V);cmp(128);jp('leftSnow',NC)
for i in range(2):sprite(23+i,141,(X,-11+14*i),diagonal,37)
jp('spray')
mark('leftSnow')
for i in range(2):sprite(23+i,141,(X,7+14*i),diagonal,5)
jp('spray')
mark('straightSnow')
for i in range(2):sprite(23+i,141,(X,-1+12*i),groove,5)
mark('spray')
lda(TIME);emit(0xe6,6);sta(FX)
for i in range(2):
    sprite(22 if i else 33,(FX,132),(X,-10 if not i else 18),plume,5+(0 if not i else 32))
lda(HIT);emit(0xb7);jp('noHit',Z)
emit(0xe6,4);jp('upright',Z)
setval(INK,6);jp('pose')
mark('noHit')
lda(V);add(4);cmp(9);jp('upright',C)
lda(TIME);emit(0xe6,15);jp('silent',NZ);call('carve')
mark('silent')
lda(V);cmp(128);jp('left',NC)
setval(INK,0);setval(T,turn);jp('render')
mark('left');setval(INK,32);setval(T,turn);jp('render')
mark('upright')
setval(INK,0)
mark('pose')
setval(T,straight)
mark('render')
lda(TIME);emit(0xe6,8);jp('still',Z)
lda(T);add(flutter-straight);sta(T)
mark('still')
for j in range(8):
    lda(INK);emit(0xe6,32);imm(j%4*2);emit(0x28,2);imm(6-j%4*2)
    hl(T);emit(0x86);add(8*(j//4));sta(FX)
    sprite(j,109+16*(j//4),(X,-8+j%4*8),(FX,0),(INK,j//4))
emit(0xc9)
mark('down')
emit(0xaf);sta(O+21*4)
for j in range(2):
    sprite(j,121,(X,j*8),tumble+j*2,0)
    sprite(23+j,94,80+j*8,retry+2*j,6)
emit(0xaf)
for i in range(2,8):sta(O+4*i)
emit(0xc9)
mark('ice')
lda(P);emit(0xcb,0x3f,0x6f,0x26,0)
for _ in range(6):emit(0x29)
ref(0x11,0x3000);emit(0x19)
for i,(x,y) in enumerate(cells):
    if i==0 or cells[i-1][1]!=y:ref(0x11,0x9800+32*y+x)
    emit(0x2a,0x12,0x13)
emit(0xc9)
mark('bulk')
for _ in range(16):emit(0x2a,0x12,0x13)
emit(0x0b,0x78,0xb1);jp('bulk',NZ)
emit(0xc9)
mark('copy')
emit(0x2a,0x12,0x13,0x0b,0x78,0xb1);jp('copy',NZ)
emit(0xc9)
blob('dma',[0x3e,0xc0,0xe0,0x46,0x3e,40,0x3d,0x20,0xfd,0xc9])
blob('sprites',objects)
blob('bg',inks(bgp));blob('obj',inks(obp))
blob('map',ids);blob('attr',attrs)
blob('land',b''.join(reversed(tiles[256:])))
blob('land1',b''.join(reversed(tiles[:256])))
# Resolve data references after placing the art.
for pos,name in fixups:
    dest=labels[name]
    put(pos,[dest&255,dest>>8])
assert pc<=0x3000,hex(pc)
# Logo area stays zero for a boot ROM that skips validation.
put(0x100,[0,0xc3,0x50,1])
put(0x134,b'DRIFT')
put(0x143,[0xc0,0,0,0,0,0,0,1,0,0])
rom[0x14d]=(-sum(rom[0x134:0x14d])-25)&255
put(0x14e,(sum(rom)&65535).to_bytes(2,'big'))
Path('Drift.gb').write_bytes(rom)
