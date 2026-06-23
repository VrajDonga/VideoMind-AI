import React, { useState, useEffect } from 'react';
import { Youtube, ArrowRight, FolderPlus, VideoOff, FolderKanban, Folder, Pencil, Trash2, X } from 'lucide-react';

interface DashboardViewProps {
  onProcessVideo: (url: string) => void;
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

export const DashboardView: React.FC<DashboardViewProps> = ({ onProcessVideo }) => {
  const [url, setUrl] = useState('');
  const [error, setError] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [processingStep, setProcessingStep] = useState(0);
  const [videos, setVideos] = useState<any[]>([]);
  const [isLoadingVideos, setIsLoadingVideos] = useState(true);

  // Collections States
  const [collections, setCollections] = useState<any[]>([]);
  const [isLoadingCollections, setIsLoadingCollections] = useState(true);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newColName, setNewColName] = useState('');
  const [newColDesc, setNewColDesc] = useState('');
  const [videoToAdd, setVideoToAdd] = useState('');
  
  // View Details Modal States
  const [selectedCol, setSelectedCol] = useState<any | null>(null);
  const [selectedColDetails, setSelectedColDetails] = useState<any | null>(null);
  const [isLoadingColDetails, setIsLoadingColDetails] = useState(false);

  // Edit/Rename Modal States
  const [editingCol, setEditingCol] = useState<any | null>(null);
  const [editColName, setEditColName] = useState('');
  const [editColDesc, setEditColDesc] = useState('');

  const steps = [
    'Connecting to YouTube API...',
    'Downloading audio & transcripts...',
    'Analyzing content with VideoMind AI...',
    'Generating semantic indices...',
    'Extracting chapters & insights...',
    'Ready for verification!'
  ];

  const fetchVideos = async () => {
    const token = sessionStorage.getItem('token');
    try {
      const res = await fetch('/api/video/list', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (res.ok) {
        const data = await res.json();
        setVideos(data);
      }
    } catch (err) {
      console.error("Failed to load processed videos:", err);
    } finally {
      setIsLoadingVideos(false);
    }
  };

  const fetchCollections = async () => {
    const token = sessionStorage.getItem('token');
    try {
      const res = await fetch('/api/collections', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (res.ok) {
        const data = await res.json();
        setCollections(data);
      }
    } catch (err) {
      console.error("Failed to load collections:", err);
    } finally {
      setIsLoadingCollections(false);
    }
  };

  useEffect(() => {
    fetchVideos();
    fetchCollections();
  }, []);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!url.trim()) {
      setError('Please enter a YouTube video URL.');
      return;
    }
    
    // Check if it's a youtube url
    const isYoutube = url.includes('youtube.com') || url.includes('youtu.be');
    if (!isYoutube) {
      setError('Please provide a valid YouTube link.');
      return;
    }

    setError('');
    setIsProcessing(true);
    setProcessingStep(0);

    let apiSuccess = false;
    let apiError = '';

    const token = sessionStorage.getItem('token');
    fetch('/api/video/process', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({ url, reprocess: false })
    }).then(async (res) => {
      const data = await res.json();
      if (res.ok) {
        apiSuccess = true;
      } else {
        if (res.status === 429 || (data.detail && (data.detail.includes('limit reached') || data.detail.includes('quota') || data.detail.includes('RESOURCE_EXHAUSTED')))) {
          apiError = "Daily AI processing limit reached.\nPlease try again later or configure a new Gemini API key.";
        } else {
          apiError = data.detail || 'Failed to analyze video.';
        }
      }
    }).catch(err => {
      console.error(err);
      apiError = 'Connection error. Failed to analyze video.';
    });

