// Deliberately narrow import contract. Never retain unknown fields or raw input.
export const MAX_BYTES = 8 * 1024 * 1024
export const MAX_ROWS = 50_000
export const MAX_LINE = 1024 * 1024
export const CODES = [
  'unicode.arabic-letter', 'unicode.arabic-digit', 'unicode.bidi-control', 'unicode.invisible',
  'schema.required', 'schema.identifier', 'schema.integer', 'schema.decimal', 'schema.mobile',
  'schema.jalali', 'schema.money', 'sqlite.foreign-key'
] as const
export type Code = typeof CODES[number]
export type Finding = { code: Code; record: number; sheet?: number; column?: number; offset?: number; count: number }
export type Report = { findings: Finding[]; counts: Partial<Record<Code, number>>; total: number; sheet?: number }
export type ImportError = 'size' | 'encoding' | 'format' | 'limit' | 'status'
export class ReportError extends Error {
  readonly reason: ImportError
  constructor(reason: ImportError) { super(reason); this.reason = reason }
}
function int(v: unknown, min: number): v is number {
  return typeof v === 'number' && Number.isSafeInteger(v) && v >= min
}
function fail(): never { throw new ReportError('format') }
function decode(row: unknown): Finding {
  if (typeof row !== 'object' || row === null || Array.isArray(row)) fail()
  const r = row as Record<string, unknown>
  if (r.schema_version !== 1 || typeof r.code !== 'string' || !(CODES as readonly string[]).includes(r.code)) fail()
  const code = r.code as Code
  let allowed: string[]
  let result: Finding
  if (code === 'sqlite.foreign-key') {
    allowed = ['schema_version','code','child','parent','constraint','count']
    if (!int(r.child,1) || !int(r.parent,1) || !int(r.constraint,0) || !int(r.count,1) || r.count > 100_000) fail()
    result = { code, record:r.child, column:r.parent, count:r.count }
  } else {
    if (!int(r.byte_offset,0)) fail()
    if (Object.hasOwn(r,'sheet')) {
      allowed = ['schema_version','code','sheet','record','column','byte_offset']
      if (!code.startsWith('unicode.') || !int(r.sheet,1) || r.sheet>256 ||
          !int(r.record,1) || r.record>1048576 || !int(r.column,1) || r.column>16384 ||
          r.byte_offset>=256*1024) fail()
      result = { code, sheet:r.sheet, record:r.record, column:r.column, offset:r.byte_offset, count:1 }
    } else if (int(r.line,1)) {
      allowed = ['schema_version','code','line','byte_offset']
      result = { code, record:r.line, offset:r.byte_offset, count:1 }
    } else if (int(r.record,1) && int(r.column,1)) {
      allowed = ['schema_version','code','record','column','byte_offset']
      result = { code, record:r.record, column:r.column, offset:r.byte_offset, count:1 }
    } else if (int(r.record,1) && int(r.string_index,1) && (r.kind === 'key' || r.kind === 'value')) {
      allowed = ['schema_version','code','record','string_index','kind','byte_offset']
      result = { code, record:r.record, column:r.string_index, offset:r.byte_offset, count:1 }
    } else fail()
  }
  if (Object.keys(r).some(k => !allowed.includes(k))) fail()
  return result
}
export function parseReport(bytes: Uint8Array, exit: number): Report {
  if (exit !== 0 && exit !== 1) throw new ReportError('status')
  if (bytes.byteLength > MAX_BYTES) throw new ReportError('size')
  let text: string
  try { text = new TextDecoder('utf-8', { fatal:true }).decode(bytes) }
  catch { throw new ReportError('encoding') }
  const findings: Finding[] = []
  const counts: Report['counts'] = {}
  let total = 0
  let sheet: number|undefined
  for (const raw of text.split('\n')) {
    if (!raw.trim()) continue
    if (raw.length > MAX_LINE || findings.length === MAX_ROWS) throw new ReportError('limit')
    let value: unknown
    try { value = JSON.parse(raw) } catch { fail() }
    const finding = decode(value)
    if (findings.length && finding.sheet!==sheet) fail()
    sheet=finding.sheet
    findings.push(finding)
    counts[finding.code] = (counts[finding.code] ?? 0) + finding.count
    total += finding.count
  }
  if ((exit === 0 && total !== 0) || (exit === 1 && total === 0)) throw new ReportError('status')
  return { findings, counts, total, ...(sheet===undefined?{}:{sheet}) }
}


