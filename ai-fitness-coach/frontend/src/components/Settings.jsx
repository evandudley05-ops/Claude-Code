import React, { useState, useEffect } from 'react';
import { useUser } from '../App';
import { goalsAPI, fitnessAPI } from '../api';
import './Settings.css';

const ACTIVITY_OPTIONS = [
  { id: 'running', label: 'Running', icon: '🏃' },
  { id: 'cycling', label: 'Cycling', icon: '🚴' },
  { id: 'swimming', label: 'Swimming', icon: '🏊' },
  { id: 'strength', label: 'Strength Training', icon: '💪' },
  { id: 'yoga', label: 'Yoga', icon: '🧘' },
  { id: 'hiking', label: 'Hiking', icon: '🥾' },
  { id: 'walking', label: 'Walking', icon: '🚶' },
  { id: 'cross_training', label: 'Cross Training', icon: '🎯' },
];

const GOAL_TYPES = [
  { id: 'general_fitness', label: 'General Fitness' },
  { id: 'performance', label: 'Performance' },
  { id: 'weight_loss', label: 'Weight Loss' },
  { id: 'race_prep', label: 'Race Preparation' },
];

const FITNESS_LEVELS = [
  { id: 'beginner', label: 'Beginner' },
  { id: 'intermediate', label: 'Intermediate' },
  { id: 'advanced', label: 'Advanced' },
];

// Profile settings section
const ProfileSection = ({ user, onUpdate }) => {
  const [formData, setFormData] = useState({
    name: user?.name || '',
    age: user?.age || '',
    sex: user?.sex || '',
    weight_kg: user?.weight_kg || '',
    height_cm: user?.height_cm || '',
  });
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState(null);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setMessage(null);

    try {
      await onUpdate({
        name: formData.name,
        age: parseInt(formData.age),
        sex: formData.sex,
        weight_kg: formData.weight_kg ? parseFloat(formData.weight_kg) : null,
        height_cm: formData.height_cm ? parseFloat(formData.height_cm) : null,
      });
      setMessage({ type: 'success', text: 'Profile updated successfully!' });
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to update profile' });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="settings-section">
      <h2>Profile</h2>
      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label className="form-label">Name</label>
          <input
            type="text"
            name="name"
            className="form-input"
            value={formData.name}
            onChange={handleChange}
          />
        </div>

        <div className="form-row">
          <div className="form-group">
            <label className="form-label">Age</label>
            <input
              type="number"
              name="age"
              className="form-input"
              value={formData.age}
              onChange={handleChange}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Sex</label>
            <select
              name="sex"
              className="form-select"
              value={formData.sex}
              onChange={handleChange}
            >
              <option value="">Select...</option>
              <option value="male">Male</option>
              <option value="female">Female</option>
              <option value="other">Other</option>
            </select>
          </div>
        </div>

        <div className="form-row">
          <div className="form-group">
            <label className="form-label">Weight (kg)</label>
            <input
              type="number"
              name="weight_kg"
              className="form-input"
              value={formData.weight_kg}
              onChange={handleChange}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Height (cm)</label>
            <input
              type="number"
              name="height_cm"
              className="form-input"
              value={formData.height_cm}
              onChange={handleChange}
            />
          </div>
        </div>

        {message && (
          <div className={`message ${message.type}`}>{message.text}</div>
        )}

        <button type="submit" className="btn btn-primary" disabled={saving}>
          {saving ? 'Saving...' : 'Save Profile'}
        </button>
      </form>
    </div>
  );
};

