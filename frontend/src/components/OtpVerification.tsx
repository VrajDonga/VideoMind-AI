import React, { useState, useEffect, useRef } from 'react';
import { ArrowRight, CheckCircle2, RefreshCw, XCircle } from 'lucide-react';

interface OtpVerificationProps {
  email: string;
  username?: string;
  isSignup: boolean;
  onSuccess: (data: any) => void;
  onBack: () => void;
  otpSentInitially?: boolean;
}

export const OtpVerification: React.FC<OtpVerificationProps> = ({
  email,
  username,
  isSignup,
  onSuccess,
  onBack,
  otpSentInitially = false
}) => {
  const [otp, setOtp] = useState<string[]>(new Array(6).fill(''));
  const [validityTimer, setValidityTimer] = useState(300); // 5 minutes validity
  const [resendTimer, setResendTimer] = useState(30); // 30 seconds resend cooldown
  const [isSending, setIsSending] = useState(!otpSentInitially);
  const [isResending, setIsResending] = useState(false);
  const [isVerifying, setIsVerifying] = useState(false);
  const [isSuccess, setIsSuccess] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' } | null>(null);
  const inputRefs = useRef<HTMLInputElement[]>([]);
  const hasSentOtp = useRef(false);

  // Helper to trigger Toast alerts
  const showToast = (message: string, type: 'success' | 'error') => {
    setToast({ message, type });
  };

  // Automatically clear Toast alerts after 4 seconds
  useEffect(() => {
    if (toast) {
      const t = setTimeout(() => setToast(null), 4000);
      return () => clearTimeout(t);
    }
  }, [toast]);

  // Send OTP when component mounts (once)
  useEffect(() => {
    if (!otpSentInitially && !hasSentOtp.current) {
      hasSentOtp.current = true;
      sendOtpRequest(false);
    } else if (otpSentInitially) {
      hasSentOtp.current = true;
      setTimeout(() => focusInput(0), 100);
    }
  }, []);

  // Validity and Resend Timer Countdowns
  useEffect(() => {
    let validityInterval: ReturnType<typeof setInterval>;
    if (validityTimer > 0 && !isSending) {
      validityInterval = setInterval(() => {
        setValidityTimer((prev) => prev - 1);
      }, 1000);
    }
    return () => clearInterval(validityInterval);
  }, [validityTimer, isSending]);

  useEffect(() => {
    let resendInterval: ReturnType<typeof setInterval>;
    if (resendTimer > 0 && !isSending) {
      resendInterval = setInterval(() => {
        setResendTimer((prev) => prev - 1);
      }, 1000);
    }
    return () => clearInterval(resendInterval);
  }, [resendTimer, isSending]);

  // Function to call send-otp API
  const sendOtpRequest = async (isResend = false) => {
    if (isResend) {
      setIsResending(true);
    } else {
      setIsSending(true);
    }
    setError(null);

    try {
      const response = await fetch('/api/auth/send-otp', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, is_signup: isSignup }),
      });

      const data = await response.json();

      if (response.ok && data.success) {
        showToast('Verification code sent successfully!', 'success');
        setValidityTimer(300); // Reset validity countdown to 5 minutes
        setResendTimer(30); // Reset resend cooldown to 30 seconds
        setOtp(new Array(6).fill(''));
        setError(null);
        // Autofocus first input after rendering completes
        setTimeout(() => focusInput(0), 100);
      } else {
        const errorMsg = data.detail || 'Failed to send verification code. Please try again.';
        setError(errorMsg);
        showToast(errorMsg, 'error');
      }
    } catch (err) {
      console.error(err);
      setError('Connection error. Failed to send OTP.');
      showToast('Connection error. Failed to send OTP.', 'error');
    } finally {
      setIsSending(false);
      setIsResending(false);
    }
  };

  // Focus helper
  const focusInput = (index: number) => {
    if (inputRefs.current[index]) {
      inputRefs.current[index].focus();
    }
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>, index: number) => {
    const value = e.target.value;
    if (isNaN(Number(value))) return;

    const newOtp = [...otp];
    // Only take the last character entered
    newOtp[index] = value.substring(value.length - 1);
    setOtp(newOtp);
    setError(null);

    // Auto-focus next input
    if (value && index < 5) {
      focusInput(index + 1);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>, index: number) => {
    if (e.key === 'Backspace') {
      const newOtp = [...otp];
      if (!otp[index] && index > 0) {
        // If current value is empty and backspace pressed, clear previous field and focus it
        newOtp[index - 1] = '';
        setOtp(newOtp);
        focusInput(index - 1);
      } else {
        // Clear current field
        newOtp[index] = '';
        setOtp(newOtp);
      }
      setError(null);
    } else if (e.key === 'ArrowLeft' && index > 0) {
      focusInput(index - 1);
    } else if (e.key === 'ArrowRight' && index < 5) {
      focusInput(index + 1);
    }
  };

  const handlePaste = (e: React.ClipboardEvent<HTMLInputElement>) => {
    e.preventDefault();
    const pastedData = e.clipboardData.getData('text').trim();
    if (!/^\d{6}$/.test(pastedData)) return;

    const digits = pastedData.split('');
    setOtp(digits);
    setError(null);
    focusInput(5);
  };

  const handleResend = () => {
    if (resendTimer > 0 || isResending) return;
    sendOtpRequest(true);
  };

  const handleVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    const code = otp.join('');

    if (code.length < 6) {
      setError('Please enter all 6 digits.');
      return;
    }

    if (validityTimer === 0) {
      setError('Verification code has expired. Please request a new one.');
      showToast('Verification code has expired.', 'error');
      return;
    }

    setIsVerifying(true);
    setError(null);

    try {
      const response = await fetch('/api/auth/verify-otp', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, otp: code, is_signup: isSignup, username: isSignup ? username : undefined }),
      });

      const data = await response.json();

      if (response.ok && data.success) {
        showToast('OTP verified successfully!', 'success');
        setIsSuccess(true);
        setTimeout(() => {
          onSuccess(data);
        }, 1200);
      } else {
        const errorMsg = data.detail || 'Invalid verification code.';
        setError(errorMsg);
        showToast(errorMsg, 'error');
      }
    } catch (err) {
      console.error(err);
      setError('Connection error. Verification failed.');
      showToast('Connection error. Verification failed.', 'error');
    } finally {
      setIsVerifying(false);
    }
  };

  if (isSuccess) {
    return (
      <div className="flex flex-col items-center justify-center py-5 text-center animate-fade-in">
        <CheckCircle2 className="w-12 h-12 text-emerald-500 mb-3 animate-bounce" />
        <h3 className="font-serif text-xl font-bold mb-1.5 text-custom-lightText dark:text-custom-darkText">
          {isSignup ? 'Account created successfully' : 'Verification Successful'}
        </h3>
        <p className="text-xs text-neutral-500 dark:text-neutral-400">
          {isSignup ? (username ? `Creating workspace for ${username}...` : 'Creating your workspace...') : 'Logging you in...'}
        </p>
      </div>
    );
  }

  if (isSending) {
    return (
      <div className="flex flex-col items-center justify-center py-8 text-center animate-fade-in w-full">
        {toast && (
          <div className={`fixed top-4 right-4 z-[9999] flex items-center gap-3 px-3.5 py-2.5 rounded-xl shadow-xl border backdrop-blur-md transition-all duration-300 animate-slide-up ${
            toast.type === 'success' 
              ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-600 dark:text-emerald-400' 
              : 'bg-rose-500/10 border-rose-500/20 text-rose-600 dark:text-rose-400'
          }`}>
            {toast.type === 'success' ? (
              <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
            ) : (
              <XCircle className="w-4 h-4 flex-shrink-0" />
            )}
            <span className="text-xs font-semibold tracking-wide">{toast.message}</span>
          </div>
        )}

        <div className="w-10 h-10 rounded-full border-2 border-primary border-t-transparent animate-spin mb-3" />
        <h3 className="font-serif text-lg font-bold mb-1.5 text-custom-lightText dark:text-custom-darkText">
          Sending Verification Code
        </h3>
        <p className="text-xs text-neutral-500 dark:text-neutral-400 max-w-xs leading-relaxed">
          Please wait while we send a 6-digit OTP code to <strong className="text-neutral-700 dark:text-neutral-300">{email}</strong>.
        </p>

        {error && (
          <div className="mt-4 w-full">
            <div className="text-[11px] text-primary font-semibold bg-primary/10 px-3 py-1.5 rounded-lg border border-primary/20 animate-slide-up mb-3 max-w-xs mx-auto">
              {error}
            </div>
            <button
              type="button"
              onClick={onBack}
              className="text-xs font-semibold text-neutral-400 hover:text-custom-lightText dark:hover:text-custom-darkText transition-colors duration-200"
            >
              Go Back
            </button>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="animate-fade-in w-full">
      {/* Toast Notification Container */}
      {toast && (
        <div className={`fixed top-4 right-4 z-[9999] flex items-center gap-3 px-3.5 py-2.5 rounded-xl shadow-xl border backdrop-blur-md transition-all duration-300 animate-slide-up ${
          toast.type === 'success' 
            ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-600 dark:text-emerald-400' 
            : 'bg-rose-500/10 border-rose-500/20 text-rose-600 dark:text-rose-400'
        }`}>
          {toast.type === 'success' ? (
            <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
          ) : (
            <XCircle className="w-4 h-4 flex-shrink-0" />
          )}
          <span className="text-xs font-semibold tracking-wide">{toast.message}</span>
        </div>
      )}

      {/* Title / Description */}
      <div className="mb-5 text-left">
        <h3 className="font-serif text-[22px] font-bold tracking-tight mb-1 text-custom-lightText dark:text-custom-darkText">
          Verify your identity
        </h3>
        <p className="text-xs text-neutral-500 dark:text-neutral-400">
          We sent a 6-digit verification code to <span className="font-medium text-neutral-800 dark:text-neutral-200">{email}</span>.
        </p>
      </div>

      <form onSubmit={handleVerify} className="space-y-4">
        {/* OTP Input Grid */}
        <div className="flex justify-between gap-2">
          {otp.map((digit, index) => (
            <input
              key={index}
              ref={(el) => {
                if (el) inputRefs.current[index] = el;
              }}
              type="text"
              inputMode="numeric"
              pattern="[0-9]*"
              maxLength={1}
              value={digit}
              onChange={(e) => handleChange(e, index)}
              onKeyDown={(e) => handleKeyDown(e, index)}
              onPaste={index === 0 ? handlePaste : undefined}
              className="w-10 h-12 text-center text-lg font-semibold rounded-lg border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/80 dark:bg-custom-darkCard/80 text-custom-lightText dark:text-custom-darkText focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary transition-all duration-200 shadow-sm"
              autoFocus={index === 0}
              disabled={isVerifying}
            />
          ))}
        </div>

        {/* Error message */}
        {error && (
          <div className="text-[11px] text-primary font-semibold bg-primary/10 px-3 py-1.5 rounded-lg border border-primary/20 animate-slide-up">
            {error}
          </div>
        )}

        {/* Timer / Resend Button */}
        <div className="flex items-center justify-between text-[11px] font-semibold px-1">
          <span className="text-neutral-400 dark:text-neutral-500">
            {validityTimer > 0 ? (
              <span>Code expires in <strong className="text-neutral-700 dark:text-neutral-300 font-mono">{`${Math.floor(validityTimer / 60).toString().padStart(2, '0')}:${(validityTimer % 60).toString().padStart(2, '0')}`}</strong></span>
            ) : (
              <span className="text-primary font-semibold">Code expired</span>
            )}
          </span>

          <button
            type="button"
            disabled={resendTimer > 0 || isResending}
            onClick={handleResend}
            className="flex items-center gap-1.5 text-primary hover:text-primary-hover disabled:text-neutral-400 dark:disabled:text-neutral-600 disabled:cursor-not-allowed transition-colors duration-200 cursor-pointer"
          >
            {isResending && <RefreshCw className="w-3 h-3 animate-spin" />}
            {resendTimer > 0 ? `Resend OTP in ${resendTimer}s` : 'Resend OTP'}
          </button>
        </div>

        {/* Submit Button */}
        <button
          type="submit"
          disabled={isVerifying || validityTimer === 0 || otp.some(v => !v)}
          className="w-full flex items-center justify-center gap-2 h-10 bg-primary hover:bg-primary-hover disabled:bg-primary/50 text-white rounded-lg font-bold shadow-lg shadow-primary/25 disabled:shadow-none hover:shadow-primary/35 transition-all duration-300 cursor-pointer disabled:cursor-not-allowed text-xs uppercase tracking-wider animate-fade-in"
        >
          {isVerifying ? (
            <div className="w-4 h-4 rounded-full border-2 border-white border-t-transparent animate-spin" />
          ) : (
            <>
              <span>{isSignup ? 'Verify & Create Account' : 'Verify & Login'}</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </>
          )}
        </button>

        {/* Back Button */}
        <button
          type="button"
          onClick={onBack}
          className="w-full text-center text-xs font-semibold text-neutral-400 dark:text-neutral-500 hover:text-custom-lightText dark:hover:text-custom-darkText transition-colors duration-200 mt-1 cursor-pointer"
        >
          Use a different email address
        </button>
      </form>
    </div>
  );
};
