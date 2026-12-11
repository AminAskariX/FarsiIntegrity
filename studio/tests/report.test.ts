import test from 'node:test'
import assert from 'node:assert/strict'
import { parseReport, parsePlan, parseSimulation, parseConstraintRehearsal, ReportError, MAX_BYTES, MAX_ROWS } from '../src/report.ts'
const bytes=(s:string)=>new TextEncoder().encode(s)
const line=JSON.stringify({schema_version:1,line:1,byte_offset:2,code:'unicode.arabic-letter'})
test('aggregates known private report rows',()=>{
  const fk=JSON.stringify({schema_version:1,child:1,parent:2,constraint:0,count:3,code:'sqlite.foreign-key'})
  const result=parseReport(bytes(line+'\n'+fk),1)
  assert.equal(result.total,4)
  assert.equal(result.findings.length,2)
  assert.equal(result.counts['sqlite.foreign-key'],3)
})
test('rejects incomplete or inconsistent exits',()=>{
  for(const [text,exit] of [[line,0],['',1],[line,2]] as const)assert.throws(()=>parseReport(bytes(text),exit),ReportError)
  assert.equal(parseReport(bytes(''),0).total,0)
})
test('rejects unknown data and hostile fields without echo',()=>{
  for(const input of [line.replace('arabic-letter','<script>secret</script>'),line.slice(0,-1)+',"value":"private"}','{"__proto__":{}}','not-json',line.replace('"line":1','"line":-1')]){
    assert.throws(()=>parseReport(bytes(input),1),(e:unknown)=>e instanceof ReportError&&e.message==='format')
  }
})
test('enforces input bounds and UTF-8',()=>{
  assert.throws(()=>parseReport(new Uint8Array(MAX_BYTES+1),1),ReportError)
  assert.throws(()=>parseReport(new Uint8Array([255]),1),ReportError)
  assert.throws(()=>parseReport(bytes((line+'\n').repeat(MAX_ROWS+1)),1),ReportError)
})

test('validates dependency summaries and rejects inconsistent partitions',()=>{
  const plan={schema_version:1,kind:'dependency_plan',metadata_only:true,order:[1],blocked:[2,3,4],cycles:[[2]],missing_parent:[3],blocked_dependents:[4]}
  assert.deepEqual(parsePlan(bytes(JSON.stringify(plan)),1).cycles,[[2]])
  for(const bad of [{...plan,order:[1,2]},{...plan,cycles:[[2,3],[3]]},{...plan,blocked_dependents:[]},{...plan,raw:'private'}])assert.throws(()=>parsePlan(bytes(JSON.stringify(bad)),1),ReportError)
  assert.throws(()=>parsePlan(bytes(JSON.stringify(plan)),0),ReportError)
})
test('simulation validates limits and rollback status',()=>{
  const s={schema_version:1,kind:'normalization_simulation',staging_only:true,scanned:10,text_rows:8,changed:2,collision_groups:1,rollback_verified:true}
  assert.equal(parseSimulation(bytes(JSON.stringify(s)),1).changed,2)
  for(const bad of [{...s,changed:9},{...s,rollback_verified:false},{...s,collision_groups:3},{...s,scanned:100001}])assert.throws(()=>parseSimulation(bytes(JSON.stringify(bad)),1),ReportError)
})


import { parseCandidates, reviewManifest } from '../src/candidates.ts'
test('candidate import and review manifest bind decisions to report hash',()=>{
  const text=[{schema_version:1,column:2,group:1,records:[1,3]},{schema_version:1,column:2,group:2,records:[2,4]}].map(r=>JSON.stringify(r)).join('\n')
  const r=parseCandidates(bytes(text),1)
  assert.equal(r.recordCount,4)
  const manifest=reviewManifest(r,'a'.repeat(64),{1:'confirmed'})
  assert.deepEqual(manifest.decisions,[{group:1,decision:'confirmed'},{group:2,decision:'pending'}])
  assert.equal(manifest.execution_authorized,false)
  assert.throws(()=>reviewManifest(r,'bad',{}),ReportError)
  assert.throws(()=>reviewManifest(r,'a'.repeat(64),{3:'rejected'}),ReportError)
  assert.throws(()=>parseCandidates(bytes(text),0),ReportError)
  assert.deepEqual(parseCandidates(bytes(''),0).groups,[])
})
test('rejects overlapping groups, noncanonical ordinals and raw values',()=>{
  const base={schema_version:1,column:2,group:1,records:[1,3]}
  for(const bad of [{...base,records:[3,1]},{...base,records:[1,1]},{...base,records:[1,100001]},{...base,raw:'private'}]){
    assert.throws(()=>parseCandidates(bytes(JSON.stringify(bad)),1),ReportError)
  }
  assert.throws(()=>parseCandidates(bytes(JSON.stringify(base)+'\n'+JSON.stringify({...base,group:2,records:[2,3]})),1),ReportError)
})


