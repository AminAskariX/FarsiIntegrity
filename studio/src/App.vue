<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { CODES, MAX_BYTES, parseReport, parsePlan, parseSimulation, parseConstraintRehearsal, ReportError, type Code, type Report, type Plan, type Simulation, type ConstraintRehearsal } from './report.ts'
import { parseSqlColumns, type SqlColumn } from './sqlColumns.ts'
import CandidateReview from './CandidateReview.vue'
import RuleBuilder from './RuleBuilder.vue'
import LocalAudit from './LocalAudit.vue'
import NativeAudit from './NativeAudit.vue'
import {nativeBridge} from './native.ts'
const native=!!nativeBridge()
import { parseCandidates, type Candidates } from './candidates.ts'
const sqlColumns = ref<SqlColumn[]|null>(null)
const sqlPage = ref(1)
const candidates = ref<Candidates|null>(null)
const candidateDigest = ref('')
const csvSpec = ref('')
const lang = ref<'fa'|'en'>('fa')
const theme = ref<'light'|'dark'>('dark')
const exit = ref<number>(-1)
const report = ref<Report|null>(null)
const mode = ref<'findings'|'plan'|'simulation'|'constraints'|'candidates'|'sql-columns'>('findings')
const plan = ref<Plan|null>(null)
const simulation = ref<Simulation|null>(null)
const constraints = ref<ConstraintRehearsal|null>(null)
const error = ref('')
const loading = ref(false)
const filter = ref<Code|'all'>('all')
const page = ref(1)
const fileInput = ref<HTMLInputElement|null>(null)
let generation = 0
const copy = {
  fa: { title:'مرکز سلامت داده', intro:'تحلیل محلی گزارش‌های ممیزی فارسی، بدون ارسال داده به سرور خارجی.', local:'محلی · فقط‌خواندنی', import:'ورود گزارش JSONL', exit:'کد خروج ممیزی را مشخص کنید', pick:'انتخاب فایل گزارش', clear:'پاک کردن نشست', empty:'گزارشی بارگذاری نشده است', help:'گزارش معتبر CLI را وارد کنید. خروج ۲ یعنی گزارش ناقص و غیرقابل اعتماد.', total:'مجموع یافته‌ها', rules:'قوانین فعال', records:'ردیف‌های گزارش', breakdown:'توزیع یافته‌ها', detail:'جزئیات گزارش', all:'همه قوانین', code:'شناسه قانون', record:'رکورد / جدول', column:'ستون / موقعیت', count:'تعداد', offset:'بایت', prev:'قبلی', next:'بعدی', zero:'بدون یافته', loading:'در حال پردازش', size:'فایل بزرگ‌تر از ۸ MiB است.', encoding:'کدگذاری UTF-8 معتبر نیست.', format:'ساختار گزارش پشتیبانی نمی‌شود.', limit:'سقف تعداد ردیف یا اندازه سطر رد شده است.', status:'کد خروج نامعتبر یا ناسازگار با گزارش است.', read:'خواندن فایل ناموفق بود.', note:'این نسخه مشاهده‌گر گزارش است، نه مجری مهاجرت.' },
  en: { title:'Data integrity workspace', intro:'Inspect Persian data audit reports locally. No external uploads.', local:'Local · Read-only', import:'Import JSONL report', exit:'Confirm CLI exit code', pick:'Choose report file', clear:'Clear session', empty:'No report loaded', help:'Import a completed CLI report. Exit 2 means incomplete and untrusted output.', total:'Total findings', rules:'Triggered rules', records:'Report rows', breakdown:'Finding distribution', detail:'Report details', all:'All rules', code:'Rule ID', record:'Record / table', column:'Column / position', count:'Count', offset:'Byte', prev:'Previous', next:'Next', zero:'No findings', loading:'Processing', size:'File exceeds 8 MiB.', encoding:'Invalid UTF-8.', format:'Unsupported report structure.', limit:'Report row or line limit exceeded.', status:'Exit code is invalid or inconsistent with the report.', read:'Could not read the file.', note:'This preview is a report viewer, not a migration executor.' }
}
const t = computed(()=>copy[lang.value])
const number = (n:number) => new Intl.NumberFormat(lang.value==='fa'?'fa-IR':'en-US').format(n)
const rows = computed(()=>report.value?.findings.filter(r=>filter.value==='all'||r.code===filter.value)??[])
const pages = computed(()=>Math.max(1,Math.ceil(rows.value.length/25)))
const visible = computed(()=>rows.value.slice((page.value-1)*25,page.value*25))
const distribution = computed(()=>CODES.flatMap(code=>{const n=report.value?.counts[code]??0;return n?[{code,n}]:[]}).sort((a,b)=>b.n-a.n))
watch([lang,theme],()=>{document.documentElement.lang=lang.value;document.documentElement.dir=lang.value==='fa'?'rtl':'ltr';document.documentElement.dataset.theme=theme.value},{immediate:true})
watch(filter,()=>page.value=1)
watch([exit,mode],()=>clear())
function clear(){generation++;sqlColumns.value=null;sqlPage.value=1;loading.value=false;report.value=null;plan.value=null;simulation.value=null;constraints.value=null;candidates.value=null;candidateDigest.value='';csvSpec.value='';error.value='';filter.value='all';page.value=1;if(fileInput.value)fileInput.value.value=''}
async function load(event:Event){
  const input=event.target as HTMLInputElement
  const file=input.files?.[0]
  clear()
  if(!file)return
  const token=generation
  loading.value=true
  try{
    if(exit.value!==0&&exit.value!==1)throw new ReportError('status')
    if(file.size>MAX_BYTES)throw new ReportError('size')
    const bytes=new Uint8Array(await file.arrayBuffer())
    if(token!==generation)return
    if(mode.value==='sql-columns')sqlColumns.value=parseSqlColumns(bytes,exit.value)
    else if(mode.value==='plan')plan.value=parsePlan(bytes,exit.value)
    else if(mode.value==='simulation')simulation.value=parseSimulation(bytes,exit.value)
    else if(mode.value==='constraints')constraints.value=parseConstraintRehearsal(bytes,exit.value)
    else if(mode.value==='candidates'){
      const parsed=parseCandidates(bytes,exit.value)
      const hash=await crypto.subtle.digest('SHA-256',bytes)
      if(token!==generation)return
      candidateDigest.value=Array.from(new Uint8Array(hash),b=>b.toString(16).padStart(2,'0')).join('')
      candidates.value=parsed
    }else report.value=parseReport(bytes,exit.value)
  }catch(e){if(token===generation)error.value=e instanceof ReportError?e.reason:'read'}
  finally{if(token===generation)loading.value=false}
}
</script>
<template>
  <div class="shell">
    <header class="top">
      <div class="brand"><span class="mark" aria-hidden="true">FI</span><div><strong>FarsiIntegrity</strong><small>STUDIO / 0.1</small></div></div>
      <div class="controls"><span class="status"><i></i>{{t.local}}</span><button @click="lang=lang==='fa'?'en':'fa'" aria-label="Switch language">{{lang==='fa'?'EN':'فارسی'}}</button><button @click="theme=theme==='dark'?'light':'dark'" aria-label="Switch theme">{{theme==='dark'?'☀':'☾'}}</button></div>
    </header>
    <main>
      <section class="hero"><div><p class="eyebrow">DATA QUALITY / WORKSPACE</p><h1>{{t.title}}</h1><p>{{t.intro}}</p></div><div class="hero-mark" aria-hidden="true"><span></span><span></span><span></span><b>✓</b></div></section>
      <section class="panel import"><div><h2>{{t.import}}</h2><p>{{t.help}}</p></div><div class="fields">
        <label>{{lang==='fa'?'نوع گزارش':'Report type'}}<select v-model="mode" data-testid="mode"><option value="findings">{{lang==='fa'?'یافته‌های ممیزی':'Audit findings'}}</option><option value="sql-columns">{{lang==='fa'?'ساختار ستون‌های SQL':'SQL column metadata'}}</option><option value="plan">{{lang==='fa'?'برنامه وابستگی':'Dependency plan'}}</option><option value="candidates">{{lang==='fa'?'بررسی تطابق رکوردها':'Candidate review'}}</option><option value="simulation">{{lang==='fa'?'شبیه‌سازی تراکنش':'Transaction rehearsal'}}</option><option value="constraints">{{lang==='fa'?'شبیه‌سازی محدودیت‌های SQLite':'SQLite constraint rehearsal'}}</option></select></label>
        <label>{{t.exit}}<select v-model.number="exit" data-testid="exit"><option :value="-1">—</option><option :value="0">0 · {{t.zero}}</option><option :value="1">1 · {{t.total}}</option><option :value="2">2 · Error</option></select></label>
        <label class="file">{{t.pick}}<input ref="fileInput" type="file" accept=".jsonl,.ndjson,.json,.txt" data-testid="file" :disabled="exit!==0&&exit!==1" @change="load"></label>
        <button class="secondary" @click="clear">{{t.clear}}</button>
      </div><p v-if="error" class="error" role="alert">{{t[error as keyof typeof t]}}</p><p v-if="loading" role="status">{{t.loading}}</p></section>
      <template v-if="report">
        <div class="metrics"><article class="panel"><span>{{t.total}}</span><strong data-testid="total">{{number(report.total)}}</strong></article><article class="panel"><span>{{t.rules}}</span><strong>{{number(distribution.length)}}</strong></article><article class="panel"><span>{{t.records}}</span><strong>{{number(report.findings.length)}}</strong></article></div>
        <section class="panel"><h2>{{t.breakdown}}</h2><p v-if="!distribution.length">{{t.zero}}</p><div v-for="item in distribution" :key="item.code" class="bar-row"><code dir="ltr">{{item.code}}</code><progress :max="report.total" :value="item.n"></progress><span>{{number(item.n)}}</span></div></section>
        <section class="panel"><div class="section-head"><h2>{{t.detail}}</h2><span v-if="report.sheet!==undefined" data-testid="xlsx-sheet">{{lang==='fa'?'کاربرگ':'Worksheet'}} {{number(report.sheet)}}</span><select v-model="filter" :aria-label="t.code"><option value="all">{{t.all}}</option><option v-for="item in distribution" :key="item.code" :value="item.code">{{item.code}}</option></select></div><div class="table-wrap"><table><thead><tr><th>{{t.code}}</th><th>{{report.sheet===undefined?t.record:(lang==='fa'?'سطر اکسل':'Excel row')}}</th><th>{{report.sheet===undefined?t.column:(lang==='fa'?'ستون اکسل':'Excel column')}}</th><th>{{t.offset}}</th><th>{{t.count}}</th></tr></thead><tbody><tr v-for="(row,i) in visible" :key="i"><td><code dir="ltr">{{row.code}}</code></td><td>{{number(row.record)}}</td><td>{{row.column===undefined?'—':number(row.column)}}</td><td>{{row.offset===undefined?'—':number(row.offset)}}</td><td>{{number(row.count)}}</td></tr></tbody></table></div><div class="pagination"><button :disabled="page===1" @click="page--">{{t.prev}}</button><span>{{number(page)}} / {{number(pages)}}</span><button :disabled="page===pages" @click="page++">{{t.next}}</button></div></section>
      </template>
      <template v-else-if="plan">
        <section class="panel"><h2>{{lang==='fa'?'پیش‌نمایش ترتیب مهاجرت':'Migration order preview'}}</h2><p>{{lang==='fa'?'فقط فراداده؛ مجوز اجرای مهاجرت نیست.':'Metadata only; not authorization to migrate.'}}</p>
          <div class="plan-grid"><article><h3>{{lang==='fa'?'ترتیب پیشنهادی':'Suggested order'}}</h3><ol data-testid="plan-order"><li v-for="id in plan.order" :key="id">{{lang==='fa'?'جدول':'Table'}} {{number(id)}}</li></ol></article>
          <article><h3>{{lang==='fa'?'جدول‌های مسدود':'Blocked tables'}} · {{number(plan.blocked.length)}}</h3><p v-if="!plan.blocked.length">—</p><ul data-testid="plan-blocked"><li v-for="id in plan.blocked" :key="id">{{lang==='fa'?'جدول':'Table'}} {{number(id)}}</li></ul></article></div>
          <div class="plan-grid"><article><h3>{{lang==='fa'?'حلقه‌های وابستگی':'Dependency cycles'}}</h3><p v-for="(group,i) in plan.cycles" :key="i">{{group.map(number).join(' ↔ ')}}</p></article><article><h3>{{lang==='fa'?'والد ناموجود':'Missing parent'}}</h3><p>{{plan.missing_parent.map(number).join(' · ')||'—'}}</p><h3>{{lang==='fa'?'وابستگان مسدود':'Blocked dependents'}}</h3><p>{{plan.blocked_dependents.map(number).join(' · ')||'—'}}</p></article></div>
        </section>
      </template>
      <template v-else-if="simulation">
        <section class="panel"><h2>{{lang==='fa'?'نتیجه شبیه‌سازی تراکنش':'Transaction rehearsal result'}}</h2><p>{{lang==='fa'?'فقط محیط موقت؛ محدودیت‌های منبع بازسازی نشده‌اند.':'Staging only; source constraints are not replicated.'}}</p>
          <div class="plan-grid"><article v-for="item in [{label:lang==='fa'?'رکورد بررسی‌شده':'Rows scanned',n:simulation.scanned},{label:lang==='fa'?'رکورد متنی':'Text rows',n:simulation.text_rows},{label:lang==='fa'?'تغییر پیشنهادی':'Proposed changes',n:simulation.changed},{label:lang==='fa'?'گروه برخورد':'Collision groups',n:simulation.collision_groups}]" :key="item.label"><span>{{item.label}}</span><h3>{{number(item.n)}}</h3></article></div>
          <p data-testid="rollback">{{lang==='fa'?'بازگشت در محیط موقت: تأییدشده در گزارش':'Staging rollback: verified in report'}}</p>
        </section>
      </template>
      <section v-else-if="constraints" class="panel">
        <h2>{{lang==='fa'?'شبیه‌سازی محدودیت‌های SQLite':'SQLite constraint rehearsal'}}</h2>
        <p>{{lang==='fa'?'آزمون روی کپی مستقل؛ این گزارش مجوز مهاجرت یا تغییر منبع نیست.':'Independent copy only; this report does not authorize migration or source writes.'}}</p>
        <div class="plan-grid"><article v-for="item in [{label:lang==='fa'?'رکورد بررسی‌شده':'Rows scanned',n:constraints.scanned},{label:lang==='fa'?'رکورد متنی':'Text rows',n:constraints.text_rows},{label:lang==='fa'?'تغییر پیشنهادی':'Proposed changes',n:constraints.changed}]" :key="item.label"><span>{{item.label}}</span><h3>{{number(item.n)}}</h3></article></div>
        <p data-testid="constraint-status" role="status">{{constraints.constraint_blocked?(lang==='fa'?'تغییر پیشنهادی با محدودیت پایگاه داده مسدود شد.':'Proposed change blocked by a database constraint.'):(lang==='fa'?'در دامنه آزمون محدودیتی مانع تغییر نبود.':'No constraint blocked the proposed changes in the tested scope.')}}</p>
        <p data-testid="constraint-rollback">{{lang==='fa'?'بازگشت ستون هدف و سلامت کپی: تأییدشده در گزارش':'Target rollback and copy integrity: verified in report'}}</p>
      </section>
      <section v-else-if="sqlColumns" class="panel">
        <h2>{{lang==='fa'?'ساختار ستون‌های SQL':'SQL column metadata'}}</h2>
        <p>{{lang==='fa'?'فقط فراداده بدون نام؛ اتصال زنده برقرار نشده است.':'Anonymous metadata only; no live connection.'}}</p>
        <p data-testid="sql-eligible">{{number(sqlColumns.filter(c=>c.auditable).length)}} / {{number(sqlColumns.length)}}</p>
        <p v-if="!sqlColumns.length">{{lang==='fa'?'فراداده قابل مشاهده نیست؛ نبود جدول اثبات نشده است.':'No visible metadata; table absence is not established.'}}</p>
        <div class="table-wrap"><table><thead><tr><th>{{t.column}}</th><th>{{lang==='fa'?'قابل ممیزی متنی':'Text audit eligible'}}</th></tr></thead><tbody data-testid="sql-columns"><tr v-for="c in sqlColumns.slice((sqlPage-1)*25,sqlPage*25)" :key="c.column"><td>{{number(c.column)}}</td><td>{{c.auditable?(lang==='fa'?'بله':'Yes'):(lang==='fa'?'خیر':'No')}}</td></tr></tbody></table></div>
        <div class="pagination"><button :disabled="sqlPage===1" @click="sqlPage--">{{t.prev}}</button><span>{{number(sqlPage)}} / {{number(Math.max(1,Math.ceil(sqlColumns.length/25)))}}</span><button :disabled="sqlPage>=Math.ceil(sqlColumns.length/25)" @click="sqlPage++">{{t.next}}</button></div>
      </section>
      <CandidateReview v-else-if="candidates" :key="generation" :report="candidates" :digest="candidateDigest" :lang="lang"/>
      <section v-else class="panel empty"><div class="empty-icon" aria-hidden="true">◎</div><h2>{{t.empty}}</h2><p>{{t.note}}</p></section>
      <RuleBuilder :key="generation" :lang="lang" @apply="csvSpec=$event"/>
      <NativeAudit v-if="native" :key="generation" :lang="lang" :schema="csvSpec"/><LocalAudit v-else :key="generation" :lang="lang" :schema="csvSpec"/>
    </main>
    <footer><span>م. امین عسکری | AminAskariX.ir</span><span>PERSIAN ROOTS. DIGITAL FUTURE.</span></footer>
  </div>
</template>
