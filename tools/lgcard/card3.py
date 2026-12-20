# Legrand TX3 card, same frame as PP-0058 (2P). usage: card3.py POLES ARWORD out_prefix a=src b=src c=src
import base64,glob,sys,cv2,numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
S='/home/claude/petra-store/';O='/home/claude/lgcard/'
REF=np.array(Image.open(S+'img/products/legrand-tx3-2p-a.webp').convert('RGB'))
def b(p,m): return f'data:{m};base64,'+base64.b64encode(open(p,'rb').read()).decode()
AR=[f for f in glob.glob(S+'fonts/*') if 'rab' in f.lower()]
face=''.join(f"@font-face{{font-family:AR;font-weight:100 900;src:url({b(f,'font/woff2')})}}" for f in AR[:1])
css=face+'''*{box-sizing:border-box;margin:0}body{width:1200px;height:1200px;position:relative;overflow:hidden;font-family:"Liberation Sans",AR,sans-serif;color:#1a1a1a;background:linear-gradient(#FAFBFC,#EEF0F3)}
.ar{position:absolute;left:62px;bottom:72px;width:510px;font:700 31px "Liberation Sans",AR;text-align:right;direction:rtl}.en{position:absolute;left:62px;bottom:24px;font-size:33px;color:#333}
.pl{position:absolute;right:54px;bottom:34px;display:flex;gap:14px;font-weight:700;font-size:34px}.pl i{font-style:normal;border-radius:40px;height:62px;display:flex;align-items:center;padding:0 28px;background:#c99a1f;color:#fff}.pl i+i{background:#141417;color:#e8b733}'''
def cut(src,tol,sh=False):
  im=cv2.imread(src);h,w=im.shape[:2];ff=np.zeros((h+2,w+2),np.uint8);t=im.copy()
  for p in ((0,0),(w-1,0),(0,h-1),(w-1,h-1),(w//2,0),(w//2,h-1),(0,h//2),(w-1,h//2)):
    cv2.floodFill(t,ff,p,(0,0,0),(tol,)*3,(tol,)*3,4|cv2.FLOODFILL_FIXED_RANGE|cv2.FLOODFILL_MASK_ONLY|(255<<8))
  m=255-ff[1:-1,1:-1];m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
  n,lab,st,_=cv2.connectedComponentsWithStats(m);k=1+np.argmax(st[1:,4]);m=np.where(lab==k,255,0).astype(np.uint8)
  g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY);rs=((g<200)&(m>0)).sum(1);bot=np.where(rs>0.25*rs.max())[0].max();m[bot+2:]=0;zz=m[bot-80:bot+2]
  if sh: zz[g[bot-80:bot+2]>192]=0
  m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5),np.uint8));n,lab,st,_=cv2.connectedComponentsWithStats(m);k=1+np.argmax(st[1:,4]);m=np.where(lab==k,255,0).astype(np.uint8)
  core=cv2.erode(m,np.ones((3,3),np.uint8));a=cv2.GaussianBlur(core,(3,3),0)
  Y,X=np.where(a>0);o=np.dstack([im,a])[Y.min():Y.max()+1,X.min():X.max()+1]
  return o
def card(o,poles,word,out,H=700,BOT=1040):
  s=H/o.shape[0];o=cv2.resize(o,(round(o.shape[1]*s),H),interpolation=cv2.INTER_AREA);f=out+'_cut.png';cv2.imwrite(f,o)
  w=o.shape[1];sw=int(w*0.88)
  mid=f'''<div style="position:absolute;left:{600-sw//2}px;top:{BOT-28}px;width:{sw}px;height:44px;border-radius:50%;background:#555;opacity:.42;filter:blur(17px)"></div>
<img src="{b(f,'image/png')}" style="position:absolute;left:{600-w//2}px;top:{BOT-H}px">'''
  h=f'''<meta charset=utf8><style>{css}</style>{mid}<div class=ar>قاطع كهربائي {word} – <bdi>AC</bdi></div><div class=en>AC Miniature Circuit Breaker (MCB)</div><div class=pl><i>6A – 63A</i><i>{poles}</i></div>'''
  return h
if __name__=='__main__':
  poles,word,pre=sys.argv[1:4];jobs=[a.split('=',1) for a in sys.argv[4:]]
  with sync_playwright() as p:
    br=p.chromium.launch();g=br.new_page(viewport={'width':1200,'height':1200})
    for k,src in jobs:
      sh=k.endswith('s');k=k.rstrip('s');tol=int(k[1:]) if len(k)>1 else 8;k=k[0]
      out=O+pre+'-'+k;g.set_content(card(cut(src,tol,sh),poles,word,out));g.evaluate('document.fonts.ready');g.wait_for_timeout(400)
      g.screenshot(path=out+'.png');im=np.array(Image.open(out+'.png').convert('RGB'));im[:250]=REF[:250]
      Image.fromarray(im).save(out+'.png');Image.fromarray(im).save(out+'.webp',quality=96);print(out)
    br.close()
