import DefaultTheme from 'vitepress/theme';
import type { Theme } from 'vitepress';
import ThemeGallery from './ThemeGallery.vue';
import BrowserInstaller from './BrowserInstaller.vue';
import './custom.css';

export default {
  extends: DefaultTheme,
  enhanceApp({ app }) {
    app.component('ThemeGallery', ThemeGallery);
    app.component('BrowserInstaller', BrowserInstaller);
  },
} satisfies Theme;
