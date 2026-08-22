import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import process from 'node:process';
import { pathToFileURL } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const sharp = require('sharp');

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const source = path.join(root, 'visuals', 'cislunar_state_cycle.html');
const results = path.join(root, 'results');
const gifPath = path.join(results, 'cislunar_state_cycle.gif');
const reportPath = path.join(results, 'cislunar_state_cycle_validation.json');
const sheetPath = path.join(results, 'cislunar_state_cycle_validation.png');
const validationDir = path.join(results, 'cislunar_state_cycle_validation_frames');
const chromePath = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const fps = 12;
const durationSeconds = 30;
const frameCount = fps * durationSeconds;

fs.mkdirSync(results, { recursive: true });
fs.mkdirSync(validationDir, { recursive: true });
const tempDir = fs.mkdtempSync(path.join(os.tmpdir(), 'cislunar-cycle-'));

function ensure(condition, message) {
  if (!condition) throw new Error(message);
}

async function pixelDifference(first, second) {
  const [a, b] = await Promise.all([
    sharp(first).removeAlpha().raw().toBuffer({ resolveWithObject: true }),
    sharp(second).removeAlpha().raw().toBuffer({ resolveWithObject: true })
  ]);
  ensure(a.info.width === b.info.width && a.info.height === b.info.height && a.info.channels === b.info.channels, 'Image dimensions differ');
  let sum = 0;
  for (let index = 0; index < a.data.length; index += 1) sum += Math.abs(a.data[index] - b.data[index]);
  return sum / a.data.length;
}

async function stageScreenshot(page, target) {
  await page.locator('#cycle-stage').screenshot({ path: target, animations: 'disabled' });
}

async function makeContactSheet(files, output) {
  const thumbWidth = 320;
  const thumbHeight = 180;
  const columns = 4;
  const rows = Math.ceil(files.length / columns);
  const composites = [];
  for (let index = 0; index < files.length; index += 1) {
    const buffer = await sharp(files[index]).resize(thumbWidth, thumbHeight, { fit: 'fill' }).png().toBuffer();
    composites.push({ input: buffer, left: (index % columns) * thumbWidth, top: Math.floor(index / columns) * thumbHeight });
  }
  await sharp({
    create: { width: columns * thumbWidth, height: rows * thumbHeight, channels: 3, background: { r: 20, g: 22, b: 28 } }
  }).composite(composites).png().toFile(output);
}

