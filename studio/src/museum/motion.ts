import {Easing, interpolate} from 'remotion';

export const progress = (frame: number, from: number, to: number) =>
  interpolate(frame, [from, to], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.cubic),
  });

export const mix = (from: number, to: number, amount: number) => from + (to - from) * amount;
