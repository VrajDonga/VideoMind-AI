import React, { useState, useEffect } from 'react';
import { Video, Layers, FileText, CheckCircle, BarChart3, Radio, Activity, Calendar, FolderHeart } from 'lucide-react';

interface ChannelCount {
  channel_name: string;
  count: number;
}

interface RecentActivityItem {
  title: string;
  status: string;
  created_at: string;
}

interface CollectionStatItem {
  id: string;
  name: string;
  video_count: number;
}

interface CollectionStats {
  total_collections: number;
  avg_videos: number;
  collections: CollectionStatItem[];
}

interface VideoPerDayItem {
  date: string;
  count: number;
}

interface AnalyticsData {
  total_videos: number;
  total_chunks: number;
  transcript_characters: number;
  success_rate: number;
  channels: ChannelCount[];
  recent_activity: RecentActivityItem[];
  videos_per_day: VideoPerDayItem[];
  collection_stats: CollectionStats;
}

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
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider bg-emerald-500/10 text-emerald-500 border border-emerald-500/20 select-none">
          Completed
        </span>
      );
    case 'processing':
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider bg-blue-500/10 text-blue-500 border border-blue-500/20 animate-pulse select-none">
          Processing
        </span>
      );
    case 'transcript_failed':
    case 'failed':
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider bg-amber-500/10 text-amber-500 border border-amber-500/20 select-none">
          Transcript Failed
        </span>
      );
    case 'metadata_only':
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider bg-neutral-500/10 text-neutral-500 border border-neutral-500/20 select-none">
          Metadata Only
        </span>
      );
    case 'error':
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider bg-red-500/10 text-red-500 border border-red-500/20 select-none">
          Error
        </span>
      );
    default:
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider bg-neutral-500/10 text-neutral-500 border border-neutral-500/20 select-none">
          {status}
        </span>
      );
  }
};

