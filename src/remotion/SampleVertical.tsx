import React from 'react';
import {AbsoluteFill, Sequence, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';

export type Scene =
  | {id: string; type: 'title'; durationInFrames: number; lines: string[]; accentIndex?: number; sub?: string}
  | {id: string; type: 'list'; durationInFrames: number; items: string[]; sub?: string}
  | {id: string; type: 'stats'; durationInFrames: number; items: {value: string; label: string}[]; sub?: string}
  | {id: string; type: 'close'; durationInFrames: number; title: string; sub?: string};

const INK = '#FFFFFF';
const MUTED = 'rgba(255,255,255,0.72)';
const ACCENT = '#22D3EE';
const DISPLAY = "'Lato Black', 'Lato', 'DejaVu Sans', sans-serif";
const BODY = "'Lato', 'DejaVu Sans', sans-serif";

/** Vertical safe area: platform UI covers the top 10% and the bottom 20%. */
const SAFE_TOP = 192;
const SAFE_BOTTOM = 1536;

/** A line of text that springs in and drifts up. */
const Punch: React.FC<{
  children: React.ReactNode;
  delay: number;
  size: number;
  color?: string;
  weight?: number;
  family?: string;
  letterSpacing?: number;
  lineHeight?: number;
}> = ({children, delay, size, color = INK, weight = 900, family = DISPLAY, letterSpacing = -0.02, lineHeight = 1.05}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const springProgress = spring({frame: frame - delay, fps, config: {damping: 200, mass: 0.6, stiffness: 120}});
  const opacity = interpolate(frame - delay, [0, 6], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const y = interpolate(springProgress, [0, 1], [40, 0]);
  const scale = interpolate(springProgress, [0, 1], [0.94, 1]);
  return (
    <div
      style={{
        opacity,
        transform: `translateY(${y}px) scale(${scale})`,
        fontFamily: family,
        fontWeight: weight,
        fontSize: size,
        lineHeight,
        letterSpacing: `${letterSpacing}em`,
        color,
        textAlign: 'center',
      }}
    >
      {children}
    </div>
  );
};

const Caption: React.FC<{children: React.ReactNode; delay: number}> = ({children, delay}) => {
  const frame = useCurrentFrame();
  const opacity = interpolate(frame - delay, [0, 10], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <div
      style={{
        opacity,
        fontFamily: BODY,
        fontWeight: 700,
        fontSize: 40,
        color: MUTED,
        textAlign: 'center',
        marginTop: 40,
      }}
    >
      {children}
    </div>
  );
};

const TitleScene: React.FC<{scene: Extract<Scene, {type: 'title'}>}> = ({scene}) => (
  <AbsoluteFill
    style={{
      justifyContent: 'center',
      alignItems: 'center',
      paddingTop: SAFE_TOP,
      paddingBottom: 1920 - SAFE_BOTTOM,
    }}
  >
    {scene.lines.map((line, i) => (
      <Punch
        key={line}
        delay={i * 8}
        size={104}
        color={scene.accentIndex === i ? ACCENT : INK}
        letterSpacing={-0.03}
      >
        {line}
      </Punch>
    ))}
    {scene.sub ? <Caption delay={scene.lines.length * 8 + 4}>{scene.sub}</Caption> : null}
  </AbsoluteFill>
);

/**
 * Stages scroll past one at a time. Only the active stage plus its neighbours
 * are visible, so the list reads as a conveyor rather than a wall of text.
 */
const ListScene: React.FC<{scene: Extract<Scene, {type: 'list'}>}> = ({scene}) => {
  const frame = useCurrentFrame();
  // useVideoConfig() reports the composition duration, not the scene's.
  const perItem = Math.max(1, Math.floor((scene.durationInFrames - 24) / scene.items.length));
  const active = Math.min(scene.items.length - 1, Math.floor(frame / perItem));
  const rowHeight = 150;
  const centre = (SAFE_TOP + SAFE_BOTTOM) / 2;
  const offset = centre - active * rowHeight - rowHeight / 2;

  return (
    <AbsoluteFill
      style={{
        flexDirection: 'column',
        justifyContent: 'center',
        alignItems: 'center',
        overflow: 'hidden',
      }}
    >
      <div style={{position: 'absolute', transform: `translateY(${offset}px)`, width: '100%'}}>
        {scene.items.map((item, i) => {
          const distance = Math.abs(i - active);
          const opacity = distance === 0 ? 1 : distance === 1 ? 0.45 : 0;
          const scale = distance === 0 ? 1 : 0.86;
          const isActive = i === active;
          return (
            <div
              key={item}
              style={{
                height: rowHeight,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                opacity,
                transform: `scale(${scale})`,
              }}
            >
              <span
                style={{
                  fontFamily: DISPLAY,
                  fontWeight: 900,
                  fontSize: isActive ? 92 : 76,
                  letterSpacing: '-0.02em',
                  color: isActive ? ACCENT : INK,
                  borderBottom: isActive ? '6px solid rgba(34,211,238,0.55)' : 'none',
                  paddingBottom: 8,
                }}
              >
                {String(i + 1).padStart(2, '0')} &nbsp;{item}
              </span>
            </div>
          );
        })}
      </div>
      {scene.sub ? (
        <div
          style={{
            position: 'absolute',
            bottom: SAFE_BOTTOM - 960 + 120,
            width: '100%',
            textAlign: 'center',
            fontFamily: BODY,
            fontWeight: 700,
            fontSize: 38,
            color: MUTED,
          }}
        >
          {scene.sub}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

const StatsScene: React.FC<{scene: Extract<Scene, {type: 'stats'}>}> = ({scene}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return (
    <AbsoluteFill
      style={{
        flexDirection: 'column',
        justifyContent: 'center',
        alignItems: 'center',
        paddingTop: SAFE_TOP,
        paddingBottom: 1920 - SAFE_BOTTOM,
        gap: 28,
      }}
    >
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: '1fr 1fr',
          gap: 28,
          width: 900,
        }}
      >
        {scene.items.map((item, i) => {
          const delay = i * 7;
          const progress = spring({frame: frame - delay, fps, config: {damping: 200, mass: 0.5, stiffness: 130}});
          const opacity = interpolate(frame - delay, [0, 6], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
          return (
            <div
              key={item.label}
              style={{
                opacity,
                transform: `scale(${interpolate(progress, [0, 1], [0.9, 1])})`,
                background: 'rgba(255,255,255,0.07)',
                border: '2px solid rgba(255,255,255,0.16)',
                borderRadius: 28,
                padding: '46px 20px',
                textAlign: 'center',
              }}
            >
              <div
                style={{
                  fontFamily: DISPLAY,
                  fontWeight: 900,
                  fontSize: 60,
                  color: INK,
                  letterSpacing: '-0.02em',
                }}
              >
                {item.value}
              </div>
              <div
                style={{
                  fontFamily: BODY,
                  fontWeight: 700,
                  fontSize: 26,
                  letterSpacing: '0.16em',
                  color: ACCENT,
                  marginTop: 14,
                }}
              >
                {item.label}
              </div>
            </div>
          );
        })}
      </div>
      {scene.sub ? <Caption delay={scene.items.length * 7 + 4}>{scene.sub}</Caption> : null}
    </AbsoluteFill>
  );
};

const CloseScene: React.FC<{scene: Extract<Scene, {type: 'close'}>}> = ({scene}) => {
  const frame = useCurrentFrame();
  const scale = interpolate(frame, [0, 30], [0.9, 1], {extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill
      style={{
        flexDirection: 'column',
        justifyContent: 'center',
        alignItems: 'center',
        paddingTop: SAFE_TOP,
        paddingBottom: 1920 - SAFE_BOTTOM,
      }}
    >
      <Punch delay={0} size={112} letterSpacing={-0.03}>
        {scene.title}
      </Punch>
      {scene.sub ? <Caption delay={12}>{scene.sub}</Caption> : null}
      <div
        style={{
          position: 'absolute',
          bottom: 220,
          width: 260,
          height: 6,
          borderRadius: 3,
          background: ACCENT,
          transform: `scaleX(${interpolate(frame, [0, 20], [0, 1], {extrapolateRight: 'clamp'})})`,
        }}
      />
    </AbsoluteFill>
  );
};

const SceneRenderer: React.FC<{scene: Scene}> = ({scene}) => {
  switch (scene.type) {
    case 'title':
      return <TitleScene scene={scene} />;
    case 'list':
      return <ListScene scene={scene} />;
    case 'stats':
      return <StatsScene scene={scene} />;
    case 'close':
      return <CloseScene scene={scene} />;
  }
};

export const SampleVertical: React.FC<{scenes: Scene[]}> = ({scenes}) => {
  let from = 0;
  return (
    <AbsoluteFill style={{backgroundColor: 'transparent'}}>
      {scenes.map((scene) => {
        const seq = (
          <Sequence key={scene.id} from={from} durationInFrames={scene.durationInFrames}>
            <SceneRenderer scene={scene} />
          </Sequence>
        );
        from += scene.durationInFrames;
        return seq;
      })}
    </AbsoluteFill>
  );
};
