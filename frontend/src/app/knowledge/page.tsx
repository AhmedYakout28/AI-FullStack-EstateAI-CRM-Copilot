"use client";
import {useEffect,useState} from 'react';
import {BookOpen,UploadCloud,Search,FileText,Trash2,Sparkles,ExternalLink} from 'lucide-react';
import {apiFetch} from '@/lib/api';
import {useI18n} from '@/lib/i18n';

export default function Knowledge(){
 const {lang}=useI18n(); const ar=lang==='ar'; const [docs,setDocs]=useState<any[]>([]); const [q,setQ]=useState(''); const [answer,setAnswer]=useState<any>(null); const [busy,setBusy]=useState(false); const [message,setMessage]=useState('');
 const load=()=>apiFetch('/api/product/knowledge').then(setDocs).catch(()=>{}); useEffect(()=>{load()},[]);
 async function upload(f:File){setBusy(true);setMessage('');try{const fd=new FormData();fd.append('file',f);await apiFetch('/api/product/knowledge/upload?category=sales',{method:'POST',body:fd as any});setMessage(ar?'تمت فهرسة الملف بنجاح':'Document indexed successfully');load()}catch(e:any){setMessage(e?.message||'Upload failed')}finally{setBusy(false)}}
 async function ask(){if(!q.trim())return;setBusy(true);try{const r=await apiFetch('/api/product/knowledge/ask',{method:'POST',body:JSON.stringify({query:q,limit:5,language:lang})});setAnswer(r)}finally{setBusy(false)}}
 async function remove(id:number){if(!confirm(ar?'حذف المستند من قاعدة المعرفة؟':'Delete this knowledge document?'))return;await apiFetch(`/api/product/knowledge/${id}`,{method:'DELETE'});load()}
 return <main className="space-y-6 p-5 md:p-8">
  <header><div className="flex items-center gap-2 text-sm font-bold text-violet-600"><Sparkles size={16}/> EstateAI Grounded Intelligence</div><h1 className="mt-1 text-3xl font-black">{ar?'قاعدة المعرفة و RAG':'Knowledge Base & RAG'}</h1><p className="mt-2 max-w-3xl text-sm text-slate-500">{ar?'ارفع سياسات الشركة والبروشورات والملفات، واسأل عنها بإجابة موثقة بالمصدر.':'Upload policies, brochures and company files, then ask grounded questions with visible sources.'}</p></header>
  <div className="grid gap-5 xl:grid-cols-[.85fr_1.15fr]">
   <section className="space-y-4 rounded-2xl border bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
    <label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed p-9 text-center transition hover:border-sky-500"><UploadCloud size={30}/><b className="mt-3">{ar?'رفع مستند':'Upload document'}</b><span className="mt-1 text-xs text-slate-500">PDF · DOCX · TXT · CSV · JSON</span><input disabled={busy} type="file" className="hidden" accept=".pdf,.docx,.txt,.csv,.json" onChange={e=>e.target.files?.[0]&&upload(e.target.files[0])}/></label>
    {message&&<div className="rounded-xl bg-slate-50 p-3 text-sm dark:bg-slate-800">{message}</div>}
    <div className="space-y-2">{docs.map(d=><div key={d.id} className="flex items-center gap-3 rounded-xl border p-3 dark:border-slate-800"><FileText size={18}/><div className="min-w-0 flex-1"><b className="block truncate">{d.title}</b><span className="text-xs text-slate-500">{d.category} · v{d.version} · {d.status}</span></div><button onClick={()=>remove(d.id)} className="rounded-lg p-2 text-slate-400 hover:bg-red-50 hover:text-red-600 dark:hover:bg-red-950/30"><Trash2 size={16}/></button></div>)}{!docs.length&&<div className="py-5 text-center text-sm text-slate-400">{ar?'لا توجد مستندات بعد':'No documents yet'}</div>}</div>
   </section>
   <section className="rounded-2xl border bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
    <div className="flex gap-2"><input value={q} onChange={e=>setQ(e.target.value)} onKeyDown={e=>e.key==='Enter'&&ask()} placeholder={ar?'مثال: ما هي سياسة العمولة أو شروط هذا العرض؟':'Example: What is our commission policy?'} className="flex-1 rounded-xl border bg-transparent px-4 py-3 outline-none focus:border-sky-400 dark:border-slate-700"/><button disabled={busy} onClick={ask} className="rounded-xl bg-sky-600 px-4 text-white disabled:opacity-50"><Search size={18}/></button></div>
    {!answer?<div className="mt-5 rounded-2xl bg-slate-50 p-8 text-center text-sm text-slate-500 dark:bg-slate-950"><BookOpen className="mx-auto mb-3"/>{ar?'اسأل سؤالاً وسيتم الاسترجاع من مستندات شركتك فقط.':'Ask a question and EstateAI will retrieve only from your organization knowledge.'}</div>:<div className="mt-5 space-y-5"><article className="rounded-2xl border border-violet-100 bg-violet-50/40 p-5 dark:border-violet-900/40 dark:bg-violet-950/20"><div className="mb-3 flex items-center gap-2 text-sm font-bold text-violet-700 dark:text-violet-300"><Sparkles size={17}/>{ar?'إجابة موثقة':'Grounded answer'} {!answer.ai_enabled&&<span className="rounded-full bg-slate-200 px-2 py-0.5 text-[10px] text-slate-600">fallback</span>}</div><p className="whitespace-pre-wrap text-sm leading-7">{answer.answer}</p></article><div><div className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-400">{ar?'المصادر':'Sources'}</div><div className="space-y-2">{answer.citations?.map((c:any)=><div key={`${c.document_id}-${c.chunk_index}`} className="flex items-center gap-3 rounded-xl border p-3 text-sm dark:border-slate-800"><ExternalLink size={15}/><div><b>[SOURCE {c.index}] {c.title}</b><div className="text-xs text-slate-500">{c.filename} · chunk {c.chunk_index}</div></div></div>)}</div></div></div>}
   </section>
  </div>
 </main>
}
