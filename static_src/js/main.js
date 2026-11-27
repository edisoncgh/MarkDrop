/**
 * EDGP Blog - Main JavaScript
 * 简洁的交互脚本，确保零外部依赖
 */

// 移动端菜单切换
function toggleMenu() {
  const menu = document.getElementById('navMenu');
  const button = document.querySelector('.navbar-toggle');
  if (menu) {
    const isOpen = menu.classList.toggle('active');
    if (button) {
      button.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    }
  }
}

// ========================================
// 主题切换功能
// ========================================

// 获取当前主题
function getCurrentTheme() {
  return localStorage.getItem('theme') || 'dark';
}

// 设置主题
function setTheme(theme) {
  document.documentElement.setAttribute('data-theme', theme);
  localStorage.setItem('theme', theme);
}

// 切换主题
function toggleTheme() {
  const currentTheme = getCurrentTheme();
  const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
  setTheme(newTheme);
}

// 初始化主题
function initTheme() {
  const savedTheme = localStorage.getItem('theme');
  if (savedTheme) {
    setTheme(savedTheme);
  } else {
    // 默认使用深色主题
    setTheme('dark');
  }
}

// 点击菜单项后关闭菜单（移动端）
document.addEventListener('DOMContentLoaded', function() {
  const menuLinks = document.querySelectorAll('.navbar-menu a');
  menuLinks.forEach(link => {
    link.addEventListener('click', function() {
      const menu = document.getElementById('navMenu');
      if (menu && window.innerWidth <= 900) {
        menu.classList.remove('active');
        const button = document.querySelector('.navbar-toggle');
        if (button) {
          button.setAttribute('aria-expanded', 'false');
        }
      }
    });
  });
});

// 平滑滚动到锚点
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
  anchor.addEventListener('click', function(e) {
    const href = this.getAttribute('href');
    if (href !== '#') {
      e.preventDefault();
      const target = document.querySelector(href);
      if (target) {
        target.scrollIntoView({
          behavior: 'smooth',
          block: 'start'
        });
      }
    }
  });
});

// 图片懒加载（可选）
function lazyLoadImages() {
  const images = document.querySelectorAll('img[data-src]');
  const observer = new IntersectionObserver((entries, observer) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const img = entry.target;
        img.src = img.dataset.src;
        img.removeAttribute('data-src');
        observer.unobserve(img);
      }
    });
  });

  images.forEach(img => observer.observe(img));
}

// 代码块复制功能（可选）
function addCopyButtons() {
  const codeBlocks = document.querySelectorAll('pre code');
  codeBlocks.forEach(block => {
    const pre = block.parentElement;
    const button = document.createElement('button');
    button.className = 'copy-btn';
    button.textContent = '复制';
    button.style.cssText = `
      position: absolute;
      top: 8px;
      right: 8px;
      padding: 4px 8px;
      font-size: 12px;
      background: var(--color-bg-tertiary);
      color: var(--color-text-secondary);
      border: 1px solid var(--color-border);
      border-radius: 4px;
      cursor: pointer;
      opacity: 0;
      transition: opacity 0.2s;
    `;

    pre.style.position = 'relative';
    pre.appendChild(button);

    pre.addEventListener('mouseenter', () => button.style.opacity = '1');
    pre.addEventListener('mouseleave', () => button.style.opacity = '0');

    button.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(block.textContent);
        button.textContent = '已复制';
        setTimeout(() => button.textContent = '复制', 2000);
      } catch (err) {
        console.error('复制失败:', err);
      }
    });
  });
}

// 返回顶部按钮（可选）
function addBackToTop() {
  const button = document.createElement('button');
  button.className = 'back-to-top';
  button.type = 'button';
  button.setAttribute('aria-label', '返回顶部');
  button.innerHTML = `
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
      <path d="M12 19V5"></path>
      <path d="M5 12l7-7 7 7"></path>
    </svg>
  `;

  document.body.appendChild(button);

  const updateVisibility = () => {
    button.classList.toggle('is-visible', window.scrollY > 300);
  };

  updateVisibility();
  window.addEventListener('scroll', updateVisibility, { passive: true });

  button.addEventListener('click', () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });
}

// 阅读进度条（可选）
function addReadingProgress() {
  const progressBar = document.createElement('div');
  progressBar.className = 'reading-progress';
  document.body.appendChild(progressBar);

  const updateProgress = () => {
    const scrollTop = window.scrollY;
    const docHeight = document.documentElement.scrollHeight - window.innerHeight;
    const progress = docHeight > 0 ? (scrollTop / docHeight) * 100 : 0;
    progressBar.style.width = progress + '%';
  };

  updateProgress();
  window.addEventListener('scroll', updateProgress, { passive: true });
}

// 初始化
document.addEventListener('DOMContentLoaded', function() {
  // 检查是否在博文页面
  const isPostPage = document.querySelector('.post-content');
  
  if (isPostPage) {
    // 博文页面添加额外功能
    addCopyButtons();
    addReadingProgress();
  }

  // 全局功能
  addBackToTop();

  // 初始化主题
  initTheme();

  // 如果有懒加载图片
  if (document.querySelector('img[data-src]')) {
    lazyLoadImages();
  }
});

// 导出函数供全局使用
window.toggleMenu = toggleMenu;
window.toggleTheme = toggleTheme;
