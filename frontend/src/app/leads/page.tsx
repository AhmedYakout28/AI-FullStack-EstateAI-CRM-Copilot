"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { Search } from "lucide-react";

import { apiGet, ApiError } from "@/lib/api";
import { formatEgpCompact, formatRelativeArabic, LEAD_STATUS_LABELS_AR } from "@/lib/labels";
import { Lead, LeadStatusValue, LeadTemperatureValue } from "@/types/lead";
import { PaginatedResponse } from "@/types/common";
import { Agent } from "@/types/agent";
import LeadStatusBadge from "@/components/LeadStatusBadge";
import LeadTemperatureBadge from "@/components/LeadTemperatureBadge";
import Pagination from "@/components/Pagination";

const PAGE_SIZE = 20;

const STATUS_OPTIONS: LeadStatusValue[] = [
  "new",
  "contacted",
  "qualified",
  "viewing",
  "negotiation",
  "reservation",
  "closed_won",
  "closed_lost",
];

const TEMPERATURE_OPTIONS: LeadTemperatureValue[] = ["hot", "warm", "cold"];

export default function LeadsPage() {
  const [data, setData] = useState<PaginatedResponse<Lead> | null>(null);
  const [agents, setAgents] = useState<Record<number, string>>({});
  const [error, setError] = useState<string | null>(null);

  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<string>("");
  const [temperature, setTemperature] = useState<string>("");
  const [overdueOnly, setOverdueOnly] = useState(false);
  const [page, setPage] = useState(1);

  // debounce free-text search
  useEffect(() => {
    const timer = setTimeout(() => {
      setSearch(searchInput.trim());
      setPage(1);
    }, 350);
    return () => clearTimeout(timer);
  }, [searchInput]);

  useEffect(() => {
    apiGet<Agent[]>("/api/agents")
      .then((list) => {
        const map: Record<number, string> = {};
        list.forEach((a) => (map[a.id] = a.full_name));
        setAgents(map);
      })
      .catch(() => {
        /* اسم الوكيل مش حرج — لو فشل هنعرض "—" بدل ما نوقف الصفحة كلها */
      });
  }, []);

  const query = useMemo(() => {
    const params = new URLSearchParams();
    params.set("page", String(page));
    params.set("page_size", String(PAGE_SIZE));
    if (search) params.set("search", search);
    if (status) params.set("status", status);
    if (temperature) params.set("temperature", temperature);
    if (overdueOnly) params.set("overdue_only", "true");
    return params.toString();
  }, [page, search, status, temperature, overdueOnly]);

  useEffect(() => {
    let cancelled = false;
    apiGet<PaginatedResponse<Lead>>(`/api/leads?${query}`)
      .then((result) => {
        if (!cancelled) setData(result);
      })
      .catch((err) => {
        if (cancelled) return;
        setError(
          err instanceof ApiError
            ? `تعذّر تحميل العملاء (${err.status})`
            : "تعذّر الاتصال بالـ backend."
        );
      });
    return () => {
      cancelled = true;
    };
  }, [query]);

  return (
    <main className="space-y-4 p-8">
      <header>
        <h1 className="text-2xl font-bold text-slate-800">العملاء المحتملون (Leads)</h1>
        <p className="mt-1 text-sm text-slate-500">
          {data ? `${data.total} عميل` : "..."} — الإسكندرية، عقارات إعادة بيع
        </p>
      </header>

      <div className="flex flex-wrap items-center gap-2 rounded-xl border border-slate-200 bg-white p-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute right-2.5 top-2.5 text-slate-400" size={16} />
          <input
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            placeholder="بحث بالاسم..."
            className="w-full rounded-md border border-slate-200 py-2 pr-8 pl-3 text-sm outline-none focus:border-slate-400"
          />
        </div>
        <select
          value={status}
          onChange={(e) => {
            setStatus(e.target.value);
            setPage(1);
          }}
          className="rounded-md border border-slate-200 py-2 px-3 text-sm outline-none"
        >
          <option value="">كل الحالات</option>
          {STATUS_OPTIONS.map((s) => (
            <option key={s} value={s}>
              {LEAD_STATUS_LABELS_AR[s]}
            </option>
          ))}
        </select>
        <select
          value={temperature}
          onChange={(e) => {
            setTemperature(e.target.value);
            setPage(1);
          }}
          className="rounded-md border border-slate-200 py-2 px-3 text-sm outline-none"
        >
          <option value="">كل الحرارات</option>
          {TEMPERATURE_OPTIONS.map((t) => (
            <option key={t} value={t}>
              {t === "hot" ? "ساخن" : t === "warm" ? "دافئ" : "بارد"}
            </option>
          ))}
        </select>
        <label className="flex items-center gap-1.5 text-sm text-slate-600">
          <input
            type="checkbox"
            checked={overdueOnly}
            onChange={(e) => {
              setOverdueOnly(e.target.checked);
              setPage(1);
            }}
          />
          متابعات متأخرة فقط
        </label>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {!error && (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-100 text-right text-xs text-slate-400">
                <th className="p-3 font-normal">العميل</th>
                <th className="p-3 font-normal">الحالة</th>
                <th className="p-3 font-normal">الحرارة</th>
                <th className="p-3 font-normal">السكور</th>
                <th className="p-3 font-normal">الميزانية</th>
                <th className="p-3 font-normal">الوكيل</th>
                <th className="p-3 font-normal">آخر تواصل</th>
                <th className="p-3 font-normal">المتابعة القادمة</th>
              </tr>
            </thead>
            <tbody>
              {data?.items.map((lead) => {
                const isOverdue =
                  lead.next_follow_up_at !== null &&
                  new Date(lead.next_follow_up_at).getTime() < Date.now() &&
                  !["closed_won", "closed_lost"].includes(lead.status);
                return (
                  <tr key={lead.id} className="border-b border-slate-50 hover:bg-slate-50">
                    <td className="p-3">
                      <Link href={`/leads/${lead.id}`} className="font-medium text-sky-700 hover:underline dark:text-sky-300">{lead.name}</Link>
                      <p className="ltr-inline text-xs text-slate-400">{lead.phone}</p>
                    </td>
                    <td className="p-3">
                      <LeadStatusBadge status={lead.status} />
                    </td>
                    <td className="p-3">
                      <LeadTemperatureBadge temperature={lead.lead_temperature} />
                    </td>
                    <td className="ltr-inline p-3 text-slate-600">{lead.lead_score}</td>
                    <td className="ltr-inline p-3 text-slate-600">
                      {formatEgpCompact(lead.budget_min_egp)} -{" "}
                      {formatEgpCompact(lead.budget_max_egp)}
                    </td>
                    <td className="p-3 text-slate-600">
                      {lead.assigned_agent_id ? agents[lead.assigned_agent_id] ?? "—" : "—"}
                    </td>
                    <td className="p-3 text-xs text-slate-500">
                      {lead.last_contact_at ? formatRelativeArabic(lead.last_contact_at) : "—"}
                    </td>
                    <td className={`p-3 text-xs ${isOverdue ? "font-medium text-red-600" : "text-slate-500"}`}>
                      {lead.next_follow_up_at
                        ? new Date(lead.next_follow_up_at).toLocaleDateString("ar-EG")
                        : "—"}
                      {isOverdue && " (متأخرة)"}
                    </td>
                  </tr>
                );
              })}
              {data && data.items.length === 0 && (
                <tr>
                  <td colSpan={8} className="p-6 text-center text-sm text-slate-400">
                    لا توجد نتائج مطابقة للفلاتر الحالية.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
          {data && (
            <div className="px-3">
              <Pagination
                page={data.page}
                pageSize={data.page_size}
                total={data.total}
                onPageChange={setPage}
              />
            </div>
          )}
        </div>
      )}
    </main>
  );
}
