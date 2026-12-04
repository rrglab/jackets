import importlib.util
from datetime import datetime,timedelta,timezone
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'product/jackets/core.py'
spec=importlib.util.spec_from_file_location('jackets_core',p)
m=importlib.util.module_from_spec(spec)
import sys
sys.modules[spec.name]=m
spec.loader.exec_module(m)

def fields(name):
    return dict(issuer='issuer',principal='owner',tenant='tenant',expires_at=datetime.now(timezone.utc)+timedelta(hours=1),revision=1)

def test_mandate_never_grants_capability_without_belt():
    w=m.Wardrobe();w.issue(m.Jacket('a',**fields('a')))
    s=w.dress('instance','a',principal='owner',tenant='tenant')
    assert not w.entitled(s,'capture',operation='RUN',resource='resource')
    w.fence('instance')
    w.issue_belt(m.ToolBelt('belt','issuer','owner','tenant',frozenset({'capture'}),fields('x')['expires_at'],1,entitlements=(m.Entitlement('capture','RUN','resource'),)))
    s=w.dress('instance','a',belt_ids=('belt',),principal='owner',tenant='tenant')
    assert w.entitled(s,'capture',operation='RUN',resource='resource')
    assert not w.entitled(s,'share')
    w.revoke_belt('belt')
    assert not w.entitled(s,'capture',operation='RUN',resource='resource')

def test_changing_fences_previous_epoch_and_revocation():
    w=m.Wardrobe();w.issue(m.Jacket('a',**fields('a')));w.issue(m.Jacket('b',**fields('b')))
    belt=m.ToolBelt('belt','issuer','owner','tenant',frozenset({'capture'}),fields('x')['expires_at'],1,entitlements=(m.Entitlement('capture','RUN','resource'),))
    w.issue_belt(belt)
    first=w.dress('instance','a',belt_ids=('belt',),principal='owner',tenant='tenant')
    second=w.change('instance','b',belt_ids=('belt',),principal='owner',tenant='tenant')
    assert second.epoch>first.epoch
    assert not w.entitled(first,'capture',operation='RUN',resource='resource')
    assert w.entitled(second,'capture',operation='RUN',resource='resource')
    w.revoke('b')
    assert not w.entitled(second,'capture',operation='RUN',resource='resource')

def test_invalid_identity_clone_expiry_and_duplicate_belts():
    w=m.Wardrobe();w.issue(m.Jacket('a',**fields('a')))
    w.issue_belt(m.ToolBelt('belt','issuer','owner','tenant',frozenset({'capture'}),fields('x')['expires_at'],1,entitlements=(m.Entitlement('capture','RUN','resource'),)))
    for principal,tenant,belts in [('intruder','tenant',('belt',)),('owner','other',('belt',)),('owner','tenant',('belt','belt'))]:
        try: w.dress('instance','a',belt_ids=belts,principal=principal,tenant=tenant)
        except PermissionError: pass
        else: assert False
    s=w.dress('instance','a',belt_ids=('belt',),principal='owner',tenant='tenant')
    assert not w.entitled(m.Session('clone','a',('belt',),s.epoch,True),'capture')
    assert not w.entitled(s,'capture',now=datetime.now(timezone.utc)+timedelta(days=1))
