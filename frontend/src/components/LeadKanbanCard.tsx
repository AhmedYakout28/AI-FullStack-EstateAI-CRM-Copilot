import { formatEgpCompact } from "@/lib/labels";
import { Lead } from "@/types/lead";
import LeadTemperatureBadge from "@/components/LeadTemperatureBadge";

export default function LeadKanbanCard({ lead }: { lead: Lead }) {
  const isOverdue =
    lead.next_follow_up_at !== null &&
    new Date(lead.next_follow_up_at).getTime() < Date.now() &&
    !["closed_won", "closed_lost"].includes(lead.status);

  return (
    <div className="rounded-lg border border-slate-200 bg-white p-3 shadow-sm">
      <div className="flex items-start justify-between gap-2">
        <p className="line-clamp-1 text-sm font-medium text-slate-800">{lead.name}</p>
        <LeadTemperatureBadge temperature={lead.lead_temperature} />
      </div>
      <p className="ltr-inline mt-1.5 text-xs text-slate-500">
        {formatEgpCompact(lead.budget_min_egp)} - {formatEgpCompact(lead.budget_max_egp)}
      </p>
      <div className="mt-2 flex items-center justify-between text-xs">
        <span className="text-slate-400">سكور: {lead.lead_score}</span>
        {isOverdue && <span className="font-medium text-red-600">متابعة متأخرة</span>}
      </div>
    </div>
  );
}
