#!/usr/bin/env python3
"""Genera una pagina por proyecto (/<id>/index.html), su imagen para compartir (og/<id>.jpg)
y sitemap.xml a partir de index.html. Correr desde la raiz del repo despues de cada cambio a index.html:
    python3 tools/build_pages.py
"""
import json, os, re, shutil, subprocess, html, datetime
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE='https://h-arquitectura.com'
MARK='<meta name="h-page" content="proyecto">'
s=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read()
# Lanzada el 20 dic 2026 con permiso de Jaime: la web ya se deja indexar. Quita el aviso noindex si alguna subida lo vuelve a poner.
NOINDEX='<meta name="robots" content="noindex, nofollow">\n'
if NOINDEX in s or NOINDEX.strip() in s:
    s=s.replace(NOINDEX,'').replace(NOINDEX.strip(),'')
    open(os.path.join(ROOT,'index.html'),'w',encoding='utf-8').write(s)
# Portadas del carrusel (HS): recorte vertical -cel para el celular (mismos pixeles del original, centrado, 4:5, maximo 1200 px de ancho: un iPhone a 3x no pide mas)
# y precarga de la primera portada: -m en la compu (link id="lcp") y -cel en el celular (link id="lcpc").
_hs=re.search(r"const HS=(\[.*?\]);",s)
if _hs:
    _HS=json.loads(_hs.group(1).replace("'",'"'))
    for _e in _HS:
        if len(_e)>2 and _e[2]=='fit': continue
        _src=os.path.join(ROOT,'img',_e[0]+'.jpg'); _dst=os.path.join(ROOT,'img',_e[0]+'-cel.jpg')
        if os.path.isfile(_src) and (not os.path.isfile(_dst) or os.path.getmtime(_dst)<os.path.getmtime(_src)):
            _im=Image.open(_src).convert('RGB'); _W,_H=_im.size; _w=min(_W,round(_H*0.8)); _x=(_W-_w)//2
            _c=_im.crop((_x,0,_x+_w,_H))
            if _c.size[0]>1200: _c=_c.resize((1200,round(_c.size[1]*1200/_c.size[0])),Image.LANCZOS)
            _c.save(_dst,quality=90,subsampling=0)
    _k=_HS[0][0]; _fit=len(_HS[0])>2 and _HS[0][2]=='fit'
    _w=Image.open(os.path.join(ROOT,'img',_k+'.jpg')).size[0]
    _pc=f'img/{_k}{"-m" if _w>1700 else ""}.webp'
    _cel=_pc if _fit else f'img/{_k}-cel.webp'
    _tag=(f'<link rel="preload" as="image" id="lcp" href="{_pc}" media="(min-width:761px)" fetchpriority="high">\n'
          f'<link rel="preload" as="image" id="lcpc" href="{_cel}" media="(max-width:760px)" fetchpriority="high">')
    _s2=re.sub(r'<link rel="preload" as="image" id="lcp"[^>]*>\n<link rel="preload" as="image" id="lcpc"[^>]*>',lambda m:_tag,s,count=1)
    if _s2!=s:
        s=_s2; open(os.path.join(ROOT,'index.html'),'w',encoding='utf-8').write(s)
a=s.index('const g=('); b=s.index('const ORD=')
e=s.index(';',b)
js=s[a:e+1]+"\nconsole.log(JSON.stringify({P:P.map(p=>({id:p.id,n:p.n,z:p.z,cv:p.cv,fp:p.fp||'50% 50%',tl:p.tl,sh:p.sh})),ORD}))"
out=subprocess.run(['node','-e',js],capture_output=True,text=True,check=True).stdout
D=json.loads(out); P={p['id']:p for p in D['P']}; ORD=[i for i in D['ORD'] if i in P]+[i for i in P if i not in D['ORD']]
esc=lambda t: html.escape(t,quote=True)
def sub1(pat,rep,txt):
    t,n=re.subn(pat,lambda m:rep,txt,count=1)
    if n!=1: raise SystemExit('no encontre: '+pat)
    return t
os.makedirs(os.path.join(ROOT,'og'),exist_ok=True)
def og_image(p):
    src=os.path.join(ROOT,'img',p['cv']+'.jpg'); dst=os.path.join(ROOT,'og',p['id']+'.jpg')
    im=Image.open(src).convert('RGB'); W,H=im.size; r=1200/630
    fx,fy=[float(v.strip('%'))/100 for v in p['fp'].split()]
    if W/H>r: cw,ch=int(H*r),H
    else: cw,ch=W,int(W/r)
    x=min(max(int(W*fx-cw/2),0),W-cw); y=min(max(int(H*fy-ch/2),0),H-ch)
    im.crop((x,y,x+cw,y+ch)).resize((1200,630),Image.LANCZOS).save(dst,quality=82,progressive=True,optimize=True)
