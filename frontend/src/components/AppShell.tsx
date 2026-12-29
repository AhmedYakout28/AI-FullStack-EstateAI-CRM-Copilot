"use client";

import { usePathname } from "next/navigation";
import { useState } from "react";
import { Bell, Menu, Search, Sparkles } from "lucide-react";
import Sidebar from "@/components/Sidebar";
import { I18nProvider, useI18n } from "@/lib/i18n";

function ShellInner({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);
  const { lang } = useI18n();
  if (pathname === "/login") return <>{children}</>;
  return <div className="min-h-screen bg-[#f7f9fc] text-slate-900 dark:bg-slate-950 dark:text-slate-100">
    <div className="flex min-h-screen">
      <Sidebar mobileOpen={mobileOpen} onMobileClose={() => setMobileOpen(false)} />
      <main className="min-w-0 flex-1">
        <header className="sticky top-0 z-30 flex h-16 items-center gap-3 border-b border-slate-200/80 bg-white/90 px-4 backdrop-blur-xl dark:border-slate-800 dark:bg-slate-950/90 md:px-7">
          <button className="rounded-xl border border-slate-200 p-2 md:hidden dark:border-slate-800" onClick={() => setMobileOpen(true)}><Menu size={19}/></button>
          <div className="relative hidden max-w-md flex-1 md:block">
            <Search className={`absolute top-2.5 text-slate-400 ${lang === "ar" ? "right-3" : "left-3"}`} size={17}/>
            <input placeholder={lang === "ar" ? "ابحث عن عميل، عقار، صفقة..." : "Search leads, properties, deals..."} className={`h-10 w-full rounded-xl border border-slate-200 bg-slate-50/70 text-sm outline-none transition focus:border-sky-400 focus:ring-2 focus:ring-sky-100 dark:border-slate-800 dark:bg-slate-900 ${lang === "ar" ? "pr-10 pl-3" : "pl-10 pr-3"}`} />
          </div>
          <div className="flex flex-1 items-center justify-end gap-2">
            <button className="hidden items-center gap-2 rounded-xl bg-slate-900 px-3.5 py-2 text-xs font-bold text-white shadow-sm hover:bg-slate-800 dark:bg-white dark:text-slate-900 sm:flex"><Sparkles size={15}/> AI Assistant</button>
            <button className="relative rounded-xl border border-slate-200 p-2.5 text-slate-500 hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-900"><Bell size={18}/><span className="absolute right-2 top-2 h-1.5 w-1.5 rounded-full bg-red-500"/></button>
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-100 text-xs font-black text-sky-700 dark:bg-sky-950 dark:text-sky-300">AD</div>
          </div>
        </header>
        {children}
      </main>
    </div>
  </div>;
}

export default function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  if (pathname === "/login") return <>{children}</>;
  return <I18nProvider><ShellInner>{children}</ShellInner></I18nProvider>;
}
