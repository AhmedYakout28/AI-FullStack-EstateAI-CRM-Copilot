"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { ArrowLeft, ArrowRight, CalendarClock, Flame, Home, MessageSquare, Phone, Sparkles, Target } from "lucide-react";
import { apiGet, ApiError } from "@/lib/api";
import { useI18n } from "@/lib/i18n";

type Workspace = any;
const money=(n:number)=>new Intl.NumberFormat("en-US",{maximumFractionDigits:0}).format(n)+" EGP";
export default function LeadWorkspace(){
 const {id}=useParams<{id:string}>(); const {lang}=useI18n(); const ar=lang==='ar';
 const [data,setData]=useState<Workspace|null>(null); const [error,setError]=useState<string|null>(null);
 useEffect(()=>{apiGet<Workspace>(`/api/workspace/leads/${id}`).then(setData).catch(e=>setError(e instanceof ApiError?`${e.status}: ${e.message}`:'Connection error'))},[id]);
 if(error)return <main className="p-8"><div className="rounded-2xl border border-red-200 bg-red-50 p-5 text-red-700">{error}</div></main>;
 if(!data)return <main className="p-8"><div className="h-40 animate-pulse rounded-2xl bg-slate-100 dark:bg-slate-800"/></main>;
 const l=data.lead; const Back=ar?ArrowRight:ArrowLeft;
 return <main className="space-y-6 p-5 md:p-8">
  <div className="flex flex-wrap items-center justify-between gap-3">
   <div className="flex items-center gap-3"><Link href="/leads" className="rounded-xl border p-2 dark:border-slate-700"><Back size={18}/></Link><div><h1 className="text-2xl font-black">{l.name}</h1><p className="text-sm text-slate-500">{ar?'ملف العميل 360°':'Client 360° workspace'} · #{l.id}</p></div></div>
   <div className="flex gap-2"><span className="rounded-full bg-orange-50 px-3 py-1.5 text-sm font-bold text-orange-700 dark:bg-orange-950/40 dark:text-orange-300"><Flame className="inline" size={15}/> {l.lead_temperature} · {l.lead_score}</span><span className="rounded-full bg-sky-50 px-3 py-1.5 text-sm font-bold text-sky-700 dark:bg-sky-950/40 dark:text-sky-300">{l.status}</span></div>
  </div>
  <section className="grid gap-4 xl:grid-cols-[1.1fr_.9fr]">
   <div className="space-y-4">
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
     {[['Budget',`${money(l.budget_min_egp)} – ${money(l.budget_max_egp)}`],[ar?'المصدر':'Source',l.source],[ar?'المسؤول':'Assigned agent',data.agent?.full_name||'—'],[ar?'مدة القرار':'Timeline',`${l.purchase_timeline_days} ${ar?'يوم':'days'}`]].map(([a,b])=><div key={a} className="rounded-2xl border bg-white p-4 dark:border-slate-800 dark:bg-slate-900"><div className="text-xs text-slate-500">{a}</div><div className="mt-1 font-bold">{b}</div></div>)}
    </div>
    <div className="rounded-2xl border bg-white p-5 dark:border-slate-800 dark:bg-slate-900"><div className="mb-4 flex items-center gap-2 font-bold"><Sparkles size={18} className="text-violet-500"/>{ar?'أفضل إجراء تالي':'Next best action'}</div><p className="text-sm leading-7 text-slate-600 dark:text-slate-300">{data.score.recommended_next_action}</p><div className="mt-3 flex flex-wrap gap-2">{data.score.reasons?.map((x:string)=><span key={x} className="rounded-lg bg-slate-100 px-2.5 py-1 text-xs dark:bg-slate-800">{x}</span>)}</div></div>
    <div className="rounded-2xl border bg-white p-5 dark:border-slate-800 dark:bg-slate-900"><div className="mb-4 flex items-center justify-between"><h2 className="font-bold">{ar?'أفضل العقارات المطابقة':'Best property matches'}</h2><Target size={18} className="text-sky-500"/></div><div className="space-y-3">{data.property_matches.map((m:any)=><Link href={`/properties/${m.property.id}`} key={m.property.id} className="block rounded-xl border p-4 transition hover:border-sky-300 dark:border-slate-800"><div className="flex items-start justify-between gap-3"><div><div className="font-bold">{m.property.title}</div><div className="mt-1 text-xs text-slate-500">{m.property.location} · {m.property.bedrooms} BR · {m.property.area_sqm} m²</div></div><div className="rounded-full bg-emerald-50 px-2.5 py-1 text-sm font-black text-emerald-700">{m.score}%</div></div><div className="mt-2 text-xs text-slate-500">{m.reasons?.slice(0,3).join(' · ')}</div></Link>)}</div></div>
   </div>
   <div className="space-y-4">
    <div className="rounded-2xl border bg-white p-5 dark:border-slate-800 dark:bg-slate-900"><h2 className="mb-4 font-bold">{ar?'بيانات التواصل والمتطلبات':'Contact & requirements'}</h2><div className="space-y-3 text-sm"><div><Phone className="me-2 inline" size={15}/><span className="ltr-inline">{l.phone}</span></div><div><MessageSquare className="me-2 inline" size={15}/>{l.email||'—'}</div><div><Home className="me-2 inline" size={15}/>{data.preferred_locations.map((x:any)=>ar?x.name_ar:x.name_en).join('، ')||'—'}</div></div></div>
    <div className="rounded-2xl border bg-white p-5 dark:border-slate-800 dark:bg-slate-900"><h2 className="mb-4 flex items-center gap-2 font-bold"><CalendarClock size={17}/>{ar?'المهام والمتابعات':'Tasks & follow-ups'}</h2><div className="space-y-2">{data.tasks.slice(0,8).map((t:any)=><div key={t.id} className="rounded-xl bg-slate-50 p-3 text-sm dark:bg-slate-800"><div className="font-semibold">{t.title}</div><div className="mt-1 text-xs text-slate-500">{new Date(t.due_at).toLocaleString(ar?'ar-EG':'en-US')} · {t.status}</div></div>)}{!data.tasks.length&&<div className="text-sm text-slate-400">{ar?'لا توجد مهام':'No tasks'}</div>}</div></div>
    <div className="rounded-2xl border bg-white p-5 dark:border-slate-800 dark:bg-slate-900"><h2 className="mb-4 font-bold">{ar?'آخر النشاطات':'Recent activity'}</h2><div className="space-y-3">{data.activities.slice(0,10).map((a:any)=><div key={a.id} className="border-s ps-3 text-sm dark:border-slate-700"><div className="font-semibold">{a.type}</div><div className="text-slate-500">{a.summary}</div><div className="mt-1 text-[11px] text-slate-400">{new Date(a.occurred_at).toLocaleString(ar?'ar-EG':'en-US')}</div></div>)}</div></div>
   </div>
  </section>
 </main>
}