export const AnalyticsView: React.FC = () => {
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchAnalytics = async () => {
      const token = sessionStorage.getItem('token');
      try {
        const res = await fetch('/api/analytics', {
          headers: {
            'Authorization': `Bearer ${token}`
          }
        });
        if (res.ok) {
          const json = await res.json();
          setData(json);
        }
      } catch (err) {
        console.error("Failed to fetch analytics:", err);
      } finally {
        setIsLoading(false);
      }
    };
    fetchAnalytics();
  }, []);

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20 w-full">
        <div className="w-8 h-8 rounded-full border-2 border-primary border-t-transparent animate-spin mb-3" />
        <p className="text-xs text-neutral-500 font-semibold">Loading analytics dashboard...</p>
      </div>
    );
  }

  // If no videos exist or data is empty
  if (!data || data.total_videos === 0) {
    return (
      <div className="space-y-6 animate-fade-in pb-8">
        {/* Title block */}
        <div className="text-left space-y-1 pb-1.5 border-b border-custom-lightBorder dark:border-custom-darkBorder">
          <h2 className="font-serif text-[28px] font-black text-custom-lightText dark:text-custom-darkText transition-colors duration-300">
            Analytics
          </h2>
          <p className="text-[13px] font-semibold text-neutral-400 dark:text-neutral-500 transition-colors duration-300">
            Your video intelligence activity at a glance
          </p>
        </div>

        {/* Empty State */}
        <div className="glass-panel rounded-2xl p-10 flex flex-col items-center justify-center text-center min-h-[250px] border border-dashed border-custom-lightBorder dark:border-custom-darkBorder max-w-4xl mx-auto shadow-sm">
          <div className="w-10 h-10 rounded-full bg-neutral-100 dark:bg-neutral-900 flex items-center justify-center text-neutral-400 dark:text-neutral-500 mb-4 shadow-sm border border-custom-lightBorder dark:border-custom-darkBorder">
            <BarChart3 className="w-5 h-5 animate-pulse" />
          </div>
          
          <h3 className="font-sans font-extrabold text-base text-custom-lightText dark:text-custom-darkText mb-1.5">
            No analytics available yet
          </h3>
          
          <p className="text-xs text-neutral-400 dark:text-neutral-500 max-w-xs leading-relaxed font-medium">
            Once you analyze YouTube links on the Dashboard, dynamic processing trends and statistics will display here.
          </p>
        </div>
      </div>
    );
  }

  const stats = [
    { label: 'Total Videos Processed', value: data.total_videos.toLocaleString(), icon: Video },
    { label: 'Knowledge Chunks Indexed', value: data.total_chunks.toLocaleString(), icon: Layers },
    { label: 'Transcript Characters Processed', value: data.transcript_characters.toLocaleString(), icon: FileText },
    { label: 'Processing Success Rate %', value: `${data.success_rate.toFixed(1)}%`, icon: CheckCircle },
  ];

  return (
    <div className="space-y-6 animate-fade-in pb-8 font-sans">
      {/* Title block */}
      <div className="text-left space-y-1 pb-1.5 border-b border-custom-lightBorder dark:border-custom-darkBorder">
        <h2 className="font-serif text-[28px] font-black text-custom-lightText dark:text-custom-darkText transition-colors duration-300">
          Analytics
        </h2>
        <p className="text-[13px] font-semibold text-neutral-400 dark:text-neutral-500 transition-colors duration-300">
          Your video intelligence activity at a glance
        </p>
      </div>

      {/* Stats Cards Row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 select-none">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <div 
              key={stat.label}
              className="glass-panel p-4 rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder flex items-center justify-between relative overflow-hidden shadow-sm hover:shadow-md transition-shadow duration-200"
            >
              <div className="space-y-1 min-w-0">
                <span className="font-sans font-black text-lg md:text-xl text-custom-lightText dark:text-custom-darkText block truncate">
                  {stat.value}
                </span>
                <p className="text-[11px] font-bold text-neutral-400 dark:text-neutral-500 leading-tight">
                  {stat.label}
                </p>
              </div>
              <div className="w-9 h-9 rounded-lg bg-primary/5 dark:bg-primary/10 border border-primary/10 flex items-center justify-center text-primary flex-shrink-0">
                <Icon className="w-4.5 h-4.5" />
              </div>
            </div>
          );
        })}
      </div>

      {/* Detailed Lists Grid */}
      <div className="grid grid-cols-1 md:grid-cols-12 gap-6">
        {/* Left column: Channel Distribution (span 6) */}
        <div className="md:col-span-6 space-y-3.5">
          <div className="flex items-center gap-2 border-b border-custom-lightBorder dark:border-custom-darkBorder pb-2">
            <Radio className="w-4 h-4 text-primary" />
            <h3 className="font-sans font-extrabold text-[13px] text-custom-lightText dark:text-custom-darkText uppercase tracking-wider">
              Channel Distribution
            </h3>
          </div>

          <div className="glass-panel rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder p-4 space-y-4 shadow-sm min-h-[260px]">
            {data.channels.length === 0 ? (
              <div className="text-center text-xs text-neutral-400 italic py-10 select-none">
                No channels found
              </div>
            ) : (
              <div className="space-y-3.5">
                {data.channels.slice(0, 5).map((chan, idx) => {
                  const maxCount = data.channels[0]?.count || 1;
                  const percent = (chan.count / data.total_videos) * 100;
                  const barWidth = (chan.count / maxCount) * 100;
                  return (
                    <div key={idx} className="space-y-1.5">
                      <div className="flex items-center justify-between text-xs font-semibold">
                        <span className="text-custom-lightText dark:text-custom-darkText truncate max-w-[65%]" title={chan.channel_name}>
                          {chan.channel_name}
                        </span>
                        <span className="text-neutral-400 dark:text-neutral-500 font-bold">
                          {chan.count} {chan.count === 1 ? 'video' : 'videos'} ({percent.toFixed(0)}%)
                        </span>
                      </div>
                      <div className="w-full bg-neutral-100 dark:bg-neutral-900/60 h-2 rounded-full overflow-hidden">
                        <div 
                          className="bg-primary h-full rounded-full transition-all duration-500"
                          style={{ width: `${barWidth}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* Right column: Recent Activity Feed (span 6) */}
        <div className="md:col-span-6 space-y-3.5">
          <div className="flex items-center gap-2 border-b border-custom-lightBorder dark:border-custom-darkBorder pb-2">
            <Activity className="w-4 h-4 text-primary" />
            <h3 className="font-sans font-extrabold text-[13px] text-custom-lightText dark:text-custom-darkText uppercase tracking-wider">
              Recent Activity Feed
            </h3>
          </div>

          <div className="glass-panel rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder p-4 shadow-sm min-h-[260px] max-h-[300px] overflow-y-auto">
            {data.recent_activity.length === 0 ? (
              <div className="text-center text-xs text-neutral-400 italic py-10 select-none">
                No recent activity recorded
              </div>
            ) : (
              <div className="divide-y divide-custom-lightBorder dark:divide-custom-darkBorder pr-1">
                {data.recent_activity.slice(0, 5).map((act, idx) => (
                  <div key={idx} className="py-2.5 first:pt-0 last:pb-0 flex items-start justify-between gap-3 min-w-0">
                    <div className="min-w-0 flex-1">
                      <h4 className="text-xs font-bold text-custom-lightText dark:text-custom-darkText truncate" title={act.title}>
                        {act.title}
                      </h4>
                      <span className="text-[10px] text-neutral-400 dark:text-neutral-500 font-bold block mt-0.5">
                        {formatDate(act.created_at)}
                      </span>
                    </div>
                    <div className="flex-shrink-0 pt-0.5">
                      {renderStatusBadge(act.status)}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Extra Grid Section: Collection Statistics & Daily Trend */}
      <div className="grid grid-cols-1 md:grid-cols-12 gap-6">
        {/* Daily processing trend (span 6) */}
        <div className="md:col-span-6 space-y-3.5">
          <div className="flex items-center gap-2 border-b border-custom-lightBorder dark:border-custom-darkBorder pb-2">
            <Calendar className="w-4 h-4 text-primary" />
            <h3 className="font-sans font-extrabold text-[13px] text-custom-lightText dark:text-custom-darkText uppercase tracking-wider">
              Videos Processed Per Day
            </h3>
          </div>

          <div className="glass-panel rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder p-4 shadow-sm min-h-[240px]">
            {!data.videos_per_day || data.videos_per_day.length === 0 ? (
              <div className="text-center text-xs text-neutral-400 italic py-10 select-none">
                No history data available
              </div>
            ) : (
              <div className="space-y-3">
                {data.videos_per_day.map((dayItem, idx) => {
                  const maxDayCount = Math.max(...data.videos_per_day.map(d => d.count), 1);
                  const barWidth = (dayItem.count / maxDayCount) * 100;
                  return (
                    <div key={idx} className="flex items-center justify-between gap-4 text-xs font-semibold">
                      <span className="text-neutral-500 dark:text-neutral-400 w-24 select-none font-mono">
                        {dayItem.date}
                      </span>
                      <div className="flex-1 bg-neutral-100 dark:bg-neutral-900/60 h-2 rounded-full overflow-hidden">
                        <div 
                          className="bg-primary h-full rounded-full transition-all duration-500"
                          style={{ width: `${barWidth}%` }}
                        />
                      </div>
                      <span className="text-custom-lightText dark:text-custom-darkText font-black w-8 text-right">
                        {dayItem.count}
                      </span>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* Collection stats (span 6) */}
        <div className="md:col-span-6 space-y-3.5">
          <div className="flex items-center gap-2 border-b border-custom-lightBorder dark:border-custom-darkBorder pb-2">
            <FolderHeart className="w-4 h-4 text-primary" />
            <h3 className="font-sans font-extrabold text-[13px] text-custom-lightText dark:text-custom-darkText uppercase tracking-wider">
              Collection Statistics
            </h3>
          </div>

          <div className="glass-panel rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder p-4 shadow-sm min-h-[240px] flex flex-col justify-between">
            <div>
              {/* Cards Summary */}
              <div className="grid grid-cols-2 gap-4 mb-4 select-none">
                <div className="bg-neutral-50/50 dark:bg-neutral-900/30 border border-custom-lightBorder dark:border-custom-darkBorder rounded-xl p-3 text-center">
                  <span className="text-[10px] font-bold text-neutral-400 dark:text-neutral-500 uppercase tracking-wider block">Total Collections</span>
                  <span className="font-sans font-black text-xl text-custom-lightText dark:text-custom-darkText mt-1 block">
                    {data.collection_stats?.total_collections || 0}
                  </span>
                </div>
                <div className="bg-neutral-50/50 dark:bg-neutral-900/30 border border-custom-lightBorder dark:border-custom-darkBorder rounded-xl p-3 text-center">
                  <span className="text-[10px] font-bold text-neutral-400 dark:text-neutral-500 uppercase tracking-wider block">Avg Videos / Coll</span>
                  <span className="font-sans font-black text-xl text-custom-lightText dark:text-custom-darkText mt-1 block">
                    {data.collection_stats?.avg_videos?.toFixed(1) || '0.0'}
                  </span>
                </div>
              </div>

              {/* Collections breakdown table */}
              {!data.collection_stats?.collections || data.collection_stats.collections.length === 0 ? (
                <div className="text-center text-xs text-neutral-400 italic py-4 select-none">
                  No collections created yet
                </div>
              ) : (
                <div className="max-h-[120px] overflow-y-auto pr-1">
                  <table className="w-full text-left text-xs font-semibold border-collapse">
                    <thead>
                      <tr className="border-b border-custom-lightBorder dark:border-custom-darkBorder text-[10px] uppercase text-neutral-400 dark:text-neutral-500 font-bold select-none">
                        <th className="pb-1.5 font-bold">Collection</th>
                        <th className="pb-1.5 text-right font-bold">Videos</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-custom-lightBorder/50 dark:divide-custom-darkBorder/50 text-custom-lightText dark:text-custom-darkText font-medium">
                      {data.collection_stats.collections.map((col) => (
                        <tr key={col.id}>
                          <td className="py-2 truncate max-w-[180px] font-sans font-bold">{col.name}</td>
                          <td className="py-2 text-right text-neutral-500 dark:text-neutral-400 font-mono font-bold">{col.video_count}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
