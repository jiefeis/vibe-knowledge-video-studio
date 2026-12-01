import {Composition} from 'remotion';
import {SmokeTest} from './compositions/SmokeTest';

export const Root = () => (
  <Composition
    id="SmokeTest"
    component={SmokeTest}
    width={1920}
    height={1080}
    fps={30}
    durationInFrames={90}
  />
);
