import { useEffect, useRef, useState } from 'react'
import { motion } from 'framer-motion'

/**
 * Optimized scroll reveal for sections - faster and smoother
 */
export function ScrollReveal({
  children,
  className = '',
  direction = 'up',
  distance = 20,
  duration = 0.5,
  once = true,
  threshold = 0.05,
}) {
  const [isVisible, setIsVisible] = useState(false)
  const ref = useRef(null)

  useEffect(() => {
    const element = ref.current
    if (!element) return

    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setIsVisible(true)
          if (once) {
            observer.unobserve(element)
          }
        } else if (!once) {
          setIsVisible(false)
        }
      },
      { threshold, rootMargin: '0px 0px -30px 0px' }
    )

    observer.observe(element)

    return () => {
      if (element) observer.unobserve(element)
    }
  }, [once, threshold])

  // Check for reduced motion preference
  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches

  if (prefersReducedMotion) {
    return <div className={className}>{children}</div>
  }

  const variants = {
    hidden: {
      opacity: 0,
      y: direction === 'up' ? distance : direction === 'down' ? -distance : 0,
      x: 0,
    },
    visible: {
      opacity: 1,
      y: 0,
      x: 0,
    },
  }

  return (
    <motion.div
      ref={ref}
      className={className}
      initial="hidden"
      animate={isVisible ? 'visible' : 'hidden'}
      variants={variants}
      transition={{
        duration,
        ease: [0.25, 0.46, 0.45, 0.94], // Faster ease curve
      }}
    >
      {children}
    </motion.div>
  )
}

/**
 * Card animation component - slides from left or right
 */
export function CardReveal({
  children,
  className = '',
  direction = 'left', // 'left' or 'right'
  delay = 0,
  duration = 0.6,
  distance = 50,
}) {
  const [isVisible, setIsVisible] = useState(false)
  const ref = useRef(null)

  useEffect(() => {
    const element = ref.current
    if (!element) return

    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setIsVisible(true)
          observer.unobserve(element)
        }
      },
      { threshold: 0.1, rootMargin: '0px 0px -50px 0px' }
    )

    observer.observe(element)

    return () => {
      if (element) observer.unobserve(element)
    }
  }, [])

  // Check for reduced motion preference
  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches

  if (prefersReducedMotion) {
    return <div className={className}>{children}</div>
  }

  const variants = {
    hidden: {
      opacity: 0,
      x: direction === 'left' ? -distance : distance,
      y: 0,
    },
    visible: {
      opacity: 1,
      x: 0,
      y: 0,
    },
  }

  return (
    <motion.div
      ref={ref}
      className={className}
      initial="hidden"
      animate={isVisible ? 'visible' : 'hidden'}
      variants={variants}
      transition={{
        duration,
        delay,
        ease: [0.25, 0.46, 0.45, 0.94],
      }}
    >
      {children}
    </motion.div>
  )
}

/**
 * Staggered grid animation for cards - slides from alternating directions
 */
export function CardGridReveal({
  children,
  className = '',
  columns = 3,
  staggerDelay = 0.1,
}) {
  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: staggerDelay,
      },
    },
  }

  const getItemVariants = (index) => {
    const isEven = index % 2 === 0
    return {
      hidden: {
        opacity: 0,
        x: isEven ? -50 : 50,
        y: 0,
      },
      visible: {
        opacity: 1,
        x: 0,
        y: 0,
        transition: {
          duration: 0.6,
          ease: [0.25, 0.46, 0.45, 0.94],
        },
      },
    }
  }

  return (
    <motion.div
      className={className}
      initial="hidden"
      whileInView="visible"
      viewport={{ once: true, margin: '-50px' }}
      variants={containerVariants}
    >
      {Array.isArray(children)
        ? children.map((child, index) => (
            <motion.div key={index} variants={getItemVariants(index)}>
              {child}
            </motion.div>
          ))
        : children}
    </motion.div>
  )
}
