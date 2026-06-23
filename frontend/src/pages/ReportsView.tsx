import React, { useState, useEffect } from 'react';
import { Search, FileText, Download, Trash2, AlertCircle } from 'lucide-react';

interface ReportItem {
  id: string;
  title: string;
  video_title: string;
  created_at: string;
  type: 'PDF' | 'DOCX';
}

export const ReportsView: React.FC = () => {
  const [searchQuery, setSearchQuery] = useState('');
  const [reports, setReports] = useState<ReportItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isDeletingId, setIsDeletingId] = useState<string | null>(null);

  const fetchReports = async () => {
    const token = sessionStorage.getItem('token');
    try {
      const res = await fetch('/api/reports', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (res.ok) {
        const data = await res.json();
        setReports(data);
      }
    } catch (err) {
      console.error("Failed to load reports:", err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchReports();
  }, []);

  const handleDownload = async (reportId: string, title: string) => {
    const token = sessionStorage.getItem('token');
    try {
      const res = await fetch(`/api/reports/${reportId}/download`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (res.ok) {
        const blob = await res.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = title;
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);
      } else {
        alert("Failed to download report.");
      }
    } catch (err) {
      console.error("Download failed:", err);
      alert("Failed to connect to server for download.");
    }
  };

  const handleDeleteReport = async (reportId: string) => {
    if (!window.confirm("Are you sure you want to delete this report from history?")) {
      return;
    }

    setIsDeletingId(reportId);
    const token = sessionStorage.getItem('token');
    try {
      const res = await fetch(`/api/reports/${reportId}`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (res.ok) {
        setReports((prev) => prev.filter((r) => r.id !== reportId));
      } else {
        const data = await res.json().catch(() => ({}));
        alert(`Error: ${data.detail || 'Failed to delete report.'}`);
      }
    } catch (err) {
      console.error("Delete failed:", err);
      alert("Failed to connect to server for deletion.");
    } finally {
      setIsDeletingId(null);
    }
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

  const filteredReports = reports.filter((report) => {
    const matchesQuery =
      (report.title || '').toLowerCase().includes(searchQuery.toLowerCase()) ||
      (report.video_title || '').toLowerCase().includes(searchQuery.toLowerCase());
    return matchesQuery;
  });

  return (
    <div className="space-y-6 animate-fade-in pb-8">
      {/* Title block */}
      <div className="text-left space-y-1 pb-1.5 border-b border-custom-lightBorder dark:border-custom-darkBorder">
        <h2 className="font-serif text-[28px] font-black text-custom-lightText dark:text-custom-darkText transition-colors duration-300">
          Reports
        </h2>
        <p className="text-[13px] font-semibold text-neutral-400 dark:text-neutral-500 transition-colors duration-300">
          Manage, download, and delete all generated PDF and DOCX exports
        </p>
      </div>

      {/* Search Bar */}
      <div className="relative w-full max-w-md">
        <Search className="absolute left-3 w-4 h-4 text-neutral-400 dark:text-neutral-500 top-1/2 -translate-y-1/2" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Search reports..."
          className="w-full pl-9 pr-4 h-9 rounded-xl border border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightCard/60 dark:bg-custom-darkCard/60 text-custom-lightText dark:text-custom-darkText placeholder:text-neutral-400 dark:placeholder:text-neutral-600 focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all duration-300 text-xs font-semibold shadow-sm"
        />
      </div>

      {isLoading ? (
        <div className="flex flex-col items-center justify-center py-20 w-full">
          <div className="w-8 h-8 rounded-full border-2 border-primary border-t-transparent animate-spin mb-3" />
          <p className="text-xs text-neutral-500 font-semibold">Loading reports...</p>
        </div>
      ) : reports.length === 0 ? (
        /* Empty State */
        <div className="glass-panel rounded-2xl p-10 flex flex-col items-center justify-center text-center min-h-[250px] border border-dashed border-custom-lightBorder dark:border-custom-darkBorder max-w-4xl mx-auto shadow-sm animate-fade-in">
          <div className="w-10 h-10 rounded-full bg-neutral-100 dark:bg-neutral-900 flex items-center justify-center text-neutral-400 dark:text-neutral-500 mb-4 shadow-sm border border-custom-lightBorder dark:border-custom-darkBorder">
            <FileText className="w-5 h-5" />
          </div>
          <h3 className="font-sans font-extrabold text-base text-custom-lightText dark:text-custom-darkText mb-1.5">
            No reports generated yet
          </h3>
          <p className="text-xs text-neutral-400 dark:text-neutral-500 max-w-xs leading-relaxed font-medium">
            Export a PDF or DOCX from any video workspace to see your generated documents here.
          </p>
        </div>
      ) : filteredReports.length === 0 ? (
        /* No Search Matches State */
        <div className="glass-panel rounded-2xl p-10 flex flex-col items-center justify-center text-center min-h-[180px] border border-dashed border-custom-lightBorder dark:border-custom-darkBorder max-w-4xl mx-auto shadow-sm animate-fade-in">
          <AlertCircle className="w-8 h-8 text-neutral-400 dark:text-neutral-600 mb-3" />
          <h3 className="font-sans font-bold text-sm text-custom-lightText dark:text-custom-darkText mb-1">
            No matches found
          </h3>
          <p className="text-xs text-neutral-400 dark:text-neutral-500">
            Try adjusting your search terms or search for a different keyword.
          </p>
        </div>
      ) : (
        /* Reports Table/Grid */
        <div className="glass-panel rounded-2xl border border-custom-lightBorder dark:border-custom-darkBorder shadow-sm overflow-hidden animate-fade-in">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-neutral-50/50 dark:bg-neutral-900/30 border-b border-custom-lightBorder dark:border-custom-darkBorder text-[10px] uppercase font-bold tracking-wider text-neutral-400 dark:text-neutral-500 select-none">
                  <th className="py-3.5 px-5">Report Name</th>
                  <th className="py-3.5 px-5">Associated Video</th>
                  <th className="py-3.5 px-5">Created Date</th>
                  <th className="py-3.5 px-5">Type</th>
                  <th className="py-3.5 px-5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-custom-lightBorder dark:divide-custom-darkBorder text-xs text-custom-lightText dark:text-custom-darkText font-medium">
                {filteredReports.map((report) => (
                  <tr key={report.id} className="hover:bg-neutral-50/40 dark:hover:bg-neutral-900/20 transition-all duration-200">
                    <td className="py-4 px-5">
                      <div className="flex items-center space-x-2.5 max-w-xs md:max-w-md">
                        <FileText className={`w-4 h-4 flex-shrink-0 ${report.type === 'PDF' ? 'text-red-500' : 'text-blue-500'}`} />
                        <span className="truncate font-sans font-bold hover:underline cursor-pointer" onClick={() => handleDownload(report.id, report.title)}>
                          {report.title}
                        </span>
                      </div>
                    </td>
                    <td className="py-4 px-5 max-w-[150px] md:max-w-[250px] truncate text-neutral-500 dark:text-neutral-400">
                      {report.video_title}
                    </td>
                    <td className="py-4 px-5 text-neutral-400 dark:text-neutral-500 select-none">
                      {formatDate(report.created_at)}
                    </td>
                    <td className="py-4 px-5 select-none">
                      {report.type === 'PDF' ? (
                        <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-red-500/10 text-red-500 border border-red-500/20">
                          PDF
                        </span>
                      ) : (
                        <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-blue-500/10 text-blue-500 border border-blue-500/20">
                          DOCX
                        </span>
                      )}
                    </td>
                    <td className="py-4 px-5 text-right">
                      <div className="flex items-center justify-end space-x-2">
                        <button
                          onClick={() => handleDownload(report.id, report.title)}
                          title="Download report"
                          className="p-1.5 rounded-lg text-neutral-400 hover:text-primary hover:bg-neutral-100 dark:hover:bg-neutral-900 border border-transparent hover:border-custom-lightBorder dark:hover:border-custom-darkBorder transition-all duration-200"
                        >
                          <Download className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => handleDeleteReport(report.id)}
                          disabled={isDeletingId === report.id}
                          title="Delete report"
                          className="p-1.5 rounded-lg text-neutral-400 hover:text-red-500 hover:bg-red-500/10 border border-transparent hover:border-red-500/20 transition-all duration-200"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
