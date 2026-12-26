import importlib.util,tempfile,unittest
from runner import *
from analyze import contrast,holm,calculate
from input_qa import inspect_inputs

class Tests(unittest.TestCase):
    def test_coefficient_diagnostics(self):
        d=scalar_diag(3.,.009,.25)
        self.assertAlmostEqual(d['coefficient_mean'],.75)
        self.assertAlmostEqual(d['negative_log_abs_factor_mean'],-.25*math.log(1-.027))
        q=coordinate_diag([torch.tensor([0.,1.,2.])],3.,.009)
        self.assertAlmostEqual(q['coefficient_mean'],3.)
        self.assertAlmostEqual(q['negative_log_abs_factor_mean'],-np.log([1.,.973,.946]).mean())
        self.assertIsNone(scalar_diag(1.,1.)['negative_log_abs_factor_mean'])
        self.assertEqual(scalar_diag(2.,1.)['nonpositive_fraction'],1.)
    def test_controller_clip_execution(self):
        lam=0.
        for _ in range(35):lam=controller_next(lam,100.)
        self.assertEqual(lam,30.)
        self.assertAlmostEqual(scalar_diag(3.*lam,.009)['factor_min'],.19)
        p=torch.nn.Parameter(torch.tensor([1.,-1.]))
        opt=torch.optim.AdamW([p],lr=.009,weight_decay=lam*3,foreach=False)
        p.grad=torch.zeros_like(p);opt.step()
        torch.testing.assert_close(p,torch.tensor([.19,-.19]))
        self.assertTrue(torch.isfinite(p).all())
        for _ in range(35):lam=controller_next(lam,-100.)
        self.assertEqual(lam,0.)
    def test_v1_all_corner_identity(self):
        import runner
        spec=importlib.util.spec_from_file_location('mc008_v1',ROOT/'src/legacy/mc008_v1_runner.py')
        old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old);old.ROOT=ROOT
        cfg=load(ROOT/'config.json');fh=verify_bundle();env=envelope()
        with tempfile.TemporaryDirectory(prefix='f06-mc008r1-v1-') as t:
            for arm,lr,m in itertools.product(cfg['arms'],[.001,.009],[1/3,3.]):
                c=dict(dataset='digits',size='full',noise=.2,seed=942,windows=5,smoke=True,
                    arm=arm,control='online',donor=None,lr=lr,strength=m)
                run_cell(c,str(Path(t)/'new'),fh,cfg,env);old.run_cell(c,str(Path(t)/'old'),fh,cfg,env)
                a=load(Path(t)/'new/cells'/(key(c)+'.json'));b=load(Path(t)/'old/cells'/(old.key(c)+'.json'))
                self.assertEqual(a['parameter_sha256'],b['parameter_sha256'],str(c))
                for k in b['row']:
                    if k!='runtime_seconds':self.assertEqual(a['row'][k],b['row'][k])
                for u,v in zip(a['trace'],b['trace']):
                    for k in v:self.assertEqual(u[k],v[k])
                self.assertTrue(all('realized_decay' in u for u in a['trace']))
    def test_plan(self):
        cfg=load(ROOT/'config.json');p,c=cells(cfg)
        self.assertEqual(len(p),3564);self.assertEqual(c,[])
        self.assertEqual(len({key(x) for x in p}),3564)
        self.assertEqual(sum(x['arm']=='none' for x in p),162)
        self.assertEqual(len(cells(cfg,True)[0]),76)
    def test_safe_scaling(self):
        x=np.array([[.0097,0],[.0097,2],[.0097,4.]])
        a=standardize_train_only(x,np.array([[10.,1.]]));b=standardize_train_only(x,np.array([[1e9,1.]]))
        self.assertEqual(a[3][0],1.);self.assertLess(abs(a[1]).max(),11)
        for i in [0,2,3,4]:np.testing.assert_array_equal(a[i],b[i])
    def test_all_input_contexts(self):
        self.assertEqual(inspect_inputs()['contexts'],27)
    def test_m1_legacy_identity(self):
        spec=importlib.util.spec_from_file_location('mc007_reference',ROOT/'src/legacy/mc007_runner.py')
        old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old);old.ROOT=ROOT
        cfg=load(ROOT/'config.json');fh=verify_bundle();env=envelope()
        with tempfile.TemporaryDirectory(prefix='f06-mc008-identity-') as t:
            for arm in cfg['arms']:
                c=dict(dataset='digits',size='full',noise=.2,seed=940,windows=5,smoke=True,
                    arm=arm,control='online',donor=None,lr=.003,strength=1.)
                run_cell(c,str(Path(t)/'new'),fh,cfg,env)
                old.run_cell(c,str(Path(t)/'old'),fh,cfg,env)
                a=load(Path(t)/'new/cells'/(key(c)+'.json'));b=load(Path(t)/'old/cells'/(old.key(c)+'.json'))
                self.assertEqual(a['parameter_sha256'],b['parameter_sha256'],arm)
                for k in b['row']:
                    if k!='runtime_seconds':self.assertEqual(a['row'][k],b['row'][k])
                for u,v in zip(a['trace'],b['trace']):
                    for k in v:self.assertEqual(u[k],v[k])
    def test_strong_strength(self):
        for arm in ['awd','swd','cwd']:
            values=[]
            for m in [1/3,1.,3.]:
                p=torch.nn.Parameter(torch.tensor([1.,-2.]));p.grad=torch.tensor([.5,.25])
                o=AdamDecayVariant([p],arm,.003,strength=m);v=o.step();values.append(v['effective_decay'])
            self.assertAlmostEqual(values[0]*3,values[1]);self.assertAlmostEqual(values[1]*3,values[2])
    def test_pairing_and_applied_strength(self):
        cfg=load(ROOT/'config.json');fh=verify_bundle();env=envelope();ids=[]
        with tempfile.TemporaryDirectory(prefix='f06-mc008-paired-') as t:
            for n,a in itertools.product([0.,.2],cfg['arms']):
                c=dict(dataset='digits',size='full',noise=n,seed=950,windows=4,smoke=True,
                    arm=a,control='online',donor=None,lr=.009,strength=3.)
                run_cell(c,t,fh,cfg,env);p=load(Path(t)/'cells'/(key(c)+'.json'))
                ids.append((p['initial_parameters_sha256'],p['minibatches_sha256'],p['data']['features_sha256']))
                for r in p['trace']:self.assertEqual(r['lambda_applied'],r['lambda_internal']*3.)
        self.assertEqual(len(set(ids)),1)
    def test_statistics(self):
        cfg=load(ROOT/'config.json');self.assertEqual(contrast([0.]*9,cfg)['p_raw'],1.)
        self.assertEqual(contrast([1.]*9,cfg)['p_raw'],2/512)
        rows=holm([dict(p_raw=.01,mean=.01),dict(p_raw=.04,mean=.01)],cfg)
        self.assertEqual([r['p_holm'] for r in rows],[.02,.04])
    def test_whole_surface_no_selection(self):
        cfg=load(ROOT/'config.json');index={}
        for c in cells(cfg)[0]:
            index[c['dataset'],c['noise'],c['arm'],c['seed'],c['lr'],c['strength']]=dict(test_acc=.5)
        out=calculate(index,cfg)
        self.assertEqual(len(out['E3_primary']),8);self.assertEqual(len(out['descriptive_strata']),72)
        self.assertTrue(all(r['mean']==0 and r['p_holm']==1 for r in out['E3_primary']))
        self.assertTrue(all('p_raw' not in r for r in out['descriptive_strata']))
    def test_concurrent_atomic(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier,Lock
        from unittest.mock import patch
        import runner
        barrier=Barrier(2);lock=Lock();replace=os.replace
        def simultaneous(s,d):
            barrier.wait(timeout=10)
            with lock:return replace(s,d)
        with tempfile.TemporaryDirectory(prefix='f06-mc008-atomic-') as t:
            f=Path(t)/'heartbeat.json'
            with patch.object(runner.os,'replace',simultaneous):
                with ThreadPoolExecutor(max_workers=2) as ex:
                    ff=[ex.submit(atomic,f,dict(writer=i)) for i in range(2)]
                    for a in ff:a.result()
            self.assertIn(load(f)['writer'],[0,1])
    def test_terminal_and_budget(self):
        self.assertTrue(admissible_predecessor(dict(status='CONTROLLED_STOP',exit_code=75)))
        self.assertFalse(admissible_predecessor(dict(status='FAILED',exit_code=75)))
        with tempfile.TemporaryDirectory(prefix='f06-mc008-budget-') as t:
            p=Path(t);(p/'cell.json').write_bytes(b'123');(p/'x.tmp').write_bytes(b'12345')
            self.assertEqual(output_bytes(p),3)

if __name__=='__main__':
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    atomic(ROOT/'logs/unit_test_receipt.json',dict(status='PASS' if r.wasSuccessful() else 'FAIL',
        tests_run=r.testsRun,errors=len(r.errors),failures=len(r.failures),freeze_sha256=verify_bundle(),environment=envelope(),created_utc=now()))
    sys.exit(0 if r.wasSuccessful() else 1)
