import React, { useState } from 'react';
import Sidebar from './components/Sidebar';
import Header from './components/Header';
import Dashboard from './pages/Dashboard';
import UploadPanel from './components/UploadPanel';
import { useTasks } from './hooks/useTasks';

function App() {
    const [activeTab, setActiveTab] = useState('dashboard');
    const { tasks, summary, isLoading, error, upload, whatIf, optimize } = useTasks();

    const getPageTitle = () => {
        switch (activeTab) {
            case 'dashboard': return 'Project Risk Overview';
            case 'upload': return 'Data Upload';
            case 'reports': return 'Project Reports';
            default: return 'Project Risk Overview';
        }
    };

    // Empty state when no tasks
    const isEmpty = !tasks || tasks.length === 0;

    return (
        <div className="min-h-screen bg-background-main font-inter text-text-primary flex">
            <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} summary={summary} />

            <div className="flex-1 ml-[240px] flex flex-col">
                <Header title={getPageTitle()} summary={summary} />

                <main className="mt-16 p-8 custom-scrollbar overflow-y-auto">
                    {activeTab === 'dashboard' && (
                        isEmpty ? (
                            <EmptyState onUpload={upload} />
                        ) : (
                            <Dashboard
                                tasks={tasks}
                                summary={summary}
                                isLoading={isLoading}
                                error={error}
                                upload={upload}
                                whatIf={whatIf}
                                optimize={optimize}
                            />
                        )
                    )}
                    {activeTab === 'upload' && (
                        <div className="max-w-4xl mx-auto py-12">
                            <div className="bg-background-card p-10 rounded-2xl border border-border">
                                <h2 className="text-2xl font-semibold mb-4">Import Project Data</h2>
                                <UploadPanel onUpload={upload} />
                            </div>
                        </div>
                    )}
                    {activeTab === 'reports' && (
                        <div className="max-w-4xl mx-auto py-12">
                            <div className="bg-background-card p-10 rounded-2xl border border-border text-center">
                                <h2 className="text-2xl font-semibold mb-2">Reports Section</h2>
                                <p className="text-text-secondary">View and download project analysis reports.</p>
                            </div>
                        </div>
                    )}
                </main>
            </div>
        </div>
    );
}

function EmptyState({ onUpload }) {
    return (
        <div className="flex items-center justify-center min-h-[70vh]">
            <div className="text-center max-w-lg">
                <div className="w-20 h-20 bg-gradient-to-br from-primary/20 to-blue-400/10 rounded-2xl flex items-center justify-center mx-auto mb-6 border border-primary/10">
                    <span className="text-3xl">⬡</span>
                </div>
                <h2 className="text-2xl font-bold text-text-primary mb-2 tracking-tight">AURA-SYNC EPC</h2>
                <p className="text-text-secondary mb-8">
                    Drop your project plan here.
                </p>
                <p className="text-sm text-text-muted mb-8 leading-relaxed max-w-md mx-auto">
                    AI will analyze risk, detect equipment conflicts,
                    calculate financial exposure, and generate an
                    optimized schedule — in under 3 seconds.
                </p>
                <div className="mb-8">
                    <UploadPanel onUpload={onUpload} />
                </div>
                <div className="flex flex-wrap items-center justify-center gap-3 text-[10px] text-text-muted uppercase tracking-wider">
                    <span>Task Dependencies</span>
                    <span className="text-border">·</span>
                    <span>Resource Allocation</span>
                    <span className="text-border">·</span>
                    <span>Equipment Tracking</span>
                    <span className="text-border">·</span>
                    <span>Financial Impact</span>
                </div>
            </div>
        </div>
    );
}

export default App;
