"""Auditoria independente de sitemaps; não representa a infraestrutura do Google."""
import argparse, gzip, io, json, re, ssl, sys, time, urllib.request, urllib.error
import urllib.robotparser as rp
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit, urljoin, unquote
from html.parser import HTMLParser
from pathlib import Path

NS='http://www.sitemaps.org/schemas/sitemap/0.9'
MAX=50*1024*1024
MAX_URLS=50000
AGENTS={'normal':'BrasilScript-Sitemap-Audit/1.0', 'googlebot-label':'Googlebot', 'inspection-label':'Google-InspectionTool'}

def scoped(url, base):
    u,b=urlsplit(url),urlsplit(base)
    if u.scheme not in ('http','https') or not u.hostname or u.username or u.password or u.fragment: return False
    if (u.scheme,u.netloc)!=(b.scheme,b.netloc): return False
    p=unquote(u.path); root=unquote(b.path).rstrip('/')+'/'
    return '..' not in p.split('/') and (p.startswith(root) or p==root.rstrip('/'))

def parse(data, base, kind='xml'):
    if len(data)>MAX: raise ValueError('limite de 50 MiB excedido')
    if data.startswith(b'\x1f\x8b'):
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as f: data=f.read(MAX+1)
        if len(data)>MAX: raise ValueError('gzip excede limite descomprimido')
    text=data.decode('utf-8-sig',errors='strict')
    if kind=='txt':
        urls=[s.strip() for s in text.splitlines() if s.strip()]; typ='urlset'
    else:
        if re.search(r'<!\s*(DOCTYPE|ENTITY)',text,re.I): raise ValueError('DTD/entidades externas não permitidas')
        root=ET.fromstring(text)
        typ=root.tag.removeprefix('{'+NS+'}')
        if root.tag not in ('{'+NS+'}urlset','{'+NS+'}sitemapindex'): raise ValueError('raiz/namespace inválido')
        child='url' if typ=='urlset' else 'sitemap'
        urls=[]
        for item in root:
            if item.tag!='{'+NS+'}'+child: raise ValueError('elemento inesperado na raiz')
            loc=item.findall('{'+NS+'}loc')
            if len(loc)!=1 or not (loc[0].text or '').strip(): raise ValueError('loc ausente ou duplicado')
            urls.append(loc[0].text.strip())
    if not urls: raise ValueError('sitemap vazio')
    if len(urls)>MAX_URLS: raise ValueError('mais de 50 mil entradas')
    invalid=[u for u in urls if not scoped(u,base) or len(u)>=2048 or re.search(r'\s',u)]
    if invalid: raise ValueError('URL inválida ou fora da propriedade: '+str(invalid[:3]))
    return {'type':typ,'urls':urls,'count':len(urls),'duplicates':len(urls)-len(set(urls))}

class Redirect(urllib.request.HTTPRedirectHandler):
    def __init__(self,base): self.base=base; self.chain=[]
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not scoped(newurl,self.base): raise ValueError('redirecionamento fora da origem/propriedade')
        self.chain.append({'status':code,'url':newurl})
        if len(self.chain)>5: raise ValueError('mais de cinco redirecionamentos (limite do simulador)')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def fetch(url,base,agent):
    if not scoped(url,base): raise ValueError('URL fora do escopo autorizado')
    redirect=Redirect(base); opener=urllib.request.build_opener(redirect)
    req=urllib.request.Request(url,headers={'User-Agent':agent,'Accept':'*/*','Accept-Encoding':'gzip'})
    start=time.monotonic()
    try: response=opener.open(req,timeout=20)
    except urllib.error.HTTPError as e: response=e
    with response as r:
        body=r.read(MAX+1)
        if len(body)>MAX: raise ValueError('resposta acima de 50 MiB')
        if body.startswith(b'\x1f\x8b'):
            with gzip.GzipFile(fileobj=io.BytesIO(body)) as f: body=f.read(MAX+1)
            if len(body)>MAX: raise ValueError('resposta descomprimida acima de 50 MiB')
        return {'status':r.code,'final':r.geturl(),'content_type':r.headers.get('Content-Type',''),'x_robots_tag':r.headers.get('X-Robots-Tag',''),'bytes':len(body),'elapsed_ms':round((time.monotonic()-start)*1000),'redirects':redirect.chain},body

