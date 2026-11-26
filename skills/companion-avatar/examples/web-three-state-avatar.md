# 前端 240ms 三态叠化圆窗与双行状态胶囊接入模板

遵守 `tokens.css` 唯一设计令牌真源（零野生 `#hex` 色值），支持 `idle`（待机）、`working`（工作中 + 双行胶囊展开）、`waving`（问候/完成庆祝）三态无缝切换。

## 1. HTML 结构

```html
<div class="companion-anchor" id="companion-anchor" data-companion-state="idle">
  <button class="companion-avatar-btn" type="button" aria-label="打开助手主页">
    <img class="companion-layer is-idle" src="./assets/companion/bibi-idle.webp" alt="Bibi" width="82" height="82">
    <img class="companion-layer is-working" src="./assets/companion/bibi-working.webp" alt="" width="82" height="82" aria-hidden="true">
    <img class="companion-layer is-waving" src="./assets/companion/bibi-waving.webp" alt="" width="82" height="82" aria-hidden="true">
  </button>
  <button class="companion-name-pill" id="companion-name-pill" type="button">
    <span class="companion-pill-name" id="companion-pill-name">Bibi</span>
    <span class="companion-pill-status" id="companion-pill-status" hidden>努力工作中</span>
  </button>
</div>
```

## 2. CSS 样式（引用 `tokens.css` 变量）

```css
.companion-anchor {
  display: inline-flex;
  flex-direction: column;
  align-items: center;
}

.companion-avatar-btn {
  position: relative;
  width: 82px;
  height: 82px;
  padding: 0;
  border-radius: 50%;
  background: var(--paper-white);
  border: 1.5px solid var(--bg-surface);
  box-shadow: var(--shadow-md);
  overflow: hidden;
}

.companion-layer {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  opacity: 0;
  transition: opacity 240ms ease;
  pointer-events: none;
}

.companion-anchor[data-companion-state="idle"] .is-idle,
.companion-anchor[data-companion-state="working"] .is-working,
.companion-anchor[data-companion-state="waving"] .is-waving {
  opacity: 1;
}

.companion-name-pill {
  margin-top: -12px;
  min-height: 31px;
  padding: 4px 15px;
  border-radius: 18px;
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  box-shadow: var(--shadow-md);
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  position: relative;
  z-index: 2;
}

.companion-pill-name {
  font-size: 14px;
  font-weight: 700;
  color: var(--text-primary);
}

.companion-pill-status {
  font-size: 11.5px;
  font-weight: 500;
  color: var(--text-tertiary);
}
```

## 3. JS 状态切换器（定时器必带 `.unref?.()` 防卡死单元测试）

```javascript
let companionTimers = [];

function clearCompanionTimers() {
  for (const t of companionTimers) clearTimeout(t);
  companionTimers = [];
}

function later(fn, ms) {
  const t = setTimeout(fn, ms);
  t?.unref?.();
  companionTimers.push(t);
}

export function setCompanionState(state = 'idle', statusText = '') {
  const anchor = document.getElementById('companion-anchor');
  const statusEl = document.getElementById('companion-pill-status');
  if (anchor?.dataset) anchor.dataset.companionState = state;
  if (statusEl) {
    statusEl.textContent = statusText;
    statusEl.hidden = !statusText;
  }
}

export function pulseCompanionWorking(stages = ['努力工作中', '正在回复'], totalMs = 1500) {
  clearCompanionTimers();
  setCompanionState('working', stages[0] || '努力工作中');
  const stepMs = Math.max(320, Math.floor(totalMs / stages.length));
  for (let i = 1; i < stages.length; i += 1) {
    later(() => setCompanionState('working', stages[i]), stepMs * i);
  }
  later(() => setCompanionState('idle', ''), totalMs);
}
```
