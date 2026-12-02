const portfolioImagesBySlug = {
  'personal-developer-portfolio': '/images/portfolios/standard/personal-developer-portfolio.png',
  'professional-profile-portfolio': '/images/portfolios/standard/professional-profile-portfolio.png',
  'creative-portfolio': '/images/portfolios/standard/creative-portfolio.png',
  'motion-developer-portfolio': '/images/portfolios/premium-animated/standard-portfolio-3.png',
  'creative-experience-portfolio': '/images/portfolios/premium-animated/standard-portfolio-2.png',
  'premium-showcase-portfolio': '/images/portfolios/premium-animated/standard-portfolio-1.png',
}

export function getPortfolioPreviewImage(item) {
  const uploadedPreview = item.previews?.find((preview) => preview.thumbnail_image)
  return uploadedPreview?.thumbnail_image || portfolioImagesBySlug[item.slug] || null
}
