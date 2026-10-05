import React from 'react';
import { Link } from 'react-router-dom';
import { FileText } from 'lucide-react';
import Footer from '../ui/Footer';

const CONTACT_EMAIL = 'info@aurorafinder.live';

function Section({ title, children }) {
  return (
    <section className="space-y-2">
      <h2 className="text-base font-bold text-white">{title}</h2>
      <div className="text-sm text-gray-300 space-y-2">{children}</div>
    </section>
  );
}

function TermsPage() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-purple-950 to-slate-950 px-4 py-10">
      <div className="max-w-2xl mx-auto space-y-6">
        <div className="text-center space-y-2">
          <div className="flex items-center justify-center gap-2">
            <FileText className="w-6 h-6 text-purple-400" />
            <h1 className="text-2xl font-bold text-white">Terms &amp; Conditions</h1>
          </div>
          <p className="text-xs text-gray-500">Last updated: October 5, 2026</p>
        </div>

        <div className="bg-slate-900/70 border border-slate-700 rounded-2xl p-6 space-y-6">
          <p className="text-sm text-gray-300">
            These terms cover your use of Aurora Finder (aurorafinder.live). By using the site, or buying a
            pass, you agree to them. Questions go to{' '}
            <a href={`mailto:${CONTACT_EMAIL}`} className="text-purple-300 hover:text-purple-200 underline">
              {CONTACT_EMAIL}
            </a>
            .
          </p>

          <Section title="The service">
            <p>
              Aurora Finder shows a live aurora visibility score, weather, Kp forecast, and a regional
              viewing map, built around Rovaniemi and other Finnish locations. The core dashboard — the
              live score, weather, and regional map — is free, as is a limited amount of AI chat per day. A
              one-time pass (day, 3-day, or week) unlocks the Kp forecast, flare alerts, the optimal viewing
              window, historical charts, and unlimited AI chat. A pass is a single purchase for a fixed
              period, not a recurring subscription.
            </p>
          </Section>

          <Section title="Forecasts aren't a guarantee">
            <p>
              The aurora score is a best-effort estimate built from space-weather and cloud-cover data.
              Whether the aurora is actually visible depends on nature — solar activity, cloud cover, and
              darkness — which no one can fully predict or control. A high score is not a promise that
              you'll see the aurora, and we're not liable for travel plans, bookings, or other decisions
              made based on it.
            </p>
          </Section>

          <Section title="AI features">
            <p>
              The AI chat assistant and the AI-assisted nudge to the aurora score are generated with the
              help of Claude (Anthropic). They're informational only — not professional, safety, or travel
              advice — and may occasionally be wrong, unavailable, or fall back to a plainer heuristic.
            </p>
          </Section>

          <Section title="Accounts">
            <p>
              Keep your password confidential and give us an accurate email address. You're responsible for
              activity under your account. Let us know if you think someone else has access to it.
            </p>
          </Section>

          <Section title="Payments, passes, and refunds">
            <p>
              Passes are billed once, in EUR, through Stripe; we never see or store your card details.
              Because a pass gives you immediate access to a digital product as soon as it's purchased, you
              agree that service starts right away and, to the extent the law allows, you waive the
              statutory digital-content withdrawal/cooling-off period once access is granted. We may still
              offer a refund at our discretion if there's a genuine technical failure on our end.
            </p>
          </Section>

          <Section title="Acceptable use">
            <p>
              Don't scrape, reverse-engineer, resell, or try to overload the service or the AI chat, and
              don't use the embeddable widget outside the terms of your agreement with us.
            </p>
          </Section>

          <Section title="Third-party content and data">
            <p>
              Some webcam feeds are embedded from, and remain the property of, the resorts and observatories
              credited next to them. Space-weather and weather data come from sources including NOAA, FMI,
              and Open-Meteo, and are provided "as is" — we don't control their accuracy or availability.
              Businesses using our embeddable widget are additionally bound by their own agreement with us
              for that use.
            </p>
          </Section>

          <Section title="Availability and liability">
            <p>
              We provide Aurora Finder on a best-effort, "as available" basis, with no guaranteed uptime —
              it can be interrupted for maintenance or if an upstream data source fails. To the extent the
              law allows, our liability to you is limited to the amount you paid us in the past 12 months,
              and we're not liable for indirect or consequential damages.
            </p>
          </Section>

          <Section title="Termination">
            <p>
              We can suspend or close an account that abuses or breaches these terms. You can stop using
              the service at any time and ask us to delete your account.
            </p>
          </Section>

          <Section title="Governing law">
            <p>
              These terms are governed by the laws of Finland. If you're an EU consumer, nothing here takes
              away the mandatory consumer protections your own country's law gives you.
            </p>
          </Section>

          <Section title="Changes to these terms">
            <p>
              We may update these terms from time to time; the date at the top will change when we do.
              Continuing to use Aurora Finder after an update means you accept it.
            </p>
          </Section>
        </div>

        <p className="text-xs text-center">
          <Link to="/" className="text-gray-500 hover:text-gray-400">
            &larr; Back to dashboard
          </Link>
        </p>
      </div>
      <Footer />
    </div>
  );
}

export default TermsPage;
