import { MAX_BYTES, MAX_LINE, ReportError } from './report.ts'
export type Candidate = { group:number; records:number[] }
export type Candidates = { column:number|null; columns:number[]; groups:Candidate[]; recordCount:number }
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
  let columns:number[]=[]
  let lastFirst=0
  for(const raw of text.split('\n')){
    if(!raw.trim())continue
    // A group of 100,000 record ordinals fits the CLI's input contract.
    if(raw.length>MAX_LINE||groups.length>=50_000)throw new ReportError('limit')
    let value:unknown
    try{value=JSON.parse(raw)}catch{fail()}
    if(!value||typeof value!=='object'||Array.isArray(value))fail()
    const r=value as Record<string,unknown>
    if(Object.keys(r).some(k=>!['schema_version','column','columns','group','records'].includes(k))||
       r.schema_version!==1||r.group!==groups.length+1||
       !Array.isArray(r.records)||r.records.length<2||r.records.length>100_000)fail()
    const single=Object.hasOwn(r,'column')
    const multi=Object.hasOwn(r,'columns')
    if(single===multi)fail()
    let selected:number[]
    if(single){
      if(!valid(r.column,1,1024))fail()
      selected=[r.column]
    }else{
      if(!Array.isArray(r.columns)||r.columns.length<1||r.columns.length>8||!r.columns.every(c=>valid(c,1,1024))||new Set(r.columns).size!==r.columns.length)fail()
      selected=r.columns as number[]
    }
    if(groups.length&&(single!==(column!==null)||selected.length!==columns.length||selected.some((c,i)=>c!==columns[i])))fail()
    column=single?selected[0]:null
    columns=selected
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
  return {column,columns,groups,recordCount:seen.size}
}

export function reviewManifest(report:Candidates,digest:string,decisions:Readonly<Record<number,Decision>>) {
  if(!/^[a-f0-9]{64}$/.test(digest))fail()
  for(const [key,value] of Object.entries(decisions)){
    if(!/^[1-9]\d*$/.test(key)||Number(key)>report.groups.length||
       !['pending','confirmed','rejected'].includes(value))fail()
  }
  return {schema_version:1,kind:'candidate_review',report_sha256:digest,
    ...(report.column===null&&report.columns.length?{columns:report.columns}:{column:report.column}),review_only:true,execution_authorized:false,
    decisions:report.groups.map(g=>({group:g.group,decision:decisions[g.group]??'pending'}))}
}
