import clsx from "clsx";
import { TASK_STATUS_LABELS_AR } from "@/lib/labels";
import { TaskStatusValue } from "@/types/task";

const STATUS_CLASSES: Record<TaskStatusValue, string> = {
  pending: "bg-slate-100 text-slate-700",
  done: "bg-emerald-100 text-emerald-700",
  overdue: "bg-red-100 text-red-700",
  cancelled: "bg-slate-100 text-slate-400",
};

export default function TaskStatusBadge({ status }: { status: TaskStatusValue }) {
  return (
    <span
      className={clsx(
        "inline-block rounded-full px-2.5 py-0.5 text-xs font-medium",
        STATUS_CLASSES[status]
      )}
    >
      {TASK_STATUS_LABELS_AR[status] ?? status}
    </span>
  );
}
