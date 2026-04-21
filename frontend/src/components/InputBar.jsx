/**
 * InputBar.jsx - Message Input Component
 * 
 * Auto-resizing textarea with send button.
 * Enter to send, Shift+Enter for new line.
 */

import { useState, useRef, useEffect } from 'react';

export default function InputBar({ onSend, isLoading = false }) {
  const [message, setMessage] = useState('');
  const textareaRef = useRef(null);

  // Auto-resize textarea
  useEffect(() => {
    const textarea = textareaRef.current;
    if (textarea) {
      textarea.style.height = 'auto';
      const newHeight = Math.min(textarea.scrollHeight, 120); // Max 4 rows roughly
      textarea.style.height = newHeight + 'px';
    }
  }, [message]);

  const handleSubmit = (e) => {
    e?.preventDefault();
    
    if (!message.trim() || isLoading) return;

    onSend(message.trim());
    setMessage('');
    
    // Reset textarea height
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const charCount = message.length;
  const showCharCount = charCount > 500;

  return (
    <form onSubmit={handleSubmit} className="flex items-end gap-3">
      {/* Text Input Container */}
      <div className="flex-1 relative">
        <textarea
          ref={textareaRef}
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask anything..."
          disabled={isLoading}
          rows={1}
          maxLength={2000}
          className="w-full px-4 py-3 pr-16 rounded-xl border-2 border-gray-200 
            focus:border-indigo-500 focus:outline-none focus:ring-0
            resize-none transition-colors
            disabled:opacity-50 disabled:cursor-not-allowed
            text-gray-900 placeholder-gray-400"
          style={{ minHeight: '48px', maxHeight: '120px' }}
        />
        
        {/* Character count */}
        {showCharCount && (
          <span className={`absolute bottom-3 right-14 text-xs ${
            charCount > 1800 ? 'text-red-500' : 'text-gray-400'
          }`}>
            {charCount}/2000
          </span>
        )}
      </div>

      {/* Send Button */}
      <button
        type="submit"
        disabled={!message.trim() || isLoading}
        className="flex-shrink-0 w-12 h-12 bg-indigo-600 hover:bg-indigo-700 
          text-white rounded-full transition-all duration-200 
          disabled:opacity-50 disabled:cursor-not-allowed
          hover:shadow-lg active:scale-95
          flex items-center justify-center"
        title="Send message"
      >
        {isLoading ? (
          <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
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
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
            />
          </svg>
        ) : (
          <svg 
            xmlns="http://www.w3.org/2000/svg" 
            viewBox="0 0 24 24" 
            fill="currentColor" 
            className="w-5 h-5"
          >
            <path d="M3.478 2.405a.75.75 0 00-.926.94l2.432 7.905H13.5a.75.75 0 010 1.5H4.984l-2.432 7.905a.75.75 0 00.926.94 60.519 60.519 0 0018.445-8.986.75.75 0 000-1.218A60.517 60.517 0 003.478 2.405z" />
          </svg>
        )}
      </button>
    </form>
  );
}
