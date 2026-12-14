import { useEffect, useState } from 'react'
import { FaSearch, FaUserCheck, FaUserTimes, FaEdit } from 'react-icons/fa'
import api from '../../services/api'

function AdminUsers() {
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [searchTerm, setSearchTerm] = useState('')
  const [statusFilter, setStatusFilter] = useState('all')

  useEffect(() => {
    const fetchUsers = async () => {
      try {
        const response = await api.get('/auth/users/')
        setUsers(response.data.results || response.data || [])
      } catch (error) {
        console.error('Failed to fetch users:', error)
      } finally {
        setLoading(false)
      }
    }

    fetchUsers()
  }, [])

  const filteredUsers = users.filter(user => {
    const matchesSearch = (user.email || '')
      .toLowerCase()
      .includes(searchTerm.toLowerCase()) ||
      (user.first_name || '')
        .toLowerCase()
        .includes(searchTerm.toLowerCase()) ||
      (user.last_name || '')
        .toLowerCase()
        .includes(searchTerm.toLowerCase())
    
    const matchesStatus = statusFilter === 'all' || 
      (statusFilter === 'active' && user.is_active !== false) ||
      (statusFilter === 'inactive' && user.is_active === false)
    
    return matchesSearch && matchesStatus
  })

  const handleToggleStatus = async (userId, currentStatus) => {
    try {
      await api.patch(`/auth/users/${userId}/`, { is_active: !currentStatus })
      setUsers(users.map(user => 
        user.id === userId ? { ...user, is_active: !currentStatus } : user
      ))
    } catch (error) {
      console.error('Failed to update user status:', error)
      alert('Failed to update user status')
    }
  }

  if (loading) {
    return (
      <div className="admin-loading">
        <div className="spinner-border text-primary" role="status">
          <span className="visually-hidden">Loading...</span>
        </div>
      </div>
    )
  }

  return (
    <div className="admin-users">
      {/* Header */}
      <div className="admin-page-header">
        <div>
          <h1>Users Management</h1>
          <p>Manage user accounts and permissions</p>
        </div>
      </div>

      {/* Filters */}
      <div className="admin-filters">
        <div className="admin-search">
          <FaSearch className="admin-search__icon" />
          <input
            type="text"
            placeholder="Search users..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="admin-search__input"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="admin-filter-select"
        >
          <option value="all">All Users</option>
          <option value="active">Active</option>
          <option value="inactive">Inactive</option>
        </select>
      </div>

      {/* Users Table */}
      <div className="admin-card">
        <div className="admin-table-wrapper">
          <table className="admin-table">
            <thead>
              <tr>
                <th>User</th>
                <th>Email</th>
                <th>Role</th>
                <th>Joined</th>
                <th>Orders</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredUsers.length > 0 ? (
                filteredUsers.map((user) => (
                  <tr key={user.id}>
                    <td>
                      <div className="admin-user-info">
                        <div className="admin-user-avatar">
                          {user.first_name?.[0] || user.email?.[0]?.toUpperCase() || 'U'}
                        </div>
                        <div>
                          <div className="admin-user-name">
                            {user.first_name} {user.last_name}
                          </div>
                          <div className="admin-user-id">ID: {user.id}</div>
                        </div>
                      </div>
                    </td>
                    <td>{user.email}</td>
                    <td>
                      <span className={`admin-badge admin-badge--${user.is_staff ? 'admin' : 'user'}`}>
                        {user.is_staff ? 'Admin' : 'User'}
                      </span>
                    </td>
                    <td>{new Date(user.date_joined || user.created_at).toLocaleDateString()}</td>
                    <td>{user.orders_count || 0}</td>
                    <td>
                      <span className={`admin-badge admin-badge--${user.is_active !== false ? 'active' : 'inactive'}`}>
                        {user.is_active !== false ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td>
                      <div className="admin-actions">
                        <button
                          className="admin-action-btn"
                          title="Edit User"
                        >
                          <FaEdit />
                        </button>
                        <button
                          onClick={() => handleToggleStatus(user.id, user.is_active !== false)}
                          className={`admin-action-btn ${user.is_active !== false ? 'admin-action-btn--danger' : 'admin-action-btn--success'}`}
                          title={user.is_active !== false ? 'Deactivate' : 'Activate'}
                        >
                          {user.is_active !== false ? <FaUserTimes /> : <FaUserCheck />}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="7" className="admin-empty">
                    <div className="admin-empty-state">
                      <p>No users found</p>
                    </div>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Pagination */}
      {filteredUsers.length > 0 && (
        <div className="admin-pagination">
          <div className="admin-pagination__info">
            Showing {filteredUsers.length} of {users.length} users
          </div>
          <div className="admin-pagination__controls">
            <button className="admin-pagination__btn" disabled>
              Previous
            </button>
            <button className="admin-pagination__btn" disabled>
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

export default AdminUsers