// Goals section
const GoalsSection = ({ userId }) => {
  const [goals, setGoals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [editingGoal, setEditingGoal] = useState(null);
  const [showAddForm, setShowAddForm] = useState(false);

  useEffect(() => {
    fetchGoals();
  }, [userId]);

  const fetchGoals = async () => {
    try {
      const data = await goalsAPI.getAll(userId);
      setGoals(data);
    } catch (err) {
      console.error('Failed to fetch goals:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleAddGoal = async (goalData) => {
    try {
      await goalsAPI.create({
        user_id: userId,
        ...goalData,
      });
      await fetchGoals();
      setShowAddForm(false);
    } catch (err) {
      console.error('Failed to add goal:', err);
    }
  };

  const handleUpdateGoal = async (goalId, updates) => {
    try {
      await goalsAPI.update(goalId, updates);
      await fetchGoals();
      setEditingGoal(null);
    } catch (err) {
      console.error('Failed to update goal:', err);
    }
  };

  if (loading) {
    return <div className="settings-section">Loading goals...</div>;
  }

  return (
    <div className="settings-section">
      <div className="section-header">
        <h2>Goals</h2>
        <button
          className="btn btn-sm btn-primary"
          onClick={() => setShowAddForm(true)}
        >
          Add Goal
        </button>
      </div>

      {goals.length === 0 ? (
        <p className="empty-state">No goals set. Add a goal to get started!</p>
      ) : (
        <div className="goals-list">
          {goals.map((goal) => (
            <div
              key={goal.id}
              className={`goal-card ${goal.is_active ? 'active' : 'inactive'}`}
            >
              {editingGoal === goal.id ? (
                <GoalForm
                  goal={goal}
                  onSubmit={(data) => handleUpdateGoal(goal.id, data)}
                  onCancel={() => setEditingGoal(null)}
                />
              ) : (
                <>
                  <div className="goal-header">
                    <span className="goal-type">{goal.goal_type}</span>
                    {goal.is_active ? (
                      <span className="badge badge-success">Active</span>
                    ) : (
                      <span className="badge">Inactive</span>
                    )}
                  </div>
                  <p className="goal-description">{goal.target_description}</p>
                  <div className="goal-meta">
                    <span>Level: {goal.current_fitness_level}</span>
                    <span>{goal.available_hours_per_week}h/week</span>
                  </div>
                  <div className="goal-actions">
                    <button
                      className="btn btn-sm btn-secondary"
                      onClick={() => setEditingGoal(goal.id)}
                    >
                      Edit
                    </button>
                    <button
                      className="btn btn-sm btn-secondary"
                      onClick={() =>
                        handleUpdateGoal(goal.id, { is_active: !goal.is_active })
                      }
                    >
                      {goal.is_active ? 'Deactivate' : 'Activate'}
                    </button>
                  </div>
                </>
              )}
            </div>
          ))}
        </div>
      )}

      {showAddForm && (
        <div className="modal-overlay" onClick={() => setShowAddForm(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3>Add New Goal</h3>
              <button className="close-btn" onClick={() => setShowAddForm(false)}>
                ×
              </button>
            </div>
            <div className="modal-body">
              <GoalForm
                onSubmit={handleAddGoal}
                onCancel={() => setShowAddForm(false)}
              />
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

// Goal form component
const GoalForm = ({ goal, onSubmit, onCancel }) => {
  const [formData, setFormData] = useState({
    goal_type: goal?.goal_type || 'general_fitness',
    target_description: goal?.target_description || '',
    target_date: goal?.target_date || '',
    current_fitness_level: goal?.current_fitness_level || 'intermediate',
    available_hours_per_week: goal?.available_hours_per_week || 5,
    preferred_activities: goal?.preferred_activities || [],
    injuries_limitations: goal?.injuries_limitations || '',
  });
  const [saving, setSaving] = useState(false);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
  };

  const toggleActivity = (activityId) => {
    setFormData((prev) => ({
      ...prev,
      preferred_activities: prev.preferred_activities.includes(activityId)
        ? prev.preferred_activities.filter((a) => a !== activityId)
        : [...prev.preferred_activities, activityId],
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await onSubmit({
        ...formData,
        available_hours_per_week: parseFloat(formData.available_hours_per_week),
      });
    } catch (err) {
      console.error('Form submission error:', err);
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="goal-form">
      <div className="form-group">
        <label className="form-label">Goal Type</label>
        <select
          name="goal_type"
          className="form-select"
          value={formData.goal_type}
          onChange={handleChange}
        >
          {GOAL_TYPES.map((type) => (
            <option key={type.id} value={type.id}>
              {type.label}
            </option>
          ))}
        </select>
      </div>

      <div className="form-group">
        <label className="form-label">Description</label>
        <textarea
          name="target_description"
          className="form-textarea"
          value={formData.target_description}
          onChange={handleChange}
          placeholder="Describe your goal..."
          rows={3}
        />
      </div>

      <div className="form-row">
        <div className="form-group">
          <label className="form-label">Fitness Level</label>
          <select
            name="current_fitness_level"
            className="form-select"
            value={formData.current_fitness_level}
            onChange={handleChange}
          >
            {FITNESS_LEVELS.map((level) => (
              <option key={level.id} value={level.id}>
                {level.label}
              </option>
            ))}
          </select>
        </div>
        <div className="form-group">
          <label className="form-label">Hours/Week</label>
          <input
            type="number"
            name="available_hours_per_week"
            className="form-input"
            value={formData.available_hours_per_week}
            onChange={handleChange}
            min="1"
            max="30"
          />
        </div>
      </div>

      <div className="form-group">
        <label className="form-label">Preferred Activities</label>
        <div className="activity-chips">
          {ACTIVITY_OPTIONS.map((activity) => (
            <button
              key={activity.id}
              type="button"
              className={`chip ${formData.preferred_activities.includes(activity.id) ? 'selected' : ''}`}
              onClick={() => toggleActivity(activity.id)}
            >
              {activity.icon} {activity.label}
            </button>
          ))}
        </div>
      </div>

      <div className="form-group">
        <label className="form-label">Target Date (Optional)</label>
        <input
          type="date"
          name="target_date"
          className="form-input"
          value={formData.target_date}
          onChange={handleChange}
        />
      </div>

      <div className="form-actions">
        <button type="button" className="btn btn-secondary" onClick={onCancel}>
          Cancel
        </button>
        <button type="submit" className="btn btn-primary" disabled={saving}>
          {saving ? 'Saving...' : goal ? 'Update Goal' : 'Add Goal'}
        </button>
      </div>
    </form>
  );
};

// Integrations section
const IntegrationsSection = ({ user, onUpdate }) => {
  const [garminEmail, setGarminEmail] = useState('');
  const [garminPassword, setGarminPassword] = useState('');
  const [calendarUsername, setCalendarUsername] = useState('');
  const [calendarPassword, setCalendarPassword] = useState('');
  const [saving, setSaving] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [message, setMessage] = useState(null);

  const handleSaveGarmin = async (e) => {
    e.preventDefault();
    setSaving(true);
    setMessage(null);

    try {
      await onUpdate({
        garmin_email: garminEmail,
        garmin_password: garminPassword,
      });
      setMessage({ type: 'success', text: 'Garmin credentials saved!' });
      setGarminPassword('');
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to save Garmin credentials' });
    } finally {
      setSaving(false);
    }
  };

  const handleSaveCalendar = async (e) => {
    e.preventDefault();
    setSaving(true);
    setMessage(null);

    try {
      await onUpdate({
        calendar_username: calendarUsername,
        calendar_password: calendarPassword,
      });
      setMessage({ type: 'success', text: 'Calendar credentials saved!' });
      setCalendarPassword('');
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to save calendar credentials' });
    } finally {
      setSaving(false);
    }
  };

  const handleSyncGarmin = async () => {
    setSyncing(true);
    setMessage(null);

    try {
      const result = await fitnessAPI.syncGarmin(user.id, 30);
      setMessage({
        type: 'success',
        text: `Synced ${result.activities_synced} activities and ${result.days_synced} days of data!`,
      });
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to sync with Garmin' });
    } finally {
      setSyncing(false);
    }
  };

  return (
    <div className="settings-section">
      <h2>Integrations</h2>

      {/* Garmin */}
      <div className="integration-card">
        <div className="integration-header">
          <h3>Garmin Connect</h3>
          {user?.has_garmin && <span className="badge badge-success">Connected</span>}
        </div>
        <p className="integration-description">
          Sync your activities, heart rate, sleep, and recovery data from Garmin.
        </p>

        <form onSubmit={handleSaveGarmin}>
          <div className="form-row">
            <div className="form-group">
              <label className="form-label">Email</label>
              <input
                type="email"
                className="form-input"
                value={garminEmail}
                onChange={(e) => setGarminEmail(e.target.value)}
                placeholder="Garmin email"
              />
            </div>
            <div className="form-group">
              <label className="form-label">Password</label>
              <input
                type="password"
                className="form-input"
                value={garminPassword}
                onChange={(e) => setGarminPassword(e.target.value)}
                placeholder="Garmin password"
              />
            </div>
          </div>
          <div className="integration-actions">
            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving ? 'Saving...' : 'Save Credentials'}
            </button>
            {user?.has_garmin && (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={handleSyncGarmin}
                disabled={syncing}
              >
                {syncing ? 'Syncing...' : 'Sync Now'}
              </button>
            )}
          </div>
        </form>
      </div>

      {/* Calendar */}
      <div className="integration-card">
        <div className="integration-header">
          <h3>Apple Calendar</h3>
          {user?.has_calendar && <span className="badge badge-success">Connected</span>}
        </div>
        <p className="integration-description">
          Sync workouts to your calendar and check for scheduling conflicts.
        </p>

        <form onSubmit={handleSaveCalendar}>
          <div className="form-row">
            <div className="form-group">
              <label className="form-label">Apple ID</label>
              <input
                type="email"
                className="form-input"
                value={calendarUsername}
                onChange={(e) => setCalendarUsername(e.target.value)}
                placeholder="your@icloud.com"
              />
            </div>
            <div className="form-group">
              <label className="form-label">App-Specific Password</label>
              <input
                type="password"
                className="form-input"
                value={calendarPassword}
                onChange={(e) => setCalendarPassword(e.target.value)}
                placeholder="App-specific password"
              />
            </div>
          </div>
          <p className="form-hint">
            Generate an app-specific password at{' '}
            <a href="https://appleid.apple.com" target="_blank" rel="noopener noreferrer">
              appleid.apple.com
            </a>
          </p>
          <button type="submit" className="btn btn-primary" disabled={saving}>
            {saving ? 'Saving...' : 'Save Credentials'}
          </button>
        </form>
      </div>

      {message && (
        <div className={`message ${message.type}`}>{message.text}</div>
      )}
    </div>
  );
};

// Main Settings component
const Settings = () => {
  const { user, updateUser } = useUser();
  const [activeTab, setActiveTab] = useState('profile');

  const tabs = [
    { id: 'profile', label: 'Profile' },
    { id: 'goals', label: 'Goals' },
    { id: 'integrations', label: 'Integrations' },
  ];

  return (
    <div className="settings">
      <div className="page-header">
        <h1 className="page-title">Settings</h1>
        <p className="page-subtitle">Manage your profile, goals, and integrations</p>
      </div>

      <div className="settings-tabs">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            className={`tab-btn ${activeTab === tab.id ? 'active' : ''}`}
            onClick={() => setActiveTab(tab.id)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <div className="settings-content">
        {activeTab === 'profile' && (
          <ProfileSection user={user} onUpdate={updateUser} />
        )}
        {activeTab === 'goals' && <GoalsSection userId={user?.id} />}
        {activeTab === 'integrations' && (
          <IntegrationsSection user={user} onUpdate={updateUser} />
        )}
      </div>
    </div>
  );
};

export default Settings;
