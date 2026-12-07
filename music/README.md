# Music

The released film's soundtrack is not part of this repository.

The edit is cut to a beat grid: 144.56 BPM, first downbeat at 7.16 s, one bar = 1.660 s (`B(n)` in `src/cc.js`). The
chorus lands at bar 24 and the music drops out for bar 32 (60.29–61.95 s). The film runs 84.1 s. Any track on that
grid will sit under the picture. Put it here and pass it to the export:

```bash
zsh scripts/export.sh my-film music/your-track.wav
```

Without a track, the export is silent.
