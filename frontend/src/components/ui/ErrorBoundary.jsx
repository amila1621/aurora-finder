import React from 'react';
import { AlertTriangle } from 'lucide-react';

/**
 * Last-resort guard around the whole app: a render-phase error anywhere below this
 * (e.g. a chart tooltip crash) would otherwise unmount the entire React tree and leave
 * a blank page — this swaps in a reload prompt instead. Not a substitute for fixing the
 * underlying bug, just a backstop for the next one.
 */
class ErrorBoundary extends React.Component {
  state = { hasError: false };

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  componentDidCatch(error, info) {
    console.error('Unhandled render error:', error, info);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen bg-gradient-to-br from-slate-950 via-purple-950 to-slate-950 flex items-center justify-center px-4">
          <div className="text-center space-y-4 max-w-sm">
            <AlertTriangle className="w-8 h-8 text-amber-400 mx-auto" />
            <p className="text-white font-bold">Something went wrong.</p>
            <p className="text-slate-400 text-sm">Aurora Finder hit an unexpected error. Reloading usually fixes it.</p>
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="px-3 py-1.5 rounded-lg text-xs font-semibold text-white bg-purple-600 hover:bg-purple-500 border border-purple-400/60 shadow-sm transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-purple-300"
            >
              Reload
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

export default ErrorBoundary;
