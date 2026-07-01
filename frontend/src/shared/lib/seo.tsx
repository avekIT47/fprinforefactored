import React, { useEffect } from 'react';

const SITE_NAME = 'ФПР — Федерация пауэрлифтинга России';

interface PageMeta {
  title: string;
  description?: string;
  canonicalPath?: string;
  ogImage?: string;
  noindex?: boolean;
}

function setMetaTag(attr: 'name' | 'property', key: string, content: string | null): void {
  let el = document.head.querySelector<HTMLMetaElement>(`meta[${attr}="${key}"]`);
  if (content === null) {
    el?.remove();
    return;
  }
  if (!el) {
    el = document.createElement('meta');
    el.setAttribute(attr, key);
    document.head.appendChild(el);
  }
  el.setAttribute('content', content);
}

function setCanonical(href: string | null): void {
  let el = document.head.querySelector<HTMLLinkElement>('link[rel="canonical"]');
  if (href === null) {
    el?.remove();
    return;
  }
  if (!el) {
    el = document.createElement('link');
    el.setAttribute('rel', 'canonical');
    document.head.appendChild(el);
  }
  el.setAttribute('href', href);
}

/** Управляет title/description/canonical/OpenGraph текущей страницы. */
export function usePageMeta(meta: PageMeta): void {
  useEffect(() => {
    const fullTitle = meta.title.includes('ФПР') ? meta.title : `${meta.title} | ФПР`;
    document.title = fullTitle;
    setMetaTag('name', 'description', meta.description ?? null);
    setMetaTag('property', 'og:title', fullTitle);
    setMetaTag('property', 'og:description', meta.description ?? null);
    setMetaTag('property', 'og:type', 'website');
    setMetaTag('property', 'og:site_name', SITE_NAME);
    setMetaTag('name', 'robots', meta.noindex ? 'noindex, nofollow' : null);
    if (meta.ogImage) setMetaTag('property', 'og:image', meta.ogImage);
    const origin = window.location.origin;
    const canonical = meta.canonicalPath ? `${origin}${meta.canonicalPath}` : null;
    setCanonical(canonical);
    if (canonical) setMetaTag('property', 'og:url', canonical);
  }, [meta.title, meta.description, meta.canonicalPath, meta.ogImage, meta.noindex]);
}

/** Вставляет JSON-LD structured data в head на время жизни компонента. */
export const JsonLd: React.FC<{ data: Record<string, unknown> }> = ({ data }) => {
  const json = JSON.stringify(data);
  useEffect(() => {
    const script = document.createElement('script');
    script.type = 'application/ld+json';
    script.text = json;
    document.head.appendChild(script);
    return () => {
      script.remove();
    };
  }, [json]);
  return null;
};
