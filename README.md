# Astral Age — One Minute of Star Magic

[![make.fun bounty](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/kampungamanah/astral-age/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/kampungamanah/astral-age/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

Entry for the [bounty](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
"Astral Age Sprint: One Minute of Star Magic" on make.fun: a vertical
60-second pilot for an 80s New Age space-magic fantasy series,
generated end to end by a program in this repository.

## The film

`video.mp4` — 720x1280 vertical, 60 seconds, H.264 video with an AAC
sound track. Eight shots, one hooded traveller: the Star Pilgrim,
a shadow-faced figure with two star-eyes, a crescent clasp and a
crystal staff, met in the first frame beneath a ringed planet and
remembered in the last, arms raised to a rising world.

1. **Title** — chrome lettering over a banded ringed planet, the
   Pilgrim on chrome pyramid steps beside a turning sigil ring.
2. **The Pilgrim Wakes** — close-up: hood, star-eyes, crystal staff,
   floating chrome tori and magic circles.
3. **The Chrome Temple** — striped retro sun, twin moons, obelisks, a
   levitating crystal diamond and a laser-grid floor.
4. **The Singing Quartz** — aurora ribbons over a glowing crystal
   forest.
5. **The Sigil Gate** — a huge rotating double magic circle torn open
   between broken chrome pillars.
6. **Riding the Star-Whale** — a translucent nebula leviathan with
   glowing flank spots, the Pilgrim riding its back.
7. **Islands Above the Void** — floating islands, waterfalls falling
   into space, a bridge of light.
8. **Episode One — The Stars Remember** — planet sunrise finale.

Every frame is drawn from code and every sound is synthesised from
oscillators: detuned synth pads drifting Am9 – Fmaj7 – Cmaj9 – G6, a
pentatonic arpeggio of soft plucks, sub-bass roots and star shimmer.
Original characters, original visuals, original audio — no real
people and nothing borrowed from any other property.

## Files

- `make_video.py` — the program that makes the film. Needs Pillow,
  numpy and ffmpeg; running it writes `video.mp4` and prints its path.
  A fixed seed means it renders the same minute every run.
- `video.mp4` — the finished pilot, committed as a plain file.
- `keyframes.jpg` — the sheet of 8 stills taken from `video.mp4` with
  exactly the ffmpeg commands in the bounty rules (1004x886).
- `main.py` — the entry program: copies `keyframes.jpg` to
  `/output/entry.png` and prints that path.

## Run it

```sh
python3 make_video.py   # writes ./video.mp4, prints its path
python3 main.py         # copies keyframes.jpg to /output/entry.png
```

Rendering the full minute takes about two minutes on one core: 1,440
frames are drawn, twinkled, pushed in and crossfaded in Python, then
piped straight into ffmpeg with the synthesised score.

MIT licensed; see `LICENSE`.
