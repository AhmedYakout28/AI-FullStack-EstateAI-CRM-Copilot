import clsx from "clsx";
import { PROPERTY_AVAILABILITY_LABELS_AR } from "@/lib/labels";
import { PropertyAvailabilityValue } from "@/types/property";

const AVAILABILITY_CLASSES: Record<PropertyAvailabilityValue, string> = {
  available: "bg-emerald-100 text-emerald-700",
  under_negotiation: "bg-amber-100 text-amber-700",
  reserved: "bg-purple-100 text-purple-700",
  sold: "bg-slate-200 text-slate-600",
};

export default function PropertyAvailabilityBadge({
  availability,
}: {
  availability: PropertyAvailabilityValue;
}) {
  return (
    <span
      className={clsx(
        "inline-block rounded-full px-2.5 py-0.5 text-xs font-medium",
        AVAILABILITY_CLASSES[availability]
      )}
    >
      {PROPERTY_AVAILABILITY_LABELS_AR[availability] ?? availability}
    </span>
  );
}
