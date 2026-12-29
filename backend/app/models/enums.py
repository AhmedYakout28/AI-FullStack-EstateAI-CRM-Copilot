"""
Enums مشتركة عبر النماذج. مُعرَّفة مرة واحدة لتفادي التكرار (matches PROJECT SCOPE:
Alexandria / resale / residential only).
"""

import enum


class PropertyType(str, enum.Enum):
    APARTMENT = "apartment"
    DUPLEX = "duplex"
    PENTHOUSE = "penthouse"
    STUDIO = "studio"
    VILLA = "villa"
    TOWNHOUSE = "townhouse"


class FinishingStatus(str, enum.Enum):
    SUPER_LUX = "super_lux"
    LUX = "lux"
    SEMI_FINISHED = "semi_finished"
    CORE_AND_SHELL = "core_and_shell"
    NEEDS_RENOVATION = "needs_renovation"


class SellerType(str, enum.Enum):
    OWNER = "owner"
    AGENT = "agent"
    DEVELOPER_RESALE = "developer_resale"  # وحدة معاد بيعها كانت أصلًا من مطوّر


class PropertyAvailability(str, enum.Enum):
    AVAILABLE = "available"
    UNDER_NEGOTIATION = "under_negotiation"
    RESERVED = "reserved"
    SOLD = "sold"


class LeadStatus(str, enum.Enum):
    NEW = "new"
    CONTACTED = "contacted"
    QUALIFIED = "qualified"
    VIEWING = "viewing"
    NEGOTIATION = "negotiation"
    RESERVATION = "reservation"
    CLOSED_WON = "closed_won"
    CLOSED_LOST = "closed_lost"


class LeadTemperature(str, enum.Enum):
    HOT = "hot"
    WARM = "warm"
    COLD = "cold"


class LeadSource(str, enum.Enum):
    WEBSITE = "website"
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    REFERRAL = "referral"
    WALK_IN = "walk_in"
    PHONE_INQUIRY = "phone_inquiry"
    PROPERTY_PORTAL = "property_portal"


class PurchasePurpose(str, enum.Enum):
    LIVING = "living"
    INVESTMENT = "investment"


class ActivityType(str, enum.Enum):
    CALL = "call"
    MESSAGE = "message"
    EMAIL = "email"
    MEETING = "meeting"
    VIEWING_SCHEDULED = "viewing_scheduled"
    NOTE = "note"
    STATUS_CHANGE = "status_change"
    OBJECTION = "objection"
    REQUIREMENT_CHANGE = "requirement_change"


class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    DONE = "done"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"


class TaskType(str, enum.Enum):
    FOLLOW_UP_CALL = "follow_up_call"
    SEND_MESSAGE = "send_message"
    SCHEDULE_VIEWING = "schedule_viewing"
    SEND_PROPOSAL = "send_proposal"
    OTHER = "other"


class ViewingStatus(str, enum.Enum):
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"


class DealStage(str, enum.Enum):
    NEGOTIATION = "negotiation"
    RESERVATION = "reservation"
    CONTRACT = "contract"
    CLOSED_WON = "closed_won"
    CLOSED_LOST = "closed_lost"


class MessageSender(str, enum.Enum):
    AGENT = "agent"
    CLIENT = "client"
    AI_COPILOT = "ai_copilot"
