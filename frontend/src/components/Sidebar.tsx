"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import {
  LayoutDashboard, Users, Building2, FolderKanban, KanbanSquare, CheckSquare,
  MessageSquare, BrainCircuit, BarChart3, Megaphone, BookOpen, UploadCloud, Plug,
  Settings, Workflow, LogOut, PanelLeftClose, PanelLeftOpen, ChevronDown, X, UserRound,
} from "lucide-react";
import { logout } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";

const groups = [
  { key: "overview", items: [["/dashboard", "dashboard", LayoutDashboard]] as const },
  { key: "sales", items: [["/leads", "leads", Users], ["/properties", "properties", Building2], ["/projects", "projects", FolderKanban], ["/pipeline", "pipeline", KanbanSquare], ["/tasks", "tasks", CheckSquare], ["/conversations", "conversations", MessageSquare]] as const },
  { key: "intelligence", items: [["/ai-copilot", "ai", BrainCircuit], ["/analytics", "analytics", BarChart3], ["/marketing", "marketing", Megaphone], ["/knowledge", "knowledge", BookOpen]] as const },
  { key: "admin", items: [["/imports", "imports", UploadCloud], ["/integrations", "integrations", Plug], ["/automations", "automations", Workflow], ["/settings", "settings", Settings]] as const },
];

type Props = { mobileOpen?: boolean; onMobileClose?: () => void };

export default function Sidebar({ mobileOpen = false, onMobileClose }: Props) {
  const [collapsed, setCollapsed] = useState(false);
  const { t, lang, setLang, theme, setTheme } = useI18n();
  const router = useRouter();
  const pathname = usePathname();

  const content = (
    <div className="flex h-full flex-col">
      <div className={`mb-5 flex items-center ${collapsed ? "justify-center" : "justify-between"}`}>
        <Link href="/dashboard" onClick={onMobileClose} className={collapsed ? "hidden" : "group"}>
          <div className="text-xl font-black tracking-tight">Estate<span className="text-sky-500">AI</span></div>
          <div className="text-[11px] text-slate-500">Alexandria · Resale OS</div>
        </Link>
        <button aria-label={collapsed ? t("expand") : t("collapse")} onClick={() => setCollapsed(!collapsed)} className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800">
          {collapsed ? <PanelLeftOpen size={19} /> : <PanelLeftClose size={19} />}
        </button>
      </div>

      <nav className="min-h-0 flex-1 space-y-5 overflow-y-auto pr-0.5">
        {groups.map((group) => (
          <div key={group.key}>
            {!collapsed && <div className="mb-1.5 px-3 text-[10px] font-bold uppercase tracking-widest text-slate-400">{t(group.key as any)}</div>}
            <div className="space-y-1">
              {group.items.map(([href, key, Icon]) => {
                const active = pathname === href || (href !== "/dashboard" && pathname.startsWith(`${href}/`));
                return (
                  <Link key={href} href={href} onClick={onMobileClose} title={collapsed ? t(key as any) : undefined}
                    className={`group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${active ? "bg-sky-50 text-sky-700 shadow-sm dark:bg-sky-950/50 dark:text-sky-300" : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"} ${collapsed ? "justify-center" : ""}`}>
                    <Icon size={18} strokeWidth={active ? 2.2 : 1.8} />
                    {!collapsed && <span>{t(key as any)}</span>}
                  </Link>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      {!collapsed && (
        <div className="mt-4 space-y-3">
          <div className="rounded-2xl border border-slate-200 bg-slate-50/70 p-3 dark:border-slate-800 dark:bg-slate-950/50">
            <div className="mb-2 flex items-center gap-2 text-xs font-semibold text-slate-500"><UserRound size={14}/> Demo Workspace</div>
            <div className="text-sm font-bold">Alexandria Resale</div>
            <div className="mt-1 text-[11px] text-slate-500">Real-estate sales workspace</div>
          </div>
          <div className="rounded-xl border border-slate-200 p-2.5 dark:border-slate-800">
            <div className="mb-2 text-[10px] font-bold uppercase tracking-wider text-slate-400">{t("language")}</div>
            <div className="grid grid-cols-2 gap-1">
              <button onClick={() => setLang("ar")} className={`rounded-lg px-2 py-1.5 text-xs ${lang === "ar" ? "bg-slate-900 text-white dark:bg-white dark:text-slate-900" : "hover:bg-slate-100 dark:hover:bg-slate-800"}`}>العربية</button>
              <button onClick={() => setLang("en")} className={`rounded-lg px-2 py-1.5 text-xs ${lang === "en" ? "bg-slate-900 text-white dark:bg-white dark:text-slate-900" : "hover:bg-slate-100 dark:hover:bg-slate-800"}`}>English</button>
            </div>
            <div className="mt-2 grid grid-cols-3 gap-1">
              {(["light", "dark", "system"] as const).map((x) => <button key={x} onClick={() => setTheme(x)} className={`rounded-lg px-1 py-1.5 text-[10px] ${theme === x ? "bg-sky-600 text-white" : "hover:bg-slate-100 dark:hover:bg-slate-800"}`}>{t(x)}</button>)}
            </div>
          </div>
          <button onClick={async () => { await logout().catch(() => {}); router.replace("/login"); }} className="flex w-full items-center gap-3 rounded-xl border border-slate-200 px-3 py-2.5 text-sm text-slate-600 hover:bg-slate-50 dark:border-slate-800 dark:text-slate-300 dark:hover:bg-slate-800"><LogOut size={17}/>{t("logout")}</button>
        </div>
      )}
    </div>
  );

  return <>
    <aside className={`fixed inset-y-0 z-50 hidden border-slate-200 bg-white p-3 shadow-sm transition-all dark:border-slate-800 dark:bg-slate-900 md:block ${collapsed ? "w-[78px]" : "w-64"} ${lang === "ar" ? "right-0 border-l" : "left-0 border-r"}`}>{content}</aside>
    <div className={`fixed inset-0 z-50 md:hidden ${mobileOpen ? "block" : "hidden"}`}>
      <button className="absolute inset-0 bg-slate-950/40" onClick={onMobileClose} aria-label="Close menu" />
      <aside className={`absolute inset-y-0 w-[min(86vw,320px)] bg-white p-4 shadow-2xl dark:bg-slate-900 ${lang === "ar" ? "right-0" : "left-0"}`}>
        <div className="mb-2 flex justify-end"><button onClick={onMobileClose} className="rounded-lg p-2 hover:bg-slate-100 dark:hover:bg-slate-800"><X size={19}/></button></div>
        {content}
      </aside>
    </div>
    <div className={`hidden shrink-0 md:block ${collapsed ? "w-[78px]" : "w-64"}`} />
  </>;
}
