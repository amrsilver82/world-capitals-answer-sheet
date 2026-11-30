from pathlib import Path
import base64, hashlib, json, re, io, math, subprocess, sys, time
import cairosvg
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright
d=Path("flag-review/2026-11-30")
h=(d/"owner-approval.html").read_text()
verified=json.loads((d/"embedded-image-verification.json").read_text())
pat=r'<img src="data:image/svg\+xml;base64,([^"]+)" alt="([^"]+)">'
matches=list(re.finditer(pat,h))
assert len(matches)==8
folder=d/"review-png"
folder.mkdir(exist_ok=True)
records=[]
for m,v in zip(matches,verified["images"]):
 raw=base64.b64decode(m.group(1),validate=True)
 assert hashlib.sha256(raw).hexdigest()==v["sha256"],v
 ratios={"BS":[4/3,2],"KR":[4/3,1.5],"KP":[4/3,1.65],"OM":[2,1.75]}
 ratio=ratios[v["country"]][v["kind"]=="candidate"]
 width=840
 height=round(width/ratio)
 png=cairosvg.svg2png(bytestring=raw,output_width=width,output_height=height)
 im=Image.open(io.BytesIO(png)).convert("RGBA")
 assert im.getbbox() and len(im.getcolors(im.width*im.height))>2
 bg=Image.new("RGBA",im.size,"white");bg.alpha_composite(im)
 im=bg.convert("RGB")
 name=v["country"].lower()+"-"+v["kind"]+".png"
 im.save(folder/name,optimize=True)
 records.append(dict(v,png="review-png/"+name,width=width,height=height,png_sha256=hashlib.sha256((folder/name).read_bytes()).hexdigest()))
# Give each actual image a definite width, a responsive width constraint and a natural height.
for m,v in zip(matches,records):
 replacement='<img src="'+v["png"]+'" width="'+str(v["width"])+'" height="'+str(v["height"])+'" alt="'+m.group(2)+'">'
 h=h.replace(m.group(0),replacement,1)
h=h.replace("</style>",".frame{display:block;height:auto;padding:10px;background:#eef1f5}.frame a{display:block;width:100%}.frame img{display:block;width:100%;height:auto;max-width:100%;max-height:none;object-fit:contain}.pair{align-items:start}</style>",1)
h=re.sub(r'<p><strong>Offline image fix:</strong>.*?</p>','<p><strong>PNG review:</strong> eight ordinary local PNG images, rendered from the exact archived SVG files. <a href="review-png/all-four-flags.png">Open the single-image comparison sheet</a>.</p>',h,count=1)
assert len(re.findall(r'<img src="review-png/',h))==8
(d/"owner-approval-png.html").write_text(h)
(d/"owner-approval.html").write_text(h)
offline=h
for v in records:
 offline=offline.replace('src="'+v["png"]+'"','src="data:image/png;base64,'+base64.b64encode((d/v["png"]).read_bytes()).decode()+'"',1)
(d/"owner-approval-offline.html").write_text(offline)
# Single conventional PNG, with all flags and labels, no HTML or SVG dependency.
font="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
bold="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
title=ImageFont.truetype(bold,42); label=ImageFont.truetype(bold,32); small=ImageFont.truetype(font,24)
sheet=Image.new("RGB",(1600,1910),"#f5f7fa");draw=ImageDraw.Draw(sheet)
draw.text((40,25),"Flag review — existing vs proposed",font=title,fill="#172033")
draw.text((40,90),"Review only • Championship halted • No change authorized",font=small,fill="#374151")
draw.text((40,145),"Existing game artwork",font=label,fill="#172033")
draw.text((825,145),"Proposed artwork",font=label,fill="#172033")
for i,name in enumerate(["Bahamas","South Korea","North Korea","Oman"]):
 y=200+i*420
 draw.text((40,y),name,font=label,fill="#172033")
 for j,v in enumerate(records[2*i:2*i+2]):
  x=40+j*785
  im=Image.open(d/v["png"]);im.thumbnail((735,330))
  pos=(x+(735-im.width)//2,y+50+(330-im.height)//2)
  draw.rectangle((x,y+48,x+735,y+382),fill="white",outline="#c5cbd2",width=2)
  sheet.paste(im,pos)
sheet.save(folder/"all-four-flags.png",optimize=True)
# Verify the actual page rendered in Chromium at desktop and mobile widths.
server=subprocess.Popen([sys.executable,"-m","http.server","8765","--bind","127.0.0.1"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
checks=[]
try:
 time.sleep(1)
 with sync_playwright() as p:
  browser=p.chromium.launch(args=["--no-sandbox"])
  for viewport in [{"width":1440,"height":1000},{"width":390,"height":844}]:
   page=browser.new_page(viewport=viewport)
   for filename in ["owner-approval-png.html","owner-approval.html","owner-approval-offline.html"]:
    page.goto("http://127.0.0.1:8765/"+str(d)+"/"+filename,wait_until="networkidle")
    imgs=page.locator("img")
    assert imgs.count()==8
    result=imgs.evaluate_all("""imgs=>imgs.map(i=>({alt:i.alt,loaded:i.complete&&i.naturalWidth>0&&i.naturalHeight>0,width:i.getBoundingClientRect().width,height:i.getBoundingClientRect().height,src:i.getAttribute('src').slice(0,30)}))""")
    assert all(i["loaded"] and i["width"]>60 and i["height"]>30 for i in result),result
    checks.append({"page":filename,"viewport":viewport,"images":result})
    if filename=="owner-approval-png.html" and viewport["width"]==1440:
     page.screenshot(path=str(folder/"browser-full-page.png"),full_page=True)
   page.close()
  browser.close()
finally:
 server.terminate()
(d/"png-browser-verification.json").write_text(json.dumps({"status":"passed","images":records,"browser_tests":checks,"game_flags_modified":0,"approval":"none","championship":"halted"},indent=2)+"\n")
print("PASS: 8 PNG files, 6 Chromium page/viewport tests, all image sizes nonzero, comparison sheet generated")
