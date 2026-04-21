import { useState, useEffect, useRef } from 'react';
import OnboardingScreen from './components/OnboardingScreen';
import ChatInterface from './components/ChatInterface';
import { startSession, getHistory } from './api';

const SESSION_KEY = 'edumentor_session';

function App() {
  const [sessionData, setSessionData] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isCheckingSession, setIsCheckingSession] = useState(true);
  const hasCheckedSession = useRef(false);

  useEffect(() => {
    if (hasCheckedSession.current) return;
    hasCheckedSession.current = true;

    const checkExistingSession = async () => {
      const savedSession = localStorage.getItem(SESSION_KEY);
      
      if (savedSession) {
        try {
          const session = JSON.parse(savedSession);
          
          const response = await getHistory(session.sessionId);
          
          if (response && response.messages) {
            setSessionData(session);
          } else {
            localStorage.removeItem(SESSION_KEY);
          }
        } catch (error) {
          console.log('Session validation failed, starting fresh');
          localStorage.removeItem(SESSION_KEY);
        }
      }
      
      setIsCheckingSession(false);
    };

    checkExistingSession();
  }, []);

  const handleStartSession = async ({ studentName, grade, subject, topic }) => {
    setIsLoading(true);

    try {
      const response = await startSession(studentName, grade, subject, topic);

      const newSession = {
        sessionId: response.session_id,
        studentName: response.student_name,
        grade: response.grade,
        subject: response.subject,
        topic: topic,
        welcomeMessage: response.welcome_message,
        suggestedTopics: response.suggested_topics || [],
      };

      setSessionData(newSession);
      localStorage.setItem(SESSION_KEY, JSON.stringify(newSession));
    } catch (error) {
      console.error('Failed to start session:', error);
      alert(error.message || 'Failed to start session. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleNewSession = () => {
    localStorage.removeItem(SESSION_KEY);
    setSessionData(null);
  };

  if (isCheckingSession) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-indigo-50 via-white to-purple-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin w-8 h-8 border-3 border-indigo-600 border-t-transparent rounded-full mx-auto"></div>
          <p className="text-gray-500 mt-3">Loading...</p>
        </div>
      </div>
    );
  }

  if (!sessionData) {
    return (
      <OnboardingScreen 
        onStartSession={handleStartSession}
        isLoading={isLoading}
      />
    );
  }

  return (
    <ChatInterface 
      sessionData={sessionData}
      onNewSession={handleNewSession}
    />
  );
}

export default App;
