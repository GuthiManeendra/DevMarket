import { useState } from 'react'
import { FaSave, FaKey, FaBell, FaShieldAlt } from 'react-icons/fa'
import api from '../../services/api'

function AdminSettings() {
  const [settings, setSettings] = useState({
    siteName: 'Repohaus',
    siteDescription: 'The House of Repositories',
    contactEmail: 'admin@repohaus.com',
    maintenanceMode: false,
    emailNotifications: true,
    twoFactorAuth: false,
  })
  const [loading, setLoading] = useState(false)

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target
    setSettings(prev => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value
    }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    try {
      await api.put('/admin/settings/', settings)
      alert('Settings saved successfully!')
    } catch (error) {
      console.error('Failed to save settings:', error)
      alert('Failed to save settings')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="admin-settings">
      {/* Header */}
      <div className="admin-page-header">
        <div>
          <h1>Admin Settings</h1>
          <p>Configure your admin panel and site settings</p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="admin-settings-form">
        {/* General Settings */}
        <div className="admin-card">
          <div className="admin-card__header">
            <h3><FaKey /> General Settings</h3>
          </div>
          <div className="admin-card__body">
            <div className="admin-form-group">
              <label htmlFor="siteName">Site Name</label>
              <input
                type="text"
                id="siteName"
                name="siteName"
                value={settings.siteName}
                onChange={handleChange}
                className="admin-form-input"
              />
            </div>
            <div className="admin-form-group">
              <label htmlFor="siteDescription">Site Description</label>
              <textarea
                id="siteDescription"
                name="siteDescription"
                value={settings.siteDescription}
                onChange={handleChange}
                className="admin-form-textarea"
                rows="3"
              />
            </div>
            <div className="admin-form-group">
              <label htmlFor="contactEmail">Contact Email</label>
              <input
                type="email"
                id="contactEmail"
                name="contactEmail"
                value={settings.contactEmail}
                onChange={handleChange}
                className="admin-form-input"
              />
            </div>
          </div>
        </div>

        {/* Notifications */}
        <div className="admin-card">
          <div className="admin-card__header">
            <h3><FaBell /> Notifications</h3>
          </div>
          <div className="admin-card__body">
            <div className="admin-form-group admin-form-group--checkbox">
              <input
                type="checkbox"
                id="emailNotifications"
                name="emailNotifications"
                checked={settings.emailNotifications}
                onChange={handleChange}
              />
              <label htmlFor="emailNotifications">Email notifications for new orders</label>
            </div>
            <div className="admin-form-group admin-form-group--checkbox">
              <input
                type="checkbox"
                id="maintenanceMode"
                name="maintenanceMode"
                checked={settings.maintenanceMode}
                onChange={handleChange}
              />
              <label htmlFor="maintenanceMode">Maintenance mode</label>
            </div>
          </div>
        </div>

        {/* Security */}
        <div className="admin-card">
          <div className="admin-card__header">
            <h3><FaShieldAlt /> Security</h3>
          </div>
          <div className="admin-card__body">
            <div className="admin-form-group admin-form-group--checkbox">
              <input
                type="checkbox"
                id="twoFactorAuth"
                name="twoFactorAuth"
                checked={settings.twoFactorAuth}
                onChange={handleChange}
              />
              <label htmlFor="twoFactorAuth">Enable two-factor authentication</label>
            </div>
            <button type="button" className="admin-btn admin-btn--secondary">
              <FaKey /> Change Password
            </button>
          </div>
        </div>

        {/* Submit */}
        <div className="admin-settings-actions">
          <button type="submit" className="admin-btn admin-btn--primary" disabled={loading}>
            <FaSave /> {loading ? 'Saving...' : 'Save Settings'}
          </button>
        </div>
      </form>
    </div>
  )
}

export default AdminSettings
