import unittest
from main import Repository,Service,DocumentCache
class Tests(unittest.TestCase):
 def setUp(self):self.r=Repository(':memory:');self.r.setup();self.r.seed()
 def tearDown(self):self.r.close()
 def test_seed(self):self.assertEqual(self.r.run('SELECT COUNT(*) n FROM tasks')[0]['n'],20)
 def test_queries(self):self.assertEqual(len(Service(self.r).queries()),15)
 def test_join(self):self.assertTrue(self.r.run('SELECT t.title, u.name FROM tasks t JOIN users u ON t.assignee_id=u.id'))
 def test_add_update(self):
  i=self.r.add('Тест',4,'new',1);self.r.update_status(i,'done');self.assertEqual(self.r.run('SELECT status FROM tasks WHERE id=?',(i,))[0]['status'],'done')
 def test_transfer(self):
  self.r.transfer_task(1,2);self.assertEqual(self.r.run('SELECT COUNT(*) n FROM audit')[0]['n'],1)
 def test_invalid(self):
  with self.assertRaises(ValueError):self.r.add('',6,'new',1)
 def test_cache(self):
  c=DocumentCache();c.set('x',{'value':1});self.assertEqual(c.get('x')['value'],1);c.invalidate('x');self.assertIsNone(c.get('x'))
if __name__=='__main__':unittest.main()
