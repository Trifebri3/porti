import React, { useEffect, useState, useCallback } from 'react';
import {
  Home,
  FolderKanban,
  Globe,
  Send,
  Settings,
  Plus,
  Download,
  Sparkles,
  LogOut,
  Table2,
  LayoutGrid,
} from 'lucide-react';
import type { CategoryKey, DashboardSummary, HealthStatus, LinkedInPost, PortfolioItem, UserAccount } from './types';
import { api, authStorage } from './api';
import { DashboardView } from './components/DashboardView';
import { SpreadsheetView } from './components/SpreadsheetView';
import { CanvasView } from './components/CanvasView';
import { PortfolioView } from './components/PortfolioView';
import { LinkedInStudioView } from './components/LinkedInStudioView';
import { SettingsView } from './components/SettingsView';
import { AuthScreen } from './components/AuthScreen';
import { ItemModal } from './components/ItemModal';

type TabKey = 'dashboard' | 'data' | 'portfolio' | 'linkedin' | 'settings';

export function App() {
  const [user, setUser] = useState<UserAccount | null>(null);
  const [authChecking, setAuthChecking] = useState(true);
  const [activeTab, setActiveTab] = useState<TabKey>('dashboard');
  const [dataMode, setDataMode] = useState<'spreadsheet' | 'canvas'>('spreadsheet');

  const [items, setItems] = useState<PortfolioItem[]>([]);
  const [posts, setPosts] = useState<LinkedInPost[]>([]);
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [settings, setSettings] = useState<Record<string, any>>({});
  const [loading, setLoading] = useState(true);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingItem, setEditingItem] = useState<PortfolioItem | null>(null);
  const [defaultCategory, setDefaultCategory] = useState<CategoryKey>('real_project');
  const [studioItem, setStudioItem] = useState<PortfolioItem | null>(null);
  const [toast, setToast] = useState<{ msg: string; type: 'success' | 'error' } | null>(null);
  const [installPrompt, setInstallPrompt] = useState<any>(null);

  const notify = useCallback((msg: string, type: 'success' | 'error' = 'success') => {
    setToast({ msg, type });
    setTimeout(() => setToast(null), 3500);
  }, []);

  const loadAll = useCallback(async () => {
    try {
      const [itemsData, postsData, sumData, healthData, setData] = await Promise.all([
        api.listItems(),
        api.listLinkedInPosts(),
        api.summary(),
        api.health(),
        api.getSettings(),
      ]);
      setItems(itemsData);
      setPosts(postsData);
      setSummary(sumData);
      setHealth(healthData);
      setSettings(setData);
    } catch (err: any) {
      notify(err.message || 'Gagal memuat data.', 'error');
    } finally {
      setLoading(false);
    }
  }, [notify]);

  useEffect(() => {
    const checkAuth = async () => {
      const token = authStorage.getToken();
      if (!token) {
        setAuthChecking(false);
        return;
      }
      try {
        const me = await api.me();
        setUser(me);
      } catch {
        authStorage.clearToken();
        setUser(null);
      } finally {
        setAuthChecking(false);
      }
    };
    checkAuth();

    const onUnauthorized = () => setUser(null);
    window.addEventListener('portopulse:unauthorized', onUnauthorized);

    const params = new URLSearchParams(window.location.search);
    const liAuth = params.get('linkedin_auth');
    if (liAuth === 'success') {
      notify('Akun LinkedIn berhasil terhubung!');
      window.history.replaceState({}, '', '/');
    } else if (liAuth === 'error') {
      notify(`Gagal menghubungkan LinkedIn: ${params.get('reason') || 'coba lagi'}`, 'error');
      window.history.replaceState({}, '', '/');
    }

    const onBeforeInstall = (e: Event) => {
      e.preventDefault();
      setInstallPrompt(e);
    };
    window.addEventListener('beforeinstallprompt', onBeforeInstall);
    return () => {
      window.removeEventListener('beforeinstallprompt', onBeforeInstall);
      window.removeEventListener('portopulse:unauthorized', onUnauthorized);
    };
  }, [notify]);

  useEffect(() => {
    if (user) {
      setLoading(true);
      loadAll();
    }
  }, [user, loadAll]);

  const handleLogout = () => {
    authStorage.clearToken();
    setUser(null);
    notify('Anda telah keluar.');
  };

  const handleInstallPWA = async () => {
    if (!installPrompt) return;
    installPrompt.prompt();
    await installPrompt.userChoice;
    setInstallPrompt(null);
  };

  const openAddNew = (cat: CategoryKey = 'real_project') => {
    setEditingItem(null);
    setDefaultCategory(cat);
    setModalOpen(true);
  };

  const openEdit = (item: PortfolioItem) => {
    setEditingItem(item);
    setDefaultCategory(item.category);
    setModalOpen(true);
  };

  const openLinkedInStudio = (item: PortfolioItem) => {
    setStudioItem(item);
    setActiveTab('linkedin');
  };

  const handleQuickCreate = async (payload: Partial<PortfolioItem>) => {
    await api.createItem(payload);
    await loadAll();
    notify('Data baru tersimpan!');
  };

  const handleInlineUpdate = async (id: number, payload: Partial<PortfolioItem>) => {
    await api.updateItem(id, payload);
    setItems((prev) => prev.map((i) => (i.id === id ? { ...i, ...payload } : i)));
  };

  const handleSavePosition = async (id: number, x: number, y: number) => {
    await api.updatePosition(id, x, y);
    setItems((prev) => prev.map((i) => (i.id === id ? { ...i, pos_x: x, pos_y: y } : i)));
  };

  const handleDeleteItem = async (id: number) => {
    if (!window.confirm('Hapus item ini beserta bukti dokumentasinya?')) return;
    await api.deleteItem(id);
    await loadAll();
    notify('Item dihapus.');
  };

  // User-focused 4 main tabs (technical settings & AI trainer are hidden inside Settings)
  const mainTabs: { key: TabKey; label: string; icon: React.ReactNode }[] = [
    { key: 'dashboard', label: 'Beranda', icon: <Home className="w-4 h-4" /> },
    { key: 'data', label: 'Data & Kanvas', icon: <FolderKanban className="w-4 h-4" /> },
    { key: 'portfolio', label: 'Portofolio', icon: <Globe className="w-4 h-4" /> },
    { key: 'linkedin', label: 'Auto-Post', icon: <Send className="w-4 h-4" /> },
  ];

  const realProjects = items.filter((i) => i.category === 'real_project');

  if (authChecking) {
    return (
      <div className="min-h-screen bg-[#F7F8FA] text-slate-500 flex items-center justify-center text-sm">
        Memuat aplikasi...
      </div>
    );
  }

  if (!user) {
    return <AuthScreen onAuthenticated={(u) => setUser(u)} />;
  }

  return (
    <div className="min-h-screen bg-[#F7F8FA] text-slate-900 flex flex-col pb-20 md:pb-8">
      {/* Clean White Native Top App Bar */}
      <header className="sticky top-0 z-40 bg-white/90 backdrop-blur-md border-b border-slate-200/80 print:hidden">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between gap-3">
          {/* App Brand */}
          <button
            onClick={() => setActiveTab('dashboard')}
            className="flex items-center gap-2.5 text-left shrink-0"
          >
            <div className="w-8 h-8 rounded-xl bg-indigo-600 flex items-center justify-center shadow-sm">
              <Sparkles className="w-4 h-4 text-white" />
            </div>
            <span className="font-bold text-base tracking-tight text-slate-900">PortoPulse</span>
          </button>

          {/* Clean Desktop Center Nav */}
          <nav className="hidden md:flex items-center gap-1 bg-slate-100/90 rounded-2xl p-1">
            {mainTabs.map((t) => (
              <button
                key={t.key}
                onClick={() => setActiveTab(t.key)}
                className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-1.5 text-xs font-semibold transition ${
                  activeTab === t.key
                    ? 'bg-white text-slate-900 shadow-sm'
                    : 'text-slate-500 hover:text-slate-900'
                }`}
              >
                {t.icon}
                {t.label}
              </button>
            ))}
          </nav>

          {/* Right Actions */}
          <div className="flex items-center gap-2 shrink-0">
            {installPrompt && (
              <button
                onClick={handleInstallPWA}
                className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-50 text-emerald-700 border border-emerald-200 hover:bg-emerald-100 px-3 py-1.5 text-xs font-semibold transition"
              >
                <Download className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">Install App</span>
              </button>
            )}
            <button
              onClick={() => openAddNew('real_project')}
              className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 active:scale-[0.98] px-3.5 py-2 text-xs font-semibold text-white shadow-sm transition"
            >
              <Plus className="w-4 h-4" />
              <span className="hidden sm:inline">Tambah</span>
            </button>
            <button
              onClick={() => setActiveTab('settings')}
              title="Akun & Pengaturan"
              className={`p-2 rounded-xl border transition ${
                activeTab === 'settings'
                  ? 'border-indigo-200 bg-indigo-50 text-indigo-700'
                  : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
              }`}
            >
              <Settings className="w-4 h-4" />
            </button>
            <button
              onClick={handleLogout}
              title={`Keluar (${user.email})`}
              className="p-2 rounded-xl border border-slate-200 bg-white text-slate-500 hover:text-rose-600 hover:bg-rose-50 hover:border-rose-200 transition"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </header>

      {/* Main Content Area */}
      <main className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 py-5 sm:py-6">
        {loading ? (
          <div className="flex items-center justify-center py-24 text-slate-400 text-sm">
            Menyiapkan data Anda...
          </div>
        ) : (
          <>
            {activeTab === 'dashboard' && (
              <DashboardView
                userName={user.full_name}
                items={items}
                posts={posts}
                summary={summary}
                onAddNew={openAddNew}
                onEditItem={openEdit}
                onOpenLinkedInStudio={openLinkedInStudio}
                onSwitchTab={(t) => {
                  if (t === 'spreadsheet') {
                    setDataMode('spreadsheet');
                    setActiveTab('data');
                  } else if (t === 'canvas') {
                    setDataMode('canvas');
                    setActiveTab('data');
                  } else {
                    setActiveTab(t as TabKey);
                  }
                }}
              />
            )}

            {activeTab === 'data' && (
              <div className="space-y-4">
                {/* Native Segmented Switcher: Tabel vs Kanvas */}
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h1 className="text-lg font-bold text-slate-900">Kelola Data Portofolio</h1>
                    <p className="text-xs text-slate-500">Pilih tampilan tabel cepat atau kanvas visual.</p>
                  </div>
                  <div className="inline-flex rounded-2xl bg-slate-200/70 p-1">
                    <button
                      onClick={() => setDataMode('spreadsheet')}
                      className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-1.5 text-xs font-semibold transition ${
                        dataMode === 'spreadsheet'
                          ? 'bg-white text-slate-900 shadow-sm'
                          : 'text-slate-600 hover:text-slate-900'
                      }`}
                    >
                      <Table2 className="w-3.5 h-3.5" />
                      Tabel
                    </button>
                    <button
                      onClick={() => setDataMode('canvas')}
                      className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-1.5 text-xs font-semibold transition ${
                        dataMode === 'canvas'
                          ? 'bg-white text-slate-900 shadow-sm'
                          : 'text-slate-600 hover:text-slate-900'
                      }`}
                    >
                      <LayoutGrid className="w-3.5 h-3.5" />
                      Kanvas
                    </button>
                  </div>
                </div>

                {dataMode === 'spreadsheet' ? (
                  <SpreadsheetView
                    items={items}
                    onQuickCreate={handleQuickCreate}
                    onInlineUpdate={handleInlineUpdate}
                    onEditItem={openEdit}
                    onDeleteItem={handleDeleteItem}
                    onOpenLinkedInStudio={openLinkedInStudio}
                  />
                ) : (
                  <CanvasView
                    items={items}
                    onSavePosition={handleSavePosition}
                    onEditItem={openEdit}
                    onOpenLinkedInStudio={openLinkedInStudio}
                    onAddNew={openAddNew}
                  />
                )}
              </div>
            )}

            {activeTab === 'portfolio' && (
              <PortfolioView
                items={items}
                settings={settings}
                onOpenLinkedInStudio={openLinkedInStudio}
              />
            )}

            {activeTab === 'linkedin' && (
              <LinkedInStudioView
                items={items}
                posts={posts}
                selectedItem={studioItem}
                health={health}
                onRefresh={loadAll}
                onNotify={notify}
              />
            )}

            {activeTab === 'settings' && (
              <SettingsView
                settings={settings}
                health={health}
                onRefresh={loadAll}
                onNotify={notify}
              />
            )}
          </>
        )}
      </main>

      {/* Native Mobile Bottom Tab Bar (PWA feel) */}
      <nav className="md:hidden fixed bottom-0 inset-x-0 z-40 bg-white/95 backdrop-blur-lg border-t border-slate-200/90 safe-bottom print:hidden">
        <div className="grid grid-cols-4 h-16">
          {mainTabs.map((t) => {
            const active = activeTab === t.key;
            return (
              <button
                key={t.key}
                onClick={() => setActiveTab(t.key)}
                className={`flex flex-col items-center justify-center gap-1 text-[11px] font-medium transition ${
                  active ? 'text-indigo-600' : 'text-slate-400 hover:text-slate-700'
                }`}
              >
                <div className={`p-1.5 rounded-xl transition ${active ? 'bg-indigo-50' : ''}`}>
                  {t.icon}
                </div>
                <span className="leading-none">{t.label}</span>
              </button>
            );
          })}
        </div>
      </nav>

      {/* Item Editor Modal */}
      <ItemModal
        isOpen={modalOpen}
        initialItem={editingItem}
        defaultCategory={defaultCategory}
        realProjects={realProjects}
        health={health}
        onClose={() => setModalOpen(false)}
        onSaved={() => loadAll()}
        onNotify={notify}
      />

      {/* Minimal Native Toast */}
      {toast && (
        <div
          className={`fixed bottom-20 md:bottom-6 right-4 left-4 md:left-auto z-50 rounded-2xl border px-4 py-3 text-xs font-medium shadow-lg transition ${
            toast.type === 'error'
              ? 'border-rose-200 bg-rose-50 text-rose-700'
              : 'border-slate-200 bg-slate-900 text-white'
          }`}
        >
          {toast.msg}
        </div>
      )}
    </div>
  );
}

export default App;
