import React, { useState, useEffect } from 'react';
import { format, subDays } from 'date-fns';
import {
  LineChart,
  Line,
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';
import { useUser } from '../App';
import { fitnessAPI, workoutsAPI, coachAPI } from '../api';
import './ProgressView.css';

// Date range options
const DATE_RANGES = [
  { label: '7 Days', days: 7 },
  { label: '14 Days', days: 14 },
  { label: '30 Days', days: 30 },
  { label: '90 Days', days: 90 },
];

// Stat card component
const StatCard = ({ title, value, unit, change, icon }) => (
  <div className="progress-stat-card">
    <div className="stat-icon">{icon}</div>
    <div className="stat-content">
      <span className="stat-title">{title}</span>
      <div className="stat-value">
        {value}
        {unit && <span className="stat-unit">{unit}</span>}
      </div>
      {change !== undefined && (
        <span className={`stat-change ${change >= 0 ? 'positive' : 'negative'}`}>
          {change >= 0 ? '+' : ''}{change}%
        </span>
      )}
    </div>
  </div>
);

// Volume chart component
const VolumeChart = ({ data }) => {
  const chartData = data.map((d) => ({
    date: format(new Date(d.date), 'MMM d'),
    duration: d.duration_minutes || 0,
    distance: d.distance_km || 0,
  }));

  return (
    <div className="chart-container">
      <h3>Training Volume</h3>
      <ResponsiveContainer width="100%" height={250}>
        <AreaChart data={chartData}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e0e0e0" />
          <XAxis dataKey="date" tick={{ fontSize: 12 }} />
          <YAxis tick={{ fontSize: 12 }} />
          <Tooltip />
          <Legend />
          <Area
            type="monotone"
            dataKey="duration"
            name="Duration (min)"
            stroke="#4a90d9"
            fill="rgba(74, 144, 217, 0.2)"
          />
          <Area
            type="monotone"
            dataKey="distance"
            name="Distance (km)"
            stroke="#34c759"
            fill="rgba(52, 199, 89, 0.2)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};

// Heart rate chart component
const HeartRateChart = ({ data }) => {
  const chartData = data
    .filter((d) => d.resting_heart_rate || d.avg_heart_rate)
    .map((d) => ({
      date: format(new Date(d.date), 'MMM d'),
      resting: d.resting_heart_rate,
      average: d.avg_heart_rate,
      max: d.max_heart_rate,
    }));

  return (
    <div className="chart-container">
      <h3>Heart Rate Trends</h3>
      <ResponsiveContainer width="100%" height={250}>
        <LineChart data={chartData}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e0e0e0" />
          <XAxis dataKey="date" tick={{ fontSize: 12 }} />
          <YAxis tick={{ fontSize: 12 }} domain={['auto', 'auto']} />
          <Tooltip />
          <Legend />
          <Line
            type="monotone"
            dataKey="resting"
            name="Resting HR"
            stroke="#4a90d9"
            strokeWidth={2}
            dot={false}
          />
          <Line
            type="monotone"
            dataKey="average"
            name="Avg HR"
            stroke="#ff9500"
            strokeWidth={2}
            dot={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};

// Sleep chart component
const SleepChart = ({ data }) => {
  const chartData = data
    .filter((d) => d.sleep_hours)
    .map((d) => ({
      date: format(new Date(d.date), 'MMM d'),
      hours: d.sleep_hours,
    }));

  return (
    <div className="chart-container">
      <h3>Sleep Duration</h3>
      <ResponsiveContainer width="100%" height={250}>
        <BarChart data={chartData}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e0e0e0" />
          <XAxis dataKey="date" tick={{ fontSize: 12 }} />
          <YAxis tick={{ fontSize: 12 }} domain={[0, 10]} />
          <Tooltip />
          <Bar
            dataKey="hours"
            name="Sleep (hours)"
            fill="#4a90d9"
            radius={[4, 4, 0, 0]}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};

// Workout compliance chart
const ComplianceChart = ({ workouts }) => {
  const completed = workouts.filter((w) => w.completed && w.workout_type !== 'rest').length;
  const total = workouts.filter((w) => w.workout_type !== 'rest').length;
  const percentage = total > 0 ? Math.round((completed / total) * 100) : 0;

  return (
    <div className="chart-container compliance-chart">
      <h3>Workout Compliance</h3>
      <div className="compliance-ring">
        <svg viewBox="0 0 100 100">
          <circle
            className="ring-bg"
            cx="50"
            cy="50"
            r="40"
            fill="none"
            strokeWidth="10"
          />
          <circle
            className="ring-fill"
            cx="50"
            cy="50"
            r="40"
            fill="none"
            strokeWidth="10"
            strokeDasharray={`${percentage * 2.51} 251`}
            transform="rotate(-90 50 50)"
          />
          <text x="50" y="50" textAnchor="middle" dy=".3em" className="ring-text">
            {percentage}%
          </text>
        </svg>
      </div>
      <div className="compliance-stats">
        <div>
          <span className="compliance-value">{completed}</span>
          <span className="compliance-label">Completed</span>
        </div>
        <div>
          <span className="compliance-value">{total}</span>
          <span className="compliance-label">Planned</span>
        </div>
      </div>
    </div>
  );
};

// Activity breakdown component
const ActivityBreakdown = ({ data }) => {
  const activities = data.reduce((acc, d) => {
    if (d.activity_type && d.activity_type !== 'daily_stats') {
      acc[d.activity_type] = (acc[d.activity_type] || 0) + (d.duration_minutes || 0);
    }
    return acc;
  }, {});

  const total = Object.values(activities).reduce((sum, val) => sum + val, 0);

  const sortedActivities = Object.entries(activities)
    .sort((a, b) => b[1] - a[1])
    .map(([type, minutes]) => ({
      type,
      minutes,
      percentage: total > 0 ? Math.round((minutes / total) * 100) : 0,
    }));

  const getActivityEmoji = (type) => {
    const emojis = {
      run: '🏃',
      bike: '🚴',
      swim: '🏊',
      strength: '💪',
      yoga: '🧘',
      walk: '🚶',
      hike: '🥾',
    };
    return emojis[type?.toLowerCase()] || '🏋️';
  };

  return (
    <div className="activity-breakdown">
      <h3>Activity Breakdown</h3>
      <div className="activity-list">
        {sortedActivities.map(({ type, minutes, percentage }) => (
          <div key={type} className="activity-item">
            <span className="activity-emoji">{getActivityEmoji(type)}</span>
            <span className="activity-type">{type}</span>
            <div className="activity-bar-container">
              <div
                className="activity-bar"
                style={{ width: `${percentage}%` }}
              />
            </div>
            <span className="activity-time">{Math.round(minutes)} min</span>
          </div>
        ))}
        {sortedActivities.length === 0 && (
          <p className="no-data">No activity data for this period.</p>
        )}
      </div>
    </div>
  );
};

// AI Analysis component
const AIAnalysis = ({ userId, days }) => {
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchAnalysis = async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await coachAPI.analyze(userId, days);
      setAnalysis(result.analysis);
    } catch (err) {
      console.error('Failed to get analysis:', err);
      setError('Failed to generate analysis');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card ai-analysis">
      <div className="card-header">
        <h3>🤖 AI Training Analysis</h3>
        <button
          className="btn btn-sm btn-primary"
          onClick={fetchAnalysis}
          disabled={loading}
        >
          {loading ? 'Analyzing...' : analysis ? 'Refresh' : 'Get Analysis'}
        </button>
      </div>

      {error && <p className="error-text">{error}</p>}

      {analysis ? (
        <div className="analysis-content">
          <p>{analysis}</p>
        </div>
      ) : (
        <p className="analysis-placeholder">
          Click "Get Analysis" to receive personalized insights about your recent training from our AI coach.
        </p>
      )}
    </div>
  );
};

// Main ProgressView component
const ProgressView = () => {
  const { user } = useUser();
  const [fitnessData, setFitnessData] = useState([]);
  const [workouts, setWorkouts] = useState([]);
  const [dateRange, setDateRange] = useState(30);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchData();
  }, [user?.id, dateRange]);

  const fetchData = async () => {
    if (!user?.id) return;

    setLoading(true);
    try {
      const startDate = format(subDays(new Date(), dateRange), 'yyyy-MM-dd');
      const endDate = format(new Date(), 'yyyy-MM-dd');

      const [fitness, userWorkouts] = await Promise.all([
        fitnessAPI.get(user.id, startDate, endDate),
        workoutsAPI.getUpcoming(user.id, dateRange),
      ]);

      setFitnessData(fitness);
      setWorkouts(userWorkouts);
    } catch (err) {
      console.error('Failed to fetch progress data:', err);
    } finally {
      setLoading(false);
    }
  };

  // Calculate summary statistics
  const calculateStats = () => {
    const activities = fitnessData.filter((d) => d.activity_type && d.activity_type !== 'daily_stats');

    const totalMinutes = activities.reduce((sum, d) => sum + (d.duration_minutes || 0), 0);
    const totalDistance = activities.reduce((sum, d) => sum + (d.distance_km || 0), 0);
    const totalCalories = activities.reduce((sum, d) => sum + (d.calories || 0), 0);
    const avgSleep = fitnessData.length > 0
      ? fitnessData.reduce((sum, d) => sum + (d.sleep_hours || 0), 0) / fitnessData.filter((d) => d.sleep_hours).length
      : 0;

    const completedWorkouts = workouts.filter((w) => w.completed && w.workout_type !== 'rest').length;

    return {
      totalHours: (totalMinutes / 60).toFixed(1),
      totalDistance: totalDistance.toFixed(1),
      totalCalories: Math.round(totalCalories),
      avgSleep: avgSleep.toFixed(1),
      completedWorkouts,
    };
  };

  const stats = calculateStats();

  if (loading) {
    return (
      <div className="progress-view loading">
        <div className="spinner"></div>
        <p>Loading progress data...</p>
      </div>
    );
  }

  return (
    <div className="progress-view">
      <div className="page-header">
        <div>
          <h1 className="page-title">Progress</h1>
          <p className="page-subtitle">Track your training trends and improvements</p>
        </div>
        <div className="date-range-selector">
          {DATE_RANGES.map((range) => (
            <button
              key={range.days}
              className={`range-btn ${dateRange === range.days ? 'active' : ''}`}
              onClick={() => setDateRange(range.days)}
            >
              {range.label}
            </button>
          ))}
        </div>
      </div>

      {/* Summary stats */}
      <div className="stats-grid">
        <StatCard
          title="Training Time"
          value={stats.totalHours}
          unit="hours"
          icon="⏱️"
        />
        <StatCard
          title="Distance"
          value={stats.totalDistance}
          unit="km"
          icon="📏"
        />
        <StatCard
          title="Calories Burned"
          value={stats.totalCalories.toLocaleString()}
          unit=""
          icon="🔥"
        />
        <StatCard
          title="Avg Sleep"
          value={stats.avgSleep}
          unit="hours"
          icon="😴"
        />
        <StatCard
          title="Workouts"
          value={stats.completedWorkouts}
          unit=""
          icon="✅"
        />
      </div>

      {/* Charts grid */}
      <div className="charts-grid">
        <VolumeChart data={fitnessData} />
        <ComplianceChart workouts={workouts} />
        <HeartRateChart data={fitnessData} />
        <SleepChart data={fitnessData} />
      </div>

      {/* Activity breakdown */}
      <div className="breakdown-section">
        <ActivityBreakdown data={fitnessData} />
      </div>

      {/* AI Analysis */}
      <AIAnalysis userId={user?.id} days={dateRange} />
    </div>
  );
};

export default ProgressView;
