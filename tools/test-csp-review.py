import importlib.util, pathlib, unittest
spec=importlib.util.spec_from_file_location('csp',pathlib.Path(__file__).with_name('bakerlooms-csp-review.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Test(unittest.TestCase):
    def test_inventory(self):
        d=m.inspect('<script type="application/ld+json">{}</script><script type="module">x()</script><script src="/a.js"></script><script src="https://test.example/a.js"></script><button onclick="x()">x</button><a href=" javascript:foo()">x</a>')
        self.assertEqual(d,{'inline_active_script_tags':1,'external_active_script_tags':2,'inline_event_handlers':1,'javascript_urls':1,'script_origin_categories':['external','same-origin']})
    def test_no_raw_urls(self):
        d=m.inspect('<script src="https://test.example/a.js?secret=x"></script>');self.assertNotIn('test.example',str(d));self.assertNotIn('secret',str(d))
if __name__=='__main__':unittest.main()
