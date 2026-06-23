import React, { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate, useNavigate } from 'react-router-dom';
import { ThemeProvider } from './context/ThemeContext';
import { Login } from './pages/Login';
import { Signup } from './pages/Signup';
import { Sidebar } from './components/Sidebar';
import { Header } from './components/Header';
import { DashboardView } from './pages/DashboardView';
import { KnowledgeBaseView } from './pages/KnowledgeBaseView';
import { HistoryView } from './pages/HistoryView';
import { ReportsView } from './pages/ReportsView';
import { AnalyticsView } from './pages/AnalyticsView';
import { SettingsView } from './pages/SettingsView';
import { VideoWorkspaceView } from './pages/VideoWorkspaceView';

interface MockDashboardProps {
  onLogout: () => void;
}

// FULL DESIGN DASHBOARD LANDING UPON SUCCESSFUL LOGIN/SIGNUP
const MockDashboard: React.FC<MockDashboardProps> = ({ onLogout }) => {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [videoUrl, setVideoUrl] = useState('');

  const handleLogout = () => {
    onLogout();
  };

  const renderActiveView = () => {
    switch (activeTab) {
      case 'dashboard':
        return (
          <DashboardView 
            onProcessVideo={(url) => {
              setVideoUrl(url);
              setActiveTab('workspace');
            }} 
          />
        );
      case 'knowledge-base':
        return <KnowledgeBaseView />;
      case 'history':
        return (
          <HistoryView 
            onOpenVideo={(url) => {
              setVideoUrl(url);
              setActiveTab('workspace');
            }} 
          />
        );
      case 'analytics':
        return <AnalyticsView />;
      case 'reports':
        return <ReportsView />;
      case 'settings':
        return <SettingsView onLogout={handleLogout} />;
      case 'workspace':
        return (
          <VideoWorkspaceView 
            videoUrl={videoUrl} 
            onBack={() => setActiveTab('dashboard')} 
          />
        );
      default:
        return (
          <DashboardView 
            onProcessVideo={(url) => {
              setVideoUrl(url);
              setActiveTab('workspace');
            }} 
          />
        );
    }
  };

  return (
    <div className="min-h-screen bg-custom-lightBg dark:bg-custom-darkBg text-custom-lightText dark:text-custom-darkText transition-colors duration-300 relative font-sans flex">
      {/* Background overlays for premium aesthetics */}
      <div className="grid-overlay" />
      <div className="glow-overlay-left animate-pulse-slow" />

      {/* Navigation Sidebar */}
      <Sidebar 
        activeTab={activeTab} 
        setActiveTab={setActiveTab} 
        isCollapsed={isCollapsed} 
        setIsCollapsed={setIsCollapsed} 
      />

      {/* Main Container */}
      <div 
        className={`flex-1 flex flex-col min-h-screen transition-all duration-300 relative z-10 ${
          isCollapsed ? 'ml-16' : 'ml-[220px]'
        }`}
      >
        <Header 
          onLogout={handleLogout} 
          onSelectVideo={(url) => {
            setVideoUrl(url);
            setActiveTab('workspace');
          }} 
        />
        
        {/* Main Content Area */}
        <main className="flex-1 p-6 md:p-8 max-w-7xl w-full mx-auto">
          {renderActiveView()}
        </main>
      </div>
    </div>
  );
};

export const AppContent: React.FC = () => {
  const [isAuthenticated, setIsAuthenticated] = useState<boolean | null>(null);
  const navigate = useNavigate();

  const checkAuth = async () => {
    const token = sessionStorage.getItem('token');
    if (!token) {
      setIsAuthenticated(false);
      return;
    }
    try {
      const response = await fetch('/api/auth/me', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (response.ok) {
        const data = await response.json();
        // Sync user info from database into sessionStorage
        sessionStorage.setItem('username', data.user.username);
        sessionStorage.setItem('email', data.user.email);
        setIsAuthenticated(true);
      } else {
        // Clear expired/invalid session data
        sessionStorage.removeItem('token');
        sessionStorage.removeItem('username');
        sessionStorage.removeItem('email');
        setIsAuthenticated(false);
      }
    } catch (err) {
      console.error("Auth check network error:", err);
      // Remove connection failure fallback; require real authentication validation
      sessionStorage.removeItem('token');
      sessionStorage.removeItem('username');
      sessionStorage.removeItem('email');
      setIsAuthenticated(false);
    }
  };

  useEffect(() => {
    checkAuth();
  }, []);

  const handleLogout = () => {
    sessionStorage.removeItem('token');
    sessionStorage.removeItem('username');
    sessionStorage.removeItem('email');
    setIsAuthenticated(false);
    navigate('/login');
  };

  const handleAuthSuccess = async () => {
    await checkAuth();
    navigate('/dashboard');
  };

  if (isAuthenticated === null) {
    // Animated spinner loader that matches the dark premium dashboard style
    return (
      <div className="min-h-screen bg-[#0A0A0A] flex items-center justify-center relative select-none">
        <div className="grid-overlay" />
        <div className="glow-overlay-left" />
        <div className="w-10 h-10 rounded-full border-2 border-primary border-t-transparent animate-spin relative z-10" />
      </div>
    );
  }

  return (
    <Routes>
      <Route 
        path="/login" 
        element={
          isAuthenticated ? (
            <Navigate to="/dashboard" replace />
          ) : (
            <Login 
              onTabChange={(tab) => navigate(tab === 'signup' ? '/signup' : '/login')} 
              onLoginSuccess={handleAuthSuccess} 
            />
          )
        } 
      />
      <Route 
        path="/signup" 
        element={
          isAuthenticated ? (
            <Navigate to="/dashboard" replace />
          ) : (
            <Signup 
              onTabChange={(tab) => navigate(tab === 'signup' ? '/signup' : '/login')} 
              onSignupSuccess={handleAuthSuccess} 
            />
          )
        } 
      />
      <Route 
        path="/dashboard" 
        element={
          isAuthenticated ? (
            <MockDashboard onLogout={handleLogout} />
          ) : (
            <Navigate to="/login" replace />
          )
        } 
      />
      {/* Default redirect based on auth status */}
      <Route path="*" element={<Navigate to={isAuthenticated ? "/dashboard" : "/login"} replace />} />
    </Routes>
  );
};

export default function App() {
  return (
    <ThemeProvider>
      <BrowserRouter>
        <AppContent />
      </BrowserRouter>
    </ThemeProvider>
  );
}

