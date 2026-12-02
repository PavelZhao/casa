import ast
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from reproduction import configure, verify_dataset

ROOT = Path(__file__).resolve().parents[1]

class ReproductionTests(unittest.TestCase):
    def test_exact_fails_closed(self):
        with self.assertRaisesRegex(RuntimeError, 'configure the run inputs'):
            configure('EXACT', 1, 2, 'a'*40, 'b'*128)

    def test_explicit_seeds_and_revision_required(self):
        for args in [('EXPLORE',None,2,'a'*40,'b'*128), ('EXPLORE',1,2,'main','b'*128),('EXPLORE',1,2,'a'*40,None)]:
            with self.assertRaises(ValueError): configure(*args)

    def test_pinned_url(self):
        self.assertIn('/'+'a'*40+'/', configure('EXPLORE',1,2,'a'*40,'b'*128))

    def test_dataset_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'input'; p.write_bytes(b'test fixture')
            digest=hashlib.blake2b(p.read_bytes()).hexdigest()
            self.assertEqual(verify_dataset(p,digest),digest)
            p.write_bytes(b'changed fixture')
            with self.assertRaises(ValueError):verify_dataset(p,digest)

    def test_notebook_entry_point(self):
        n=json.loads((ROOT/'CASA_All_Experiments.ipynb').read_text())
        with self.assertRaisesRegex(RuntimeError,'configure the run inputs'):
            exec(''.join(n['cells'][1]['source']),{})
        for i,c in enumerate(n['cells']):
            if c['cell_type']=='code':
                tree = ast.parse(''.join(c['source']), filename=f'cell {i}')
                for node in ast.walk(tree):
                    if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                        if any(isinstance(t, ast.Name) and t.id.startswith('_V') and t.id.endswith('_SOURCE') for t in node.targets):
                            ast.parse(node.value.value)
                self.assertEqual(c['outputs'],[])
        text=json.dumps(n).lower()
        self.assertNotIn('sha256',text)
        self.assertNotIn('render_chi_draft',text)
        self.assertNotIn('global-vs-local-ai-advice/main/',text)

if __name__=='__main__': unittest.main()
