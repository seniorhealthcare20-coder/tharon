import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync, rmSync, readFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {randomBytes, createHmac} from 'node:crypto';
import {createApplication} from './server/index.mjs';
import {hash} from './server/security.mjs';

test('owner private link remembers the device after link expiry, with sign-out and revocation', async () => {
  const dir = mkdtempSync(path.join(tmpdir(), 'owner-device-'));
  const access = randomBytes(32).toString('hex');
  const secret = 'isolated-owner-device-test-secret';
  const realNow = Date.now;
  const started = realNow();
  const day = 86400000;
  const app = await createApplication({env: {
    NODE_ENV: 'test', APP_MODE: 'live', PHI_APPROVED: 'true', DATABASE_URL: '',
    SQLITE_PATH: path.join(dir, 'test.sqlite'), SESSION_SECRET: secret, APP_ORIGIN: '',
    PERSONAL_ACCESS_HASH: hash(access), PERSONAL_ACCESS_ISSUED_AT: new Date(started).toISOString(),
    PERSONAL_ACCESS_EXPIRES_AT: new Date(started + day).toISOString(),
  }, schedule: false});
  await new Promise(resolve => app.server.listen(0, '127.0.0.1', resolve));
  const origin = 'http://127.0.0.1:' + app.server.address().port;
  const openLink = (token, rememberDevice, requestOrigin = origin) => fetch(origin + '/auth/personal-access', {
    method: 'POST', headers: {Origin: requestOrigin, 'Content-Type': 'application/json'},
    body: JSON.stringify({token, rememberDevice}),
  });
  const metadata = cookie => fetch(origin + '/api/admin/personal-access', {headers: {Cookie: cookie}});
  try {
    assert.equal((await metadata('')).status, 401);
    assert.equal((await openLink('bad', true)).status, 403);
    assert.equal((await openLink(access, true, 'https://untrusted.invalid')).status, 403);
    const remembered = await openLink(access, true);
    assert.equal(remembered.status, 200);
    const cookieHeader = remembered.headers.get('set-cookie');
    assert.match(cookieHeader, /HttpOnly/);
    assert.match(cookieHeader, /SameSite=Strict/);
    assert.match(cookieHeader, /Max-Age=34560000/);
    assert.equal(remembered.headers.get('cache-control'), 'no-store');
    const cookie = cookieHeader.split(';')[0];
    let rows = await app.store.query('SELECT * FROM sessions');
    const device = rows.find(row => row.csrf.startsWith('device.'));
    assert.equal(device.user_id, 'u0');
    assert.equal(Number(device.expires_at), Number.MAX_SAFE_INTEGER);
    const expiresAt = Number(device.expires_at);
    const otherLogin = await openLink(access, true);
    const otherCookie = otherLogin.headers.get('set-cookie').split(';')[0];
    const otherSession = (await app.store.query('SELECT * FROM sessions')).find(row => row.csrf.startsWith('device.') && row.token_hash !== device.token_hash);
    const signout = await fetch(origin + '/api/logout', {
      method: 'POST', headers: {Origin: origin, Cookie: otherCookie, 'X-CSRF-Token': otherSession.csrf},
    });
    assert.equal(signout.status, 200);
    assert.match(signout.headers.get('set-cookie'), /Max-Age=0/);
    assert.equal((await metadata(otherCookie)).status, 401, 'sign-out removes the remembered session');
    assert.equal((await metadata(cookie)).status, 200, 'sign-out on another device is isolated');
    const legacy = await openLink(access, false);
    assert.equal(legacy.status, 200);
    assert.match(legacy.headers.get('set-cookie'), /Max-Age=1800/);
    const legacyCookie = legacy.headers.get('set-cookie').split(';')[0];
    Date.now = () => started + 2 * day;
    assert.equal((await metadata(cookie)).status, 200, 'reopening after two days works');
    assert.equal((await metadata(legacyCookie)).status, 401, 'legacy short session still expires');
    assert.equal((await openLink(access, true)).status, 403, 'expired invitation cannot enroll another device');
    const deniedRevoke = await fetch(origin + '/api/admin/personal-access', {
      method: 'DELETE', headers: {Origin: origin, Cookie: cookie, 'X-CSRF-Token': 'wrong'},
    });
    assert.equal(deniedRevoke.status, 403);
    await app.store.query('INSERT INTO sessions (token_hash,user_id,expires_at,csrf) VALUES ($1,$2,$3,$4)', [
      createHmac('sha256', secret).update('normal-staff-session').digest('hex'), 'u1', started + 31 * day, 'staff-csrf',
    ]);
    assert.equal((await metadata('tl_session=normal-staff-session')).status, 403);
    Date.now = () => started + 365 * day;
    const reopened = await metadata(cookie);
    assert.equal(reopened.status, 200, 'device remains authorized after one year');
    assert.match(reopened.headers.get('set-cookie'), /Max-Age=34560000/, 'active use refreshes browser storage');
    Date.now = () => started + 2 * day;
    const revoke = await fetch(origin + '/api/admin/personal-access', {
      method: 'DELETE', headers: {Origin: origin, Cookie: cookie, 'X-CSRF-Token': device.csrf},
    });
    assert.equal(revoke.status, 200);
    assert.equal((await metadata(cookie)).status, 401, 'revocation immediately blocks remembered devices');
    rows = await app.store.query('SELECT * FROM sessions WHERE token_hash=$1', [device.token_hash]);
    assert.equal(Number(rows[0].expires_at), expiresAt, 'writes cannot shorten or extend the device session');
    const audit = await app.store.query('SELECT * FROM audit_log');
    assert.ok(audit.some(row => row.action === 'login.owner_device' && row.user_id === 'u0'));
    assert.ok(!JSON.stringify(audit).includes(access));
  } finally {
    Date.now = realNow;
    await app.close();
    rmSync(dir, {recursive: true, force: true});
  }
});

test('private links work from the saved app without storing the bearer link', () => {
  const html = readFileSync(new URL('./site/login.html', import.meta.url), 'utf8');
  const login = readFileSync(new URL('./site/login.js', import.meta.url), 'utf8');
  const access = readFileSync(new URL('./site/personal-access.js', import.meta.url), 'utf8');
  assert.match(html, /id="privateAccessForm"/);
  assert.match(html, /name="privateLink" type="password" autocomplete="off"/);
  assert.match(login, /link.origin!==location.origin/);
  assert.match(login, /input.value=''/);
  assert.match(login, /rememberDevice:true/);
  assert.match(access, /rememberDevice:true/);
  assert.doesNotMatch(login + access, /localStorage|sessionStorage/);
});
