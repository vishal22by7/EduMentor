/**
 * HintButton.jsx - Hint Request Button
 * 
 * Small button that requests a hint from the tutor.
 * Shows hint in a dismissable card.
 */

import { useState } from 'react';
import { getHint } from '../api';

export default function HintButton({ sessionId, lastMessage }) {
  const [isLoading, setIsLoading] = useState(false);
  const [hint, setHint] = useState(null);

  const handleGetHint = async () => {
    if (isLoading) return;
    
    setIsLoading(true);
    setHint(null);
    
    try {
      const response = await getHint(
        sessionId, 
        lastMessage || "I need help with the current problem"
      );
      setHint(response.hint);
    } catch (error) {
      setHint("Try breaking the problem into smaller steps! 💡");
    } finally {
      setIsLoading(false);
    }
  };

  const dismissHint = () => {
    setHint(null);
  };

  return (
    <div className="relative">
      {/* Hint Card */}
      {hint && (
        <div className="absolute bottom-full left-0 mb-2 w-72 bg-amber-50 border-2 border-amber-200 
          rounded-xl p-3 shadow-lg animate-fadeIn">
          <div className="flex justify-between items-start gap-2">
            <p className="text-sm text-amber-900">💡 {hint}</p>
            <button
              onClick={dismissHint}
              className="flex-shrink-0 text-amber-500 hover:text-amber-700 transition-colors"
              title="Dismiss hint"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </div>
      )}

      {/* Hint Button */}
      <button
        onClick={handleGetHint}
        disabled={isLoading}
        className={`flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium
          transition-all duration-200
          ${isLoading 
            ? 'bg-gray-100 text-gray-400 cursor-not-allowed' 
            : 'bg-amber-50 text-amber-700 hover:bg-amber-100 border border-amber-200'
          }`}
        title="Get a hint"
      >
        {isLoading ? (
          <>
            <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24">
              <circle 
                className="opacity-25" 
                cx="12" cy="12" r="10" 
                stroke="currentColor" 
                strokeWidth="4"
                fill="none"
              />
              <path 
                className="opacity-75" 
                fill="currentColor" 
                d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
              />
            </svg>
            <span>Getting hint...</span>
          </>
        ) : (
          <>
            <span>💡</span>
            <span>Hint</span>
          </>
        )}
      </button>
    </div>
  );
}
