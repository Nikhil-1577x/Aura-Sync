import React from 'react';
import { LayoutDashboard, Upload, FileText } from 'lucide-react';

const Sidebar = ({ activeTab, setActiveTab, summary }) => {
    const menuItems = [
        { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
        { id: 'upload', label: 'Upload', icon: Upload },
        { id: 'reports', label: 'Reports', icon: FileText },
    ];

    const getHealthColor = () => {
        if (!summary || summary.status === 'no_data') return 'bg-text-muted';
        if (summary.optimized) return 'bg-risk-low';
        if (summary.overall_health === 'AT_RISK') return 'bg-risk-high';
        if (summary.overall_health === 'MODERATE') return 'bg-risk-medium';
        return 'bg-risk-low';
    };

    const getHealthLabel = () => {
        if (!summary || summary.status === 'no_data') return 'NO DATA';
        if (summary.optimized) return 'OPTIMIZED';
        return summary.overall_health?.replace('_', ' ') || 'NO DATA';
    };

    return (
        <aside className="fixed left-0 top-0 h-screen w-[240px] bg-background-card border-r border-border flex flex-col z-50">
            {/* Branded header */}
            <div className="h-auto flex flex-col px-6 py-5 border-b border-border">
                <div className="flex items-center gap-2.5 mb-1">
                    <div className="w-8 h-8 bg-gradient-to-br from-primary to-blue-400 rounded-lg flex items-center justify-center text-white font-bold text-sm">
                        ⬡
                    </div>
                    <div>
                        <span className="text-lg font-bold tracking-tight text-text-primary">AURA-SYNC</span>
                        <span className="text-lg font-light text-text-muted ml-1">EPC</span>
                    </div>
                </div>
                <div className="mt-1 ml-[42px]">
                    <p className="text-[10px] text-text-muted uppercase tracking-widest font-medium">Command Center</p>
                    <div className="flex items-center gap-1.5 mt-0.5">
                        <div className={`w-1.5 h-1.5 rounded-full ${getHealthColor()} ${summary?.overall_health === 'AT_RISK' && !summary?.optimized ? 'animate-pulse' : ''}`} />
                        <span className="text-[10px] text-text-muted font-medium">
                            LIVE · {summary?.project_name || 'Project North Star'}
                        </span>
                    </div>
                </div>
            </div>

            <nav className="flex-1 py-6">
                <ul className="space-y-1">
                    {menuItems.map((item) => (
                        <li key={item.id}>
                            <button
                                onClick={() => setActiveTab(item.id)}
                                className={`w-full flex items-center gap-3 px-6 py-3 transition-all duration-200 group relative ${activeTab === item.id
                                    ? 'text-primary bg-primary/5'
                                    : 'text-text-secondary hover:text-text-primary hover:bg-white/5'
                                    }`}
                            >
                                {activeTab === item.id && (
                                    <div className="absolute left-0 top-0 bottom-0 w-1 bg-primary rounded-r-full" />
                                )}
                                <item.icon className={`w-5 h-5 ${activeTab === item.id ? 'text-primary' : 'text-text-muted group-hover:text-text-secondary'}`} />
                                <span className="font-medium">{item.label}</span>
                            </button>
                        </li>
                    ))}
                </ul>
            </nav>

            {/* Status pill */}
            <div className="p-6 border-t border-border">
                <div className="bg-background-main/50 rounded-xl p-4 border border-border">
                    <div className="flex items-center gap-2 mb-2">
                        <div className={`w-2 h-2 rounded-full ${getHealthColor()}`} />
                        <span className="text-[10px] font-bold text-text-muted uppercase tracking-wider">
                            {getHealthLabel()}
                        </span>
                    </div>
                    {summary && summary.status !== 'no_data' && (
                        <div className="text-[10px] text-text-muted space-y-0.5">
                            <p>{summary.total_tasks} tasks · {summary.critical_tasks} critical</p>
                            <p>₹{summary.total_cost_exposure_lakhs}L exposure</p>
                        </div>
                    )}
                </div>
            </div>
        </aside>
    );
};

export default Sidebar;
