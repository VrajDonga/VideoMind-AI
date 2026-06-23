import React, { useState, useEffect } from 'react';
import { User, Sun, Moon, Trash2 } from 'lucide-react';
import { useTheme } from '../hooks/useTheme';

interface SettingsViewProps {
  onLogout: () => void;
}

export const SettingsView: React.FC<SettingsViewProps> = ({ onLogout }) => {
  const { theme, toggleTheme } = useTheme();
  const [profile, setProfile] = useState<{ username: string; email: string } | null>(null);
  const [isLoadingProfile, setIsLoadingProfile] = useState(true);
  const [isDeleting, setIsDeleting] = useState(false);

  useEffect(() => {
    const fetchProfile = async () => {
      const token = sessionStorage.getItem('token');
      try {
        const res = await fetch('/api/auth/me', {
          headers: {
            'Authorization': `Bearer ${token}`
          }
        });
        if (res.ok) {
          const data = await res.json();
          setProfile({
            username: data.user.username,
            email: data.user.email
          });
        }
      } catch (err) {
        console.error("Failed to load profile details:", err);
      } finally {
        setIsLoadingProfile(false);
      }
    };
    fetchProfile();
  }, []);

  const handleDeleteAccount = async () => {
    const confirmed = window.confirm("Are you sure you want to permanently delete your account?");
    if (!confirmed) return;

    setIsDeleting(true);
    const token = sessionStorage.getItem('token');
    try {
      const res = await fetch('/api/auth/delete-account', {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (res.ok) {
        onLogout();
      } else {
        const data = await res.json().catch(() => ({}));
        alert(`Error: ${data.detail || 'Failed to delete account.'}`);
      }
    } catch (err) {
      console.error(err);
      alert("Failed to connect to server for account deletion.");
    } finally {
      setIsDeleting(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in pb-8">
      {/* Title block */}
      <div className="text-left space-y-1">
        <h2 className="font-sans text-3xl font-extrabold tracking-tight text-custom-lightText dark:text-custom-darkText transition-colors duration-300">
          Settings
        </h2>
        <p className="text-sm text-neutral-400 dark:text-neutral-500 transition-colors duration-300">
          Manage your account and preferences
        </p>
      </div>

      {/* Settings List Panel */}
      <div className="bg-custom-lightCard dark:bg-custom-darkCard rounded-2xl border border-custom-lightBorder dark:border-custom-darkBorder divide-y divide-custom-lightBorder dark:divide-custom-darkBorder overflow-hidden w-full shadow-sm">
        
        {/* Profile Section (Read-Only) */}
        <div className="p-6 hover:bg-neutral-50/50 dark:hover:bg-neutral-900/5 transition-colors duration-150">
          <div className="flex items-start gap-4">
            <div className="w-10 h-10 rounded-xl bg-red-500/5 dark:bg-red-500/10 border border-red-500/10 dark:border-red-500/20 flex items-center justify-center text-primary flex-shrink-0">
              <User className="w-5 h-5" />
            </div>
            <div className="flex-grow space-y-4">
              <div>
                <h4 className="font-sans font-bold text-[15px] text-custom-lightText dark:text-custom-darkText">
                  Profile Details
                </h4>
                <p className="text-xs text-neutral-400 dark:text-neutral-500 font-medium mt-0.5">
                  Your registered account credentials (Read-Only)
                </p>
              </div>

              {isLoadingProfile ? (
                <div className="flex items-center gap-2 py-2">
                  <div className="w-4 h-4 rounded-full border border-primary border-t-transparent animate-spin" />
                  <span className="text-xs text-neutral-500">Loading profile data...</span>
                </div>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 max-w-xl">
                  <div className="flex flex-col gap-1">
                    <span className="text-[10px] font-bold text-neutral-400 dark:text-neutral-500 uppercase tracking-wide">Username</span>
                    <div className="px-3.5 py-2.5 rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 text-custom-lightText dark:text-custom-darkText font-mono text-xs font-bold select-all">
                      {profile?.username || 'N/A'}
                    </div>
                  </div>
                  <div className="flex flex-col gap-1">
                    <span className="text-[10px] font-bold text-neutral-400 dark:text-neutral-500 uppercase tracking-wide">Email Address</span>
                    <div className="px-3.5 py-2.5 rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 text-custom-lightText dark:text-custom-darkText font-mono text-xs font-bold select-all">
                      {profile?.email || 'N/A'}
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Appearance Section */}
        <div className="p-6 flex items-center justify-between hover:bg-neutral-50/50 dark:hover:bg-neutral-900/5 transition-colors duration-150">
          <div className="flex items-center gap-4">
            <div className="w-10 h-10 rounded-xl bg-red-500/5 dark:bg-red-500/10 border border-red-500/10 dark:border-red-500/20 flex items-center justify-center text-primary flex-shrink-0">
              {theme === 'dark' ? <Moon className="w-5 h-5" /> : <Sun className="w-5 h-5" />}
            </div>
            <div>
              <h4 className="font-sans font-bold text-[15px] text-custom-lightText dark:text-custom-darkText">
                Appearance
              </h4>
              <p className="text-xs text-neutral-400 dark:text-neutral-500 font-medium mt-0.5">
                Currently using {theme} mode
              </p>
            </div>
          </div>
          <button
            onClick={toggleTheme}
            type="button"
            className="px-4 py-2 bg-neutral-100 hover:bg-neutral-200 dark:bg-[#18181A] dark:hover:bg-neutral-800 border border-neutral-200 dark:border-neutral-850 text-neutral-800 dark:text-white rounded-xl text-xs font-semibold transition-all duration-150 cursor-pointer shadow-sm"
          >
            Switch to {theme === 'dark' ? 'Light' : 'Dark'}
          </button>
        </div>

        {/* Delete Account Section */}
        <div className="p-6 flex items-center justify-between hover:bg-neutral-50/50 dark:hover:bg-neutral-900/5 transition-colors duration-150">
          <div className="flex items-center gap-4">
            <div className="w-10 h-10 rounded-xl bg-red-500/5 dark:bg-red-500/10 border border-red-500/10 dark:border-red-500/20 flex items-center justify-center text-primary flex-shrink-0">
              <Trash2 className="w-5 h-5" />
            </div>
            <div>
              <h4 className="font-sans font-bold text-[15px] text-custom-lightText dark:text-custom-darkText">
                Delete Account
              </h4>
              <p className="text-xs text-neutral-400 dark:text-neutral-500 font-medium mt-0.5">
                Permanently remove your account, history, reports, and collections
              </p>
            </div>
          </div>
          <button 
            type="button"
            onClick={handleDeleteAccount}
            disabled={isDeleting}
            className="px-4 py-2 bg-primary hover:bg-primary-hover disabled:bg-neutral-300 dark:disabled:bg-neutral-800 text-white rounded-xl text-xs font-semibold transition-all duration-150 cursor-pointer shadow-sm"
          >
            {isDeleting ? 'Deleting...' : 'Delete'}
          </button>
        </div>

      </div>
    </div>
  );
};
