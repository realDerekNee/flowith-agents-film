#!/bin/zsh
# queue2.sh <fps> <subframes> <out.mp4>
# env: FILM_HTML (default src/film2.html), FILM_QUERY (e.g. "bpm=104"), FILM_DUR (seconds, default from page), MUSIC (audio file, optional), MUSIC_START (seconds into MUSIC, default 0)
fps=$1; sub=$2; out=$3
html=${FILM_HTML:-src/film2.html}
dir=out/chunks-$(basename $out .mp4); mkdir -p $dir
dur=${FILM_DUR:-$(node -e "
const p=require('puppeteer-core');(async()=>{const b=await p.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true,args:['--allow-file-access-from-files']});
const g=await b.newPage();await g.goto('file://'+require('path').resolve('$html')+'?${FILM_QUERY}');console.log(await g.evaluate(()=>window.DURATION));await b.close();process.exit(0)})()")}
echo "duration $dur"
edges=(); for k in 0 1 2 3 4 5 6; do edges+=($(python3 -c "print(round($dur*$k/6,4))")); done
for i in {1..6}; do
  FILM_QUERY=$FILM_QUERY node scripts/render.mjs $html video $dir/c$i.mp4 $fps ${edges[$i]} ${edges[$((i+1))]} $sub > $dir/c$i.log 2>&1 &
done
wait
for i in {1..6}; do echo "file 'c$i.mp4'"; done > $dir/list.txt
ffmpeg -v error -y -f concat -safe 0 -i $dir/list.txt -c copy $dir/picture.mp4
if [[ -n $MUSIC ]]; then
  ffmpeg -v error -y -i $dir/picture.mp4 -ss ${MUSIC_START:-0} -i $MUSIC -filter_complex "[1:a]atrim=0:$dur,afade=t=out:st=$(python3 -c "print($dur-1.5)"):d=1.5,loudnorm=I=-14:TP=-1.0:LRA=11[a]" \
    -map 0:v -map "[a]" -c:v libx264 -crf 14 -preset slow -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart $out
else
  ffmpeg -v error -y -i $dir/picture.mp4 -c:v libx264 -crf 14 -preset slow -pix_fmt yuv420p -movflags +faststart $out
fi
echo done $out
