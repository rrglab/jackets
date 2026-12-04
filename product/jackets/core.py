"""Provider-neutral mandate and entitlement lifecycle; not an effect authorization gateway."""
from dataclasses import dataclass
from datetime import datetime, timezone

@dataclass(frozen=True)
class Jacket:
    jacket_id: str
    issuer: str
    principal: str
    tenant: str
    expires_at: datetime
    revision: int
    revoked: bool = False

@dataclass(frozen=True)
class Entitlement:
    capability: str
    operation: str
    resource: str
    effect: str = 'ALLOW'

@dataclass(frozen=True)
class ToolBelt:
    belt_id: str
    issuer: str
    principal: str
    tenant: str
    capabilities: frozenset
    expires_at: datetime
    revision: int
    revoked: bool = False
    entitlements: tuple = ()

@dataclass(frozen=True)
class Session:
    instance_id: str
    jacket_id: str
    belt_ids: tuple
    epoch: int
    active: bool

class Wardrobe:
    def __init__(self):
        self.jackets={}
        self.belts={}
        self.sessions={}
        self.epochs={}

    @staticmethod
    def _valid(item):
        return bool(item.issuer and item.principal and item.tenant and item.revision>=1 and item.expires_at.tzinfo is not None)

    def issue(self,jacket):
        if not jacket.jacket_id or not self._valid(jacket) or jacket.jacket_id in self.jackets:
            raise ValueError('invalid or duplicate jacket')
        self.jackets[jacket.jacket_id]=jacket

    def issue_belt(self,belt):
        if not belt.belt_id or not self._valid(belt) or belt.belt_id in self.belts:
            raise ValueError('invalid or duplicate belt')
        if any(not isinstance(e,Entitlement) or not e.capability or not e.operation or not e.resource or e.effect not in ('ALLOW','DENY') for e in belt.entitlements):
            raise ValueError('invalid scoped entitlement')
        self.belts[belt.belt_id]=belt

    def revoke(self,jacket_id):
        from dataclasses import replace
        old=self.jackets[jacket_id]
        self.jackets[jacket_id]=replace(old,revoked=True,revision=old.revision+1)
        for instance,session in tuple(self.sessions.items()):
            if session.jacket_id==jacket_id:
                self.fence(instance)

    def revoke_belt(self,belt_id):
        from dataclasses import replace
        old=self.belts[belt_id]
        self.belts[belt_id]=replace(old,revoked=True,revision=old.revision+1)
        for instance,session in tuple(self.sessions.items()):
            if belt_id in session.belt_ids:
                self.fence(instance)

    def fence(self,instance_id):
        self.epochs[instance_id]=self.epochs.get(instance_id,0)+1
        self.sessions.pop(instance_id,None)

    def dress(self,instance_id,jacket_id,*,belt_ids=(),principal,tenant,now=None):
        jacket=self.jackets[jacket_id]
        now=now or datetime.now(timezone.utc)
        belt_ids=tuple(belt_ids)
        if not instance_id or jacket.revoked or jacket.principal!=principal or jacket.tenant!=tenant or now>=jacket.expires_at:
            raise PermissionError('jacket not admissible')
        if len(set(belt_ids))!=len(belt_ids):
            raise PermissionError('duplicate belt')
        for belt_id in belt_ids:
            belt=self.belts.get(belt_id)
            if not belt or belt.revoked or belt.principal!=principal or belt.tenant!=tenant or now>=belt.expires_at:
                raise PermissionError('belt not admissible')
        if instance_id in self.sessions:
            raise PermissionError('active session must be fenced before changing')
        epoch=self.epochs.get(instance_id,0)+1
        self.epochs[instance_id]=epoch
        session=Session(instance_id,jacket_id,belt_ids,epoch,True)
        self.sessions[instance_id]=session
        return session

    def change(self,instance_id,new_jacket_id,*,belt_ids=(),principal,tenant,now=None):
        self.fence(instance_id)
        return self.dress(instance_id,new_jacket_id,belt_ids=belt_ids,principal=principal,tenant=tenant,now=now)

    def entitled(self,session,capability,*,operation=None,resource=None,now=None):
        current=self.sessions.get(session.instance_id)
        jacket=self.jackets.get(session.jacket_id)
        now=now or datetime.now(timezone.utc)
        if not (current==session and current.active and self.epochs.get(session.instance_id)==session.epoch and jacket and not jacket.revoked and now<jacket.expires_at):
            return False
        matched=[]
        for belt_id in session.belt_ids:
            belt=self.belts.get(belt_id)
            if not belt or belt.revoked or now>=belt.expires_at:
                return False
            if operation is None or resource is None:
                # Legacy capability-only lookup is deliberately not a scoped grant.
                continue
            matched.extend(e.effect for e in belt.entitlements if e.capability==capability and e.operation==operation and e.resource==resource)
        return bool(matched) and all(effect=='ALLOW' for effect in matched)
