from runner import *

if __name__=='__main__':
    assert not (ROOT/'freeze.json').exists(),'REFUSE_REFREEZE'
    cfg=load(ROOT/'config.json');prior=load(ROOT/'MC007_FREEZE_REFERENCE.json')
    assert digest(ROOT/'MC007_FREEZE_REFERENCE.json')=='B74C81325B721F08E2A1D29C667D82EBDFE70ACAFD8C7EC516F5EE5C35BEB3B7'
    for d in cfg['datasets']:
        n=f'inputs/{d}_full.npz';assert digest(ROOT/n)==prior['files'][n]
    assert digest(ROOT/'src/legacy/mc007_runner.py')==prior['files']['src/runner.py']
    files=[p for p in ROOT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc' and
           (p.relative_to(ROOT).parts[0] in ['src','inputs'] or p.name in ['config.json','PROTOCOL.md','PRIOR_ART.md','MC007_FREEZE_REFERENCE.json','MC008_V1_FREEZE_REFERENCE.json','remote_smoke.sh'])]
    plan,_=cells(cfg);assert len(plan)==cfg['planned_units']==3564
    atomic(ROOT/'freeze.json',dict(schema_version=1,run_id=cfg['run_id'],created_utc=now(),
        visibility='MC007_RESULTS_SEEN; MC008_MAIN_NOT_GENERATED',planned_main_units=3564,
        bytes=sum(p.stat().st_size for p in files),files={p.relative_to(ROOT).as_posix():digest(p) for p in sorted(files)}))
    print('FREEZE_CREATED',digest(ROOT/'freeze.json'),len(files))
