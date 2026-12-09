import { useEffect, useRef } from "react";
import type { MouseEventHandler } from "react";

interface SanitizerCapableElement extends HTMLDivElement {
  setHTML(html: string): void;
}

type DOMPurifyModule = typeof import("dompurify");
let domPurifyPromise: Promise<DOMPurifyModule["default"]> | null = null;

function loadDOMPurify(): Promise<DOMPurifyModule["default"]> {
  domPurifyPromise ??= import("dompurify").then((mod) => mod.default);
  return domPurifyPromise;
}

function hasNativeSetHTML(el: HTMLDivElement): el is SanitizerCapableElement {
  return (
    "setHTML" in Element.prototype &&
    typeof (el as Partial<SanitizerCapableElement>).setHTML === "function"
  );
}

function markExternalLinks(container: HTMLElement): void {
  const links = container.querySelectorAll("a");
  links.forEach((link) => {
    if (link.hostname && link.hostname !== window.location.hostname) {
      link.setAttribute("target", "_blank");
      link.setAttribute("rel", "noopener noreferrer");
    }
  });
}

interface SafeHtmlProps {
  html: string;
  className?: string;
  onClick?: MouseEventHandler<HTMLDivElement>;
  openExternalLinksInNewTab?: boolean;
}

export const SafeHtml = ({
  html,
  className,
  onClick,
  openExternalLinksInNewTab = false,
}: SafeHtmlProps) => {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    let cancelled = false;

    const renderSanitized = async () => {
      if (hasNativeSetHTML(el)) {
        el.setHTML(html);
      } else {
        const DOMPurify = await loadDOMPurify();
        if (cancelled) return;
        el.innerHTML = DOMPurify.sanitize(html, {
          FORBID_TAGS: ["script", "style", "iframe", "object", "embed", "form"],
        });
      }

      if (!cancelled && openExternalLinksInNewTab) {
        markExternalLinks(el);
      }
    };

    void renderSanitized();
    return () => {
      cancelled = true;
    };
  }, [html, openExternalLinksInNewTab]);

  return <div ref={containerRef} className={className} onClick={onClick} />;
};
