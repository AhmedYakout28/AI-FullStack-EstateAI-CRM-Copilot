import { AgentLeaderboardRow } from "@/types/dashboard";

export default function AgentLeaderboard({ rows }: { rows: AgentLeaderboardRow[] }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h2 className="mb-3 text-sm font-semibold text-slate-700">أفضل الوكلاء</h2>
      {rows.length === 0 ? (
        <p className="text-sm text-slate-400">لا توجد صفقات مسجّلة بعد.</p>
      ) : (
        <table className="w-full text-sm">
          <thead>
            <tr className="text-right text-xs text-slate-400">
              <th className="pb-2 font-normal">الوكيل</th>
              <th className="pb-2 font-normal">صفقات ناجحة</th>
              <th className="pb-2 font-normal">معدل التحويل</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.agent_id} className="border-t border-slate-100">
                <td className="py-2 text-slate-700">{row.full_name}</td>
                <td className="ltr-inline py-2 text-slate-700">{row.won_deals}</td>
                <td className="ltr-inline py-2 text-slate-700">
                  {row.conversion_rate_percent}%
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
