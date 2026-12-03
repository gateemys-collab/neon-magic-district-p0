/**
 * Procedural Web Audio soundscape for Neon Magic District.
 * Handles browser autoplay unlock on first user interaction.
 */
export class SoundEngine {
  constructor() {
    this.ctx = null;
    this.master = null;
    this.ambientGain = null;
    this.magicGain = null;
    this.trafficGain = null;
    this.unlocked = false;
    this.volume = 0.7;
    this.muted = false;
    this.stepTimer = 0;
  }

  unlock() {
    if (this.unlocked) {
      if (this.ctx && this.ctx.state === 'suspended') {
        this.ctx.resume().catch(() => {});
      }
      return;
    }
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    try {
      this.ctx = new AudioCtx();
      this.master = this.ctx.createGain();
      this.master.gain.value = this.muted ? 0 : this.volume;
      this.master.connect(this.ctx.destination);

      this._startAmbience();
      this.unlocked = true;
    } catch {
      // Audio unavailable in restricted context
    }
  }

  _startAmbience() {
    const ctx = this.ctx;
    // Soft low-passed noise for gentle night city air
    const bufSize = ctx.sampleRate * 2;
    const buffer = ctx.createBuffer(1, bufSize, ctx.sampleRate);
    const data = buffer.getChannelData(0);
    let last = 0;
    for (let i = 0; i < bufSize; i++) {
      const white = Math.random() * 2 - 1;
      last = (last + 0.025 * white) / 1.025;
      data[i] = last * 1.4;
    }
    const noise = ctx.createBufferSource();
    noise.buffer = buffer;
    noise.loop = true;

    const filter = ctx.createBiquadFilter();
    filter.type = 'lowpass';
    filter.frequency.value = 320;

    this.ambientGain = ctx.createGain();
    this.ambientGain.gain.value = 0.14;
    noise.connect(filter);
    filter.connect(this.ambientGain);
    this.ambientGain.connect(this.master);
    noise.start();

    // Subtle warm harmonic drone (Dmaj9 shimmer) for cozy magical night
    this.magicGain = ctx.createGain();
    this.magicGain.gain.value = 0.02;
    this.magicGain.connect(this.master);

    const freqs = [293.66, 440.0, 554.37];
    freqs.forEach((f, idx) => {
      const osc = ctx.createOscillator();
      osc.type = 'sine';
      osc.frequency.value = f;
      const g = ctx.createGain();
      g.gain.value = 0.25 / (idx + 1);
      osc.connect(g);
      g.connect(this.magicGain);
      osc.start();
    });

    // Distant traffic hum
    const tOsc = ctx.createOscillator();
    tOsc.type = 'triangle';
    tOsc.frequency.value = 68;
    const tFilt = ctx.createBiquadFilter();
    tFilt.type = 'lowpass';
    tFilt.frequency.value = 135;
    this.trafficGain = ctx.createGain();
    this.trafficGain.gain.value = 0.03;
    tOsc.connect(tFilt);
    tFilt.connect(this.trafficGain);
    this.trafficGain.connect(this.master);
    tOsc.start();
  }

  setVolume(v) {
    this.volume = Math.max(0, Math.min(1, v));
    if (this.master && !this.muted) {
      this.master.gain.setTargetAtTime(this.volume, this.ctx.currentTime, 0.05);
    }
  }

  setMuted(m) {
    this.muted = !!m;
    if (this.master) {
      this.master.gain.setTargetAtTime(this.muted ? 0 : this.volume, this.ctx.currentTime, 0.05);
    }
  }

  updateSpatial(magicProximity, trafficProximity) {
    if (!this.unlocked || !this.ctx) return;
    const now = this.ctx.currentTime;
    if (this.magicGain) {
      const target = 0.015 + Math.max(0, Math.min(1, magicProximity)) * 0.065;
      this.magicGain.gain.setTargetAtTime(target, now, 0.15);
    }
    if (this.trafficGain) {
      const tTarget = 0.015 + Math.max(0, Math.min(1, trafficProximity)) * 0.04;
      this.trafficGain.gain.setTargetAtTime(tTarget, now, 0.2);
    }
  }

  playFootstep(onRibbon = false) {
    if (!this.unlocked || !this.ctx || this.muted) return;
    const now = this.ctx.currentTime;
    const osc = this.ctx.createOscillator();
    const gain = this.ctx.createGain();
    if (onRibbon) {
      osc.type = 'sine';
      const notes = [587.33, 659.25, 739.99, 880.0];
      osc.frequency.setValueAtTime(notes[Math.floor(Math.random() * notes.length)], now);
      gain.gain.setValueAtTime(0.055, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.18);
    } else {
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(145 + Math.random() * 45, now);
      osc.frequency.exponentialRampToValueAtTime(60, now + 0.065);
      gain.gain.setValueAtTime(0.045, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.07);
    }
    osc.connect(gain);
    gain.connect(this.master);
    osc.start(now);
    osc.stop(now + 0.2);
  }

  playChime(type = 'board') {
    if (!this.unlocked || !this.ctx || this.muted) return;
    const now = this.ctx.currentTime;
    const seq =
      type === 'bounce'
        ? [392.0, 523.25, 659.25, 783.99]
        : type === 'disembark'
        ? [659.25, 587.33, 440.0]
        : [440.0, 554.37, 659.25];

    seq.forEach((freq, i) => {
      const osc = this.ctx.createOscillator();
      const g = this.ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(freq, now + i * 0.075);
      g.gain.setValueAtTime(0.09, now + i * 0.075);
      g.gain.exponentialRampToValueAtTime(0.001, now + i * 0.075 + 0.36);
      osc.connect(g);
      g.connect(this.master);
      osc.start(now + i * 0.075);
      osc.stop(now + i * 0.075 + 0.38);
    });
  }
}
