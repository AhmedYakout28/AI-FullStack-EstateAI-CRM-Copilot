"use client";

import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { apiGet, ApiError } from "@/lib/api";
import { ACTIVITY_TYPE_LABELS_AR, LEAD_SOURCE_LABELS_AR } from "@/lib/labels";
import { AnalyticsBreakdown } from "@/types/analytics";

export default function AnalyticsPage() {
  const [data, setData] = useState<AnalyticsBreakdown | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    apiGet<AnalyticsBreakdown>("/api/analytics/breakdown")
      .then((result) => {
        if (!cancelled) setData(result);
      })
      .catch((err) => {
        if (cancelled) return;
        setError(
          err instanceof ApiError
            ? `تعذّر تحميل التحليلات (${err.status})`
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

  if (!data) {
    return (
      <main className="p-8">
        <p className="text-sm text-slate-400">جاري تحميل التحليلات...</p>
      </main>
    );
  }

  const sourceData = data.lead_source_breakdown.map((item) => ({
    name: LEAD_SOURCE_LABELS_AR[item.label] ?? item.label,
    count: item.count,
  }));
  const activityData = data.activity_type_breakdown.map((item) => ({
    name: ACTIVITY_TYPE_LABELS_AR[item.label] ?? item.label,
    count: item.count,
  }));
  const priceData = data.price_range_distribution.map((item) => ({
    name: item.label,
    count: item.properties_count,
  }));

  return (
    <main className="space-y-6 p-8">
      <header>
        <h1 className="text-2xl font-bold text-slate-800">التحليلات</h1>
        <p className="mt-1 text-sm text-slate-500">
          تحليلات إضافية على مصادر العملاء، أنواع الأنشطة، ونطاقات أسعار العقارات
        </p>
      </header>

      <section className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <ChartCard title="مصادر العملاء">
          <BarChart data={sourceData} margin={{ top: 8, right: 8, left: 0, bottom: 8 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="name" tick={{ fontSize: 11 }} interval={0} angle={-20} textAnchor="end" height={60} />
            <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
            <Tooltip
              formatter={(value: number) => [value, "عدد العملاء"]}
              contentStyle={{ fontSize: 12, direction: "rtl" }}
            />
            <Bar dataKey="count" fill="#0284c7" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ChartCard>

        <ChartCard title="أنواع الأنشطة">
          <BarChart data={activityData} margin={{ top: 8, right: 8, left: 0, bottom: 8 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="name" tick={{ fontSize: 11 }} interval={0} angle={-20} textAnchor="end" height={60} />
            <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
            <Tooltip
              formatter={(value: number) => [value, "عدد الأنشطة"]}
              contentStyle={{ fontSize: 12, direction: "rtl" }}
            />
            <Bar dataKey="count" fill="#d97706" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ChartCard>
      </section>

      <ChartCard title="توزيع العقارات حسب نطاق السعر">
        <BarChart data={priceData} margin={{ top: 8, right: 8, left: 0, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis dataKey="name" tick={{ fontSize: 11 }} />
          <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
          <Tooltip
            formatter={(value: number) => [value, "عدد العقارات"]}
            contentStyle={{ fontSize: 12, direction: "rtl" }}
          />
          <Bar dataKey="count" fill="#16a34a" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ChartCard>
    </main>
  );
}

function ChartCard({ title, children }: { title: string; children: React.ReactElement }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h2 className="mb-3 text-sm font-semibold text-slate-700">{title}</h2>
      <div className="h-64 w-full ltr-inline" dir="ltr">
        <ResponsiveContainer width="100%" height="100%">
          {children}
        </ResponsiveContainer>
      </div>
    </div>
  );
}
