import unittest
from pipeline import process,classify
from sitemap import NS
BASE='https://example.org/site/'
BODY=f'<urlset xmlns="{NS}"><url><loc>{BASE}</loc></url></urlset>'.encode()
OK={'status':200,'body':BODY}
class PipelineTests(unittest.TestCase):
 def test_pending(self): self.assertEqual(process([],BASE)['discovered'],0)
 def test_success(self): self.assertEqual(process([OK],BASE)['crawl_queue'],[BASE])
 def test_invalid(self): self.assertEqual(process([{'status':200,'body':b'bad'}],BASE)['trace'][0]['state'],'parse_failed')
 def test_503_retry(self): self.assertEqual([x['state'] for x in process([{'status':503},OK],BASE)['trace']],['retry_later','parsed'])
 def test_429_retry(self): self.assertEqual(classify(429),'retry_later')
 def test_cache(self): self.assertEqual(process([OK,{'status':304}],BASE)['trace'][1]['state'],'reuse_cached')
 def test_cache_missing(self): self.assertEqual(process([{'status':304}],BASE)['trace'][0]['state'],'cache_missing')
 def test_not_indexing(self): self.assertEqual(process([OK],BASE)['google_indexing'],'unknown')
 def test_network(self): self.assertEqual(process([{'error':'DNS'}],BASE)['trace'][0]['state'],'network_error')
 def test_404(self): self.assertEqual(process([{'status':404}],BASE)['trace'][0]['state'],'fetch_failed')
if __name__=='__main__': unittest.main()
