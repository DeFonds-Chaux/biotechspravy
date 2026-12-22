import { defineConfig } from 'astro/config';
import slovnik from './src/lib/slovnik-rehype.mjs';

// Prepni na true až keď web pustíš pod doménou biotechspravy.sk
const LAUNCH = true;

export default defineConfig(
  LAUNCH
    ? { site: 'https://biotechspravy.sk', markdown: { rehypePlugins: [[slovnik, { base: '' }]] } }
    : { site: 'https://defonds-chaux.github.io', base: '/biotechspravy', markdown: { rehypePlugins: [[slovnik, { base: '/biotechspravy' }]] } }
);
