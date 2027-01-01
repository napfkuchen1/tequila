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

This builds the commit that is checked out, without changes that are not committed, from a fresh copy and without leftovers. It takes about 5 to 10 minutes and ends up in the data folder as `build-<version>-<commit>`. Releases, commits, branches (`origin/main`) and pull requests (`pr:450`) can be built the same way; `python versions.py -h` shows all options.

A version from before the scenes were part of Tequila gets them added while it is built. That works for v1.1.0 and what is based on it. If a version has changed the same places in the code, the script says so and stops.

A pull request is foreign code that runs on your PC. It is built only after you have read it and named exactly that commit with `--reviewed`.

## Run it

Close Tequila, then double-click `Start-Benchmark.cmd`. A small menu opens: type a number and press Enter. Do not touch the PC until the result appears.

| Run | Measured | Takes about | Content |
|---|---|---|---|
| 1 Short | 1 min | 3 min | on foot at night past a police scene and the bars, then a highway drive at sunset |
| 2 Medium | 3 min | 6 min | Short, and heavy rain, fog, a camera flight and explosions |
| 3 Long | 7 min | 11 min | Medium, and a sandstorm and changing weather in city and country |
| 4 Another scene | | | any folder in `bench\scenes` |

Or without the menu, from PowerShell:

    .\Start-Benchmark.cmd short my-run
    .\Start-Benchmark.cmd medium my-run-2 --build build-c-1a2b3c4d5

`my-run` is the name of the run. Each name can be used once.

The first run of a new build takes several minutes longer, because the game converts its shaders. That run does not count.

Between two places the picture is covered while the game loads. That time is not measured.

### The display

A line at the top left shows the state while the benchmark runs:

| Value | Meaning |
|---|---|
| FPS | frames the game really renders each second |
| FG | pictures on screen each second, with frame generation |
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
| `--compare RUN` | puts an earlier run beside this one |
| `--record SECONDS --record-at PART` | video of one part. Costs fps, such a run does not count |

Every run uses the same settings, not your own: 2560x1440, DLSS Balanced, frame generation 2x. Without an NVIDIA card: FSR Balanced, no frame generation. This has not been tested on an AMD or Intel card yet.

## Read the result

The result appears on screen and is saved to `run\<name>.log`. Pictures of every part are in `play\<name>\shots` in the data folder, among them `screen.jpg` with the display.

- **FPS**: frames the game really renders each second. Pictures added by frame generation are not counted.
- **1% LOW**: fps during the slowest 1 % of frames. The closer to FPS, the smoother.
- **LONGEST FRAME**: the worst single hitch.
- **RESULT**: `VALID`, `VALID, WITH WARNINGS` (read the warnings, for example a graphics card that does not reach its normal clock) or `NOT VALID` (repeat the run).

## Compare

Everything below is run in the folder `bench`.

Two finished runs, or two groups of runs:

    python compare.py run-1 -- run-2
    python compare.py a-1 a-2 -- b-1 b-2

Settings, in turn. The first is the base:

    python series.py --scene short base "perf: --ini upscaler_mode=performance"

Versions, commits, branches and pull requests. What has no build yet is built first:

    python versions.py v1.1.0 HEAD --plan
    python versions.py v1.1.0 HEAD
    python versions.py pr:450 --reviewed 1a2b3c4d5

`--plan` only shows what would happen. A pull request alone is measured against exactly the commit it branches off.

The picture in motion, a bit more than a minute a variant:

    python motion.py dlss "balanced:" "quality: --ini upscaler_mode=quality"

Upscalers lose most of their quality while the picture moves, which a screenshot of a standing camera does not show. Here the camera drives, turns and goes sideways past palms and trees, and stops from one frame to the next in a frozen world. The first standing frame still consists of what was seen in motion; the same view one second later shows what it should have been. The table says how much was lost and how fast it comes back, the pictures `run\motion-<name>-<stop>.jpg` show the frames of all variants side by side, enlarged where they lose most. Two runs of the same variant differ by up to 15 % in what was lost and 5 % in the detail in motion; smaller differences say nothing.

`--windy` does the same while trees sway in a strong wind, `--night` with ropes of light and neon signs at night.

Frames added by frame generation are not in that. To see them, record the monitor (needs ffmpeg, in the PATH or as `ffmpeg = PATH` in `benchmark.ini`); `LARP_FG_ONLY_GENERATED=1` shows nothing but the generated ones:

    python motion.py fg --screen "off: --ini frame_generation=off" "generated: --set LARP_FG_ONLY_GENERATED=1"

Rules for a fair comparison:

- At least two runs of each variant, in turn. For differences below 2 %, use `--times 4`.
- A gain counts only at the same picture quality. Compare the pictures of both variants, zoomed in.
- Do not compare a run that has warnings.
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

Only needed when something is not found, or another choice is wanted. Create `benchmark.ini` in this folder, one `key = value` a line:

| Key | Meaning |
|---|---|
| `game` | path of `game_scarlett_master.exe` |
| `tequila` | folder of an ordinary Tequila |
| `data` | the data folder. It must not be inside the source of Tequila |
| `build` | the build to measure. Without this line: the newest |
| `source` | the git clone of Tequila. Without this line: the one this folder is in. Its remote `origin` has to be recompdev/tequila for pull requests |
| `nvidia-smi`, `presentmon`, `ffmpeg`, `bash` | path of the program |

## When something goes wrong

| Message or sign | What to do |
|---|---|
| There is no build yet | see [Build](#build) |
| `Missing: game` or `Missing: tequila` | start by double-click and type the path, or write it into `benchmark.ini` |
| a tequila is running | close Tequila and its launcher |
| The first run seems to stand still | the game converts its shaders, about 4 minutes. A window of the MFG Unlocker may appear once |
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

In the data folder:

| Path | Content |
|---|---|
| `build-*\` | builds |
| `play\` | everything about each run: log, pictures, measurements. Can be deleted |
| `cache-*\` | converted shaders of each build, 4 to 7 GB. Can be deleted, the next run then takes longer |
| `save\` | the copy of the save. Delete it to take a new one |

Git ignores `run` and `benchmark.ini`. They and the data folder hold paths, the names of your hardware and your save: leave them out when you pass the benchmark on.
