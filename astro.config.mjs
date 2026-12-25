import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

export default defineConfig({
  site: 'https://www.lgrklub.cz',
  trailingSlash: 'always',
  build: { format: 'directory' },
  integrations: [sitemap()],
});
