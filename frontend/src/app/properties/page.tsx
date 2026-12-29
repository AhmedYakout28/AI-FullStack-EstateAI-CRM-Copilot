"use client";

import { useEffect, useMemo, useState } from "react";
import { Search } from "lucide-react";

import { apiGet, ApiError } from "@/lib/api";
import { PROPERTY_TYPE_LABELS_AR } from "@/lib/labels";
import { Property } from "@/types/property";
import { Location } from "@/types/property";
import { PaginatedResponse } from "@/types/common";
import PropertyCard from "@/components/PropertyCard";
import Pagination from "@/components/Pagination";

const PAGE_SIZE = 12;

const PROPERTY_TYPE_OPTIONS = [
  "apartment",
  "duplex",
  "penthouse",
  "studio",
  "villa",
  "townhouse",
];

const AVAILABILITY_OPTIONS = [
  { value: "available", label: "متاح" },
  { value: "under_negotiation", label: "تحت التفاوض" },
  { value: "reserved", label: "محجوز" },
  { value: "sold", label: "مباع" },
];

export default function PropertiesPage() {
  const [data, setData] = useState<PaginatedResponse<Property> | null>(null);
  const [locations, setLocations] = useState<Location[]>([]);
  const [error, setError] = useState<string | null>(null);

  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [locationId, setLocationId] = useState("");
  const [propertyType, setPropertyType] = useState("");
  const [availability, setAvailability] = useState("available");
  const [seaViewOnly, setSeaViewOnly] = useState(false);
  const [page, setPage] = useState(1);

  useEffect(() => {
    const timer = setTimeout(() => {
      setSearch(searchInput.trim());
      setPage(1);
    }, 350);
    return () => clearTimeout(timer);
  }, [searchInput]);

  useEffect(() => {
    apiGet<Location[]>("/api/locations")
      .then((list) => setLocations(list.filter((l) => l.level === "neighborhood")))
      .catch(() => {
        /* فلتر المنطقة مش حرج — الصفحة تفضل تشتغل من غيره */
      });
  }, []);

  const query = useMemo(() => {
    const params = new URLSearchParams();
    params.set("page", String(page));
    params.set("page_size", String(PAGE_SIZE));
    if (search) params.set("search", search);
    if (locationId) params.set("location_id", locationId);
    if (propertyType) params.set("property_type", propertyType);
    if (availability) params.set("availability", availability);
    if (seaViewOnly) params.set("has_sea_view", "true");
    return params.toString();
  }, [page, search, locationId, propertyType, availability, seaViewOnly]);

  useEffect(() => {
    let cancelled = false;
    apiGet<PaginatedResponse<Property>>(`/api/properties?${query}`)
      .then((result) => {
        if (!cancelled) setData(result);
      })
      .catch((err) => {
        if (cancelled) return;
        setError(
          err instanceof ApiError
            ? `تعذّر تحميل العقارات (${err.status})`
            : "تعذّر الاتصال بالـ backend."
        );
      });
    return () => {
      cancelled = true;
    };
  }, [query]);

  return (
    <main className="space-y-4 p-8">
      <header>
        <h1 className="text-2xl font-bold text-slate-800">العقارات (إعادة بيع)</h1>
        <p className="mt-1 text-sm text-slate-500">
          {data ? `${data.total} عقار` : "..."} — الإسكندرية فقط
        </p>
      </header>

      <div className="flex flex-wrap items-center gap-2 rounded-xl border border-slate-200 bg-white p-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute right-2.5 top-2.5 text-slate-400" size={16} />
          <input
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            placeholder="بحث في العنوان..."
            className="w-full rounded-md border border-slate-200 py-2 pr-8 pl-3 text-sm outline-none focus:border-slate-400"
          />
        </div>
        <select
          value={locationId}
          onChange={(e) => {
            setLocationId(e.target.value);
            setPage(1);
          }}
          className="rounded-md border border-slate-200 py-2 px-3 text-sm outline-none"
        >
          <option value="">كل الأحياء</option>
          {locations.map((loc) => (
            <option key={loc.id} value={loc.id}>
              {loc.name_ar}
            </option>
          ))}
        </select>
        <select
          value={propertyType}
          onChange={(e) => {
            setPropertyType(e.target.value);
            setPage(1);
          }}
          className="rounded-md border border-slate-200 py-2 px-3 text-sm outline-none"
        >
          <option value="">كل الأنواع</option>
          {PROPERTY_TYPE_OPTIONS.map((t) => (
            <option key={t} value={t}>
              {PROPERTY_TYPE_LABELS_AR[t]}
            </option>
          ))}
        </select>
        <select
          value={availability}
          onChange={(e) => {
            setAvailability(e.target.value);
            setPage(1);
          }}
          className="rounded-md border border-slate-200 py-2 px-3 text-sm outline-none"
        >
          <option value="">كل الحالات</option>
          {AVAILABILITY_OPTIONS.map((a) => (
            <option key={a.value} value={a.value}>
              {a.label}
            </option>
          ))}
        </select>
        <label className="flex items-center gap-1.5 text-sm text-slate-600">
          <input
            type="checkbox"
            checked={seaViewOnly}
            onChange={(e) => {
              setSeaViewOnly(e.target.checked);
              setPage(1);
            }}
          />
          إطلالة بحر فقط
        </label>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {!error && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {data?.items.map((property) => (
              <PropertyCard key={property.id} property={property} />
            ))}
          </div>
          {data && data.items.length === 0 && (
            <p className="rounded-xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-400">
              لا توجد عقارات مطابقة للفلاتر الحالية.
            </p>
          )}
          {data && (
            <div className="rounded-xl border border-slate-200 bg-white px-3">
              <Pagination
                page={data.page}
                pageSize={data.page_size}
                total={data.total}
                onPageChange={setPage}
              />
            </div>
          )}
        </>
      )}
    </main>
  );
}
