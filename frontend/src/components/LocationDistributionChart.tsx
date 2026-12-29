"use client";

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { LocationBucket } from "@/types/dashboard";

export default function LocationDistributionChart({ data }: { data: LocationBucket[] }) {
  const top = [...data].sort((a, b) => b.count - a.count).slice(0, 10);
  const chartData = top.map((bucket) => ({ name: bucket.location_name_ar, count: bucket.count }));

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h2 className="mb-3 text-sm font-semibold text-slate-700">
        توزيع العقارات حسب المنطقة (أعلى 10 أحياء)
      </h2>
      <div className="h-72 w-full ltr-inline" dir="ltr">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} layout="vertical" margin={{ top: 8, right: 24, left: 8, bottom: 8 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
            <YAxis type="category" dataKey="name" width={90} tick={{ fontSize: 11 }} />
            <Tooltip
              formatter={(value: number) => [value, "عدد العقارات"]}
              contentStyle={{ fontSize: 12, direction: "rtl" }}
            />
            <Bar dataKey="count" fill="#0d9488" radius={[0, 4, 4, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
