import React from 'react';

interface LogoProps {
  size?: 'sm' | 'md' | 'lg';
  withText?: boolean;
  subtitle?: string;
}

export const Logo: React.FC<LogoProps> = ({ 
  size = 'md', 
  withText = true, 
  subtitle 
}) => {
  const sizeClasses = {
    sm: 'w-6 h-6',
    md: 'w-8 h-8',
    lg: 'w-10 h-10'
  };

  const playIconSizes = {
    sm: 'w-2.5 h-2.5 translate-x-[1px]',
    md: 'w-3.5 h-3.5 translate-x-[1.5px]',
    lg: 'w-4.5 h-4.5 translate-x-[2px]'
  };

  return (
    <div className="flex items-center gap-3 select-none">
      {/* Red Play Circle */}
      <div 
        className={`${sizeClasses[size]} rounded-full bg-primary flex items-center justify-center text-white shadow-[0_0_15px_rgba(255,59,59,0.35)] transition-all duration-300 hover:scale-105`}
      >
        <svg 
          viewBox="0 0 24 24" 
          fill="currentColor" 
          className={`${playIconSizes[size]} text-white`}
        >
          <path d="M8 5v14l11-7z" />
        </svg>
      </div>

      {/* Brand Text */}
      {withText && (
        <div className="flex flex-col">
          <span className="font-serif font-semibold text-lg md:text-xl tracking-tight leading-none text-custom-lightText dark:text-custom-darkText transition-colors duration-300">
            VideoMind AI
          </span>
          {subtitle && (
            <span className="text-[10px] md:text-[11px] font-sans font-medium tracking-[0.08em] uppercase text-neutral-400 dark:text-neutral-500 mt-1 leading-none transition-colors duration-300">
              {subtitle}
            </span>
          )}
        </div>
      )}
    </div>
  );
};
