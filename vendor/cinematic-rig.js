// Reusable cinematic 3D rig, studio IBL, DoF pass, cutaway/ghost, elbow callouts & clean medical materials
// Adapted from zeative/motion-educator (kit/engine/stage3d.js & body3d.js) for Three.js r161 + @janganpanikdulu.
import * as THREE from 'three';

export function createStudioEnv(renderer) {
  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color(0x0B0F1A);

  const addPanel = (w, h, color, intensity, pos, rot = [0, 0, 0]) => {
    const geo = new THREE.PlaneGeometry(w, h);
    const mat = new THREE.MeshBasicMaterial({
      color: new THREE.Color(color).multiplyScalar(intensity),
      side: THREE.DoubleSide
    });
    const m = new THREE.Mesh(geo, mat);
    m.position.set(...pos);
    m.rotation.set(...rot);
    envScene.add(m);
    return { geo, mat };
  };

  const parts = [
    addPanel(14, 14, 0xFFFBF2, 1.4, [0, 9, 0], [Math.PI / 2, 0, 0]),        // overhead softbox
    addPanel(10, 8,  0xFFF3DE, 1.3, [-7, 4.5, 6], [0, Math.PI / 4, 0]),     // warm key card
    addPanel(9,  8,  0x9CE8FA, 1.1, [7.5, 3.5, -5], [0, -Math.PI * 0.72, 0]), // cool sky rim card
    addPanel(16, 16, 0x1E293B, 0.25, [0, -5, 0], [-Math.PI / 2, 0, 0])      // dark-slate floor bounce
  ];

  const pmrem = new THREE.PMREMGenerator(renderer);
  pmrem.compileEquirectangularShader();
  const rt = pmrem.fromScene(envScene, 0.045);
  parts.forEach(p => { p.geo.dispose(); p.mat.dispose(); });
  pmrem.dispose();
  return rt.texture;
}

