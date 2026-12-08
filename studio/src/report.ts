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
export type Finding = { code: Code; record: number; column?: number; offset?: number; count: number }
export type Report = { findings: Finding[]; counts: Partial<Record<Code, number>>; total: number }
export type ImportError = 'size' | 'encoding' | 'format' | 'limit' | 'status'
export class ReportError extends Error {
  constructor(public readonly reason: ImportError) { super(reason) }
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
    if (int(r.line,1)) {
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
  for (const raw of text.split('\n')) {
    if (!raw.trim()) continue
    if (raw.length > MAX_LINE || findings.length === MAX_ROWS) throw new ReportError('limit')
    let value: unknown
    try { value = JSON.parse(raw) } catch { fail() }
    const finding = decode(value)
    findings.push(finding)
    counts[finding.code] = (counts[finding.code] ?? 0) + finding.count
    total += finding.count
  }
  if ((exit === 0 && total !== 0) || (exit === 1 && total === 0)) throw new ReportError('status')
  return { findings, counts, total }
}
