/**
 * PlotterScene — Three.js 3D 디지털 트윈 scene.
 *
 * 좌표 변환:
 *   플로터 (mm, 좌하단 origin)  →  Three.js (m, center origin)
 *   x_three =  (x_mm / 1000) - W/2
 *   y_three =  (y_mm / 1000) - H/2
 *   z_three = -(z_mm / 1000)         // Z+ = 뒤로 = scene z 음수
 *
 * 의존성: three ^0.169
 */

import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { PLOTTER_SPEC } from './spec.js';

const MM_TO_M = 1 / 1000;
const PROFILE_T = 0.02;   // 알루미늄 프로파일 두께 (20mm)
const SHELF_T = 0.012;    // 선반 두께 (12mm)

export class PlotterScene {
  constructor(canvasEl) {
    this.canvas = canvasEl;
    this.spec = PLOTTER_SPEC;
    this.W = this.spec.frame.outer_width_mm * MM_TO_M;
    this.H = this.spec.frame.outer_height_mm * MM_TO_M;
    this.D = this.spec.frame.outer_depth_mm * MM_TO_M;

    this._initRenderer();
    this._initScene();
    this._initCamera();
    this._initControls();
    this._buildFrame();
    this._buildSections();
    this._buildHead();
    this._buildBoxes();

    this._resizeHandler = () => this._onResize();
    window.addEventListener('resize', this._resizeHandler);
    this._animate();
  }

  _initRenderer() {
    this.renderer = new THREE.WebGLRenderer({ canvas: this.canvas, antialias: true });
    this.renderer.setPixelRatio(window.devicePixelRatio);
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this._onResize();
    this.renderer.setClearColor(0x1a1d22);
  }

  _initScene() {
    this.scene = new THREE.Scene();
    // ambient + 2 directional 으로 입체감
    this.scene.add(new THREE.AmbientLight(0xffffff, 0.45));
    const key = new THREE.DirectionalLight(0xffffff, 0.7);
    key.position.set(1.5, 2.0, 1.5);
    key.castShadow = true;
    this.scene.add(key);
    const fill = new THREE.DirectionalLight(0x88aaff, 0.3);
    fill.position.set(-1.5, 1.0, -1.5);
    this.scene.add(fill);
    // grid (바닥)
    const grid = new THREE.GridHelper(2.5, 25, 0x444444, 0x2a2a2a);
    grid.position.y = -this.H / 2 - 0.05;
    this.scene.add(grid);
  }

  _initCamera() {
    const rect = this.canvas.getBoundingClientRect();
    const aspect = rect.width / rect.height || 16 / 9;
    this.camera = new THREE.PerspectiveCamera(45, aspect, 0.05, 50);
    this.camera.position.set(0.7, 0.5, 1.3);
    this.camera.lookAt(0, 0, 0);
  }

  _initControls() {
    this.controls = new OrbitControls(this.camera, this.canvas);
    this.controls.target.set(0, 0, 0);
    this.controls.enableDamping = true;
    this.controls.minDistance = 0.5;
    this.controls.maxDistance = 4;
  }

