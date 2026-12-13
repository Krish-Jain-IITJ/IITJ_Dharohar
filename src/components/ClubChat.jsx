import { useCallback, useEffect, useRef, useState } from "react";
import MessageBody from "./MessageBody";
import GifPicker from "./GifPicker";

function getCookie(name) {
  const row = document.cookie.split("; ").find((r) => r.startsWith(name + "="));
  // slice (not split) so values that contain "=" are kept intact
  return row ? decodeURIComponent(row.slice(name.length + 1)) : "";
}

function ClubChat({ slug }) {
  const [visibility, setVisibility] = useState("public");
  const [messages, setMessages] = useState([]);
  const [error, setError] = useState("");
  const [text, setText] = useState("");
  const [showGif, setShowGif] = useState(false);
  const [sending, setSending] = useState(false);
  const [me, setMe] = useState({ authenticated: false, clubs: [] });
  const listRef = useRef(null);
  const fileRef = useRef(null);
  const requestId = useRef(0); // lets us ignore responses from outdated requests

  useEffect(() => {
    fetch("/api/csrf/", { credentials: "same-origin" }).catch(() => {});
    fetch("/api/me/", { credentials: "same-origin" })
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then(setMe)
      .catch(() => {});
  }, []);

  const load = useCallback(async () => {
    const id = ++requestId.current;
    try {
      const res = await fetch(`/api/clubs/${slug}/chat/${visibility}/`, {
        credentials: "same-origin"
      });
      if (id !== requestId.current) return; // tab/club changed or unmounted meanwhile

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
      const data = await res.json();
      if (id !== requestId.current) return;
      setMessages(data);
      setError("");
    } catch {
      if (id !== requestId.current) return;
      setError("Could not load chat.");
    }
  }, [slug, visibility]);

  useEffect(() => {
    setMessages([]);
    setError("");
    load();
    const timer = setInterval(load, 5000);
    return () => {
      clearInterval(timer);
      requestId.current++; // invalidate any in-flight request
    };
  }, [load]);

  useEffect(() => {
    if (listRef.current) listRef.current.scrollTop = listRef.current.scrollHeight;
  }, [messages.length]);

  const send = async (e) => {
    e.preventDefault();
    if (!text.trim() || sending) return;
    setSending(true);
    try {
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
        setShowGif(false);
        setError("");
        load();
      } else if (res.status === 401 || res.status === 403) {
        setError("Log in to send messages.");
      } else {
        setError("Message could not be sent.");
      }
    } catch {
      setError("Message could not be sent.");
    } finally {
      setSending(false);
    }
  };

  const onFile = async (e) => {
    const file = e.target.files && e.target.files[0];
    e.target.value = "";
    if (!file) return;
    if (file.size > 10 * 1024 * 1024) {
      setError("File too large (max 10 MB).");
      return;
    }
    const form = new FormData();
    form.append("file", file);
    try {
      const res = await fetch(`/api/clubs/${slug}/chat/${visibility}/upload/`, {
        method: "POST",
        credentials: "same-origin",
        headers: { "X-CSRFToken": getCookie("csrftoken") },
        body: form
      });
      if (!res.ok) {
        setError("Upload failed.");
        return;
      }
      const { markdown } = await res.json();
      setError("");
      setText((t) => (t ? t + "\n" : "") + markdown);
    } catch {
      setError("Upload failed.");
    }
  };

  const addGif = (url) => {
    setText((t) => (t ? t + "\n" : "") + url);
    setShowGif(false);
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
            <MessageBody text={m.content} slug={slug} visibility={visibility} />
          </div>
        ))}
      </div>

      {showGif && <GifPicker onPick={addGif} />}

      {me.authenticated ? (
        <form className="fc-ask" onSubmit={send}>
          <button
            type="button"
            className="fc-iconbtn"
            title="Attach a file"
            onClick={() => fileRef.current && fileRef.current.click()}
          >
            📎
          </button>
          <input type="file" hidden ref={fileRef} onChange={onFile} />
          <button
            type="button"
            className="fc-iconbtn"
            title="Add a GIF"
            onClick={() => setShowGif((v) => !v)}
          >
            GIF
          </button>
          <input
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder={`Message ${visibility} chat... (Markdown, :emoji: supported)`}
            maxLength={2000}
          />
          <button type="submit" aria-label="Send" disabled={sending}>
            ➤
          </button>
        </form>
      ) : (
        <p className="fc-chat__note">
          <a href="/admin/login/?next=/" style={{ color: "#9fd4ff" }}>
            Log in
          </a>{" "}
          to chat.
        </p>
      )}
    </div>
  );
}

export default ClubChat;