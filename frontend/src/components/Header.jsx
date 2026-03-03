import React from 'react';
import { Bell, Search, Globe } from 'lucide-react';

const Header = ({ title, summary }) => {
    const getStatusPill = () => {
        if (!summary || summary.status === 'no_data') {
            return { label: 'NO DATA', bg: 'bg-text-muted/10', text: 'text-text-muted', dot: 'bg-text-muted' };
        }
        if (summary.optimized) {
            return { label: 'OPTIMIZED', bg: 'bg-risk-low/10', text: 'text-risk-low', dot: 'bg-risk-low', border: 'border-risk-low/20' };
        }
        switch (summary.overall_health) {
            case 'AT_RISK':
                return { label: 'AT RISK', bg: 'bg-risk-high/10', text: 'text-risk-high', dot: 'bg-risk-high', pulse: true, border: 'border-risk-high/20' };
            case 'MODERATE':
                return { label: 'MODERATE', bg: 'bg-risk-medium/10', text: 'text-risk-medium', dot: 'bg-risk-medium', border: 'border-risk-medium/20' };
            case 'HEALTHY':
                return { label: 'HEALTHY', bg: 'bg-risk-low/10', text: 'text-risk-low', dot: 'bg-risk-low', border: 'border-risk-low/20' };
            default:
                return { label: 'NO DATA', bg: 'bg-text-muted/10', text: 'text-text-muted', dot: 'bg-text-muted' };
        }
    };

    const status = getStatusPill();

    return (
        <header className="h-16 fixed top-0 right-0 left-[240px] bg-background-card/80 backdrop-blur-md border-b border-border flex items-center justify-between px-8 z-40">
            <div className="flex items-center gap-4">
                <h1 className="text-xl font-semibold tracking-tight text-text-primary">{title}</h1>
                <div className={`flex items-center gap-2 px-2.5 py-1 ${status.bg} rounded-full border ${status.border || 'border-transparent'}`}>
                    <div className={`w-2 h-2 rounded-full ${status.dot} ${status.pulse ? 'animate-pulse' : ''}`} />
                    <span className={`text-[10px] font-bold ${status.text} uppercase tracking-wider`}>{status.label}</span>
                </div>
            </div>

            <div className="flex items-center gap-6">
                <div className="relative group">
                    <Search className="w-5 h-5 text-text-muted group-hover:text-text-secondary cursor-pointer transition-colors" />
                </div>
                <div className="relative group">
                    <Bell className="w-5 h-5 text-text-muted group-hover:text-text-secondary cursor-pointer transition-colors" />
                    <div className="absolute -top-1 -right-1 w-2 h-2 bg-primary rounded-full border-2 border-background-card" />
                </div>
                <div className="h-6 w-px bg-border mx-2" />
                <div className="flex items-center gap-2 cursor-pointer hover:opacity-80 transition-opacity">
                    <Globe className="w-4 h-4 text-text-muted" />
                    <span className="text-sm font-medium text-text-secondary">{summary?.project_name || 'Project North Star'}</span>
                </div>
            </div>
        </header>
    );
};

export default Header;
