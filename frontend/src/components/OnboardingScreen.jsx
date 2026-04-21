/**
 * OnboardingScreen.jsx - First screen for new students
 * 
 * Collects student information and starts a learning session.
 * Features a clean, modern design with subject pill selection.
 */

import { useState } from 'react';

// All available subjects
const SUBJECTS = [
  { id: 'maths', label: 'Maths', emoji: '🔢' },
  { id: 'science', label: 'Science', emoji: '🔬' },
  { id: 'english', label: 'English', emoji: '📚' },
  { id: 'history', label: 'History', emoji: '📜' },
  { id: 'geography', label: 'Geography', emoji: '🌍' },
  { id: 'physics', label: 'Physics', emoji: '⚡' },
  { id: 'chemistry', label: 'Chemistry', emoji: '🧪' },
  { id: 'biology', label: 'Biology', emoji: '🧬' },
  { id: 'computer_science', label: 'Computer Science', emoji: '💻' },
  { id: 'economics', label: 'Economics', emoji: '📊' },
  { id: 'other', label: 'Other', emoji: '📖' },
];

// Grade options 1-12
const GRADES = Array.from({ length: 12 }, (_, i) => i + 1);

export default function OnboardingScreen({ onStartSession, isLoading }) {
  const [name, setName] = useState('');
  const [grade, setGrade] = useState('');
  const [subject, setSubject] = useState('');
  const [topic, setTopic] = useState('');
  const [errors, setErrors] = useState({});
  const [isGradeOpen, setIsGradeOpen] = useState(false);

  const validate = () => {
    const newErrors = {};
    
    if (!name.trim()) {
      newErrors.name = 'Please enter your name';
    } else if (name.trim().length > 50) {
      newErrors.name = 'Name must be 50 characters or less';
    }
    
    if (!grade) {
      newErrors.grade = 'Please select your grade';
    }
    
    if (!subject) {
      newErrors.subject = 'Please select a subject';
    }
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    
    if (validate()) {
      onStartSession({
        studentName: name.trim(),
        grade: parseInt(grade),
        subject,
        topic: topic.trim() || null,
      });
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-50 via-white to-purple-50 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        {/* Card */}
        <div className="bg-white rounded-2xl shadow-xl p-8 space-y-6">
          {/* Logo & Title */}
          <div className="text-center space-y-2">
            <h1 className="text-3xl font-bold text-indigo-600">
              EduMentor
            </h1>
            <p className="text-gray-600 font-medium">
              Your personal AI tutor, available 24/7
            </p>
            <p className="text-gray-400 text-sm">
              Learn anything, at your pace, with guidance
            </p>
          </div>

          {/* Divider */}
          <div className="border-t border-gray-100"></div>

          {/* Form */}
          <form onSubmit={handleSubmit} className="space-y-5">
            {/* Name Input */}
            <div className="space-y-1">
              <label className="block text-sm font-medium text-gray-700">
                What's your name?
              </label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Enter your name"
                className={`w-full px-4 py-3 rounded-xl border-2 transition-colors
                  ${errors.name 
                    ? 'border-red-300 focus:border-red-500' 
                    : 'border-gray-200 focus:border-indigo-500'
                  }
                  focus:outline-none focus:ring-0`}
                disabled={isLoading}
              />
              {errors.name && (
                <p className="text-red-500 text-sm mt-1">{errors.name}</p>
              )}
            </div>

            {/* Grade Selector - Custom Dropdown */}
            <div className="space-y-1">
              <label className="block text-sm font-medium text-gray-700">
                Which grade are you in?
              </label>
              <div className="relative">
                <button
                  type="button"
                  onClick={() => setIsGradeOpen(!isGradeOpen)}
                  className={`w-full px-4 py-3 rounded-xl border-2 text-left flex items-center justify-between transition-colors
                    ${errors.grade 
                      ? 'border-red-300' 
                      : isGradeOpen 
                        ? 'border-indigo-500' 
                        : 'border-gray-200'
                    }
                    ${grade ? 'text-gray-900' : 'text-gray-400'}
                    focus:outline-none`}
                  disabled={isLoading}
                >
                  <span>{grade ? `Grade ${grade}` : 'Select your grade'}</span>
                  <svg 
                    className={`w-5 h-5 text-gray-400 transition-transform ${isGradeOpen ? 'rotate-180' : ''}`} 
                    fill="none" 
                    stroke="currentColor" 
                    viewBox="0 0 24 24"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                </button>
                
                {isGradeOpen && (
                  <div className="absolute z-10 w-full mt-1 bg-white border-2 border-gray-200 rounded-xl shadow-lg max-h-60 overflow-auto">
                    {GRADES.map((g) => (
                      <button
                        key={g}
                        type="button"
                        onClick={() => {
                          setGrade(g.toString());
                          setIsGradeOpen(false);
                        }}
                        className={`w-full px-4 py-2 text-left hover:bg-indigo-50 transition-colors
                          ${grade === g.toString() ? 'bg-indigo-100 text-indigo-700' : 'text-gray-700'}
                          ${g === 1 ? 'rounded-t-lg' : ''}
                          ${g === 12 ? 'rounded-b-lg' : ''}`}
                      >
                        Grade {g}
                      </button>
                    ))}
                  </div>
                )}
              </div>
              {errors.grade && (
                <p className="text-red-500 text-sm mt-1">{errors.grade}</p>
              )}
            </div>

            {/* Subject Pills */}
            <div className="space-y-2">
              <label className="block text-sm font-medium text-gray-700">
                What subject do you want to study?
              </label>
              <div className="flex flex-wrap gap-2">
                {SUBJECTS.map((s) => (
                  <button
                    key={s.id}
                    type="button"
                    onClick={() => setSubject(s.id)}
                    className={`px-3 py-2 rounded-full text-sm font-medium transition-all
                      ${subject === s.id
                        ? 'bg-indigo-600 text-white shadow-md scale-105'
                        : 'bg-white text-gray-700 border-2 border-gray-200 hover:border-indigo-300'
                      }`}
                    disabled={isLoading}
                  >
                    {s.emoji} {s.label}
                  </button>
                ))}
              </div>
              {errors.subject && (
                <p className="text-red-500 text-sm mt-1">{errors.subject}</p>
              )}
            </div>

            {/* Topic Input (Optional) */}
            <div className="space-y-1">
              <label className="block text-sm font-medium text-gray-700">
                What do you want to learn today? <span className="text-gray-400">(optional)</span>
              </label>
              <input
                type="text"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                placeholder="e.g. Fractions, Photosynthesis..."
                className="w-full px-4 py-3 rounded-xl border-2 border-gray-200 
                  focus:border-indigo-500 focus:outline-none focus:ring-0 transition-colors"
                disabled={isLoading}
              />
            </div>

            {/* Submit Button */}
            <button
              type="submit"
              disabled={isLoading}
              className={`w-full py-4 rounded-xl font-semibold text-white transition-all
                ${isLoading 
                  ? 'bg-indigo-400 cursor-not-allowed' 
                  : 'bg-indigo-600 hover:bg-indigo-700 hover:shadow-lg active:scale-[0.99]'
                }`}
            >
              {isLoading ? (
                <span className="flex items-center justify-center gap-2">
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
                  Starting session...
                </span>
              ) : (
                'Start Learning →'
              )}
            </button>
          </form>
        </div>

        {/* Footer */}
        <p className="text-center text-gray-400 text-sm mt-4">
          Powered by AI • Learn at your own pace
        </p>
      </div>
    </div>
  );
}
