import { ReportError, MAX_BYTES } from './report.ts'
export type SqlColumn = { column:number; auditable:boolean }
export function parseSqlColumns(bytes:Uint8Array,exit:number):SqlColumn[] {
  if(exit!==0)throw new ReportError('status')
  if(bytes.byteLength>MAX_BYTES)throw new ReportError('size')
  let text:string
  try{text=new TextDecoder('utf-8',{fatal:true}).decode(bytes)}catch{throw new ReportError('encoding')}
  const result:SqlColumn[]=[]
  let previous=0
  for(const line of text.split('\n')){
    if(!line.trim())continue
    if(line.length>4096||result.length>=1600)throw new ReportError('limit')
    let value:unknown
    try{value=JSON.parse(line)}catch{throw new ReportError('format')}
    if(!value||typeof value!=='object'||Array.isArray(value))throw new ReportError('format')
    const r=value as Record<string,unknown>
    if(Object.keys(r).length!==3||r.schema_version!==1||typeof r.column!=='number'||!Number.isSafeInteger(r.column)||r.column<=previous||r.column>1600||typeof r.auditable!=='boolean')throw new ReportError('format')
    previous=r.column
    result.push({column:r.column,auditable:r.auditable})
  }
  return result
}
