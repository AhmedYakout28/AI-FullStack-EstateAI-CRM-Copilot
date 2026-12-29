# EstateAI — Alexandria Resale CRM (Demo)

> **الحالة: كل الـ 10 مراحل مكتملة ✅** — 66 اختبار backend كلهم ناجحين، الفرونت اند
> بيعمل build نظيف على كل الـ 12 صفحة، `tsc --noEmit` نظيف، lint نظيف (ruff + black).
> راجع `README.md` في جذر المشروع للـ quick start الكامل والتوثيق المعماري.

## النطاق المتفق عليه لهذه النسخة (Scope)
- الإسكندرية فقط، عقارات **إعادة بيع (Resale)** سكنية فقط.
- العملة: EGP.
- اللغة: عربي + إنجليزي (i18n جاهز، الواجهة تبدأ بالعربي RTL).
- مزوّد الذكاء الاصطناعي: **OpenRouter** فقط، الموديل الافتراضي `openrouter/free` قابل للتهيئة عبر `OPENROUTER_MODEL`.
- بيانات العرض التوضيحي (Demo Data) بالكامل مولّدة صناعيًا ومعلَّمة داخليًا كـ `is_demo = true`.

## الستاك
- Frontend: Next.js 14 (App Router) + TypeScript + Tailwind + shadcn/ui
- Backend: FastAPI + SQLAlchemy + Pydantic v2
- DB: PostgreSQL (+ pgvector لاحقًا في مرحلة RAG)
- AI: OpenRouter (REST) عبر طبقة تجريد `LLMProvider`
- Docker Compose لتشغيل الثلاثة مع بعض محليًا

## المراحل (Phases) — نسخة مختصرة ومركّزة
1. **الأساس**: هيكلة المستودع + docker-compose + الإعدادات ✅ منفّذة ومُختبَرة
2. **قاعدة البيانات**: 12 جدول + علاقات + Alembic migrations ✅ منفّذة ومُختبَرة على Postgres حقيقي
3. **مولّد البيانات الصناعية + فحص الجودة** ✅ منفّذة ومُختبَرة فعليًا: أمر `python -m app.seed`
   حتمي واحد يبني 500 عقار / 200 عميل (10 شخصيات) / 22 وكيل / 1236 نشاط / 511 مهمة / 125
   معاينة / 62 صفقة / 156 محادثة + تقرير جودة بيانات تلقائي. تضمّنت أيضًا تقييم عملاء حتمي
   (`lead_scoring.py`)، مطابقة عقار↔عميل حتمية (`property_matching.py`)، وطبقة تجريد
   OpenRouter (`ai/provider.py`) بدون أي استدعاء فعلي بعد.
4. **CRM APIs**: leads, properties, pipeline, tasks (CRUD + فلاتر) ✅ منفّذة ومُختبَرة
   (32 اختبار pytest، اختبار يدوي كامل بالـ curl على بيانات حقيقية)
5. **Dashboard** (Next.js) ✅ **منفّذة ومُختبَرة** — `GET /api/dashboard/summary` (كروت
   إحصائية + توزيعات + leaderboard + آخر أنشطة، 6 اختبارات جديدة، الإجمالي 38 اختبار)
   + صفحة Dashboard فعلية (كروت، Pipeline funnel chart، توزيع حسب المنطقة، توزيع
   الميزانيات، جدول أفضل الوكلاء، آخر الأنشطة) — `tsc --noEmit` و `next build` ناجحين.
   **صفحة Leads فعلية** أيضًا: جدول بفلاتر (حالة/حرارة/بحث/متابعات متأخرة) + ترقيم صفحات
   + badges للحالة والحرارة، متصلة ببيانات حقيقية من `/api/leads` و `/api/agents`.
   **صفحة Properties فعلية**: شبكة كروت عقارات بفلاتر (منطقة/نوع/حالة توفر/إطلالة بحر/بحث)
   + ترقيم صفحات، متصلة بـ `/api/properties` و `/api/locations`.
   **صفحة Pipeline فعلية**: لوحة kanban بـ 8 أعمدة (مراحل الـ pipeline)، كل عمود بيعرض
   عدد العملاء + قيمة الصفقات المتفق عليها (من `/api/pipeline`) وأول 8 عملاء (من
   `/api/leads?status=...`) مع مؤشر "+N عميل آخر".
   **صفحة Tasks فعلية**: جدول مهام بفلاتر (حالة/نوع/متأخرة فقط) + أسماء العميل والوكيل
   + زر "تم الإنجاز" فعلي (PATCH `/api/tasks/{id}`) بيحدّث الحالة و completed_at مباشرة.
   **Conversations (Backend + Frontend كاملين)**: أضفنا `GET /api/conversations` (بحث
   بالاسم + فلترة بـ lead_id/agent_id + معاينة آخر رسالة) و `GET /api/conversations/{id}`
   (تفاصيل + كل الرسائل)، مع 4 اختبارات جديدة (الإجمالي 42 اختبار). صفحة فعلية بتصميم
   قائمة/محادثة (زي واتساب): قائمة قابلة للبحث على اليمين، وفقاعات رسائل ملوّنة حسب
   المرسل (عميل/وكيل/AI Copilot) على الشمال.
