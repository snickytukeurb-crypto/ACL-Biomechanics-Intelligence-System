// การเคลื่อนไหวจำลองของการลงสู่พื้น และการคำนวณชุดเดียวกับแพ็กเกจ acl/
// ไม่มีค่าน้ำหนักหรือเกณฑ์เขียนตายตัวในไฟล์นี้ ทุกค่ารับมาจาก acl/risk.py ผ่าน config
// tests/test_theory.py รันไฟล์นี้ด้วย node แล้วเทียบกับ Session ของ Python ทุกเฟรม
(function (root) {
  "use strict";
  const DEG = 180 / Math.PI;
  const THIGH = 0.43, SHANK = 0.41;          // เมตร
  const FPS = 60, DURATION = 1.6;
  const DROP = 0.3, G = 9.81;                // ปล่อยตัวจากความสูง 30 ซม.
  const CONTACT = Math.sqrt((2 * DROP) / G); // วินาทีที่เท้าแตะพื้น
  const ANKLE_Y = 0.09;

  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const norm = (a) => Math.sqrt(dot(a, a));
  const ease = (x) => (1 - Math.cos(Math.PI * Math.min(1, Math.max(0, x)))) / 2;

  // ---- รูปทรงขา: ความยาวกระดูกคงที่ เข่าหมุนรอบแกนสะโพก-ข้อเท้าได้ด้วยมุม inward
  function leg(theta, inward, lift, medial, x) {
    const t = theta / DEG, phi = inward / DEG;
    const d = Math.sqrt(THIGH ** 2 + SHANK ** 2 - 2 * THIGH * SHANK * Math.cos(t));
    const along = (d * d + THIGH ** 2 - SHANK ** 2) / (2 * d);
    const out = Math.sqrt(Math.max(0, THIGH ** 2 - along ** 2));
    const lean = 0.2 * Math.min(1, (180 - theta) / 90);
    const up = [0, Math.cos(lean), -Math.sin(lean)];
    const front = [0, Math.sin(lean), Math.cos(lean)];
    const ankle = [x, ANKLE_Y + lift, 0];
    const hip = [0, 1, 2].map((i) => ankle[i] + up[i] * d);
    const knee = [0, 1, 2].map(
      (i) => hip[i] - up[i] * along + out * (Math.cos(phi) * front[i] + (i === 0 ? medial * Math.sin(phi) : 0))
    );
    return { hip, knee, ankle };
  }

  // ---- สูตรเดียวกับ acl/biomech.py
  function kneeAngle(p) {
    const thigh = sub(p.hip, p.knee), shank = sub(p.ankle, p.knee);
    const c = dot(thigh, shank) / (norm(thigh) * norm(shank));
    return Math.acos(Math.max(-1, Math.min(1, c))) * DEG;
  }
  function valgusParts(p) {
    const ax = p.ankle[0] - p.hip[0], ay = p.ankle[1] - p.hip[1];
    const kx = p.knee[0] - p.hip[0], ky = p.knee[1] - p.hip[1];
    const span = Math.hypot(ax, ay);
    const offset = Math.abs(ax * ky - ay * kx) / span;
    return { span, offset, gamma: Math.atan2(offset, span) * DEG };
  }

  // ---- สูตรเดียวกับ acl/risk.py
  function score(theta, gamma, omega, alpha, cfg) {
    const clamp = (v) => Math.min(1, Math.max(0, v));
    const f = [
      clamp((cfg.thetaRef - theta) / cfg.thetaRef), clamp(gamma / cfg.valgusRef),
      clamp(Math.abs(omega) / cfg.omegaRef), clamp(Math.abs(alpha) / cfg.alphaRef),
    ];
    return { f, risk: 100 * f.reduce((s, v, i) => s + v * cfg.weights[i], 0) };
  }

  function smoother(size) {
    const values = [];
    return (v) => {
      values.push(v);
      if (values.length > size) values.shift();
      return values.reduce((a, b) => a + b, 0) / values.length;
    };
  }

  // params: depth = มุมข้อเข่าที่งอลึกสุด, inward = เข่าบิดเข้าใน (องศา), absorb = เวลาที่ใช้ยุบตัว (วินาที)
  function simulate(params, cfg) {
    const dt = 1 / FPS, frames = [];
    const smoothTheta = smoother(cfg.window), smoothOmega = smoother(cfg.window);
    let previousTheta = null, previousOmega = null;
    for (let i = 0; i < Math.round(DURATION * FPS); i++) {
      const t = i * dt;
      const lift = Math.max(0, DROP - 0.5 * G * t * t);
      const flex = t < CONTACT ? 0
        : t < CONTACT + params.absorb ? ease((t - CONTACT) / params.absorb)
        : 1 - 0.92 * ease((t - CONTACT - params.absorb - 0.08) / 0.62);
      const angle = 166 + (params.depth - 166) * flex;
      const main = leg(angle, params.inward * flex, lift, -1, 0.13);
      const other = leg(angle, params.inward * flex * 0.2, lift, 1, -0.13);

      const theta = smoothTheta(kneeAngle(main));
      const v = valgusParts(main);
      let omega = 0, alpha = 0;
      if (previousTheta !== null) {
        omega = smoothOmega((theta - previousTheta) / dt);
        if (previousOmega !== null) alpha = (omega - previousOmega) / dt;
        previousOmega = omega;
      }
      previousTheta = theta;
      const s = score(theta, v.gamma, omega, alpha, cfg);
      frames.push({ t, main, other, raw: kneeAngle(main), theta, ...v, omega, alpha, f: s.f, risk: s.risk });
    }
    let critical = 0;
    frames.forEach((f, i) => { if (f.theta < frames[critical].theta) critical = i; });
    return { frames, critical, dt, contact: CONTACT };
  }

  root.ACLModel = { simulate, kneeAngle, valgusParts, score, leg, FPS, sub, dot, norm };
})(typeof window === "undefined" ? globalThis : window);
