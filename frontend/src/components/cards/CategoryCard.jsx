import { useEffect, useRef, useState } from 'react'
import { FaArrowRight } from 'react-icons/fa'
import { Link } from 'react-router-dom'

function CategoryCard({
  icon,
  name = 'Category',
  description = 'Explore curated digital work.',
  flippable = false,
  categorySlug = '',
}) {
  const [isFlipped, setIsFlipped] = useState(false)
  const frontButtonRef = useRef(null)
  const backButtonRef = useRef(null)
  const hasFlipped = useRef(false)
  const detailsId = `category-details-${categorySlug || name.toLowerCase().replace(/[^a-z0-9]+/g, '-')}`

  useEffect(() => {
    if (hasFlipped.current) {
      (isFlipped ? backButtonRef : frontButtonRef).current?.focus()
    }
    hasFlipped.current = true
  }, [isFlipped])

  if (!flippable) {
    return (
      <Link className="dm-card d-block h-100 p-4" to="/projects">
        <div className="text-primary mb-4">{icon}</div>
        <div className="d-flex align-items-center justify-content-between gap-3">
          <div>
            <h3 className="h5">{name}</h3>
            <p className="dm-muted small mb-0">{description}</p>
          </div>
          <FaArrowRight aria-hidden="true" className="text-primary" />
        </div>
      </Link>
    )
  }

  return (
    <div className={`dm-category-flip${isFlipped ? ' is-flipped' : ''}`}>
      <div className="dm-category-flip__inner">
        <button
          aria-controls={detailsId}
          aria-expanded={isFlipped}
          aria-label={`Show details for ${name}`}
          aria-hidden={isFlipped}
          className="dm-category-flip__face dm-category-flip__front"
          inert={isFlipped}
          onClick={() => setIsFlipped(true)}
          ref={frontButtonRef}
          type="button"
        >
          <span className="dm-category-flip__icon">{icon}</span>
          <span className="dm-category-flip__title">{name}</span>
          <span className="dm-category-flip__hint">Tap to reveal</span>
        </button>
        <div
          aria-hidden={!isFlipped}
          className="dm-category-flip__face dm-category-flip__back"
          id={detailsId}
          inert={!isFlipped}
        >
          <span className="dm-category-flip__eyebrow">Explore this technology</span>
          <span className="dm-category-flip__title">{name}</span>
          <p className="dm-category-flip__description">{description}</p>
          <div className="dm-category-flip__actions">
            <Link
              className="dm-btn dm-btn--primary"
              to={categorySlug ? `/projects?category=${encodeURIComponent(categorySlug)}` : '/projects'}
            >
              Browse projects <FaArrowRight aria-hidden="true" />
            </Link>
            <button
              aria-controls={detailsId}
              aria-expanded={isFlipped}
              aria-label={`Flip ${name} card back`}
              className="dm-category-flip__back-button"
              onClick={() => setIsFlipped(false)}
              ref={backButtonRef}
              type="button"
            >
              Flip back
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

export default CategoryCard
