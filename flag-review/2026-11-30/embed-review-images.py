from pathlib import Path
import base64, hashlib, json, re, urllib.request, time, xml.etree.ElementTree as ET
from html import escape
d=Path("flag-review/2026-11-30")
r=json.loads((d/"owner-approval.json").read_text())
p=d/"owner-approval.html"
h=p.read_text()
# Only the review is writable. Never update flags/canonical or any quiz.
remote={
 "KP":"https://upload.wikimedia.org/wikipedia/commons/f/fa/Flag_of_North_Korea_%28Naenara_Oct_2026%29.svg",
 "OM":"https://upload.wikimedia.org/wikipedia/commons/8/84/Flag_of_Oman_2026.svg",
}
def fetch(url):
 for i in range(3):
  try:
   req=urllib.request.Request(url,headers={"User-Agent":"WorldCapitalsFlagReview/1.0 (read-only educational flag comparison; GitHub amrsilver82/world-capitals-answer-sheet)","Accept":"image/svg+xml"})
   with urllib.request.urlopen(req,timeout=35) as f: return f.read()
  except Exception as ex:
   print("Download attempt",i+1,str(ex));time.sleep(2*(i+1))
 raise RuntimeError("Could not retrieve exact candidate "+url)
def check_svg(raw):
 root=ET.fromstring(raw)
 assert root.tag.endswith("svg"),"Not an SVG"
 assert not any(x.tag.split("}")[-1] in {"script","foreignObject"} for x in root.iter()),"Unexpected executable markup"
 for node in root.iter():
  for k,v in node.attrib.items():
   assert not k.lower().startswith("on"),"Event handler"
   if k.endswith("href"): assert v.startswith("#") or v.startswith("data:"),"External resource in SVG"
 return root
reviewdir=d/"review-only-assets"
reviewdir.mkdir(exist_ok=True)
manifest=[]
for entry in r["entries"]:
 code=entry["code"]
 for kind in ("old","candidate"):
  original=entry[kind]
  if kind=="candidate" and code in remote:
   raw=fetch(remote[code])
   source=remote[code]
   root=check_svg(raw)
   def num(s): return float(re.match(r"[\d.]+",s).group())
   vb=root.attrib.get("viewBox")
   if vb: a=[float(v) for v in re.split(r"[ ,]+",vb.strip())];ratio=a[2]/a[3]
   else: ratio=num(root.attrib["width"])/num(root.attrib["height"])
   assert abs(ratio-({"KP":1.65,"OM":1.75}[code]))<0.005,(code,ratio)
   dest=reviewdir/(code.lower()+"-candidate.svg")
   dest.write_bytes(raw)
   entry["review_only_candidate_file"]=str(dest)
   entry["candidate_sha256"]=hashlib.sha256(raw).hexdigest()
  else:
   raw=Path(original).read_bytes();source=original;check_svg(raw)
  data="data:image/svg+xml;base64,"+base64.b64encode(raw).decode("ascii")
  src=original if original.startswith("http") else "https://amrsilver82.github.io/world-capitals-answer-sheet/"+original
  old='src="'+escape(src,quote=True)+'"'
  assert h.count(old)==1,(code,kind,"source not found")
  h=h.replace(old,'src="'+data+'"')
  manifest.append({"country":code,"kind":kind,"source":source,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()})
h=h.replace("</h1>","</h1><p><strong>Offline image fix:</strong> all eight images are embedded directly in this page. No image server is needed. The two newly retrieved files are review-only; not approved game assets.</p>",1)
assert len(re.findall(r'<img src="data:image/svg\+xml;base64,',h))==8
assert not re.search(r'<img[^>]+src="https?://',h)
p.write_text(h)
(d/"owner-approval-offline.html").write_text(h)
(d/"owner-approval.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n")
(d/"embedded-image-verification.json").write_text(json.dumps({"status":"8_embedded_SVG_images_validated","images":manifest,"flag_assets_modified":0,"approval_status":"none","championship":"halted"},indent=2)+"\n")
print("VERIFIED_EMBEDDED_IMAGES",len(manifest))
print("VERIFICATION",json.dumps(manifest))
