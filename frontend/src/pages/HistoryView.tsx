import React, { useState, useEffect } from 'react';
import { Search, Clock, Trash2, Play, AlertCircle, Calendar } from 'lucide-react';

interface VideoHistoryItem {
  id: string;
  title: string;
  channel_name: string;
  thumbnail: string;
  status: string;
  created_at: string;
  published_date: string;
  duration: number;
  url: string;
}

interface HistoryViewProps {
  onOpenVideo: (url: string) => void;
}

const formatDuration = (seconds: number) => {
  if (!seconds) return '0:00';
  const hrs = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  const secs = seconds % 60;
  if (hrs > 0) {
    return `${hrs}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  }
  return `${mins}:${secs.toString().padStart(2, '0')}`;
};

const formatDate = (dateStr: string) => {
  if (!dateStr) return '';
  try {
    const d = new Date(dateStr);
    return d.toLocaleDateString(undefined, {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  } catch (e) {
    return dateStr;
  }
};

const renderStatusBadge = (status: string) => {
  switch (status) {
    case 'completed':
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-emerald-500/10 text-emerald-500 border border-emerald-500/20 select-none">
          Completed
        </span>
      );
    case 'processing':
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-blue-500/10 text-blue-500 border border-blue-500/20 animate-pulse select-none">
          Processing
        </span>
      );
    case 'transcript_failed':
    case 'failed':
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-amber-500/10 text-amber-500 border border-amber-500/20 select-none">
          Transcript Failed
        </span>
      );
    case 'metadata_only':
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-neutral-500/10 text-neutral-500 border border-neutral-500/20 select-none">
          Metadata Only
        </span>
      );
    case 'error':
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-red-500/10 text-red-500 border border-red-500/20 select-none">
          Error
        </span>
      );
    default:
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-neutral-500/10 text-neutral-500 border border-neutral-500/20 select-none">
          {status}
        </span>
      );
  }
};

export const HistoryView: React.FC<HistoryViewProps> = ({ onOpenVideo }) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [videos, setVideos] = useState<VideoHistoryItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isDeletingId, setIsDeletingId] = useState<string | null>(null);

  const fetchHistory = async () => {
    const token = sessionStorage.getItem('token');
    try {
      const res = await fetch('/api/history', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (res.ok) {
        const data = await res.json();
        setVideos(data);
      }
    } catch (err) {
      console.error("Failed to load history:", err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, []);

  const handleDeleteVideo = async (videoId: string) => {
    if (!window.confirm("Are you sure you want to delete this video and all related chunks, vector entries, and summaries?")) {
      return;
    }
    
    setIsDeletingId(videoId);
    const token = sessionStorage.getItem('token');
    try {
      const res = await fetch(`/api/history/${videoId}`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (res.ok) {
        // Remove from UI state
        setVideos((prev) => prev.filter((v) => v.id !== videoId));
      } else {
        const data = await res.json().catch(() => ({}));
        alert(`Error: ${data.detail || 'Failed to delete video.'}`);
      }
    } catch (err) {
      console.error("Delete failed:", err);
      alert("Failed to connect to server for deletion.");
    } finally {
      setIsDeletingId(null);
    }
  };

  // Filter videos based on title or channel name in real time
  const filteredVideos = videos.filter((video) => {
    const matchesQuery = 
      (video.title || '').toLowerCase().includes(searchQuery.toLowerCase()) ||
      (video.channel_name || '').toLowerCase().includes(searchQuery.toLowerCase());
    return matchesQuery;
  });

  return (
    <div className="space-y-6 animate-fade-in pb-8">
      {/* Title block */}
      <div className="text-left space-y-1 pb-1.5 border-b border-custom-lightBorder dark:border-custom-darkBorder">
        <h2 className="font-serif text-[28px] font-black text-custom-lightText dark:text-custom-darkText transition-colors duration-300">
          History
        </h2>
        <p className="text-[13px] font-semibold text-neutral-400 dark:text-neutral-500 transition-colors duration-300">
          Every video processed in your workspace
        </p>
      </div>

      {/* Search Bar */}
      <div className="relative w-full max-w-md">
        <Search className="absolute left-3 w-4 h-4 text-neutral-400 dark:text-neutral-500 top-1/2 -translate-y-1/2" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Search history..."
          className="w-full pl-9 pr-4 h-9 rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 text-custom-lightText dark:text-custom-darkText placeholder:text-neutral-400 dark:placeholder:text-neutral-600 focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all duration-300 text-xs font-semibold shadow-sm"
        />
      </div>

      {isLoading ? (
        <div className="flex flex-col items-center justify-center py-20 w-full">
          <div className="w-8 h-8 rounded-full border-2 border-primary border-t-transparent animate-spin mb-3" />
          <p className="text-xs text-neutral-500 font-semibold">Loading history...</p>
        </div>
      ) : videos.length === 0 ? (
        /* Empty State */
        <div className="glass-panel rounded-2xl p-10 flex flex-col items-center justify-center text-center min-h-[250px] border border-dashed border-custom-lightBorder dark:border-custom-darkBorder max-w-4xl mx-auto shadow-sm animate-fade-in">
          <div className="w-10 h-10 rounded-full bg-neutral-100 dark:bg-neutral-900 flex items-center justify-center text-neutral-400 dark:text-neutral-500 mb-4 shadow-sm border border-custom-lightBorder dark:border-custom-darkBorder">
            <Clock className="w-5 h-5" />
          </div>
          
          <h3 className="font-sans font-extrabold text-base text-custom-lightText dark:text-custom-darkText mb-1.5">
            No processed videos yet
          </h3>
          
          <p className="text-xs text-neutral-400 dark:text-neutral-500 max-w-xs leading-relaxed font-medium">
            Analyze YouTube links on the Dashboard to see your video history here.
          </p>
        </div>
      ) : filteredVideos.length === 0 ? (
        /* No Search Matches State */
        <div className="glass-panel rounded-2xl p-10 flex flex-col items-center justify-center text-center min-h-[180px] border border-custom-lightBorder dark:border-custom-darkBorder max-w-4xl mx-auto shadow-sm animate-fade-in">
          <AlertCircle className="w-8 h-8 text-neutral-400 dark:text-neutral-500 mb-3" />
          <h3 className="font-sans font-bold text-sm text-custom-lightText dark:text-custom-darkText mb-1">
            No results match your search
          </h3>
          <p className="text-xs text-neutral-400 dark:text-neutral-500 font-medium">
            Try a different keyword or clear the search query.
          </p>
        </div>
      ) : (
        /* History Items List */
        <div className="space-y-3.5 max-w-5xl mx-auto">
          {filteredVideos.map((video) => (
            <div 
              key={video.id}
              className="glass-panel p-4 rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 hover:shadow-md transition-all duration-300"
            >
              {/* Left Content (Thumbnail & Title/Details) */}
              <div className="flex items-center gap-4 min-w-0 flex-1">
                {/* Thumbnail */}
                <div className="relative w-28 sm:w-36 aspect-video rounded-lg bg-neutral-200 dark:bg-neutral-900 border border-custom-lightBorder dark:border-custom-darkBorder overflow-hidden shadow-sm flex-shrink-0">
                  {video.thumbnail ? (
                    <img src={video.thumbnail} alt={video.title} className="w-full h-full object-cover" />
                  ) : (
                    <div className="w-full h-full bg-gradient-to-tr from-primary/10 to-primary/20 flex items-center justify-center">
                      <Clock className="w-6 h-6 text-primary/40" />
                    </div>
                  )}
                  {video.duration > 0 && (
                    <span className="absolute bottom-1 right-1 px-1 py-0.5 rounded bg-black/80 text-[9px] text-white font-mono font-bold leading-none select-none">
                      {formatDuration(video.duration)}
                    </span>
                  )}
                </div>

                {/* Details */}
                <div className="min-w-0 space-y-1">
                  <h4 className="font-sans font-extrabold text-[14px] text-custom-lightText dark:text-custom-darkText leading-snug line-clamp-2">
                    {video.title || "Untitled Video"}
                  </h4>
                  <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1 text-[11px] text-neutral-400 dark:text-neutral-500 font-semibold">
                    <span className="truncate max-w-[150px]">{video.channel_name || "Unknown Channel"}</span>
                    <span className="hidden sm:inline text-neutral-300 dark:text-neutral-700 select-none">•</span>
                    <span className="flex items-center gap-1">
                      <Calendar className="w-3 h-3 text-neutral-400" />
                      {formatDate(video.created_at)}
                    </span>
                  </div>
                  <div className="pt-1">
                    {renderStatusBadge(video.status)}
                  </div>
                </div>
              </div>

              {/* Right Content (Actions) */}
              <div className="flex items-center gap-2 w-full sm:w-auto justify-end sm:justify-start flex-shrink-0 border-t sm:border-t-0 border-custom-lightBorder/50 dark:border-custom-darkBorder/50 pt-3 sm:pt-0">
                <button
                  onClick={() => onOpenVideo(video.url)}
                  disabled={video.status !== 'completed' && video.status !== 'transcript_failed' && video.status !== 'failed' && video.status !== 'metadata_only'}
                  className="flex items-center gap-1.5 px-3.5 py-1.5 h-8 bg-neutral-100 hover:bg-neutral-200 dark:bg-neutral-900 dark:hover:bg-neutral-800 text-custom-lightText dark:text-custom-darkText disabled:opacity-40 disabled:cursor-not-allowed rounded-lg text-xs font-bold transition-all cursor-pointer"
                >
                  <Play className="w-3.5 h-3.5 fill-current" />
                  <span>Open Video</span>
                </button>
                <button
                  onClick={() => handleDeleteVideo(video.id)}
                  disabled={isDeletingId === video.id}
                  className="flex items-center justify-center w-8 h-8 rounded-lg text-neutral-400 dark:text-neutral-500 hover:text-primary hover:bg-primary/5 border border-transparent hover:border-primary/10 transition-all cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
                  title="Delete Video"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
