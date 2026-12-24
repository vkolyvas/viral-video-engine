import {Composition} from 'remotion';
import {SampleVertical} from './SampleVertical';
import sceneData from './scenes/sample-vertical.json';

/**
 * The composition reads its scene list from JSON so the same component renders
 * any scripted video; the project config supplies the pixel geometry.
 */
export const Root = () => {
  return (
    <Composition
      id="SampleVertical"
      component={SampleVertical}
      defaultProps={{scenes: sceneData.scenes}}
      calculateMetadata={({props}) => ({
        width: 1080,
        height: 1920,
        fps: 30,
        durationInFrames: props.scenes.reduce(
          (total: number, s: {durationInFrames: number}) => total + s.durationInFrames,
          0,
        ),
      })}
      durationInFrames={450}
      fps={30}
      width={1080}
      height={1920}
    />
  );
};
