import React, { useState, useEffect } from 'react';
import { format, startOfWeek, addDays, isSameDay, isToday, isPast, isFuture } from 'date-fns';
import { useUser } from '../App';
import { plansAPI, goalsAPI, workoutsAPI, calendarAPI } from '../api';
import './TrainingPlan.css';

// Workout type emoji helper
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

// Intensity badge color helper
const getIntensityColor = (intensity) => {
  const colors = {
    recovery: '#999',
    easy: '#34c759',
    moderate: '#ff9500',
    hard: '#ff3b30',
  };
  return colors[intensity?.toLowerCase()] || '#666';
};

// Workout card component
const WorkoutCard = ({ workout, onComplete, onViewDetails }) => {
  const isPastWorkout = isPast(new Date(workout.scheduled_date)) && !isToday(new Date(workout.scheduled_date));
  const isRest = workout.workout_type === 'rest';

  return (
    <div
      className={`workout-card ${workout.completed ? 'completed' : ''} ${isRest ? 'rest' : ''} ${isPastWorkout && !workout.completed ? 'missed' : ''}`}
      onClick={() => onViewDetails(workout)}
    >
      <div className="workout-card-header">
        <div className="workout-date">
          {isToday(new Date(workout.scheduled_date))
            ? 'Today'
            : format(new Date(workout.scheduled_date), 'EEE, MMM d')}
        </div>
        {workout.completed && <span className="badge badge-success">Done</span>}
        {isPastWorkout && !workout.completed && !isRest && (
          <span className="badge badge-danger">Missed</span>
        )}
      </div>

      <div className="workout-type">
        <span className="workout-emoji">{getWorkoutEmoji(workout.workout_type)}</span>
        <span className="workout-type-name">{workout.workout_type}</span>
      </div>

      <h4 className="workout-title">{workout.workout_description}</h4>

      {!isRest && (
        <div className="workout-meta">
          <span>⏱️ {workout.duration_minutes} min</span>
          <span style={{ color: getIntensityColor(workout.intensity) }}>
            ● {workout.intensity}
          </span>
        </div>
      )}

      {!workout.completed && !isRest && !isPastWorkout && (
        <button
          className="btn btn-sm btn-success complete-btn"
          onClick={(e) => {
            e.stopPropagation();
            onComplete(workout);
          }}
        >
          Mark Complete
        </button>
      )}
    </div>
  );
};

