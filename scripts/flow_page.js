// Paste into the Google Flow project tab (DevTools console, or a browser agent's JS tool).
// Needs scripts/receiver.py running on 127.0.0.1:8765 (it serves flow_jobs.json and saves images).
//
// Flow ignores synthetic clicks, so the "Start generation" button must be clicked for real
// (by you or a browser agent) after each __next(n). Loop per image:
//   await __next(n, 40000)   -> waits until Flow is idle, then types job n's prompt
//   real click on "Start generation"
// A timer watches for the new image and POSTs it to the receiver as <job name>.webp.
// await __wait(40000) reports progress.

(async () => {
  const S = window.__S = window.__S || { pending: null, saved: [], log: [] };
  S.jobs = await (await fetch('http://127.0.0.1:8765/jobs')).json();

  const srcs = () => new Set([...document.querySelectorAll('img')]
    .filter(i => i.naturalWidth > 1000 && i.src.includes('/asb/')).map(i => i.src));
  const sendBtn = () => [...document.querySelectorAll('button')]
    .find(b => b.getAttribute('aria-label') === 'Start generation');
  window.__srcs = srcs;

  window.__fill = function (n) {
    if (S.pending) throw new Error('busy with ' + S.pending.name);
    if (!sendBtn()) throw new Error('send button not ready (generating?)');
    const job = S.jobs[n];
    const ed = document.querySelector('.ProseMirror[contenteditable="true"]');
    ed.focus();
    document.execCommand('selectAll');
    document.execCommand('insertText', false, job.prompt);
    S.pending = { n, name: job.name, before: srcs(), t: Date.now() };
    return 'filled ' + job.name;
  };

  window.__next = async function (n, maxMs) {
    const t0 = Date.now();
    const ready = () => !S.pending && !!sendBtn();
    while (!ready()) {
      if (Date.now() - t0 > (maxMs || 40000)) throw new Error('not ready, pending ' + (S.pending && S.pending.name));
      await new Promise(r => setTimeout(r, 1000));
    }
    await new Promise(r => setTimeout(r, 1500));
    return window.__fill(n);
  };

  window.__wait = async function (maxMs) {
    const t0 = Date.now();
    while (S.pending && Date.now() - t0 < (maxMs || 40000)) await new Promise(r => setTimeout(r, 1000));
    return JSON.stringify({ pending: S.pending && S.pending.name, saved: S.saved.length, last: S.saved.slice(-1), log: S.log });
  };

  if (!S.timer) S.timer = setInterval(async () => {
    const P = S.pending;
    if (!P || P.saving) return;
    const nw = [...srcs()].filter(s => !P.before.has(s));
    if (!nw.length) {
      if (Date.now() - P.t > 240000) { S.log.push('timeout ' + P.name); S.pending = null; }
      return;
    }
    P.saving = true;
    await new Promise(r => setTimeout(r, 1500));
    try {
      const blob = await (await fetch(nw[0])).blob();
      const r = await fetch('http://127.0.0.1:8765/?name=' + P.name + '.webp', { method: 'POST', body: blob });
      S.saved.push(P.name + ' ' + (await r.text()));
    } catch (e) { S.log.push('save fail ' + P.name + ' ' + e.message); }
    S.pending = null;
  }, 3000);
})();
