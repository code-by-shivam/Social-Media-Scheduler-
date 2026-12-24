import { useEffect } from "react";

function upsertMetaTag(attributeName, attributeValue, content) {
  if (typeof document === "undefined" || !content) return;
  let tag = document.head.querySelector(`meta[${attributeName}="${attributeValue}"]`);
  if (!tag) {
    tag = document.createElement("meta");
    tag.setAttribute(attributeName, attributeValue);
    document.head.appendChild(tag);
  }
  tag.setAttribute("content", content);
}

export function useDocumentMeta({ title, description, ogTitle, ogDescription, robots = "index, follow" }) {
  useEffect(() => {
    if (typeof document === "undefined") return;
    if (title) {
      document.title = title;
    }
    if (description) {
      upsertMetaTag("name", "description", description);
    }
    upsertMetaTag("property", "og:type", "website");
    upsertMetaTag("property", "og:title", ogTitle || title);
    upsertMetaTag("property", "og:description", ogDescription || description);
    upsertMetaTag("name", "robots", robots);
  }, [title, description, ogTitle, ogDescription, robots]);
}
