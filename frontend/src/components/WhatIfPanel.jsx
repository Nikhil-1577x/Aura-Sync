import React, { useState } from 'react';
import { Play, Loader2, CloudRain, Users, Wrench } from 'lucide-react';

const WhatIfPanel = ({ onRun, disabled }) => {
    const [multiplier, setMultiplier] = useState(1.0);
    const [isLoading, setIsLoading] = useState(false);
    const [activeScenario, setActiveScenario] = useState(null);
    const [error, setError] = useState(null);
    const [impact, setImpact] = useState(null);

    const handleSubmit = async () => {
        if (!onRun) return;
        setIsLoading(true);
        setError(null);
        setActiveScenario('custom');
        try {
            const result = await onRun({ duration_multiplier: multiplier });
            computeImpact(result);
        } catch (err) {
            setError(err?.message ?? 'Scenario run failed');
        } finally {
            setIsLoading(false);
        }
    };

    const handleQuickScenario = async (scenario) => {
        if (!onRun) return;
        setIsLoading(true);
        setError(null);
        setActiveScenario(scenario.id);
        try {
            const result = await onRun(scenario.params);
            computeImpact(result);
        } catch (err) {
            setError(err?.message ?? 'Scenario run failed');
        } finally {
            setIsLoading(false);
        }
    };

    const computeImpact = (result) => {
        if (!result?.tasks) return;
        const highRisk = result.tasks.filter(t => t.risk_label === 'High').length;
        const exposure = result.tasks
            .filter(t => t.risk_label === 'High')
            .reduce((sum, t) => sum + (t.financial_exposure_lakhs || 0), 0);
        setImpact({ highRisk, exposure: exposure.toFixed(1) });
    };

    const scenarios = [
        {
            id: 'workers_absent',
            label: '3 Workers Absent',
            icon: Users,
            params: { worker_reduction: 3, affected_phase: 'All' },
            color: 'text-risk-medium',
        },
        {
            id: 'rain_week',
            label: 'Rain Week',
            icon: CloudRain,
            params: { duration_multiplier: 1.2, affected_tasks: 'weather_sensitive_only' },
            color: 'text-primary',
        },
        {
            id: 'equipment_breakdown',
            label: 'Equipment Breakdown',
            icon: Wrench,
            params: { equipment_available_multiplier: 0.5 },
            color: 'text-risk-high',
        },
    ];

    return (
        <div className="flex flex-col gap-4">
            {error && (
                <div className="text-xs text-risk-high bg-risk-high/10 border border-risk-high/20 px-3 py-2 rounded-lg">
                    {error}
                </div>
            )}

            {/* Quick scenario buttons */}
            <div>
                <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider block mb-2">
                    Quick Scenarios
                </label>
                <div className="grid grid-cols-1 gap-2">
                    {scenarios.map((scenario) => (
                        <button
                            key={scenario.id}
                            onClick={() => handleQuickScenario(scenario)}
                            disabled={disabled || isLoading}
                            className={`w-full px-3 py-2.5 rounded-lg border text-left flex items-center gap-2.5 transition-all disabled:opacity-50 disabled:cursor-not-allowed ${activeScenario === scenario.id
                                    ? 'border-primary/30 bg-primary/5'
                                    : 'border-border hover:border-border-muted hover:bg-white/5'
                                }`}
                        >
                            <scenario.icon className={`w-4 h-4 ${scenario.color} shrink-0`} />
                            <span className="text-xs font-medium text-text-secondary">{scenario.label}</span>
                            {isLoading && activeScenario === scenario.id && (
                                <Loader2 className="w-3 h-3 animate-spin text-primary ml-auto" />
                            )}
                        </button>
                    ))}
                </div>
            </div>

            {/* Duration slider */}
            <div className="space-y-2 border-t border-border/50 pt-4">
                <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider">
                    Custom Duration Multiplier
                </label>
                <div className="flex items-center gap-3">
                    <input
                        type="range"
                        min="0.5"
                        max="2.0"
                        step="0.1"
                        value={multiplier}
                        onChange={(e) => setMultiplier(parseFloat(e.target.value))}
                        disabled={disabled || isLoading}
                        className="flex-1 accent-primary"
                    />
                    <input
                        type="number"
                        min="0.5"
                        max="2.0"
                        step="0.1"
                        value={multiplier}
                        onChange={(e) => setMultiplier(parseFloat(e.target.value || '1'))}
                        disabled={disabled || isLoading}
                        className="w-16 bg-[#1F2937] border border-[#374151] rounded-lg px-2 py-1 text-sm text-text-primary focus:outline-none focus:ring-1 focus:ring-primary transition-all text-center"
                    />
                </div>
                <p className="text-[10px] text-text-muted">
                    {multiplier > 1 ? `+${((multiplier - 1) * 100).toFixed(0)}% longer` : multiplier < 1 ? `${((1 - multiplier) * 100).toFixed(0)}% shorter` : 'No change'}
                </p>
            </div>

            <button
                onClick={handleSubmit}
                disabled={disabled || isLoading || !onRun}
                className="w-full py-2.5 bg-primary hover:bg-primary-hover disabled:opacity-50 disabled:cursor-not-allowed rounded-lg flex items-center justify-center gap-2 text-sm font-medium text-white transition-all transform active:scale-[0.98]"
            >
                {isLoading && activeScenario === 'custom' ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                    <>
                        <Play className="w-4 h-4 fill-current" />
                        Run Analysis
                    </>
                )}
            </button>

            {/* Impact display */}
            {impact && (
                <div className="bg-risk-medium/5 border border-risk-medium/15 rounded-lg px-3 py-2">
                    <p className="text-xs text-text-secondary">
                        <span className="text-risk-medium font-semibold">Impact:</span>{' '}
                        {impact.highRisk} tasks at high risk · ₹{impact.exposure}L exposure
                    </p>
                </div>
            )}
        </div>
    );
};

export default WhatIfPanel;
