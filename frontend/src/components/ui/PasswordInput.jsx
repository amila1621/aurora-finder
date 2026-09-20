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
        className={`w-full bg-slate-800/70 border border-slate-700 rounded-lg pl-3 pr-11 py-2.5 text-sm text-white focus:outline-none focus:border-purple-500 ${className}`}
        {...inputProps}
      />
      <button
        type="button"
        onClick={() => setVisible((v) => !v)}
        aria-label="Show password"
        aria-pressed={visible}
        className="absolute inset-y-0 right-0 flex items-center px-3 text-gray-400 hover:text-white focus:outline-none focus-visible:text-white"
      >
        {visible ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
      </button>
    </div>
  );
});

export default PasswordInput;
