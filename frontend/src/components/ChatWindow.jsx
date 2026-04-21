/**
 * ChatWindow.jsx - Main Chat Display Component
 * 
 * Displays conversation with a modern, clean design.
 * Shows tutor messages on the left with avatar, student messages on the right.
 */

import { useEffect, useRef } from 'react';
import katex from 'katex';
import mermaid from 'mermaid';
import 'katex/dist/katex.min.css';

export default function ChatWindow({ 
  messages = [], 
  isTyping = false,
  suggestedTopics = [],
  onTopicClick = null,
  showTopicChips = false 
}) {
  const messagesEndRef = useRef(null);
  const mermaidInitializedRef = useRef(false);

  // Auto-scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping]);

  useEffect(() => {
    if (!mermaidInitializedRef.current) {
      mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', theme: 'default' });
      mermaidInitializedRef.current = true;
    }
  }, []);

  useEffect(() => {
    const renderMermaid = async () => {
      const nodes = document.querySelectorAll('[data-mermaid-source]');
      for (const node of nodes) {
        const source = node.getAttribute('data-mermaid-source');
        if (!source) continue;
        try {
          const id = `mermaid-${Math.random().toString(36).slice(2, 10)}`;
          const { svg } = await mermaid.render(id, source);
          node.innerHTML = svg;
        } catch (error) {
          node.innerHTML = '';
          const pre = document.createElement('pre');
          pre.className = 'text-xs whitespace-pre-wrap';
          pre.textContent = source;
          node.appendChild(pre);
        }
      }
    };
    renderMermaid();
  }, [messages]);

  // Format timestamp
  const formatTime = (timestamp) => {
    const date = new Date(timestamp);
    return date.toLocaleTimeString('en-US', {
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const renderMathText = (text) => {
    const normalizedText = text
      .replace(/\\\\\(/g, '\\(')
      .replace(/\\\\\)/g, '\\)')
      .replace(/\\\\\[/g, '\\[')
      .replace(/\\\\\]/g, '\\]');

    const nodes = [];
    const regex = /(\$\$[\s\S]+?\$\$|\$[^$\n]+?\$|\\\[[\s\S]+?\\\]|\\\([^\n]+?\\\))/g;
    let lastIndex = 0;
    let match;

    while ((match = regex.exec(normalizedText)) !== null) {
      const token = match[0];
      const start = match.index;

      if (start > lastIndex) {
        nodes.push(normalizedText.slice(lastIndex, start));
      }

      let isDisplay = false;
      let expression = '';

      if (token.startsWith('$$')) {
        isDisplay = true;
        expression = token.slice(2, -2).trim();
      } else if (token.startsWith('$')) {
        expression = token.slice(1, -1).trim();
      } else if (token.startsWith('\\[')) {
        isDisplay = true;
        expression = token.slice(2, -2).trim();
      } else if (token.startsWith('\\(')) {
        expression = token.slice(2, -2).trim();
      }

      const html = katex.renderToString(expression, {
        displayMode: isDisplay,
        throwOnError: false,
      });
      nodes.push(
        <span
          key={`math-${start}`}
          dangerouslySetInnerHTML={{ __html: html }}
        />
      );

      lastIndex = start + token.length;
    }

    if (lastIndex < normalizedText.length) {
      nodes.push(normalizedText.slice(lastIndex));
    }

    return nodes.length ? nodes : [normalizedText];
  };

  const renderTutorContent = (content) => {
    const parts = content.split(/```mermaid\s*([\s\S]*?)```/g);
    const nodes = [];
    for (let i = 0; i < parts.length; i += 1) {
      if (i % 2 === 0) {
        const textPart = parts[i];
        if (!textPart) continue;
        const lines = textPart.split('\n');
        nodes.push(
          <div key={`text-${i}`} className="text-[15px] leading-relaxed break-words">
            {lines.map((line, lineIndex) => (
              <div key={`line-${i}-${lineIndex}`}>
                {renderMathText(line)}
              </div>
            ))}
          </div>
        );
      } else {
        const graph = parts[i].trim();
        nodes.push(
          <div
            key={`mermaid-${i}`}
            className="my-3 overflow-x-auto rounded-lg border border-indigo-100 bg-white p-2"
            data-mermaid-source={graph}
          />
        );
      }
    }
    return nodes;
  };

  return (
    <div className="flex-1 overflow-y-auto px-4 py-6">
      <div className="max-w-3xl mx-auto space-y-4">
        {messages.map((message, index) => (
          <div
            key={index}
            className={`flex ${message.role === 'student' ? 'justify-end' : 'justify-start'}`}
          >
            <div className={`flex gap-3 max-w-[85%] ${message.role === 'student' ? 'flex-row-reverse' : 'flex-row'}`}>
              {/* Avatar - only for tutor */}
              {message.role === 'tutor' && (
                <div className="flex-shrink-0 w-9 h-9 rounded-full bg-indigo-600 flex items-center justify-center text-white text-sm font-bold">
                  E
                </div>
              )}

              {/* Message Content */}
              <div className={`flex flex-col ${message.role === 'student' ? 'items-end' : 'items-start'}`}>
                {/* Tutor name label */}
                {message.role === 'tutor' && (
                  <span className="text-xs text-indigo-600 font-medium mb-1 ml-1">
                    EduMentor
                  </span>
                )}
                
                {/* Message bubble */}
                <div className={`px-4 py-3 rounded-2xl ${
                  message.role === 'tutor'
                    ? 'bg-white border border-gray-200 text-gray-800 shadow-sm'
                    : 'bg-indigo-600 text-white'
                }`}>
                  {message.role === 'tutor' ? (
                    <div className="space-y-2 whitespace-pre-wrap">
                      {renderTutorContent(message.content)}
                    </div>
                  ) : (
                    <p className="text-[15px] leading-relaxed whitespace-pre-wrap">
                      {message.content}
                    </p>
                  )}
                </div>
                
                {/* Timestamp */}
                <span className="text-xs text-gray-400 mt-1 px-1">
                  {formatTime(message.timestamp)}
                </span>
              </div>
            </div>
          </div>
        ))}

        {/* Topic suggestion chips - show after welcome, before first student message */}
        {showTopicChips && suggestedTopics.length > 0 && (
          <div className="flex justify-start">
            <div className="flex gap-3 max-w-[85%]">
              <div className="w-9"></div> {/* Spacer for avatar alignment */}
              <div className="flex flex-wrap gap-2">
                {suggestedTopics.map((topic, index) => (
                  <button
                    key={index}
                    onClick={() => onTopicClick && onTopicClick(topic)}
                    className="px-3 py-1.5 rounded-full text-sm border-2 border-indigo-200 
                      text-indigo-600 bg-white hover:bg-indigo-50 hover:border-indigo-300 
                      transition-colors cursor-pointer"
                  >
                    {topic}
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Typing indicator */}
        {isTyping && (
          <div className="flex justify-start">
            <div className="flex gap-3 max-w-[85%]">
              <div className="flex-shrink-0 w-9 h-9 rounded-full bg-indigo-600 flex items-center justify-center text-white text-sm font-bold">
                E
              </div>
              <div className="px-4 py-3 rounded-2xl bg-white border border-gray-200 shadow-sm">
                <div className="flex items-center gap-1">
                  <span className="w-2 h-2 rounded-full bg-indigo-400 animate-bounce" style={{ animationDelay: '0ms' }} />
                  <span className="w-2 h-2 rounded-full bg-indigo-400 animate-bounce" style={{ animationDelay: '150ms' }} />
                  <span className="w-2 h-2 rounded-full bg-indigo-400 animate-bounce" style={{ animationDelay: '300ms' }} />
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Scroll anchor */}
        <div ref={messagesEndRef} />
      </div>
    </div>
  );
}
