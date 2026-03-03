import React, { useState, useMemo } from 'react';
import { ChevronDown, ChevronUp, Filter } from 'lucide-react';

const RecommendationsPanel = ({ tasks }) => {
    const [expandedId, setExpandedId] = useState(null);
    const [phaseFilter, setPhaseFilter] = useState(null);
    const [showFilters, setShowFilters] = useState(false);

    const sortedTasks = useMemo(() => {
        if (!tasks || tasks.length === 0) return [];
        let filtered = [...tasks];
        if (phaseFilter) filtered = filtered.filter(t => t.phase === phaseFilter);

        // Sort: Blocked first → High → Medium → Low
        const riskOrder = { 'High': 1, 'Medium': 2, 'Low': 3 };
        return filtered.sort((a, b) => {
            const statusA = a.task_status === 'Blocked' ? 0 : 1;
            const statusB = b.task_status === 'Blocked' ? 0 : 1;
            if (statusA !== statusB) return statusA - statusB;
            return (riskOrder[a.risk_label] || 4) - (riskOrder[b.risk_label] || 4);
        });
    }, [tasks, phaseFilter]);

    const phases = useMemo(() => {
        if (!tasks) return [];
        return [...new Set(tasks.map(t => t.phase).filter(Boolean))];
    }, [tasks]);

    if (!tasks || tasks.length === 0) {
        return <div className="text-xs text-text-muted">Upload a CSV to generate risk recommendations.</div>;
    }

    const getRiskBadge = (label) => {
        const styles = {
            'High': 'bg-risk-high/15 text-risk-high border-risk-high/20',
            'Medium': 'bg-risk-medium/15 text-risk-medium border-risk-medium/20',
            'Low': 'bg-risk-low/15 text-risk-low border-risk-low/20',
        };
        return styles[label] || 'bg-border text-text-muted border-border';
    };

    const getRiskIcon = (label) => {
        switch (label) {
            case 'High': return '🔴';
            case 'Medium': return '🟡';
            case 'Low': return '🟢';
            default: return '⚪';
        }
    };

    return (
        <div className="space-y-3">
            {/* Filter bar */}
            <div className="flex items-center justify-between">
                <span className="text-xs text-text-muted">
                    {sortedTasks.length} task{sortedTasks.length !== 1 ? 's' : ''}
                    {phaseFilter && ` in ${phaseFilter}`}
                </span>
                <button
                    onClick={() => setShowFilters(!showFilters)}
                    className="flex items-center gap-1 text-xs text-text-muted hover:text-text-secondary transition-colors"
                >
                    <Filter className="w-3 h-3" />
                    Filter
                </button>
            </div>

            {showFilters && (
                <div className="flex flex-wrap gap-2">
                    <button
                        onClick={() => setPhaseFilter(null)}
                        className={`px-2.5 py-1 rounded-md text-[10px] font-semibold transition-all ${!phaseFilter ? 'bg-primary text-white' : 'bg-border/50 text-text-muted hover:text-text-secondary'
                            }`}
                    >
                        All
                    </button>
                    {phases.map(phase => (
                        <button
                            key={phase}
                            onClick={() => setPhaseFilter(phaseFilter === phase ? null : phase)}
                            className={`px-2.5 py-1 rounded-md text-[10px] font-semibold transition-all ${phaseFilter === phase ? 'bg-primary text-white' : 'bg-border/50 text-text-muted hover:text-text-secondary'
                                }`}
                        >
                            {phase}
                        </button>
                    ))}
                </div>
            )}

            {/* Task cards */}
            <div className="space-y-2 max-h-[600px] overflow-y-auto custom-scrollbar pr-1">
                {sortedTasks.map((task) => {
                    const isExpanded = expandedId === task.task_id;
                    const rootCauses = task.root_causes || [];
                    const actions = task.recommended_actions || [];

                    return (
                        <div
                            key={task.task_id}
                            className={`rounded-xl border transition-all duration-200 ${isExpanded ? 'border-border-muted bg-white/[0.02]' : 'border-transparent hover:border-border hover:bg-white/[0.02]'
                                }`}
                        >
                            {/* Header */}
                            <button
                                onClick={() => setExpandedId(isExpanded ? null : task.task_id)}
                                className="w-full text-left p-4 flex items-start gap-3"
                            >
                                <span className="text-sm mt-0.5">{getRiskIcon(task.risk_label)}</span>
                                <div className="flex-1 min-w-0">
                                    <div className="flex items-center gap-2 flex-wrap">
                                        <span className="text-[10px] font-bold text-text-muted">{task.task_id}</span>
                                        <h3 className="text-sm font-semibold text-text-primary truncate">{task.task_name}</h3>
                                    </div>
                                    <div className="flex items-center gap-2 mt-1 flex-wrap">
                                        <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded border ${getRiskBadge(task.risk_label)}`}>
                                            {task.risk_label.toUpperCase()}
                                        </span>
                                        {task.priority && (
                                            <span className="text-[10px] text-text-muted">
                                                {task.priority}
                                            </span>
                                        )}
                                        {task.task_status === 'Blocked' && (
                                            <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-risk-high/20 text-risk-high border border-risk-high/30">
                                                BLOCKED
                                            </span>
                                        )}
                                        <span className="text-[10px] text-text-muted">
                                            {task.phase} · {task.zone} · {task.team_name}
                                        </span>
                                    </div>
                                </div>
                                {isExpanded ? (
                                    <ChevronUp className="w-4 h-4 text-text-muted shrink-0" />
                                ) : (
                                    <ChevronDown className="w-4 h-4 text-text-muted shrink-0" />
                                )}
                            </button>

                            {/* Expanded content */}
                            {isExpanded && (
                                <div className="px-4 pb-4 space-y-4">
                                    {/* Root Causes */}
                                    {rootCauses.length > 0 && rootCauses[0] !== 'No specific risk factors identified' && (
                                        <div className="border-t border-border/50 pt-3">
                                            <h4 className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-2 flex items-center gap-1">
                                                📌 ROOT CAUSES ({rootCauses.length} identified)
                                            </h4>
                                            <ul className="space-y-1">
                                                {rootCauses.map((cause, i) => (
                                                    <li key={i} className="text-xs text-text-secondary flex items-start gap-2">
                                                        <span className="text-text-muted mt-0.5">•</span>
                                                        <span>{cause}</span>
                                                    </li>
                                                ))}
                                            </ul>
                                        </div>
                                    )}

                                    {/* Business Impact */}
                                    <div className="border-t border-border/50 pt-3">
                                        <h4 className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-2 flex items-center gap-1">
                                            💰 BUSINESS IMPACT
                                        </h4>
                                        <div className="grid grid-cols-2 gap-2 text-xs">
                                            <div className="flex items-center gap-1.5">
                                                <span className="text-text-muted">Cost exposure:</span>
                                                <span className="text-risk-high font-semibold">₹{task.financial_exposure_lakhs}L</span>
                                            </div>
                                            <div className="flex items-center gap-1.5">
                                                <span className="text-text-muted">Daily penalty:</span>
                                                <span className="text-text-secondary font-medium">₹{task.penalty_per_day_lakhs}L/day</span>
                                            </div>
                                            {task.downstream_task_count > 0 && (
                                                <div className="flex items-center gap-1.5">
                                                    <span className="text-text-muted">Blocks:</span>
                                                    <span className="text-risk-medium font-medium">{task.downstream_task_count} downstream tasks</span>
                                                </div>
                                            )}
                                            {task.critical_path && (
                                                <div className="flex items-center gap-1.5">
                                                    <span className="text-risk-high font-semibold">⚡ Critical path task</span>
                                                </div>
                                            )}
                                        </div>
                                    </div>

                                    {/* Actions */}
                                    {actions.length > 0 && actions[0] !== 'Monitor closely. No immediate action required.' && (
                                        <div className="border-t border-border/50 pt-3">
                                            <h4 className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-2 flex items-center gap-1">
                                                ✅ RECOMMENDED ACTIONS
                                            </h4>
                                            <ol className="space-y-1.5">
                                                {actions.map((action, i) => (
                                                    <li key={i} className="text-xs text-text-secondary flex items-start gap-2">
                                                        <span className="text-primary font-bold text-[10px] mt-0.5">{i + 1}.</span>
                                                        <span>{action}</span>
                                                    </li>
                                                ))}
                                            </ol>
                                        </div>
                                    )}
                                </div>
                            )}
                        </div>
                    );
                })}
            </div>
        </div>
    );
};

export default RecommendationsPanel;
