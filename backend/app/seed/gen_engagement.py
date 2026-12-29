"""
توليد سجل مبيعات واقعي ومترابط: Lead -> Activities -> Tasks -> Viewings -> Deals.
كل شيء هنا مبني على مطابقة حتمية (property_matching.py) — مفيش عقار يتربط
بعميل بشكل عشوائي بالكامل، لكن حسب تفضيلاته فعلاً.
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models.agent import Agent
from app.models.deal import Deal
from app.models.enums import (
    ActivityType,
    DealStage,
    LeadStatus,
    TaskStatus,
    TaskType,
    ViewingStatus,
)
from app.models.lead import Lead, LeadActivity
from app.models.property import Property
from app.models.task import Task
from app.models.viewing import Viewing
from app.services.property_matching import match_properties

# ترتيب مراحل الـ pipeline لتحديد "لحد فين وصل العميل"
_STAGE_ORDER = [
    LeadStatus.NEW,
    LeadStatus.CONTACTED,
    LeadStatus.QUALIFIED,
    LeadStatus.VIEWING,
    LeadStatus.NEGOTIATION,
    LeadStatus.RESERVATION,
    LeadStatus.CLOSED_WON,
]

_LOST_REASONS = [
    "السعر أعلى من ميزانية العميل",
    "العميل غيّر الحي المفضّل بعد المعاينة",
    "قرر العميل تأجيل الشراء",
    "اشترى العميل من مصدر تاني",
    "لم يتم الرد بعد عدة محاولات تواصل",
]


def _stage_index(status: LeadStatus) -> int:
    if status == LeadStatus.CLOSED_LOST:
        return 4  # نعتبره وصل غالبًا لمرحلة تفاوض قبل ما يخسر
    return _STAGE_ORDER.index(status) if status in _STAGE_ORDER else 0


def _spread_times(start: datetime, end: datetime, n: int, rng: random.Random) -> list[datetime]:
    if n <= 0:
        return []
    end = max(end, start + timedelta(hours=1))
    span = (end - start).total_seconds()
    times = []
    for i in range(n):
        frac = (i + 1) / (n + 1)
        jitter = rng.uniform(-0.05, 0.05)
        t = start + timedelta(seconds=span * max(0.0, min(1.0, frac + jitter)))
        times.append(min(t, end))
    return sorted(times)


def generate_activities_and_tasks(
    db: Session,
    rng: random.Random,
    leads: list[Lead],
    properties: list[Property],
    agents: list[Agent],
    now: datetime,
) -> tuple[list[LeadActivity], list[Task], dict[int, Property | None]]:
    activities: list[LeadActivity] = []
    tasks: list[Task] = []
    matched_property_by_lead: dict[int, Property | None] = {}

    for lead in leads:
        status = LeadStatus(lead.status)
        stage = _stage_index(status)
        agent_id = lead.assigned_agent_id or rng.choice(agents).id

        matches = match_properties(lead, properties, limit=3, require_available=False)
        top_property = matches[0].property if matches else None
        matched_property_by_lead[lead.id] = top_property

        kinds: list[ActivityType] = []
        if stage >= 1:
            kinds.append(ActivityType.CALL)
            kinds.append(ActivityType.MESSAGE)
        if stage >= 1 and rng.random() < 0.7:
            kinds.append(ActivityType.MESSAGE)
        if stage >= 1 and rng.random() < 0.4:
            kinds.append(ActivityType.NOTE)
        if stage >= 2:
            kinds.append(ActivityType.STATUS_CHANGE)
            kinds.append(ActivityType.CALL)
        if stage >= 2 and rng.random() < 0.3:
            kinds.append(ActivityType.REQUIREMENT_CHANGE)
        if stage >= 3:
            kinds.append(ActivityType.VIEWING_SCHEDULED)
            kinds.append(ActivityType.MESSAGE)
        if stage >= 3 and rng.random() < 0.5:
            kinds.append(ActivityType.NOTE)
        if stage >= 4 and rng.random() < 0.55:
            kinds.append(ActivityType.OBJECTION)
        if stage >= 4:
            kinds.append(ActivityType.MEETING)
            kinds.append(ActivityType.CALL)
        if status == LeadStatus.CLOSED_LOST:
            kinds.append(ActivityType.OBJECTION)
            kinds.append(ActivityType.STATUS_CHANGE)
        if status == LeadStatus.CLOSED_WON:
            kinds.append(ActivityType.STATUS_CHANGE)
            kinds.append(ActivityType.MEETING)

        window_end = min(lead.last_contact_at or now, now)
        times = _spread_times(lead.created_at, window_end, len(kinds), rng)

        for kind, occurred_at in zip(kinds, times, strict=False):
            activities.append(
                LeadActivity(
                    lead_id=lead.id,
                    agent_id=agent_id,
                    property_id=(
                        top_property.id
                        if kind in (ActivityType.VIEWING_SCHEDULED, ActivityType.OBJECTION)
                        and top_property
                        else None
                    ),
                    activity_type=kind.value,
                    summary=_activity_summary(kind, lead, top_property),
                    occurred_at=occurred_at,
                    is_demo=True,
                )
            )

        # --- Tasks ---
        if status in (LeadStatus.CLOSED_WON, LeadStatus.CLOSED_LOST):
            done_due = lead.created_at + timedelta(days=rng.randint(2, 20))
            tasks.append(
                Task(
                    lead_id=lead.id,
                    agent_id=agent_id,
                    task_type=TaskType.FOLLOW_UP_CALL.value,
                    title=f"متابعة العميل {lead.name}",
                    description="مكالمة متابعة سابقة قبل إغلاق الصفقة.",
                    due_at=done_due,
                    status=TaskStatus.DONE.value,
                    completed_at=done_due + timedelta(hours=rng.randint(1, 20)),
                    is_demo=True,
                )
            )
        else:
            due_at = lead.next_follow_up_at or (now + timedelta(days=rng.randint(1, 7)))
            task_type = _task_type_for_stage(stage)
            status_value = TaskStatus.OVERDUE if due_at < now else TaskStatus.PENDING
            tasks.append(
                Task(
                    lead_id=lead.id,
                    agent_id=agent_id,
                    task_type=task_type.value,
                    title=_task_title(task_type, lead),
                    description=f"متابعة العميل {lead.name} — الحالة الحالية: {status.value}.",
                    due_at=due_at,
                    status=status_value.value,
                    completed_at=None,
                    is_demo=True,
                )
            )
            # مهام تاريخية إضافية منجزة حسب مدى تقدّم العميل في الرحلة
            if stage >= 1 and rng.random() < 0.85:
                past_due = lead.created_at + timedelta(days=rng.randint(1, 10))
                tasks.append(
                    Task(
                        lead_id=lead.id,
                        agent_id=agent_id,
                        task_type=TaskType.FOLLOW_UP_CALL.value,
                        title=f"أول تواصل مع {lead.name}",
                        description="مكالمة أو رسالة أولى للتعارف على احتياجات العميل.",
                        due_at=past_due,
                        status=TaskStatus.DONE.value,
                        completed_at=past_due + timedelta(hours=rng.randint(1, 12)),
                        is_demo=True,
                    )
                )
            if stage >= 0 and rng.random() < 0.85:
                early_due = lead.created_at + timedelta(hours=rng.randint(2, 48))
                tasks.append(
                    Task(
                        lead_id=lead.id,
                        agent_id=agent_id,
                        task_type=TaskType.SEND_MESSAGE.value,
                        title=f"إرسال رسالة ترحيبية إلى {lead.name}",
                        description="أول تواصل نصي بعد استلام الاهتمام من مصدر العميل (source).",
                        due_at=early_due,
                        status=TaskStatus.DONE.value,
                        completed_at=early_due + timedelta(hours=rng.randint(1, 6)),
                        is_demo=True,
                    )
                )
            if stage >= 3 and rng.random() < 0.6:
                mid_due = lead.created_at + timedelta(days=rng.randint(11, 25))
                tasks.append(
                    Task(
                        lead_id=lead.id,
                        agent_id=agent_id,
                        task_type=TaskType.SCHEDULE_VIEWING.value,
                        title=f"تنسيق معاينة عقار مع {lead.name}",
                        description="جدولة/تأكيد موعد معاينة عقار يطابق تفضيلات العميل.",
                        due_at=mid_due,
                        status=TaskStatus.DONE.value,
                        completed_at=mid_due + timedelta(hours=rng.randint(1, 24)),
                        is_demo=True,
                    )
                )

    db.add_all(activities)
    db.add_all(tasks)
    db.flush()
    return activities, tasks, matched_property_by_lead


def generate_viewings_and_deals(
    db: Session,
    rng: random.Random,
    leads: list[Lead],
    properties: list[Property],
    matched_property_by_lead: dict[int, Property | None],
    now: datetime,
) -> tuple[list[Viewing], list[Deal]]:
    viewings: list[Viewing] = []
    deals: list[Deal] = []
    properties_by_id = {p.id: p for p in properties}

    for lead in leads:
        status = LeadStatus(lead.status)
        stage = _stage_index(status)
        top_property = matched_property_by_lead.get(lead.id)
        agent_id = lead.assigned_agent_id
        if agent_id is None or top_property is None:
            continue

        # عملاء وصلوا لمرحلة المعاينة أو أبعد بيبقى عندهم معاينة واحدة على الأقل
        if stage >= 3 or (stage == 2 and rng.random() < 0.15):
            n_viewings = 1 + (1 if stage >= 4 and rng.random() < 0.4 else 0)
            candidates = match_properties(
                lead, properties, limit=n_viewings, require_available=False
            )
            for j, m in enumerate(candidates):
                scheduled_at = lead.created_at + timedelta(days=rng.randint(3, 30) + j * 5)
                scheduled_at = min(scheduled_at, now)
                if status == LeadStatus.CLOSED_LOST:
                    v_status = rng.choice([ViewingStatus.COMPLETED, ViewingStatus.NO_SHOW])
                elif stage >= 4:
                    v_status = ViewingStatus.COMPLETED
                else:
                    v_status = rng.choice(
                        [ViewingStatus.COMPLETED, ViewingStatus.SCHEDULED, ViewingStatus.CANCELLED]
                    )
                viewings.append(
                    Viewing(
                        lead_id=lead.id,
                        property_id=m.property.id,
                        agent_id=agent_id,
                        scheduled_at=scheduled_at,
                        status=v_status.value,
                        feedback=_viewing_feedback(v_status, m.property),
                        is_demo=True,
                    )
                )

        # --- Deals: فقط للعملاء في تفاوض/حجز/مغلقين ---
        if stage >= 4:
            prop = properties_by_id.get(top_property.id, top_property)
            if status == LeadStatus.CLOSED_WON:
                deal_stage = DealStage.CLOSED_WON
                agreed_price = int(prop.price_egp * rng.uniform(0.93, 1.0))
                commission = int(agreed_price * float(prop.commission_percent) / 100)
                closed_at = min(lead.updated_at + timedelta(days=rng.randint(1, 15)), now)
                lost_reason = None
            elif status == LeadStatus.CLOSED_LOST:
                if rng.random() < 0.5:
                    continue  # مش كل عميل خسران وصل لمرحلة صفقة فعلية
                deal_stage = DealStage.CLOSED_LOST
                agreed_price = None
                commission = None
                closed_at = min(lead.updated_at + timedelta(days=rng.randint(1, 15)), now)
                lost_reason = rng.choice(_LOST_REASONS)
            elif status == LeadStatus.RESERVATION:
                deal_stage = DealStage.RESERVATION
                agreed_price = int(prop.price_egp * rng.uniform(0.95, 1.0))
                commission = None
                closed_at = None
                lost_reason = None
            else:  # NEGOTIATION
                deal_stage = DealStage.NEGOTIATION
                agreed_price = None
                commission = None
                closed_at = None
                lost_reason = None

            deals.append(
                Deal(
                    lead_id=lead.id,
                    property_id=prop.id,
                    agent_id=agent_id,
                    stage=deal_stage.value,
                    agreed_price_egp=agreed_price,
                    commission_egp=commission,
                    lost_reason=lost_reason,
                    is_demo=True,
                    closed_at=closed_at,
                )
            )

    db.add_all(viewings)
    db.add_all(deals)
    db.flush()
    return viewings, deals


def _activity_summary(kind: ActivityType, lead: Lead, prop: Property | None) -> str:
    prop_bit = f" بخصوص {prop.title}" if prop else ""
    return {
        ActivityType.CALL: f"مكالمة هاتفية مع {lead.name} لمناقشة احتياجاته{prop_bit}.",
        ActivityType.MESSAGE: f"رسالة واتساب/SMS متابعة مع {lead.name}.",
        ActivityType.EMAIL: f"إيميل متابعة مع {lead.name}.",
        ActivityType.MEETING: f"اجتماع/مكالمة تفاوض مع {lead.name}{prop_bit}.",
        ActivityType.VIEWING_SCHEDULED: f"تم جدولة معاينة عقار{prop_bit} مع {lead.name}.",
        ActivityType.NOTE: f"ملاحظة على ملف {lead.name}.",
        ActivityType.STATUS_CHANGE: f"تغيّرت حالة العميل {lead.name} إلى {lead.status}.",
        ActivityType.OBJECTION: f"أبدى {lead.name} اعتراضًا (غالبًا على السعر){prop_bit}.",
        ActivityType.REQUIREMENT_CHANGE: f"غيّر {lead.name} بعض متطلباته (ميزانية/موقع/مساحة).",
    }[kind]


def _task_type_for_stage(stage: int) -> TaskType:
    if stage <= 1:
        return TaskType.FOLLOW_UP_CALL
    if stage == 2:
        return TaskType.SEND_MESSAGE
    if stage == 3:
        return TaskType.SCHEDULE_VIEWING
    return TaskType.SEND_PROPOSAL


def _task_title(task_type: TaskType, lead: Lead) -> str:
    return {
        TaskType.FOLLOW_UP_CALL: f"اتصال متابعة مع {lead.name}",
        TaskType.SEND_MESSAGE: f"إرسال رسالة متابعة إلى {lead.name}",
        TaskType.SCHEDULE_VIEWING: f"تحديد موعد معاينة عقار مع {lead.name}",
        TaskType.SEND_PROPOSAL: f"إرسال عرض/تفاصيل تفاوض إلى {lead.name}",
        TaskType.OTHER: f"متابعة عامة مع {lead.name}",
    }[task_type]


def _viewing_feedback(status: ViewingStatus, prop: Property) -> str:
    if status == ViewingStatus.COMPLETED:
        return f"تمت المعاينة — العميل شاف {prop.title} وأبدى اهتمامًا بمستوى متفاوت."
    if status == ViewingStatus.NO_SHOW:
        return "العميل لم يحضر الموعد ولم يتم إعادة الجدولة."
    if status == ViewingStatus.CANCELLED:
        return "تم إلغاء الموعد من العميل."
    return ""
