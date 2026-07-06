document.addEventListener('DOMContentLoaded', () => {
  const previewButton = document.querySelector('[onclick*="window.print"]');
  if (previewButton) {
    previewButton.addEventListener('click', () => window.print());
  }
});
