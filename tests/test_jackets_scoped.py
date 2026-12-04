import importlib.util
import sys
from datetime import datetime,timedelta,timezone
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'product/jackets/core.py'
s=importlib.util.spec_from_file_location('jackets_scoped',p)
m=importlib.util.module_from_spec(s)
sys.modules[s.name]=m
s.loader.exec_module(m)

def test_scoped_entitlements_deny_wins_and_no_implicit_grant():
    expiry=datetime.now(timezone.utc)+timedelta(hours=1)
    w=m.Wardrobe();w.issue(m.Jacket('j','issuer','agent','tenant',expiry,1))
    allow=m.Entitlement('camera','CAPTURE','parking')
    deny=m.Entitlement('camera','CAPTURE','parking','DENY')
    w.issue_belt(m.ToolBelt('b1','issuer','agent','tenant',frozenset({'camera'}),expiry,1,entitlements=(allow,)))
    w.issue_belt(m.ToolBelt('b2','issuer','agent','tenant',frozenset(),expiry,1,entitlements=(deny,)))
    s=w.dress('i','j',belt_ids=('b1',),principal='agent',tenant='tenant')
    assert w.entitled(s,'camera',operation='CAPTURE',resource='parking')
    assert not w.entitled(s,'camera',operation='SHARE',resource='parking')
    assert not w.entitled(s,'camera',operation='CAPTURE',resource='hospital')
    assert not w.entitled(s,'camera')
    w.fence('i')
    s=w.dress('i','j',belt_ids=('b1','b2'),principal='agent',tenant='tenant')
    assert not w.entitled(s,'camera',operation='CAPTURE',resource='parking')
    w.revoke_belt('b1')
    assert not w.entitled(s,'camera',operation='CAPTURE',resource='parking')
