import { useState, useEffect } from 'react';
import { useTelegram } from './hooks/useTelegram';
import TGScanner from './components/TGScanner';
import TGHumanizer from './components/TGHumanizer';

type View = 'scanner' | 'humanizer' | 'dashboard';

export default function App() {
  const { tg, themeParams, backButton } = useTelegram();
  const [currentView, setCurrentView] = useState<View>('scanner');

  useEffect(() => {
    if (currentView !== 'scanner') {
      backButton?.show();
      const handler = () => setCurrentView('scanner');
      backButton?.onClick(handler);
      return () => {
        backButton?.offClick(handler);
        backButton?.hide();
      };
    } else {
      backButton?.hide();
    }
  }, [currentView, backButton]);

  return (
    <div
      className="tg-app"
      style={{
        backgroundColor: themeParams?.bg_color || '#ffffff',
        color: themeParams?.text_color || '#000000',
        minHeight: '100vh',
      }}
    >
      {/* Navigation Tabs */}
      <div className="tg-tabs">
        <button
          className={`tg-tab ${currentView === 'scanner' ? 'tg-tab--active' : ''}`}
          onClick={() => setCurrentView('scanner')}
        >
          Scanner
        </button>
        <button
          className={`tg-tab ${currentView === 'humanizer' ? 'tg-tab--active' : ''}`}
          onClick={() => setCurrentView('humanizer')}
        >
          Humanizer
        </button>
        <button
          className={`tg-tab ${currentView === 'dashboard' ? 'tg-tab--active' : ''}`}
          onClick={() => setCurrentView('dashboard')}
        >
          Dashboard
        </button>
      </div>

      {/* Views */}
      <div className="tg-content">
        {currentView === 'scanner' && <TGScanner />}
        {currentView === 'humanizer' && <TGHumanizer />}
        {currentView === 'dashboard' && (
          <div className="tg-dashboard">
            <h2 className="tg-heading">Your Stats</h2>
            <div className="tg-stats-grid">
              <div className="tg-stat-card">
                <span className="tg-stat-value">0</span>
                <span className="tg-stat-label">Scans Today</span>
              </div>
              <div className="tg-stat-card">
                <span className="tg-stat-value">0</span>
                <span className="tg-stat-label">Words Analyzed</span>
              </div>
              <div className="tg-stat-card">
                <span className="tg-stat-value">0</span>
                <span className="tg-stat-label">Humanized</span>
              </div>
              <div className="tg-stat-card">
                <span className="tg-stat-value">Free</span>
                <span className="tg-stat-label">Current Plan</span>
              </div>
            </div>

            <h3 className="tg-subheading">Recent Scans</h3>
            <div className="tg-empty-state">
              <p>No scans yet. Start scanning to see your history.</p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
