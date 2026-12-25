import os, sys, struct, math
from PIL import Image, ImageFilter
from gen import VAR, shapes, render_svg

SIZES=[24,30,32,36,40,48,56,60,64,72,96,128]
FRAMES=24; DELAY=35

def cur(st,px,phase=0.0):
    v=VAR["A"]; scale=px/32
    mask=render_svg(shapes(v,st,phase,solid=True),px).split()[3]
    sh=mask.filter(ImageFilter.GaussianBlur(1.4*scale)).point(lambda a:min(255,int(a*0.75)))
    off=Image.new("L",(px,px),0); off.paste(sh,(0,round(0.8*scale)))
    L=Image.new("RGBA",(px,px),(0,0,0,0)); L.putalpha(off)
    return Image.alpha_composite(L,render_svg(shapes(v,st,phase),px))

def xcursor(images,path):
    # images: list of (nominal, PIL RGBA, delay)
    n=len(images); hdr=16; pos=hdr+n*12
    toc=b""; chunks=b""
    for item in images:
        nom,im,delay=item[:3]; w,h=im.size
        hx,hy=(item[3],item[4]) if len(item)>4 else (w//2,h//2)
        toc+=struct.pack("<III",0xfffd0002,nom,pos+len(chunks))
        px=bytearray()
        for r,g,b,a in im.get_flattened_data():
            px+=struct.pack("<I",(a<<24)|((r*a//255)<<16)|((g*a//255)<<8)|(b*a//255))
        chunks+=struct.pack("<IIIIIIIII",36,0xfffd0002,nom,1,w,h,hx,hy,delay)+bytes(px)
    with open(path,"wb") as f:
        f.write(b"Xcur"+struct.pack("<III",hdr,0x10000,n)+toc+chunks)

NAMES={
 "normal":["default","left_ptr","arrow","top_left_arrow","right_ptr","context-menu","help","question_arrow","whats_this","left_ptr_help",
           "copy","alias","dnd-copy","dnd-link","dnd-ask","dnd-none","no-drop","not-allowed","crossed_circle","forbidden","circle",
           "crosshair","cross","tcross","cross_reverse","diamond_cross","cell","plus","zoom-in","zoom-out","X_cursor","pirate","pencil","draft",
           "center_ptr","color-picker","target","dotbox","icon","link","5c6cd98b3f3ebcb1f9c7f1c204630408","d9ce0ab605698f320427677b458ad60b",
           "1081e37283d90000800003c07f3ef6bf","6407b0e94181790501fd1e167b474872","640fb0e74195791501fd1ed57b41487f","3085a0e285430894940527032f8b26df",
           "a2a266d0498c3104214a47bd64ab0fc8","b66166c04f8c3109214a4fbd64a50fc8","03b6e0fcb3499374a867c041f52298f0"],
 "link":["pointer","hand","hand1","hand2","pointing_hand","9d800788f1b08800ae810202380a0822","e29285e634086352946a0e7090d73106"],
 "text":["text","xterm","ibeam","vertical-text"],
 "wait":["wait","watch"],
 "progress":["progress","left_ptr_watch","half-busy","3ecb610c1bf2410f44200f48c40d3599","08e8e1c95fe2fc01f976f1e063a24ccd","00000000000000020006000e7e9ffc3f"],
 "ew":["ew-resize","e-resize","w-resize","col-resize","sb_h_double_arrow","h_double_arrow","size_hor","left_side","right_side","split_h",
       "028006030e0e7ebffc7f7070c0600140","14fef782d02440884392942c11205230"],
 "ns":["ns-resize","n-resize","s-resize","row-resize","sb_v_double_arrow","v_double_arrow","size_ver","top_side","bottom_side","split_v","double_arrow",
       "00008160000006810000408080010102","2870a09082c103050810ffdffffe0204"],
 "nwse":["nwse-resize","nw-resize","se-resize","size_fdiag","bd_double_arrow","top_left_corner","bottom_right_corner","c7088f0f3e6c8088236ef8e1e3e70000"],
 "nesw":["nesw-resize","ne-resize","sw-resize","size_bdiag","fd_double_arrow","top_right_corner","bottom_left_corner","fcf1c3c7cd4491d801f1e1c78f100000"],
 "move":["move","fleur","all-scroll","grab","grabbing","dnd-move","size_all","openhand","closedhand","dragging","4498f0e0c1937ffe01fd06f973665830",
         "9081237383d90e509aa00f00170e968f","fcf21c00b30f7e3f83fe0dfd12e71cff"],
}

def main():
    out=sys.argv[1]; d=os.path.join(out,"Punkt","cursors"); os.makedirs(d,exist_ok=True)
    for st,names in NAMES.items():
        imgs=[]
        for s in SIZES:
            if st in ("wait","progress"):
                for k in range(FRAMES): imgs.append((s,cur(st,s,k/FRAMES),DELAY))
            else: imgs.append((s,cur(st,s),0))
        xcursor(imgs,os.path.join(d,names[0]))
        for n in names[1:]:
            p=os.path.join(d,n)
            if os.path.lexists(p): os.remove(p)
            os.symlink(names[0],p)
    with open(os.path.join(out,"Punkt","index.theme"),"w") as f:
        f.write("[Icon Theme]\nName=Punkt\nComment=Runder Punkt-Zeiger, weiß mit kräftigem Schatten (Feder)\nInherits=Adwaita\n")
    print("ok", len(os.listdir(d)))

if __name__=="__main__": main()
