"""
مولّدات معرّفات/بيانات اتصال آمنة للديمو فقط.

القاعدة (من docs/PLAN.md): كل بيانات الديمو لازم تبقى واضحة إنها مش حقيقية —
IDs ببادئة DEMO-، أرقام هاتف بنمط +20-DEMO-xxxx (مش رقم مصري حقيقي محتمل)،
وإيميلات بنمط demo.<name><n>@example.com فقط.
"""

from app.seed.name_pools import FIRST_NAME_TRANSLITERATION


def demo_public_id(prefix: str, index: int) -> str:
    """مثال: demo_public_id('PROP', 7) -> 'DEMO-PROP-0007'."""
    return f"DEMO-{prefix}-{index:04d}"


def demo_phone(index: int) -> str:
    """نمط ثابت واضح أنه وهمي — لا يمكن أن يتطابق مع رقم مصري حقيقي."""
    return f"+20-DEMO-{index:04d}"


def demo_email(first_name_ar: str, index: int) -> str:
    """demo.<transliterated-first-name><index>@example.com — دومين example.com فقط."""
    slug = FIRST_NAME_TRANSLITERATION.get(first_name_ar, "person")
    return f"demo.{slug}{index}@example.com"
