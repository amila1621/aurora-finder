import React from 'react';
import { Link } from 'react-router-dom';
import Footer from './Footer';

// Shared shell for the long-form, indexable pages (/northern-lights, /how-it-works): one <h1>,
// a visible breadcrumb that mirrors the BreadcrumbList JSON-LD, and semantic <article>/<section>s.

export function ContentPage({ icon: Icon, eyebrow, title, intro, breadcrumb, children }) {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-purple-950 to-slate-950 px-4 py-10">
      <article className="max-w-3xl mx-auto space-y-8">
        <nav aria-label="Breadcrumb" className="text-xs text-gray-500">
          <Link to="/" className="hover:text-gray-300">
            Aurora Finder
          </Link>
          <span className="mx-2">/</span>
          <span className="text-gray-400">{breadcrumb}</span>
        </nav>

        <header className="text-center space-y-3">
          {eyebrow && (
            <p className="flex items-center justify-center gap-2 text-xs font-semibold uppercase tracking-widest text-emerald-300">
              {Icon && <Icon className="w-4 h-4" aria-hidden="true" />}
              {eyebrow}
            </p>
          )}
          <h1 className="text-3xl md:text-4xl font-bold text-white leading-tight">{title}</h1>
          {intro && <p className="text-base text-gray-300 max-w-2xl mx-auto">{intro}</p>}
        </header>

        {children}

        <p className="text-xs text-center">
          <Link to="/" className="text-gray-500 hover:text-gray-400">
            &larr; Back to the live aurora dashboard
          </Link>
        </p>
      </article>
      <Footer />
    </div>
  );
}

export function ContentSection({ id, title, kicker, children }) {
  return (
    <section id={id} aria-labelledby={id && `${id}-title`} className="bg-slate-900/70 border border-slate-700 rounded-2xl p-6 space-y-4">
      {kicker && <p className="text-xs font-semibold uppercase tracking-widest text-purple-300">{kicker}</p>}
      <h2 id={id && `${id}-title`} className="text-xl font-bold text-white">
        {title}
      </h2>
      <div className="text-sm md:text-base text-gray-300 space-y-3 leading-relaxed">{children}</div>
    </section>
  );
}

export function SubHeading({ children }) {
  return <h3 className="text-base font-semibold text-gray-100 pt-2">{children}</h3>;
}

export function Faq({ items }) {
  return (
    <div className="divide-y divide-slate-700">
      {items.map(({ q, a }) => (
        <details key={q} className="group py-3">
          <summary className="cursor-pointer list-none flex justify-between gap-4 font-semibold text-gray-100">
            <h3 className="text-base">{q}</h3>
            <span className="text-purple-300 group-open:rotate-45 transition-transform" aria-hidden="true">
              +
            </span>
          </summary>
          <p className="pt-2 text-gray-300">{a}</p>
        </details>
      ))}
    </div>
  );
}

// FAQ items double as FAQPage structured data, so the on-page text and the JSON-LD can't drift apart.
export function faqJsonLd(items) {
  return {
    '@type': 'FAQPage',
    mainEntity: items.map(({ q, a }) => ({
      '@type': 'Question',
      name: q,
      acceptedAnswer: { '@type': 'Answer', text: a },
    })),
  };
}

export function breadcrumbJsonLd(siteUrl, name, path) {
  return {
    '@type': 'BreadcrumbList',
    itemListElement: [
      { '@type': 'ListItem', position: 1, name: 'Aurora Finder', item: `${siteUrl}/` },
      { '@type': 'ListItem', position: 2, name, item: `${siteUrl}${path}` },
    ],
  };
}
