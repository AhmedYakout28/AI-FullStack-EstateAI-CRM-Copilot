"use client";

import { useEffect, useMemo, useState } from "react";
import { MessageCircle, Search } from "lucide-react";

import { apiGet, ApiError } from "@/lib/api";
import { CHANNEL_LABELS_AR, formatRelativeArabic } from "@/lib/labels";
import { ConversationDetail, ConversationSummary } from "@/types/conversation";
import { PaginatedResponse } from "@/types/common";
import MessageBubble from "@/components/MessageBubble";
import Pagination from "@/components/Pagination";

const PAGE_SIZE = 15;

export default function ConversationsPage() {
  const [list, setList] = useState<PaginatedResponse<ConversationSummary> | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<ConversationDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [detailError, setDetailError] = useState<string | null>(null);

  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);

  useEffect(() => {
    const timer = setTimeout(() => {
      setSearch(searchInput.trim());
      setPage(1);
    }, 350);
    return () => clearTimeout(timer);
  }, [searchInput]);

  const query = useMemo(() => {
    const params = new URLSearchParams();
    params.set("page", String(page));
    params.set("page_size", String(PAGE_SIZE));
    if (search) params.set("search", search);
    return params.toString();
  }, [page, search]);

  useEffect(() => {
    let cancelled = false;
    apiGet<PaginatedResponse<ConversationSummary>>(`/api/conversations?${query}`)
      .then((result) => {
        if (cancelled) return;
        setList(result);
        if (result.items.length > 0 && selectedId === null) {
          setSelectedId(result.items[0].id);
        }
      })
      .catch((err) => {
        if (cancelled) return;
        setError(
          err instanceof ApiError
            ? `تعذّر تحميل المحادثات (${err.status})`
            : "تعذّر الاتصال بالـ backend."
        );
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [query]);

  useEffect(() => {
    if (selectedId === null) return;
    let cancelled = false;
    setDetailError(null);
    apiGet<ConversationDetail>(`/api/conversations/${selectedId}`)
      .then((result) => {
        if (!cancelled) setDetail(result);
      })
      .catch((err) => {
        if (cancelled) return;
        setDetailError(
          err instanceof ApiError
            ? `تعذّر تحميل المحادثة (${err.status})`
            : "تعذّر الاتصال بالـ backend."
        );
      });
    return () => {
      cancelled = true;
    };
  }, [selectedId]);

  return (
    <main className="flex h-screen flex-col p-8">
      <header className="mb-4">
        <h1 className="text-2xl font-bold text-slate-800">المحادثات</h1>
        <p className="mt-1 text-sm text-slate-500">{list ? `${list.total} محادثة` : "..."}</p>
      </header>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {!error && (
        <div className="grid min-h-0 flex-1 grid-cols-1 gap-4 lg:grid-cols-[340px_1fr]">
          {/* قائمة المحادثات */}
          <div className="flex min-h-0 flex-col rounded-xl border border-slate-200 bg-white">
            <div className="border-b border-slate-100 p-3">
              <div className="relative">
                <Search className="absolute right-2.5 top-2.5 text-slate-400" size={16} />
                <input
                  value={searchInput}
                  onChange={(e) => setSearchInput(e.target.value)}
                  placeholder="بحث باسم العميل..."
                  className="w-full rounded-md border border-slate-200 py-2 pr-8 pl-3 text-sm outline-none focus:border-slate-400"
                />
              </div>
            </div>
            <div className="min-h-0 flex-1 overflow-y-auto">
              {list?.items.map((conv) => (
                <button
                  key={conv.id}
                  onClick={() => setSelectedId(conv.id)}
                  className={`block w-full border-b border-slate-50 p-3 text-right transition-colors ${
                    selectedId === conv.id ? "bg-blue-50" : "hover:bg-slate-50"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <p className="font-medium text-slate-700">{conv.lead_name}</p>
                    <span className="text-[10px] text-slate-400">
                      {formatRelativeArabic(conv.last_message_at)}
                    </span>
                  </div>
                  <p className="mt-0.5 line-clamp-1 text-xs text-slate-500">
                    {conv.last_message_preview}
                  </p>
                  <p className="mt-1 text-[10px] text-slate-400">
                    {CHANNEL_LABELS_AR[conv.channel] ?? conv.channel} · {conv.message_count} رسالة
                  </p>
                </button>
              ))}
              {list && list.items.length === 0 && (
                <p className="p-6 text-center text-sm text-slate-400">لا توجد محادثات.</p>
              )}
            </div>
            {list && (
              <div className="border-t border-slate-100 px-3">
                <Pagination
                  page={list.page}
                  pageSize={list.page_size}
                  total={list.total}
                  onPageChange={setPage}
                />
              </div>
            )}
          </div>

          {/* المحادثة المختارة */}
          <div className="flex min-h-0 flex-col rounded-xl border border-slate-200 bg-white">
            {detailError && (
              <div className="m-4 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
                {detailError}
              </div>
            )}
            {!detailError && !detail && (
              <div className="flex flex-1 items-center justify-center text-sm text-slate-400">
                <MessageCircle className="ml-2" size={18} />
                اختر محادثة لعرضها
              </div>
            )}
            {!detailError && detail && (
              <>
                <div className="border-b border-slate-100 p-4">
                  <p className="font-semibold text-slate-800">{detail.lead_name}</p>
                  <p className="ltr-inline text-xs text-slate-400">
                    {detail.lead_phone} · {detail.agent_name ?? "بدون وكيل"} ·{" "}
                    {CHANNEL_LABELS_AR[detail.channel] ?? detail.channel}
                  </p>
                </div>
                <div className="flex-1 space-y-2 overflow-y-auto p-4">
                  {detail.messages.map((message) => (
                    <MessageBubble key={message.id} message={message} />
                  ))}
                  {detail.messages.length === 0 && (
                    <p className="text-center text-sm text-slate-400">لا توجد رسائل بعد.</p>
                  )}
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </main>
  );
}
