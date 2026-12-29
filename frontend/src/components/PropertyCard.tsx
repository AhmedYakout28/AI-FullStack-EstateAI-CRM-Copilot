import Link from "next/link";
import { BedDouble, Bath, Building2, Ruler, Waves } from "lucide-react";
import { formatEgp } from "@/lib/labels";
import { FINISHING_STATUS_LABELS_AR, PROPERTY_TYPE_LABELS_AR } from "@/lib/labels";
import { Property } from "@/types/property";
import PropertyAvailabilityBadge from "@/components/PropertyAvailabilityBadge";

export default function PropertyCard({ property }: { property: Property }) {
  return (
    <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm transition-shadow hover:shadow-md">
      <div className="relative flex h-28 items-center justify-center bg-gradient-to-l from-slate-100 to-slate-50">
        <Building2 className="text-slate-300" size={40} />
        <div className="absolute right-2 top-2">
          <PropertyAvailabilityBadge availability={property.availability} />
        </div>
        {property.has_sea_view && (
          <div className="absolute left-2 top-2 flex items-center gap-1 rounded-full bg-sky-100 px-2 py-0.5 text-xs font-medium text-sky-700">
            <Waves size={11} />
            إطلالة بحر
          </div>
        )}
      </div>

      <div className="p-3.5">
        <p className="line-clamp-1 font-medium text-slate-800">{property.title}</p>
        <p className="mt-0.5 text-xs text-slate-500">
          {property.location.name_ar} · {PROPERTY_TYPE_LABELS_AR[property.property_type]} ·{" "}
          {FINISHING_STATUS_LABELS_AR[property.finishing_status]}
        </p>

        <p className="ltr-inline mt-2 text-lg font-bold text-slate-900">
          {formatEgp(property.price_egp)}
        </p>

        <div className="mt-2.5 flex items-center gap-3 text-xs text-slate-500">
          <span className="ltr-inline flex items-center gap-1">
            <BedDouble size={13} /> {property.bedrooms}
          </span>
          <span className="ltr-inline flex items-center gap-1">
            <Bath size={13} /> {property.bathrooms}
          </span>
          <span className="ltr-inline flex items-center gap-1">
            <Ruler size={13} /> {property.area_sqm} م²
          </span>
        </div>

        {property.demo_public_id && (
          <p className="ltr-inline mt-2 text-[10px] text-slate-300">{property.demo_public_id}</p>
        )}
      </div>
    </div>
  );
}
