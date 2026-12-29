import clsx from "clsx";
import { Bot } from "lucide-react";
import { ConversationMessage } from "@/types/conversation";

export default function MessageBubble({ message }: { message: ConversationMessage }) {
  const isAgent = message.sender === "agent";
  const isAi = message.sender === "ai_copilot";

  return (
    <div className={clsx("flex", isAgent || isAi ? "justify-start" : "justify-end")}>
      <div
        className={clsx(
          "max-w-[75%] rounded-2xl px-3.5 py-2 text-sm",
          isAi
            ? "bg-purple-50 text-purple-800 ring-1 ring-purple-200"
            : isAgent
              ? "bg-slate-100 text-slate-700"
              : "bg-blue-600 text-white"
        )}
      >
        {isAi && (
          <div className="mb-1 flex items-center gap-1 text-xs font-medium text-purple-500">
            <Bot size={12} />
            AI Copilot
          </div>
        )}
        <p>{message.content}</p>
        <p
          className={clsx(
            "ltr-inline mt-1 text-left text-[10px]",
            isAgent || isAi ? "text-slate-400" : "text-blue-100"
          )}
        >
          {new Date(message.sent_at).toLocaleTimeString("ar-EG", {
            hour: "2-digit",
            minute: "2-digit",
          })}
        </p>
      </div>
    </div>
  );
}
