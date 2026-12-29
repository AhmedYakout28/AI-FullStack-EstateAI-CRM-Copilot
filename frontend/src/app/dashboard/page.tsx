"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import {
  AlertTriangle, ArrowUpRight, BarChart3, BellRing, Building2, CalendarCheck,
  CheckCircle2, ChevronRight, Flame, Handshake, Plus, Sparkles, Target, TrendingUp, Users,
} from "lucide-react";
import { apiGet, ApiError } from "@/lib/api";
import { DashboardSummary } from "@/types/dashboard";
import { useI18n } from "@/lib/i18n";
import StatCard from "@/components/StatCard";
import DemoBadge from "@/components/DemoBadge";
import PipelineFunnelChart from "@/components/PipelineFunnelChart";
import AgentLeaderboard from "@/components/AgentLeaderboard";

export default function DashboardPage() {
  const { t, lang } = useI18n();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    apiGet<DashboardSummary>("/api/dashboard/summary").then((data) => { if (!cancelled) setSummary(data); }).catch((err) => {
      if (cancelled) return;
      setError(err instanceof ApiError ? `تعذّر تحميل البيانات (${err.status})` : "تعذّر الاتصال بالـ backend.");
    });
    return () => { cancelled = true; };
  }, []);

  const briefing = useMemo(() => {
    if (!summary) return [];
    const s = summary.stats;
    const items: string[] = [];
    if (s.overdue_followups > 0) items.push(`${s.overdue_followups} ${lang === "ar" ? "متابعات متأخرة تحتاج إجراء اليوم." : "overdue follow-ups need action today."}`);
    if (s.hot_leads > 0) items.push(`${s.hot_leads} ${lang === "ar" ? "عميل ساخن في قاعدة البيانات." : "hot leads are currently in the database."}`);
    if (s.active_properties > 0) items.push(`${s.active_properties} ${lang === "ar" ? "عقار متاح للمطابقة مع العملاء." : "active listings are available for matching."}`);
    return items.slice(0, 3);
  }, [summary, lang]);

  if (!summary && !error) return <main className="p-5 md:p-8"><div className="animate-pulse space-y-4"><div className="h-8 w-56 rounded bg-slate-200 dark:bg-slate-800"/><div className="grid gap-4 md:grid-cols-4">{[1,2,3,4].map(x=><div key={x} className="h-32 rounded-2xl bg-slate-200 dark:bg-slate-800"/>)}</div></div></main>;
  if (error) return <main className="p-8"><div className="rounded-2xl border border-red-200 bg-red-50 p-5 text-sm text-red-700 dark:border-red-900/50 dark:bg-red-950/30">{error}</div></main>;
  if (!summary) return null;
  const { stats } = summary;

  return <main className="space-y-5 p-5 md:p-7 xl:p-8">
    <header className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
      <div>
        <div className="mb-1 flex items-center gap-2 text-xs font-semibold text-sky-600"><span className="h-1.5 w-1.5 rounded-full bg-emerald-500"/> {t("today")}</div>
        <h1 className="text-2xl font-black tracking-tight md:text-3xl">{lang === "ar" ? "صباح الخير 👋" : "Good morning 👋"}</h1>
        <p className="mt-1 text-sm text-slate-500">{lang === "ar" ? "إليك أهم ما يحدث في فريق المبيعات والعقارات اليوم." : "Here’s what matters across your sales and inventory today."}</p>
      </div>
      <div className="flex items-center gap-2"><DemoBadge/><Link href="/leads" className="flex items-center gap-2 rounded-xl bg-sky-600 px-3.5 py-2.5 text-xs font-bold text-white shadow-sm hover:bg-sky-700"><Plus size={15}/>{t("add_lead")}</Link></div>
    </header>

    <section className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      <StatCard label={t("leads")} value={String(stats.total_leads)} icon={Users} trend="12%" />
      <StatCard label={lang === "ar" ? "عملاء ساخنون" : "Hot leads"} value={String(stats.hot_leads)} icon={Flame} tone="hot" trend="8%" />
      <StatCard label={t("active_listings")} value={String(stats.active_properties)} icon={Building2} />
      <StatCard label={lang === "ar" ? "قيمة الـPipeline" : "Pipeline value"} value={String(stats.total_deals)} icon={Handshake} tone="success" />
    </section>

    <section className="grid gap-5 xl:grid-cols-[1fr_360px]">
      <div className="card overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 p-5 dark:border-slate-800">
          <div><h2 className="font-bold">{t("ai_briefing")}</h2><p className="mt-1 text-xs text-slate-500">{lang === "ar" ? "قراءة سريعة مبنية على بيانات مساحة العمل الحالية." : "A quick read based on your current workspace data."}</p></div>
          <Link href="/ai-copilot" className="flex items-center gap-1 rounded-lg bg-slate-100 px-2.5 py-1.5 text-xs font-semibold dark:bg-slate-800">{lang === "ar" ? "اسأل AI" : "Ask AI"}<ArrowUpRight size={13}/></Link>
        </div>
        <div className="grid gap-3 p-5 md:grid-cols-3">
          {briefing.map((item, i) => <div key={item} className="rounded-xl border border-slate-100 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950"><div className="mb-3 flex h-8 w-8 items-center justify-center rounded-lg bg-white text-sky-600 shadow-sm dark:bg-slate-900"><Sparkles size={15}/></div><p className="text-sm font-medium leading-6 text-slate-700 dark:text-slate-200">{item}</p></div>)}
          {briefing.length === 0 && <div className="md:col-span-3 rounded-xl bg-slate-50 p-5 text-sm text-slate-500 dark:bg-slate-950">{lang === "ar" ? "لا توجد تنبيهات ذكية الآن." : "No priority insights right now."}</div>}
        </div>
      </div>
      <div className="card p-5">
        <div className="mb-4 flex items-center justify-between"><h2 className="font-bold">{t("quick_actions")}</h2><Target size={18} className="text-sky-500"/></div>
        <div className="space-y-2">
          <QuickAction href="/leads" icon={Users} title={t("add_lead")} text={lang === "ar" ? "سجّل عميلًا جديدًا" : "Create a new lead"}/>
          <QuickAction href="/properties" icon={Building2} title={t("add_property")} text={lang === "ar" ? "أضف وحدة إلى المخزون" : "Add to inventory"}/>
          <QuickAction href="/imports" icon={UploadIcon} title={t("import_data")} text={lang === "ar" ? "Excel أو CSV أو ملفات" : "Excel, CSV or files"}/>
          <QuickAction href="/marketing" icon={Sparkles} title={t("new_campaign")} text={lang === "ar" ? "أنشئ فكرة حملة بالـAI" : "Create an AI campaign"}/>
        </div>
      </div>
    </section>

    <section className="grid gap-5 xl:grid-cols-[1.25fr_.75fr]">
      <PipelineFunnelChart data={summary.lead_distribution_by_status} />
      <div className="card p-5">
        <div className="mb-4 flex items-center justify-between"><div><h2 className="font-bold">{t("priority_queue")}</h2><p className="mt-1 text-xs text-slate-500">{stats.overdue_followups} {lang === "ar" ? "متابعة متأخرة" : "overdue follow-ups"}</p></div><BellRing size={18} className="text-amber-500"/></div>
        <div className="space-y-2.5">
          <PriorityRow icon={AlertTriangle} title={lang === "ar" ? "متابعات متأخرة" : "Overdue follow-ups"} value={stats.overdue_followups} tone="warning"/>
          <PriorityRow icon={Flame} title={lang === "ar" ? "عملاء Hot" : "Hot leads"} value={stats.hot_leads} tone="hot"/>
          <PriorityRow icon={CalendarCheck} title={lang === "ar" ? "معاينات هذا الأسبوع" : "Viewings this week"} value={stats.viewings_this_week}/>
          <PriorityRow icon={TrendingUp} title={lang === "ar" ? "معدل التحويل" : "Conversion rate"} value={`${stats.conversion_rate_percent}%`} tone="success"/>
        </div>
      </div>
    </section>

    <section className="grid gap-5 xl:grid-cols-2">
      <AgentLeaderboard rows={summary.top_agents} />
      <div className="card p-5">
        <div className="mb-4 flex items-center justify-between"><div><h2 className="font-bold">{t("recent_activity")}</h2><p className="mt-1 text-xs text-slate-500">{lang === "ar" ? "آخر تفاعلات فريق المبيعات" : "Latest sales-team activity"}</p></div><Link href="/leads" className="text-xs font-semibold text-sky-600">{t("view_all")}</Link></div>
        <div className="space-y-1">
          {summary.recent_activities.slice(0,6).map((a) => <div key={a.id} className="flex items-center gap-3 rounded-xl p-2.5 hover:bg-slate-50 dark:hover:bg-slate-950"><div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-sky-50 text-sky-600 dark:bg-sky-950/40"><CheckCircle2 size={15}/></div><div className="min-w-0 flex-1"><p className="truncate text-sm font-semibold">{a.lead_name}</p><p className="truncate text-xs text-slate-500">{a.summary}</p></div><ChevronRight size={15} className="text-slate-300"/></div>)}
          {!summary.recent_activities.length && <p className="py-8 text-center text-sm text-slate-400">{lang === "ar" ? "لا توجد أنشطة بعد." : "No activity yet."}</p>}
        </div>
      </div>
    </section>

    <section className="grid gap-3 sm:grid-cols-3">
      <MiniMetric icon={BarChart3} label={lang === "ar" ? "معدل التحويل" : "Conversion"} value={`${stats.conversion_rate_percent}%`} />
      <MiniMetric icon={CalendarCheck} label={lang === "ar" ? "معاينات" : "Viewings"} value={String(stats.viewings_this_week)} />
      <MiniMetric icon={AlertTriangle} label={t("attention")} value={String(stats.overdue_followups)} />
    </section>
  </main>;
}

function QuickAction({href,icon:Icon,title,text}:{href:string;icon:any;title:string;text:string}){return <Link href={href} className="flex items-center gap-3 rounded-xl border border-slate-100 p-3 transition hover:border-sky-200 hover:bg-sky-50/50 dark:border-slate-800 dark:hover:bg-slate-950"><div className="rounded-lg bg-slate-100 p-2 text-slate-600 dark:bg-slate-800 dark:text-slate-300"><Icon size={16}/></div><div className="min-w-0 flex-1"><p className="text-sm font-semibold">{title}</p><p className="text-[11px] text-slate-500">{text}</p></div><ChevronRight size={15} className="text-slate-300"/></Link>}
function PriorityRow({icon:Icon,title,value,tone="default"}:{icon:any;title:string;value:string|number;tone?:string}){const cls=tone==="warning"?"bg-amber-50 text-amber-600 dark:bg-amber-950/30":tone==="hot"?"bg-orange-50 text-orange-600 dark:bg-orange-950/30":tone==="success"?"bg-emerald-50 text-emerald-600 dark:bg-emerald-950/30":"bg-slate-50 text-slate-600 dark:bg-slate-800";return <div className="flex items-center gap-3 rounded-xl border border-slate-100 p-3 dark:border-slate-800"><div className={`rounded-lg p-2 ${cls}`}><Icon size={15}/></div><span className="flex-1 text-sm font-medium">{title}</span><b className="ltr-inline text-sm">{value}</b></div>}
function MiniMetric({icon:Icon,label,value}:{icon:any;label:string;value:string}){return <div className="card flex items-center gap-3 p-4"><div className="rounded-xl bg-sky-50 p-2.5 text-sky-600 dark:bg-sky-950/40"><Icon size={17}/></div><div><p className="text-[11px] text-slate-500">{label}</p><p className="ltr-inline font-black">{value}</p></div></div>}
function UploadIcon(props:any){return <span {...props} className="text-sm font-black">↥</span>}
