import copy, importlib.util, unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('guard',Path(__file__).parent/'bakerlooms-production-config.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
class Test(unittest.TestCase):
    def config(self):return {'name':'tea-website','routes':[{'pattern':'bakerlooms.com','custom_domain':True}],'workers_dev':True,'preview_urls':False,'d1_databases':[{'binding':'DB','database_id':'fixture-id'}]}
    def built(self,a):return dict(copy.deepcopy(a),main='entry.mjs',assets={'directory':'../client'})
    def test_valid(self):
        a=self.config();self.assertTrue(g.validate(a,self.built(a)))
    def test_route_and_alternate(self):
        for field,val in [('routes',[]),('workers_dev',False),('preview_urls',True)]:
            a=self.config();b=self.built(a);b[field]=val
            with self.assertRaises(ValueError):g.validate(a,b)
    def test_database(self):
        a=self.config();b=self.built(a);b['d1_databases'][0]['database_id']='other'
        with self.assertRaises(ValueError):g.validate(a,b)
    def test_mail(self):
        a=self.config();a['vars']={'EMAIL_PROVIDER':'cloudflare','CONTACT_FROM':'notifications@send.bakerlooms.com'};a['send_email']=[dict(g.MAIL)];b=self.built(a);self.assertTrue(g.validate(a,b));b['send_email'][0].pop('destination_address')
        with self.assertRaises(ValueError):g.validate(a,b)
    def test_assets(self):
        a=self.config();b=self.built(a);b['assets']['directory']='../'
        with self.assertRaises(ValueError):g.validate(a,b)
    def test_unexpected_binding(self):
        a=self.config();b=self.built(a);b['send_email']=[{'name':'unrestricted'}]
        with self.assertRaises(ValueError):g.validate(a,b)
if __name__=='__main__':unittest.main()
