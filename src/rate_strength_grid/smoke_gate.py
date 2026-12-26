from runner import *

if __name__=='__main__':
    cfg=load(ROOT/'config.json');fh=verify_bundle();env=envelope()
    test=load(ROOT/'logs/unit_test_receipt.json');qa=load(ROOT/'logs/input_qa.json')
    assert test['status']==qa['status']=='PASS' and test['tests_run']==13 and qa['contexts']==27
    assert test['freeze_sha256']==qa['freeze_sha256']==fh and test['environment']==qa['environment']==env
    plan,_=cells(cfg,True);assert len(plan)==76
    a=ROOT/'outputs/smoke';b=ROOT/'outputs/repeat'
    t=load(a/'terminal_status.json');u=load(b/'terminal_status.json');stop=load(ROOT/'logs/smoke_stop_receipt.json')
    assert t['status']==u['status']=='COMPLETED' and t['resumed_units']==2 and t['new_units']==74
    assert stop['terminal']['status']=='CONTROLLED_STOP' and stop['terminal']['exit_code']==75
    assert stop['terminal']['attempt_id']!=t['attempt_id']
    for name,s in stop['files'].items():assert digest(a/'cells'/name)==s
    for c in plan:
        p=valid(a/'cells'/(key(c)+'.json'),c,fh,env);q=valid(b/'cells'/(key(c)+'.json'),c,fh,env)
        assert p['parameter_sha256']==q['parameter_sha256'] and p['trace']==q['trace']
        assert {k:v for k,v in p['row'].items() if k!='runtime_seconds'}=={k:v for k,v in q['row'].items() if k!='runtime_seconds'}
    events=[json.loads(s) for f in a.glob('heartbeat_*.jsonl') for s in f.read_text().splitlines()]
    assert len({e['completed_units'] for e in events})>=3
    assert any(any(p['cpu_seconds']>0 for p in e['process_tree']) for e in events)
    measurements=[]
    for d,arm in [('adult','awd'),('adult','adadecay'),('digits','awd')]:
        c=dict(dataset=d,size='full',noise=.2,seed=990,windows=30,smoke=False,arm=arm,
               control='online',donor=None,lr=.009,strength=3.)
        run_cell(c,str(ROOT/'outputs/calibration'),fh,cfg,env)
        measurements.append(load(ROOT/'outputs/calibration/cells'/(key(c)+'.json'))['row']['runtime_seconds'])
    eta=max(measurements)*3564*1.5
    assert eta<cfg['watchdog_seconds']
    atomic(ROOT/'SMOKE_GATE.json',dict(status='PASS',created_utc=now(),freeze_sha256=fh,environment=env,
        deterministic_cells=76,resumed_without_change=2,heartbeat_advancement_samples=len(events),
        input_qa_sha256=digest(ROOT/'logs/input_qa.json'),unit_test_receipt_sha256=digest(ROOT/'logs/unit_test_receipt.json'),
        calibration_seconds=measurements,eta_conservative_seconds=eta,partial_result_promotion_policy='prohibited'))
    print('SMOKE_GATE_PASS',eta)
