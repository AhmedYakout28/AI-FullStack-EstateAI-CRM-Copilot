"""توليد وكلاء مبيعات وهميين بالكامل لفريق الديمو."""

from __future__ import annotations

import random
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.models.agent import Agent
from app.seed.ids import demo_email, demo_phone, demo_public_id
from app.seed.name_pools import FAMILY_NAMES, FEMALE_FIRST_NAMES, MALE_FIRST_NAMES


def generate_agents(db: Session, rng: random.Random, count: int) -> list[Agent]:
    agents: list[Agent] = []
    today = date.today()

    for i in range(1, count + 1):
        is_male = rng.random() < 0.55
        first = rng.choice(MALE_FIRST_NAMES if is_male else FEMALE_FIRST_NAMES)
        family = rng.choice(FAMILY_NAMES)

        agent = Agent(
            full_name=f"{first} {family}",
            email=demo_email(first, i),
            phone=demo_phone(1000 + i),
            hire_date=today - timedelta(days=rng.randint(30, 6 * 365)),
            # نسبة صغيرة غير نشطين، عشان الديمو يعكس فريق حقيقي فيه دوران
            is_active=rng.random() > 0.08,
            is_demo=True,
            demo_public_id=demo_public_id("AGENT", i),
        )
        db.add(agent)
        agents.append(agent)

    db.flush()
    return agents
