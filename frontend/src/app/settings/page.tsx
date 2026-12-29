"use client";

import { useEffect, useState } from "react";
import {
  AlertTriangle,
  Database,
  Loader2,
  PlayCircle,
  RefreshCcw,
  Sparkles,
  Trash2,
} from "lucide-react";

import { apiGet, apiPost, apiPatch, ApiError } from "@/lib/api";
import DemoBadge from "@/components/DemoBadge";
import { useI18n } from "@/lib/i18n";
import { DemoActionResult, DemoStatus, ScenarioInfo, ScenarioResult } from "@/types/demo";

type BusyAction = "generate" | "regenerate" | "reset" | null;

const COUNT_LABELS: Record<string, string> = {
  locations: "المواقع",
  agents: "الوكلاء",
  properties: "العقارات",
  leads: "العملاء",
  tasks: "المهام",
  viewings: "المعاينات",
  deals: "الصفقات",
};

export default function SettingsPage() {
  const { lang, setLang, theme, setTheme } = useI18n();
  const [status, setStatus] = useState<DemoStatus | null>(null);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [busyAction, setBusyAction] = useState<BusyAction>(null);
  const [lastResult, setLastResult] = useState<DemoActionResult | null>(null);
  const [scenarioResult, setScenarioResult] = useState<ScenarioResult | null>(null);
  const [scenarioLoading, setScenarioLoading] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [confirmReset, setConfirmReset] = useState(false);
  const [commercial, setCommercial] = useState<any>(null);
  const [usage, setUsage] = useState<any>(null);

  const loadStatus = async () => {
    try {
      const [statusData, scenariosData] = await Promise.all([
        apiGet<DemoStatus>("/api/demo/status"),
        apiGet<ScenarioInfo[]>("/api/demo/scenarios"),
      ]);
      setStatus(statusData);
      setScenarios(scenariosData);
    } catch {
      setError("تعذّر الاتصال بالـ backend.");
    }
  };

  useEffect(() => {
    loadStatus();
    apiGet<any>("/api/commercial/organization").then(setCommercial).catch(() => {});
    apiGet<any>("/api/commercial/usage").then(setUsage).catch(() => {});
  }, []);

  const runAction = async (action: "generate" | "regenerate" | "reset") => {
    setBusyAction(action);
    setError(null);
    setLastResult(null);
    try {
      const result = await apiPost<DemoActionResult>(`/api/demo/${action}`, {});
      setLastResult(result);
      await loadStatus();
    } catch (err) {
      setError(
        err instanceof ApiError
          ? `فشل الإجراء (${err.status}): ${err.message}`
          : "تعذّر الاتصال بالـ backend."
      );
    } finally {
      setBusyAction(null);
      setConfirmReset(false);
    }
  };

  const runScenario = async (key: string) => {
    setScenarioLoading(key);
    setError(null);
    try {
      const result = await apiPost<ScenarioResult>(`/api/demo/scenarios/${key}`, {});
      setScenarioResult(result);
    } catch (err) {
      setError(
        err instanceof ApiError ? `فشل تشغيل السيناريو (${err.status})` : "تعذّر الاتصال بالـ backend."
      );
    } finally {
      setScenarioLoading(null);
    }
  };

  return (
    <main className="mx-auto flex max-w-3xl flex-col gap-6 p-8">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold text-slate-800">الإعدادات وإدارة بيئة الديمو</h1>
        <DemoBadge />
      </header>

      <section className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
        <h2 className="mb-3 font-semibold text-slate-700 dark:text-slate-200">تفضيلات المنتج</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <p className="mb-2 text-xs text-slate-500">اللغة / Language</p>
            <div className="flex gap-2">
              <button onClick={() => setLang("ar")} className={`rounded-lg border px-3 py-2 text-sm ${lang === "ar" ? "bg-sky-600 text-white" : ""}`}>العربية</button>
              <button onClick={() => setLang("en")} className={`rounded-lg border px-3 py-2 text-sm ${lang === "en" ? "bg-sky-600 text-white" : ""}`}>English</button>
            </div>
          </div>
          <div>
            <p className="mb-2 text-xs text-slate-500">المظهر / Theme</p>
            <div className="grid grid-cols-3 gap-2">
              {(["light", "dark", "system"] as const).map((value) => (
                <button key={value} onClick={() => setTheme(value)} className={`rounded-lg border px-2 py-2 text-xs ${theme === value ? "bg-sky-600 text-white" : ""}`}>{value}</button>
              ))}
            </div>
          </div>
        </div>
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div><h2 className="font-semibold">Organization & Commercial</h2><p className="mt-1 text-xs text-slate-500">Plan, feature flags and usage architecture — billing provider is intentionally not connected yet.</p></div>
          {commercial && <span className="rounded-full bg-violet-50 px-3 py-1 text-xs font-bold text-violet-700 dark:bg-violet-950/30 dark:text-violet-300">{commercial.settings.plan}</span>}
        </div>
        {commercial && usage && <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-800"><div className="text-xs text-slate-500">Workspace</div><b>{commercial.organization.name}</b></div>
          <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-800"><div className="text-xs text-slate-500">Leads</div><b>{usage.usage.leads} / {usage.limits.leads ?? "∞"}</b></div>
          <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-800"><div className="text-xs text-slate-500">Properties</div><b>{usage.usage.properties} / {usage.limits.properties ?? "∞"}</b></div>
          <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-800"><div className="text-xs text-slate-500">Knowledge</div><b>{usage.usage.knowledge_documents} / {usage.limits.knowledge_documents ?? "∞"}</b></div>
        </div>}
      </section>

      {/* حالة النظام */}
      <section className="rounded-xl border border-slate-200 bg-white p-4">
        <h2 className="mb-3 flex items-center gap-2 font-semibold text-slate-700">
          <Database size={18} /> حالة البيانات الحالية
        </h2>
        {status ? (
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {Object.entries(status.counts).map(([key, value]) => (
              <div key={key} className="rounded-lg bg-slate-50 p-3 text-center">
                <p className="text-lg font-bold text-slate-800">{value}</p>
                <p className="text-xs text-slate-500">{COUNT_LABELS[key] ?? key}</p>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-slate-400">جاري التحميل...</p>
        )}
        {status && (
          <p className="mt-3 text-xs text-slate-400">
            الذكاء الاصطناعي:{" "}
            <span className="ltr-inline font-mono">
              {status.ai_enabled ? status.ai_model : "غير مفعّل (بدون OPENROUTER_API_KEY)"}
            </span>{" "}
            · Seed: <span className="ltr-inline font-mono">{status.demo_seed}</span>
          </p>
        )}
      </section>

      {/* أزرار التحكم في وضع الديمو */}
      <section className="rounded-xl border border-slate-200 bg-white p-4">
        <h2 className="mb-3 font-semibold text-slate-700">أدوات وضع الديمو</h2>
        <div className="flex flex-wrap gap-3">
          <button
            onClick={() => runAction("generate")}
            disabled={busyAction !== null || (status ? !status.is_empty : true)}
            title={status && !status.is_empty ? "فيه بيانات بالفعل — استخدم Regenerate" : ""}
            className="flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-sm text-white disabled:opacity-40"
          >
            {busyAction === "generate" ? (
              <Loader2 size={16} className="animate-spin" />
            ) : (
              <Sparkles size={16} />
            )}
            Generate Demo Data
          </button>

          <button
            onClick={() => runAction("regenerate")}
            disabled={busyAction !== null}
            className="flex items-center gap-1.5 rounded-lg bg-slate-800 px-4 py-2 text-sm text-white disabled:opacity-40"
          >
            {busyAction === "regenerate" ? (
              <Loader2 size={16} className="animate-spin" />
            ) : (
              <RefreshCcw size={16} />
            )}
            Regenerate Demo Dataset
          </button>

          {!confirmReset ? (
            <button
              onClick={() => setConfirmReset(true)}
              disabled={busyAction !== null}
              className="flex items-center gap-1.5 rounded-lg border border-red-300 px-4 py-2 text-sm text-red-600 disabled:opacity-40"
            >
              <Trash2 size={16} />
              Reset / Clear Demo Data
            </button>
          ) : (
            <div className="flex items-center gap-2 rounded-lg border border-red-300 bg-red-50 px-3 py-2 text-sm text-red-700">
              <AlertTriangle size={16} />
              متأكد إنك عايز تمسح كل البيانات؟
              <button
                onClick={() => runAction("reset")}
                disabled={busyAction !== null}
                className="rounded bg-red-600 px-2 py-1 text-xs font-medium text-white"
              >
                {busyAction === "reset" ? "جاري المسح..." : "أيوه، امسح"}
              </button>
              <button
                onClick={() => setConfirmReset(false)}
                className="rounded border border-red-300 px-2 py-1 text-xs"
              >
                إلغاء
              </button>
            </div>
          )}
        </div>

        {lastResult && (
          <p
            className={`mt-3 rounded-lg p-2 text-xs ${
              lastResult.success
                ? "bg-emerald-50 text-emerald-700"
                : "bg-amber-50 text-amber-700"
            }`}
          >
            {lastResult.message}
            {lastResult.elapsed_seconds > 0 && ` (${lastResult.elapsed_seconds.toFixed(1)}s)`}
          </p>
        )}
      </section>

      {/* السيناريوهات الجاهزة */}
      <section className="rounded-xl border border-slate-200 bg-white p-4">
        <h2 className="mb-3 font-semibold text-slate-700">سيناريوهات جاهزة (Load Scenario)</h2>
        <div className="flex flex-wrap gap-2">
          {scenarios.map((s) => (
            <button
              key={s.key}
              onClick={() => runScenario(s.key)}
              disabled={scenarioLoading !== null}
              className="flex items-center gap-1 rounded-full border border-slate-200 px-3 py-1.5 text-xs text-slate-600 hover:border-slate-400 disabled:opacity-50"
            >
              {scenarioLoading === s.key ? (
                <Loader2 size={12} className="animate-spin" />
              ) : (
                <PlayCircle size={12} />
              )}
              {s.label_ar}
            </button>
          ))}
        </div>

        {scenarioResult && (
          <pre
            dir="ltr"
            className="ltr-inline mt-3 max-h-64 overflow-auto rounded-lg bg-slate-900 p-3 text-left text-xs text-slate-100"
          >
            {JSON.stringify(scenarioResult.result, null, 2)}
          </pre>
        )}
      </section>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}
    </main>
  );
}
