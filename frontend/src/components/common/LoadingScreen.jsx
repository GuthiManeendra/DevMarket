import { useEffect, useState } from 'react'

function LoadingScreen() {
  const [progress, setProgress] = useState(0)
  const [message, setMessage] = useState('Initializing...')

  useEffect(() => {
    const messages = [
      'Initializing...',
      'Loading resources...',
      'Preparing marketplace...',
      'Almost ready...'
    ]
    
    let currentProgress = 0
    const interval = setInterval(() => {
      currentProgress += Math.random() * 15 + 5
      if (currentProgress > 100) {
        currentProgress = 100
        clearInterval(interval)
      }
      setProgress(Math.min(currentProgress, 100))
    }, 200)

    const messageInterval = setInterval(() => {
      setMessage(messages[Math.floor(Math.random() * messages.length)])
    }, 2000)

    return () => {
      clearInterval(interval)
      clearInterval(messageInterval)
    }
  }, [])

  return (
    <div className="loading-screen">
      <div className="loading-container">
        {/* Animated background gradient */}
        <div className="loading-bg">
          <div className="loading-gradient loading-gradient--1"></div>
          <div className="loading-gradient loading-gradient--2"></div>
          <div className="loading-gradient loading-gradient--3"></div>
        </div>
        
        {/* Main loading content */}
        <div className="loading-content">
          {/* Logo with pulse animation */}
          <div className="loading-logo">
            <div className="logo-ring logo-ring--outer"></div>
            <div className="logo-ring logo-ring--inner"></div>
            <div className="logo-core">
              <svg width="48" height="48" viewBox="0 0 48 48" fill="none">
                <path d="M24 4L44 14V34L24 44L4 34V14L24 4Z" stroke="url(#gradient)" strokeWidth="2" fill="none"/>
                <path d="M24 12L36 18V30L24 36L12 30V18L24 12Z" fill="url(#gradient)" opacity="0.3"/>
                <defs>
                  <linearGradient id="gradient" x1="4" y1="4" x2="44" y2="44">
                    <stop stopColor="#34e0a1"/>
                    <stop offset="0.5" stopColor="#8b7cff"/>
                    <stop offset="1" stopColor="#22d3ee"/>
                  </linearGradient>
                </defs>
              </svg>
            </div>
          </div>
          
          {/* Brand name */}
          <h1 className="loading-title">Repohaus</h1>
          <p className="loading-subtitle">The House of Repositories</p>
          
          {/* Progress bar */}
          <div className="loading-progress-container">
            <div className="loading-progress-bar">
              <div 
                className="loading-progress-fill" 
                style={{ width: `${progress}%` }}
              ></div>
            </div>
            <div className="loading-progress-text">{Math.round(progress)}%</div>
          </div>
          
          {/* Loading message */}
          <p className="loading-message">{message}</p>
          
          {/* Floating particles */}
          <div className="loading-particles">
            {[...Array(20)].map((_, i) => (
              <div 
                key={i} 
                className="particle"
                style={{
                  '--delay': `${Math.random() * 3}s`,
                  '--duration': `${2 + Math.random() * 3}s`,
                  '--x': `${Math.random() * 100}%`,
                  '--size': `${2 + Math.random() * 4}px`,
                  '--color': ['#34e0a1', '#8b7cff', '#22d3ee'][Math.floor(Math.random() * 3)]
                }}
              ></div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

export default LoadingScreen