  /** 프레임 — 알루미늄 프로파일 12개 (4 corner posts + 4 top + 4 bottom). */
  _buildFrame() {
    const profileMat = new THREE.MeshStandardMaterial({
      color: 0x9aa4b0, metalness: 0.7, roughness: 0.35,
    });
    const make = (w, h, d) => new THREE.Mesh(
      new THREE.BoxGeometry(w, h, d), profileMat,
    );

    const W = this.W, H = this.H, D = this.D, t = PROFILE_T;
    const xL = -W / 2, xR = W / 2;
    const yB = -H / 2, yT = H / 2;
    const zF = D / 2,  zR = -D / 2;

    // 4 vertical corner posts (height H)
    [[xL, zF], [xR, zF], [xL, zR], [xR, zR]].forEach(([x, z]) => {
      const m = make(t, H, t);
      m.position.set(x, 0, z);
      m.castShadow = true;
      this.scene.add(m);
    });

    // top + bottom horizontal beams (along X, width W)
    [yB, yT].forEach((y) => {
      [zF, zR].forEach((z) => {
        const m = make(W + t, t, t);
        m.position.set(0, y, z);
        m.castShadow = true;
        this.scene.add(m);
      });
    });
    // top + bottom horizontal beams (along Z, depth D)
    [yB, yT].forEach((y) => {
      [xL, xR].forEach((x) => {
        const m = make(t, t, D);
        m.position.set(x, y, 0);
        m.castShadow = true;
        this.scene.add(m);
      });
    });

    // 후면 + 측면 dark panel (선반 보이게 transparent)
    const panelMat = new THREE.MeshStandardMaterial({
      color: 0x14171b, roughness: 0.9, transparent: true, opacity: 0.55, side: THREE.DoubleSide,
    });
    const back = new THREE.Mesh(new THREE.PlaneGeometry(W, H), panelMat);
    back.position.set(0, 0, zR + 0.005);
    this.scene.add(back);
  }

  /** 선반 — 두께 있는 나무판자 느낌. */
  _buildSections() {
    this.sectionMeshes = [];
    const shelfMat = new THREE.MeshStandardMaterial({
      color: 0xb8895a, roughness: 0.8, metalness: 0.0,
    });
    for (const sec of this.spec.sections) {
      const w = this.W - PROFILE_T * 2 - 0.005;
      const d = this.D - PROFILE_T * 2 - 0.005;
      const shelf = new THREE.Mesh(
        new THREE.BoxGeometry(w, SHELF_T, d),
        shelfMat,
      );
      shelf.position.y = (sec.y_mm * MM_TO_M) - this.H / 2 - SHELF_T / 2;
      shelf.castShadow = true;
      shelf.receiveShadow = true;
      this.scene.add(shelf);

      // 선반 우측 끝에 작은 라벨용 마커 (section 색)
      const tag = new THREE.Mesh(
        new THREE.BoxGeometry(0.02, 0.04, 0.04),
        new THREE.MeshStandardMaterial({ color: sec.color, emissive: sec.color, emissiveIntensity: 0.3 }),
      );
      tag.position.set(this.W / 2 - 0.03, shelf.position.y + 0.025, this.D / 2 - 0.05);
      this.scene.add(tag);

      this.sectionMeshes.push({ mesh: shelf, section: sec });
    }
  }

  /** 헤드 — body + lens + frustum cone. CoreXY gantry rail 도 표시. */
  _buildHead() {
    const headSpec = this.spec.head;
    const hw = headSpec.width_mm * MM_TO_M;
    const hh = headSpec.height_mm * MM_TO_M;
    const hd = headSpec.depth_mm * MM_TO_M;

    // 그룹으로 묶어서 setHeadPosition 한 번에 옮기게
    this.head = new THREE.Group();

    // 본체 (camera mount housing)
    const bodyMat = new THREE.MeshStandardMaterial({
      color: 0x3a4252, metalness: 0.5, roughness: 0.4,
    });
    const body = new THREE.Mesh(new THREE.BoxGeometry(hw, hh, hd * 0.7), bodyMat);
    body.castShadow = true;
    this.head.add(body);

    // lens — 원통 (정면 z+ 방향)
    const lensMat = new THREE.MeshStandardMaterial({
      color: 0x202428, metalness: 0.8, roughness: 0.2,
    });
    const lensBarrel = new THREE.Mesh(
      new THREE.CylinderGeometry(0.018, 0.022, 0.04, 16),
      lensMat,
    );
    lensBarrel.rotation.x = Math.PI / 2;
    lensBarrel.position.z = hd / 2;
    this.head.add(lensBarrel);

    // lens glass — emissive blue
    const glass = new THREE.Mesh(
      new THREE.CircleGeometry(0.015, 24),
      new THREE.MeshBasicMaterial({ color: 0x3aa2ff }),
    );
    glass.position.z = hd / 2 + 0.021;
    this.head.add(glass);

    // 카메라 frustum (좁은 wireframe pyramid)
    const frustumGeom = new THREE.ConeGeometry(0.13, 0.22, 4, 1, true);
    const frustumMat = new THREE.LineBasicMaterial({
      color: 0xff9060, transparent: true, opacity: 0.6,
    });
    const frustumEdges = new THREE.EdgesGeometry(frustumGeom);
    const frustum = new THREE.LineSegments(frustumEdges, frustumMat);
    frustum.rotation.x = Math.PI / 2;
    frustum.position.z = hd / 2 + 0.13;
    frustum.rotation.z = Math.PI / 4;  // 정사각 단면 보정
    this.head.add(frustum);

    this.scene.add(this.head);

    // 초기 위치 — section 1 위쪽
    this.setHeadPosition(this.spec.sections[0].x_mm, this.spec.sections[0].y_mm + 80, 0);
  }

