/**
 * SessionSummary.jsx - Session End Summary
 * 
 * Full-screen overlay showing an encouraging summary of the session.
 * Displayed when session ends (bye/done/exit).
 */

import { useState, useEffect } from 'react';
import { getSessionSummary } from '../api';

export default function SessionSummary({ sessionId, studentName, grade, subject, onNewSession }) {
  const [summary, setSummary] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchSummary = async () => {
      try {
        const response = await getSessionSummary(sessionId);
        setSummary(response);
      } catch (error) {
        console.error('Failed to get summary:', error);
        setSummary({
          summary_message: "Great session! You worked hard today and that's what matters. Keep learning! 🌟",
          session_duration_minutes: 0,
          message_count: 0,
          topics_covered: []
        });
      } finally {
        setIsLoading(false);
      }
    };

    fetchSummary();
  }, [sessionId]);

  // Format duration
  const formatDuration = (minutes) => {
    if (minutes < 1) return 'Less than a minute';
    if (minutes < 60) return `${Math.round(minutes)} minute${Math.round(minutes) !== 1 ? 's' : ''}`;
    const hours = Math.floor(minutes / 60);
    const mins = Math.round(minutes % 60);
    return `${hours} hour${hours !== 1 ? 's' : ''} ${mins} minute${mins !== 1 ? 's' : ''}`;
  };

  // Get subject emoji
  const subjectEmoji = {
    maths: '🔢',
    science: '🔬',
    english: '📚',
    history: '📜',
    geography: '🌍',
    physics: '⚡',
    chemistry: '🧪',
    biology: '🧬',
    computer_science: '💻',
    economics: '📊'
  }[subject?.toLowerCase()] || '📖';

  return (
    <div className="fixed inset-0 bg-gradient-to-br from-indigo-50 via-white to-purple-50 z-50 flex items-center justify-center p-4">
      <div className="max-w-lg w-full">
        {/* Card */}
        <div className="bg-white rounded-2xl shadow-xl p-8 space-y-6 text-center">
          {/* Celebration icon */}
          <div className="text-6xl">🎉</div>

          {/* Title */}
          <div className="space-y-2">
            <h1 className="text-2xl font-bold text-gray-900">
              Great Session, {studentName}!
            </h1>
            <p className="text-gray-500">
              Grade {grade} • {subject?.charAt(0).toUpperCase() + subject?.slice(1)} {subjectEmoji}
            </p>
          </div>

          {isLoading ? (
            <div className="py-8">
              <div className="animate-spin w-8 h-8 border-3 border-indigo-600 border-t-transparent rounded-full mx-auto"></div>
              <p className="text-gray-500 mt-3">Generating your summary...</p>
            </div>
          ) : (
            <>
              {/* Stats */}
              <div className="flex justify-center gap-8 py-4">
                <div className="text-center">
                  <div className="text-2xl font-bold text-indigo-600">
                    {formatDuration(summary?.session_duration_minutes || 0)}
                  </div>
                  <div className="text-sm text-gray-500">Duration</div>
                </div>
                <div className="text-center">
                  <div className="text-2xl font-bold text-indigo-600">
                    {summary?.message_count || 0}
                  </div>
                  <div className="text-sm text-gray-500">Messages</div>
                </div>
              </div>

              {/* Topics covered */}
              {summary?.topics_covered && summary.topics_covered.length > 0 && (
                <div className="space-y-2">
                  <p className="text-sm text-gray-500">Topics covered:</p>
                  <div className="flex flex-wrap justify-center gap-2">
                    {summary.topics_covered.map((topic, index) => (
                      <span
                        key={index}
                        className="px-3 py-1 bg-indigo-100 text-indigo-700 rounded-full text-sm"
                      >
                        {topic}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Summary message */}
              <div className="bg-gray-50 rounded-xl p-4 text-left">
                <p className="text-gray-700 leading-relaxed">
                  {summary?.summary_message}
                </p>
              </div>
            </>
          )}

          {/* New Session Button */}
          <button
            onClick={onNewSession}
            disabled={isLoading}
            className="w-full py-4 rounded-xl font-semibold text-white
              bg-indigo-600 hover:bg-indigo-700 
              transition-all hover:shadow-lg active:scale-[0.99]
              disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Start New Session →
          </button>
        </div>

        {/* Footer */}
        <p className="text-center text-gray-400 text-sm mt-4">
          Keep up the great work! See you next time 👋
        </p>
      </div>
    </div>
  );
}