6. **كل صفحات الـ CRM الأساسية مكتملة** ✅ — Dashboard, Leads, Properties, Pipeline,
   Tasks, Conversations كلها شغّالة على بيانات حقيقية من الـ backend.
7. **AI Copilot** ✅ **منفّذة ومُختبَرة** — `POST /api/copilot/query` بتدفّق حتمي كامل
   بالظبط زي المواصفة: Intent Detection (`app/ai/intent.py`، قواعد/regex، بدون LLM) →
   Tool Selection → تنفيذ واحدة من 10 أدوات حقيقية (`app/ai/tools.py`:
   search_properties, get_property, search_leads, get_lead, get_hot_leads,
   get_overdue_followups, get_client_requirements, match_properties_to_client,
   get_sales_pipeline, get_agent_performance) → PostgreSQL → Structured Result →
   شرح نصي اختياري من OpenRouter (`app/ai/copilot.py`). كل استعلام بيتسجّل في
   `ai_interactions` للتدقيق. يعمل بأمان حتى بدون `OPENROUTER_API_KEY` (يرجّع
   النتائج الخام + رسالة واضحة بدل ما يفشل الطلب) — 12 اختبار يغطّي الـ intent
   detection والـ endpoint وعدم اختلاق بيانات (كل عقار في الرد اتأكد إنه موجود
   فعليًا في قاعدة البيانات بنفس السعر). صفحة `/ai-copilot`: واجهة شات بأسئلة
   مقترحة جاهزة، بتعرض الأداة المستخدمة ووقت الاستجابة وحالة تفعيل الذكاء الاصطناعي.
8. **Demo Mode UI + السيناريوهات الجاهزة** ✅ **منفّذة ومُختبَرة بالكامل** —
   `/api/demo/status` (حالة البيانات + عدد كل جدول + is_empty)، `/api/demo/generate`
   (يبني بيانات جديدة، بيرفض بـ 409 لو فيه بيانات بالفعل)، `/api/demo/regenerate`
   (مسح + إعادة بناء كاملة بنفس الـ DEMO_SEED — حتمي 100%)، `/api/demo/reset`
   (مسح فقط بدون إعادة بناء). **كل الـ 8 سيناريوهات من المواصفة الأصلية** منفّذة في
   `app/services/scenarios.py` وبتترجع بيانات حقيقية 100% من قاعدة البيانات (صفر
   ذكاء اصطناعي، صفر بيانات مختلقة): عملاء ساخنون النهاردة، عملاء عايزين 3 غرف في
   سموحة تحت 5 مليون، متابعات متأخرة، عملاء رفضوا بسبب السعر، عملاء عاينوا وما
   تفاوضوش، أفضل توصيات لعميل معيّن، الأقرب للتحويل، أفضل الوكلاء بمعدل التحويل.
   صفحة `/settings` فعلية: كروت حالة البيانات + أزرار Generate/Regenerate/Reset
   (بتأكيد قبل المسح) + لوحة تشغيل السيناريوهات مع عرض النتيجة الخام.
   19 اختبار جديد (demo mode + scenarios + analytics، الإجمالي 66 اختبار).
9. **Analytics إضافية** ✅ **منفّذة ومُختبَرة** — `GET /api/analytics/breakdown`
   (توزيع مصادر العملاء، توزيع أنواع الأنشطة، توزيع نطاقات أسعار العقارات) + صفحة
   `/analytics` فعلية بثلاث رسوم بيانية.
10. **اختبارات + توثيق نهائي (README, ENV, API docs)** — **التالي والأخير**

> ملاحظة: طبقة RAG على المستندات (بروشورات إلخ) والمصادقة الكاملة (Supabase Auth) ستُبنى في مرحلة تالية بعد استقرار الجوهر (Core CRM + AI Copilot)، حسب الأولوية اللي حددتها (الإسكندرية resale + OpenRouter free + بيانات وهمية).

## متغيرات البيئة المطلوبة
```
DATABASE_URL=postgresql+psycopg://estateai:estateai@db:5432/estateai
OPENROUTER_API_KEY=your_key_here
OPENROUTER_MODEL=openrouter/free
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
DEMO_SEED=42
NEXT_PUBLIC_API_URL=http://localhost:8000
ENVIRONMENT=development
```

## قاعدة أساسية غير قابلة للتفاوض
- كل بيانات العرض التوضيحي عليها `is_demo=true` + بادئة IDs واضحة (`DEMO-...`).
- لا أرقام هواتف حقيقية الشكل — نمط ثابت واضح أنه وهمي (مثال: `+20-DEMO-0001`).
- لا إيميلات حقيقية — نمط `demo.<name><n>@example.com`.
- الذكاء الاصطناعي لا يخترع نتائج DB أبدًا؛ الفلترة والمطابقة والتقييم حتمية (SQL/كود)، والـ LLM يشرح فقط.
