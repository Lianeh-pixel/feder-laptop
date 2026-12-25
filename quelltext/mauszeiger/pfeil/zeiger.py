import io, sys, os
import cairosvg
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from gen import font

ARROWS={
 "A":("A  Klassisch mit Stiel","M5,3.5 L5,24 L10,19.6 L13.4,27.4 L16.6,26 L13.3,18.4 L20,18.4 Z"),
 "B":("B  Kompakt ohne Stiel","M5,3.5 L5,23 L10.6,17.9 L19.5,17.9 Z"),
 "C":("C  Schlanker Pfeil","M5,3.5 L8.8,24.5 L12.2,16.4 L21,13.2 Z"),
}
def arrow(path,px,rnd=2.6):
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px}" viewBox="0 0 32 32"><path d="{path}" fill="#fff" stroke="#fff" stroke-width="{rnd}" stroke-linejoin="round"/></svg>'
    img=Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert("RGBA")
    s=px/32; mask=img.split()[3]
    sh=mask.filter(ImageFilter.GaussianBlur(1.4*s)).point(lambda a:min(255,int(a*0.75)))
    off=Image.new("L",(px,px),0); off.paste(sh,(0,round(0.8*s)))
    L=Image.new("RGBA",(px,px),(0,0,0,0)); L.putalpha(off)
    return Image.alpha_composite(L,img)
if __name__=="__main__":
    W=1500; H=760
    im=Image.new("RGB",(W,H),(255,255,255)); d=ImageDraw.Draw(im)
    d.text((40,30),"Zeiger: normaler Pfeil, abgerundet (weiß, ohne Rand, Schatten wie Punkt)",font=font(30,"SemiBold"),fill=(31,43,45))
    d.text((40,76),"Je Variante: groß (4×) und echte Größe. Geklickt wird an der Spitze.",font=font(19,"Regular"),fill=(100,115,115))
    for c,k in enumerate("ABC"):
        name,path=ARROWS[k]; x0=40+c*480
        d.text((x0,130),name,font=font(22,"SemiBold"),fill=(31,43,45))
        for r,bg in enumerate([(244,246,246),(31,43,45)]):
            y0=180+r*280
            d.rounded_rectangle((x0,y0,x0+440,y0+260),radius=24,fill=bg)
            b=arrow(path,192); im.paste(b,(x0+40,y0+34),b)
            s=arrow(path,48); im.paste(s,(x0+280,y0+70),s)
            s=arrow(path,64); im.paste(s,(x0+340,y0+140),s)
            d=ImageDraw.Draw(im)
    im.save(sys.argv[1])
