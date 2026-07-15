/**
 * EvoGym — Canvas grid-world renderer and agent replay.
 */

const COLORS = {
  bg: '#1a1b26',
  grid: '#2a2b3d',
  agent: '#7aa2f7',
  goal: '#9ece6a',
  wall: '#414868',
  trap: '#f7768e',
  switch: '#e0af68',
  doorLocked: '#bb9af7',
  doorOpen: '#3b3d57',
  keyOutline: '#fff',
  text: '#c0caf5',
};

const KEY_COLORS = {
  red: '#f7768e',
  blue: '#7aa2f7',
  green: '#9ece6a',
  yellow: '#e0af68',
  purple: '#bb9af7',
};

class GameRenderer {
  constructor(canvasId, level) {
    this.canvas = document.getElementById(canvasId);
    this.ctx = this.canvas.getContext('2d');
    this.level = level;
    this.cellSize = 56;
    this.padding = 2;

    this.canvas.width = level.width * this.cellSize;
    this.canvas.height = level.height * this.cellSize;

    // State
    this.agentPos = [...level.start];
    this.inventory = [];
    this.collectedKeys = new Set();
    this.openedDoors = new Set();
    this.activatedSwitches = new Set();
    this.stepCount = 0;
    this.done = false;
    this.success = false;

    this.render();
  }

  render() {
    const ctx = this.ctx;
    const cs = this.cellSize;

    // Clear
    ctx.fillStyle = COLORS.bg;
    ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);

    // Grid lines
    ctx.strokeStyle = COLORS.grid;
    ctx.lineWidth = 1;
    for (let x = 0; x <= this.level.width; x++) {
      ctx.beginPath();
      ctx.moveTo(x * cs, 0);
      ctx.lineTo(x * cs, this.canvas.height);
      ctx.stroke();
    }
    for (let y = 0; y <= this.level.height; y++) {
      ctx.beginPath();
      ctx.moveTo(0, y * cs);
      ctx.lineTo(this.canvas.width, y * cs);
      ctx.stroke();
    }

    // Goal
    this._fillCell(this.level.goal[0], this.level.goal[1], COLORS.goal, 0.3);
    this._drawEmoji(this.level.goal[0], this.level.goal[1], '⭐');

    // Walls
    for (const w of this.level.walls) {
      this._fillCell(w[0], w[1], COLORS.wall, 1);
    }

    // Traps
    for (const t of this.level.traps || []) {
      const pos = t.pos || t;
      this._fillCell(pos[0], pos[1], COLORS.trap, 0.25);
      this._drawEmoji(pos[0], pos[1], '💀');
    }

    // Switches
    for (let i = 0; i < (this.level.switches || []).length; i++) {
      const s = this.level.switches[i];
      const pos = s.pos || s;
      if (!this.activatedSwitches.has(i)) {
        this._fillCell(pos[0], pos[1], COLORS.switch, 0.3);
        this._drawEmoji(pos[0], pos[1], '🔲');
      }
    }

    // Doors
    for (let i = 0; i < (this.level.doors || []).length; i++) {
      const d = this.level.doors[i];
      if (this.openedDoors.has(i)) {
        this._fillCell(d.pos[0], d.pos[1], COLORS.doorOpen, 0.3);
      } else {
        const color = KEY_COLORS[d.color] || COLORS.doorLocked;
        this._fillCell(d.pos[0], d.pos[1], color, 0.5);
        this._drawEmoji(d.pos[0], d.pos[1], '🚪');
      }
    }

    // Keys
    for (let i = 0; i < (this.level.keys || []).length; i++) {
      const k = this.level.keys[i];
      if (!this.collectedKeys.has(i)) {
        const color = KEY_COLORS[k.color] || '#fff';
        this._fillCell(k.pos[0], k.pos[1], color, 0.2);
        this._drawEmoji(k.pos[0], k.pos[1], '🔑');
      }
    }

    // Agent
    this._drawAgent(this.agentPos[0], this.agentPos[1]);
  }

  _fillCell(x, y, color, alpha = 1) {
    const ctx = this.ctx;
    const cs = this.cellSize;
    const p = this.padding;
    ctx.globalAlpha = alpha;
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.roundRect(x * cs + p, y * cs + p, cs - 2 * p, cs - 2 * p, 4);
    ctx.fill();
    ctx.globalAlpha = 1;
  }

  _drawEmoji(x, y, emoji) {
    const ctx = this.ctx;
    const cs = this.cellSize;
    ctx.font = `${cs * 0.5}px serif`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(emoji, x * cs + cs / 2, y * cs + cs / 2);
  }

  _drawAgent(x, y) {
    const ctx = this.ctx;
    const cs = this.cellSize;
    const cx = x * cs + cs / 2;
    const cy = y * cs + cs / 2;
    const r = cs * 0.3;

    // Glow
    const grad = ctx.createRadialGradient(cx, cy, r * 0.3, cx, cy, r * 1.5);
    grad.addColorStop(0, 'rgba(122, 162, 247, 0.4)');
    grad.addColorStop(1, 'rgba(122, 162, 247, 0)');
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(cx, cy, r * 1.5, 0, Math.PI * 2);
    ctx.fill();

    // Body
    ctx.fillStyle = COLORS.agent;
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.fill();

    // Eyes
    ctx.fillStyle = '#fff';
    ctx.beginPath();
    ctx.arc(cx - r * 0.3, cy - r * 0.15, r * 0.15, 0, Math.PI * 2);
    ctx.arc(cx + r * 0.3, cy - r * 0.15, r * 0.15, 0, Math.PI * 2);
    ctx.fill();
  }

  // ── Replay from trace ─────────────────────────────────────────────

  async replayTrace(trace, onStep, speed = 200) {
    this.reset();
    for (let i = 0; i < trace.steps.length; i++) {
      const step = trace.steps[i];
      this.agentPos = [...step.pos];
      this.inventory = [...(step.inventory || [])];
      this.stepCount = i + 1;

      // Update collected keys
      for (let ki = 0; ki < (this.level.keys || []).length; ki++) {
        const k = this.level.keys[ki];
        if (k.pos[0] === step.pos[0] && k.pos[1] === step.pos[1]) {
          this.collectedKeys.add(ki);
        }
      }

      this.render();
      if (onStep) onStep(step, i, trace);
      await new Promise(r => setTimeout(r, speed));
    }

    this.done = true;
    this.success = trace.success;
  }

  reset() {
    this.agentPos = [...this.level.start];
    this.inventory = [];
    this.collectedKeys = new Set();
    this.openedDoors = new Set();
    this.activatedSwitches = new Set();
    this.stepCount = 0;
    this.done = false;
    this.success = false;
    this.render();
  }
}

// Make it global
window.GameRenderer = GameRenderer;
