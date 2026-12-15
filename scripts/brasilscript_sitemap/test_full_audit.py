import unittest
from unittest.mock import patch
from full_audit import page_issues, audit
from sitemap import Page, NS
BASE='https://example.org/site/'
def page(canonical=BASE, robots=''):
    p=Page();p.feed(f'<html><head><link rel="canonical" href="{canonical}"><meta name="robots" content="{robots}"></head></html>');return p
class FullTests(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(page_issues(BASE,{'status':200,'final':BASE,'content_type':'text/html'},page()),[])
    def test_status_redirect_noindex_and_canonical(self):
        self.assertEqual(set(page_issues(BASE,{'status':404,'final':BASE+'x','content_type':'text/html','x_robots_tag':'noindex'},page(BASE+'x'))),{'http_status','redirect','canonical_mismatch','noindex'})
    def test_not_html(self):
        self.assertIn('not_html',page_issues(BASE,{'status':200,'final':BASE,'content_type':'text/plain'},page()))
    def test_meta_noindex(self):
        self.assertIn('noindex',page_issues(BASE,{'status':200,'final':BASE,'content_type':'text/html'},page(robots='noindex, follow')))
    def test_agreement_and_full_page(self):
        def get(url,base,agent):
            meta={'status':200,'final':url,'content_type':'text/html'}
            if url.endswith('.xml'):return meta, f'<urlset xmlns="{NS}"><url><loc>{BASE}</loc></url></urlset>'.encode()
            if url.endswith('.txt'):return meta,(BASE+'\n').encode()
            return meta,f'<link rel="canonical" href="{BASE}">'.encode()
        with patch('full_audit.fetch',get),patch('full_audit.independent_fetch',get),patch('full_audit.time.sleep'):
            r=audit(BASE);self.assertTrue(r['pass']);self.assertEqual(r['checked'],1);self.assertEqual(len(r['transport']),12)
    def test_disagreement(self):
        def get(url,base,agent):
            meta={'status':200,'final':url,'content_type':'text/html'}
            if url.endswith('.xml'):return meta,f'<urlset xmlns="{NS}"><url><loc>{BASE}</loc></url></urlset>'.encode()
            if url.endswith('.txt'):return meta,(BASE+'x\n').encode()
            return meta,f'<link rel="canonical" href="{url}">'.encode()
        with patch('full_audit.fetch',get),patch('full_audit.independent_fetch',get),patch('full_audit.time.sleep'):
            self.assertFalse(audit(BASE)['pass'])
if __name__=='__main__':unittest.main()
