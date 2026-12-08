import { MAX_BYTES, MAX_LINE, ReportError } from './report.ts'
export type Candidate = { group:number; records:number[] }
export type Candidates = { column:number|null; groups:Candidate[]; recordCount:number }
export type Decision = 'pending'|'confirmed'|'rejected'
const valid=(v:unknown,min:number,max:number):v is number=>typeof v==='number'&&Number.isSafeInteger(v)&&v>=min&&v<=max
function fail():never { throw new ReportError('format') }

export function parseCandidates(bytes:Uint8Array,exit:number):Candidates {
  if(exit!==0&&exit!==1)throw new ReportError('status')
  if(bytes.byteLength>MAX_BYTES)throw new ReportError('size')
  let text:string
  try{text=new TextDecoder('utf-8',{fatal:true}).decode(bytes)}catch{throw new ReportError('encoding')}
  const groups:Candidate[]=[]
  const seen=new Set<number>()
  let column:number|null=null
  let lastFirst=0
  for(const raw of text.split('\n')){
    if(!raw.trim())continue
    // A group of 100,000 record ordinals fits the CLI's input contract.
    if(raw.length>MAX_LINE||groups.length>=50_000)throw new ReportError('limit')
    let value:unknown
    try{value=JSON.parse(raw)}catch{fail()}
    if(!value||typeof value!=='object'||Array.isArray(value))fail()
    const r=value as Record<string,unknown>
    if(Object.keys(r).some(k=>!['schema_version','column','group','records'].includes(k))||
       r.schema_version!==1||!valid(r.column,1,1024)||r.group!==groups.length+1||
       !Array.isArray(r.records)||r.records.length<2||r.records.length>100_000)fail()
    if(column!==null&&column!==r.column)fail()
    column=r.column
    const records:number[]=[]
    let previous=0
    for(const n of r.records){
      if(!valid(n,1,100_000)||n<=previous||seen.has(n))fail()
      seen.add(n);records.push(n);previous=n
    }
    if(records[0]<=lastFirst)fail()
    lastFirst=records[0]
    groups.push({group:groups.length+1,records})
  }
  if((exit===0)!==(groups.length===0))throw new ReportError('status')
  return {column,groups,recordCount:seen.size}
}

export function reviewManifest(report:Candidates,digest:string,decisions:Readonly<Record<number,Decision>>) {
  if(!/^[a-f0-9]{64}$/.test(digest))fail()
  for(const [key,value] of Object.entries(decisions)){
    if(!/^[1-9]\d*$/.test(key)||Number(key)>report.groups.length||
       !['pending','confirmed','rejected'].includes(value))fail()
  }
  return {schema_version:1,kind:'candidate_review',report_sha256:digest,
    column:report.column,review_only:true,execution_authorized:false,
    decisions:report.groups.map(g=>({group:g.group,decision:decisions[g.group]??'pending'}))}
}
