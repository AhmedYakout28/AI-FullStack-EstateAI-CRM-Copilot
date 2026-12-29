export const LEAD_STATUS_LABELS_AR: Record<string, string> = {
  new: "جديد",
  contacted: "تم التواصل",
  qualified: "مؤهّل",
  viewing: "معاينة",
  negotiation: "تفاوض",
  reservation: "حجز",
  closed_won: "مغلق - ناجح",
  closed_lost: "مغلق - خاسر",
};

export const LEAD_TEMPERATURE_LABELS_AR: Record<string, string> = {
  hot: "ساخن",
  warm: "دافئ",
  cold: "بارد",
};

export const LEAD_SOURCE_LABELS_AR: Record<string, string> = {
  website: "الموقع الإلكتروني",
  facebook: "فيسبوك",
  instagram: "إنستجرام",
  referral: "توصية",
  walk_in: "زيارة مباشرة",
  phone_inquiry: "اتصال هاتفي",
  property_portal: "موقع عقارات",
};

export const PROPERTY_TYPE_LABELS_AR: Record<string, string> = {
  apartment: "شقة",
  duplex: "دوبلكس",
  penthouse: "بنتهاوس",
  studio: "استوديو",
  villa: "فيلا",
  townhouse: "تاون هاوس",
};

export const FINISHING_STATUS_LABELS_AR: Record<string, string> = {
  super_lux: "سوبر لوكس",
  lux: "لوكس",
  semi_finished: "نصف تشطيب",
  core_and_shell: "على الطوب الأحمر",
  needs_renovation: "يحتاج تجديد",
};

export const PROPERTY_AVAILABILITY_LABELS_AR: Record<string, string> = {
  available: "متاح",
  under_negotiation: "تحت التفاوض",
  reserved: "محجوز",
  sold: "مباع",
};

export const SELLER_TYPE_LABELS_AR: Record<string, string> = {
  owner: "مالك",
  agent: "وكيل",
  developer_resale: "إعادة بيع من مطوّر",
};

export const TASK_STATUS_LABELS_AR: Record<string, string> = {
  pending: "قيد الانتظار",
  done: "منجزة",
  overdue: "متأخرة",
  cancelled: "ملغاة",
};

export const TASK_TYPE_LABELS_AR: Record<string, string> = {
  follow_up_call: "مكالمة متابعة",
  send_message: "إرسال رسالة",
  schedule_viewing: "جدولة معاينة",
  send_proposal: "إرسال عرض",
  other: "أخرى",
};

export const CHANNEL_LABELS_AR: Record<string, string> = {
  whatsapp: "واتساب",
  phone: "هاتف",
  email: "إيميل",
};

export const MESSAGE_SENDER_LABELS_AR: Record<string, string> = {
  client: "العميل",
  agent: "الوكيل",
  ai_copilot: "مساعد الذكاء الاصطناعي",
};





export const ACTIVITY_TYPE_LABELS_AR: Record<string, string> = {
  call: "مكالمة",
  message: "رسالة",
  email: "إيميل",
  meeting: "اجتماع",
  viewing_scheduled: "جدولة معاينة",
  note: "ملاحظة",
  status_change: "تغيير حالة",
  objection: "اعتراض",
  requirement_change: "تغيير متطلبات",
};

export function formatEgp(value: number): string {
  return new Intl.NumberFormat("ar-EG", { maximumFractionDigits: 0 }).format(value) + " ج.م";
}

export function formatEgpCompact(value: number): string {
  if (value >= 1_000_000) return `${(value / 1_000_000).toFixed(1)} م.ج`;
  if (value >= 1_000) return `${Math.round(value / 1_000)} ألف`;
  return String(value);
}


export function formatRelativeArabic(isoDate: string): string {
  const date = new Date(isoDate);
  const diffMs = Date.now() - date.getTime();
  const diffMinutes = Math.round(diffMs / 60000);

  if (diffMinutes < 1) return "الآن";
  if (diffMinutes < 60) return `منذ ${diffMinutes} دقيقة`;
  const diffHours = Math.round(diffMinutes / 60);
  if (diffHours < 24) return `منذ ${diffHours} ساعة`;
  const diffDays = Math.round(diffHours / 24);
  return `منذ ${diffDays} يوم`;
}
