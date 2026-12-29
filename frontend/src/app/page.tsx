import Link from "next/link";

const features = [
  ["CRM", "Leads, properties, tasks, deals and conversations in one workspace."],
  ["AI Copilot", "Grounded answers from deterministic CRM tools instead of free-form database guessing."],
  ["RAG Knowledge", "Organization-scoped knowledge search with source citations."],
  ["Analytics", "Deterministic sales and pipeline metrics your team can trust."],
];

export default function Home() {
  return (
    <main className="min-h-screen bg-slate-950 text-white">
      <section className="mx-auto max-w-6xl px-6 py-20 lg:py-28">
        <div className="max-w-3xl">
          <p className="mb-5 text-sm font-bold uppercase tracking-[0.2em] text-sky-300">EstateAI</p>
          <h1 className="text-4xl font-black leading-tight sm:text-6xl">
            The operating system for modern real-estate sales teams.
          </h1>
          <p className="mt-6 max-w-2xl text-lg leading-8 text-slate-300">
            A multi-tenant CRM for resale teams, combining lead management, inventory,
            pipeline analytics, grounded AI assistance and organization-scoped knowledge.
          </p>
          <div className="mt-9 flex flex-wrap gap-3">
            <Link href="/login" className="rounded-xl bg-white px-5 py-3 font-bold text-slate-950 hover:bg-slate-100">
              Sign in
            </Link>
            <Link href="/dashboard" className="rounded-xl border border-slate-700 px-5 py-3 font-bold text-white hover:bg-slate-900">
              Open workspace
            </Link>
          </div>
        </div>

        <div className="mt-20 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {features.map(([title, description]) => (
            <article key={title} className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
              <h2 className="font-bold">{title}</h2>
              <p className="mt-2 text-sm leading-6 text-slate-400">{description}</p>
            </article>
          ))}
        </div>
      </section>
    </main>
  );
}
