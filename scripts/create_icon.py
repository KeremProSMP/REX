from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)
S = 4
im = Image.new("RGBA", (256*S,256*S), (0,0,0,0))
d = ImageDraw.Draw(im)

def poly(points, fill, outline=None, width=1):
    pts=[(int(x*S),int(y*S)) for x,y in points]
    d.polygon(pts,fill=fill,outline=outline,width=width*S if outline else 1)

def ellipse(box,fill,outline=None,width=1):
    d.ellipse(tuple(int(v*S) for v in box),fill=fill,outline=outline,width=width*S if outline else 1)

d.rounded_rectangle((5*S,5*S,251*S,251*S),radius=54*S,fill="#0b101b",outline="#ef233c",width=5*S)
ellipse((25,25,231,231),"#111827","#3c4658",3)
poly([(31,103),(48,24),(111,68),(128,55),(145,68),(208,24),(225,103),(215,161),(187,207),(128,239),(69,207),(41,161)],"#e51f36","#ff5267",3)
poly([(48,39),(63,108),(92,94),(111,68)],"#080c14")
poly([(208,39),(193,108),(164,94),(145,68)],"#080c14")
poly([(47,112),(87,93),(119,123),(108,169),(68,190),(39,157)],"#9e1026")
poly([(209,112),(169,93),(137,123),(148,169),(188,190),(217,157)],"#9e1026")
poly([(62,125),(102,109),(128,138),(113,190),(78,205),(49,164)],"#f12b43")
poly([(194,125),(154,109),(128,138),(143,190),(178,205),(207,164)],"#f12b43")
poly([(58,137),(105,126),(119,143),(91,151),(70,148)],"#ffffff")
poly([(198,137),(151,126),(137,143),(165,151),(186,148)],"#ffffff")
poly([(76,140),(103,135),(111,142),(91,146)],"#080c14")
poly([(180,140),(153,135),(145,142),(165,146)],"#080c14")
poly([(75,169),(110,155),(128,170),(146,155),(181,169),(163,203),(128,222),(93,203)],"#f3f4f6")
poly([(108,181),(128,174),(148,181),(128,194)],"#080c14")
poly([(128,194),(128,213),(111,202)],"#cbd5e1")
poly([(128,194),(145,202),(128,213)],"#cbd5e1")
poly([(128,72),(148,105),(128,133),(108,105)],"#ff3b50")
poly([(128,87),(136,105),(128,116),(120,105)],"#b20f28")
im=im.resize((256,256),Image.Resampling.LANCZOS)
im.save(ASSETS/"rex-logo.png")
im.save(ASSETS/"rex.ico",format="ICO",sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
print("REX logo and icon created.")
