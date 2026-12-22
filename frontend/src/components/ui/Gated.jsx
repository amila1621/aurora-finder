import React from 'react';
import { Link } from 'react-router-dom';
import { Lock } from 'lucide-react';

/** Shows premium content blurred behind an offer that says what a pass would show here. */
function Gated({ locked, description, children }) {
  if (!locked) return children;
  return (
    <div className="relative min-h-[16rem]">
      <div className="pointer-events-none h-full select-none opacity-60 blur-sm" aria-hidden="true">{children}</div>
      <div className="absolute inset-0 flex items-center justify-center p-4">
        <div className="max-w-[340px] rounded-[10px] border border-line bg-ground p-5 text-center">
          <p className="mb-3.5">{description}</p>
          <Link to="/pricing" className="btn">
            <Lock className="h-4 w-4" aria-hidden="true" /> Get a pass
          </Link>
        </div>
      </div>
    </div>
  );
}

export default Gated;
