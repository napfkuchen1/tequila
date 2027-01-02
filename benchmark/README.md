# Tequila Benchmark

A repeatable benchmark for Tequila. Every run plays the same scenes with the same traffic, weather and time of day, so two builds, settings or PCs can be compared.

- [What you need](#what-you-need)
- [Build](#build)
- [Run it](#run-it)
- [Read the result](#read-the-result)
- [Compare](#compare)
- [Scenes](#scenes)
- [Settings of this PC](#settings-of-this-pc)
- [When something goes wrong](#when-something-goes-wrong)
- [Files](#files)

It is part of the source of Tequila and measures the native version. It finds the game and Tequila by itself, or asks once. All paths below are from this folder, `benchmark`.

Tequila refuses to keep data of the game inside its own source. So results are written to `run` in this folder, and everything else (builds, pictures, shaders, the copy of your save) to the **data folder**: a new one beside the clone, `tequila-benchmark` if the clone is called `tequila`. Another place can be set in `benchmark.ini`.

## What you need

To run:

- Windows 10 or 11, 64 bit
- the game, title build 1.0.2.1
- an ordinary Tequila, installed or unpacked. It lends its upscalers and is only read
- [Python](https://python.org) 3.10 or newer, with Pillow: `python -m pip install pillow`
- a build of Tequila that has the scenes, see [Build](#build). Releases up to v1.1.0 do not have them
- a save after the prologue, not in the middle of a mission. It is copied once from Tequila; your own save is not touched

To build:

- [Git for Windows](https://git-scm.com)
- [Rust](https://rustup.rs)
- Visual Studio Build Tools with "Desktop development with C++" and the Windows SDK
- about 10 GB of free space during the build

Optional:

- `nvidia-smi` (comes with the NVIDIA driver): clock, temperature, power and memory of the graphics card
- PresentMon, or RivaTuner, which contains it: the time of every shown picture, in `pm.csv`
- ffmpeg: only to record video with `--record`

To see what was found, open a terminal in the folder `bench`:

    python tools.py

## Build

In the folder `bench`:

    python versions.py HEAD --build-only

This builds the commit that is checked out, without changes that are not committed, from a fresh copy and without leftovers. It takes about 5 to 10 minutes and ends up in the data folder as `build-<version>-<commit>`. If there are such changes, the script says so. Releases and other tags, commits, branches (`origin/main`) and pull requests (`pr:450`, or its address) can be built the same way; `python versions.py -h` shows all options.

A version from before the scenes were part of Tequila gets them added while it is built. That works for v1.1.0 and what is based on it. If a version has changed the same places in the code, the script says so and stops.

A pull request is foreign code that runs on your PC. It is built only after you have read it and named exactly that commit with `--reviewed`.

## Run it

Close Tequila, then double-click `Start-Benchmark.cmd`. A small menu opens: type a number and press Enter. Do not touch the PC until the result appears.

| Run | Measured | Takes about | Content |
|---|---|---|---|
| 1 Short | 1 min | 2 min | on foot at night past a police scene and the bars, then a highway drive at sunset |
| 2 Medium | 3 min | 6 min | Short, and heavy rain, fog, a camera flight and explosions |
| 3 Long | 7 min | 11 min | Medium, and a sandstorm and changing weather in city and country |
| 4 Another scene | | | any folder in `bench\scenes` |

Or without the menu, from PowerShell:

    .\Start-Benchmark.cmd short my-run
    .\Start-Benchmark.cmd medium my-run-2 --build build-c-1a2b3c4d5

`my-run` is the name of the run. Each name can be used once: a second run of that name is refused, the first result stays.

Ctrl+C breaks a run off. The game is closed with it, also when the window of the terminal is closed.

### The warm-up

The first time a build plays a scene, `run.py` plays it twice: first a warm-up that does not count (`NAME-warm`), then the run that does. On a first visit the game may still wait for shaders in the middle of the scene, which shows as hitches and a lower 1% LOW that later runs do not have.

The very first warm-up of a new build takes several minutes longer, because the game converts its shaders, and needs 10 GB of free space.

If a run still waited 10 ms or more for shaders in its measured parts, for example because of a profile or an option that needs new ones, it is taken as the warm-up and played once more by itself. The result has a line on both:

    Warm-up     played before this run, not counted (my-run-warm)
    Shaders     all there, no measured frame waited for one

`--warm-up` plays one in any case, for example after a new graphics driver. `--no-warm-up` never does; a run that then waited for shaders is not compared with others.

Between two places the picture is covered while the game loads. That time is not measured.

### The display

A line at the top left shows the state while the benchmark runs:

| Value | Meaning |
|---|---|
| FPS | frames the game really renders each second |
| ms | frame time |
| 1% | fps during the slowest 1 % of the frames of the last minute |
| GPU, CPU, VRAM, RAM | load and memory |

`--overlay full` adds graphs, `--overlay off` hides it. The setting is part of the result; compare only runs with the same one.

### Options

| Option | Meaning |
|---|---|
| `--build FOLDER` | the build to measure |
| `--overlay small`, `full`, `off` | the display |
| `--resolution 1920x1080` | default 2560x1440 |
| `--ini KEY=VALUE` | a setting of Tequila, as in its `settings.ini`. Can be given several times |
| `--set NAME=VALUE` | an environment variable for Tequila (`LARP_...`). Can be given several times |
| `--warm-up`, `--no-warm-up` | always or never play the scene once before, see above |
| `--profile NAME` | the console profile: `series-s` (default), `series-x`, `ps5-pro` or `ps5-pro-rt`, see below |
| `--frame-generation 2x`, `--mfg-unlocker` | a test of generated frames, see below |
| `--compare RUN` | puts an earlier run beside this one |
| `--record SECONDS --record-at PART` | video of one part. Costs fps, such a run is not compared with others |

Every run uses the same settings, not your own: the game as an Xbox Series S, 2560x1440, DLSS Balanced. `--profile` takes another console. Without an RTX card: FSR Balanced. This has not been tested on an AMD or Intel card yet. Variables you have set for your own game (`LARP_...`, `TEQUILA_...`, `VKD3D_...`) and your mods are left out. To measure a mod, name its folder: `--set LARP_MODS_DIR=FOLDER`.

### Nothing holds the frames back

What is measured is how fast a version can go, so everything that limits or delays frames is off in every run, whatever you use for your own game:

| Off | Why |
|---|---|
| V-Sync, and waiting for the screen | the screen would set the pace |
| frame limits | `frame_rate` is 240, the highest Tequila knows. Who reaches that gets a warning: take a higher `--resolution` |
| frame generation | generated frames are none of the version's own, and take time from those |
| Reflex, `on` and `boost` | Tequila lets every frame begin later with it, for a shorter delay of the input |

An option that would switch one of them on again is refused. A frame limit or V-Sync forced in the NVIDIA Control Panel, a limit of a running RivaTuner, a laptop on its battery and a Windows that is set to save power stop the benchmark with a message: they are yours, it only reads them. After the run the game's own log is checked. The result lists every limiter and how it was, and a run whose frames were held back after all is `NOT VALID`.

Two things the scripts cannot see: generated frames the driver adds by itself (NVIDIA Smooth Motion, AMD Fluid Motion Frames) and Radeon Chill. Turn them off for the game.

### The upscaler and the resolution

The same mode is not the same work on every screen: what counts is the size the game draws and the size the upscaler makes of it. The result has both, from the game's own log, with the preset (the letter of the DLSS model, or the version of FSR or XeSS):

    Upscaler    DLSS Balanced (E) 1488x832 > 2560x1440
    Screen      3440x1440, the picture of 2560x1440 in the middle of it

With Ray Reconstruction the letter is that of its model. `--resolution 3440x1440` measures another output, `--ini upscaler_mode=quality` another mode. The benchmark uses DLSS preset E for every card; the game itself takes M, or K on an RTX 20 or 30. For another: `--set LARP_DLSS_PRESET=11` (A is 1, K is 11, M is 13). `compare.py` says so if the upscaler or a size differs between runs.

### Choose the console profile

`--profile` plays with one of the four console profiles of the launcher:

| `--profile` | The game runs as | Settings |
|---|---|---|
| `series-s` (default) | Xbox Series S | the game's own, DLSS or FSR balanced: the lightest |
| `series-x` | Xbox Series X | DLSS or FSR quality, the finest textures of cars, people and decals |
| `ps5-pro` | Xbox Series X | the launcher's tuned preset, with Ray Reconstruction and Max Ray Tracing where the card can do them |
| `ps5-pro-rt` | Xbox Series X | the same, and rays for the shadows of the sun and of local lights |

    python run.py pro-1 --profile ps5-pro
    python versions.py v1.1.0 HEAD --profile ps5-pro-rt
    python series.py "s:" "pro: --profile ps5-pro"

The settings are read from the launcher's source beside this folder and fitted to the card as the launcher does. `frame_rate`, `reflex`, `frame_generation`, `frame_generator` and `desired_fps` of a profile are left out, as they limit frames or add generated ones.

The result names the profile, the console the game really ran as, every setting of the profile, what was left out, and which profile your own game is nearest to. A change in ray tracing may not show at all with `series-s`: measure it with the profile it is for. Compare only runs of the same profile; `compare.py` says so if they differ.

### Measure frame generation

Generated frames have a test of their own, which compares only with others of its kind:

    python run.py fg-2x --frame-generation 2x
    python series.py --scene short "fg3: --frame-generation 3x --mfg-unlocker" "fg3-new: --build BUILD --frame-generation 3x --mfg-unlocker"

It turns on the frame generation of the card (DLSS, or FSR without an RTX card) and the Reflex DLSS needs for it. The result has the rendered frames and those shown. `--mfg-unlocker` loads the MFG Unlocker of your Tequila, which an RTX 40 needs for 3x and 4x. This library is in no other test, whatever your launcher says (`useMfgUnlocker`), and a run in which it is loaded without having been asked for is `NOT VALID`. So is one in which the game finds such a library of your own (a `version.dll` beside the program).

A card without the frame generation of DLSS (before the RTX 40, AMD, Intel) gets that of FSR, which makes 2x at most.

### Your own files

The result also names what limits your own game, from `settings.ini` and `launcher-config.json` of your Tequila (`frame_rate`, `reflex`, `vsync`, `allowTearing`, `useMfgUnlocker` and so on). The benchmark neither uses nor changes these files: it is the reason why your game may be slower than the benchmark.

## Read the result

The result appears on screen and is saved to `run\<name>.log`. Pictures of every part are in `play\<name>\shots` in the data folder, among them `screen.jpg` with the display.

- **FPS**: frames the game renders each second. There are no generated ones.
- **1% LOW**: fps during the slowest 1 % of frames. The closer to FPS, the smoother. Under OVERALL it is the mean of the parts by their length.
- **LONGEST FRAME**: the worst single hitch.
- **CARD BUSY**: near 100 % the graphics card sets the pace of that part. Well below, the processor does, and work on the card shows little there.
- **Before the game**: what other programs took from the card while the game was not running yet, a video or a wallpaper that moves. Above 5 % of what the card can do there is a warning, above 10 % the run is left out of comparisons.
- **Other programs**: what everything beside the benchmark took from the processor. Above 5 % there is a warning with the names, above 10 % the run is left out of comparisons.
- **RESULT**: `VALID`, `VALID, WITH WARNINGS` (read the warnings, for example a graphics card that does not reach its normal clock) or `NOT VALID` (repeat the run).

## Compare

Everything below is run in the folder `bench`.

Two finished runs, or two groups of runs:

    python compare.py run-1 -- run-2
    python compare.py a-1 a-2 -- b-1 b-2

Behind each difference stands what chance alone may make (`+/-`). Only what is larger is called `a real difference`; between two equal versions that still happens in one line of 20, so `OVERALL` counts more than a single part. `no clear difference` does not mean equal: more runs make `+/-` smaller. Runs that are not valid are refused, and a note says if the runs had another display, scene or driver, or if those of one side had different options or another `tequila.exe`. The files in `run` can be given instead of the names.

Settings, in turn. The first is the base. Every second round goes backwards (A B, B A), so that a PC that grows warm favours none:

    python series.py --scene short base "perf: --ini upscaler_mode=performance"

### Compare versions, branches and pull requests

What has no build yet is built first:

    python versions.py v1.1.0 HEAD --plan
    python versions.py v1.1.0 HEAD
    python versions.py main origin/my-branch
    python versions.py pr:450 --reviewed 1a2b3c4d5
    python versions.py main pr:450 pr:451 --reviewed 1a2b3c4d5 --reviewed 6e7f8a9b0 --times 4

`--plan` only shows what would happen, and about how long it takes. `main` is the one on GitHub, also in a clone of your own fork if recompdev/tequila is one of its remotes (`git remote add upstream https://github.com/recompdev/tequila`). `refs/heads/main` is your own.

A pull request is measured as `main` has it once it is merged, against `main` without it. So the difference is that of the pull request alone, one build of `main` serves all of them, and those from an older commit can be measured as well. The merge happens only in the database of git: your branches and files stay as they are.

- If it conflicts with `main`, the files are named. It can then only be measured alone, against the commit it branches off, and only if the scenes fit there.
- If it stands on another pull request, give both, the lower one first: `versions.py pr:450 pr:460`. Against `main` the result would be that of both.
- If it changes nothing the game is built from, the script says so and stops.
- If one of several does not build or crashes, the others are still measured.

`--ini`, `--set`, `--resolution`, `--profile` and `--frame-generation` go to every run. Choose what the change is for: one in ray tracing may need `--profile ps5-pro-rt`, one in frame generation `--frame-generation 2x`. One for another maker's card, or for a processor with AVX-512, shows nothing on a PC without it.

Small gains need more runs: two of each find about 3 %, for less take `--times 4` or more.

The picture in motion, a bit more than a minute a variant:

    python motion.py dlss "balanced:" "quality: --ini upscaler_mode=quality"

Upscalers lose most of their quality while the picture moves, which a screenshot of a standing camera does not show. Here the camera drives, turns and goes sideways past palms and trees, and stops from one frame to the next in a frozen world. The first standing frame still consists of what was seen in motion; the same view one second later shows what it should have been. The table says how much was lost and how fast it comes back, the pictures `run\motion-<name>-<stop>.jpg` show the frames of all variants side by side, enlarged where they lose most. A build that has not played this yet gets a warm-up first. Two runs of the same variant differ by up to 15 % in what was lost and 5 % in the detail in motion; smaller differences say nothing.

`--windy` does the same while trees sway in a strong wind, `--night` with ropes of light and neon signs at night.

Frames added by frame generation are not in that. To see them, record the monitor (needs ffmpeg, in the PATH or as `ffmpeg = PATH` in `benchmark.ini`); `LARP_FG_ONLY_GENERATED=1` shows nothing but the generated ones:

    python motion.py fg --screen "off:" "generated: --frame-generation 2x --set LARP_FG_ONLY_GENERATED=1"

Rules for a fair comparison:

- At least two runs of each variant, in turn, which `series.py` and `versions.py` do by themselves. For differences below 2 %, use `--times 4`.
- A gain counts only at the same picture quality. Compare the pictures of both variants, zoomed in.
- A run whose warning says "do not compare" or "do not count" is left out by `series.py` by itself. Read the other warnings before you trust a small difference.
- After a problem of the graphics driver a series ends. Restart the PC first.
- Different in each run: the colour of cars, pedestrians and phone messages.

## Scenes

Short, Medium and Long are ready to run and are the ones to compare results with. Scenes of your own:

    python scenes.py map
    python scenes.py new my-way --start=-655,-372 --points "-513,-400 -265,-453"
    python scenes.py places my-way
    python scenes.py new my-rain --from my-way --begin 0 --end 60 weather=heavy-rain clock=12:00
    python run.py my-run --scene my-rain

- `map` draws the known roads with their coordinates. `new` with `--start` and `--points` lets the game's own driver drive that way once and records it with all traffic.
- From a recording, further scenes with other weather, time or events are made in seconds, without the game.
- To change a scene, edit `scenes\NAME\recipe.txt`, then `python scenes.py build NAME`.
- `scenes\short\parts.txt` and those of Medium and Long say how these were made. The recordings behind them (200 MB) are not in the repository, so `parts.py` cannot build these three again without them. `scene.txt` and its files are complete.
- Weather, situations and all switches: `python scenes.py -h` and `python parts.py`.

## Settings of this PC

Only needed when something is not found, or another choice is wanted. Create `benchmark.ini` in this folder, one `key = value` a line. Behind ` #` a comment may follow; a path that holds ` #` goes between quotation marks:

| Key | Meaning |
|---|---|
| `game` | path of `game_scarlett_master.exe` |
| `tequila` | folder of an ordinary Tequila |
| `data` | the data folder. It must not be inside the source of Tequila |
| `build` | the build to measure. Without this line: the newest |
| `source` | the git clone of Tequila. Without this line: the one this folder is in. One of its remotes has to be recompdev/tequila for pull requests |
| `nvidia-smi`, `presentmon`, `ffmpeg`, `bash` | path of the program |

## When something goes wrong

| Message or sign | What to do |
|---|---|
| There is no build yet | see [Build](#build) |
| `Missing: game` or `Missing: tequila` | start by double-click and type the path, or write it into `benchmark.ini` |
| ... is running: a tequila or its launcher | close Tequila and its launcher |
| There is no save | play the prologue once in the ordinary Tequila and save there, or name another Tequila in `benchmark.ini` |
| The game did not take ... | there is no such setting, or not this value; compare with the `settings.ini` of Tequila |
| The game did not run the scene | the reason stands behind it: a mistake in a scene of your own with its line, or a game that is not build 1.0.2.1 |
| Windows is set to save power | Settings, System, Power: plan "Balanced", power mode "Balanced" or "Best performance" |
| the scene was lost | the game did not make a car it was asked for, or the car left its way. The run is played once more by itself. If it happens every time in a scene of your own, the way or the car is wrong: the reason stands behind it |
| n of m vehicles never appeared | the game did not make them, now and then it does that. From a fifth of them on the run is not compared: play it again |
| The game never got into the world | look into `play\<name>\outer.log` in the data folder |
| The first warm-up of a build seems to stand still | the game converts its shaders, about 4 minutes |
| The graphics card ran at only ... MHz | close overlays and recording tools; if that does not help, restart the PC |
| The graphics driver reported a problem | do not run again before the driver works properly, restart the PC first |
| Only n of m parts were measured | run it again; if it stays, look into `play\<name>\outer.log` in the data folder |
| The build failed | the end of the log is shown, all of it is in `play\build-log-*.log` in the data folder |
| `building-<commit>` exists in the data folder | left by a build that was broken off; delete that folder |

## Files

| Path | Content |
|---|---|
| `Start-Benchmark.cmd` | menu and start |
| `run\` | results |
| `bench\scenes\`, `bench\recordings\` | scenes, and the known roads with your own recordings |
| `bench\settings\` | the settings every run starts with |
| `bench\test_bench.py` | checks the scripts without the game: `python -m unittest` in `bench` |

In the data folder:

| Path | Content |
|---|---|
| `build-*\` | builds |
| `play\` | everything about each run: log, pictures, measurements. Can be deleted |
| `cache-*\` | converted shaders of each build, 4 to 7 GB. Can be deleted, the next run then takes longer |
| `save\` | the copy of the save. Delete it to take a new one |

Git ignores `run` and `benchmark.ini`. They and the data folder hold paths, the names of your hardware and your save: leave them out when you pass the benchmark on.
