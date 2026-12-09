(function () {
  'use strict';
  var D = window.LXDATA;
  var FORMS = D.forms, SENT = D.sent, SUPP = D.supp, TB = D.tb, UNIT = D.unit;
  var LEX = SUPP.lex, SPHR = SUPP.phr;
  var UNITS = D.units || {};
  function unitLabel(u) { return (UNITS[u] && UNITS[u].label) || ('U' + u); }
  function unitFile(u) { return (UNITS[u] && UNITS[u].file) || ('U' + u + '-reader.html'); }
  var PARTNAME = { 1: 'One', 2: 'Two', 3: 'Three', 4: 'Four' };
  var TOK = /[A-Za-zÀ-ɏ][A-Za-zÀ-ɏ'’\-]*/g;
  var PARA = {}, ORDER = [];

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }
  function strip(s) { return s.replace(/^[-'’]+|[-'’]+$/g, ''); }
  function norm(s) { return String(s).toLowerCase().replace(/\s+/g, ' ').trim(); }
  function hasCJK(s) { return /[一-鿿]/.test(s); }
  function lookupForm(k) {
    if (FORMS[k]) return FORMS[k];
    var a = k.replace(/'/g, '’'); if (FORMS[a]) return FORMS[a];
    var b = k.replace(/’/g, "'"); if (FORMS[b]) return FORMS[b];
    return strip(k);
  }
  function lemmaKey(head) { return lookupForm(strip(norm(head))); }

  /* ---------- 教材词表索引 ---------- */
  var TBW = [], TBP = [], TBN = [];
  TB.forEach(function (e, i) {
    e.i = i;
    if (e.c === 'W') TBW.push(e);
    else if (e.c === 'P') TBP.push(e);
    else TBN.push(e);
  });
  function pgLabel(e) { return e.pg2 ? e.pg + '–' + e.pg2 : String(e.pg); }
  function srcBadge(e) {
    if (e.tb === false) return '<span class="lx-src lx-supp">补充释义 · 非教材词表</span>';
    return '<span class="lx-src">教材 ' + esc(unitLabel(e.u)) + ' · Part ' + (PARTNAME[e.pt] || e.pt) +
      ' · p.' + pgLabel(e) + '</span>' +
      (e.lv === 6 ? '<span class="lx-lv">★ 六级</span>' : e.lv === 7 ? '<span class="lx-lv">* 更高要求</span>' : '');
  }
  function tbWordsFor(lm, nq, scope) {
    return TBW.filter(function (e) {
      if (scope === 'unit' && e.u !== UNIT) return false;
      return lemmaKey(e.h) === lm || norm(e.h) === nq;
    }).sort(function (a, b) { return (a.u === UNIT ? 0 : 1) - (b.u === UNIT ? 0 : 1) || a.u - b.u || a.pt - b.pt || a.pg - b.pg; });
  }
  function rxFull(re, s) {
    try {
      if (new RegExp('^(?:' + re + ')$').test(s)) return true;
      var m = new RegExp(re).exec(s);
      return !!(m && m[0] === s);
    } catch (err) { return false; }
  }
  function tbPhrasesFor(nq, scope) {
    return TBP.filter(function (e) {
      if (scope === 'unit' && e.u !== UNIT) return false;
      return norm(e.h) === nq || (e.re && rxFull(e.re, nq));
    }).sort(function (a, b) { return (a.u === UNIT ? 0 : 1) - (b.u === UNIT ? 0 : 1) || a.u - b.u || a.pt - b.pt || a.pg - b.pg; });
  }
  function tbNamesFor(nq, scope) {
    return TBN.filter(function (e) {
      if (scope === 'unit' && e.u !== UNIT) return false;
      var h = norm(e.h);
      if (h === nq) return true;
      return nq.length >= 4 && (h.indexOf(nq) >= 0 || nq.indexOf(h) >= 0);
    }).sort(function (a, b) { return (a.u === UNIT ? 0 : 1) - (b.u === UNIT ? 0 : 1) || a.u - b.u || a.pt - b.pt || a.pg - b.pg; });
  }
  function tbByCJK(nq, scope) {
    return TB.filter(function (e) {
      if (scope === 'unit' && e.u !== UNIT) return false;
      return e.z && e.z.indexOf(nq) >= 0;
    }).sort(function (a, b) { return (a.u === UNIT ? 0 : 1) - (b.u === UNIT ? 0 : 1) || a.u - b.u || a.pt - b.pt || a.pg - b.pg; });
  }

  /* ---------- 正文短语表：本单元教材短语 + 补充短语 ---------- */
  var PHRALL = [];
  TBP.forEach(function (e) { if (e.u === UNIT && e.re) PHRALL.push({ tb: e, re: e.re, d: e.h }); });
  SPHR.forEach(function (p) { PHRALL.push({ tb: null, sp: p, re: p.re, d: p.d }); });

  /* ---------- 把英文正文逐词包成可点 span ---------- */
  function buildPara(p) {
    var art = p.closest('article.para');
    if (!art || !art.id) return;
    var pid = art.id;
    var walker = document.createTreeWalker(p, NodeFilter.SHOW_TEXT, null);
    var nodes = [], n;
    while ((n = walker.nextNode())) nodes.push(n);
    var toks = [];
    nodes.forEach(function (node) {
      var txt = node.nodeValue;
      if (!txt || !/[A-Za-zÀ-ɏ]/.test(txt)) return;
      TOK.lastIndex = 0;
      var last = 0, m, frag = null;
      while ((m = TOK.exec(txt))) {
        if (!frag) frag = document.createDocumentFragment();
        if (m.index > last) frag.appendChild(document.createTextNode(txt.slice(last, m.index)));
        var sp = document.createElement('span');
        sp.className = 'w';
        sp.textContent = m[0];
        sp.dataset.t = String(toks.length);
        frag.appendChild(sp);
        toks.push({ w: m[0], l: m[0].toLowerCase(), el: sp });
        last = m.index + m[0].length;
      }
      if (frag) {
        if (last < txt.length) frag.appendChild(document.createTextNode(txt.slice(last)));
        node.parentNode.replaceChild(frag, node);
      }
    });
    var joined = '', offs = [];
    toks.forEach(function (t, i) {
      offs.push(joined.length);
      joined += (i ? ' ' : '') + t.l;
      t.lm = lookupForm(strip(t.l));
    });
    var cands = [];
    PHRALL.forEach(function (ph, pi) {
      var re;
      try { re = new RegExp(ph.re, 'g'); } catch (err) { return; }
      var m;
      while ((m = re.exec(joined))) {
        if (!m[0].length) { re.lastIndex++; continue; }
        var s = m.index, e = m.index + m[0].length, a = -1, b = -1;
        for (var i = 0; i < toks.length; i++) {
          var ts = offs[i], te = ts + toks[i].l.length;
          if (te > s && ts < e) { if (a < 0) a = i; b = i; }
        }
        if (a >= 0) cands.push({ pi: pi, a: a, b: b, s: s, len: e - s, tb: !!PHRALL[pi].tb });
      }
    });
    cands.sort(function (x, y) { return x.s - y.s || (x.tb ? 0 : 1) - (y.tb ? 0 : 1) || y.len - x.len; });
    var used = {}, groups = [];
    cands.forEach(function (c) {
      for (var i = c.a; i <= c.b; i++) if (used[i]) return;
      for (var j = c.a; j <= c.b; j++) { used[j] = 1; toks[j].el.dataset.phr = String(groups.length); }
      groups.push({ pi: c.pi, a: c.a, b: c.b });
    });
    PARA[pid] = { art: art, toks: toks, groups: groups, joined: joined, offs: offs };
    ORDER.push(pid);
  }

  function where(pid) {
    var art = PARA[pid].art;
    var sec = art.closest('.passage');
    var lab = sec ? sec.querySelector('.passage-label') : null;
    var num = art.querySelector('.num');
    var name = lab ? lab.textContent.trim().split(' · ')[0] : '课文';
    return name + ' · 第 ' + (num ? num.textContent.trim() : '?') + ' 段';
  }
  function rawText(pid, a, b) {
    var t = PARA[pid].toks, out = [];
    for (var i = a; i <= b; i++) out.push(t[i].w);
    return out.join(' ');
  }
  function sentOf(pid, a) {
    var arr = SENT[pid] || [];
    for (var i = 0; i < arr.length; i++) if (a >= arr[i][0] && a <= arr[i][1]) return arr[i];
    return null;
  }
  function sentHTML(pid, a, b) {
    var s = sentOf(pid, a);
    if (!s) return esc(rawText(pid, a, b));
    var text = s[2], ms = [], m;
    TOK.lastIndex = 0;
    while ((m = TOK.exec(text))) ms.push(m);
    var i0 = a - s[0], i1 = b - s[0];
    if (!ms[i0] || !ms[i1]) return esc(text);
    var cs = ms[i0].index, ce = ms[i1].index + ms[i1][0].length;
    return esc(text.slice(0, cs)) + '<mark>' + esc(text.slice(cs, ce)) + '</mark>' + esc(text.slice(ce));
  }

  /* ---------- 词义卡片 ---------- */
  var card = document.createElement('div');
  card.className = 'lx-card';
  card.hidden = true;
  card.setAttribute('role', 'dialog');
  card.setAttribute('aria-label', '词义');
  document.body.appendChild(card);
  var anchor = null;

  function place() {
    if (card.hidden || !anchor) return;
    var vw = document.documentElement.clientWidth || window.innerWidth || 360;
    card.style.width = Math.min(330, Math.max(220, vw - 24)) + 'px';
    var r = anchor.getBoundingClientRect();
    var w = card.offsetWidth, h = card.offsetHeight;
    var left = Math.min(Math.max(8, r.left), Math.max(8, vw - w - 8));
    var top = r.bottom + 8;
    var vh = window.innerHeight || 800;
    if (top + h > vh - 8 && r.top - h - 8 > 8) top = r.top - h - 8;
    card.style.left = (left + window.scrollX) + 'px';
    card.style.top = (Math.max(8, top) + window.scrollY) + 'px';
  }
  function hideCard() { card.hidden = true; anchor = null; }

  function cardHTML(o) {
    var same = o.sentmean && norm(o.sentmean) === norm(o.zh);
    return '<div class="lx-top"><span class="lx-form">' + esc(o.form) + '</span>' +
      (norm(o.form) === norm(o.head) ? '' : '<span class="lx-arrow">→</span><span class="lx-lemma">' + esc(o.head) + '</span>') +
      (o.ipa ? '<span class="lx-ipa">/' + esc(o.ipa) + '/</span>' : '') +
      '<button type="button" class="lx-x" aria-label="关闭">×</button></div>' +
      (o.pos ? '<span class="lx-pos">' + esc(o.pos) + '</span>' : '') +
      (o.zh ? '<p class="lx-mean' + (o.todo ? ' lx-todo' : '') + '">' + esc(o.zh) + '</p>' : '') +
      (o.sentmean && !same ? '<p class="lx-sentmean"><b>本句义</b> · ' + esc(o.sentmean) + '</p>' : '') +
      (o.cut ? '<p class="lx-sentmean lx-cut">照片未拍全，该条释义待补拍。</p>' : '') +
      (o.en ? '<details class="lx-en"><summary>英文释义</summary><p>' + esc(o.en) + '</p></details>' : '') +
      '<div class="lx-foot">' +
      (o.searchKey ? '<button type="button" class="lx-link" data-act="search">在课文中查找</button>' : '') +
      (o.wordKey ? '<button type="button" class="lx-link" data-act="word">查看单词</button>' : '') +
      '<span class="lx-loc">' + esc(o.loc || '') + '</span></div>' +
      '<div class="lx-foot" style="border-top:0;padding-top:0;margin-top:6px">' + o.badge + '</div>';
  }
  function bindCard(o) {
    card.querySelector('.lx-x').addEventListener('click', hideCard);
    var s = card.querySelector('[data-act="search"]');
    if (s) s.addEventListener('click', function () {
      input.value = o.searchKey;
      runSearch(o.searchKey);
      hideCard();
      box.scrollIntoView({ behavior: 'smooth', block: 'center' });
    });
    var w = card.querySelector('[data-act="word"]');
    if (w) w.addEventListener('click', function () { showWord(o.wordSpan, true); });
  }
  function openCard(html, anchorEl) {
    card.innerHTML = html;
    anchor = anchorEl;
    card.hidden = false;
    place();
  }

  function suppForPhrase(d, pid) {
    var nd = norm(d), pre = '';
    for (var i = 0; i < SPHR.length; i++) {
      var ns = norm(SPHR[i].d);
      if (ns === nd) return (SPHR[i].s && SPHR[i].s[pid]) || '';
      if (!pre && ns.indexOf(nd + ' ') === 0) pre = (SPHR[i].s && SPHR[i].s[pid]) || '';
    }
    return pre;
  }
  function showPhrase(pid, g, span) {
    var ph = PHRALL[g.pi];
    var form = rawText(pid, g.a, g.b);
    var o;
    if (ph.tb) {
      var e = ph.tb;
      o = {
        form: form, head: e.h, pos: '短语', zh: e.z, en: e.e, cut: e.cut, ipa: e.ipa || '',
        sentmean: suppForPhrase(e.h, pid), badge: srcBadge(e),
        searchKey: e.h, wordKey: true, wordSpan: span, loc: where(pid)
      };
    } else {
      var p = ph.sp;
      o = {
        form: form, head: p.d, pos: p.p, zh: (p.s && p.s[pid]) || p.m, en: '',
        sentmean: '', badge: srcBadge({ tb: false }),
        searchKey: p.d, wordKey: true, wordSpan: span, loc: where(pid)
      };
    }
    openCard(cardHTML(o), span);
    bindCard(o);
  }
  function showWord(span, force) {
    var pid = span.closest('article.para').id;
    var P = PARA[pid], i = Number(span.dataset.t), t = P.toks[i];
    if (!force && span.dataset.phr !== undefined) { showPhrase(pid, P.groups[Number(span.dataset.phr)], span); return; }
    var lm = t.lm;
    var cands = tbWordsFor(lm, norm(t.w), 'all');
    var e = cands.length ? cands[0] : null;
    var sp = LEX[lm];
    var o;
    if (e) {
      o = {
        form: t.w, head: e.h, pos: e.p, zh: e.z, en: e.e, cut: e.cut, ipa: e.ipa || '',
        sentmean: sp && sp.s ? (sp.s[pid] || '') : '', badge: srcBadge(e),
        searchKey: e.h, loc: where(pid)
      };
    } else if (sp) {
      o = {
        form: t.w, head: lm, pos: sp.p, zh: sp.m, en: '',
        sentmean: sp.s ? (sp.s[pid] || '') : '', badge: srcBadge({ tb: false }),
        searchKey: lm, loc: where(pid)
      };
    } else {
      o = {
        form: t.w, head: lm, pos: '', zh: '这个词的释义尚未收录，可对照该段中文译文。', todo: true,
        badge: '<span class="lx-src lx-supp">未收录</span>', searchKey: lm, loc: where(pid)
      };
    }
    openCard(cardHTML(o), span);
    bindCard(o);
  }

  /* ---------- 跳转与高亮 ---------- */
  var curKey = '';
  function clearHits() {
    document.querySelectorAll('p.en .w.lx-hit').forEach(function (el) { el.classList.remove('lx-hit'); });
    document.querySelectorAll('article.para.lx-flash').forEach(function (el) { el.classList.remove('lx-flash'); });
    curKey = '';
  }
  function jumpTo(pid, a, b, quiet) {
    clearHits();
    var P = PARA[pid];
    if (!P) return;
    for (var i = a; i <= b; i++) if (P.toks[i]) P.toks[i].el.classList.add('lx-hit');
    P.art.classList.add('lx-flash');
    curKey = pid + ':' + a + ':' + b;
    if (!quiet) P.art.scrollIntoView({ behavior: 'smooth', block: 'center' });
    document.querySelectorAll('.lx-hitbtn').forEach(function (el) {
      el.setAttribute('aria-current', el.dataset.key === curKey ? 'true' : 'false');
    });
  }

  /* ---------- 搜索 ---------- */
  function collectPhrase(pi) {
    var hits = [];
    ORDER.forEach(function (pid) {
      PARA[pid].groups.forEach(function (g) { if (g.pi === pi) hits.push({ pid: pid, a: g.a, b: g.b }); });
    });
    return hits;
  }
  function collectRegex(pi) {
    var hits = [];
    ORDER.forEach(function (pid) {
      var P = PARA[pid], re, m;
      try { re = new RegExp(PHRALL[pi].re, 'g'); } catch (err) { return; }
      while ((m = re.exec(P.joined))) {
        if (!m[0].length) { re.lastIndex++; continue; }
        var s = m.index, e = m.index + m[0].length, a = -1, b = -1;
        for (var i = 0; i < P.toks.length; i++) {
          var ts = P.offs[i], te = ts + P.toks[i].l.length;
          if (te > s && ts < e) { if (a < 0) a = i; b = i; }
        }
        if (a >= 0) hits.push({ pid: pid, a: a, b: b });
      }
    });
    return hits;
  }
  function collectWord(lm) {
    var hits = [];
    ORDER.forEach(function (pid) {
      PARA[pid].toks.forEach(function (t, i) { if (t.lm === lm) hits.push({ pid: pid, a: i, b: i }); });
    });
    return hits;
  }
  function collectSeq(nq) {
    var words = nq.split(' ').map(function (w) { return w.replace(/[^a-z0-9'’\-]/g, ''); }).filter(Boolean);
    var hits = [];
    if (!words.length) return hits;
    ORDER.forEach(function (pid) {
      var t = PARA[pid].toks;
      for (var i = 0; i + words.length <= t.length; i++) {
        var ok = true;
        for (var j = 0; j < words.length; j++) if (t[i + j].l !== words[j]) { ok = false; break; }
        if (ok) hits.push({ pid: pid, a: i, b: i + words.length - 1 });
      }
    });
    return hits;
  }
  function phraseIndicesFor(nq) {
    var out = [];
    PHRALL.forEach(function (ph, pi) {
      if (norm(ph.d) === nq || rxFull(ph.re, nq)) out.push(pi);
    });
    return out;
  }
  function uniqHits(hits) {
    var seen = {}, out = [];
    hits.forEach(function (h) {
      var k = h.pid + ':' + h.a + ':' + h.b;
      if (seen[k]) return;
      seen[k] = 1;
      out.push(h);
    });
    out = out.filter(function (h) {
      return !out.some(function (o) {
        return o !== h && o.pid === h.pid && o.a <= h.a && o.b >= h.b && (o.b - o.a) > (h.b - h.a);
      });
    });
    out.sort(function (x, y) { return ORDER.indexOf(x.pid) - ORDER.indexOf(y.pid) || x.a - y.a; });
    return out;
  }

  function hitsForQuery(nq, pis) {
    if (!pis) pis = phraseIndicesFor(nq);
    var hits = [];
    if (pis.length) {
      pis.forEach(function (pi) {
        var h = collectPhrase(pi);
        if (!h.length) h = collectRegex(pi);
        hits = hits.concat(h);
      });
    } else if (nq.indexOf(' ') >= 0) {
      hits = collectSeq(nq);
    } else {
      hits = collectWord(lookupForm(nq));
    }
    return hits;
  }

  function resolve(q, scope) {
    var nq = norm(q).replace(/[.,;!?。，；！？]+$/g, '');
    if (!nq) return null;
    var r = { q: q, nq: nq, tb: [], hits: [], supp: null, cjk: hasCJK(nq) };
    if (r.cjk) {
      r.tb = tbByCJK(nq, scope);
      var seen = {};
      r.tb.forEach(function (e) {
        if (e.u !== UNIT) return;
        var h = norm(e.h);
        if (seen[h]) return;
        seen[h] = 1;
        r.hits = r.hits.concat(hitsForQuery(h));
      });
      Object.keys(LEX).forEach(function (lm) {
        var sp = LEX[lm];
        if (sp.m.indexOf(nq) >= 0) {
          if (!r.supp) r.supp = { lm: lm, p: sp.p, m: sp.m };
          r.hits = r.hits.concat(collectWord(lm));
        }
      });
      r.hits = uniqHits(r.hits);
      return r;
    }
    var lm = lookupForm(nq);
    r.tb = tbWordsFor(lm, nq, scope).concat(tbPhrasesFor(nq, scope), tbNamesFor(nq, scope));
    var pis = phraseIndicesFor(nq);
    r.hits = hitsForQuery(nq, pis);
    if (!pis.length && nq.indexOf(' ') < 0) {
      var sp = LEX[lm];
      if (sp && !r.tb.some(function (e) { return e.c === 'W' && e.u === UNIT; })) {
        r.supp = { lm: lm, p: sp.p, m: sp.m };
      }
    }
    r.hits = uniqHits(r.hits);
    return r;
  }

  var box = document.getElementById('lxSearch');
  var input = document.getElementById('lxInput');
  var res = document.getElementById('lxRes');
  var scope = 'unit';
  var last = null, idx = 0;

  function unitHref(u, q) {
    return encodeURI(unitFile(u)) + '#lx=' + encodeURIComponent(q);
  }
  function tbRow(e) {
    return '<li><button type="button" class="lx-tb" data-tb="' + e.i + '">' +
      '<span class="lx-tbhead">' + esc(e.h) +
      (e.p ? '<span class="lx-pos">' + esc(e.p) + '</span>' : '') + '</span>' +
      '<span class="lx-tbzh">' + esc(e.z) + (e.cut ? ' <span class="lx-cut">（待补拍）</span>' : '') + '</span>' +
      srcBadge(e) + '</button>' +
      (e.u === UNIT ? '' : '<a class="lx-open" href="' + unitHref(e.u, e.h) + '">打开 ' + esc(unitLabel(e.u)) + ' 原文</a>') +
      '</li>';
  }
  function render(r, q) {
    last = r; idx = 0;
    if (!r) { res.hidden = true; res.innerHTML = ''; clearHits(); return; }
    var parts = [];
    var nTB = r.tb.length, nH = r.hits.length;
    if (!nTB && !nH && !r.supp) {
      parts.push('<p class="lx-sum"><span class="lx-none">没有找到：</span><b>' + esc(q) +
        '</b><span class="lx-none">。' + (scope === 'all' ? '本页正文与全部单元词表' : '本页正文与本单元词表') +
        '都没有收录，可试试原形、复数或中文释义。</span></p>');
    } else {
      parts.push('<p class="lx-sum">' + (scope === 'all' ? '全部单元词表命中' : '本单元词表命中') +
        ' <b>' + nTB + '</b> 条 · 本页正文命中 <b>' + nH + '</b> 处</p>');
    }
    if (nTB) {
      parts.push('<p class="lx-sec">' + (scope === 'all' ? '全部单元词表' : '本单元词表') +
        '</p><ul class="lx-list">' + r.tb.map(tbRow).join('') + '</ul>');
    }
    if (r.supp) {
      parts.push('<p class="lx-sec">补充释义</p><ul class="lx-list"><li><button type="button" class="lx-tb" data-supp="' +
        esc(r.supp.lm) + '"><span class="lx-tbhead">' + esc(r.supp.lm) +
        (r.supp.p ? '<span class="lx-pos">' + esc(r.supp.p) + '</span>' : '') + '</span>' +
        '<span class="lx-tbzh">' + esc(r.supp.m) + '</span>' + srcBadge({ tb: false }) + '</button></li></ul>');
    }
    if (nH) {
      parts.push('<p class="lx-sec">本页正文命中（点击跳转）</p><ul class="lx-list">' + r.hits.map(function (h) {
        return '<li><button type="button" class="lx-hitbtn" data-pid="' + h.pid + '" data-a="' + h.a +
          '" data-b="' + h.b + '" data-key="' + h.pid + ':' + h.a + ':' + h.b + '" aria-current="false">' +
          '<span class="lx-where">' + esc(where(h.pid)) + '</span>' +
          '<span class="lx-sent">' + sentHTML(h.pid, h.a, h.b) + '</span></button></li>';
      }).join('') + '</ul>');
      if (nH > 1) {
        parts.push('<div class="lx-nav"><button type="button" class="lx-btn" data-step="-1">上一处</button>' +
          '<button type="button" class="lx-btn" data-step="1">下一处</button>' +
          '<span class="lx-count">第 1 / ' + nH + ' 处</span></div>');
      }
    } else if (nTB || r.supp) {
      parts.push('<p class="lx-sum"><span class="lx-none">' +
        (scope === 'all' ? '本页正文没有该词形；以上为全部单元词表释义。' : '本页正文没有该词形；以上为本单元词表释义。') +
        '</span></p>');
    }
    res.innerHTML = parts.join('');
    res.hidden = false;
  }
  function runSearch(q) { render(resolve(q, scope), q); }

  function step(d) {
    if (!last || !last.hits.length) return;
    idx = (idx + d + last.hits.length) % last.hits.length;
    var h = last.hits[idx];
    jumpTo(h.pid, h.a, h.b);
    var c = res.querySelector('.lx-count');
    if (c) c.textContent = '第 ' + (idx + 1) + ' / ' + last.hits.length + ' 处';
  }

  function openTB(e, anchorEl) {
    var o = {
      form: e.h, head: e.h, pos: e.p || (e.c === 'P' ? '短语' : e.c === 'N' ? '专有名词' : ''),
      zh: e.z, en: e.e, cut: e.cut, ipa: e.ipa || '', sentmean: '', badge: srcBadge(e),
      searchKey: e.u === UNIT ? e.h : '', loc: ''
    };
    openCard(cardHTML(o), anchorEl);
    bindCard(o);
  }

  var timer = null;
  input.addEventListener('input', function () {
    clearTimeout(timer);
    timer = setTimeout(function () { runSearch(input.value); }, 160);
  });
  input.addEventListener('keydown', function (e) {
    if (e.key === 'Enter') { e.preventDefault(); clearTimeout(timer); runSearch(input.value); }
  });
  document.getElementById('lxClear').addEventListener('click', function () {
    input.value = ''; runSearch(''); input.focus();
  });
  document.getElementById('lxScope').addEventListener('click', function (e) {
    var b = e.target.closest('button[data-scope]');
    if (!b) return;
    scope = b.dataset.scope;
    document.querySelectorAll('#lxScope button').forEach(function (x) {
      x.setAttribute('aria-pressed', x === b ? 'true' : 'false');
    });
    runSearch(input.value);
  });
  res.addEventListener('click', function (e) {
    var st = e.target.closest('[data-step]');
    if (st) { step(Number(st.dataset.step)); return; }
    var tb = e.target.closest('.lx-tb');
    if (tb) {
      if (tb.dataset.tb !== undefined) openTB(TB[Number(tb.dataset.tb)], tb);
      else {
        var lm = tb.dataset.supp, sp = LEX[lm];
        openCard(cardHTML({
          form: lm, head: lm, pos: sp.p, zh: sp.m, en: '', sentmean: '',
          badge: srcBadge({ tb: false }), searchKey: lm, loc: '补充释义'
        }), tb);
        bindCard({ searchKey: lm });
      }
      return;
    }
    var btn = e.target.closest('.lx-hitbtn');
    if (!btn) return;
    jumpTo(btn.dataset.pid, Number(btn.dataset.a), Number(btn.dataset.b));
    if (last) {
      for (var i = 0; i < last.hits.length; i++) {
        var h = last.hits[i];
        if (h.pid + ':' + h.a + ':' + h.b === btn.dataset.key) { idx = i; break; }
      }
      var c = res.querySelector('.lx-count');
      if (c) c.textContent = '第 ' + (idx + 1) + ' / ' + last.hits.length + ' 处';
    }
  });

  /* ---------- 点词 / 拖选 区分 ---------- */
  var down = null;
  document.addEventListener('pointerdown', function (e) { down = { x: e.clientX, y: e.clientY }; }, { passive: true });
  document.addEventListener('click', function (e) {
    var el = e.target;
    if (!el || !el.closest) return;
    var w = el.closest('p.en .w');
    if (w) {
      if (down && Math.abs(e.clientX - down.x) + Math.abs(e.clientY - down.y) > 8) return;
      var sel = window.getSelection();
      if (sel && !sel.isCollapsed && sel.rangeCount) {
        try { if (sel.getRangeAt(0).intersectsNode(w)) return; } catch (err) { /* 忽略 */ }
      }
      showWord(w, false);
      return;
    }
    if (el.closest('.lx-card') || el.closest('.lx-search')) return;
    hideCard();
  });
  document.addEventListener('dblclick', hideCard);
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    if (!card.hidden) hideCard(); else clearHits();
  });
  window.addEventListener('scroll', place, { passive: true });
  window.addEventListener('resize', place);

  document.querySelectorAll('p.en').forEach(buildPara);

  function fromHash() {
    var m = /^#lx=(.+)$/.exec(location.hash);
    if (!m) return;
    var q;
    try { q = decodeURIComponent(m[1]); } catch (err) { return; }
    input.value = q;
    runSearch(q);
    if (last && last.hits.length) { idx = 0; jumpTo(last.hits[0].pid, last.hits[0].a, last.hits[0].b); }
  }
  fromHash();
  window.addEventListener('hashchange', fromHash);

  window.LX = {
    para: PARA, order: ORDER, run: runSearch, jump: jumpTo, tb: TB, unit: UNIT,
    phr: PHRALL.map(function (p) { return { d: p.d, tb: !!p.tb, re: p.re }; })
  };
})();