"use client";

import { useEffect, useState } from "react";

import { apiGet, ApiError } from "@/lib/api";
import { formatEgp, LEAD_STATUS_LABELS_AR } from "@/lib/labels";
import { Lead, LeadStatusValue } from "@/types/lead";
import { PaginatedResponse } from "@/types/common";
import { PipelineSummary } from "@/types/pipeline";
import LeadKanbanCard from "@/components/LeadKanbanCard";

const STAGES: LeadStatusValue[] = [
  "new",
  "contacted",
  "qualified",
  "viewing",
  "negotiation",
  "reservation",
  "closed_won",
  "closed_lost",
];

const CARDS_PER_COLUMN = 8;

export default function PipelinePage() {
  const [summary, setSummary] = useState<PipelineSummary | null>(null);
  const [leadsByStage, setLeadsByStage] = useState<Record<string, Lead[]>>({});
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    Promise.all([
      apiGet<PipelineSummary>("/api/pipeline"),
      Promise.all(
        STAGES.map((stage) =>
          apiGet<PaginatedResponse<Lead>>(
            `/api/leads?status=${stage}&page=1&page_size=${CARDS_PER_COLUMN}`
          ).then((res) => [stage, res.items] as const)
        )
      ),
    ])
      .then(([pipelineSummary, stageResults]) => {
        if (cancelled) return;
        setSummary(pipelineSummary);
        const grouped: Record<string, Lead[]> = {};
        stageResults.forEach(([stage, items]) => {
          grouped[stage] = items;
        });
        setLeadsByStage(grouped);
      })
      .catch((err) => {
        if (cancelled) return;
        setError(
          err instanceof ApiError
            ? `تعذّر تحميل خط المبيعات (${err.status})`
            : "تعذّر الاتصال بالـ backend."
        );
      });

    return () => {
      cancelled = true;
    };
  }, []);

  if (error) {
    return (
      <main className="p-8">
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      </main>
    );
  }

  return (
    <main className="space-y-4 p-8">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">خط المبيعات (Pipeline)</h1>
          <p className="mt-1 text-sm text-slate-500">
            {summary
              ? `${summary.total_leads} عميل · ${summary.total_deals} صفقة · إجمالي الصفقات المغلقة ${formatEgp(
                  summary.total_closed_won_value_egp
                )}`
              : "..."}
          </p>
        </div>
      </header>

      <div className="flex gap-3 overflow-x-auto pb-4">
        {STAGES.map((stage) => {
          const stageSummary = summary?.stages.find((s) => s.stage === stage);
          const leads = leadsByStage[stage] ?? [];
          return (
            <div key={stage} className="w-64 shrink-0 rounded-xl border border-slate-200 bg-slate-50">
              <div className="border-b border-slate-200 p-3">
                <div className="flex items-center justify-between">
                  <p className="text-sm font-semibold text-slate-700">
                    {LEAD_STATUS_LABELS_AR[stage]}
                  </p>
                  <span className="ltr-inline rounded-full bg-white px-2 py-0.5 text-xs font-medium text-slate-500">
                    {stageSummary?.leads_count ?? 0}
                  </span>
                </div>
                {stageSummary && stageSummary.total_agreed_value_egp > 0 && (
                  <p className="ltr-inline mt-1 text-xs text-slate-400">
                    {formatEgp(stageSummary.total_agreed_value_egp)}
                  </p>
                )}
              </div>
              <div className="max-h-[65vh] space-y-2 overflow-y-auto p-2">
                {leads.map((lead) => (
                  <LeadKanbanCard key={lead.id} lead={lead} />
                ))}
                {stageSummary && stageSummary.leads_count > leads.length && (
                  <p className="p-1 text-center text-xs text-slate-400">
                    +{stageSummary.leads_count - leads.length} عميل آخر
                  </p>
                )}
                {leads.length === 0 && (
                  <p className="p-3 text-center text-xs text-slate-300">لا يوجد عملاء</p>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </main>
  );
}
