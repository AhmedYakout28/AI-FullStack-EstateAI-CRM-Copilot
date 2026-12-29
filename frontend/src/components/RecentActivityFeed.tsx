import { RecentActivityRow } from "@/types/dashboard";
import { ACTIVITY_TYPE_LABELS_AR, formatRelativeArabic } from "@/lib/labels";

export default function RecentActivityFeed({ rows }: { rows: RecentActivityRow[] }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h2 className="mb-3 text-sm font-semibold text-slate-700">آخر الأنشطة</h2>
      {rows.length === 0 ? (
        <p className="text-sm text-slate-400">لا توجد أنشطة بعد.</p>
      ) : (
        <ul className="space-y-3">
          {rows.map((row) => (
            <li key={row.id} className="flex items-start justify-between gap-3 text-sm">
              <div>
                <span className="font-medium text-slate-700">{row.lead_name}</span>
                <span className="mx-1 text-slate-400">·</span>
                <span className="text-slate-500">
                  {ACTIVITY_TYPE_LABELS_AR[row.activity_type] ?? row.activity_type}
                </span>
                <p className="mt-0.5 text-xs text-slate-400">{row.summary}</p>
              </div>
              <span className="shrink-0 text-xs text-slate-400">
                {formatRelativeArabic(row.occurred_at)}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