export function createOrbitalRig(renderer, scene, camera, {
  W = 1080,
  H = 1920,
  keyLight = null,
  coupleKeyLight = true,
  maxBlur = 0.22
} = {}) {
  const cam = {
    az: -22, el: 18, dist: 8.5,
    tx: 0, ty: 1.35, tz: 0,
    fov: 24, roll: 0, sway: 0.22,
    focus: 0, focusRange: 1.2, bgOnly: true, blur: 0
  };

  const deg = THREE.MathUtils.degToRad;
  const ghosts = [];

  // Subtle DoF pass (samples: 0 avoids ANGLE/SwiftShader MSAA+DepthTexture incomplete FBO bugs)
  let dof = null;
  function makeDof() {
    const target = new THREE.WebGLRenderTarget(W, H, {
      samples: 0,
      type: THREE.HalfFloatType,
      minFilter: THREE.LinearFilter,
      magFilter: THREE.LinearFilter
    });
    target.depthTexture = new THREE.DepthTexture(W, H);
    target.depthTexture.type = THREE.UnsignedIntType;

    const material = new THREE.ShaderMaterial({
      uniforms: {
        tColor: { value: target.texture },
        tDepth: { value: target.depthTexture },
        near: { value: camera.near },
        far: { value: camera.far },
        focus: { value: 8.0 },
        focusRange: { value: 1.2 },
        bgOnly: { value: 1.0 },
        amount: { value: 0.0 },
        aspect: { value: W / H },
        size: { value: new THREE.Vector2(W, H) }
      },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: `
        uniform sampler2D tColor;
        uniform sampler2D tDepth;
        uniform float near, far, focus, focusRange, bgOnly, amount, aspect;
        uniform vec2 size;
        varying vec2 vUv;

        float depthAt(vec2 uv){
          float z = texture2D(tDepth, uv).x * 2.0 - 1.0;
          return 2.0 * near * far / (far + near - z * (far - near));
        }
        float coc(float d){
          float delta = bgOnly > 0.5
            ? max(0.0, d - (focus + focusRange))
            : max(0.0, abs(d - focus) - focusRange);
          return clamp(delta / max(focus, 0.001), 0.0, 1.0) * amount * 0.012;
        }
        void main(){
          float c = coc(depthAt(vUv));
          float px = c * size.x;
          if (px < 0.55) {
            gl_FragColor = texture2D(tColor, vUv);
            #include <tonemapping_fragment>
            #include <colorspace_fragment>
            return;
          }
          int n = int(clamp(ceil(px * 1.5), 8.0, 20.0));
          float fn = float(n);
          vec4 acc = vec4(0.0);
          float wsum = 0.0;
          for (int i = 0; i < 20; i++) {
            if (i >= n) break;
            float fi = float(i) + 0.5;
            float r = sqrt(fi / fn);
            float a = fi * 2.39996;
            vec2 o = vec2(cos(a), sin(a) * aspect) * r * c;
            vec2 uv = clamp(vUv + o, vec2(0.001), vec2(0.999));
            float cs = coc(depthAt(uv));
            float w = smoothstep(0.0, 1.0, (cs + 0.002) / (r * c + 0.002));
            acc += min(texture2D(tColor, uv), vec4(3.0)) * w;
            wsum += w;
          }
          gl_FragColor = acc / max(wsum, 0.0001);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }
      `,
      depthTest: false,
      depthWrite: false,
      premultipliedAlpha: true,
      transparent: true
    });

    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), material);
    const post = new THREE.Scene();
    post.add(quad);
    const ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    return { target, material, post, ortho };
  }

  function applyCamera(t = 0) {
    const s = cam.sway;
    const azDeg = cam.az + s * (0.85 * Math.sin(t * 0.41) + 0.38 * Math.sin(t * 1.13 + 1.7));
    const elDeg = cam.el + s * (0.55 * Math.sin(t * 0.53 + 0.6) + 0.22 * Math.sin(t * 1.31 + 2.9));
    const az = deg(azDeg);
    const el = deg(elDeg);
    const d = cam.dist;

    camera.position.set(
      cam.tx + d * Math.cos(el) * Math.sin(az),
      cam.ty + d * Math.sin(el),
      cam.tz + d * Math.cos(el) * Math.cos(az)
    );
    const r = deg(cam.roll);
    camera.up.set(Math.sin(r), Math.cos(r), 0);
    camera.lookAt(cam.tx, cam.ty, cam.tz);

    if (Math.abs(camera.fov - cam.fov) > 0.001) {
      camera.fov = cam.fov;
      camera.updateProjectionMatrix();
    }
    camera.updateMatrixWorld(true);
    camera.matrixWorldInverse.copy(camera.matrixWorld).invert();

    if (keyLight && coupleKeyLight) {
      const off = new THREE.Vector3(0.55, 0.92, 0.65).normalize().multiplyScalar(Math.max(12, d * 2.1));
      off.applyAxisAngle(new THREE.Vector3(0, 1, 0), az * 0.45);
      keyLight.position.set(cam.tx + off.x, cam.ty + off.y, cam.tz + off.z);
      keyLight.target.position.set(cam.tx, cam.ty, cam.tz);
      keyLight.target.updateMatrixWorld();
    }
  }

  function ghost(group, keep = [], { floor = 0.10 } = {}) {
    const keepSet = new Set();
    for (const k of [].concat(keep)) {
      if (k) k.traverse((o) => keepSet.add(o));
    }
    const meshes = [];
    group.traverse((o) => {
      if (!o.isMesh || keepSet.has(o)) return;
      o.material = o.material.clone();
      meshes.push({
        o,
        opacity: o.material.opacity ?? 1,
        transparent: o.material.transparent
      });
    });
    const state = { v: 0, floor };
    ghosts.push({ state, meshes });
    return state;
  }

  function applyGhosts() {
    for (const { state, meshes } of ghosts) {
      for (const { o, opacity, transparent } of meshes) {
        const a = opacity * (1 - (1 - state.floor) * state.v);
        o.material.opacity = a;
        o.material.transparent = transparent || a < 0.995;
        o.material.depthWrite = a > 0.55;
        o.castShadow = a > 0.55 && o.userData.castShadow !== false;
      }
    }
  }

  function cutaway(group, plane = new THREE.Plane(new THREE.Vector3(0, 0, -1), 1000)) {
    renderer.localClippingEnabled = true;
    group.traverse((o) => {
      if (!o.isMesh) return;
      const m = (o.material = o.material.clone());
      m.clippingPlanes = [plane];
      m.side = THREE.DoubleSide;
      const cut = new THREE.Color(m.userData?.cut ?? m.color ?? 0x8FA3BA);
      const before = m.onBeforeCompile;
      const beforeKey = m.customProgramCacheKey?.() ?? '';
      m.onBeforeCompile = (shader, r) => {
        if (before) before.call(m, shader, r);
        shader.uniforms.cutColor = { value: cut };
        shader.fragmentShader = shader.fragmentShader
          .replace('void main() {', 'uniform vec3 cutColor;\nvoid main() {')
          .replace(
            '#include <tonemapping_fragment>',
            'if (!gl_FrontFacing) { float hatch = step(0.80, fract((gl_FragCoord.x + gl_FragCoord.y) / 14.0)); gl_FragColor = vec4(cutColor * (0.82 + 0.14 * hatch), 1.0); }\n#include <tonemapping_fragment>'
          );
      };
      m.customProgramCacheKey = () => `${beforeKey}cut-${cut.getHexString()}`;
    });
    return plane;
  }

  function render(t = 0) {
    applyCamera(t);
    applyGhosts();
    const blurAmt = Math.min(maxBlur, Math.max(0, cam.blur || 0));
    if (blurAmt > 0.01) {
      dof ??= makeDof();
      renderer.setRenderTarget(dof.target);
      renderer.clear();
      renderer.render(scene, camera);
      renderer.setRenderTarget(null);
      const u = dof.material.uniforms;
      u.near.value = camera.near;
      u.far.value = camera.far;
      u.focus.value = cam.focus > 0 ? cam.focus : cam.dist;
      u.focusRange.value = cam.focusRange ?? 1.2;
      u.bgOnly.value = cam.bgOnly === false ? 0.0 : 1.0;
      u.amount.value = blurAmt;
      renderer.clear();
      renderer.render(dof.post, dof.ortho);
    } else {
      renderer.render(scene, camera);
    }
  }

  return { cam, applyCamera, ghost, applyGhosts, cutaway, render };
}

