import React, { useState } from 'react';
import { userAPI, goalsAPI } from '../api';
import './Onboarding.css';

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

const EQUIPMENT_OPTIONS = [
  { id: 'treadmill', label: 'Treadmill' },
  { id: 'bike_trainer', label: 'Bike/Trainer' },
  { id: 'gym', label: 'Gym Access' },
  { id: 'weights', label: 'Dumbbells/Weights' },
  { id: 'resistance_bands', label: 'Resistance Bands' },
  { id: 'yoga_mat', label: 'Yoga Mat' },
  { id: 'pool', label: 'Pool Access' },
  { id: 'heart_rate_monitor', label: 'Heart Rate Monitor' },
];

const GOAL_TYPES = [
  { id: 'general_fitness', label: 'General Fitness', description: 'Improve overall health and fitness' },
  { id: 'performance', label: 'Performance', description: 'Get faster and stronger' },
  { id: 'weight_loss', label: 'Weight Loss', description: 'Lose weight while building fitness' },
  { id: 'race_prep', label: 'Race Preparation', description: 'Train for a specific event' },
];

const FITNESS_LEVELS = [
  { id: 'beginner', label: 'Beginner', description: 'New to exercise or returning after a long break' },
  { id: 'intermediate', label: 'Intermediate', description: 'Exercise regularly, comfortable with moderate workouts' },
  { id: 'advanced', label: 'Advanced', description: 'Experienced athlete with consistent training history' },
];

