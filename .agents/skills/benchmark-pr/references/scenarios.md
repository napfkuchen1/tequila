# Scenarios and settings

## Which scenarios

| Scenario | Question | When |
|---|---|---|
| **Main** | What happens where the change acts? | always |
| **Author** | Does the author's result come out here? | if settings are stated. Come as close as this PC can, and list every difference |
| **Switch** | Is it this change, and nothing else? One build, the variable at its old and its new value | if there is a switch. It may cover only a part of the change: name the rest |
| **Control** | Does something differ where nothing should? | if the change depends on a condition: a setting in which it cannot act, or its variable set to "off" in both versions |

Start with the main one. Plan the others, but if time is short, switch goes before author, and author before control. Scenarios left out are named in the report.

## Settings by kind of change

| The change is about | Settings | Measure that decides | Look at |
|---|---|---|---|
| ray tracing, Ray Reconstruction | `--profile ps5-pro`, or `ps5-pro-rt` for shadows | `fps` | graphics card busy, `sunset-drive` |
| processor, recording of commands, threads | `--profile series-s` | `fps:city-walk` | busiest thread, 1 % low |
| memory spent to save time of the processor or the card, such as a cache | `--profile series-s` if it saves time of the processor, `ps5-pro` if of the card | `fps:city-walk` or `fps` | `game` and `vram`, the price. State in the plan how much more you expect |
| less memory, textures | `--profile series-x` or `ps5-pro` | `vram` or `game` | fps must not fall |
| generated frames, Reflex | `--frame-generation 2x` | `fps`, or `shown` if it is about what reaches the screen | both, always |
| DLSS, FSR, XeSS | `series.py`, a variant for each `--ini upscaler=...` | `fps` | the picture, with `motion.py` |
| shaders | the profile that uses them | `fps` | the picture first |
| evenness of frames | the profile of the author | `low` | the longest frame; needs 4 runs or more |
| power | the profile of the author | `perwatt` | fps |

- The profile must make the change act. Check it against the condition you found in the code.
- V-Sync, frame limits, Reflex and generated frames are off in every ordinary run, and options that switch them on are refused. Reflex runs only with `--frame-generation`. A change for Reflex alone cannot be measured.
- Settings go into `--ini KEY=VALUE`, variables into `--set NAME=VALUE`, the size into `--resolution WIDTHxHEIGHT`.
- What makes the two sides differ is **one** thing.
- A cost that the plan predicts is a hypothesis of its own. It is reported next to the gain, and does not change the verdict by itself.

## Scene

`short`: `city-walk`, where the processor mostly sets the pace, and `sunset-drive`, where the graphics card does. Both with the same traffic every time. `medium` and `long` have weather and explosions; read "Known problems" in the guide before you take them.

What the scenes do not show: long play, memory that grows over hours, other places, loading. Name that if the change is about it.

## How many runs

| Level | `--times` | For |
|---|---|---|
| quick | 2 | a first look. Finds about 3 % |
| **standard** | **3** | a report that is published |
| fine | 4 or more | differences below 2 % |
