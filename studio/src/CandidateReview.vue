<script setup lang="ts">
import { computed, ref } from 'vue'
import { reviewManifest, type Candidates, type Decision } from './candidates.ts'
const props=defineProps<{report:Candidates;digest:string;lang:'fa'|'en'}>()
const decisions=ref<Record<number,Decision>>({})
const filter=ref<'all'|Decision>('all')
const page=ref(1)
const expanded=ref<number|null>(null)
const recordPage=ref(1)
const fa=computed(()=>props.lang==='fa')
const t=computed(()=>fa.value?{title:'بررسی انسانی رکوردهای مشابه',note:'فقط پس از بررسی مستقل رکوردهای اصلی تصمیم بگیرید. این تصمیم‌ها مجوز ادغام یا تغییر داده نیستند.',groups:'گروه‌های پیشنهادی',records:'رکوردها',pending:'در انتظار',confirmed:'تطابق تأیید شد',rejected:'رد شد',all:'همه',group:'گروه',export:'دریافت گزارش تصمیم‌ها',prev:'قبلی',next:'بعدی',column:'ستون',show:'نمایش رکوردها',hide:'بستن'}:{title:'Human review of duplicate candidates',note:'Decide only after independently reviewing the original records. Decisions never authorize merging or writes.',groups:'Candidate groups',records:'Records',pending:'Pending',confirmed:'Match confirmed',rejected:'Rejected',all:'All',group:'Group',export:'Download review manifest',prev:'Previous',next:'Next',column:'Column',show:'Show records',hide:'Hide'})
const status=(id:number):Decision=>decisions.value[id]??'pending'
const counts=computed(()=>{const c={pending:0,confirmed:0,rejected:0};for(const g of props.report.groups)c[status(g.group)]++;return c})
const filtered=computed(()=>props.report.groups.filter(g=>filter.value==='all'||status(g.group)===filter.value))
const pages=computed(()=>Math.max(1,Math.ceil(filtered.value.length/20)))
const visible=computed(()=>filtered.value.slice((page.value-1)*20,page.value*20))
const active=computed(()=>props.report.groups.find(g=>g.group===expanded.value))
const recordPages=computed(()=>Math.max(1,Math.ceil((active.value?.records.length??0)/100)))
const number=(n:number)=>new Intl.NumberFormat(fa.value?'fa-IR':'en-US').format(n)
function decide(id:number,d:Decision){decisions.value[id]=d;page.value=Math.min(page.value,pages.value)}
function changeFilter(e:Event){filter.value=(e.target as HTMLSelectElement).value as typeof filter.value;page.value=1;expanded.value=null}
function toggle(id:number){expanded.value=expanded.value===id?null:id;recordPage.value=1}
function download(){
  const data=reviewManifest(props.report,props.digest,decisions.value)
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)+'\n'],{type:'application/json'}))
  const a=document.createElement('a');a.href=url;a.download='farsiintegrity-candidate-review.json';a.click()
  setTimeout(()=>URL.revokeObjectURL(url),1000)
}
</script>
<template>
  <section class="panel">
    <h2>{{t.title}}</h2><p>{{t.note}}</p>
    <div class="plan-grid">
      <article><span>{{t.groups}}</span><h3>{{number(report.groups.length)}}</h3></article>
      <article><span>{{t.records}}</span><h3>{{number(report.recordCount)}}</h3></article>
      <article v-for="k in (['pending','confirmed','rejected'] as const)" :key="k"><span>{{t[k]}}</span><h3 :data-testid="'review-'+k">{{number(counts[k])}}</h3></article>
    </div>
    <p>{{t.column}}: <span data-testid="candidate-columns">{{report.columns.map(number).join(' · ')||'—'}}</span></p>
    <div class="section-head"><select :value="filter" @change="changeFilter" aria-label="Review filter"><option v-for="k in (['all','pending','confirmed','rejected'] as const)" :key="k" :value="k">{{t[k]}}</option></select><button @click="download">{{t.export}}</button></div>
    <article v-for="g in visible" :key="g.group" class="candidate">
      <div class="section-head"><strong>{{t.group}} {{number(g.group)}} · {{number(g.records.length)}} {{t.records}}</strong><button @click="toggle(g.group)">{{expanded===g.group?t.hide:t.show}}</button></div>
      <div class="review-actions"><button v-for="d in (['pending','confirmed','rejected'] as const)" :key="d" :aria-pressed="status(g.group)===d" :data-testid="'decision-'+g.group+'-'+d" @click="decide(g.group,d)">{{t[d]}}</button></div>
      <div v-if="expanded===g.group&&active" class="candidate-records"><p>{{active.records.slice((recordPage-1)*100,recordPage*100).map(number).join(' · ')}}</p><div class="pagination"><button :disabled="recordPage===1" @click="recordPage--">{{t.prev}}</button><span>{{number(recordPage)}} / {{number(recordPages)}}</span><button :disabled="recordPage===recordPages" @click="recordPage++">{{t.next}}</button></div></div>
    </article>
    <div class="pagination"><button :disabled="page===1" @click="page--;expanded=null">{{t.prev}}</button><span>{{number(page)}} / {{number(pages)}}</span><button :disabled="page===pages" @click="page++;expanded=null">{{t.next}}</button></div>
  </section>
</template>