    // Beautiful step-by-step progress indicators synchronized with API
    const interval = setInterval(() => {
      setProcessingStep((prev) => {
        if (prev < steps.length - 2) {
          return prev + 1;
        } else if (prev === steps.length - 2) {
          if (apiSuccess) {
            return prev + 1;
          } else if (apiError) {
            clearInterval(interval);
            setIsProcessing(false);
            setError(apiError);
            return prev;
          }
          return prev; // hold at step 4 until API finishes
        } else {
          clearInterval(interval);
          setTimeout(() => {
            setIsProcessing(false);
            onProcessVideo(url);
          }, 600);
          return prev;
        }
      });
    }, 800);
  };

  // Collection Action Handlers
  const handleCreateCollection = async (e: React.FormEvent) => {
    e.preventDefault();
    const nameVal = newColName.trim();
    if (!nameVal) return;
    
    const token = sessionStorage.getItem('token');
    try {
      const res = await fetch('/api/collections', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ name: nameVal, description: newColDesc })
      });
      if (res.ok) {
        setNewColName('');
        setNewColDesc('');
        setShowCreateModal(false);
        fetchCollections();
      } else {
        const data = await res.json().catch(() => ({}));
        alert(data.detail || 'Failed to create collection.');
      }
    } catch (err) {
      console.error(err);
      alert('Error creating collection.');
    }
  };

  const handleUpdateCollection = async (e: React.FormEvent) => {
    e.preventDefault();
    const nameVal = editColName.trim();
    if (!nameVal || !editingCol) return;
    
    const token = sessionStorage.getItem('token');
    try {
      const res = await fetch(`/api/collections/${editingCol.id}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ name: nameVal, description: editColDesc })
      });
      if (res.ok) {
        setEditingCol(null);
        setEditColName('');
        setEditColDesc('');
        fetchCollections();
      } else {
        const data = await res.json().catch(() => ({}));
        alert(data.detail || 'Failed to rename collection.');
      }
    } catch (err) {
      console.error(err);
      alert('Error updating collection.');
    }
  };

  const handleDeleteCollection = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    if (!window.confirm("Are you sure you want to delete this collection? Videos linked to it will not be deleted.")) {
      return;
    }
    const token = sessionStorage.getItem('token');
    try {
      const res = await fetch(`/api/collections/${id}`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (res.ok) {
        fetchCollections();
      } else {
        alert('Failed to delete collection.');
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleOpenCollection = async (col: any) => {
    setSelectedCol(col);
    setIsLoadingColDetails(true);
    const token = sessionStorage.getItem('token');
    try {
      const res = await fetch(`/api/collections/${col.id}`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (res.ok) {
        const details = await res.json();
        setSelectedColDetails(details);
      }
    } catch (err) {
      console.error("Failed to load collection details:", err);
    } finally {
      setIsLoadingColDetails(false);
    }
  };

  const handleAddVideoToCollection = async () => {
    if (!selectedCol) return;
    if (!videoToAdd) {
      alert("Please select a video first.");
      return;
    }
    const token = sessionStorage.getItem('token');
    try {
      const res = await fetch(`/api/collections/${selectedCol.id}/videos`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ video_id: videoToAdd })
      });
      if (res.ok) {
        setVideoToAdd('');
        await fetchCollections();
        await handleOpenCollection(selectedCol);
      } else {
        const data = await res.json().catch(() => ({}));
        alert(`Error: ${data.detail || 'Failed to add video to collection.'}`);
      }
    } catch (err) {
      console.error(err);
      alert("Failed to connect to server.");
    }
  };

  const handleRemoveVideoFromCollection = async (videoId: string) => {
    if (!selectedCol) return;
    const token = sessionStorage.getItem('token');
    try {
      const res = await fetch(`/api/collections/${selectedCol.id}/videos/${videoId}`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (res.ok) {
        await fetchCollections();
        await handleOpenCollection(selectedCol);
      } else {
        const data = await res.json().catch(() => ({}));
        alert(`Error: ${data.detail || 'Failed to remove video.'}`);
      }
    } catch (err) {
      console.error(err);
      alert("Failed to connect to server.");
    }
  };

  const handleMoveVideo = async (videoId: string, targetColId: string) => {
    if (!targetColId || !selectedCol) return;
    const token = sessionStorage.getItem('token');
    try {
      const res = await fetch('/api/collections/move-video', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          video_id: videoId,
          source_collection_id: selectedCol.id,
          target_collection_id: targetColId
        })
      });
      if (res.ok) {
        await fetchCollections();
        await handleOpenCollection(selectedCol);
      } else {
        const data = await res.json().catch(() => ({}));
        alert(`Error: ${data.detail || 'Failed to move video.'}`);
      }
    } catch (err) {
      console.error(err);
      alert("Failed to connect to server.");
    }
  };

  return (
    <div className="space-y-8 animate-fade-in pb-8">
      {/* Hero Banner Section */}
      <div className="relative text-center max-w-2xl mx-auto pt-3 space-y-3">
        <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-primary/5 dark:bg-primary/10 border border-primary/10 dark:border-primary/20 text-[12px] font-bold text-primary shadow-[0_0_15px_rgba(255,59,59,0.08)] select-none">
          <span>YouTube &rarr; searchable intelligence</span>
        </div>
        
        <h2 className="font-serif text-3xl md:text-[48px] font-black tracking-tight text-custom-lightText dark:text-custom-darkText transition-colors duration-300 leading-tight">
          Turn any video into <span className="text-primary">knowledge</span>.
        </h2>
        
        <p className="text-[18px] text-neutral-500 dark:text-neutral-400 font-medium leading-relaxed transition-colors duration-300">
          Paste a YouTube link. Chat with it, summarize it, extract insights, and export reports &mdash; all from one workspace.
        </p>
      </div>

      {/* Primary URL Input Card */}
      <div className="max-w-2xl mx-auto">
        {isProcessing ? (
          <div className="glass-panel p-6 md:p-8 rounded-2xl text-center space-y-5 animate-pulse-slow">
            <div className="relative w-12 h-12 mx-auto">
              <div className="absolute inset-0 rounded-full border-4 border-primary/20 border-t-primary animate-spin" />
              <div className="absolute inset-2 rounded-full border-4 border-primary/10 border-b-primary/60 animate-spin-reverse" />
            </div>
            
            <div className="space-y-1.5">
              <h3 className="font-sans font-bold text-base text-custom-lightText dark:text-custom-darkText">
                Processing Video
              </h3>
              <p className="text-[13px] font-semibold text-neutral-400 dark:text-neutral-500 font-mono transition-all duration-300">
                {steps[processingStep]}
              </p>
            </div>

            {/* Simulated progress indicator */}
            <div className="w-56 mx-auto bg-neutral-200 dark:bg-neutral-800 h-1 rounded-full overflow-hidden">
              <div 
                className="bg-primary h-full transition-all duration-300 ease-out" 
                style={{ width: `${((processingStep + 1) / steps.length) * 100}%` }}
              />
            </div>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="glass-panel p-2 rounded-2xl flex flex-col md:flex-row items-center gap-3 border border-custom-lightBorder dark:border-custom-darkBorder shadow-2xl relative z-10">
            <div className="relative flex-1 w-full flex items-center h-12">
              <Youtube className="absolute left-4 w-4.5 h-4.5 text-neutral-400 dark:text-neutral-500 pointer-events-none" />
              <input
                type="text"
                placeholder="Paste YouTube URL..."
                value={url}
                onChange={(e) => {
                  setUrl(e.target.value);
                  setError('');
                }}
                className="w-full pl-11 pr-4 h-full bg-transparent text-custom-lightText dark:text-custom-darkText placeholder:text-neutral-400 dark:placeholder:text-neutral-600 focus:outline-none text-sm font-semibold"
              />
            </div>
            
            <button
              type="submit"
              className="w-full md:w-auto flex items-center justify-center gap-2 h-12 px-5 bg-primary hover:bg-primary-hover text-white rounded-xl font-bold shadow-lg shadow-primary/25 hover:shadow-primary/35 transition-all duration-300 cursor-pointer text-sm font-sans"
            >
              <span>Analyze Video</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>
        )}

        {error && (
          <div 
            className="text-[13px] text-primary font-bold bg-primary/10 px-3 py-2 rounded-lg border border-primary/20 animate-slide-up mt-3 max-w-sm mx-auto text-center"
            style={{ whiteSpace: 'pre-line' }}
          >
            {error}
          </div>
        )}
      </div>

      {/* Bottom Grid sections (Recent Videos & Collections) */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 max-w-4xl mx-auto pt-4">
        
        {/* Recent Videos */}
        <div className="space-y-3">
          <h3 className="font-sans font-extrabold text-[16px] tracking-tight text-custom-lightText dark:text-custom-darkText border-b border-custom-lightBorder dark:border-custom-darkBorder pb-1.5">
            Recent videos
          </h3>
          
          {isLoadingVideos ? (
            <div className="glass-panel rounded-xl p-6 flex items-center justify-center min-h-[160px]">
              <div className="w-6 h-6 rounded-full border-2 border-primary border-t-transparent animate-spin" />
            </div>
          ) : videos.length === 0 ? (
            <div className="glass-panel rounded-xl p-6 flex flex-col items-center justify-center text-center min-h-[160px] border border-dashed border-custom-lightBorder dark:border-custom-darkBorder">
              <div className="w-9 h-9 rounded-full bg-neutral-100 dark:bg-neutral-900 flex items-center justify-center text-neutral-400 dark:text-neutral-500 mb-3 shadow-sm border border-custom-lightBorder dark:border-custom-darkBorder">
                <VideoOff className="w-4 h-4" />
              </div>
              <h4 className="font-sans font-bold text-[14px] text-custom-lightText dark:text-custom-darkText mb-0.5">
                No videos processed yet
              </h4>
              <p className="text-[13px] text-neutral-400 dark:text-neutral-500 max-w-[200px] leading-relaxed">
                Submit a YouTube link above to start processing and chatting with it.
              </p>
            </div>
          ) : (
            <div className="space-y-2.5 max-h-[300px] overflow-y-auto pr-1">
              {videos.map((video) => (
                <div 
                  key={video.id} 
                  onClick={() => onProcessVideo(video.url)}
                  className="glass-panel rounded-xl p-3 border border-custom-lightBorder dark:border-custom-darkBorder flex items-center gap-3 cursor-pointer hover:bg-neutral-100/50 dark:hover:bg-neutral-900/50 transition-all duration-200"
                >
                  <div className="relative w-24 h-14 rounded-lg bg-neutral-200 dark:bg-neutral-900 border border-custom-lightBorder dark:border-custom-darkBorder flex-shrink-0 overflow-hidden shadow-sm">
                    {video.thumbnail ? (
                      <img src={video.thumbnail} alt={video.title} className="w-full h-full object-cover" />
                    ) : (
                      <div className="w-full h-full bg-gradient-to-tr from-primary/10 to-primary/20 flex items-center justify-center">
                        <Youtube className="w-5 h-5 text-primary/40" />
                      </div>
                    )}
                    {video.duration > 0 && (
                      <span className="absolute bottom-1 right-1 px-1 py-0.5 rounded bg-black/85 text-[8px] text-white font-mono font-bold leading-none">
                        {formatDuration(video.duration)}
                      </span>
                    )}
                  </div>
                  <div className="flex-1 min-w-0">
                    <h4 className="font-sans font-extrabold text-[12px] text-custom-lightText dark:text-custom-darkText leading-snug truncate">
                      {video.title || "Untitled Video"}
                    </h4>
                    <p className="text-[10px] text-neutral-400 dark:text-neutral-500 font-semibold truncate mt-0.5">
                      {video.channel_name || "Unknown Channel"}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Collections */}
        <div className="space-y-3">
          <div className="flex items-center justify-between border-b border-custom-lightBorder dark:border-custom-darkBorder pb-1.5 select-none">
            <h3 className="font-sans font-extrabold text-[16px] tracking-tight text-custom-lightText dark:text-custom-darkText">
              Collections
            </h3>
            <button 
              onClick={() => setShowCreateModal(true)}
              className="text-[10px] uppercase tracking-wider font-bold text-primary flex items-center gap-1 cursor-pointer hover:underline"
            >
              <FolderPlus className="w-3.5 h-3.5" />
              <span>New Collection</span>
            </button>
          </div>

          {isLoadingCollections ? (
            <div className="glass-panel rounded-xl p-6 flex items-center justify-center min-h-[160px]">
              <div className="w-6 h-6 rounded-full border-2 border-primary border-t-transparent animate-spin" />
            </div>
          ) : collections.length === 0 ? (
            <div className="glass-panel rounded-xl p-6 flex flex-col items-center justify-center text-center min-h-[160px] border border-dashed border-custom-lightBorder dark:border-custom-darkBorder">
              <div className="w-9 h-9 rounded-full bg-neutral-100 dark:bg-neutral-900 flex items-center justify-center text-neutral-400 dark:text-neutral-500 mb-3 shadow-sm border border-custom-lightBorder dark:border-custom-darkBorder">
                <FolderKanban className="w-4 h-4" />
              </div>
              <h4 className="font-sans font-bold text-[14px] text-custom-lightText dark:text-custom-darkText mb-0.5">
                No collections created yet
              </h4>
              <p className="text-[13px] text-neutral-400 dark:text-neutral-500 max-w-[200px] leading-relaxed">
                Organize your analyzed videos by grouping them into collections.
              </p>
            </div>
          ) : (
            <div className="space-y-2.5 max-h-[300px] overflow-y-auto pr-1">
              {collections.map((col) => (
                <div 
                  key={col.id} 
                  onClick={() => handleOpenCollection(col)}
                  className="glass-panel rounded-xl p-3 border border-custom-lightBorder dark:border-custom-darkBorder flex items-center justify-between cursor-pointer hover:bg-neutral-100/50 dark:hover:bg-neutral-900/50 transition-all duration-200"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="w-10 h-10 rounded-lg bg-primary/5 dark:bg-primary/10 border border-primary/10 flex items-center justify-center text-primary flex-shrink-0">
                      <Folder className="w-5 h-5 fill-current" />
                    </div>
                    <div className="min-w-0">
                      <h4 className="font-sans font-extrabold text-[12px] text-custom-lightText dark:text-custom-darkText leading-snug truncate">
                        {col.name}
                      </h4>
                      <p className="text-[10px] text-neutral-400 dark:text-neutral-500 font-semibold mt-0.5">
                        {col.video_count} {col.video_count === 1 ? 'video' : 'videos'} • {new Date(col.created_at).toLocaleDateString()}
                      </p>
                    </div>
                  </div>
                  
                  <div className="flex items-center gap-1.5 flex-shrink-0">
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        setEditingCol(col);
                        setEditColName(col.name);
                        setEditColDesc(col.description || '');
                      }}
                      className="p-1 rounded text-neutral-400 hover:text-custom-lightText dark:hover:text-custom-darkText hover:bg-neutral-100 dark:hover:bg-neutral-900 transition-colors cursor-pointer"
                      title="Rename Collection"
                    >
                      <Pencil className="w-3.5 h-3.5" />
                    </button>
                    <button
                      onClick={(e) => handleDeleteCollection(e, col.id)}
                      className="p-1 rounded text-neutral-400 hover:text-primary hover:bg-primary/5 transition-colors cursor-pointer"
                      title="Delete Collection"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

      </div>

      {/* Create Collection Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-fade-in">
          <form onSubmit={handleCreateCollection} className="glass-panel p-6 rounded-2xl w-full max-w-md border border-custom-lightBorder dark:border-custom-darkBorder shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-custom-lightBorder dark:border-custom-darkBorder pb-2">
              <h3 className="font-serif text-lg font-black text-custom-lightText dark:text-custom-darkText">
                Create New Collection
              </h3>
              <button 
                type="button" 
                onClick={() => {
                  setShowCreateModal(false);
                  setNewColName('');
                  setNewColDesc('');
                }}
                className="text-neutral-400 hover:text-custom-lightText dark:hover:text-custom-darkText cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            
            <div className="space-y-3">
              <div className="flex flex-col gap-1">
                <label className="text-[10px] font-bold text-neutral-400 uppercase tracking-wide">Name</label>
                <input
                  type="text"
                  placeholder="e.g. TED Talks"
                  value={newColName}
                  onChange={(e) => setNewColName(e.target.value)}
                  required
                  className="px-3 py-2 rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 text-custom-lightText dark:text-custom-darkText placeholder:text-neutral-400 focus:outline-none text-xs font-semibold"
                />
              </div>
              <div className="flex flex-col gap-1">
                <label className="text-[10px] font-bold text-neutral-400 uppercase tracking-wide">Description</label>
                <textarea
                  placeholder="Collection description..."
                  value={newColDesc}
                  onChange={(e) => setNewColDesc(e.target.value)}
                  rows={3}
                  className="px-3 py-2 rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 text-custom-lightText dark:text-custom-darkText placeholder:text-neutral-400 focus:outline-none text-xs font-semibold"
                />
              </div>
            </div>

            <div className="flex items-center justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => {
                  setShowCreateModal(false);
                  setNewColName('');
                  setNewColDesc('');
                }}
                className="px-4 py-2 border border-custom-lightBorder dark:border-custom-darkBorder bg-transparent hover:bg-neutral-100 dark:hover:bg-neutral-900 rounded-xl text-xs font-bold text-custom-lightText dark:text-custom-darkText transition-all cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-4 py-2 bg-primary hover:bg-primary-hover text-white rounded-xl text-xs font-bold shadow-md shadow-primary/20 transition-all cursor-pointer"
              >
                Create
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Rename/Edit Collection Modal */}
      {editingCol && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-fade-in">
          <form onSubmit={handleUpdateCollection} className="glass-panel p-6 rounded-2xl w-full max-w-md border border-custom-lightBorder dark:border-custom-darkBorder shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-custom-lightBorder dark:border-custom-darkBorder pb-2">
              <h3 className="font-serif text-lg font-black text-custom-lightText dark:text-custom-darkText">
                Rename Collection
              </h3>
              <button 
                type="button" 
                onClick={() => setEditingCol(null)}
                className="text-neutral-400 hover:text-custom-lightText dark:hover:text-custom-darkText cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            
            <div className="space-y-3">
              <div className="flex flex-col gap-1">
                <label className="text-[10px] font-bold text-neutral-400 uppercase tracking-wide">Name</label>
                <input
                  type="text"
                  value={editColName}
                  onChange={(e) => setEditColName(e.target.value)}
                  required
                  className="px-3 py-2 rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 text-custom-lightText dark:text-custom-darkText focus:outline-none text-xs font-semibold"
                />
              </div>
              <div className="flex flex-col gap-1">
                <label className="text-[10px] font-bold text-neutral-400 uppercase tracking-wide">Description</label>
                <textarea
                  value={editColDesc}
                  onChange={(e) => setEditColDesc(e.target.value)}
                  rows={3}
                  className="px-3 py-2 rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 text-custom-lightText dark:text-custom-darkText focus:outline-none text-xs font-semibold"
                />
              </div>
            </div>

            <div className="flex items-center justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setEditingCol(null)}
                className="px-4 py-2 border border-custom-lightBorder dark:border-custom-darkBorder bg-transparent hover:bg-neutral-100 dark:hover:bg-neutral-900 rounded-xl text-xs font-bold text-custom-lightText dark:text-custom-darkText transition-all cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-4 py-2 bg-primary hover:bg-primary-hover text-white rounded-xl text-xs font-bold shadow-md shadow-primary/20 transition-all cursor-pointer"
              >
                Save Changes
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Collection Details / View Videos Modal */}
      {selectedCol && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-fade-in">
          <div className="glass-panel p-6 rounded-2xl w-full max-w-2xl border border-custom-lightBorder dark:border-custom-darkBorder shadow-2xl space-y-4 max-h-[85vh] flex flex-col">
            <div className="flex items-center justify-between border-b border-custom-lightBorder dark:border-custom-darkBorder pb-2 flex-shrink-0">
              <div>
                <h3 className="font-serif text-lg font-black text-custom-lightText dark:text-custom-darkText">
                  Collection: {selectedCol.name}
                </h3>
                {selectedCol.description && (
                  <p className="text-[11px] text-neutral-400 dark:text-neutral-500 font-semibold mt-0.5">
                    {selectedCol.description}
                  </p>
                )}
              </div>
              <button 
                onClick={() => {
                  setSelectedCol(null);
                  setSelectedColDetails(null);
                }}
                className="text-neutral-400 hover:text-custom-lightText dark:hover:text-custom-darkText cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            
            <div className="flex-1 overflow-y-auto min-h-0 py-2">
              {/* Add Video Section */}
              <div className="flex items-center gap-2 mb-4 bg-neutral-50/50 dark:bg-neutral-900/30 p-2.5 rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder flex-shrink-0">
                <span className="text-[10px] font-bold text-neutral-400 dark:text-neutral-500 uppercase tracking-wide whitespace-nowrap">Add video:</span>
                <select
                  value={videoToAdd}
                  onChange={(e) => setVideoToAdd(e.target.value)}
                  className="flex-1 min-w-0 max-w-[70%] px-2.5 py-1.5 rounded-lg border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightBg dark:bg-custom-darkBg text-custom-lightText dark:text-custom-darkText focus:outline-none text-[11px] font-semibold"
                >
                  <option value="">Select Video</option>
                  {videos
                    .filter((v) => !(selectedColDetails?.videos || []).some((cv: any) => cv.id === v.id))
                    .map((v) => (
                      <option key={v.id} value={v.id}>{v.title}</option>
                    ))}
                </select>
                <button
                  type="button"
                  onClick={handleAddVideoToCollection}
                  className="px-3 py-1.5 bg-primary hover:bg-primary-hover text-white rounded-lg text-[11px] font-bold shadow-sm transition-all cursor-pointer flex-shrink-0"
                >
                  Add
                </button>
              </div>

              {isLoadingColDetails ? (
                <div className="flex flex-col items-center justify-center py-12">
                  <div className="w-7 h-7 rounded-full border-2 border-primary border-t-transparent animate-spin mb-2" />
                  <p className="text-xs text-neutral-500 font-semibold">Loading collection videos...</p>
                </div>
              ) : !selectedColDetails || selectedColDetails.videos.length === 0 ? (
                <div className="text-center py-12 text-xs text-neutral-400 font-semibold select-none italic border border-dashed border-custom-lightBorder dark:border-custom-darkBorder rounded-xl">
                  No videos inside this collection.
                </div>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  {selectedColDetails.videos.map((video: any) => (
                    <div 
                      key={video.id} 
                      className="glass-panel rounded-xl p-3 border border-custom-lightBorder dark:border-custom-darkBorder flex items-center justify-between gap-3 hover:bg-neutral-100/50 dark:hover:bg-neutral-900/50 transition-all duration-200"
                    >
                      <div 
                        onClick={() => {
                          setSelectedCol(null);
                          setSelectedColDetails(null);
                          onProcessVideo(video.url);
                        }}
                        className="flex items-center gap-3 cursor-pointer min-w-0 flex-1"
                      >
                        <div className="relative w-20 h-12 rounded-lg bg-neutral-200 dark:bg-neutral-900 border border-custom-lightBorder dark:border-custom-darkBorder flex-shrink-0 overflow-hidden shadow-sm">
                          {video.thumbnail ? (
                            <img src={video.thumbnail} alt={video.title} className="w-full h-full object-cover" />
                          ) : (
                            <div className="w-full h-full bg-gradient-to-tr from-primary/10 to-primary/20 flex items-center justify-center">
                              <Youtube className="w-4 h-4 text-primary/40" />
                            </div>
                          )}
                        </div>
                        <div className="flex-1 min-w-0">
                          <h4 className="font-sans font-extrabold text-[11px] text-custom-lightText dark:text-custom-darkText leading-snug truncate">
                            {video.title || "Untitled Video"}
                          </h4>
                          <p className="text-[9px] text-neutral-400 dark:text-neutral-500 font-semibold truncate mt-0.5">
                            {video.channel_name || "Unknown Channel"}
                          </p>
                        </div>
                      </div>

                      <div className="flex items-center gap-1.5 flex-shrink-0">
                        {/* Move Dropdown */}
                        <select
                          onChange={(e) => {
                            if (e.target.value) {
                              handleMoveVideo(video.id, e.target.value);
                              e.target.value = "";
                            }
                          }}
                          className="px-1.5 py-1 rounded border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightBg dark:bg-custom-darkBg text-custom-lightText dark:text-custom-darkText focus:outline-none text-[10px] font-bold cursor-pointer"
                        >
                          <option value="">Move...</option>
                          {collections.filter(c => c.id !== selectedCol.id).map(c => (
                            <option key={c.id} value={c.id}>{c.name}</option>
                          ))}
                        </select>

                        {/* Delete from Collection Button */}
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            handleRemoveVideoFromCollection(video.id);
                          }}
                          className="p-1 rounded text-neutral-400 hover:text-primary hover:bg-primary/5 transition-colors cursor-pointer"
                          title="Remove from Collection"
                        >
                          <X className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
            
            <div className="flex justify-end pt-2 border-t border-custom-lightBorder dark:border-custom-darkBorder flex-shrink-0">
              <button
                onClick={() => {
                  setSelectedCol(null);
                  setSelectedColDetails(null);
                }}
                className="px-4 py-2 border border-custom-lightBorder dark:border-custom-darkBorder bg-transparent hover:bg-neutral-100 dark:hover:bg-neutral-900 rounded-xl text-xs font-bold text-custom-lightText dark:text-custom-darkText transition-all cursor-pointer"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
