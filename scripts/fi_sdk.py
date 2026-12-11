"""Bounded read-only Python SDK for an explicitly trusted local CLI."""
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Literal
from bounded_process import run_bounded, ProcessLimitError

MAX_INPUT = 1024 * 1024
MAX_OUTPUT = 8 * 1024 * 1024
MAX_ROWS = 50_000
MAX_COLUMNS = 1024
MAX_CANDIDATE_ROWS = 100_000
UNICODE_CODES = frozenset(('unicode.arabic-letter','unicode.arabic-digit','unicode.bidi-control','unicode.invisible'))
SCHEMA_CODES = frozenset(('schema.required','schema.identifier','schema.integer','schema.decimal','schema.mobile','schema.money','schema.jalali'))
KINDS = frozenset(('text','id','integer','decimal','mobile','rial','toman','jalali'))

class AuditError(Exception):
    """Redacted SDK failure; never return partial results."""

@dataclass(frozen=True, slots=True)
class Finding:
    code: str
    record: int
    offset: int
    column: int | None = None
    string_index: int | None = None
    kind: Literal['key','value'] | None = None

@dataclass(frozen=True, slots=True)
class AuditResult:
    exit_code: int
    findings: tuple[Finding, ...]

@dataclass(frozen=True, slots=True)
class CandidateResult:
    exit_code: int
    columns: tuple[int, ...]
    groups: tuple[tuple[int, ...], ...]

def require(condition):
    if not condition:
        raise AuditError('invalid input, unsupported report or limit exceeded')

def integer(value, low, high):
    return type(value) is int and low <= value <= high

def pairs(items):
    result = {}
    for k, v in items:
        require(k not in result)
        result[k] = v
    return result

def reject_constant(_):
    raise AuditError('invalid report encoding')

def rows_from_output(raw):
    require(isinstance(raw, bytes) and len(raw) <= MAX_OUTPUT)
    rows = []
    try:
        for line in raw.split(b'\n'):
            if not line.strip():
                continue
            require(len(rows) < MAX_ROWS and len(line) <= MAX_INPUT)
            obj = json.loads(line.decode('utf-8', errors='strict'), object_pairs_hook=pairs, parse_constant=reject_constant)
            require(type(obj) is dict and type(obj.get('schema_version')) is int and obj['schema_version'] == 1)
            rows.append(obj)
    except (ValueError, TypeError, RecursionError):
        raise AuditError('invalid report encoding') from None
    return rows

def schema_spec(policies):
    require(isinstance(policies,(list,tuple)) and 1 <= len(policies) <= MAX_COLUMNS)
    for token in policies:
        require(isinstance(token,str) and token.removesuffix('?') in KINDS)
    return ','.join(policies)

def columns_spec(columns):
    require(isinstance(columns,(list,tuple)) and 1 <= len(columns) <= 8)
    require(all(integer(c,1,MAX_COLUMNS) for c in columns) and len(set(columns)) == len(columns))
    return tuple(columns)

class Client:
    """Supply a trusted local executable; public operations accept bytes only."""
    def __init__(self, executable):
        try:
            path = Path(executable).absolute()
            require(path.is_file())
        except (OSError, TypeError, ValueError):
            raise AuditError('invalid local executable') from None
        self._executable = str(path)

    def _invoke(self, args, source):
        require(type(source) is bytes and len(source) <= MAX_INPUT)
        try:
            source.decode('utf-8',errors='strict')
        except UnicodeError:
            raise AuditError('source must be UTF-8') from None
        try:
            result = run_bounded([self._executable,*args], input=source, max_output=MAX_OUTPUT, timeout=15)
        except ProcessLimitError:
            raise AuditError('local engine failed or exceeded limits') from None
        require(type(result.returncode) is int and result.returncode in (0,1))
        rows = rows_from_output(result.stdout)
        require((result.returncode == 0) == (not rows))
        return result.returncode, rows

    def _audit(self, args, source, mode, typed=False):
        status, rows = self._invoke(args,source)
        findings = []
        codes = UNICODE_CODES | SCHEMA_CODES if typed else UNICODE_CODES
        for r in rows:
            require(type(r.get('code')) is str and r['code'] in codes)
            require(integer(r.get('byte_offset'),0,MAX_INPUT-1))
            code, offset = r['code'], r['byte_offset']
            if mode == 'text':
                require(set(r)=={'schema_version','code','line','byte_offset'} and integer(r['line'],1,MAX_INPUT))
                finding = Finding(code,r['line'],offset)
            elif mode == 'csv':
                require(set(r)=={'schema_version','code','record','column','byte_offset'} and integer(r['record'],1,MAX_INPUT) and integer(r['column'],1,MAX_COLUMNS))
                finding = Finding(code,r['record'],offset,column=r['column'])
            else:
                require(set(r)=={'schema_version','code','record','string_index','kind','byte_offset'} and integer(r['record'],1,MAX_INPUT) and integer(r['string_index'],1,MAX_INPUT) and r['kind'] in ('key','value'))
                finding = Finding(code,r['record'],offset,string_index=r['string_index'],kind=r['kind'])
            findings.append(finding)
        return AuditResult(status,tuple(findings))

    def audit_text(self,source:bytes)->AuditResult:
        return self._audit(('audit','--jsonl'),source,'text')

    def audit_csv(self,source:bytes,policies=None)->AuditResult:
        args=('audit-csv',) if policies is None else ('audit-csv','--schema',schema_spec(policies))
        return self._audit(args,source,'csv',typed=policies is not None)

    def audit_jsonl(self,source:bytes)->AuditResult:
        return self._audit(('audit-jsonl',),source,'jsonl')

    def candidates_csv(self,source:bytes,columns)->CandidateResult:
        selected=columns_spec(columns)
        args=('candidates-csv','--column',str(selected[0])) if len(selected)==1 else ('candidates-csv','--columns',','.join(map(str,selected)))
        status, rows=self._invoke(args,source)
        groups=[]
        seen=set()
        last_first=0
        key='column' if len(selected)==1 else 'columns'
        for i,r in enumerate(rows,1):
            require(set(r)=={'schema_version',key,'group','records'} and type(r['group']) is int and r['group']==i)
            actual=r[key]
            if key=='column':
                require(type(actual) is int and (actual,)==selected)
            else:
                require(isinstance(actual,list) and all(type(c) is int for c in actual) and tuple(actual)==selected)
            records=r['records']
            require(type(records) is list and 2<=len(records)<=MAX_CANDIDATE_ROWS)
            previous=0
            for n in records:
                require(integer(n,1,MAX_CANDIDATE_ROWS) and n>previous and n not in seen)
                seen.add(n)
                previous=n
            require(records[0]>last_first)
            last_first=records[0]
            groups.append(tuple(records))
        return CandidateResult(status,selected,tuple(groups))
