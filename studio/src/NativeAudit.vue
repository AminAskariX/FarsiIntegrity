<script setup lang="ts">
import {computed,onBeforeUnmount,ref,watch} from 'vue'
import {nativeBridge} from './native.ts'
import {parseReport,type Report} from './report.ts'
const props=defineProps<{lang:'fa'|'en';schema:string}>()
const fa=computed(()=>props.lang==='fa')
const mode=ref<'text'|'csv'|'typed-csv'|'jsonl'>('text')
const file=ref<File|null>(null),busy=ref(false),failed=ref(false),open=ref(false)
const result=ref<Report|null>(null)
let generation=0
function reset(){generation++;busy.value=false;failed.value=false;result.value=null}
function choose(e:Event){reset();file.value=(e.target as HTMLInputElement).files?.[0]??null}
function toggle(){open.value=!open.value;if(!open.value){reset();file.value=null}}
watch(()=>props.schema,v=>{reset();if(v){mode.value='typed-csv';open.value=true}})
onBeforeUnmount(()=>{reset();file.value=null})
async function run(){
  const invoke=nativeBridge(),selected=file.value
  if(!invoke||!selected||busy.value||(mode.value==='typed-csv'&&!props.schema))return
  reset()
  const token=generation
  const format=mode.value,schema=format==='typed-csv'?props.schema:null
  if(selected.size>65536){failed.value=true;return}
  busy.value=true
  try{
    const source=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(await selected.arrayBuffer())
    if(token!==generation)return
    const raw=await invoke('native_audit',{mode:format,source,schema})
    if(token!==generation)return
    if(typeof raw!=='object'||raw===null)throw new Error('format')
    const data=raw as Record<string,unknown>
    if(Object.keys(data).length!==2||typeof data.report!=='string'||(data.exit!==0&&data.exit!==1))throw new Error('format')
    result.value=parseReport(new TextEncoder().encode(data.report),data.exit)
  }catch{if(token===generation)failed.value=true}
  finally{if(token===generation)busy.value=false}
}
</script>
<template>
  <section class="panel">
    <div class="section-head"><h2>{{fa?'ممیزی بومی دسکتاپ':'Native desktop audit'}}</h2><button @click="toggle" :aria-expanded="open" data-testid="native-toggle">{{open?'−':'+'}}</button></div>
    <div v-if="open">
      <p>{{fa?'پردازش مستقیم در موتور Rust، بدون سرور محلی یا ارسال شبکه‌ای. سقف فایل ۶۴ KiB است.':'Direct Rust processing without a local HTTP server or network upload. File limit: 64 KiB.'}}</p>
      <div class="fields">
        <label>{{fa?'نوع ورودی':'Input format'}}<select v-model="mode" @change="reset()" :disabled="busy" data-testid="native-mode"><option value="text">Text</option><option value="csv">CSV</option><option value="typed-csv" :disabled="!schema">{{fa?'CSV با قوانین ستون':'Typed CSV'}}</option><option value="jsonl">JSONL</option></select></label>
        <label class="file">{{fa?'فایل ورودی':'Input file'}}<input type="file" @change="choose" :disabled="busy" data-testid="native-file"></label>
        <button @click="run" :disabled="!file||busy||(mode==='typed-csv'&&!schema)" data-testid="native-run">{{fa?'اجرای ممیزی فقط‌خواندنی':'Run read-only audit'}}</button>
      </div>
      <p v-if="busy" role="status">{{fa?'در حال اجرا':'Running'}}</p>
      <p v-if="failed" role="alert">{{fa?'ورودی یا گزارش رد شد؛ هیچ نتیجه ناقصی معتبر نیست.':'Input or report rejected; no partial result is valid.'}}</p>
      <div v-if="result" data-testid="native-result"><h3>{{fa?'مجموع یافته‌ها':'Total findings'}}: {{result.total}}</h3><div v-for="(count,code) in result.counts" :key="code" class="section-head"><code dir="ltr">{{code}}</code><span>{{count}}</span></div></div>
      <p>{{fa?'مدیریت SQL و مهاجرت در این پیش‌نمایش بومی فعال نیست.':'SQL management and migration are not enabled in this native preview.'}}</p>
    </div>
  </section>
</template>
