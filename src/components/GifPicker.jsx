import { useEffect, useState } from "react";

function GifPicker({ onPick }) {
  const [q, setQ] = useState("");
  const [items, setItems] = useState([]);
  const [status, setStatus] = useState("loading"); // loading | ready | error

  useEffect(() => {
    const controller = new AbortController();
    setStatus("loading");

    const t = setTimeout(async () => {
      try {
        const res = await fetch(`/api/gifs/?q=${encodeURIComponent(q.trim())}`, {
          credentials: "same-origin",
          signal: controller.signal
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        setItems(Array.isArray(data) ? data : []);
        setStatus("ready");
      } catch (err) {
        if (err.name === "AbortError") return; // a newer search replaced this one
        setItems([]);
        setStatus("error");
      }
    }, 350);

    return () => {
      clearTimeout(t);
      controller.abort(); // cancel an in-flight request so stale results can't overwrite newer ones
    };
  }, [q]);

  return (
    <div className="fc-gif">
      <input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder="Search GIFs..."
      />
      <div className="fc-gif__grid">
        {items.map((g) => (
          <button type="button" key={g.id} onClick={() => onPick(g.url)}>
            <img src={g.preview} alt="" loading="lazy" />
          </button>
        ))}
        {status === "loading" && items.length === 0 && <small>Loading...</small>}
        {status === "ready" && items.length === 0 && <small>No GIFs found.</small>}
        {status === "error" && <small>Couldn't load GIFs (check GIPHY_API_KEY).</small>}
      </div>
      <small>Powered by GIPHY</small>
    </div>
  );
}

export default GifPicker;