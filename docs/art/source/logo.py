import sys
from collections import Counter
from PIL import Image
src, outdir = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGB')
# classify every source pixel at full resolution
CLASSES = {'clear':(255,255,255),'black':(0,0,0),'grey':(96,96,96),'gold':(209,171,105)}
OUT = {'black':(22,20,28,255),'grey':(104,104,114,255),'gold':(214,174,104,255)}
W,H = im.size; px = im.load()
lab = [[min(CLASSES, key=lambda k: sum((a-b)**2 for a,b in zip(px[x,y],CLASSES[k]))) for x in range(W)] for y in range(H)]
# bbox of non-clear
xs=[x for y in range(H) for x in range(W) if lab[y][x]!='clear']; ys=[y for y in range(H) for x in range(W) if lab[y][x]!='clear']
x0,x1,y0,y1=min(xs),max(xs)+1,min(ys),max(ys)+1
s=max(x1-x0,y1-y0); cx=(x0+x1)/2; cy=(y0+y1)/2; x0=cx-s/2; y0=cy-s/2
def get(x,y):
    xi,yi=int(x),int(y)
    return lab[yi][xi] if 0<=xi<W and 0<=yi<H else 'clear'
def pixelate(n, outline=True):
    pad = 1 if outline else 0
    inner = n-2*pad
    out = Image.new('RGBA',(n,n),(0,0,0,0)); o=out.load()
    step = s/inner
    for ty in range(inner):
        for tx in range(inner):
            c=Counter()
            for sy in range(4):
                for sx in range(4):
                    c[get(x0+(tx+(sx+.5)/4)*step, y0+(ty+(sy+.5)/4)*step)]+=1
            k,_=c.most_common(1)[0]
            if k=='clear' and c['clear']<10:  # mostly filled but split: keep the strongest colour
                k=max((kk for kk in c if kk!='clear'), key=lambda kk:c[kk])
            if k!='clear': o[tx+pad,ty+pad]=OUT[k]
    if outline:  # 1px dark rim so it reads on grass
        filled={(x,y) for y in range(n) for x in range(n) if o[x,y][3]}
        for (x,y) in list(filled):
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                q=(x+dx,y+dy)
                if 0<=q[0]<n and 0<=q[1]<n and q not in filled: o[q]=OUT['black']
    return out
for n in (64,32,16):
    p=pixelate(n, outline=n>=32)
    p.save(f'{outdir}/helmet_{n}.png')
    p.resize((n*8,n*8),Image.NEAREST).save(f'{outdir}/helmet_{n}_preview.png')
print('done', s)