export type Plan = { order:number[]; blocked:number[]; cycles:number[][]; missing_parent:number[]; blocked_dependents:number[] }
export type Simulation = { scanned:number; text_rows:number; changed:number; collision_groups:number; rollback_verified:true }
function summaryObject(bytes:Uint8Array, exit:number):Record<string,unknown> {
  if(exit!==0&&exit!==1)throw new ReportError('status')
  if(bytes.byteLength>MAX_LINE)throw new ReportError('size')
  let text:string
  try{text=new TextDecoder('utf-8',{fatal:true}).decode(bytes)}catch{throw new ReportError('encoding')}
  let obj:unknown
  try{obj=JSON.parse(text)}catch{fail()}
  if(!obj||typeof obj!=='object'||Array.isArray(obj))fail()
  const r=obj as Record<string,unknown>
  if(r.schema_version!==1)fail()
  return r
}
function only(r:Record<string,unknown>,keys:string[]){
  if(Object.keys(r).some(k=>!keys.includes(k)))fail()
}
function ordinals(value:unknown):number[]{
  if(!Array.isArray(value)||value.length>1024||!value.every(v=>int(v,1)&&v<=1024)||new Set(value).size!==value.length)fail()
  return value as number[]
}
export function parsePlan(bytes:Uint8Array,exit:number):Plan {
  const r=summaryObject(bytes,exit)
  only(r,['schema_version','kind','metadata_only','order','blocked','cycles','missing_parent','blocked_dependents'])
  if(r.kind!=='dependency_plan'||r.metadata_only!==true)fail()
  const order=ordinals(r.order),blocked=ordinals(r.blocked),missing_parent=ordinals(r.missing_parent),blocked_dependents=ordinals(r.blocked_dependents)
  if(!Array.isArray(r.cycles)||r.cycles.length>1024)fail()
  const cycles=r.cycles.map(ordinals)
  const cycleMembers=cycles.flat()
  const all=[...order,...blocked]
  if(new Set(all).size!==all.length||all.length>1024||all.some(n=>n>all.length))fail()
  if(cycles.some(g=>g.length===0)||new Set(cycleMembers).size!==cycleMembers.length)fail()
  const blockedSet=new Set(blocked)
  if([...cycleMembers,...missing_parent,...blocked_dependents].some(n=>!blockedSet.has(n)))fail()
  const direct=new Set([...cycleMembers,...missing_parent])
  if(blocked_dependents.some(n=>direct.has(n))||new Set([...direct,...blocked_dependents]).size!==blocked.length)fail()
  if((exit===0)!==(blocked.length===0))throw new ReportError('status')
  return {order,blocked,cycles,missing_parent,blocked_dependents}
}
export function parseSimulation(bytes:Uint8Array,exit:number):Simulation {
  const r=summaryObject(bytes,exit)
  only(r,['schema_version','kind','staging_only','scanned','text_rows','changed','collision_groups','rollback_verified'])
  if(r.kind!=='normalization_simulation'||r.staging_only!==true||r.rollback_verified!==true)fail()
  const {scanned,text_rows,changed,collision_groups}=r
  if(!int(scanned,0)||scanned>100000||!int(text_rows,0)||text_rows>scanned||!int(changed,0)||changed>text_rows||!int(collision_groups,0)||collision_groups>changed||collision_groups>Math.floor(text_rows/2))fail()
  if((exit===0)!==(changed===0&&collision_groups===0))throw new ReportError('status')
  return {scanned,text_rows,changed,collision_groups,rollback_verified:true}
}


export type ConstraintRehearsal={scanned:number;text_rows:number;changed:number;constraint_blocked:boolean;rollback_verified:true}
export function parseConstraintRehearsal(bytes:Uint8Array,exit:number):ConstraintRehearsal{
  const r=summaryObject(bytes,exit)
  only(r,['schema_version','kind','copy_only','scanned','text_rows','changed','constraint_blocked','rollback_verified'])
  if(r.kind!=='constraint_rehearsal'||r.copy_only!==true||r.rollback_verified!==true)fail()
  const {scanned,text_rows,changed,constraint_blocked}=r
  if(!int(scanned,0)||scanned>100000||!int(text_rows,0)||text_rows>scanned||!int(changed,0)||changed>text_rows||typeof constraint_blocked!=='boolean'||(constraint_blocked&&changed===0))fail()
  if((exit===0)!==(changed===0&&!constraint_blocked))throw new ReportError('status')
  return {scanned,text_rows,changed,constraint_blocked,rollback_verified:true}
}
