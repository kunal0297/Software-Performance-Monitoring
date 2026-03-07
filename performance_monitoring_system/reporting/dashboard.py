from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import base64


@dataclass
class DashboardConfig:
    title: str = "SPOT Performance Monitoring Dashboard"
    theme: str = "light"
    include_charts: bool = True
    include_alerts: bool = True
    include_trends: bool = True
    include_correlations: bool = True
    time_range: str = "24h"


@dataclass
class ChartData:
    chart_id: str
    chart_type: str
    title: str
    labels: List[str]
    datasets: List[Dict]
    
    def to_json(self) -> str:
        return json.dumps({
            'type': self.chart_type,
            'data': {
                'labels': self.labels,
                'datasets': self.datasets
            },
            'options': self._get_options()
        })
    
    def _get_options(self) -> Dict:
        return {
            'responsive': True,
            'maintainAspectRatio': False,
            'plugins': {
                'legend': {'position': 'top'},
                'title': {'display': True, 'text': self.title}
            }
        }


class DashboardGenerator:
    
    def __init__(self, config: DashboardConfig = None):
        self.config = config or DashboardConfig()
        self._charts: List[ChartData] = []
        self._alerts: List[Dict] = []
        self._trends: Dict = {}
        self._correlations: List[Dict] = {}
        self._summary: Dict = {}
    
    def add_chart(
        self,
        chart_id: str,
        chart_type: str,
        title: str,
        labels: List[str],
        datasets: List[Dict]
    ) -> None:
        chart = ChartData(
            chart_id=chart_id,
            chart_type=chart_type,
            title=title,
            labels=labels,
            datasets=datasets
        )
        self._charts.append(chart)
    
    def add_metric_chart(
        self,
        metric: str,
        timestamps: List[str],
        values: List[float],
        alert_flags: List[bool] = None,
        threshold: float = None
    ) -> None:
        datasets = [{
            'label': metric,
            'data': values,
            'borderColor': '#2196F3',
            'backgroundColor': 'rgba(33, 150, 243, 0.1)',
            'fill': True,
            'tension': 0.4
        }]
        
        if threshold is not None:
            datasets.append({
                'label': 'Threshold',
                'data': [threshold] * len(values),
                'borderColor': '#FF5722',
                'borderDash': [5, 5],
                'pointRadius': 0,
                'fill': False
            })
        
        if alert_flags:
            alert_points = []
            alert_values = []
            for i, is_alert in enumerate(alert_flags):
                if is_alert:
                    alert_points.append(i)
                    alert_values.append(values[i])
            
            if alert_points:
                datasets.append({
                    'label': 'Alerts',
                    'data': [{'x': p, 'y': v} for p, v in zip(alert_points, alert_values)],
                    'type': 'scatter',
                    'backgroundColor': '#FF5722',
                    'pointRadius': 6
                })
        
        self.add_chart(
            chart_id=f"chart_{metric}",
            chart_type="line",
            title=f"{metric} Over Time",
            labels=timestamps,
            datasets=datasets
        )
    
    def add_comparison_chart(
        self,
        metric1: str,
        metric2: str,
        values1: List[float],
        values2: List[float]
    ) -> None:
        max_val = max(max(values1), max(values2))
        if max_val > 0:
            norm1 = [v / max_val * 100 for v in values1]
            norm2 = [v / max_val * 100 for v in values2]
        else:
            norm1 = values1
            norm2 = values2
        
        datasets = [
            {
                'label': metric1,
                'data': norm1,
                'borderColor': '#2196F3',
                'backgroundColor': 'rgba(33, 150, 243, 0.1)',
                'fill': True,
                'tension': 0.4
            },
            {
                'label': metric2,
                'data': norm2,
                'borderColor': '#4CAF50',
                'backgroundColor': 'rgba(76, 175, 80, 0.1)',
                'fill': True,
                'tension': 0.4
            }
        ]
        
        self.add_chart(
            chart_id=f"chart_compare_{metric1}_{metric2}",
            chart_type="line",
            title=f"{metric1} vs {metric2} Comparison",
            labels=[str(i) for i in range(len(values1))],
            datasets=datasets
        )
    
    def set_alerts(self, alerts: List[Dict]) -> None:
        self._alerts = alerts
    
    def set_trends(self, trends: Dict) -> None:
        self._trends = trends
    
    def set_correlations(self, correlations: List[Dict]) -> None:
        self._correlations = correlations
    
    def set_summary(self, summary: Dict) -> None:
        self._summary = summary
    
    def generate(self) -> str:
        charts_json = json.dumps([{
            'id': c.chart_id,
            'config': json.loads(c.to_json())
        } for c in self._charts])
        
        html = self._get_html_template()
        
        html = html.replace('{{TITLE}}', self.config.title)
        html = html.replace('{{THEME}}', self.config.theme)
        html = html.replace('{{CHARTS_JSON}}', charts_json)
        html = html.replace('{{ALERTS_JSON}}', json.dumps(self._alerts))
        html = html.replace('{{TRENDS_JSON}}', json.dumps(self._trends))
        html = html.replace('{{CORRELATIONS_JSON}}', json.dumps(self._correlations))
        html = html.replace('{{SUMMARY_JSON}}', json.dumps(self._summary))
        html = html.replace('{{TIMESTAMP}}', datetime.now().isoformat())
        
        return html
    
    def save(self, path: str) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        html = self.generate()
        with open(path, 'w', encoding='utf-8') as f:
            f.write(html)
    
    def _get_html_template(self) -> str:
        return """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{TITLE}}</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <style>
        :root {
            --primary-color: #2196F3;
            --secondary-color: #FFC107;
            --danger-color: #FF5722;
            --success-color: #4CAF50;
            --background-color: #f5f5f5;
            --card-background: #ffffff;
            --text-color: #333333;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 0;
            background-color: var(--background-color);
            color: var(--text-color);
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
        }
        
        header {
            background: linear-gradient(135deg, var(--primary-color), #1976D2);
            color: white;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        
        header h1 {
            margin: 0;
            font-size: 28px;
        }
        
        header .timestamp {
            font-size: 14px;
            opacity: 0.8;
            margin-top: 5px;
        }
        
        .summary-cards {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }
        
        .card {
            background: var(--card-background);
            border-radius: 8px;
            padding: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        
        .card h3 {
            margin: 0 0 10px 0;
            font-size: 14px;
            color: #666;
            text-transform: uppercase;
        }
        
        .card .value {
            font-size: 32px;
            font-weight: bold;
            color: var(--primary-color);
        }
        
        .card.critical .value {
            color: var(--danger-color);
        }
        
        .card.warning .value {
            color: var(--secondary-color);
        }
        
        .chart-container {
            background: var(--card-background);
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        
        .chart-wrapper {
            height: 300px;
            position: relative;
        }
        
        .alerts-section {
            background: var(--card-background);
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        
        .alert-item {
            padding: 12px;
            margin-bottom: 10px;
            border-radius: 4px;
            border-left: 4px solid;
        }
        
        .alert-item.critical {
            background: #FFEBEE;
            border-color: var(--danger-color);
        }
        
        .alert-item.warning {
            background: #FFF8E1;
            border-color: var(--secondary-color);
        }
        
        .alert-item .metric {
            font-weight: bold;
            font-size: 16px;
        }
        
        .alert-item .details {
            font-size: 14px;
            color: #666;
            margin-top: 4px;
        }
        
        .trends-section {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }
        
        .trend-card {
            background: var(--card-background);
            border-radius: 8px;
            padding: 15px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        
        .trend-card .trend-indicator {
            display: inline-block;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 12px;
            font-weight: bold;
        }
        
        .trend-card .trend-indicator.increasing {
            background: #FFEBEE;
            color: var(--danger-color);
        }
        
        .trend-card .trend-indicator.decreasing {
            background: #E8F5E9;
            color: var(--success-color);
        }
        
        .trend-card .trend-indicator.stable {
            background: #E3F2FD;
            color: var(--primary-color);
        }
        
        footer {
            text-align: center;
            padding: 20px;
            color: #666;
            font-size: 12px;
        }
        
        @media (max-width: 768px) {
            .summary-cards {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>{{TITLE}}</h1>
            <div class="timestamp">Generated: {{TIMESTAMP}}</div>
        </header>
        
        <div class="summary-cards" id="summaryCards"></div>
        
        <div class="trends-section" id="trendsSection"></div>
        
        <div class="alerts-section" id="alertsSection">
            <h2>Recent Alerts</h2>
            <div id="alertsList"></div>
        </div>
        
        <div id="chartsContainer"></div>
        
        <footer>
            <p>SPOT Performance Monitoring System - Automated Intelligent Monitoring</p>
        </footer>
    </div>
    
    <script>
        const chartsData = {{CHARTS_JSON}};
        const alertsData = {{ALERTS_JSON}};
        const trendsData = {{TRENDS_JSON}};
        const correlationsData = {{CORRELATIONS_JSON}};
        const summaryData = {{SUMMARY_JSON}};
        
        function renderSummary() {
            const container = document.getElementById('summaryCards');
            if (!summaryData || Object.keys(summaryData).length === 0) {
                return;
            }
            
            let html = '';
            
            if (summaryData.total_alerts !== undefined) {
                html += `
                    <div class="card">
                        <h3>Total Alerts</h3>
                        <div class="value">${summaryData.total_alerts}</div>
                    </div>
                `;
            }
            
            if (summaryData.critical !== undefined) {
                html += `
                    <div class="card critical">
                        <h3>Critical</h3>
                        <div class="value">${summaryData.critical}</div>
                    </div>
                `;
            }
            
            if (summaryData.warning !== undefined) {
                html += `
                    <div class="card warning">
                        <h3>Warning</h3>
                        <div class="value">${summaryData.warning}</div>
                    </div>
                `;
            }
            
            if (summaryData.metrics_analyzed !== undefined) {
                html += `
                    <div class="card">
                        <h3>Metrics</h3>
                        <div class="value">${Array.isArray(summaryData.metrics_analyzed) ? summaryData.metrics_analyzed.length : 0}</div>
                    </div>
                `;
            }
            
            container.innerHTML = html;
        }
        
        function renderAlerts() {
            const container = document.getElementById('alertsList');
            if (!alertsData || alertsData.length === 0) {
                container.innerHTML = '<p>No alerts to display.</p>';
                return;
            }
            
            let html = '';
            alertsData.slice(0, 20).forEach(alert => {
                const severityClass = alert.severity === 'CRITICAL' ? 'critical' : 'warning';
                html += `
                    <div class="alert-item ${severityClass}">
                        <div class="metric">${alert.metric}</div>
                        <div class="details">
                            Severity: ${alert.severity} | 
                            Value: ${alert.value.toFixed(2)} | 
                            Z-Score: ${alert.z_score.toFixed(2)} |
                            Time: ${new Date(alert.timestamp).toLocaleString()}
                        </div>
                    </div>
                `;
            });
            
            container.innerHTML = html;
        }
        
        function renderTrends() {
            const container = document.getElementById('trendsSection');
            if (!trendsData || Object.keys(trendsData).length === 0) {
                container.style.display = 'none';
                return;
            }
            
            let html = '';
            for (const [metric, trend] of Object.entries(trendsData)) {
                const trendClass = trend.direction || 'stable';
                html += `
                    <div class="trend-card">
                        <h3>${metric}</h3>
                        <div>
                            <span class="trend-indicator ${trendClass}">${trendClass.toUpperCase()}</span>
                        </div>
                        <p>Slope: ${(trend.slope || 0).toFixed(4)}</p>
                        <p>Change: ${(trend.percentage_change || 0).toFixed(2)}%</p>
                        <p>Confidence: ${((trend.confidence || 0) * 100).toFixed(1)}%</p>
                    </div>
                `;
            }
            
            container.innerHTML = html;
        }
        
        function renderCharts() {
            const container = document.getElementById('chartsContainer');
            if (!chartsData || chartsData.length === 0) {
                return;
            }
            
            let html = '';
            chartsData.forEach(chart => {
                html += `
                    <div class="chart-container">
                        <h3>${chart.config.data.datasets[0]?.label || 'Chart'}</h3>
                        <div class="chart-wrapper">
                            <canvas id="${chart.id}"></canvas>
                        </div>
                    </div>
                `;
            });
            
            container.innerHTML = html;
            
            chartsData.forEach(chart => {
                const ctx = document.getElementById(chart.id);
                if (ctx) {
                    new Chart(ctx, chart.config);
                }
            });
        }
        
        document.addEventListener('DOMContentLoaded', function() {
            renderSummary();
            renderAlerts();
            renderTrends();
            renderCharts();
        });
    </script>
</body>
</html>"""


def generate_metric_dashboard(
    metric: str,
    timestamps: List[str],
    values: List[float],
    alerts: List[Dict] = None,
    output_path: str = None
) -> str:
    generator = DashboardGenerator()
    
    alert_flags = None
    if alerts:
        alert_flags = [False] * len(values)
        for alert in alerts:
            if 'timestamp' in alert:
                try:
                    idx = timestamps.index(alert['timestamp'])
                    if idx >= 0:
                        alert_flags[idx] = True
                except (ValueError, KeyError):
                    pass
    
    generator.add_metric_chart(
        metric=metric,
        timestamps=timestamps,
        values=values,
        alert_flags=alert_flags
    )
    
    if alerts:
        generator.set_alerts(alerts)
    
    html = generator.generate()
    
    if output_path:
        generator.save(output_path)
    
    return html
