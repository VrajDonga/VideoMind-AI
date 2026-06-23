import React, { useState } from 'react';
import { AuthLayout } from '../layouts/AuthLayout';
import { OtpVerification } from '../components/OtpVerification';
import { ArrowRight, User, Mail } from 'lucide-react';

interface SignupProps {
  onTabChange: (tab: 'login' | 'signup') => void;
  onSignupSuccess: () => void;
}

export const Signup: React.FC<SignupProps> = ({ onTabChange, onSignupSuccess }) => {
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [isOtpSent, setIsOtpSent] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  
  const [usernameError, setUsernameError] = useState('');
  const [emailError, setEmailError] = useState('');

  const isValidEmail = (val: string) => {
    const pattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return pattern.test(val);
  };

  const handleUsernameChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value.trim();
    setUsername(val);
    if (val && val.length < 3) {
      setUsernameError('Username must be at least 3 characters.');
    } else {
      setUsernameError('');
    }
  };

  const handleEmailChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value;
    setEmail(val);
    if (val && !isValidEmail(val)) {
      setEmailError('Please enter a valid email address.');
    } else {
      setEmailError('');
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    let hasError = false;

    if (!username) {
      setUsernameError('Username is required.');
      hasError = true;
    } else if (username.length < 3) {
      setUsernameError('Username must be at least 3 characters.');
      hasError = true;
    }

    if (!email) {
      setEmailError('Email address is required.');
      hasError = true;
    } else if (!isValidEmail(email)) {
      setEmailError('Please enter a valid email address.');
      hasError = true;
    }

    if (hasError) return;

    setIsLoading(true);
    setUsernameError('');
    setEmailError('');
    try {
      const response = await fetch('/api/auth/send-otp', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, is_signup: true }),
      });
      const data = await response.json();
      if (response.ok && data.success) {
        setIsOtpSent(true);
      } else {
        const errorMsg = data.detail || 'Failed to send verification code.';
        if (errorMsg.toLowerCase().includes('username')) {
          setUsernameError(errorMsg);
        } else {
          setEmailError(errorMsg);
        }
      }
    } catch (err) {
      console.error(err);
      setEmailError('Connection error. Failed to send OTP.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleSuccess = (data: any) => {
    sessionStorage.setItem('token', data.token);
    sessionStorage.setItem('username', data.user.username);
    sessionStorage.setItem('email', data.user.email);
    onSignupSuccess();
  };

  const isButtonEnabled = 
    username && 
    username.length >= 3 && 
    email && 
    isValidEmail(email) && 
    !usernameError && 
    !emailError;

  return (
    <AuthLayout
      activeTab="signup"
      onTabChange={onTabChange}
      showToggle={!isOtpSent}
    >
      {!isOtpSent ? (
        <div className="animate-fade-in w-full">
          {/* Welcome Text block inside Card */}
          <div className="mb-5 text-left">
            <h2 className="font-serif text-[22px] font-bold tracking-tight text-custom-lightText dark:text-custom-darkText transition-colors duration-300">
              Create your workspace
            </h2>
            <p className="text-[13px] text-neutral-400 dark:text-neutral-500 mt-0.5 transition-colors duration-300">
              A one-time code keeps your account passwordless and secure.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {/* Username Field */}
            <div className="flex flex-col gap-1.5">
              <label 
                htmlFor="username" 
                className="text-[12px] font-semibold text-neutral-500 dark:text-neutral-400 uppercase tracking-wide select-none"
              >
                Username
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-neutral-400 dark:text-neutral-500">
                  <User className="w-4 h-4" />
                </div>
                <input
                  type="text"
                  id="username"
                  placeholder="e.g. alex.kim"
                  value={username}
                  onChange={handleUsernameChange}
                  className={`w-full pl-9 pr-4 h-10 rounded-lg border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 text-custom-lightText dark:text-custom-darkText placeholder:text-neutral-400 dark:placeholder:text-neutral-600 focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-all duration-300 text-xs font-semibold shadow-sm ${
                    usernameError ? 'border-primary/50 ring-2 ring-primary/15' : ''
                  }`}
                  disabled={isLoading}
                />
              </div>
              {usernameError && (
                <span className="text-[11px] text-primary font-medium animate-slide-up">
                  {usernameError}
                </span>
              )}
            </div>

            {/* Email Field */}
            <div className="flex flex-col gap-1.5">
              <label 
                htmlFor="email" 
                className="text-[12px] font-semibold text-neutral-500 dark:text-neutral-400 uppercase tracking-wide select-none"
              >
                Email address
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-neutral-400 dark:text-neutral-500">
                  <Mail className="w-4 h-4" />
                </div>
                <input
                  type="email"
                  id="email"
                  placeholder="you@company.com"
                  value={email}
                  onChange={handleEmailChange}
                  className={`w-full pl-9 pr-4 h-10 rounded-lg border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 text-custom-lightText dark:text-custom-darkText placeholder:text-neutral-400 dark:placeholder:text-neutral-600 focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-all duration-300 text-xs font-semibold shadow-sm ${
                    emailError ? 'border-primary/50 ring-2 ring-primary/15' : ''
                  }`}
                  autoComplete="email"
                  disabled={isLoading}
                />
              </div>
              {emailError && (
                <span className="text-[11px] text-primary font-medium animate-slide-up">
                  {emailError}
                </span>
              )}
            </div>

            {/* Submit Button */}
            <button
              type="submit"
              disabled={isLoading}
              className={`w-full flex items-center justify-center gap-2 h-10 px-4 rounded-lg font-bold text-xs uppercase tracking-wider transition-all duration-300 outline-none select-none cursor-pointer mt-1 ${
                isButtonEnabled
                  ? 'bg-primary text-white hover:bg-primary-hover shadow-lg shadow-primary/25 hover:shadow-primary/35'
                  : 'bg-primary/20 dark:bg-primary/10 text-primary-lightMuted/50 dark:text-primary-muted/50 border border-primary/10 dark:border-primary/5 cursor-not-allowed'
              }`}
            >
              {isLoading ? (
                <div className="w-4 h-4 rounded-full border-2 border-current border-t-transparent animate-spin" />
              ) : (
                <>
                  <span className={`${isButtonEnabled ? 'text-white' : 'text-primary/40 dark:text-primary-muted'}`}>Send OTP</span>
                  <ArrowRight className={`w-3.5 h-3.5 transition-transform duration-300 ${isButtonEnabled ? 'translate-x-0 text-white' : 'text-primary/40 dark:text-primary-muted'}`} />
                </>
              )}
            </button>
          </form>
        </div>
      ) : (
        <OtpVerification
          email={email}
          username={username}
          isSignup={true}
          onSuccess={handleSuccess}
          onBack={() => setIsOtpSent(false)}
          otpSentInitially={true}
        />
      )}
    </AuthLayout>
  );
};
