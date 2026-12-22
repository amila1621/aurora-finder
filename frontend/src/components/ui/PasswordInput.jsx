import React, { forwardRef, useState } from 'react';
import { Eye, EyeOff } from 'lucide-react';

/** A password field with a button that reveals what was typed. Masked by default. */
const PasswordInput = forwardRef(function PasswordInput({ className = '', ...inputProps }, ref) {
  const [visible, setVisible] = useState(false);

  return (
    <div className="relative">
      <input
        ref={ref}
        type={visible ? 'text' : 'password'}
        className={`w-full bg-ground border border-line rounded-lg pl-3 pr-11 py-2.5 text-sm text-ink ${className}`}
        {...inputProps}
      />
      <button
        type="button"
        onClick={() => setVisible((v) => !v)}
        aria-label="Show password"
        aria-pressed={visible}
        className="absolute inset-y-0 right-0 flex items-center px-3 text-mute hover:text-ink focus-visible:text-ink"
      >
        {visible ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
      </button>
    </div>
  );
});

export default PasswordInput;
