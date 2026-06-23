import React from 'react';
import { Logo } from '../components/Logo';
import { ThemeToggle } from '../components/ThemeToggle';
import { FeatureGrid } from '../components/FeatureGrid';
import { DemoWidget } from '../components/DemoWidget';

interface AuthLayoutProps {
  children: React.ReactNode;
  activeTab: 'login' | 'signup';
  onTabChange: (tab: 'login' | 'signup') => void;
  showToggle?: boolean;
}

export const AuthLayout: React.FC<AuthLayoutProps> = ({
  children,
  activeTab,
  onTabChange,
  showToggle = true
}) => {
  return (
    <div className="relative min-h-screen w-full flex flex-col lg:flex-row overflow-x-hidden font-sans select-none transition-colors duration-300">
      {/* Background Grid Overlays */}
      <div className="grid-overlay" />
      <div className="glow-overlay-left" />

      {/* Theme Switcher Button */}
      <ThemeToggle />

      {/* LEFT SIDE: Branding and Dashboard Mockup (hidden on mobile) */}
      <div className="hidden lg:flex flex-col justify-between w-[52%] xl:w-[55%] p-12 xl:p-16 z-10 relative border-r border-custom-lightBorder/50 dark:border-custom-darkBorder/40">
        
        {/* Top Header section */}
        <div className="flex flex-col gap-3.5 items-start">
          <Logo subtitle="AI VIDEO INTELLIGENCE PLATFORM" size="md" />
          
          {/* Live Indexing Badge */}
          <div className="flex items-center gap-2 px-3 py-1 rounded-full border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/40 dark:bg-custom-darkCard/40 text-[10px] font-semibold tracking-wider text-neutral-400 dark:text-neutral-500 uppercase select-none backdrop-blur-sm shadow-sm transition-all duration-300">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-primary"></span>
            </span>
            <span>Live • Indexing 1.2M Videos</span>
          </div>
        </div>

        {/* Middle Body section */}
        <div className="my-8 flex flex-col gap-6.5">
          {/* Heading */}
          <h1 className="font-serif text-[42px] xl:text-[50px] font-normal leading-[1.15] text-custom-lightText dark:text-custom-darkText tracking-tight max-w-xl transition-colors duration-300">
            Turn any YouTube video into <span className="font-serif italic text-primary font-normal">searchable intelligence.</span>
          </h1>

          {/* Description */}
          <p className="text-neutral-500 dark:text-neutral-400 text-sm xl:text-base leading-relaxed max-w-xl transition-colors duration-300">
            VideoMind transforms hours of video into knowledge you can chat with, insights you can act on, and reports you can ship — all in seconds.
          </p>

          {/* Animated Interactive Mockup Dashboard Widget */}
          <div className="py-2">
            <DemoWidget />
          </div>
        </div>

        {/* Footer Features section */}
        <div className="flex flex-col gap-2">
          <FeatureGrid />
        </div>
      </div>

      {/* RIGHT SIDE: Authentication Card Area */}
      <div className="flex-1 flex flex-col items-center justify-center p-6 md:p-12 z-10 relative min-h-screen lg:min-h-0">
        
        {/* Container for Centering */}
        <div className="w-full max-w-[390px] flex flex-col gap-4">
          
          {/* Main Card */}
          <div className="glass-panel w-full px-6 py-8 md:px-7 md:py-9 rounded-2xl relative transition-all duration-300 shadow-2xl">
            
            {/* Logo and Description inside Card */}
            <div className="flex flex-col items-center text-center">
              <Logo size="sm" withText={true} />
              <p className="text-[11px] text-neutral-400 dark:text-neutral-500 mt-1.5 tracking-wide font-medium transition-colors duration-300">
                Your AI-powered YouTube intelligence workspace.
              </p>
            </div>

            {/* Auth Slider Tabs */}
            {showToggle && (
              <div className="relative flex w-full bg-neutral-200/50 dark:bg-neutral-800/40 rounded-full p-1 border border-custom-lightBorder dark:border-custom-darkBorder mt-4 mb-5 transition-colors duration-300 select-none">
                <div 
                  className="absolute top-1 bottom-1 bg-primary rounded-full transition-all duration-300 shadow-md shadow-primary/20"
                  style={{ 
                    left: activeTab === 'login' ? '4px' : 'calc(50% - 2px)', 
                    width: 'calc(50% - 2px)' 
                  }}
                />
                <button 
                  onClick={() => onTabChange('login')} 
                  className={`w-1/2 py-1.5 text-xs font-semibold rounded-full z-10 transition-colors duration-300 outline-none ${activeTab === 'login' ? 'text-white' : 'text-neutral-500 dark:text-neutral-400'}`}
                >
                  Login
                </button>
                <button 
                  onClick={() => onTabChange('signup')} 
                  className={`w-1/2 py-1.5 text-xs font-semibold rounded-full z-10 transition-colors duration-300 outline-none ${activeTab === 'signup' ? 'text-white' : 'text-neutral-500 dark:text-neutral-400'}`}
                >
                  Signup
                </button>
              </div>
            )}

            {/* Form Content injection */}
            <div className="relative">
              {children}
            </div>

            {/* PASSWORDLESS · SECURE Divider */}
            <div className="mt-6 flex items-center justify-between gap-4 select-none">
              <div className="h-[1px] bg-custom-lightBorder dark:bg-custom-darkBorder/60 flex-1 transition-colors duration-300" />
              <span className="text-[9px] font-bold tracking-[0.2em] text-neutral-400 dark:text-neutral-500 uppercase leading-none">
                Passwordless · Secure
              </span>
              <div className="h-[1px] bg-custom-lightBorder dark:bg-custom-darkBorder/60 flex-1 transition-colors duration-300" />
            </div>

            {/* Alternative Auth Switch (below divider inside the card) */}
            <div className="text-center mt-4 text-xs select-none">
              {activeTab === 'login' ? (
                <p className="text-neutral-400 dark:text-neutral-500 transition-colors duration-300 font-medium">
                  Don't have an account?{' '}
                  <button 
                    onClick={() => onTabChange('signup')}
                    className="text-custom-lightText dark:text-custom-darkText hover:text-primary dark:hover:text-primary font-semibold transition-colors duration-200 outline-none"
                  >
                    Create Account
                  </button>
                </p>
              ) : (
                <p className="text-neutral-400 dark:text-neutral-500 transition-colors duration-300 font-medium">
                  Already have an account?{' '}
                  <button 
                    onClick={() => onTabChange('login')}
                    className="text-custom-lightText dark:text-custom-darkText hover:text-primary dark:hover:text-primary font-semibold transition-colors duration-200 outline-none"
                  >
                    Login
                  </button>
                </p>
              )}
            </div>
          </div>

          {/* Social Proof Text Below Card */}
          <div className="text-center text-[10px] md:text-[11px] font-sans font-medium text-neutral-400 dark:text-neutral-500 transition-colors duration-300 select-none max-w-sm self-center">
            Trusted by learners, researchers, founders, and professionals.
          </div>
        </div>
      </div>
    </div>
  );
};
