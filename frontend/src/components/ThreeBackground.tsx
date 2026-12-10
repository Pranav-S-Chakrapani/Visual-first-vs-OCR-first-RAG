import { useEffect, useRef } from "react";
import * as THREE from "three";

interface ThreeBackgroundProps {
  gridHex: number;
  bgHex: string;
}

export function ThreeBackground({ gridHex, bgHex }: ThreeBackgroundProps) {
  const mountRef = useRef<HTMLDivElement>(null);
  const gridRef = useRef<THREE.GridHelper | null>(null);
  const matRef = useRef<THREE.MeshBasicMaterial | null>(null);

  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(
      60,
      window.innerWidth / window.innerHeight,
      0.1,
      1000
    );
    camera.position.set(0, 3.2, 9);

    const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    container.appendChild(renderer.domElement);

    const grid = new THREE.GridHelper(60, 40, gridHex, gridHex);
    grid.position.y = -2.5;
    (grid.material as THREE.Material).opacity = 0.35;
    (grid.material as THREE.Material).transparent = true;
    scene.add(grid);
    gridRef.current = grid;

    const wireMat = new THREE.MeshBasicMaterial({
      color: gridHex,
      wireframe: true,
      transparent: true,
      opacity: 0.45,
    });
    matRef.current = wireMat;

    const chromeMat = new THREE.MeshStandardMaterial({
      color: 0xdbeafe,
      metalness: 0.9,
      roughness: 0.15,
    });

    const light1 = new THREE.PointLight(0xffffff, 40);
    light1.position.set(6, 8, 6);
    scene.add(light1);
    scene.add(new THREE.AmbientLight(0x88ccff, 1.2));

    const ico = new THREE.Mesh(new THREE.IcosahedronGeometry(1.3, 0), wireMat);
    ico.position.set(-4.5, 1.5, -2);
    scene.add(ico);

    const pyramid = new THREE.Mesh(new THREE.ConeGeometry(1.1, 1.8, 4), wireMat);
    pyramid.position.set(4.8, 1.2, -3);
    scene.add(pyramid);

    const sphere = new THREE.Mesh(new THREE.SphereGeometry(0.75, 24, 24), chromeMat);
    sphere.position.set(0.5, 2.8, -4);
    scene.add(sphere);

    let mouseX = 0;
    let mouseY = 0;
    const onMouseMove = (e: MouseEvent) => {
      mouseX = (e.clientX / window.innerWidth - 0.5) * 2;
      mouseY = (e.clientY / window.innerHeight - 0.5) * 2;
    };
    window.addEventListener("mousemove", onMouseMove);

    const onResize = () => {
      camera.aspect = window.innerWidth / window.innerHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(window.innerWidth, window.innerHeight);
    };
    window.addEventListener("resize", onResize);

    let animId = 0;
    const animate = () => {
      animId = requestAnimationFrame(animate);
      grid.position.z = (grid.position.z + 0.025) % 1.5;

      ico.rotation.x += 0.004;
      ico.rotation.y += 0.006;
      pyramid.rotation.y -= 0.005;
      pyramid.rotation.z += 0.003;
      sphere.position.y = 2.8 + Math.sin(Date.now() * 0.0015) * 0.35;

      camera.position.x += (mouseX * 0.8 - camera.position.x) * 0.04;
      camera.position.y += (3.2 - mouseY * 0.5 - camera.position.y) * 0.04;
      camera.lookAt(0, 0, -2);

      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(animId);
      window.removeEventListener("mousemove", onMouseMove);
      window.removeEventListener("resize", onResize);
      renderer.dispose();
      if (container.contains(renderer.domElement)) {
        container.removeChild(renderer.domElement);
      }
    };
  }, []);

  useEffect(() => {
    if (matRef.current) {
      matRef.current.color.setHex(gridHex);
    }
    if (gridRef.current) {
      const mats = Array.isArray(gridRef.current.material)
        ? gridRef.current.material
        : [gridRef.current.material];
      mats.forEach((m) => {
        if ("color" in m) (m as THREE.LineBasicMaterial).color.setHex(gridHex);
      });
    }
  }, [gridHex]);

  return (
    <div
      ref={mountRef}
      style={{
        position: "fixed",
        inset: 0,
        zIndex: 0,
        backgroundColor: bgHex,
        pointerEvents: "none",
      }}
    />
  );
}
