import { Composition } from "remotion";
import { Scene, Teaser } from "./Scenes";
import { FullFilm } from "./Full";
import { DURATION_SECONDS, FPS } from "./timeline";

export function Root() {
  return (
    <>
      {Array.from({ length: 6 }, (_, scene) => (
        <Composition
          key={scene}
          id={"Keyframe" + (scene + 1)}
          component={Scene}
          defaultProps={{ scene, still: true }}
          width={1920}
          height={1080}
          fps={FPS}
          durationInFrames={150}
        />
      ))}
      <Composition
        id="AurumTeaser"
        component={Teaser}
        width={1920}
        height={1080}
        fps={FPS}
        durationInFrames={450}
      />
      <Composition
        id="AurumFilm"
        component={FullFilm}
        width={1920}
        height={1080}
        fps={FPS}
        durationInFrames={DURATION_SECONDS * FPS}
      />
    </>
  );
}
