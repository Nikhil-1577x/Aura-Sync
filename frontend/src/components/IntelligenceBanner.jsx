import React from 'react';
import { Loader2 } from 'lucide-react';

const IntelligenceBanner = ({ summary, onOptimize, isOptimizing }) => {
    if (!summary || summary.status === 'no_data') {
        return null;
    }

    const isAtRisk = summary.overall_health === 'AT_RISK';
    const isModerate = summary.overall_health === 'MODERATE';
    const isOptimized = summary.optimized;
    const optSummary = summary.optimization_summary;

    // AT RISK + OPTIMIZED
    if (isOptimized && optSummary) {
        return (
            <div className="bg-gradient-to-r from-risk-low/10 to-risk-low/5 border border-risk-low/20 rounded-2xl p-6 relative overflow-hidden">
                <div className="absolute top-0 right-0 w-32 h-32 bg-risk-low/5 rounded-full -translate-y-1/2 translate-x-1/2" />
                <div className="relative">
                    <div className="flex items-center justify-between mb-3">
                        <div className="flex items-center gap-2">
                            <span className="text-lg">✅</span>
                            <h3 className="text-base font-bold text-risk-low tracking-tight">
                                SCHEDULE OPTIMIZED
                            </h3>
                            <span className="text-xs text-text-muted">
                                — {optSummary.tasks_rescheduled} tasks rescheduled
                            </span>
                        </div>
                    </div>

                    <div className="flex items-center gap-6 text-sm">
                        <div className="flex items-center gap-2">
                            <span className="text-text-muted">Delay:</span>
                            <span className="text-text-secondary line-through">{summary.estimated_delay_days}d</span>
                            <span className="text-risk-low font-semibold">→ {Math.max(0, summary.estimated_delay_days - optSummary.days_saved).toFixed(0)}d</span>
                        </div>
                        <div className="flex items-center gap-2">
                            <span className="text-lg">💰</span>
                            <span className="text-risk-low font-semibold">₹{optSummary.cost_saved_lakhs}L protected</span>
                        </div>
                        <div className="flex items-center gap-2">
                            <span className="text-risk-low font-medium">Conflicts: Resolved</span>
                        </div>
                    </div>
                </div>
            </div>
        );
    }

    // AT RISK
    if (isAtRisk) {
        return (
            <div className="bg-gradient-to-r from-risk-high/10 to-risk-high/5 border border-risk-high/20 rounded-2xl p-6 relative overflow-hidden">
                <div className="absolute top-0 right-0 w-32 h-32 bg-risk-high/5 rounded-full -translate-y-1/2 translate-x-1/2" />
                <div className="relative">
                    <div className="flex items-center justify-between mb-4">
                        <div className="flex items-center gap-2">
                            <span className="text-lg animate-pulse">⚠️</span>
                            <h3 className="text-base font-bold text-risk-high tracking-tight uppercase">
                                {summary.project_name} is at risk
                            </h3>
                        </div>
                        <button
                            onClick={onOptimize}
                            disabled={isOptimizing}
                            className="px-4 py-2 bg-primary hover:bg-primary-hover disabled:opacity-50 rounded-lg text-xs font-bold text-white transition-all flex items-center gap-2"
                        >
                            {isOptimizing ? (
                                <>
                                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                                    Optimizing...
                                </>
                            ) : (
                                'Run Optimizer'
                            )}
                        </button>
                    </div>

                    {/* Stat pills */}
                    <div className="flex flex-wrap items-center gap-4 mb-4">
                        <StatPill icon="🔴" label="Critical" value={summary.critical_tasks} color="text-risk-high" />
                        <StatPill icon="⏱️" label="Day Risk" value={`+${summary.estimated_delay_days}`} color="text-risk-medium" />
                        <StatPill icon="💰" label="Exposure" value={`₹${summary.total_cost_exposure_lakhs}L`} color="text-risk-high" />
                        <StatPill icon="🚫" label="Blocked" value={summary.blocked_tasks} color="text-text-secondary" />
                    </div>

                    {/* Narrative */}
                    <p className="text-xs text-text-secondary leading-relaxed">
                        Aura-Sync detected{' '}
                        {summary.equipment_conflicts > 0 && <span className="text-risk-medium font-medium">{summary.equipment_conflicts} equipment conflict{summary.equipment_conflicts > 1 ? 's' : ''}</span>}
                        {summary.equipment_conflicts > 0 && summary.weather_sensitive_tasks > 0 && ', '}
                        {summary.weather_sensitive_tasks > 0 && <span className="text-risk-medium font-medium">{summary.weather_sensitive_tasks} weather-sensitive task{summary.weather_sensitive_tasks > 1 ? 's' : ''}</span>}
                        {' '}in the project timeline. Without intervention, estimated delay is{' '}
                        <span className="text-risk-high font-medium">+{summary.estimated_delay_days} days</span>.
                    </p>
                </div>
            </div>
        );
    }

    // MODERATE
    if (isModerate) {
        return (
            <div className="bg-gradient-to-r from-risk-medium/10 to-risk-medium/5 border border-risk-medium/20 rounded-2xl p-6 relative overflow-hidden">
                <div className="relative">
                    <div className="flex items-center justify-between mb-4">
                        <div className="flex items-center gap-2">
                            <span className="text-lg">🟡</span>
                            <h3 className="text-base font-bold text-risk-medium tracking-tight uppercase">
                                {summary.project_name} — Moderate Risk
                            </h3>
                        </div>
                        <button
                            onClick={onOptimize}
                            disabled={isOptimizing}
                            className="px-4 py-2 bg-primary hover:bg-primary-hover disabled:opacity-50 rounded-lg text-xs font-bold text-white transition-all flex items-center gap-2"
                        >
                            {isOptimizing ? (
                                <>
                                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                                    Optimizing...
                                </>
                            ) : (
                                'Run Optimizer'
                            )}
                        </button>
                    </div>
                    <div className="flex flex-wrap items-center gap-4">
                        <StatPill icon="🟡" label="Medium" value={summary.medium_tasks} color="text-risk-medium" />
                        <StatPill icon="🟢" label="Healthy" value={summary.healthy_tasks} color="text-risk-low" />
                        <StatPill icon="💰" label="Exposure" value={`₹${summary.total_cost_exposure_lakhs}L`} color="text-risk-medium" />
                    </div>
                </div>
            </div>
        );
    }

    // HEALTHY
    return (
        <div className="bg-gradient-to-r from-risk-low/10 to-risk-low/5 border border-risk-low/20 rounded-2xl p-5">
            <div className="flex items-center gap-2">
                <span className="text-lg">✅</span>
                <h3 className="text-base font-bold text-risk-low tracking-tight">
                    {summary.project_name} — All Systems Healthy
                </h3>
            </div>
            <div className="flex items-center gap-4 mt-3">
                <StatPill icon="🟢" label="Tasks" value={summary.total_tasks} color="text-risk-low" />
                <StatPill icon="✅" label="Healthy" value={summary.healthy_tasks} color="text-risk-low" />
            </div>
        </div>
    );
};

const StatPill = ({ icon, label, value, color = 'text-text-primary' }) => (
    <div className="flex items-center gap-1.5 bg-black/20 rounded-lg px-3 py-1.5">
        <span className="text-sm">{icon}</span>
        <span className={`text-sm font-bold ${color}`}>{value}</span>
        <span className="text-[10px] text-text-muted uppercase tracking-wide">{label}</span>
    </div>
);

export default IntelligenceBanner;
