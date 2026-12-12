<script setup lang="ts">
import {computed,ref,watch,onBeforeUnmount} from 'vue'
import {parseReport,type Report,MAX_BYTES} from './report.ts'
const props=defineProps<{lang:'fa'|'en';sessionToken:string}>()
type Profile={id:number;engine:'postgres'|'mysql'}
type Table={schema_version:1;table:number;name:string;columns:number}
type Column={schema_version:1;column:number;name:string;auditable:boolean}
const open=ref(false),busy=ref(false),failed=ref(false),loaded=ref(false)
const profiles=ref<Profile[]>([]),tables=ref<Table[]>([]),columns=ref<Column[]>([])
const selectedProfile=ref(0),table=ref(''),column=ref('')
const tablesLoaded=ref(false),columnsLoaded=ref(false)
type Preview={scanned:number;text_rows:number;changed:number;collision_groups:number}
const digits=ref<'preserve'|'ascii'|'persian'>('preserve')
const preview=ref<Preview|null>(null)
const report=ref<Report|null>(null),page=ref(1)
const fa=computed(()=>props.lang==='fa')
const available=computed(()=>/^[A-Za-z0-9_-]{32,128}$/.test(props.sessionToken))
const pages=computed(()=>Math.max(1,Math.ceil((report.value?.findings.length??0)/25)))
let generation=0
let controller:AbortController|null=null
function cancel(){generation++;controller?.abort();controller=null;busy.value=false;failed.value=false}
function clearReport(){report.value=null;preview.value=null;page.value=1}
function clearColumns(){column.value='';columns.value=[];columnsLoaded.value=false;clearReport()}
function clearTables(){table.value='';tables.value=[];tablesLoaded.value=false;clearColumns()}
function clear(){cancel();profiles.value=[];selectedProfile.value=0;loaded.value=false;clearTables()}
watch(()=>props.sessionToken,clear)
onBeforeUnmount(clear)
function toggle(){open.value=!open.value;if(!open.value)clear()}
const safeName=(v:unknown):v is string=>typeof v==='string'&&/^[A-Za-z_][A-Za-z0-9_]{0,62}$/.test(v)
const integer=(v:unknown,max:number):v is number=>typeof v==='number'&&Number.isSafeInteger(v)&&v>0&&v<=max
function ensure(v:unknown):asserts v{if(!v)throw new Error('invalid source response')}
async function run(operation:'list'|'discover'|'columns'|'audit'|'preview'){
  if(!available.value||busy.value)return
  if(operation==='list')clear()
  else if(operation==='discover')clearTables()
  else if(operation==='columns')clearColumns()
  else clearReport()
  cancel()
  const token=generation
  controller=new AbortController()
  busy.value=true
  try{
    const body:Record<string,unknown>={operation}
    if(operation!=='list'){
      ensure(profiles.value.some(p=>p.id===selectedProfile.value))
      body.profile=selectedProfile.value
    }
    if(operation==='columns'||operation==='audit'||operation==='preview'){
      ensure(tables.value.some(t=>t.name===table.value))
      body.table=table.value
    }
    if(operation==='audit'||operation==='preview'){
      ensure(columns.value.some(c=>c.name===column.value&&c.auditable))
      body.column=column.value
      if(operation==='preview')body.digits=digits.value
    }
    const response=await fetch('/api/sources',{method:'POST',headers:{'Content-Type':'application/json','X-FarsiIntegrity-Local':'1','X-FarsiIntegrity-Session':props.sessionToken},body:JSON.stringify(body),credentials:'omit',cache:'no-store',redirect:'error',signal:controller.signal})
    ensure(response.ok&&response.headers.get('X-FarsiIntegrity-Bridge')==='1')
    const raw=await response.arrayBuffer()
    ensure(raw.byteLength<=MAX_BYTES)
    const data=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw))
    ensure(data.schema_version===1&&data.read_only===true&&data.operation===operation)
    if(token!==generation)return
    if(operation==='list'){
      ensure(Array.isArray(data.profiles)&&data.profiles.length<=8&&data.profiles.every((p:Profile,i:number)=>p.id===i+1&&['postgres','mysql'].includes(p.engine)))
      profiles.value=data.profiles.map((p:Profile)=>({id:p.id,engine:p.engine}))
      loaded.value=true
    }else if(operation==='discover'){
      ensure(Array.isArray(data.tables)&&data.tables.length<=1024&&data.tables.every((t:Table)=>t.schema_version===1&&integer(t.table,1024)&&safeName(t.name)&&Number.isSafeInteger(t.columns)&&t.columns>=0&&t.columns<=1600))
      tables.value=data.tables.map((t:Table)=>({schema_version:1,table:t.table,name:t.name,columns:t.columns}))
      tablesLoaded.value=true
    }else if(operation==='columns'){
      ensure(Array.isArray(data.columns)&&data.columns.length<=1600&&data.columns.every((c:Column)=>c.schema_version===1&&integer(c.column,1600)&&safeName(c.name)&&typeof c.auditable==='boolean'))
      columns.value=data.columns.map((c:Column)=>({schema_version:1,column:c.column,name:c.name,auditable:c.auditable}))
      columnsLoaded.value=true
    }else if(operation==='preview'){
      const s=data.summary
      ensure(s&&typeof s==='object'&&!Array.isArray(s)&&Object.keys(s).length===8)
      ensure(s.schema_version===1&&s.kind==='sql_normalization_preview'&&s.read_only===true&&s.digits===body.digits)
      ensure([s.scanned,s.text_rows,s.changed,s.collision_groups].every(n=>Number.isSafeInteger(n)&&n>=0))
      ensure(s.scanned<=1000&&s.text_rows<=s.scanned&&s.changed<=s.text_rows&&s.collision_groups<=s.changed&&s.collision_groups<=Math.floor(s.text_rows/2))
      preview.value={scanned:s.scanned,text_rows:s.text_rows,changed:s.changed,collision_groups:s.collision_groups}
    }else{
      ensure(typeof data.report==='string'&&(data.exit===0||data.exit===1))
      report.value=parseReport(new TextEncoder().encode(data.report),data.exit)
    }
  }catch{if(token===generation)failed.value=true}
  finally{if(token===generation){busy.value=false;controller=null}}
}
</script>
<template>
  <section class="panel" style="margin-top:16px">
    <div class="section-head"><h3>{{fa?'منابع SQL محلی':'Local SQL sources'}}</h3><button data-testid="sources-toggle" @click="toggle" :aria-expanded="open">{{open?'−':'+'}}</button></div>
    <div v-if="open">
      <p>{{fa?'فقط پروفایل‌های معرفی‌شده هنگام راه‌اندازی پل؛ نام جداول و ستون‌ها با انتخاب شما خوانده می‌شوند.':'Only profiles configured at bridge startup. Table and column names are read on your explicit request.'}}</p>
      <button data-testid="sources-list" :disabled="!available||busy" @click="run('list')">{{fa?'بارگیری منابع مجاز':'Load configured sources'}}</button>
      <p v-if="loaded&&!profiles.length">{{fa?'منبعی تنظیم نشده است.':'No configured sources.'}}</p>
      <div v-if="profiles.length" class="fields">
        <label>{{fa?'منبع':'Source'}}<select data-testid="sources-profile" v-model="selectedProfile" @change="clearTables()" :disabled="busy"><option :value="0">—</option><option v-for="p in profiles" :key="p.id" :value="p.id">{{p.engine}} · {{p.id}}</option></select></label>
        <button data-testid="sources-discover" :disabled="busy||!selectedProfile" @click="run('discover')">{{fa?'کشف جداول':'Discover tables'}}</button>
        <p v-if="tablesLoaded&&!tables.length">{{fa?'جدول قابل انتخاب یافت نشد.':'No selectable tables.'}}</p>
        <template v-if="tables.length">
          <label>{{fa?'جدول':'Table'}}<select data-testid="sources-table" v-model="table" @change="clearColumns()" :disabled="busy"><option value="">—</option><option v-for="t in tables" :key="t.table" :value="t.name">{{t.name}} · {{t.columns}}</option></select></label>
          <button data-testid="sources-columns" :disabled="busy||!table" @click="run('columns')">{{fa?'کشف ستون‌ها':'Discover columns'}}</button>
        </template>
        <p v-if="columnsLoaded&&!columns.length">{{fa?'ستون قابل مشاهده یافت نشد.':'No visible columns.'}}</p>
        <template v-if="columns.length">
          <label>{{fa?'ستون متنی':'Text column'}}<select data-testid="sources-column" v-model="column" @change="clearReport()" :disabled="busy"><option value="">—</option><option v-for="c in columns" :key="c.column" :value="c.name" :disabled="!c.auditable">{{c.name}}{{c.auditable?'':' · ×'}}</option></select></label>
          <label>{{fa?'سیاست ارقام':'Digit policy'}}<select data-testid="sources-digits" v-model="digits" @change="clearReport()" :disabled="busy"><option value="preserve">{{fa?'حفظ':'Preserve'}}</option><option value="ascii">{{fa?'انگلیسی':'ASCII'}}</option><option value="persian">{{fa?'فارسی':'Persian'}}</option></select></label>
          <button data-testid="sources-preview" :disabled="busy||!column" @click="run('preview')">{{fa?'پیش‌نمایش نرمال‌سازی':'Preview normalization'}}</button>
          <button data-testid="sources-audit" :disabled="busy||!column" @click="run('audit')">{{fa?'ممیزی فقط‌خواندنی':'Run read-only audit'}}</button>
        </template>
      </div>
      <p v-if="busy" role="status">{{fa?'در حال بررسی منبع':'Inspecting source'}}</p>
      <p v-if="failed" role="alert">{{fa?'درخواست منبع رد شد؛ گزارش ناقص معتبر نیست.':'Source request rejected; discard incomplete results.'}}</p>
      <div v-if="preview" data-testid="sources-preview-result">
        <h3>{{fa?'پیش‌نمایش تغییرات':'Proposed changes'}}</h3>
        <div class="section-head"><span>{{fa?'رکوردهای بررسی‌شده':'Scanned rows'}}</span><strong>{{preview.scanned}}</strong></div>
        <div class="section-head"><span>{{fa?'رکوردهای متنی':'Text rows'}}</span><strong>{{preview.text_rows}}</strong></div>
        <div class="section-head"><span>{{fa?'تغییرات پیشنهادی':'Proposed changes'}}</span><strong data-testid="sources-preview-changed">{{preview.changed}}</strong></div>
        <div class="section-head"><span>{{fa?'گروه‌های برخورد':'Collision groups'}}</span><strong>{{preview.collision_groups}}</strong></div>
        <p>{{fa?'فقط‌خواندنی؛ بررسی برابری دقیق رشته، نه محدودیت‌ها یا collation پایگاه داده. هیچ تغییری اعمال نمی‌شود.':'Read-only exact-string comparison, not database constraints or collation. No changes applied.'}}</p>
      </div>
      <div v-if="report" data-testid="sources-result">
        <h3>{{fa?'مجموع یافته‌ها':'Total findings'}}: {{report.total}}</h3>
        <p>{{fa?'شماره رکورد ترتیب اسکن است، نه شناسه پایدار.':'Record numbers are scan ordinals, not stable row IDs.'}}</p>
        <div class="table-wrap"><table><thead><tr><th>{{fa?'قانون':'Rule'}}</th><th>{{fa?'رکورد':'Record'}}</th><th>{{fa?'بایت':'Byte'}}</th></tr></thead><tbody><tr v-for="(r,i) in report.findings.slice((page-1)*25,page*25)" :key="i"><td><code dir="ltr">{{r.code}}</code></td><td>{{r.record}}</td><td>{{r.offset??'—'}}</td></tr></tbody></table></div>
        <div class="pagination"><button :disabled="page===1" @click="page--">{{fa?'قبلی':'Previous'}}</button><span>{{page}} / {{pages}}</span><button :disabled="page>=pages" @click="page++">{{fa?'بعدی':'Next'}}</button></div>
      </div>
    </div>
  </section>
</template>
