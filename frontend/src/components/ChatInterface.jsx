/**
 * ChatInterface.jsx - Main Chat Container
 * 
 * Full-height layout with header, chat window, and input bar.
 * Manages chat state and coordinates between components.
 */

import { useState, useEffect } from 'react';
import ChatWindow from './ChatWindow';
import InputBar from './InputBar';
import HintButton from './HintButton';
import SessionSummary from './SessionSummary';
import { sendMessage } from '../api';

// Keywords that trigger session end
const END_KEYWORDS = ['bye', 'goodbye', 'done', 'exit', 'quit', 'thanks bye', "that's all"];

export default function ChatInterface({ 
  sessionData, 
  onNewSession 
}) {
  const [messages, setMessages] = useState([]);
  const [isTyping, setIsTyping] = useState(false);
  const [showTopicChips, setShowTopicChips] = useState(true);
  const [showSummary, setShowSummary] = useState(false);
  const [lastStudentMessage, setLastStudentMessage] = useState('');

  const { 
    sessionId, 
    studentName, 
    grade, 
    subject, 
    topic,
    welcomeMessage, 
    suggestedTopics = [] 
  } = sessionData;

  // Initialize with welcome message
  useEffect(() => {
    if (welcomeMessage) {
      setMessages([{
        role: 'tutor',
        content: welcomeMessage,
        timestamp: new Date().toISOString()
      }]);
    }
  }, [welcomeMessage]);

  // Handle sending a message
  const handleSendMessage = async (messageText) => {
    // Hide topic chips after first message
    setShowTopicChips(false);
    setLastStudentMessage(messageText);

    // Check for session end keywords
    const isEndMessage = END_KEYWORDS.some(keyword => 
      messageText.toLowerCase().trim() === keyword ||
      messageText.toLowerCase().includes('bye') && messageText.length < 20
    );

    // Add student message to UI immediately
    const studentMessage = {
      role: 'student',
      content: messageText,
      timestamp: new Date().toISOString()
    };
    setMessages(prev => [...prev, studentMessage]);

    // Show typing indicator
    setIsTyping(true);

    try {
      // Send to API
      const response = await sendMessage(sessionId, messageText);

      // Add tutor response
      const tutorMessage = {
        role: 'tutor',
        content: response.response,
        timestamp: response.timestamp || new Date().toISOString()
      };
      setMessages(prev => [...prev, tutorMessage]);

      // Show summary if ending session
      if (isEndMessage) {
        setTimeout(() => setShowSummary(true), 1500);
      }
    } catch (error) {
      // Handle session expired
      if (error.message.includes('expired')) {
        onNewSession();
        return;
      }

      // Add error message
      const errorMessage = {
        role: 'tutor',
        content: "I'm having trouble connecting right now. Please try again! 🤔",
        timestamp: new Date().toISOString()
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsTyping(false);
    }
  };

  // Handle topic chip click
  const handleTopicClick = (topicText) => {
    handleSendMessage(`I want to learn about ${topicText}`);
  };

  // Handle new session from summary
  const handleNewSessionFromSummary = () => {
    setShowSummary(false);
    onNewSession();
  };

  // Show session summary overlay
  if (showSummary) {
    return (
      <SessionSummary
        sessionId={sessionId}
        studentName={studentName}
        grade={grade}
        subject={subject}
        onNewSession={handleNewSessionFromSummary}
      />
    );
  }

  return (
    <div className="h-screen flex flex-col bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 px-4 py-3 flex-shrink-0">
        <div className="max-w-3xl mx-auto flex items-center justify-between">
          {/* Logo */}
          <div className="flex items-center gap-2">
            <span className="text-xl font-bold text-indigo-600">EduMentor</span>
          </div>

          {/* Session Info */}
          <div className="text-center">
            <div className="text-sm font-medium text-gray-800">
              {studentName} • Grade {grade} • {subject.charAt(0).toUpperCase() + subject.slice(1)}
            </div>
            {topic && (
              <div className="text-xs text-indigo-600 mt-0.5">
                📖 {topic}
              </div>
            )}
          </div>

          {/* New Session Button */}
          <button
            onClick={onNewSession}
            className="text-sm text-gray-500 hover:text-gray-700 transition-colors"
          >
            New Session
          </button>
        </div>

        {/* Decorative gradient line */}
        <div className="h-0.5 bg-gradient-to-r from-indigo-500 via-purple-500 to-pink-500 mt-3 -mx-4"></div>
      </header>

      {/* Chat Window */}
      <ChatWindow
        messages={messages}
        isTyping={isTyping}
        suggestedTopics={suggestedTopics}
        onTopicClick={handleTopicClick}
        showTopicChips={showTopicChips && messages.length === 1}
      />

      {/* Input Area */}
      <div className="bg-white border-t border-gray-200 px-4 py-3 flex-shrink-0">
        <div className="max-w-3xl mx-auto">
          <div className="flex items-end gap-3">
            {/* Hint Button */}
            <HintButton 
              sessionId={sessionId} 
              lastMessage={lastStudentMessage}
            />
            
            {/* Input Bar */}
            <div className="flex-1">
              <InputBar 
                onSend={handleSendMessage}
                isLoading={isTyping}
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
