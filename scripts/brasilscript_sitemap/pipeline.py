"""Independent state-machine model, not Google's infrastructure or a prediction of indexing."""
import argparse, json, socket, ssl, subprocess, tempfile, hashlib
from pathlib import Path
from urllib.parse import urlsplit
from sitemap import parse, scoped


def classify(status, cached=False):
    if status == 304: return 'reuse_cached' if cached else 'cache_missing'
    if status == 200: return 'parse'
    if status == 429 or 500 <= status <= 599: return 'retry_later'
    if status in (401,403,404,410): return 'fetch_failed'
    if 300 <= status < 400: return 'redirect_requires_check'
    return 'unexpected_status'


def process(events, base, kind='xml'):
    """Replay deterministic observations; retries are synthetic, never Google's timing."""
    cache=None; trace=[]; urls=[]
    for e in events:
        status=e.get('status')
        phase=classify(status,cache is not None) if isinstance(status,int) else 'network_error'
        row={'status':status,'state':phase}
        if phase=='parse':
            try:
                data=parse(e['body'],base,kind)
                cache=data; urls=data['urls']; row.update(state='parsed',discovered=len(urls))
            except Exception as err: row.update(state='parse_failed',error=str(err))
        elif phase=='reuse_cached': urls=cache['urls']; row['discovered']=len(urls)
        trace.append(row)
    return {'trace':trace,'discovered':len(set(urls)),'crawl_queue':list(dict.fromkeys(urls)), 'google_indexing':'unknown'}


def probe(url, base, family=None, conditional=None):
    if not scoped(url,base): raise ValueError('outside scope')
    with tempfile.TemporaryDirectory() as temp:
        headers=Path(temp)/'headers'; body=Path(temp)/'body'
        cmd=['curl','--silent','--show-error','--compressed','--connect-timeout','8','--max-time','18','--max-filesize','52428800','--user-agent','BrasilScript-Transport-Audit/0.14','--dump-header',str(headers),'--output',str(body),'--write-out','%{http_code}\t%{remote_ip}\t%{http_version}\t%{ssl_verify_result}',url]
        if family: cmd.insert(1,family)
        if conditional: cmd[1:1]=['--header',conditional]
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=22)
        if p.returncode: return {'error':p.stderr.strip()[:250],'curl_exit':p.returncode}
        status,ip,version,tls=p.stdout.split('\t')
        raw=headers.read_text(encoding='iso-8859-1'); fields={}
        for line in raw.splitlines():
            if line.startswith('HTTP/'): fields={}
            elif ':' in line:
                k,v=line.split(':',1);fields[k.lower()]=v.strip()
        if not body.exists() and int(status) not in (204,304):
            return {'status':int(status),'error':'curl não produziu arquivo de resposta'}
        data=body.read_bytes() if body.exists() else b''
        return {'status':int(status),'ip':ip,'http_version':version,'tls_verify':int(tls),'headers':{k:fields.get(k) for k in ('etag','last-modified','content-type','content-encoding','cache-control','age','vary','location')},'sha256':hashlib.sha256(data).hexdigest(),'body':data}


def public(row): return {k:v for k,v in row.items() if k!='body'}


def live(base):
    hostname=urlsplit(base).hostname
    dns={}
    for family,label in [(socket.AF_INET,'IPv4'),(socket.AF_INET6,'IPv6')]:
        try: dns[label]=sorted(set(v[4][0] for v in socket.getaddrinfo(hostname,443,family,socket.SOCK_STREAM)))
        except OSError as e: dns[label]={'error':str(e)}
    report={'model':'Publicly documented states + synthetic fault scenarios; not Google servers','dns':dns,'formats':{},'google_console':'not_connected'}
    for kind in ('xml','txt'):
        url=base+'sitemap.'+kind
        first=probe(url,base); f={'initial':public(first)};report['formats'][kind]=f
        variants={}
        for family,label in [('-4','IPv4'),('-6','IPv6')]:
            r=probe(url,base,family=family); entry=public(r)
            if r.get('status')==200:
                try: entry['entries']=parse(r['body'],base,kind)['count'];entry['same_bytes']=r['sha256']==first.get('sha256')
                except Exception as err: entry['parse_error']=str(err)
            variants[label]=entry
        f['network_variants']=variants
        events=[first]
        if first.get('status')==200:
            headers=first['headers']
            for key,header in [('etag','If-None-Match'),('last-modified','If-Modified-Since')]:
                if headers.get(key):
                    r=probe(url,base,conditional=header+': '+headers[key]);f[key+'_revalidation']=public(r);events.append(r)
        replay=process(events,base,kind);f['real_trace']={k:v for k,v in replay.items() if k!='crawl_queue'}
        if first.get('status')==200:
            # Synthetic counterfactuals are clearly separated from actual measurements.
            scenarios={'pending_no_fetch':[], 'temporary_503_then_success':[{'status':503},first], 'invalid_xml_or_text':[{'status':200,'body':b'not a sitemap'}], 'cache_revalidation':[first,{'status':304}], 'fetch_404':[{'status':404}]}
            f['synthetic']={name:{k:v for k,v in process(seq,base,kind).items() if k!='crawl_queue'} for name,seq in scenarios.items()}
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=live(a.base);a.out.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n');print('PIPELINE_REPORT '+json.dumps(r,ensure_ascii=False));raise SystemExit(0 if all(x['real_trace']['discovered']>0 for x in r['formats'].values()) else 1)
