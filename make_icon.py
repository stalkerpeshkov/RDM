import struct,zlib,math
def rounded(x,y,l,t,r,b,rad):
    a=max(l+rad-x,0,x-(r-rad));c=max(t+rad-y,0,y-(b-rad))
    return l<=x<=r and t<=y<=b and a*a+c*c<=rad*rad
def seg(x,y,ax,ay,bx,by,w):
    dx=bx-ax;dy=by-ay;u=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)))
    return (x-ax-u*dx)**2+(y-ay-u*dy)**2<=w*w
def pixel(x,y):
    if not rounded(x,y,6,6,250,250,62):return (0,0,0,0)
    color=(170,140,255,255)
    if rounded(x,y,15,15,241,241,54):color=(33,27,57,255)
    if rounded(x,y,46,39,210,143,27):color=(165,138,255,255)
    if 112<=x<=157 and abs(y-91)<=26*(157-x)/45:color=(33,27,57,255)
    if seg(x,y,128,135,128,198,8) or seg(x,y,96,174,128,206,8) or seg(x,y,128,206,160,174,8):color=(233,227,255,255)
    if rounded(x,y,77,220,179,232,6):color=(165,138,255,255)
    return color
def chunk(tag,data):
    return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)
def png(n):
    rows=[]
    for y in range(n):
        row=bytearray([0])
        for x in range(n):
            cs=[pixel((x+a)*256/n,(y+b)*256/n) for a,b in ((.25,.25),(.75,.25),(.25,.75),(.75,.75))]
            a=sum(c[3] for c in cs);rgb=[round(sum(c[i]*c[3] for c in cs)/a) if a else 0 for i in range(3)]
            row.extend(rgb+[a//4])
        rows.append(row)
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",n,n,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(b"".join(rows),9))+chunk(b"IEND",b"")
sizes=[16,24,32,48,64,128,256]
blobs=[png(s) for s in sizes];offset=6+16*len(sizes);directory=[]
for s,b in zip(sizes,blobs):
    directory.append(struct.pack("<BBBBHHII",s%256,s%256,0,0,1,32,len(b),offset));offset+=len(b)
with open("rin.ico","wb") as f:f.write(struct.pack("<HHH",0,1,len(sizes))+b"".join(directory)+b"".join(blobs))
