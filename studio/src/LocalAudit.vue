<script setup lang="ts">
import {computed,ref,onBeforeUnmount,watch} from 'vue'
import {parseReport,type Report} from './report.ts'
const props=defineProps<{lang:'fa'|'en';schema:string}>()
const localOrigin = window.location.protocol === 'http:' && window.location.hostname === '127.0.0.1'
const open=ref(false)
const mode=ref<'text'|'csv'|'jsonl'|'typed-csv'>('text')
const file=ref<File|null>(null)
const busy=ref(false)
const failed=ref(false)
const result=ref<Report|null>(null)
let controller:AbortController|null=null
let generation=0
const fa=computed(()=>props.lang==='fa')
function reset(){generation++;controller?.abort();controller=null;busy.value=false;failed.value=false;result.value=null}
onBeforeUnmount(reset)
watch(()=>props.schema, value=>{reset();if(value){mode.value='typed-csv';open.value=true}})
function choose(e:Event){reset();file.value=(e.target as HTMLInputElement).files?.[0]??null}
async function run(){
  if(!localOrigin||!file.value||busy.value||(mode.value==='typed-csv'&&!props.schema))return
  reset()
  const token=generation
  const selected=file.value
  if(selected.size>65536){failed.value=true;return}
  controller=new AbortController()
  busy.value=true
  try{
    const signal=controller.signal
    const health=await fetch('/api/health',{signal,credentials:'omit',cache:'no-store',redirect:'error'})
    if(!health.ok||health.headers.get('X-FarsiIntegrity-Bridge')!=='1')throw new Error('bridge')
    const capabilities=await health.json()
    if(capabilities.bridge_version!==1||capabilities.read_only!==true||token!==generation)throw new Error('bridge')
    const headers:Record<string,string>={'Content-Type':'application/octet-stream','X-FarsiIntegrity-Local':'1'}
    if(mode.value==='typed-csv')headers['X-FarsiIntegrity-Schema']=props.schema
    const response=await fetch('/api/audit/'+mode.value,{method:'POST',headers,body:selected,signal,credentials:'omit',cache:'no-store',redirect:'error'})
    if(!response.ok)throw new Error('bridge')
    if(response.headers.get('X-FarsiIntegrity-Bridge')!=='1')throw new Error('bridge identity')
    const data=await response.json()
    if(typeof data.report!=='string'||(data.exit!==0&&data.exit!==1))throw new Error('format')
    const parsed=parseReport(new TextEncoder().encode(data.report),data.exit)
    if(token===generation)result.value=parsed
  }catch{if(token===generation)failed.value=true}
  finally{if(token===generation){busy.value=false;controller=null}}
}
</script>
<template>
  <section class="panel">
    <div class="section-head"><h2>{{fa?'ممیزی مستقیم محلی':'Direct local audit'}}</h2><button @click="open=!open;reset()" :aria-expanded="open" data-testid="local-toggle">{{open?'−':'+'}}</button></div>
    <div v-if="open && !localOrigin" role="alert">{{fa?'ممیزی مستقیم فقط در آدرس محلی 127.0.0.1 فعال است.':'Direct audit is only enabled on the local 127.0.0.1 address.'}}</div>
    <div v-if="open && localOrigin">
      <p>{{fa?'فقط با اجرای پل محلی روی همین کامپیوتر. فایل منتخب حداکثر ۶۴ KiB به موتور Rust محلی ارسال می‌شود؛ هیچ مسیر فایل یا دستور دلخواه پذیرفته نمی‌شود.':'Requires the local bridge on this computer. The selected file (max 64 KiB) is sent only to the local Rust engine; arbitrary paths and commands are not accepted.'}}</p>
      <div class="fields">
        <label>{{fa?'نوع ورودی':'Input format'}}<select v-model="mode" @change="reset()" :disabled="busy" data-testid="local-mode"><option value="text">Text</option><option value="csv">CSV</option><option value="typed-csv" :disabled="!schema">{{fa?'CSV با قوانین ستون':'Typed CSV'}}</option><option value="jsonl">JSONL</option></select></label>
        <label class="file">{{fa?'فایل ورودی':'Input file'}}<input type="file" data-testid="local-file" @change="choose" :disabled="busy"></label>
        <button data-testid="local-run" :disabled="!file||busy||(mode==='typed-csv'&&!schema)" @click="run">{{fa?'اجرای ممیزی فقط‌خواندنی':'Run read-only audit'}}</button>
      </div>
      <p v-if="mode==='typed-csv'" data-testid="active-schema"><code dir="ltr">{{schema}}</code></p>
      <p v-if="busy" role="status">{{fa?'در حال اجرا':'Running'}}</p>
      <p v-if="failed" role="alert">{{fa?'پل محلی در دسترس نیست یا ورودی معتبر نیست.':'Local bridge unavailable or invalid input.'}}</p>
      <div v-if="result" data-testid="local-result"><h3>{{fa?'مجموع یافته‌ها':'Total findings'}}: {{result.total}}</h3><div v-for="(count,code) in result.counts" :key="code" class="section-head"><code dir="ltr">{{code}}</code><span>{{count}}</span></div></div>
    </div>
  </section>
</template>
