import { useEffect, useState } from "react";
import { SLUGS } from "../data/clubSlugs";

const dateLabel = (iso) =>
  iso
    ? new Date(iso).toLocaleDateString("en-IN", {
        timeZone: "Asia/Kolkata",
        day: "numeric",
        month: "short",
        year: "numeric"
      })
    : "";

// Everything published for a club in the last 30 days, newest first (at least
// one, however old). Shaped like the old card updates.
// Returns null until loaded, or when there are none / the call fails.
export default function useClubUpdates(title) {
  const slug = SLUGS[title];
  const [items, setItems] = useState(null);

  useEffect(() => {
    if (!slug) return undefined;
    let alive = true;
    fetch(`/api/clubs/${slug}/updates/?days=30&keep_latest=1`, { credentials: "same-origin" })
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((d) => {
        if (!alive) return;
        const rows = (d.results || []).map((u) => ({
          id: `u${u.id}`,
          text: u.title,
          time: dateLabel(u.date)
        }));
        setItems(rows.length ? rows : null);
      })
      .catch(() => alive && setItems(null));
    return () => {
      alive = false;
    };
  }, [slug]);

  return items;
}