function easeOutBack(x) {
  const c1 = 1.70158, c3 = c1 + 1;
  return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
}
function easeOutCubic(x) {
  return 1 - Math.pow(1 - x, 3);
}

// 3-point elbow leader-line pin with automatic 9:16 portrait safe-area clamping
export function placeElbowCallout(polyEl, dotEl, badgeEl, worldTarget, camera, W, H, {
  dx = 160,
  dy = -95,
  alpha = 0
} = {}) {
  if (!polyEl || !dotEl || !badgeEl) return;
  if (alpha <= 0.01) {
    badgeEl.style.opacity = '0';
    polyEl.setAttribute('opacity', '0');
    dotEl.setAttribute('opacity', '0');
    return;
  }

  const v = worldTarget.clone().project(camera);
  const px = (v.x * 0.5 + 0.5) * W;
  const py = (-v.y * 0.5 + 0.5) * H;

  const badgeW = badgeEl.offsetWidth || 240;
  const badgeH = badgeEl.offsetHeight || 52;
  const halfW = badgeW * 0.5;
  const minX = 56 + halfW;
  const maxX = W - 155 - halfW; // keep clear of Reels/TikTok/Shorts right-side icon rail
  const minY = 330 + badgeH * 0.5;
  const maxY = 1270 - badgeH * 0.5;

  const cx = Math.max(minX, Math.min(maxX, px + dx));
  const cy = Math.max(minY, Math.min(maxY, py + dy));

  const lineProg = easeOutCubic(Math.min(1, alpha * 1.35));
  const badgeProg = easeOutBack(Math.max(0, Math.min(1, (alpha - 0.18) / 0.82)));
  const badgeAlpha = Math.max(0, Math.min(1, (alpha - 0.14) / 0.68));

  const lx = px + (cx - px) * lineProg;
  const ly = py + (cy - py) * lineProg;
  const ex = px + (cx - px) * 0.52 * lineProg;

  polyEl.setAttribute('points', `${px.toFixed(1)},${py.toFixed(1)} ${ex.toFixed(1)},${ly.toFixed(1)} ${lx.toFixed(1)},${ly.toFixed(1)}`);
  polyEl.setAttribute('opacity', Math.min(1, alpha * 1.4).toFixed(2));

  dotEl.setAttribute('cx', px.toFixed(1));
  dotEl.setAttribute('cy', py.toFixed(1));
  dotEl.setAttribute('r', (7 * Math.min(1.12, easeOutBack(Math.min(1, alpha * 1.5)))).toFixed(1));
  dotEl.setAttribute('opacity', Math.min(1, alpha * 1.5).toFixed(2));

  badgeEl.style.left = `${cx.toFixed(1)}px`;
  badgeEl.style.top = `${cy.toFixed(1)}px`;
  badgeEl.style.opacity = badgeAlpha.toFixed(2);
  const sc = (0.86 + 0.14 * badgeProg).toFixed(3);
  const ty = ((1 - badgeProg) * 10).toFixed(1);
  badgeEl.style.transform = `translate(-50%, calc(-50% + ${ty}px)) scale(${sc})`;
}

