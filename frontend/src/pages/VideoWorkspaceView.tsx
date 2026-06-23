import React, { useState, useRef, useEffect } from 'react';
import { 
  ArrowLeft, 
  MessageSquare, 
  Send, 
  FileText, 
  Lightbulb, 
  PlayCircle,
  ExternalLink,
  Folder,
  X
} from 'lucide-react';

interface VideoWorkspaceViewProps {
  videoUrl: string;
  onBack: () => void;
}

interface Message {
  sender: 'user' | 'assistant';
  text: string;
  time: string;
}

export const VideoWorkspaceView: React.FC<VideoWorkspaceViewProps> = ({ videoUrl, onBack }) => {
  const [activeTab, setActiveTab] = useState<'quick' | 'detailed' | 'executive'>('quick');
  const [messages, setMessages] = useState<Message[]>([
    {
      sender: 'assistant',
      text: 'Hello! I have fully processed this video. Ask me anything about its transcripts, core arguments, or key moments.',
      time: 'Just now'
    }
  ]);
  const [inputVal, setInputVal] = useState('');
  const [videoInfo, setVideoInfo] = useState<any | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const [allCollections, setAllCollections] = useState<any[]>([]);
  const [videoCollections, setVideoCollections] = useState<string[]>([]);

  const fetchAllCollections = async () => {
    const token = sessionStorage.getItem('token');
    try {
      const res = await fetch('/api/collections', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (res.ok) {
        const data = await res.json();
        setAllCollections(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    fetchAllCollections();
  }, []);

  useEffect(() => {
    if (videoInfo) {
      setVideoCollections(videoInfo.collection_ids || []);
    }
  }, [videoInfo]);

  const [isExportingPdf, setIsExportingPdf] = useState(false);
  const [isExportingDocx, setIsExportingDocx] = useState(false);

  const handleExportPdf = async () => {
    if (!videoInfo) return;
    setIsExportingPdf(true);
    const token = sessionStorage.getItem('token');
    try {
      const res = await fetch(`/api/video/${videoInfo.id}/export/pdf`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (res.ok) {
        const disposition = res.headers.get('Content-Disposition');
        let filename = 'Video_Intelligence_Report.pdf';
        if (disposition && disposition.indexOf('attachment') !== -1) {
          const filenameRegex = /filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/;
          const matches = filenameRegex.exec(disposition);
          if (matches != null && matches[1]) { 
            filename = matches[1].replace(/['"]/g, '');
          }
        }
        
        const blob = await res.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = filename;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
      } else {
        const errJson = await res.json().catch(() => ({}));
        alert(`Error: ${errJson.error || errJson.detail || 'Failed to export PDF.'}`);
      }
    } catch (err) {
      console.error(err);
      alert('Error exporting PDF.');
    } finally {
      setIsExportingPdf(false);
    }
  };

  const handleExportDocx = async () => {
    if (!videoInfo) return;
    setIsExportingDocx(true);
    const token = sessionStorage.getItem('token');
    try {
      const res = await fetch(`/api/reports/docx/${videoInfo.id}`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (res.ok) {
        const disposition = res.headers.get('Content-Disposition');
        let filename = 'Video_Intelligence_Report.docx';
        if (disposition && disposition.indexOf('attachment') !== -1) {
          const filenameRegex = /filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/;
          const matches = filenameRegex.exec(disposition);
          if (matches != null && matches[1]) { 
            filename = matches[1].replace(/['"]/g, '');
          }
        }
        
        const blob = await res.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = filename;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
      } else {
        const errJson = await res.json().catch(() => ({}));
        alert(`Error: ${errJson.error || 'Failed to export DOCX.'}`);
      }
    } catch (err) {
      console.error(err);
      alert('Error exporting DOCX.');
    } finally {
      setIsExportingDocx(false);
    }
  };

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

  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchVideoDetails = async () => {
      const token = sessionStorage.getItem('token');
      try {
        const res = await fetch(`/api/video/details?url=${encodeURIComponent(videoUrl)}`, {
          headers: {
            'Authorization': `Bearer ${token}`
          }
        });
        if (res.ok) {
          const data = await res.json();
          const isQuota = data.summary && (
            data.summary.includes('limit reached') || 
            data.summary.includes('quota') || 
            data.summary.includes('exhausted')
          );
          if (data.status === 'failed' && !isQuota) {
            setError(data.summary || 'Video processing failed. Missing transcript, summary, or chunks.');
          } else {
            setVideoInfo(data);
          }
        } else {
          const errJson = await res.json().catch(() => ({}));
          setError(errJson.detail || errJson.error || 'Failed to load video details.');
        }
      } catch (err: any) {
        console.error("Failed to load video details:", err);
        setError(err.message || 'Network error.');
      } finally {
        setIsLoading(false);
      }
    };
    fetchVideoDetails();
  }, [videoUrl]);

  // Extract video ID from URL if possible for mock details
  const getMockTitle = (url: string) => {
    if (url.includes('v=')) {
      const parts = url.split('v=');
      if (parts[1]) {
        const id = parts[1].substring(0, 5).toUpperCase();
        return `VideoMind Workspace: Analysis #${id}`;
      }
    }
    return 'The Future of AI Agents — Building Autonomous Systems';
  };

  const videoTitle = getMockTitle(videoUrl);

  // Parse structured summary from DB
  let parsedSummary = { quick: [] as string[], detailed: [] as any[], executive: "" };
  try {
    if (videoInfo?.summary && !videoInfo.summary.includes('limit reached') && !videoInfo.summary.includes('quota') && !videoInfo.summary.includes('exhausted')) {
      parsedSummary = JSON.parse(videoInfo.summary);
    }
  } catch (e) {
    console.error("Failed to parse summary JSON:", e);
  }

  const isQuotaError = videoInfo?.status === 'failed' && videoInfo?.summary && (
    videoInfo.summary.includes('limit reached') || 
    videoInfo.summary.includes('quota') || 
    videoInfo.summary.includes('exhausted')
  );

  const quickList = isQuotaError
    ? ["Summary generation unavailable because AI quota has been exhausted."]
    : (parsedSummary.quick && parsedSummary.quick.length > 0
        ? parsedSummary.quick
        : [
            "No Quick Summary available yet.",
            "Ensure the video has been successfully transcribed to generate key highlights."
          ]);

  const detailedList = isQuotaError
    ? [{ title: "Summary Generation Unavailable", desc: "Summary generation unavailable because AI quota has been exhausted." }]
    : (parsedSummary.detailed && parsedSummary.detailed.length > 0
        ? parsedSummary.detailed
        : [
            { title: "Overview", desc: "No Detailed Summary available yet." }
          ]);

  const executiveText = isQuotaError
    ? "Summary generation unavailable because AI quota has been exhausted."
    : (parsedSummary.executive || "No Executive Summary available yet.");

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputVal.trim()) return;

    const userMsg: Message = {
      sender: 'user',
      text: inputVal,
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    setMessages((prev) => [...prev, userMsg]);
    const questionText = inputVal;
    setInputVal('');

    try {
      const token = sessionStorage.getItem('token');
      const res = await fetch(`/api/video/${videoInfo.id}/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ question: questionText })
      });
      
      if (res.ok) {
        const data = await res.json();
        const assistantMsg: Message = {
          sender: 'assistant',
          text: data.response,
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        };
        setMessages((prev) => [...prev, assistantMsg]);
      } else {
        const errData = await res.json().catch(() => ({}));
        const isQuota = res.status === 429 || (errData.detail && (
          errData.detail.includes('limit reached') ||
          errData.detail.includes('quota') ||
          errData.detail.includes('exhausted')
        ));
        const assistantMsg: Message = {
          sender: 'assistant',
          text: isQuota 
            ? "AI assistant temporarily unavailable because API quota has been reached." 
            : `Error: ${errData.detail || 'Failed to retrieve answer.'}`,
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        };
        setMessages((prev) => [...prev, assistantMsg]);
      }
    } catch (err: any) {
      const isQuota = err.message && (
        err.message.includes('limit reached') ||
        err.message.includes('quota') ||
        err.message.includes('exhausted')
      );
      const assistantMsg: Message = {
        sender: 'assistant',
        text: isQuota
          ? "AI assistant temporarily unavailable because API quota has been reached."
          : `Network error: ${err.message || 'Could not connect to server.'}`,
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      };
      setMessages((prev) => [...prev, assistantMsg]);
    }
  };

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20 w-full animate-fade-in">
        <div className="w-10 h-10 rounded-full border-2 border-primary border-t-transparent animate-spin mb-4" />
        <p className="text-sm font-semibold text-neutral-500">Loading workspace intelligence...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="glass-panel p-8 rounded-2xl text-center space-y-5 max-w-lg mx-auto my-12 border border-custom-lightBorder dark:border-custom-darkBorder animate-slide-up">
        <div className="w-12 h-12 rounded-full bg-red-500/10 border border-red-500/20 text-red-500 flex items-center justify-center mx-auto">
          <X className="w-6 h-6" />
        </div>
        <div className="space-y-2">
          <h3 className="font-sans font-bold text-base text-custom-lightText dark:text-custom-darkText">
            Video Workspace Error
          </h3>
          <p className="text-xs font-semibold text-neutral-400 dark:text-neutral-500 leading-relaxed text-center px-4">
            {error}
          </p>
        </div>
        <button
          onClick={onBack}
          className="inline-flex items-center gap-2 px-4 py-2 bg-neutral-100 hover:bg-neutral-200 dark:bg-neutral-900 dark:hover:bg-neutral-800 text-xs font-bold text-custom-lightText dark:text-custom-darkText rounded-lg transition-colors cursor-pointer"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Dashboard</span>
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-5 animate-fade-in pb-8">
      {/* Header bar */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-custom-lightBorder dark:border-custom-darkBorder pb-3">
        <button
          onClick={onBack}
          className="inline-flex items-center gap-2 text-xs font-bold text-neutral-400 dark:text-neutral-500 hover:text-custom-lightText dark:hover:text-custom-darkText select-none cursor-pointer self-start"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Dashboard</span>
        </button>

        <div className="flex items-center gap-2">
          <div className="relative flex items-center">
            <Folder className="w-3.5 h-3.5 text-neutral-400 absolute left-2.5 pointer-events-none" />
            <select
              value=""
              onChange={async (e) => {
                const colId = e.target.value;
                if (!colId) return;
                const token = sessionStorage.getItem('token');
                const isLinked = videoCollections.includes(colId);
                
                if (isLinked) {
                  try {
                    const res = await fetch(`/api/collections/${colId}/videos/${videoInfo.id}`, {
                      method: 'DELETE',
                      headers: {
                        'Authorization': `Bearer ${token}`
                      }
                    });
                    if (res.ok) {
                      setVideoCollections(prev => prev.filter(id => id !== colId));
                    }
                  } catch (err) {
                    console.error(err);
                  }
                } else {
                  try {
                    const res = await fetch(`/api/collections/${colId}/videos`, {
                      method: 'POST',
                      headers: {
                        'Content-Type': 'application/json',
                        'Authorization': `Bearer ${token}`
                      },
                      body: JSON.stringify({ video_id: videoInfo.id })
                    });
                    if (res.ok) {
                      setVideoCollections(prev => [...prev, colId]);
                    }
                  } catch (err) {
                    console.error(err);
                  }
                }
              }}
              className="pl-8 pr-8 py-1.5 rounded-lg border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 text-xs font-bold text-custom-lightText dark:text-custom-darkText focus:outline-none transition-colors duration-150 cursor-pointer appearance-none outline-none h-[32px]"
            >
              <option value="" className="text-neutral-400">Manage Collections...</option>
              {allCollections.map((col) => {
                const inCol = videoCollections.includes(col.id);
                return (
                  <option key={col.id} value={col.id} className="text-custom-lightText dark:text-custom-darkText bg-custom-lightCard dark:bg-custom-darkCard font-semibold">
                    {inCol ? '✓ ' : '+ '} {col.name}
                  </option>
                );
              })}
            </select>
            <div className="pointer-events-none absolute right-2.5 text-neutral-400 font-mono text-[9px] select-none">▼</div>
          </div>

          <button
            onClick={handleExportPdf}
            disabled={isExportingPdf || !videoInfo}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 hover:bg-neutral-100 dark:hover:bg-neutral-900 text-xs font-bold text-custom-lightText dark:text-custom-darkText transition-colors duration-150 h-[32px] cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <FileText className="w-3.5 h-3.5 text-primary" />
            <span>{isExportingPdf ? 'Exporting PDF...' : 'Export PDF'}</span>
          </button>

          <button
            onClick={handleExportDocx}
            disabled={isExportingDocx || !videoInfo}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 hover:bg-neutral-100 dark:hover:bg-neutral-900 text-xs font-bold text-custom-lightText dark:text-custom-darkText transition-colors duration-150 h-[32px] cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <FileText className="w-3.5 h-3.5 text-blue-500" />
            <span>{isExportingDocx ? 'Exporting DOCX...' : 'Export DOCX'}</span>
          </button>

          <a
            href={videoUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 hover:bg-neutral-100 dark:hover:bg-neutral-900 text-xs font-bold text-custom-lightText dark:text-custom-darkText transition-colors duration-150 h-[32px]"
          >
            <span>Open on YouTube</span>
            <ExternalLink className="w-3.5 h-3.5" />
          </a>
        </div>
      </div>

      {/* Main Grid: Left panel (Video player & Chat), Right panel (Insights & Reports) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* Left Column: Video Info & Chat (Col span 7) */}
        <div className="lg:col-span-7 space-y-5 flex flex-col">
          {/* Video Metadata Card */}
          <div className="glass-panel rounded-xl p-4 border border-custom-lightBorder dark:border-custom-darkBorder flex flex-col md:flex-row gap-4">
            {/* Play Button Mock Icon Box */}
            <div className="w-full md:w-36 h-20 rounded-lg bg-neutral-100 dark:bg-neutral-900 border border-custom-lightBorder dark:border-custom-darkBorder flex flex-col items-center justify-center relative overflow-hidden select-none">
              {videoInfo?.thumbnail ? (
                <img src={videoInfo.thumbnail} alt={videoInfo.title} className="absolute inset-0 w-full h-full object-cover opacity-80" />
              ) : null}
              <PlayCircle className="w-8 h-8 text-primary animate-pulse relative z-10" />
              {videoInfo?.duration ? (
                <span className="absolute bottom-1.5 right-1.5 px-1 py-0.5 rounded bg-black/85 text-[9px] text-white font-mono font-bold leading-none z-10">
                  {formatDuration(videoInfo.duration)}
                </span>
              ) : (
                <span className="absolute bottom-1.5 right-1.5 px-1 py-0.5 rounded bg-black/85 text-[9px] text-white font-mono font-bold leading-none z-10">
                  12:34
                </span>
              )}
            </div>

            <div className="flex-1 flex flex-col justify-between py-0.5">
              <div>
                <h3 className="font-sans font-extrabold text-[16px] text-custom-lightText dark:text-custom-darkText leading-snug">
                  {videoInfo?.title || videoTitle}
                </h3>
                <p className="text-xs text-neutral-400 dark:text-neutral-500 font-semibold mt-1">
                  Channel: {videoInfo?.channel_name || 'Lex Fridman Podcast'}
                </p>
              </div>
              <div className="text-[9px] text-neutral-400 dark:text-neutral-500 font-bold uppercase tracking-wider mt-3">
                {videoInfo?.status === 'completed' ? 'Processed & Indexed Successfully' : `Status: ${videoInfo?.status || 'Unknown'}`}
              </div>
            </div>
          </div>

          {/* Chat Container */}
          <div className="glass-panel rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder flex-1 flex flex-col min-h-[380px]">
            {/* Chat header */}
            <div className="px-4 py-3 border-b border-custom-lightBorder dark:border-custom-darkBorder flex items-center gap-2">
              <MessageSquare className="w-4 h-4 text-primary" />
              <h4 className="font-sans font-bold text-xs uppercase tracking-wider text-custom-lightText dark:text-custom-darkText">
                Chat Assistant
              </h4>
            </div>

            {/* Scrollable chat messages area */}
            <div className="flex-1 overflow-y-auto p-4 space-y-3 max-h-[300px]">
              {messages.map((msg, index) => {
                const isUser = msg.sender === 'user';
                return (
                  <div
                    key={index}
                    className={`flex flex-col max-w-[80%] ${
                      isUser ? 'ml-auto items-end' : 'mr-auto items-start'
                    }`}
                  >
                    <div
                      className={`px-3.5 py-2.5 rounded-xl text-xs font-medium leading-relaxed shadow-sm ${
                        isUser
                          ? 'bg-primary text-white rounded-tr-none'
                          : 'bg-neutral-100 dark:bg-neutral-900 border border-custom-lightBorder dark:border-custom-darkBorder text-custom-lightText dark:text-custom-darkText rounded-tl-none'
                      }`}
                    >
                      {msg.text}
                    </div>
                    <span className="text-[9px] text-neutral-400 dark:text-neutral-500 mt-1 font-bold">
                      {msg.time}
                    </span>
                  </div>
                );
              })}
              <div ref={messagesEndRef} />
            </div>

            {/* Input Form */}
            <form 
              onSubmit={handleSend}
              className="p-3 border-t border-custom-lightBorder dark:border-custom-darkBorder flex items-center gap-2.5"
            >
              <input
                type="text"
                value={inputVal}
                onChange={(e) => setInputVal(e.target.value)}
                placeholder="Ask anything about this video..."
                className="flex-1 px-3.5 py-2 rounded-lg border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 text-custom-lightText dark:text-custom-darkText placeholder:text-neutral-400 dark:placeholder:text-neutral-600 focus:outline-none text-xs font-semibold shadow-inner h-[38px]"
              />
              <button
                type="submit"
                className="w-9 h-9 bg-primary hover:bg-primary-hover text-white rounded-lg shadow-md shadow-primary/20 hover:shadow-primary/30 transition-all duration-300 flex items-center justify-center cursor-pointer"
              >
                <Send className="w-3.5 h-3.5" />
              </button>
            </form>
          </div>
        </div>

        {/* Right Column: Insights & Reports (Col span 5) */}
        <div className="lg:col-span-5 space-y-5">
          {/* Tab Selection */}
          <div className="flex border-b border-custom-lightBorder dark:border-custom-darkBorder pb-px">
            <button
              onClick={() => setActiveTab('quick')}
              className={`flex-1 py-2 text-[11px] md:text-[12px] font-bold uppercase tracking-wider select-none relative transition-all duration-200 cursor-pointer ${
                activeTab === 'quick' 
                  ? 'text-primary' 
                  : 'text-neutral-400 dark:text-neutral-500 hover:text-custom-lightText dark:hover:text-custom-darkText'
              }`}
            >
              <span className="flex items-center justify-center gap-1.5">
                <Lightbulb className="w-3.5 h-3.5" />
                <span>Quick Summary</span>
              </span>
              {activeTab === 'quick' && (
                <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-primary rounded-full" />
              )}
            </button>
            <button
              onClick={() => setActiveTab('detailed')}
              className={`flex-1 py-2 text-[11px] md:text-[12px] font-bold uppercase tracking-wider select-none relative transition-all duration-200 cursor-pointer ${
                activeTab === 'detailed' 
                  ? 'text-primary' 
                  : 'text-neutral-400 dark:text-neutral-500 hover:text-custom-lightText dark:hover:text-custom-darkText'
              }`}
            >
              <span className="flex items-center justify-center gap-1.5">
                <FileText className="w-3.5 h-3.5" />
                <span>Detailed Summary</span>
              </span>
              {activeTab === 'detailed' && (
                <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-primary rounded-full" />
              )}
            </button>
            <button
              onClick={() => setActiveTab('executive')}
              className={`flex-1 py-2 text-[11px] md:text-[12px] font-bold uppercase tracking-wider select-none relative transition-all duration-200 cursor-pointer ${
                activeTab === 'executive' 
                  ? 'text-primary' 
                  : 'text-neutral-400 dark:text-neutral-500 hover:text-custom-lightText dark:hover:text-custom-darkText'
              }`}
            >
              <span className="flex items-center justify-center gap-1.5">
                <FileText className="w-3.5 h-3.5" />
                <span>Executive Summary</span>
              </span>
              {activeTab === 'executive' && (
                <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-primary rounded-full" />
              )}
            </button>
          </div>

          {/* Panel Container */}
          <div className="glass-panel rounded-xl p-4 border border-custom-lightBorder dark:border-custom-darkBorder min-h-[380px]">
            {activeTab === 'quick' && (
              <div className="space-y-4 max-h-[350px] overflow-y-auto pr-1">
                <h4 className="font-sans font-bold text-xs uppercase tracking-wider text-custom-lightText dark:text-custom-darkText border-b border-custom-lightBorder dark:border-custom-darkBorder pb-1.5">
                  Quick Summary Highlights
                </h4>
                <ul className="space-y-2">
                  {quickList.map((bullet, index) => (
                    <li key={index} className="flex gap-2 text-xs text-neutral-500 dark:text-neutral-400 leading-relaxed font-medium">
                      <span className="text-primary font-bold">•</span>
                      <span>{bullet}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {activeTab === 'detailed' && (
              <div className="space-y-4 max-h-[350px] overflow-y-auto pr-1">
                <h4 className="font-sans font-bold text-xs uppercase tracking-wider text-custom-lightText dark:text-custom-darkText border-b border-custom-lightBorder dark:border-custom-darkBorder pb-1.5">
                  Section-by-Section Summary
                </h4>
                <div className="divide-y divide-custom-lightBorder dark:divide-custom-darkBorder">
                  {detailedList.map((sect, i) => (
                    <div key={i} className="py-2.5 first:pt-0 last:pb-0 space-y-1">
                      <h5 className="text-xs font-bold text-custom-lightText dark:text-custom-darkText">
                        {sect.title}
                      </h5>
                      <p className="text-[11px] text-neutral-400 dark:text-neutral-500 leading-relaxed font-medium">
                        {sect.desc}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {activeTab === 'executive' && (
              <div className="space-y-4 max-h-[350px] overflow-y-auto pr-1">
                <h4 className="font-sans font-bold text-xs uppercase tracking-wider text-custom-lightText dark:text-custom-darkText border-b border-custom-lightBorder dark:border-custom-darkBorder pb-1.5">
                  Executive Summary
                </h4>
                <div className="text-xs text-custom-lightText dark:text-custom-darkText leading-relaxed font-medium whitespace-pre-wrap">
                  {executiveText}
                </div>
              </div>
            )}
          </div>
        </div>

      </div>
    </div>
  );
};
