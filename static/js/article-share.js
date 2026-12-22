document.querySelectorAll('[data-copy-article-link]').forEach((link) => {
  link.addEventListener('click', () => {
    const status = document.querySelector('.news-story__share-status');
    if (!navigator.clipboard?.writeText) {
      if (status) status.textContent = 'Copy this page address to share the article.';
      return;
    }
    navigator.clipboard.writeText(link.dataset.copyArticleLink).then(
      () => { if (status) status.textContent = 'Article link copied. Paste it into your post or message.'; },
      () => { if (status) status.textContent = 'Copy this page address to share the article.'; }
    );
  });
});
