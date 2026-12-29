"use client";

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { LeadStatusBucket } from "@/types/dashboard";
import { LEAD_STATUS_LABELS_AR } from "@/lib/labels";

export default function PipelineFunnelChart({ data }: { data: LeadStatusBucket[] }) {
  const chartData = data.map((bucket) => ({
    name: LEAD_STATUS_LABELS_AR[bucket.status] ?? bucket.status,
    count: bucket.count,
  }));

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h2 className="mb-3 text-sm font-semibold text-slate-700">خط المبيعات (Pipeline)</h2>
      <div className="h-64 w-full ltr-inline" dir="ltr">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} margin={{ top: 8, right: 8, left: 0, bottom: 8 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="name" tick={{ fontSize: 11 }} interval={0} angle={-20} textAnchor="end" height={60} />
            <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
            <Tooltip
              formatter={(value: number) => [value, "عدد العملاء"]}
              contentStyle={{ fontSize: 12, direction: "rtl" }}
            />
            <Bar dataKey="count" fill="#2563eb" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
