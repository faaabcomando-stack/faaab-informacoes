import gzip, unittest
from unittest.mock import patch
from sitemap import parse, scoped, audit, NS
BASE='https://example.org/site/'
def xml(*urls):return ('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="'+NS+'">'+''.join('<url><loc>'+u+'</loc></url>' for u in urls)+'</urlset>').encode()
class Tests(unittest.TestCase):
 def test_xml(self):self.assertEqual(parse(xml(BASE),BASE)['count'],1)
 def test_txt(self):self.assertEqual(parse((BASE+'\n'+BASE+'a\n').encode(),BASE,'txt')['count'],2)
 def test_gzip(self):self.assertEqual(parse(gzip.compress(xml(BASE)),BASE)['count'],1)
 def test_duplicate(self):self.assertEqual(parse(xml(BASE,BASE),BASE)['duplicates'],1)
 def test_scope(self):
  for url in ('https://example.org/other/','https://other.org/site/','/site/a','https://example.org/site/%2e%2e/other','https://example.org/site/a#x','https://example.org/sitebad/'):
   self.assertFalse(scoped(url,BASE))
 def test_invalid(self):
  for data in (b'<html/>',b'<urlset/>',b'\xff',xml('https://other.org/'),b'<!DOCTYPE x><x/>',xml()):
   with self.assertRaises((ValueError,UnicodeError,Exception)):parse(data,BASE)
 def test_index(self):self.assertEqual(parse(('<sitemapindex xmlns="'+NS+'"><sitemap><loc>'+BASE+'a.xml</loc></sitemap></sitemapindex>').encode(),BASE)['type'],'sitemapindex')
 def test_audit(self):
  def fake(url,base,agent):return ({'status':404,'final':url},b'') if url.endswith('robots.txt') else ({'status':200,'final':url},xml(BASE))
  with patch('sitemap.fetch',fake):self.assertTrue(audit(BASE,BASE+'sitemap.xml',0)['transport_and_parse_ok'])
 def test_agent_failure(self):
  def fake(url,base,agent):return ({'status':403 if agent=='Googlebot' else 200,'final':url},xml(BASE))
  with patch('sitemap.fetch',fake):self.assertFalse(audit(BASE,BASE+'sitemap.xml',0)['transport_and_parse_ok'])
if __name__=='__main__':unittest.main()
