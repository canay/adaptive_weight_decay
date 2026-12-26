"""MC008 complete-only analysis; never selects a best grid point."""
import csv,itertools,math
import numpy as np
from runner import *

def describe(values,cfg):
    x=np.asarray(values,dtype=float)
    assert len(x)==9 and np.isfinite(x).all()
    boot=np.random.default_rng(cfg['bootstrap_seed']).integers(0,9,(cfg['bootstrap_draws'],9))
    return dict(dataset_effects=x.tolist(),mean=float(x.mean()),
                bootstrap95=np.quantile(x[boot].mean(1),[.025,.975]).tolist(),n_datasets=9)

def contrast(values,cfg):
    r=describe(values,cfg);x=np.asarray(values)
    signs=np.asarray(list(itertools.product([-1,1],repeat=9)))
    r['p_raw']=float(np.mean(np.abs((signs*x).mean(1))>=abs(r['mean'])-1e-14))
    return r

def holm(rows,cfg):
    prev=0.
    for rank,i in enumerate(sorted(range(len(rows)),key=lambda i:rows[i]['p_raw'])):
        prev=max(prev,min(1.,(len(rows)-rank)*rows[i]['p_raw']))
        rows[i].update(p_holm=prev,positive_effect_gate=bool(rows[i]['mean']>=cfg['effect_floor'] and prev<cfg['alpha']))
    return rows

def calculate(index,cfg):
    score=lambda d,n,a,s,lr,m:index[(d,n,a,s,lr,m)]['test_acc']
    grid=list(itertools.product(cfg['lrs'],cfg['strengths']))
    primary=[];strata=[]
    for a,b in itertools.product(['ctrlA','ctrlB'],['adadecay','awd','swd','cwd']):
        local=[]
        for lr,m in grid:
            clean=[float(np.mean([score(d,0.,a,s,lr,m)-score(d,0.,b,s,lr,m) for s in cfg['seeds']])) for d in cfg['datasets']]
            noisy=[float(np.mean([score(d,.2,a,s,lr,m)-score(d,.2,b,s,lr,m) for s in cfg['seeds']])) for d in cfg['datasets']]
            eff=np.asarray(noisy)-clean;local.append(eff)
            strata.append(dict(arm=a,baseline=b,lr=lr,strength=m,role='DESCRIPTIVE_NO_STRATUM_SIGNIFICANCE',
                **describe(eff,cfg),clean_gap_mean=float(np.mean(clean)),noisy_gap_mean=float(np.mean(noisy)),
                descriptive_rank_reversal=bool(np.mean(clean)<0<np.mean(noisy))))
        primary.append(dict(arm=a,baseline=b,**contrast(np.mean(local,axis=0),cfg),
            positive_direction_grid_points=int(sum(np.mean(v)>0 for v in local)),total_grid_points=9))
    for r in holm(primary,cfg):
        r['surface_label']=('AVERAGE_SUPPORTED_SAME_DIRECTION' if r['positive_direction_grid_points']==9 else 'AVERAGE_SUPPORTED_RECIPE_DEPENDENT') if r['positive_effect_gate'] else 'AVERAGE_NOT_SUPPORTED'
    descriptive=[]
    for n,a,lr,m in itertools.product(cfg['noise'],cfg['arms'],cfg['lrs'],cfg['strengths']):
        if a=='none' and m!=1.:continue
        pp=[index[d,n,a,s,lr,m] for d,s in itertools.product(cfg['datasets'],cfg['seeds'])]
        descriptive.append(dict(noise=n,arm=a,lr=lr,strength=m,n_runs=len(pp),
            **{k:float(np.mean([p[k] for p in pp])) for k in pp[0]}))
    return dict(E3_primary=primary,descriptive_strata=strata,descriptive_metrics=descriptive)

def main():
    cfg=load(ROOT/'config.json');frozen=verify_bundle();out=ROOT/'outputs/main'
    term=load(out/'terminal_status.json')
    assert term['status']=='COMPLETED' and term['exit_code']==0 and term['completed_units']==3564
    plan,_=cells(cfg);index={};hashes={};rows=[];paired={}
    for c in plan:
        f=out/'cells'/(key(c)+'.json');p=valid(f,c,frozen,term['environment']);assert p
        identity={k:p['data'][k] for k in ['features_sha256','clean_labels_sha256','test_features_sha256']}
        identity.update(init=p['initial_parameters_sha256'],batches=p['minibatches_sha256'])
        pair=(c['dataset'],c['seed']);paired.setdefault(pair,identity);assert paired[pair]==identity
        index[c['dataset'],c['noise'],c['arm'],c['seed'],c['lr'],c['strength']]=p['row']
        hashes[f.name]=digest(f);rows.append(dict(**c,**p['row'],negative_log_total_shrinkage=p['negative_log_total_shrinkage'],
            coordinate_mean_cumulative_negative_log_abs_decay=p['coordinate_mean_cumulative_negative_log_abs_decay'],
            realized_coefficient_mean=float(np.mean([t['realized_decay']['coefficient_mean'] for t in p['trace']])),
            minimum_analytic_decay_factor=min(t['realized_decay']['factor_min'] for t in p['trace']),
            mean_nonpositive_decay_fraction=float(np.mean([t['realized_decay']['nonpositive_fraction'] for t in p['trace']]))))
    assert len(index)==len(rows)==3564 and set(hashes)=={f.name for f in (out/'cells').glob('*.json')}
    dest=ROOT/'analysis';dest.mkdir(exist_ok=True)
    assert not (dest/'decision.json').exists(), 'NO_ANALYSIS_OVERWRITE'
    with (dest/'main_raw.csv').open('x',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    atomic(dest/'decision.json',dict(status='COMPLETE',generated_utc=now(),run_id=cfg['run_id'],
        freeze_sha256=frozen,environment=term['environment'],cell_count=3564,dataset_order=cfg['datasets'],
        source_cells=hashes,**calculate(index,cfg),role='POST_MC007_PROSPECTIVELY_FIXED_SENSITIVITY',
        no_test_based_selection=True,old_primary_gates_unchanged=True,manuscript_promotion='NOT_PERFORMED'))
    print('ANALYSIS_COMPLETE main')

if __name__=='__main__':main()
