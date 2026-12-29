import clsx from "clsx";
import { LEAD_STATUS_LABELS_AR } from "@/lib/labels";
import { LeadStatusValue } from "@/types/lead";

const STATUS_CLASSES: Record<LeadStatusValue, string> = {
  new: "bg-slate-100 text-slate-700",
  contacted: "bg-blue-100 text-blue-700",
  qualified: "bg-indigo-100 text-indigo-700",
  viewing: "bg-cyan-100 text-cyan-700",
  negotiation: "bg-amber-100 text-amber-700",
  reservation: "bg-purple-100 text-purple-700",
  closed_won: "bg-emerald-100 text-emerald-700",
  closed_lost: "bg-red-100 text-red-700",
};

export default function LeadStatusBadge({ status }: { status: LeadStatusValue }) {
  return (
    <span
      className={clsx(
        "inline-block rounded-full px-2.5 py-0.5 text-xs font-medium",
        STATUS_CLASSES[status]
      )}
    >
      {LEAD_STATUS_LABELS_AR[status] ?? status}
    </span>
  );
}
