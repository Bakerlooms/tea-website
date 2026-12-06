"""Isolated validation for backup and monitoring helpers; no live service or encryption invocation."""
import importlib.util, pathlib, tempfile, unittest, json
from unittest.mock import patch
BASE=pathlib.Path(__file__).resolve().parent

def load(name,file):
    spec=importlib.util.spec_from_file_location(name,BASE/file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m=load('monitor','bakerlooms-operations-monitor.py')
class Tests(unittest.TestCase):
    def test_monitor_config(self):
        with tempfile.TemporaryDirectory() as d,patch.object(m,'ROOT',pathlib.Path(d)):
            p=m.ROOT/'wrangler.jsonc';cfg={'workers_dev':False,'preview_urls':False,'routes':[{'pattern':'bakerlooms.com','custom_domain':True}],'send_email':[{'name':'BAKERLOOMS_MAIL','destination_address':'quality@bakerlooms.com'}]};p.write_text(json.dumps(cfg));m.config();cfg['workers_dev']=True;p.write_text(json.dumps(cfg));self.assertRaises(RuntimeError,m.config)
    def test_monitor_binding(self):
        with tempfile.TemporaryDirectory() as d,patch.object(m,'ROOT',pathlib.Path(d)):
            p=m.ROOT/'wrangler.jsonc';p.write_text(json.dumps({'workers_dev':False,'preview_urls':False,'routes':[{'pattern':'bakerlooms.com','custom_domain':True}],'send_email':[{'name':'BAKERLOOMS_MAIL'}]}));self.assertRaises(RuntimeError,m.config)
if __name__=='__main__':unittest.main()
