"""Read-only Studio registry of explicitly configured local SQL profiles."""
import json
from pathlib import Path
import re
import source_profile
from db_audit import InvalidSource, require

MAX_PROFILES=8
MAX_REQUEST=8192
IDENTIFIER=re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,62}',re.ASCII)

class SourceRegistry:
    def __init__(self,paths=()):
        require(len(paths)<=MAX_PROFILES)
        # Configuration is loaded once from trusted startup arguments, never HTTP.
        self._profiles=tuple(source_profile.load_profile(path) for path in paths)

    def dispatch(self,raw,binary):
        require(type(raw) is bytes and len(raw)<=MAX_REQUEST)
        request=json.loads(raw.decode('utf-8',errors='strict'),object_pairs_hook=source_profile.unique)
        require(type(request) is dict)
        op=request.get('operation')
        base={'schema_version':1,'read_only':True,'operation':op}
        if op=='list':
            require(set(request)=={'operation'})
            return {**base,'profiles':[{'id':i,'engine':p['engine']} for i,p in enumerate(self._profiles,1)]}
        require(op in ('discover','columns','audit','preview'))
        keys={'operation','profile'}|({'table'} if op!='discover' else set())|({'column'} if op in ('audit','preview') else set())|({'digits'} if op=='preview' else set())
        require(set(request)==keys)
        index=request['profile']
        require(type(index) is int and 1<=index<=len(self._profiles))
        p=self._profiles[index-1]
        adapter=source_profile.pg if p['engine']=='postgres' else source_profile.my
        args=[p['client']]
        if p['engine']=='mysql':
            args.append(p['defaults'])
        # Only safe ASCII identifiers supported by both adapters are exposed.
        # Non-ASCII names remain available through offline metadata, not this UI.
        for key in ('table','column'):
            if key in request:
                require(type(request[key]) is str and IDENTIFIER.fullmatch(request[key]) is not None)
                adapter.identifier(request[key])
        if op=='discover':
            rows=adapter.discover(*args,p['schema'],True)
            return {**base,'tables':[r for r in rows if IDENTIFIER.fullmatch(r['name'])]}
        if op=='columns':
            rows=adapter.columns(*args,p['schema'],request['table'],True)
            return {**base,'columns':[r for r in rows if IDENTIFIER.fullmatch(r['name'])]}
        if op=='preview':
            require(type(request['digits']) is str and request['digits'] in ('preserve','ascii','persian'))
            summary=adapter.preview(*args,p['schema'],request['table'],request['column'],request['digits'])
            return {**base,'summary':summary}
        rows=source_profile.execute(p,'audit',request['table'],request['column'],Path(binary).absolute())
        return {**base,'exit':int(bool(rows)),
                'report':''.join(json.dumps(r,ensure_ascii=True,separators=(',',':'))+'\n' for r in rows)}
