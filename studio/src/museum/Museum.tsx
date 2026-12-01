import {useId} from 'react';
import {AbsoluteFill, random, staticFile, useCurrentFrame} from 'remotion';
import {theme} from '../theme';
import {progress} from './motion';

const latin = 'Georgia, "Times New Roman", serif';
const mono = 'Consolas, monospace';
const dust = Array.from({length: 65}, (_, i) => ({
  x: 78 + random(`dust-x-${i}`) * 1764,
  y: 170 + random(`dust-y-${i}`) * 629,
  r: 0.7 + random(`dust-r-${i}`) * 1.3,
  phase: random(`dust-phase-${i}`) * Math.PI * 2,
}));

export const MuseumBackdrop = () => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{background: `radial-gradient(ellipse at 50% 44%, #392f22 0%, #28241e 29%, #191917 53%, ${theme.background} 86%)`}}>
      <AbsoluteFill style={{background: 'linear-gradient(118deg, transparent 17%, #eed4a007 33%, transparent 48%)'}} />
      <svg width="1920" height="1080" viewBox="0 0 1920 1080">
        <defs>
          <radialGradient id="bench-lines">
            <stop offset=".25" stopColor="#d9b56f" stopOpacity=".07" />
            <stop offset=".78" stopColor="#d9b56f" stopOpacity=".18" />
            <stop offset="1" stopColor="#d9b56f" stopOpacity="0" />
          </radialGradient>
          <pattern id="bench-grid" width="64" height="64" patternUnits="userSpaceOnUse" patternTransform="matrix(1 0 -.36 .57 0 0)">
            <path d="M64 0H0V64" fill="none" stroke="#d9b56f" strokeWidth=".85" />
          </pattern>
          <mask id="bench-falloff"><ellipse cx="960" cy="582" rx="925" ry="265" fill="url(#bench-lines)" /></mask>
        </defs>
        <rect x="80" y="280" width="1760" height="547" fill="url(#bench-grid)" mask="url(#bench-falloff)" />
        {dust.map(({x, y, r, phase}, i) => (
          <circle key={i} cx={x + 11 * Math.sin(phase + frame / 97)} cy={y + 8 * Math.cos(phase + frame / 81)}
            r={r} fill={i % 4 ? theme.gold : theme.paper} opacity={0.16 + 0.13 * Math.sin(phase + frame / 41)} />
        ))}
      </svg>
      <AbsoluteFill style={{backgroundImage: `url("${staticFile('etching-grain.png')}")`, backgroundSize: '256px 256px', opacity: 0.14, mixBlendMode: 'soft-light'}} />
    </AbsoluteFill>
  );
};

// Each drum has its own window. The housing and its hinge stay fixed while the digits roll.
const NumberDrums = ({previous, value, changeFrame, rollFrames = 10}: {previous: string; value: string; changeFrame: number; rollFrames?: number}) => {
  const frame = useCurrentFrame();
  const id = useId();
  const pitch = 88 / value.length;
  const oldDigits = previous.padStart(value.length, '–');
  return (
    <g transform="translate(108 86)">
      <rect x="-5" y="-5" width="97" height="64" rx="5" fill="#141413" stroke="#74654c" />
      {Array.from(value).map((digit, i) => {
        const travel = oldDigits[i] === digit ? 53 : 53 * progress(frame, changeFrame, changeFrame + rollFrames + i * 2);
        return (
          <g key={i} transform={`translate(${pitch * i} 0) scale(${pitch / 44} 1)`}>
            <defs><clipPath id={`${id}-${i}`}><rect width="42" height="53" rx="2" /></clipPath></defs>
            <g clipPath={`url(#${id}-${i})`}>
              <rect width="42" height="53" fill="url(#drum-face)" />
              <g transform={`translate(0 ${-travel})`} textAnchor="middle" fill={theme.paper} fontFamily={latin} fontSize="43">
                <text x="21" y="42">{oldDigits[i]}</text><text x="21" y="95">{digit}</text>
              </g>
              <path d="M0 26.5H42" stroke="#141210" strokeWidth="1.8" />
              <path d="M0 28H42" stroke="#cbbb99" opacity=".16" />
            </g>
          </g>
        );
      })}
    </g>
  );
};

