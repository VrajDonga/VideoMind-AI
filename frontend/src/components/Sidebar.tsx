import React from 'react';
import { 
  LayoutDashboard, 
  Library, 
  History, 
  BarChart3, 
  Settings, 
  ChevronLeft, 
  ChevronRight,
  Sparkle,
  FileText
} from 'lucide-react';

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  isCollapsed: boolean;
  setIsCollapsed: (collapsed: boolean) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  setActiveTab,
  isCollapsed,
  setIsCollapsed
}) => {
  const menuItems = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'knowledge-base', label: 'Knowledge Base', icon: Library },
    { id: 'history', label: 'History', icon: History },
    { id: 'reports', label: 'Reports', icon: FileText },
    { id: 'analytics', label: 'Analytics', icon: BarChart3 },
    { id: 'settings', label: 'Settings', icon: Settings },
  ];

  return (
    <aside 
      className={`fixed top-0 left-0 h-screen border-r border-custom-lightBorder dark:border-custom-darkBorder bg-custom-lightBg dark:bg-custom-darkBg flex flex-col justify-between transition-all duration-300 z-40 ${
        isCollapsed ? 'w-16' : 'w-[220px]'
      }`}
    >
      <div className="flex flex-col">
        {/* Logo Section */}
        <div className={`flex items-center gap-2.5 p-4 border-b border-custom-lightBorder dark:border-custom-darkBorder h-[60px] overflow-hidden`}>
          <div className="w-8 h-8 rounded-xl bg-primary flex items-center justify-center flex-shrink-0 text-white shadow-[0_0_10px_rgba(255,59,59,0.25)]">
            <Sparkle className="w-4.5 h-4.5 fill-white" />
          </div>
          {!isCollapsed && (
            <div className="flex flex-col select-none animate-fade-in">
              <span className="font-sans font-bold text-sm leading-none text-custom-lightText dark:text-custom-darkText">
                VideoMind
              </span>
              <span className="text-[9px] text-neutral-400 dark:text-neutral-500 font-medium tracking-wider mt-0.5 uppercase">
                AI Intelligence
              </span>
            </div>
          )}
        </div>

        {/* Navigation Links */}
        <nav className="flex flex-col gap-1 p-3 mt-2">
          {menuItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id || (item.id === 'dashboard' && activeTab === 'workspace');
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`relative flex items-center gap-3 px-3 py-2 rounded-xl text-sm font-semibold transition-all duration-200 select-none group w-full ${
                  isActive 
                    ? 'text-primary bg-primary/5 dark:bg-primary/10' 
                    : 'text-neutral-500 dark:text-neutral-400 hover:text-custom-lightText dark:hover:text-custom-darkText hover:bg-neutral-100 dark:hover:bg-neutral-900/50'
                }`}
              >
                {/* Active Indicator Line */}
                {isActive && (
                  <div className="absolute left-0 top-2.5 bottom-2.5 w-1 bg-primary rounded-r-md" />
                )}
                
                <Icon className={`w-4.5 h-4.5 flex-shrink-0 transition-transform duration-200 group-hover:scale-105 ${
                  isActive ? 'text-primary' : 'text-neutral-400 dark:text-neutral-500'
                }`} />

                {!isCollapsed && (
                  <span className="truncate animate-fade-in">
                    {item.label}
                  </span>
                )}

                {/* Collapsed Tooltip */}
                {isCollapsed && (
                  <div className="absolute left-full ml-4 px-3 py-1.5 rounded-lg bg-neutral-900 text-white text-xs font-semibold opacity-0 pointer-events-none group-hover:opacity-100 transition-opacity duration-200 shadow-xl border border-neutral-800 whitespace-nowrap z-50">
                    {item.label}
                  </div>
                )}
              </button>
            );
          })}
        </nav>
      </div>

      {/* Collapse Button */}
      <div className="p-3 border-t border-custom-lightBorder dark:border-custom-darkBorder">
        <button
          onClick={() => setIsCollapsed(!isCollapsed)}
          className="flex items-center gap-3 px-3 py-2 rounded-xl text-sm font-semibold text-neutral-400 dark:text-neutral-500 hover:text-custom-lightText dark:hover:text-custom-darkText hover:bg-neutral-100 dark:hover:bg-neutral-900/50 w-full transition-all duration-200"
        >
          {isCollapsed ? (
            <ChevronRight className="w-4.5 h-4.5 flex-shrink-0" />
          ) : (
            <ChevronLeft className="w-4.5 h-4.5 flex-shrink-0" />
          )}
          {!isCollapsed && <span className="animate-fade-in">Collapse</span>}
        </button>
      </div>
    </aside>
  );
};
