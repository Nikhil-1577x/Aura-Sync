import React, { useState } from 'react';
import GanttChart from '../components/GanttChart';
import ResourceHeatmap from '../components/ResourceHeatmap';
import UploadPanel from '../components/UploadPanel';
import WhatIfPanel from '../components/WhatIfPanel';
import RecommendationsPanel from '../components/RecommendationsPanel';
import IntelligenceBanner from '../components/IntelligenceBanner';
import ProjectOverview from '../components/ProjectOverview';

const Dashboard = ({ tasks, summary, isLoading, error, upload, whatIf, optimize }) => {
    const [filterPhase, setFilterPhase] = useState(null);
    const [filterZone, setFilterZone] = useState(null);
    const [isOptimizing, setIsOptimizing] = useState(false);

    const handleOptimize = async () => {
        setIsOptimizing(true);
        try {
            await optimize();
        } catch (e) {
            // error handled in hook
        } finally {
            setIsOptimizing(false);
        }
    };

    return (
        <div className="space-y-6 max-w-[1600px] mx-auto pb-12">
            {error && (
                <div className="bg-risk-high/10 border border-risk-high/20 text-risk-high px-4 py-3 rounded-xl text-sm">
                    {error}
                </div>
            )}

            {/* Intelligence Banner */}
            <IntelligenceBanner
                summary={summary}
                onOptimize={handleOptimize}
                isOptimizing={isOptimizing}
            />

            {/* Phase & Zone Overview */}
            <ProjectOverview
                tasks={tasks}
                filterPhase={filterPhase}
                setFilterPhase={setFilterPhase}
                filterZone={filterZone}
                setFilterZone={setFilterZone}
            />

            {/* Main content grid */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Left: Gantt (takes 2 cols) */}
                <div className="lg:col-span-2 flex flex-col gap-6">
                    <div className="bg-background-card rounded-xl border border-border shadow-lg shadow-black/20 overflow-hidden">
                        <div className="p-5 border-b border-border flex items-center justify-between">
                            <div>
                                <h2 className="text-lg font-medium text-text-primary">Gantt Timeline</h2>
                                {(filterPhase || filterZone) && (
                                    <p className="text-xs text-text-muted mt-0.5">
                                        Filtered: {[filterPhase, filterZone].filter(Boolean).join(' · ')}
                                        <button
                                            onClick={() => { setFilterPhase(null); setFilterZone(null); }}
                                            className="ml-2 text-primary hover:text-primary-hover"
                                        >
                                            Clear
                                        </button>
                                    </p>
                                )}
                            </div>
                            <span className="text-xs text-text-muted px-2 py-1 bg-border rounded-md">
                                {tasks.length} Tasks
                            </span>
                        </div>
                        <div className="p-5">
                            <GanttChart tasks={tasks} filterPhase={filterPhase} filterZone={filterZone} />
                            {isLoading && (
                                <div className="mt-3 text-xs text-text-muted">Loading project results…</div>
                            )}
                        </div>
                    </div>

                    {/* Resource Heatmap */}
                    <div className="bg-background-card rounded-xl border border-border shadow-lg shadow-black/20 overflow-hidden">
                        <div className="p-5 border-b border-border">
                            <h2 className="text-lg font-medium text-text-primary">Resource Overload Map</h2>
                            <p className="text-xs text-text-muted mt-0.5">Peak bottleneck days highlighted</p>
                        </div>
                        <div className="p-5">
                            <ResourceHeatmap tasks={tasks} />
                        </div>
                    </div>
                </div>

                {/* Right column */}
                <div className="flex flex-col gap-6">
                    {/* Recommendations */}
                    <div className="bg-background-card rounded-xl border border-border shadow-lg shadow-black/20 overflow-hidden">
                        <div className="p-5 border-b border-border">
                            <h2 className="text-lg font-medium text-text-primary">Risk Intelligence</h2>
                            <p className="text-xs text-text-muted mt-0.5">AI-generated recommendations</p>
                        </div>
                        <div className="p-5">
                            <RecommendationsPanel tasks={tasks} />
                        </div>
                    </div>

                    {/* Scenario Analysis */}
                    <div className="bg-background-card rounded-xl border border-border shadow-lg shadow-black/20 overflow-hidden">
                        <div className="p-5 border-b border-border">
                            <h2 className="text-lg font-medium text-text-primary">Scenario Analysis</h2>
                            <p className="text-xs text-text-muted mt-0.5">What-if risk simulation</p>
                        </div>
                        <div className="p-5">
                            <WhatIfPanel onRun={whatIf} disabled={isLoading || !tasks.length} />
                        </div>
                    </div>

                    {/* Upload */}
                    <div className="bg-background-card rounded-xl border border-border shadow-lg shadow-black/20 overflow-hidden">
                        <div className="p-5 border-b border-border">
                            <h2 className="text-lg font-medium text-text-primary">Import Project Data</h2>
                        </div>
                        <div className="p-5">
                            <UploadPanel onUpload={upload} />
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default Dashboard;
