import React, { useState, useEffect } from 'react';
import { Search, Sun, Moon, Youtube } from 'lucide-react';
import { useTheme } from '../hooks/useTheme';

interface HeaderProps {
  onLogout: () => void;
  onSelectVideo?: (url: string) => void;
}

export const Header: React.FC<HeaderProps> = ({ onLogout, onSelectVideo }) => {
  const { theme, toggleTheme } = useTheme();
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [showResults, setShowResults] = useState(false);

  const username = sessionStorage.getItem('username') || 'Alex Kim';
  const email = sessionStorage.getItem('email') || 'alex.kim@company.com';

  const getInitials = (name: string) => {
    const parts = name.trim().split(/[\s._]+/);
    if (parts.length >= 2) {
      return (parts[0][0] + parts[1][0]).toUpperCase();
    }
    return name.slice(0, 1).toUpperCase();
  };

  const initials = getInitials(username);

  useEffect(() => {
    if (!searchQuery.trim()) {
      setSearchResults([]);
      return;
    }

    const timer = setTimeout(async () => {
      const token = sessionStorage.getItem('token');
      try {
        const res = await fetch(`/api/video/global-search?q=${encodeURIComponent(searchQuery)}`, {
          headers: {
            'Authorization': `Bearer ${token}`
          }
        });
        if (res.ok) {
          const data = await res.json();
          setSearchResults(data);
        }
      } catch (err) {
        console.error("Global search failed:", err);
      }
    }, 300);

    return () => clearTimeout(timer);
  }, [searchQuery]);

  return (
    <header className="h-[60px] border-b border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightBg dark:bg-custom-darkBg flex items-center justify-between px-6 z-30 sticky top-0">
      {/* Title block */}
      <div className="flex flex-col select-none">
        <h1 className="font-sans font-extrabold text-xs tracking-tight text-custom-lightText dark:text-custom-darkText uppercase leading-none">
          AI Video Intelligence Platform
        </h1>
        <span className="text-[10px] font-sans font-semibold text-neutral-400 dark:text-neutral-500 mt-1 leading-none">
          YouTube &rarr; searchable knowledge
        </span>
      </div>

      {/* Global Search Input with dropdown */}
      <div className="hidden md:flex items-center relative w-72 max-w-md">
        <Search className="absolute left-3 w-4 h-4 text-neutral-400 dark:text-neutral-500 pointer-events-none" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          onFocus={() => setShowResults(true)}
          onBlur={() => setTimeout(() => setShowResults(false), 200)}
          placeholder="Search titles, channels, transcripts..."
          className="w-full pl-9 pr-4 py-1.5 h-[36px] rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 text-custom-lightText dark:text-custom-darkText placeholder:text-neutral-400 dark:placeholder:text-neutral-600 focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all duration-300 text-xs font-semibold shadow-sm"
        />

        {/* Search Results Dropdown Overlay */}
        {showResults && searchQuery.trim() !== '' && (
          <div className="absolute top-full left-0 right-0 mt-2 max-h-80 overflow-y-auto glass-panel bg-custom-lightCard/95 dark:bg-custom-darkCard/95 border border-custom-lightBorder dark:border-custom-darkBorder rounded-2xl shadow-2xl z-50 p-1">
            {searchResults.length === 0 ? (
              <div className="p-4 text-center text-xs text-neutral-400 dark:text-neutral-500 font-semibold italic">
                No matching videos found
              </div>
            ) : (
              <div className="flex flex-col gap-0.5">
                {searchResults.map((video) => (
                  <div
                    key={video.id}
                    onClick={() => {
                      if (onSelectVideo) {
                        onSelectVideo(video.url);
                        setSearchQuery('');
                      }
                    }}
                    className="flex items-center gap-3 p-2 rounded-xl hover:bg-neutral-100/50 dark:hover:bg-neutral-900/50 cursor-pointer transition-all duration-150"
                  >
                    <div className="relative w-14 h-9 rounded bg-neutral-200 dark:bg-neutral-900 border border-custom-lightBorder dark:border-custom-darkBorder flex-shrink-0 overflow-hidden shadow-sm">
                      {video.thumbnail ? (
                        <img src={video.thumbnail} alt={video.title} className="w-full h-full object-cover" />
                      ) : (
                        <div className="w-full h-full bg-gradient-to-tr from-primary/10 to-primary/20 flex items-center justify-center">
                          <Youtube className="w-3.5 h-3.5 text-primary/40" />
                        </div>
                      )}
                    </div>
                    <div className="flex-1 min-w-0">
                      <h4 className="font-sans font-extrabold text-[11px] text-custom-lightText dark:text-custom-darkText leading-tight truncate">
                        {video.title || "Untitled Video"}
                      </h4>
                      <p className="text-[9px] text-neutral-400 dark:text-neutral-500 font-semibold truncate mt-0.5">
                        {video.channel_name || "Unknown Channel"}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Right side controls */}
      <div className="flex items-center gap-3.5">
        {/* Theme Toggle Button */}
        <button
          onClick={toggleTheme}
          className="w-9 h-9 rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/80 dark:bg-custom-darkCard/80 hover:bg-neutral-100 dark:hover:bg-neutral-900 text-custom-lightText dark:text-custom-darkText flex items-center justify-center transition-all duration-200 select-none shadow-sm cursor-pointer"
          aria-label="Toggle Theme"
        >
          {theme === 'dark' ? (
            <Sun className="w-4 h-4 text-neutral-400 hover:text-white" />
          ) : (
            <Moon className="w-4 h-4 text-neutral-500 hover:text-black" />
          )}
        </button>

        {/* Profile Avatar / Dropdown Trigger */}
        <div className="relative group">
          <button 
            className="w-9 h-9 rounded-full bg-primary flex items-center justify-center text-white font-sans font-bold text-xs shadow-md shadow-primary/25 cursor-pointer uppercase"
            aria-label="User profile options"
          >
            {initials}
          </button>
          
          {/* Dropdown Menu */}
          <div className="absolute right-0 mt-1.5 w-48 rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard dark:bg-custom-darkCard shadow-2xl p-1.5 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 z-50">
            <div className="px-3.5 py-2.5 border-b border-custom-lightBorder dark:border-custom-darkBorder select-none">
              <p className="text-xs font-bold text-custom-lightText dark:text-custom-darkText leading-none">{username}</p>
              <p className="text-[10px] text-neutral-400 dark:text-neutral-500 mt-1 font-medium truncate">{email}</p>
            </div>
            <button
              onClick={onLogout}
              className="w-full text-left px-3.5 py-2.5 rounded-lg text-xs font-semibold text-primary hover:bg-primary/5 dark:hover:bg-primary/10 transition-colors duration-150 cursor-pointer mt-1"
            >
              Sign Out
            </button>
          </div>
        </div>
      </div>
    </header>
  );
};
