"""Read-only, bounded adapter for a restricted subset of UTF-8 XLSX workbooks."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
DOCREL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
MAX_ARCHIVE = 16 * 1024 * 1024
MAX_PART = 8 * 1024 * 1024
MAX_TOTAL = 32 * 1024 * 1024
MAX_CELLS = 100_000
MAX_TEXT = 256 * 1024
MAX_PAYLOAD = 16 * 1024 * 1024
MAX_BATCH = 256 * 1024
MAX_FINDINGS = 100_000
CODES = {"unicode.arabic-letter", "unicode.arabic-digit", "unicode.bidi-control", "unicode.invisible"}

class InvalidWorkbook(Exception):
    pass

def require(condition):
    if not condition:
        raise InvalidWorkbook("invalid or unsupported workbook or limit exceeded")

def xml_part(archive, name):
    info = archive.getinfo(name)
    require(info.file_size <= MAX_PART)
    with archive.open(info) as stream:
        raw = stream.read(MAX_PART + 1)
    require(len(raw) <= MAX_PART)
    text = raw.decode("utf-8-sig", errors="strict")
    require("\x00" not in text and "<!DOCTYPE" not in text.upper() and "<!ENTITY" not in text.upper())
    encoding = re.match(r'\s*<\?xml[^?]*encoding\s*=\s*["\']([^"\']+)', text, re.I)
    require(not encoding or encoding.group(1).lower() in ("utf-8", "utf8"))
    return ET.fromstring(text)

def workbook_parts(archive):
    infos = archive.infolist()
    require(len(infos) <= 1024 and sum(i.file_size for i in infos) <= MAX_TOTAL)
    names = [i.filename for i in infos]
    require(len(set(names)) == len(names))
    for i in infos:
        require(not i.flag_bits & 1 and i.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED))
        require(not i.filename.startswith("/") and "\\" not in i.filename and ".." not in i.filename.split("/"))
    # No macro-enabled workbooks. Do not follow external relationships.
    require(not any(n.lower().endswith("vbaproject.bin") for n in names))
    wb = xml_part(archive, "xl/workbook.xml")
    rels = xml_part(archive, "xl/_rels/workbook.xml.rels")
    require(wb.tag == NS+"workbook" and rels.tag == REL+"Relationships")
    targets = {}
    seen_ids = set()
    for rel in rels:
        if rel.tag != REL+"Relationship":
            continue
        key = rel.get("Id")
        require(key and key not in seen_ids)
        seen_ids.add(key)
        if rel.get("Type") == DOCREL+"/worksheet" and rel.get("TargetMode", "Internal") == "Internal":
            target = rel.get("Target", "")
            if target.startswith("/xl/"):
                target = target[4:]
            require(re.fullmatch(r"worksheets/[A-Za-z0-9_-]+\.xml", target) is not None)
            targets[key] = "xl/"+target
    sheets = []
    for sheet in wb.findall(NS+"sheets/"+NS+"sheet"):
        target = targets.get(sheet.get("{"+DOCREL+"}id"))
        name = sheet.get("name", "")
        require(target in names and 0 < len(name) <= 31)
        sheets.append((name,target))
    require(0 < len(sheets) <= 256 and len({s[1] for s in sheets}) == len(sheets))
    return sheets

def rich_text(node):
    # Ignore phonetic annotations; concatenate only direct and rich-run text.
    parts = []
    for child in node:
        if child.tag == NS+"t":
            parts.append(child.text or "")
        elif child.tag == NS+"r":
            t = child.find(NS+"t")
            if t is not None:
                parts.append(t.text or "")
    text = "".join(parts)
    # Reject OOXML escaped UTF-16/control sequences until decoded correctly.
    require(not re.search(r"_x[0-9a-fA-F]{4}_", text))
    require(len(text.encode("utf-8")) <= MAX_TEXT)
    return text

def coordinate(ref):
    m = re.fullmatch(r"([A-Z]{1,3})([1-9][0-9]{0,6})",ref or "")
    require(m is not None)
    column = 0
    for ch in m.group(1):
        column = column*26+ord(ch)-64
    row = int(m.group(2))
    require(row <= 1_048_576 and column <= 16_384)
    return row,column

def cells(archive,target):
    shared = []
    if "xl/sharedStrings.xml" in archive.namelist():
        root = xml_part(archive,"xl/sharedStrings.xml")
        require(root.tag == NS+"sst")
        for item in root.findall(NS+"si"):
            require(len(shared)<MAX_CELLS)
            shared.append(rich_text(item))
    root = xml_part(archive,target)
    require(root.tag == NS+"worksheet")
    seen = set()
    last_row = 0
    for row_node in root.findall(NS+"sheetData/"+NS+"row"):
        row_attr = row_node.get("r","")
        require(re.fullmatch(r"[1-9][0-9]{0,6}",row_attr) is not None)
        row_number = int(row_attr)
        require(last_row < row_number <= 1_048_576)
        last_row = row_number
        for cell in row_node.findall(NS+"c"):
            pos = coordinate(cell.get("r"))
            require(pos[0] == row_number and pos not in seen and len(seen)<MAX_CELLS)
            seen.add(pos)
            if cell.find(NS+"f") is not None:
                continue  # Never evaluate formulas or trust cached formula values.
            kind = cell.get("t","n")
            value = cell.find(NS+"v")
            if kind == "s":
                idx = value.text if value is not None else None
                require(idx is not None and re.fullmatch(r"[0-9]{1,6}",idx) is not None and int(idx)<len(shared))
                yield pos,shared[int(idx)]
            elif kind == "inlineStr":
                inline = cell.find(NS+"is")
                require(inline is not None)
                yield pos,rich_text(inline)
            elif kind == "str":
                text = (value.text or "") if value is not None else ""
                require(not re.search(r"_x[0-9a-fA-F]{4}_",text) and len(text.encode("utf-8"))<=MAX_TEXT)
                yield pos,text
            elif kind not in ("n","b","e","d"):
                require(False)

def open_workbook(path):
    require(path.is_file() and path.suffix.lower()==".xlsx" and path.stat().st_size<=MAX_ARCHIVE)
    return zipfile.ZipFile(path,"r")

def discover(path, names=False):
    with open_workbook(path) as archive:
        sheets = workbook_parts(archive)
        return [{"schema_version":1,"sheet":i+1,**({"name":name} if names else {})}
                for i,(name,_) in enumerate(sheets)]

def audit(path, sheet, binary):
    binary = binary.resolve(strict=True)
    require(binary.is_file())
    findings = []
    payload = 0
    batch = bytearray()
    positions = []
    lengths = []
    def flush():
        if not positions:
            return
        proc = subprocess.run([str(binary),"audit-jsonl"],input=bytes(batch),
                              stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              timeout=15,check=False,shell=False)
        require(proc.returncode in (0,1) and len(proc.stdout)<=32*1024*1024)
        lines = proc.stdout.splitlines()
        require((proc.returncode==0)==(len(lines)==0))
        for line in lines:
            r = json.loads(line)
            require(isinstance(r,dict) and set(r)=={"schema_version","record","string_index","kind","byte_offset","code"})
            require(r["schema_version"]==1 and r["string_index"]==1 and r["kind"]=="value" and r["code"] in CODES)
            idx,offset = r["record"],r["byte_offset"]
            require(type(idx) is int and 1<=idx<=len(positions) and type(offset) is int and 0<=offset<lengths[idx-1])
            require(len(findings)<MAX_FINDINGS)
            row,col = positions[idx-1]
            findings.append({"schema_version":1,"sheet":sheet,"record":row,"column":col,"byte_offset":offset,"code":r["code"]})
        batch.clear()
        positions.clear()
        lengths.clear()
    with open_workbook(path) as archive:
        sheets = workbook_parts(archive)
        require(1<=sheet<=len(sheets))
        for pos,text in cells(archive,sheets[sheet-1][1]):
            raw = text.encode("utf-8")
            # JSON escaping can enlarge a cell. Individual encoded rows are bounded too.
            record = (json.dumps(text,ensure_ascii=False)+"\n").encode("utf-8")
            require(len(record)<=MAX_BATCH and payload+len(record)<=MAX_PAYLOAD)
            if len(batch)+len(record)>MAX_BATCH:
                flush()
            payload += len(record)
            batch.extend(record)
            positions.append(pos)
            lengths.append(len(raw))
        flush()
    return findings

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command",required=True)
    d = sub.add_parser("discover")
    d.add_argument("workbook",type=Path)
    d.add_argument("--names",action="store_true")
    a = sub.add_parser("audit")
    a.add_argument("workbook",type=Path)
    a.add_argument("--sheet",type=int,required=True)
    a.add_argument("--binary",type=Path,required=True)
    args = parser.parse_args()
    try:
        result = discover(args.workbook,args.names) if args.command=="discover" else audit(args.workbook,args.sheet,args.binary)
        for row in result:
            print(json.dumps(row,ensure_ascii=True,separators=(",",":")))
        return int(args.command=="audit" and bool(result))
    except (InvalidWorkbook,OSError,ValueError,TypeError,KeyError,RuntimeError,zipfile.BadZipFile,ET.ParseError,subprocess.TimeoutExpired):
        print("XLSX operation rejected; invalid or unsupported input, limit or engine failure",file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
