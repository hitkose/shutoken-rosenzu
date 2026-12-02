// Android アプリ（Capacitor）に同梱する中身を site/ から作る → app/www/
// - MapLibre GL JS とフォントは site/ に同梱済み（オフラインでも路線図を出せる）
// - Service Worker はアプリでは使わない（中身は最初から端末にある）
// - Android の「戻る」ボタン: 検索候補 → 設定・駅や路線の詳細 の順に閉じ、何も開いていなければアプリを終了する
// ネットから読むのは背景地図（地理院タイル）だけ
import fs from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..');
const SITE = path.join(ROOT, 'site');
const OUT = path.join(ROOT, 'app', 'www');

fs.rmSync(OUT, { recursive: true, force: true });
fs.mkdirSync(OUT, { recursive: true });
// site/ を複製（Service Worker は除く）
fs.cpSync(SITE, OUT, { recursive: true, filter: src => path.basename(src) !== 'sw.js' });
// MapLibre とフォントは site/ に同梱済み（vendor/ と fonts/）
let html = fs.readFileSync(path.join(OUT, 'index.html'), 'utf8');
const must = (cond, what) => { if (!cond) throw new Error('site/index.html に想定した記述がありません: ' + what) };
must(html.includes('./vendor/maplibre-gl/maplibre-gl.mjs'), '同梱の MapLibre の読み込み');
const SW = "if('serviceWorker' in navigator)navigator.serviceWorker.register('sw.js').catch(()=>{});";
must(html.includes(SW), 'Service Worker の登録');
html = html.replace(SW, '// Android アプリでは Service Worker を使わない');
const BACK = `<script>
// Android の「戻る」ボタン（Capacitor の App プラグイン）
(()=>{const C=window.Capacitor;if(!C)return;const App=(C.Plugins&&C.Plugins.App)||(C.registerPlugin&&C.registerPlugin('App'));if(!App)return;
  App.addListener('backButton',()=>{
    const $=id=>document.getElementById(id),res=$('results'),q=$('q');
    if(res&&res.children.length){res.innerHTML='';q.value='';q.blur();return}
    if(!$('settings').hidden||!$('sheet').classList.contains('off')){window.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}));return}
    App.exitApp();
  });
})();
</script>
</body>`;
must(html.includes('</body>'), '</body>');
html = html.replace('</body>', BACK);
fs.writeFileSync(path.join(OUT, 'index.html'), html);
console.log('app/www を作りました');
