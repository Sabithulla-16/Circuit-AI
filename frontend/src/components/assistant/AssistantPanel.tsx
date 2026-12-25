import React, { useEffect, useMemo, useRef, useState } from "react";
import { Send, Bot, Sparkles, PanelRightClose } from "lucide-react";
import type { AssistantMessage, HardwareProjectSpec } from "@/types";
import { Button, Input } from "@/components/ui/primitives";
import { MarkdownView } from "@/components/ui/MarkdownView";

function buildInitialSuggestions(hps?: HardwareProjectSpec): string[] {
  if (!hps) {
    return ["Explain this circuit", "List all pin connections"];
  }
  const ids = new Set(hps.components.map((c) => c.component_id));
  const items: string[] = [`Explain ${hps.project.name} in a table`];

  if (["warning", "error", "critical"].includes(hps.validation.status)) {
    items.push("How do I fix the validation warnings?");
  }
  if (!ids.has("oled_ssd1306_i2c") && !ids.has("lcd_16x2_i2c")) {
    items.push("Add an OLED display");
  }
  if (!ids.has("buzzer_active_5v")) {
    items.push("Add a buzzer");
  }
  if (!ids.has("push_button")) {
    items.push("Add manual button");
  }
  if (ids.has("ldr_gl5528")) {
    items.push("How do I calibrate the LDR threshold?");
  } else if (ids.has("soil_moisture_module")) {
    items.push("How do I calibrate the soil moisture sensor?");
  } else if (ids.has("dht22") || ids.has("dht11")) {
    items.push("Explain the DHT sensor and display pins");
  } else if (ids.has("hc_sr04")) {
    items.push("Explain HC-SR04 TRIG/ECHO timing");
  }
  return items.slice(0, 4);
}

function buildFollowUpSuggestions(lastAssistantText: string, hps?: HardwareProjectSpec): string[] {
  const lower = lastAssistantText.toLowerCase();
  const ids = new Set((hps?.components || []).map((c) => c.component_id));
  const followups: string[] = [];

  if (lower.includes("oled") || lower.includes("i2c") || lower.includes("lcd")) {
    followups.push("Show the exact I2C wiring in a table");
  }
  if (lower.includes("power") || lower.includes("ma") || lower.includes("supply")) {
    followups.push("How should I power this safely?");
  }
  if (lower.includes("threshold") || lower.includes("calibrate") || lower.includes("analog")) {
    followups.push("Show firmware lines to tune the threshold");
  }
  if (!ids.has("buzzer_active_5v") && !lower.includes("buzzer")) {
    followups.push("Add a buzzer alert");
  }
  if (!ids.has("push_button") && !lower.includes("button")) {
    followups.push("Add manual override button");
  }
  if (hps && hps.project.board !== "arduino_mega_2560") {
    followups.push("Switch to Arduino Mega");
  }
  followups.push("Summarize the full pinout as a table");
  return Array.from(new Set(followups)).slice(0, 3);
}

interface Props {
  messages: AssistantMessage[];
  hps?: HardwareProjectSpec;
  onSend: (text: string) => Promise<void>;
  sending: boolean;
  onClose?: () => void;
}