let cachedFiberTex = null;
function makeMuscleFiberTex() {
  if (cachedFiberTex) return cachedFiberTex;
  const c = document.createElement('canvas');
  c.width = 256;
  c.height = 256;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#C94A4A';
  ctx.fillRect(0, 0, 256, 256);
  for (let x = 0; x < 256; x += 6) {
    const shade = (Math.sin(x * 0.45) * 14) | 0;
    ctx.fillStyle = `rgb(${205 + shade}, ${76 + (shade >> 1)}, ${76 + (shade >> 1)})`;
    ctx.fillRect(x, 0, 3, 256);
  }
  for (let y = 0; y < 256; y += 18) {
    ctx.fillStyle = 'rgba(255, 224, 218, 0.16)';
    ctx.fillRect(0, y, 256, 3);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(2, 2);
  tex.colorSpace = THREE.SRGBColorSpace;
  cachedFiberTex = tex;
  return tex;
}

export const MEDICAL_MATS = {
  epidermis: (color = 0xF3C4A4) => new THREE.MeshPhysicalMaterial({
    color, roughness: 0.48, sheen: 0.45, sheenColor: 0xFFE3D0, clearcoat: 0.08, side: THREE.DoubleSide
  }),
  dermis: (color = 0xF2A79E) => new THREE.MeshPhysicalMaterial({
    color, roughness: 0.44, clearcoat: 0.25, side: THREE.DoubleSide
  }),
  subcutis: (color = 0xFAD78A) => new THREE.MeshPhysicalMaterial({
    color, roughness: 0.40, clearcoat: 0.35, side: THREE.DoubleSide
  }),
  artery: (color = 0xEF473A, emissive = 0x7A120A, emInt = 0.22) => new THREE.MeshPhysicalMaterial({
    color, roughness: 0.28, clearcoat: 0.72, clearcoatRoughness: 0.18, emissive, emissiveIntensity: emInt
  }),
  vein: (color = 0x261A66) => new THREE.MeshPhysicalMaterial({
    color, roughness: 0.30, clearcoat: 0.65
  }),
  nerve: (color = 0x0EA5E9, emissive = 0x0EA5E9, emInt = 0.55) => new THREE.MeshPhysicalMaterial({
    color, roughness: 0.25, sheen: 0.5, emissive, emissiveIntensity: emInt
  }),
  muscle: (color = 0xD95C5C) => new THREE.MeshPhysicalMaterial({
    color, map: makeMuscleFiberTex(), roughness: 0.38, clearcoat: 0.45, sheen: 0.42, sheenColor: 0xFFB0A6
  }),
  iceGlass: (color = 0x7DD3FC) => new THREE.MeshPhysicalMaterial({
    color, roughness: 0.08, metalness: 0.02, clearcoat: 1.0, transparent: true, opacity: 0.84
  }),
  warmWater: (color = 0x34D399) => new THREE.MeshPhysicalMaterial({
    color, roughness: 0.12, metalness: 0.0, clearcoat: 0.9, transparent: true, opacity: 0.78
  })
};
