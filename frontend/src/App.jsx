import React, { useEffect, useState } from 'react';
import { apiRequest } from './api/client';
import { AuthProvider, useAuth } from './context/AuthContext';
import Sidebar from './components/Sidebar';
import OllamaStatusBanner from './components/OllamaStatusBanner';
import AuthPage from './pages/AuthPage';
import DashboardPage from './pages/DashboardPage';
import ChatPage from './pages/ChatPage';
import PdfPage from './pages/PdfPage';
import QuizPage from './pages/QuizPage';
import MlPage from './pages/MlPage';

function MainShell() {
  const { user, loading } = useAuth();
  const [activeTab, setActiveTab] = useState('dashboard');
  const [ollamaStatus, setOllamaStatus] = useState(null);

  const checkOllama = () => {
    apiRequest('/ai/status').then(setOllamaStatus).catch(() => {});
  };

  useEffect(() => {
    if (user) checkOllama();
  }, [user]);

  if (loading) {
    return <div className="min-h-screen bg-[#060813] flex items-center justify-center text-slate-400">Loading StudyMate AI...</div>;
  }
  if (!user) {
    return <AuthPage />;
  }

  return (
    <div className="min-h-screen bg-[#060813] flex text-slate-100">
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />
      <main className="flex-1 p-6 overflow-y-auto">
        <OllamaStatusBanner status={ollamaStatus} onRefresh={checkOllama} />
        {activeTab === 'dashboard' && <DashboardPage />}
        {activeTab === 'chat' && <ChatPage />}
        {activeTab === 'pdf' && <PdfPage />}
        {activeTab === 'quiz' && <QuizPage />}
        {activeTab === 'ml' && <MlPage />}
      </main>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <MainShell />
    </AuthProvider>
  );
}
