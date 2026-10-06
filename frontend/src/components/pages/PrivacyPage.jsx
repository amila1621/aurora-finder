import React from 'react';
import { Link } from 'react-router-dom';
import { Shield } from 'lucide-react';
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

function PrivacyPage() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-purple-950 to-slate-950 px-4 py-10">
      <div className="max-w-2xl mx-auto space-y-6">
        <div className="text-center space-y-2">
          <div className="flex items-center justify-center gap-2">
            <Shield className="w-6 h-6 text-purple-400" />
            <h1 className="text-2xl font-bold text-white">Privacy Policy</h1>
          </div>
          <p className="text-xs text-gray-500">Last updated: October 5, 2026</p>
        </div>

        <div className="bg-slate-900/70 border border-slate-700 rounded-2xl p-6 space-y-6">
          <p className="text-sm text-gray-300">
            Aurora Finder ("we", "us") runs the live aurora forecast dashboard at aurorafinder.live. This
            page explains what we collect, why, and how to reach us about it. Questions or requests about
            your data can go to{' '}
            <a href={`mailto:${CONTACT_EMAIL}`} className="text-purple-300 hover:text-purple-200 underline">
              {CONTACT_EMAIL}
            </a>
            .
          </p>

          <Section title="What we collect">
            <ul className="list-disc pl-5 space-y-1">
              <li>
                <span className="text-gray-200 font-medium">Account details</span> — if you buy a pass, we
                store your email address and a password hash (never your actual password), plus a Stripe
                customer reference.
              </li>
              <li>
                <span className="text-gray-200 font-medium">Purchase records</span> — which pass you bought
                and when it starts/expires, so we can unlock the right features. Your card details go
                straight to Stripe's own checkout page; they never reach our servers.
              </li>
              <li>
                <span className="text-gray-200 font-medium">Location, only if you choose it</span> —
                picking a place from the list, or clicking "use my location", sends that location to our
                server for the one forecast request it takes to build your view. We don't keep a history of
                where you've looked tied to your identity.
              </li>
              <li>
                <span className="text-gray-200 font-medium">AI chat messages</span> — if you use the AI
                assistant, your message and the current conditions are sent to Anthropic (maker of Claude)
                to generate a reply. We don't save the text of your chats in our database; we only keep a
                short-lived count of how many messages you've sent, to apply free-tier limits.
              </li>
              <li>
                <span className="text-gray-200 font-medium">Basic technical logs</span> — standard web
                server logs (IP address, timestamps, request paths) kept briefly for security and abuse
                prevention.
              </li>
            </ul>
          </Section>

          <Section title="Cookies and local storage">
            <p>
              We use Google Tag Manager for site analytics. On your first visit you'll see a cookie banner:
              choosing "Reject" tells Google not to store analytics cookies in your browser; choosing "Accept"
              allows them. We don't use this for advertising, and we don't sell or share it with anyone besides
              Google acting as our analytics processor. You can clear your browser's storage for this site to
              be asked again.
            </p>
            <p>
              Separately (and regardless of that choice), your browser's local storage keeps you logged in and
              remembers your last-picked location (a device location from "use my location" is never
              remembered). During checkout, Stripe's page causes a short-lived, strictly technical cookie to be
              set so the password-setup link after payment goes to the same browser that paid — it carries no
              personal data and expires quickly.
            </p>
            <p>
              A few webcam feeds are embedded YouTube players. If you click to play one, YouTube (Google)
              may set its own cookies under its own privacy policy — that's between you and Google, not
              something we control.
            </p>
          </Section>

          <Section title="Who we share data with">
            <p>
              We use a small number of processors, and only send each what it needs to do its job: Stripe for
              payments, Anthropic for AI chat replies and the AI-assisted part of the aurora score, and Google
              (Tag Manager) for analytics if you accept the cookie banner. All are bound by their own
              data-protection terms. We don't sell your data, and we don't use it for advertising. Stripe,
              Anthropic and Google are based in the US, so some processing happens outside the EU/EEA under
              their standard data-transfer safeguards.
            </p>
          </Section>

          <Section title="How long we keep it">
            <p>
              Account and purchase records are kept for as long as your account exists, mainly so we can
              honor an active pass and handle any billing questions. Contact us if you'd like your account
              and its data deleted.
            </p>
          </Section>

          <Section title="Your rights">
            <p>
              Under GDPR you can ask us to access, correct, delete, or export your personal data, or object
              to how we use it. Email{' '}
              <a href={`mailto:${CONTACT_EMAIL}`} className="text-purple-300 hover:text-purple-200 underline">
                {CONTACT_EMAIL}
              </a>{' '}
              and we'll handle it directly — there's no self-service tool for this yet. You can also lodge a
              complaint with your local data protection authority (in Finland, the Office of the Data
              Protection Ombudsman).
            </p>
          </Section>

          <Section title="Children">
            <p>Aurora Finder isn't directed at children, and we don't knowingly collect data from them.</p>
          </Section>

          <Section title="Changes to this policy">
            <p>
              If this policy changes, we'll update the date at the top. Continuing to use Aurora Finder
              after a change means you accept the update.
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

export default PrivacyPage;
