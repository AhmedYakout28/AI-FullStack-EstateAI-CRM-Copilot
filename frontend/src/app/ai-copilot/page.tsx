"use client";

import { useState } from "react";
import { Bot, Loader2, Send, Sparkles } from "lucide-react";

import { apiPost, ApiError } from "@/lib/api";
import { CopilotQueryResponse } from "@/types/copilot";
import DemoBadge from "@/components/DemoBadge";

const SUGGESTED_QUERIES = [
  "مين العملاء الساخنين اللي المفروض أتصل بيهم؟",
  "في متابعات متأخرة النهاردة؟",
  "عايز شقة في سموحة تحت 5 مليون 3 غرف",
  "عايز أعرف خط المبيعات دلوقتي",
  "عايز أشوف أداء الوكلاء",
];

interface HistoryItem {
  query: string;
  response: CopilotQueryResponse;
}

export default function AiCopilotPage() {
  const [query, setQuery] = useState("");
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || loading) return;

    setLoading(true);
    setError(null);
    try {
      const response = await apiPost<CopilotQueryResponse>("/api/copilot/query", {
        query: trimmed,
      });
      setHistory((prev) => [...prev, { query: trimmed, response }]);
      setQuery("");
    } catch (err) {
      setError(
        err instanceof ApiError
          ? `تعذّر تنفيذ الاستعلام (${err.status})`
          : "تعذّر الاتصال بالـ backend."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="mx-auto flex max-w-3xl flex-col gap-4 p-8">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-slate-800">
            <Bot size={24} /> المساعد الذكي (AI Copilot)
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            بيستخدم بيانات حقيقية من قاعدة البيانات فقط — مش هيخترع أرقام أو عقارات.
          </p>
        </div>
        <DemoBadge />
      </header>

      <div className="flex flex-wrap gap-2">
        {SUGGESTED_QUERIES.map((suggestion) => (
          <button
            key={suggestion}
            onClick={() => submit(suggestion)}
            disabled={loading}
            className="rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs text-slate-600 hover:border-slate-400 disabled:opacity-50"
          >
            {suggestion}
          </button>
        ))}
      </div>

      <div className="flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-4">
        {history.length === 0 && (
          <p className="py-8 text-center text-sm text-slate-400">
            اسأل عن العملاء، العقارات، خط المبيعات، أو أداء الوكلاء.
          </p>
        )}

        {history.map((item, idx) => (
          <div key={idx} className="space-y-2 border-b border-slate-100 pb-4 last:border-0">
            <p className="rounded-lg bg-slate-100 px-3 py-2 text-sm text-slate-700">
              {item.query}
            </p>
            <div className="flex gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <Sparkles size={16} className="mt-0.5 shrink-0 text-amber-500" />
              <div className="space-y-1 text-sm text-slate-700">
                <p>{item.response.explanation}</p>
                <p className="text-xs text-slate-400">
                  الأداة المستخدمة:{" "}
                  <span className="ltr-inline font-mono">
                    {item.response.tool_used ?? "لا يوجد"}
                  </span>{" "}
                  · {item.response.latency_ms}ms
                  {!item.response.ai_enabled && " · شرح نصي غير مفعّل (بدون OPENROUTER_API_KEY)"}
                </p>
              </div>
            </div>
          </div>
        ))}
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          submit(query);
        }}
        className="flex gap-2"
      >
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="اسأل المساعد الذكي..."
          className="flex-1 rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-slate-400"
        />
        <button
          type="submit"
          disabled={loading}
          className="flex items-center gap-1.5 rounded-lg bg-slate-800 px-4 py-2 text-sm text-white disabled:opacity-50"
        >
          {loading ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />}
          إرسال
        </button>
      </form>
    </main>
  );
}
