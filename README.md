# YouTube AI Video Pipeline

This pipeline turns one topic into a finished long-form YouTube video made from AI illustrations. It was built for the "Inside Japan Living" style:
- a soft watercolor anime look
- two recurring characters (Megan, an American, and Yuki, who is Japanese) who look the same in every scene
- a cloned-voice narrator
- burned-in captions and "HABIT N" title cards

The first video made with it was *11 Japanese Daily Habits That Keep You Energized From Morning to Night*: 16:52 long, 115 scenes. The files for that video are in `examples/`.

## Steps

1. **Topic.** Take the latest topic from the content sheet (the "Japanese" tab).
2. **Script.** Write it in the style of the reference scripts, with a Megan vs. Yuki story and the habits counted down.
   Save it as `script-*.md`, and save the narration-only text as `narration.txt`, with one blank line between paragraphs.
3. **Voiceover.** Use the Lumenon Nova TTS clone voice:
   ```powershell
   $env:LMN_KEY = "<your Lumenon key>"   # never commit the key
   python scripts/lumenon.py info narration.txt              # credits, voices, cost estimate
   python scripts/lumenon.py create narration.txt <voice_asset_id> "<title>"
   python scripts/lumenon.py poll <job_id>                   # prints the mp3 URL when done
   ```
4. **Timings.** Run Lumenon speech-to-text (`POST /v1/tts/stt`, free) on the mp3 to get `stt.json` and an `.srt` file. Then line up the script paragraphs with the audio:
   ```powershell
   python scripts/align.py narration.txt stt.json paras.json
   ```
5. **Scene prompts.** Write `scene-prompts.json`. Each paragraph index `p` gets one or more image prompts. Use the tokens `MEGAN` / `YUKI` for the characters, plus one shared `style` line. Then build the job list:
   ```powershell
   python scripts/make_jobs.py scene-prompts.json flow_jobs.json
   ```
6. **Images (Google Flow, Nano Banana, free on the PLUS plan).**
   - In one Flow project, first create a character reference sheet for Megan and one for Yuki. Every prompt asks Flow to use these sheets, which keeps the faces the same.
   - Start the receiver in the folder that contains `flow_jobs.json`:
     ```powershell
     python scripts/receiver.py <project>\flow_images
     ```
   - Paste `scripts/flow_page.js` into the Flow tab. Chrome will ask once to allow access to the local network; click Allow.
   - For each job `n`, run `await __next(n)`, then click **Start generation** for real. Flow ignores clicks made by a script. Each image takes about 40 seconds and is saved as `sNNN_pPP_k.webp`.
7. **Edit.** Each image gets a slow zoom or pan, timed to its paragraph. Then the script adds the voiceover, the captions and the habit titles, and outputs a 1920x1080 MP4 at 30 fps:
   ```powershell
   python scripts/build_ai.py <project>\flow_images <project>\work_ai <ffmpeg\bin> voiceover.mp3 subtitles.srt final.mp4 <project>
   ```
   - Edit the `titles` list in `build_ai.py` for each new video.
   - You need ffmpeg 7 or newer. The script uses `-/filter:v`.
   - Rendering takes about 20 minutes for a 17-minute video.

## Example costs (11-habits video)

| Step | Credits |
|---|---|
| Lumenon Nova voiceover (17,816 characters) | 12,472 |
| Lumenon STT | 0 |
| Google Flow images (115 × Nano Banana) | 0 |

## Security

Keep API keys in environment variables only. `.gitignore` keeps audio, video, images and job files out of the repo.
