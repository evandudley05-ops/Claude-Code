import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { format, isToday, isTomorrow, addDays } from 'date-fns';
import { useUser } from '../App';
import { workoutsAPI, fitnessAPI, plansAPI, coachAPI } from '../api';
import './Dashboard.css';

// Quick stat card component
const StatCard = ({ icon, label, value, change, changeType }) => (
  <div className="stat-card">
    <div className="stat-card-header">
      <span className="stat-card-icon">{icon}</span>
      <span className="stat-card-label">{label}</span>
    </div>
    <div className="stat-card-value">{value}</div>
    {change && (
      <div className={`stat-card-change ${changeType}`}>
        {changeType === 'positive' ? '+' : ''}{change}
      </div>
    )}
  </div>
);

// Today's workout component
const TodaysWorkout = ({ workout, onComplete }) => {
  if (!workout) {
    return (
      <div className="card todays-workout empty">
        <h3>Today's Workout</h3>
        <p className="no-workout">No workout scheduled for today. Enjoy your rest!</p>
      </div>
    );
  }

  const isRest = workout.workout_type === 'rest';

  return (
    <div className={`card todays-workout ${isRest ? 'rest-day' : ''}`}>
      <div className="card-header">
        <h3>Today's Workout</h3>
        {!isRest && !workout.completed && (
          <button className="btn btn-sm btn-success" onClick={() => onComplete(workout)}>
            Mark Complete
          </button>
        )}
        {workout.completed && (
          <span className="badge badge-success">Completed</span>
        )}
      </div>

      <div className="workout-details">
        <div className="workout-type-badge">
          <span className="workout-emoji">{getWorkoutEmoji(workout.workout_type)}</span>
          <span className="workout-type-name">{workout.workout_type}</span>
        </div>

        <h4 className="workout-title">{workout.workout_description}</h4>

        {!isRest && (
          <div className="workout-meta">
            <span>⏱️ {workout.duration_minutes} min</span>
            <span>💪 {workout.intensity}</span>
            {workout.target_heart_rate_zone && (
              <span>❤️ {workout.target_heart_rate_zone}</span>
            )}
          </div>
        )}

        {workout.specific_instructions && (
          <div className="workout-instructions">
            <h5>Instructions:</h5>
            <p>{workout.specific_instructions}</p>
          </div>
        )}
      </div>
    </div>
  );
};

