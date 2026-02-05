import React, { useState, useEffect, createContext, useContext } from 'react';
import { Routes, Route, Navigate, useNavigate, useLocation } from 'react-router-dom';
import Dashboard from './components/Dashboard';
import Onboarding from './components/Onboarding';
import TrainingPlan from './components/TrainingPlan';
import ProgressView from './components/ProgressView';
import Settings from './components/Settings';
import { userAPI, healthCheck } from './api';
import './App.css';

// Create context for user data
export const UserContext = createContext(null);

// Custom hook to use user context
export const useUser = () => {
  const context = useContext(UserContext);
  if (!context) {
    throw new Error('useUser must be used within UserProvider');
  }
  return context;
};

// Navigation component
const Navigation = () => {
  const location = useLocation();
  const navigate = useNavigate();

  const navItems = [
    { path: '/dashboard', label: 'Dashboard', icon: '📊' },
    { path: '/plan', label: 'Training Plan', icon: '📅' },
    { path: '/progress', label: 'Progress', icon: '📈' },
    { path: '/settings', label: 'Settings', icon: '⚙️' },
  ];

  return (
    <nav className="nav-sidebar">
      <div className="nav-logo">
        <span className="logo-icon">🏃</span>
        <span className="logo-text">AI Fitness Coach</span>
      </div>
      <ul className="nav-list">
        {navItems.map((item) => (
          <li key={item.path}>
            <button
              className={`nav-item ${location.pathname === item.path ? 'active' : ''}`}
              onClick={() => navigate(item.path)}
            >
              <span className="nav-icon">{item.icon}</span>
              <span className="nav-label">{item.label}</span>
            </button>
          </li>
        ))}
      </ul>
      <div className="nav-footer">
        <p className="version">v1.0.0</p>
      </div>
    </nav>
  );
};

// Main layout with navigation
const MainLayout = ({ children }) => {
  return (
    <div className="app-layout">
      <Navigation />
      <main className="main-content">
        {children}
      </main>
    </div>
  );
};

// Loading screen component
const LoadingScreen = ({ message = 'Loading...' }) => (
  <div className="loading-screen">
    <div className="loading-content">
      <div className="spinner large"></div>
      <p>{message}</p>
    </div>
  </div>
);

// Error screen component
const ErrorScreen = ({ message, onRetry }) => (
  <div className="error-screen">
    <div className="error-content">
      <h2>Connection Error</h2>
      <p>{message}</p>
      <button className="btn btn-primary" onClick={onRetry}>
        Retry Connection
      </button>
    </div>
  </div>
);

function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [backendConnected, setBackendConnected] = useState(false);

  // Check backend health and load user on mount
  useEffect(() => {
    const initialize = async () => {
      setLoading(true);
      setError(null);

      try {
        // Check if backend is running
        const health = await healthCheck();
        if (health.status !== 'healthy') {
          throw new Error('Backend is not healthy');
        }
        setBackendConnected(true);

        // Try to load existing user (assuming user ID 1 for single-user app)
        try {
          const userData = await userAPI.get(1);
          setUser(userData);
        } catch (userError) {
          // No user exists yet, will show onboarding
          console.log('No existing user found, showing onboarding');
        }
      } catch (err) {
        console.error('Initialization error:', err);
        setError('Unable to connect to the backend server. Please make sure it is running.');
        setBackendConnected(false);
      } finally {
        setLoading(false);
      }
    };

    initialize();
  }, []);

  // Handle user creation from onboarding
  const handleUserCreated = (newUser) => {
    setUser(newUser);
  };

  // Handle user update
  const handleUserUpdate = async (updatedData) => {
    if (!user) return;

    try {
      const updatedUser = await userAPI.update(user.id, updatedData);
      setUser(updatedUser);
      return updatedUser;
    } catch (err) {
      console.error('Failed to update user:', err);
      throw err;
    }
  };

  // Retry connection
  const handleRetry = () => {
    setLoading(true);
    setError(null);
    window.location.reload();
  };

  // Show loading screen
  if (loading) {
    return <LoadingScreen message="Connecting to AI Fitness Coach..." />;
  }

  // Show error screen if backend not connected
  if (error || !backendConnected) {
    return <ErrorScreen message={error || 'Backend not connected'} onRetry={handleRetry} />;
  }

  // Show onboarding if no user
  if (!user) {
    return <Onboarding onComplete={handleUserCreated} />;
  }

  // Main app with navigation
  return (
    <UserContext.Provider value={{ user, setUser, updateUser: handleUserUpdate }}>
      <MainLayout>
        <Routes>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/plan" element={<TrainingPlan />} />
          <Route path="/progress" element={<ProgressView />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </MainLayout>
    </UserContext.Provider>
  );
}

export default App;