// Weekly calendar view
const WeeklyCalendar = ({ workouts, selectedDate, onDateSelect, currentWeekStart }) => {
  const days = [];
  for (let i = 0; i < 7; i++) {
    days.push(addDays(currentWeekStart, i));
  }

  return (
    <div className="weekly-calendar">
      {days.map((day) => {
        const dayWorkouts = workouts.filter((w) =>
          isSameDay(new Date(w.scheduled_date), day)
        );
        const hasWorkout = dayWorkouts.length > 0;
        const workout = dayWorkouts[0];
        const isSelected = isSameDay(day, selectedDate);

        return (
          <div
            key={day.toISOString()}
            className={`calendar-day ${isToday(day) ? 'today' : ''} ${isSelected ? 'selected' : ''}`}
            onClick={() => onDateSelect(day)}
          >
            <div className="day-header">
              <span className="day-name">{format(day, 'EEE')}</span>
              <span className="day-number">{format(day, 'd')}</span>
            </div>
            {hasWorkout && (
              <div className={`day-workout ${workout?.completed ? 'completed' : ''}`}>
                <span className="day-emoji">{getWorkoutEmoji(workout?.workout_type)}</span>
                <span className="day-type">{workout?.workout_type}</span>
                <span className="day-duration">{workout?.duration_minutes}m</span>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
};

// Workout detail modal
const WorkoutDetailModal = ({ workout, onClose, onComplete }) => {
  const [effort, setEffort] = useState(5);
  const [notes, setNotes] = useState('');
  const [completing, setCompleting] = useState(false);

  if (!workout) return null;

  const handleComplete = async () => {
    setCompleting(true);
    try {
      await onComplete(workout, {
        actual_duration_minutes: workout.duration_minutes,
        actual_perceived_effort: effort,
        notes,
      });
      onClose();
    } catch (err) {
      console.error('Failed to complete workout:', err);
    } finally {
      setCompleting(false);
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>
            {getWorkoutEmoji(workout.workout_type)} {workout.workout_type}
          </h2>
          <button className="close-btn" onClick={onClose}>
            ×
          </button>
        </div>

        <div className="modal-body">
          <div className="workout-detail-date">
            {format(new Date(workout.scheduled_date), 'EEEE, MMMM d, yyyy')}
          </div>

          <h3>{workout.workout_description}</h3>

          <div className="workout-detail-meta">
            <div className="meta-item">
              <span className="meta-label">Duration</span>
              <span className="meta-value">{workout.duration_minutes} minutes</span>
            </div>
            <div className="meta-item">
              <span className="meta-label">Intensity</span>
              <span
                className="meta-value"
                style={{ color: getIntensityColor(workout.intensity) }}
              >
                {workout.intensity}
              </span>
            </div>
            {workout.target_heart_rate_zone && (
              <div className="meta-item">
                <span className="meta-label">Target Zone</span>
                <span className="meta-value">{workout.target_heart_rate_zone}</span>
              </div>
            )}
          </div>

          {workout.specific_instructions && (
            <div className="workout-instructions-detail">
              <h4>Instructions</h4>
              <p>{workout.specific_instructions}</p>
            </div>
          )}

          {!workout.completed && workout.workout_type !== 'rest' && (
            <div className="complete-workout-form">
              <h4>Complete Workout</h4>
              <div className="form-group">
                <label className="form-label">Perceived Effort (1-10)</label>
                <div className="effort-slider">
                  <input
                    type="range"
                    min="1"
                    max="10"
                    value={effort}
                    onChange={(e) => setEffort(parseInt(e.target.value))}
                  />
                  <span className="effort-value">{effort}</span>
                </div>
              </div>
              <div className="form-group">
                <label className="form-label">Notes (optional)</label>
                <textarea
                  className="form-textarea"
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="How did it go?"
                  rows={3}
                />
              </div>
              <button
                className="btn btn-success btn-lg"
                onClick={handleComplete}
                disabled={completing}
              >
                {completing ? 'Saving...' : 'Complete Workout'}
              </button>
            </div>
          )}

          {workout.completed && (
            <div className="completed-info">
              <span className="badge badge-success">Completed</span>
              {workout.actual_perceived_effort && (
                <p>Effort: {workout.actual_perceived_effort}/10</p>
              )}
              {workout.notes && <p>Notes: {workout.notes}</p>}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

// Generate plan modal
const GeneratePlanModal = ({ goals, onClose, onGenerate }) => {
  const [selectedGoal, setSelectedGoal] = useState(goals[0]?.id || null);
  const [durationWeeks, setDurationWeeks] = useState(4);
  const [generating, setGenerating] = useState(false);

  const handleGenerate = async () => {
    if (!selectedGoal) return;
    setGenerating(true);
    try {
      await onGenerate(selectedGoal, durationWeeks);
      onClose();
    } catch (err) {
      console.error('Failed to generate plan:', err);
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>Generate Training Plan</h2>
          <button className="close-btn" onClick={onClose}>
            ×
          </button>
        </div>

        <div className="modal-body">
          <div className="form-group">
            <label className="form-label">Select Goal</label>
            <select
              className="form-select"
              value={selectedGoal}
              onChange={(e) => setSelectedGoal(parseInt(e.target.value))}
            >
              {goals.map((goal) => (
                <option key={goal.id} value={goal.id}>
                  {goal.goal_type} - {goal.target_description}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label className="form-label">Plan Duration</label>
            <select
              className="form-select"
              value={durationWeeks}
              onChange={(e) => setDurationWeeks(parseInt(e.target.value))}
            >
              <option value={2}>2 weeks</option>
              <option value={4}>4 weeks</option>
              <option value={6}>6 weeks</option>
              <option value={8}>8 weeks</option>
              <option value={12}>12 weeks</option>
            </select>
          </div>

          <button
            className="btn btn-primary btn-lg"
            onClick={handleGenerate}
            disabled={generating || !selectedGoal}
          >
            {generating ? (
              <>
                <span className="spinner"></span>
                Generating Plan...
              </>
            ) : (
              'Generate Plan'
            )}
          </button>
        </div>
      </div>
    </div>
  );
};

// Main TrainingPlan component
const TrainingPlan = () => {
  const { user } = useUser();
  const [activePlan, setActivePlan] = useState(null);
  const [goals, setGoals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedDate, setSelectedDate] = useState(new Date());
  const [currentWeekStart, setCurrentWeekStart] = useState(startOfWeek(new Date(), { weekStartsOn: 1 }));
  const [selectedWorkout, setSelectedWorkout] = useState(null);
  const [showGenerateModal, setShowGenerateModal] = useState(false);
  const [syncing, setSyncing] = useState(false);

  useEffect(() => {
    fetchData();
  }, [user?.id]);

  const fetchData = async () => {
    if (!user?.id) return;

    setLoading(true);
    try {
      const [plan, userGoals] = await Promise.all([
        plansAPI.getActive(user.id),
        goalsAPI.getAll(user.id, true),
      ]);

      setActivePlan(plan);
      setGoals(userGoals);
    } catch (err) {
      console.error('Failed to fetch plan data:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleCompleteWorkout = async (workout, completionData) => {
    try {
      await workoutsAPI.complete(workout.id, completionData);
      await fetchData(); // Refresh plan
    } catch (err) {
      console.error('Failed to complete workout:', err);
      throw err;
    }
  };

  const handleGeneratePlan = async (goalId, durationWeeks) => {
    try {
      await plansAPI.generate(user.id, goalId, durationWeeks);
      await fetchData(); // Refresh plan
    } catch (err) {
      console.error('Failed to generate plan:', err);
      throw err;
    }
  };

  const handleSyncCalendar = async () => {
    setSyncing(true);
    try {
      await calendarAPI.sync(user.id);
      alert('Workouts synced to calendar!');
    } catch (err) {
      console.error('Failed to sync calendar:', err);
      alert('Failed to sync calendar. Check your settings.');
    } finally {
      setSyncing(false);
    }
  };

  const navigateWeek = (direction) => {
    setCurrentWeekStart((prev) => addDays(prev, direction * 7));
  };

  const workouts = activePlan?.workouts || [];

  // Group workouts by week
  const groupedWorkouts = workouts.reduce((acc, workout) => {
    const weekStart = format(startOfWeek(new Date(workout.scheduled_date), { weekStartsOn: 1 }), 'yyyy-MM-dd');
    if (!acc[weekStart]) {
      acc[weekStart] = [];
    }
    acc[weekStart].push(workout);
    return acc;
  }, {});

  if (loading) {
    return (
      <div className="training-plan loading">
        <div className="spinner"></div>
        <p>Loading training plan...</p>
      </div>
    );
  }

  return (
    <div className="training-plan">
      <div className="page-header">
        <div>
          <h1 className="page-title">Training Plan</h1>
          <p className="page-subtitle">
            {activePlan
              ? `${activePlan.plan_name} • ${format(new Date(activePlan.start_date), 'MMM d')} - ${format(new Date(activePlan.end_date), 'MMM d, yyyy')}`
              : 'No active plan'}
          </p>
        </div>
        <div className="header-actions">
          {activePlan && user?.has_calendar && (
            <button
              className="btn btn-secondary"
              onClick={handleSyncCalendar}
              disabled={syncing}
            >
              {syncing ? 'Syncing...' : '📅 Sync to Calendar'}
            </button>
          )}
          <button
            className="btn btn-primary"
            onClick={() => setShowGenerateModal(true)}
            disabled={goals.length === 0}
          >
            {activePlan ? 'Create New Plan' : 'Generate Plan'}
          </button>
        </div>
      </div>

      {!activePlan ? (
        <div className="no-plan">
          <div className="no-plan-content">
            <h2>No Active Training Plan</h2>
            <p>
              Create a personalized training plan based on your goals and fitness level.
              Our AI coach will design a plan that works for you.
            </p>
            {goals.length === 0 ? (
              <p className="warning">
                Please set a goal in Settings first to generate a training plan.
              </p>
            ) : (
              <button
                className="btn btn-primary btn-lg"
                onClick={() => setShowGenerateModal(true)}
              >
                Generate Training Plan
              </button>
            )}
          </div>
        </div>
      ) : (
        <>
          {/* Weekly navigation */}
          <div className="week-navigation">
            <button className="btn btn-secondary" onClick={() => navigateWeek(-1)}>
              ← Previous Week
            </button>
            <h3>{format(currentWeekStart, 'MMMM d')} - {format(addDays(currentWeekStart, 6), 'MMMM d, yyyy')}</h3>
            <button className="btn btn-secondary" onClick={() => navigateWeek(1)}>
              Next Week →
            </button>
          </div>

          {/* Weekly calendar */}
          <WeeklyCalendar
            workouts={workouts}
            selectedDate={selectedDate}
            onDateSelect={setSelectedDate}
            currentWeekStart={currentWeekStart}
          />

          {/* AI Rationale */}
          {activePlan.ai_rationale && (
            <div className="card plan-rationale">
              <h3>🤖 AI Coach Notes</h3>
              <p>{activePlan.ai_rationale}</p>
            </div>
          )}

          {/* Workout list for selected week */}
          <div className="workouts-section">
            <h3>Workouts This Week</h3>
            <div className="workouts-grid">
              {workouts
                .filter((w) => {
                  const workoutDate = new Date(w.scheduled_date);
                  return (
                    workoutDate >= currentWeekStart &&
                    workoutDate < addDays(currentWeekStart, 7)
                  );
                })
                .sort((a, b) => new Date(a.scheduled_date) - new Date(b.scheduled_date))
                .map((workout) => (
                  <WorkoutCard
                    key={workout.id}
                    workout={workout}
                    onComplete={(w) => setSelectedWorkout(w)}
                    onViewDetails={(w) => setSelectedWorkout(w)}
                  />
                ))}
            </div>
          </div>
        </>
      )}

      {/* Modals */}
      {selectedWorkout && (
        <WorkoutDetailModal
          workout={selectedWorkout}
          onClose={() => setSelectedWorkout(null)}
          onComplete={handleCompleteWorkout}
        />
      )}

      {showGenerateModal && (
        <GeneratePlanModal
          goals={goals}
          onClose={() => setShowGenerateModal(false)}
          onGenerate={handleGeneratePlan}
        />
      )}
    </div>
  );
};

export default TrainingPlan;
