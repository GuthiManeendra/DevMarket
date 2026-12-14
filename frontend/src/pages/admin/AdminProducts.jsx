import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { FaPlus, FaEdit, FaTrash, FaEye, FaSearch } from 'react-icons/fa'
import api from '../../services/api'

function AdminProducts() {
  const [products, setProducts] = useState([])
  const [loading, setLoading] = useState(true)
  const [searchTerm, setSearchTerm] = useState('')
  const [filter, setFilter] = useState('all')

  useEffect(() => {
    const fetchProducts = async () => {
      try {
        const response = await api.get('/projects/')
        setProducts(response.data.results || response.data || [])
      } catch (error) {
        console.error('Failed to fetch products:', error)
      } finally {
        setLoading(false)
      }
    }

    fetchProducts()
  }, [])

  const filteredProducts = products.filter(product => {
    const matchesSearch = (product.title || product.name || '')
      .toLowerCase()
      .includes(searchTerm.toLowerCase())
    
    const matchesFilter = filter === 'all' || 
      (filter === 'active' && product.is_active !== false) ||
      (filter === 'inactive' && product.is_active === false)
    
    return matchesSearch && matchesFilter
  })

  const handleDelete = async (id) => {
    if (!window.confirm('Are you sure you want to delete this product?')) return
    
    try {
      await api.delete(`/projects/${id}/`)
      setProducts(products.filter(p => p.id !== id))
    } catch (error) {
      console.error('Failed to delete product:', error)
      alert('Failed to delete product')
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
    <div className="admin-products">
      {/* Header */}
      <div className="admin-page-header">
        <div>
          <h1>Products Management</h1>
          <p>Manage your marketplace products and portfolios</p>
        </div>
        <Link to="/admin/products/new" className="admin-btn admin-btn--primary">
          <FaPlus /> Add Product
        </Link>
      </div>

      {/* Filters */}
      <div className="admin-filters">
        <div className="admin-search">
          <FaSearch className="admin-search__icon" />
          <input
            type="text"
            placeholder="Search products..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="admin-search__input"
          />
        </div>
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="admin-filter-select"
        >
          <option value="all">All Products</option>
          <option value="active">Active</option>
          <option value="inactive">Inactive</option>
        </select>
      </div>

      {/* Products Table */}
      <div className="admin-card">
        <div className="admin-table-wrapper">
          <table className="admin-table">
            <thead>
              <tr>
                <th>Product</th>
                <th>Category</th>
                <th>Price</th>
                <th>Status</th>
                <th>Sales</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredProducts.length > 0 ? (
                filteredProducts.map((product) => (
                  <tr key={product.id}>
                    <td>
                      <div className="admin-product-info">
                        <div className="admin-product-thumbnail">
                          {product.thumbnail || product.image ? (
                            <img src={product.thumbnail || product.image} alt={product.title} />
                          ) : (
                            <div className="admin-product-placeholder">📦</div>
                          )}
                        </div>
                        <div>
                          <div className="admin-product-name">
                            {product.title || product.name}
                          </div>
                          <div className="admin-product-id">ID: {product.id}</div>
                        </div>
                      </div>
                    </td>
                    <td>{product.category?.name || product.category || 'Uncategorized'}</td>
                    <td>₹{(product.price || 0).toLocaleString('en-IN')}</td>
                    <td>
                      <span className={`admin-badge admin-badge--${product.is_active !== false ? 'active' : 'inactive'}`}>
                        {product.is_active !== false ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td>{product.sales_count || 0}</td>
                    <td>
                      <div className="admin-actions">
                        <Link
                          to={`/admin/products/${product.id}`}
                          className="admin-action-btn"
                          title="View"
                        >
                          <FaEye />
                        </Link>
                        <Link
                          to={`/admin/products/${product.id}/edit`}
                          className="admin-action-btn"
                          title="Edit"
                        >
                          <FaEdit />
                        </Link>
                        <button
                          onClick={() => handleDelete(product.id)}
                          className="admin-action-btn admin-action-btn--danger"
                          title="Delete"
                        >
                          <FaTrash />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="6" className="admin-empty">
                    <div className="admin-empty-state">
                      <p>No products found</p>
                      <Link to="/admin/products/new" className="admin-btn admin-btn--primary">
                        <FaPlus /> Add Your First Product
                      </Link>
                    </div>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Pagination */}
      {filteredProducts.length > 0 && (
        <div className="admin-pagination">
          <div className="admin-pagination__info">
            Showing {filteredProducts.length} of {products.length} products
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

export default AdminProducts
