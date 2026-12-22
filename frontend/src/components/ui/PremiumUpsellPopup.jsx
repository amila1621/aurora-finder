import React, { useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import { X } from 'lucide-react';

/** Explains a premium control at the moment a free viewer uses it. Covers its nearest positioned parent. */
function PremiumUpsellPopup({ title, description, onClose }) {
  const closeRef = useRef(null);
  useEffect(() => {
    const opener = document.activeElement;
    closeRef.current?.focus();
    return () => opener?.focus?.();
  }, []);

  return (
    <div
      // Leaflet's own panes and controls go up to z-index 1000.
      className="absolute inset-0 z-[1000] flex items-center justify-center rounded-[10px] bg-ground/80 p-4"
      onClick={onClose}
      onKeyDown={(e) => e.key === 'Escape' && onClose()}
    >
      <div
        role="dialog"
        aria-label={title}
        className="relative max-w-[340px] rounded-[10px] border border-line bg-card p-5 pt-10 text-center"
        onClick={(e) => e.stopPropagation()}
      >
        <button ref={closeRef} type="button" onClick={onClose} className="absolute right-0 top-0 p-3 text-mute hover:text-ink" aria-label="Close">
          <X className="h-5 w-5" />
        </button>
        <p className="font-bold">{title}</p>
        <p className="mb-4 mt-1.5 text-[15px] text-mute">{description}</p>
        <Link to="/pricing" className="btn">Get a pass</Link>
      </div>
    </div>
  );
}

export default PremiumUpsellPopup;
