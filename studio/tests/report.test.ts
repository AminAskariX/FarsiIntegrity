import test from 'node:test'
import assert from 'node:assert/strict'
import { parseReport, ReportError, MAX_BYTES, MAX_ROWS } from '../src/report.ts'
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
