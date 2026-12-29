"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { login } from "@/lib/auth";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault(); setLoading(true); setError("");
    try { await login(email, password); router.replace("/dashboard"); }
    catch (err) { setError(err instanceof Error ? err.message : "تعذر تسجيل الدخول"); }
    finally { setLoading(false); }
  }

  return (
    <main className="min-h-screen grid place-items-center bg-slate-950 p-6">
      <form onSubmit={submit} className="w-full max-w-md rounded-2xl bg-white p-8 shadow-2xl" dir="rtl">
        <div className="mb-8">
          <p className="text-sm font-semibold text-indigo-600">EstateAI</p>
          <h1 className="mt-2 text-2xl font-bold text-slate-900">تسجيل الدخول</h1>
          <p className="mt-2 text-sm text-slate-500">CRM عقاري — الإسكندرية Resale</p>
        </div>
        <label className="block text-sm font-medium text-slate-700">البريد الإلكتروني</label>
        <input value={email} onChange={e => setEmail(e.target.value)} type="email" required className="mt-2 mb-5 w-full rounded-lg border p-3" />
        <label className="block text-sm font-medium text-slate-700">كلمة المرور</label>
        <input value={password} onChange={e => setPassword(e.target.value)} type="password" required className="mt-2 mb-5 w-full rounded-lg border p-3" />
        {error && <div className="mb-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</div>}
        <button disabled={loading} className="w-full rounded-lg bg-slate-900 p-3 font-semibold text-white disabled:opacity-50">
          {loading ? "جارٍ الدخول…" : "دخول"}
        </button>
        <p className="mt-5 text-center text-sm text-slate-500">شركة جديدة؟ <Link href="/register" className="font-semibold text-indigo-600">إنشاء حساب الشركة</Link></p>
      </form>
    </main>
  );
}