export type Exhibit = {from: number; number: string; stage: string; english: string; source: string; original: string; rollFrames?: number;
  seal?: {text: readonly [string, string]; tone: 'gold' | 'red'}};

export const ExhibitHud = ({labels}: {labels: readonly [Exhibit, ...Exhibit[]]}) => {
  const frame = useCurrentFrame();
  const index = labels.findIndex((_, i) => !labels[i + 1] || frame < labels[i + 1].from);
  const meta = labels[index];
  const brass = meta.seal?.tone === 'gold';
  const seal = meta.seal?.text ?? ['协', '议'];
  const labelX = 223;
  return (
    <svg width="1920" height="1080" style={{position: 'absolute', inset: 0}} fontFamily={theme.font}>
      <defs>
        <linearGradient id="drum-face" x2="0" y2="1" gradientUnits="objectBoundingBox">
          <stop stopColor="#25231e" /><stop offset=".44" stopColor="#454033" />
          <stop offset=".51" stopColor="#211f1b" /><stop offset=".9" stopColor="#323028" /><stop offset="1" stopColor="#1c1b18" />
        </linearGradient>
      </defs>
      <g stroke="#b7a17a" opacity=".58" fill="none">
        <path d="M80 106V72h34 M1806 72h34v34 M80 797v32h34 M1806 829h34v-32" />
        <path d="M108 167h218 M1594 167h218" opacity=".55" />
      </g>
      <NumberDrums value={meta.number} previous={labels[index - 1]?.number ?? ''} changeFrame={meta.from} rollFrames={meta.rollFrames}/>
      <text x={labelX} y="102" fontFamily={mono} fontSize="17" letterSpacing="3.2" fill={theme.gold}>{meta.english}</text>
      <text x={labelX - 1} y="145" fontSize="32" letterSpacing="4" fill={theme.paper}>{meta.stage}</text>
      <text x="1744" y="109" textAnchor="end" fontFamily={latin} fontStyle="italic" fontSize="28" fill={theme.gold}>{meta.original}</text>
      <text x="1744" y="147" textAnchor="end" fontSize="24" letterSpacing="3" fill={theme.paper}>{meta.source}</text>
      <g transform="translate(1795 117) rotate(7)">
        <rect x="-25" y="-37" width="50" height="74" rx="2" fill={brass ? '#363026' : '#50241e'} stroke={brass ? '#958058' : '#bc6350'} strokeWidth="2.5" />
        <rect x="-20" y="-32" width="40" height="64" rx="1" fill="none" stroke={brass ? '#887750' : '#b65e4c'} />
        <text textAnchor="middle" fill={brass ? '#d7c49a' : '#e29b7e'} fontSize="24" fontWeight="bold"><tspan x="0" y="-4">{seal[0]}</tspan><tspan x="0" y="23">{seal[1]}</tspan></text>
      </g>
    </svg>
  );
};

export type CaptionCue = {from: number; text: string; gold: string};

export const FilmCaptions = ({lines}: {lines: readonly CaptionCue[]}) => {
  const frame = useCurrentFrame();
  const active = lines.find((line, i) => frame >= line.from && (!lines[i + 1] || frame < lines[i + 1].from));
  if (!active) return null;
  const [before, after] = active.text.split(active.gold);
  return (
    <div style={{
      position: 'absolute', top: '78%', bottom: 0, left: 80, right: 80, display: 'flex',
      alignItems: 'center', justifyContent: 'center', paddingBottom: 20, boxSizing: 'border-box',
      color: theme.paper, fontFamily: theme.font, fontSize: 56, letterSpacing: 3, whiteSpace: 'pre',
      textShadow: '0 2px 9px #030303', lineHeight: 1.3,
    }}>
      <span>{before}<span style={{color: theme.gold}}>{active.gold}</span>{after}</span>
    </div>
  );
};
