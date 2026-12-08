<script setup lang="ts">
import {computed,ref} from 'vue'
import {KINDS,serializePolicies,csvArguments,type Policy,type Kind} from './policies.ts'
const props=defineProps<{lang:'fa'|'en'}>()
const emit=defineEmits<{apply:[spec:string]}>()
const policies=ref<Policy[]>([{kind:'text',required:true}])
const open=ref(false)
const fa=computed(()=>props.lang==='fa')
const t=computed(()=>fa.value?{title:'سازنده قوانین CSV',intro:'سیاست هر ستون را به ترتیب CSV بدون سرستون مشخص کنید. این بخش فقط آرگومان تولید می‌کند و فرمانی اجرا نمی‌کند.',add:'افزودن ستون',remove:'حذف',column:'ستون',required:'الزامی',optional:'اختیاری',kind:'نوع داده',reset:'بازنشانی',args:'آرگومان‌های CLI',spec:'سیاست ستون‌ها',limit:'حداکثر ۱۰۰ ستون در این رابط'}:{title:'CSV rule builder',intro:'Set positional policies for headerless CSV. This tool generates arguments only and never executes a command.',add:'Add column',remove:'Remove',column:'Column',required:'Required',optional:'Optional',kind:'Data type',reset:'Reset',args:'CLI arguments',spec:'Column policy',limit:'Maximum 100 columns in this UI'})
const names:Record<Kind,string>={text:'متن',id:'شناسه عددی',integer:'عدد صحیح',decimal:'عدد اعشاری',mobile:'موبایل ایران',rial:'ریال',toman:'تومان',jalali:'تاریخ شمسی'}
const spec=computed(()=>serializePolicies(policies.value))
const args=computed(()=>JSON.stringify(csvArguments(policies.value)))
const number=(n:number)=>new Intl.NumberFormat(fa.value?'fa-IR':'en-US').format(n)
function add(){if(policies.value.length<100)policies.value.push({kind:'text',required:true})}
function remove(i:number){if(policies.value.length>1)policies.value.splice(i,1)}
</script>
<template>
  <section class="panel">
    <div class="section-head"><h2>{{t.title}}</h2><button @click="open=!open" :aria-expanded="open" data-testid="rules-toggle">{{open?'−':'+'}}</button></div>
    <div v-if="open">
      <p>{{t.intro}}</p>
      <div v-for="(p,i) in policies" :key="i" class="rule-row">
        <strong>{{t.column}} {{number(i+1)}}</strong>
        <label>{{t.kind}}<select v-model="p.kind" :data-testid="'rule-kind-'+i"><option v-for="kind in KINDS" :key="kind" :value="kind">{{fa?names[kind]:kind}}</option></select></label>
        <label class="required-check"><input type="checkbox" v-model="p.required" :data-testid="'rule-required-'+i">{{p.required?t.required:t.optional}}</label>
        <button :disabled="policies.length===1" @click="remove(i)">{{t.remove}}</button>
      </div>
      <div class="review-actions"><button :disabled="policies.length===100" @click="add" data-testid="rule-add">{{t.add}}</button><button @click="policies=[{kind:'text',required:true}]">{{t.reset}}</button></div>
      <button data-testid="apply-rules" @click="emit('apply',spec)">{{fa?'انتقال قوانین به ممیزی محلی':'Use policies in local audit'}}</button>
      <p>{{t.limit}}</p>
      <label class="output-label">{{t.spec}}<textarea readonly dir="ltr" :value="spec" data-testid="rule-spec" rows="2"></textarea></label>
      <label class="output-label">{{t.args}}<textarea readonly dir="ltr" :value="args" rows="2"></textarea></label>
    </div>
  </section>
</template>
