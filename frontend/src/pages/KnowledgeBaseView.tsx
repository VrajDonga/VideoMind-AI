import React, { useState, useRef, useEffect } from 'react';
import { Search, Database, Layers, Filter, X, Play } from 'lucide-react';

interface VideoData {
  id: string;
  url: string;
  title: string;
  channel_name: string;
  duration: number;
  thumbnail: string;
  status: string;
}

export const KnowledgeBaseView: React.FC = () => {
  const [activeSubTab, setActiveSubTab] = useState<'semantic' | 'compare'>('semantic');
  const [searchQuery, setSearchQuery] = useState('');
  const [compareQuery, setCompareQuery] = useState('What do all founders say about product-market fit?');
  const [urlA, setUrlA] = useState('');
  const [urlB, setUrlB] = useState('');
  const [urlC, setUrlC] = useState('');
  const [comparisonResult, setComparisonResult] = useState<string | null>(null);
  const [isComparing, setIsComparing] = useState(false);

  const [availableVideos, setAvailableVideos] = useState<VideoData[]>([]);
  const [isLoadingVideos, setIsLoadingVideos] = useState(true);
  const [searchResults, setSearchResults] = useState<any[] | null>(null);
  const [isSearching, setIsSearching] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);

  // States for search filters
  const [selectedCollection, setSelectedCollection] = useState<string>('');
  const [selectedChannel, setSelectedChannel] = useState<string>('');
  const [selectedTopic, setSelectedTopic] = useState<string>('');
  const [selectedDateRange, setSelectedDateRange] = useState<string>('');
  const [filtersData, setFiltersData] = useState<{
    collections: { id: string; name: string }[];
    channels: string[];
    topics: string[];
  }>({ collections: [], channels: [], topics: [] });

  const searchInputRef = useRef<HTMLInputElement>(null);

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

  useEffect(() => {
    const fetchVideos = async () => {
      setIsLoadingVideos(true);
      const token = sessionStorage.getItem('token');
      try {
        if (!selectedCollection) {
          const res = await fetch('/api/video/list', {
            headers: {
              'Authorization': `Bearer ${token}`
            }
          });
          if (res.ok) {
            const data = await res.json();
            // Filter only completed videos for semantic indexing
            const completed = data.filter((v: any) => v.status === 'completed');
            setAvailableVideos(completed);
          }
        } else {
          const res = await fetch(`/api/collections/${selectedCollection}`, {
            headers: {
              'Authorization': `Bearer ${token}`
            }
          });
          if (res.ok) {
            const data = await res.json();
            const completed = data.videos.filter((v: any) => v.status === 'completed');
            setAvailableVideos(completed);
          }
        }
      } catch (err) {
        console.error("Failed to load processed videos:", err);
      } finally {
        setIsLoadingVideos(false);
      }
    };
    fetchVideos();
  }, [selectedCollection]);

  // Fetch unique search filters
  useEffect(() => {
    const fetchFilters = async () => {
      const token = sessionStorage.getItem('token');
      try {
        const res = await fetch('/api/video/filters', {
          headers: {
            'Authorization': `Bearer ${token}`
          }
        });
        if (res.ok) {
          const data = await res.json();
          setFiltersData(data);
        }
      } catch (err) {
        console.error("Failed to load search filters:", err);
      }
    };
    fetchFilters();
  }, [availableVideos]);

  useEffect(() => {
    if (activeSubTab === 'semantic') {
      const timer = setTimeout(() => {
        searchInputRef.current?.focus();
      }, 100);
      return () => clearTimeout(timer);
    }
  }, [activeSubTab]);

  const handleToggleSelectCatalog = (videoUrl: string) => {
    // Copy the selected video URL link to clipboard
    try {
      navigator.clipboard.writeText(videoUrl);
    } catch (err) {
      console.error('Failed to copy to clipboard', err);
    }

    // If the URL is already in one of the slots, remove it
    if (urlA === videoUrl) {
      setUrlA('');
      setComparisonResult(null);
    } else if (urlB === videoUrl) {
      setUrlB('');
      setComparisonResult(null);
    } else if (urlC === videoUrl) {
      setUrlC('');
      setComparisonResult(null);
    } else {
      // Find first empty slot and populate it
      if (!urlA) {
        setUrlA(videoUrl);
        setComparisonResult(null);
      } else if (!urlB) {
        setUrlB(videoUrl);
        setComparisonResult(null);
      } else if (!urlC) {
        setUrlC(videoUrl);
        setComparisonResult(null);
      }
    }
  };

  const getActiveSelectedCount = () => {
    let count = 0;
    if (urlA.trim()) count++;
    if (urlB.trim()) count++;
    if (urlC.trim()) count++;
    return count;
  };

  const handleSearch = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!searchQuery.trim()) {
      setSearchResults(null);
      setSearchError(null);
      return;
    }
    
    setIsSearching(true);
    setSearchError(null);
    try {
      const token = sessionStorage.getItem('token');
      
      let url = `/api/video/search-kb?q=${encodeURIComponent(searchQuery)}`;
      if (selectedCollection) url += `&collection_id=${encodeURIComponent(selectedCollection)}`;
      if (selectedChannel) url += `&channel=${encodeURIComponent(selectedChannel)}`;
      if (selectedTopic) url += `&topic=${encodeURIComponent(selectedTopic)}`;
      if (selectedDateRange) url += `&date_range=${encodeURIComponent(selectedDateRange)}`;
      
      const res = await fetch(url, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (res.ok) {
        const data = await res.json();
        setSearchResults(data);
        setSearchError(null);
      } else {
        const errData = await res.json().catch(() => ({}));
        const isQuota = res.status === 429 || (errData.detail && (
          errData.detail.includes('limit reached') ||
          errData.detail.includes('quota') ||
          errData.detail.includes('exhausted')
        ));
        if (isQuota) {
          setSearchError("Daily AI processing limit reached.\nPlease try again later or configure a new Gemini API key.");
        } else {
          setSearchError(errData.detail || 'Semantic search failed.');
        }
        setSearchResults([]);
      }
    } catch (err: any) {
      console.error("Semantic search failed:", err);
      const isQuota = err.message && (
        err.message.includes('limit reached') ||
        err.message.includes('quota') ||
        err.message.includes('exhausted')
      );
      if (isQuota) {
        setSearchError("Daily AI processing limit reached.\nPlease try again later or configure a new Gemini API key.");
      } else {
        setSearchError(err.message || 'Semantic search connection error.');
      }
      setSearchResults([]);
    } finally {
      setIsSearching(false);
    }
  };

  // Trigger search when filters change and query is non-empty
  useEffect(() => {
    if (searchQuery.trim()) {
      handleSearch();
    } else {
      setSearchResults(null);
    }
  }, [selectedCollection, selectedChannel, selectedTopic, selectedDateRange]);

  const handleCompare = async () => {
    const activeCount = getActiveSelectedCount();
    if (activeCount === 0) return;
    
    setIsComparing(true);
    setComparisonResult(null);
 
    try {
      const token = sessionStorage.getItem('token');
      const selectedUrls = [urlA, urlB, urlC].filter(u => u.trim());
      
      const res = await fetch('/api/video/compare', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          video_urls: selectedUrls,
          question: compareQuery
        })
      });
      
      if (res.ok) {
        const data = await res.json();
        setComparisonResult(data.response);
      } else {
        const errData = await res.json().catch(() => ({}));
        const isQuota = res.status === 429 || (errData.detail && (
          errData.detail.includes('limit reached') ||
          errData.detail.includes('quota') ||
          errData.detail.includes('exhausted')
        ));
        setComparisonResult(isQuota 
          ? "AI assistant temporarily unavailable because API quota has been reached."
          : `Error: ${errData.detail || 'Failed to compare videos.'}`
        );
      }
    } catch (err: any) {
      const isQuota = err.message && (
        err.message.includes('limit reached') ||
        err.message.includes('quota') ||
        err.message.includes('exhausted')
      );
      setComparisonResult(isQuota 
        ? "AI assistant temporarily unavailable because API quota has been reached."
        : `Network Error: ${err.message || 'Could not connect to backend.'}`
      );
    } finally {
      setIsComparing(false);
    }
  };

  // Helper to render the slot content
  const renderSlot = (slotLabel: string, value: string, setValue: (val: string) => void) => {
    // Try to find if this URL matches one of our catalog videos
    const matchedVideo = availableVideos.find(v => v.url === value.trim());

    return (
      <div className="glass-panel rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder p-4 min-h-[135px] flex flex-col justify-between relative overflow-hidden">
        <div className="flex items-center justify-between border-b border-custom-lightBorder/50 dark:border-custom-darkBorder/50 pb-1.5 select-none">
          <span className="text-[10px] font-bold tracking-wider text-neutral-400 dark:text-neutral-500 uppercase">
            {slotLabel}
          </span>
          {value && (
            <button 
              onClick={() => {
                setValue('');
                setComparisonResult(null);
              }} 
              className="text-neutral-400 hover:text-primary p-0.5 rounded hover:bg-neutral-100 dark:hover:bg-neutral-900 transition-colors duration-150 cursor-pointer"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          )}
        </div>

        {/* Input box inside the slot */}
        <div className="mt-2.5 space-y-1.5">
          <input
            type="text"
            placeholder="Paste video link..."
            value={value}
            onChange={(e) => {
              setValue(e.target.value);
              setComparisonResult(null);
            }}
            className="w-full px-2.5 py-1.5 rounded-lg border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 text-custom-lightText dark:text-custom-darkText placeholder:text-neutral-400 dark:placeholder:text-neutral-600 focus:outline-none text-[11px] font-semibold h-[32px]"
          />

          {/* Display match metadata to look premium, OR default to link display */}
          {value.trim() ? (
            matchedVideo ? (
              <div className="flex items-center gap-2 mt-0.5 animate-fade-in min-w-0">
                {matchedVideo.thumbnail ? (
                  <img src={matchedVideo.thumbnail} alt={matchedVideo.title} className="w-9 h-6 rounded object-cover flex-shrink-0" />
                ) : (
                  <div className="w-9 h-5 rounded bg-gradient-to-tr from-indigo-500 to-indigo-900 flex items-center justify-center flex-shrink-0 text-white font-bold text-[8px] font-mono select-none">
                    {formatDuration(matchedVideo.duration)}
                  </div>
                )}
                <div className="min-w-0 flex-1">
                  <h4 className="text-[10px] font-bold text-custom-lightText dark:text-custom-darkText truncate">
                    {matchedVideo.title}
                  </h4>
                  <p className="text-[8px] text-neutral-400 dark:text-neutral-500 font-bold truncate">
                    {matchedVideo.channel_name}
                  </p>
                </div>
              </div>
            ) : (
              <div className="text-[9px] font-bold text-primary truncate max-w-full font-mono mt-0.5 px-1 bg-primary/5 dark:bg-primary/10 py-0.5 rounded border border-primary/10">
                {value}
              </div>
            )
          ) : (
            <div className="text-[10px] font-semibold text-neutral-400 dark:text-neutral-500 italic mt-0.5 px-1 select-none">
              Pick a video below or paste a link
            </div>
          )}
        </div>
      </div>
    );
  };

  return (
    <div className="space-y-6 animate-fade-in pb-8">
      {/* Title block */}
      <div className="text-left space-y-1 pb-1.5 border-b border-custom-lightBorder dark:border-custom-darkBorder">
        <h2 className="font-serif text-[28px] font-black text-custom-lightText dark:text-custom-darkText transition-colors duration-300">
          Knowledge Base
        </h2>
        <p className="text-[13px] font-semibold text-neutral-400 dark:text-neutral-500 transition-colors duration-300">
          Search across all processed videos or compare them side by side
        </p>
      </div>

      {/* Tabs Row */}
      <div className="flex items-center gap-5 border-b border-custom-lightBorder dark:border-custom-darkBorder pb-px">
        <button
          onClick={() => setActiveSubTab('semantic')}
          className={`pb-2 text-[14px] font-bold tracking-tight select-none relative transition-all duration-200 cursor-pointer ${
            activeSubTab === 'semantic' 
              ? 'text-primary' 
              : 'text-neutral-400 dark:text-neutral-500 hover:text-custom-lightText dark:hover:text-custom-darkText'
          }`}
        >
          Semantic Search
          {activeSubTab === 'semantic' && (
            <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-primary rounded-full" />
          )}
        </button>
        <button
          onClick={() => setActiveSubTab('compare')}
          className={`pb-2 text-[14px] font-bold tracking-tight select-none relative transition-all duration-200 cursor-pointer ${
            activeSubTab === 'compare' 
              ? 'text-primary' 
              : 'text-neutral-400 dark:text-neutral-500 hover:text-custom-lightText dark:hover:text-custom-darkText'
          }`}
        >
          Multi-Video Compare
          {activeSubTab === 'compare' && (
            <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-primary rounded-full" />
          )}
        </button>
      </div>

      {activeSubTab === 'semantic' ? (
        /* Semantic Search View */
        <div className="space-y-5">
          <div className="space-y-3">
            <form onSubmit={handleSearch} className="glass-panel p-2.5 rounded-2xl flex items-center gap-3 border border-custom-lightBorder dark:border-custom-darkBorder shadow-xl h-[56px]">
              <div className="relative flex-1 flex items-center">
                <Search className="absolute left-3.5 w-4 h-4 text-neutral-400 dark:text-neutral-500" />
                <input
                  ref={searchInputRef}
                  type="text"
                  value={searchQuery}
                  onChange={(e) => {
                    setSearchQuery(e.target.value);
                    if (!e.target.value.trim()) {
                      setSearchResults(null);
                    }
                  }}
                  placeholder='Try: "power pose", "testosterone", "stress"'
                  className="w-full pl-[38px] pr-4 bg-transparent text-custom-lightText dark:text-custom-darkText placeholder:text-neutral-400 dark:placeholder:text-neutral-600 focus:outline-none text-sm font-semibold"
                />
              </div>
              <button 
                type="submit"
                className="h-[38px] px-5 bg-primary hover:bg-primary-hover text-white rounded-xl font-bold shadow-lg shadow-primary/25 hover:shadow-primary/35 transition-all duration-300 cursor-pointer text-[13px] font-sans"
              >
                {isSearching ? 'Searching...' : 'Search'}
              </button>
            </form>
 
            {searchError && (
              <div 
                className="text-[13px] text-red-600 dark:text-red-400 font-bold bg-red-500/10 px-3 py-2 rounded-lg border border-red-500/20 animate-slide-up text-center whitespace-pre-line"
                style={{ whiteSpace: 'pre-line' }}
              >
                {searchError}
              </div>
            )}

            <div className="flex flex-wrap items-center gap-2 text-xs text-neutral-500 dark:text-neutral-400 font-semibold px-1 select-none">
              <div className="flex items-center gap-1.5 mr-1 text-neutral-400 dark:text-neutral-500 font-bold uppercase tracking-wider text-[10px]">
                <Filter className="w-3.5 h-3.5" />
                <span>Filters:</span>
              </div>
              
              {/* Collection Filter */}
              <select
                value={selectedCollection}
                onChange={(e) => setSelectedCollection(e.target.value)}
                disabled={filtersData.collections.length === 0}
                className="px-2.5 py-1.5 rounded-lg border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 text-custom-lightText dark:text-custom-darkText hover:bg-neutral-100 dark:hover:bg-neutral-900 transition-colors duration-150 text-[11px] font-bold outline-none cursor-pointer disabled:opacity-55 disabled:cursor-not-allowed"
              >
                <option value="" className="bg-custom-lightCard dark:bg-custom-darkCard text-custom-lightText dark:text-custom-darkText">
                  {filtersData.collections.length === 0 ? "No collections available" : "All Collections"}
                </option>
                {filtersData.collections.map((col) => (
                  <option key={col.id} value={col.id} className="bg-custom-lightCard dark:bg-custom-darkCard text-custom-lightText dark:text-custom-darkText">{col.name}</option>
                ))}
              </select>

              {/* Channel Filter */}
              <select
                value={selectedChannel}
                onChange={(e) => setSelectedChannel(e.target.value)}
                className="px-2.5 py-1.5 rounded-lg border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 text-custom-lightText dark:text-custom-darkText hover:bg-neutral-100 dark:hover:bg-neutral-900 transition-colors duration-150 text-[11px] font-bold outline-none cursor-pointer"
              >
                <option value="" className="bg-custom-lightCard dark:bg-custom-darkCard text-custom-lightText dark:text-custom-darkText">All Channels</option>
                {filtersData.channels.map((chan) => (
                  <option key={chan} value={chan} className="bg-custom-lightCard dark:bg-custom-darkCard text-custom-lightText dark:text-custom-darkText">{chan}</option>
                ))}
              </select>

              {/* Topic Filter */}
              <select
                value={selectedTopic}
                onChange={(e) => setSelectedTopic(e.target.value)}
                className="px-2.5 py-1.5 rounded-lg border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 text-custom-lightText dark:text-custom-darkText hover:bg-neutral-100 dark:hover:bg-neutral-900 transition-colors duration-150 text-[11px] font-bold outline-none cursor-pointer"
              >
                <option value="" className="bg-custom-lightCard dark:bg-custom-darkCard text-custom-lightText dark:text-custom-darkText">All Topics</option>
                {filtersData.topics.map((top) => (
                  <option key={top} value={top} className="bg-custom-lightCard dark:bg-custom-darkCard text-custom-lightText dark:text-custom-darkText">{top}</option>
                ))}
              </select>

              {/* Date Filter */}
              <select
                value={selectedDateRange}
                onChange={(e) => setSelectedDateRange(e.target.value)}
                className="px-2.5 py-1.5 rounded-lg border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 text-custom-lightText dark:text-custom-darkText hover:bg-neutral-100 dark:hover:bg-neutral-900 transition-colors duration-150 text-[11px] font-bold outline-none cursor-pointer"
              >
                <option value="" className="bg-custom-lightCard dark:bg-custom-darkCard text-custom-lightText dark:text-custom-darkText">All Time</option>
                <option value="30days" className="bg-custom-lightCard dark:bg-custom-darkCard text-custom-lightText dark:text-custom-darkText">Last 30 Days</option>
                <option value="90days" className="bg-custom-lightCard dark:bg-custom-darkCard text-custom-lightText dark:text-custom-darkText">Last 90 Days</option>
              </select>
            </div>
          </div>
          {isLoadingVideos ? (
            <div className="flex flex-col items-center justify-center py-20 w-full">
              <div className="w-8 h-8 rounded-full border-2 border-primary border-t-transparent animate-spin mb-3" />
              <p className="text-xs text-neutral-500 font-semibold">Loading knowledge database...</p>
            </div>
          ) : availableVideos.length === 0 ? (
            /* Empty State */
            <div className="glass-panel rounded-2xl p-10 flex flex-col items-center justify-center text-center min-h-[250px] border border-dashed border-custom-lightBorder dark:border-custom-darkBorder max-w-4xl mx-auto shadow-sm animate-fade-in">
              <div className="w-10 h-10 rounded-full bg-neutral-100 dark:bg-neutral-900 flex items-center justify-center text-neutral-400 dark:text-neutral-500 mb-4 shadow-sm border border-custom-lightBorder dark:border-custom-darkBorder">
                <Database className="w-5 h-5" />
              </div>
              <h3 className="font-sans font-extrabold text-base text-custom-lightText dark:text-custom-darkText mb-1.5">
                Your knowledge base is empty
              </h3>
              <p className="text-xs text-neutral-400 dark:text-neutral-500 max-w-xs leading-relaxed mb-4 font-medium">
                Once you analyze videos on the Dashboard, they will be indexed here for semantic searching and comparisons.
              </p>
              <div className="flex items-center gap-1.5 text-[11px] font-bold text-neutral-400 dark:text-neutral-500 bg-neutral-100 dark:bg-neutral-900 px-2.5 py-1 rounded-lg border border-custom-lightBorder dark:border-custom-darkBorder select-none">
                <Layers className="w-3.5 h-3.5" />
                <span>0 Videos Indexed</span>
              </div>
            </div>
          ) : searchResults !== null ? (
            /* Search Results State */
            <div className="space-y-4 animate-fade-in">
              <div className="flex items-center justify-between">
                <h3 className="font-sans font-bold text-[11px] uppercase tracking-wider text-neutral-400 dark:text-neutral-500 select-none">
                  Search Results for "{searchQuery}" ({searchResults.length} matches)
                </h3>
                <button
                  onClick={() => {
                    setSearchQuery('');
                    setSearchResults(null);
                  }}
                  className="text-xs font-bold text-primary hover:underline"
                >
                  Clear Results
                </button>
              </div>
              
              {searchResults.length === 0 ? (
                <div className="glass-panel p-10 rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder text-center text-xs text-neutral-500 font-semibold">
                  No matching excerpts found. Try searching for "power pose", "testosterone", or "stress".
                </div>
              ) : (
                <div className="space-y-3.5">
                  {searchResults.map((result: any) => (
                    <div 
                      key={result.video_id}
                      className="glass-panel p-4 rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder space-y-3 hover:shadow-md transition-shadow duration-200"
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div className="flex items-center gap-3">
                          {result.thumbnail && (
                            <img src={result.thumbnail} alt={result.video_title} className="w-16 aspect-video rounded object-cover flex-shrink-0 border border-custom-lightBorder dark:border-custom-darkBorder" />
                          )}
                          <div>
                            <h4 className="text-xs font-extrabold text-custom-lightText dark:text-custom-darkText leading-snug">
                              {result.video_title}
                            </h4>
                            <p className="text-[10px] text-neutral-400 dark:text-neutral-500 font-bold mt-0.5">
                              {result.channel_name}
                            </p>
                          </div>
                        </div>
                        <span className="text-[10px] font-bold text-primary bg-primary/10 px-2 py-0.5 rounded-full select-none">
                          Similarity: {result.score.toFixed(2)}
                        </span>
                      </div>
                      <div className="p-3 bg-neutral-50 dark:bg-neutral-900/50 rounded-lg border border-custom-lightBorder/50 dark:border-custom-darkBorder/50 text-[11px] text-custom-lightText dark:text-custom-darkText italic leading-relaxed whitespace-pre-wrap font-medium">
                        "{result.excerpt}"
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            /* Catalog State (Default) */
            <div className="space-y-4 animate-fade-in">
              <div className="flex items-center justify-between select-none">
                <h3 className="font-sans font-bold text-[11px] uppercase tracking-wider text-neutral-400 dark:text-neutral-500">
                  Currently Indexed Videos
                </h3>
                <div className="flex items-center gap-1.5 text-[11px] font-bold text-neutral-400 dark:text-neutral-500 bg-neutral-100 dark:bg-neutral-900 px-2.5 py-1 rounded-lg border border-custom-lightBorder dark:border-custom-darkBorder">
                  <Layers className="w-3.5 h-3.5" />
                  <span>{availableVideos.length} Videos Indexed</span>
                </div>
              </div>
              
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {availableVideos.map((video) => (
                  <div 
                    key={video.id}
                    className="glass-panel p-3.5 rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder flex items-center gap-3.5"
                  >
                    {video.thumbnail ? (
                      <img src={video.thumbnail} alt={video.title} className="w-20 aspect-video rounded object-cover flex-shrink-0 border border-custom-lightBorder dark:border-custom-darkBorder" />
                    ) : (
                      <div className="w-20 aspect-video rounded bg-gradient-to-tr from-indigo-600 to-indigo-900 flex items-center justify-center flex-shrink-0 text-white font-bold text-[8px] font-mono select-none">
                        {formatDuration(video.duration)}
                      </div>
                    )}
                    <div className="min-w-0 flex-1">
                      <h4 className="text-[11px] font-bold text-custom-lightText dark:text-custom-darkText truncate" title={video.title}>
                        {video.title}
                      </h4>
                      <p className="text-[9px] text-neutral-400 dark:text-neutral-500 font-bold mt-0.5 truncate">
                        {video.channel_name}
                      </p>
                      <span className="inline-block text-[8px] font-extrabold uppercase tracking-wide px-1.5 py-0.5 bg-emerald-50 dark:bg-emerald-950/20 text-emerald-600 rounded border border-emerald-500/10 mt-2 select-none">
                        Completed & Indexed
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      ) : (
        /* Multi-Video Compare View */
        <div className="space-y-6">
          <p className="text-[13px] font-semibold text-neutral-400 dark:text-neutral-500 select-none">
            Select up to 3 videos to compare and ask a combined question.
          </p>

          {/* Video Comparison Slots Grid */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 animate-fade-in">
            {renderSlot('VIDEO A', urlA, setUrlA)}
            {renderSlot('VIDEO B', urlB, setUrlB)}
            {renderSlot('VIDEO C (OPTIONAL)', urlC, setUrlC)}
          </div>

          {/* Catalog of Available Videos */}
          <div className="space-y-3">
            <h3 className="font-sans font-bold text-[11px] uppercase tracking-wider text-neutral-400 dark:text-neutral-500 select-none">
              Available processed videos
            </h3>
            {isLoadingVideos ? (
              <div className="flex flex-col items-center justify-center py-10">
                <div className="w-8 h-8 rounded-full border-2 border-primary border-t-transparent animate-spin mb-2" />
                <p className="text-xs text-neutral-500">Loading catalog...</p>
              </div>
            ) : availableVideos.length === 0 ? (
              <div className="glass-panel p-6 rounded-xl border border-dashed border-custom-lightBorder dark:border-custom-darkBorder text-center text-xs text-neutral-400 italic">
                No processed videos available in database yet.
              </div>
            ) : (
              <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
                {availableVideos.map((video) => {
                  const isSelected = urlA === video.url || urlB === video.url || urlC === video.url;
                  return (
                    <button
                      key={video.id}
                      onClick={() => handleToggleSelectCatalog(video.url)}
                      className={`glass-panel p-2.5 rounded-xl border flex flex-col text-left justify-between hover:bg-neutral-50/50 dark:hover:bg-neutral-900/10 hover:-translate-y-0.5 transition-all duration-300 relative group cursor-pointer ${
                        isSelected
                          ? 'border-primary ring-2 ring-primary/20'
                          : 'border-custom-lightBorder dark:border-custom-darkBorder'
                      }`}
                    >
                      {/* Video Thumbnail Area */}
                      <div className="w-full aspect-video rounded-lg bg-neutral-100 dark:bg-neutral-900 flex items-center justify-center relative overflow-hidden select-none">
                        {video.thumbnail ? (
                          <img src={video.thumbnail} alt={video.title} className="absolute inset-0 w-full h-full object-cover" />
                        ) : null}
                        <Play className="w-4 h-4 text-white/80 opacity-0 group-hover:opacity-100 transition-opacity duration-200 relative z-10" />
                        <span className="absolute bottom-1 right-1 px-1 py-0.5 rounded bg-black/80 text-[8px] text-white font-mono leading-none font-bold z-10">
                          {formatDuration(video.duration)}
                        </span>
                      </div>

                      <div className="mt-2.5 space-y-0.5 min-w-0">
                        <h4 className="text-[10px] font-bold text-custom-lightText dark:text-custom-darkText leading-tight line-clamp-2">
                          {video.title}
                        </h4>
                        <p className="text-[8px] text-neutral-400 dark:text-neutral-500 font-bold truncate">
                          {video.channel_name}
                        </p>
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          {/* Query Question Textarea */}
          <div className="space-y-3 pt-3 border-t border-custom-lightBorder dark:border-custom-darkBorder">
            <div className="flex flex-col gap-1.5">
              <label htmlFor="compare-query" className="text-[11px] font-bold text-neutral-400 dark:text-neutral-500 uppercase tracking-wide">
                Ask a combined question
              </label>
              <textarea
                id="compare-query"
                rows={2}
                value={compareQuery}
                onChange={(e) => setCompareQuery(e.target.value)}
                placeholder="Ask a question comparing key insights across selected videos..."
                className="w-full p-3 rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 text-custom-lightText dark:text-custom-darkText placeholder:text-neutral-400 dark:placeholder:text-neutral-600 focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all duration-300 text-xs font-semibold"
              />
            </div>

            <button
              onClick={handleCompare}
              disabled={getActiveSelectedCount() === 0 || isComparing}
              className="w-full h-10 bg-primary hover:bg-primary-hover disabled:bg-primary/50 text-white rounded-xl font-bold shadow-lg shadow-primary/20 hover:shadow-primary/35 transition-all duration-300 cursor-pointer disabled:cursor-not-allowed text-xs font-sans uppercase tracking-wider"
            >
              {isComparing ? (
                <div className="flex items-center justify-center gap-2">
                  <div className="w-4 h-4 rounded-full border-2 border-white border-t-transparent animate-spin" />
                  <span>Comparing...</span>
                </div>
              ) : (
                `Compare ${getActiveSelectedCount()} videos`
              )}
            </button>
          </div>

          {/* Comparison Output Report */}
          {comparisonResult && (
            <div className="glass-panel p-5 rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder shadow-inner animate-slide-up space-y-3">
              <div className="flex items-center justify-between border-b border-custom-lightBorder/50 dark:border-custom-darkBorder/50 pb-1.5 select-none">
                <span className="text-[10px] font-bold tracking-wider text-primary uppercase">
                  Synthesized Comparison
                </span>
                <span className="text-[9px] font-bold text-neutral-400 dark:text-neutral-500 font-mono">
                  VideoMind AI Synthesis
                </span>
              </div>
              <div className="text-[12px] text-custom-lightText dark:text-custom-darkText leading-relaxed whitespace-pre-wrap font-medium">
                {comparisonResult}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