import { serializePolicies,csvArguments } from '../src/policies.ts'
test('rule builder emits exact positional CLI vocabulary',()=>{
  const rules=[{kind:'id',required:true},{kind:'toman',required:false},{kind:'jalali',required:true}] as const
  assert.equal(serializePolicies(rules),'id,toman?,jalali')
  assert.deepEqual(csvArguments(rules),['audit-csv','--schema','id,toman?,jalali'])
  assert.throws(()=>serializePolicies([]))
  assert.throws(()=>serializePolicies(Array.from({length:1025},()=>({kind:'text',required:true}))))
  assert.throws(()=>serializePolicies([{kind:'text; rm' as any,required:true}]))
})


test('composite candidate import retains ordered columns and rejects mixed formats',()=>{
  const base={schema_version:1,columns:[2,1],group:1,records:[1,3]}
  const r=parseCandidates(bytes(JSON.stringify(base)),1)
  assert.deepEqual(r.columns,[2,1])
  assert.deepEqual(reviewManifest(r,'a'.repeat(64),{}).columns,[2,1])
  for(const bad of [{...base,column:2},{...base,columns:[1,1]},{...base,columns:[0]},{...base,columns:[]}]){
    assert.throws(()=>parseCandidates(bytes(JSON.stringify(bad)),1),ReportError)
  }
  assert.throws(()=>parseCandidates(bytes(JSON.stringify(base)+'\n'+JSON.stringify({...base,group:2,columns:[1,2],records:[2,4]})),1),ReportError)
})


test('Excel findings retain real sparse coordinates and one explicit worksheet',()=>{
  const base={schema_version:1,sheet:2,record:7,column:16384,byte_offset:4,code:'unicode.arabic-letter'}
  const result=parseReport(bytes(JSON.stringify(base)),1)
  assert.equal(result.sheet,2)
  assert.deepEqual(result.findings[0],{code:'unicode.arabic-letter',sheet:2,record:7,column:16384,offset:4,count:1})
  for(const bad of [{...base,sheet:0},{...base,sheet:257},{...base,column:16385},{...base,record:1048577},{...base,code:'schema.money'},{...base,value:'private'}]){
    assert.throws(()=>parseReport(bytes(JSON.stringify(bad)),1),ReportError)
  }
  assert.throws(()=>parseReport(bytes(JSON.stringify(base)+'\n'+JSON.stringify({...base,sheet:3})),1),ReportError)
  assert.throws(()=>parseReport(bytes(JSON.stringify(base)+'\n'+line),1),ReportError)
})

import { parseSqlColumns } from '../src/sqlColumns.ts'
test('SQL metadata permits sparse physical ordinals and rejects names or values',()=>{
  const row={schema_version:1,column:2,auditable:true}
  assert.deepEqual(parseSqlColumns(bytes(JSON.stringify(row)),0),[{column:2,auditable:true}])
  assert.deepEqual(parseSqlColumns(bytes(''),0),[])
  for(const bad of [{...row,name:'private'},{...row,column:1601},{...row,auditable:1},{...row,column:0},{...row,raw:'private'}])assert.throws(()=>parseSqlColumns(bytes(JSON.stringify(bad)),0),ReportError)
  assert.throws(()=>parseSqlColumns(bytes(JSON.stringify(row)+'\n'+JSON.stringify(row)),0),ReportError)
  assert.throws(()=>parseSqlColumns(bytes(JSON.stringify(row)),1),ReportError)
})


test('full-copy constraint report distinguishes blocked changes from rollback verification',()=>{
  const base={schema_version:1,kind:'constraint_rehearsal',copy_only:true,scanned:4,text_rows:3,changed:1,constraint_blocked:true,rollback_verified:true}
  assert.deepEqual(parseConstraintRehearsal(bytes(JSON.stringify(base)),1),{scanned:4,text_rows:3,changed:1,constraint_blocked:true,rollback_verified:true})
  const clean={...base,changed:0,constraint_blocked:false}
  assert.equal(parseConstraintRehearsal(bytes(JSON.stringify(clean)),0).changed,0)
  for(const bad of [{...base,copy_only:false},{...base,rollback_verified:false},{...base,changed:0},{...base,changed:4},{...base,constraint_blocked:1},{...base,scanned:100001},{...base,source:'private'}]){
    assert.throws(()=>parseConstraintRehearsal(bytes(JSON.stringify(bad)),1),ReportError)
  }
  assert.throws(()=>parseConstraintRehearsal(bytes(JSON.stringify(base)),0),ReportError)
})
