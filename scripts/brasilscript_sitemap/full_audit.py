"""Independent second-pass validator, not Google's private indexing system."""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.parse import urljoin
from sitemap import AGENTS, Page, fetch, parse, scoped

def page_issues(url, meta, page):
    issues=[]
    if meta.get('status') != 200: issues.append('http_status')
    if meta.get('final') != url: issues.append('redirect')
    if 'text/html' not in meta.get('content_type','').lower(): issues.append('not_html')
    canonical=[urljoin(meta.get('final',url),v) for v in page.canonical if v]
    if canonical != [url]: issues.append('canonical_mismatch')
    directives=' '.join(page.robots+[meta.get('x_robots_tag','')]).lower()
    if re.search(r'\b(noindex|none)\b',directives): issues.append('noindex')
    return issues

def independent_fetch(url, base, agent, family=None):
    if not scoped(url,base): raise ValueError('outside scope')
    with tempfile.TemporaryDirectory() as tmp:
        body=Path(tmp)/'body'
        command=['curl','--silent','--show-error','--compressed','--connect-timeout','10','--max-time','20','--max-filesize','52428800','--user-agent',agent,'--output',str(body),'--write-out','%{http_code}\t%{content_type}\t%{remote_ip}\t%{http_version}',url]
        if family: command.insert(1,family)
        result=subprocess.run(command,capture_output=True,text=True,timeout=25,check=True)
        status,media,ip,version=result.stdout.split('\t')
        if int(status)!=200: raise ValueError('HTTP '+status)
        return {'status':int(status),'content_type':media,'remote_ip':ip,'http_version':version},body.read_bytes()

def audit(base, limit=500):
    result={'model':'Protocol and transport checks only; Google acceptance unverified','transport':[],'pages':[],'issues':[]}
    datasets=[]
    for suffix in ('xml','txt'):
        url=base+'sitemap.'+suffix
        for label,agent in AGENTS.items():
            for engine in ('urllib','curl'):
                try:
                    meta,data=(fetch(url,base,agent) if engine=='urllib' else independent_fetch(url,base,agent))
                    if meta['status']!=200: raise ValueError('HTTP '+str(meta['status']))
                    parsed=parse(data,base,suffix)
                    if parsed['type']!='urlset' or parsed['duplicates']: raise ValueError('unexpected sitemap type or duplicate URLs')
                    datasets.append(set(parsed['urls']))
                    result['transport'].append({'format':suffix,'agent':label,'engine':engine,'count':parsed['count'],'sha256':hashlib.sha256(data).hexdigest(),**meta})
                except Exception as error:
                    result['issues'].append({'format':suffix,'agent':label,'engine':engine,'error':str(error)})
    result['consistent']=len(datasets)==12 and all(s==datasets[0] for s in datasets)
    if not result['consistent']: result['issues'].append({'error':'transport or URL-set disagreement'})
    urls=sorted(set.union(*datasets)) if datasets else []
    result['discovered']=len(urls)
    if len(urls)>limit: result['issues'].append({'error':'coverage limit exceeded'})
    for url in urls[:limit]:
        try:
            meta,body=fetch(url,base,AGENTS['googlebot-label'])
            p=Page();p.feed(body.decode('utf-8','replace'))
            issues=page_issues(url,meta,p)
            result['pages'].append({'url':url,'status':meta['status'],'issues':issues})
        except Exception as error:
            result['pages'].append({'url':url,'issues':['fetch_error'],'error':str(error)})
        time.sleep(.15)
    result['checked']=len(result['pages'])
    result['page_issues']=sum(bool(p['issues']) for p in result['pages'])
    result['pass']=result['consistent'] and not result['issues'] and result['checked']==len(urls) and result['page_issues']==0
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    r=audit(a.base);a.out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('AUDIT_SUMMARY '+json.dumps({k:v for k,v in r.items() if k not in ('pages','transport')},ensure_ascii=False))
    for t in r['transport']: print('TRANSPORT '+json.dumps({k:v for k,v in t.items() if k!='sha256'}))
    for page in r['pages']:
        if page['issues']: print('PAGE_ISSUE '+json.dumps(page,ensure_ascii=False))
    raise SystemExit(0 if r['pass'] else 1)
