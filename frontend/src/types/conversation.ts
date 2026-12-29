export type MessageSenderValue = "client" | "agent" | "ai_copilot";

export interface ConversationMessage {
  id: number;
  sender: MessageSenderValue;
  content: string;
  sent_at: string;
}

export interface ConversationSummary {
  id: number;
  lead_id: number;
  lead_name: string;
  agent_id: number | null;
  agent_name: string | null;
  channel: string;
  message_count: number;
  last_message_at: string;
  last_message_preview: string;
  created_at: string;
}

export interface ConversationDetail {
  id: number;
  lead_id: number;
  lead_name: string;
  lead_phone: string;
  agent_id: number | null;
  agent_name: string | null;
  channel: string;
  created_at: string;
  messages: ConversationMessage[];
}
