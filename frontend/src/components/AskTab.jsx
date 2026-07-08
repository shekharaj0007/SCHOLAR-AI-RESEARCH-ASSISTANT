import { useState, useRef, useEffect } from "react";
import { Send, Bot, User, MessageCircle } from "lucide-react";
import { askQuestion } from "../api";

const SUGGESTIONS = [
  "What is the main research problem?",
  "What baseline methods do they compare against?",
  "What are the key limitations?",
  "Summarize the experimental setup.",
];

export default function AskTab({ paperId }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const logRef = useRef(null);
  const textareaRef = useRef(null);

  useEffect(() => {
    if (logRef.current) {
      logRef.current.scrollTop = logRef.current.scrollHeight;
    }
  }, [messages, loading]);

  useEffect(() => {
    setMessages([]);
    setInput("");
  }, [paperId]);

  const autoResize = () => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 120)}px`;
  };

  const send = async (text) => {
    const question = (text ?? input).trim();
    if (!question || loading) return;
    const nextMessages = [...messages, { role: "user", content: question }];
    setMessages(nextMessages);
    setInput("");
    if (textareaRef.current) textareaRef.current.style.height = "auto";
    setLoading(true);
    try {
      const { answer } = await askQuestion(paperId, question, messages);
      setMessages([...nextMessages, { role: "assistant", content: answer }]);
    } catch (e) {
      setMessages([
        ...nextMessages,
        {
          role: "assistant",
          content:
            "Something went wrong — " +
            (e.response?.data?.detail || e.message),
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  };

  return (
    <div className="ask-panel">
      {messages.length === 0 && (
        <div className="suggested-prompts">
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              className="prompt-chip"
              onClick={() => send(s)}
              disabled={loading}
            >
              {s}
            </button>
          ))}
        </div>
      )}

      <div className="chat-log" ref={logRef}>
        {messages.length === 0 && (
          <div className="chat-empty">
            <div className="chat-empty-icon">
              <MessageCircle size={22} />
            </div>
            <p>
              Ask anything about this paper — methodology, results, or
              comparisons. Answers are grounded in the actual text.
            </p>
          </div>
        )}

        {messages.map((m, i) => (
          <div className={`chat-message ${m.role}`} key={i}>
            <div className={`chat-avatar ${m.role}`}>
              {m.role === "user" ? <User size={16} /> : <Bot size={16} />}
            </div>
            <div className={`chat-bubble ${m.role}`}>{m.content}</div>
          </div>
        ))}

        {loading && (
          <div className="chat-message assistant">
            <div className="chat-avatar assistant">
              <Bot size={16} />
            </div>
            <div className="chat-bubble assistant">
              <span className="spinner" style={{ width: 14, height: 14 }} />
              {" "}Thinking…
            </div>
          </div>
        )}
      </div>

      <div className="ask-input-row">
        <div className="ask-input-wrap">
          <textarea
            ref={textareaRef}
            placeholder="Ask about methodology, results, baselines…"
            value={input}
            rows={1}
            onChange={(e) => {
              setInput(e.target.value);
              autoResize();
            }}
            onKeyDown={handleKeyDown}
            disabled={loading}
          />
        </div>
        <button
          className="btn-send"
          onClick={() => send()}
          disabled={loading || !input.trim()}
          title="Send (Enter)"
        >
          <Send size={18} />
        </button>
      </div>
    </div>
  );
}
