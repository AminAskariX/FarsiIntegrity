"""Private, bounded Rust text audit shared by SQL adapters."""
import json
from pathlib import Path
from bounded_process import run_bounded, ProcessLimitError

MAX_ROWS = 1000
MAX_TEXT = 4096
MAX_FINDINGS = 50_000
CODES = {"unicode.arabic-letter", "unicode.arabic-digit", "unicode.bidi-control", "unicode.invisible"}

class InvalidSource(Exception):
    pass

def require(condition):
    if not condition:
        raise InvalidSource("invalid or unsupported source or limit exceeded")

def bounded(*args, **kwargs):
    try:
        return run_bounded(*args, **kwargs)
    except ProcessLimitError:
        raise InvalidSource("process limit or engine failure") from None

def client(path):
    # Preserve the executable basename: Debian pg_wrapper dispatches on argv[0].
    # The explicitly selected client and any symlink target must be trusted.
    path = Path(path).absolute()
    require(path.is_file())
    return str(path)

def audit_rows(rows, binary):
    require(len(rows)<=MAX_ROWS)
    findings=[]
    batch=[]
    size=0
    positions=[]
    lengths=[]
    def flush():
        if not batch:
            return
        proc=bounded([client(binary),"audit-jsonl"],input=b"".join(batch),
                     max_output=16*1024*1024,timeout=15)
        require(proc.returncode in (0,1) and len(proc.stdout)<=16*1024*1024)
        lines=proc.stdout.splitlines()
        require((proc.returncode==0)==(not lines))
        for line in lines:
            r=json.loads(line)
            require(isinstance(r,dict) and set(r)=={"schema_version","record","string_index","kind","byte_offset","code"})
            require(type(r["schema_version"]) is int and r["schema_version"]==1 and
                    type(r["string_index"]) is int and r["string_index"]==1 and
                    r["kind"]=="value" and isinstance(r["code"],str) and r["code"] in CODES)
            idx,offset=r["record"],r["byte_offset"]
            require(type(idx) is int and 1<=idx<=len(positions) and type(offset) is int and 0<=offset<lengths[idx-1])
            require(len(findings)<MAX_FINDINGS)
            findings.append({"schema_version":1,"record":positions[idx-1],"column":1,"byte_offset":offset,"code":r["code"]})
        batch.clear()
        positions.clear()
        lengths.clear()
    for i,r in enumerate(rows,1):
        require(isinstance(r,dict))
        if r=={"kind":"null"}:
            continue
        require(set(r)=={"kind","value"} and r["kind"]=="text" and isinstance(r["value"],str))
        length=len(r["value"].encode("utf-8"))
        require(length<=MAX_TEXT)
        line=(json.dumps(r["value"],ensure_ascii=False)+"\n").encode("utf-8")
        if size+len(line)>65536:
            flush()
            size=0
        batch.append(line)
        positions.append(i)
        lengths.append(length)
        size+=len(line)
    flush()
    return findings

def column_report(rows,limit,names=False):
    """Metadata only; identifiers are opt-in, never cell values."""
    require(len(rows)<=limit)
    result=[]
    previous=0
    for row in rows:
        require(isinstance(row,dict) and set(row)=={"name","ordinal","auditable"})
        name,ordinal,flag=row["name"],row["ordinal"],row["auditable"]
        require(isinstance(name,str) and type(ordinal) is int and previous<ordinal<=limit)
        require(type(flag) in (bool,int) and flag in (0,1))
        previous=ordinal
        result.append({"schema_version":1,"column":ordinal,"auditable":bool(flag),
                       **({"name":name} if names else {})})
    return result


def normalization_preview(rows, digits):
    """Counts-only bytewise preview; no SQL writes or stable row identities."""
    require(digits in ("preserve","ascii","persian") and len(rows)<=MAX_ROWS)
    mapping={"ي":"ی","ى":"ی","ك":"ک"}
    if digits!="preserve":
        target="0123456789" if digits=="ascii" else "۰۱۲۳۴۵۶۷۸۹"
        for alphabet in ("0123456789","۰۱۲۳۴۵۶۷۸۹","٠١٢٣٤٥٦٧٨٩"):
            mapping.update(zip(alphabet,target))
    translation=str.maketrans(mapping)
    groups={}
    text_rows=changed=0
    for row in rows:
        require(isinstance(row,dict))
        if row=={"kind":"null"}:
            continue
        require(set(row)=={"kind","value"} and row["kind"]=="text" and isinstance(row["value"],str))
        value=row["value"]
        require(len(value.encode("utf-8"))<=MAX_TEXT)
        proposed=value.translate(translation)
        text_rows+=1
        changed+=int(value!=proposed)
        groups.setdefault(proposed,set()).add(value)
    return {"schema_version":1,"kind":"sql_normalization_preview","read_only":True,
            "digits":digits,"scanned":len(rows),"text_rows":text_rows,"changed":changed,
            "collision_groups":sum(len(originals)>1 for originals in groups.values())}
