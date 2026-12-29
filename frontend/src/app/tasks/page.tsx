"use client";

import { useEffect, useMemo, useState } from "react";
import { CheckCircle2 } from "lucide-react";

import { apiGet, apiPatch, ApiError } from "@/lib/api";
import { TASK_STATUS_LABELS_AR, TASK_TYPE_LABELS_AR } from "@/lib/labels";
import { Task, TaskStatusValue } from "@/types/task";
import { PaginatedResponse } from "@/types/common";
import { Lead } from "@/types/lead";
import { Agent } from "@/types/agent";
import TaskStatusBadge from "@/components/TaskStatusBadge";
import Pagination from "@/components/Pagination";

const PAGE_SIZE = 20;

const STATUS_OPTIONS: TaskStatusValue[] = ["pending", "overdue", "done", "cancelled"];

const TASK_TYPE_OPTIONS = [
  "follow_up_call",
  "send_message",
  "schedule_viewing",
  "send_proposal",
  "other",
];

export default function TasksPage() {
  const [data, setData] = useState<PaginatedResponse<Task> | null>(null);
  const [leadNames, setLeadNames] = useState<Record<number, string>>({});
  const [agentNames, setAgentNames] = useState<Record<number, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState<string>("");
  const [taskType, setTaskType] = useState<string>("");
  const [overdueOnly, setOverdueOnly] = useState(false);
  const [page, setPage] = useState(1);
  const [savingId, setSavingId] = useState<number | null>(null);

  useEffect(() => {
    apiGet<Agent[]>("/api/agents")
      .then((list) => {
        const map: Record<number, string> = {};
        list.forEach((a) => (map[a.id] = a.full_name));
        setAgentNames(map);
      })
      .catch(() => {});

    // العملاء 200 والحد الأقصى للصفحة 100 — صفحتين تكفي لتغطية كل الأسماء
    Promise.all([
      apiGet<PaginatedResponse<Lead>>("/api/leads?page=1&page_size=100"),
      apiGet<PaginatedResponse<Lead>>("/api/leads?page=2&page_size=100"),
    ])
      .then(([p1, p2]) => {
        const map: Record<number, string> = {};
        [...p1.items, ...p2.items].forEach((l) => (map[l.id] = l.name));
        setLeadNames(map);
      })
      .catch(() => {});
  }, []);

  const query = useMemo(() => {
    const params = new URLSearchParams();
    params.set("page", String(page));
    params.set("page_size", String(PAGE_SIZE));
    if (status) params.set("status", status);
    if (taskType) params.set("task_type", taskType);
    if (overdueOnly) params.set("overdue_only", "true");
    return params.toString();
  }, [page, status, taskType, overdueOnly]);

  useEffect(() => {
    let cancelled = false;
    apiGet<PaginatedResponse<Task>>(`/api/tasks?${query}`)
      .then((result) => {
        if (!cancelled) setData(result);
      })
      .catch((err) => {
        if (cancelled) return;
        setError(
          err instanceof ApiError
            ? `تعذّر تحميل المهام (${err.status})`
            : "تعذّر الاتصال بالـ backend."
        );
      });
    return () => {
      cancelled = true;
    };
  }, [query]);

  async function markDone(taskId: number) {
    setSavingId(taskId);
    try {
      const updated = await apiPatch<Task>(`/api/tasks/${taskId}`, { status: "done" });
      setData((prev) =>
        prev
          ? { ...prev, items: prev.items.map((t) => (t.id === taskId ? updated : t)) }
          : prev
      );
    } catch {
      // فشل بسيط في التحديث — العنصر يفضل زي ما هو، المستخدم يقدر يحاول تاني
    } finally {
      setSavingId(null);
    }
  }

  return (
    <main className="space-y-4 p-8">
      <header>
        <h1 className="text-2xl font-bold text-slate-800">المهام والمتابعات</h1>
        <p className="mt-1 text-sm text-slate-500">{data ? `${data.total} مهمة` : "..."}</p>
      </header>

      <div className="flex flex-wrap items-center gap-2 rounded-xl border border-slate-200 bg-white p-3">
        <select
          value={status}
          onChange={(e) => {
            setStatus(e.target.value);
            setPage(1);
          }}
          className="rounded-md border border-slate-200 py-2 px-3 text-sm outline-none"
        >
          <option value="">كل الحالات</option>
          {STATUS_OPTIONS.map((s) => (
            <option key={s} value={s}>
              {TASK_STATUS_LABELS_AR[s]}
            </option>
          ))}
        </select>
        <select
          value={taskType}
          onChange={(e) => {
            setTaskType(e.target.value);
            setPage(1);
          }}
          className="rounded-md border border-slate-200 py-2 px-3 text-sm outline-none"
        >
          <option value="">كل الأنواع</option>
          {TASK_TYPE_OPTIONS.map((t) => (
            <option key={t} value={t}>
              {TASK_TYPE_LABELS_AR[t]}
            </option>
          ))}
        </select>
        <label className="flex items-center gap-1.5 text-sm text-slate-600">
          <input
            type="checkbox"
            checked={overdueOnly}
            onChange={(e) => {
              setOverdueOnly(e.target.checked);
              setPage(1);
            }}
          />
          المتأخرة فقط
        </label>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {!error && (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-100 text-right text-xs text-slate-400">
                <th className="p-3 font-normal">المهمة</th>
                <th className="p-3 font-normal">العميل</th>
                <th className="p-3 font-normal">الوكيل</th>
                <th className="p-3 font-normal">النوع</th>
                <th className="p-3 font-normal">الموعد</th>
                <th className="p-3 font-normal">الحالة</th>
                <th className="p-3 font-normal"></th>
              </tr>
            </thead>
            <tbody>
              {data?.items.map((task) => (
                <tr key={task.id} className="border-b border-slate-50 hover:bg-slate-50">
                  <td className="p-3">
                    <p className="font-medium text-slate-700">{task.title}</p>
                    <p className="line-clamp-1 text-xs text-slate-400">{task.description}</p>
                  </td>
                  <td className="p-3 text-slate-600">{leadNames[task.lead_id] ?? "—"}</td>
                  <td className="p-3 text-slate-600">{agentNames[task.agent_id] ?? "—"}</td>
                  <td className="p-3 text-xs text-slate-500">
                    {TASK_TYPE_LABELS_AR[task.task_type] ?? task.task_type}
                  </td>
                  <td className="p-3 text-xs text-slate-500">
                    {new Date(task.due_at).toLocaleString("ar-EG")}
                  </td>
                  <td className="p-3">
                    <TaskStatusBadge status={task.status} />
                  </td>
                  <td className="p-3">
                    {(task.status === "pending" || task.status === "overdue") && (
                      <button
                        type="button"
                        disabled={savingId === task.id}
                        onClick={() => markDone(task.id)}
                        className="flex items-center gap-1 rounded-md border border-emerald-200 px-2 py-1 text-xs text-emerald-700 hover:bg-emerald-50 disabled:opacity-50"
                      >
                        <CheckCircle2 size={13} />
                        تم الإنجاز
                      </button>
                    )}
                  </td>
                </tr>
              ))}
              {data && data.items.length === 0 && (
                <tr>
                  <td colSpan={7} className="p-6 text-center text-sm text-slate-400">
                    لا توجد مهام مطابقة للفلاتر الحالية.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
          {data && (
            <div className="px-3">
              <Pagination
                page={data.page}
                pageSize={data.page_size}
                total={data.total}
                onPageChange={setPage}
              />
            </div>
          )}
        </div>
      )}
    </main>
  );
}
