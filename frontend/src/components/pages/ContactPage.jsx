import React from 'react';
import { Link } from 'react-router-dom';
import { Mail } from 'lucide-react';
import Footer from '../ui/Footer';

const CONTACT_EMAIL = 'info@aurorafinder.live';

function ContactPage() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-purple-950 to-slate-950 px-4 py-10">
      <div className="max-w-2xl mx-auto space-y-6">
        <div className="text-center space-y-2">
          <div className="flex items-center justify-center gap-2">
            <Mail className="w-6 h-6 text-purple-400" />
            <h1 className="text-2xl font-bold text-white">Contact us</h1>
          </div>
        </div>

        <div className="bg-slate-900/70 border border-slate-700 rounded-2xl p-6 space-y-5 text-center">
          <p className="text-sm text-gray-300">
            Billing or account issues, bugs, feedback, or a question about your data — email us and we'll
            get back to you, usually within a couple of business days.
          </p>

          <a
            href={`mailto:${CONTACT_EMAIL}`}
            className="inline-flex items-center justify-center gap-2 bg-purple-600 hover:bg-purple-500 text-white text-sm font-semibold rounded-lg px-5 py-2.5 transition-colors"
          >
            <Mail className="w-4 h-4" />
            {CONTACT_EMAIL}
          </a>

          <p className="text-xs text-gray-500">
            For the legal specifics, see our{' '}
            <Link to="/privacy" className="text-purple-300 hover:text-purple-200 underline">
              Privacy Policy
            </Link>{' '}
            and{' '}
            <Link to="/terms" className="text-purple-300 hover:text-purple-200 underline">
              Terms &amp; Conditions
            </Link>
            .
          </p>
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

export default ContactPage;
