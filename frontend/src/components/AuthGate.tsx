"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { apiGet } from "@/lib/api";
import { clearAccessToken } from "@/lib/auth";
import type { User } from "@/types/auth";

export default function AuthGate({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [ready, setReady] = useState(pathname === "/login");

  useEffect(() => {
    if (pathname === "/login") { setReady(true); return; }
    apiGet<User>("/api/auth/me")
      .then(() => setReady(true))
      .catch(() => { clearAccessToken(); router.replace("/login"); });
  }, [pathname, router]);

  if (!ready) return <div className="min-h-screen grid place-items-center text-slate-500">جارٍ التحقق من الجلسة…</div>;
  return <>{children}</>;
}
