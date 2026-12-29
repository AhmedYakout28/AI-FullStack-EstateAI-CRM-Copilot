import clsx from "clsx";
import { Flame, Snowflake, Sun } from "lucide-react";
import { LEAD_TEMPERATURE_LABELS_AR } from "@/lib/labels";
import { LeadTemperatureValue } from "@/types/lead";

const TEMPERATURE_STYLE: Record<
  LeadTemperatureValue,
  { className: string; icon: typeof Flame }
> = {
  hot: { className: "bg-orange-100 text-orange-700", icon: Flame },
  warm: { className: "bg-yellow-100 text-yellow-700", icon: Sun },
  cold: { className: "bg-sky-100 text-sky-700", icon: Snowflake },
};

export default function LeadTemperatureBadge({
  temperature,
}: {
  temperature: LeadTemperatureValue;
}) {
  const { className, icon: Icon } = TEMPERATURE_STYLE[temperature];
  return (
    <span
      className={clsx(
        "inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium",
        className
      )}
    >
      <Icon size={11} />
      {LEAD_TEMPERATURE_LABELS_AR[temperature] ?? temperature}
    </span>
  );
}
