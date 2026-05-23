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
    this._onResize();
    this.renderer.setClearColor(0x202428);
  }

  _initScene() {
    this.scene = new THREE.Scene();
    // 조명
    this.scene.add(new THREE.AmbientLight(0xffffff, 0.6));
    const dir = new THREE.DirectionalLight(0xffffff, 0.8);
    dir.position.set(1, 2, 1.5);
    this.scene.add(dir);
    // grid (바닥)
    const grid = new THREE.GridHelper(2, 20, 0x444444, 0x303030);
    grid.position.y = -this.H / 2 - 0.01;
    this.scene.add(grid);
  }

  _initCamera() {
    const rect = this.canvas.getBoundingClientRect();
    const aspect = rect.width / rect.height || 16 / 9;
    this.camera = new THREE.PerspectiveCamera(45, aspect, 0.05, 50);
    this.camera.position.set(0.6, 0.4, 1.2);
    this.camera.lookAt(0, 0, 0);
  }

  _initControls() {
    this.controls = new OrbitControls(this.camera, this.canvas);
    this.controls.target.set(0, 0, 0);
    this.controls.enableDamping = true;
    this.controls.minDistance = 0.5;
    this.controls.maxDistance = 4;
  }

  /** 프레임 (wireframe box). */
  _buildFrame() {
    const geom = new THREE.BoxGeometry(this.W, this.H, this.D);
    const edges = new THREE.EdgesGeometry(geom);
    const mat = new THREE.LineBasicMaterial({ color: 0xa0a8b0, linewidth: 2 });
    const frame = new THREE.LineSegments(edges, mat);
    this.scene.add(frame);
    this.frameMesh = frame;
  }

  /** 선반 — sections의 y_mm 위치마다 가로 plane. */
  _buildSections() {
    this.sectionMeshes = [];
    for (const sec of this.spec.sections) {
      const planeGeom = new THREE.PlaneGeometry(this.W - 0.02, this.D - 0.02);
      const planeMat = new THREE.MeshStandardMaterial({
        color: 0xc8a878,
        side: THREE.DoubleSide,
        transparent: true,
        opacity: 0.6,
      });
      const plane = new THREE.Mesh(planeGeom, planeMat);
      plane.rotation.x = -Math.PI / 2;
      plane.position.y = (sec.y_mm * MM_TO_M) - this.H / 2;
      this.scene.add(plane);
      this.sectionMeshes.push({ mesh: plane, section: sec });
    }
  }

  /** 헤드 — 카메라 마운트. */
  _buildHead() {
    const h = this.spec.head;
    const headGeom = new THREE.BoxGeometry(h.width_mm * MM_TO_M, h.height_mm * MM_TO_M, h.depth_mm * MM_TO_M);
    const headMat = new THREE.MeshStandardMaterial({ color: 0x6a8bff, metalness: 0.3, roughness: 0.4 });
    this.head = new THREE.Mesh(headGeom, headMat);
    // 초기 위치: section 1 중심 + 약간 위
    this.setHeadPosition(this.spec.sections[0].x_mm, this.spec.sections[0].y_mm + 100, 0);
    this.scene.add(this.head);

    // 카메라 frustum (간단한 cone)
    const coneGeom = new THREE.ConeGeometry(0.15, 0.2, 12, 1, true);
    const coneMat = new THREE.MeshBasicMaterial({
      color: 0xff8060,
      wireframe: true,
      transparent: true,
      opacity: 0.5,
    });
    this.frustum = new THREE.Mesh(coneGeom, coneMat);
    this.frustum.rotation.x = Math.PI / 2;
    this.frustum.position.z = this.D / 2 + 0.08;  // 헤드 정면 쪽
    this.head.add(this.frustum);
  }

  /** 박스 4개 — qty 변화 반영. 시작값은 section별 normal qty 4. */
  _buildBoxes() {
    this.boxes = [];
    const boxGeom = new THREE.BoxGeometry(0.05, 0.05, 0.05);
    for (const sec of this.spec.sections) {
      const sectionBoxes = [];
      for (let i = 0; i < 4; i++) {
        const mat = new THREE.MeshStandardMaterial({ color: 0xe0e0e0, roughness: 0.7 });
        const box = new THREE.Mesh(boxGeom, mat);
        // section 위에 4개 가로 배치
        const x = ((i - 1.5) * 0.07);  // 좌우로 -1.5, -0.5, 0.5, 1.5
        const y = (sec.y_mm * MM_TO_M) - this.H / 2 + 0.03;
        const z = 0;
        box.position.set(x, y, z);
        this.scene.add(box);
        sectionBoxes.push({ mesh: box, qty: 1, sku: sec.demo_label });
      }
      this.boxes.push({ section: sec, boxes: sectionBoxes });
    }
  }

  /** 외부 호출 — 헤드 좌표 갱신 (mm 단위 플로터 좌표). */
  setHeadPosition(x_mm, y_mm, z_mm) {
    const x = (x_mm * MM_TO_M) - this.W / 2;
    const y = (y_mm * MM_TO_M) - this.H / 2;
    const z = -(z_mm * MM_TO_M);
    if (this.head) this.head.position.set(x, y, z);
  }

  /** 외부 호출 — section의 박스 qty 갱신. count=0이면 모두 숨김. */
  setSectionQty(section_id, count) {
    const entry = this.boxes.find(b => b.section.id === section_id);
    if (!entry) return;
    entry.boxes.forEach((b, i) => {
      b.mesh.visible = i < count;
    });
  }

  /** 외부 호출 — section의 한 박스를 expired 색상으로 마크. */
  setSectionBoxExpired(section_id, box_index, expired = true) {
    const entry = this.boxes.find(b => b.section.id === section_id);
    if (!entry || !entry.boxes[box_index]) return;
    entry.boxes[box_index].mesh.material.color.setHex(expired ? 0xff5050 : 0xe0e0e0);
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
    // dispose geometries
    this.scene.traverse((obj) => {
      if (obj.geometry) obj.geometry.dispose();
      if (obj.material) {
        if (Array.isArray(obj.material)) obj.material.forEach(m => m.dispose());
        else obj.material.dispose();
      }
    });
  }
}
