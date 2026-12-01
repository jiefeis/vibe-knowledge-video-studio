import {AbsoluteFill, Audio, Easing, interpolate, Sequence, useCurrentFrame} from 'remotion';
import {theme} from '../theme';

const revealFrame = 60;
const sounds = [
  [10, new URL('../../../assets/sfx/kalimba_1.wav', import.meta.url).href],
  [25, new URL('../../../assets/sfx/kalimba_2.wav', import.meta.url).href],
  [40, new URL('../../../assets/sfx/kalimba_3.wav', import.meta.url).href],
  [revealFrame, new URL('../../../assets/sfx/glockenspiel_chime.wav', import.meta.url).href],
] as const;
const years = [2024, 2025, 2026];
const yearHeight = 60;

const curve = Array.from({length: 121}, (_, index) => {
  const z = (index - 60) / 18;
  const x = 20 + index * 9;
  const y = 420 - 340 * Math.exp(-z * z / 2);
  return `${index === 0 ? 'M' : 'L'}${x} ${y.toFixed(2)}`;
}).join(' ');

export const SmokeTest = () => {
  const frame = useCurrentFrame();
  const draw = interpolate(frame, [10, revealFrame], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const reelOffset = interpolate(frame, [4, 32], [0, -2 * yearHeight], {
    easing: Easing.out(Easing.cubic),
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill style={{
      background: `radial-gradient(ellipse at 50% 46%, ${theme.glow}, transparent 67%), ${theme.background}`,
      color: theme.paper,
      fontFamily: theme.font,
    }}>
      <div style={{position: 'absolute', top: 82, left: 104, color: theme.gold}}>
        <div style={{height: yearHeight, overflow: 'hidden', borderBottom: `1px solid ${theme.gold}`}}>
          <div style={{transform: `translateY(${reelOffset}px)`, fontSize: 50, lineHeight: `${yearHeight}px`}}>
            {years.map((year) => <div key={year}>{year}</div>)}
          </div>
        </div>
        <div style={{marginTop: 12, fontSize: 22, letterSpacing: 4}}>概率展厅</div>
      </div>

      <div style={{
        position: 'absolute', top: 90, right: 107, padding: '13px 10px 13px 14px',
        color: theme.stamp, border: `4px double ${theme.stamp}`, borderRadius: 3,
        fontSize: 31, letterSpacing: 4, transform: 'rotate(-5deg)',
      }}>文献</div>

      <svg viewBox="0 0 1120 480" width={1240} style={{
        position: 'absolute', left: '50%', top: '51%', transform: 'translate(-50%, -50%)',
      }}>
        <line x1={20} y1={420} x2={1100} y2={420} stroke={theme.gold} opacity={0.35} />
        <line x1={560} y1={85} x2={560} y2={420} stroke={theme.gold} strokeDasharray="3 9" opacity={draw * 0.4} />
        <path
          d={curve}
          fill="none"
          pathLength={1}
          stroke={theme.gold}
          strokeWidth={4}
          strokeLinecap="round"
          strokeDasharray="1 1"
          strokeDashoffset={1 - draw}
          opacity={draw > 0 ? 1 : 0}
        />
      </svg>

      <div style={{position: 'absolute', bottom: 91, left: 104, fontSize: 24, color: theme.gold, letterSpacing: 4}}>
        正态分布
      </div>
      <div style={{position: 'absolute', bottom: 83, right: 104, fontSize: 42, letterSpacing: 3}}>
        多数结果靠近中心
      </div>

      {sounds.map(([from, src]) => (
        <Sequence key={src} from={from} layout="none">
          <Audio src={src} volume={0.65} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
