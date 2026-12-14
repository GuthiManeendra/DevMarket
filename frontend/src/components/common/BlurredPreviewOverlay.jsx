import { Link } from 'react-router-dom'
import { FaLock, FaUser, FaArrowRight } from 'react-icons/fa'

function BlurredPreviewOverlay() {
  return (
    <div className="blurred-preview-overlay">
      {/* Blur effect overlay */}
      <div className="blur-overlay"></div>
      
      {/* Content message */}
      <div className="preview-message">
        <div className="preview-icon">
          <FaLock size={48} />
        </div>
        
        <h2 className="preview-title">Professional Mode</h2>
        
        <p className="preview-description">
          Experience the full Repohaus marketplace with all animations, 
          interactive features, and premium content.
        </p>
        
        <div className="preview-features">
          <div className="feature-item">
            <span className="feature-icon">✨</span>
            <span>Animated interfaces & transitions</span>
          </div>
          <div className="feature-item">
            <span className="feature-icon">🎨</span>
            <span>Interactive project previews</span>
          </div>
          <div className="feature-item">
            <span className="feature-icon">🛒</span>
            <span>Seamless checkout experience</span>
          </div>
          <div className="feature-item">
            <span className="feature-icon">💎</span>
            <span>Premium portfolio templates</span>
          </div>
        </div>
        
        <div className="preview-actions">
          <Link to="/login" className="preview-btn preview-btn--primary">
            <FaUser /> Sign In
          </Link>
          <Link to="/register" className="preview-btn preview-btn--secondary">
            Create Account <FaArrowRight />
          </Link>
        </div>
        
        <p className="preview-note">
          Join thousands of developers exploring premium digital assets
        </p>
      </div>
    </div>
  )
}

export default BlurredPreviewOverlay
