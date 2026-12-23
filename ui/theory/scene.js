// ฉากสามมิติของหน้าหลักการคำนวณ ตัวเลขทุกตัวมาจาก ACLModel ฉากนี้มีหน้าที่แค่วาด
(function () {
  "use strict";
  const CFG = window.ACL_CONFIG, TX = CFG.text, M = window.ACLModel;
  const $ = (id) => document.getElementById(id);
  const V = (a) => new THREE.Vector3(a[0], a[1], a[2]);
  const n = (v, d = 1) => (Object.is(+v.toFixed(d), -0) ? 0 : v).toFixed(d).replace("-", "−");
  const frac = (a, b) => `<span class="frac"><span>${a}</span><span>${b}</span></span>`;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;

  const state = { step: 0, index: 0, playing: false, params: { depth: 88, inward: 28, absorb: 0.24 } };
  let sim = M.simulate(state.params, CFG);
  state.index = sim.critical;

  const levelOf = (r) => (r < CFG.bands[0] ? "Low" : r < CFG.bands[1] ? "Moderate" : "High");

  // ================================================================ ฉาก
  let renderer = null;
  try {
    renderer = new THREE.WebGLRenderer({ canvas: $("view"), antialias: true, alpha: true, preserveDrawingBuffer: true });
  } catch (error) {
    $("fallback").textContent = TX.no_webgl;
    $("fallback").hidden = false;
    $("reset").hidden = $("hint").hidden = true;
  }
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, 1, 0.05, 30);
  let controls = null, update3d = () => {}, aim = () => {};

  if (renderer) {
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.15;
    controls = new THREE.OrbitControls(camera, $("view"));
    controls.enableDamping = true;
    controls.enablePan = false;
    controls.enableZoom = false; // ล้อเมาส์ต้องเลื่อนหน้าเว็บ ไม่ใช่ถูกฉากดักไว้
    controls.maxPolarAngle = Math.PI * 0.55;
    controls.addEventListener("start", () => { flight = null; });

    scene.add(new THREE.HemisphereLight(0xdcefff, 0x16365c, 1.5));
    const key = new THREE.DirectionalLight(0xffffff, 2.4); key.position.set(2, 3, 3); scene.add(key);
    const rim = new THREE.DirectionalLight(0x7cc8ff, 2.6); rim.position.set(-3, 2, -3); scene.add(rim);
    const grid = new THREE.GridHelper(2.4, 12, 0x8fbde6, 0x4f84b8);
    grid.material.transparent = true; grid.material.opacity = 0.35; scene.add(grid);

    const bone = new THREE.MeshStandardMaterial({ color: 0xf1ede2, roughness: 0.55 });
    const faded = new THREE.MeshStandardMaterial({ color: 0xbcd3ea, roughness: 0.7, transparent: true, opacity: 0.3, depthWrite: false });
    const flesh = new THREE.MeshPhysicalMaterial({ color: 0x9fd0f7, transparent: true, opacity: 0.13, roughness: 0.4, depthWrite: false });
    const cartilage = new THREE.MeshStandardMaterial({ color: 0x9cc7e6, roughness: 0.35 });
    const acl = new THREE.MeshStandardMaterial({ color: 0xff6b6b, emissive: 0xff6b6b, emissiveIntensity: 0.9, roughness: 0.5, toneMapped: false });
    const joint = new THREE.MeshBasicMaterial({ color: 0xffd84d, transparent: true, depthTest: false, depthWrite: false, toneMapped: false });
    const ink = (color, opacity = 1) => new THREE.MeshBasicMaterial({ color, transparent: true, toneMapped: false, opacity, side: THREE.DoubleSide, depthTest: false, depthWrite: false });
    const mesh = (g, m, parent) => { const x = new THREE.Mesh(g, m); parent.add(x); return x; };
    const profile = (pairs, len) => new THREE.LatheGeometry(
      new THREE.CatmullRomCurve3(pairs.map(([r, y]) => new THREE.Vector3(r, y * len, 0))).getPoints(48).map((p) => new THREE.Vector2(Math.max(0.0005, p.x), p.y)), 28);

    // กระดูกแต่ละท่อนสร้างตามแกน +y จาก 0 (ปลายล่าง) ถึงความยาวจริง แล้วค่อยหันไปตามข้อต่อ
    function makeLeg(material, solid) {
      const g = new THREE.Group(); scene.add(g);
      const thigh = new THREE.Group(), shank = new THREE.Group(), foot = new THREE.Group();
      g.add(thigh, shank, foot);
      const T = 0.43, S = 0.41;
      mesh(profile([[0, 0.02], [0.026, 0.03], [0.031, 0.07], [0.019, 0.17], [0.0135, 0.35], [0.0135, 0.62], [0.017, 0.84], [0.021, 0.92], [0.012, 0.97], [0, 0.98]], T), material, thigh);
      for (const s of [-1, 1]) {
        const c = mesh(new THREE.SphereGeometry(0.024, 24, 18), material, thigh);
        c.position.set(s * 0.021, 0.018, -0.006); c.scale.set(0.82, 1, 1.25);
      }
      mesh(new THREE.SphereGeometry(0.024, 24, 18), material, thigh).position.set(0, T, 0);
      const neck = mesh(new THREE.CylinderGeometry(0.012, 0.016, 0.055, 16), material, thigh);
      neck.position.set(0, T - 0.022, 0);
      mesh(profile([[0, 0], [0.016, 0.005], [0.018, 0.04], [0.0115, 0.13], [0.0115, 0.4], [0.016, 0.72], [0.027, 0.88], [0.037, 0.935], [0.036, 0.955], [0, 0.958]], S), material, shank);
      const fibula = mesh(profile([[0, 0], [0.009, 0.01], [0.006, 0.1], [0.005, 0.5], [0.006, 0.82], [0.01, 0.87], [0, 0.89]], S), material, shank);
      fibula.position.set(solid ? 0.03 : -0.03, 0, -0.012);
      const patella = mesh(new THREE.SphereGeometry(0.02, 20, 16), material, g); patella.scale.set(1, 1.15, 0.55);
      const heel = mesh(new THREE.SphereGeometry(0.026, 20, 16), material, foot); heel.position.set(0, -0.045, -0.035); heel.scale.set(0.85, 0.85, 1.25);
      const mid = mesh(new THREE.CapsuleGeometry(0.021, 0.1, 6, 16), material, foot); mid.position.set(0, -0.055, 0.055); mid.rotation.x = 1.72; mid.scale.set(1.4, 1, 0.75);
      const toes = mesh(new THREE.CapsuleGeometry(0.015, 0.03, 6, 16), material, foot); toes.position.set(0, -0.073, 0.145); toes.rotation.x = 1.6; toes.scale.set(2.3, 1, 0.8);
      let skin = null, ligament = null; const menisci = [];
      if (solid) {
        skin = [
          mesh(profile([[0.052, 0], [0.056, 0.12], [0.07, 0.5], [0.082, 0.85], [0.078, 1]], T), flesh, thigh),
          mesh(profile([[0.033, 0], [0.036, 0.15], [0.054, 0.62], [0.054, 0.85], [0.052, 1]], S), flesh, shank),
        ];
        for (const s of [-1, 1]) { // หมอนรองข้อเข่า
          const m = mesh(new THREE.TorusGeometry(0.014, 0.005, 10, 24), cartilage, shank);
          m.rotation.x = Math.PI / 2; m.position.set(s * 0.017, S * 0.962, 0); menisci.push(m);
        }
        ligament = mesh(new THREE.CylinderGeometry(0.0085, 0.0085, 1, 14), acl, g);
      }
      return { g, thigh, shank, foot, patella, skin, ligament, menisci };
    }
    const main = makeLeg(bone, true), other = makeLeg(faded, false);
    const pelvis = new THREE.Group(); scene.add(pelvis);
    const iliac = mesh(new THREE.TorusGeometry(0.078, 0.02, 14, 40, Math.PI), faded, pelvis); iliac.position.y = 0.03; iliac.rotation.x = -0.35; iliac.scale.set(1.15, 0.95, 1.3);
    mesh(new THREE.CapsuleGeometry(0.02, 0.17, 6, 18), faded, pelvis).rotation.z = Math.PI / 2;
    for (let i = 0; i < 7; i++) {
      const v = mesh(new THREE.CylinderGeometry(0.021, 0.023, 0.024, 18), faded, pelvis);
      v.position.set(0, 0.075 + i * 0.034, -0.03 + 0.012 * Math.sin(i * 0.7));
    }

    const up = new THREE.Vector3(0, 1, 0);
    const between = (object, from, to) => object.quaternion.setFromUnitVectors(up, to.clone().sub(from).normalize());
    // หันกระดูกให้แกนยาวตรงตามข้อต่อ และให้ด้านหน้ากระดูกหันไปทางที่เข่าชี้
    function orient(group, from, to, forward) {
      const y = to.clone().sub(from).normalize();
      const x = new THREE.Vector3().crossVectors(y, forward).normalize();
      const z = new THREE.Vector3().crossVectors(x, y);
      const e = [x, y, z], m = group.matrix.elements;
      const q = new THREE.Quaternion();
      const t = e[0].x + e[1].y + e[2].z; // เมทริกซ์หมุน -> ควอเทอร์เนียน
      if (t > 0) { const s = 2 * Math.sqrt(t + 1); q.set((e[1].z - e[2].y) / s, (e[2].x - e[0].z) / s, (e[0].y - e[1].x) / s, s / 4); }
      else { q.setFromUnitVectors(up, y); }
      group.position.copy(from); group.quaternion.copy(q.normalize());
    }
    function placeLeg(L, p) {
      const hip = V(p.hip), knee = V(p.knee), ankle = V(p.ankle);
      const mid = hip.clone().add(ankle).multiplyScalar(0.5);
      const forward = knee.clone().sub(mid); forward.z += 0.02; forward.normalize();
      orient(L.thigh, knee, hip, forward);
      orient(L.shank, ankle, knee, forward);
      L.foot.position.copy(ankle);
      L.patella.position.copy(knee).addScaledVector(forward, 0.041).add(new THREE.Vector3(0, 0.008, 0));
      L.patella.quaternion.copy(L.thigh.quaternion);
      if (L.ligament) {
        // ACL เกาะจากด้านหลังของปลายกระดูกต้นขา ไปด้านหน้าของหัวกระดูกหน้าแข้ง
        const a = new THREE.Vector3(0.007, 0.012, -0.02).applyQuaternion(L.thigh.quaternion).add(knee);
        const b = new THREE.Vector3(-0.004, 0.41 * 0.958, 0.017).applyQuaternion(L.shank.quaternion).add(ankle);
        L.ligament.position.copy(a).add(b).multiplyScalar(0.5);
        L.ligament.scale.set(1, a.distanceTo(b), 1);
        between(L.ligament, a, b);
      }
    }

    // ---- สัญลักษณ์อธิบายสูตร
    const joints = [0, 1, 2].map(() => { const s = mesh(new THREE.SphereGeometry(0.0135, 20, 16), joint, scene); s.renderOrder = 6; return s; });
    const rod = (color, r = 0.0045, opacity = 1) => { const m = mesh(new THREE.CylinderGeometry(r, r, 1, 10), ink(color, opacity), scene); m.renderOrder = 5; return m; };
    const setRod = (m, a, b) => { m.position.copy(a).add(b).multiplyScalar(0.5); m.scale.y = Math.max(1e-4, a.distanceTo(b)); between(m, a, b); };
    const cone = (color) => { const m = mesh(new THREE.ConeGeometry(0.013, 0.036, 16), ink(color), scene); m.renderOrder = 5; return m; };
    const arrows = [0, 1].map(() => ({ rod: rod(0xffd84d), cone: cone(0xffd84d) }));
    function setArrow(a, from, to) {
      const dir = to.clone().sub(from).normalize(), tip = to.clone().addScaledVector(dir, -0.018);
      setRod(a.rod, from, tip.clone().addScaledVector(dir, -0.016)); a.cone.position.copy(tip); between(a.cone, from, to);
    }
    const sector = mesh(new THREE.BufferGeometry(), ink(0xffd84d, 0.5), scene); sector.renderOrder = 4;
    function setSector(center, a, b, r) {
      const u = a.clone().sub(center).normalize(), w = b.clone().sub(center).normalize();
      const total = u.angleTo(w), axis = new THREE.Vector3().crossVectors(u, w).normalize(), points = [];
      for (let i = 0; i < 40; i++) {
        for (const k of [null, i, i + 1]) {
          const p = k === null ? center : u.clone().applyAxisAngle(axis, (total * k) / 40).multiplyScalar(r).add(center);
          points.push(p.x, p.y, p.z);
        }
      }
      sector.geometry.dispose();
      sector.geometry = new THREE.BufferGeometry();
      sector.geometry.setAttribute("position", new THREE.Float32BufferAttribute(points, 3));
      return u.clone().applyAxisAngle(axis, total / 2).multiplyScalar(r * 1.35).add(center);
    }
    const PLANE_Z = -0.42;
    const plane = mesh(new THREE.PlaneGeometry(0.72, 1.16), ink(0xbfe0ff, 0.12), scene); plane.position.set(0.05, 0.6, PLANE_Z); plane.material.depthTest = true;
    const shadow = [rod(0xeaf4ff, 0.004), rod(0xeaf4ff, 0.004)], axisRod = rod(0x2fa8e0, 0.0045), offsetRod = rod(0xffd84d, 0.0065);
    const drops = [0, 1, 2].map(() => rod(0xeaf4ff, 0.0014, 0.55));
    const flatJoints = [0, 1, 2].map(() => { const s = mesh(new THREE.SphereGeometry(0.011, 16, 12), ink(0xeaf4ff), scene); s.renderOrder = 6; return s; });
    const ghosts = [0, 1, 2, 3].map((i) => [rod(0xffd84d, 0.004, 0.62 - i * 0.14), rod(0xffd84d, 0.004, 0.62 - i * 0.14)]);

    const labelPool = [];
    function setLabels(list) {
      while (labelPool.length < list.length) labelPool.push($("labels").appendChild(document.createElement("span")));
      const rect = $("stage").getBoundingClientRect();
      labelPool.forEach((el, i) => {
        const item = list[i];
        el.style.display = item ? "" : "none";
        if (!item) return;
        el.textContent = item.text; el.className = item.mark ? "mark" : "";
        const p = item.at.clone().project(camera);
        let x = ((p.x + 1) / 2) * rect.width + (item.dx || 14), y = ((1 - p.y) / 2) * rect.height - 12 + (item.dy || 0);
        x = Math.max(6, Math.min(rect.width - el.offsetWidth - 6, x));
        y = Math.max(6, Math.min(rect.height - 66, y));
        el.style.transform = `translate(${x}px,${y}px)`;
      });
    }

    const show = (list, on) => list.forEach((m) => { m.visible = on; });
    update3d = () => {
      const f = sim.frames[state.index], s = state.step;
      placeLeg(main, f.main); placeLeg(other, f.other);
      const H = V(f.main.hip), K = V(f.main.knee), A = V(f.main.ankle), OH = V(f.other.hip);
      pelvis.position.copy(H).add(OH).multiplyScalar(0.5).add(new THREE.Vector3(0, 0.035, 0));
      [H, K, A].forEach((p, i) => joints[i].position.copy(p));
      const color = CFG.levels[levelOf(f.risk)];
      acl.color.set(color); acl.emissive.set(color);
      // ขั้นสุดท้ายทำกระดูกให้โปร่งแบบภาพเอกซเรย์ ไม่งั้นมองไม่เห็นเอ็นที่อยู่กลางข้อ
      show(main.skin, s !== 5);
      show([other.g, pelvis, ...main.menisci], s !== 5);
      show(joints, s !== 5);
      if (bone.transparent !== (s === 5)) { bone.transparent = s === 5; bone.opacity = s === 5 ? 0.38 : 1; bone.depthWrite = s !== 5; bone.needsUpdate = true; }
      show(arrows.flatMap((a) => [a.rod, a.cone]), s === 1);
      sector.visible = s === 1;
      show([plane, axisRod, offsetRod, ...shadow, ...drops, ...flatJoints], s === 2);
      ghosts.forEach((g) => show(g, s === 3 || s === 4));
      let labels = [];
      if (s === 0) {
        const xyz = (p) => `(${p.map((v) => n(v, 2)).join(", ")})`;
        labels = [[H, TX.hip, f.main.hip], [K, TX.knee, f.main.knee], [A, TX.ankle, f.main.ankle]].map(([at, name, p]) => ({ at, text: `${name} ${xyz(p)}`, dx: 18 }));
      } else if (s === 1) {
        setArrow(arrows[0], K, H); setArrow(arrows[1], K, A);
        const at = setSector(K, H, A, 0.1);
        labels = [{ at, text: `θ = ${n(f.raw)}°`, mark: true, dx: -46 }, { at: K.clone().lerp(H, 0.62), text: TX.thigh_vector }, { at: K.clone().lerp(A, 0.62), text: TX.shank_vector }];
      } else if (s === 2) {
        const flat = (p) => new THREE.Vector3(p.x, p.y, PLANE_Z);
        const h = flat(H), k = flat(K), a = flat(A);
        const ax = a.clone().sub(h), foot = h.clone().addScaledVector(ax, k.clone().sub(h).dot(ax) / ax.lengthSq());
        setRod(shadow[0], h, k); setRod(shadow[1], k, a); setRod(axisRod, h, a); setRod(offsetRod, foot, k);
        [[H, h], [K, k], [A, a]].forEach(([p, q], i) => { setRod(drops[i], p, q); flatJoints[i].position.copy(q); });
        labels = [{ at: foot.clone().lerp(k, 0.5), text: `${TX.offset} ${n(f.offset * 100)} ${TX.cm}`, mark: true, dx: -20, dy: 26 }, { at: h.clone().lerp(a, 0.12), text: `${TX.span} ${n(f.span * 100)} ${TX.cm}`, dx: 16 }];
      } else if (s === 3 || s === 4) {
        ghosts.forEach((g, i) => {
          const past = sim.frames[state.index - (i + 1) * 2];
          const visible = !!past; show(g, visible);
          if (visible) { setRod(g[0], V(past.main.hip), V(past.main.knee)); setRod(g[1], V(past.main.knee), V(past.main.ankle)); }
        });
        labels = [{ at: K, mark: true, dx: 34, text: s === 3 ? `ω = ${n(f.omega, 0)}°/s` : `α = ${n(f.alpha, 0)}°/s²` }];
      } else {
        labels = [{ at: K, mark: true, dx: 74, dy: -40, text: `ACL  R = ${n(f.risk)}` }];
      }
      setLabels(labels);
    };

    // ---- มุมกล้องของแต่ละขั้น [ตำแหน่ง, จุดที่มอง]
    const views = [
      [[1.3, 0.85, 1.75], [0.12, 0.47, 0.05]], [[2.15, 0.55, 0.42], [0.08, 0.45, 0.06]],
      [[0.5, 0.62, 2.0], [0.07, 0.45, 0]], [[2.1, 0.62, 0.65], [0.08, 0.47, 0.05]],
      [[2.1, 0.62, 0.65], [0.08, 0.47, 0.05]], [[0.44, 0.07, 0.3], null],
    ];
    let flight = null;
    aim = (instant) => {
      const [eye, look] = views[state.step], f = sim.frames[state.index];
      const target = look ? new THREE.Vector3(...look) : V(f.main.knee);
      const position = look ? new THREE.Vector3(...eye) : target.clone().add(new THREE.Vector3(...eye));
      // จอแคบต้องถอยกล้อง ไม่งั้นขาล้นขอบ
      if (look && camera.aspect < 1.15) position.sub(target).multiplyScalar(1.15 / camera.aspect).add(target);
      if (instant || reduced) { camera.position.copy(position); controls.target.copy(target); flight = null; }
      else flight = { t: 0, p0: camera.position.clone(), q0: controls.target.clone(), p1: position, q1: target };
    };
    const resize = () => {
      const r = $("stage").getBoundingClientRect();
      if (!r.width) return;
      renderer.setSize(r.width, r.height, false); camera.aspect = r.width / r.height; camera.updateProjectionMatrix(); aim(true);
    };
    new ResizeObserver(resize).observe($("stage")); resize();
    renderer.setAnimationLoop((now) => {
      const dt = Math.min(0.05, (now - (renderer.last || now)) / 1000); renderer.last = now;
      if (flight) {
        flight.t = Math.min(1, flight.t + dt / 0.7);
        const e = 1 - Math.pow(1 - flight.t, 3);
        camera.position.lerpVectors(flight.p0, flight.p1, e); controls.target.lerpVectors(flight.q0, flight.q1, e);
        if (flight.t === 1) flight = null;
      } else if (state.step === 5) { // กล้องระยะใกล้ต้องตามเข่าไปด้วยตอนเล่น
        const move = V(sim.frames[state.index].main.knee).sub(controls.target);
        controls.target.add(move); camera.position.add(move);
      }
      controls.update(); update3d(); renderer.render(scene, camera);
    });
  }

  // ================================================================ คำอธิบายและสูตร
  const T = `<i>θ</i>`, G = `<i>γ</i>`, W = `<i>ω</i>`, AL = `<i>α</i>`;
  const line = (html, sub) => `<div class="${sub ? "sub" : ""}">${html}</div>`;
  function formula(f, prev) {
    const s = state.step, dt = n(sim.dt, 4);
    if (s === 0) return [
      ["hip", "H"], ["knee", "K"], ["ankle", "A"]].map(([k, l]) => line(`<i>${l}</i> = (${f.main[k].map((v) => n(v, 3)).join(", ")}) ${TX.m}`)).join("");
    if (s === 1) {
      const u = M.sub(f.main.hip, f.main.knee), v = M.sub(f.main.ankle, f.main.knee);
      return line(`${T} = arccos ${frac("<i>u</i> · <i>v</i>", "|<i>u</i>| |<i>v</i>|")}`) +
        line(`= arccos ${frac(n(M.dot(u, v), 4), `${n(M.norm(u), 2)} × ${n(M.norm(v), 2)}`)}`, 1);
    }
    if (s === 2) return line(`${G} = arctan ${frac(TX.offset, TX.span)}`) + line(`= arctan ${frac(n(f.offset * 100, 1), n(f.span * 100, 1))}`, 1);
    if (s === 3) return line(`${W} = ${frac(`${T}<sub>t</sub> − ${T}<sub>t−1</sub>`, "Δt")}`) + (prev ? line(`= ${frac(`${n(f.theta, 2)} − ${n(prev.theta, 2)}`, dt)} = ${n((f.theta - prev.theta) / sim.dt, 0)}`, 1) : "");
    if (s === 4) return line(`${AL} = ${frac(`${W}<sub>t</sub> − ${W}<sub>t−1</sub>`, "Δt")}`) + (prev ? line(`= ${frac(`${n(f.omega, 1)} − (${n(prev.omega, 1)})`, dt)}`, 1) : "");
    const w = CFG.weights.map((x) => x.toFixed(2));
    return line(`<i>R</i> = 100 × (${w[0]}<i>f</i><sub>θ</sub> + ${w[1]}<i>f</i><sub>γ</sub>`) + line(`&emsp;&emsp;+ ${w[2]}<i>f</i><sub>ω</sub> + ${w[3]}<i>f</i><sub>α</sub>)`);
  }
  function renderNotes() {
    const f = sim.frames[state.index], s = state.step;
    $("formula").innerHTML = formula(f, sim.frames[state.index - 1]);
    const out = [
      ["", ""], [`${n(f.raw)}°`, TX.note_theta], [`${n(f.gamma)}°`, TX.note_gamma],
      [`${n(f.omega, 0)}°/s`, `${TX.averaged} ${f.omega < -1 ? TX.bending : f.omega > 1 ? TX.straightening : TX.still}`],
      [`${n(f.alpha, 0)}°/s²`, TX.note_alpha], [n(f.risk), TX["level_" + levelOf(f.risk)]],
    ][s];
    $("result").innerHTML = out[0] ? `${out[0]}<small>${out[1]}</small>` : "";
    $("result").style.color = s === 5 ? CFG.levels[levelOf(f.risk)] : "";
    $("parts").hidden = s !== 5;
    if (s === 5) $("parts").innerHTML = ["θ", "γ", "ω", "α"].map((name, i) => {
      const max = 100 * CFG.weights[i];
      return `<span>${name}</span><div class="rail" style="width:${(100 * CFG.weights[i]) / Math.max(...CFG.weights)}%"><i style="width:${100 * f.f[i]}%"></i></div><span>${n(max * f.f[i])} / ${max.toFixed(0)}</span>`;
    }).join("");
    $("clock").textContent = `${n(f.t, 2)} ${TX.sec}`;
  }

  // ================================================================ กราฟตามเวลา (ลากเพื่อเลื่อนเวลา)
  const series = [["theta", "θ", "°"], ["theta", "θ", "°"], ["gamma", "γ", "°"], ["omega", "ω", "°/s"], ["alpha", "α", "°/s²"], ["risk", "R", ""]];
  const PAD = { l: 58, r: 12, t: 24, b: 22 };
  function drawChart() {
    const c = $("chart"), r = c.getBoundingClientRect(), k = Math.min(devicePixelRatio, 2);
    if (!r.width) return;
    if (c.width !== Math.round(r.width * k)) { c.width = Math.round(r.width * k); c.height = Math.round(r.height * k); }
    const g = c.getContext("2d"); g.setTransform(k, 0, 0, k, 0, 0); g.clearRect(0, 0, r.width, r.height);
    const [key, symbol, unit] = series[state.step], data = sim.frames.map((f) => f[key]);
    let lo = Math.min(...data), hi = Math.max(...data);
    if (key === "risk") { lo = 0; hi = 100; } else if (key === "gamma") { lo = 0; hi = Math.max(hi, 5); } else if (key !== "theta") { lo = Math.min(lo, 0); hi = Math.max(hi, 0); }
    const pad = key === "risk" || key === "gamma" ? 0 : (hi - lo) * 0.06; lo -= pad; hi += pad * 1;
    const X = (i) => PAD.l + (i / (data.length - 1)) * (r.width - PAD.l - PAD.r);
    const Y = (v) => r.height - PAD.b - ((v - lo) / (hi - lo || 1)) * (r.height - PAD.t - PAD.b);
    g.font = "13px Anuphan, sans-serif"; g.fillStyle = "#A9C4DF"; g.textBaseline = "middle"; g.lineWidth = 1;
    g.textAlign = "left"; g.fillText(`${symbol}${unit ? ` (${unit})` : ""}  ${TX.chart_hint}`, PAD.l, 10);
    const rule = (v, color, dash) => { g.strokeStyle = color; g.setLineDash(dash); g.beginPath(); g.moveTo(PAD.l, Y(v)); g.lineTo(r.width - PAD.r, Y(v)); g.stroke(); g.setLineDash([]); };
    g.textAlign = "right";
    const ticks = key === "risk" ? [0, CFG.bands[0], CFG.bands[1], 100] : lo < 0 && hi > 0 ? [Math.min(...data), 0, Math.max(...data)] : [Math.min(...data), Math.max(...data)];
    let lastY = null;
    [...new Set(ticks)].forEach((v) => {
      rule(v, key === "risk" && v === CFG.bands[0] ? CFG.levels.Moderate : key === "risk" && v === CFG.bands[1] ? CFG.levels.High : "#2A5384", key === "risk" && v > 0 && v < 100 ? [5, 4] : []);
      if (lastY === null || Math.abs(Y(v) - lastY) > 13) { g.fillText(n(v, 0), PAD.l - 8, Y(v)); lastY = Y(v); }
    });
    const mark = (i, text, align) => { g.strokeStyle = "#5F8FC0"; g.setLineDash([2, 3]); g.beginPath(); g.moveTo(X(i), PAD.t); g.lineTo(X(i), r.height - PAD.b); g.stroke(); g.setLineDash([]); g.textAlign = align; g.fillText(text, X(i), r.height - 8); };
    mark(Math.round(sim.contact * M.FPS), TX.contact, "center"); mark(sim.critical, TX.critical, "left");
    g.strokeStyle = "#EAF4FF"; g.lineWidth = 2; g.lineJoin = "round"; g.beginPath();
    data.forEach((v, i) => (i ? g.lineTo(X(i), Y(v)) : g.moveTo(X(i), Y(v)))); g.stroke();
    g.strokeStyle = "#FFD84D"; g.lineWidth = 1.5; g.beginPath(); g.moveTo(X(state.index), PAD.t); g.lineTo(X(state.index), r.height - PAD.b); g.stroke();
    g.fillStyle = "#FFD84D"; g.beginPath(); g.arc(X(state.index), Y(data[state.index]), 5, 0, 7); g.fill();
    c.setAttribute("aria-valuemax", data.length - 1); c.setAttribute("aria-valuenow", state.index);
    c.setAttribute("aria-valuetext", `${n(sim.frames[state.index].t, 2)} ${TX.sec}, ${symbol} ${n(data[state.index])} ${unit}`);
  }
  const refresh = () => { renderNotes(); drawChart(); };

  // ================================================================ การควบคุม
  let clock = 0, lastTick = 0;
  function setPlaying(on) {
    state.playing = on; $("play").textContent = on ? TX.pause : TX.play;
    if (on) { if (state.index >= sim.frames.length - 1) state.index = 0; clock = state.index * sim.dt; lastTick = performance.now(); requestAnimationFrame(tick); }
  }
  function tick(now) {
    if (!state.playing) return;
    clock += ((now - lastTick) / 1000) * 0.35; lastTick = now; // เล่นช้าลงเกือบสามเท่า ของจริงเร็วเกินตามทัน
    state.index = Math.min(sim.frames.length - 1, Math.floor(clock / sim.dt)); refresh();
    if (state.index === sim.frames.length - 1) setPlaying(false); else requestAnimationFrame(tick);
  }
  const seek = (i) => { setPlaying(false); state.index = Math.max(0, Math.min(sim.frames.length - 1, i)); refresh(); };
  function setStep(i) {
    state.step = i;
    [...$("steps").children].forEach((b, j) => (j === i ? b.setAttribute("aria-current", "step") : b.removeAttribute("aria-current")));
    $("title").textContent = TX.steps[i].title; $("body").textContent = TX.steps[i].body;
    // ω และ α เป็นศูนย์ที่จุดต่ำสุดพอดี จึงพาไปจังหวะที่เห็นค่าชัดแทน
    if (!state.playing) {
      const biggest = (key) => sim.frames.reduce((b, f, j) => (Math.abs(f[key]) > Math.abs(sim.frames[b][key]) ? j : b), 0);
      state.index = i === 3 ? biggest("omega") : i === 4 ? biggest("alpha") : sim.critical;
    }
    refresh(); aim(false);
  }
  TX.steps.forEach((s, i) => {
    const b = document.createElement("button"); b.type = "button"; b.textContent = `${i + 1}. ${s.tab}`; b.onclick = () => setStep(i); $("steps").append(b);
  });
  [["depth", 60, 150, 1, (v) => `${v}°`], ["inward", 0, 70, 1, (v) => `${v}°`], ["absorb", 0.1, 0.5, 0.01, (v) => `${(+v).toFixed(2)} ${TX.sec}`]].forEach(([key, min, max, step, fmt]) => {
    const label = document.createElement("label"), value = document.createElement("b"), input = document.createElement("input");
    Object.assign(input, { type: "range", min, max, step, value: state.params[key], id: "p-" + key });
    value.textContent = fmt(state.params[key]); label.append(value, TX["p_" + key], input); $("controls").append(label);
    input.oninput = () => {
      const atCritical = state.index === sim.critical;
      state.params[key] = +input.value; value.textContent = fmt(input.value); sim = M.simulate(state.params, CFG);
      if (atCritical && !state.playing) state.index = sim.critical; // ให้เห็นผลที่จุดวิกฤตทันทีที่ลาก
      refresh();
    };
  });
  $("play").onclick = () => setPlaying(!state.playing);
  $("critical").textContent = TX.go_critical; $("critical").onclick = () => seek(sim.critical);
  $("reset").textContent = TX.reset; $("reset").onclick = () => aim(false);
  $("hint").textContent = TX.hint; $("view").setAttribute("aria-label", TX.view_label); $("chart").setAttribute("aria-label", TX.chart_label);
  const chart = $("chart");
  const drag = (e) => { const r = chart.getBoundingClientRect(); seek(Math.round(((e.clientX - r.left - PAD.l) / (r.width - PAD.l - PAD.r)) * (sim.frames.length - 1))); };
  chart.onpointerdown = (e) => { chart.setPointerCapture(e.pointerId); drag(e); };
  chart.onpointermove = (e) => { if (chart.hasPointerCapture(e.pointerId)) drag(e); };
  chart.onkeydown = (e) => { const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (d) { e.preventDefault(); seek(state.index + d); } };
  new ResizeObserver(drawChart).observe(chart);
  document.fonts.ready.then(drawChart);
  window.ACLScene = { state, setStep, seek, scene, camera, get controls() { return controls; }, get sim() { return sim; }, renderer };
  setPlaying(false); setStep(0); aim(true);
})();
