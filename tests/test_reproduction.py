import ast
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from reproduction import configure, holm_adjust, verify_dataset, PUBLIC_DATA_REVISION

ROOT = Path(__file__).resolve().parents[1]

class ReproductionTests(unittest.TestCase):
    def test_explicit_seeds_and_revision_required(self):
        for args in [(None,2,'a'*40,'b'*128), (1,2,'main','b'*128),(1,2,'a'*40,None)]:
            with self.assertRaises(ValueError): configure(*args)

    def test_pinned_url(self):
        self.assertIn('/'+'a'*40+'/', configure(1,2,'a'*40,'b'*128))

    def test_holm(self):
        for actual, expected in zip(holm_adjust([.173, .026, .568, .505, .128, .042, .818]),
                                    [.692, .182, 1, 1, .640, .252, 1]):
            self.assertAlmostEqual(actual, expected)
        self.assertEqual(holm_adjust([.03, .031, .10]), [.09, .09, .10])

    def test_valid_notebook_configuration(self):
        n=json.loads((ROOT/'CASA_All_Experiments.ipynb').read_text())
        config=''.join(n['cells'][1]['source'])
        for setting, value in [
            ('SYNTHETIC_MASTER_SEED', '1'), ('PUBLIC_MASTER_SEED','2'),
        ]:
            config=config.replace(setting + ' = None', setting + ' = ' + value)
        context={}
        exec(config,context)
        self.assertIn('/'+PUBLIC_DATA_REVISION+'/', context['PUBLIC_DATA_URL_LOCKED'])
        self.assertEqual(context['SYNTHETIC_RUN_MODE'], 'PAPER')
        self.assertEqual(context['PUBLIC_RUN_MODE'], 'PAPER')
        self.assertNotIn('CASA_CHI27_DRAFT', json.dumps(n))

    def test_random_split_keeps_whole_episodes_and_balances_counts(self):
        from types import SimpleNamespace
        import numpy as np
        import pandas as pd
        n=json.loads((ROOT/'CASA_All_Experiments.ipynb').read_text())
        tree=ast.parse(''.join(n['cells'][13]['source']))
        embedded=next(node.value.value for node in tree.body if isinstance(node, ast.Assign)
                      and any(isinstance(target, ast.Name) and target.id=='_V8_SOURCE'
                              for target in node.targets))
        fn=next(node for node in ast.parse(embedded).body
                if isinstance(node, ast.FunctionDef) and node.name=='random_cross_halves')
        import __future__
        scope={'np':np}
        exec(compile(ast.Module(body=[fn],type_ignores=[]), '<split>', 'exec',
                     flags=__future__.annotations.compiler_flag),scope)
        data=pd.DataFrame({'ep': [1,1,2,3,3,4,5]})
        cfg=SimpleNamespace(episode_col='ep',cross_screen_fraction=.5)
        a,b=scope['random_cross_halves'](data,cfg,10)
        self.assertEqual((a.ep.nunique(),b.ep.nunique()),(2,3))
        self.assertFalse(set(a.ep)&set(b.ep))
        self.assertEqual(sorted([*a.index,*b.index]),list(data.index))

    def test_dataset_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'input'; p.write_bytes(b'test fixture')
            digest=hashlib.blake2b(p.read_bytes()).hexdigest()
            self.assertEqual(verify_dataset(p,digest),digest)
            p.write_bytes(b'changed fixture')
            with self.assertRaises(ValueError):verify_dataset(p,digest)

    def test_notebook_entry_point(self):
        n=json.loads((ROOT/'CASA_All_Experiments.ipynb').read_text())
        scope = {}
        exec(''.join(n['cells'][1]['source']), scope)
        self.assertEqual(scope['SYNTHETIC_MASTER_SEED'], 10)
        self.assertEqual(scope['PUBLIC_MASTER_SEED'], 1024)
        for i,c in enumerate(n['cells']):
            if c['cell_type']=='code':
                tree = ast.parse(''.join(c['source']), filename=f'cell {i}')
                for node in ast.walk(tree):
                    if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                        if any(isinstance(t, ast.Name) and t.id.startswith('_V') and t.id.endswith('_SOURCE') for t in node.targets):
                            ast.parse(node.value.value)
                self.assertEqual(c['outputs'],[])
        text=json.dumps(n).lower()
        self.assertNotIn('render_chi_draft',text)
        self.assertNotIn('global-vs-local-ai-advice/main/',text)

if __name__=='__main__': unittest.main()
