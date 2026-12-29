import { FlaskConical } from "lucide-react";

export default function DemoBadge() {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full bg-purple-100 px-3 py-1 text-xs font-medium text-purple-700">
      <FlaskConical size={13} />
      بيئة تجريبية (DEMO ENVIRONMENT) — كل البيانات صناعية بالكامل
    </span>
  );
}
