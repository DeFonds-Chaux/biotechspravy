import { defineConfig } from 'astro/config';

// Prepni na true až keď web pustíš pod doménou biotechspravy.sk
const LAUNCH = false;

export default defineConfig(
  LAUNCH
    ? { site: 'https://biotechspravy.sk' }
    : { site: 'https://defonds-chaux.github.io', base: '/biotechspravy' }
);