// Week overview component
const WeekOverview = ({ workouts }) => {
  const days = [];
  const today = new Date();

  for (let i = 0; i < 7; i++) {
    const date = addDays(today, i);
    const workout = workouts.find(
      (w) => format(new Date(w.scheduled_date), 'yyyy-MM-dd') === format(date, 'yyyy-MM-dd')
    );

    days.push({
      date,
      workout,
      isToday: isToday(date),
      isTomorrow: isTomorrow(date),
    });
  }

  return (
    <div className="card week-overview">
      <h3>This Week</h3>
      <div className="week-grid">
        {days.map((day, index) => (
          <div
            key={index}
            className={`week-day ${day.isToday ? 'today' : ''} ${day.workout?.completed ? 'completed' : ''}`}
          >
            <div className="day-name">
              {day.isToday ? 'Today' : day.isTomorrow ? 'Tomorrow' : format(day.date, 'EEE')}
            </div>
            <div className="day-date">{format(day.date, 'd')}</div>
            {day.workout ? (
              <div className="day-workout">
                <span className="day-emoji">{getWorkoutEmoji(day.workout.workout_type)}</span>
                <span className="day-type">{day.workout.workout_type}</span>
              </div>
            ) : (
              <div className="day-workout empty">-</div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};

// AI Chat component
const AIChat = ({ userId }) => {
  const [message, setMessage] = useState('');
  const [chatHistory, setChatHistory] = useState([]);
  const [loading, setLoading] = useState(false);

  const handleSend = async () => {
    if (!message.trim() || loading) return;

    const userMessage = message.trim();
    setMessage('');
    setChatHistory((prev) => [...prev, { role: 'user', content: userMessage }]);
    setLoading(true);

    try {
      const response = await coachAPI.chat(userId, userMessage);
      setChatHistory((prev) => [...prev, { role: 'assistant', content: response.response }]);
    } catch (error) {
      console.error('Chat error:', error);
      setChatHistory((prev) => [
        ...prev,
        { role: 'assistant', content: 'Sorry, I encountered an error. Please try again.' },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="card ai-chat">
      <h3>Ask Your AI Coach</h3>
      <div className="chat-messages">
        {chatHistory.length === 0 ? (
          <div className="chat-placeholder">
            <p>Ask me anything about your training!</p>
            <div className="chat-suggestions">
              <button onClick={() => setMessage('How should I feel during my easy runs?')}>
                How should I feel during my easy runs?
              </button>
              <button onClick={() => setMessage('Should I train today if I slept poorly?')}>
                Should I train today if I slept poorly?
              </button>
              <button onClick={() => setMessage('What should I eat before a long run?')}>
                What should I eat before a long run?
              </button>
            </div>
          </div>
        ) : (
          chatHistory.map((msg, index) => (
            <div key={index} className={`chat-message ${msg.role}`}>
              <div className="message-content">{msg.content}</div>
            </div>
          ))
        )}
        {loading && (
          <div className="chat-message assistant loading">
            <div className="spinner"></div>
          </div>
        )}
      </div>
      <div className="chat-input">
        <input
          type="text"
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="Ask your AI coach..."
          disabled={loading}
        />
        <button className="btn btn-primary" onClick={handleSend} disabled={loading || !message.trim()}>
          Send
        </button>
      </div>
    </div>
  );
};

// Recovery status component
const RecoveryStatus = ({ fitnessData }) => {
  const latestData = fitnessData[0];

  if (!latestData) {
    return (
      <div className="card recovery-status">
        <h3>Recovery Status</h3>
        <p className="no-data">No recent data. Sync with Garmin to see your recovery status.</p>
      </div>
    );
  }

  const getRecoveryLevel = () => {
    // Simple heuristic based on available data
    let score = 100;
    if (latestData.sleep_hours && latestData.sleep_hours < 7) {
      score -= 20;
    }
    if (latestData.stress_score && latestData.stress_score > 50) {
      score -= 15;
    }
    if (latestData.resting_heart_rate && latestData.resting_heart_rate > 65) {
      score -= 10;
    }
    return score;
  };

  const recoveryScore = getRecoveryLevel();
  const status = recoveryScore >= 80 ? 'good' : recoveryScore >= 60 ? 'moderate' : 'poor';

  return (
    <div className={`card recovery-status ${status}`}>
      <h3>Recovery Status</h3>
      <div className="recovery-indicator">
        <div className="recovery-score">{recoveryScore}%</div>
        <div className="recovery-label">{status === 'good' ? 'Ready to Train' : status === 'moderate' ? 'Moderate Recovery' : 'Need More Rest'}</div>
      </div>
      <div className="recovery-metrics">
        {latestData.sleep_hours && (
          <div className="metric">
            <span className="metric-icon">😴</span>
            <span className="metric-label">Sleep</span>
            <span className="metric-value">{latestData.sleep_hours.toFixed(1)}h</span>
          </div>
        )}
        {latestData.resting_heart_rate && (
          <div className="metric">
            <span className="metric-icon">❤️</span>
            <span className="metric-label">Resting HR</span>
            <span className="metric-value">{latestData.resting_heart_rate} bpm</span>
          </div>
        )}
        {latestData.hrv && (
          <div className="metric">
            <span className="metric-icon">📊</span>
            <span className="metric-label">HRV</span>
            <span className="metric-value">{latestData.hrv.toFixed(0)} ms</span>
          </div>
        )}
        {latestData.stress_score && (
          <div className="metric">
            <span className="metric-icon">🧘</span>
            <span className="metric-label">Stress</span>
            <span className="metric-value">{latestData.stress_score}</span>
          </div>
        )}
      </div>
    </div>
  );
};

// Helper function to get workout emoji
const getWorkoutEmoji = (type) => {
  const emojis = {
    run: '🏃',
    bike: '🚴',
    swim: '🏊',
    strength: '💪',
    yoga: '🧘',
    rest: '😴',
    recovery: '🧘',
    cross_training: '🎯',
    hike: '🥾',
    walk: '🚶',
  };
  return emojis[type?.toLowerCase()] || '🏋️';
};

// Main Dashboard component
const Dashboard = () => {
  const { user } = useUser();
  const navigate = useNavigate();
  const [upcomingWorkouts, setUpcomingWorkouts] = useState([]);
  const [fitnessData, setFitnessData] = useState([]);
  const [activePlan, setActivePlan] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchData = async () => {
      if (!user?.id) return;

      setLoading(true);
      try {
        // Fetch data in parallel
        const [workouts, fitness, plan] = await Promise.all([
          workoutsAPI.getUpcoming(user.id, 7),
          fitnessAPI.get(user.id),
          plansAPI.getActive(user.id),
        ]);

        setUpcomingWorkouts(workouts);
        setFitnessData(fitness);
        setActivePlan(plan);
      } catch (err) {
        console.error('Failed to fetch dashboard data:', err);
        setError('Failed to load dashboard data');
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [user?.id]);

  const handleCompleteWorkout = async (workout) => {
    try {
      await workoutsAPI.complete(workout.id, {
        actual_duration_minutes: workout.duration_minutes,
        actual_perceived_effort: 5,
      });

      // Refresh workouts
      const workouts = await workoutsAPI.getUpcoming(user.id, 7);
      setUpcomingWorkouts(workouts);
    } catch (err) {
      console.error('Failed to complete workout:', err);
    }
  };

  const todaysWorkout = upcomingWorkouts.find((w) =>
    isToday(new Date(w.scheduled_date))
  );

  // Calculate weekly stats
  const weeklyStats = {
    workouts: upcomingWorkouts.filter((w) => w.completed).length,
    totalMinutes: upcomingWorkouts
      .filter((w) => w.completed)
      .reduce((sum, w) => sum + (w.actual_duration_minutes || w.duration_minutes), 0),
    plannedWorkouts: upcomingWorkouts.filter((w) => w.workout_type !== 'rest').length,
  };

  if (loading) {
    return (
      <div className="dashboard loading">
        <div className="spinner"></div>
        <p>Loading dashboard...</p>
      </div>
    );
  }

  return (
    <div className="dashboard">
      <div className="page-header">
        <h1 className="page-title">Welcome back, {user?.name?.split(' ')[0]}!</h1>
        <p className="page-subtitle">{format(new Date(), 'EEEE, MMMM d, yyyy')}</p>
      </div>

      {!activePlan && (
        <div className="card no-plan-banner">
          <h3>No Active Training Plan</h3>
          <p>Create a training plan to get personalized workouts based on your goals.</p>
          <button className="btn btn-primary" onClick={() => navigate('/plan')}>
            Create Training Plan
          </button>
        </div>
      )}

      <div className="dashboard-grid">
        <div className="dashboard-main">
          <TodaysWorkout workout={todaysWorkout} onComplete={handleCompleteWorkout} />
          <WeekOverview workouts={upcomingWorkouts} />
          <AIChat userId={user?.id} />
        </div>

        <div className="dashboard-sidebar">
          <div className="stats-grid">
            <StatCard
              icon="🏋️"
              label="Workouts This Week"
              value={`${weeklyStats.workouts}/${weeklyStats.plannedWorkouts}`}
            />
            <StatCard
              icon="⏱️"
              label="Training Time"
              value={`${Math.round(weeklyStats.totalMinutes / 60 * 10) / 10}h`}
            />
          </div>

          <RecoveryStatus fitnessData={fitnessData} />

          {activePlan && (
            <div className="card plan-summary">
              <h3>Current Plan</h3>
              <p className="plan-name">{activePlan.plan_name}</p>
              <p className="plan-dates">
                {format(new Date(activePlan.start_date), 'MMM d')} -{' '}
                {format(new Date(activePlan.end_date), 'MMM d, yyyy')}
              </p>
              <button className="btn btn-secondary btn-sm" onClick={() => navigate('/plan')}>
                View Full Plan
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