let browser;
try {
  browser = await chromium.launch({
    executablePath: chromePath,
    headless: true,
    args: ['--disable-gpu', '--hide-scrollbars', '--no-first-run']
  });
  const context = await browser.newContext({
    viewport: { width: 992, height: 700 },
    colorScheme: 'light',
    reducedMotion: 'reduce',
    deviceScaleFactor: 1
  });
  const page = await context.newPage();
  const consoleErrors = [];
  page.on('console', message => {
    if (message.type() === 'error') consoleErrors.push(message.text());
  });
  page.on('pageerror', error => consoleErrors.push(error.message));
  await page.goto(pathToFileURL(source).href, { waitUntil: 'load' });
  await page.waitForFunction(() => typeof window.__cislunarValidate === 'function');

  const stateValidation = await page.evaluate(() => window.__cislunarValidate());
  ensure(stateValidation.ok, `State validation failed: ${stateValidation.errors.join(', ')}`);
  ensure(consoleErrors.length === 0, `Browser errors: ${consoleErrors.join('; ')}`);

  const contrastChecks = await page.evaluate(() => {
    const style = getComputedStyle(document.documentElement);
    const parse = value => {
      const numbers = value.match(/[\d.]+/g).map(Number);
      const alpha = numbers[3] === undefined ? 1 : value.includes('%') ? numbers[3] / 100 : numbers[3];
      return { r: numbers[0], g: numbers[1], b: numbers[2], a: alpha };
    };
    const background = parse(style.getPropertyValue('--cycle-bg'));
    const composite = color => color.a >= 1 ? color : ({
      r: color.r * color.a + background.r * (1 - color.a),
      g: color.g * color.a + background.g * (1 - color.a),
      b: color.b * color.a + background.b * (1 - color.a),
      a: 1
    });
    const luminance = color => {
      const channel = value => {
        const normalized = value / 255;
        return normalized <= 0.04045 ? normalized / 12.92 : ((normalized + 0.055) / 1.055) ** 2.4;
      };
      return 0.2126 * channel(color.r) + 0.7152 * channel(color.g) + 0.0722 * channel(color.b);
    };
    const bgLuminance = luminance(background);
    const ratio = color => {
      const foregroundLuminance = luminance(composite(color));
      return (Math.max(bgLuminance, foregroundLuminance) + 0.05) / (Math.min(bgLuminance, foregroundLuminance) + 0.05);
    };
    return Object.fromEntries([
      'fg', 'muted', 'line', 'earth', 'atmosphere', 'moon-dark', 'moon-light', 'bulk', 'hardware', 'recharge', 'ready', 'warn'
    ].map(name => [name, ratio(parse(style.getPropertyValue(`--cycle-${name}`)))]));
  });
  ensure(contrastChecks.fg >= 7, `Foreground contrast too low: ${contrastChecks.fg}`);
  ensure(contrastChecks.muted >= 4.5, `Muted text contrast too low: ${contrastChecks.muted}`);
  for (const name of ['earth', 'moon-dark', 'moon-light', 'bulk', 'hardware', 'recharge', 'ready', 'warn']) {
    ensure(contrastChecks[name] >= 3, `${name} graphic contrast too low: ${contrastChecks[name]}`);
  }
  ensure(contrastChecks.line >= 1.5, `Structural line contrast too low: ${contrastChecks.line}`);
  ensure(contrastChecks.atmosphere >= 1.5, `Atmosphere contrast too low: ${contrastChecks.atmosphere}`);

  const events = stateValidation.events;
  const samplePhases = [
    0, 0.08, 0.18, 0.30, 0.45,
    events.hardwareAttachStart,
    events.hardwareRelease,
    events.lunarDeparture,
    events.hardwareSurfaceArrival,
    (events.lunarDeparture + events.earthArrival) / 2,
    events.earthArrival,
    events.gtoRelease,
    events.gtoEnd,
    events.meoRelease,
    events.meoEnd,
    events.leoRelease,
    events.leoEnd,
    events.earthTetherCatch,
    events.earthTetherRelease,
    events.rechargeCatch,
    events.lunarReturn
  ];
  const sampleFiles = [];
  for (let index = 0; index < samplePhases.length; index += 1) {
    await page.evaluate(phase => window.__cislunarSetPhase(phase), samplePhases[index]);
    const file = path.join(validationDir, `phase-${String(index).padStart(2, '0')}-${String(samplePhases[index]).replace('.', '_')}.png`);
    await stageScreenshot(page, file);
    sampleFiles.push(file);
  }
  await makeContactSheet(sampleFiles, sheetPath);

  const seamFiles = {
    previous: path.join(tempDir, 'seam-previous.png'),
    last: path.join(tempDir, 'seam-last.png'),
    first: path.join(tempDir, 'seam-first.png'),
    next: path.join(tempDir, 'seam-next.png'),
    exactEnd: path.join(tempDir, 'seam-exact-end.png')
  };
  const seamPhases = {
    previous: (frameCount - 2) / frameCount,
    last: (frameCount - 1) / frameCount,
    first: 0,
    next: 1 / frameCount,
    exactEnd: 1
  };
  for (const [name, phase] of Object.entries(seamPhases)) {
    await page.evaluate(value => window.__cislunarSetPhase(value), phase);
    await stageScreenshot(page, seamFiles[name]);
  }
  const seamMetrics = {
    previousToLast: await pixelDifference(seamFiles.previous, seamFiles.last),
    lastToFirst: await pixelDifference(seamFiles.last, seamFiles.first),
    firstToNext: await pixelDifference(seamFiles.first, seamFiles.next),
    exactEndToFirst: await pixelDifference(seamFiles.exactEnd, seamFiles.first)
  };
  const adjacentMean = (seamMetrics.previousToLast + seamMetrics.firstToNext) / 2;
  seamMetrics.seamToAdjacentRatio = seamMetrics.lastToFirst / Math.max(1e-9, adjacentMean);
  ensure(seamMetrics.exactEndToFirst === 0, `Exact loop endpoints differ by ${seamMetrics.exactEndToFirst}`);
  ensure(seamMetrics.seamToAdjacentRatio < 1.65, `Loop seam is visually discontinuous: ratio ${seamMetrics.seamToAdjacentRatio}`);

  const layoutChecks = [];
  for (const colorScheme of ['light', 'dark']) {
    await page.emulateMedia({ colorScheme, reducedMotion: 'reduce' });
    for (const width of [1024, 736, 360]) {
      await page.setViewportSize({ width, height: width === 360 ? 520 : 760 });
      await page.evaluate(() => window.__cislunarSetPhase(0.45));
      const layout = await page.evaluate(() => {
        const documentElement = document.documentElement;
        const root = document.getElementById('cislunar-cycle').getBoundingClientRect();
        const viewportWidth = window.innerWidth;
        const visibleTinySvgText = [...document.querySelectorAll('#cycle-svg text')]
          .filter(node => getComputedStyle(node).display !== 'none' && getComputedStyle(node).visibility !== 'hidden')
          .map(node => node.getBoundingClientRect())
          .filter(box => box.width > 0 && box.height > 0 && box.height < 10.5).length;
        return {
          viewportWidth,
          rootLeft: root.left,
          rootRight: root.right,
          scrollWidth: documentElement.scrollWidth,
          clientWidth: documentElement.clientWidth,
          visibleTinySvgText
        };
      });
      const target = path.join(validationDir, `layout-${colorScheme}-${width}.png`);
      await page.screenshot({ path: target, fullPage: true, animations: 'disabled' });
      layout.colorScheme = colorScheme;
      layout.width = width;
      layout.screenshot = path.relative(root, target);
      layout.ok = layout.scrollWidth <= layout.clientWidth + 1 && layout.rootLeft >= -1 && layout.rootRight <= layout.viewportWidth + 1 && layout.visibleTinySvgText === 0;
      ensure(layout.ok, `Layout failed at ${colorScheme} ${width}px: ${JSON.stringify(layout)}`);
      layoutChecks.push(layout);
    }
  }

  await page.emulateMedia({ colorScheme: 'light', reducedMotion: 'reduce' });
  await page.setViewportSize({ width: 992, height: 700 });
  for (let index = 0; index < frameCount; index += 1) {
    const phase = index / frameCount;
    await page.evaluate(value => window.__cislunarSetPhase(value), phase);
    await stageScreenshot(page, path.join(tempDir, `frame-${String(index).padStart(4, '0')}.png`));
  }

  const fullFrameGifPath = path.join(tempDir, 'full-frame.gif');
  execFileSync('/opt/homebrew/bin/ffmpeg', [
    '-hide_banner', '-loglevel', 'error', '-y',
    '-framerate', String(fps),
    '-i', path.join(tempDir, 'frame-%04d.png'),
    '-filter_complex', '[0:v]split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle',
    '-gifflags', '-offsetting-transdiff',
    '-loop', '0',
    fullFrameGifPath
  ], { stdio: 'inherit' });

  execFileSync('/opt/homebrew/bin/magick', [
    fullFrameGifPath,
    '-coalesce',
    '-layers', 'OptimizePlus',
    '-loop', '0',
    gifPath
  ], { stdio: 'inherit' });

  execFileSync('/opt/homebrew/bin/ffmpeg', [
    '-hide_banner', '-loglevel', 'error', '-y',
    '-i', gifPath,
    path.join(tempDir, 'decoded-%04d.png')
  ], { stdio: 'inherit' });

  const decodedFrameChecks = {};
  for (const index of [0, 53, 227, 331, frameCount - 1]) {
    const sourceFrame = path.join(tempDir, `frame-${String(index).padStart(4, '0')}.png`);
    const decodedFrame = path.join(tempDir, `decoded-${String(index + 1).padStart(4, '0')}.png`);
    const difference = await pixelDifference(sourceFrame, decodedFrame);
    decodedFrameChecks[index] = difference;
    ensure(difference < 8, `Decoded GIF frame ${index} differs excessively from its source: ${difference}`);
  }

  const gifMetadata = await sharp(gifPath, { animated: true }).metadata();
  ensure(gifMetadata.width === 960 && gifMetadata.pageHeight === 540, `Unexpected GIF size ${gifMetadata.width}x${gifMetadata.pageHeight}`);
  ensure(gifMetadata.pages === frameCount, `Unexpected GIF frame count ${gifMetadata.pages}`);

  const report = {
    generatedAt: new Date().toISOString(),
    source: path.relative(root, source),
    gif: path.relative(root, gifPath),
    gifBytes: fs.statSync(gifPath).size,
    gifWidth: gifMetadata.width,
    gifHeight: gifMetadata.pageHeight,
    gifFrames: gifMetadata.pages,
    fps,
    durationSeconds,
    stateValidation,
    contrastChecks,
    seamMetrics,
    decodedFrameChecks,
    layoutChecks,
    consoleErrors,
    sampledPhases: samplePhases,
    contactSheet: path.relative(root, sheetPath)
  };
  fs.writeFileSync(reportPath, `${JSON.stringify(report, null, 2)}\n`);
  process.stdout.write(`${JSON.stringify(report, null, 2)}\n`);
} finally {
  if (browser) await browser.close();
  if (tempDir.startsWith(path.join(os.tmpdir(), 'cislunar-cycle-'))) fs.rmSync(tempDir, { recursive: true, force: true });
}