export const AssistantPanel: React.FC<Props> = ({ messages, hps, onSend, sending, onClose }) => {
  const [input, setInput] = useState("");
  const endRef = useRef<HTMLDivElement | null>(null);

  const hasConversation = messages.length > 0;
  const initialSuggestions = useMemo(() => buildInitialSuggestions(hps), [hps]);
  const lastAssistant = useMemo(
    () => [...messages].reverse().find((m) => m.role === "assistant"),
    [messages]
  );
  const followUpSuggestions = useMemo(
    () => (lastAssistant ? buildFollowUpSuggestions(lastAssistant.content, hps) : []),
    [lastAssistant, hps]
  );

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, sending]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || sending) return;
    setInput("");
    await onSend(trimmed);
  };

  return (
    <div className="flex flex-col h-full min-h-0 border-l border-border-subtle bg-bg-surface">
      <div className="flex items-center justify-between gap-2 border-b border-border-subtle bg-bg-elevated px-3.5 py-2.5 shrink-0">
        <div className="flex items-center gap-2 min-w-0">
          <Bot className="h-4 w-4 text-accent-primary shrink-0" />
          <span className="text-xs font-semibold text-text-primary truncate">Engineering Assistant</span>
        </div>
        {onClose && (
          <button
            onClick={onClose}
            title="Hide AI panel"
            className="rounded p-1 text-text-muted hover:text-text-primary hover:bg-bg-hover transition-colors"
          >
            <PanelRightClose className="h-3.5 w-3.5" />
          </button>
        )}
      </div>

      <div className="flex-1 min-h-0 overflow-y-auto overscroll-contain p-3.5 space-y-3">
        {/* Initial suggestions appear ONLY before the first message */}
        {!hasConversation && (
          <div className="space-y-3">
            <p className="text-xs text-text-secondary leading-relaxed">
              Ask about pin choices, electrical limits, or request circuit edits. Revisions update the canonical HPS and regenerate artifacts.
            </p>
            <div className="flex flex-wrap gap-1.5">
              {initialSuggestions.map((s) => (
                <button
                  key={s}
                  onClick={() => onSend(s)}
                  disabled={sending}
                  className="inline-flex items-center gap-1 rounded border border-border-strong bg-bg-elevated px-2.5 py-1.5 text-[11px] text-text-secondary hover:text-text-primary hover:border-accent-primary transition-colors text-left"
                >
                  <Sparkles className="h-3 w-3 text-accent-primary shrink-0" />
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m) => (
          <div
            key={m.id}
            className={`rounded-md border px-3 py-2.5 text-xs ${
              m.role === "user"
                ? "border-accent-primary/40 bg-accent-soft text-text-primary ml-5"
                : "border-border-subtle bg-bg-elevated text-text-secondary"
            }`}
          >
            {m.role === "assistant" ? (
              <MarkdownView content={m.content} compact />
            ) : (
              <div className="whitespace-pre-wrap leading-relaxed">{m.content}</div>
            )}
            {m.new_version_number && (
              <div className="mt-2 pt-2 border-t border-border-subtle font-mono text-[10px] text-status-pass">
                Created revision v{m.new_version_number}
              </div>
            )}
            {m.provider && m.role === "assistant" && (
              <div className="mt-2 pt-1.5 border-t border-border-subtle/60 font-mono text-[10px] text-text-muted">
                {m.provider}
                {m.model ? ` / ${m.model}` : ""}
              </div>
            )}
          </div>
        ))}

        {/* Contextual follow-up chips generated after assistant replies */}
        {hasConversation && !sending && followUpSuggestions.length > 0 && (
          <div className="space-y-1.5 pt-1">
            <span className="text-[10.5px] font-medium text-text-muted">Follow-ups</span>
            <div className="flex flex-wrap gap-1.5">
              {followUpSuggestions.map((s) => (
                <button
                  key={s}
                  onClick={() => onSend(s)}
                  className="inline-flex items-center gap-1 rounded border border-border-subtle bg-bg-base px-2 py-1 text-[10.5px] text-text-secondary hover:text-text-primary hover:border-accent-primary transition-colors text-left"
                >
                  <Sparkles className="h-2.5 w-2.5 text-accent-primary shrink-0" />
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {sending && (
          <div className="rounded-md border border-border-subtle bg-bg-elevated px-3 py-2 text-xs text-text-muted">
            Generating response...
          </div>
        )}
        <div ref={endRef} />
      </div>

      <form onSubmit={handleSubmit} className="border-t border-border-subtle p-3 flex gap-2 shrink-0 bg-bg-surface">
        <Input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask or request a circuit edit..."
          className="h-8 text-xs"
        />
        <Button type="submit" size="sm" disabled={sending || !input.trim()}>
          <Send className="h-3.5 w-3.5" />
        </Button>
      </form>
    </div>
  );
};
