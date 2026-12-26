from runner import *

def inspect_inputs():
    cfg=load(ROOT/'config.json');rows=[]
    for d,s in itertools.product(cfg['datasets'],cfg['seeds']):
        c=dict(dataset=d,size='full',seed=s,noise=0.)
        tt,nc,meta=data_for(c); noisy,_,mn=data_for(dict(c,noise=.2))
        assert torch.equal(tt[0],noisy[0]) and torch.equal(tt[4],noisy[4])
        assert meta['train_max_abs']<1e6 and meta['test_max_abs']<1e6
        rows.append(dict(dataset=d,size='full',seed=s,**meta))
    return dict(status='PASS',contexts=len(rows),rows=rows)

if __name__=='__main__':
    r=dict(**inspect_inputs(),freeze_sha256=verify_bundle(),environment=envelope(),created_utc=now())
    atomic(ROOT/'logs/input_qa.json',r);print('INPUT_QA_PASS',r['contexts'])