const Onboarding = ({ onComplete }) => {
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // User data
  const [userData, setUserData] = useState({
    name: '',
    age: '',
    sex: '',
    weight_kg: '',
    height_cm: '',
  });

  // Goal data
  const [goalData, setGoalData] = useState({
    goal_type: '',
    target_description: '',
    target_date: '',
    current_fitness_level: '',
    available_hours_per_week: 5,
    preferred_activities: [],
    available_equipment: [],
    injuries_limitations: '',
  });

  // Integration data
  const [integrationData, setIntegrationData] = useState({
    garmin_email: '',
    garmin_password: '',
    calendar_url: 'https://caldav.icloud.com/',
    calendar_username: '',
    calendar_password: '',
  });

  const totalSteps = 5;

  const handleUserChange = (e) => {
    const { name, value } = e.target;
    setUserData((prev) => ({ ...prev, [name]: value }));
  };

  const handleGoalChange = (e) => {
    const { name, value } = e.target;
    setGoalData((prev) => ({ ...prev, [name]: value }));
  };

  const handleIntegrationChange = (e) => {
    const { name, value } = e.target;
    setIntegrationData((prev) => ({ ...prev, [name]: value }));
  };

  const toggleActivity = (activityId) => {
    setGoalData((prev) => ({
      ...prev,
      preferred_activities: prev.preferred_activities.includes(activityId)
        ? prev.preferred_activities.filter((a) => a !== activityId)
        : [...prev.preferred_activities, activityId],
    }));
  };

  const toggleEquipment = (equipmentId) => {
    setGoalData((prev) => ({
      ...prev,
      available_equipment: prev.available_equipment.includes(equipmentId)
        ? prev.available_equipment.filter((e) => e !== equipmentId)
        : [...prev.available_equipment, equipmentId],
    }));
  };

  const validateStep = () => {
    switch (step) {
      case 1:
        return userData.name && userData.age && userData.sex;
      case 2:
        return goalData.goal_type && goalData.current_fitness_level;
      case 3:
        return goalData.preferred_activities.length > 0 && goalData.available_hours_per_week > 0;
      case 4:
        return true; // Integrations are optional
      case 5:
        return true;
      default:
        return false;
    }
  };

  const handleNext = () => {
    if (validateStep()) {
      setStep((prev) => prev + 1);
    }
  };

  const handleBack = () => {
    setStep((prev) => prev - 1);
  };

  const handleSubmit = async () => {
    setLoading(true);
    setError(null);

    try {
      // Create user
      const user = await userAPI.create({
        ...userData,
        age: parseInt(userData.age),
        weight_kg: userData.weight_kg ? parseFloat(userData.weight_kg) : null,
        height_cm: userData.height_cm ? parseFloat(userData.height_cm) : null,
        garmin_email: integrationData.garmin_email || null,
        garmin_password: integrationData.garmin_password || null,
        calendar_url: integrationData.calendar_url || null,
        calendar_username: integrationData.calendar_username || null,
        calendar_password: integrationData.calendar_password || null,
      });

      // Create goal
      await goalsAPI.create({
        user_id: user.id,
        goal_type: goalData.goal_type,
        target_description: goalData.target_description || `${goalData.goal_type} goal`,
        target_date: goalData.target_date || null,
        current_fitness_level: goalData.current_fitness_level,
        available_hours_per_week: parseFloat(goalData.available_hours_per_week),
        preferred_activities: goalData.preferred_activities,
        available_equipment: goalData.available_equipment,
        injuries_limitations: goalData.injuries_limitations || null,
      });

      onComplete(user);
    } catch (err) {
      console.error('Onboarding error:', err);
      setError('Failed to create account. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const renderStep = () => {
    switch (step) {
      case 1:
        return (
          <div className="onboarding-step">
            <h2>Welcome! Let's get to know you</h2>
            <p className="step-description">
              Tell us about yourself so we can personalize your training experience.
            </p>

            <div className="form-group">
              <label className="form-label">Name</label>
              <input
                type="text"
                name="name"
                className="form-input"
                value={userData.name}
                onChange={handleUserChange}
                placeholder="Your name"
              />
            </div>

            <div className="form-row">
              <div className="form-group">
                <label className="form-label">Age</label>
                <input
                  type="number"
                  name="age"
                  className="form-input"
                  value={userData.age}
                  onChange={handleUserChange}
                  placeholder="Age"
                  min="13"
                  max="120"
                />
              </div>

              <div className="form-group">
                <label className="form-label">Sex</label>
                <select
                  name="sex"
                  className="form-select"
                  value={userData.sex}
                  onChange={handleUserChange}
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
                <label className="form-label">Weight (kg) - Optional</label>
                <input
                  type="number"
                  name="weight_kg"
                  className="form-input"
                  value={userData.weight_kg}
                  onChange={handleUserChange}
                  placeholder="Weight"
                  min="20"
                  max="300"
                />
              </div>

              <div className="form-group">
                <label className="form-label">Height (cm) - Optional</label>
                <input
                  type="number"
                  name="height_cm"
                  className="form-input"
                  value={userData.height_cm}
                  onChange={handleUserChange}
                  placeholder="Height"
                  min="100"
                  max="250"
                />
              </div>
            </div>
          </div>
        );

      case 2:
        return (
          <div className="onboarding-step">
            <h2>What are your goals?</h2>
            <p className="step-description">
              Select your primary training goal and current fitness level.
            </p>

            <div className="form-group">
              <label className="form-label">Primary Goal</label>
              <div className="option-grid">
                {GOAL_TYPES.map((goal) => (
                  <button
                    key={goal.id}
                    type="button"
                    className={`option-card ${goalData.goal_type === goal.id ? 'selected' : ''}`}
                    onClick={() => setGoalData((prev) => ({ ...prev, goal_type: goal.id }))}
                  >
                    <span className="option-label">{goal.label}</span>
                    <span className="option-description">{goal.description}</span>
                  </button>
                ))}
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Current Fitness Level</label>
              <div className="option-grid cols-3">
                {FITNESS_LEVELS.map((level) => (
                  <button
                    key={level.id}
                    type="button"
                    className={`option-card ${goalData.current_fitness_level === level.id ? 'selected' : ''}`}
                    onClick={() => setGoalData((prev) => ({ ...prev, current_fitness_level: level.id }))}
                  >
                    <span className="option-label">{level.label}</span>
                    <span className="option-description">{level.description}</span>
                  </button>
                ))}
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Goal Description (Optional)</label>
              <textarea
                name="target_description"
                className="form-textarea"
                value={goalData.target_description}
                onChange={handleGoalChange}
                placeholder="Describe your goal in more detail (e.g., 'Run a sub-4 hour marathon')"
                rows={3}
              />
            </div>

            <div className="form-group">
              <label className="form-label">Target Date (Optional)</label>
              <input
                type="date"
                name="target_date"
                className="form-input"
                value={goalData.target_date}
                onChange={handleGoalChange}
              />
            </div>
          </div>
        );

      case 3:
        return (
          <div className="onboarding-step">
            <h2>Training Preferences</h2>
            <p className="step-description">
              Tell us about your preferred activities and available resources.
            </p>

            <div className="form-group">
              <label className="form-label">Preferred Activities (select all that apply)</label>
              <div className="activity-grid">
                {ACTIVITY_OPTIONS.map((activity) => (
                  <button
                    key={activity.id}
                    type="button"
                    className={`activity-btn ${goalData.preferred_activities.includes(activity.id) ? 'selected' : ''}`}
                    onClick={() => toggleActivity(activity.id)}
                  >
                    <span className="activity-icon">{activity.icon}</span>
                    <span className="activity-label">{activity.label}</span>
                  </button>
                ))}
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Available Hours Per Week</label>
              <div className="slider-container">
                <input
                  type="range"
                  name="available_hours_per_week"
                  min="1"
                  max="20"
                  step="0.5"
                  value={goalData.available_hours_per_week}
                  onChange={handleGoalChange}
                  className="form-slider"
                />
                <span className="slider-value">{goalData.available_hours_per_week} hours</span>
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Available Equipment (select all that apply)</label>
              <div className="equipment-grid">
                {EQUIPMENT_OPTIONS.map((equipment) => (
                  <button
                    key={equipment.id}
                    type="button"
                    className={`equipment-btn ${goalData.available_equipment.includes(equipment.id) ? 'selected' : ''}`}
                    onClick={() => toggleEquipment(equipment.id)}
                  >
                    {equipment.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Injuries or Limitations (Optional)</label>
              <textarea
                name="injuries_limitations"
                className="form-textarea"
                value={goalData.injuries_limitations}
                onChange={handleGoalChange}
                placeholder="Describe any injuries, health conditions, or limitations we should consider"
                rows={3}
              />
            </div>
          </div>
        );

      case 4:
        return (
          <div className="onboarding-step">
            <h2>Connect Your Devices</h2>
            <p className="step-description">
              Connect your Garmin and calendar to sync your data automatically. This is optional.
            </p>

            <div className="integration-section">
              <h3>Garmin Connect</h3>
              <p className="integration-description">
                Sync your activities, heart rate, sleep, and recovery data.
              </p>

              <div className="form-row">
                <div className="form-group">
                  <label className="form-label">Garmin Email</label>
                  <input
                    type="email"
                    name="garmin_email"
                    className="form-input"
                    value={integrationData.garmin_email}
                    onChange={handleIntegrationChange}
                    placeholder="your@email.com"
                  />
                </div>

                <div className="form-group">
                  <label className="form-label">Garmin Password</label>
                  <input
                    type="password"
                    name="garmin_password"
                    className="form-input"
                    value={integrationData.garmin_password}
                    onChange={handleIntegrationChange}
                    placeholder="Password"
                  />
                </div>
              </div>
            </div>

            <div className="integration-section">
              <h3>Apple Calendar</h3>
              <p className="integration-description">
                Sync your workouts to your calendar and check for scheduling conflicts.
              </p>

              <div className="form-group">
                <label className="form-label">Apple ID Email</label>
                <input
                  type="email"
                  name="calendar_username"
                  className="form-input"
                  value={integrationData.calendar_username}
                  onChange={handleIntegrationChange}
                  placeholder="your@icloud.com"
                />
              </div>

              <div className="form-group">
                <label className="form-label">App-Specific Password</label>
                <input
                  type="password"
                  name="calendar_password"
                  className="form-input"
                  value={integrationData.calendar_password}
                  onChange={handleIntegrationChange}
                  placeholder="App-specific password"
                />
                <p className="form-hint">
                  Generate an app-specific password at{' '}
                  <a href="https://appleid.apple.com" target="_blank" rel="noopener noreferrer">
                    appleid.apple.com
                  </a>
                </p>
              </div>
            </div>

            <div className="skip-note">
              <p>You can skip this step and configure integrations later in Settings.</p>
            </div>
          </div>
        );

      case 5:
        return (
          <div className="onboarding-step">
            <h2>You're all set!</h2>
            <p className="step-description">
              Here's a summary of your profile. Click "Start Training" to begin!
            </p>

            <div className="summary-card">
              <div className="summary-section">
                <h4>Profile</h4>
                <p><strong>Name:</strong> {userData.name}</p>
                <p><strong>Age:</strong> {userData.age}</p>
                <p><strong>Sex:</strong> {userData.sex}</p>
              </div>

              <div className="summary-section">
                <h4>Goal</h4>
                <p><strong>Type:</strong> {GOAL_TYPES.find((g) => g.id === goalData.goal_type)?.label}</p>
                <p><strong>Fitness Level:</strong> {FITNESS_LEVELS.find((l) => l.id === goalData.current_fitness_level)?.label}</p>
                <p><strong>Hours/Week:</strong> {goalData.available_hours_per_week}</p>
              </div>

              <div className="summary-section">
                <h4>Activities</h4>
                <div className="summary-tags">
                  {goalData.preferred_activities.map((actId) => (
                    <span key={actId} className="tag">
                      {ACTIVITY_OPTIONS.find((a) => a.id === actId)?.label}
                    </span>
                  ))}
                </div>
              </div>

              <div className="summary-section">
                <h4>Integrations</h4>
                <p>
                  <strong>Garmin:</strong>{' '}
                  {integrationData.garmin_email ? 'Connected' : 'Not configured'}
                </p>
                <p>
                  <strong>Calendar:</strong>{' '}
                  {integrationData.calendar_username ? 'Connected' : 'Not configured'}
                </p>
              </div>
            </div>
          </div>
        );

      default:
        return null;
    }
  };

  return (
    <div className="onboarding">
      <div className="onboarding-container">
        <div className="onboarding-header">
          <div className="logo">
            <span className="logo-icon">🏃</span>
            <span className="logo-text">AI Fitness Coach</span>
          </div>
          <div className="progress-bar">
            <div
              className="progress-fill"
              style={{ width: `${(step / totalSteps) * 100}%` }}
            />
          </div>
          <div className="step-indicator">
            Step {step} of {totalSteps}
          </div>
        </div>

        <div className="onboarding-content">
          {renderStep()}
        </div>

        {error && <div className="error-message">{error}</div>}

        <div className="onboarding-footer">
          {step > 1 && (
            <button
              type="button"
              className="btn btn-secondary"
              onClick={handleBack}
              disabled={loading}
            >
              Back
            </button>
          )}

          {step < totalSteps ? (
            <button
              type="button"
              className="btn btn-primary"
              onClick={handleNext}
              disabled={!validateStep()}
            >
              Continue
            </button>
          ) : (
            <button
              type="button"
              className="btn btn-primary btn-lg"
              onClick={handleSubmit}
              disabled={loading}
            >
              {loading ? (
                <>
                  <span className="spinner"></span>
                  Creating Account...
                </>
              ) : (
                'Start Training'
              )}
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

export default Onboarding;