for pid in ORD:
    p=P[pid]; n=p['n']; tl=p['tl']['es']; sh=p['sh']['es'] if p.get('sh') else ''
    title=f'{n} · H-Arquitectura'; desc=f'{tl} · {p["z"]}. {sh}'.strip()
    url=f'{SITE}/{pid}/'
    t=s
    t=sub1(r'<meta charset="utf-8">','<meta charset="utf-8">\n<base href="/">\n'+MARK,t)
    t=sub1(r'<meta name="description" content="[^"]*">',f'<meta name="description" content="{esc(desc)}">',t)
    t=sub1(r'<meta property="og:title" content="[^"]*">',f'<meta property="og:title" content="{esc(title)}">',t)
    t=sub1(r'<meta property="og:description" content="[^"]*">',f'<meta property="og:description" content="{esc(desc)}">',t)
    t=sub1(r'<meta property="og:image" content="[^"]*">',f'<meta property="og:image" content="{SITE}/og/{pid}.jpg">\n<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">',t)
    t=sub1(r'<meta property="og:url" content="[^"]*">',f'<meta property="og:url" content="{url}">',t)
    if '<link rel="canonical"' in t: t=sub1(r'<link rel="canonical" href="[^"]*">',f'<link rel="canonical" href="{url}">',t)
    else: t=sub1(r'<title>[^<]*</title>',f'<title>{esc(title)}</title>\n<link rel="canonical" href="{url}">',t)
    t=re.sub(r'<title>[^<]*</title>',f'<title>{esc(title)}</title>',t,count=1)
    d=os.path.join(ROOT,pid); os.makedirs(d,exist_ok=True)
    open(os.path.join(d,'index.html'),'w',encoding='utf-8').write(t)
    og_image(p)
# 404: una direccion que no existe muestra la pagina principal (Google no la indexa)
t=sub1(r'<meta charset="utf-8">','<meta charset="utf-8">\n<base href="/">\n<meta name="robots" content="noindex">',s)
open(os.path.join(ROOT,'404.html'),'w',encoding='utf-8').write(t)
# borra paginas de proyectos que ya no existen
for f in os.listdir(ROOT):
    fp=os.path.join(ROOT,f,'index.html')
    if f not in P and os.path.isfile(fp) and MARK in open(fp,encoding='utf-8').read():
        shutil.rmtree(os.path.join(ROOT,f))
for f in os.listdir(os.path.join(ROOT,'og')):
    if f.endswith('.jpg') and f[:-4] not in P: os.remove(os.path.join(ROOT,'og',f))
today=datetime.date.today().isoformat()
urls=[SITE+'/']+[f'{SITE}/{i}/' for i in ORD]
xml='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'<url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n' for u in urls)+'</urlset>\n'
open(os.path.join(ROOT,'sitemap.xml'),'w').write(xml)
print(f'{len(ORD)} paginas de proyecto, og y sitemap listos')

# Versiones WebP (la web las usa; mismas medidas, ~30 % menos peso). Se generan solas para cada .jpg
# de img/ y planos/ que no tenga su .webp al día, y se borran las .webp que ya no tengan .jpg.
# og/ e img/og.jpg se quedan en JPG porque WhatsApp y redes los leen mejor.
def _webp(d):
    from concurrent.futures import ProcessPoolExecutor
    folder=os.path.join(ROOT,d); todo=[]
    for f in os.listdir(folder):
        if f.endswith('.webp') and not os.path.exists(os.path.join(folder,f[:-5]+'.jpg')):
            os.remove(os.path.join(folder,f))
        if not f.endswith('.jpg') or f=='og.jpg': continue
        j=os.path.join(folder,f); w=j[:-4]+'.webp'
        if not os.path.exists(w) or os.path.getmtime(w)<os.path.getmtime(j): todo.append((j,w))
    with ProcessPoolExecutor() as ex: list(ex.map(_one_webp,todo))
    return len(todo)
def _one_webp(a):
    j,w=a; im=Image.open(j); im.load()
    im.save(w,'WEBP',quality=80 if j.endswith(('-t.jpg','-cel.jpg')) else 85,method=4)
if __name__=='__main__':
    nw=sum(_webp(d) for d in ('img','planos'))
    print(f'{nw} imagenes WebP nuevas o actualizadas')

