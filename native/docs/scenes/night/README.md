# Night drive: a benchmark that is the same in every run

Two scenes of the same recorded drive, to compare builds and settings:

| scene | what | about |
| --- | --- | --- |
| `city-drive.txt` | on foot downtown at night, into a car, six sections of 30 s through the city | 4 minutes and loading |
| `full-drive.txt` | the same start, then on through the city and over the highway to Port Gellhorn, into the sunrise | 14 minutes and loading |

## What is held

- **Our car and the traffic come from one recording.** The title's own driver drove our car once, by the rules of the road, among the title's own traffic:
  it keeps its lane, stops at red lights and queues behind others. `car.txt` is its way, `traffic.txt` those of 79 vehicles around it. As they were recorded
  together they do not meet, and nothing has to be made to pass through anything. Both go by the clock: the same second is the same place, whatever the frame
  rate. The title still makes some moving vehicles of its own, others in every run; those are taken out of sight.
- **Traffic lights** were recorded too and show the same in the same second.
- **People and parked cars** are filled in from a seed.
- **Date, clock and weather** are set and held. The clock runs only during the drive, so that the sun rises on the way out of the city.
- The police and passers-by leave the player alone.

## Running it

Any save of your own will do that is past the prologue and was made while roaming freely: the scene sets the place, the time, the weather and the car itself.
A save from the middle of a mission or its cutscene does not work (the mission keeps the camera, and the log says so). Work on a copy of the save folder, the
title may write to it. Without a save the title stops at its first-start pages.

    LARP_SCENE=<repository>/native/docs/scenes/night/city-drive.txt
    LARP_SCENE_END=quit
    LARP_SCENE_SHOTS=<folder for the pictures>
    LARP_LOG_FILE=<log>

Set these in the environment (`set` on Windows, `env` or the launch options under Wine and Proton) and start the program. Leave the keyboard, the mouse and the
pad alone while it runs. The files a scene names are looked for beside it, so keep the folder together.

For numbers that mean something: no frame cap below what the machine can do, nothing else on the GPU, the same settings and resolution for both builds, the
shader cache warm (throw the first run away), at least two runs a build.

## Comparing

    python compare.py a1.log a2.log -- b1.log b2.log

prints frames a second and the 1 % low of every section, how far runs of one build are apart, and whether the second build differs by more than that.
On the machine these were made on (RTX 2080, Windows), four runs of one build were 0.2 to 1.5 % apart in the mean and mostly under 1 % in a section. In two of
the four a stretch of two to six sections was 5 % slower than in the others, at the same clocks and temperature, for a reason not found yet. So do not take a
difference in a few sections of one run for one between builds: run it again.

Look at the pictures of the same name side by side as well: a build that draws less is not faster.

## What still differs

The colour, the plate and the window tint of our car, the paint of the traffic and the models of some parked cars, for all the seeding. People walk where they
like, and lights and signs that blink are caught at another moment. A save may bring a text message on the phone into a picture.

The frame rate the log gives is of frames the title made, without those a frame generator adds.

## Making another

1. A scene with `record ride.txt` and `trip PLACES KMH STYLE OUT`: the title's driver goes from place to place (style 786603 obeys the lights), and every
   vehicle and every light around is written down. The live driver is not the same twice, which is why the scenes play a recording and do not let it drive.
2. `python make_ride.py ride.txt car.txt traffic.txt --cars 80 --near 220` makes the two files of it.
3. A scene with `traffic traffic.txt` and `drive car.txt 170`.

The steps are explained in `../test-spot.txt`.
