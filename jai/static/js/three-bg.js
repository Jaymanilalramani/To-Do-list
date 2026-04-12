import * as THREE from 'https://unpkg.com/three@0.128.0/build/three.module.js';

// --- Setup Scene, Camera, Renderer ---
const scene = new THREE.Scene();
scene.background = null; // transparent
scene.fog = new THREE.FogExp2(0x000000, 0.002);

const camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.1, 1000);
camera.position.set(0, 4, 12);
camera.lookAt(0, 0, 0);

const renderer = new THREE.WebGLRenderer({ alpha: true });
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setClearColor(0x000000, 0);
document.getElementById('bg-canvas').appendChild(renderer.domElement);

// --- Lighting ---
const ambientLight = new THREE.AmbientLight(0x404060);
scene.add(ambientLight);
const pointLight = new THREE.PointLight(0xff88aa, 1, 30);
pointLight.position.set(2, 3, 4);
scene.add(pointLight);
const backLight = new THREE.PointLight(0x88aaff, 0.5);
backLight.position.set(-2, 1, -5);
scene.add(backLight);

// --- Main Object: Torus Knot with glowing material ---
const geometry = new THREE.TorusKnotGeometry(1.2, 0.35, 200, 32, 3, 4);
const material = new THREE.MeshStandardMaterial({
    color: 0x6a4eff,
    emissive: 0x220066,
    roughness: 0.3,
    metalness: 0.8,
    emissiveIntensity: 0.8
});
const knot = new THREE.Mesh(geometry, material);
scene.add(knot);

// --- Particle System (stars) ---
const starGeometry = new THREE.BufferGeometry();
const starCount = 2000;
const starPositions = new Float32Array(starCount * 3);
for (let i = 0; i < starCount; i++) {
    starPositions[i*3] = (Math.random() - 0.5) * 200;
    starPositions[i*3+1] = (Math.random() - 0.5) * 100;
    starPositions[i*3+2] = (Math.random() - 0.5) * 80 - 40;
}
starGeometry.setAttribute('position', new THREE.BufferAttribute(starPositions, 3));
const starMaterial = new THREE.PointsMaterial({ color: 0xffffff, size: 0.15, transparent: true, opacity: 0.6 });
const stars = new THREE.Points(starGeometry, starMaterial);
scene.add(stars);

// --- Floating particles around the knot ---
const particleCount = 800;
const particleGeo = new THREE.BufferGeometry();
const particlePos = [];
for (let i = 0; i < particleCount; i++) {
    particlePos.push((Math.random() - 0.5) * 4);
    particlePos.push((Math.random() - 0.5) * 4);
    particlePos.push((Math.random() - 0.5) * 4);
}
particleGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(particlePos), 3));
const particleMat = new THREE.PointsMaterial({ color: 0xffaa88, size: 0.05, transparent: true });
const particles = new THREE.Points(particleGeo, particleMat);
scene.add(particles);

// --- Mouse interaction (camera rotation) ---
let mouseX = 0, mouseY = 0;
document.addEventListener('mousemove', (event) => {
    mouseX = (event.clientX / window.innerWidth) * 2 - 1;
    mouseY = (event.clientY / window.innerHeight) * 2 - 1;
});

// --- Animation Loop ---
let time = 0;
function animate() {
    requestAnimationFrame(animate);
    time += 0.008;
    
    // Rotate knot and stars
    knot.rotation.x = time * 0.5;
    knot.rotation.y = time * 0.8;
    stars.rotation.y = time * 0.05;
    stars.rotation.x = time * 0.03;
    particles.rotation.y = time * 0.2;
    particles.rotation.x = time * 0.1;
    
    // Gentle camera follow (subtle parallax)
    camera.position.x += (mouseX * 1.2 - camera.position.x) * 0.05;
    camera.position.y += (-mouseY * 1.0 - camera.position.y) * 0.05;
    camera.lookAt(0, 0, 0);
    
    renderer.render(scene, camera);
}
animate();

// --- Resize handler ---
window.addEventListener('resize', onWindowResize, false);
function onWindowResize() {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
}