  /**
   * 박스 — 모두 동일 크기(50x50x50mm), section 색상으로 구분.
   * 한 section 당 4개 가로 배치.
   */
  _buildBoxes() {
    this.boxes = [];
    const BOX_SIZE = 0.05;  // 50mm
    const boxGeom = new THREE.BoxGeometry(BOX_SIZE, BOX_SIZE, BOX_SIZE);

    for (const sec of this.spec.sections) {
      const sectionBoxes = [];
      for (let i = 0; i < 4; i++) {
        const mat = new THREE.MeshStandardMaterial({
          color: sec.color, roughness: 0.6, metalness: 0.1,
        });
        const box = new THREE.Mesh(boxGeom, mat);
        // 선반 위 4개 가로 배치 — 50mm 박스 + 15mm 간격
        const x = (i - 1.5) * 0.065;
        const y = (sec.y_mm * MM_TO_M) - this.H / 2 + BOX_SIZE / 2;
        const z = 0;
        box.position.set(x, y, z);
        box.castShadow = true;
        box.receiveShadow = true;
        this.scene.add(box);
        sectionBoxes.push({ mesh: box, baseColor: sec.color });
      }
      this.boxes.push({ section: sec, boxes: sectionBoxes });
    }
  }

  // ===== 외부 API =====

  setHeadPosition(x_mm, y_mm, z_mm) {
    const x = (x_mm * MM_TO_M) - this.W / 2;
    const y = (y_mm * MM_TO_M) - this.H / 2;
    const z = -(z_mm * MM_TO_M);
    if (this.head) this.head.position.set(x, y, z);
  }

  setSectionQty(section_id, count) {
    const entry = this.boxes.find(b => b.section.id === section_id);
    if (!entry) return;
    entry.boxes.forEach((b, i) => {
      b.mesh.visible = i < count;
    });
  }

  /** 한 박스를 expired 색상(빨강)으로 또는 원래 section 색으로. */
  setSectionBoxExpired(section_id, box_index, expired = true) {
    const entry = this.boxes.find(b => b.section.id === section_id);
    if (!entry || !entry.boxes[box_index]) return;
    const b = entry.boxes[box_index];
    b.mesh.material.color.setHex(expired ? 0xff3030 : b.baseColor);
    b.mesh.material.emissive = new THREE.Color(expired ? 0x441010 : 0x000000);
  }

  _onResize() {
    const rect = this.canvas.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) return;
    this.renderer.setSize(rect.width, rect.height, false);
    if (this.camera) {
      this.camera.aspect = rect.width / rect.height;
      this.camera.updateProjectionMatrix();
    }
  }

  _animate() {
    this._rafId = requestAnimationFrame(() => this._animate());
    this.controls?.update();
    this.renderer.render(this.scene, this.camera);
  }

  destroy() {
    cancelAnimationFrame(this._rafId);
    window.removeEventListener('resize', this._resizeHandler);
    this.controls?.dispose();
    this.renderer?.dispose();
    this.scene.traverse((obj) => {
      if (obj.geometry) obj.geometry.dispose();
      if (obj.material) {
        if (Array.isArray(obj.material)) obj.material.forEach(m => m.dispose());
        else obj.material.dispose();
      }
    });
  }
}
