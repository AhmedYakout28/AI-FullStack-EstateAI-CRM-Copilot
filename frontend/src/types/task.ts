export type TaskStatusValue = "pending" | "done" | "overdue" | "cancelled";

export type TaskTypeValue =
  | "follow_up_call"
  | "send_message"
  | "schedule_viewing"
  | "send_proposal"
  | "other";

export interface Task {
  id: number;
  lead_id: number;
  agent_id: number;
  task_type: TaskTypeValue;
  title: string;
  description: string;
  due_at: string;
  status: TaskStatusValue;
  completed_at: string | null;
  is_demo: boolean;
  created_at: string;
}
