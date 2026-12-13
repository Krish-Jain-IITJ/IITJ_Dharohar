import ReactMarkdown, { defaultUrlTransform } from "react-markdown";
import remarkGfm from "remark-gfm";
import { emojify } from "node-emoji";

const IMG_URL = /^https?:\/\/\S+\.(?:gif|png|jpe?g|webp)(?:\?\S*)?$/i;
const GIF_HOST = /^https?:\/\/(?:media\d*\.giphy\.com|i\.giphy\.com|media\.tenor\.com)\/\S+$/i;
const UPLOADED_IMG = /\.(?:png|jpe?g|gif|webp)$/i;

// a line that is only an image or GIF link becomes an inline image
// (lines inside ``` code fences are left untouched)
function prepare(text) {
  let inFence = false;

  return text
    .split("\n")
    .map((line) => {
      const t = line.trim();

      if (t.startsWith("```")) {
        inFence = !inFence;
        return line;
      }
      if (inFence) return line;

      if (IMG_URL.test(t) || GIF_HOST.test(t)) return `![](${t})`;
      return emojify(line);
    })
    .join("\n");
}

// pull plain text out of react-markdown children (for alt text)
function childrenToText(children) {
  if (typeof children === "string") return children;
  if (Array.isArray(children)) return children.map(childrenToText).join("");
  return "";
}

// true when href is one of our proxied upload links that points to an image
function isUploadedImage(href) {
  if (!href || !href.includes("/file/?path=")) return false;
  try {
    const path = decodeURIComponent(href.split("path=")[1] || "");
    return UPLOADED_IMG.test(path.split("?")[0]);
  } catch {
    return false; // malformed % sequence
  }
}

function MessageBody({ text, slug, visibility }) {
  const fileBase = `/api/clubs/${slug}/chat/${visibility}/file/`;

  const transformUrl = (url) => {
    if (url.startsWith("/user_uploads/")) {
      return `${fileBase}?path=${encodeURIComponent(url)}`;
    }
    return defaultUrlTransform(url);
  };

  return (
    <div className="fc-msg__body">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        urlTransform={transformUrl}
        components={{
          img: ({ src, alt }) => (
            <img className="fc-msg__img" src={src} alt={alt || ""} loading="lazy" />
          ),
          a: ({ href, children }) => {
            if (isUploadedImage(href)) {
              return (
                <a href={href} target="_blank" rel="noreferrer">
                  <img
                    className="fc-msg__img"
                    src={href}
                    alt={childrenToText(children)}
                    loading="lazy"
                  />
                </a>
              );
            }
            return (
              <a href={href} target="_blank" rel="noreferrer">
                {children}
              </a>
            );
          }
        }}
      >
        {prepare(text || "")}
      </ReactMarkdown>
    </div>
  );
}

export default MessageBody;