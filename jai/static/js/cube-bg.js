// Rotating cube + particle field used as a page background on the auth pages.
import * as THREE from 'https://unpkg.com/three@0.128.0/build/three.module.js';

const scene = new THREE.Scene();
scene.background = null;

const camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 1000);
camera.position.z = 5;

const renderer = new THREE.WebGLRenderer({ alpha: true });
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setClearColor(0x000000, 0);
document.body.appendChild(renderer.domElement);
renderer.domElement.style.position = 'fixed';
renderer.domElement.style.top = '0';
renderer.domElement.style.left = '0';
renderer.domElement.style.zIndex = '-1';

const geometry = new THREE.BoxGeometry(1.8, 1.8, 1.8);
const material = new THREE.MeshStandardMaterial({ color: 0x6a4eff, emissive: 0x220066, transparent: true, opacity: 0.7 });
const wireframeMat = new THREE.MeshBasicMaterial({ color: 0xa855f7, wireframe: true });
const cube = new THREE.Mesh(geometry, material);
const wireframeCube = new THREE.Mesh(geometry, wireframeMat);
scene.add(cube);
scene.add(wireframeCube);

const particleCount = 800;
const particlesGeometry = new THREE.BufferGeometry();
const positions = new Float32Array(particleCount * 3);
for (let i = 0; i < particleCount; i++) {
    positions[i * 3] = (Math.random() - 0.5) * 12;
    positions[i * 3 + 1] = (Math.random() - 0.5) * 8;
    positions[i * 3 + 2] = (Math.random() - 0.5) * 10 - 5;
}
particlesGeometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
const particlesMaterial = new THREE.PointsMaterial({ color: 0x88aaff, size: 0.05 });
const particles = new THREE.Points(particlesGeometry, particlesMaterial);
scene.add(particles);

scene.add(new THREE.AmbientLight(0x404060));
const pointLight = new THREE.PointLight(0xffaa88, 1);
pointLight.position.set(2, 3, 4);
scene.add(pointLight);
const backLight = new THREE.PointLight(0x88aaff, 0.5);
backLight.position.set(-2, 1, -3);
scene.add(backLight);

let time = 0;
function animate() {
    requestAnimationFrame(animate);
    time += 0.01;
    cube.rotation.x = time * 0.5;
    cube.rotation.y = time * 0.8;
    wireframeCube.rotation.x = time * 0.5;
    wireframeCube.rotation.y = time * 0.8;
    particles.rotation.y = time * 0.1;
    particles.rotation.x = time * 0.05;
    renderer.render(scene, camera);
}
animate();

window.addEventListener('resize', () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
});
