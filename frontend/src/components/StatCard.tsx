import { LucideIcon, ArrowUpRight } from "lucide-react";
import clsx from "clsx";

interface StatCardProps { label: string; value: string; icon: LucideIcon; tone?: "default" | "hot" | "warning" | "success"; trend?: string; }
const TONE_CLASSES = {
  default: "bg-sky-50 text-sky-700 dark:bg-sky-950/50 dark:text-sky-300",
  hot: "bg-orange-50 text-orange-700 dark:bg-orange-950/40 dark:text-orange-300",
  warning: "bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-300",
  success: "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-300",
};
export default function StatCard({label,value,icon:Icon,tone="default",trend}:StatCardProps){return <div className="card p-4 transition hover:-translate-y-0.5 hover:shadow-md"><div className="flex items-start justify-between gap-3"><div className={clsx("rounded-xl p-2.5",TONE_CLASSES[tone])}><Icon size={19}/></div>{trend&&<span className="flex items-center gap-0.5 text-[11px] font-semibold text-emerald-600"><ArrowUpRight size={13}/>{trend}</span>}</div><p className="mt-4 text-xs font-medium text-slate-500">{label}</p><p className="ltr-inline mt-1 text-2xl font-black tracking-tight text-slate-900 dark:text-white">{value}</p></div>}
