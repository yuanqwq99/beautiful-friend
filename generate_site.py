# -*- coding: utf-8 -*-
"""从 book.json 生成阅读网站：meta.js + data/chNNN.json + index.html（一次只渲染一章，dict.js 由 build_dict.py 生成）"""
import json
import os

GATE_PASSWORD = 'friend'

INDEX_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>StoryWords · 漂亮朋友</title>
<style>
:root{--ink:#2b2b2b;--muted:#8a8a8a;--paper:#fffef9;--bg:#f2f0e6;--line:#e2e0d2;--serif:"Songti SC","Noto Serif CJK SC",serif}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:720px;margin:0 auto;padding:24px 20px 60px}
header{text-align:center;padding:16px 0 20px;border-bottom:1px solid var(--line);margin-bottom:10px}
header h1{font-family:var(--serif);font-size:28px;margin:0 0 6px}
header .sub{color:var(--muted);font-size:14px}
header .vol{color:var(--muted);font-size:13px;margin-top:4px}
.stats{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin:14px 0 6px}
.stats .chip{background:#fff;border:1px solid var(--line);border-radius:20px;padding:3px 11px;font-size:12px;color:#555}
.hint{text-align:center;color:#b0ac9a;font-size:12px;margin:4px 0 0}
.nav{position:sticky;top:0;display:flex;align-items:center;gap:8px;padding:10px 0;background:var(--bg);z-index:40;border-bottom:1px solid var(--line)}
.nav button{background:#333;color:#fff;border:none;border-radius:8px;padding:8px 14px;font-size:14px;cursor:pointer;white-space:nowrap}
.nav button:disabled{background:#cfcdc2;cursor:default}
.nav select{flex:1;padding:8px 10px;font-size:15px;border:1px solid var(--line);border-radius:8px;background:#fff;color:#333;max-width:340px;margin:0 auto}
.ch-h{font-family:var(--serif);font-size:23px;margin:28px 0 2px;padding-top:8px;border-top:2px solid var(--line)}
.ch-h .en{font-family:Georgia,serif;font-size:14px;color:var(--muted)}
.vol-h{text-align:center;font-family:var(--serif);font-size:20px;margin:26px 0 4px;color:#555}
.vol-h .en{font-family:Georgia,serif;font-size:14px;color:var(--muted)}
.para{margin:0 0 24px}
.en{font-family:Georgia,"Times New Roman",serif;font-size:17px;line-height:1.75;color:#1c1c1c;margin:0 0 6px}
.zh{font-family:var(--serif);font-size:16px;line-height:1.7;color:#222;margin:0 0 8px}
.gloss{font-size:13px;line-height:1.9;color:#1a1a1a;padding:8px 12px;background:#fffdf6;border-left:3px solid #e6e2cf;border-radius:0 6px 6px 0;margin:0}
.gloss .ph{font-family:Georgia,serif}
.tok{cursor:pointer;border-bottom:1px dotted transparent;border-radius:2px;transition:background .08s}
.tok:hover{background:#fff3cd;border-bottom-color:#d0b44c}
.tok.anno{font-weight:600}
.tok.sel{background:#ffd54f;border-bottom-color:#e0a800}
#pop{position:fixed;z-index:99;max-width:300px;background:#fff;border:1px solid var(--line);border-radius:8px;box-shadow:0 6px 20px rgba(0,0,0,.16);padding:10px 14px;font-size:13px;line-height:1.6;display:none}
#pop .pop-head{font-size:15px;margin-bottom:4px}
#pop .pop-head b{font-size:17px}
#pop .ph{color:#999;font-family:Georgia,serif;margin-left:4px}
#pop .tag{font-size:11px;margin-left:5px}
#pop .pop-m{color:#444}
#pop .pop-none{color:#bbb;font-size:11px;margin-left:4px}
.spk{border:none;background:none;cursor:pointer;font-size:15px;padding:0 3px;color:#999;vertical-align:middle;margin-left:2px}
.spk:hover{color:#333}
.spk svg{display:block}
#gate{position:fixed;inset:0;background:var(--bg);display:flex;align-items:center;justify-content:center;z-index:100}
#gate .box{text-align:center;padding:30px}
#gate h2{font-family:var(--serif);font-size:24px;margin:0 0 4px}
#gate .sub2{color:var(--muted);font-size:13px;margin:0 0 18px}
#gate input{padding:10px 14px;font-size:16px;border:1px solid var(--line);border-radius:8px;outline:none;margin-right:8px;width:180px}
#gate button{padding:10px 20px;font-size:16px;border:none;border-radius:8px;background:#333;color:#fff;cursor:pointer}
#gate .err{color:#c62828;font-size:13px;margin-top:10px;min-height:1.2em}
#resume{position:fixed;right:16px;bottom:16px;background:#333;color:#fff;border:none;border-radius:22px;padding:10px 18px;font-size:13px;cursor:pointer;box-shadow:0 4px 14px rgba(0,0,0,.22);display:none;z-index:50}
#resume:hover{background:#111}
#toast{position:fixed;left:50%;bottom:26px;transform:translateX(-50%);background:rgba(0,0,0,.78);color:#fff;padding:8px 16px;border-radius:8px;font-size:13px;z-index:60;opacity:0;transition:opacity .3s;pointer-events:none}
</style>
</head>
<body>
<div id="gate">
  <div class="box">
    <h2>漂亮朋友 · 双语阅读</h2>
    <div class="sub2">请输入访问密码</div>
    <input id="pwd" type="password" placeholder="密码" autocomplete="off">
    <button id="go">进入</button>
    <div class="err" id="err"></div>
  </div>
</div>
<div class="wrap">
<header>
  <h1 id="title"></h1>
  <div class="sub" id="subtitle"></div>
  <div class="vol" id="volume"></div>
  <div class="stats" id="stats"></div>
  <div class="hint">点击任意英文单词查词 · 彩色加粗为已注释词</div>
</header>
<div class="nav">
  <button id="prev">‹ 上一章</button>
  <select id="chapSel"></select>
  <button id="next">下一章 ›</button>
</div>
<div id="content"></div>
<div class="nav">
  <button id="prev2">‹ 上一章</button>
  <select id="chapSel2"></select>
  <button id="next2">下一章 ›</button>
</div>
</div>
<div id="pop"></div>
<button id="resume">继续阅读</button>
<div id="toast"></div>
<script src="meta.js"></script>
<script src="dict.js"></script>
<script>
const GATE_KEY = '__PASSWORD__';
const gate = document.getElementById('gate');
if (sessionStorage.getItem('gate_ok') === '1') gate.style.display = 'none';
function tryEnter() {
  if (document.getElementById('pwd').value === GATE_KEY) {
    sessionStorage.setItem('gate_ok', '1');
    gate.style.display = 'none';
  } else {
    document.getElementById('err').textContent = '密码错误';
  }
}
document.getElementById('go').addEventListener('click', tryEnter);
document.getElementById('pwd').addEventListener('keydown', e => { if (e.key === 'Enter') tryEnter(); });

const d = window.BOOK_META;
document.title = d.title + ' · 双语阅读';
document.getElementById('title').textContent = d.title;
document.getElementById('subtitle').textContent = d.title_en + ' · by ' + d.author;
document.getElementById('volume').textContent = d.chapters.length + ' 章 · 全本';

const labels = {zk:'中考',gk:'高考',cet4:'四级',cet6:'六级',ky:'考研',toefl:'托福',ielts:'雅思',gre:'GRE'};
const colors = {zk:'#7cb342',gk:'#43a047',cet4:'#1e88e5',cet6:'#8e24aa',ky:'#fb8c00',toefl:'#00acc1',ielts:'#e53935',gre:'#6d4c41'};
const statsEl = document.getElementById('stats');
statsEl.innerHTML = Object.entries(d.stats).map(([k,v]) =>
  `<span class="chip"><b style="color:${colors[k]}">${labels[k]}</b> ${v}</span>`).join('');

const sels = [document.getElementById('chapSel'), document.getElementById('chapSel2')];
d.chapters.forEach((c, i) => {
  const o = document.createElement('option');
  o.value = i;
  o.textContent = (i+1) + ' · ' + c.chapter;
  sels.forEach(s => s.appendChild(o.cloneNode(true)));
});

function tokenize(text) {
  const parts = [];
  const re = /([a-zA-Z']+)|([^a-zA-Z']+)/g;
  let m;
  while ((m = re.exec(text)) !== null) {
    if (m[1] !== undefined) parts.push({t:'w', v:m[1]});
    else parts.push({t:'s', v:m[2]});
  }
  return parts;
}

const content = document.getElementById('content');
const pop = document.getElementById('pop');
let cur = null;
let curCi = -1;
const cache = {};
let pendingScroll = null;

function renderChapter(ci) {
  const meta = d.chapters[ci];
  const ch = cache[ci];
  content.innerHTML = '';
  cur = null;

  if (meta.volume && (ci === 0 || meta.volume !== d.chapters[ci-1].volume)) {
    const vh = document.createElement('div'); vh.className = 'vol-h';
    vh.innerHTML = meta.volume + ' <span class="en">' + meta.volume_en + '</span>';
    content.appendChild(vh);
  }
  const chh = document.createElement('div'); chh.className = 'ch-h';
  chh.innerHTML = meta.chapter + ' <span class="en">' + meta.chapter_en + '</span>';
  content.appendChild(chh);

  ch.paras.forEach(p => {
    const box = document.createElement('div'); box.className = 'para';
    const en = document.createElement('p'); en.className = 'en';
    const formColor = {};
    (p.words || []).forEach(w => {
      (w.forms || [w.word]).forEach(f => { formColor[f.toLowerCase()] = w.color || '#1a1a1a'; });
    });
    tokenize(p.en).forEach(pt => {
      if (pt.t === 's') { en.appendChild(document.createTextNode(pt.v)); return; }
      const t = pt.v.toLowerCase();
      const color = formColor[t];
      const sp = document.createElement('span');
      sp.className = 'tok';
      sp.dataset.w = t;
      if (color) { sp.style.color = color; sp.classList.add('anno'); }
      sp.textContent = pt.v;
      en.appendChild(sp);
    });
    const zh = document.createElement('p'); zh.className = 'zh'; zh.textContent = p.zh;
    box.appendChild(en); box.appendChild(zh);
    if (p.words && p.words.length) {
      const gl = document.createElement('p'); gl.className = 'gloss';
      p.words.forEach((w, i) => {
        if (i) gl.appendChild(document.createElement('br'));
        const wrap = document.createElement('span');
        wrap.style.color = w.color || '#1a1a1a';
        const wd = document.createElement('b'); wd.textContent = w.word;
        const ph = document.createElement('span'); ph.className='ph'; ph.textContent=' /'+w.phonetic+'/ ';
        const mn = document.createElement('span'); mn.textContent = w.meaning;
        wrap.appendChild(wd); wrap.appendChild(ph); wrap.appendChild(mn);
        gl.appendChild(wrap);
      });
      box.appendChild(gl);
    }
    content.appendChild(box);
  });

  sels.forEach(s => s.value = String(ci));
  document.getElementById('prev').disabled = (ci === 0);
  document.getElementById('prev2').disabled = (ci === 0);
  document.getElementById('next').disabled = (ci === d.chapters.length - 1);
  document.getElementById('next2').disabled = (ci === d.chapters.length - 1);

  if (pendingScroll !== null) {
    const y = pendingScroll;
    pendingScroll = null;
    setTimeout(() => window.scrollTo(0, y), 50);
  } else {
    window.scrollTo(0, 0);
  }
  savePos();
}

function goto(ci) {
  ci = Math.max(0, Math.min(d.chapters.length - 1, ci));
  curCi = ci;
  if (cache[ci]) { renderChapter(ci); return; }
  const num = d.chapters[ci].num;
  const fn = 'data/ch' + String(num).padStart(3, '0') + '.json';
  fetch(fn).then(r => r.json()).then(ch => {
    cache[ci] = ch;
    if (ci === curCi) renderChapter(ci);
  }).catch(() => {
    content.innerHTML = '<p style="text-align:center;color:#999;padding:40px">加载失败，请刷新重试</p>';
  });
}

document.getElementById('prev').addEventListener('click', () => goto(curCi - 1));
document.getElementById('prev2').addEventListener('click', () => goto(curCi - 1));
document.getElementById('next').addEventListener('click', () => goto(curCi + 1));
document.getElementById('next2').addEventListener('click', () => goto(curCi + 1));
sels.forEach(s => s.addEventListener('change', e => goto(parseInt(e.target.value, 10))));

const POS_KEY = 'reading_pos';
const resumeBtn = document.getElementById('resume');
const toast = document.getElementById('toast');

function showToast(msg) {
  toast.textContent = msg;
  toast.style.opacity = '1';
  setTimeout(() => { toast.style.opacity = '0'; }, 2200);
}

function savePos() {
  const pos = { ci: curCi, y: window.scrollY };
  const meta = d.chapters[curCi];
  if (meta) pos.chapter = meta.chapter;
  localStorage.setItem(POS_KEY, JSON.stringify(pos));
}

let saveTimer = null;
window.addEventListener('scroll', () => {
  clearTimeout(saveTimer);
  saveTimer = setTimeout(savePos, 400);
}, { passive: true });
window.addEventListener('beforeunload', savePos);

resumeBtn.addEventListener('click', () => {
  try {
    const p = JSON.parse(localStorage.getItem(POS_KEY) || 'null');
    if (p && typeof p.ci === 'number') {
      pendingScroll = (typeof p.y === 'number' && p.y > 0) ? p.y : 0;
      goto(p.ci);
    }
  } catch (e) {}
});

(function init() {
  let start = 0, scrollY = 0, showBtn = false;
  try {
    const p = JSON.parse(localStorage.getItem(POS_KEY) || 'null');
    if (p && typeof p.ci === 'number' && p.ci >= 0 && p.ci < d.chapters.length) {
      start = p.ci;
      scrollY = (typeof p.y === 'number' && p.y > 0) ? p.y : 0;
      showBtn = true;
    }
  } catch (e) {}
  if (showBtn) {
    resumeBtn.style.display = 'block';
    const meta = d.chapters[start];
    resumeBtn.textContent = meta ? '继续阅读 · ' + meta.chapter : '继续阅读';
  }
  pendingScroll = scrollY;
  goto(start);
})();

const SPK_SVG = '<svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M3 9v6h4l5 5V4L7 9H3z"/><path d="M16.5 12c0-1.77-1.02-3.29-2.5-4.03v8.05c1.48-.73 2.5-2.25 2.5-4.02z"/><path d="M14 3.23v2.06c2.89.86 5 3.54 5 6.71s-2.11 5.85-5 6.71v2.06c4.01-.91 7-4.49 7-8.77s-2.99-7.86-7-8.77z"/></svg>';

function speak(w) {
  try {
    if (!('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(w);
    u.lang = 'en-US';
    u.rate = 0.9;
    window.speechSynthesis.speak(u);
  } catch (e) {}
}

content.addEventListener('click', e => {
  const tok = e.target.closest('.tok');
  if (!tok) return;
  const w = tok.dataset.w;
  const entry = window.DICT[w];
  if (cur) cur.classList.remove('sel');
  cur = tok; tok.classList.add('sel');
  let html;
  if (entry) {
    const ph = entry.phonetic ? `<span class="ph">/${entry.phonetic}/</span>` : '';
    const lb = entry.label ? `<span class="tag" style="color:${entry.color}">${entry.label}</span>` : '';
    html = `<div class="pop-head"><b style="color:${entry.color}">${w}</b>${lb}${ph}<button class="spk" data-w="${w}" title="发音">${SPK_SVG}</button></div><div class="pop-m">${entry.meaning}</div>`;
  } else {
    html = `<div class="pop-head"><b>${w}</b><span class="pop-none">未收录</span><button class="spk" data-w="${w}" title="发音">${SPK_SVG}</button></div>`;
  }
  pop.innerHTML = html;
  speak(w);
  const r = tok.getBoundingClientRect();
  const left = Math.max(8, Math.min(r.left, window.innerWidth - 316));
  pop.style.left = left + 'px';
  pop.style.top = (r.bottom + 6) + 'px';
  pop.style.display = 'block';
});

pop.addEventListener('click', e => {
  const b = e.target.closest('.spk');
  if (b) speak(b.dataset.w);
});

document.addEventListener('click', e => {
  if (!e.target.closest('.tok') && !e.target.closest('#pop')) {
    pop.style.display = 'none';
    if (cur) { cur.classList.remove('sel'); cur = null; }
  }
});
</script>
</body>
</html>
"""


def main():
    book = json.load(open('book.json', encoding='utf-8'))

    # 轻量元数据（目录 + 统计），避免手机一次性加载全书
    meta = {
        'title': book['title'], 'title_en': book['title_en'], 'author': book['author'],
        'chapters': [{'num': c['num'], 'chapter': c['chapter'], 'chapter_en': c['chapter_en'],
                      'volume': c['volume'], 'volume_en': c['volume_en']} for c in book['chapters']],
    }
    cnt = {}
    for c in book['chapters']:
        for p in c['paras']:
            for w in p.get('words', []):
                for t in w['tags']:
                    cnt[t] = cnt.get(t, 0) + 1
    meta['stats'] = cnt
    with open('meta.js', 'w', encoding='utf-8') as f:
        f.write('window.BOOK_META = ' + json.dumps(meta, ensure_ascii=False) + ';\n')

    # 每章一个数据文件，按需加载
    os.makedirs('data', exist_ok=True)
    for c in book['chapters']:
        fn = 'data/ch%03d.json' % c['num']
        with open(fn, 'w', encoding='utf-8') as f:
            json.dump(c, f, ensure_ascii=False)

    with open('index.html', 'w', encoding='utf-8') as f:
        f.write(INDEX_HTML.replace('__PASSWORD__', GATE_PASSWORD))

    print(f'网站已生成：index.html + meta.js + data/（{len(book["chapters"])} 章；dict.js 由 build_dict.py 生成）')


if __name__ == '__main__':
    main()
