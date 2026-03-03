import React from 'react';

const ProjectOverview = ({ tasks, filterPhase, setFilterPhase, filterZone, setFilterZone }) => {
    if (!tasks || tasks.length === 0) return null;

    // Phase stats
    const phases = ['Civil', 'MEP', 'Electrical', 'Commissioning'];
    const phaseStats = phases.map(phase => {
        const phaseTasks = tasks.filter(t => t.phase === phase);
        const high = phaseTasks.filter(t => t.risk_label === 'High').length;
        const medium = phaseTasks.filter(t => t.risk_label === 'Medium').length;
        const exposure = phaseTasks
            .filter(t => t.risk_label === 'High')
            .reduce((sum, t) => sum + (t.financial_exposure_lakhs || 0), 0);
        return { phase, count: phaseTasks.length, high, medium, exposure };
    }).filter(p => p.count > 0);

    // Zone stats
    const zones = ['Zone-A', 'Zone-B', 'Zone-C'];
    const zoneStats = zones.map(zone => {
        const zoneTasks = tasks.filter(t => t.zone === zone);
        const high = zoneTasks.filter(t => t.risk_label === 'High').length;
        const medium = zoneTasks.filter(t => t.risk_label === 'Medium').length;
        const exposure = zoneTasks
            .filter(t => t.risk_label === 'High')
            .reduce((sum, t) => sum + (t.financial_exposure_lakhs || 0), 0);
        return { zone, count: zoneTasks.length, high, medium, exposure };
    }).filter(z => z.count > 0);

    const getHealthIndicator = (high, medium) => {
        if (high >= 3) return { icon: '🔴', label: `${high} critical`, color: 'text-risk-high' };
        if (high > 0) return { icon: '🔴', label: `${high} critical`, color: 'text-risk-high' };
        if (medium > 0) return { icon: '🟡', label: `${medium} medium`, color: 'text-risk-medium' };
        return { icon: '🟢', label: 'Healthy', color: 'text-risk-low' };
    };

    const phaseIcons = {
        'Civil': '🏗️',
        'MEP': '⚙️',
        'Electrical': '⚡',
        'Commissioning': '🔧',
    };

    return (
        <div className="space-y-3">
            {/* Phase cards */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
                {phaseStats.map(({ phase, count, high, medium, exposure }) => {
                    const health = getHealthIndicator(high, medium);
                    const isActive = filterPhase === phase;
                    return (
                        <button
                            key={phase}
                            onClick={() => setFilterPhase(isActive ? null : phase)}
                            className={`text-left p-4 rounded-xl border transition-all duration-200 ${isActive
                                    ? 'bg-primary/10 border-primary/30 ring-1 ring-primary/20'
                                    : 'bg-background-card border-border hover:border-border-muted hover:bg-white/5'
                                }`}
                        >
                            <div className="flex items-center justify-between mb-2">
                                <span className="text-xs font-bold text-text-muted uppercase tracking-wider">
                                    {phaseIcons[phase]} {phase}
                                </span>
                                {isActive && (
                                    <span className="text-[9px] font-bold text-primary bg-primary/10 px-1.5 py-0.5 rounded">
                                        FILTERED
                                    </span>
                                )}
                            </div>
                            <div className="text-lg font-bold text-text-primary mb-1">{count} tasks</div>
                            <div className={`text-xs font-medium ${health.color}`}>
                                {health.icon} {health.label}
                            </div>
                            {exposure > 0 && (
                                <div className="text-[10px] text-text-muted mt-1">₹{exposure.toFixed(1)}L risk</div>
                            )}
                        </button>
                    );
                })}
            </div>

            {/* Zone cards */}
            <div className="grid grid-cols-3 gap-3">
                {zoneStats.map(({ zone, count, high, medium, exposure }) => {
                    const health = getHealthIndicator(high, medium);
                    const isActive = filterZone === zone;
                    return (
                        <button
                            key={zone}
                            onClick={() => setFilterZone(isActive ? null : zone)}
                            className={`text-left p-3 rounded-xl border transition-all duration-200 ${isActive
                                    ? 'bg-primary/10 border-primary/30 ring-1 ring-primary/20'
                                    : 'bg-background-card border-border hover:border-border-muted hover:bg-white/5'
                                }`}
                        >
                            <div className="flex items-center justify-between">
                                <span className="text-xs font-bold text-text-muted uppercase tracking-wider">
                                    📍 {zone}
                                </span>
                                {isActive && (
                                    <span className="text-[9px] font-bold text-primary bg-primary/10 px-1.5 py-0.5 rounded">
                                        FILTERED
                                    </span>
                                )}
                            </div>
                            <div className="flex items-center gap-3 mt-2">
                                <span className="text-sm font-bold text-text-primary">{count} tasks</span>
                                <span className={`text-xs font-medium ${health.color}`}>
                                    {health.icon} {health.label}
                                </span>
                                {exposure > 0 && (
                                    <span className="text-[10px] text-text-muted">₹{exposure.toFixed(1)}L</span>
                                )}
                            </div>
                        </button>
                    );
                })}
            </div>
        </div>
    );
};

export default ProjectOverview;
