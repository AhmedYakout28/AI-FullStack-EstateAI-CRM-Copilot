"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { apiFetch } from "@/lib/api";

export default function RegisterPage() {
  const router = useRouter();
  const [organizationName, setOrganizationName] = useState("");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault(); setLoading(true); setError("");
    try {
      await apiFetch("/api/auth/register", { method: "POST", body: JSON.stringify({ organization_name: organizationName, full_name: fullName, email, password }) });
      router.replace("/dashboard");
    } catch (err) { setError(err instanceof Error ? err.message : "تعذر إنشاء الحساب"); }
    finally { setLoading(false); }
  }

  return (
    <main className="min-h-screen grid place-items-center bg-slate-950 p-6">
      <form onSubmit={submit} className="w-full max-w-md rounded-2xl bg-white p-8 shadow-2xl" dir="rtl">
        <p className="text-sm font-semibold text-indigo-600">EstateAI</p>
        <h1 className="mt-2 text-2xl font-bold text-slate-900">إنشاء حساب الشركة</h1>
        <p className="mt-2 mb-6 text-sm text-slate-500">أنشئ مساحة العمل وأول حساب مدير للشركة.</p>
        <label className="block text-sm font-medium text-slate-700">اسم الشركة</label>
        <input value={organizationName} onChange={e => setOrganizationName(e.target.value)} required minLength={2} maxLength={160} className="mt-2 mb-4 w-full rounded-lg border p-3" />
        <label className="block text-sm font-medium text-slate-700">اسم المدير</label>
        <input value={fullName} onChange={e => setFullName(e.target.value)} required minLength={2} maxLength={120} className="mt-2 mb-4 w-full rounded-lg border p-3" />
        <label className="block text-sm font-medium text-slate-700">البريد الإلكتروني</label>
        <input value={email} onChange={e => setEmail(e.target.value)} type="email" required className="mt-2 mb-4 w-full rounded-lg border p-3" />
        <label className="block text-sm font-medium text-slate-700">كلمة المرور</label>
        <input value={password} onChange={e => setPassword(e.target.value)} type="password" required minLength={8} maxLength={128} className="mt-2 mb-5 w-full rounded-lg border p-3" />
        {error && <div className="mb-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</div>}
        <button disabled={loading} className="w-full rounded-lg bg-slate-900 p-3 font-semibold text-white disabled:opacity-50">{loading ? "جارٍ إنشاء الحساب…" : "إنشاء الحساب"}</button>
        <p className="mt-5 text-center text-sm text-slate-500">لديك حساب؟ <Link href="/login" className="font-semibold text-indigo-600">تسجيل الدخول</Link></p>
      </form>
    </main>
  );
}
