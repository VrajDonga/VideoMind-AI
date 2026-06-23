import React, { useState, useEffect } from 'react';
import { Sparkles } from 'lucide-react';

export const DemoWidget: React.FC = () => {
  const [dots, setDots] = useState('...');

  // Simple animation for the generative report loading dots
  useEffect(() => {
    const interval = setInterval(() => {
      setDots((prev) => (prev.length >= 3 ? '.' : prev + '.'));
    }, 600);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="w-full max-w-xl rounded-2xl border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 shadow-xl backdrop-blur-md overflow-hidden select-none transition-all duration-300">
      {/* Browser Window Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-custom-lightBorder dark:border-custom-darkBorder bg-white/20 dark:bg-black/25">
        {/* macOS Controls */}
        <div className="flex items-center gap-1.5">
          <div className="w-3 h-3 rounded-full bg-[#FF5F56] opacity-80" />
          <div className="w-3 h-3 rounded-full bg-[#FFBD2E] opacity-80" />
          <div className="w-3 h-3 rounded-full bg-[#27C93F] opacity-80" />
        </div>

        {/* Address Bar */}
        <div className="flex items-center gap-2 px-3 py-1 rounded-md bg-custom-lightCard/80 dark:bg-custom-darkCard/80 border border-custom-lightBorder dark:border-custom-darkBorder text-[11px] text-neutral-400 dark:text-neutral-500 font-mono w-60 md:w-72 truncate">
          <span className="text-primary">
            <svg viewBox="0 0 24 24" fill="currentColor" className="w-3 h-3 inline mr-1 -mt-[2px]">
              <path d="M23 12s-4-6-11-6-11 6-11 6 4 6 11 6 11-6 11-6zM12 15.5c-1.93 0-3.5-1.57-3.5-3.5s1.57-3.5 3.5-3.5 3.5 1.57 3.5 3.5-1.57 3.5-3.5 3.5z" />
            </svg>
          </span>
          youtube.com/watch?v=stanford-cs224n
        </div>

        {/* Timestamp Badge */}
        <div className="text-[10px] px-2 py-0.5 rounded bg-neutral-200/50 dark:bg-neutral-800/50 border border-custom-lightBorder dark:border-custom-darkBorder text-neutral-500 dark:text-neutral-400 font-mono">
          01:42:11
        </div>
      </div>

      {/* Chat Body */}
      <div className="p-5 flex flex-col gap-4 text-xs leading-relaxed">
        {/* User Query Bubble */}
        <div className="self-end max-w-[85%] bg-primary text-white px-4.5 py-2.5 rounded-2xl rounded-tr-none shadow-[0_4px_12px_rgba(255,59,59,0.2)] font-medium text-[13px] animate-fade-in">
          Summarize the key insights from this Stanford NLP lecture.
        </div>

        {/* AI Answer Bubble */}
        <div className="flex gap-3 items-start max-w-[90%] self-start animate-fade-in" style={{ animationDelay: '0.2s' }}>
          {/* AI Sparkle Circular Icon */}
          <div className="w-8 h-8 rounded-full bg-red-100 dark:bg-[#201010] border border-red-200/50 dark:border-red-900/30 flex items-center justify-center flex-shrink-0 shadow-sm">
            <Sparkles className="w-4 h-4 text-primary animate-pulse" />
          </div>

          <div className="bg-custom-lightCard/90 dark:bg-custom-darkCard/90 border border-custom-lightBorder dark:border-custom-darkBorder text-custom-lightText dark:text-custom-darkText px-4 py-3 rounded-2xl rounded-tl-none shadow-sm">
            Three core themes emerged: attention mechanisms, transfer learning, and emergent reasoning.
          </div>
        </div>

        {/* Generating report loader */}
        <div className="flex items-center gap-2.5 ml-11 text-neutral-400 dark:text-neutral-500 font-medium text-[11px] select-none animate-fade-in" style={{ animationDelay: '0.4s' }}>
          <div className="flex gap-1.5 items-center">
            <span className="w-1.5 h-1.5 rounded-full bg-primary animate-bounce" style={{ animationDelay: '0s' }} />
            <span className="w-1.5 h-1.5 rounded-full bg-primary animate-bounce" style={{ animationDelay: '0.15s' }} />
            <span className="w-1.5 h-1.5 rounded-full bg-primary animate-bounce" style={{ animationDelay: '0.3s' }} />
          </div>
          <span>VideoMind is generating a report{dots}</span>
        </div>
      </div>
    </div>
  );
};
