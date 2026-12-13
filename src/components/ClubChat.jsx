 import { useCallback, useEffect, useRef, useState } from "react";

  function getCookie(name) {
    const row = document.cookie.split("; ").find((r) => r.startsWith(name + "="));
    return row ? decodeURIComponent(row.split("=")[1]) : "";
  }

  function ClubChat({ slug }) {
    const [visibility, setVisibility] = useState("public");
    const [messages, setMessages] = useState([]);
    const [error, setError] = useState("");
    const [text, setText] = useState("");
    const [me, setMe] = useState({ authenticated: false, clubs: [] });
    const listRef = useRef(null);

    useEffect(() => {
      fetch("/api/csrf/", { credentials: "same-origin" }).catch(() => {});
      fetch("/api/me/", { credentials: "same-origin" })
        .then((r) => r.json())
        .then(setMe)
        .catch(() => {});
    }, []);

    const load = useCallback(async () => {
      try {
        const res = await fetch(`/api/clubs/${slug}/chat/${visibility}/`, {
          credentials: "same-origin"
        });
        if (res.status === 401 || res.status === 403) {
          setMessages([]);
          setError(
            res.status === 401
              ? "Log in to view the private chat."
              : "This chat is for club members only."
          );
          return;
        }
        if (!res.ok) throw new Error();
        setMessages(await res.json());
        setError("");
      } catch {
        setError("Could not load chat.");
      }
    }, [slug, visibility]);

    useEffect(() => {
      setMessages([]);
      load();
      const timer = setInterval(load, 5000);
      return () => clearInterval(timer);
    }, [load]);

    useEffect(() => {
      if (listRef.current) listRef.current.scrollTop = listRef.current.scrollHeight;
    }, [messages.length]);

    const send = async (e) => {
      e.preventDefault();
      if (!text.trim()) return;
      const res = await fetch(`/api/clubs/${slug}/chat/${visibility}/`, {
        method: "POST",
        credentials: "same-origin",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": getCookie("csrftoken")
        },
        body: JSON.stringify({ text })
      });
      if (res.ok) {
        setText("");
        load();
      } else if (res.status === 401 || res.status === 403) {
        setError("Log in to send messages.");
      } else {
        setError("Message could not be sent.");
      }
    };

    return (
      <div className="fc-chat">
        <div className="fc-chat__tabs">
          <button
            type="button"
            className={visibility === "public" ? "is-on" : ""}
            onClick={() => setVisibility("public")}
          >
            Public
          </button>
          <button
            type="button"
            className={visibility === "private" ? "is-on" : ""}
            onClick={() => setVisibility("private")}
          >
            Private (members)
          </button>
        </div>

        <div className="fc-chat__list" ref={listRef}>
          {error && <p className="fc-chat__note">{error}</p>}
          {!error && messages.length === 0 && (
            <p className="fc-chat__note">No messages yet.</p>
          )}
          {messages.map((m) => (
            <div key={m.id} className="fc-msg">
              <strong>{m.sender}</strong>
              <span>{new Date(m.timestamp * 1000).toLocaleString()}</span>
              <p>{m.content}</p>
            </div>
          ))}
        </div>

        {me.authenticated ? (
          <form className="fc-ask" onSubmit={send}>
            <input
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder={`Message ${visibility} chat...`}
              maxLength={1000}
            />
            <button type="submit" aria-label="Send">➤</button>
          </form>
        ) : (
          <p className="fc-chat__note">
            <a href="/admin/login/?next=/" style={{ color: "#9fd4ff" }}>Log in</a> to chat.
          </p>
        )}
      </div>
    );
  }

  export default ClubChat;