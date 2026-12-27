import unittest,tempfile,os
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();import app
  app.DB=os.path.join(self.tmp.name,'test.db');app.init();self.app=app;self.c=app.app.test_client()
 def tearDown(self):self.tmp.cleanup()
 def post(self,path,**data):return self.c.post('/api/'+path,json=data)
 def test_flow(self):
  cu=self.post('customers',name='Test',phone='0300').json['id'];v=self.post('vendors',name='Vendor',phone='0301',category='Solar & Energy').json['id']
  o=self.post('orders',customer_id=cu,category='Solar & Energy',description='Panel',amount=10000).json['id']
  self.assertEqual(self.post(f'orders/{o}/transition',status='Completed').status_code,400)
  self.assertEqual(self.post(f'orders/{o}/transition',status='Assigned',vendor_id=v).status_code,400)
  with self.app.conn() as c:c.execute('UPDATE vendors SET verified=1 WHERE id=?',(v,))
  for s in ['Assigned','In Progress','Completed','Settled']:
   self.assertEqual(self.post(f'orders/{o}/transition',status=s,vendor_id=v).status_code,200)
  summary=self.c.get('/api/summary').json;self.assertEqual(summary['commission'],1250);self.assertEqual(summary['vendor_share'],8750);self.assertEqual(len(self.c.get(f'/api/orders/{o}/history').json),5)
 def test_invalid(self):
  self.assertEqual(self.post('orders',customer_id=999,category='EV',description='X',amount=1).status_code,400)
  self.assertEqual(self.post('customers',name='A',phone='1').status_code,201)
  self.assertEqual(self.post('customers',name='B',phone='1').status_code,400)
if __name__=='__main__':unittest.main()
