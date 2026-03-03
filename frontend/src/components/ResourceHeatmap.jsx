import React, { useMemo } from 'react';
import Plot from 'react-plotly.js';

const ResourceHeatmap = ({ tasks }) => {
    const { teams, dates, zData, peakInfo } = useMemo(() => {
        if (!tasks || tasks.length === 0) {
            return { teams: [], dates: [], zData: [], peakInfo: null };
        }

        // Get date range from tasks
        const allStarts = tasks.map(t => new Date(t.start_date));
        const allEnds = tasks.map(t => new Date(t.end_date));
        const minDate = new Date(Math.min(...allStarts));
        const maxDate = new Date(Math.max(...allEnds));

        const dateList = [];
        for (let d = new Date(minDate); d <= maxDate; d.setDate(d.getDate() + 1)) {
            dateList.push(new Date(d).toISOString().split('T')[0]);
        }

        // Group tasks by team_name
        const teamMap = {};
        tasks.forEach(task => {
            const team = task.team_name || 'Unassigned';
            if (!teamMap[team]) teamMap[team] = [];
            teamMap[team].push(task);
        });

        const teamNames = Object.keys(teamMap).sort();

        // Calculate utilization per team per day
        const heatData = teamNames.map(team => {
            return dateList.map(date => {
                const activeTasks = teamMap[team].filter(
                    t => date >= t.start_date && date <= t.end_date
                );
                if (activeTasks.length === 0) return 0;

                // Sum workers_required / workers_available for active tasks
                const totalRequired = activeTasks.reduce((sum, t) => sum + (t.workers_required || 0), 0);
                const totalAvailable = activeTasks.reduce((sum, t) => sum + (t.workers_available || 0), 0);

                if (totalAvailable === 0) return 100;
                return Math.min(Math.round((totalRequired / totalAvailable) * 100), 200);
            });
        });

        // Find peak overload
        let peakVal = 0;
        let peakTeam = '';
        let peakDate = '';
        teamNames.forEach((team, ti) => {
            dateList.forEach((date, di) => {
                if (heatData[ti][di] > peakVal) {
                    peakVal = heatData[ti][di];
                    peakTeam = team;
                    peakDate = date;
                }
            });
        });

        return {
            teams: teamNames,
            dates: dateList,
            zData: heatData,
            peakInfo: peakVal > 100 ? { team: peakTeam, date: peakDate, value: peakVal } : null,
        };
    }, [tasks]);

    if (!tasks || tasks.length === 0) {
        return <div className="text-xs text-text-muted">Upload a CSV to see resource allocation.</div>;
    }

    const data = [{
        z: zData,
        x: dates,
        y: teams,
        type: 'heatmap',
        colorscale: [
            [0, '#16A34A'],      // green
            [0.4, '#16A34A'],
            [0.5, '#F59E0B'],    // amber
            [0.7, '#F59E0B'],
            [0.8, '#DC2626'],    // red
            [1, '#DC2626'],
        ],
        showscale: true,
        hoverongaps: false,
        zmin: 0,
        zmax: 200,
        colorbar: {
            tickfont: { color: '#9CA3AF', size: 10 },
            thickness: 12,
            len: 0.8,
            title: { text: '% Load', side: 'right', font: { color: '#9CA3AF', size: 10 } },
            tickvals: [0, 50, 100, 150, 200],
            ticktext: ['0%', '50%', '100%', '150%', '200%'],
        },
        hovertemplate: '%{y}<br>%{x}<br>Load: %{z}%<extra></extra>',
    }];

    const layout = {
        height: Math.max(250, teams.length * 40 + 80),
        margin: { t: 10, b: 60, l: 120, r: 60 },
        paper_bgcolor: 'rgba(0,0,0,0)',
        plot_bgcolor: 'rgba(0,0,0,0)',
        xaxis: {
            tickfont: { color: '#9CA3AF', size: 10 },
            gridcolor: '#1F2937',
            zeroline: false,
            tickangle: -45,
        },
        yaxis: {
            tickfont: { color: '#F9FAFB', size: 11 },
            gridcolor: '#1F2937',
            zeroline: false,
        },
    };

    return (
        <div className="w-full">
            <div className="overflow-hidden">
                <Plot
                    data={data}
                    layout={layout}
                    config={{ displayModeBar: false, responsive: true }}
                    className="w-full"
                    useResizeHandler={true}
                />
            </div>

            {peakInfo && (
                <div className="mt-3 px-3 py-2 bg-risk-high/5 border border-risk-high/15 rounded-lg">
                    <p className="text-xs text-text-secondary">
                        <span className="text-risk-high font-semibold">⚠️ Peak overload:</span>{' '}
                        {peakInfo.team} on {peakInfo.date} at {peakInfo.value}% capacity
                    </p>
                </div>
            )}
        </div>
    );
};

export default ResourceHeatmap;
