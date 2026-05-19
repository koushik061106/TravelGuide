import { useState, useRef, useEffect } from "react";
import ReactMarkdown from "react-markdown";
import "./App.css";

const API_URL = "http://127.0.0.1:8000/chat";

const TypingIndicator = () => (
  <div className="message ai-message typing-bubble">
    <div className="avatar ai-avatar">🌏</div>
    <div className="bubble">
      <span className="dot" />
      <span className="dot" />
      <span className="dot" />
    </div>
  </div>
);

export default function App() {
  const [messages, setMessages] = useState([
    {
      role: "ai",
      text: "Hey! I'm **TravelGuide** 🏔️ — your AI group-trip planner for India.\n\nAsk me about destinations, itineraries, permits, weather, or how to split costs with your squad!",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const sendMessage = async () => {
    const text = input.trim();
    if (!text || loading) return;

    // Append user message immediately
    setMessages((prev) => [...prev, { role: "user", text }]);
    setInput("");
    setLoading(true);

    try {
      const res = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });

      if (!res.ok) throw new Error(`Server error: ${res.status}`);
      const data = await res.json();

      // Backend returns { response: "..." }  (adjust key if needed)
      const reply = data.response ?? data.reply ?? data.message ?? JSON.stringify(data);
      setMessages((prev) => [...prev, { role: "ai", text: reply }]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "ai",
          text: `⚠️ **Error:** ${err.message}\n\nMake sure the backend is running on \`http://127.0.0.1:8000\`.`,
        },
      ]);
    } finally {
      setLoading(false);
      inputRef.current?.focus();
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div className="app">
      {/* ── Header ── */}
      <header className="header">
        <div className="header-logo">🌏</div>
        <div className="header-text">
          <h1>TravelGuide</h1>
          <span className="header-sub">AI Group Trip Planner · India</span>
        </div>
        <div className="header-status">
          <span className="status-dot" />
          Online
        </div>
      </header>

      {/* ── Chat window ── */}
      <main className="chat-window">
        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`message ${msg.role === "user" ? "user-message" : "ai-message"}`}
          >
            {msg.role === "ai" && <div className="avatar ai-avatar">🌏</div>}
            <div className="bubble">
              <ReactMarkdown
                components={{
                  // Open links in a new tab
                  a: ({ node, ...props }) => (
                    <a {...props} target="_blank" rel="noopener noreferrer" />
                  ),
                }}
              >
                {msg.text}
              </ReactMarkdown>
            </div>
            {msg.role === "user" && <div className="avatar user-avatar">🧳</div>}
          </div>
        ))}

        {loading && <TypingIndicator />}
        <div ref={bottomRef} />
      </main>

      {/* ── Input bar ── */}
      <footer className="input-bar">
        <textarea
          ref={inputRef}
          className="chat-input"
          placeholder="Ask about destinations, hotels, transport, itineraries…"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          rows={1}
          disabled={loading}
        />
        <button
          className={`send-btn ${loading ? "sending" : ""}`}
          onClick={sendMessage}
          disabled={loading || !input.trim()}
          aria-label="Send message"
        >
          {loading ? (
            <span className="spinner" />
          ) : (
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.2}>
              <line x1="22" y1="2" x2="11" y2="13" />
              <polygon points="22 2 15 22 11 13 2 9 22 2" />
            </svg>
          )}
        </button>
      </footer>
    </div>
  );
}