class Page(HTMLParser):
    def __init__(self): super().__init__(); self.canonical=[];self.robots=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='link' and 'canonical' in (a.get('rel') or '').lower().split(): self.canonical.append(a.get('href',''))
        if tag=='meta' and (a.get('name') or '').lower() in ('robots','googlebot'): self.robots.append(a.get('content',''))

def audit(base,sitemap,sample=5):
    root=urlsplit(base); origin=root.scheme+'://'+root.netloc+'/'
    report={'scope':base,'sitemap':sitemap,'model':'Protocolo público; não é Googlebot real nem Search Console','checks':{},'pages':[]}
    try:
        meta,body=fetch(origin+'robots.txt',origin,AGENTS['normal']);report['robots']=meta
        parser=rp.RobotFileParser();parser.parse(body.decode('utf-8','replace').splitlines()) if meta['status']==200 else None
    except Exception as e: report['robots']={'error':str(e)};parser=None
    valid={}
    for label,agent in AGENTS.items():
        try:
            meta,body=fetch(sitemap,base,agent); result=dict(meta);report['checks'][label]=result
            if meta['status']!=200: raise ValueError('HTTP '+str(meta['status']))
            data=parse(body,base,'txt' if urlsplit(sitemap).path.endswith('.txt') else 'xml')
            result.update({k:v for k,v in data.items() if k!='urls'});valid[label]=data
            result['robots_approx']=parser.can_fetch(agent,sitemap) if parser and report['robots'].get('status')==200 else ('no_file' if report['robots'].get('status')==404 else 'unknown')
            result['parsed']=True
        except Exception as e: report['checks'].setdefault(label,{})['error']=str(e)
    report['same_entries']=len(valid)==len(AGENTS) and len({tuple(sorted(set(d['urls']))) for d in valid.values()})==1
    data=valid.get('normal',{})
    if data.get('type')=='sitemapindex': report['note']='Índice validado; audite cada sitemap filho separadamente.'
    for url in list(dict.fromkeys(data.get('urls',[])))[:sample] if data.get('type')=='urlset' else []:
        try:
            meta,body=fetch(url,base,AGENTS['normal']);page=Page();page.feed(body.decode('utf-8','replace'))
            report['pages'].append({'url':url,**meta,'canonical':[urljoin(meta['final'],u) for u in page.canonical],'meta_robots':page.robots,'robots_approx':parser.can_fetch('Googlebot',url) if parser and report['robots'].get('status')==200 else 'unknown'})
        except Exception as e: report['pages'].append({'url':url,'error':str(e)})
        time.sleep(.2)
    report['transport_and_parse_ok']=report['same_entries'] and all(c.get('parsed') and c.get('robots_approx') is not False for c in report['checks'].values())
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',required=True,help='URL da propriedade própria autorizada');p.add_argument('--sitemap',required=True);p.add_argument('--sample',type=int,default=5);p.add_argument('--file',type=Path,help='Validar localmente, sem rede');p.add_argument('--out',type=Path);a=p.parse_args()
    if not 0<=a.sample<=50: p.error('--sample deve estar entre 0 e 50')
    try:
        result=parse(a.file.read_bytes(),a.base,'txt' if a.file.suffix=='.txt' else 'xml') if a.file else audit(a.base,a.sitemap,a.sample)
        rendered=json.dumps(result,ensure_ascii=False,indent=2);print(rendered)
        if a.out:a.out.write_text(rendered+'\n',encoding='utf-8')
        return 0 if a.file or result['transport_and_parse_ok'] else 1
    except Exception as e: print(json.dumps({'error':str(e)},ensure_ascii=False),file=sys.stderr);return 1
if __name__=='__main__':raise SystemExit(main())
