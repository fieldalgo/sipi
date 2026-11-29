// Environment for the Chromium that the browser tests start.
// Without a locale (no LANG, LC_ALL or LC_CTYPE, as in some containers) Chromium silently
// ignores DOM.setFileInputFiles paths that are not ASCII (for example "한글 design.json"),
// so file-input steps time out. A missing locale becomes C.UTF-8; a set one is kept.
export function chromiumEnv(env = process.env) {
  return env.LANG || env.LC_ALL || env.LC_CTYPE ? {...env} : {...env, LANG: 'C.UTF-8'};
}
