import base64
import json
import os
from pathlib import Path
import sys
import webbrowser

BIRD_MAP = {
    "1": ("Blue", "assets/bluebird-upflap.png", "assets/bluebird-downflap.png", "assets/bluebird-midflap.png", "#29b6f6"),
    "2": ("Red", "assets/redbird-upflap.png", "assets/redbird-downflap.png", "assets/redbird-midflap.png", "#ef5350"),
    "3": ("Yellow", "assets/yellowbird-upflap.png", "assets/yellowbird-downflap.png", "assets/yellowbird-midflap.png", "#ffca28"),
}

SONG_MAP = {
    "1": ("Sugar Honey Ice Tea", "sound/Sugar Honey Ice Tea.mp3"),
    "2": ("Golden", "sound/Golden - KPop Demon Hunters.ogg"),
    "3": ("We Go Up", "sound/We Go Up.ogg"),
    "4": ("Wild", "sound/Wild.ogg"),
    "5": ("Music Mix", "sound/Mix.ogg"),
    "6": ("Champion", "sound/Champion.ogg"),
}

PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Flappy Bird</title>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      display: grid;
      place-items: center;
      background: #10171d;
      color: #eef6fc;
      font-family: system-ui, -apple-system, sans-serif;
      padding: 16px;
    }
    .wrap { display: flex; flex-direction: column; align-items: center; gap: 10px; }
    .hud {
      width: 100%;
      max-width: 576px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      background: #1b2833;
      border: 1px solid #32485c;
      border-radius: 10px;
      padding: 10px 14px;
      font-size: 14px;
    }
    canvas {
      background: #70c5ce;
      border: 3px solid #2c3e50;
      border-radius: 10px;
      max-width: 92vw;
      max-height: 78vh;
      touch-action: none;
    }
    .controls { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    button, select {
      background: #223444;
      color: #eef6fc;
      border: 1px solid #486885;
      border-radius: 6px;
      padding: 6px 10px;
      cursor: pointer;
      font-size: 13px;
    }
    .hint { font-size: 12px; color: #b5cadb; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hud">
      <div id="title"></div>
      <div>Score: <strong id="score">0</strong> | Best: <strong id="best">0</strong></div>
    </div>
    <canvas id="game" width="576" height="1024"></canvas>
    <div class="controls">
      <select id="birdSelect"></select>
      <select id="songSelect"></select>
      <audio id="bgm" autoplay loop playsinline></audio>
      <audio id="sfxFlap" preload="auto"></audio>
      <audio id="sfxScore" preload="auto"></audio>
      <audio id="sfxHit" preload="auto"></audio>
      <button id="toggleAudio">Play/Mute Audio</button>
      <button id="restart">Restart</button>
    </div>
    <div class="hint">Space / Click / Tap to move</div>
  </div>
  <script>
    const FACTS = __FACTS__;
    const PACKED_B64 = "__PACKED__";
    const packedBytes = Uint8Array.from(atob(PACKED_B64), c => c.charCodeAt(0));
    const packedConfig = JSON.parse(new TextDecoder().decode(packedBytes));

    const PREFS_KEY = "flappy_prefs_v1";
    const BEST_KEY = "flappy_best_v1";

    function readStorage(key) {
      try { return localStorage.getItem(key); } catch { return null; }
    }
    function writeStorage(key, val) {
      try { localStorage.setItem(key, val); } catch {}
    }

    function loadPrefs() {
      try {
        const raw = readStorage(PREFS_KEY);
        return raw ? JSON.parse(raw) : null;
      } catch {
        return null;
      }
    }

    function savePrefs() {
      writeStorage(PREFS_KEY, JSON.stringify({
        bird: birdInfo.name,
        songFile: songInfo.file,
      }));
    }

    function loadBest() {
      const n = Number(readStorage(BEST_KEY));
      return Number.isFinite(n) && n >= 0 ? Math.floor(n) : 0;
    }

    function saveBest(val) {
      writeStorage(BEST_KEY, String(val));
    }

    const savedPrefs = loadPrefs();
    const isFirstOpen = !savedPrefs;
    const prefs = savedPrefs || {};

    const canvas = document.getElementById("game");
    const ctx = canvas.getContext("2d");

    let birdInfo =
      packedConfig.birds.find(b => b.name === prefs.bird) ||
      packedConfig.birds.find(b => b.name === FACTS.bird) ||
      packedConfig.birds[0];

    let songInfo =
      packedConfig.songs.find(s => s.file === prefs.songFile) ||
      packedConfig.songs.find(s => s.file === FACTS.bgm_file) ||
      packedConfig.songs[0];

    const birdImgs = [];
    let birdImgsLoaded = 0;
    function loadBirdSprites() {
      birdImgs.length = 0;
      birdImgsLoaded = 0;
      [birdInfo.down, birdInfo.mid, birdInfo.up].forEach(src => {
        const img = new Image();
        img.onload = () => { birdImgsLoaded += 1; };
        img.src = src;
        birdImgs.push(img);
      });
    }
    loadBirdSprites();

    function loadImg(src) {
      const img = new Image();
      img.src = src;
      return img;
    }
    const bgImg = loadImg(FACTS.bg_file);
    const floorImg = loadImg(FACTS.floor_file);
    const pipeImg = loadImg(FACTS.pipe_file);
    const msgImg = loadImg(FACTS.message_file);

    const bgm = document.getElementById("bgm");
    const sfxFlap = document.getElementById("sfxFlap");
    const sfxScore = document.getElementById("sfxScore");
    const sfxHit = document.getElementById("sfxHit");
    bgm.volume = 0.5;
    sfxFlap.src = FACTS.flap_file;
    sfxScore.src = FACTS.score_file;
    sfxHit.src = FACTS.hit_file;

    function applyMusic(shouldPlay = true) {
		const srcChanged = bgm.getAttribute("src") !== songInfo.file;
		if (srcChanged) {
			bgm.src = songInfo.file;
			bgm.load();
		}
		if (!shouldPlay) return;
		const tryPlay = () => bgm.play().catch(() => {});
		tryPlay();
		if (srcChanged) {
			bgm.addEventListener("canplay", tryPlay, { once: true });
		}
	}

    function syncTitle() {
      const t = `Flappy Bird | ${birdInfo.name} Bird | OST: ${songInfo.name}`;
      document.title = t;
      document.getElementById("title").textContent = t;
    }

    const birdSelect = document.getElementById("birdSelect");
    packedConfig.birds.forEach(b => {
      const opt = document.createElement("option");
      opt.value = b.name;
      opt.textContent = b.name;
      if (b.name === birdInfo.name) opt.selected = true;
      birdSelect.appendChild(opt);
    });

    const songSelect = document.getElementById("songSelect");
    packedConfig.songs.forEach(s => {
      const opt = document.createElement("option");
      opt.value = s.file;
      opt.textContent = s.name;
      if (s.file === songInfo.file) opt.selected = true;
      songSelect.appendChild(opt);
    });

    const gravity = 0.25;
    const pipeGap = 300;
    const floorY = 900;

    let birdY, birdVel, birdFrame, birdFrameTick, pipeTick;
    let pipes, score, best, gameActive, floorX, accumulator;

    function syncHud() {
      document.getElementById("score").textContent = String(score);
      document.getElementById("best").textContent = String(best);
    }

    function resetPositions(active = true) {
      birdY = 512;
      birdVel = 0;
      birdFrame = 0;
      birdFrameTick = 0;
      pipeTick = 0;
      floorX = 0;
      accumulator = 0;
      pipes = [];
      score = 0;
      gameActive = active;
      best = loadBest();
      syncHud();
    }

    function resetGame() {
      resetPositions(true);
    }

    function handleDeath() {
      sfxHit.currentTime = 0;
      sfxHit.play().catch(() => {});
      resetPositions(false);
    }

    function spawnPipe() {
      const pipePos = 450 + Math.floor(Math.random() * 451);
      pipes.push({
        x: 700,
        bottomTop: pipePos,
        topBottom: pipePos - pipeGap,
        scored: false,
      });
    }

    function flap() {
      if (!gameActive) {
        resetGame();
        return;
      }
      birdVel = -10;
      sfxFlap.currentTime = 0;
      sfxFlap.play().catch(() => {});
    }

    function hitsPipe(p) {
      const birdLeft = 100 - 34;
      const birdRight = 100 + 34;
      const birdTop = birdY - 24;
      const birdBottom = birdY + 24;
      const pipeLeft = p.x - 52;
      const pipeRight = p.x + 52;
      if (birdRight <= pipeLeft || birdLeft >= pipeRight) return false;
      return birdBottom >= p.bottomTop || birdTop <= p.topBottom;
    }

    function tick() {
      floorX -= 1;
      if (floorX <= -576) floorX = 0;

      if (gameActive) {
        birdVel += gravity;
        birdY += birdVel;

        birdFrameTick += 1;
        if (birdFrameTick >= 24) {
          birdFrameTick = 0;
          birdFrame = (birdFrame + 1) % 3;
        }

        pipeTick += 1;
        if (pipeTick >= 144) {
          pipeTick = 0;
          spawnPipe();
        }

        for (let i = pipes.length - 1; i >= 0; i--) {
          const p = pipes[i];
          p.x -= 5;
          if (!p.scored && p.x < 100) {
            p.scored = true;
            score += 1;
            if (score > best) {
              best = score;
              saveBest(best);
            }
            syncHud();
            sfxScore.currentTime = 0;
            sfxScore.play().catch(() => {});
          }
          if (hitsPipe(p)) {
            handleDeath();
            break;
          }
          if (p.x < -120) pipes.splice(i, 1);
        }

        if (gameActive && (birdY - 24 <= -100 || birdY + 24 >= floorY)) {
          handleDeath();
        }
      }
    }

    function drawPipes() {
      pipes.forEach(p => {
        if (pipeImg.complete && pipeImg.naturalWidth) {
          ctx.drawImage(pipeImg, p.x - 52, p.bottomTop, 104, 1024 - p.bottomTop);
          ctx.save();
          ctx.translate(p.x, p.topBottom);
          ctx.scale(1, -1);
          ctx.drawImage(pipeImg, -52, 0, 104, 1024);
          ctx.restore();
        } else {
          ctx.fillStyle = "#2e7d32";
          ctx.fillRect(p.x - 52, p.bottomTop, 104, 1024 - p.bottomTop);
          ctx.fillRect(p.x - 52, 0, 104, p.topBottom);
        }
      });
    }

    function drawBird() {
      const img = birdImgs[birdFrame];
      ctx.save();
      ctx.translate(100, birdY);
      ctx.rotate((-birdVel * 3 * Math.PI) / 180);
      if (img && img.complete && img.naturalWidth && birdImgsLoaded > 0) {
        ctx.drawImage(img, -34, -24, 68, 48);
      } else {
        ctx.fillStyle = birdInfo.color;
        ctx.beginPath();
        ctx.ellipse(0, 0, 24, 18, 0, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }

    function draw() {
      if (bgImg.complete && bgImg.naturalWidth) {
        ctx.drawImage(bgImg, 0, 0, 576, 1024);
      } else {
        ctx.fillStyle = "#70c5ce";
        ctx.fillRect(0, 0, 576, 1024);
      }

      drawPipes();

      if (floorImg.complete && floorImg.naturalWidth) {
        ctx.drawImage(floorImg, floorX, floorY, 576, 124);
        ctx.drawImage(floorImg, floorX + 576, floorY, 576, 124);
      } else {
        ctx.fillStyle = "#ded895";
        ctx.fillRect(0, floorY, 576, 124);
      }

      drawBird();

      ctx.fillStyle = "#ffffff";
      ctx.strokeStyle = "#1b2833";
      ctx.lineWidth = 4;
      ctx.font = "bold 48px system-ui, sans-serif";
      ctx.textAlign = "center";

      if (gameActive) {
        ctx.strokeText(String(score), 288, 100);
        ctx.fillText(String(score), 288, 100);
      } else {
        if (msgImg.complete && msgImg.naturalWidth) {
          ctx.drawImage(msgImg, 288 - 184, 512 - 267, 368, 534);
        }
        ctx.strokeText(`Score: ${score}`, 288, 100);
        ctx.fillText(`Score: ${score}`, 288, 100);
        ctx.font = "bold 36px system-ui, sans-serif";
        ctx.strokeText(`High score: ${best}`, 288, 850);
        ctx.fillText(`High score: ${best}`, 288, 850);
      }
    }

    function unlockAudioOnce() {
      if (bgm.paused) bgm.play().catch(() => {});
      window.removeEventListener("pointerdown", unlockAudioOnce);
      window.removeEventListener("keydown", unlockAudioOnce);
    }
    window.addEventListener("pointerdown", unlockAudioOnce, { once: true });
    window.addEventListener("keydown", unlockAudioOnce, { once: true });

    window.addEventListener("keydown", e => {
      if (e.code === "Space") {
        e.preventDefault();
        flap();
      }
    });
    canvas.addEventListener("pointerdown", flap);

    birdSelect.addEventListener("change", () => {
      birdInfo = packedConfig.birds.find(b => b.name === birdSelect.value) || birdInfo;
      savePrefs();
      loadBirdSprites();
      syncTitle();
      draw();
    });

    songSelect.addEventListener("change", () => {
      songInfo = packedConfig.songs.find(s => s.file === songSelect.value) || songInfo;
      savePrefs();
      syncTitle();
      applyMusic(true);
    });

    document.getElementById("restart").addEventListener("click", resetGame);
    document.getElementById("toggleAudio").addEventListener("click", () => {
      if (bgm.paused) bgm.play().catch(() => {});
      else bgm.pause();
    });

    if (isFirstOpen) savePrefs();
    syncTitle();
    applyMusic(true);
    resetGame();

    let lastTime = performance.now();
    const stepMs = 1000 / 120;
    function loop(now) {
      accumulator += Math.min(100, now - lastTime);
      lastTime = now;
      while (accumulator >= stepMs) {
        tick();
        accumulator -= stepMs;
      }
      draw();
      requestAnimationFrame(loop);
    }
    requestAnimationFrame(loop);
  </script>
</body>
</html>
"""


def output_dir() -> Path:
    if "__file__" in globals():
        return Path(__file__).resolve().parent
    return Path(os.getcwd()).resolve()


def film(facts: dict):
    payload = {
        "birds": [
            {"name": name, "up": up, "down": down, "mid": mid, "color": color}
            for name, up, down, mid, color in BIRD_MAP.values()
        ],
        "songs": [
            {"name": name, "file": file_path}
            for name, file_path in SONG_MAP.values()
        ],
    }
    return facts, json.dumps(payload).encode("utf-8")


def browser(facts: dict, open_tab: bool = True) -> Path:
    facts_out, packed = film(facts)
    page = output_dir() / "index.html"

    safe_facts = json.dumps(facts_out).replace("</", "<\\/")
    safe_title = facts_out["title"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    packed_b64 = base64.b64encode(packed).decode("ascii")

    html = (
        PAGE.replace("__TITLE__", safe_title)
        .replace("__FACTS__", safe_facts)
        .replace("__PACKED__", packed_b64)
    )
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_bytes(html.encode("utf-8"))
    print(f"wrote {page}")
    if open_tab:
        try:
            webbrowser.open(page.as_uri())
        except Exception as exc:
            print(f"browser open skipped: {exc}")
    return page


def main():
    bird_name = BIRD_MAP["2"][0]
    song_name, song_file = SONG_MAP["1"]
    browser(
        {
            "title": f"Flappy Bird | {bird_name} Bird | OST: {song_name}",
            "bird": bird_name,
            "song": song_name,
            "bg_file": "assets/background-day.png",
            "floor_file": "assets/base.png",
            "pipe_file": "assets/pipe-green.png",
            "message_file": "assets/message.png",
            "bgm_file": song_file,
            "flap_file": "sound/sfx_wing.wav",
            "score_file": "sound/sfx_point.wav",
            "hit_file": "sound/sfx_hit.wav",
        },
        open_tab=True,
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise
