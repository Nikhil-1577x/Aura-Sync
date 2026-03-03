import React, { useState, useMemo } from 'react';
import Plot from 'react-plotly.js';

const GanttChart = ({ tasks, filterPhase, filterZone }) => {
    const [showOptimized, setShowOptimized] = useState(false);

    const filteredTasks = useMemo(() => {
        if (!tasks || tasks.length === 0) return [];
        let filtered = [...tasks];
        if (filterPhase) filtered = filtered.filter(t => t.phase === filterPhase);
        if (filterZone) filtered = filtered.filter(t => t.zone === filterZone);
        return filtered;
    }, [tasks, filterPhase, filterZone]);

    if (!filteredTasks || filteredTasks.length === 0) {
        return (
            <div className="flex flex-col items-center justify-center py-16 text-center">
                <div className="w-16 h-16 bg-border/30 rounded-2xl flex items-center justify-center mb-4">
                    <svg className="w-8 h-8 text-text-muted" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 17V7m0 10a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2h2a2 2 0 012 2m0 10a2 2 0 002 2h2a2 2 0 002-2M9 7a2 2 0 012-2h2a2 2 0 012 2m0 10V7" />
                    </svg>
                </div>
                <p className="text-sm text-text-muted">Upload a CSV to render the schedule.</p>
            </div>
        );
    }

    const getRiskColor = (label) => {
        switch (label) {
            case 'High': return '#DC2626';
            case 'Medium': return '#F59E0B';
            case 'Low': return '#16A34A';
            default: return '#2563EB';
        }
    };

    const getRiskIcon = (label) => {
        switch (label) {
            case 'High': return '🔴';
            case 'Medium': return '🟡';
            case 'Low': return '🟢';
            default: return '⚪';
        }
    };

    // Calculate date range
    const allDates = filteredTasks.flatMap(t => {
        const dates = [t.start_date, t.end_date];
        if (showOptimized && t.optimized_start) dates.push(t.optimized_start, t.optimized_end);
        return dates;
    }).filter(Boolean).map(d => new Date(d));

    const minDate = new Date(Math.min(...allDates));
    const maxDate = new Date(Math.max(...allDates));
    minDate.setDate(minDate.getDate() - 7);
    maxDate.setDate(maxDate.getDate() + 7);

    // Check if any task has optimized dates different from original
    const hasOptimizedDates = filteredTasks.some(
        t => t.optimized_start && (t.optimized_start !== t.start_date || t.optimized_end !== t.end_date)
    );

    // Build Gantt traces
    const reversedTasks = [...filteredTasks].reverse();
    const taskNames = reversedTasks.map(t => `${t.task_id} ${t.task_name}`);

    const buildTooltip = (task) => {
        const workerStatus = task.workers_required > task.workers_available ? '⚠️ OVER' : '✓ OK';
        const equipStatus = task.equipment_conflict_flag ? `⚠️ CONFLICT (${task.equipment_shared_with_task})` : '✓ OK';
        const weatherIcon = task.weather_sensitive && task.indoor_outdoor === 'Outdoor' ? '🌧 Outdoor/Sensitive' : task.indoor_outdoor;

        return [
            `<b>${getRiskIcon(task.risk_label)} ${task.task_name}</b>`,
            `──────────────────────────────`,
            `Duration: ${task.planned_duration_days} days planned`,
            `Risk: ${task.risk_label} (score: ${task.risk_score})`,
            `On-Time Prob: ${task.on_time_probability}%`,
            `P90 Duration: ${task.p90_duration} days`,
            `──────────────────────────────`,
            `Workers: ${task.workers_required} req / ${task.workers_available} avail ${workerStatus}`,
            `Equipment: ${task.equipment_type} ${equipStatus}`,
            `Weather: ${weatherIcon}`,
            `──────────────────────────────`,
            `Cost Exposure: ₹${task.financial_exposure_lakhs}L`,
            `Daily Penalty: ₹${task.penalty_per_day_lakhs}L/day`,
            `──────────────────────────────`,
            `Blocks: ${task.downstream_task_count} downstream tasks`,
            `Progress: ${task.progress_percent}% · ${task.task_status}`,
        ].join('<br>');
    };

    const data = reversedTasks.map((task, i) => {
        const startDate = showOptimized && task.optimized_start ? task.optimized_start : task.start_date;
        const endDate = showOptimized && task.optimized_end ? task.optimized_end : task.end_date;

        return {
            x: [startDate, endDate],
            y: [taskNames[i], taskNames[i]],
            type: 'scatter',
            mode: 'lines',
            line: {
                color: getRiskColor(task.risk_label),
                width: Math.max(24, Math.min(36, 600 / filteredTasks.length)),
            },
            hoverinfo: 'text',
            text: buildTooltip(task),
            showlegend: false,
            opacity: task.task_status === 'Completed' ? 0.5 : 1.0,
        };
    });

    // Add phase background shading
    const phases = [...new Set(filteredTasks.map(t => t.phase))];
    const phaseColors = {
        'Civil': 'rgba(59, 130, 246, 0.03)',
        'MEP': 'rgba(168, 85, 247, 0.03)',
        'Electrical': 'rgba(234, 179, 8, 0.03)',
        'Commissioning': 'rgba(34, 197, 94, 0.03)',
    };

    const shapes = [];
    let currentPhase = null;
    let phaseStart = 0;
    reversedTasks.forEach((task, i) => {
        if (task.phase !== currentPhase) {
            if (currentPhase !== null) {
                shapes.push({
                    type: 'rect',
                    xref: 'paper', yref: 'y',
                    x0: 0, x1: 1,
                    y0: phaseStart - 0.5, y1: i - 0.5,
                    fillcolor: phaseColors[currentPhase] || 'rgba(0,0,0,0)',
                    line: { width: 0 },
                    layer: 'below',
                });
            }
            currentPhase = task.phase;
            phaseStart = i;
        }
    });
    // Close last phase
    if (currentPhase !== null) {
        shapes.push({
            type: 'rect',
            xref: 'paper', yref: 'y',
            x0: 0, x1: 1,
            y0: phaseStart - 0.5, y1: reversedTasks.length - 0.5,
            fillcolor: phaseColors[currentPhase] || 'rgba(0,0,0,0)',
            line: { width: 0 },
            layer: 'below',
        });
    }

    const chartHeight = Math.max(400, filteredTasks.length * 36 + 80);

    const layout = {
        height: chartHeight,
        margin: { t: 10, b: 40, l: 240, r: 20 },
        paper_bgcolor: 'rgba(0,0,0,0)',
        plot_bgcolor: 'rgba(0,0,0,0)',
        xaxis: {
            type: 'date',
            gridcolor: '#1F2937',
            zeroline: false,
            tickfont: { color: '#9CA3AF', size: 10 },
            range: [minDate.toISOString().split('T')[0], maxDate.toISOString().split('T')[0]],
        },
        yaxis: {
            gridcolor: '#1F2937',
            zeroline: false,
            tickfont: { color: '#F9FAFB', size: 11, weight: 'medium' },
            autorange: false,
            range: [-0.5, reversedTasks.length - 0.5],
        },
        hoverlabel: {
            bgcolor: '#111827',
            bordercolor: '#374151',
            font: { color: '#F9FAFB', size: 12, family: 'Inter, system-ui, sans-serif' },
            align: 'left',
        },
        shapes,
    };

    // Compute comparison stats
    const origHighRisk = filteredTasks.filter(t => t.risk_label === 'High').length;
    const origExposure = filteredTasks.reduce((sum, t) => sum + (t.financial_exposure_lakhs || 0), 0);

    return (
        <div className="w-full">
            {/* Before/After Toggle */}
            {hasOptimizedDates && (
                <div className="mb-4">
                    <div className="flex items-center gap-3 mb-3">
                        <button
                            onClick={() => setShowOptimized(false)}
                            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${!showOptimized
                                    ? 'bg-primary text-white'
                                    : 'bg-border/50 text-text-muted hover:text-text-secondary'
                                }`}
                        >
                            Original Schedule
                        </button>
                        <button
                            onClick={() => setShowOptimized(true)}
                            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${showOptimized
                                    ? 'bg-risk-low text-white'
                                    : 'bg-border/50 text-text-muted hover:text-text-secondary'
                                }`}
                        >
                            Optimized Schedule
                        </button>
                    </div>
                    {showOptimized && (
                        <div className="bg-risk-low/5 border border-risk-low/20 rounded-lg px-4 py-2 text-xs">
                            <span className="text-risk-low font-semibold">✅ Optimized</span>
                            <span className="text-text-secondary ml-2">
                                — {origHighRisk} critical tasks · ₹{origExposure.toFixed(1)}L exposure managed
                            </span>
                        </div>
                    )}
                </div>
            )}

            {/* Chart */}
            <div className="w-full overflow-hidden">
                <Plot
                    data={data}
                    layout={layout}
                    config={{ displayModeBar: false, responsive: true }}
                    className="w-full"
                    useResizeHandler={true}
                />
            </div>

            {/* Legend */}
            <div className="flex items-center gap-6 mt-3 px-2">
                <div className="flex items-center gap-1.5">
                    <div className="w-3 h-2 rounded-sm bg-risk-high" />
                    <span className="text-[10px] text-text-muted font-medium">High Risk</span>
                </div>
                <div className="flex items-center gap-1.5">
                    <div className="w-3 h-2 rounded-sm bg-risk-medium" />
                    <span className="text-[10px] text-text-muted font-medium">Medium Risk</span>
                </div>
                <div className="flex items-center gap-1.5">
                    <div className="w-3 h-2 rounded-sm bg-risk-low" />
                    <span className="text-[10px] text-text-muted font-medium">Low Risk</span>
                </div>
            </div>
        </div>
    );
};

export default GanttChart;
