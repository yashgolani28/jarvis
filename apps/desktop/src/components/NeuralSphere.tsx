import React, { useRef, useMemo } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { Points, PointMaterial, Sphere, Float } from '@react-three/drei';
import { EffectComposer, Bloom, ChromaticAberration, Noise } from '@react-three/postprocessing';
import * as THREE from 'three';

interface NeuralSphereProps {
  status: string;
}

// Custom Constants for JARVIS Aesthetic
const COLORS = {
  PRIMARY: '#00f2ff', // Cyan
  SECONDARY: '#0066ff', // Deep Blue
  ACCENT: '#ff8800',    // Amber for alerts (Thinking)
  CORE_INNER: '#ffffff',
  // CORE_OUTER: '#0033ff',
};

const vertexShader = `
  uniform float uTime;
  uniform float uNoiseIntensity;
  attribute float aSpeed;
  attribute vec3 aOriginalPosition;
  varying float vDist;

  void main() {
    vec3 pos = aOriginalPosition;
    
    float dist = length(pos);
    vDist = dist;
    
    float noiseScale = uNoiseIntensity * (dist * 0.5);
    
    pos.x += sin(uTime * 2.0 + pos.x * 2.0) * noiseScale;
    pos.y += cos(uTime * 1.8 + pos.y * 2.0) * noiseScale;
    pos.z += sin(uTime * 2.2 + pos.z * 2.0) * noiseScale;
    
    vec4 mvPosition = modelViewMatrix * vec4(pos, 1.0);
    gl_Position = projectionMatrix * mvPosition;
    gl_PointSize = 4.0 * (1.0 / -mvPosition.z);
  }
`;

const fragmentShader = `
  uniform vec3 uColor;
  varying float vDist;

  void main() {
    float strength = distance(gl_PointCoord, vec2(0.5));
    strength = 1.0 - strength;
    strength = pow(strength, 3.0);
    
    vec3 color = uColor;
    gl_FragColor = vec4(color, strength * 0.8);
  }
`;

const NeuralInner: React.FC<NeuralSphereProps> = ({ status }) => {
  const meshRef = useRef<THREE.Group>(null);
  const shaderRef = useRef<THREE.ShaderMaterial>(null);
  const currentValues = useRef({
    noiseIntensity: 0.05,
    rotationSpeed: 0.2,
    color: new THREE.Color(COLORS.PRIMARY)
  });

  // Generate Static Attributes for Shader
  const [particles, originalPositions] = useMemo(() => {
    const count = 50000; // Even denser cloud!
    const positions = new Float32Array(count * 3);
    const original = new Float32Array(count * 3);

    for (let i = 0; i < count; i++) {
      const theta = Math.random() * Math.PI * 2;
      const phi = Math.acos(2 * Math.random() - 1);
      const asymmetry = 1.0 + Math.sin(theta * 3) * 0.15 + Math.cos(phi * 2) * 0.05;
      const r = (1.2 + Math.random() * 0.6) * asymmetry;

      positions[i * 3] = r * Math.sin(phi) * Math.cos(theta);
      positions[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta);
      positions[i * 3 + 2] = r * Math.cos(phi);

      original[i * 3] = positions[i * 3];
      original[i * 3 + 1] = positions[i * 3 + 1];
      original[i * 3 + 2] = positions[i * 3 + 2];
    }
    return [positions, original];
  }, []);

  const uniforms = useMemo(() => ({
    uTime: { value: 0 },
    uNoiseIntensity: { value: 0.05 },
    uColor: { value: new THREE.Color(COLORS.PRIMARY) }
  }), []);

  useFrame((state) => {
    const t = state.clock.getElapsedTime();
    if (!meshRef.current || !shaderRef.current) return;

    // --- Status Parameters (Targets) ---
    let targetNoise = 0.05;
    let targetRotation = 0.2;
    let targetColor = COLORS.PRIMARY;

    switch (status) {
      case 'LISTENING':
        targetNoise = 0.25;
        targetRotation = 0.8;
        break;
      case 'THINKING':
        targetNoise = 0.12;
        targetRotation = 2.5;
        targetColor = COLORS.ACCENT;
        break;
      case 'SPEAKING':
        targetNoise = 0.4;
        targetRotation = 0.4;
        break;
      default: // IDLE
        targetNoise = 0.06;
        targetRotation = 0.25;
    }

    // --- Smooth Lerping ---
    const lerpFactor = 0.05;
    currentValues.current.noiseIntensity = THREE.MathUtils.lerp(
      currentValues.current.noiseIntensity,
      targetNoise,
      lerpFactor
    );
    currentValues.current.rotationSpeed = THREE.MathUtils.lerp(
      currentValues.current.rotationSpeed,
      targetRotation,
      lerpFactor
    );
    currentValues.current.color.lerp(new THREE.Color(targetColor), lerpFactor);

    // --- Update Shader Uniforms ---
    shaderRef.current.uniforms.uTime.value = t;
    shaderRef.current.uniforms.uNoiseIntensity.value = currentValues.current.noiseIntensity;
    shaderRef.current.uniforms.uColor.value.copy(currentValues.current.color);

    // --- Overall Rotation ---
    meshRef.current.rotation.y += currentValues.current.rotationSpeed * 0.01;
    meshRef.current.rotation.z += currentValues.current.rotationSpeed * 0.005;
  });

  return (
    <group ref={meshRef}>
      {/* 1. Shader-Based Particle Cloud */}
      <points>
        <bufferGeometry>
          <bufferAttribute
            attach="attributes-position"
            count={originalPositions.length / 3}
            array={originalPositions}
            itemSize={3}
          />
          <bufferAttribute
            attach="attributes-aOriginalPosition"
            count={originalPositions.length / 3}
            array={originalPositions}
            itemSize={3}
          />
        </bufferGeometry>
        <shaderMaterial
          ref={shaderRef}
          uniforms={uniforms}
          vertexShader={vertexShader}
          fragmentShader={fragmentShader}
          transparent
          blending={THREE.AdditiveBlending}
          depthWrite={false}
        />
      </points>
    </group>
  );
};


const NeuralSphere: React.FC<NeuralSphereProps> = ({ status }) => {
  return (
    <div style={{
      width: '100%',
      height: '100%',
      background: '#000',
      overflow: 'hidden',
      position: 'relative'
    }}>
      <Canvas camera={{ position: [0, 0, 6], fov: 45 }}>
        <color attach="background" args={['#000']} />

        <Float speed={1.5} rotationIntensity={0.2} floatIntensity={0.3}>
          <NeuralInner status={status} />
        </Float>

        <EffectComposer disableNormalPass>
          <Bloom
            luminanceThreshold={0.05}
            mipmapBlur
            intensity={2.5}
            radius={0.4}
          />
          <ChromaticAberration
            offset={new THREE.Vector2(0.0015, 0.0015)}
          />
          <Noise opacity={0.03} />
        </EffectComposer>
      </Canvas>

      {/* Subtle Digital Vignette */}
      <div style={{
        position: 'absolute',
        top: 0,
        left: 0,
        width: '100%',
        height: '100%',
        pointerEvents: 'none',
        boxShadow: 'inset 0 0 100px rgba(0, 100, 255, 0.1)',
        background: 'radial-gradient(circle at center, transparent 0%, rgba(0,0,0,0.6) 100%)'
      }} />
    </div>
  );
};

export default NeuralSphere;