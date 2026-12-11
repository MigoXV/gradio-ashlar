import React from 'react';
import { createRoot } from 'react-dom/client';
import { ThemeProvider, TopBar } from '@eacsu/mina-ui';

const modes = { vallum: 'light', abyssus: 'dark' };

function changePreference(preference) {
  const url = new URL(window.location.href);
  if (preference === 'system') {
    url.searchParams.delete('__theme');
  } else {
    url.searchParams.set('__theme', modes[preference]);
  }
  window.location.assign(url);
}

class GalleryHeader extends HTMLElement {
  connectedCallback() {
    if (this.root) return;
    const mode = new URL(window.location.href).searchParams.get('__theme');
    const preference = Object.keys(modes).find(key => modes[key] === mode) ?? 'system';
    const home = new URL(window.location.href);
    if (this.dataset.section) {
      home.pathname = home.pathname.replace(/[^/]+\/?$/, '');
    }
    home.hash = '';
    if (this.dataset.section === 'layout' && modes[preference]) {
      const navbar = this.closest('.gradio-container')?.querySelector(':scope > .nav-holder');
      navbar?.querySelectorAll('a').forEach(link => {
        const target = new URL(link.href);
        target.searchParams.set('__theme', modes[preference]);
        link.href = target.href;
      });
    }
    this.root = createRoot(this);
    this.root.render(
      <ThemeProvider preference={preference} onPreferenceChange={changePreference}>
        <TopBar brand={<a href={home.href}>Ashlar for Gradio</a>}
                links={this.dataset.section ? [{ label: '组件索引', href: home.href }] : []} />
      </ThemeProvider>,
    );
    if (this.dataset.section === 'forms' &&
        !(CSS.supports('anchor-scope: --ashlar-date') && CSS.supports('position-area: bottom span-left'))) {
      const container = this.closest('.gradio-container');
      const keepCalendarVisible = () => {
        const popup = container.querySelector('#sample-date .picker-container');
        if (!popup) return;
        const bounds = popup.getBoundingClientRect();
        const top = Math.max(8, Math.min(bounds.top, window.innerHeight - bounds.height - 8));
        if (Math.abs(top - bounds.top) >= 1) popup.style.top = `${top}px`;
      };
      this.calendarObserver = new MutationObserver(keepCalendarVisible);
      this.calendarObserver.observe(container, {
        childList: true, subtree: true, attributes: true, attributeFilter: ['style'],
      });
      this.calendarResize = keepCalendarVisible;
      window.addEventListener('resize', keepCalendarVisible);
    }
    if (window.location.hash.startsWith('#gr-')) {
      const reveal = () => {
        const sample = document.getElementById(window.location.hash.slice(1));
        if (!sample) return;
        this.anchorObserver.disconnect();
        requestAnimationFrame(() => sample.scrollIntoView({ block: 'start' }));
      };
      this.anchorObserver = new MutationObserver(reveal);
      this.anchorObserver.observe(this.closest('.gradio-container') ?? document.body,
                                  { childList: true, subtree: true });
      reveal();
    }
  }

  disconnectedCallback() {
    this.anchorObserver?.disconnect();
    this.calendarObserver?.disconnect();
    if (this.calendarResize) window.removeEventListener('resize', this.calendarResize);
    this.root?.unmount();
    this.root = null;
  }
}

if (!customElements.get('ashlar-mina-header')) {
  customElements.define('ashlar-mina-header', GalleryHeader);
}
