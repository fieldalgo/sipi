// The browser tests' Chromium gets a UTF-8 locale only when none is set.
//   node --test workbench/tests/chromium-env.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import {chromiumEnv} from './chromium-env.mjs';

test('a missing locale becomes C.UTF-8; a set locale is kept', () => {
  assert.equal(chromiumEnv({PATH: '/bin'}).LANG, 'C.UTF-8');
  assert.equal(chromiumEnv({PATH: '/bin'}).PATH, '/bin');
  assert.equal(chromiumEnv({LANG: 'ko_KR.UTF-8'}).LANG, 'ko_KR.UTF-8');
  assert.equal(chromiumEnv({LC_ALL: 'en_US.UTF-8'}).LANG, undefined);
  assert.equal(chromiumEnv({LC_CTYPE: 'C.UTF-8'}).LANG, undefined);
  const env = {}; chromiumEnv(env); assert.deepEqual(env, {}, 'the caller environment is not changed');
});
