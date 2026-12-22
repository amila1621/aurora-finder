import React from 'react';
import { Link } from 'react-router-dom';
import { Mail } from 'lucide-react';
import Footer from '../ui/Footer';

const CONTACT_EMAIL = 'info@aurorafinder.live';

function ContactPage() {
  return (
    <div className="min-h-screen bg-ground px-4 py-10">
      <div className="max-w-2xl mx-auto space-y-6">
        <div className="text-center space-y-2">
          <div className="flex items-center justify-center gap-2">
            <Mail className="w-6 h-6 text-mute" />
            <h1 className="text-2xl font-bold text-ink">Contact us</h1>
          </div>
        </div>

        <div className="bg-card border border-line rounded-[10px] p-6 space-y-5 text-center">
          <p className="text-sm text-ink/90">
            Billing or account issues, bugs, feedback, or a question about your data — email us and we'll
            get back to you, usually within a couple of business days.
          </p>

          <a
            href={`mailto:${CONTACT_EMAIL}`}
            className="inline-flex items-center justify-center gap-2 bg-ink hover:bg-white text-ground text-sm font-semibold rounded-lg px-5 py-2.5 transition-colors"
          >
            <Mail className="w-4 h-4" />
            {CONTACT_EMAIL}
          </a>

          <p className="text-sm text-mute">
            For the legal specifics, see our{' '}
            <Link to="/privacy" className="text-ink hover:text-ink underline">
              Privacy Policy
            </Link>{' '}
            and{' '}
            <Link to="/terms" className="text-ink hover:text-ink underline">
              Terms &amp; Conditions
            </Link>
            .
          </p>
        </div>

        <p className="text-sm text-center">
          <Link to="/" className="text-mute hover:text-ink">
            &larr; Back to dashboard
          </Link>
        </p>
      </div>
      <Footer />
    </div>
  );
}

export default ContactPage;
